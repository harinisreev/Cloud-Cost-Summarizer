import os
import base64
import pandas as pd
import matplotlib.pyplot as plt
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
import pickle
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from email.mime.text import MIMEText
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle, Image
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from datetime import datetime

# --- Gmail Setup ---
SCOPES = ['https://www.googleapis.com/auth/gmail.modify']

def gmail_authenticate():
    creds = None
    if os.path.exists("token.pickle"):
        with open("token.pickle", "rb") as token:
            creds = pickle.load(token)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=0)
        with open("token.pickle", "wb") as token:
            pickle.dump(creds, token)
    return build("gmail", "v1", credentials=creds)

def search_messages(service, query):
    result = service.users().messages().list(userId="me", q=query).execute()
    return result.get("messages", [])

def download_attachments(service, msg_id, store_dir="downloads"):
    os.makedirs(store_dir, exist_ok=True)
    message = service.users().messages().get(userId="me", id=msg_id).execute()
    sender = None
    for header in message["payload"]["headers"]:
        if header["name"].lower() == "from":
            sender = header["value"]
    attachments = []
    for part in message["payload"].get("parts", []):
        if part["filename"].endswith(".csv"):
            att_id = part["body"]["attachmentId"]
            att = service.users().messages().attachments().get(userId="me", messageId=msg_id, id=att_id).execute()
            data = base64.urlsafe_b64decode(att["data"].encode("UTF-8"))
            filepath = os.path.join(store_dir, part["filename"])
            with open(filepath, "wb") as f:
                f.write(data)
            attachments.append(filepath)
    return attachments, sender

# --- Analysis Functions ---
def analyze_data(file):
    df = pd.read_csv(file)
    df["Cost"] = pd.to_numeric(df["Cost"], errors="coerce").fillna(0)

    summary = (
        f"Total spend: ${df['Cost'].sum():.2f}\n"
        f"Top service: {df.groupby('Service')['Cost'].sum().idxmax()} (${df.groupby('Service')['Cost'].sum().max():.2f})\n"
    )
    return df, summary

def save_chart(df, group_col, value_col, chart_type, filename, title):
    grouped = df.groupby(group_col)[value_col].sum()
    plt.figure(figsize=(6,4))
    if chart_type == "bar":
        grouped.plot(kind="bar")
    elif chart_type == "pie":
        grouped.plot(kind="pie", autopct='%1.1f%%')
    plt.title(title)
    plt.tight_layout()
    plt.savefig(filename)
    plt.close()
    return grouped

def generate_report(data, analysis, output_file):
    """Generate a multi-page PDF report with charts, captions, and tables."""
    doc = SimpleDocTemplate(output_file, pagesize=A4)
    styles = getSampleStyleSheet()
    story = []

# Cover Page
    story.append(Paragraph("<b>Cloud Cost Analysis Report</b>", styles["Title"]))
    story.append(Spacer(1, 12))
    story.append(Paragraph(f"Date: {datetime.now().strftime('%Y-%m-%d')}", styles["Normal"]))
    story.append(Spacer(1, 24))
    story.append(Paragraph("This report provides a detailed breakdown and insights into the cloud spending patterns across providers and services.", styles["Normal"]))
    story.append(PageBreak())

# Summary & Analysis
    story.append(Paragraph("<b>Summary & Key Insights</b>", styles["Heading1"]))
    story.append(Paragraph(analysis, styles["Normal"]))
    story.append(PageBreak())

# Provider-wise Breakdown
    provider_costs = save_chart(data, "provider", "Cost", "bar", "provider_costs.png", "Cost by Cloud Provider (USD)")
    story.append(Paragraph("<b>Cost by Cloud Provider</b>", styles["Heading2"]))
    story.append(Image("provider_costs.png", width=400, height=250))
    top_provider = provider_costs.idxmax()
    story.append(Spacer(1, 6))
    story.append(Paragraph(f"This bar chart shows total cost per provider in USD. "
                           f"{top_provider} has the highest spend, indicating it’s the primary cost driver.",
                           styles["Italic"]))
    story.append(PageBreak())

# Service-wise Breakdown
    service_costs = save_chart(data, "Service", "Cost", "pie", "service_costs.png", "Cost Distribution by Service (USD)")
    story.append(Paragraph("<b>Cost Distribution by Service</b>", styles["Heading2"]))
    story.append(Image("service_costs.png", width=400, height=250))
    top_service = service_costs.idxmax()
    story.append(Spacer(1, 6))
    story.append(Paragraph(f"This pie chart shows the percentage of total costs by service. "
                           f"{top_service} accounts for the largest share of expenses.",
                           styles["Italic"]))
    story.append(PageBreak())

# Month-over-month change
    story.append(Paragraph("<b>Month-over-Month change (MoM): </b>", styles["Heading1"]))
    month_costs = data.groupby("Month")["Cost"].sum().sort_index()
    month_change = month_costs.pct_change().fillna(0) * 100
    for month, change in month_change.items():
        story.append(Paragraph(f"• Month: {month} — Change from previous month: {change:.2f}%", styles["Normal"]))


# Extra Insights
    story.append(Paragraph("<b>Additional Insights</b>", styles["Heading1"]))

# Top service
    top_service = data.groupby("Service")["Cost"].sum().idxmax()
    top_service_cost = data.groupby("Service")["Cost"].sum().max()
    story.append(Paragraph(f"• Top Service by total cost: {top_service} — ${top_service_cost:.2f} USD", styles["Normal"]))

# Highest spike
    spike_month = month_change.idxmax()
    spike_value = month_change.max()
    story.append(Paragraph(f"• Highest cost spike in {spike_month} with an increase of {spike_value:.2f}%", styles["Normal"]))

# Forecast next month
    avg_monthly_growth = month_change[month_change != 0].mean()
    next_month_forecast = month_costs.iloc[-1] * (1 + avg_monthly_growth / 100)
    story.append(Paragraph(f"• Forecast for next month: ${next_month_forecast:.2f} USD (based on average growth)", styles["Normal"]))
    story.append(PageBreak())

# Detailed Table
    story.append(Paragraph("<b>Detailed Cost Table</b>", styles["Heading2"]))
    data_table = data.copy()
    data_table["Cost"] = data_table["Cost"].apply(lambda x: f"${x:.2f} USD")
    table_data = [list(data_table.columns)] + data_table.values.tolist()
    table = Table(table_data)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.lightgrey),
        ("GRID", (0,0), (-1,-1), 0.5, colors.black),
        ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold")
    ]))
    story.append(table)

    doc.build(story)

# --- Emailing Report ---
def send_email_with_attachment(service, to, subject, body, file):
    message = MIMEMultipart()
    message["to"] = to
    message["subject"] = subject
    message.attach(MIMEText(body, "plain"))

    with open(file, "rb") as f:
        mime = MIMEBase("application", "pdf")
        mime.set_payload(f.read())
        encoders.encode_base64(mime)
        mime.add_header("Content-Disposition", f"attachment; filename={os.path.basename(file)}")
        message.attach(mime)

    raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
    service.users().messages().send(userId="me", body={"raw": raw}).execute()

# --- Main Flow ---
def main():
    service = gmail_authenticate()
    messages = search_messages(service, "has:attachment filename:csv cloud cost")
    if not messages:
        print("No cloud cost emails found.")
        return

    for msg in messages:
        attachments, sender = download_attachments(service, msg["id"])
        for file in attachments:
            data, analysis = analyze_data(file)
            report = "Cloud_Cost_Report.pdf"
            generate_report(data, analysis, report)
            send_email_with_attachment(service, sender, "Cloud Cost Analysis Report", "Attached is the analysis report.", report)
            print(f"Report sent to {sender}")

if __name__ == "__main__":
    main()

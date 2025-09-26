Cloud Cost Analysis Tool

Author: Harinisree Venkatesan | 

Overview

Automates cloud billing analysis across AWS, Azure, and GCP. The tool processes CSV billing data, generates visualizations, provides AI-powered insights via Groq API, and sends professional PDF reports via Gmail.

Features

Reads and analyzes cloud billing CSV files (cloud_costs.csv).

Generates bar and pie charts for cost distribution.

AI-powered insights using Groq LLaMA model.

Automated email requests & PDF report delivery via Gmail API.

Highlights cost trends, top spend drivers, and optimization opportunities.

Tech Stack

Python, Pandas, Matplotlib, ReportLab, Groq API, Gmail API

Project Structure
Cloud Cost Analysis Tool/
├── cloud_cost_explainer.py   # Main code
├── .env                      # Groq API Key
├── credentials.json           # Gmail API OAuth credentials
├── requirements.txt           # Python dependencies
└── README.md

Setup & Usage
Groq API: Add your API key in .env and install the library: pip install groq.

Gmail API:
Create a Google Cloud project → Enable Gmail API → Download credentials.json.

First run: authenticate via browser to generate token.json.

Subsequent runs use token.json automatically.

Run the tool:

python cloud_cost_explainer.py


Tool fetches email requests, analyzes CSV data, generates Cloud_Cost_Report.pdf, and emails it back to the sender.

Output

Cover page with report title, date, and purpose.
Summary & analysis of cost drivers and trends.
Provider-wise and service-wise visual breakdowns.
Additional AI insights & forecasts.
Appendix with raw dataset.

Conclusion

The Cloud Cost Analysis Tool automates billing analysis, provides actionable insights, and delivers professional reports efficiently, reducing manual effort in cloud cost management.

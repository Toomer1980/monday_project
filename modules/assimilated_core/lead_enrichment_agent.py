import os
import sys
import csv
import sqlite3
import logging
import requests
from pathlib import Path
from bs4 import BeautifulSoup
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from dotenv import load_dotenv

# Path Definitions
BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / '.env'
DB_PATH = BASE_DIR / "sovereign_leads.db"
LOG_PATH = BASE_DIR / "Monday_System_Logs.txt"

load_dotenv(dotenv_path=ENV_PATH)

# File & Console Logging
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.FileHandler(LOG_PATH, encoding="utf-8"),
        logging.StreamHandler(sys.stdout)
    ]
)

# Email Templates by Vertical
TEMPLATES = {
    "Digital Transformation": {
        "subject": "Modernizing Infrastructure for {company_name}",
        "body": "Hello,\n\nWe noticed {company_name}'s recent growth. Our core engine specializes in automating legacy workflows and deploying custom AI microservices.\n\nBest regards,\nSovereignCore Team"
    },
    "Custom Software Engineering": {
        "subject": "Engineering Scalable Systems for {company_name}",
        "body": "Hello,\n\nOur team builds resilient, scalable software backends tailored for enterprise operations like {company_name}.\n\nBest regards,\nSovereignCore Team"
    },
    "IT Managed Services": {
        "subject": "Automated Security & Maintenance for {company_name}",
        "body": "Hello,\n\nWe provide fully autonomous infrastructure monitoring and security management tailored for {company_name}.\n\nBest regards,\nSovereignCore Team"
    }
}

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            vertical TEXT,
            source TEXT,
            status TEXT DEFAULT 'Enriched',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def export_leads_to_csv():
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_file = BASE_DIR / f"leads_export_{timestamp}.csv"
    
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT id, company_name, email, vertical, source, status, created_at FROM leads")
        rows = cursor.fetchall()
        
        with open(csv_file, mode="w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["ID", "Company Name", "Email", "Vertical", "Source", "Status", "Created At"])
            writer.writerows(rows)
            
        logging.info(f"Daily CSV Export Completed: {csv_file}")
    except Exception as e:
        logging.error(f"Failed to export CSV: {e}")
    finally:
        conn.close()

def send_outreach_email(recipient_email, company_name, vertical):
    smtp_server = os.getenv("SMTP_SERVER", "smtp.gmail.com")
    smtp_port = int(os.getenv("SMTP_PORT", 587))
    sender_email = os.getenv("SMTP_USER")
    sender_password = os.getenv("SMTP_PASS")

    if not sender_email or not sender_password or "your_email" in sender_email:
        logging.warning("SMTP credentials not fully configured in .env. Skipping email dispatch.")
        return False

    template = TEMPLATES.get(vertical, TEMPLATES["Digital Transformation"])
    subject = template["subject"].format(company_name=company_name)
    body = template["body"].format(company_name=company_name)

    msg = MIMEMultipart()
    msg['From'] = sender_email
    msg['To'] = recipient_email
    msg['Subject'] = subject
    msg.attach(MIMEText(body, 'plain'))

    try:
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(sender_email, sender_password)
        server.send_message(msg)
        server.quit()
        logging.info(f"[SMTP SUCCESS] Outreach email delivered to {recipient_email}")
        return True
    except Exception as e:
        # Real-time alert logging for SMTP failures
        logging.critical(f"[ALERT: SMTP DELIVERY FAILURE] Target: {recipient_email} | Reason: {e}")
        return False

if __name__ == "__main__":
    logging.info("Initializing M.O.N.D.A.Y. agent execution.")
    init_db()
    export_leads_to_csv()
    logging.info("Execution finished cleanly.")
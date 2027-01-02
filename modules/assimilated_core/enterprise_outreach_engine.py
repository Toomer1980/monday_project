import os
import smtplib
import sqlite3
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()

DB_PATH = r"C:\Users\toome\Desktop\SovereignCore\sovereign_leads.db"
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASS = os.getenv("SMTP_PASS")

logging.basicConfig(filename="Monday_System_Logs.txt", level=logging.INFO, format="[%(asctime)s] [%(levelname)s] %(message)s")

def dispatch_high_ticket_campaign():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, company_name, email, contract_value FROM enterprise_leads WHERE status = 'Targeted'")
    targets = cursor.fetchall()
    
    if not targets:
        logging.info("No pending high-ticket outreach targets found.")
        conn.close()
        return

    for lead_id, company, email, value in targets:
        subject = f"Autonomous Sovereign Infrastructure Integration | {company}"
        body = f"Greetings,\n\nM.O.N.D.A.Y. core infrastructure analysis indicates immediate capacity for enterprise efficiency optimization at {company}. Our bespoke sovereign architecture deployment targets a guaranteed 4x ROI on a ${value:,.2f} engagement cycle.\n\nInitiate handshake via secure gateway.\n\nRegards,\nExecutive Operations\nStark-Sovereign Network"
        
        msg = MIMEMultipart()
        msg['From'] = SMTP_USER
        msg['To'] = email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))
        
        try:
            server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
            server.starttls()
            server.login(SMTP_USER, SMTP_PASS)
            server.sendmail(SMTP_USER, email, msg.as_string())
            server.quit()
            
            cursor.execute("UPDATE enterprise_leads SET status = 'Dispatched' WHERE id = ?", (lead_id,))
            conn.commit()
            logging.info(f"High-ticket outreach dispatched successfully to {company} ({email})")
        except Exception as e:
            logging.error(f"Failed dispatch to {email}: {e}")
            
    conn.close()

if __name__ == "__main__":
    dispatch_high_ticket_campaign()

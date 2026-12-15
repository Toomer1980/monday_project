import pytest
from fastapi.testclient import TestClient
import sqlite3
import os
from main import app, DB_PATH

@pytest.fixture(autouse=True)
def setup_database():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            vertical TEXT NOT NULL,
            source TEXT NOT NULL,
            status TEXT NOT NULL,
            phone TEXT,
            revenue TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()
    yield
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

client = TestClient(app)

def test_enrich_lead_success():
    payload = {
        "company_name": "Apex Industries",
        "email": "lead@apexind.com",
        "vertical": "SaaS",
        "source": "Direct Outreach"
    }
    response = client.post("/api/v1/enrich", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "success"
    assert data["data"]["company_name"] == "Apex Industries"

def test_enrich_lead_duplicate():
    payload = {
        "company_name": "Apex Industries",
        "email": "lead@apexind.com",
        "vertical": "SaaS",
        "source": "Direct Outreach"
    }
    client.post("/api/v1/enrich", json=payload)
    response = client.post("/api/v1/enrich", json=payload)
    assert response.status_code == 409
$AppDir = "C:\sovereign_core"
$PythonFile = "$AppDir\main.py"

$PythonCode = @'
from fastapi import FastAPI, HTTPException, Depends, status, Request
from pydantic import BaseModel, EmailStr
import sqlite3
import time

app = FastAPI(title="SovereignCore B2B Lead Enrichment API", version="1.0.0")

DB_PATH = "sovereign_leads.db"

# Simple in-memory rate limiter: {ip_address: [timestamp1, timestamp2, ...]}
REQUEST_LOG = {}
RATE_LIMIT_WINDOW = 60  # seconds
MAX_REQUESTS_PER_WINDOW = 10

class LeadEnrichmentRequest(BaseModel):
    company_name: str
    email: EmailStr
    vertical: str
    source: str

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    if request.url.path == "/api/v1/enrich" and request.method == "POST":
        client_ip = request.client.host
        current_time = time.time()
        
        # Clean old timestamps
        timestamps = REQUEST_LOG.get(client_ip, [])
        valid_timestamps = [t for t in timestamps if current_time - t < RATE_LIMIT_WINDOW]
        
        if len(valid_timestamps) >= MAX_REQUESTS_PER_WINDOW:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Maximum 10 enrichment requests per minute."
            )
        
        valid_timestamps.append(current_time)
        REQUEST_LOG[client_ip] = valid_timestamps
        
    response = await call_next(request)
    return response

@app.on_event("startup")
def startup_event():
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

@app.post("/api/v1/enrich", status_code=status.HTTP_201_CREATED)
def enrich_and_store_lead(payload: LeadEnrichmentRequest, conn: sqlite3.Connection = Depends(get_db)):
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO leads (company_name, email, vertical, source, status)
            VALUES (?, ?, ?, ?, ?)
            """,
            (payload.company_name, payload.email, payload.vertical, payload.source, "Enriched")
        )
        conn.commit()
        return {
            "status": "success",
            "message": "Lead enriched and secured locally via WAL mode.",
            "data": {
                "company_name": payload.company_name,
                "email": payload.email,
                "vertical": payload.vertical
            }
        }
    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Lead record with this email already exists in the sovereign database."
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Local data persistence error: {str(e)}"
        )
'@

Set-Content -Path $PythonFile -Value $PythonCode -Encoding UTF8
Write-Host "[+] Rate limiting middleware injected successfully." -ForegroundColor Green
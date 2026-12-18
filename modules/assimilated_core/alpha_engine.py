import os
import time
import json
import sqlite3
import logging
from datetime import datetime, timezone
import requests
from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table

load_dotenv()
console = Console()

MODE = os.getenv("MODE", "PAPER").upper()
MIN_SCORE = int(os.getenv("MIN_SCORE_THRESHOLD", 85))
MAX_POS_USD = float(os.getenv("MAX_POSITION_USD", 100.0))
TP_PCT = float(os.getenv("TAKE_PROFIT_PCT", 25.0)) / 100.0
SL_PCT = float(os.getenv("STOP_LOSS_PCT", 10.0)) / 100.0
INTERVAL = int(os.getenv("SCAN_INTERVAL_SEC", 30))
BTC_WALLET = os.getenv("BTC_PAYOUT_ADDRESS", "")

DB_PATH = os.path.join(os.path.dirname(__file__), "alpha_ledger.db")

logging.basicConfig(
    filename=os.path.join(os.path.dirname(__file__), "scanner.log"),
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS positions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT,
            pair_address TEXT UNIQUE,
            chain TEXT,
            score INTEGER,
            entry_price REAL,
            current_price REAL,
            size_usd REAL,
            status TEXT,
            pnl_usd REAL DEFAULT 0.0,
            opened_at TEXT,
            closed_at TEXT
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS weights (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            w_liq REAL DEFAULT 0.30,
            w_vol REAL DEFAULT 0.30,
            w_momentum REAL DEFAULT 0.25,
            w_tx_ratio REAL DEFAULT 0.15
        )
    """)
    c.execute("INSERT OR IGNORE INTO weights (id) VALUES (1)")
    conn.commit()
    return conn

def get_weights(conn):
    c = conn.cursor()
    c.execute("SELECT w_liq, w_vol, w_momentum, w_tx_ratio FROM weights WHERE id = 1")
    return c.fetchone()

def fetch_latest_pairs():
    """Fetches boosted/active DEX token profiles and resolves pair telemetry."""
    url = "https://api.dexscreener.com/token-boosts/latest/v1"
    try:
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        boosts = resp.json()
        seen = set()
        candidates = []
        for item in boosts:
            addr = item.get("tokenAddress")
            chain = item.get("chainId")
            if not addr or addr in seen:
                continue
            seen.add(addr)
            pair_resp = requests.get(f"https://api.dexscreener.com/latest/dex/tokens/{addr}", timeout=10)
            if pair_resp.status_code == 200:
                pairs = pair_resp.json().get("pairs") or []
                if pairs:
                    # Pick highest liquidity pair
                    best = max(pairs, key=lambda x: float((x.get("liquidity") or {}).get("usd") or 0))
                    candidates.append(best)
            if len(candidates) >= 15:
                break
        return candidates
    except Exception as e:
        logging.error(f"Feed fetch error: {e}")
        return []

def score_pair(pair, weights):
    """0-100 scoring model evaluating liquidity depth, 24h volume, momentum, and buy/sell pressure."""
    w_liq, w_vol, w_mom, w_tx = weights
    liq = float((pair.get("liquidity") or {}).get("usd") or 0)
    vol_24h = float((pair.get("volume") or {}).get("h24") or 0)
    price_change_1h = float((pair.get("priceChange") or {}).get("h1") or 0)
    txns_1h = (pair.get("txns") or {}).get("h1") or {}
    buys = int(txns_1h.get("buys") or 0)
    sells = int(txns_1h.get("sells") or 0)

    # Sub-scores normalized 0..100
    s_liq = min(100.0, (liq / 150000.0) * 100.0) if liq >= 15000 else 0.0
    s_vol = min(100.0, (vol_24h / 500000.0) * 100.0)
    s_mom = max(0.0, min(100.0, 50.0 + price_change_1h))
    total_tx = buys + sells
    s_tx = ((buys / total_tx) * 100.0) if total_tx > 10 else 0.0

    final_score = int(round((s_liq * w_liq) + (s_vol * w_vol) + (s_mom * w_mom) + (s_tx * w_tx)))
    return final_score, liq, vol_24h

def update_open_positions(conn):
    c = conn.cursor()
    c.execute("SELECT id, symbol, pair_address, entry_price, size_usd FROM positions WHERE status = 'OPEN'")
    rows = c.fetchall()
    for pid, sym, p_addr, entry, size in rows:
        try:
            r = requests.get(f"https://api.dexscreener.com/latest/dex/pairs/{p_addr}", timeout=10)
            if r.status_code != 200:
                continue
            pairs = r.json().get("pairs") or []
            if not pairs:
                continue
            curr = float(pairs[0].get("priceUsd") or entry)
            pct_chg = (curr - entry) / entry if entry > 0 else 0.0
            pnl = size * pct_chg

            if pct_chg >= TP_PCT or pct_chg <= -SL_PCT:
                status = "CLOSED_TP" if pct_chg >= TP_PCT else "CLOSED_SL"
                now = datetime.now(timezone.utc).isoformat()
                c.execute(
                    "UPDATE positions SET current_price=?, pnl_usd=?, status=?, closed_at=? WHERE id=?",
                    (curr, pnl, status, now, pid)
                )
                logging.info(f"[{status}] {sym} | PnL: ${pnl:.2f} ({pct_chg*100:.1f}%)")
                if pnl > 0 and BTC_WALLET and BTC_WALLET != "YOUR_BTC_WALLET_ADDRESS_HERE":
                    logging.info(f"[PAYOUT HOOK] Queued ${pnl:.2f} profit sweep toward BTC wallet {BTC_WALLET}")
            else:
                c.execute("UPDATE positions SET current_price=?, pnl_usd=? WHERE id=?", (curr, pnl, pid))
        except Exception as e:
            logging.error(f"Position update error for {sym}: {e}")
    conn.commit()

def render_dashboard(conn, scanned_count):
    c = conn.cursor()
    c.execute("SELECT COALESCE(SUM(pnl_usd), 0) FROM positions")
    total_pnl = c.fetchone()[0]
    c.execute("SELECT symbol, chain, score, entry_price, current_price, pnl_usd, status FROM positions ORDER BY id DESC LIMIT 10")
    recent = c.fetchall()

    table = Table(title=f"ALPHA ENGINE [{MODE}] | Scanned: {scanned_count} | Net Simulated/Realized PnL: ${total_pnl:,.2f}")
    table.add_column("Token", style="cyan")
    table.add_column("Chain", style="magenta")
    table.add_column("Score", justify="right", style="green")
    table.add_column("Entry ($)", justify="right")
    table.add_column("Current ($)", justify="right")
    table.add_column("PnL ($)", justify="right")
    table.add_column("Status", style="yellow")

    for row in recent:
        pnl_str = f"${row[5]:+.2f}"
        table.add_row(row[0], row[1], str(row[2]), f"{row[3]:.6f}", f"{row[4]:.6f}", pnl_str, row[6])

    console.clear()
    console.print(table)

def main():
    conn = init_db()
    scanned_total = 0
    while True:
        weights = get_weights(conn)
        pairs = fetch_latest_pairs()
        scanned_total += len(pairs)
        c = conn.cursor()

        for p in pairs:
            score, liq, vol = score_pair(p, weights)
            sym = (p.get("baseToken") or {}).get("symbol", "UNKNOWN")
            p_addr = p.get("pairAddress")
            chain = p.get("chainId", "unknown")
            price = float(p.get("priceUsd") or 0)

            if score >= MIN_SCORE and price > 0 and p_addr:
                now = datetime.now(timezone.utc).isoformat()
                try:
                    c.execute("""
                        INSERT INTO positions (symbol, pair_address, chain, score, entry_price, current_price, size_usd, status, opened_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, 'OPEN', ?)
                    """, (sym, p_addr, chain, score, price, price, MAX_POS_USD, now))
                    conn.commit()
                    logging.info(f"[SIGNAL >= {MIN_SCORE}] Opened {sym} ({chain}) Score={score} Entry=${price}")
                except sqlite3.IntegrityError:
                    pass  # Already tracked

        update_open_positions(conn)
        render_dashboard(conn, scanned_total)
        time.sleep(INTERVAL)

if __name__ == "__main__":
    main()

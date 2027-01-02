import json
import os
import sqlite3
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRM_DB = os.path.join(ROOT, "data", "pronode_crm.db")
OUT_JSON = os.path.join(ROOT, "reports", "b2b_funnel_summary.json")


def classify_vertical(notes: str) -> str:
    nl = (notes or "").lower()
    if any(k in nl for k in ("vfx", "cgi", "3d", "cinematic", "procedural", "title design")):
        return "3D / VFX"
    if any(k in nl for k in ("animation", "motion", "reels", "launch film")):
        return "Animation / Motion"
    if any(k in nl for k in ("brand", "creative tech", "identity", "digital product", "innovation")):
        return "Brand / Creative Tech"
    if any(k in nl for k in ("podcast", "audio")):
        return "Podcast / Media"
    if any(k in nl for k in ("video", "explainer", "commercial", "social", "influencer")):
        return "Video / Explainer"
    return "Other"


def analyze_funnel():
    if not os.path.exists(CRM_DB):
        return {"error": "crm_db_missing"}

    stages = {}
    verticals = {}
    touch_depth = {"0_touches": 0, "1_touch": 0, "2_plus_touches": 0}
    total_active = 0

    with sqlite3.connect(CRM_DB) as con:
        con.row_factory = sqlite3.Row
        rows = con.execute("SELECT stage, COALESCE(followup_count, 0) AS fc, notes FROM prospects").fetchall()

    for r in rows:
        st = (r["stage"] or "UNKNOWN").upper()
        stages[st] = stages.get(st, 0) + 1
        if st == "ARCHIVED_SANDBOX":
            continue
        total_active += 1
        v = classify_vertical(r["notes"])
        if v not in verticals:
            verticals[v] = {"total": 0, "queued": 0, "contacted": 0, "replied": 0}
        verticals[v]["total"] += 1
        if st == "QUEUED_B2B":
            verticals[v]["queued"] += 1
        elif st == "CONTACTED":
            verticals[v]["contacted"] += 1
        elif st == "REPLIED":
            verticals[v]["replied"] += 1

        fc = int(r["fc"] or 0)
        if fc == 0:
            touch_depth["0_touches"] += 1
        elif fc == 1:
            touch_depth["1_touch"] += 1
        else:
            touch_depth["2_plus_touches"] += 1

    queued = stages.get("QUEUED_B2B", 0)
    contacted = stages.get("CONTACTED", 0)
    replied = stages.get("REPLIED", 0)
    reply_rate = round((replied / max(1, contacted + replied)) * 100.0, 2)
    top_vert = max(verticals.items(), key=lambda kv: kv[1]["total"])[0] if verticals else "N/A"

    summary = {
        "ts_utc": datetime.now(timezone.utc).isoformat(),
        "total_crm": len(rows),
        "active_agencies": total_active,
        "stages": stages,
        "runway_days_at_5_per_day": round(queued / 5.0, 1),
        "reply_rate_pct": reply_rate,
        "top_vertical": top_vert,
        "touch_depth": touch_depth,
        "verticals": verticals,
    }
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    json.dump(summary, open(OUT_JSON, "w", encoding="utf-8", newline="\n"), indent=2)
    return summary


def print_table(s: dict):
    print("=" * 64)
    print(" ORACLE SYSTEMS LLC // B2B FUNNEL & VERTICAL COHORT ANALYTICS")
    print("=" * 64)
    st = s.get("stages") or {}
    print(" Active CRM : %d (Contacted=%d | Queued=%d | Replied=%d | ReplyRate=%s%%)" % (
        s.get("active_agencies", 0), st.get("CONTACTED", 0), st.get("QUEUED_B2B", 0), st.get("REPLIED", 0), s.get("reply_rate_pct", 0)
    ))
    print(" Runway     : %s days @ 5 studios/day | Top Vertical: %s" % (s.get("runway_days_at_5_per_day", 0), s.get("top_vertical", "N/A")))
    td = s.get("touch_depth") or {}
    print(" TouchDepth : 0-touch=%d | 1-touch=%d | 2+ touches=%d" % (td.get("0_touches", 0), td.get("1_touch", 0), td.get("2_plus_touches", 0)))
    print("-" * 64)
    print(" %-22s | %5s | %6s | %9s | %7s" % ("Vertical", "Total", "Queued", "Contacted", "Replied"))
    print("-" * 64)
    for v, d in sorted((s.get("verticals") or {}).items(), key=lambda kv: kv[1]["total"], reverse=True):
        print(" %-22s | %5d | %6d | %9d | %7d" % (v, d["total"], d["queued"], d["contacted"], d["replied"]))
    print("=" * 64)


if __name__ == "__main__":
    print_table(analyze_funnel())
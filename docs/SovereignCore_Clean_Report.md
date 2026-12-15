# SovereignCore Clean Run Report

## Results

- [START] Local=2026-11-29 05:10:36 | UTC=2026-11-29T10:10:36Z
- [PROPOSAL_GEN] Patched and compiled cleanly.
- [Modules/omega_visual_and_merch_rollout.py] rc=0 | out: [BRANDING PASS] Built YouTube Banner -> C:\Users\toome\Desktop\SovereignCore\deliverables\youtube_branding\OracleSystems_YouTube_Banner_2560x1440.png | [MERCH ART PASS] Exported 4 300-DPI print-ready merch designs -> C:\Users\toome\Desktop\SovereignCore\deliverables\merch_print_ready
- [VAULT] Full=54 (untracked=52) | Shorts=52 (untracked=49) | TrackedUploaded=5
- [Modules/auto_publish_vault_queue.py] rc=0 | out: [AUTO-YT] No new rendered Ultra-HD shorts waiting to publish (already uploaded: 5).
- [Modules/auto_publish_vault_queue.py] rc=0 | out: [AUTO-YT] No new rendered Ultra-HD fulls waiting to publish (already uploaded: 5).
- [Modules/fix_crm_dedupe.py] rc=0 | out: [CRM-DEDUPE PASS] Cleaned 0 duplicate row(s) (34 -> 34 unique prospects) | Contacted: 32 | Ready for Next Batch: 0 | [CRM-GUARD PASS] b2b_client_acquisition_engine.py already has explicit email dedupe guard.
- [Modules/pronode_proposal_gen.py] rc=1 | err:                                                                               ^^^^ | NameError: name 'XPos' is not defined
- [Modules/b2b_client_acquisition_engine.py] rc=0 | out: [B2B OUTREACH] Mode: LIVE GMAIL API | Queued: 0 (cap=10) | [B2B ENGINE PASS] Staged 0 outreach email(s) | Sent live: 0
- [Modules/b2b_reply_monitor.py] rc=0 | out: [REPLY-MON NOTE] Gmail token is send-only (HTTP 403 on inbox read). Check Gmail manually for replies from your 32 contacted agencies.
- [Modules/autonomous_learning_swarm.py] rc=0 | out: [SWARM LEARN PASS] Cycle #8 | Top Consumer: auravideo49 | Top B2B: fullstorefront | Angle: CREATOR_PACK | [SWARM PROMO PASS] Generated fresh multi-channel promo & B2B outreach pack -> C:\Users\toome\Desktop\SovereignCore\deliverables\promo_campaigns\Swarm_Promo_Pack_20261129_C8.md
- [Modules/revenue_velocity_engine.py] rc=0 | out: [REVENUE VELOCITY PASS] Updated C:\Users\toome\Desktop\SovereignCore\reports\Revenue_Velocity_Action_Plan.md | Gap: $999,951.00 | Days to Jan 1: 33
- [LOCAL http://127.0.0.1:8000/store] HTTP 200
- [LOCAL http://127.0.0.1:8000/api/exec-telemetry] HTTP 0
- [LOCAL http://127.0.0.1:8000/api/live-pulse] HTTP 0
- [TUNNEL https://relying-come-configuring-finals.trycloudflare.com/store] HTTP 200
- [BACKUP] Saved 4 files in snap_20261129_051045 (kept newest 5).

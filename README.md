# M.O.N.D.A.Y. & SovereignCore OS (`monday_project`)

[![CI Verification](https://github.com/Toomer1980/monday_project/actions/workflows/ci.yml/badge.svg)](https://github.com/Toomer1980/monday_project/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Autonomous Upkeep](https://img.shields.io/badge/Autonomous_Upkeep-Active-brightgreen.svg)](https://github.com/Toomer1980)

> **Dual Local AI Agent Cores (M.O.N.D.A.Y. & F.R.I.D.A.Y.), Ollama LLM Bridges, Voice/HUD Orchestration, 4D/5D WebGL Shaders & Android Termux Integration.**

Part of the **Oracle Systems / SovereignCore** autonomous engineering portfolio architected by **Thomas Toomer II** (Oxford, NY).

---

## Repository Telemetry

| Metric | Value |
| :--- | :--- |
| **Deduplicated Verified Files** | `578` (`368` Python / `68` PowerShell / `17` Linux-Bash / `100` Web-GLSL / `9` Android-Termux) |
| **Core Stack** | Python 3.11+, PowerShell 5.1, Ollama, PyTorch, OpenAI Whisper, WebGL/GLSL, Android Termux |
| **Security Posture** | Automated pre-commit secret firewall (`.env`, API keys, tokens, and SQLite databases excluded by design) |
| **Quality Gate** | 100% Python AST compile-verified + PowerShell AST verified + GitHub Actions CI |
| **Last Verified Sync** | `2026-12-15 13:18:29 EST` |

## Key Python Modules

- `src/python/action_plan_debug_dryrun.py`
- `src/python/ai_bridge.py`
- `src/python/ai_reply_triage_ollama.py`
- `src/python/alert_daemon.py`
- `src/python/auto_publish_vault_queue.py`
- `src/python/auto_resolve_gmail.py`
- `src/python/autonomous_outreach_dispatcher.py`
- `src/python/batch_v2_001.py`
- `src/python/batch_v2_002.py`
- `src/python/batch_v2_003.py`
- `src/python/batch_v2_004.py`
- `src/python/batch_v2_005.py`
- `src/python/batch_v2_006.py`
- `src/python/batch_v2_007.py`
- `src/python/batch_v2_008.py`
- `src/python/batch_v2_009.py`
- `src/python/batch_v2_010.py`
- `src/python/batch_v2_011.py`
- `src/python/batch_v2_012.py`
- `src/python/batch_v2_013.py`
- `src/python/batch_v2_014.py`
- `src/python/batch_v2_015.py`
- `src/python/batch_v2_016.py`
- `src/python/batch_v2_017.py`
- `src/python/batch_v2_018.py`
- *...and 343 additional verified Python modules under `src/python/`.*

## PowerShell Automation Scripts

- `scripts/powershell/DTS_executor.ps1`
- `scripts/powershell/DTS_install_executor.ps1`
- `scripts/powershell/Deploy_10_Revenue_Streams.ps1`
- `scripts/powershell/Deploy_LeadGen_Promo_Revenue_Engine.ps1`
- `scripts/powershell/Deploy_Omega_AllInOne_Master.ps1`
- `scripts/powershell/Deploy_Phase_31_Living3D.ps1`
- `scripts/powershell/Deploy_Phases_21_to_30.ps1`
- `scripts/powershell/Deploy_Phases_32_to_41_Master.ps1`
- `scripts/powershell/Deploy_Phases_42_to_50_Master.ps1`
- `scripts/powershell/Export-24hSchedule.ps1`
- `scripts/powershell/Fix-And-Verify.ps1`
- `scripts/powershell/Launch-Batch1.ps1`
- `scripts/powershell/Microsoft.PowerShell_profile.ps1`
- `scripts/powershell/Monday_Daemon.ps1`
- `scripts/powershell/Register-RenderKeepAliveAndExport.ps1`
- *...and 53 additional PowerShell automation scripts under `scripts/powershell/`.*

## Web, Storefront & 4D/5D Shader Assets

- `web/01_Ketch_Enterprise_Account_Executive_Resume.html`
- `web/02_SentiLink_Account_Executive_Healthcare_Resume.html`
- `web/03_Hightouch_Enterprise_Account_Executive_Midwest_Resume.html`
- `web/04_Pallet_Sales_Engineer_Ocean_Carriers_Industry_Resume.html`
- `web/08_The_Zebra_Senior_Quality_Engineer_Resume.html`
- `web/Freebitco.in AutoBot.user.js`
- `web/Freebitco.in_Auto_Faucet.user.js`
- `web/Oracle_Revenue_Lead_Command_Center.html`
- `web/Post_Offer_NY_Rehab_Letter.html`
- `web/RotateCookiesPage.html`
- `web/SovereignCore_10D_Visual_And_Merch_Board.html`
- `web/SovereignCore_Pipeline_Expansion_Board.html`
- `web/SovereignCore_Visual_Status_Board.html`
- `web/admin.controller.ts`
- `web/admin.e2e-spec.ts`

## Android & Termux Mobile Scripts

- `mobile/android_termux/MONDAY.sh`
- `mobile/android_termux/beacon_daemon.py`
- `mobile/android_termux/main.py`
- `mobile/android_termux/monday.py`
- `mobile/android_termux/monday_core.py`
- `mobile/android_termux/monday_listener.py`
- `mobile/android_termux/sovereign_daemon.py`
- `mobile/android_termux/sync_android_termux.sh`
- `mobile/android_termux/test_monday_ui.py`

## Local Quick Start

```bash
git clone https://github.com/Toomer1980/monday_project.git
cd monday_project
pip install -r requirements.txt
python -m compileall .
```

1. Place required API keys in a local `.env` file (never commit `.env`).
2. Ensure **Python 3.11+** and **Ollama** (for local LLM inference) are installed.
3. Execute modules under `src/python/` or orchestration scripts under `scripts/powershell/`.

---

*Architected by **Thomas Toomer II** | [Portfolio Hub](https://github.com/Toomer1980) | [Live Storefront](https://sovereigncore-gateway.onrender.com/catalog)*

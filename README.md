# M.O.N.D.A.Y. & SovereignCore OS (`monday_project`)

[![CI Verification](https://github.com/Toomer1980/monday_project/actions/workflows/ci.yml/badge.svg)](https://github.com/Toomer1980/monday_project/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Autonomous Upkeep](https://img.shields.io/badge/Autonomous_Upkeep-Active-brightgreen.svg)](https://github.com/Toomer1980)

> **Dual Local AI Agent Cores (M.O.N.D.A.Y. & F.R.I.D.A.Y.), Ollama LLM Bridges, Voice/HUD Orchestration, 4D/5D WebGL Shaders & Android Termux Integration.**

Part of the **Oracle Systems / SovereignCore** autonomous engineering portfolio architected by **Thomas Toomer II** (Oxford, NY).

---

## Repository Telemetry

| Metric | Value |
| :--- | :--- |
| **Deduplicated Verified Files** | `725` (`469` Python / `110` PowerShell / `18` Linux-Bash / `108` Web-GLSL / `9` Android-Termux) |
| **Core Stack** | Python 3.11+, PowerShell 5.1, Ollama, PyTorch, OpenAI Whisper, WebGL/GLSL, Android Termux |
| **Security Posture** | Automated pre-commit secret firewall (`.env`, API keys, tokens, and SQLite databases excluded by design) |
| **Quality Gate** | 100% Python AST compile-verified + PowerShell AST verified + GitHub Actions CI |
| **Last Verified Sync** | `2026-12-27 09:00:22 EST` |

## Key Python Modules

- `src/python/action_plan_debug_dryrun.py`
- `src/python/actuator.py`
- `src/python/ai_bridge.py`
- `src/python/ai_reply_triage_ollama.py`
- `src/python/alert_daemon.py`
- `src/python/analyze_state.py`
- `src/python/app.py`
- `src/python/artifact_engine.py`
- `src/python/auto_publish_vault_queue.py`
- `src/python/auto_resolve_gmail.py`
- `src/python/auto_sign.py`
- `src/python/auto_sort_assets.py`
- `src/python/autonomous_broadcast_tracker.py`
- `src/python/autonomous_engine.py`
- `src/python/autonomous_outreach_dispatcher.py`
- `src/python/autonomous_runner.py`
- `src/python/batch_v2_001.py`
- `src/python/batch_v2_002.py`
- `src/python/batch_v2_003.py`
- `src/python/batch_v2_004.py`
- `src/python/batch_v2_005.py`
- `src/python/batch_v2_006.py`
- `src/python/batch_v2_007.py`
- `src/python/batch_v2_008.py`
- `src/python/batch_v2_009.py`
- *...and 444 additional verified Python modules under `src/python/`.*

## PowerShell Automation Scripts

- `scripts/powershell/02_SovereignGit_SelfHeal_Daemon.ps1`
- `scripts/powershell/03_Install_Autonomous_Maintenance.ps1`
- `scripts/powershell/03_Install_Autonomous_Maintenance_v2.ps1`
- `scripts/powershell/03_Install_Autonomous_Maintenance_v3.ps1`
- `scripts/powershell/Build-OracleCatalog-Clean.ps1`
- `scripts/powershell/Build-OracleShowcase.ps1`
- `scripts/powershell/Configure-TalentProfile.ps1`
- `scripts/powershell/Connect-HotmailOneDrive-Rclone.ps1`
- `scripts/powershell/DTS_executor.ps1`
- `scripts/powershell/DTS_install_executor.ps1`
- `scripts/powershell/Deploy_10_Revenue_Streams.ps1`
- `scripts/powershell/Deploy_LeadGen_Promo_Revenue_Engine.ps1`
- `scripts/powershell/Deploy_Omega_AllInOne_Master.ps1`
- `scripts/powershell/Deploy_Phase_31_Living3D.ps1`
- `scripts/powershell/Deploy_Phases_21_to_30.ps1`
- *...and 95 additional PowerShell automation scripts under `scripts/powershell/`.*

## Web, Storefront & 4D/5D Shader Assets

- `web/01_Ketch_Enterprise_Account_Executive_Resume.html`
- `web/02_SentiLink_Account_Executive_Healthcare_Resume.html`
- `web/03_Hightouch_Enterprise_Account_Executive_Midwest_Resume.html`
- `web/04_Pallet_Sales_Engineer_Ocean_Carriers_Industry_Resume.html`
- `web/08_The_Zebra_Senior_Quality_Engineer_Resume.html`
- `web/11th_dimension_live_stage.html`
- `web/Bloc_NYC_Print_Lifestyle_Film_Portfolio.html`
- `web/CESD_NY_Commercial_Print_Digital_Portfolio.html`
- `web/Freebitco.in AutoBot.user.js`
- `web/Freebitco.in_Auto_Faucet.user.js`
- `web/Henderson_Hogan_NY_Theatrical_Portfolio.html`
- `web/INDEX_All_Agency_Portfolios.html`
- `web/Oracle_Revenue_Lead_Command_Center.html`
- `web/Post_Offer_NY_Rehab_Letter.html`
- `web/RotateCookiesPage.html`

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


## SovereignCore Ecosystem

| Repo | Role |
|---|---|
| [sovereigncore](https://github.com/Toomer1980/sovereigncore) | Core platform and architecture |
| [monday_project](https://github.com/Toomer1980/monday_project) | M.O.N.D.A.Y. system |
| [sovereigncore-swarm](https://github.com/Toomer1980/sovereigncore-swarm) | Autonomous worker/supervisor swarm, UCB1 engine |
| [erebus-telemetry](https://github.com/Toomer1980/erebus-telemetry) | Signal telemetry and cross-node observability |
| [sovereigncore-commerce](https://github.com/Toomer1980/sovereigncore-commerce) | Autonomous commerce and media stack |
| [sovereigncore-qa-vault](https://github.com/Toomer1980/sovereigncore-qa-vault) | QA deep-audit harness and disaster-recovery vault |
| [aigis-quant-engine](https://github.com/Toomer1980/aigis-quant-engine) | Quant and wallet automation |
| [oracle-4k-11d](https://github.com/Toomer1980/oracle-4k-11d) | 11D visual suite |
| [codex-drop](https://github.com/Toomer1980/codex-drop) | Fibonacci-capped apparel drops |
| [obsidian-cabal](https://github.com/Toomer1980/obsidian-cabal) | Fractal visual system |
| [mobius-tesseract](https://github.com/Toomer1980/mobius-tesseract) | Hyperdimensional geometry experiments |
| [sovereigncore-tarot](https://github.com/Toomer1980/sovereigncore-tarot) | Daily tarot readings |
| [sovereigncore-docs](https://github.com/Toomer1980/sovereigncore-docs) | Documentation hub |

Store: https://d71auv-1c.myshopify.com — YouTube: https://www.youtube.com/@thomastoomer-n3p

Security: see [SECURITY.md](SECURITY.md). Contributing: see [CONTRIBUTING.md](CONTRIBUTING.md). License: MIT, see [LICENSE](LICENSE).

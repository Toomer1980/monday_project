_NO_WIN_FLAG = getattr(__import__('subprocess'), 'CREATE_NO_WINDOW', 0)
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

COMMANDS = {
    "status": ("modules/termux_hud_cli.py", []),
    "crm": ("modules/b2b_funnel_analytics.py", []),
    "drops": ("modules/codex_daily_drop_scheduler.py", []),
    "arb": ("modules/quant_arb_paper_sim.py", []),
    "backtest": ("modules/quant_strategy_backtester.py", []),
    "yt": ("modules/youtube_analytics_tracker.py", []),
    "backup": ("modules/sovereign_backup_archiver.py", []),
    "brief": ("modules/daily_executive_briefing_443.py", []),
    "rollup": ("modules/weekly_sunday_rollup_443.py", []),
    "audit": ("modules/unattended_readiness_audit.py", []),
    "autoclose": ("modules/b2b_auto_closer_443.py", ["--live"]),
    "yt-audit": ("modules/youtube_self_auditor.py", ["--max-thumbs", "6"]),
    "recover": ("modules/stripe_cart_recovery_443.py", []),
    "printify": ("modules/printify_auto_fulfiller.py", []),
    "orders": ("modules/live_orders_monitor.py", []),
    "syndicate": ("modules/short_syndicator_x_reels.py", ["--publish"]),
    "batch": ("modules/prerender_unattended_batch.py", ["--verify"]),
}


def show_help():
    print("=" * 62)
    print(" M.O.N.D.A.Y. // 1-WORD COMMAND ROUTER (Windows + Termux)")
    print("=" * 62)
    print("  status          -> Live 24/7 Cloud HUD (Stripe, CRM, YT, Arb)")
    print("  crm             -> B2B Vertical Cohort & Funnel Runway Table")
    print("  drops           -> Codex Drop Schedule & Next Auto-Release")
    print("  arb             -> Run Live 3-Exchange Quant Paper-Sim Scan")
    print("  backtest        -> 4-Tier Fee Sensitivity Quant Backtester")
    print("  yt              -> Refresh Live Primary YouTube Analytics")
    print("  sample <Agency> -> Render Custom Branded 1080p 4D VFX Reel")
    print("  backup          -> Create Secret-Free State Backup ZIP Now")
    print("  brief           -> Preview Daily 8AM Executive Briefing")
    print("  rollup          -> Preview Sunday 6PM Weekly Executive Rollup")
    print("  audit           -> Run 60-Day Unattended Survival Audit")
    print("=" * 62)


def main():
    if len(sys.argv) < 2 or sys.argv[1].lower() in ("-h", "--help", "help"):
        show_help()
        return

    cmd = sys.argv[1].lower().strip()
    extra = sys.argv[2:]

    if cmd == "keys":
        subprocess.run(["powershell", "-ExecutionPolicy", "Bypass", "-File", os.path.join(ROOT, "scripts", "Set-ApiKeys.ps1")], cwd=ROOT)
        return

    if cmd == "sample":
        agency = " ".join(extra).strip() or "StudioPreview"
        fp = os.path.join(ROOT, "modules", "render_agency_sample.py")
        subprocess.run([sys.executable, fp, agency, "--res", "1080p", "--sec", "15"], cwd=ROOT, creationflags=_NO_WIN_FLAG)
        return

    if cmd not in COMMANDS:
        print("[UNKNOWN COMMAND] '%s'. Run with 'help' to list commands." % cmd)
        return

    rel, base_args = COMMANDS[cmd]
    fp = os.path.join(ROOT, rel)
    if not os.path.exists(fp):
        print("[MISSING MODULE]", fp)
        return
    subprocess.run([sys.executable, fp, *base_args, *extra], cwd=ROOT, creationflags=_NO_WIN_FLAG)


if __name__ == "__main__":
    main()
import subprocess

def run_all_modules():
    print("====================================================")
    print(" [M.O.N.D.A.Y.] Running Full System Cycle")
    print("====================================================")
    modules = [
        "vitals_logger.py",
        "monday_daemon.py",
        "lead_enrichment_agent.py",
        "stripe_payment_service.py",
        "speech_tactical_analyzer.py",
        "integrity_watchdog.py"
    ]
    for mod in modules:
        print(f"\n--> Executing {mod}...")
        subprocess.run(["python", mod])

if __name__ == '__main__':
    run_all_modules()
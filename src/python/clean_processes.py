import psutil

def purge_duplicates():
    print("[PURGE] Scanning for duplicate Sovereign daemons...")
    targets = ["stripe_webhook_server.py", "alert_daemon.py", "orchestrator.py"]
    seen = set()
    
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            cmdline = " ".join(proc.info['cmdline']) if proc.info['cmdline'] else ""
            for t in targets:
                if t in cmdline:
                    if t in seen:
                        print(f" -> Terminating duplicate process PID {proc.info['pid']} ({t})")
                        proc.kill()
                    else:
                        seen.add(t)
        except Exception:
            pass
    print("[PURGE] Process deduplication complete.")

if __name__ == "__main__":
    purge_duplicates()

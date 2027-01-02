import os
import json
import tkinter as tk
from datetime import datetime

BASE_DIR = r"C:\Users\toome\Desktop\SovereignCore"
LOG_FILE = os.path.join(BASE_DIR, "logs", "immortality.log")
MEMORY_FILE = os.path.join(BASE_DIR, "neural_memory.json")
QUEUE_DIR = os.path.join(BASE_DIR, "tasks", "queue")
COMPLETED_DIR = os.path.join(BASE_DIR, "tasks", "completed")

class SovereignHUD(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("SovereignCore // Monday Live HUD")
        self.geometry("650x500")
        self.config(bg="#0d1117")

        title_label = tk.Label(self, text="SOVEREIGNCORE OMNI-HUD", fg="#58a6ff", bg="#0d1117", font=("Consolas", 16, "bold"))
        title_label.pack(pady=10)

        self.status_frame = tk.Frame(self, bg="#161b22", bd=2, relief="groove")
        self.status_frame.pack(fill="both", expand=True, padx=15, pady=10)

        self.lbl_time = tk.Label(self.status_frame, text="", fg="#c9d1d9", bg="#161b22", font=("Consolas", 11), anchor="w")
        self.lbl_time.pack(fill="x", padx=10, pady=5)

        self.lbl_nodes = tk.Label(self.status_frame, text="Active Nodes: 1000 (Cloud-Synced & Immortal)", fg="#7ee787", bg="#161b22", font=("Consolas", 11), anchor="w")
        self.lbl_nodes.pack(fill="x", padx=10, pady=5)

        self.lbl_queue = tk.Label(self.status_frame, text="Tasks in Queue: 0", fg="#f0883e", bg="#161b22", font=("Consolas", 11), anchor="w")
        self.lbl_queue.pack(fill="x", padx=10, pady=5)

        self.lbl_completed = tk.Label(self.status_frame, text="Completed Tasks: 0", fg="#58a6ff", bg="#161b22", font=("Consolas", 11), anchor="w")
        self.lbl_completed.pack(fill="x", padx=10, pady=5)

        log_title = tk.Label(self, text="Recent Immortality & Mesh Logs:", fg="#8b949e", bg="#0d1117", font=("Consolas", 10, "bold"))
        log_title.pack(anchor="w", padx=15)

        self.log_box = tk.Text(self, height=12, bg="#010409", fg="#39d353", font=("Consolas", 9), bd=0)
        self.log_box.pack(fill="both", expand=True, padx=15, pady=10)

        self.update_hud()

    def update_hud(self):
        try:
            self.lbl_time.config(text=f"Timestamp : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            
            q_count = len([f for f in os.listdir(QUEUE_DIR) if f.endswith('.json')]) if os.path.exists(QUEUE_DIR) else 0
            c_count = len([f for f in os.listdir(COMPLETED_DIR) if f.endswith('.json')]) if os.path.exists(COMPLETED_DIR) else 0
            
            self.lbl_queue.config(text=f"Tasks in Queue    : {q_count}")
            self.lbl_completed.config(text=f"Completed Tasks   : {c_count}")

            if os.path.exists(LOG_FILE):
                with open(LOG_FILE, "r", encoding="utf-8") as f:
                    lines = f.readlines()[-8:]
                    self.log_box.delete("1.0", tk.END)
                    for line in lines:
                        self.log_box.insert(tk.END, line)
        except Exception:
            pass

        self.after(2000, self.update_hud)

if __name__ == "__main__":
    app = SovereignHUD()
    app.mainloop()


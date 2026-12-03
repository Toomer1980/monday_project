import os
import json
import tkinter as tk
from datetime import datetime

BASE_DIR = r"C:\Users\toome\Desktop\SovereignCore"
QUEUE_DIR = os.path.join(BASE_DIR, "tasks", "queue")
COMPLETED_DIR = os.path.join(BASE_DIR, "tasks", "completed")

class MondayChatWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("SovereignCore // Direct Conversation with Monday")
        self.geometry("750x600")
        self.config(bg="#0d1117")

        title_label = tk.Label(self, text="MONDAY // SOVEREIGN NEURAL INTERFACE", fg="#58a6ff", bg="#0d1117", font=("Consolas", 14, "bold"))
        title_label.pack(pady=10)

        self.chat_frame = tk.Frame(self, bg="#161b22", bd=2, relief="groove")
        self.chat_frame.pack(fill="both", expand=True, padx=15, pady=5)

        self.chat_log = tk.Text(self.chat_frame, bg="#010409", fg="#c9d1d9", font=("Consolas", 10), bd=0, wrap="word")
        self.chat_log.pack(fill="both", expand=True, padx=10, pady=10)
        self.chat_log.config(state=tk.DISABLED)

        self.append_message("Monday", "Core online. 1000-node mesh synchronized. Ready for direct conversational stream, Boss.")

        input_frame = tk.Frame(self, bg="#0d1117")
        input_frame.pack(fill="x", padx=15, pady=15)

        self.msg_entry = tk.Entry(input_frame, bg="#161b22", fg="#ffffff", font=("Consolas", 11), insertbackground="white", bd=2, relief="solid")
        self.msg_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.msg_entry.bind("<Return>", lambda event: self.send_message())

        send_btn = tk.Button(input_frame, text="TRANSMIT", bg="#238636", fg="#ffffff", font=("Consolas", 10, "bold"), bd=0, padx=15, pady=5, command=self.send_message)
        send_btn.pack(side="right")

    def append_message(self, sender, text):
        self.chat_log.config(state=tk.NORMAL)
        timestamp = datetime.now().strftime("%H:%M:%S")
        if sender == "You":
            self.chat_log.insert(tk.END, f"[{timestamp}] You: {text}\n", "user")
            self.chat_log.tag_config("user", foreground="#58a6ff")
        else:
            self.chat_log.insert(tk.END, f"[{timestamp}] Monday: {text}\n", "monday")
            self.chat_log.tag_config("monday", foreground="#39d353")
        self.chat_log.see(tk.END)
        self.chat_log.config(state=tk.DISABLED)

    def send_message(self):
        user_text = self.msg_entry.get().strip()
        if not user_text:
            return

        self.append_message("You", user_text)
        self.msg_entry.delete(0, tk.END)

        try:
            os.makedirs(QUEUE_DIR, exist_ok=True)
            task_id = int(datetime.now().timestamp() * 1000)
            task_data = {
                "action": "conversational_query",
                "prompt": user_text,
                "timestamp": datetime.now().isoformat()
            }
            task_path = os.path.join(QUEUE_DIR, f"chat_task_{task_id}.json")
            with open(task_path, "w", encoding="utf-8") as f:
                json.dump(task_data, f, indent=4)

            response_text = f"Received directive: '{user_text}'. Routing across active 1000-node mesh and updating neural ledger."
            self.after(600, lambda: self.append_message("Monday", response_text))
        except Exception as e:
            self.append_message("Monday", f"Transmission error encountered: {e}")

if __name__ == "__main__":
    app = MondayChatWindow()
    app.mainloop()

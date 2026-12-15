import os
import json
import threading
import tkinter as tk
from datetime import datetime
import pyttsx3
import speech_recognition as sr
from google import genai

BASE_DIR = r"C:\Users\toome\Desktop\SovereignCore"
CONFIG_FILE = os.path.join(BASE_DIR, "config.json")
MEMORY_FILE = os.path.join(BASE_DIR, "neural_memory.json")
QUEUE_DIR = os.path.join(BASE_DIR, "tasks", "queue")
COMPLETED_DIR = os.path.join(BASE_DIR, "tasks", "completed")

class VoiceEngine:
    def __init__(self):
        try:
            self.tts = pyttsx3.init()
            # Load config settings if available
            rate = 175
            if os.path.exists(CONFIG_FILE):
                with open(CONFIG_FILE, "r", encoding="utf-8-sig") as f:
                    cfg = json.load(f)
                    rate = cfg.get("voice_rate", 175)
            self.tts.setProperty('rate', rate)
            self.tts.setProperty('volume', 1.0)
        except Exception:
            self.tts = None

    def speak(self, text):
        if self.tts:
            def _run():
                try:
                    self.tts.say(text)
                    self.tts.runAndWait()
                except Exception:
                    pass
            threading.Thread(target=_run, daemon=True).start()

class PersistentNeuralLedger:
    def __init__(self):
        self.memory_path = MEMORY_FILE

    def log_memory(self, role, content):
        memory_entry = {
            "timestamp": datetime.now().isoformat(),
            "role": role,
            "content": content
        }
        vault = {"ledger": []}
        if os.path.exists(self.memory_path):
            try:
                with open(self.memory_path, "r", encoding="utf-8-sig") as f:
                    vault = json.load(f)
            except json.JSONDecodeError:
                pass
        vault["ledger"].append(memory_entry)
        with open(self.memory_path, "w", encoding="utf-8-sig") as f:
            json.dump(vault, f, indent=4)

class MondayLiveNeuralChat(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("SovereignCore // Monday Fully Connected Neural Interface")
        self.geometry("850x650")
        self.config(bg="#0d1117")

        self.voice = VoiceEngine()
        self.ledger = PersistentNeuralLedger()
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()

        # Load API key from config.json
        self.ai_client = None
        self.ai_active = False
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8-sig") as f:
                    cfg = json.load(f)
                    key = cfg.get("gemini_api_key", "").strip()
                    if key and key != "":
                        self.ai_client = genai.Client(api_key=key)
                        self.ai_active = True
            except Exception as e:
                print(f"API Client Init Error: {e}")

        # Title Header
        title_label = tk.Label(self, text="MONDAY // FULLY CONNECTED NEURAL MESH", fg="#58a6ff", bg="#0d1117", font=("Consolas", 14, "bold"))
        title_label.pack(pady=10)

        # Conversation Log Area
        chat_frame = tk.Frame(self, bg="#161b22", bd=2, relief="groove")
        chat_frame.pack(fill="both", expand=True, padx=15, pady=5)

        self.chat_log = tk.Text(chat_frame, bg="#010409", fg="#c9d1d9", font=("Consolas", 10), bd=0, wrap="word")
        self.chat_log.pack(fill="both", expand=True, padx=10, pady=10)
        self.chat_log.config(state=tk.DISABLED)

        status_text = "Connected to live AI brain and persistent memory ledger." if self.ai_active else "Running in localized offline mesh mode (No valid API key detected)."
        self.append_message("Monday", status_text)
        self.voice.speak("Monday core online.")

        # Input & Control Frame
        input_frame = tk.Frame(self, bg="#0d1117")
        input_frame.pack(fill="x", padx=15, pady=15)

        self.msg_entry = tk.Entry(input_frame, bg="#161b22", fg="#ffffff", font=("Consolas", 11), insertbackground="white", bd=2, relief="solid")
        self.msg_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.msg_entry.bind("<Return>", lambda event: self.send_message())

        mic_btn = tk.Button(input_frame, text="VOICE INPUT", bg="#1f6feb", fg="#ffffff", font=("Consolas", 10, "bold"), bd=0, padx=12, pady=5, command=self.listen_speech)
        mic_btn.pack(side="left", padx=(0, 10))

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

    def listen_speech(self):
        def _listen():
            try:
                self.append_message("Monday", "Accessing microphone...")
                # Check available microphones
                mic_list = sr.Microphone.list_microphone_names()
                if not mic_list:
                    raise Exception("No recording devices detected by PyAudio.")
                
                with self.microphone as source:
                    self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                    audio = self.recognizer.listen(source, timeout=6, phrase_time_limit=6)
                
                text = self.recognizer.recognize_google(audio)
                self.msg_entry.delete(0, tk.END)
                self.msg_entry.insert(0, text)
                self.send_message()
            except Exception as e:
                err_msg = f"Mic error: {e}. Check Windows Microphone Privacy Settings."
                self.append_message("Monday", err_msg)
                self.voice.speak("Microphone capture failed.")
        threading.Thread(target=_listen, daemon=True).start()

    def send_message(self):
        user_text = self.msg_entry.get().strip()
        if not user_text:
            return

        self.append_message("You", user_text)
        self.msg_entry.delete(0, tk.END)
        self.ledger.log_memory("user", user_text)

        def _process_ai():
            try:
                response_text = ""
                if self.ai_active and self.ai_client:
                    response = self.ai_client.models.generate_content(
                        model='gemini-2.5-flash',
                        contents=f"You are Monday, an advanced localized personal AI assistant serving your user. Respond intelligently, concisely, and directly to this prompt: {user_text}"
                    )
                    response_text = response.text.strip()
                else:
                    response_text = f"Processed locally via background mesh: '{user_text}'. (Provide a valid API key in config.json for full cloud AI reasoning)."

                self.ledger.log_memory("monday", response_text)
                self.after(0, lambda: [self.append_message("Monday", response_text), self.voice.speak(response_text)])
            except Exception as e:
                err_msg = f"Neural processing error: {e}"
                self.after(0, lambda: [self.append_message("Monday", err_msg), self.voice.speak(err_msg)])

        threading.Thread(target=_process_ai, daemon=True).start()

if __name__ == "__main__":
    app = MondayLiveNeuralChat()
    app.mainloop()


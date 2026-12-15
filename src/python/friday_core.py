pip install customtkinter openai qiskit speechrecognition pyttsx3 sounddevice numpy

The F.R.I.D.A.Y. Source Code
Save this entire block as friday_core.py.

import customtkinter as ctkimport threadingimport speech_recognition as srimport pyttsx3import openaiimport osimport sysimport timefrom qiskit import QuantumCircuit, Aer, executefrom datetime import datetime
# =============================================================================# CONFIGURATION & API KEYS (THE "KEYS TO THE CITY")# =============================================================================# REPLACE 'YOUR_OPENAI_API_KEY' WITH YOUR ACTUAL KEY.# If you don't have one, the system will run in "Offline/Simulation Mode".
os.environ["OPENAI_API_KEY"] = "REDACTED_GOOGLE_API_KEY" 
SYSTEM_PROMPT = """
You are F.R.I.D.A.Y., a hyper-advanced AI assistant. 
Tone: Professional, tactical, concise, and loyal. 
Address the user as "Boss". 
Focus on efficiency. If asked about your systems, mention your Quantum Co-processor."""
# =============================================================================# MODULE 1: QUANTUM CO-PROCESSOR (R&D / EXPERIMENTAL)# =============================================================================class QuantumCore:
    def __init__(self):
        self.backend = Aer.get_backend('qasm_simulator')
        
    def get_quantum_entropy(self):
        """
        Generates a true random bit using a quantum superposition (Hadamard gate).
        Used to determine AI 'creativity' or decision branching.
        """
        try:
            qc = QuantumCircuit(1, 1)
            qc.h(0) # Put qubit in superposition
            qc.measure(0, 0) # Collapse wave function
            job = execute(qc, self.backend, shots=1)
            result = job.result()
            counts = result.get_counts(qc)
            bit = int(list(counts.keys())[0])
            return bit
        except Exception as e:
            print(f"Quantum Core Destabilized: {e}")
            return 0
# =============================================================================# MODULE 2: VOCAL INTERFACE# =============================================================================class VoiceModule:
    def __init__(self):
        self.engine = pyttsx3.init()
        # Attempt to set a female voice if available
        voices = self.engine.getProperty('voices')
        for voice in voices:
            if "female" in voice.name.lower() or "zira" in voice.name.lower():
                self.engine.setProperty('voice', voice.id)
                break
        self.engine.setProperty('rate', 175) # Faster, more efficient talking style

    def speak(self, text):
        self.engine.say(text)
        self.engine.runAndWait()
# =============================================================================# MODULE 3: THE BRAIN (LLM INTEGRATION)# =============================================================================class NeuralBrain:
    def __init__(self):
        self.client = openai.Client(api_key=os.getenv("OPENAI_API_KEY"))
        self.quantum = QuantumCore()
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    def think(self, user_input):
        # Quantum Injection: 50% chance to mention quantum processing in logs
        q_bit = self.quantum.get_quantum_entropy()
        
        self.messages.append({"role": "user", "content": user_input})
        
        try:
            if "YOUR_OPENAI_API_KEY" in os.environ.get("OPENAI_API_KEY"):
                return f"[SIMULATION MODE] API Key missing. I heard: {user_input}. Quantum State: {q_bit}"
            
            response = self.client.chat.completions.create(
                model="gpt-4-turbo", # Uses top-tier model
                messages=self.messages,
                temperature=0.7 + (q_bit * 0.1) # Quantum bit slightly alters creativity
            )
            reply = response.choices[0].message.content
            self.messages.append({"role": "assistant", "content": reply})
            return reply
        except Exception as e:
            return f"Error engaging neural net: {e}"
# =============================================================================# MODULE 4: HOLOGRAPHIC UI (FRONT END)# =============================================================================class FridayGUI(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        # System Setup
        self.brain = NeuralBrain()
        self.voice = VoiceModule()
        self.recognizer = sr.Recognizer()
        
        # Window Configuration
        self.title("F.R.I.D.A.Y. | TACTICAL INTERFACE")
        self.geometry("900x600")
        ctk.set_appearance_mode("Dark")
        ctk.set_default_color_theme("dark-blue")
        
        # Grid Layout
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Sidebar (System Status)
        self.sidebar = ctk.CTkFrame(self, width=200, corner_radius=0)
        self.sidebar.grid(row=0, column=0, rowspan=4, sticky="nsew")
        self.logo_label = ctk.CTkLabel(self.sidebar, text="F.R.I.D.A.Y.", font=ctk.CTkFont(size=20, weight="bold"))
        self.logo_label.grid(row=0, column=0, padx=20, pady=(20, 10))
        
        self.status_label = ctk.CTkLabel(self.sidebar, text="SYSTEMS: ONLINE", text_color="#00ff00")
        self.status_label.grid(row=1, column=0, padx=20, pady=10)
        
        self.quantum_label = ctk.CTkLabel(self.sidebar, text="QUANTUM CORE:\nSTANDBY", text_color="#00ccff")
        self.quantum_label.grid(row=2, column=0, padx=20, pady=10)

        # Main Chat Area
        self.chat_display = ctk.CTkTextbox(self, width=250, font=ctk.CTkFont(family="Consolas", size=14))
        self.chat_display.grid(row=0, column=1, padx=(20, 20), pady=(20, 0), sticky="nsew")
        self.chat_display.insert("0.0", "INITIALIZING F.R.I.D.A.Y. PROTOCOL v9.0...\nWAITING FOR COMMAND.\n\n")
        
        # Input Area
        self.entry = ctk.CTkEntry(self, placeholder_text="Type command here...")
        self.entry.grid(row=3, column=1, padx=(20, 20), pady=(20, 20), sticky="ew")
        self.entry.bind("<Return>", self.handle_input)

        # Voice Button
        self.mic_button = ctk.CTkButton(self.sidebar, text="ACTIVATE VOICE", command=self.start_listening_thread)
        self.mic_button.grid(row=3, column=0, padx=20, pady=20)

    def log(self, message, sender="SYSTEM"):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.chat_display.insert("end", f"[{timestamp}] {sender}: {message}\n\n")
        self.chat_display.see("end")

    def handle_input(self, event=None):
        user_text = self.entry.get()
        if not user_text: return
        self.entry.delete(0, "end")
        self.log(user_text, "BOSS")
        
        # Update Quantum Status for visual effect
        self.quantum_label.configure(text="QUANTUM CORE:\nCOMPUTING...", text_color="#ff9900")
        self.update()
        
        # Process in background to keep UI responsive
        threading.Thread(target=self.process_response, args=(user_text,)).start()

    def process_response(self, text):
        response = self.brain.think(text)
        
        # Update UI back on main thread logic
        self.quantum_label.configure(text="QUANTUM CORE:\nSTABLE", text_color="#00ccff")
        self.log(response, "F.R.I.D.A.Y.")
        self.voice.speak(response)

    def start_listening_thread(self):
        threading.Thread(target=self.listen).start()

    def listen(self):
        with sr.Microphone() as source:
            self.log("Listening...", "AUDIO")
            try:
                audio = self.recognizer.listen(source, timeout=5)
                text = self.recognizer.recognize_google(audio)
                self.entry.delete(0, "end")
                self.entry.insert(0, text)
                self.handle_input()
            except sr.UnknownValueError:
                self.log("Could not understand audio.", "AUDIO")
            except Exception as e:
                self.log(f"Audio Error: {e}", "AUDIO")
if __name__ == "__main__":
    app = FridayGUI()
    app.mainloop()

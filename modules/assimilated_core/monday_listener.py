import os
import sys
import subprocess
import time
import speech_recognition as sr

BASE_DIR = r"C:\Users\toome\Desktop\SovereignCore"
CHAT_SCRIPT = os.path.join(BASE_DIR, "monday_chat.py")

def listen_for_wake_word():
    recognizer = sr.Recognizer()
    microphone = sr.Microphone()

    print("[*] Monday Wake-Word Listener online. Listening for 'Monday'...")
    
    with microphone as source:
        recognizer.adjust_for_ambient_noise(source, duration=1)

    while True:
        try:
            with microphone as source:
                audio = recognizer.listen(source, timeout=5, phrase_time_limit=5)
            
            # Convert captured audio to text
            text = recognizer.recognize_google(audio).lower()
            print(f"[ Heard ] {text}")

            # Check for wake word trigger
            if "monday" in text:
                print("[!] Wake word detected! Launching Monday chat interface...")
                subprocess.Popen([sys.executable, CHAT_SCRIPT], cwd=BASE_DIR)
                time.sleep(5) # Cooldown before listening again
        except sr.WaitTimeoutError:
            continue
        except sr.UnknownValueError:
            continue
        except Exception as e:
            print(f"[ Listener Error ] {e}")
            time.sleep(2)

if __name__ == "__main__":
    try:
        listen_for_wake_word()
    except KeyboardInterrupt:
        print("Wake-word listener shutting down.")

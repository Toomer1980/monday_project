import speech_recognition as sr
import os
import time

def sovereign_voice_listener():
    r = sr.Recognizer()
    WAKE_WORD = "monday"
    # TARGETING ID 1 (REALTEK MICROPHONE ARRAY)
    MIC_INDEX = 1 
    
    print(f"\n--- [!] MONDAY: SOVEREIGN VOICE v11.0 ---")
    print(f"[!] SENSOR: ID {MIC_INDEX} (REALTEK ARRAY)")
    print(f"[!] LISTENING FOR: '{WAKE_WORD}'...")

    try:
        with sr.Microphone(device_index=MIC_INDEX) as source:
            r.adjust_for_ambient_noise(source, duration=1)
            print("[+] SENSORS CALIBRATED. STANDING BY.")
            while True:
                try:
                    audio = r.listen(source, timeout=5, phrase_time_limit=5)
                    phrase = r.recognize_google(audio).lower()
                    if WAKE_WORD in phrase:
                        print("[!] WAKE DETECTED. OPENING CORE.")
                        os.startfile(r"C:\Users\toome\Desktop\SovereignCore")
                except sr.WaitTimeoutError: continue
                except sr.UnknownValueError: continue
    except Exception as e:
        print(f"[!] ERROR: Ensure Mic ID {MIC_INDEX} is enabled in Windows.")

if __name__ == "__main__":
    sovereign_voice_listener()

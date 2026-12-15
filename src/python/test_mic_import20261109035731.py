import speech_recognition as sr

print("[*] Scanning available audio input devices...")
mic_list = sr.Microphone.list_microphone_names()

if not mic_list:
    print("[!] ERROR: No microphones detected by PyAudio.")
else:
    print(f"[+] Found {len(mic_list)} audio device(s):")
    for idx, name in enumerate(mic_list):
        print(f"    [{idx}] {name}")

    print("\n[*] Testing default microphone capture...")
    try:
        r = sr.Recognizer()
        with sr.Microphone() as source:
            r.adjust_for_ambient_noise(source, duration=0.5)
            print("[*] Speak into your microphone now (recording 3 seconds)...")
            audio = r.listen(source, timeout=3, phrase_time_limit=3)
            print("[+] SUCCESS: Audio captured successfully from default device!")
    except Exception as e:
        print(f"[!] CAPTURE FAILED: {e}")
        print("[!] Note: Ensure Windows Privacy & Security -> Microphone is enabled for desktop apps.")

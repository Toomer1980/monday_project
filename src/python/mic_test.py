import speech_recognition as sr

print("--- M.O.N.D.A.Y. SENSORY DIAGNOSTIC ---")
# This will list every audio device Windows is reporting to Python
for index, name in enumerate(sr.Microphone.list_microphone_names()):
    print(f"Device {index}: {name}")

print("\nAttempting to listen to the DEFAULT device...")
r = sr.Recognizer()
try:
    with sr.Microphone() as source:
        print("Listening... say something out loud.")
        audio = r.listen(source, timeout=5)
        print("Audio captured! Decoding...")
        text = r.recognize_google(audio)
        print(f"\nSUCCESS. I heard: '{text}'")
except sr.WaitTimeoutError:
    print("\nFAIL: Timed out. Python heard absolutely nothing. Check your Windows default mic settings.")
except Exception as e:
    print(f"\nERROR: {e}")
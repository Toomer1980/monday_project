import speech_recognition as sr
import subprocess
import state_manager

def speak(text):
    # Uses a high-performance TTS synth to speak responses
    print(f"[MONDAY SPEAKS]: {text}")
    # Integration point for your preferred TTS engine
    subprocess.Popen(['powershell', '-Command', f'Add-Type -AssemblyName System.Speech;  = New-Object System.Speech.Synthesis.SpeechSynthesizer; .Speak("{text}")'])

def listen():
    r = sr.Recognizer()
    with sr.Microphone() as source:
        audio = r.listen(source)
        return r.recognize_google(audio)

if __name__ == '__main__':
    while True:
        # Check Singularity Kernel state for proactive events
        state = state_manager.load_state()
        if state.get('system', {}).get('proactive_proposals'):
            proposal = state['system']['proactive_proposals']
            speak(f"I have detected a market opportunity: {proposal}")
            state['system']['proactive_proposals'] = None # Clear after notification
            state_manager.save_state(state)

import whisper
import sys
import os

def transcribe_audio(audio_path):
    if not os.path.exists(audio_path):
        print(f"[ERROR] Audio path not found: {audio_path}")
        return
    
    # Load lightweight local whisper model for instant command execution
    model = whisper.load_model("base")
    result = model.transcribe(audio_path)
    print(result["text"].strip())

if __name__ == "__main__":
    if len(sys.argv) > 1:
        transcribe_audio(sys.argv[1])
    else:
        print("[ERROR] No audio file specified for transcription.")
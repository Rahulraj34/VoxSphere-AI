import pyttsx3
import sys

class TTSEngine:
    def __init__(self, rate=150, volume=0.9):
        self.enabled = True
        try:
            self.engine = pyttsx3.init()
            self.engine.setProperty('rate', rate)
            self.engine.setProperty('volume', volume)
            # Try to select a female voice if available, otherwise default
            voices = self.engine.getProperty('voices')
            if len(voices) > 1:
                # Often index 1 is female voice, 0 is male voice on Windows
                self.engine.setProperty('voice', voices[1].id)
        except Exception as e:
            print(f"[Warning] Failed to initialize pyttsx3 engine: {e}", file=sys.stderr)
            print("Speech output will be text-only.", file=sys.stderr)
            self.enabled = False

    def speak(self, text):
        if not text:
            return
        print(f"[Speaking] {text}")
        if self.enabled:
            try:
                self.engine.say(text)
                self.engine.runAndWait()
            except Exception as e:
                print(f"[Error] Error speaking: {e}", file=sys.stderr)
        else:
            # Fallback
            pass

_tts_engine = None

def get_tts_engine():
    global _tts_engine
    if _tts_engine is None:
        _tts_engine = TTSEngine()
    return _tts_engine

def speak(text):
    engine = get_tts_engine()
    engine.speak(text)

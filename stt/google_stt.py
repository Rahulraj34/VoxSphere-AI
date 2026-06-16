import speech_recognition as sr
import sys

def listen_and_transcribe():
    recognizer = sr.Recognizer()
    
    # Graceful check for microphone availability
    try:
        microphone = sr.Microphone()
    except Exception as e:
        print(f"[Error] Error initializing microphone: {e}", file=sys.stderr)
        print("Please ensure a microphone is connected and PyAudio is installed correctly.", file=sys.stderr)
        print("Falling back to text input.", file=sys.stderr)
        return input("You (fallback text input): ")

    try:
        with microphone as source:
            print("\n[Listening...] (Speak now)")
            recognizer.adjust_for_ambient_noise(source, duration=0.8)
            audio = recognizer.listen(source, timeout=8, phrase_time_limit=10)
        
        print("[Transcribing...]")
        text = recognizer.recognize_google(audio)
        print(f"You said: {text}")
        return text
    except sr.WaitTimeoutError:
        print("[Timeout] No speech detected.")
        return ""
    except sr.UnknownValueError:
        print("[Error] Could not understand the audio.")
        return ""
    except sr.RequestError as e:
        print(f"[Error] Google STT request error: {e}")
        return ""
    except Exception as e:
        print(f"[Error] Unexpected STT error: {e}")
        return ""

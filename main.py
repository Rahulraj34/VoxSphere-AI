import argparse
import sys

# Reconfigure streams to support emojis on Windows terminals
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

from stt.google_stt import listen_and_transcribe
from agents.text_agent import build_agent
from tts.tts_engine import speak

def run_text_mode():
    print("=" * 60)
    print("LangChain Agent: TEXT MODE ACTIVATED")
    print("Instructions: Type your query and press Enter. Type 'exit' to quit.")
    print("=" * 60)
    
    agent = build_agent()
    
    while True:
        try:
            user_input = input("\nYou: ")
            if not user_input.strip():
                continue
            if user_input.lower() in ["exit", "quit"]:
                print("Goodbye!")
                break
                
            print("Thinking...")
            response = agent.invoke({"input": user_input})
            print(f"\nAgent: {response['output']}")
        except KeyboardInterrupt:
            print("\nExiting... Goodbye!")
            break
        except Exception as e:
            print(f"[Error] Error invoking agent: {e}", file=sys.stderr)

def run_voice_mode():
    print("=" * 60)
    print("LangChain Agent: VOICE MODE ACTIVATED")
    print("Instructions: Speak into your microphone. Say 'exit' or 'quit' to stop.")
    print("=" * 60)
    
    agent = build_agent()
    
    # Initialize speech output
    speak("Voice mode initialized. How can I help you today?")
    
    while True:
        try:
            # Capture speech and transcribe
            text = listen_and_transcribe()
            if not text.strip():
                continue
                
            if text.lower() in ["exit", "quit", "exit.", "quit."]:
                print("Goodbye!")
                speak("Goodbye!")
                break
                
            print("Thinking...")
            response = agent.invoke({"input": text})
            output_text = response['output']
            
            print(f"\nAgent: {output_text}")
            # Output response vocally
            speak(output_text)
            
        except KeyboardInterrupt:
            print("\nExiting... Goodbye!")
            speak("Goodbye!")
            break
        except Exception as e:
            print(f"[Error] Error: {e}", file=sys.stderr)

def run_web_mode():
    print("=" * 60)
    print("LangChain Agent: WEB MODE ACTIVATED")
    print("Starting server on http://127.0.0.1:8000")
    print("=" * 60)
    import uvicorn
    uvicorn.run("server:app", host="127.0.0.1", port=8000, reload=False)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Voice LangChain Agent Runner")
    parser.add_argument(
        "--mode", 
        choices=["text", "voice", "web"], 
        default="text",
        help="Run mode for the agent: 'text', 'voice', or 'web'"
    )
    args = parser.parse_args()
    
    if args.mode == "voice":
        run_voice_mode()
    elif args.mode == "web":
        run_web_mode()
    else:
        run_text_mode()

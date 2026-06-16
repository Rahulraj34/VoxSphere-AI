import os
import sys
import shutil
import uuid
import argparse
import asyncio
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import speech_recognition as sr

# Reconfigure streams to support emojis/UTF-8 on Windows terminals
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

# Import our agent builder
from agents.text_agent import build_agent

# Initialize FastAPI app
app = FastAPI(
    title="VoxSphere AI Backend",
    description="Local speech-to-text and LangChain orchestration API server.",
    version="1.0.0"
)

# Enable CORS for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Instantiate the LangChain Agent Executor
agent_executor = None

@app.on_event("startup")
async def startup_event():
    global agent_executor
    print("[Server] Initializing LangChain ReAct agent...")
    agent_executor = build_agent()
    print("[Server] Agent initialized and ready!")

class ChatMessage(BaseModel):
    message: str

class ChatResponse(BaseModel):
    response: str

@app.post("/api/chat", response_model=ChatResponse)
async def chat_endpoint(payload: ChatMessage):
    global agent_executor
    if not payload.message.strip():
        raise HTTPException(status_code=400, detail="Empty query message.")
    
    try:
        print(f"[Chat API] User: {payload.message}")
        loop = asyncio.get_event_loop()
        # Execute in executor to prevent blocking the async loop
        res = await loop.run_in_executor(
            None,
            lambda: agent_executor.invoke({"input": payload.message})
        )
        response_text = res.get("output", "I was unable to generate a response.")
        print(f"[Chat API] Agent: {response_text}")
        return ChatResponse(response=response_text)
    except Exception as e:
        print(f"[Error] Chat execution failed: {e}", file=sys.stderr)
        raise HTTPException(status_code=500, detail=str(e))

import av

def to_wav(in_path: str, out_path: str, sample_rate: int = 16000) -> None:
    """Convert an arbitrary media file to wav using PyAV."""
    with av.open(in_path) as in_container:
        in_stream = in_container.streams.audio[0]
        with av.open(out_path, 'w', 'wav') as out_container:
            out_stream = out_container.add_stream('pcm_s16le', rate=sample_rate, layout='mono')
            for frame in in_container.decode(in_stream):
                frame.pts = None
                for packet in out_stream.encode(frame):
                    out_container.mux(packet)
            for packet in out_stream.encode(None):
                out_container.mux(packet)

class VoiceResponse(BaseModel):
    transcript: str
    response: str

@app.post("/api/voice", response_model=VoiceResponse)
async def voice_endpoint(file: UploadFile = File(...)):
    global agent_executor
    
    # 1. Create a safe temporary directory inside project workspace
    temp_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "temp_audio")
    os.makedirs(temp_dir, exist_ok=True)
    
    # Generate unique temp filenames for input and output
    temp_id = str(uuid.uuid4())
    temp_filename_in = f"{temp_id}_in.webm"
    temp_filename_out = f"{temp_id}_out.wav"
    temp_file_path_in = os.path.join(temp_dir, temp_filename_in)
    temp_file_path_out = os.path.join(temp_dir, temp_filename_out)
    
    try:
        # 2. Write uploaded audio to local temporary input file
        with open(temp_file_path_in, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        print(f"[Voice API] Audio file received, saved to: {temp_filename_in}")
        
        # Convert to WAV using PyAV
        print("[Voice API] Converting audio to PCM WAV format...")
        to_wav(temp_file_path_in, temp_file_path_out)
        print("[Voice API] Audio conversion completed.")
        
        # 3. Transcribe audio using SpeechRecognition AudioFile reader
        recognizer = sr.Recognizer()
        with sr.AudioFile(temp_file_path_out) as source:
            # Record entire audio
            audio_data = recognizer.record(source)
            
        try:
            print("[Voice API] Transcribing audio file...")
            transcript = recognizer.recognize_google(audio_data)
            print(f"[Voice API] Transcribed: '{transcript}'")
        except sr.UnknownValueError:
            return VoiceResponse(
                transcript="[Audio was unclear]",
                response="I couldn't hear or understand the speech. Please try speaking again."
            )
        except sr.RequestError as e:
            print(f"[Error] Google STT service error: {e}", file=sys.stderr)
            raise HTTPException(status_code=502, detail="Google Speech Recognition service is unreachable.")
            
        if not transcript.strip():
            return VoiceResponse(
                transcript="[Silence]",
                response="No speech detected."
            )
            
        # 4. Route text transcript to our LangChain Agent
        print(f"[Voice API] Invoking agent for transcript: '{transcript}'")
        loop = asyncio.get_event_loop()
        res = await loop.run_in_executor(
            None,
            lambda: agent_executor.invoke({"input": transcript})
        )
        response_text = res.get("output", "I was unable to generate a response.")
        print(f"[Voice API] Response: {response_text}")
        
        return VoiceResponse(transcript=transcript, response=response_text)
        
    except Exception as e:
        print(f"[Error] Voice API failed: {e}", file=sys.stderr)
        raise HTTPException(status_code=500, detail=str(e))
        
    finally:
        # 5. Clean up temporary audio files
        for path, name in [(temp_file_path_in, temp_filename_in), (temp_file_path_out, temp_filename_out)]:
            if os.path.exists(path):
                try:
                    os.remove(path)
                    print(f"[Voice API] Temporary audio file deleted: {name}")
                except Exception as e:
                    print(f"[Warning] Failed to delete temp file {name}: {e}", file=sys.stderr)

# Ensure the static folder exists
static_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
os.makedirs(static_path, exist_ok=True)

# Mount static files at root
app.mount("/", StaticFiles(directory=static_path, html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    import asyncio
    uvicorn.run("server:app", host="127.0.0.1", port=8000, reload=True)

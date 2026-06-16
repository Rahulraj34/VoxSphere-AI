# 🎙️ Local Voice LangChain Agent

A premium, fully offline/local conversational AI assistant powered by **LangChain**, **LangGraph**, **Ollama**, and **LiveKit**. The agent supports standard interactive terminal text input, local microphone/speaker voice mode, and real-time multiplayer audio streaming via a LiveKit server.

---

## 🏗️ Architecture Overview

The assistant's architecture is structured across modular layers, facilitating easy extension or swapping of individual pipeline stages (e.g. replacing the STT engine or adding tools).

```
┌─────────────────────────────────────────────────────────┐
│                     USER INTERFACE                       │
│        (Microphone / LiveKit Room / Text Input)         │
└───────────────┬─────────────────────────────────────────┘
                │
                ▼
┌─────────────────────────────────────────────────────────┐
│            VOICE CAPTURE & STT LAYER                    │
│  ┌──────────────────────────────────────────────────┐  │
│  │  Google Speech Recognition (speech_recognition)  │  │
│  │  OR LiveKit STT Plugin (for live sessions)        │  │
│  └──────────────────┬───────────────────────────────┘  │
└─────────────────────┼───────────────────────────────────┘
                      │  text (transcribed)
                      ▼
┌─────────────────────────────────────────────────────────┐
│             LANGCHAIN AGENT LAYER                       │
│                                                         │
│  ┌─────────────────────────────────────────────────┐   │
│  │           LangGraph Agent (ReAct Loop)           │   │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────────┐  │   │
│  │  │  Router  │→ │  Tools   │→ │ Memory/State │  │   │
│  │  └──────────┘  └──────────┘  └──────────────┘  │   │
│  └─────────────────────────────────────────────────┘   │
└─────────────────────┬───────────────────────────────────┘
                      │  prompt
                      ▼
┌─────────────────────────────────────────────────────────┐
│               OLLAMA LOCAL LLM LAYER                    │
│  ┌──────────────────────────────────────────────────┐  │
│  │   Ollama Server (localhost:11434)                │  │
│  │   Model: mistral / llama3 / gemma2               │  │
│  └──────────────────────────────────────────────────┘  │
└─────────────────────┬───────────────────────────────────┘
                      │  response
                      ▼
┌─────────────────────────────────────────────────────────┐
│              OUTPUT LAYER & TTS                         │
│  Text Response  →  TTS (pyttsx3 / LiveKit TTS plugin)  │
│                 →  Display in terminal/UI               │
└─────────────────────────────────────────────────────────┘
```

---

## 📁 Project Structure

```
voice-langchain-agent/
│
├── main.py                  # CLI Entry point — choose text, voice, or web mode
├── server.py                # FastAPI web server backend
├── config.py                # Model configurations, Ollama URL, LiveKit credentials
├── requirements.txt         # Python package dependencies
│
├── agents/
│   ├── text_agent.py        # LangChain ReAct agent builder (with memory + fallback prompt)
│   ├── voice_agent.py       # LiveKit Agent Worker & Custom LLM adapter
│   └── tools.py             # Custom LangChain tools (calculator, mock search)
│
├── llm/
│   └── ollama_llm.py        # Ollama connection helper for LangChain
│
├── memory/
│   └── conversation_mem.py  # LangChain ConversationBufferMemory configuration
│
├── static/                  # VoxSphere AI frontend assets
│   ├── index.html           # Glassmorphism UI layout
│   ├── index.css            # Styling & pulse/soundwave animations
│   └── index.js             # Media recording, speech synthesis & endpoint fetch
│
├── stt/
│   ├── google_stt.py        # Google Speech Recognition local offline runner
│   └── livekit_stt.py       # LiveKit STT plugin management
│
└── tts/
    └── tts_engine.py        # Local pyttsx3 Text-to-Speech runner (Windows SAPI5)
```

---

## 🚀 Setup & Installation

### 1. Install System Dependencies
This application requires Python, Git, and Ollama installed.

Using **winget** (Windows Package Manager):
```powershell
# Install Python 3.12
winget install --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements

# Install Git
winget install --id Git.Git --accept-source-agreements --accept-package-agreements

# Install Ollama
winget install --id Ollama.Ollama --accept-source-agreements --accept-package-agreements
```
*Note: Make sure to restart your terminal or IDE after installation to load the updated environment PATH.*

### 2. Pull the LLM Model
Ensure the Ollama application is running, and pull your chosen model (defaults to `mistral`):
```bash
ollama pull mistral
```

### 3. Install Python Dependencies
Install all python packages defined in `requirements.txt`:
```bash
pip install -r requirements.txt
```

---

## 🎮 How to Run

The application supports multiple modes of interaction.

### 1. Text Mode (Keyboard Input, Text Response)
Interact with the agent directly in the console:
```bash
python main.py --mode text
```

### 2. Voice Mode (Local Microphone, Speaker Output)
Interact using your physical microphone and speakers. The agent will listen, transcribe, process, and answer vocally using the Windows SAPI5 offline speech engine:
```bash
python main.py --mode voice
```

### 3. Web Mode (VoxSphere AI Interactive Web App)
Run the agent in a premium glassmorphic Single-Page Application (SPA) in your browser:
```bash
python main.py --mode web
```
Then, open your web browser and navigate to:
`http://localhost:8000`

Features:
- Type textual messages in the chat stream panel.
- Click the glowing central VoxSphere, speak into your microphone, click the sphere again to submit, and hear the AI response spoken back out loud by the browser's TTS system.
- Select your preferred TTS voice and adjust volume/mute controls in the dashboard.

### 4. LiveKit Voice Agent Mode (Web-scale Real-time Audio)
Start the LiveKit agent worker to handle clients connecting to a LiveKit server:
```bash
python agents/voice_agent.py start
```
*Note: Ensure your LiveKit server is running and `LIVEKIT_URL`, `LIVEKIT_API_KEY`, and `LIVEKIT_API_SECRET` are configured in your environment.*

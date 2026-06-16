import asyncio
import os
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')
from livekit.agents import AutoSubscribe, JobContext, WorkerOptions, cli, llm
from livekit.agents.voice import Agent
from livekit.plugins import openai, silero

# Ensure current folder is on sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import OLLAMA_API_URL, OLLAMA_MODEL
from agents.text_agent import build_agent
from stt.livekit_stt import get_livekit_stt

# Custom adapter to bridge LangChain ReAct agent into LiveKit LLM interface
class LangChainLLMStream(llm.LLMStream):
    def __init__(self, agent_executor, chat_ctx, *args, **kwargs):
        # Support flexible constructor argument passing to accommodate different livekit-agents versions
        try:
            super().__init__("langchain", chat_ctx=chat_ctx, *args, **kwargs)
        except Exception:
            try:
                super().__init__(*args, **kwargs)
            except Exception:
                pass
        self.agent_executor = agent_executor
        self.chat_ctx = chat_ctx
        self._queue = asyncio.Queue()
        self._task = None

    async def _run(self):
        try:
            # Extract user input from chat history context
            user_msg = ""
            for msg in reversed(self.chat_ctx.messages):
                if msg.role == "user":
                    if isinstance(msg.content, str):
                        user_msg = msg.content
                    elif isinstance(msg.content, list):
                        user_msg = " ".join([item for item in msg.content if isinstance(item, str)])
                    break
            
            if not user_msg:
                user_msg = "Hello"
                
            # Execute LangChain agent blocking call in a separate thread
            loop = asyncio.get_event_loop()
            res = await loop.run_in_executor(
                None,
                lambda: self.agent_executor.invoke({"input": user_msg})
            )
            output = res.get("output", "I could not generate an answer.")
            
            # Format and queue chunk response
            from livekit.agents.llm import ChatChunk, Choice, ChoiceDelta
            chunk = ChatChunk(
                choices=[
                    Choice(
                        delta=ChoiceDelta(role="assistant", content=output),
                        index=0
                    )
                ]
            )
            self._queue.put_nowait(chunk)
        except Exception as e:
            print(f"❌ Error in LangChainLLMStream: {e}", file=sys.stderr)
            from livekit.agents.llm import ChatChunk, Choice, ChoiceDelta
            chunk = ChatChunk(
                choices=[
                    Choice(
                        delta=ChoiceDelta(role="assistant", content=f"Sorry, I ran into an issue: {e}"),
                        index=0
                    )
                ]
            )
            self._queue.put_nowait(chunk)
        finally:
            self._queue.put_nowait(None)

    def __aiter__(self):
        return self

    async def __anext__(self):
        if self._task is None:
            self._task = asyncio.create_task(self._run())
        val = await self._queue.get()
        if val is None:
            raise StopAsyncIteration
        return val

class LangChainLiveKitLLM(llm.LLM):
    def __init__(self, agent_executor):
        super().__init__()
        self.agent_executor = agent_executor

    def chat(self, *, chat_ctx: llm.ChatContext, fnc_ctx=None, temperature=None, n=None, num_ctx=None, **kwargs):
        return LangChainLLMStream(self.agent_executor, chat_ctx)

async def entrypoint(ctx: JobContext):
    print(f"[Connecting] Connecting to room {ctx.room.name}...")
    await ctx.connect(auto_subscribe=AutoSubscribe.AUDIO_ONLY)
    print("[Connected] Connected. Initializing components...")

    # 1. Initialize LangChain Agent ReAct Loop
    langchain_executor = build_agent()
    custom_llm = LangChainLiveKitLLM(langchain_executor)

    # Fallback to direct Ollama LLM if LangChain integration is bypassed
    # custom_llm = openai.LLM(base_url=OLLAMA_API_URL, api_key="ollama", model=OLLAMA_MODEL)

    # 2. Setup VAD
    vad = silero.VAD.load()

    # 3. Setup STT
    stt = get_livekit_stt()
    if stt is None:
        # Default fallback to OpenAI STT (expects OPENAI_API_KEY) or silero-based transcription
        print("[Warning] No custom STT plugin configured. Using OpenAI STT fallback.")
        stt = openai.STT()

    # 4. Setup TTS (using local OpenAI-compatible endpoint or standard TTS)
    tts = openai.TTS()

    # 5. Create Voice Agent
    agent = Agent(
        vad=vad,
        stt=stt,
        llm=custom_llm,
        tts=tts,
        chat_ctx=llm.ChatContext(),
        instructions="You are a helpful voice assistant."
    )

    print("[Pipeline] Starting voice agent pipeline...")
    agent.start(ctx.room, ctx.participant)
    
    # Greet participant
    await agent.say("Hello! I am your voice assistant powered by LangChain and Ollama. How can I help you today?", allow_interruptions=True)

if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint))

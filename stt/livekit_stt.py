import os

def get_livekit_stt():
    """
    Returns a configured LiveKit STT plugin.
    Tries Deepgram if api key is present, otherwise falls back to standard OpenAI STT,
    or returns None (so we can use alternative setups).
    """
    if os.environ.get("DEEPGRAM_API_KEY"):
        try:
            from livekit.plugins import deepgram
            return deepgram.STT()
        except ImportError:
            pass
            
    try:
        from livekit.plugins import openai
        return openai.STT()
    except ImportError:
        pass
        
    return None

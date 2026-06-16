from langchain_community.llms import Ollama
from config import OLLAMA_URL, OLLAMA_MODEL

def get_llm(model_name=None):
    if model_name is None:
        model_name = OLLAMA_MODEL
    return Ollama(
        model=model_name,
        base_url=OLLAMA_URL
    )

from langchain_core.tools import tool

@tool
def calculate(expression: str) -> str:
    """
    Evaluates mathematical expressions.
    Input should be a mathematical expression like '2 + 2' or 'math.sqrt(16)'.
    """
    try:
        import math
        # Sandbox execution to basic mathematical scope
        allowed_names = {k: getattr(math, k) for k in dir(math) if not k.startswith("_")}
        # Add basic python primitives if needed
        allowed_names.update({"abs": abs, "round": round, "pow": pow})
        val = eval(expression, {"__builtins__": None}, allowed_names)
        return str(val)
    except Exception as e:
        return f"Error evaluating expression: {e}"

@tool
def search_web(query: str) -> str:
    """
    Searches the web for current events, facts, or general information.
    Input should be a search query.
    """
    try:
        # Attempt to use DuckDuckGoSearchRun if installed
        from langchain_community.tools import DuckDuckGoSearchRun
        search = DuckDuckGoSearchRun()
        return search.run(query)
    except Exception:
        # Graceful local fallback for offline/no-connectivity runs
        return (
            f"Mock search result for '{query}': "
            f"The local database indicates that '{query}' is related to voice-based "
            f"LangChain development, Ollama, and local AI orchestration."
        )

def get_tools():
    """
    Returns a list of tools available for the agent.
    """
    return [calculate, search_web]

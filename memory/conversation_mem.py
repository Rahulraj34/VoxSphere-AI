from langchain_classic.memory import ConversationBufferMemory

def get_memory():
    """
    Returns a ConversationBufferMemory instance configured for LangChain agents.
    """
    return ConversationBufferMemory(
        memory_key="chat_history",
        return_messages=True
    )

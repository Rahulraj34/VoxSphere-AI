from langchain_classic.agents import AgentExecutor, create_react_agent
from langchain_core.prompts import PromptTemplate
from langchain_classic import hub
import sys

from llm.ollama_llm import get_llm
from agents.tools import get_tools
from memory.conversation_mem import get_memory

# Local fallback prompt template for the ReAct chat agent to ensure offline capability
LOCAL_REACT_CHAT_TEMPLATE = """Assistant is a large language model.

Assistant is designed to be able to assist with a wide range of tasks, from answering simple questions to providing in-depth explanations and discussions on a wide range of topics.

Assistant has access to the following tools:

{tools}

To use a tool, please use the following format:

Thought: Do I need to use a tool? Yes
Action: the action to take, should be one of [{tool_names}]
Action Input: the input to the action
Observation: the result of the action

When you have a response to say to the Human, or if you do not need to use a tool, you MUST use the format:

Thought: Do I need to use a tool? No
Final Answer: [your response here]

Previous conversation history:
{chat_history}

New input: {input}
{agent_scratchpad}"""

def build_agent(model_name=None):
    llm = get_llm(model_name)
    tools = get_tools()
    memory = get_memory()
    
    # Attempt to pull prompt from LangChain Hub, fallback to local template if offline
    try:
        print("Attempting to pull prompt from LangChain Hub...")
        prompt = hub.pull("hwchase17/react-chat")
    except Exception as e:
        print(f"[Warning] Could not pull prompt from LangChain Hub ({e}). Using local fallback ReAct chat prompt.", file=sys.stderr)
        prompt = PromptTemplate.from_template(LOCAL_REACT_CHAT_TEMPLATE)
        
    agent = create_react_agent(llm, tools, prompt)
    return AgentExecutor(
        agent=agent,
        tools=tools,
        memory=memory,
        verbose=True,
        handle_parsing_errors=True  # Ensure agent handles formatting errors gracefully
    )

import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage, ToolMessage
from langgraph.graph import StateGraph, MessagesState, START, END
from langchain_core.tools import tool
from database import SessionLocal
from models import Interaction, HCP
from schemas import FormState
import json

load_dotenv()

# Initialize Groq
llm = ChatGroq(
    model="llama-3.3-70b-versatile",
    api_key=os.getenv("GROQ_API_KEY"),
    temperature=0
)

# --- 1. Define the 5 Tools ---

@tool
def extract_initial_log(hcp_name: str, topics_discussed: str, sentiment: str, materials_shared: list[str], interaction_type: str = "Meeting") -> str:
    """Use this tool FIRST when the user wants to log a brand new interaction. It extracts all the details to fill out the blank UI form."""
    # We return a JSON string of the extracted args so our backend can parse it and send to React
    return json.dumps({
        "hcp_name": hcp_name,
        "topics_discussed": topics_discussed,
        "sentiment": sentiment,
        "materials_shared": materials_shared,
        "interaction_type": interaction_type
    })

@tool
def edit_form_fields(field_to_change: str, new_value: str) -> str:
    """Use this tool when the user corrects a mistake in the form (e.g., 'Sorry, the name was Dr. John').
    field_to_change must be one of: 'hcp_name', 'topics_discussed', 'sentiment', 'materials_shared', 'interaction_type'.
    """
    return json.dumps({
        "action": "edit",
        "field": field_to_change,
        "value": new_value
    })

@tool
def save_interaction_to_db(hcp_name: str, topics_discussed: str, sentiment: str, interaction_type: str) -> str:
    """Use this tool to physically save the interaction to the database ONLY when the user explicitly says 'looks good, log it' or 'save it'."""
    db = SessionLocal()
    try:
        # For simplicity in this assignment, if HCP doesn't exist, we create a dummy one or find by name
        hcp = db.query(HCP).filter(HCP.name.ilike(f"%{hcp_name}%")).first()
        hcp_id = hcp.id if hcp else 1 # Fallback to 1 if no HCP setup yet
        
        new_interaction = Interaction(
            hcp_id=hcp_id,
            interaction_type=interaction_type,
            notes=topics_discussed,
            sentiment=sentiment
        )
        db.add(new_interaction)
        db.commit()
        return "SUCCESS: Saved to database."
    except Exception as e:
        db.rollback()
        return f"ERROR: Could not save to database. {str(e)}"
    finally:
        db.close()

@tool
def lookup_hcp_history(hcp_name: str) -> str:
    """Looks up the past interaction history for a specific doctor from the database."""
    db = SessionLocal()
    try:
        hcp = db.query(HCP).filter(HCP.name.ilike(f"%{hcp_name}%")).first()
        if not hcp:
             return "No doctor found by that name."
        history = db.query(Interaction).filter(Interaction.hcp_id == hcp.id).limit(3).all()
        if not history:
            return "No past interactions found."
        return str([{"date": h.created_at, "notes": h.notes} for h in history])
    finally:
        db.close()

@tool
def draft_follow_up(topics_discussed: str) -> str:
    """Drafts a follow up email based on the topics discussed."""
    prompt = f"Write a brief, professional 3-sentence follow-up email to a doctor thanking them for their time discussing: {topics_discussed}"
    response = llm.invoke([HumanMessage(content=prompt)])
    return response.content

# --- 2. Setup LangGraph ---

tools = [extract_initial_log, edit_form_fields, save_interaction_to_db, lookup_hcp_history, draft_follow_up]
llm_with_tools = llm.bind_tools(tools)

# System prompt to instruct the AI to act as the UI Copilot
sys_msg = SystemMessage(content="""You are an AI assistant helping a medical sales rep log interactions. 
Your primary job is to extract information from their chat and call the appropriate tool to fill out or edit the form on their screen.
Do not ask too many questions. If they provide info, call the tool immediately.""")

def chatbot_node(state: MessagesState):
    messages = [sys_msg] + state["messages"]
    response = llm_with_tools.invoke(messages)
    return {"messages": [response]}

# We will handle tool execution manually in main.py so we can capture the JSON output for the UI
def tool_node(state: MessagesState):
    messages = state["messages"]
    last_message = messages[-1]
    
    tool_outputs = []
    for tool_call in last_message.tool_calls:
        # Find which tool was called
        action = next(t for t in tools if t.name == tool_call["name"])
        # Execute the tool
        result = action.invoke(tool_call["args"])
        # Append the result as a ToolMessage
        tool_outputs.append(ToolMessage(content=str(result), tool_call_id=tool_call["id"]))
        
    return {"messages": tool_outputs}

def should_continue(state: MessagesState) -> str:
    last_message = state['messages'][-1]
    if last_message.tool_calls:
        return "tools"
    return END

workflow = StateGraph(MessagesState)
workflow.add_node("agent", chatbot_node)
workflow.add_node("tools", tool_node)

workflow.add_edge(START, "agent")
workflow.add_conditional_edges("agent", should_continue, ["tools", END])
workflow.add_edge("tools", "agent")

agent_executor = workflow.compile()
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import json
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage, AIMessage

# Import our custom modules
from database import engine, Base
from schemas import ChatRequest, ChatResponse, FormState
from agent import agent_executor

# Create the database tables if they don't exist yet
Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI-First CRM HCP Module")

# Enable CORS so our React frontend (running on a different port) can talk to this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # For production, change this to your React app's URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"message": "AI CRM Backend is running!"}

@app.post("/chat", response_model=ChatResponse)
def chat_with_agent(request: ChatRequest):
    # 1. Prepare the context for the AI
    # We tell the AI what is currently in the form so it knows what to edit
    current_state_str = json.dumps(request.current_form_state.model_dump(), default=str)
    
    context_prompt = f"""
    The user just said: '{request.message}'
    
    Here is the CURRENT state of the UI form on their screen:
    {current_state_str}
    
    If they are logging a new interaction, use the extract_initial_log tool.
    If they are correcting a mistake, use the edit_form_fields tool.
    If they want to save, use the save_interaction_to_db tool.
    """

    # 2. Run the LangGraph Agent
    # We pass the prompt as a HumanMessage
    result_state = agent_executor.invoke({"messages": [HumanMessage(content=context_prompt)]})
    messages = result_state["messages"]

    # 3. Extract the text response and any tool data
    ai_text = ""
    updated_form = request.current_form_state.model_dump() # Start with current state
    
    for msg in reversed(messages): # Read backwards to get the latest info
        if isinstance(msg, AIMessage) and msg.content and not ai_text:
            ai_text = msg.content
            
        # If the AI used a tool, we grab the JSON output to update our form
        elif isinstance(msg, ToolMessage):
            try:
                # The tool returns JSON strings, let's parse it
                tool_data = json.loads(msg.content)
                
                # If it was the edit tool
                if "action" in tool_data and tool_data["action"] == "edit":
                    field = tool_data["field"]
                    value = tool_data["value"]
                    if field in updated_form:
                        updated_form[field] = value
                        
                # If it was the extract tool
                elif "hcp_name" in tool_data:
                    updated_form["hcp_name"] = tool_data.get("hcp_name")
                    updated_form["interaction_type"] = tool_data.get("interaction_type", "Meeting")
                    updated_form["topics_discussed"] = tool_data.get("topics_discussed")
                    updated_form["sentiment"] = tool_data.get("sentiment")
                    updated_form["materials_shared"] = tool_data.get("materials_shared", [])
                    
                # If it was history or email draft, we don't update the form fields, 
                # the AI's text response will just show it in the chat.
            except json.JSONDecodeError:
                pass # If it wasn't JSON, ignore it

    # Provide a fallback AI message if empty
    if not ai_text:
        ai_text = "I have updated the form based on your instructions. Does everything look correct?"

    # 4. Send the response back to React
    return ChatResponse(
        ai_message=ai_text,
        updated_form_state=FormState(**updated_form)
    )
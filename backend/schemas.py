from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

# Represents the visible state of the form on the React frontend
class FormState(BaseModel):
    hcp_name: Optional[str] = None
    interaction_type: Optional[str] = "Meeting"
    date: Optional[str] = None
    time: Optional[str] = None
    topics_discussed: Optional[str] = None
    materials_shared: Optional[List[str]] = []
    sentiment: Optional[str] = None

# What the React app sends to FastAPI when the user types a chat message
class ChatRequest(BaseModel):
    message: str
    current_form_state: FormState # We pass the current UI state so the AI knows what to edit

# What FastAPI sends back to the React app
class ChatResponse(BaseModel):
    ai_message: str # The text to show in the chat bubble
    updated_form_state: FormState # The new data to populate the left form
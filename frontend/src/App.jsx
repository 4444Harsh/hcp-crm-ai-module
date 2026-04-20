import React, { useState, useRef, useEffect } from 'react';
import { useSelector, useDispatch } from 'react-redux';
import axios from 'axios';
import { Bot, Send, User } from 'lucide-react';
import { updateFormState, addUserMessage, addAssistantMessage, setLoading } from './store/crmSlice';
import './App.css';

function App() {
  const dispatch = useDispatch();
  const { formState, chatHistory, isLoading } = useSelector(state => state.crm);
  const [input, setInput] = useState('');
  const chatEndRef = useRef(null);

  // Auto-scroll chat to bottom when new messages arrive
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [chatHistory]);

  const handleSendMessage = async (e) => {
    e.preventDefault();
    if (!input.trim() || isLoading) return;

    const userText = input;
    setInput('');
    dispatch(addUserMessage(userText));

    try {
      // Call our FastAPI backend!
      const response = await axios.post('http://127.0.0.1:8000/chat', {
        message: userText,
        current_form_state: formState
      });

      // Update the Form on the left with the AI's extracted data
      dispatch(updateFormState(response.data.updated_form_state));
      // Add the AI's text response to the chat on the right
      dispatch(addAssistantMessage(response.data.ai_message));
      
    } catch (error) {
      console.error("Error communicating with AI:", error);
      dispatch(addAssistantMessage("Error: Could not reach the backend. Is FastAPI running?"));
      dispatch(setLoading(false));
    }
  };

  return (
    <div className="app-container">
      
      {/* LEFT PANEL: The Read-Only Form (Controlled by AI) */}
      <div className="form-panel">
        <h1 className="form-title">Log HCP Interaction</h1>
        
        <div className="two-col">
          <div className="form-group">
            <label>HCP Name</label>
            <input type="text" className="form-control" value={formState.hcp_name || ''} readOnly placeholder="Waiting for AI..." />
          </div>
          <div className="form-group">
            <label>Interaction Type</label>
            <input type="text" className="form-control" value={formState.interaction_type || ''} readOnly />
          </div>
        </div>

        <div className="two-col">
          <div className="form-group">
            <label>Date</label>
            <input type="text" className="form-control" value={formState.date || new Date().toLocaleDateString()} readOnly />
          </div>
          <div className="form-group">
            <label>Sentiment</label>
            <input type="text" className="form-control" value={formState.sentiment || ''} readOnly placeholder="AI will detect sentiment..." />
          </div>
        </div>

        <div className="form-group">
          <label>Topics Discussed</label>
          <textarea className="form-control" value={formState.topics_discussed || ''} readOnly placeholder="AI will extract topics discussed..."></textarea>
        </div>

        <div className="form-group">
          <label>Materials Shared</label>
          <input type="text" className="form-control" value={formState.materials_shared?.join(', ') || ''} readOnly placeholder="AI will list materials..." />
        </div>
      </div>

      {/* RIGHT PANEL: The AI Copilot Chat */}
      <div className="chat-panel">
        <div className="chat-header">
          <Bot size={24} />
          AI Assistant
        </div>
        
        <div className="chat-history">
          {chatHistory.map((msg, index) => (
            <div key={index} className={`message ${msg.role}`}>
              {msg.text}
            </div>
          ))}
          {isLoading && (
            <div className="message assistant">Thinking...</div>
          )}
          <div ref={chatEndRef} />
        </div>

        <form className="chat-input-area" onSubmit={handleSendMessage}>
          <input 
            type="text" 
            className="chat-input" 
            placeholder="Describe Interaction..." 
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={isLoading}
          />
          <button type="submit" className="send-btn" disabled={isLoading || !input.trim()}>
            <Send size={18} />
          </button>
        </form>
      </div>

    </div>
  );
}

export default App;
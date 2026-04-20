# AI-First CRM HCP Module

This project is an AI-first Customer Relationship Management (CRM) system designed specifically for Life Sciences field representatives to log interactions with Healthcare Professionals (HCPs). 

It features a split-screen UI where users can utilize an AI Copilot to automatically populate and edit a structured interaction form using natural language.

## Tech Stack
* **Frontend:** React, Redux Toolkit, Vite, CSS
* **Backend:** Python, FastAPI, Uvicorn
* **AI Agent:** LangGraph, LangChain
* **LLM:** Groq (llama-3.3-70b-versatile / gemma2-9b-it)
* **Database:** PostgreSQL, SQLAlchemy

## LangGraph Tools Implemented
1. `extract_initial_log`: Parses natural language to fill out the blank HCP interaction form.
2. `edit_form_fields`: Updates specific fields on the UI form if the user corrects a mistake.
3. `save_interaction_to_db`: Physically saves the approved interaction data to the PostgreSQL database.
4. `lookup_hcp_history`: Retrieves past interaction history for a specific doctor.
5. `draft_follow_up`: Drafts a professional follow-up email based on the current discussion topics.

## How to Run Locally

### 1. Database Setup
Ensure you have PostgreSQL installed. Create a database named `hcp_crm_db`.

### 2. Backend Setup
Navigate to the backend folder:
```bash
cd backend
python -m venv venv
venv\Scripts\activate  # On Windows
pip install -r requirements.txt
```
Create a .env file in the backend directory and add your credentials:

Code snippet
```
GROQ_API_KEY="your_groq_api_key"
DATABASE_URL="postgresql://postgres:your_password@localhost:5432/hcp_crm_db"
```
Start the FastAPI server:

```Bash
python -m uvicorn main:app --reload
```

3. Frontend Setup
Open a new terminal and navigate to the frontend folder:


```Bash
cd frontend
npm install
npm run dev
```
Open your browser to the URL provided by Vite (usually http://localhost:5173).
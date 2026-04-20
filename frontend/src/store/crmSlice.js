import { createSlice } from '@reduxjs/toolkit';

const initialState = {
  formState: {
    hcp_name: '',
    interaction_type: 'Meeting',
    date: '',
    time: '',
    topics_discussed: '',
    materials_shared: [],
    sentiment: ''
  },
  chatHistory: [
    { role: 'assistant', text: 'Hello! I am your AI Copilot. Tell me about your interaction with the HCP, and I will automatically populate the form for you.' }
  ],
  isLoading: false // Shows a loading state while AI is thinking
};

const crmSlice = createSlice({
  name: 'crm',
  initialState,
  reducers: {
    updateFormState: (state, action) => {
      // Merges the new AI data with the existing form data
      state.formState = { ...state.formState, ...action.payload };
    },
    addUserMessage: (state, action) => {
      state.chatHistory.push({ role: 'user', text: action.payload });
      state.isLoading = true; // Start loading when user sends a message
    },
    addAssistantMessage: (state, action) => {
      state.chatHistory.push({ role: 'assistant', text: action.payload });
      state.isLoading = false; // Stop loading when AI replies
    },
    setLoading: (state, action) => {
      state.isLoading = action.payload;
    }
  }
});

export const { updateFormState, addUserMessage, addAssistantMessage, setLoading } = crmSlice.actions;
export default crmSlice.reducer;
import { createSlice, nanoid } from "@reduxjs/toolkit";

// Conversation history + request status for the AI Assistant panel.
const initialState = {
  threadId: nanoid(),
  messages: [
    {
      id: nanoid(),
      role: "assistant",
      text:
        'Log interaction details here (e.g., "Met Dr. Smith, discussed Prodo-X ' +
        'efficacy, positive sentiment, shared brochure") or ask for help.',
    },
  ],
  status: "idle", // idle | loading | error
  error: null,
};

const chatSlice = createSlice({
  name: "chat",
  initialState,
  reducers: {
    addUserMessage: (state, action) => {
      state.messages.push({ id: nanoid(), role: "user", text: action.payload });
    },
    addAssistantMessage: (state, action) => {
      state.messages.push({
        id: nanoid(),
        role: "assistant",
        text: action.payload.text,
        toolCalls: action.payload.toolCalls || [],
      });
    },
    setStatus: (state, action) => {
      state.status = action.payload;
    },
    setError: (state, action) => {
      state.status = "error";
      state.error = action.payload;
    },
  },
});

export const { addUserMessage, addAssistantMessage, setStatus, setError } =
  chatSlice.actions;
export default chatSlice.reducer;

import { createSlice } from "@reduxjs/toolkit";

// The Log-Interaction form. This slice is the single source of truth for the
// left panel. It is NOT edited manually by the user — only the AI Assistant
// replaces it (via setForm) using the field values returned by the backend.
const initialState = {
  hcpName: "",
  interactionType: "Meeting",
  date: "",
  time: "",
  attendees: "",
  topicsDiscussed: "",
  materialsShared: [],
  samplesDistributed: [],
  sentiment: "",
  outcomes: "",
  followUpActions: "",
};

const formSlice = createSlice({
  name: "form",
  initialState,
  reducers: {
    // Replace the whole form with the AI-updated version from the backend.
    setForm: (_state, action) => ({ ...initialState, ...action.payload }),
    resetForm: () => initialState,
  },
});

export const { setForm, resetForm } = formSlice.actions;
export default formSlice.reducer;

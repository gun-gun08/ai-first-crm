import { useState, useRef, useEffect } from "react";
import { useDispatch, useSelector } from "react-redux";
import {
  addUserMessage,
  addAssistantMessage,
  setStatus,
  setError,
} from "../store/chatSlice";
import { setForm } from "../store/formSlice";
import { sendChat } from "../api/client";

// The right panel: the AI Assistant chat that controls the form.
export default function ChatPanel() {
  const dispatch = useDispatch();
  const { messages, status, threadId } = useSelector((s) => s.chat);
  const form = useSelector((s) => s.form);
  const [input, setInput] = useState("");
  const scrollRef = useRef(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, status]);

  const submit = async (e) => {
    e.preventDefault();
    const text = input.trim();
    if (!text || status === "loading") return;

    dispatch(addUserMessage(text));
    setInput("");
    dispatch(setStatus("loading"));

    try {
      const data = await sendChat({ message: text, form, threadId });
      // The AI updates the left form here — this is the whole point.
      dispatch(setForm(data.form));
      dispatch(addAssistantMessage({ text: data.reply }));
      dispatch(setStatus("idle"));
    } catch (err) {
      dispatch(addAssistantMessage({ text: `⚠️ ${err.message}` }));
      dispatch(setError(err.message));
    }
  };

  return (
    <section className="panel chat-panel">
      <div className="chat-header">
        <span className="chat-title">🤖 AI Assistant</span>
        <span className="chat-subtitle">Log Interaction details here via chat</span>
      </div>

      <div className="chat-messages" ref={scrollRef}>
        {messages.map((m) => (
          <div key={m.id} className={`bubble ${m.role}`}>
            <div className="bubble-text">{m.text}</div>
          </div>
        ))}
        {status === "loading" && (
          <div className="bubble assistant">
            <div className="bubble-text typing">Thinking…</div>
          </div>
        )}
      </div>

      <form className="chat-input-row" onSubmit={submit}>
        <textarea
          className="chat-input"
          placeholder="Describe Interaction..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) submit(e);
          }}
          rows={2}
        />
        <button className="log-btn" type="submit" disabled={status === "loading"}>
          <span className="log-btn-icon">✎</span>
          <span>Log</span>
        </button>
      </form>
    </section>
  );
}

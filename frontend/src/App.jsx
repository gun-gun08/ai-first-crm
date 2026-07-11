import InteractionForm from "./components/InteractionForm";
import ChatPanel from "./components/ChatPanel";

export default function App() {
  return (
    <div className="app-shell">
      <div className="split">
        <InteractionForm />
        <ChatPanel />
      </div>
    </div>
  );
}

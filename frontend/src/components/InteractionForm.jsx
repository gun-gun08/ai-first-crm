import { useSelector } from "react-redux";

// The left panel. Every field is driven by the Redux `form` slice, which is
// only ever updated by the AI Assistant. Inputs are disabled so the form cannot
// be filled manually — matching the assignment's core rule.
export default function InteractionForm() {
  const form = useSelector((s) => s.form);

  const list = (arr, empty) =>
    arr && arr.length ? arr.join(", ") : empty;

  return (
    <section className="panel form-panel">
      <div className="panel-scroll">
        <h1 className="form-title">Log HCP Interaction</h1>

        <h2 className="section-label">Interaction Details</h2>
        <div className="grid-2">
          <Field label="HCP Name">
            <input
              className="control"
              value={form.hcpName}
              placeholder="Search or select HCP..."
              disabled
              readOnly
            />
          </Field>
          <Field label="Interaction Type">
            <input className="control" value={form.interactionType} disabled readOnly />
          </Field>
          <Field label="Date">
            <input className="control" value={form.date} placeholder="mm/dd/yyyy" disabled readOnly />
          </Field>
          <Field label="Time">
            <input className="control" value={form.time} placeholder="--:-- --" disabled readOnly />
          </Field>
        </div>

        <Field label="Attendees">
          <input
            className="control"
            value={form.attendees}
            placeholder="Enter names or search..."
            disabled
            readOnly
          />
        </Field>

        <Field label="Topics Discussed">
          <textarea
            className="control textarea"
            value={form.topicsDiscussed}
            placeholder="Enter key discussion points..."
            disabled
            readOnly
          />
        </Field>
        <a className="voice-link" href="#" onClick={(e) => e.preventDefault()}>
          🎙 Summarize from Voice Note (Requires Consent)
        </a>

        <h2 className="section-label spaced">Materials Shared / Samples Distributed</h2>
        <h3 className="sub-label">Materials Shared</h3>
        <div className="list-row">
          <span className="muted">{list(form.materialsShared, "No materials added.")}</span>
          <button className="ghost-btn" disabled>🔍 Search/Add</button>
        </div>

        <h3 className="sub-label">Samples Distributed</h3>
        <div className="list-row">
          <span className="muted">{list(form.samplesDistributed, "No samples added.")}</span>
          <button className="ghost-btn" disabled>+ Add Sample</button>
        </div>

        <h2 className="section-label spaced">Observed/Inferred HCP Sentiment</h2>
        <div className="sentiment-row">
          {[
            ["Positive", "😊"],
            ["Neutral", "😐"],
            ["Negative", "🙁"],
          ].map(([value, emoji]) => (
            <label key={value} className="sentiment-option">
              <input type="radio" checked={form.sentiment === value} readOnly disabled />
              <span>{emoji} {value}</span>
            </label>
          ))}
        </div>

        <Field label="Outcomes">
          <textarea
            className="control textarea"
            value={form.outcomes}
            placeholder="Key outcomes or agreements..."
            disabled
            readOnly
          />
        </Field>

        <Field label="Follow-up Actions">
          <textarea
            className="control textarea"
            value={form.followUpActions}
            placeholder="Next steps..."
            disabled
            readOnly
          />
        </Field>

        <p className="ai-note">
          🔒 This form is filled by the AI Assistant — describe your interaction on the right.
        </p>
      </div>
    </section>
  );
}

function Field({ label, children }) {
  return (
    <div className="field">
      <label className="field-label">{label}</label>
      {children}
    </div>
  );
}

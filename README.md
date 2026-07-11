# AI-First CRM — HCP "Log Interaction" Screen

An AI-first CRM module for pharmaceutical field representatives. It is a
**split-screen** app: a structured **Log Interaction** form on the left and an
**AI Assistant** chat on the right. The form is **never filled manually** —
the AI Assistant reads the rep's natural-language messages, calls **LangGraph
tools** backed by an **LLM (Groq)**, and drives every field on the left panel.

![Log Interaction screen](context/img-1.png)

---

## Tech stack (as mandated by the assignment)

| Layer            | Technology                                             |
| ---------------- | ------------------------------------------------------ |
| Frontend         | **React** + **Redux Toolkit** (Vite)                   |
| Backend          | **Python** + **FastAPI**                               |
| AI Agent         | **LangGraph** (ReAct agent + tools)                    |
| LLM              | **Groq** — `llama-3.3-70b-versatile` (see model note below) |
| Database         | **SQLAlchemy** → SQLite by default, **Postgres/MySQL** ready |
| Font             | **Google Inter**                                       |

---

> **⚠️ Model note:** The assignment specified Groq's `gemma2-9b-it`. Groq has
> since **decommissioned** that model — the API now returns
> `400 model_decommissioned` and it cannot be called. This project therefore uses
> **`llama-3.3-70b-versatile`**, which the assignment explicitly lists as an
> acceptable Groq model and which supports the tool calling LangGraph requires.
> Change `GROQ_MODEL` in `.env` if Groq's model lineup changes again.

## Role of the LangGraph agent

The LangGraph agent is the "brain" that sits between the field rep's natural
language and the structured CRM form. It is a **ReAct-style agent** (built with
`create_react_agent`) whose responsibilities are:

- **Understand intent** — decide whether the rep is logging a new interaction,
  correcting an existing one, looking up an HCP, asking for follow-up ideas, or
  saving. It routes to the correct tool without any hard-coded keyword rules.
- **Extract entities** — pull the HCP name, date/time, interaction type, topics,
  sentiment, materials, and samples out of free-form text and normalise them
  (e.g. "today" → an ISO date, "positive" → `Positive`).
- **Own the form state** — a shared `form` object lives in the **agent's graph
  state**; every tool reads and mutates it, so the agent is the single authority
  over what the left panel shows.
- **Maintain conversation memory** — a `MemorySaver` checkpointer keyed by
  `thread_id` lets multi-turn corrections ("actually, the name was…") build on
  the previous turn.
- **Respond conversationally** — after a tool runs, the agent writes a friendly
  confirmation that names the fields it changed and proposes the next step.

## The 5 LangGraph tools

The LLM decides which tool to call from the rep's message. Each tool mutates a
shared `form` object held in the LangGraph **agent state**; the API returns the
updated form, and Redux re-renders the left panel.

| # | Tool               | What it does |
| - | ------------------ | ------------ |
| 1 | **`log_interaction`** | Extracts entities (HCP, date, sentiment, topics, materials, samples…) from a natural summary and **populates** the form. |
| 2 | **`edit_interaction`** | Updates **only** the specific fields the rep corrects ("actually the name was Dr. John and sentiment was negative"), leaving the rest untouched. |
| 3 | **`search_hcp`** | Searches the **HCP directory in the database** by name; auto-selects on a single match or lists options to disambiguate. |
| 4 | **`suggest_follow_up`** | Calls the **LLM inside the tool** to generate concrete follow-up actions from the current interaction and writes them into the Follow-up Actions field. |
| 5 | **`save_interaction`** | Validates and **persists** the completed interaction to the database, returning a record ID. |

Tool implementations: [`backend/app/agent/tools.py`](backend/app/agent/tools.py)
· Agent/graph: [`backend/app/agent/graph.py`](backend/app/agent/graph.py)

---

## How the AI controls the form (data flow)

```
User types in chat ─▶ POST /api/chat { message, form, thread_id }
        │
        ▼
  LangGraph ReAct agent (Groq LLM)
        │  picks & calls tool(s)
        ▼
  Tool mutates `form` in agent state (Command update)
        │
        ▼
  API returns { reply, form, tool_calls }
        │
        ▼
  Redux `setForm(form)` ─▶ left panel re-renders
```

The frontend sends the **current form** with every message, so `edit_interaction`
and `save_interaction` always operate on what the rep currently sees. Conversation
memory is kept per `thread_id` via a LangGraph `MemorySaver` checkpointer.

### API contract

`POST /api/chat`

```jsonc
// request
{ "message": "Today I met Dr. Smith…", "form": { /* current form state */ }, "thread_id": "abc" }

// response
{ "reply": "✅ Interaction logged…", "form": { /* updated form */ }, "tool_calls": ["log_interaction"] }
```

`GET /api/health` → `{ "status": "ok", "model": "llama-3.3-70b-versatile" }`

> `tool_calls` is returned for transparency/debugging; the UI does not display it.

---

## Running the project

### 1. Backend (FastAPI + LangGraph)

```bash
cd backend
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# edit .env and set GROQ_API_KEY (get a free key at https://console.groq.com/keys)

uvicorn app.main:app --reload --port 8000
```

- Health check: <http://localhost:8000/api/health>
- The HCP directory + tables are auto-created and seeded on startup.
- **Database:** defaults to a local SQLite file (`hcp_crm.db`). To use the
  mandated Postgres/MySQL, set `DATABASE_URL` in `.env`, e.g.
  `postgresql+psycopg2://user:pass@localhost:5432/hcp_crm`
  (install the matching driver, e.g. `psycopg2-binary` or `pymysql`).

### 2. Frontend (React + Redux)

```bash
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>. The Vite dev server proxies `/api` to the backend
on port 8000.

---

## Try it

Type these into the AI Assistant on the right:

1. **Log:** `Today I met with Dr. Smith and discussed Product X efficacy. The sentiment was positive and I shared the brochures.`
   → fills HCP name, today's date, sentiment = Positive, materials = Brochures.
2. **Edit:** `Sorry, the name was actually Dr. John and the sentiment was negative.`
   → only HCP name → Dr. John and sentiment → Negative change.
3. **Search HCP:** `Find an HCP named Emily.`
4. **Suggest follow-up:** `Suggest some follow-up actions for this interaction.`
5. **Save:** `Save this interaction.`

The HCP directory is seeded on startup, so `search_hcp` has data to match against:
Dr. John Smith, Dr. John Doe, Dr. Emily Carter, Dr. Raj Patel, Dr. Sarah Lee,
Dr. Michael Brown, Dr. Ananya Rao, Dr. David Wilson. (Searching "John" returns
two matches so the assistant asks you to disambiguate.)

---

## Project structure

```
backend/
  app/
    main.py            # FastAPI app + /api/chat endpoint
    config.py          # env settings (Groq key, model, DB URL)
    database.py        # SQLAlchemy engine/session
    models.py          # HCP + Interaction ORM
    schemas.py         # Pydantic request/response
    seed.py            # seeds the HCP directory
    agent/
      state.py         # AgentState + empty form
      tools.py         # the 5 LangGraph tools
      graph.py         # create_react_agent(Groq, tools)
  requirements.txt
  .env.example
frontend/
  src/
    store/             # Redux Toolkit: formSlice, chatSlice, store
    api/client.js      # calls /api/chat
    components/        # InteractionForm (left) + ChatPanel (right)
    App.jsx, main.jsx, index.css
  package.json, vite.config.js, index.html
```

---

## Notes

- **No manual form entry:** left-panel inputs are disabled by design; the form is
  only ever updated by the AI Assistant via the LangGraph tools.
- **LLM + LangGraph are load-bearing:** the tool selection and entity extraction
  are performed by the Groq LLM through the LangGraph agent — nothing is
  hard-coded keyword matching.

"""FastAPI application exposing the AI Assistant chat endpoint.

The frontend sends the user's chat message plus the current form state; the
LangGraph agent decides which tool(s) to call, mutates the form in graph state,
and we return the reply text + updated form so the Redux store can re-render the
left panel. This is the mechanism by which "the AI controls the form".
"""

import traceback

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.messages import AIMessage, HumanMessage

from .agent.graph import build_agent
from .agent.state import EMPTY_FORM
from .config import settings
from .schemas import ChatRequest, ChatResponse
from .seed import init_db_and_seed

app = FastAPI(title="AI-First CRM — HCP Log Interaction API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.frontend_origin,
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_agent = None


@app.on_event("startup")
def startup():
    global _agent
    init_db_and_seed()
    _agent = build_agent()


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "model": settings.groq_model,
    }


@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    if not settings.groq_api_key:
        raise HTTPException(
            status_code=500,
            detail="GROQ_API_KEY is not set. Copy .env.example to .env and add your key.",
        )

    incoming_form = {
        **EMPTY_FORM,
        **req.form.model_dump(),
    }

    config = {
        "configurable": {
            "thread_id": req.thread_id
        }
    }

    try:
        result = _agent.invoke(
            {
                "messages": [
                    HumanMessage(content=req.message)
                ],
                "form": incoming_form,
            },
            config=config,
        )

    except Exception as exc:
        print("\n========== AGENT ERROR ==========")
        traceback.print_exc()
        print("=================================\n")

        raise HTTPException(
            status_code=500,
            detail=f"Agent error: {str(exc)}",
        )

    messages = result.get("messages", [])
    reply = ""
    tool_calls = []

    for msg in messages:
        if isinstance(msg, AIMessage):
            if msg.tool_calls:
                for tc in msg.tool_calls:
                    tool_calls.append(tc["name"])

            if isinstance(msg.content, str) and msg.content.strip():
                reply = msg.content.strip()

    if not reply:
        reply = "Done."

    return ChatResponse(
        reply=reply,
        form=result.get("form", incoming_form),
        tool_calls=tool_calls,
    )
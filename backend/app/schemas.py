"""Pydantic request/response schemas for the API."""
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class InteractionForm(BaseModel):
    """The structured Log-Interaction form. Mirrors the Redux form slice."""

    hcpName: str = ""
    interactionType: str = "Meeting"
    date: str = ""
    time: str = ""
    attendees: str = ""
    topicsDiscussed: str = ""
    materialsShared: List[str] = Field(default_factory=list)
    samplesDistributed: List[str] = Field(default_factory=list)
    sentiment: str = ""  # "Positive" | "Neutral" | "Negative" | ""
    outcomes: str = ""
    followUpActions: str = ""


class ChatRequest(BaseModel):
    message: str
    form: InteractionForm = Field(default_factory=InteractionForm)
    thread_id: str = "default"


class ChatResponse(BaseModel):
    reply: str
    form: Dict[str, Any]
    tool_calls: List[str] = Field(default_factory=list)

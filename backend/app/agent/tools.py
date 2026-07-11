"""The five LangGraph tools that drive the Log-Interaction form.

Each tool reads the shared `form` from the graph state (via InjectedState) and
returns a `Command` that (a) writes the updated form back into state and (b)
appends a ToolMessage so the LLM knows what happened. Because the form lives in
graph state, the API layer can read the final form and ship it to the frontend,
which is how the AI "controls the form on the left".

Tools:
  1. log_interaction   -- extract entities from a natural prompt & populate form
  2. edit_interaction  -- update only specific fields, keep the rest
  3. search_hcp        -- search the HCP directory in the DB and select one
  4. suggest_follow_up -- use the LLM to propose follow-up actions
  5. save_interaction  -- validate & persist the interaction to the DB
"""
import json
from typing import Annotated, List, Optional

from langchain_core.messages import ToolMessage
from langchain_core.tools import InjectedToolCallId, tool
from langgraph.prebuilt import InjectedState
from langgraph.types import Command

from ..config import settings
from ..database import SessionLocal
from ..models import HCP, Interaction
from .state import EMPTY_FORM

VALID_SENTIMENTS = {"positive": "Positive", "neutral": "Neutral", "negative": "Negative"}


def _current_form(state: dict) -> dict:
    """Return a mutable copy of the form from state, defaulting to empty."""
    form = state.get("form") or {}
    merged = dict(EMPTY_FORM)
    merged.update(form)
    # ensure list fields are lists
    for key in ("materialsShared", "samplesDistributed"):
        if not isinstance(merged.get(key), list):
            merged[key] = []
    return merged


def _norm_sentiment(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    return VALID_SENTIMENTS.get(value.strip().lower())


def _command(form: dict, message: str, tool_call_id: str) -> Command:
    return Command(
        update={
            "form": form,
            "messages": [ToolMessage(content=message, tool_call_id=tool_call_id)],
        }
    )


# --------------------------------------------------------------------------- #
# Tool 1: Log Interaction
# --------------------------------------------------------------------------- #
@tool
def log_interaction(
    state: Annotated[dict, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId],
    hcp_name: Optional[str] = None,
    interaction_type: Optional[str] = None,
    date: Optional[str] = None,
    time: Optional[str] = None,
    attendees: Optional[str] = None,
    topics_discussed: Optional[str] = None,
    materials_shared: Optional[List[str]] = None,
    samples_distributed: Optional[List[str]] = None,
    sentiment: Optional[str] = None,
    outcomes: Optional[str] = None,
    follow_up_actions: Optional[str] = None,
) -> Command:
    """Populate the Log-Interaction form from a natural-language interaction summary.

    Extract every detail the rep mentions and pass it as arguments. Only pass
    arguments you can infer from the user's message; leave the rest as None.
    - date must be YYYY-MM-DD (use today's date when the rep says "today").
    - time must be HH:MM 24-hour.
    - sentiment must be one of: Positive, Neutral, Negative.
    - materials_shared / samples_distributed are lists of item names.
    """
    form = _current_form(state)
    applied = []

    def set_field(key, value, label):
        if value is not None and value != "":
            form[key] = value
            applied.append(label)

    set_field("hcpName", hcp_name, "HCP name")
    set_field("interactionType", interaction_type, "interaction type")
    set_field("date", date, "date")
    set_field("time", time, "time")
    set_field("attendees", attendees, "attendees")
    set_field("topicsDiscussed", topics_discussed, "topics")
    set_field("outcomes", outcomes, "outcomes")
    set_field("followUpActions", follow_up_actions, "follow-up actions")

    norm = _norm_sentiment(sentiment)
    if norm:
        form["sentiment"] = norm
        applied.append("sentiment")

    if materials_shared:
        form["materialsShared"] = list(dict.fromkeys(materials_shared))
        applied.append("materials shared")
    if samples_distributed:
        form["samplesDistributed"] = list(dict.fromkeys(samples_distributed))
        applied.append("samples distributed")

    if not applied:
        msg = "No fields could be extracted from the message. Ask the rep for more detail."
    else:
        msg = "Interaction logged. Populated fields: " + ", ".join(applied) + "."
    return _command(form, msg, tool_call_id)


# --------------------------------------------------------------------------- #
# Tool 2: Edit Interaction
# --------------------------------------------------------------------------- #
@tool
def edit_interaction(
    state: Annotated[dict, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId],
    hcp_name: Optional[str] = None,
    interaction_type: Optional[str] = None,
    date: Optional[str] = None,
    time: Optional[str] = None,
    attendees: Optional[str] = None,
    topics_discussed: Optional[str] = None,
    materials_shared: Optional[List[str]] = None,
    samples_distributed: Optional[List[str]] = None,
    sentiment: Optional[str] = None,
    outcomes: Optional[str] = None,
    follow_up_actions: Optional[str] = None,
) -> Command:
    """Correct or update only the specific fields the rep asks to change.

    Use this when the form is already filled and the rep says something like
    "actually the name was Dr. John and the sentiment was negative". Pass ONLY
    the fields being changed; everything else is kept intact. List fields
    (materials_shared / samples_distributed) replace the previous list.
    """
    form = _current_form(state)
    changed = []

    def set_field(key, value, label):
        if value is not None:
            form[key] = value
            changed.append(label)

    set_field("hcpName", hcp_name, "HCP name")
    set_field("interactionType", interaction_type, "interaction type")
    set_field("date", date, "date")
    set_field("time", time, "time")
    set_field("attendees", attendees, "attendees")
    set_field("topicsDiscussed", topics_discussed, "topics")
    set_field("outcomes", outcomes, "outcomes")
    set_field("followUpActions", follow_up_actions, "follow-up actions")

    norm = _norm_sentiment(sentiment)
    if norm:
        form["sentiment"] = norm
        changed.append("sentiment")

    if materials_shared is not None:
        form["materialsShared"] = list(dict.fromkeys(materials_shared))
        changed.append("materials shared")
    if samples_distributed is not None:
        form["samplesDistributed"] = list(dict.fromkeys(samples_distributed))
        changed.append("samples distributed")

    if not changed:
        msg = "No fields were changed — specify which field to update."
    else:
        msg = "Updated fields: " + ", ".join(changed) + ". All other fields unchanged."
    return _command(form, msg, tool_call_id)


# --------------------------------------------------------------------------- #
# Tool 3: Search HCP
# --------------------------------------------------------------------------- #
@tool
def search_hcp(
    query: str,
    state: Annotated[dict, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId],
) -> Command:
    """Search the HCP directory in the database by name (partial match allowed).

    If exactly one HCP matches, it is selected into the form's HCP name field.
    If several match, they are listed so the rep can disambiguate.
    """
    form = _current_form(state)
    db = SessionLocal()
    try:
        matches = (
            db.query(HCP)
            .filter(HCP.name.ilike(f"%{query.strip()}%"))
            .order_by(HCP.name)
            .limit(10)
            .all()
        )
    finally:
        db.close()

    if not matches:
        return _command(form, f"No HCP found matching '{query}'.", tool_call_id)

    if len(matches) == 1:
        hcp = matches[0]
        form["hcpName"] = hcp.name
        msg = (
            f"Selected {hcp.name} ({hcp.specialty or 'N/A'}, {hcp.hospital or 'N/A'}) "
            "and set it as the HCP name."
        )
        return _command(form, msg, tool_call_id)

    listed = "; ".join(
        f"{h.name} ({h.specialty or 'N/A'}, {h.hospital or 'N/A'})" for h in matches
    )
    msg = (
        f"Found {len(matches)} matching HCPs: {listed}. "
        "Ask the rep which one, then call search_hcp with the exact name."
    )
    return _command(form, msg, tool_call_id)


# --------------------------------------------------------------------------- #
# Tool 4: Suggest Follow-up (uses the LLM inside the tool)
# --------------------------------------------------------------------------- #
@tool
def suggest_follow_up(
    state: Annotated[dict, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId],
) -> Command:
    """Use the LLM to propose concrete next-step follow-up actions.

    Reads the current interaction context (HCP, topics, sentiment, outcomes)
    and writes a short, actionable follow-up plan into the Follow-up Actions field.
    """
    from langchain_groq import ChatGroq  # imported lazily to avoid import cost at load

    form = _current_form(state)
    context = {
        "hcp": form.get("hcpName"),
        "interactionType": form.get("interactionType"),
        "topics": form.get("topicsDiscussed"),
        "sentiment": form.get("sentiment"),
        "materials": form.get("materialsShared"),
        "samples": form.get("samplesDistributed"),
        "outcomes": form.get("outcomes"),
    }
    llm = ChatGroq(model=settings.groq_model, temperature=0.3, api_key=settings.groq_api_key)
    prompt = (
        "You are a pharmaceutical field-rep assistant. Based on the interaction "
        "context below, propose 2-3 concise, concrete follow-up actions "
        "(e.g. schedule a follow-up meeting, send data, arrange a sample drop). "
        "Return them as a short newline-separated list with no preamble.\n\n"
        f"Context: {json.dumps(context)}"
    )
    suggestion = llm.invoke(prompt).content.strip()
    form["followUpActions"] = suggestion
    msg = "Generated follow-up actions and wrote them into the Follow-up Actions field."
    return _command(form, msg, tool_call_id)


# --------------------------------------------------------------------------- #
# Tool 5: Save Interaction (persist to DB)
# --------------------------------------------------------------------------- #
@tool
def save_interaction(
    state: Annotated[dict, InjectedState],
    tool_call_id: Annotated[str, InjectedToolCallId],
) -> Command:
    """Validate the current form and persist the interaction to the database.

    Requires at least an HCP name. Returns the new interaction's ID on success.
    """
    form = _current_form(state)
    if not form.get("hcpName"):
        return _command(
            form,
            "Cannot save: the HCP name is missing. Ask the rep who the interaction was with.",
            tool_call_id,
        )

    db = SessionLocal()
    try:
        record = Interaction(
            hcp_name=form.get("hcpName"),
            interaction_type=form.get("interactionType"),
            date=form.get("date"),
            sentiment=form.get("sentiment"),
            payload=json.dumps(form),
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        new_id = record.id
    finally:
        db.close()

    msg = f"Interaction saved to the database with ID #{new_id}."
    return _command(form, msg, tool_call_id)


ALL_TOOLS = [
    log_interaction,
    edit_interaction,
    search_hcp,
    suggest_follow_up,
    save_interaction,
]

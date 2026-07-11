"""Agent state schema and the canonical empty form."""
from langgraph.prebuilt.chat_agent_executor import AgentState as BaseAgentState


# The blank form. Kept in sync with schemas.InteractionForm and the Redux slice.
EMPTY_FORM = {
    "hcpName": "",
    "interactionType": "Meeting",
    "date": "",
    "time": "",
    "attendees": "",
    "topicsDiscussed": "",
    "materialsShared": [],
    "samplesDistributed": [],
    "sentiment": "",
    "outcomes": "",
    "followUpActions": "",
}


class AgentState(BaseAgentState):
    """React-agent state extended with the shared `form` the tools mutate."""

    form: dict

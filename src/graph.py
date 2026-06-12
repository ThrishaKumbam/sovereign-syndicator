"""
Main LangGraph StateGraph for The Sovereign Syndicator.

Full graph flow:
  orchestrator → researcher → draft_creator → reviewer
                                  ↑                |
                                  | (retry)        | (pass / max retries)
                                  └────────────────┘
                                                   ↓
                                              human_gate
                                                   ↓ (approved)
  linkedin_publisher → twitter_publisher → discord_publisher → END
"""

from langgraph.graph import StateGraph, END

from src.state import SovereignState
from src.agents.orchestrator import orchestrator
from src.agents.researcher import researcher
from src.agents.draft_creator import draft_creator
from src.agents.reviewer import reviewer
from src.publishers.linkedin_pub import linkedin_publisher
from src.publishers.twitter_pub import twitter_publisher
from src.publishers.discord_pub import discord_publisher
from src.config import MAX_AUDIT_RETRIES


# ── Conditional routing functions ─────────────────────────────────────────────

def reviewer_router(state: SovereignState) -> str:
    """
    After Reviewer: decide whether to retry (draft_creator) or continue (human_gate).
    """
    audit_results = state.get("audit_results", {})
    retry_count = state.get("retry_count", 0)
    max_retries = state.get("max_retries", MAX_AUDIT_RETRIES)
    all_passed = all(r.passed for r in audit_results.values())

    if all_passed:
        print("[Router] All drafts passed — forwarding to human approval gate")
        return "human_gate"

    if retry_count <= max_retries:
        print(f"[Router] Some drafts failed — retry #{retry_count} of {max_retries}")
        return "draft_creator"

    print("[Router] Max retries reached — forwarding to human approval gate with best-effort drafts")
    return "human_gate"


def human_gate_router(state: SovereignState) -> str:
    """
    After human review: publish only if approved, otherwise end.
    In CLI mode human_approved is always True (set by the gate node).
    In Streamlit UI the gate waits for user click.
    """
    if state.get("human_approved", False):
        return "publish"
    return "end"


def platform_router(state: SovereignState) -> list[str]:
    """
    After human approval: decide which publisher nodes to run
    based on target_platforms. Returns list of node names.
    """
    platforms = state.get("target_platforms", [])
    nodes = []
    if "linkedin" in platforms:
        nodes.append("linkedin_publisher")
    if "twitter" in platforms:
        nodes.append("twitter_publisher")
    if "discord" in platforms:
        nodes.append("discord_publisher")
    return nodes if nodes else ["end"]


# ── Human approval gate node ──────────────────────────────────────────────────

def human_gate(state: SovereignState) -> dict:
    """
    HITL gate node.
    In CLI/Studio mode: auto-approves (human_approved = True).
    In Streamlit UI: the gate will wait for user action via st.session_state.
    """
    from langchain_core.messages import AIMessage
    print("[Human Gate] Awaiting human approval (auto-approved in CLI/Studio mode)")
    return {
        "human_approved": True,
        "messages": [AIMessage(content="Human Gate: content approved for publishing.")]
    }


# ── Build the graph ───────────────────────────────────────────────────────────

builder = StateGraph(SovereignState)

# Register all nodes
builder.add_node("orchestrator",       orchestrator)
builder.add_node("researcher",         researcher)
builder.add_node("draft_creator",      draft_creator)
builder.add_node("reviewer",           reviewer)
builder.add_node("human_gate",         human_gate)
builder.add_node("linkedin_publisher", linkedin_publisher)
builder.add_node("twitter_publisher",  twitter_publisher)
builder.add_node("discord_publisher",  discord_publisher)

# Linear start: orchestrator → researcher → draft_creator → reviewer
builder.set_entry_point("orchestrator")
builder.add_edge("orchestrator",  "researcher")
builder.add_edge("researcher",    "draft_creator")
builder.add_edge("draft_creator", "reviewer")

# Conditional: reviewer → retry or human_gate
builder.add_conditional_edges(
    "reviewer",
    reviewer_router,
    {
        "draft_creator": "draft_creator",
        "human_gate":    "human_gate",
    }
)

# Conditional: human_gate → publish or end
builder.add_conditional_edges(
    "human_gate",
    human_gate_router,
    {
        "publish": "linkedin_publisher",
        "end":     END,
    }
)

# Sequential publishing: LinkedIn → Twitter → Discord → END
builder.add_edge("linkedin_publisher", "twitter_publisher")
builder.add_edge("twitter_publisher",  "discord_publisher")
builder.add_edge("discord_publisher",  END)

# Compile — LangGraph Studio reads this object
# interrupt_before pauses execution before human_gate so Studio shows
# drafts & audit results and waits for the user to click "Resume".
# NOTE: No custom checkpointer here — LangGraph API provides its own.
graph = builder.compile(interrupt_before=["human_gate"])

"""
Pipeline helper for the Streamlit UI.
Splits the graph into two phases so the HITL gate can sit in between:

  Phase 1: orchestrator → researcher → draft_creator → reviewer (with retry)
  Phase 2: publishers (called after human approval)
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
from src.config import MAX_AUDIT_RETRIES, PERSONA
from langchain_core.messages import HumanMessage


# ── Routing helper (shared logic) ─────────────────────────────────────────────

def _reviewer_router(state: SovereignState) -> str:
    audit_results = state.get("audit_results", {})
    retry_count = state.get("retry_count", 0)
    max_retries = state.get("max_retries", MAX_AUDIT_RETRIES)
    all_passed = all(r.passed for r in audit_results.values())
    if all_passed:
        return "end"
    if retry_count <= max_retries:
        return "draft_creator"
    return "end"


# ── Phase 1 graph (stops before publishers) ───────────────────────────────────

def _build_phase1_graph():
    builder = StateGraph(SovereignState)
    builder.add_node("orchestrator",  orchestrator)
    builder.add_node("researcher",    researcher)
    builder.add_node("draft_creator", draft_creator)
    builder.add_node("reviewer",      reviewer)

    builder.set_entry_point("orchestrator")
    builder.add_edge("orchestrator",  "researcher")
    builder.add_edge("researcher",    "draft_creator")
    builder.add_edge("draft_creator", "reviewer")
    builder.add_conditional_edges(
        "reviewer",
        _reviewer_router,
        {"draft_creator": "draft_creator", "end": END}
    )
    return builder.compile()


phase1_graph = _build_phase1_graph()


# ── Phase 2: individual publisher calls ───────────────────────────────────────

def run_publishers(state: SovereignState) -> dict:
    """
    Run only the publisher nodes sequentially.
    Called from Streamlit after human approves.
    Returns the updated publish_results dict.
    """
    platforms = state.get("target_platforms", [])
    publish_results = {}

    if "linkedin" in platforms:
        result = linkedin_publisher(state)
        publish_results.update(result.get("publish_results", {}))

    if "twitter" in platforms:
        # Pass updated state so twitter_publisher sees linkedin result
        updated = {**state, "publish_results": publish_results}
        result = twitter_publisher(updated)
        publish_results.update(result.get("publish_results", {}))

    if "discord" in platforms:
        updated = {**state, "publish_results": publish_results}
        result = discord_publisher(updated)
        publish_results.update(result.get("publish_results", {}))

    return publish_results


# ── Main entry point for Streamlit ───────────────────────────────────────────

def run_phase1(topic: str, platforms: list[str], persona: str = PERSONA, model: str = "gpt-4o-mini", max_retries: int = MAX_AUDIT_RETRIES) -> SovereignState:
    """
    Run Phase 1: Research → Draft → Review (with self-correction).
    Returns the final state ready for human review.
    """
    initial_state: SovereignState = {
        "topic": topic,
        "persona": persona,
        "target_platforms": platforms,
        "model": model,
        "max_retries": max_retries,
        "raw_research": [],
        "drafts": {},
        "audit_results": {},
        "retry_count": 0,
        "human_approved": False,
        "publish_results": {},
        "messages": [HumanMessage(content=f"Generate thought leadership content about: {topic}")]
    }
    return phase1_graph.invoke(initial_state)

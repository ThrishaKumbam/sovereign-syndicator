"""
Orchestrator — central router that manages task delegation.
Stub version: passes state through and decides the next node.
"""

from src.state import SovereignState
from langchain_core.messages import AIMessage


def orchestrator(state: SovereignState) -> dict:
    """
    Central supervisor node.
    In the stub: simply logs and passes state through.
    In future steps: will route to specific agents based on task progress.
    """
    print("[Orchestrator] Routing pipeline...")
    return {
        "messages": [AIMessage(content="Orchestrator: pipeline started, delegating to Researcher.")]
    }

"""
CLI entry point for The Sovereign Syndicator.
Use this to quickly test the graph from the terminal.

Usage:
    .venv\\Scripts\\python.exe main.py
"""

import sys
import io
# Force UTF-8 output so GPT-generated emojis display correctly on Windows
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from src.config import validate_required_keys, PERSONA
from src.graph import graph
from langchain_core.messages import HumanMessage


def run(topic: str, platforms: list[str]) -> None:
    print("=" * 60)
    print("  The Sovereign Syndicator")
    print("=" * 60)
    print(f"  Topic     : {topic}")
    print(f"  Persona   : {PERSONA}")
    print(f"  Platforms : {', '.join(platforms)}")
    print("=" * 60)
    print()

    # Build the initial state
    initial_state = {
        "topic": topic,
        "persona": PERSONA,
        "target_platforms": platforms,
        "raw_research": [],
        "drafts": {},
        "audit_results": {},
        "retry_count": 0,
        "human_approved": False,
        "publish_results": {},
        "messages": [HumanMessage(content=f"Generate thought leadership content about: {topic}")]
    }

    # CLI needs its own checkpointer (LangGraph Studio provides one automatically).
    from langgraph.checkpoint.memory import MemorySaver
    cli_graph = graph.copy()  # won't work — need to recompile
    
    # Recompile with a checkpointer for CLI usage
    memory = MemorySaver()
    from src.graph import builder
    cli_graph = builder.compile(checkpointer=memory, interrupt_before=["human_gate"])

    config = {"configurable": {"thread_id": "cli-run-1"}}

    # Phase 1: runs orchestrator → researcher → draft_creator → reviewer, then pauses
    print("[CLI] Running pipeline (will pause at human approval gate)...")
    cli_graph.invoke(initial_state, config=config)

    # Auto-approve: resume past the human_gate interrupt
    print("[CLI] Auto-approving — resuming past human gate...")
    final_state = cli_graph.invoke(None, config=config)

    # Print results
    print()
    print("=" * 60)
    print("  RESULTS")
    print("=" * 60)

    research = final_state.get("raw_research", [])
    print(f"\n[Researcher] {len(research)} articles found:")
    for r in research:
        print(f"  - {r.title} ({r.url})")

    drafts = final_state.get("drafts", {})
    print(f"\n[Draft Creator] {len(drafts)} drafts generated:")
    for platform, draft in drafts.items():
        print(f"\n  {'='*50}")
        print(f"  PLATFORM: {platform.upper()}")
        print(f"  {'='*50}")
        if platform == "twitter":
            tweets = draft.metadata.get("thread_tweets", [])
            for tweet in tweets:
                print(f"  {tweet}")
        elif platform == "discord":
            print(f"  Title     : {draft.metadata.get('title', '')}")
            print(f"  Body preview: {draft.content[:300]}...")
        else:
            print(f"  {draft.content}")

    audits = final_state.get("audit_results", {})
    print(f"\n[Reviewer] {len(audits)} audits completed:")
    for platform, audit in audits.items():
        status = "PASSED" if audit.passed else "FAILED"
        print(f"  {platform}: {status}")
        if not audit.passed and audit.issues:
            for issue in audit.issues[:2]:   # Show first 2 issues only
                print(f"    -> {issue[:100]}")

    pub_results = final_state.get("publish_results", {})
    if pub_results:
        print(f"\n[Publishers] {len(pub_results)} platforms published:")
        for platform, result in pub_results.items():
            tag  = "[MOCK]" if result.mock else "[LIVE]"
            tick = "OK" if result.success else "FAIL"
            print(f"  {platform}: {tick} {tag} — {result.post_url or result.error}")

    msgs = final_state.get("messages", [])
    print(f"\n[Messages] {len(msgs)} messages logged")
    print()
    print("=" * 60)
    print("  Graph run complete!")
    print("=" * 60)


if __name__ == "__main__":
    validate_required_keys()
    run(
        topic="Large Language Models and their impact on software engineering",
        platforms=["linkedin", "twitter", "discord"]
    )

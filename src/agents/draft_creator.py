"""
Draft Creator — generates platform-specific content from research.
Step 6: Real implementation using GPT-4o-mini via langchain-openai.
"""

from langchain_openai import ChatOpenAI
from langchain_core.messages import AIMessage, SystemMessage, HumanMessage

from src.state import SovereignState, PlatformDraft, ResearchResult
from src.config import OPENAI_API_KEY, LLM_MODEL
from src.utils.prompts import (
    LINKEDIN_SYSTEM, LINKEDIN_HUMAN,
    TWITTER_SYSTEM,  TWITTER_HUMAN,
    DISCORD_SYSTEM,  DISCORD_HUMAN,
)
from src.utils.formatters import format_linkedin, format_twitter_thread, format_discord


def _get_llm(model: str) -> ChatOpenAI:
    return ChatOpenAI(
        model=model,
        api_key=OPENAI_API_KEY,
        temperature=0.7,
        max_tokens=1500,
    )


def _build_research_summary(research: list[ResearchResult]) -> str:
    """Format research results into a concise block for the prompt."""
    lines = []
    for i, r in enumerate(research, start=1):
        lines.append(f"{i}. {r.title}")
        lines.append(f"   URL: {r.url}")
        lines.append(f"   Summary: {r.summary}")
        lines.append("")
    return "\n".join(lines).strip()


def _generate(system_prompt: str, human_prompt: str, llm: ChatOpenAI) -> str:
    """Call GPT and return the raw text response."""
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=human_prompt),
    ]
    response = llm.invoke(messages)
    return response.content.strip()


def draft_creator(state: SovereignState) -> dict:
    """
    Draft Creator agent.
    For each selected platform, calls GPT-4o-mini with platform-specific
    prompts, then applies formatter to enforce constraints.
    On retry runs, injects Reviewer feedback into the prompt.
    """
    topic = state["topic"]
    platforms = state.get("target_platforms", ["linkedin", "twitter", "discord"])
    research = state.get("raw_research", [])
    audit_results = state.get("audit_results", {})   # populated on retry runs
    retry_count = state.get("retry_count", 0)
    model = state.get("model", "gpt-4o-mini")
    
    llm = _get_llm(model)

    if retry_count > 0:
        print(f"[Draft Creator] RETRY #{retry_count} — applying Reviewer feedback")

    print(f"[Draft Creator] Generating drafts for: {platforms}")

    research_summary = _build_research_summary(research)
    drafts: dict[str, PlatformDraft] = {}

    def _human_prompt_with_feedback(base_prompt: str, platform: str) -> str:
        """Append reviewer feedback to the prompt on retry runs."""
        audit = audit_results.get(platform)
        if audit and not audit.passed and audit.feedback:
            return (
                base_prompt
                + f"\n\nREVIEWER FEEDBACK (fix these issues in your revision):\n{audit.feedback}"
            )
        return base_prompt

    # ── LinkedIn ──────────────────────────────────────────────────────────────
    if "linkedin" in platforms:
        print("[Draft Creator]   Generating LinkedIn post...")
        raw = _generate(
            system_prompt=LINKEDIN_SYSTEM,
            human_prompt=_human_prompt_with_feedback(
                LINKEDIN_HUMAN.format(topic=topic, research_summary=research_summary),
                "linkedin"
            ),
            llm=llm
        )
        drafts["linkedin"] = format_linkedin(raw)
        char_count = drafts["linkedin"].metadata.get("char_count", 0)
        print(f"[Draft Creator]   LinkedIn done ({char_count} chars)")

    # ── Twitter/X ─────────────────────────────────────────────────────────────
    if "twitter" in platforms:
        print("[Draft Creator]   Generating Twitter thread...")
        raw = _generate(
            system_prompt=TWITTER_SYSTEM,
            human_prompt=_human_prompt_with_feedback(
                TWITTER_HUMAN.format(topic=topic, research_summary=research_summary),
                "twitter"
            ),
            llm=llm
        )
        drafts["twitter"] = format_twitter_thread(raw)
        tweet_count = drafts["twitter"].metadata.get("tweet_count", 0)
        print(f"[Draft Creator]   Twitter done ({tweet_count} tweets)")

    # ── Discord ───────────────────────────────────────────────────────────────
    if "discord" in platforms:
        print("[Draft Creator]   Generating Discord message...")
        raw = _generate(
            system_prompt=DISCORD_SYSTEM,
            human_prompt=_human_prompt_with_feedback(
                DISCORD_HUMAN.format(topic=topic, research_summary=research_summary),
                "discord"
            ),
            llm=llm
        )
        drafts["discord"] = format_discord(raw, topic)
        channel = drafts["discord"].metadata.get("channel", "general")
        print(f"[Draft Creator]   Discord done (channel: {channel})")

    print(f"[Draft Creator] All {len(drafts)} drafts generated")

    return {
        "drafts": drafts,
        "messages": [
            AIMessage(
                content=f"Draft Creator: generated drafts for {list(drafts.keys())}."
            )
        ],
    }

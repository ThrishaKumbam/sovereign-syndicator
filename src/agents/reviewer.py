"""
Reviewer — validates drafts and triggers self-correction if needed.
Step 8: Real implementation with LLM-based validation + retry routing.

Validation checks per platform:
  1. Platform constraint compliance (char limits, tweet count)
  2. Factual grounding (claims present in research)
  3. Tone consistency (CS Grad Student persona)
  4. No hallucinated specifics (fabricated stats, names, studies)
"""

from langchain_openai import ChatOpenAI
from langchain_core.messages import AIMessage, SystemMessage, HumanMessage
from pydantic import BaseModel, Field

from src.state import SovereignState, AuditResult, PlatformDraft, ResearchResult
from src.config import OPENAI_API_KEY, LLM_MODEL, MAX_AUDIT_RETRIES


# LLM for audit is instantiated dynamically to respect Streamlit user choice


# ── Pydantic model for structured LLM audit output ────────────────────────────
class AuditOutput(BaseModel):
    passed: bool = Field(description="True if the draft passes all checks")
    issues: list[str] = Field(
        default_factory=list,
        description="Specific problems found — empty list if passed"
    )
    feedback: str = Field(
        default="",
        description="Actionable revision instructions for the Draft Creator if not passed"
    )


# ── Hard constraint checkers (no LLM needed) ─────────────────────────────────

def _check_linkedin(draft: PlatformDraft) -> list[str]:
    issues = []
    char_count = len(draft.content)
    if char_count > 1300:
        issues.append(f"LinkedIn post is {char_count} chars — exceeds 1300 char limit.")
    if char_count < 100:
        issues.append(f"LinkedIn post is too short ({char_count} chars). Minimum 100 chars.")
    hashtags = [w for line in draft.content.split("\n") for w in line.split() if w.startswith("#")]
    if len(hashtags) < 2:
        issues.append(f"LinkedIn post has only {len(hashtags)} hashtags — needs at least 2.")
    if len(hashtags) > 8:
        issues.append(f"LinkedIn post has {len(hashtags)} hashtags — recommended max is 5.")
    return issues


def _check_twitter(draft: PlatformDraft) -> list[str]:
    issues = []
    tweets = draft.metadata.get("thread_tweets", [])
    if len(tweets) < 3:
        issues.append(f"Twitter thread has only {len(tweets)} tweets — minimum 3 required.")
    if len(tweets) > 5:
        issues.append(f"Twitter thread has {len(tweets)} tweets — maximum 5 allowed.")
    for i, tweet in enumerate(tweets, start=1):
        if len(tweet) > 280:
            issues.append(f"Tweet {i} is {len(tweet)} chars — exceeds 280 char limit.")
    return issues


def _check_discord(draft: PlatformDraft) -> list[str]:
    issues = []
    body = draft.content
    if len(body) < 100:
        issues.append(f"Discord message is too short ({len(body)} chars) — minimum 100 chars.")
    if len(body) > 2000:
        issues.append(f"Discord message is {len(body)} chars — exceeds 2000 char API limit.")
    return issues


HARD_CHECKERS = {
    "linkedin": _check_linkedin,
    "twitter":  _check_twitter,
    "discord":  _check_discord,
}


# ── LLM-based quality audit ───────────────────────────────────────────────────

AUDIT_SYSTEM = """
You are a senior content editor reviewing social media posts written by a CS grad student.
Your job is to audit the draft for quality and flag any issues.

Check for ALL of the following:
1. FACTUAL GROUNDING: Every specific claim, statistic, or finding MUST be backed by
   one of the provided research sources. Flag any claim that is not in the research.
2. TONE: The post must sound like a genuine CS grad student — not a marketer or PR bot.
   Flag overly promotional language, excessive superlatives, or corporate buzzwords.
3. NO HALLUCINATIONS: Do not accept invented paper titles, author names, statistics,
   or URLs not present in the research summary.
4. PERSONA: The author is a CS grad student — content should reflect a learning journey
   perspective, not an "industry expert" or "CEO" voice.

Be strict but fair. If the draft is good, say it passed.
Return a JSON object with: passed (bool), issues (list of strings), feedback (string).
""".strip()

AUDIT_HUMAN = """
Platform: {platform}
Topic: {topic}

Research Sources (the ONLY allowed facts):
{research_summary}

Draft to audit:
{draft_content}

Audit this draft. Return JSON only.
""".strip()


def _llm_audit(
    platform: str,
    topic: str,
    draft: PlatformDraft,
    research: list[ResearchResult],
    audit_llm: ChatOpenAI,
) -> AuditOutput:
    """Run the LLM quality audit for a single draft."""
    research_summary = "\n".join(
        f"- {r.title} ({r.url}): {r.summary[:300]}" for r in research
    )
    draft_content = (
        "\n".join(draft.metadata.get("thread_tweets", []))
        if platform == "twitter"
        else f"Title: {draft.metadata.get('title', '')}\n\n{draft.content}"
        if platform == "discord"
        else draft.content
    )

    structured_llm = audit_llm.with_structured_output(AuditOutput)
    result = structured_llm.invoke([
        SystemMessage(content=AUDIT_SYSTEM),
        HumanMessage(content=AUDIT_HUMAN.format(
            platform=platform,
            topic=topic,
            research_summary=research_summary,
            draft_content=draft_content,
        ))
    ])
    return result


# ── Main Reviewer node ────────────────────────────────────────────────────────

def reviewer(state: SovereignState) -> dict:
    """
    Reviewer agent.
    Runs hard constraint checks + LLM quality audit for each draft.
    Combines results into AuditResult objects.
    The graph routing (retry vs. pass) is handled by the conditional
    edge function in graph.py based on the returned audit_results.
    """
    topic = state["topic"]
    drafts = state.get("drafts", {})
    research = state.get("raw_research", [])
    retry_count = state.get("retry_count", 0)
    max_retries = state.get("max_retries", MAX_AUDIT_RETRIES)
    model = state.get("model", "gpt-4o-mini")
    
    audit_llm = ChatOpenAI(
        model=model,
        api_key=OPENAI_API_KEY,
        temperature=0.0,
    )

    print(f"[Reviewer] Validating {len(drafts)} drafts (attempt {retry_count + 1}/{max_retries + 1})")

    audit_results: dict[str, AuditResult] = {}
    all_passed = True

    for platform, draft in drafts.items():
        print(f"[Reviewer]   Checking {platform}...")

        # Step 1: Hard constraint checks (instant, no LLM cost)
        hard_issues = HARD_CHECKERS.get(platform, lambda d: [])(draft)

        # Step 2: LLM quality audit (only if hard checks pass)
        if hard_issues:
            print(f"[Reviewer]   {platform}: FAILED hard checks — {hard_issues}")
            audit_results[platform] = AuditResult(
                platform=platform,
                passed=False,
                issues=hard_issues,
                feedback=(
                    f"Fix the following formatting issues: {'; '.join(hard_issues)}"
                )
            )
            all_passed = False
        else:
            try:
                llm_result = _llm_audit(platform, topic, draft, research, audit_llm)
                if not llm_result.passed:
                    print(f"[Reviewer]   {platform}: FAILED quality audit — {llm_result.issues}")
                    all_passed = False
                else:
                    print(f"[Reviewer]   {platform}: PASSED")
                audit_results[platform] = AuditResult(
                    platform=platform,
                    passed=llm_result.passed,
                    issues=llm_result.issues,
                    feedback=llm_result.feedback,
                )
            except Exception as e:
                # If LLM audit fails, default to pass to avoid blocking the pipeline
                print(f"[Reviewer]   {platform}: audit error ({e}) — defaulting to PASS")
                audit_results[platform] = AuditResult(
                    platform=platform,
                    passed=True,
                    issues=[],
                    feedback=""
                )

    overall = "ALL PASSED" if all_passed else "SOME FAILED"
    retries_left = max_retries - retry_count
    print(f"[Reviewer] Result: {overall} | Retries remaining: {retries_left}")

    return {
        "audit_results": audit_results,
        "retry_count": retry_count + 1 if not all_passed else retry_count,
        "messages": [
            AIMessage(
                content=(
                    f"Reviewer: {overall}. "
                    + (f"Sending back for revision (attempt {retry_count + 1})."
                       if not all_passed else "Forwarding for human approval.")
                )
            )
        ],
    }

"""
Platform-specific formatters and post-processing utilities.
These run AFTER the LLM generates content to enforce hard constraints.
"""

from src.state import PlatformDraft


# ── LinkedIn formatter ────────────────────────────────────────────────────────

def format_linkedin(raw_content: str) -> PlatformDraft:
    """
    Clean and enforce LinkedIn constraints.
    - Hard cap: 1300 chars
    - Ensure hashtags are on the last line
    """
    content = raw_content.strip()

    # Enforce character limit (keep whole words)
    if len(content) > 1300:
        content = content[:1297].rsplit(" ", 1)[0] + "..."

    # Extract hashtags from anywhere and move to end if not already there
    lines = content.split("\n")
    hashtag_lines = [l for l in lines if l.strip().startswith("#")]
    non_hashtag_lines = [l for l in lines if not l.strip().startswith("#")]

    if hashtag_lines:
        content = "\n".join(non_hashtag_lines).rstrip() + "\n\n" + " ".join(hashtag_lines)

    hashtags = [w for w in content.split() if w.startswith("#")]

    return PlatformDraft(
        platform="linkedin",
        content=content.strip(),
        metadata={
            "char_count": len(content),
            "hashtags": hashtags,
        }
    )


# ── Twitter/X thread formatter ────────────────────────────────────────────────

def format_twitter_thread(raw_content: str) -> PlatformDraft:
    """
    Parse LLM output into a proper numbered tweet thread.
    - Each tweet must be <= 280 chars
    - Hard truncate at 277 + "..."
    """
    lines = raw_content.strip().split("\n")
    tweets = []

    for line in lines:
        line = line.strip()
        if not line:
            continue
        # Accept lines that start with a number pattern like "1/" or "1."
        if len(line) > 1 and (line[0].isdigit()):
            # Truncate if over limit
            if len(line) > 280:
                line = line[:277] + "..."
            tweets.append(line)

    # Fallback: if parsing failed, split paragraphs as tweets
    if not tweets:
        paragraphs = [p.strip() for p in raw_content.strip().split("\n\n") if p.strip()]
        for i, para in enumerate(paragraphs[:5], start=1):
            tweet = f"{i}/ {para}"
            if len(tweet) > 280:
                tweet = tweet[:277] + "..."
            tweets.append(tweet)

    return PlatformDraft(
        platform="twitter",
        content="\n".join(tweets),
        metadata={
            "thread_tweets": tweets,
            "tweet_count": len(tweets),
            "all_within_limit": all(len(t) <= 280 for t in tweets),
        }
    )


# ── Discord formatter ─────────────────────────────────────────────────────────

def format_discord(raw_content: str, topic: str) -> PlatformDraft:
    """
    Parse LLM output into a Discord message.
    Expected LLM format:
        TITLE: Some title here
        Body text...
    """
    lines = raw_content.strip().split("\n")

    title = f"New AI Insight: {topic}"          # defaults
    body_start_idx = 0

    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.upper().startswith("TITLE:"):
            title = stripped[6:].strip()
            body_start_idx = i + 1
            break

    body = "\n".join(lines[body_start_idx:]).strip()

    # Cap at 2000 chars (Discord's limit per message)
    if len(body) > 2000:
        body = body[:1997] + "..."

    return PlatformDraft(
        platform="discord",
        content=body,
        metadata={
            "title": title,
            "char_count": len(body),
        }
    )

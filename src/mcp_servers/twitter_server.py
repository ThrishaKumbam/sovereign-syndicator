"""
X (Twitter) MCP Server wrapper.
Mock mode: simulates posting a thread, returns fake tweet IDs.
Real mode: auto-activates when TWITTER_API_KEY is set in .env.
"""

import time
import uuid
import requests
from requests_oauthlib import OAuth1
from src.config import (
    TWITTER_API_KEY, TWITTER_API_SECRET,
    TWITTER_ACCESS_TOKEN, TWITTER_ACCESS_SECRET,
    is_twitter_configured,
)


# ── Real publisher ────────────────────────────────────────────────────────────

def _real_publish_thread(tweets: list[str]) -> dict:
    """Post a thread to X via API v2. Each tweet replies to the previous."""
    auth = OAuth1(
        TWITTER_API_KEY, TWITTER_API_SECRET,
        TWITTER_ACCESS_TOKEN, TWITTER_ACCESS_SECRET,
    )
    url = "https://api.twitter.com/2/tweets"
    tweet_ids = []
    reply_to_id = None

    for tweet_text in tweets:
        payload = {"text": tweet_text}
        if reply_to_id:
            payload["reply"] = {"in_reply_to_tweet_id": reply_to_id}

        response = requests.post(url, auth=auth, json=payload, timeout=15)
        try:
            response.raise_for_status()
        except requests.exceptions.HTTPError as exc:
            raise RuntimeError(
                f"Twitter API error {response.status_code}: {response.text}"
            ) from exc

        tweet_id = response.json()["data"]["id"]
        tweet_ids.append(tweet_id)
        reply_to_id = tweet_id
        time.sleep(0.5)   # Avoid rate limits between tweets

    return {
        "success": True,
        "tweet_ids": tweet_ids,
        "thread_url": f"https://twitter.com/i/web/status/{tweet_ids[0]}",
        "tweet_count": len(tweet_ids),
        "mock": False,
    }


# ── Public interface ──────────────────────────────────────────────────────────

def publish_twitter_thread(tweets: list[str]) -> dict:
    """
    Publish a tweet thread to X.
    Falls back to mock mode if API keys are not configured.
    """
    # Enforce 280 char limit per tweet before sending
    safe_tweets = []
    for t in tweets:
        safe_tweets.append(t[:277] + "..." if len(t) > 280 else t)

    if not is_twitter_configured():
        print("[Twitter Server] No API keys — using MOCK mode")
        fake_ids = [str(uuid.uuid4())[:8] for _ in safe_tweets]
        return {
            "success": True,
            "tweet_ids": fake_ids,
            "thread_url": f"https://twitter.com/i/web/status/mock_{fake_ids[0]}",
            "tweet_count": len(safe_tweets),
            "mock": True,
        }

    print("[Twitter Server] Using REAL API")
    return _real_publish_thread(safe_tweets)

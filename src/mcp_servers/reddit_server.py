"""
Reddit MCP Server wrapper.
Mock mode: simulates submitting a post, returns fake URL.
Real mode: auto-activates when REDDIT_CLIENT_ID is set in .env.
"""

import time
import uuid
import requests
from src.config import (
    REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET,
    REDDIT_USERNAME, REDDIT_PASSWORD,
    is_reddit_configured,
)


# ── Real publisher ────────────────────────────────────────────────────────────

def _get_reddit_token() -> str:
    """Obtain a Reddit OAuth2 access token via password grant."""
    auth = requests.auth.HTTPBasicAuth(REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET)
    data = {
        "grant_type": "password",
        "username": REDDIT_USERNAME,
        "password": REDDIT_PASSWORD,
    }
    headers = {"User-Agent": "SovereignSyndicator/1.0"}
    response = requests.post(
        "https://www.reddit.com/api/v1/access_token",
        auth=auth, data=data, headers=headers, timeout=15
    )
    response.raise_for_status()
    return response.json()["access_token"]


def _real_submit(subreddit: str, title: str, body: str) -> dict:
    """Submit a self-post to Reddit via the OAuth API."""
    token = _get_reddit_token()
    headers = {
        "Authorization": f"bearer {token}",
        "User-Agent": "SovereignSyndicator/1.0",
    }
    payload = {
        "sr": subreddit,
        "kind": "self",
        "title": title,
        "text": body,
        "nsfw": False,
        "spoiler": False,
    }
    response = requests.post(
        "https://oauth.reddit.com/api/submit",
        headers=headers, data=payload, timeout=15
    )
    response.raise_for_status()
    data = response.json()
    post_url = data.get("jquery", [[]])[10][3][0] if "jquery" in data else ""
    return {
        "success": True,
        "post_url": post_url or f"https://www.reddit.com/r/{subreddit}/",
        "subreddit": subreddit,
        "mock": False,
    }


# ── Public interface ──────────────────────────────────────────────────────────

def publish_reddit(subreddit: str, title: str, body: str) -> dict:
    """
    Submit a post to Reddit.
    Raises ValueError if API keys are not configured.
    """
    if not is_reddit_configured():
        raise ValueError("Reddit credentials are not set in .env")
        
    print(f"[Reddit Server] Using REAL API → r/{subreddit}")
    return _real_submit(subreddit, title, body)

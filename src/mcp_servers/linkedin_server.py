"""
LinkedIn MCP Server wrapper.
Mock mode: simulates posting, returns a fake post URL.
Real mode: auto-activates when LINKEDIN_ACCESS_TOKEN is set in .env.
"""

import json
import time
import uuid
import requests
from src.config import LINKEDIN_ACCESS_TOKEN, is_linkedin_configured


# ── Real publisher ────────────────────────────────────────────────────────────

def _get_author_urn() -> str:
    """Fetch the authenticated user's URN."""
    url = "https://api.linkedin.com/v2/userinfo"
    headers = {
        "Authorization": f"Bearer {LINKEDIN_ACCESS_TOKEN}",
    }
    response = requests.get(url, headers=headers, timeout=10)
    response.raise_for_status()
    user_id = response.json().get("sub")
    return f"urn:li:person:{user_id}"


def _real_publish(content: str, author_urn: str) -> dict:
    """Post to LinkedIn via the UGC Posts REST API (OAuth 2.0)."""
    if not author_urn:
        author_urn = _get_author_urn()

    url = "https://api.linkedin.com/v2/ugcPosts"
    headers = {
        "Authorization": f"Bearer {LINKEDIN_ACCESS_TOKEN}",
        "Content-Type": "application/json",
        "X-Restli-Protocol-Version": "2.0.0",
    }
    payload = {
        "author": author_urn,
        "lifecycleState": "PUBLISHED",
        "specificContent": {
            "com.linkedin.ugc.ShareContent": {
                "shareCommentary": {"text": content},
                "shareMediaCategory": "NONE",
            }
        },
        "visibility": {
            "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
        },
    }
    response = requests.post(url, headers=headers, json=payload, timeout=15)
    response.raise_for_status()
    data = response.json()
    post_id = data.get("id", "unknown")
    return {
        "success": True,
        "post_id": post_id,
        "post_url": f"https://www.linkedin.com/feed/update/{post_id}/",
        "mock": False,
    }


def publish_linkedin(content: str, author_urn: str = "") -> dict:
    """
    Publish a post to LinkedIn.
    Falls back to mock mode if API keys are not configured.
    """
    if not is_linkedin_configured():
        print("[LinkedIn Server] No API keys — using MOCK mode")
        fake_id = str(uuid.uuid4())[:8]
        return {
            "success": True,
            "post_id": f"mock_{fake_id}",
            "post_url": f"https://www.linkedin.com/feed/update/mock_{fake_id}/",
            "mock": True,
        }

    print("[LinkedIn Server] Using REAL API")
    return _real_publish(content, author_urn)

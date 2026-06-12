"""
Discord MCP Server wrapper.
Uses a simple Webhook URL — no OAuth, no app credentials needed.
Real mode: auto-activates when DISCORD_WEBHOOK_URL is set in .env.
"""

import requests
from src.config import DISCORD_WEBHOOK_URL, is_discord_configured


# ── Real publisher ────────────────────────────────────────────────────────────

def _real_post(content: str, username: str = "Sovereign Syndicator") -> dict:
    """Post a message to Discord via Webhook."""
    # Discord has a 2000 char limit per message; split if needed
    chunks = [content[i:i+2000] for i in range(0, len(content), 2000)]

    post_url = f"{DISCORD_WEBHOOK_URL}?wait=true"
    last_response = None

    for chunk in chunks:
        payload = {
            "content": chunk,
            "username": username,
        }
        response = requests.post(post_url, json=payload, timeout=15)
        response.raise_for_status()
        last_response = response.json()

    message_id = last_response.get("id", "")
    channel_id = last_response.get("channel_id", "")
    return {
        "success": True,
        "post_url": f"https://discord.com/channels/@me/{channel_id}/{message_id}" if message_id else DISCORD_WEBHOOK_URL,
        "mock": False,
    }


# ── Public interface ──────────────────────────────────────────────────────────

def publish_discord(content: str, title: str = "") -> dict:
    """
    Post a message to Discord via Webhook.
    Falls back to mock mode if DISCORD_WEBHOOK_URL is not configured.
    """
    if not is_discord_configured():
        print("[Discord Server] No Webhook URL — using MOCK mode")
        return {
            "success": True,
            "post_url": "https://discord.com/channels/mock/mock/mock",
            "mock": True,
        }

    # Prepend a bold title if provided
    full_content = f"**{title}**\n\n{content}" if title else content

    print(f"[Discord Server] Using REAL Webhook API...")
    return _real_post(full_content)

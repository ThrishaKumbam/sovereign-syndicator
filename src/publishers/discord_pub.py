"""
Discord Publisher — graph node that invokes the Discord MCP server.
Posts content to a Discord channel via a configured Webhook URL.
"""

from langchain_core.messages import AIMessage
from src.state import SovereignState, PublishResult
from src.mcp_servers.discord_server import publish_discord


def discord_publisher(state: SovereignState) -> dict:
    """Publish the Discord post via the Discord MCP server."""
    drafts = state.get("drafts", {})
    publish_results = dict(state.get("publish_results", {}))

    draft = drafts.get("discord")
    if not draft:
        print("[Discord Publisher] No Discord draft found — skipping")
        return {}

    title = draft.metadata.get("title", "")
    content = draft.content

    print("[Discord Publisher] Publishing to Discord channel...")
    try:
        result = publish_discord(content=content, title=title)
        publish_results["discord"] = PublishResult(
            platform="discord",
            success=result["success"],
            post_url=result.get("post_url"),
            mock=result.get("mock", True),
        )
        status = "MOCK" if result.get("mock") else "LIVE"
        print(f"[Discord Publisher] Done [{status}] — {result.get('post_url')}")
    except Exception as e:
        print(f"[Discord Publisher] Error: {e}")
        publish_results["discord"] = PublishResult(
            platform="discord",
            success=False,
            error=str(e),
            mock=True,
        )

    return {
        "publish_results": publish_results,
        "messages": [AIMessage(content="Discord Publisher: posted to channel.")],
    }

"""
LinkedIn Publisher — graph node that invokes the LinkedIn MCP server.
"""

from langchain_core.messages import AIMessage
from src.state import SovereignState, PublishResult
from src.mcp_servers.linkedin_server import publish_linkedin


def linkedin_publisher(state: SovereignState) -> dict:
    """Publish the LinkedIn draft via the LinkedIn MCP server."""
    drafts = state.get("drafts", {})
    publish_results = dict(state.get("publish_results", {}))

    draft = drafts.get("linkedin")
    if not draft:
        print("[LinkedIn Publisher] No LinkedIn draft found — skipping")
        return {}

    print("[LinkedIn Publisher] Publishing...")
    try:
        result = publish_linkedin(content=draft.content)
        publish_results["linkedin"] = PublishResult(
            platform="linkedin",
            success=result["success"],
            post_url=result.get("post_url"),
            mock=result.get("mock", True),
        )
        status = "MOCK" if result.get("mock") else "LIVE"
        print(f"[LinkedIn Publisher] Done [{status}] — {result.get('post_url')}")
    except Exception as e:
        print(f"[LinkedIn Publisher] Error: {e}")
        publish_results["linkedin"] = PublishResult(
            platform="linkedin",
            success=False,
            error=str(e),
            mock=True,
        )

    return {
        "publish_results": publish_results,
        "messages": [AIMessage(content=f"LinkedIn Publisher: posted successfully.")],
    }

"""
Twitter Publisher — graph node that invokes the Twitter MCP server.
Posts a multi-tweet thread sequentially.
"""

from langchain_core.messages import AIMessage
from src.state import SovereignState, PublishResult
from src.mcp_servers.twitter_server import publish_twitter_thread


def twitter_publisher(state: SovereignState) -> dict:
    """Publish the Twitter thread via the Twitter MCP server."""
    drafts = state.get("drafts", {})
    publish_results = dict(state.get("publish_results", {}))

    draft = drafts.get("twitter")
    if not draft:
        print("[Twitter Publisher] No Twitter draft found — skipping")
        return {}

    tweets = draft.metadata.get("thread_tweets", [])
    if not tweets:
        # Fallback: treat content as single tweet
        tweets = [draft.content[:280]]

    print(f"[Twitter Publisher] Publishing thread ({len(tweets)} tweets)...")
    try:
        result = publish_twitter_thread(tweets)
        publish_results["twitter"] = PublishResult(
            platform="twitter",
            success=result["success"],
            post_url=result.get("thread_url"),
            mock=result.get("mock", True),
        )
        status = "MOCK" if result.get("mock") else "LIVE"
        print(f"[Twitter Publisher] Done [{status}] — {result.get('thread_url')}")
    except Exception as e:
        print(f"[Twitter Publisher] Error: {e}")
        publish_results["twitter"] = PublishResult(
            platform="twitter",
            success=False,
            error=str(e),
            mock=True,
        )

    return {
        "publish_results": publish_results,
        "messages": [AIMessage(content=f"Twitter Publisher: thread posted successfully.")],
    }

"""
Researcher — finds real-time trends and articles via Tavily search.
Step 4: Real implementation replacing the stub.
"""

from tavily import TavilyClient
from langchain_core.messages import AIMessage

from src.state import SovereignState, ResearchResult
from src.config import TAVILY_API_KEY, MAX_RESEARCH_RESULTS


def _build_queries(topic: str) -> list[str]:
    """
    Generate 3 focused search queries from the topic.
    More specific queries = higher quality results.
    """
    return [
        f"{topic} latest research 2025",
        f"{topic} trends breakthroughs",
        f"{topic} implications computer science students",
    ]


def _deduplicate(results: list[ResearchResult]) -> list[ResearchResult]:
    """Remove results with duplicate URLs."""
    seen_urls: set[str] = set()
    unique = []
    for r in results:
        if r.url not in seen_urls:
            seen_urls.add(r.url)
            unique.append(r)
    return unique


def researcher(state: SovereignState) -> dict:
    """
    Researcher agent — queries Tavily with topic-derived searches,
    parses the results into structured ResearchResult objects,
    deduplicates and keeps the top N by score.
    """
    topic = state["topic"]
    print(f"[Researcher] Searching the web for: '{topic}'")

    client = TavilyClient(api_key=TAVILY_API_KEY)
    queries = _build_queries(topic)
    all_results: list[ResearchResult] = []

    for query in queries:
        print(f"[Researcher]   Query: {query}")
        try:
            response = client.search(
                query=query,
                max_results=3,           # 3 per query → up to 9 before dedup
                search_depth="basic",    # "advanced" costs more credits
                include_answer=False,
            )
            for item in response.get("results", []):
                all_results.append(
                    ResearchResult(
                        title=item.get("title", "Untitled"),
                        url=item.get("url", ""),
                        summary=item.get("content", "")[:500],   # cap at 500 chars
                        relevance_score=item.get("score", 0.0),
                        published_date=item.get("published_date"),
                    )
                )
        except Exception as e:
            print(f"[Researcher]   Warning: query failed — {e}")
            continue

    # Deduplicate and take the top N by relevance
    unique_results = _deduplicate(all_results)
    top_results = sorted(
        unique_results,
        key=lambda r: r.relevance_score,
        reverse=True
    )[:MAX_RESEARCH_RESULTS]

    print(f"[Researcher] Done — {len(top_results)} unique results kept "
          f"(from {len(all_results)} raw hits across {len(queries)} queries)")

    return {
        "raw_research": top_results,
        "messages": [
            AIMessage(
                content=f"Researcher: found {len(top_results)} relevant articles on '{topic}'."
            )
        ],
    }

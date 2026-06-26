from app.config import settings


async def search_web(query: str, max_results: int = 5) -> list[dict]:
    """Search the web using Tavily API with optimal parameters for academic research."""
    if not settings.tavily_api_key:
        return [{"title": "No API key", "url": "", "content": "Tavily API key not configured. Add TAVILY_API_KEY to your environment."}]

    from tavily import TavilyClient
    client = TavilyClient(api_key=settings.tavily_api_key)

    response = client.search(
        query=query,
        search_depth="advanced",
        max_results=max_results,
        include_answer=True,
        include_domains=[
            "scholar.google.com", "arxiv.org", "researchgate.net",
            "sciencedirect.com", "springer.com", "wikipedia.org",
            "ieee.org", "acm.org", "jstor.org", "pubmed.ncbi.nlm.nih.gov",
        ],
    )

    results = []
    for r in response.get("results", []):
        results.append({
            "title": r.get("title", ""),
            "url": r.get("url", ""),
            "content": r.get("content", ""),
            "score": r.get("score", 0),
        })

    # Prepend the Tavily AI-generated answer if available
    answer = response.get("answer", "")
    if answer:
        results.insert(0, {"title": "AI Answer", "url": "", "content": answer, "score": 1.0})

    return results


async def build_search_queries(topics: list[str], assignment_summary: str) -> list[str]:
    """Convert assignment topics into natural-language Tavily search queries."""
    if not topics:
        return [f"academic research and analysis on {assignment_summary[:150]}" if assignment_summary else "academic research"]

    queries = []
    for topic in topics[:3]:
        if "?" in topic:
            queries.append(topic)
        else:
            queries.append(f"latest academic research and key findings about {topic}")

    return queries

"""Tavily search tool runtime: call Tavily API, return structured results. Used via MCP."""

import os

from app.observability.logger import get_logger

logger = get_logger(__name__)


async def tavily_search(query: str) -> dict:
    """
    Search the web via Tavily API. Returns structured results with 'results' and optional 'answer'.
    Handles errors gracefully; returns dict with 'error' key on failure.
    """
    api_key = os.environ.get("TAVILY_API_KEY", "").strip()
    if not api_key:
        logger.warning("tavily_search: TAVILY_API_KEY not set")
        return {"error": "Tavily API key not configured.", "results": []}

    try:
        from tavily import AsyncTavilyClient
    except ImportError:
        logger.warning("tavily_search: tavily-python not installed")
        return {"error": "Tavily client not installed.", "results": []}

    try:
        client = AsyncTavilyClient(api_key=api_key)
        response = await client.search(
            query=query,
            search_depth="basic",
            max_results=10,
            include_answer=False,
        )
        logger.info(
            "tavily_search invoked",
            extra={"query": query[:100], "result_count": len(response.get("results", []))},
        )
        out = {
            "results": response.get("results", []),
            "query": response.get("query", query),
        }
        if response.get("answer"):
            out["answer"] = response["answer"]
        return out
    except Exception as e:
        logger.exception("tavily_search failed: %s", e)
        return {"error": str(e), "results": []}

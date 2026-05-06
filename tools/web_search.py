"""
tools/web_search.py
-------------------
Real-time web search for the Research Agent.
Prefers Tavily (if TAVILY_API_KEY is set) and falls back to DuckDuckGo.
"""

import os
import json
from pydantic import BaseModel, Field
from langchain_core.tools import tool


class WebSearchInput(BaseModel):
    query: str = Field(..., description="The search query to look up current information about.")
    max_results: int = Field(5, description="Maximum number of results to return (1-10).")


@tool("web_search", args_schema=WebSearchInput)
def web_search(query: str, max_results: int = 5) -> str:
    """
    Search the web for current information about technologies, APIs, market data,
    and feasibility topics. Uses Tavily if TAVILY_API_KEY is set, else DuckDuckGo.

    Args:
        query: Search query string.
        max_results: Number of results to return.

    Returns:
        JSON string with search results.
    """
    max_results = min(max(1, max_results), 10)

    tavily_key = os.getenv("TAVILY_API_KEY", "")

    if tavily_key:
        return _search_tavily(query, max_results, tavily_key)
    return _search_duckduckgo(query, max_results)


def _search_tavily(query: str, max_results: int, api_key: str) -> str:
    try:
        from langchain_community.tools.tavily_search import TavilySearchResults
        search = TavilySearchResults(max_results=max_results, tavily_api_key=api_key)
        results = search.invoke(query)
        return json.dumps({
            "source": "tavily",
            "query": query,
            "results": results if isinstance(results, list) else [{"content": str(results)}],
        })
    except Exception as e:
        return _search_duckduckgo(query, max_results)


def _search_duckduckgo(query: str, max_results: int) -> str:
    try:
        from langchain_community.tools import DuckDuckGoSearchResults
        search = DuckDuckGoSearchResults(num_results=max_results)
        raw = search.invoke(query)
        return json.dumps({
            "source": "duckduckgo",
            "query": query,
            "results": [{"content": raw}],
        })
    except Exception as e:
        return json.dumps({
            "source": "unavailable",
            "query": query,
            "error": (
                f"Web search unavailable: {e}. "
                "Install langchain-community and duckduckgo-search to enable it."
            ),
        })

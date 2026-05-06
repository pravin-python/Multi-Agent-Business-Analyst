"""
tools/web_search.py
-------------------
Real-time web search for the Research Agent.

Provider priority:
  1. langchain-tavily (TavilySearchResults) — if TAVILY_API_KEY is set.
     Uses advanced search depth with answer synthesis for richer results.
  2. DuckDuckGo (langchain-community) — zero-config fallback, no key required.
"""

from __future__ import annotations

import os
import json
from pydantic import BaseModel, Field
from langchain_core.tools import tool


class WebSearchInput(BaseModel):
    query: str = Field(
        ...,
        description="The search query for current information — e.g. API pricing, tech benchmarks, market data.",
    )
    max_results: int = Field(5, description="Maximum number of results to return (1-10).")
    search_depth: str = Field(
        "advanced",
        description="Search depth: 'basic' for quick lookup, 'advanced' for thorough research (default).",
    )


@tool("web_search", args_schema=WebSearchInput)
def web_search(query: str, max_results: int = 5, search_depth: str = "advanced") -> str:
    """
    Search the web for current, real-world information.
    Uses Tavily (advanced AI search) when TAVILY_API_KEY is set; falls back to DuckDuckGo.

    Best for: API pricing, rate limits, technology comparisons, competitor research,
    market data, feasibility checks, and any claim requiring up-to-date sourcing.

    Args:
        query: Search query string.
        max_results: Number of results to return (1-10).
        search_depth: 'basic' for quick facts, 'advanced' for detailed research.

    Returns:
        JSON string with search results, sources, and (Tavily only) a synthesised answer.
    """
    max_results = min(max(1, max_results), 10)
    tavily_key = os.getenv("TAVILY_API_KEY", "")

    if tavily_key:
        return _search_tavily(query, max_results, search_depth, tavily_key)
    return _search_duckduckgo(query, max_results)


# ──────────────────────────────────────────────
# Tavily (primary)
# ──────────────────────────────────────────────

def _search_tavily(query: str, max_results: int, search_depth: str, api_key: str) -> str:
    """Search with langchain-tavily — provides richer, answer-synthesised results."""
    try:
        from langchain_tavily import TavilySearchResults

        search = TavilySearchResults(
            max_results=max_results,
            search_depth=search_depth,
            include_answer=True,       # Tavily synthesises a direct answer
            include_raw_content=False, # Keep response size manageable
            include_images=False,
            tavily_api_key=api_key,
        )

        raw = search.invoke(query)

        # raw is a list of dicts: [{url, content, score, ...}, ...]
        results = []
        answer = None

        if isinstance(raw, list):
            for item in raw:
                if isinstance(item, dict):
                    # Tavily returns the synthesised answer as the first item when include_answer=True
                    if item.get("type") == "answer" or "answer" in item:
                        answer = item.get("answer") or item.get("content", "")
                    else:
                        results.append({
                            "url":     item.get("url", ""),
                            "title":   item.get("title", ""),
                            "content": item.get("content", "")[:600],
                            "score":   round(item.get("score", 0.0), 4),
                        })
        elif isinstance(raw, str):
            results = [{"content": raw}]

        return json.dumps({
            "provider":      "tavily",
            "search_depth":  search_depth,
            "query":         query,
            "answer":        answer,
            "results":       results,
            "result_count":  len(results),
        }, ensure_ascii=False)

    except ImportError:
        return _search_duckduckgo(query, max_results, note="langchain-tavily not installed")
    except Exception as e:
        return _search_duckduckgo(query, max_results, note=f"Tavily error: {e}")


# ──────────────────────────────────────────────
# DuckDuckGo (fallback)
# ──────────────────────────────────────────────

def _search_duckduckgo(query: str, max_results: int, note: str = "") -> str:
    """Search with DuckDuckGo — no API key required."""
    try:
        from langchain_community.tools import DuckDuckGoSearchResults

        search = DuckDuckGoSearchResults(num_results=max_results)
        raw = search.invoke(query)

        payload: dict = {
            "provider":     "duckduckgo",
            "query":        query,
            "results":      [{"content": raw}],
            "result_count": 1,
        }
        if note:
            payload["note"] = note

        return json.dumps(payload, ensure_ascii=False)

    except Exception as e:
        return json.dumps({
            "provider":  "unavailable",
            "query":     query,
            "error": (
                f"Web search unavailable ({e}). "
                "Set TAVILY_API_KEY for Tavily or install duckduckgo-search for the free fallback: "
                "pip install duckduckgo-search langchain-community"
            ),
        })


# ──────────────────────────────────────────────
# Convenience: multi-query batch search
# ──────────────────────────────────────────────

class WebSearchBatchInput(BaseModel):
    queries: list[str] = Field(
        ...,
        description="List of search queries to run in sequence (max 5).",
    )
    max_results_each: int = Field(3, description="Results per query.")


@tool("web_search_batch", args_schema=WebSearchBatchInput)
def web_search_batch(queries: list[str], max_results_each: int = 3) -> str:
    """
    Run multiple web searches in one call and return combined results.
    Useful when the Research Agent needs to compare several technologies or APIs at once.

    Args:
        queries: Up to 5 search queries.
        max_results_each: Number of results per query (default 3).

    Returns:
        JSON string with results keyed by query.
    """
    queries = queries[:5]  # cap at 5
    combined: dict[str, object] = {}

    for q in queries:
        raw = web_search.invoke({"query": q, "max_results": max_results_each, "search_depth": "basic"})
        try:
            combined[q] = json.loads(raw)
        except Exception:
            combined[q] = {"raw": raw}

    return json.dumps({"batch_results": combined, "query_count": len(queries)}, ensure_ascii=False)

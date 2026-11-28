"""Web search backends. Tavily (free tier) for the long run; OpenAI web search while those credits last."""
import json
import os

import httpx

from .llm import SEARCH_CALL_USD, parse_json


class TavilySearch:
    name = "tavily"

    def __init__(self, client=None):
        self.client = client or httpx.Client(timeout=30)

    def search(self, query, max_results=6):
        r = self.client.post(
            "https://api.tavily.com/search",
            headers={"Authorization": f"Bearer {os.environ['TAVILY_API_KEY']}"},
            json={"query": query, "max_results": max_results, "search_depth": "basic"},
        )
        r.raise_for_status()
        return [{"url": x.get("url", ""), "title": x.get("title", ""), "snippet": x.get("content", "")}
                for x in r.json().get("results", [])]


class OpenAISearch:
    """Uses the Responses API web_search tool; at most 2 searches per query to control cost."""
    name = "openai"

    def __init__(self, llm, model=None):
        self.llm = llm
        self.model = model or os.environ.get("SCOUT_OPENAI_SEARCH_MODEL", "gpt-6-luna")

    def search(self, query, max_results=6):
        self.llm.check_budget("openai")
        r = self.llm.client("openai").responses.create(
            model=self.model,
            tools=[{"type": "web_search"}],
            max_tool_calls=2,
            input=(f"Search the web for: {query}\nReturn JSON only: "
                   '{"results": [{"url": "", "title": "", "snippet": ""}]} with up to '
                   f"{max_results} pages that are biographies or profile pages of individual people."),
        )
        calls = sum(1 for item in r.output if getattr(item, "type", "") == "web_search_call")
        usage = getattr(r, "usage", None)
        tokens_usd = 0.0
        if usage:  # priced like the extractor default; logged for honesty, not precision
            tokens_usd = ((usage.input_tokens or 0) * 0.10 + (usage.output_tokens or 0) * 0.50) / 1e6
        self.llm.add_spend("openai", calls * SEARCH_CALL_USD + tokens_usd)
        self.llm.log(role="search", model=f"openai:{self.model}", search_calls=calls, query=query)
        try:
            return parse_json(r.output_text).get("results", [])[:max_results]
        except (ValueError, json.JSONDecodeError):
            return []


class NoSearch:
    name = "none"

    def search(self, query, max_results=6):
        return []


def make(cfg, llm):
    backend = cfg["search_backend"]
    if backend == "tavily":
        return TavilySearch()
    if backend == "openai":
        return OpenAISearch(llm)
    return NoSearch()

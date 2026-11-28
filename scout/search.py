"""Web search backends. Tavily (free tier) for the long run; OpenAI web search while those credits last."""
import json
import os

import httpx

from .llm import SEARCH_CALL_USD, SEARCH_RESERVE_USD, parse_json, price


class TavilySearch:
    name = "tavily"

    def __init__(self, client=None):
        self.client = client or httpx.Client(timeout=30)

    def search(self, query, max_results=6):
        r = self.client.post(
            "https://api.tavily.com/search",
            headers={"Authorization": f"Bearer {os.environ['TAVILY_API_KEY'].strip()}"},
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
        # Reserve the worst case first; if the request fails after OpenAI may have billed it,
        # charge the whole reserve so the ledger never undercounts.
        self.llm.check_budget("openai", SEARCH_RESERVE_USD)
        try:
            r = self.llm.client("openai").responses.create(
                model=self.model,
                tools=[{"type": "web_search"}],
                max_tool_calls=2,
                max_output_tokens=1500,
                input=(f"Search the web for: {query}\nReturn JSON only: "
                       '{"results": [{"url": "", "title": "", "snippet": ""}]} with up to '
                       f"{max_results} pages that are biographies or profile pages of individual people. "
                       "Skip LinkedIn and other social networks."),
            )
        except Exception:
            self.llm.add_spend("openai", SEARCH_RESERVE_USD)
            self.llm.log(role="search", model=f"openai:{self.model}", query=query, error=True,
                         usd=SEARCH_RESERVE_USD)
            raise
        calls = sum(1 for item in r.output if getattr(item, "type", "") == "web_search_call")
        usage = getattr(r, "usage", None)
        pin, pout = price(self.model)
        tokens_usd = 0.0
        if usage:
            tokens_usd = ((usage.input_tokens or 0) * pin + (usage.output_tokens or 0) * pout) / 1e6
        usd = max(calls, 1) * SEARCH_CALL_USD + tokens_usd
        self.llm.add_spend("openai", usd)
        self.llm.log(role="search", model=f"openai:{self.model}", search_calls=calls, query=query,
                     usd=round(usd, 6))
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

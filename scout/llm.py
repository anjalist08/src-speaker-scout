"""One wrapper for every model call: caching, cost logging and a hard budget stop.

Budget safety (the OpenAI key has a fixed credit and no spend limit on OpenAI's side):
- Every call is checked BEFORE it is sent, using a worst-case cost (full prompt plus the most output
  tokens the call may return). If that worst case would cross the stop, the call is never made.
- Prices are deliberately pessimistic, and unknown models are priced at the expensive end.
- Spend is kept in runs/spend.json, which is committed to the repo, so every run (GitHub Actions or a
  Claude session) adds to the same ledger. `already_spent` in config/goals.yaml counts money used
  before this ledger existed.
- There is a total stop and a per-day stop per provider, plus a kill switch: SCOUT_DISABLE_<PROVIDER>=1.
"""
import datetime
import hashlib
import json
import os
import re
import time

# Price per 1M tokens (input, output). Hopscotch prices come from its model list (Nov 2026).
# OpenAI direct prices are set well above the Hopscotch pass-through price on purpose.
PRICES = {
    "anthropic/claude-haiku-5-5": (0.10, 0.50),
    "openai-main/gpt-6-luna": (0.10, 0.50),
    "anthropic/claude-sonnet-5-5": (2.00, 10.00),
    "gpt-6-luna": (0.50, 2.00),  # OpenAI direct: pessimistic
    "google-aistudio/gemini-3.8-flash": (0.825, 4.125),  # upper end of the listed range
    "atlas-cloud/deepseek-v4.1-flash": (0.30, 1.20),      # upper end of the listed range
}
DEFAULT_PRICE = (10.00, 50.00)  # unknown models are priced like the most expensive ones
# OpenAI web search: billed per search call, and the pages it reads are billed as input tokens.
SEARCH_CALL_USD = 0.03  # pessimistic (list price is lower)
SEARCH_RESERVE_USD = 0.25  # worst case reserved before each search request is sent
CHARS_PER_TOKEN = 3  # pessimistic: real text is closer to 4 characters per token


class BudgetExceeded(RuntimeError):
    pass


class TruncatedReply(RuntimeError):
    pass


def parse_json(text: str):
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("no JSON object in model reply")
    return json.loads(text[start : end + 1])


def price(model):
    return PRICES.get(model, DEFAULT_PRICE)


def worst_case_usd(model, prompt_chars, max_tokens):
    pin, pout = price(model)
    return (prompt_chars / CHARS_PER_TOKEN * pin + max_tokens * pout) / 1e6


def billed_tokens(usage):
    """(input, output) tokens to bill. Some reasoning models report their thinking tokens outside
    completion_tokens; total_tokens still includes them, so output = max(completion, total - prompt)."""
    tin = getattr(usage, "prompt_tokens", 0) or 0
    tout = getattr(usage, "completion_tokens", 0) or 0
    total = getattr(usage, "total_tokens", 0) or 0
    return tin, max(tout, total - tin)


def today():
    return datetime.datetime.now(datetime.timezone.utc).date().isoformat()


class LLM:
    def __init__(self, cfg):
        self.models = cfg["models"]
        self.budget = cfg["budget"]
        self.daily = cfg.get("daily_budget", {})
        self.already = cfg.get("already_spent", {})
        base = cfg["root"]
        self.spend_path = base / "runs" / "spend.json"
        self.log_path = base / "runs" / "calls.jsonl"
        self.cache_dir = base / "data" / "cache"
        self._clients = {}
        self.retry_waits = (5, 20)  # seconds between attempts after a temporary provider fault

    # ---- providers -------------------------------------------------------
    def client(self, provider):
        if provider not in self._clients:
            from openai import OpenAI

            if provider == "hopscotch":
                self._clients[provider] = OpenAI(
                    base_url="https://api.hopscotchlabs.ai/v1", api_key=os.environ["HOPSCOTCH_API_KEY"].strip(),
                    max_retries=1,
                )
            elif provider == "openai":
                self._clients[provider] = OpenAI(api_key=os.environ["OPENAI_API_KEY"].strip(), max_retries=1)
            else:
                raise ValueError(f"unknown provider {provider}")
        return self._clients[provider]

    # ---- spend -----------------------------------------------------------
    def ledger(self) -> dict:
        if self.spend_path.exists():
            return json.loads(self.spend_path.read_text())
        return {}

    def spent(self, provider) -> float:
        """Total spent with this provider, including money used before the ledger existed."""
        return self.ledger().get(provider, 0.0) + float(self.already.get(provider, 0.0))

    def spent_today(self, provider) -> float:
        return self.ledger().get("by_day", {}).get(today(), {}).get(provider, 0.0)

    def spend(self) -> dict:  # kept for older callers
        return self.ledger()

    def add_spend(self, provider, usd):
        data = self.ledger()
        data[provider] = round(data.get(provider, 0.0) + usd, 6)
        day = data.setdefault("by_day", {}).setdefault(today(), {})
        day[provider] = round(day.get(provider, 0.0) + usd, 6)
        self.spend_path.parent.mkdir(parents=True, exist_ok=True)
        self.spend_path.write_text(json.dumps(data, indent=2, sort_keys=True))

    def check_budget(self, provider, reserve=0.0):
        """Raises BudgetExceeded unless spend so far plus `reserve` (the worst case of the next call)
        stays under both the total stop and today's stop."""
        if os.environ.get(f"SCOUT_DISABLE_{provider.upper()}") == "1":
            raise BudgetExceeded(f"{provider} calls are switched off (SCOUT_DISABLE_{provider.upper()}=1)")
        limit = self.budget.get(provider)
        if limit is not None and self.spent(provider) + reserve > limit:
            raise BudgetExceeded(
                f"{provider}: ${self.spent(provider):.2f} spent; the next call could cost up to ${reserve:.2f}, "
                f"which would pass the ${limit} stop in config/goals.yaml")
        day_limit = self.daily.get(provider)
        if day_limit is not None and self.spent_today(provider) + reserve > day_limit:
            raise BudgetExceeded(f"{provider}: today's ${day_limit} stop in config/goals.yaml reached")

    def log(self, **row):
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        row["at"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
        with self.log_path.open("a") as f:
            f.write(json.dumps(row) + "\n")

    # ---- calls -----------------------------------------------------------
    def _create(self, provider, model, messages, max_tokens):
        """One completion, retried after temporary provider faults (5xx, dropped connections).
        A 5xx is the provider's own fault and is not billed; client errors (4xx) are raised at once."""
        waits = self.retry_waits
        for attempt in range(len(waits) + 1):
            try:
                try:
                    return self.client(provider).chat.completions.create(
                        model=model, messages=messages, max_tokens=max_tokens, temperature=0)
                except Exception as e:  # some reasoning models refuse temperature
                    if "temperature" not in str(e):
                        raise
                    return self.client(provider).chat.completions.create(
                        model=model, messages=messages, max_tokens=max_tokens)
            except Exception as e:
                status = getattr(e, "status_code", None)
                temporary = (status is not None and status >= 500) or type(e).__name__ in (
                    "APIConnectionError", "APITimeoutError")
                if not temporary or attempt == len(waits):
                    raise
                self.log(role="retry", model=f"{provider}:{model}", error=f"{type(e).__name__} {status}")
                time.sleep(waits[attempt])
    def chat(self, role, system, user, max_tokens=1500) -> str:
        spec = self.models[role]
        provider, model = spec.split(":", 1)
        key = hashlib.sha256(f"{spec}\n{max_tokens}\n{system}\n{user}".encode()).hexdigest()[:32]
        cached = self.cache_dir / f"{key}.json"
        if cached.exists():
            return json.loads(cached.read_text())["text"]

        reserve = worst_case_usd(model, len(system) + len(user), max_tokens)
        self.check_budget(provider, reserve)
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        started = time.time()
        r = self._create(provider, model, messages, max_tokens)
        text = r.choices[0].message.content or ""
        tin, tout = billed_tokens(r.usage)
        pin, pout = price(model)
        usd = (tin * pin + tout * pout) / 1e6
        self.add_spend(provider, usd)
        self.log(role=role, model=spec, tokens_in=tin, tokens_out=tout, usd=round(usd, 6),
                 seconds=round(time.time() - started, 2))
        if getattr(r.choices[0], "finish_reason", None) == "length":
            # Cut off (some models spend hidden reasoning tokens first). Do not cache a partial reply.
            raise TruncatedReply(f"{spec} hit max_tokens={max_tokens} before finishing ({role})")
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        cached.write_text(json.dumps({"text": text}))
        return text

    def json(self, role, system, user, max_tokens=1500):
        try:
            text = self.chat(role, system, user, max_tokens)
        except TruncatedReply:
            text = self.chat(role, system, user, max_tokens * 2)  # one retry with more room
        try:
            return parse_json(text)
        except (ValueError, json.JSONDecodeError):
            text = self.chat(role, system, user + "\n\nYour last reply was not valid JSON. Reply with one JSON object only.", max_tokens)
            return parse_json(text)

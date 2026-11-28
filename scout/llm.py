"""One wrapper for every model call: caching, cost logging and a hard budget stop."""
import datetime
import hashlib
import json
import os
import re
import time

# Price per 1M tokens (input, output), from the Hopscotch model list, Nov 2026.
PRICES = {
    "anthropic/claude-haiku-5-5": (0.10, 0.50),
    "openai/gpt-6-luna": (0.10, 0.50),
    "gpt-6-luna": (0.10, 0.50),
    "anthropic/claude-sonnet-5-5": (2.00, 10.00),
}
DEFAULT_PRICE = (2.00, 10.00)  # unknown models are priced high on purpose
SEARCH_CALL_USD = 0.01  # OpenAI web search, per call, before content tokens


class BudgetExceeded(RuntimeError):
    pass


def parse_json(text: str):
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("no JSON object in model reply")
    return json.loads(text[start : end + 1])


class LLM:
    def __init__(self, cfg):
        self.models = cfg["models"]
        self.budget = cfg["budget"]
        base = cfg["root"]
        self.spend_path = base / "runs" / "spend.json"
        self.log_path = base / "runs" / "calls.jsonl"
        self.cache_dir = base / "data" / "cache"
        self._clients = {}

    # ---- providers -------------------------------------------------------
    def client(self, provider):
        if provider not in self._clients:
            from openai import OpenAI

            if provider == "hopscotch":
                self._clients[provider] = OpenAI(
                    base_url="https://api.hopscotchlabs.ai/v1", api_key=os.environ["HOPSCOTCH_API_KEY"]
                )
            elif provider == "openai":
                self._clients[provider] = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
            else:
                raise ValueError(f"unknown provider {provider}")
        return self._clients[provider]

    # ---- spend -----------------------------------------------------------
    def spend(self) -> dict:
        if self.spend_path.exists():
            return json.loads(self.spend_path.read_text())
        return {}

    def add_spend(self, provider, usd):
        data = self.spend()
        data[provider] = round(data.get(provider, 0.0) + usd, 6)
        self.spend_path.parent.mkdir(parents=True, exist_ok=True)
        self.spend_path.write_text(json.dumps(data, indent=2))

    def check_budget(self, provider):
        limit = self.budget.get(provider)
        if limit is not None and self.spend().get(provider, 0.0) >= limit:
            raise BudgetExceeded(f"{provider} spend reached the ${limit} stop set in config/goals.yaml")

    def log(self, **row):
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        row["at"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
        with self.log_path.open("a") as f:
            f.write(json.dumps(row) + "\n")

    # ---- calls -----------------------------------------------------------
    def chat(self, role, system, user, max_tokens=1500) -> str:
        spec = self.models[role]
        provider, model = spec.split(":", 1)
        key = hashlib.sha256(f"{spec}\n{system}\n{user}".encode()).hexdigest()[:32]
        cached = self.cache_dir / f"{key}.json"
        if cached.exists():
            return json.loads(cached.read_text())["text"]

        self.check_budget(provider)
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        started = time.time()
        try:
            r = self.client(provider).chat.completions.create(
                model=model, messages=messages, max_tokens=max_tokens, temperature=0
            )
        except Exception as e:  # some reasoning models refuse temperature
            if "temperature" not in str(e):
                raise
            r = self.client(provider).chat.completions.create(model=model, messages=messages, max_tokens=max_tokens)
        text = r.choices[0].message.content or ""
        tin = getattr(r.usage, "prompt_tokens", 0) or 0
        tout = getattr(r.usage, "completion_tokens", 0) or 0
        pin, pout = PRICES.get(model, DEFAULT_PRICE)
        usd = (tin * pin + tout * pout) / 1e6
        self.add_spend(provider, usd)
        self.log(role=role, model=spec, tokens_in=tin, tokens_out=tout, usd=round(usd, 6),
                 seconds=round(time.time() - started, 2))
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        cached.write_text(json.dumps({"text": text}))
        return text

    def json(self, role, system, user, max_tokens=1500):
        text = self.chat(role, system, user, max_tokens)
        try:
            return parse_json(text)
        except (ValueError, json.JSONDecodeError):
            text = self.chat(role, system, user + "\n\nYour last reply was not valid JSON. Reply with one JSON object only.", max_tokens)
            return parse_json(text)

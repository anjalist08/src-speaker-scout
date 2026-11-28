"""The budget stop must refuse a call BEFORE it is sent. These tests use a fake client and cost nothing."""
import json
import types

import pytest

from scout import llm as llm_mod
from scout.llm import LLM, BudgetExceeded


class FakeCompletions:
    def __init__(self):
        self.calls = 0

    def create(self, **kw):
        self.calls += 1
        usage = types.SimpleNamespace(prompt_tokens=1000, completion_tokens=200)
        msg = types.SimpleNamespace(content='{"ok": true}')
        return types.SimpleNamespace(choices=[types.SimpleNamespace(message=msg)], usage=usage)


def make(tmp_path, budget, daily=None, already=None, model="openai:gpt-6-luna"):
    cfg = {"models": {"x": model}, "budget": budget, "daily_budget": daily or {},
           "already_spent": already or {}, "root": tmp_path}
    llm = LLM(cfg)
    fake = FakeCompletions()
    llm._clients["openai"] = types.SimpleNamespace(chat=types.SimpleNamespace(completions=fake))
    return llm, fake


def test_call_is_logged_and_charged(tmp_path):
    llm, fake = make(tmp_path, {"openai": 60})
    assert llm.json("x", "sys", "hello") == {"ok": True}
    assert fake.calls == 1
    assert llm.spent("openai") > 0
    assert json.loads((tmp_path / "runs" / "spend.json").read_text())["by_day"]


def test_refuses_before_sending_when_worst_case_crosses_stop(tmp_path):
    llm, fake = make(tmp_path, {"openai": 60})
    llm.add_spend("openai", 59.9999)
    with pytest.raises(BudgetExceeded):
        llm.chat("x", "sys", "a" * 30000, max_tokens=2000)
    assert fake.calls == 0  # never sent


def test_already_spent_counts(tmp_path):
    llm, fake = make(tmp_path, {"openai": 60}, already={"openai": 60})
    with pytest.raises(BudgetExceeded):
        llm.chat("x", "sys", "hello")
    assert fake.calls == 0


def test_daily_stop(tmp_path):
    llm, fake = make(tmp_path, {"openai": 60}, daily={"openai": 5})
    llm.add_spend("openai", 5)
    with pytest.raises(BudgetExceeded):
        llm.chat("x", "sys", "hello")
    assert fake.calls == 0


def test_kill_switch(tmp_path, monkeypatch):
    llm, fake = make(tmp_path, {"openai": 60})
    monkeypatch.setenv("SCOUT_DISABLE_OPENAI", "1")
    with pytest.raises(BudgetExceeded):
        llm.chat("x", "sys", "hello")
    assert fake.calls == 0


def test_cached_reply_costs_nothing(tmp_path):
    llm, fake = make(tmp_path, {"openai": 60})
    llm.chat("x", "sys", "hello")
    before = llm.spent("openai")
    llm.chat("x", "sys", "hello")
    assert fake.calls == 1 and llm.spent("openai") == before


def test_unknown_model_priced_high():
    assert llm_mod.price("some/new-model") == llm_mod.DEFAULT_PRICE
    assert llm_mod.worst_case_usd("some/new-model", 30000, 2000) > 0.1


def test_failed_search_charges_full_reserve(tmp_path):
    from scout.search import OpenAISearch

    llm, _ = make(tmp_path, {"openai": 60})

    def boom(**kw):
        raise RuntimeError("network")

    llm._clients["openai"] = types.SimpleNamespace(responses=types.SimpleNamespace(create=boom))
    with pytest.raises(RuntimeError):
        OpenAISearch(llm).search("lecturer returned to academia")
    assert llm.spent("openai") == pytest.approx(llm_mod.SEARCH_RESERVE_USD)


def test_search_refused_at_stop(tmp_path):
    from scout.search import OpenAISearch

    llm, _ = make(tmp_path, {"openai": 60})
    llm.add_spend("openai", 59.9)
    sent = []
    llm._clients["openai"] = types.SimpleNamespace(responses=types.SimpleNamespace(create=lambda **k: sent.append(k)))
    with pytest.raises(BudgetExceeded):
        OpenAISearch(llm).search("postdoc alumni spotlight")
    assert sent == []

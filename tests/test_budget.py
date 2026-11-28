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


def test_reasoning_tokens_are_billed():
    usage = types.SimpleNamespace(prompt_tokens=10, completion_tokens=5, total_tokens=173)
    assert llm_mod.billed_tokens(usage) == (10, 163)
    usage = types.SimpleNamespace(prompt_tokens=10, completion_tokens=50, total_tokens=None)
    assert llm_mod.billed_tokens(usage) == (10, 50)


def test_cut_off_reply_is_not_cached_and_retried_with_more_room(tmp_path):
    llm, _ = make(tmp_path, {"openai": 60})
    seen = []

    def create(**kw):
        seen.append(kw["max_tokens"])
        cut = len(seen) == 1
        msg = types.SimpleNamespace(content='{"ok": tr' if cut else '{"ok": true}')
        usage = types.SimpleNamespace(prompt_tokens=10, completion_tokens=5, total_tokens=15)
        return types.SimpleNamespace(choices=[types.SimpleNamespace(message=msg, finish_reason="length" if cut else "stop")],
                                     usage=usage)

    llm._clients["openai"] = types.SimpleNamespace(chat=types.SimpleNamespace(completions=types.SimpleNamespace(create=create)))
    assert llm.json("x", "sys", "hi", max_tokens=100) == {"ok": True}
    assert seen == [100, 200]
    assert len(list((tmp_path / "data" / "cache").glob("*.json"))) == 1  # only the complete reply


def test_temporary_provider_fault_is_retried(tmp_path):
    llm, _ = make(tmp_path, {"openai": 60})
    calls = []

    class Fault(Exception):
        status_code = 503

    def create(**kw):
        calls.append(1)
        if len(calls) == 1:
            raise Fault("pricing cannot be read")
        msg = types.SimpleNamespace(content='{"ok": true}')
        usage = types.SimpleNamespace(prompt_tokens=10, completion_tokens=5, total_tokens=15)
        return types.SimpleNamespace(choices=[types.SimpleNamespace(message=msg, finish_reason="stop")], usage=usage)

    llm._clients["openai"] = types.SimpleNamespace(chat=types.SimpleNamespace(completions=types.SimpleNamespace(create=create)))
    llm.retry_waits = (0, 0)  # no waiting in tests
    assert llm.json("x", "sys", "hi") == {"ok": True} and len(calls) == 2

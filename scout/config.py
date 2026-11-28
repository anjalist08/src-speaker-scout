"""Loads settings from config/goals.yaml and environment variables."""
import os
import pathlib

import yaml

DEFAULT_MODELS = {
    # role: "provider:model". Providers: hopscotch, openai.
    "extract": "hopscotch:anthropic/claude-haiku-5-5",
    "judge": "hopscotch:openai-main/gpt-6-luna",  # different vendor from the extractor; slug checked on Hopscotch
    "writer": "hopscotch:anthropic/claude-haiku-5-5",
    "planner": "hopscotch:anthropic/claude-haiku-5-5",
}


def root() -> pathlib.Path:
    return pathlib.Path(os.environ.get("SCOUT_ROOT", pathlib.Path(__file__).resolve().parent.parent))


def load() -> dict:
    base = root()
    goals = yaml.safe_load((base / "config" / "goals.yaml").read_text())
    models = dict(DEFAULT_MODELS)
    models.update(goals.get("models") or {})
    for role in list(models):
        override = os.environ.get(f"SCOUT_MODEL_{role.upper()}")
        if override:
            models[role] = override

    backend = os.environ.get("SCOUT_SEARCH") or goals.get("search_backend") or "auto"
    if backend == "auto":
        if os.environ.get("TAVILY_API_KEY"):
            backend = "tavily"
        elif os.environ.get("OPENAI_API_KEY"):
            backend = "openai"
        else:
            backend = "none"

    return {
        "root": base,
        "goals": goals,
        "models": models,
        "search_backend": backend,
        "budget": goals.get("budget", {"hopscotch": 20, "openai": 95}),
        "daily_budget": goals.get("daily_budget", {"hopscotch": 3, "openai": 5}),
        "already_spent": goals.get("already_spent", {}),
        "per_run": goals.get("per_run", {}),
    }

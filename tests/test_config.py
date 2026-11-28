"""The committee's settings file must keep every key the code relies on (session 2 found pathway_targets had been
deleted by accident, which silently turned off gap scoring, the gap search and the coverage table)."""
import pathlib

import yaml

from scout import pathway

GOALS = yaml.safe_load((pathlib.Path(__file__).resolve().parent.parent / "config" / "goals.yaml").read_text())


def test_goals_has_the_keys_the_pipeline_uses():
    for key in ("conference", "target_speakers", "emerging_share", "digest_mix", "pathway_targets", "journeys",
                "fields", "budget", "per_run"):
        assert key in GOALS, key


def test_pathway_targets_use_real_career_paths():
    assert GOALS["pathway_targets"] and set(GOALS["pathway_targets"]) <= set(pathway.PATHS)


def test_digest_mix_values():
    mix = GOALS["digest_mix"]
    assert mix["emerging_max"] >= 1 and mix["max_per_sector"] >= 1 and 0 <= mix["min_verified_facts"] <= 5
    assert mix["max_page_age_years"] >= 10

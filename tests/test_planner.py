from __future__ import annotations

import json
from pathlib import Path

from automation_research_toolkit.planner import plan_catalog


FIXTURE = Path(__file__).parents[1] / "examples" / "fixtures" / "catalog_plan.json"


def load() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_catalog_plan_is_verified_and_non_mutating() -> None:
    document = load()
    result = plan_catalog(document["catalog"], document["states"])
    assert result["status"] == "verified"
    assert result["mutations_dispatched"] == 0
    assert result["diagnostics"] == [
        {"domain": "example-domain", "status": "pending", "reason": "awaiting_scoped_action"}
    ]
    assert result["actions"] == []


def test_missing_state_produces_read_only_refresh_recommendation() -> None:
    document = load()
    result = plan_catalog(document["catalog"], {})
    assert result["status"] == "verified"
    assert result["actions"] == [
        {
            "domain": "example-domain",
            "kind": "refresh",
            "mutating": False,
            "reason": "state_missing",
        }
    ]


def test_catalog_identity_mismatch_is_not_authority() -> None:
    document = load()
    document["catalog"]["active_domains"] = []
    result = plan_catalog(document["catalog"], document["states"])
    assert result["status"] == "unknown"
    assert result["reason"] == "active_domain_set_mismatch"
    assert result["actions"] == []


def test_stale_state_is_scoped_to_one_domain() -> None:
    document = load()
    document["catalog"]["cards"].append(
        {"domain": "second-domain", "phase": "active", "identity_verified": True}
    )
    document["catalog"]["active_domains"].append("second-domain")
    document["states"]["second-domain"] = {
        "fresh": False,
        "status": "pending",
        "build_id": "fixture-build-1",
        "process_id": 101,
        "session_id": "fixture-session-1",
        "generation_id": "catalog-1",
    }
    result = plan_catalog(document["catalog"], document["states"])
    assert result["status"] == "verified"
    assert result["actions"] == [
        {
            "domain": "second-domain",
            "kind": "refresh",
            "mutating": False,
            "reason": "state_not_fresh",
        }
    ]


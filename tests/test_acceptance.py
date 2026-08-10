from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path

from automation_research_toolkit.acceptance import validate_document


FIXTURES = Path(__file__).parents[1] / "examples" / "fixtures"


def load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def test_read_only_fixture_is_verified() -> None:
    result = validate_document(load("read_only_probe.json"))
    assert result["status"] == "verified"
    assert result["accepted"] is True
    assert result["result"]["checked_fields"][0]["value"] == 42


def test_unknown_read_only_field_is_rejected() -> None:
    document = load("read_only_probe.json")
    document["evidence"]["observation"]["fields"]["ledger"]["pending"] = "unknown"
    result = validate_document(document)
    assert result == {
        "schema_version": 1,
        "kind": "read_only_probe",
        "status": "rejected",
        "accepted": False,
        "reason": "field_unknown:/ledger/pending",
    }


def test_resource_action_requires_exact_delta() -> None:
    result = validate_document(load("resource_action.json"))
    assert result["status"] == "verified"
    assert result["result"]["deltas"] == [
        {"field": "/inventory/energy", "before": 42, "after": 41, "delta": -1}
    ]

    invalid = deepcopy(load("resource_action.json"))
    invalid["evidence"]["after"]["fields"]["inventory"]["energy"] = 40
    rejected = validate_document(invalid)
    assert rejected["status"] == "rejected"
    assert rejected["reason"] == "delta_mismatch:/inventory/energy"


def test_identity_mismatch_is_rejected() -> None:
    document = load("resource_action.json")
    document["evidence"]["after"]["session_id"] = "different-session"
    result = validate_document(document)
    assert result["status"] == "rejected"
    assert result["reason"] == "identity_changed"


def test_unknown_document_kind_is_rejected() -> None:
    result = validate_document({"kind": "live_runner"})
    assert result["status"] == "rejected"
    assert result["reason"] == "unsupported_document_kind"


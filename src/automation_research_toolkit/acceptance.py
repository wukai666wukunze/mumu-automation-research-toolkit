"""Deterministic validation of captured, JSON-shaped evidence.

The functions in this module only inspect data already supplied by a caller.
They never start a process, access a device, call a network service, or retry
an action.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Iterable, Mapping


SCHEMA_VERSION = 1
UNKNOWN_VALUES = {"unknown", "unavailable", "indeterminate", ""}


class EvidenceRejected(ValueError):
    """Evidence cannot authorize the requested interpretation."""


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise EvidenceRejected(reason)


def _known(value: Any) -> bool:
    if value is None:
        return False
    return not (isinstance(value, str) and value.strip().casefold() in UNKNOWN_VALUES)


def _object(value: Any, reason: str) -> dict[str, Any]:
    _require(isinstance(value, dict), reason)
    return value


def _pointer(document: Any, pointer: str) -> Any:
    """Read a small JSON Pointer subset and reject missing fields."""

    _require(isinstance(pointer, str) and pointer.startswith("/"), "invalid_field_pointer")
    value = document
    for encoded in pointer[1:].split("/"):
        token = encoded.replace("~1", "/").replace("~0", "~")
        if isinstance(value, dict) and token in value:
            value = value[token]
        elif isinstance(value, list) and token.isdigit() and int(token) < len(value):
            value = value[int(token)]
        else:
            raise EvidenceRejected(f"field_missing:{pointer}")
    return value


def _identity(row: Mapping[str, Any], prefix: str) -> tuple[str, int, str, str]:
    build_id = row.get("build_id")
    process_id = row.get("process_id")
    session_id = row.get("session_id")
    generation_id = row.get("generation_id")
    _require(isinstance(build_id, str) and bool(build_id.strip()), f"{prefix}_build_id")
    _require(isinstance(process_id, int) and not isinstance(process_id, bool) and process_id > 0, f"{prefix}_process_id")
    _require(isinstance(session_id, str) and bool(session_id.strip()), f"{prefix}_session_id")
    _require(isinstance(generation_id, str) and bool(generation_id.strip()), f"{prefix}_generation_id")
    return build_id, process_id, session_id, generation_id


def _validate_common(
    evidence: Mapping[str, Any],
    *,
    route_id: str,
    candidate_sha256: str,
    evidence_kind: str,
) -> None:
    _require(evidence.get("schema_version") == SCHEMA_VERSION, "unsupported_evidence_schema")
    _require(evidence.get("evidence_kind") == evidence_kind, "evidence_kind_mismatch")
    _require(evidence.get("route_id") == route_id, "route_id_mismatch")
    _require(
        str(evidence.get("candidate_sha256") or "").upper() == candidate_sha256.upper(),
        "candidate_sha256_mismatch",
    )
    _require(evidence.get("status") == "verified", "evidence_not_verified")


def validate_read_only_probe(
    evidence: Mapping[str, Any],
    *,
    route_id: str,
    candidate_sha256: str,
    required_fields: Iterable[str],
) -> dict[str, Any]:
    """Accept one coherent, fresh, read-only observation."""

    _validate_common(
        evidence,
        route_id=route_id,
        candidate_sha256=candidate_sha256,
        evidence_kind="read_only_probe",
    )
    _require(evidence.get("cold_start_count") == 1, "cold_start_count_must_be_one")
    _require(evidence.get("probe_round_count") == 1, "probe_round_count_must_be_one")
    _require(evidence.get("action_call_count", 0) == 0, "read_only_action_forbidden")
    observation = _object(evidence.get("observation"), "observation_required")
    identity = _identity(observation, "observation")
    _require(observation.get("fresh") is True, "observation_not_fresh")
    fields = _object(observation.get("fields"), "observation_fields_required")
    checked = []
    for pointer in required_fields:
        value = _pointer(fields, pointer)
        _require(_known(value), f"field_unknown:{pointer}")
        checked.append({"field": pointer, "value": value})
    return {
        "evidence_kind": "read_only_probe",
        "route_id": route_id,
        "candidate_sha256": candidate_sha256.upper(),
        "build_id": identity[0],
        "process_id": identity[1],
        "session_id": identity[2],
        "generation_id": identity[3],
        "checked_fields": checked,
        "probe_round_count": 1,
        "accepted": True,
    }


def validate_resource_action(
    evidence: Mapping[str, Any],
    *,
    route_id: str,
    candidate_sha256: str,
    business_key: str,
    deltas: Iterable[Mapping[str, Any]],
) -> dict[str, Any]:
    """Require one exact-key action and fresh same-identity before/after data."""

    _validate_common(
        evidence,
        route_id=route_id,
        candidate_sha256=candidate_sha256,
        evidence_kind="resource_action",
    )
    _require(bool(business_key), "business_key_required")
    _require(evidence.get("business_key") == business_key, "business_key_mismatch")
    _require(evidence.get("action_call_count") == 1, "action_call_count_must_be_one")
    _require(evidence.get("retry_count") == 0, "resource_action_retry_forbidden")
    _require(evidence.get("mutation_boundary_crossed") is True, "mutation_not_confirmed")
    _require(evidence.get("outcome_known") is True, "resource_action_outcome_unknown")
    before = _object(evidence.get("before"), "before_required")
    after = _object(evidence.get("after"), "after_required")
    before_identity = _identity(before, "before")
    after_identity = _identity(after, "after")
    _require(before_identity == after_identity, "identity_changed")
    _require(before.get("fresh") is True, "before_not_fresh")
    _require(after.get("fresh") is True, "after_not_fresh")
    for row, label in ((before, "before"), (after, "after")):
        _require(row.get("business_key") == business_key, f"{label}_business_key_mismatch")
        _require(_known(row.get("object_identity")), f"{label}_object_identity_unknown")
    _require(before.get("object_identity") == after.get("object_identity"), "object_identity_changed")
    before_fields = _object(before.get("fields"), "before_fields_required")
    after_fields = _object(after.get("fields"), "after_fields_required")
    checked = []
    for delta in deltas:
        _require(isinstance(delta, Mapping), "delta_spec_object_required")
        pointer = delta.get("field")
        expected = delta.get("expected_delta")
        _require(isinstance(expected, (int, float)) and not isinstance(expected, bool), f"expected_delta_invalid:{pointer}")
        old = _pointer(before_fields, pointer)
        new = _pointer(after_fields, pointer)
        _require(_known(old) and _known(new), f"delta_unknown:{pointer}")
        _require(
            isinstance(old, (int, float)) and not isinstance(old, bool)
            and isinstance(new, (int, float)) and not isinstance(new, bool),
            f"delta_not_numeric:{pointer}",
        )
        _require(new - old == expected, f"delta_mismatch:{pointer}")
        checked.append({"field": pointer, "before": old, "after": new, "delta": expected})
    _require(bool(checked), "resource_delta_required")
    return {
        "evidence_kind": "resource_action",
        "route_id": route_id,
        "candidate_sha256": candidate_sha256.upper(),
        "business_key": business_key,
        "build_id": before_identity[0],
        "process_id": before_identity[1],
        "session_id": before_identity[2],
        "generation_id": before_identity[3],
        "action_call_count": 1,
        "retry_count": 0,
        "deltas": checked,
        "accepted": True,
    }


def validate_document(document: Mapping[str, Any]) -> dict[str, Any]:
    """Validate one documented fixture and return a JSON-safe report."""

    if not isinstance(document, Mapping):
        return {"schema_version": SCHEMA_VERSION, "status": "rejected", "accepted": False, "reason": "document_invalid"}
    kind = document.get("kind")
    try:
        if kind == "read_only_probe":
            result = validate_read_only_probe(
                document.get("evidence", {}),
                route_id=str(document.get("route_id") or ""),
                candidate_sha256=str(document.get("candidate_sha256") or ""),
                required_fields=document.get("required_fields") or [],
            )
        elif kind == "resource_action":
            result = validate_resource_action(
                document.get("evidence", {}),
                route_id=str(document.get("route_id") or ""),
                candidate_sha256=str(document.get("candidate_sha256") or ""),
                business_key=str(document.get("business_key") or ""),
                deltas=document.get("deltas") or [],
            )
        else:
            raise EvidenceRejected("unsupported_document_kind")
    except EvidenceRejected as exc:
        return {
            "schema_version": SCHEMA_VERSION,
            "kind": kind,
            "status": "rejected",
            "accepted": False,
            "reason": str(exc),
        }
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": kind,
        "status": "verified",
        "accepted": True,
        "result": result,
    }


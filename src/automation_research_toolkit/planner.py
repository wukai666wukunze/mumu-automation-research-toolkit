"""Pure catalog validation and read-only follow-up planning."""

from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from typing import Any


SCHEMA_VERSION = 1
ALLOWED_PHASES = {"preview", "active", "expired", "inactive"}
KNOWN_AUTHORITIES = {"internal", "internal_fixture", "collector", "fixture"}


def _identity(row: Mapping[str, Any]) -> tuple[str, int, str, str] | None:
    build_id = row.get("build_id")
    process_id = row.get("process_id")
    session_id = row.get("session_id")
    generation_id = row.get("generation_id")
    if not (
        isinstance(build_id, str)
        and build_id.strip()
        and isinstance(process_id, int)
        and not isinstance(process_id, bool)
        and process_id > 0
        and isinstance(session_id, str)
        and session_id.strip()
        and isinstance(generation_id, str)
        and generation_id.strip()
    ):
        return None
    return build_id, process_id, session_id, generation_id


def _refresh(domain: str, reason: str) -> dict[str, Any]:
    return {
        "domain": domain,
        "kind": "refresh",
        "mutating": False,
        "reason": reason,
    }


def plan_catalog(
    catalog: Mapping[str, Any],
    states: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Validate a fresh catalog and produce only read-only recommendations."""

    if not isinstance(catalog, Mapping):
        return {"schema_version": SCHEMA_VERSION, "status": "unknown", "reason": "catalog_invalid", "actions": []}
    if catalog.get("schema_version") != SCHEMA_VERSION:
        return {"schema_version": SCHEMA_VERSION, "status": "unknown", "reason": "catalog_schema_mismatch", "actions": []}
    if catalog.get("fresh") is not True:
        return {"schema_version": SCHEMA_VERSION, "status": "unknown", "reason": "catalog_not_fresh", "actions": []}
    if catalog.get("authority") not in KNOWN_AUTHORITIES:
        return {"schema_version": SCHEMA_VERSION, "status": "unknown", "reason": "catalog_authority_invalid", "actions": []}
    catalog_identity = _identity(catalog)
    if catalog_identity is None:
        return {"schema_version": SCHEMA_VERSION, "status": "unknown", "reason": "catalog_identity_invalid", "actions": []}

    cards = catalog.get("cards")
    if not isinstance(cards, list) or not cards:
        return {"schema_version": SCHEMA_VERSION, "status": "unknown", "reason": "catalog_cards_missing", "actions": []}
    normalized_cards = []
    seen: set[str] = set()
    for card in cards:
        if not isinstance(card, Mapping):
            return {"schema_version": SCHEMA_VERSION, "status": "unknown", "reason": "catalog_card_invalid", "actions": []}
        domain = card.get("domain")
        if not isinstance(domain, str) or not domain.strip() or domain in seen:
            return {"schema_version": SCHEMA_VERSION, "status": "unknown", "reason": "catalog_domain_invalid", "actions": []}
        if card.get("phase") not in ALLOWED_PHASES:
            return {"schema_version": SCHEMA_VERSION, "status": "unknown", "reason": "catalog_phase_invalid", "actions": []}
        if card.get("identity_verified") is not True:
            return {"schema_version": SCHEMA_VERSION, "status": "unknown", "reason": "catalog_card_identity_unverified", "actions": []}
        seen.add(domain)
        normalized_cards.append({"domain": domain, "phase": card["phase"]})

    active = [card["domain"] for card in normalized_cards if card["phase"] == "active"]
    declared_active = catalog.get("active_domains")
    if declared_active != active:
        return {"schema_version": SCHEMA_VERSION, "status": "unknown", "reason": "active_domain_set_mismatch", "actions": []}

    state_map = states if isinstance(states, Mapping) else {}
    actions: list[dict[str, Any]] = []
    diagnostics: list[dict[str, Any]] = []
    for domain in active:
        state = state_map.get(domain)
        if not isinstance(state, Mapping):
            actions.append(_refresh(domain, "state_missing"))
            continue
        if state.get("fresh") is not True:
            actions.append(_refresh(domain, "state_not_fresh"))
            continue
        if _identity(state) != catalog_identity:
            actions.append(_refresh(domain, "state_identity_mismatch"))
            continue
        if state.get("status") in {"unknown", "unavailable", "indeterminate"}:
            actions.append(_refresh(domain, "state_unknown"))
            continue
        if state.get("status") == "pending":
            diagnostics.append({"domain": domain, "status": "pending", "reason": "awaiting_scoped_action"})
        elif state.get("status") == "clear":
            diagnostics.append({"domain": domain, "status": "clear", "reason": None})
        else:
            actions.append(_refresh(domain, "state_status_invalid"))

    return {
        "schema_version": SCHEMA_VERSION,
        "status": "verified",
        "reason": None,
        "identity": {
            "build_id": catalog_identity[0],
            "process_id": catalog_identity[1],
            "session_id": catalog_identity[2],
            "generation_id": catalog_identity[3],
        },
        "active_domains": list(active),
        "actions": deepcopy(actions),
        "diagnostics": diagnostics,
        "mutations_dispatched": 0,
    }


"""Command-line entry point for fixture validation."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

from .acceptance import validate_document
from .planner import plan_catalog


def _load(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("fixture_root_must_be_an_object")
    return value


def _report(document: dict[str, Any]) -> dict[str, Any]:
    if document.get("kind") == "catalog_plan":
        return plan_catalog(document.get("catalog"), document.get("states"))
    return validate_document(document)


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments and arguments[0] == "validate":
        arguments.pop(0)
    parser = argparse.ArgumentParser(description="Validate an offline research fixture.")
    parser.add_argument("input", type=Path, help="JSON fixture to validate")
    parser.add_argument("--output", type=Path, help="Optional JSON report path")
    args = parser.parse_args(arguments)
    try:
        result = _report(_load(args.input))
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        result = {"status": "error", "accepted": False, "reason": str(exc)}
        encoded = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
        print(encoded, end="")
        return 1
    encoded = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(encoded, encoding="utf-8")
    print(encoded, end="")
    return 0 if result.get("status") == "verified" and result.get("accepted", True) is not False else 2


if __name__ == "__main__":
    raise SystemExit(main())

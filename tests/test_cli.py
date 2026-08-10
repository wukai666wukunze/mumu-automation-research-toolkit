from __future__ import annotations

import json
from pathlib import Path

from automation_research_toolkit.cli import main


FIXTURES = Path(__file__).parents[1] / "examples" / "fixtures"


def test_cli_writes_deterministic_report(tmp_path, capsys) -> None:
    input_path = FIXTURES / "read_only_probe.json"
    first_path = tmp_path / "first.json"
    second_path = tmp_path / "second.json"

    assert main([str(input_path), "--output", str(first_path)]) == 0
    capsys.readouterr()
    assert main([str(input_path), "--output", str(second_path)]) == 0
    capsys.readouterr()

    assert first_path.read_text(encoding="utf-8") == second_path.read_text(encoding="utf-8")
    assert json.loads(first_path.read_text(encoding="utf-8"))["status"] == "verified"


def test_cli_accepts_catalog_plan(tmp_path, capsys) -> None:
    output_path = tmp_path / "plan.json"
    assert main([str(FIXTURES / "catalog_plan.json"), "--output", str(output_path)]) == 0
    capsys.readouterr()
    report = json.loads(output_path.read_text(encoding="utf-8"))
    assert report["mutations_dispatched"] == 0


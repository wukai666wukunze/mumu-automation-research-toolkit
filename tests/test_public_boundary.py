from __future__ import annotations

import ast
from pathlib import Path


SRC = Path(__file__).parents[1] / "src"
FORBIDDEN_IMPORTS = {"subprocess", "requests", "httpx", "frida", "adb"}
FORBIDDEN_TEXT = {"mumu", "gadget", ".apk", "device_serial", "access_token"}


def test_public_source_has_no_live_runtime_imports_or_markers() -> None:
    for path in SRC.rglob("*.py"):
        text = path.read_text(encoding="utf-8").casefold()
        assert not any(marker in text for marker in FORBIDDEN_TEXT), path
        tree = ast.parse(text, filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = {alias.name.split(".")[0] for alias in node.names}
                assert not names & FORBIDDEN_IMPORTS, path
            elif isinstance(node, ast.ImportFrom):
                assert (node.module or "").split(".")[0] not in FORBIDDEN_IMPORTS, path

"""The comment advisory names the file and line however long the path is.

Admitted under ADR 0017 D5 class (a), behaviour of executable code: the hook
runs as a node subprocess over a PreToolUse payload. A path past the hook's
display bound must keep its tail, because the file name and line are what the
reader acts on.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.unit._prose import REPO_ROOT

HOOK = REPO_ROOT / "hooks" / "comment-guard.js"


def test_a_long_path_keeps_its_file_name_and_line(tmp_path: Path) -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node not available")
    deep = tmp_path / ("d" * 150)
    deep.mkdir()
    target = deep / "app.js"
    payload = {
        "tool_name": "Write",
        "tool_input": {"file_path": str(target), "content": "const a = 1;\n// says what a is\n"},
    }
    proc = subprocess.run(
        [node, str(HOOK)], input=json.dumps(payload), text=True, capture_output=True, check=False
    )
    advice = str(json.loads(proc.stdout).get("hookSpecificOutput", {}).get("additionalContext", ""))
    assert "app.js:2" in advice, advice

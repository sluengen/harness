"""Exercise the push advisory with both shell line breaks and continuations."""

import json
import shutil
import subprocess

import pytest

from tests.unit._prose import REPO_ROOT

HOOK = REPO_ROOT / "hooks" / "push-target-guard.js"


@pytest.mark.parametrize(
    ("command", "warns"),
    [
        ("git push\nprintf dev", False),
        ("git push origin feature \\\\\nprintf dev", False),
        ("git push origin dev", True),
        ("git push origin \\\n  dev", True),
        ("git push origin de\\\nv", True),
        ("printf ready\ngit push origin dev", True),
    ],
)
def test_push_advisory_respects_shell_line_boundaries(command: str, warns: bool) -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node not available")
    payload = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(REPO_ROOT)}
    proc = subprocess.run(
        [node, str(HOOK)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    assert not proc.stderr
    output = json.loads(proc.stdout)
    if warns:
        advisory = output["hookSpecificOutput"]
        assert "This pushes to 'dev'" in advisory["additionalContext"]
        assert "permissionDecision" not in advisory
        assert output.get("continue", True) is True
    else:
        assert output == {"continue": True}

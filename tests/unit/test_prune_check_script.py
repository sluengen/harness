"""``scripts/prune-check.js``: the ledger prune's postcondition check.

``skills/tracker/references/ledger-prune.md`` verifies a prune by comparing the
read taken after it against the id list taken before it. A script makes that
comparison so a wrong delete is reported every time.

What is measured here, one case per finding the ticket names:

* **Clean** (AC-1). Every pruned id gone, every other id still there, both
  reads complete: exit 0.
* **missing** (AC-1). A pruned id still present after.
* **extra** (AC-1). An id on the before list that was not pruned, absent after.
* **truncated** (AC-1). A read the caller says did not reach the end, named per
  read.
* **unknown** (AC-1a). A pruned id the before read never returned.
* **Identity, not count.** One pruned id kept and one other id lost leaves the
  count right and both ids wrong; both are named.
* **Usage and failure to run.** A missing or malformed flag is a usage error,
  an unreadable file is a failure to run, and neither prints a verdict.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.unit._prose import REPO_ROOT

SCRIPT = REPO_ROOT / "scripts" / "prune-check.js"

BEFORE = ["101", "102", "103", "104", "105"]


def _node() -> str:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node not available")
    return node


def _run(tmp_path: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [_node(), str(SCRIPT), *args],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=60,
    )


def _write(tmp_path: Path, name: str, text: str) -> str:
    path = tmp_path / name
    path.write_text(text)
    return str(path)


def _check(
    tmp_path: Path,
    before: list[str],
    after: list[str],
    pruned: list[str],
    *,
    before_complete: str = "true",
    after_complete: str = "true",
) -> tuple[int, dict[str, Any]]:
    proc = _run(
        tmp_path,
        "--before", _write(tmp_path, "before.txt", "\n".join(before) + "\n"),
        "--after", _write(tmp_path, "after.txt", "\n".join(after) + "\n"),
        "--pruned", _write(tmp_path, "pruned.txt", "\n".join(pruned) + "\n"),
        "--before-complete", before_complete,
        "--after-complete", after_complete,
    )
    assert proc.returncode in (0, 1), f"exit {proc.returncode}: {proc.stderr}"
    assert proc.stdout.count("\n") == 1, proc.stdout
    payload: dict[str, Any] = json.loads(proc.stdout)
    return proc.returncode, payload


def _findings(payload: dict[str, Any]) -> dict[str, Any]:
    return {key: payload[key] for key in ("missing", "extra", "unknown", "truncated")}


NONE: dict[str, list[str]] = {"missing": [], "extra": [], "unknown": [], "truncated": []}


def test_a_clean_prune_exits_zero(tmp_path: Path) -> None:
    code, payload = _check(tmp_path, BEFORE, ["101", "103", "105"], ["102", "104"])
    assert (code, payload["result"]) == (0, "clean")
    assert _findings(payload) == NONE


def test_a_pruned_id_still_present_is_missing(tmp_path: Path) -> None:
    code, payload = _check(tmp_path, BEFORE, ["101", "102", "103", "105"], ["102", "104"])
    assert (code, payload["result"]) == (1, "failed")
    assert _findings(payload) == {**NONE, "missing": ["102"]}


def test_a_kept_id_gone_is_extra(tmp_path: Path) -> None:
    code, payload = _check(tmp_path, BEFORE, ["101", "105"], ["102", "104"])
    assert (code, payload["result"]) == (1, "failed")
    assert _findings(payload) == {**NONE, "extra": ["103"]}


def test_a_truncated_after_read_is_named(tmp_path: Path) -> None:
    code, payload = _check(
        tmp_path, BEFORE, ["101", "103", "105"], ["102", "104"], after_complete="false"
    )
    assert (code, payload["result"]) == (1, "failed")
    assert _findings(payload) == {**NONE, "truncated": ["after"]}


def test_a_truncated_before_read_is_named(tmp_path: Path) -> None:
    code, payload = _check(
        tmp_path, BEFORE, ["101", "103", "105"], ["102", "104"], before_complete="false"
    )
    assert (code, payload["result"]) == (1, "failed")
    assert _findings(payload) == {**NONE, "truncated": ["before"]}


def test_a_pruned_id_the_before_read_never_returned_is_unknown(tmp_path: Path) -> None:
    code, payload = _check(tmp_path, BEFORE, ["101", "103", "105"], ["102", "104", "999"])
    assert (code, payload["result"]) == (1, "failed")
    assert _findings(payload) == {**NONE, "unknown": ["999"]}


def test_identities_are_compared_not_a_count(tmp_path: Path) -> None:
    code, payload = _check(tmp_path, BEFORE, ["101", "102", "105"], ["102", "104"])
    assert (code, payload["result"]) == (1, "failed")
    assert _findings(payload) == {**NONE, "missing": ["102"], "extra": ["103"]}


def test_every_finding_is_reported_in_one_run_in_input_order(tmp_path: Path) -> None:
    code, payload = _check(
        tmp_path,
        BEFORE,
        ["105", "104", "102"],
        ["104", "102", "998", "997"],
        before_complete="false",
        after_complete="false",
    )
    assert code == 1
    assert _findings(payload) == {
        "missing": ["104", "102"],
        "extra": ["101", "103"],
        "unknown": ["998", "997"],
        "truncated": ["before", "after"],
    }


def test_ids_match_whole_after_trimming_and_blank_lines_are_skipped(
    tmp_path: Path,
) -> None:
    proc = _run(
        tmp_path,
        "--before", _write(tmp_path, "b.txt", "12\n120\n 7 \n\n"),
        "--after", _write(tmp_path, "a.txt", "120\r\n7\n\n"),
        "--pruned", _write(tmp_path, "p.txt", "\n12\n12\n"),
        "--before-complete", "true",
        "--after-complete", "true",
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert json.loads(proc.stdout)["result"] == "clean"


@pytest.mark.parametrize(
    "drop, replace",
    [
        ("--after", None),
        ("--before-complete", None),
        (None, ("--after-complete", "yes")),
    ],
)
def test_a_missing_or_malformed_flag_is_a_usage_error(
    tmp_path: Path, drop: str | None, replace: tuple[str, str] | None
) -> None:
    flags = {
        "--before": _write(tmp_path, "b.txt", "1\n"),
        "--after": _write(tmp_path, "a.txt", "1\n"),
        "--pruned": _write(tmp_path, "p.txt", "\n"),
        "--before-complete": "true",
        "--after-complete": "true",
    }
    if drop is not None:
        del flags[drop]
    if replace is not None:
        flags[replace[0]] = replace[1]
    proc = _run(tmp_path, *[part for pair in flags.items() for part in pair])
    assert proc.returncode == 64, proc.stdout + proc.stderr
    assert proc.stdout == ""
    assert proc.stderr.startswith("prune-check: ")


def test_an_unreadable_file_is_a_failure_to_run(tmp_path: Path) -> None:
    proc = _run(
        tmp_path,
        "--before", str(tmp_path / "absent.txt"),
        "--after", _write(tmp_path, "a.txt", "1\n"),
        "--pruned", _write(tmp_path, "p.txt", "\n"),
        "--before-complete", "true",
        "--after-complete", "true",
    )
    assert proc.returncode == 3, proc.stdout + proc.stderr
    assert proc.stdout == ""
    assert proc.stderr.startswith("prune-check: ")

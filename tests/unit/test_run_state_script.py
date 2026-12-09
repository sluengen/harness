"""``scripts/run-state.js``: the one writer of ``.harness/run.json``.

A build used to rewrite the run state by hand, and a hand-written file that
drifts from the field table is the malformed-file hold, or worse, a lock that is
silently off. The script makes each write valid by construction.

What is measured here, and why each matters:

* **``set`` creates and updates, carrying what it does not know** (AC-1): a later
  writer never drops a field an earlier one set, ``version`` is ``1`` on a file
  made from nothing, ``updated_at`` is restamped on every write, and each value
  takes the type the field table gives it.
* **An invalid write is refused and changes nothing** (AC-2): an unknown stage, a
  version other than the supported one, a malformed file already there, an
  unknown key and a mistyped value each exit non-zero with the file's bytes, or
  its absence, exactly as they were.
* **The hook reads what the script writes** (AC-3): a file written with
  ``tests_locked=true`` makes ``hooks/test-lock-guard.js`` refuse an edit to a
  committed test, and ``tests_locked=false`` lets it through.
* **The stage vocabulary and the field names have one spelling**: the script
  accepts every stage the block under ``## Stages`` in ``run-state.md`` lists,
  and in a copied plugin root whose block names one more stage, or whose
  *Fields* table names one more field, it accepts that one too.

These run the script against fixture checkouts, which is right for a script whose
operand is the repo it is pointed at; the index rule in ``.claude/rules/scripts.md``
governs guards over what ships, and this is not one.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from tests._gitutil import indexed_text
from tests.unit._prose import REPO_ROOT

SCRIPT = REPO_ROOT / "scripts" / "run-state.js"
HOOK = REPO_ROOT / "hooks" / "test-lock-guard.js"
VOCABULARY = "skills/build/references/run-state.md"
STAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$")


def _node() -> str:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node not available")
    return node


def _repo(tmp_path: Path) -> Path:
    """A checkout declaring ``tests/`` whose base commit carries one test."""
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    (repo / "harness.yaml").write_text("repo:\n  name: fixture\npaths:\n  tests: tests/\n")
    (repo / "tests" / "test_existing.py").write_text("x = 1\n")
    for cmd in (
        ["git", "init", "-q", "-b", "main"],
        ["git", "config", "user.email", "t@example.com"],
        ["git", "config", "user.name", "t"],
        ["git", "add", "-A"],
        ["git", "commit", "-q", "-m", "fixture"],
    ):
        subprocess.run(cmd, cwd=repo, capture_output=True, check=True)
    return repo


def _run(
    *args: str, cwd: Path | None = None, script: Path = SCRIPT
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [_node(), str(script), *args],
        capture_output=True,
        text=True,
        cwd=cwd,
        check=False,
    )


def _set(repo: Path, *pairs: str) -> subprocess.CompletedProcess[str]:
    return _run("set", *pairs, "--repo", str(repo))


def _file(repo: Path) -> Path:
    return repo / ".harness" / "run.json"


def _state(repo: Path) -> dict[str, Any]:
    loaded = json.loads(_file(repo).read_text())
    assert isinstance(loaded, dict)
    return loaded


def _write(repo: Path, body: str) -> None:
    _file(repo).parent.mkdir(exist_ok=True)
    _file(repo).write_text(body)


def _head(repo: Path) -> str:
    return subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True, check=True
    ).stdout.strip()


def _stages() -> list[str]:
    """The vocabulary as ``run-state.md`` spells it, read from the index."""
    text = indexed_text(VOCABULARY)
    block = text.split("## Stages", 1)[1].split("```", 2)[1]
    return [word for word in re.split(r"[\s·]+", block) if word]


def test_set_creates_the_file_at_version_one_with_a_stamp(tmp_path: Path) -> None:
    """AC-1 — a run with no file gets one, valid, from its first write."""
    repo = _repo(tmp_path)
    before = datetime.now(UTC).replace(microsecond=0)

    proc = _set(repo, "ticket=862", "stage=tests", "tests_locked=false")

    assert proc.returncode == 0, proc.stderr
    state = _state(repo)
    assert state["version"] == 1
    assert state["ticket"] == "862"
    assert state["stage"] == "tests"
    assert state["tests_locked"] is False
    assert STAMP.match(state["updated_at"]), state["updated_at"]
    stamped = datetime.fromisoformat(state["updated_at"].replace("Z", "+00:00"))
    assert before <= stamped <= datetime.now(UTC)
    assert proc.stdout.count("\n") == 1
    assert json.loads(proc.stdout) == state


def test_set_updates_and_carries_the_keys_it_does_not_know(tmp_path: Path) -> None:
    """AC-1 — a later writer never drops a field an earlier one set."""
    repo = _repo(tmp_path)
    _write(
        repo,
        json.dumps(
            {
                "version": 1,
                "ticket": "1",
                "stage": "tests",
                "tests_locked": False,
                "future_field": {"nested": [1, "two"]},
                "updated_at": "2000-01-01T00:00:00Z",
            }
        ),
    )

    proc = _set(repo, "stage=implement", "tests_locked=true")

    assert proc.returncode == 0, proc.stderr
    state = _state(repo)
    assert state["future_field"] == {"nested": [1, "two"]}
    assert state["ticket"] == "1"
    assert state["stage"] == "implement"
    assert state["tests_locked"] is True
    assert state["updated_at"] != "2000-01-01T00:00:00Z"
    assert sorted(p.name for p in _file(repo).parent.iterdir()) == ["run.json"]


@pytest.mark.parametrize(
    ("pair", "key", "value"),
    [
        ("ticket=null", "ticket", None),
        ("ticket=0123", "ticket", "0123"),
        ("lane=fix", "lane", "fix"),
        ("lane=feature", "lane", "feature"),
        ("reviewed_tree=null", "reviewed_tree", None),
        (
            "reviewed_tree=4b825dc642cb6eb9a060e54bf8d69288fbee4904",
            "reviewed_tree",
            "4b825dc642cb6eb9a060e54bf8d69288fbee4904",
        ),
        (
            "base_commit=0123456789abcdef0123456789abcdef01234567",
            "base_commit",
            "0123456789abcdef0123456789abcdef01234567",
        ),
        ("verdict=PASS", "verdict", "PASS"),
        ("verdict=null", "verdict", None),
        ("review_cycles=0", "review_cycles", 0),
        ("review_cycles=2", "review_cycles", 2),
        ("engine=codex", "engine", "codex"),
        ("version=1", "version", 1),
    ],
)
def test_each_value_takes_the_type_its_field_declares(
    tmp_path: Path, pair: str, key: str, value: object
) -> None:
    """AC-1 — values arrive as text and are stored as the field table types them."""
    repo = _repo(tmp_path)

    proc = _set(repo, pair)

    assert proc.returncode == 0, proc.stderr
    assert _state(repo)[key] == value
    assert type(_state(repo)[key]) is type(value)


def test_the_file_is_found_at_the_checkout_root_from_a_subdirectory(tmp_path: Path) -> None:
    """The writer resolves the file where the hook looks for it."""
    repo = _repo(tmp_path)

    proc = _set(repo / "tests", "stage=setup")

    assert proc.returncode == 0, proc.stderr
    assert _state(repo)["stage"] == "setup"
    assert not (repo / "tests" / ".harness").exists()


def test_the_working_directory_is_the_default_checkout(tmp_path: Path) -> None:
    repo = _repo(tmp_path)

    proc = _run("set", "stage=ground", cwd=repo)

    assert proc.returncode == 0, proc.stderr
    assert _state(repo)["stage"] == "ground"


@pytest.mark.parametrize("stage", _stages())
def test_every_stage_the_vocabulary_lists_is_accepted(tmp_path: Path, stage: str) -> None:
    repo = _repo(tmp_path)

    proc = _set(repo, f"stage={stage}")

    assert proc.returncode == 0, proc.stderr
    assert _state(repo)["stage"] == stage


def test_the_vocabulary_read_is_the_one_in_run_state_md(tmp_path: Path) -> None:
    """A stage added to the block is accepted with no second edit anywhere."""
    root = tmp_path / "plugin"
    for rel in ("scripts/run-state.js", "hooks/test-lock-guard.js", VOCABULARY):
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO_ROOT / rel, target)
    doc = root / VOCABULARY
    doc.write_text(doc.read_text().replace("setup · ", "setup · rehearse · ", 1))
    repo = _repo(tmp_path)

    copied = root / "scripts" / "run-state.js"
    accepted = _run("set", "stage=rehearse", "--repo", str(repo), script=copied)

    assert accepted.returncode == 0, accepted.stderr
    assert _state(repo)["stage"] == "rehearse"
    refused = _set(repo, "stage=rehearse")
    assert refused.returncode == 2


def test_the_fields_read_are_the_ones_the_table_in_run_state_md_names(tmp_path: Path) -> None:
    """A field added to the table is accepted with no second edit anywhere."""
    root = tmp_path / "plugin"
    for rel in ("scripts/run-state.js", "hooks/test-lock-guard.js", VOCABULARY):
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO_ROOT / rel, target)
    doc = root / VOCABULARY
    row = "| `engine` |"
    doc.write_text(doc.read_text().replace(row, "| `rehearsals` | how many |\n" + row, 1))
    repo = _repo(tmp_path)

    copied = root / "scripts" / "run-state.js"
    accepted = _run("set", "rehearsals=3", "--repo", str(repo), script=copied)

    assert accepted.returncode == 0, accepted.stderr
    assert _state(repo)["rehearsals"] == 3
    refused = _set(repo, "rehearsals=4")
    assert refused.returncode == 2
    assert _state(repo)["rehearsals"] == 3


def test_a_vocabulary_it_cannot_read_stops_the_script(tmp_path: Path) -> None:
    """No block, no guess: the script never falls back to accepting any stage."""
    root = tmp_path / "plugin"
    for rel in ("scripts/run-state.js", "hooks/test-lock-guard.js"):
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO_ROOT / rel, target)
    doc = root / VOCABULARY
    doc.parent.mkdir(parents=True)
    doc.write_text("# Run state\n\nNo stages here.\n")
    repo = _repo(tmp_path)

    proc = _run("set", "stage=tests", "--repo", str(repo), script=root / "scripts/run-state.js")

    assert proc.returncode == 3
    assert not _file(repo).exists()


_VALID = json.dumps({"version": 1, "ticket": "9", "stage": "tests", "tests_locked": False}) + "\n"


@pytest.mark.parametrize(
    ("existing", "pair"),
    [
        (None, "stage=bogus"),
        (_VALID, "stage=bogus"),
        (_VALID, "stage=Tests"),
        (None, "version=2"),
        (_VALID, "version=2"),
        (_VALID, "version=one"),
        (json.dumps({"version": 2, "stage": "tests"}), "stage=implement"),
        (json.dumps({"stage": "tests"}), "stage=implement"),
        ("not json at all", "stage=tests"),
        ("[1, 2]", "stage=tests"),
        ("null", "stage=tests"),
        (json.dumps({"version": 1, "stage": "retired"}), "ticket=1"),
        (json.dumps({"version": 1, "tests_locked": "true"}), "stage=implement"),
        (_VALID, "tests_locked=yes"),
        (_VALID, "tests_locked=True"),
        (_VALID, "test_locked=true"),
        (_VALID, "updated_at=2026-01-01T00:00:00Z"),
        (_VALID, "lane=fast"),
        (_VALID, "lane=trivial"),
        (_VALID, "base_commit="),
        (_VALID, "base_commit=HEAD"),
        (_VALID, "engine=gpt"),
        (_VALID, "ticket="),
    ],
)
def test_an_invalid_write_is_refused_and_changes_nothing(
    tmp_path: Path, existing: str | None, pair: str
) -> None:
    """AC-2 — the hook never reads an invalid run state, and a refusal is not a write."""
    repo = _repo(tmp_path)
    if existing is not None:
        _write(repo, existing)

    proc = _set(repo, "ticket=7", pair) if not pair.startswith("ticket") else _set(repo, pair)

    assert proc.returncode == 2, (proc.stdout, proc.stderr)
    answer = json.loads(proc.stdout)
    assert answer["status"] == "invalid"
    assert answer["reason"]
    if existing is None:
        assert not _file(repo).exists()
    else:
        assert _file(repo).read_text() == existing
    left = sorted(p.name for p in _file(repo).parent.glob("*"))
    assert left == ([] if existing is None else ["run.json"])


@pytest.mark.parametrize(
    "args",
    [
        [],
        ["get"],
        ["set"],
        ["set", "stage"],
        ["set", "=tests"],
        ["set", "stage=tests", "stage=implement"],
        ["set", "stage=tests", "--repo"],
        ["set", "stage=tests", "--bogus", "x"],
    ],
)
def test_a_malformed_command_line_is_a_usage_error(tmp_path: Path, args: list[str]) -> None:
    repo = _repo(tmp_path)
    _write(repo, _VALID)

    proc = _run(*args, cwd=repo)

    assert proc.returncode == 64, (proc.stdout, proc.stderr)
    assert proc.stdout == ""
    assert _file(repo).read_text() == _VALID


def test_outside_a_checkout_the_script_cannot_run(tmp_path: Path) -> None:
    """No hook would ever read a file written outside a checkout."""
    outside = tmp_path / "nowhere"
    outside.mkdir()

    proc = _set(outside, "stage=tests")

    assert proc.returncode == 3
    assert not (outside / ".harness").exists()


def _hook(repo: Path, rel: str) -> subprocess.CompletedProcess[str]:
    payload = {"tool_name": "Edit", "cwd": str(repo), "tool_input": {"file_path": str(repo / rel)}}
    return subprocess.run(
        [_node(), str(HOOK)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        cwd=repo,
        check=False,
    )


def _denied(proc: subprocess.CompletedProcess[str]) -> bool:
    assert proc.returncode == 0, proc.stderr
    assert "fail-open" not in proc.stderr, proc.stderr
    decision = json.loads(proc.stdout).get("hookSpecificOutput", {}).get("permissionDecision")
    return bool(decision == "deny")


@pytest.mark.parametrize("lane", ["fix", "change", "feature"])
def test_the_hook_reads_a_lock_the_script_wrote_as_locked(tmp_path: Path, lane: str) -> None:
    """AC-3 — writer and reader agree on the format, through the hook itself."""
    repo = _repo(tmp_path)
    written = _set(
        repo,
        "ticket=862",
        f"lane={lane}",
        "stage=implement",
        "tests_locked=true",
        f"base_commit={_head(repo)}",
    )
    assert written.returncode == 0, written.stderr

    assert _denied(_hook(repo, "tests/test_existing.py"))


def test_the_hook_reads_a_released_lock_the_script_wrote_as_released(tmp_path: Path) -> None:
    """AC-3's counter-case: the same file with the lock off admits the edit."""
    repo = _repo(tmp_path)
    armed = ("lane=change", "stage=implement", "tests_locked=true", f"base_commit={_head(repo)}")
    for pairs in (armed, ("stage=tests", "tests_locked=false")):
        assert _set(repo, *pairs).returncode == 0

    assert not _denied(_hook(repo, "tests/test_existing.py"))

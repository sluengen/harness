"""``scripts/lock-coverage.js``: what the test lock does not govern, and whether a frozen test moved.

``/build`` reports, before it arms the lock, the tracked test-shaped files the
declaration leaves ungoverned and a declaration that is absent, unreadable or
unusable. It also refuses a ``dev`` hand-back whose diff touches a governed test.
Both are glob matching, and the test-lock hook already owns the predicate, so the
script imports it rather than restating it.

What is measured here, and why each matters:

* **The report names exactly the gap.** Every test-shaped pattern ``build``
  names (``*.test.*``, ``*.spec.*``, ``test_*``, ``*_test.*``, and a file under a
  ``tests``, ``test`` or ``__tests__`` directory) appears in the fixture,
  governed and ungoverned, beside lookalikes that are not test-shaped and an
  untracked test that is not in the tree. A missed lock gap is the failure.
* **Each declaration state is reported as itself.** ``ok``, ``absent``,
  ``unreadable`` and ``unusable`` each print their own name, and a non-ok state
  leaves every test-shaped file ungoverned, which is what the hook enforces then.
* **``--changed`` refuses a hand-back that edited a frozen test** with exit 1 and
  the path, including a test moved out of the governed set, and exits 0 when only
  ungoverned or source files changed.

These read fixture working trees, which is right for a script whose operand is
the checkout it is pointed at; the index rule in ``.claude/rules/scripts.md``
governs guards over what ships, and this is not one.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.unit._prose import REPO_ROOT

SCRIPT = REPO_ROOT / "scripts" / "lock-coverage.js"

GOVERNED_BY_GLOB = ("src/a.test.ts",)

UNGOVERNED_UNDER_ROOT = (
    "src/b.spec.ts",
    "src/test_c.py",
    "src/d_test.go",
    "src/nested/e.spec.js",
)

TEST_SHAPED_OUTSIDE_ROOT = (
    "tests/helper.py",
    "lib/test/f.rb",
    "web/__tests__/g.js",
    "pkg/h.test.mjs",
)

NOT_TEST_SHAPED = (
    "src/app.ts",
    "src/testing.ts",
    "src/contest_x.py",
    "attest/h.py",
    "latest/i.py",
    "src/fixture.tests",
    "README.md",
)

ALL_TEST_SHAPED = GOVERNED_BY_GLOB + UNGOVERNED_UNDER_ROOT + TEST_SHAPED_OUTSIDE_ROOT


def _node() -> str:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node not available")
    return node


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=repo, capture_output=True, text=True, check=True
    ).stdout.strip()


def _init_repo(repo: Path) -> None:
    """Make ``repo`` a repository with one commit on ``main``.

    The branch is a literal token because
    ``test_fixture_git_init_declares_its_branch`` reads argv constants.
    """
    for cmd in (
        ["git", "init", "-b", "main"],
        ["git", "config", "user.email", "t@example.com"],
        ["git", "config", "user.name", "t"],
        ["git", "add", "-A"],
        ["git", "commit", "-q", "-m", "fixture"],
    ):
        subprocess.run(cmd, cwd=repo, capture_output=True, check=True)


def _commit(repo: Path, message: str) -> str:
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", message)
    return _git(repo, "rev-parse", "HEAD")


def _repo(tmp_path: Path, *, paths_block: str | None) -> Path:
    """A repository carrying every fixture path, with ``paths_block`` as its declaration.

    ``None`` writes a ``harness.yaml`` with no ``paths:`` block, the absent case.
    """
    repo = tmp_path / "repo"
    repo.mkdir()
    config = "repo:\n  name: fixture\n"
    if paths_block is not None:
        config += "paths:\n" + paths_block
    (repo / "harness.yaml").write_text(config, encoding="utf-8")
    for rel in ALL_TEST_SHAPED + NOT_TEST_SHAPED:
        target = repo / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("fixture\n", encoding="utf-8")
    _init_repo(repo)
    untracked = repo / "src" / "untracked.test.ts"
    untracked.write_text("fixture\n", encoding="utf-8")
    other = repo / "tests" / "test_untracked.py"
    other.write_text("fixture\n", encoding="utf-8")
    return repo


OK_WITH_GLOBS = '  tests: src/\n  test_files: "*.test.ts"\n'
OK_ROOT_ONLY = "  tests: src/\n"
UNREADABLE = "  tests: [src/, lib/]\n"
UNUSABLE = '  tests: src/\n  test_files: "src/**/*.test.ts"\n'


def _run(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [_node(), str(SCRIPT), *args],
        capture_output=True,
        text=True,
        cwd=cwd or REPO_ROOT,
        check=False,
    )


def _report(repo: Path) -> dict[str, object]:
    proc = _run("--repo", str(repo))
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.splitlines()
    assert len(lines) == 1, f"one JSON object on one line, got {proc.stdout!r}"
    out = json.loads(lines[0])
    assert isinstance(out, dict)
    return out


def test_the_report_names_exactly_the_tracked_test_shaped_files_the_globs_leave_out(
    tmp_path: Path,
) -> None:
    """Every pattern, governed and not, beside lookalikes and untracked tests."""
    repo = _repo(tmp_path, paths_block=OK_WITH_GLOBS)
    out = _report(repo)
    assert out["declaration"] == "ok"
    assert out["ungoverned"] == sorted(UNGOVERNED_UNDER_ROOT + TEST_SHAPED_OUTSIDE_ROOT)


def test_a_root_without_globs_governs_everything_under_it(tmp_path: Path) -> None:
    """The shipped rule: absent globs govern every file under a declared root."""
    repo = _repo(tmp_path, paths_block=OK_ROOT_ONLY)
    out = _report(repo)
    assert out["declaration"] == "ok"
    assert out["ungoverned"] == sorted(TEST_SHAPED_OUTSIDE_ROOT)


@pytest.mark.parametrize(
    ("paths_block", "state"),
    [(None, "absent"), (UNREADABLE, "unreadable"), (UNUSABLE, "unusable")],
)
def test_a_declaration_the_lock_cannot_use_is_named_and_governs_nothing(
    tmp_path: Path, paths_block: str | None, state: str
) -> None:
    repo = _repo(tmp_path, paths_block=paths_block)
    out = _report(repo)
    assert out["declaration"] == state
    assert out["ungoverned"] == sorted(ALL_TEST_SHAPED)


def test_changed_refuses_a_hand_back_that_edited_a_governed_test(tmp_path: Path) -> None:
    repo = _repo(tmp_path, paths_block=OK_WITH_GLOBS)
    base = _git(repo, "rev-parse", "HEAD")
    (repo / "src" / "a.test.ts").write_text("weakened\n", encoding="utf-8")
    (repo / "src" / "app.ts").write_text("implemented\n", encoding="utf-8")
    head = _commit(repo, "edit the frozen test")
    proc = _run("--repo", str(repo), "--changed", base, head)
    assert proc.returncode == 1, proc.stderr
    out = json.loads(proc.stdout)
    assert out == {"declaration": "ok", "changed": ["src/a.test.ts"]}


def test_changed_refuses_a_governed_test_moved_out_of_the_governed_set(tmp_path: Path) -> None:
    """A move is an edit: the old name leaves the governed set, so it is named."""
    repo = _repo(tmp_path, paths_block=OK_WITH_GLOBS)
    base = _git(repo, "rev-parse", "HEAD")
    (repo / "elsewhere").mkdir()
    _git(repo, "mv", "src/a.test.ts", "elsewhere/a.test.ts")
    head = _commit(repo, "move the frozen test away")
    proc = _run("--repo", str(repo), "--changed", base, head)
    assert proc.returncode == 1, proc.stderr
    assert json.loads(proc.stdout)["changed"] == ["src/a.test.ts"]


def test_changed_passes_a_hand_back_that_touched_only_ungoverned_and_source_files(
    tmp_path: Path,
) -> None:
    repo = _repo(tmp_path, paths_block=OK_WITH_GLOBS)
    base = _git(repo, "rev-parse", "HEAD")
    (repo / "src" / "b.spec.ts").write_text("edited\n", encoding="utf-8")
    (repo / "tests" / "helper.py").write_text("edited\n", encoding="utf-8")
    (repo / "src" / "app.ts").write_text("implemented\n", encoding="utf-8")
    (repo / "src" / "new.test.ts").write_text("added after the freeze\n", encoding="utf-8")
    head = _commit(repo, "implement")
    proc = _run("--repo", str(repo), "--changed", base, head)
    assert proc.returncode == 0, proc.stderr
    assert json.loads(proc.stdout) == {"declaration": "ok", "changed": []}


def test_changed_with_no_usable_declaration_exits_zero_and_says_why(tmp_path: Path) -> None:
    """The hook enforced nothing, so no test was frozen; the state is still printed."""
    repo = _repo(tmp_path, paths_block=UNUSABLE)
    base = _git(repo, "rev-parse", "HEAD")
    (repo / "src" / "a.test.ts").write_text("edited\n", encoding="utf-8")
    head = _commit(repo, "edit")
    proc = _run("--repo", str(repo), "--changed", base, head)
    assert proc.returncode == 0, proc.stderr
    assert json.loads(proc.stdout) == {"declaration": "unusable", "changed": []}


def test_a_directory_that_is_not_a_work_tree_is_refused(tmp_path: Path) -> None:
    proc = _run("--repo", str(tmp_path))
    assert proc.returncode == 2
    assert json.loads(proc.stdout)["case"] == "not-a-work-tree"


def test_a_commit_that_does_not_resolve_is_refused(tmp_path: Path) -> None:
    repo = _repo(tmp_path, paths_block=OK_WITH_GLOBS)
    proc = _run("--repo", str(repo), "--changed", "HEAD", "no-such-commit")
    assert proc.returncode == 2
    assert json.loads(proc.stdout)["case"] == "unresolved-commit"


@pytest.mark.parametrize(
    "argv",
    [
        [],
        ["--repo"],
        ["--repo", ".", "--changed", "HEAD"],
        ["--repo", ".", "--bogus"],
    ],
)
def test_a_usage_error_exits_64_with_nothing_on_stdout(argv: list[str]) -> None:
    proc = _run(*argv)
    assert proc.returncode == 64
    assert proc.stdout == ""

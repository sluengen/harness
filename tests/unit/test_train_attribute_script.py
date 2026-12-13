"""``scripts/train-attribute.js``: which boarded ticket a red train's failure names.

When a landing train's batch gate is red and the integration tip is green, the
train asks whether the failure names a ticket: a failing path that is in exactly
one boarded ticket's diff against the base. The named ticket lands last in the
fallback and is ejected if the fallback ends before its own gate, so a wrong
answer ejects a ticket the failure does not belong to.

What is measured here, and why each matters:

* **Exactly one ticket names it** (AC-1). A failing path in one boarded diff names
  that ticket; in none, or in more than one, the answer is ``none``. The rule
  counts tickets, so failing paths that fall in two different diffs are ``none``.
* **The diff runs from the merge base.** A path the base changed after a branch
  was cut is not in that branch's diff, which a two-dot diff gets wrong.
* **A refusal is never ``none``** (AC-3). An unresolvable ref, a branch with no
  merge base, or a directory outside a checkout exits 2 with a ``case``,
  because ``none`` would let a red ticket ride the next train.
* **A failing path is repository-relative.** An absolute path inside the
  checkout is stripped to its repository-relative form, the checkout reached
  through a symlink included; an absolute path outside it, or a relative one
  that escapes, could never match and would answer ``none`` for the wrong
  reason, so it is usage.

* **A park branch is a candidate like a ticket** (#873). Passed as ``--park
  park/<name>=<commit>``, a park branch whose diff alone holds the failing path
  is named with ``ticket: null``, so the train can leave it out rather than fall
  back. One that holds a failing path beside a ticket makes the answer
  ``several``, so no ticket is ejected on the batch's evidence for a park
  branch's red.

The base is ``trunk`` rather than ``dev``, so a script that assumed the
integration branch's name fails.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.unit._prose import REPO_ROOT

SCRIPT = REPO_ROOT / "scripts" / "train-attribute.js"


def _node() -> str:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node not available")
    return node


def _git(cwd: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout.strip()


def _write(repo: Path, rel: str, text: str) -> None:
    target = repo / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text)
    _git(repo, "add", rel)


def _branch(repo: Path, name: str, files: dict[str, str]) -> None:
    _git(repo, "checkout", "-q", "-b", name, "trunk")
    for rel, text in files.items():
        _write(repo, rel, text)
    _git(repo, "commit", "-q", "-m", name)
    _git(repo, "checkout", "-q", "trunk")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """A base ``trunk`` and three ticket branches, two of which share a path."""
    root = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", "-b", "trunk", str(root)], check=True)
    _write(root, "shared/util.py", "base\n")
    _write(root, "old.py", "old\n")
    _git(root, "commit", "-q", "-m", "base")
    _branch(root, "t1", {"src/one.py": "one\n", "tests/unit/test_one.py": "t\n"})
    _branch(root, "t2", {"src/two.py": "two\n", "shared/util.py": "two\n"})
    _branch(root, "t3", {"src/three.py": "three\n", "shared/util.py": "three\n"})
    return root


BOARD = ["--branch", "101=t1", "--branch", "102=t2", "--branch", "103=t3"]


def _run(cwd: Path, *args: str) -> tuple[int, dict[str, Any], str]:
    proc = subprocess.run(
        [_node(), str(SCRIPT), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=60,
    )
    payload: dict[str, Any] = {}
    if proc.returncode in (0, 2) and proc.stdout.strip():
        payload = json.loads(proc.stdout)
    return proc.returncode, payload, proc.stderr


def _attribute(repo: Path, *failing: str, board: list[str] = BOARD) -> tuple[int, dict[str, Any]]:
    args: list[str] = ["--repo", str(repo), "--base", "trunk", *board]
    for path in failing:
        args += ["--failing", path]
    code, payload, err = _run(repo, *args)
    assert code in (0, 2), f"exit {code}: {err}"
    return code, payload


def test_a_path_in_exactly_one_diff_names_that_ticket(repo: Path) -> None:
    code, payload = _attribute(repo, "tests/unit/test_one.py")
    assert code == 0
    assert payload["case"] == "named"
    assert payload["ticket"] == "101"
    assert payload["branch"] == "t1"
    assert payload["matches"] == {"101": ["tests/unit/test_one.py"]}


def test_the_named_ticket_is_the_one_whose_diff_holds_the_path(repo: Path) -> None:
    code, payload = _attribute(repo, "src/three.py")
    assert (code, payload["case"], payload["ticket"]) == (0, "named", "103")


def test_a_path_in_no_diff_names_nothing(repo: Path) -> None:
    code, payload = _attribute(repo, "src/elsewhere.py")
    assert code == 0
    assert payload["case"] == "none"
    assert payload["ticket"] is None
    assert payload["reason"] == "no-match"
    assert payload["matches"] == {}


def test_a_path_in_two_diffs_names_nothing(repo: Path) -> None:
    code, payload = _attribute(repo, "shared/util.py")
    assert code == 0
    assert payload["case"] == "none"
    assert payload["ticket"] is None
    assert payload["reason"] == "several"
    assert sorted(payload["matches"]) == ["102", "103"]


def test_failing_paths_in_two_different_diffs_name_nothing(repo: Path) -> None:
    code, payload = _attribute(repo, "src/one.py", "src/two.py")
    assert (code, payload["case"], payload["reason"]) == (0, "none", "several")
    assert payload["matches"] == {"101": ["src/one.py"], "102": ["src/two.py"]}


def test_several_failing_paths_in_one_diff_name_that_ticket(repo: Path) -> None:
    code, payload = _attribute(repo, "src/one.py", "tests/unit/test_one.py", "src/elsewhere.py")
    assert (code, payload["case"], payload["ticket"]) == (0, "named", "101")
    assert payload["matches"] == {"101": ["src/one.py", "tests/unit/test_one.py"]}
    assert payload["failing"] == ["src/one.py", "tests/unit/test_one.py", "src/elsewhere.py"]


def test_a_path_the_base_changed_after_the_cut_is_in_no_branch_diff(repo: Path) -> None:
    _write(repo, "late.py", "late\n")
    _git(repo, "commit", "-q", "-m", "late on trunk")
    code, payload = _attribute(repo, "late.py")
    assert (code, payload["case"], payload["reason"]) == (0, "none", "no-match")


def test_a_leading_dot_slash_is_the_same_path(repo: Path) -> None:
    code, payload = _attribute(repo, "./src/two.py")
    assert (code, payload["case"], payload["ticket"]) == (0, "named", "102")


def test_an_absolute_path_inside_the_checkout_is_its_repository_relative_path(
    repo: Path,
) -> None:
    """A gate that prints a failing file by its absolute path still names the ticket.

    Refusing it as usage would stop the train's fallback as
    ``stopped: attribution refused`` for a path the checkout holds.
    """
    code, payload = _attribute(repo, str(repo / "src" / "three.py"))
    assert (code, payload["case"], payload["ticket"]) == (0, "named", "103")
    assert payload["failing"] == ["src/three.py"]


def test_the_checkout_reached_through_a_symlink_strips_the_same_way(
    repo: Path, tmp_path: Path
) -> None:
    link = tmp_path / "linked"
    link.symlink_to(repo)
    code, payload = _attribute(link, str(link / "src" / "three.py"))
    assert (code, payload["case"], payload["ticket"]) == (0, "named", "103")
    assert payload["failing"] == ["src/three.py"]


def test_an_absolute_path_outside_the_checkout_is_still_usage(repo: Path, tmp_path: Path) -> None:
    beside = tmp_path / "repo-other" / "src" / "three.py"
    code, _, err = _run(
        repo, "--repo", str(repo), "--base", "trunk", *BOARD, "--failing", str(beside)
    )
    assert code == 64
    assert err.startswith("train-attribute: ")


def test_a_renamed_away_path_belongs_to_the_branch_that_renamed_it(repo: Path) -> None:
    _git(repo, "config", "diff.renames", "true")
    _git(repo, "checkout", "-q", "-b", "t4", "trunk")
    _git(repo, "mv", "old.py", "renamed.py")
    _git(repo, "commit", "-q", "-m", "rename")
    _git(repo, "checkout", "-q", "trunk")
    board = [*BOARD, "--branch", "104=t4"]
    code, payload = _attribute(repo, "old.py", board=board)
    assert (code, payload["case"], payload["ticket"]) == (0, "named", "104")


def test_one_boarded_branch_is_enough(repo: Path) -> None:
    code, payload = _attribute(repo, "src/two.py", board=["--branch", "102=t2"])
    assert (code, payload["case"], payload["ticket"]) == (0, "named", "102")


def test_an_unresolvable_branch_refuses_rather_than_answering_none(repo: Path) -> None:
    board = [*BOARD, "--branch", "105=no-such-branch"]
    code, payload = _attribute(repo, "src/elsewhere.py", board=board)
    assert code == 2
    assert payload["case"] == "unresolved"
    assert payload["ref"] == "no-such-branch"


def test_an_unresolvable_base_refuses(repo: Path) -> None:
    code, payload, err = _run(
        repo, "--repo", str(repo), "--base", "origin/trunk", *BOARD, "--failing", "src/one.py"
    )
    assert code == 2, err
    assert payload["case"] == "unresolved"
    assert payload["ref"] == "origin/trunk"


def test_a_branch_with_no_merge_base_refuses(repo: Path) -> None:
    _git(repo, "checkout", "-q", "--orphan", "lone")
    _git(repo, "rm", "-rq", "--cached", ".")
    _write(repo, "alone.py", "alone\n")
    _git(repo, "commit", "-q", "-m", "lone")
    _git(repo, "checkout", "-q", "-f", "trunk")
    board = [*BOARD, "--branch", "106=lone"]
    code, payload = _attribute(repo, "src/elsewhere.py", board=board)
    assert code == 2
    assert payload["case"] == "no-merge-base"
    assert payload["ticket"] == "106"


def test_a_directory_outside_a_checkout_refuses(tmp_path: Path) -> None:
    outside = tmp_path / "plain"
    outside.mkdir()
    code, payload, err = _run(
        outside, "--repo", str(outside), "--base", "trunk", *BOARD, "--failing", "a.py"
    )
    assert code == 2, err
    assert payload["case"] == "not-a-work-tree"


@pytest.mark.parametrize(
    "args",
    [
        pytest.param(["--base", "trunk", "--branch", "101=t1"], id="no-failing"),
        pytest.param(["--base", "trunk", "--failing", "a.py"], id="no-branch"),
        pytest.param(["--branch", "101=t1", "--failing", "a.py"], id="no-base"),
        pytest.param(
            ["--base", "trunk", "--branch", "101=t1", "--failing", "/abs/a.py"], id="absolute"
        ),
        pytest.param(
            ["--base", "trunk", "--branch", "101=t1", "--failing", "../a.py"], id="escapes"
        ),
        pytest.param(["--base", "trunk", "--branch", "t1", "--failing", "a.py"], id="no-ticket"),
        pytest.param(["--base", "trunk", "--branch", "101=", "--failing", "a.py"], id="no-ref"),
        pytest.param(
            ["--base", "trunk", "--branch", "101=t1", "--branch", "101=t2", "--failing", "a.py"],
            id="ticket-twice",
        ),
        pytest.param(["--base", "trunk", "--branch", "101=t1", "--failing"], id="no-value"),
        pytest.param(
            ["--base", "trunk", "--branch", "101=t1", "--failing", "a.py", "--extra", "x"],
            id="unknown-flag",
        ),
    ],
)
def test_bad_usage_exits_64_on_stderr(repo: Path, args: list[str]) -> None:
    code, _, err = _run(repo, "--repo", str(repo), *args)
    assert code == 64
    assert err.startswith("train-attribute: ")


PARK = "park/20261212T000000Z-adr"


@pytest.fixture
def parked(repo: Path) -> tuple[Path, list[str]]:
    """``repo`` plus a park branch that adds one file, boarded by its commit."""
    _branch(repo, PARK, {"docs/adr/0042-train.md": "adr\n"})
    return repo, ["--park", f"{PARK}={_git(repo, 'rev-parse', PARK)}"]


def test_a_path_in_only_a_park_diff_names_that_park_branch(
    parked: tuple[Path, list[str]],
) -> None:
    repo, park = parked
    code, payload = _attribute(repo, "docs/adr/0042-train.md", board=[*BOARD, *park])
    assert code == 0
    assert payload["case"] == "named"
    assert payload["ticket"] is None
    assert payload["park"] == PARK
    assert payload["branch"] == _git(repo, "rev-parse", PARK)
    assert payload["matches"] == {PARK: ["docs/adr/0042-train.md"]}


def test_a_named_ticket_names_no_park_branch(parked: tuple[Path, list[str]]) -> None:
    repo, park = parked
    code, payload = _attribute(repo, "src/one.py", board=[*BOARD, *park])
    assert (code, payload["case"], payload["ticket"], payload["park"]) == (0, "named", "101", None)


def test_a_park_branch_beside_a_ticket_names_no_ticket(parked: tuple[Path, list[str]]) -> None:
    repo, park = parked
    code, payload = _attribute(repo, "docs/adr/0042-train.md", "src/one.py", board=[*BOARD, *park])
    assert (code, payload["case"], payload["reason"], payload["ticket"]) == (
        0,
        "none",
        "several",
        None,
    )
    assert payload["matches"] == {"101": ["src/one.py"], PARK: ["docs/adr/0042-train.md"]}


def test_park_branches_alone_are_enough(parked: tuple[Path, list[str]]) -> None:
    repo, park = parked
    code, payload = _attribute(repo, "docs/adr/0042-train.md", board=park)
    assert (code, payload["case"], payload["park"]) == (0, "named", PARK)


def test_an_unresolvable_park_branch_refuses(repo: Path) -> None:
    code, payload = _attribute(
        repo, "src/one.py", board=[*BOARD, "--park", f"{PARK}=no-such-commit"]
    )
    assert code == 2
    assert (payload["case"], payload["park"], payload["ref"]) == (
        "unresolved",
        PARK,
        "no-such-commit",
    )


@pytest.mark.parametrize(
    "park",
    [
        pytest.param(["--park", "adr=t1"], id="not-park-prefixed"),
        pytest.param(["--park", f"{PARK}"], id="no-ref"),
        pytest.param(["--park", f"{PARK}=t1", "--park", f"{PARK}=t2"], id="park-twice"),
    ],
)
def test_bad_park_usage_exits_64_on_stderr(repo: Path, park: list[str]) -> None:
    code, _, err = _run(repo, "--repo", str(repo), "--base", "trunk", *park, "--failing", "a.py")
    assert code == 64
    assert err.startswith("train-attribute: ")

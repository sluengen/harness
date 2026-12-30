"""``scripts/park-branches.js``: which park branches the landing train boards and deletes.

The landing train lands park branches, the parked changes that carry no ticket. At
boarding it must tell a branch waiting to land from one an earlier train already
landed but could not delete; at leaving it must tell a branch it may delete from
one pushed to since it boarded. The script answers both from one fetch, so the
train's prose names the call instead of describing the git reads.

What is measured here, and why each matters:

* **A park branch already on the integration branch is ``landed``, never ``open``.**
  Boarding it again counts it as landed a second time, which inflates the train's
  ``landed <n>`` and skews the two-trains-in-a-row cord. The integration tip is the
  remote's, fetched by this call, never a stale local or tracking ref.
* **Only ``refs/heads/park/*`` is a park branch.** ``x/park/y``, ``parking`` and a
  ``park/`` tag are not, which a tail-matching or substring filter gets wrong.
* **A branch pushed to since boarding is ``moved``, never deletable**, even where
  the commit it boarded at has landed: the train certifies only what it read.
* **Malformed is never absent.** A refusal is exit 2 with its ``case``, never an
  empty answer; a shallow clone refuses, because an ancestry check over missing
  history reports a landed branch as ``open``.

A second fixture names another integration branch and remote, so a script that
hardcoded ``dev`` or ``origin`` fails it.

These read fixture checkouts, which is right for a script whose operand is the
checkout it is pointed at; the index rule in ``.claude/rules/scripts.md`` governs
guards over what ships, and this is not one.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.unit._prose import REPO_ROOT

SCRIPT = REPO_ROOT / "scripts" / "park-branches.js"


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


def _commit(cwd: Path, name: str) -> str:
    (cwd / name).write_text(name + "\n")
    _git(cwd, "add", name)
    _git(cwd, "commit", "-q", "-m", name)
    return _git(cwd, "rev-parse", "HEAD")


class Fixture:
    """A bare remote, the train's checkout, and a writer the checkout has not seen."""

    def __init__(self, tmp_path: Path, integration: str = "dev", remote: str = "origin") -> None:
        self.integration = integration
        self.remote = remote
        self.bare = tmp_path / "remote.git"
        subprocess.run(["git", "init", "-q", "--bare", str(self.bare)], check=True)
        self.writer = tmp_path / "writer"
        subprocess.run(["git", "init", "-q", "-b", integration, str(self.writer)], check=True)
        (self.writer / "harness.yaml").write_text(f"branches:\n  integration: {integration}\n")
        _git(self.writer, "add", "harness.yaml")
        _git(self.writer, "commit", "-q", "-m", "base")
        _git(self.writer, "remote", "add", "origin", str(self.bare))
        _git(self.writer, "push", "-q", "origin", f"{integration}:{integration}")
        self.repo = tmp_path / "repo"
        subprocess.run(
            [
                "git",
                "clone",
                "-q",
                "--origin",
                remote,
                "--branch",
                integration,
                str(self.bare),
                str(self.repo),
            ],
            check=True,
        )

    def park(self, name: str, ref: str = "") -> str:
        """Push one new commit on a branch off the integration tip; return its sha."""
        _git(self.writer, "checkout", "-q", "-B", "work", self.integration)
        sha = _commit(self.writer, name.replace("/", "_"))
        _git(self.writer, "push", "-q", "origin", f"HEAD:{ref or 'refs/heads/' + name}")
        _git(self.writer, "checkout", "-q", self.integration)
        return sha

    def land(self, sha: str) -> str:
        """Merge ``sha`` into the remote's integration branch, as a train would."""
        _git(self.writer, "fetch", "-q", "origin")
        _git(self.writer, "checkout", "-q", self.integration)
        _git(self.writer, "reset", "-q", "--hard", f"origin/{self.integration}")
        _git(self.writer, "merge", "-q", "--no-ff", "-m", "land", sha)
        _git(self.writer, "push", "-q", "origin", self.integration)
        return _git(self.writer, "rev-parse", "HEAD")

    def push_onto(self, branch: str) -> str:
        _git(self.writer, "fetch", "-q", "origin")
        _git(self.writer, "checkout", "-q", "-B", "work", f"origin/{branch}")
        sha = _commit(self.writer, branch.replace("/", "_") + "-more")
        _git(self.writer, "push", "-q", "origin", f"HEAD:refs/heads/{branch}")
        _git(self.writer, "checkout", "-q", self.integration)
        return sha

    def delete(self, branch: str) -> None:
        _git(self.writer, "push", "-q", "origin", "--delete", f"refs/heads/{branch}")

    def run(self, *args: str, cwd: Path | None = None) -> tuple[int, dict[str, Any], str, str]:
        extra = [] if self.remote == "origin" else ["--remote", self.remote]
        return _run(cwd or self.repo, *extra, *args)


def _run(cwd: Path, *args: str) -> tuple[int, dict[str, Any], str, str]:
    proc = subprocess.run(
        [_node(), str(SCRIPT), "--repo", str(cwd), *args],
        capture_output=True,
        text=True,
        timeout=60,
    )
    payload: dict[str, Any] = json.loads(proc.stdout) if proc.stdout.strip() else {}
    return proc.returncode, payload, proc.stdout, proc.stderr


def _states(payload: dict[str, Any]) -> dict[str, str]:
    branches = payload["branches"]
    assert isinstance(branches, list)
    return {entry["branch"]: entry["state"] for entry in branches}


@pytest.fixture(
    params=[("dev", "origin"), ("trunk", "upstream")], ids=["dev-origin", "trunk-upstream"]
)
def fx(request: pytest.FixtureRequest, tmp_path: Path) -> Fixture:
    integration, remote = request.param
    return Fixture(tmp_path, integration, remote)


def test_a_park_branch_already_on_the_integration_branch_is_landed_not_open(fx: Fixture) -> None:
    a = fx.park("park/20261001T000000Z-a")
    fx.park("park/20261002T000000Z-b")
    tip = fx.land(a)

    code, payload, _, stderr = fx.run()

    assert code == 0, stderr
    assert payload["case"] == "listed"
    assert payload["remote"] == fx.remote
    assert payload["integration"] == {"branch": fx.integration, "commit": tip}
    assert _states(payload) == {
        "park/20261001T000000Z-a": "landed",
        "park/20261002T000000Z-b": "open",
    }


def test_only_refs_heads_park_is_a_park_branch(fx: Fixture) -> None:
    fx.park("x/park/y")
    fx.park("parking")
    fx.park("park/t", ref="refs/tags/park/t")
    fx.park("park/z")

    code, payload, _, stderr = fx.run()

    assert code == 0, stderr
    assert _states(payload) == {"park/z": "open"}


def test_a_branch_pushed_to_since_boarding_is_moved_even_when_its_boarded_commit_landed(
    fx: Fixture,
) -> None:
    c1 = fx.park("park/a")
    fx.land(c1)
    c2 = fx.push_onto("park/a")
    landed = fx.park("park/b")
    fx.land(landed)
    waiting = fx.park("park/c")

    code, payload, _, stderr = fx.run(
        "--expect", f"park/a={c1}", "--expect", f"park/b={landed}", "--expect", f"park/c={waiting}"
    )

    assert code == 0, stderr
    entries = {e["branch"]: e for e in payload["branches"]}
    assert entries["park/a"] == {"branch": "park/a", "commit": c2, "expected": c1, "state": "moved"}
    assert entries["park/b"]["state"] == "landed"
    assert entries["park/c"]["state"] == "open"


def test_moved_wins_over_landed_when_the_new_tip_is_on_the_integration_branch(fx: Fixture) -> None:
    c1 = fx.park("park/a")
    c2 = fx.push_onto("park/a")
    fx.land(c2)

    code, payload, _, stderr = fx.run("--expect", f"park/a={c1}")

    assert code == 0, stderr
    assert payload["branches"] == [
        {"branch": "park/a", "commit": c2, "expected": c1, "state": "moved"}
    ]


def test_an_expected_branch_the_remote_deleted_is_gone(fx: Fixture) -> None:
    a = fx.park("park/a")
    fx.delete("park/a")

    code, payload, _, stderr = fx.run("--expect", f"park/a={a}")

    assert code == 0, stderr
    assert payload["branches"] == [
        {"branch": "park/a", "commit": None, "expected": a, "state": "gone"}
    ]


def test_expect_restricts_the_answer_to_the_branches_it_names(fx: Fixture) -> None:
    a = fx.park("park/a")
    fx.park("park/b")

    code, payload, _, stderr = fx.run("--expect", f"park/a={a}")

    assert code == 0, stderr
    assert _states(payload) == {"park/a": "open"}


def test_without_expect_every_entry_carries_a_null_expected(fx: Fixture) -> None:
    fx.park("park/a")

    _, payload, _, _ = fx.run()

    assert [e["expected"] for e in payload["branches"]] == [None]


def test_a_deleted_branch_the_checkout_once_fetched_is_not_listed(fx: Fixture) -> None:
    fx.park("park/old")
    fx.park("park/new")
    _git(
        fx.repo,
        "fetch",
        "-q",
        fx.remote,
        "+refs/heads/park/*:refs/remotes/" + fx.remote + "/park/*",
    )
    fx.delete("park/old")

    code, payload, _, stderr = fx.run()

    assert code == 0, stderr
    assert _states(payload) == {"park/new": "open"}


def test_branches_come_back_in_refname_order(fx: Fixture) -> None:
    for name in ("park/c", "park/a", "park/b"):
        fx.park(name)

    _, payload, _, _ = fx.run()

    assert [e["branch"] for e in payload["branches"]] == ["park/a", "park/b", "park/c"]


def test_no_park_branches_is_an_empty_answer(fx: Fixture) -> None:
    code, payload, _, stderr = fx.run()

    assert code == 0, stderr
    assert payload["branches"] == []


def test_a_shallow_clone_refuses_and_names_the_unshallow(tmp_path: Path) -> None:
    fx = Fixture(tmp_path)
    a = fx.park("park/a")
    fx.land(a)
    shallow = tmp_path / "shallow"
    subprocess.run(
        [
            "git",
            "clone",
            "-q",
            "--depth",
            "1",
            "--branch",
            "dev",
            f"file://{fx.bare}",
            str(shallow),
        ],
        check=True,
    )

    code, payload, _, _ = _run(shallow)

    assert code == 2
    assert payload["case"] == "shallow"
    assert payload["next"] == "git fetch --unshallow origin"


def test_no_declared_integration_branch_refuses(tmp_path: Path) -> None:
    fx = Fixture(tmp_path)
    (fx.repo / "harness.yaml").write_text("paths:\n  tests: tests/\n")

    code, payload, _, _ = fx.run()

    assert code == 2
    assert payload["case"] == "no-integration-branch"


def test_an_unreadable_branches_block_refuses(tmp_path: Path) -> None:
    fx = Fixture(tmp_path)
    (fx.repo / "harness.yaml").unlink()
    (fx.repo / "harness.yaml").mkdir()

    code, payload, _, _ = fx.run()

    assert code == 2
    assert payload["case"] == "unreadable-branches"


def test_an_integration_branch_the_remote_lacks_refuses(tmp_path: Path) -> None:
    fx = Fixture(tmp_path)
    (fx.repo / "harness.yaml").write_text("branches:\n  integration: devv\n")

    code, payload, _, _ = fx.run()

    assert code == 2
    assert payload["case"] == "integration-absent"
    assert payload["branch"] == "devv"


def test_a_directory_outside_any_checkout_refuses(tmp_path: Path) -> None:
    code, payload, _, _ = _run(tmp_path)

    assert code == 2
    assert payload["case"] == "not-a-work-tree"


def test_an_unknown_remote_could_not_run(tmp_path: Path) -> None:
    fx = Fixture(tmp_path)

    code, _, stdout, stderr = _run(fx.repo, "--remote", "nosuch")

    assert code == 3
    assert stdout == ""
    assert stderr


@pytest.mark.parametrize(
    "args",
    [
        ["--bogus"],
        ["--remote"],
        ["--expect", "park/a"],
        ["--expect", "park/a=abc123"],
        ["--expect", "feature/x=" + "a" * 40],
        ["--expect", "refs/heads/park/a=" + "a" * 40],
        ["--expect", "park/a=" + "a" * 40, "--expect", "park/a=" + "b" * 40],
    ],
    ids=[
        "unknown-flag",
        "missing-value",
        "no-equals",
        "short-sha",
        "not-park",
        "full-ref",
        "duplicate",
    ],
)
def test_usage_errors_exit_64_with_nothing_on_stdout(tmp_path: Path, args: list[str]) -> None:
    fx = Fixture(tmp_path)

    code, _, stdout, stderr = _run(fx.repo, *args)

    assert code == 64
    assert stdout == ""
    assert stderr


ID_NAMED = "park/20261211T005055Z-cal-3032-closeout-docs"


def _linear(fx: Fixture) -> None:
    (fx.repo / "harness.yaml").write_text(
        f"tracker: linear\nbranches:\n  integration: {fx.integration}\n"
    )


def test_a_slug_carrying_the_team_key_and_a_number_is_id_named_not_open(fx: Fixture) -> None:
    _linear(fx)
    fx.park(ID_NAMED)
    fx.park("park/20261211T010000Z-CAL-12")
    fx.park("park/20261212T000000Z-bump-node-24")
    fx.park("park/20261213T000000Z-recal-7-fix")
    fx.park("park/20261214T000000Z-xcal-3-y")
    fx.park("park/20261215T000000Z-cal-docs")

    code, payload, _, stderr = fx.run("--ticket-key", "CAL")

    assert code == 0, stderr
    assert _states(payload) == {
        ID_NAMED: "id-named",
        "park/20261211T010000Z-CAL-12": "id-named",
        "park/20261212T000000Z-bump-node-24": "open",
        "park/20261213T000000Z-recal-7-fix": "open",
        "park/20261214T000000Z-xcal-3-y": "open",
        "park/20261215T000000Z-cal-docs": "open",
    }


def test_an_id_named_branch_already_landed_reads_landed_so_it_is_deleted(fx: Fixture) -> None:
    _linear(fx)
    fx.land(fx.park(ID_NAMED))

    code, payload, _, stderr = fx.run("--ticket-key", "cal")

    assert code == 0, stderr
    assert _states(payload) == {ID_NAMED: "landed"}


def test_an_expected_id_named_branch_at_its_commit_stays_id_named(fx: Fixture) -> None:
    _linear(fx)
    sha = fx.park(ID_NAMED)

    code, payload, _, stderr = fx.run("--ticket-key", "CAL", "--expect", f"{ID_NAMED}={sha}")

    assert code == 0, stderr
    assert _states(payload) == {ID_NAMED: "id-named"}


def test_a_linear_repo_with_no_ticket_key_refuses(fx: Fixture) -> None:
    _linear(fx)
    fx.park(ID_NAMED)

    code, payload, _, _ = fx.run()

    assert code == 2
    assert payload["case"] == "no-ticket-key"


def test_a_github_repo_needs_no_ticket_key(fx: Fixture) -> None:
    fx.park(ID_NAMED)

    code, payload, _, stderr = fx.run()

    assert code == 0, stderr
    assert _states(payload) == {ID_NAMED: "open"}


@pytest.mark.parametrize("key", ["3032", "cal-1", "c a l", ""])
def test_a_malformed_ticket_key_is_a_usage_error(tmp_path: Path, key: str) -> None:
    fx = Fixture(tmp_path)

    code, _, stdout, stderr = _run(fx.repo, "--ticket-key", key)

    assert code == 64
    assert stdout == ""
    assert "--ticket-key" in stderr
    assert "unknown argument" not in stderr


@pytest.mark.parametrize(
    ("tracker", "slug", "key", "code", "case"),
    [
        ("linear", "fix-cAl-12-docs", "CAL", 2, "id-named"),
        ("linear", "fix.cal-12_notes", "CAL", 2, "id-named"),
        ("linear", "CAL-12", "CAL", 2, "id-named"),
        ("linear", "bump-node-24", "CAL", 0, "valid-name"),
        ("linear", "recal-7-fix", "CAL", 0, "valid-name"),
        ("linear", "fix-cal-12a", "CAL", 0, "valid-name"),
        ("linear", "docs", None, 2, "no-ticket-key"),
        ("github", "fix-cal-12-docs", None, 0, "valid-name"),
        ("none", "fix-cal-12-docs", None, 0, "valid-name"),
        (None, "fix-cal-12-docs", None, 0, "valid-name"),
    ],
)
def test_check_name_uses_the_train_rule_without_a_remote(
    tmp_path: Path, tracker: str | None, slug: str, key: str | None, code: int, case: str
) -> None:
    _git(tmp_path, "init", "-q", "-b", "dev")
    if tracker is not None:
        (tmp_path / "harness.yaml").write_text(f"tracker: {tracker}\n")
    branch = f"park/20261211T010000Z-{slug}"
    key_args = ("--ticket-key", key) if key is not None else ()

    actual, payload, _, stderr = _run(tmp_path, "--check-name", branch, *key_args)

    assert actual == code, stderr
    assert payload["case"] == case
    assert payload["branch"] == branch
    if case == "id-named":
        assert "remove the ticket ID from the slug" in payload["reason"]
    elif case == "no-ticket-key":
        assert "--ticket-key" in payload["reason"]


def test_check_name_refuses_an_unreadable_tracker(tmp_path: Path) -> None:
    _git(tmp_path, "init", "-q", "-b", "dev")
    (tmp_path / "harness.yaml").write_text("tracker:\n")

    code, payload, _, stderr = _run(tmp_path, "--check-name", "park/20261211T010000Z-docs")

    assert code == 2, stderr
    assert payload["case"] == "unreadable-tracker"
    assert "harness.yaml" in payload["sources"]
    assert payload["reason"]


@pytest.mark.parametrize(
    ("args", "diagnostic"),
    [
        (("--check-name", "park/"), "park/<name>"),
        (("--check-name", "park/a", "--check-name", "park/b"), "given twice"),
        (("--check-name", "park/a", "--remote", "origin"), "--remote"),
        (("--check-name", "park/a", "--expect", f"park/a={'a' * 40}"), "--expect"),
    ],
)
def test_check_name_rejects_invalid_invocations(
    tmp_path: Path, args: tuple[str, ...], diagnostic: str
) -> None:
    code, _, stdout, stderr = _run(tmp_path, *args)

    assert code == 64
    assert stdout == ""
    assert diagnostic in stderr

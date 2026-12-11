"""``scripts/claim.js``: the claim line a run writes and the status a reader takes from one.

Every run that starts or resumes a ticket writes a claim comment, and every run
about to claim reads the ones already there. The script is the one definition of
both halves, so no reader works the status out by hand from an age, a state, a
hold and a later ``park``.

What is measured here, and why each matters:

* **The claim is four lines in one format** (AC-1): run, time, branch and a
  ``host:`` line carrying the boot id where the host has one. The boot-id sources
  are stubbed through the module's ``hostLine``, so the Linux, macOS and neither
  cases are each exercised on one host.
* **Each status is exactly the tracker's** (AC-2): ``live`` below the bound,
  ``stale`` at and above it, ``released`` by a later ``park`` at any age or by a
  hold or a state outside In Progress and In Review, and ``none`` with no claim.
  A second bound value stops a script that hardcoded the first.
* **``fresh`` needs a live claim and a boot id** (AC-3): a name-only line is never
  fresh, even where it equals this host's own name-only line.
* **No bound is ``undeclared`` and a non-zero exit** (AC-4), for both commands,
  because a repo with no bound writes and reads no claims.

These run the script against fixture checkouts, which is right for a script whose
operand is the repo it is pointed at; the index rule in ``.claude/rules/scripts.md``
governs guards over what ships, and this is not one.
"""

from __future__ import annotations

import json
import shutil
import socket
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.unit._prose import REPO_ROOT

SCRIPT = REPO_ROOT / "scripts" / "claim.js"
PROC_BOOT_ID = Path("/proc/sys/kernel/random/boot_id")
NOW = "2026-12-09T12:00:00Z"


def _node() -> str:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node not available")
    return node


def _repo(tmp_path: Path, loop: str | None = "loop:\n  cord_claim_minutes: 120\n") -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "dev"], cwd=repo, check=True)
    text = "repo:\n  name: fixture\nbranches:\n  integration: dev\n"
    if loop is not None:
        text += loop
    (repo / "harness.yaml").write_text(text)
    return repo


def _run(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [_node(), str(SCRIPT), *args, "--repo", str(repo)],
        capture_output=True,
        text=True,
        check=False,
    )


def _status(repo: Path, *args: str) -> tuple[int, dict[str, Any]]:
    proc = _run(repo, "status", *args)
    assert proc.stdout.count("\n") == 1, (proc.returncode, proc.stdout, proc.stderr)
    return proc.returncode, json.loads(proc.stdout)


def _claim(
    repo: Path,
    claimed_at: str,
    state: str = "In Progress",
    held: str = "false",
    parked: str = "false",
    *extra: str,
) -> tuple[int, dict[str, Any]]:
    return _status(
        repo,
        "--claimed-at",
        claimed_at,
        "--state",
        state,
        "--held",
        held,
        "--parked",
        parked,
        "--now",
        NOW,
        *extra,
    )


def _boot_id() -> str:
    """This host's boot id from the sources ``claim.js`` reads, in its order, or ``""``."""
    if PROC_BOOT_ID.exists():
        boot = PROC_BOOT_ID.read_text().strip()
        if boot:
            return boot
    sysctl = shutil.which("sysctl")
    if sysctl is None:
        return ""
    proc = subprocess.run(
        [sysctl, "-n", "kern.bootsessionuuid"], capture_output=True, text=True, check=False
    )
    return proc.stdout.strip() if proc.returncode == 0 else ""


def _this_host_line() -> str:
    name = socket.gethostname().split(".")[0]
    boot = _boot_id()
    return f"host: {name} {boot}" if boot else f"host: {name}"


def _module(expression: str) -> str:
    program = (
        f"const c = require({json.dumps(str(SCRIPT))}); process.stdout.write(String({expression}));"
    )
    proc = subprocess.run([_node(), "-e", program], capture_output=True, text=True, check=False)
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


def test_line_prints_the_run_the_time_the_branch_and_the_host(tmp_path: Path) -> None:
    proc = _run(
        _repo(tmp_path), "line", "--run", "build-859", "--branch", "859-claim", "--now", NOW
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.splitlines() == [
        "**Claim.** run: build-859",
        "taken: 2026-12-09T12:00:00Z",
        "branch: 859-claim",
        _this_host_line(),
    ]


def test_line_takes_the_clock_when_no_time_is_given(tmp_path: Path) -> None:
    proc = _run(_repo(tmp_path), "line", "--run", "r", "--branch", "b")
    assert proc.returncode == 0, proc.stderr
    taken = proc.stdout.splitlines()[1]
    assert (
        taken.startswith("taken: 20") and taken.endswith("Z") and len(taken) == len("taken: ") + 20
    )


@pytest.mark.parametrize(
    ("sources", "expected"),
    [
        (
            "{hostname: () => 'vm', procBootId: () => 'abc-123\\n', sysctlBootId: () => 'nope'}",
            "host: vm abc-123",
        ),
        (
            "{hostname: () => 'mac.local', procBootId: () => { throw new Error('ENOENT'); },"
            " sysctlBootId: () => 'UU-1\\n'}",
            "host: mac UU-1",
        ),
        (
            "{hostname: () => 'box.example.com', procBootId: () => '',"
            " sysctlBootId: () => { throw new Error('no sysctl'); }}",
            "host: box",
        ),
        ("{hostname: () => 'box', procBootId: () => '  ', sysctlBootId: () => ''}", "host: box"),
    ],
    ids=["linux", "macos", "neither", "blank-sources"],
)
def test_the_host_line_carries_the_boot_id_where_the_host_has_one(
    sources: str, expected: str
) -> None:
    assert _module(f"c.hostLine({sources})") == expected


@pytest.mark.parametrize(
    "args",
    [
        ("line", "--branch", "b"),
        ("line", "--run", "r"),
        ("line", "--run", "r", "--branch", "b", "--now", "2026-12-09T12:00:00"),
        ("line", "--run", "r", "--branch", "b", "--bogus", "x"),
        ("line", "--run", "r", "--run", "s", "--branch", "b"),
        ("claims",),
        (),
    ],
    ids=[
        "no-run",
        "no-branch",
        "instant-without-zone",
        "unknown-flag",
        "flag-twice",
        "unknown-command",
        "no-command",
    ],
)
def test_a_malformed_line_call_is_a_usage_error(tmp_path: Path, args: tuple[str, ...]) -> None:
    proc = _run(_repo(tmp_path), *args)
    assert proc.returncode == 64, (proc.stdout, proc.stderr)
    assert proc.stdout == ""


def test_no_claim_is_none(tmp_path: Path) -> None:
    code, payload = _status(_repo(tmp_path), "--now", NOW)
    assert (code, payload["status"], payload["fresh"]) == (0, "none", False)


@pytest.mark.parametrize(
    ("claimed_at", "status", "age"),
    [
        ("2026-12-09T11:59:00Z", "live", 1),
        ("2026-12-09T10:00:01Z", "live", 119),
        ("2026-12-09T10:00:00Z", "stale", 120),
        ("2026-12-09T09:59:00Z", "stale", 121),
        ("2026-12-08T12:00:00Z", "stale", 1440),
    ],
    ids=["young", "a-second-inside", "at-the-bound", "past-the-bound", "a-day-old"],
)
def test_age_against_the_bound_decides_live_or_stale(
    tmp_path: Path, claimed_at: str, status: str, age: int
) -> None:
    code, payload = _claim(_repo(tmp_path), claimed_at)
    assert code == 0
    assert (payload["status"], payload["age_minutes"], payload["cord_claim_minutes"]) == (
        status,
        age,
        120,
    )


def test_the_bound_is_the_declared_one_not_a_constant(tmp_path: Path) -> None:
    repo = _repo(tmp_path, "loop:\n  max_review_cycles: 3\n  cord_claim_minutes: 30\n")
    assert _claim(repo, "2026-12-09T11:30:01Z")[1]["status"] == "live"
    assert _claim(repo, "2026-12-09T11:30:00Z")[1]["status"] == "stale"
    assert _claim(repo, "2026-12-09T11:30:00Z")[1]["cord_claim_minutes"] == 30


def test_in_review_is_live_like_in_progress(tmp_path: Path) -> None:
    assert _claim(_repo(tmp_path), "2026-12-09T11:59:00Z", "In Review")[1]["status"] == "live"


@pytest.mark.parametrize(
    "claimed_at", ["2026-12-09T11:59:00Z", "2026-12-08T12:00:00Z"], ids=["young", "old"]
)
def test_a_later_park_releases_the_claim_at_any_age(tmp_path: Path, claimed_at: str) -> None:
    code, payload = _claim(_repo(tmp_path), claimed_at, "In Review", "false", "true")
    assert (code, payload["status"], payload["fresh"]) == (0, "released", False)


def test_a_held_ticket_has_no_live_claim(tmp_path: Path) -> None:
    code, payload = _claim(_repo(tmp_path), "2026-12-09T11:59:00Z", "In Progress", "true")
    assert (code, payload["status"]) == (0, "released")


@pytest.mark.parametrize("state", ["Todo", "Done", "Backlog", "Canceled"])
def test_a_ticket_out_of_progress_and_review_has_no_live_claim(tmp_path: Path, state: str) -> None:
    code, payload = _claim(_repo(tmp_path), "2026-12-09T11:59:00Z", state)
    assert (code, payload["status"]) == (0, "released")


def test_a_claim_ahead_of_the_clock_is_live_at_age_zero(tmp_path: Path) -> None:
    code, payload = _claim(_repo(tmp_path), "2026-12-09T12:05:00Z")
    assert (code, payload["status"], payload["age_minutes"]) == (0, "live", 0)


@pytest.mark.parametrize(
    "args",
    [
        ("--claimed-at", "2026-12-09T11:59:00Z", "--held", "false", "--parked", "false"),
        ("--claimed-at", "2026-12-09T11:59:00Z", "--state", "In Progress", "--parked", "false"),
        ("--claimed-at", "2026-12-09T11:59:00Z", "--state", "In Progress", "--held", "false"),
        (
            "--claimed-at",
            "2026-12-09T11:59:00Z",
            "--state",
            "Doing",
            "--held",
            "false",
            "--parked",
            "false",
        ),
        (
            "--claimed-at",
            "2026-12-09T11:59:00Z",
            "--state",
            "In Progress",
            "--held",
            "yes",
            "--parked",
            "false",
        ),
        (
            "--claimed-at",
            "yesterday",
            "--state",
            "In Progress",
            "--held",
            "false",
            "--parked",
            "false",
        ),
    ],
    ids=[
        "no-state",
        "no-held",
        "no-parked",
        "unknown-state",
        "held-not-boolean",
        "claimed-at-not-instant",
    ],
)
def test_a_malformed_status_call_is_a_usage_error(tmp_path: Path, args: tuple[str, ...]) -> None:
    proc = _run(_repo(tmp_path), "status", *args, "--now", NOW)
    assert proc.returncode == 64, (proc.stdout, proc.stderr)
    assert proc.stdout == ""


def test_a_live_claim_carrying_this_hosts_boot_id_is_fresh(tmp_path: Path) -> None:
    """A host with no boot id writes a name-only line, which is never fresh."""
    line = _this_host_line()
    code, payload = _claim(
        _repo(tmp_path),
        "2026-12-09T11:59:00Z",
        "In Progress",
        "false",
        "false",
        "--host-line",
        line,
    )
    assert (code, payload["status"], payload["fresh"]) == (0, "live", len(line.split()) == 3)


@pytest.mark.parametrize(
    ("claimed_at", "state", "held", "parked"),
    [
        ("2026-12-09T09:00:00Z", "In Progress", "false", "false"),
        ("2026-12-09T11:59:00Z", "In Review", "false", "true"),
        ("2026-12-09T11:59:00Z", "In Progress", "true", "false"),
    ],
    ids=["stale", "parked", "held"],
)
def test_only_a_live_claim_is_fresh(
    tmp_path: Path, claimed_at: str, state: str, held: str, parked: str
) -> None:
    payload = _claim(
        _repo(tmp_path), claimed_at, state, held, parked, "--host-line", _this_host_line()
    )[1]
    assert payload["fresh"] is False


@pytest.mark.parametrize(
    "line",
    [
        f"host: {socket.gethostname().split('.')[0]}",
        f"host: {socket.gethostname().split('.')[0]} 00000000-0000-0000-0000-000000000000",
        "host: elsewhere " + (_boot_id() or "x"),
    ],
    ids=["name-only", "another-boot", "another-name"],
)
def test_a_live_claim_from_another_boot_or_without_one_is_not_fresh(
    tmp_path: Path, line: str
) -> None:
    payload = _claim(
        _repo(tmp_path),
        "2026-12-09T11:59:00Z",
        "In Progress",
        "false",
        "false",
        "--host-line",
        line,
    )[1]
    assert (payload["status"], payload["fresh"]) == ("live", False)


def test_no_host_line_is_never_fresh(tmp_path: Path) -> None:
    payload = _claim(_repo(tmp_path), "2026-12-09T11:59:00Z")[1]
    assert (payload["status"], payload["fresh"]) == ("live", False)


@pytest.mark.parametrize(
    ("claim", "mine", "expected"),
    [
        ("host: vm abc", "host: vm abc", "true"),
        ("host: vm", "host: vm", "false"),
        ("host: vm abc", "host: vm abd", "false"),
        ("host: vm abc", "host: vm", "false"),
        ("  host: vm abc  ", "host: vm abc", "true"),
    ],
    ids=["same-boot", "name-only-on-both", "other-boot", "this-host-has-none", "surrounding-space"],
)
def test_a_line_without_a_boot_id_is_never_fresh(claim: str, mine: str, expected: str) -> None:
    assert _module(f"c.sameBoot({json.dumps(claim)}, {json.dumps(mine)})") == expected


@pytest.mark.parametrize(
    "args",
    [
        ("status", "--now", NOW),
        (
            "status",
            "--claimed-at",
            "2026-12-09T11:59:00Z",
            "--state",
            "In Progress",
            "--held",
            "false",
            "--parked",
            "false",
            "--now",
            NOW,
        ),
        ("line", "--run", "r", "--branch", "b", "--now", NOW),
    ],
    ids=["status-none", "status-claim", "line"],
)
@pytest.mark.parametrize(
    "loop",
    [None, "loop:\n  max_review_cycles: 3\n"],
    ids=["no-loop-block", "no-key"],
)
def test_no_declared_bound_is_undeclared_and_a_refusal(
    tmp_path: Path, loop: str | None, args: tuple[str, ...]
) -> None:
    proc = _run(_repo(tmp_path, loop), *args)
    assert proc.returncode == 2, (proc.stdout, proc.stderr)
    assert json.loads(proc.stdout)["status"] == "undeclared"
    assert "**Claim.**" not in proc.stdout


@pytest.mark.parametrize("value", ["0", "-5", "two hours", "1.5"])
def test_a_bound_that_is_not_a_positive_whole_number_is_invalid(tmp_path: Path, value: str) -> None:
    proc = _run(_repo(tmp_path, f"loop:\n  cord_claim_minutes: {value}\n"), "status", "--now", NOW)
    assert proc.returncode == 2, (proc.stdout, proc.stderr)
    assert json.loads(proc.stdout)["status"] == "invalid"


def test_this_repo_declares_its_bound() -> None:
    code, payload = _status(REPO_ROOT, "--now", NOW)
    assert (code, payload["status"]) == (0, "none")

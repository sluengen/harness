"""#860 — ``scripts/train-fit.js``: does the landing train's next gate fit its window.

``skills/promote/references/train.md`` step 9 decides, before every gate, whether
the gate can end before the window closes, and what timeout to give it. The
decision is arithmetic over gate records the train holds, so a script makes it
and the reference keeps the policy.

What is measured here, one case per rule in the ticket's design:

* **Comparable** (AC-1). A gate carrying an item the candidate lacks is not
  comparable, an item the integration branch has taken in since counts as
  missing, the train's own gates come before the record and the latest of them
  first, the record is the oldest ticket's latest line and nothing older stands
  in, and a killed gate counts.
* **Fit** (AC-2). ``no-fit`` where the time left is no longer than the comparable
  gate, equality included; ``fits`` past it; ``no-record`` with nothing
  comparable.
* **Timeout** (AC-3). Twice the comparable gate where the train ran it green over
  exactly this candidate, otherwise the host maximum, and never above it.
* **Refusals.** Malformed input refuses with exit 2; a bad flag is a usage error.

**Why a second set of numbers.** Every base duration is thirty minutes, so a
script that hardcoded it would pass the base cases; the other durations pin the
derivation.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tests.unit._prose import REPO_ROOT

SCRIPT = REPO_ROOT / "scripts" / "train-fit.js"

T = datetime(2026, 12, 9, 10, 0, tzinfo=UTC)

HOST_MAX = 7200


def _node() -> str:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node not available")
    return node


def _z(minutes: float) -> str:
    return (T + timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def _gate(
    start: float, end: float, carried: list[str], outcome: str | None = None
) -> dict[str, Any]:
    gate: dict[str, Any] = {"started": _z(start), "ended": _z(end), "carried": carried}
    if outcome is not None:
        gate["outcome"] = outcome
    return gate


def _line(ticket: str, departure: float, gate: dict[str, Any] | None) -> dict[str, Any]:
    return {"ticket": ticket, "departure": _z(departure), "gate": gate}


def _run(tmp_path: Path, *args: str) -> tuple[int, dict[str, Any], str, str]:
    proc = subprocess.run(
        [_node(), str(SCRIPT), *args],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=60,
    )
    payload: dict[str, Any] = {}
    if proc.returncode in (0, 1, 2) and proc.stdout.strip():
        payload = json.loads(proc.stdout)
    return proc.returncode, payload, proc.stdout, proc.stderr


def _fit(
    tmp_path: Path,
    doc: object,
    closes: float,
    host_max: int = HOST_MAX,
) -> tuple[int, dict[str, Any]]:
    """Run the script with ``now`` at ``T`` and the window closing ``closes``
    minutes later."""
    source = tmp_path / "input.json"
    source.write_text(json.dumps(doc))
    code, payload, _, err = _run(
        tmp_path,
        "--input", str(source),
        "--closes", _z(closes),
        "--now", _z(0),
        "--host-max", str(host_max),
    )
    assert code in (0, 1, 2), f"exit {code}: {err}"
    return code, payload


def _doc(
    candidate: list[str],
    *,
    boarded: list[str] | None = None,
    landed: list[str] | None = None,
    gates: list[dict[str, Any]] | None = None,
    lines: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    doc: dict[str, Any] = {
        "boarded": boarded if boarded is not None else list(candidate),
        "candidate": candidate,
    }
    if landed is not None:
        doc["landed"] = landed
    if gates is not None:
        doc["gates"] = gates
    if lines is not None:
        doc["lines"] = lines
    return doc


def test_a_gate_that_carried_an_item_the_candidate_lacks_is_not_comparable(
    tmp_path: Path,
) -> None:
    doc = _doc(
        ["#1", "#2"],
        boarded=["#1", "#2", "#3"],
        gates=[
            _gate(-90, -70, ["#1", "#2"], "red"),
            _gate(-60, -50, ["#1", "#2", "#3"], "red"),
        ],
    )
    code, payload = _fit(tmp_path, doc, closes=60)
    assert (code, payload["case"]) == (0, "fits")
    assert payload["comparable"]["seconds"] == 1200
    assert payload["comparable"]["source"] == "train"
    assert [r["missing"] for r in payload["rejected"]] == [["#3"]]


@pytest.mark.parametrize(
    ("landed", "seconds"),
    [(None, 1800), (["park/20261209T080000Z-a"], 600)],
    ids=["nothing-landed-since", "a-park-branch-landed-since"],
)
def test_an_item_the_integration_branch_took_in_since_counts_as_missing(
    tmp_path: Path, landed: list[str] | None, seconds: int
) -> None:
    park = "park/20261209T080000Z-a"
    doc = _doc(
        ["#1", park],
        landed=landed,
        gates=[
            _gate(-100, -90, ["#1"], "red"),
            _gate(-60, -30, ["#1", park], "red"),
        ],
    )
    code, payload = _fit(tmp_path, doc, closes=60)
    assert (code, payload["case"]) == (0, "fits")
    assert payload["comparable"]["seconds"] == seconds


def test_the_trains_own_gates_come_first_and_the_latest_of_them_first(
    tmp_path: Path,
) -> None:
    doc = _doc(
        ["#1"],
        gates=[
            _gate(-120, -95, ["#1"], "red"),
            _gate(-40, -30, ["#1"], "red"),
        ],
        lines=[_line("#1", -600, _gate(-600, -550, ["#1"]))],
    )
    code, payload = _fit(tmp_path, doc, closes=60)
    assert (code, payload["case"]) == (0, "fits")
    assert payload["comparable"]["source"] == "train"
    assert payload["comparable"]["seconds"] == 600


def test_the_record_is_the_oldest_tickets_latest_line(tmp_path: Path) -> None:
    doc = _doc(
        ["#1", "#2"],
        lines=[
            _line("#1", -200, _gate(-200, -155, ["#1", "#2"])),
            _line("#1", -300, _gate(-300, -290, ["#1"])),
            _line("#2", -100, _gate(-100, -95, ["#2"])),
        ],
    )
    code, payload = _fit(tmp_path, doc, closes=60)
    assert (code, payload["case"]) == (0, "fits")
    comparable = payload["comparable"]
    assert (comparable["source"], comparable["ticket"]) == ("line", "#1")
    assert comparable["departure"] == _z(-200)
    assert comparable["seconds"] == 2700


@pytest.mark.parametrize(
    "latest",
    [None, {"started": _z(-200), "carried": ["#1"]}, {"started": _z(-200), "ended": _z(-190)}],
    ids=["no-gate-ran", "no-end", "no-carried-set"],
)
def test_an_older_line_never_stands_in_for_an_incomplete_latest_one(
    tmp_path: Path, latest: dict[str, Any] | None
) -> None:
    doc = _doc(
        ["#1"],
        lines=[
            _line("#1", -300, _gate(-300, -290, ["#1"])),
            _line("#1", -200, latest),
        ],
    )
    code, payload = _fit(tmp_path, doc, closes=60)
    assert (code, payload["case"], payload["comparable"]) == (0, "no-record", None)


def test_a_killed_gate_counts_as_its_running_time(tmp_path: Path) -> None:
    doc = _doc(["#1"], gates=[_gate(-40, -15, ["#1"], "killed")])
    code, payload = _fit(tmp_path, doc, closes=20)
    assert (code, payload["case"]) == (1, "no-fit")
    assert payload["comparable"]["outcome"] == "killed"
    assert payload["comparable"]["seconds"] == 1500


@pytest.mark.parametrize(
    ("gate_minutes", "closes", "code", "case"),
    [
        (30, 29, 1, "no-fit"),
        (30, 30, 1, "no-fit"),
        (30, 30 + 1 / 60, 0, "fits"),
        (47, 47, 1, "no-fit"),
        (47, 47 + 1 / 60, 0, "fits"),
    ],
    ids=[
        "shorter-than-the-gate",
        "equal-to-the-gate",
        "a-second-longer",
        "other-numbers-equal",
        "other-numbers-a-second-longer",
    ],
)
def test_the_gate_fits_only_where_time_left_is_longer_than_it(
    tmp_path: Path, gate_minutes: int, closes: float, code: int, case: str
) -> None:
    doc = _doc(["#1"], gates=[_gate(-100, -100 + gate_minutes, ["#1"], "red")])
    got, payload = _fit(tmp_path, doc, closes=closes)
    assert (got, payload["case"]) == (code, case)
    assert payload["time_left_seconds"] == round(closes * 60)


def test_with_nothing_comparable_the_gate_runs_on_no_record(tmp_path: Path) -> None:
    doc = _doc(["#1"], boarded=["#1", "#2"], gates=[_gate(-60, -30, ["#1", "#2"], "red")])
    code, payload = _fit(tmp_path, doc, closes=1)
    assert (code, payload["case"], payload["comparable"]) == (0, "no-record", None)
    assert payload["timeout_seconds"] == HOST_MAX


@pytest.mark.parametrize(
    ("doc", "host_max", "timeout"),
    [
        (_doc(["#1", "#2"], gates=[_gate(-60, -40, ["#2", "#1"], "green")]), HOST_MAX, 2400),
        (_doc(["#1", "#2"], gates=[_gate(-60, -13, ["#1", "#2"], "green")]), HOST_MAX, 5640),
        (_doc(["#1", "#2"], gates=[_gate(-60, -40, ["#1", "#2"], "red")]), HOST_MAX, HOST_MAX),
        (_doc(["#1", "#2"], gates=[_gate(-60, -40, ["#1", "#2"], "killed")]), HOST_MAX, HOST_MAX),
        (_doc(["#1", "#2"], gates=[_gate(-60, -40, ["#1"], "green")]), HOST_MAX, HOST_MAX),
        (
            _doc(["#1", "#2"], lines=[_line("#1", -60, _gate(-60, -40, ["#1", "#2"]))]),
            HOST_MAX,
            HOST_MAX,
        ),
        (_doc(["#1", "#2"], gates=[_gate(-60, -10, ["#1", "#2"], "green")]), 3600, 3600),
    ],
    ids=[
        "green-over-exactly-this-set",
        "other-numbers",
        "red",
        "killed",
        "green-over-a-subset",
        "a-recorded-line",
        "capped-at-the-host-maximum",
    ],
)
def test_the_timeout_is_twice_a_green_gate_over_exactly_this_set_or_the_host_maximum(
    tmp_path: Path, doc: dict[str, Any], host_max: int, timeout: int
) -> None:
    code, payload = _fit(tmp_path, doc, closes=600, host_max=host_max)
    assert (code, payload["case"]) == (0, "fits")
    assert payload["timeout_seconds"] == timeout


def test_the_timeout_rounds_a_fractional_gate_up(tmp_path: Path) -> None:
    doc = _doc(["#1"], gates=[_gate(-10, -10 + 100.4 / 60, ["#1"], "green")])
    code, payload = _fit(tmp_path, doc, closes=60)
    assert (code, payload["timeout_seconds"]) == (0, 201)


@pytest.mark.parametrize(
    "doc",
    [
        [],
        {"candidate": ["#1"]},
        {"boarded": ["#1"], "candidate": "#1"},
        {"boarded": ["#1"], "candidate": [""]},
        _doc(["#1"], gates=[_gate(-10, -20, ["#1"], "green")]),
        _doc(["#1"], gates=[_gate(-20, -10, ["#1"], "passed")]),
        _doc(
            ["#1"],
            gates=[
                {
                    "started": "2026-12-09T09:00:00",
                    "ended": _z(-10),
                    "carried": ["#1"],
                    "outcome": "red",
                }
            ],
        ),
        _doc(["#1"], lines=[{"departure": _z(-60), "gate": None}]),
        _doc(["#1"], lines=[{"ticket": "#1", "gate": None}]),
    ],
    ids=[
        "not-an-object",
        "no-boarded",
        "candidate-not-an-array",
        "an-empty-item",
        "ended-before-started",
        "unknown-outcome",
        "an-instant-without-an-offset",
        "a-line-without-a-ticket",
        "a-line-without-a-departure",
    ],
)
def test_malformed_input_refuses(tmp_path: Path, doc: object) -> None:
    code, payload = _fit(tmp_path, doc, closes=60)
    assert (code, payload["case"]) == (2, "invalid-input")
    assert payload["reason"]


def test_unreadable_input_refuses(tmp_path: Path) -> None:
    source = tmp_path / "input.json"
    source.write_text("{not json")
    code, payload, _, err = _run(
        tmp_path, "--input", str(source), "--closes", _z(60), "--now", _z(0), "--host-max", "60"
    )
    assert (code, payload.get("case")) == (2, "invalid-input"), err


@pytest.mark.parametrize(
    "args",
    [
        ["--closes", _z(60), "--now", _z(0), "--host-max", "60"],
        ["--input", "input.json", "--now", _z(0), "--host-max", "60"],
        ["--input", "input.json", "--closes", _z(60), "--now", _z(0)],
        ["--input", "input.json", "--closes", "2026-12-09T11:00:00", "--host-max", "60"],
        ["--input", "input.json", "--closes", _z(60), "--host-max", "0"],
        ["--input", "input.json", "--closes", _z(60), "--host-max", "60", "--fast"],
    ],
    ids=[
        "no-input",
        "no-closes",
        "no-host-max",
        "closes-without-an-offset",
        "a-zero-host-max",
        "an-unknown-flag",
    ],
)
def test_bad_flags_are_usage_errors(tmp_path: Path, args: list[str]) -> None:
    (tmp_path / "input.json").write_text(json.dumps(_doc(["#1"])))
    code, _, out, err = _run(tmp_path, *args)
    assert (code, out) == (64, "")
    assert err.startswith("train-fit: ")

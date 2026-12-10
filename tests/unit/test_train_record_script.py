"""#865 — ``scripts/train-record.js``: the landing train's ``ejected:`` and ``train:`` records.

``skills/promote/references/train.md`` step 13 writes an ``ejected: <cause>``
comment on a ticket it ejects and a ``train: <departure> landed <n>, <why>``
comment on one it leaves parked, and a later train reads both back. One script
writes them (``render``) and reads them (``read``), so the two cannot drift.

What is measured here, one case per acceptance criterion:

* **Round trip** (AC-1). ``render`` output read back through ``read`` gives the
  decision ``render`` took, for every cause and for a ``train:`` record with and
  without a gate, from a comment array and from a plain record stream.
* **Second ejection** (AC-2). ``--cause`` answers true for a cause an earlier
  ejection carries and false for any other.
* **Two in a row** (AC-3). ``--landed 0`` with a why other than ``red base``,
  over a latest record reading ``landed 0`` with a why other than ``red base``,
  answers true; ``red base`` on either side, or a landing on either side,
  answers false; the latest record is chosen by departure.
* **Refusals** (AC-5). ``render`` refuses a decision that does not fit its
  shape, so no record the next train cannot read is printed.

The header lines are pinned to the spelling ``train.md`` gives them, because a
record written before this script existed is read by its header alone.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.unit._prose import REPO_ROOT

SCRIPT = REPO_ROOT / "scripts" / "train-record.js"

DEPARTURE = "2026-12-09T10:00:00Z"
LATER = "2026-12-10T10:00:00Z"
CLOSES = "2026-12-09T11:00:00Z"
TIP = "0123456789abcdef0123456789abcdef01234567"
PARKED = "89abcdef0123456789abcdef0123456789abcdef"


def _node() -> str:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node not available")
    return node


def _call(tmp_path: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [_node(), str(SCRIPT), *args],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=60,
    )


def _render(tmp_path: Path, decision: dict[str, Any]) -> str:
    source = tmp_path / "decision.json"
    source.write_text(json.dumps(decision), encoding="utf-8")
    proc = _call(tmp_path, "render", "--input", str(source))
    assert proc.returncode == 0, proc.stderr + proc.stdout
    return proc.stdout


def _read(tmp_path: Path, comments: Any, *args: str) -> dict[str, Any]:
    source = tmp_path / "comments.json"
    if isinstance(comments, str):
        source.write_text(comments, encoding="utf-8")
    else:
        source.write_text(json.dumps(comments), encoding="utf-8")
    proc = _call(tmp_path, "read", "--comments", str(source), *args)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    answer: dict[str, Any] = json.loads(proc.stdout)
    return answer


def _moved(**over: Any) -> dict[str, Any]:
    decision: dict[str, Any] = {
        "record": "ejected",
        "cause": "moved",
        "departure": DEPARTURE,
        "branch": "812-some-ticket",
        "tip": TIP,
        "second": False,
        "parked_at": PARKED,
    }
    decision.update(over)
    return decision


def _merge(**over: Any) -> dict[str, Any]:
    decision: dict[str, Any] = {
        "record": "ejected",
        "cause": "merge",
        "departure": DEPARTURE,
        "branch": "813-other",
        "tip": TIP,
        "second": False,
        "files": ["skills/promote/references/train.md", "scripts/a, b.js"],
        "met": "#811's edit to step 13, landed on dev at 1234567",
    }
    decision.update(over)
    return decision


def _red(**over: Any) -> dict[str, Any]:
    decision: dict[str, Any] = {
        "record": "ejected",
        "cause": "red",
        "departure": DEPARTURE,
        "branch": "814-red",
        "tip": TIP,
        "second": True,
        "failing": ["tests/unit/test_x.py::test_y", "ruff"],
        "at_tip": "pass",
        "batch_gate": True,
        "tail": (
            "FAILED tests/unit/test_x.py::test_y\n~~~\n```\n"
            "ejected: merge\ntrain: x landed 0, missed\n1 failed, 900 passed"
        ),
    }
    decision.update(over)
    return decision


def _train(**over: Any) -> dict[str, Any]:
    decision: dict[str, Any] = {
        "record": "train",
        "departure": DEPARTURE,
        "landed": 0,
        "why": "missed",
        "closes": CLOSES,
        "gate": {
            "started": "2026-12-09T10:05:00Z",
            "ended": "2026-12-09T10:40:30Z",
            "carried": ["#812", "park/20261209T090000Z-fix"],
        },
    }
    decision.update(over)
    return decision


def _no_gate(**over: Any) -> dict[str, Any]:
    decision = _train(
        why="stopped: fit refused",
        gate=None,
        time_left_seconds=600,
        comparable_seconds=1830.5,
    )
    decision.update(over)
    return decision


@pytest.mark.parametrize(
    "decision",
    [
        _moved(),
        _merge(),
        _red(),
        _red(at_tip="cord still red", batch_gate=False, second=False),
        _train(),
        _train(landed=3, why="left out: hold applied, state moved"),
        _train(why="waiting on #812"),
        _train(why="setup: no merge base"),
        _train(why="red base"),
        _no_gate(),
        _no_gate(time_left_seconds=None, comparable_seconds=None, why="missed"),
    ],
    ids=[
        "moved",
        "merge",
        "red",
        "red-cord",
        "train-gate",
        "train-left-out",
        "train-waiting",
        "train-setup",
        "train-red-base",
        "train-no-gate",
        "train-no-gate-no-fit",
    ],
)
def test_render_reads_back_to_the_same_decision(tmp_path: Path, decision: dict[str, Any]) -> None:
    """AC-1: a rendered record parses back to the decision, from a thread and from a stream."""
    body = _render(tmp_path, decision)
    thread = _read(
        tmp_path, [{"body": "**Claim.** unrelated"}, {"body": body + "\nThe hold's prose.\n"}]
    )
    assert thread["records"] == [decision]
    assert thread["unreadable"] == []
    stream = _read(tmp_path, body)
    assert stream["records"] == [decision]


def test_render_survives_crlf_bodies(tmp_path: Path) -> None:
    """AC-1: a body the forge returns with CRLF line ends reads the same."""
    for decision in (_red(), _train()):
        body = _render(tmp_path, decision).replace("\n", "\r\n")
        assert _read(tmp_path, [body])["records"] == [decision]


def test_header_lines_keep_the_spelling_train_md_gives_them(tmp_path: Path) -> None:
    """The header is the part an older record shares with a new one, so it is pinned."""
    assert _render(tmp_path, _moved()).splitlines()[0] == "ejected: moved"
    assert _render(tmp_path, _red()).splitlines()[0] == "ejected: red"
    first = _render(tmp_path, _train(landed=2, why="stopped: gate killed")).splitlines()[0]
    assert first == f"train: {DEPARTURE} landed 2, stopped: gate killed"


def test_a_header_alone_reads_with_its_fields_left_null(tmp_path: Path) -> None:
    """A record written by hand before this script parses by its header."""
    old = f"train: {DEPARTURE} landed 0, missed\nThe window closed at 11:00.\n"
    answer = _read(tmp_path, [old])
    [record] = answer["records"]
    assert (record["record"], record["landed"], record["why"]) == ("train", 0, "missed")
    assert record["gate"] is None
    assert record["closes"] is None
    assert answer["previous"]["departure"] == DEPARTURE


def test_a_header_that_breaks_its_grammar_is_unreadable(tmp_path: Path) -> None:
    """A malformed header is reported, never taken as a record."""
    answer = _read(
        tmp_path, ["ejected: flaky\nbranch: x", f"train: {DEPARTURE} landed some, missed"]
    )
    assert answer["records"] == []
    assert [entry["line"] for entry in answer["unreadable"]] == [
        "ejected: flaky",
        f"train: {DEPARTURE} landed some, missed",
    ]


def test_a_second_ejection_is_the_same_cause_only(tmp_path: Path) -> None:
    """AC-2: an earlier ejection for the cause makes this one the second; another cause does not."""
    thread = [_render(tmp_path, _red()), _render(tmp_path, _train())]
    assert _read(tmp_path, thread, "--cause", "red")["second"] is True
    assert _read(tmp_path, thread, "--cause", "merge")["second"] is False
    assert _read(tmp_path, thread, "--cause", "moved")["second"] is False
    assert _read(tmp_path, [], "--cause", "red")["second"] is False


def test_second_is_absent_without_a_cause(tmp_path: Path) -> None:
    """``second`` answers only the question it was asked."""
    assert "second" not in _read(tmp_path, [_render(tmp_path, _red())])


@pytest.mark.parametrize(
    ("previous", "landed", "why", "expected"),
    [
        (_train(landed=0, why="missed"), "0", "missed", True),
        (_train(landed=0, why="stopped: gate killed"), "0", "left out: hold", True),
        (_train(landed=0, why="red base"), "0", "missed", False),
        (_train(landed=0, why="missed"), "0", "red base", False),
        (_train(landed=1, why="missed"), "0", "missed", False),
        (_train(landed=0, why="missed"), "2", "missed", False),
    ],
    ids=[
        "both-missed",
        "stopped-then-left-out",
        "previous-red-base",
        "this-red-base",
        "previous-landed",
        "this-landed",
    ],
)
def test_two_trains_in_a_row_landing_nothing(
    tmp_path: Path, previous: dict[str, Any], landed: str, why: str, expected: bool
) -> None:
    """AC-3: two trains landing nothing pull the cord, unless a red base stopped either."""
    answer = _read(tmp_path, [_render(tmp_path, previous)], "--landed", landed, "--why", why)
    assert answer["two_in_a_row"] is expected
    assert answer["previous"] == previous


def test_two_in_a_row_reads_the_latest_departure(tmp_path: Path) -> None:
    """AC-3: the latest record by departure is read, whatever order the thread lists them in."""
    newer = _train(departure=LATER, landed=2, why="missed")
    older = _train(landed=0, why="missed")
    thread = [_render(tmp_path, newer), _render(tmp_path, older)]
    answer = _read(tmp_path, thread, "--landed", "0", "--why", "missed")
    assert answer["previous"] == newer
    assert answer["two_in_a_row"] is False


def test_no_previous_train_is_not_two_in_a_row(tmp_path: Path) -> None:
    """AC-3: with no earlier record there is one empty train, not two."""
    answer = _read(tmp_path, [_render(tmp_path, _red())], "--landed", "0", "--why", "missed")
    assert answer["previous"] is None
    assert answer["two_in_a_row"] is False


def test_previous_gate_is_the_shape_train_fit_takes(tmp_path: Path) -> None:
    """The previous record's gate passes to ``train-fit.js`` as a ``lines[].gate`` unchanged."""
    record = _train(landed=0, why="missed", departure=DEPARTURE)
    answer = _read(tmp_path, [_render(tmp_path, record)])
    fit_input = {
        "boarded": ["#812"],
        "candidate": ["#812", "park/20261209T090000Z-fix"],
        "lines": [
            {
                "ticket": "#812",
                "departure": answer["previous"]["departure"],
                "gate": answer["previous"]["gate"],
            }
        ],
    }
    source = tmp_path / "fit.json"
    source.write_text(json.dumps(fit_input), encoding="utf-8")
    proc = subprocess.run(
        [
            _node(),
            str(REPO_ROOT / "scripts" / "train-fit.js"),
            "--input",
            str(source),
            "--closes",
            CLOSES,
            "--now",
            DEPARTURE,
            "--host-max",
            "7200",
        ],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    fit = json.loads(proc.stdout)
    assert fit["comparable"]["source"] == "line"
    assert fit["comparable"]["seconds"] == 2130


@pytest.mark.parametrize(
    "decision",
    [
        _moved(cause="flaky"),
        _moved(record="note"),
        _train(why="because"),
        _train(why="stopped: "),
        _train(landed=-1),
        _train(landed="0"),
        _train(gate={"started": "2026-12-09T10:05:00Z", "carried": []}),
        _train(
            gate={"started": "2026-12-09T10:05:00Z", "ended": "2026-12-09T10:00:00Z", "carried": []}
        ),
        _train(departure="yesterday"),
        _train(time_left_seconds=60),
        _moved(branch="a\nejected: red"),
        _moved(parked_at=None),
        _merge(files=[]),
        _merge(files=[""]),
        _red(at_tip="maybe"),
        _red(batch_gate="yes"),
    ],
    ids=[
        "cause",
        "record",
        "why",
        "empty-stop-reason",
        "negative-landed",
        "string-landed",
        "gate-missing-ended",
        "gate-ends-before-start",
        "departure",
        "time-left-beside-a-gate",
        "newline-in-a-field",
        "moved-without-park-commit",
        "merge-without-files",
        "empty-list-item",
        "at-tip",
        "batch-gate-not-boolean",
    ],
)
def test_render_refuses_a_decision_that_does_not_fit_the_shape(
    tmp_path: Path, decision: dict[str, Any]
) -> None:
    """AC-5: no record the next train cannot read is printed."""
    source = tmp_path / "decision.json"
    source.write_text(json.dumps(decision), encoding="utf-8")
    proc = _call(tmp_path, "render", "--input", str(source))
    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert json.loads(proc.stdout)["case"] == "invalid-input"


@pytest.mark.parametrize(
    "args",
    [
        ["publish"],
        [],
        ["render"],
        ["read"],
        ["read", "--comments", "x.json", "--landed", "0"],
        ["read", "--comments", "x.json", "--cause", "flaky"],
        ["read", "--comments", "x.json", "--landed", "none", "--why", "missed"],
        ["render", "--input", "x.json", "--input", "y.json"],
    ],
    ids=[
        "mode",
        "no-mode",
        "render-no-input",
        "read-no-comments",
        "landed-without-why",
        "cause",
        "landed-word",
        "twice",
    ],
)
def test_usage_errors_exit_64(tmp_path: Path, args: list[str]) -> None:
    """A malformed command line is a usage error, named on stderr."""
    proc = _call(tmp_path, *args)
    assert proc.returncode == 64
    assert proc.stderr.startswith("train-record: ")
    assert proc.stdout == ""


def test_an_unreadable_input_file_refuses(tmp_path: Path) -> None:
    """A missing input is a refusal the caller can read, never a crash."""
    proc = _call(tmp_path, "read", "--comments", str(tmp_path / "absent.json"))
    assert proc.returncode == 2
    assert json.loads(proc.stdout)["case"] == "invalid-input"


def test_read_takes_an_array_of_pages(tmp_path: Path) -> None:
    """A thread fetched page by page and slurped into one array reads every page."""
    first = _render(tmp_path, _moved())
    second = _render(tmp_path, _train(landed=0, why="missed"))
    answer = _read(
        tmp_path,
        [[{"body": "**Claim.** unrelated"}, {"body": first}], [{"body": second}]],
        "--cause",
        "moved",
        "--landed",
        "0",
        "--why",
        "missed",
    )
    assert [r["record"] for r in answer["records"]] == ["ejected", "train"]
    assert answer["second"] is True
    assert answer["two_in_a_row"] is True


@pytest.mark.parametrize(
    "shape",
    ["issue-view", "linear", "pages-concatenated", "truncated-array", "bare-object"],
)
def test_read_refuses_json_that_is_not_a_comment_array(tmp_path: Path, shape: str) -> None:
    """A JSON payload that is not an array of comments refuses rather than reading as no records.

    Read as a plain stream, these shapes hold no record header at line start, so
    the read would answer no second ejection and no empty train in a row, and
    silently disable both holds.
    """
    body = _render(tmp_path, _moved())
    comment = {"body": body}
    payloads = {
        "issue-view": json.dumps({"comments": [comment]}),
        "linear": json.dumps({"data": {"issue": {"comments": {"nodes": [comment]}}}}),
        "pages-concatenated": json.dumps([comment]) + json.dumps([comment]),
        "truncated-array": json.dumps([comment])[:-1],
        "bare-object": json.dumps(comment),
    }
    source = tmp_path / "comments.json"
    source.write_text(payloads[shape], encoding="utf-8")
    proc = _call(tmp_path, "read", "--comments", str(source), "--cause", "moved")
    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert json.loads(proc.stdout)["case"] == "invalid-input"

"""``scripts/rank.js``: the ranking ``work-discovery`` applies to a queue snapshot.

The order is strict, so a script computes it: drop each ticket with an open
blocker, then priced before unpriced and by the board's declared order, then the
longest ``blocking`` set, then the parent with the fewest open children, then
the lowest id. Each eval from ``skills/work-discovery/evals/evals.json`` that
ends on a pick or a stop over the queue (6 to 12) is one fixture here, with the
pick and the key that decided it.

A snapshot that cannot support a ranking (incomplete, a read unreadable, or a
cord not clear) is refused with no order at all, because a stopped line
publishes no ranking.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.unit._prose import REPO_ROOT

SCRIPT = REPO_ROOT / "scripts" / "rank.js"

PRIORITIES = ["P0", "P1", "P2", "P3"]


def _node() -> str:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node not available")
    return node


def _row(
    number: int,
    priority: str | None,
    *,
    state: str | None = "Todo",
    kind: str = "other",
    held: bool = False,
    blocked_by: list[int] | None = None,
    blocking: list[int] | None = None,
    parent: tuple[int, int] | None = None,
) -> dict[str, Any]:
    return {
        "number": number,
        "title": f"ticket {number}",
        "state": state,
        "kind": kind,
        "priority": priority,
        "held": held,
        "labels": [],
        "blocked_by": blocked_by or [],
        "blocking": blocking or [],
        "parent": None if parent is None else {"number": parent[0], "open_children": parent[1]},
    }


def _snapshot(
    rows: list[dict[str, Any]],
    *,
    complete: bool = True,
    unreadable: list[dict[str, Any]] | None = None,
    cord: dict[str, Any] | None = None,
    unpriced: list[int] | None = None,
) -> dict[str, Any]:
    return {
        "complete": complete,
        "unreadable": unreadable or [],
        "priorities": PRIORITIES,
        "cord": cord or {"status": "clear", "tickets": []},
        "rows": rows,
        "unpriced": unpriced or [],
        "stateless": [],
        "in_flight": [],
    }


def _rank(tmp_path: Path, snapshot: Any, *args: str) -> tuple[int, dict[str, Any], str]:
    path = tmp_path / "snapshot.json"
    path.write_text(snapshot if isinstance(snapshot, str) else json.dumps(snapshot))
    proc = subprocess.run(
        [_node(), str(SCRIPT), "--snapshot", str(path), *args],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=60,
    )
    payload: dict[str, Any] = {}
    if proc.stdout.strip():
        payload = json.loads(proc.stdout)
    return proc.returncode, payload, proc.stderr


def test_eval_6_a_read_at_its_limit_stops_and_ranks_nothing(tmp_path: Path) -> None:
    rows = [_row(n, "P2") for n in (10, 11, 12, 13)]
    code, out, _ = _rank(
        tmp_path,
        _snapshot(rows, complete=False, cord={"status": "incomplete", "tickets": []}),
    )
    assert code == 2
    assert out["status"] == "stopped"
    assert "complete" in out["reason"]
    assert "order" not in out
    assert "pick" not in out


def test_eval_7_the_longest_blocking_set_decides_and_a_blocked_ticket_is_dropped(
    tmp_path: Path,
) -> None:
    rows = [
        _row(94, "P2", blocking=[96]),
        _row(95, "P3", kind="bug"),
        _row(96, "P2", blocked_by=[94]),
        _row(97, "P2", blocking=[99, 100]),
        _row(98, "P2", state="In Progress"),
        _row(99, "P3", state="Backlog", blocked_by=[97]),
    ]
    code, out, err = _rank(tmp_path, _snapshot(rows))
    assert code == 0, err
    assert out["status"] == "ranked"
    assert out["pick"] == 97
    assert out["decided_by"] == "blocking"
    assert out["blocked"] == [96]
    assert [r["number"] for r in out["order"]] == [97, 94, 95]


def test_eval_8_open_bugs_with_no_board_row_are_not_candidates(tmp_path: Path) -> None:
    rows = [
        _row(57, "P2"),
        _row(58, "P3"),
        _row(61, None, state=None, kind="bug"),
        _row(62, None, state=None, kind="bug"),
    ]
    code, out, err = _rank(tmp_path, _snapshot(rows, unpriced=[61, 62]))
    assert code == 0, err
    assert out["pick"] == 57
    assert out["decided_by"] == "priority"
    assert [r["number"] for r in out["order"]] == [57, 58]


def test_eval_9_the_higher_priority_wins(tmp_path: Path) -> None:
    rows = [_row(n, "P2", state="In Progress") for n in (40, 41, 42, 43)]
    rows += [_row(44, "P3"), _row(47, "P2"), _row(51, None, state="Todo", kind="bug")]
    code, out, err = _rank(tmp_path, _snapshot(rows, unpriced=[51]))
    assert code == 0, err
    assert out["pick"] == 47
    assert out["decided_by"] == "priority"


def test_eval_10_an_unpriced_ticket_ranks_after_every_priced_one(tmp_path: Path) -> None:
    rows = [_row(80, None, blocking=[83, 84]), _row(81, "P3")]
    code, out, err = _rank(tmp_path, _snapshot(rows))
    assert code == 0, err
    assert out["pick"] == 81
    assert out["decided_by"] == "priority"
    assert [r["number"] for r in out["order"]] == [81, 80]
    assert out["unpriced_passed_over"] == [80]


def test_eval_11_the_close_out_breaks_a_tie_and_is_reported(tmp_path: Path) -> None:
    rows = [
        _row(90, "P2", blocking=[95], parent=(70, 4)),
        _row(94, "P2", blocking=[96], parent=(60, 1)),
    ]
    code, out, err = _rank(tmp_path, _snapshot(rows))
    assert code == 0, err
    assert out["pick"] == 94
    assert out["decided_by"] == "close-out"
    assert out["close_out"] == {"parent": 60, "open_children": 1}


def test_eval_12_a_longer_blocking_set_outranks_the_close_out(tmp_path: Path) -> None:
    rows = [
        _row(90, "P2", blocking=[95, 97], parent=(70, 4)),
        _row(94, "P2", blocking=[96], parent=(60, 1)),
    ]
    code, out, err = _rank(tmp_path, _snapshot(rows))
    assert code == 0, err
    assert out["pick"] == 90
    assert out["decided_by"] == "blocking"
    assert out["close_out"] is None


def test_a_pulled_cord_is_echoed_and_nothing_is_ranked(tmp_path: Path) -> None:
    cord = {"status": "pulled", "tickets": [{"number": 88, "state": "In Review"}]}
    code, out, _ = _rank(tmp_path, _snapshot([_row(92, "P2")], cord=cord))
    assert code == 2
    assert out["status"] == "stopped"
    assert out["cord"] == cord
    assert "order" not in out


def test_an_unreadable_read_stops_the_ranking(tmp_path: Path) -> None:
    unreadable = [{"read": "board", "error": "HTTP 403"}]
    code, out, _ = _rank(
        tmp_path,
        _snapshot(
            [_row(1, "P2")],
            unreadable=unreadable,
            cord={"status": "unreadable", "tickets": []},
        ),
    )
    assert code == 2
    assert out["status"] == "stopped"
    assert "board" in out["reason"]
    assert "order" not in out


def test_a_held_ticket_is_never_a_candidate(tmp_path: Path) -> None:
    rows = [_row(1, "P0", held=True), _row(2, "P3")]
    code, out, err = _rank(tmp_path, _snapshot(rows))
    assert code == 0, err
    assert out["pick"] == 2
    assert out["decided_by"] == "only"


def test_backlog_is_ranked_by_the_same_order(tmp_path: Path) -> None:
    rows = [
        _row(5, "P2"),
        _row(6, "P3", state="Backlog"),
        _row(7, "P2", state="Backlog", blocked_by=[5]),
        _row(8, "P2", state="Backlog"),
    ]
    code, out, err = _rank(tmp_path, _snapshot(rows), "--state", "Backlog")
    assert code == 0, err
    assert out["pick"] == 8
    assert [r["number"] for r in out["order"]] == [8, 6]
    assert out["blocked"] == [7]


def test_two_children_of_one_parent_fall_through_to_id(tmp_path: Path) -> None:
    rows = [_row(31, "P2", parent=(9, 2)), _row(30, "P2", parent=(9, 2))]
    code, out, err = _rank(tmp_path, _snapshot(rows))
    assert code == 0, err
    assert out["pick"] == 30
    assert out["decided_by"] == "id"
    assert out["close_out"] is None


def test_a_ticket_with_no_parent_takes_no_part_in_the_close_out(tmp_path: Path) -> None:
    rows = [_row(41, "P2", parent=(9, 1)), _row(40, "P2")]
    code, out, err = _rank(tmp_path, _snapshot(rows))
    assert code == 0, err
    assert out["pick"] == 40
    assert out["decided_by"] == "id"


def test_an_unknown_priority_ranks_as_unpriced(tmp_path: Path) -> None:
    rows = [_row(1, "urgent"), _row(2, "P3")]
    code, out, err = _rank(tmp_path, _snapshot(rows))
    assert code == 0, err
    assert out["pick"] == 2
    assert out["unpriced_passed_over"] == [1]


def test_no_candidate_is_an_empty_queue(tmp_path: Path) -> None:
    rows = [_row(1, "P2", state="In Review"), _row(2, "P2", blocked_by=[1])]
    code, out, err = _rank(tmp_path, _snapshot(rows))
    assert code == 0, err
    assert out["status"] == "empty"
    assert out["pick"] is None
    assert out["order"] == []
    assert out["blocked"] == [2]


def test_a_malformed_snapshot_is_refused(tmp_path: Path) -> None:
    code, out, _ = _rank(tmp_path, "not json")
    assert code == 2
    assert out["status"] == "invalid"
    code, out, _ = _rank(tmp_path, {"rows": []})
    assert code == 2
    assert out["status"] == "invalid"


def test_the_snapshot_is_read_from_stdin_by_default(tmp_path: Path) -> None:
    proc = subprocess.run(
        [_node(), str(SCRIPT)],
        input=json.dumps(_snapshot([_row(3, "P1")])),
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    assert json.loads(proc.stdout)["pick"] == 3


@pytest.mark.parametrize("args", [("--state", "Done"), ("--bogus", "x"), ("--state",)])
def test_a_bad_argument_is_a_usage_error(tmp_path: Path, args: tuple[str, ...]) -> None:
    code, out, err = _rank(tmp_path, _snapshot([]), *args)
    assert code == 64
    assert out == {}
    assert "rank:" in err

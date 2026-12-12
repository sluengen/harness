"""``scripts/queue-read.js`` over ``tracker: linear``: the same snapshot, read from Linear.

A consuming repo on Linear gets the snapshot a GitHub repo gets, so ``rank.js``
ranks it with no hand-built step (#871). The read runs against a fake ``curl``
placed first on ``PATH``, which answers Linear's GraphQL endpoint from a fixture
and logs every call it receives, with the ``Authorization`` header it would have
sent.

Measured here:

* **Shape.** The snapshot carries the keys the GitHub snapshot carries; a row is
  keyed by Linear's integer issue ``number`` within the team, with its
  ``identifier`` beside it. State comes from the workflow state's ``type``
  (``backlog`` is Backlog, ``unstarted`` is Todo, a ``started`` state keeps its
  name); priority ``1``..``4`` is ``P1``..``P4`` and ``0`` is unpriced.
* **Relations.** ``blocked_by`` is the open ``blocks`` edges in
  ``inverseRelations``, ``blocking`` the open ones in ``relations``; a closed
  blocker or another relation type is not a blocker.
* **Ranking.** ``rank.js`` ranks the snapshot as it stands.
* **Completeness.** ``pageInfo.hasNextPage`` at the limit is a read that stopped:
  re-read once at twice the limit, and still stopped, the cord is ``incomplete``.
* **Access.** The three paths of ``tracker`` -> ``references/linear.md`` are
  probed in order; a key is passed to ``curl`` through its environment, never
  on its command line; every path failing is an ``unreadable`` cord, never a
  clear one.
* **Team.** Exactly one team is the team; with more, ``tracker_address.team``
  picks it, and without one the read is unreadable.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from tests.unit._prose import REPO_ROOT

SCRIPT = REPO_ROOT / "scripts" / "queue-read.js"
RANK = REPO_ROOT / "scripts" / "rank.js"
CLAIM = REPO_ROOT / "scripts" / "claim.js"

NOW = "2026-12-09T14:30:00Z"
KEY = "lin_api_secret_value"

CONFIG = "tracker: linear\nloop:\n  cord_claim_minutes: 120\n"

FAKE_CURL = """\
import json, os, sys

fixture = json.load(open(os.environ["FAKE_CURL_FIXTURE"]))
args = sys.argv[1:]
body = args[args.index("-d") + 1] if "-d" in args else None
if body == "@-":
    body = sys.stdin.read()
request = json.loads(body) if body else {}
query = request.get("query", "")
variables = request.get("variables") or {}

header = None
if "--expand-header" in args:
    template = args[args.index("--expand-header") + 1]
    if "LINEAR_API_KEY" not in os.environ:
        sys.stderr.write("curl: (2) variable expansion failure\\n")
        sys.exit(2)
    header = template.replace("{{LINEAR_API_KEY}}", os.environ["LINEAR_API_KEY"])
for i, a in enumerate(args):
    if a == "-H" and args[i + 1].lower().startswith("authorization"):
        header = args[i + 1]

with open(os.environ["FAKE_CURL_LOG"], "a") as log:
    call = {"argv": args, "query": query, "variables": variables, "auth": header}
    log.write(json.dumps(call) + "\\n")

auth = fixture.get("auth", "proxy")
if auth == "none" or (auth.startswith("key:") and header != "Authorization: " + auth[4:]):
    print(json.dumps({"errors": [{"message": "Authentication required, not authenticated"}]}))
    sys.exit(0)


def answer(data):
    print(json.dumps({"data": data}))
    sys.exit(0)


if "viewer" in query:
    answer({"viewer": {"id": "user-1"}})
if "teams" in query:
    default = [{"id": "t1", "key": "CAL", "name": "Calibrate"}]
    answer({"teams": {"nodes": fixture.get("teams", default)}})
if "issues(" in query:
    if "queue_error" in fixture:
        print(json.dumps({"errors": [{"message": fixture["queue_error"]}]}))
        sys.exit(0)
    team = variables.get("team")
    nodes = [n for n in fixture.get("issues", []) if n.get("team", "CAL") == team]
    nodes = [{k: v for k, v in n.items() if k != "team"} for n in nodes]
    first = int(variables["first"])
    start = int(variables["after"]) if variables.get("after") else 0
    page = nodes[start : start + first]
    end = start + len(page)
    info = {"hasNextPage": end < len(nodes), "endCursor": str(end)}
    answer({"issues": {"nodes": page, "pageInfo": info}})
if "comments" in query:
    ident = variables["id"]
    nodes = fixture.get("comments", {}).get(ident, [])
    answer({"issue": {"comments": {"nodes": nodes, "pageInfo": {"hasNextPage": False}}}})
if "children" in query:
    ident = variables["id"]
    nodes = [{"state": {"type": t}} for t in fixture.get("children", {}).get(ident, [])]
    answer({"issue": {"children": {"nodes": nodes, "pageInfo": {"hasNextPage": False}}}})
print(json.dumps({"errors": [{"message": "unexpected query " + query[:60]}]}))
"""

STATES = {
    "Backlog": ("Backlog", "backlog"),
    "Todo": ("Todo", "unstarted"),
    "In Progress": ("In Progress", "started"),
    "In Review": ("In Review", "started"),
}


def _node() -> str:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node not available")
    return node


def _ref(number: int, state_type: str = "unstarted") -> dict[str, Any]:
    return {"number": number, "identifier": f"CAL-{number}", "state": {"type": state_type}}


def _issue(
    number: int,
    state: str = "Todo",
    *,
    priority: int = 2,
    bug: bool = False,
    labels: tuple[str, ...] = (),
    assignee: bool = False,
    parent: int | None = None,
    blocked_by: tuple[tuple[int, str], ...] = (),
    blocking: tuple[tuple[int, str], ...] = (),
    other_relations: tuple[tuple[int, str], ...] = (),
    project: str | None = None,
    team: str = "CAL",
) -> dict[str, Any]:
    name, kind = STATES[state]
    names = list(labels) + (["Bug"] if bug else [])
    relations = [{"type": "blocks", "relatedIssue": _ref(n, t)} for n, t in blocking]
    relations += [{"type": "related", "relatedIssue": _ref(n, t)} for n, t in other_relations]
    inverse = [{"type": "blocks", "issue": _ref(n, t)} for n, t in blocked_by]
    return {
        "team": team,
        "number": number,
        "identifier": f"{team}-{number}",
        "title": f"ticket {number}",
        "priority": priority,
        "state": {"name": name, "type": kind},
        "assignee": {"id": "u9"} if assignee else None,
        "labels": {"nodes": [{"name": n} for n in names]},
        "project": None if project is None else {"name": project},
        "parent": None if parent is None else {"number": parent, "identifier": f"CAL-{parent}"},
        "relations": {"nodes": relations},
        "inverseRelations": {"nodes": inverse},
    }


def _read(
    tmp_path: Path,
    fixture: dict[str, Any],
    *args: str,
    config: str = CONFIG,
    env_extra: dict[str, str] | None = None,
    env_file: tuple[str, str] | None = None,
) -> tuple[int, dict[str, Any], str, list[dict[str, Any]]]:
    repo = tmp_path / "repo"
    repo.mkdir(exist_ok=True)
    (repo / "harness.yaml").write_text(config)
    if env_file is not None:
        (repo / env_file[0]).write_text(env_file[1])
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    curl = bin_dir / "curl"
    curl.write_text("#!" + sys.executable + "\n" + FAKE_CURL)
    curl.chmod(0o755)
    (tmp_path / "fixture.json").write_text(json.dumps(fixture))
    log = tmp_path / "curl.log"
    log.write_text("")
    env = {k: v for k, v in os.environ.items() if k != "LINEAR_API_KEY"}
    env.update(
        {
            "PATH": f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}",
            "FAKE_CURL_FIXTURE": str(tmp_path / "fixture.json"),
            "FAKE_CURL_LOG": str(log),
        }
    )
    env.update(env_extra or {})
    proc = subprocess.run(
        [_node(), str(SCRIPT), "--repo", str(repo), "--now", NOW, *args],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=120,
        env=env,
    )
    payload: dict[str, Any] = {}
    if proc.stdout.strip():
        payload = json.loads(proc.stdout)
    calls = [json.loads(line) for line in log.read_text().splitlines()]
    return proc.returncode, payload, proc.stderr, calls


def _rows(out: dict[str, Any]) -> dict[int, dict[str, Any]]:
    return {r["number"]: r for r in out["rows"]}


def _queue_firsts(calls: list[dict[str, Any]]) -> list[int]:
    return [
        int(c["variables"]["first"])
        for c in calls
        if "issues(" in c["query"] and not c["variables"].get("after")
    ]


GITHUB_KEYS = {
    "complete",
    "reads",
    "unreadable",
    "priorities",
    "cord",
    "unpriced",
    "stateless",
    "in_flight",
    "claims",
    "rows",
}


def test_a_linear_queue_reads_as_the_github_snapshot_shape(tmp_path: Path) -> None:
    issues = [
        _issue(10, "Todo", priority=2, labels=("assurance:simple",), project="Ops"),
        _issue(11, "Backlog", priority=3),
        _issue(12, "In Progress", priority=2),
        _issue(13, "In Review", priority=4, assignee=True),
        _issue(14, "Todo", priority=0),
    ]
    code, out, err, _ = _read(tmp_path, {"issues": issues})
    assert code == 0, err
    assert set(out) == GITHUB_KEYS
    assert out["complete"] is True
    assert out["unreadable"] == []
    assert out["cord"] == {"status": "clear", "tickets": []}
    assert out["priorities"] == ["P1", "P2", "P3", "P4"]
    rows = _rows(out)
    assert sorted(rows) == [10, 11, 12, 13, 14]
    assert rows[10]["identifier"] == "CAL-10"
    assert rows[10]["labels"] == ["assurance:simple"]
    assert rows[10]["project"] == "Ops"
    assert rows[11]["project"] is None
    assert {n: r["state"] for n, r in rows.items()} == {
        10: "Todo",
        11: "Backlog",
        12: "In Progress",
        13: "In Review",
        14: "Todo",
    }
    assert {n: r["priority"] for n, r in rows.items()} == {
        10: "P2",
        11: "P3",
        12: "P2",
        13: "P4",
        14: None,
    }
    assert rows[13]["held"] is True and rows[10]["held"] is False
    assert {r["kind"] for r in rows.values()} == {"other"}
    assert [r["number"] for r in out["in_flight"]] == [12, 13]
    assert out["stateless"] == []
    assert out["unpriced"] == []
    assert out["claims"] == "declared"


def test_blockers_are_the_open_blocks_edges_read_from_both_directions(tmp_path: Path) -> None:
    issues = [
        _issue(
            20,
            blocked_by=((21, "unstarted"), (22, "completed"), (23, "canceled")),
            other_relations=((24, "unstarted"),),
        ),
        _issue(21, blocking=((20, "unstarted"), (25, "completed"))),
        _issue(26, blocked_by=((99, "backlog"),)),
    ]
    code, out, err, _ = _read(tmp_path, {"issues": issues})
    assert code == 0, err
    rows = _rows(out)
    assert rows[20]["blocked_by"] == [21]
    assert rows[20]["blocking"] == []
    assert rows[21]["blocking"] == [20]
    assert rows[21]["blocked_by"] == []
    assert rows[26]["blocked_by"] == [99]


def test_a_parent_carries_its_open_children(tmp_path: Path) -> None:
    issues = [_issue(30, parent=40), _issue(31, parent=40), _issue(32)]
    children = {"CAL-40": ["unstarted", "completed", "started", "canceled"]}
    fixture = {"issues": issues, "children": children}
    code, out, err, calls = _read(tmp_path, fixture)
    assert code == 0, err
    rows = _rows(out)
    assert rows[30]["parent"] == {"number": 40, "open_children": 2}
    assert rows[32]["parent"] is None
    assert sum(1 for c in calls if "children" in c["query"]) == 1


def test_rank_ranks_a_linear_snapshot_with_no_hand_built_step(tmp_path: Path) -> None:
    issues = [
        _issue(50, priority=3),
        _issue(51, priority=2, blocked_by=((52, "unstarted"),)),
        _issue(52, priority=2, blocking=((51, "unstarted"),)),
        _issue(53, priority=0),
        _issue(54, "Backlog", priority=1),
    ]
    code, out, err, _ = _read(tmp_path, {"issues": issues})
    assert code == 0, err
    snap = tmp_path / "snap.json"
    snap.write_text(json.dumps(out))
    proc = subprocess.run(
        [_node(), str(RANK), "--snapshot", str(snap)],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    ranked = json.loads(proc.stdout)
    assert ranked["status"] == "ranked"
    assert ranked["pick"] == 52
    assert [r["number"] for r in ranked["order"]] == [52, 50, 53]
    assert ranked["blocked"] == [51]
    assert ranked["unpriced_passed_over"] == [53]


def test_a_bug_at_priority_one_is_the_cord_and_one_at_zero_is_unpriced(tmp_path: Path) -> None:
    issues = [
        _issue(60, priority=1, bug=True),
        _issue(61, priority=0, bug=True),
        _issue(62, priority=1),
    ]
    code, out, err, _ = _read(tmp_path, {"issues": issues})
    assert code == 0, err
    assert out["cord"]["status"] == "pulled"
    assert [t["number"] for t in out["cord"]["tickets"]] == [60]
    assert out["unpriced"] == [61]
    assert _rows(out)[60]["kind"] == "bug"


def test_a_read_still_stopped_after_the_retry_is_incomplete(tmp_path: Path) -> None:
    issues = [_issue(n) for n in range(1, 6)]
    code, out, err, calls = _read(tmp_path, {"issues": issues}, "--limit", "2")
    assert code == 0, err
    assert out["complete"] is False
    assert out["cord"]["status"] == "incomplete"
    assert out["reads"]["issues"] == {"limit": 4, "rows": 4}
    assert _queue_firsts(calls)[0] <= 2


def test_the_retry_at_twice_the_limit_can_complete_the_read(tmp_path: Path) -> None:
    issues = [_issue(n) for n in range(1, 4)]
    code, out, err, _ = _read(tmp_path, {"issues": issues}, "--limit", "2")
    assert code == 0, err
    assert out["complete"] is True
    assert out["cord"] == {"status": "clear", "tickets": []}
    assert out["reads"]["issues"] == {"limit": 4, "rows": 3}
    assert sorted(_rows(out)) == [1, 2, 3]


def test_a_host_held_credential_sends_no_authorization(tmp_path: Path) -> None:
    code, out, err, calls = _read(tmp_path, {"issues": [_issue(1)]})
    assert code == 0, err
    assert out["complete"] is True
    assert calls and all(c["auth"] is None for c in calls)


def test_a_key_in_the_environment_is_sent_but_never_on_the_command_line(tmp_path: Path) -> None:
    fixture = {"issues": [_issue(1)], "auth": f"key:{KEY}"}
    code, out, err, calls = _read(tmp_path, fixture, env_extra={"LINEAR_API_KEY": KEY})
    assert code == 0, err
    assert out["complete"] is True and sorted(_rows(out)) == [1]
    assert any(c["auth"] == f"Authorization: {KEY}" for c in calls)
    assert not any(KEY in a for c in calls for a in c["argv"])
    assert KEY not in json.dumps(out) and KEY not in err


def test_a_key_in_the_declared_env_file_is_read_and_unquoted(tmp_path: Path) -> None:
    fixture = {"issues": [_issue(1)], "auth": f"key:{KEY}"}
    config = CONFIG + "env:\n  file: .env.team\n"
    env_file = (".env.team", f"OTHER=1\nLINEAR_API_KEY=\"{KEY}\"\n")
    code, out, err, calls = _read(tmp_path, fixture, config=config, env_file=env_file)
    assert code == 0, err
    assert out["complete"] is True and sorted(_rows(out)) == [1]
    assert any(c["auth"] == f"Authorization: {KEY}" for c in calls)
    assert not any(KEY in a for c in calls for a in c["argv"])
    assert KEY not in json.dumps(out) and KEY not in err


def test_with_no_declared_env_file_the_repo_dot_env_is_read(tmp_path: Path) -> None:
    fixture = {"issues": [_issue(1)], "auth": f"key:{KEY}"}
    code, out, err, _ = _read(tmp_path, fixture, env_file=(".env", f"LINEAR_API_KEY={KEY}\n"))
    assert code == 0, err
    assert out["complete"] is True


def test_no_path_reaching_linear_is_an_unreadable_cord_not_a_clear_one(tmp_path: Path) -> None:
    fixture = {"issues": [_issue(1, priority=1, bug=True)], "auth": "none"}
    code, out, err, _ = _read(tmp_path, fixture, env_file=(".env", "LINEAR_API_KEY=\n"))
    assert code == 0, err
    assert out["cord"] == {"status": "unreadable", "tickets": []}
    assert out["complete"] is False
    assert out["rows"] == []
    assert out["unreadable"] and out["unreadable"][0]["read"] == "linear"
    assert "Authentication required" in out["unreadable"][0]["error"]


def test_a_queue_read_answering_errors_is_unreadable(tmp_path: Path) -> None:
    fixture = {"issues": [_issue(1)], "queue_error": "Query too complex"}
    code, out, err, _ = _read(tmp_path, fixture)
    assert code == 0, err
    assert out["cord"]["status"] == "unreadable"
    assert any("Query too complex" in u["error"] for u in out["unreadable"])


def test_two_teams_without_a_declared_team_is_unreadable(tmp_path: Path) -> None:
    teams = [{"id": "t1", "key": "CAL", "name": "A"}, {"id": "t2", "key": "ERP", "name": "B"}]
    code, out, err, _ = _read(tmp_path, {"issues": [_issue(1)], "teams": teams})
    assert code == 0, err
    assert out["cord"]["status"] == "unreadable"
    assert any(u["read"] == "team" for u in out["unreadable"])


def test_a_declared_team_settles_two(tmp_path: Path) -> None:
    teams = [{"id": "t1", "key": "CAL", "name": "A"}, {"id": "t2", "key": "ERP", "name": "B"}]
    issues = [_issue(1, team="CAL"), _issue(7, team="ERP")]
    config = CONFIG + "tracker_address:\n  team: ERP\n"
    code, out, err, _ = _read(tmp_path, {"issues": issues, "teams": teams}, config=config)
    assert code == 0, err
    assert out["complete"] is True
    assert sorted(_rows(out)) == [7]
    assert _rows(out)[7]["identifier"] == "ERP-7"


def _claim_body(branch: str) -> str:
    return f"**Claim.** run: r1\ntaken: x\nbranch: {branch}\nhost: elsewhere 1234\n\nnotes"


def test_an_in_flight_claim_is_read_from_the_issue_comments(tmp_path: Path) -> None:
    issues = [_issue(70, "In Progress"), _issue(71, "In Review", labels=("parked",))]
    comments = {
        "CAL-70": [{"body": _claim_body("70-b"), "createdAt": "2026-12-09T14:00:00Z"}],
        "CAL-71": [
            {"body": _claim_body("71-b"), "createdAt": "2026-12-09T13:00:00Z"},
            {"body": "**Parked.** branch: 71-b\ncommit: abc", "createdAt": "2026-12-09T13:30:00Z"},
        ],
    }
    code, out, err, _ = _read(tmp_path, {"issues": issues, "comments": comments})
    assert code == 0, err
    flight = {r["number"]: r for r in out["in_flight"]}
    assert flight[70]["claim"]["status"] == "live"
    assert flight[70]["claim"]["branch"] == "70-b"
    assert flight[71]["parked"] is True
    assert flight[71]["claim"]["status"] == "released"

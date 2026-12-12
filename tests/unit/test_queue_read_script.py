"""``scripts/queue-read.js``: the snapshot ``work-discovery`` ranks.

The read joins the open issues to the board's Status and Priority, finds the
cord, and names what it could not read. It runs against a fake ``gh`` placed
first on ``PATH``, which answers from a fixture the way GitHub's REST endpoints
and ``gh project`` do, and logs every call it receives.

Measured here:

* **Completeness.** A read standing at its limit is re-read once at twice the
  limit; still at the limit, the snapshot says ``complete: false`` and the cord
  is ``incomplete``, never ``clear``. The board read is sized from the
  ``totalCount`` it reports, so a board long in Done history reads whole, and
  only a board that returns fewer items than it counts reads incomplete.
* **Unpriced.** The open bugs with no priority are the issue read's ids less
  the priced board rows' ids, so a closed issue left on the board does not hide
  an open bug that has no row.
* **A refused board** leaves the snapshot readable and says what it could not
  read; a board with no ``Priority`` field is the same.
* **Claims** carry the answer ``scripts/claim.js status`` gives for the same
  facts, compared against a direct call to it. A claim is released by a later
  comment opening ``**Parked.**`` (``tracker`` -> ``park``), never by the
  ``parked`` label's event, which a re-park with the label still on never emits.
* **Configuration.** The tracker and its address come from
  ``harness-config.js``'s ``declaredTracker``; a tracker with no queue read
  (neither GitHub nor Linear, which ``test_queue_read_linear.py`` measures) is
  refused with no snapshot.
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
CLAIM = REPO_ROOT / "scripts" / "claim.js"
READER = REPO_ROOT / "scripts" / "harness-config.js"

OWNER_REPO = "acme/app"
NOW = "2026-12-09T14:30:00Z"

CONFIG = (
    "tracker: github   # the backend\n"
    "github:\n"
    "  repo: acme/app\n"
    "  project: acme/7\n"
    "loop:\n"
    "  cord_claim_minutes: 120\n"
)

FAKE_GH = """\
import json, os, sys
from urllib.parse import urlsplit, parse_qs

fixture = json.load(open(os.environ["FAKE_GH_FIXTURE"]))
with open(os.environ["FAKE_GH_LOG"], "a") as log:
    log.write(json.dumps(sys.argv[1:]) + "\\n")
args = sys.argv[1:]


def fail(message):
    sys.stderr.write(message + "\\n")
    sys.exit(1)


def lines(items):
    for item in items:
        print(json.dumps(item))


if args[0] == "project":
    if "board_error" in fixture:
        fail(fixture["board_error"])
    board = fixture["board"]
    if args[1] == "item-list":
        limit = int(args[args.index("--limit") + 1])
        total = board.get("total", len(board["items"]))
        print(json.dumps({"items": board["items"][:limit], "totalCount": total}))
    elif args[1] == "field-list":
        print(json.dumps({"fields": board["fields"], "totalCount": len(board["fields"])}))
    else:
        fail("unexpected project call")
    sys.exit(0)

endpoint = [
    a for i, a in enumerate(args[1:], 1) if not a.startswith("-") and args[i - 1] != "--jq"
][0]
parts = urlsplit(endpoint)
path = parts.path.split("/")
query = parse_qs(parts.query)
if path[:3] != ["repos", "acme", "app"] or path[3] != "issues":
    fail("HTTP 404: " + endpoint)
if len(path) == 4:
    issues = [i for i in fixture["issues"] if i["state"] == "open"]
    size = int(query["per_page"][0])
    page = int(query["page"][0])
    print(json.dumps(issues[(page - 1) * size : page * size]))
    sys.exit(0)
number = path[4]
tail = "/".join(path[5:])
if tail in ("dependencies/blocked_by", "dependencies/blocking"):
    lines(fixture.get("deps", {}).get(number, {}).get(tail.split("/")[1], []))
elif tail == "sub_issues":
    lines(fixture.get("sub_issues", {}).get(number, []))
elif tail == "comments":
    lines(fixture.get("comments", {}).get(number, []))
elif tail == "events":
    lines(fixture.get("events", {}).get(number, []))
else:
    fail("HTTP 404: " + endpoint)
"""

FIELDS = [
    {
        "name": "Status",
        "options": [{"name": s} for s in ("Backlog", "Todo", "In Progress", "In Review", "Done")],
    },
    {"name": "Priority", "options": [{"name": p} for p in ("P0", "P1", "P2", "P3")]},
    {"name": "Title"},
]


def _node() -> str:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node not available")
    return node


def _issue(
    number: int,
    *,
    bug: bool = False,
    assignees: tuple[str, ...] = (),
    labels: tuple[str, ...] = (),
    blocked_by: int = 0,
    blocking: int = 0,
    parent: int | None = None,
    state: str = "open",
    pull: bool = False,
    issue_type: str | None = None,
) -> dict[str, Any]:
    names = list(labels) + (["bug"] if bug else [])
    issue: dict[str, Any] = {
        "number": number,
        "title": f"ticket {number}",
        "state": state,
        "labels": [{"name": n} for n in names],
        "assignees": [{"login": a} for a in assignees],
        "type": None if issue_type is None else {"name": issue_type},
        "parent_issue_url": None
        if parent is None
        else f"https://api.github.com/repos/{OWNER_REPO}/issues/{parent}",
        "issue_dependencies_summary": {
            "blocked_by": blocked_by,
            "blocking": blocking,
            "total_blocked_by": blocked_by,
            "total_blocking": blocking,
        },
    }
    if pull:
        issue["pull_request"] = {"url": "x"}
    return issue


def _item(
    number: int, status: str | None, priority: str | None, repo: str = OWNER_REPO
) -> dict[str, Any]:
    item: dict[str, Any] = {
        "id": f"PVTI_{number}",
        "content": {"type": "Issue", "number": number, "repository": repo},
    }
    if status is not None:
        item["status"] = status
    if priority is not None:
        item["priority"] = priority
    return item


def _repo(tmp_path: Path, config: str = CONFIG) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir(exist_ok=True)
    (repo / "harness.yaml").write_text(config)
    return repo


def _read(
    tmp_path: Path,
    fixture: dict[str, Any],
    *args: str,
    config: str = CONFIG,
) -> tuple[int, dict[str, Any], str, list[list[str]]]:
    repo = _repo(tmp_path, config)
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    gh = bin_dir / "gh"
    gh.write_text("#!" + sys.executable + "\n" + FAKE_GH)
    gh.chmod(0o755)
    (tmp_path / "fixture.json").write_text(json.dumps(fixture))
    log = tmp_path / "gh.log"
    log.write_text("")
    env = {
        **os.environ,
        "PATH": f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}",
        "FAKE_GH_FIXTURE": str(tmp_path / "fixture.json"),
        "FAKE_GH_LOG": str(log),
    }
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


def _board(items: list[dict[str, Any]]) -> dict[str, Any]:
    return {"items": items, "fields": FIELDS}


def _rows(out: dict[str, Any]) -> dict[int, dict[str, Any]]:
    return {r["number"]: r for r in out["rows"]}


def _issue_limits(calls: list[list[str]]) -> list[int]:
    limits = []
    for call in calls:
        if call[0] == "api" and "issues?" in call[-1]:
            query = call[-1].split("?", 1)[1]
            params = dict(p.split("=") for p in query.split("&"))
            if params["page"] == "1":
                limits.append(int(params["per_page"]))
    return limits


def test_a_read_still_at_its_limit_after_the_retry_is_incomplete(tmp_path: Path) -> None:
    issues = [_issue(n) for n in range(1, 6)]
    board = _board([_item(n, "Todo", "P2") for n in range(1, 6)])
    code, out, err, calls = _read(tmp_path, {"issues": issues, "board": board}, "--limit", "2")
    assert code == 0, err
    assert out["complete"] is False
    assert out["cord"]["status"] == "incomplete"
    assert out["reads"]["issues"] == {"limit": 4, "rows": 4}
    assert _issue_limits(calls) == [2, 4]


def test_the_retry_at_twice_the_limit_can_complete_the_read(tmp_path: Path) -> None:
    issues = [_issue(n) for n in range(1, 4)]
    board = _board([_item(n, "Todo", "P2") for n in range(1, 4)])
    code, out, err, calls = _read(tmp_path, {"issues": issues, "board": board}, "--limit", "2")
    assert code == 0, err
    assert out["complete"] is True
    assert out["cord"] == {"status": "clear", "tickets": []}
    assert out["reads"]["issues"] == {"limit": 4, "rows": 3}
    assert out["reads"]["board"] == {"limit": 4, "rows": 3}
    assert sorted(_rows(out)) == [1, 2, 3]


def test_a_board_long_in_history_reads_whole_at_the_default_limit(tmp_path: Path) -> None:
    issues = [_issue(n) for n in range(1000, 1020)]
    history = [_item(n, "Done", "P3") for n in range(1, 240)]
    board = _board(history + [_item(n, "Todo", "P2") for n in range(1000, 1020)])
    code, out, err, _ = _read(tmp_path, {"issues": issues, "board": board})
    assert code == 0, err
    assert out["complete"] is True
    assert out["reads"]["board"]["rows"] == 259
    assert out["cord"] == {"status": "clear", "tickets": []}
    assert {r["state"] for r in out["rows"]} == {"Todo"}


def test_a_board_returning_fewer_items_than_it_counts_is_incomplete(tmp_path: Path) -> None:
    issues = [_issue(1)]
    board = _board([_item(n, "Done", "P3") for n in range(100, 110)] + [_item(1, "Todo", "P2")])
    board["total"] = 400
    code, out, err, _ = _read(tmp_path, {"issues": issues, "board": board}, "--limit", "3")
    assert code == 0, err
    assert out["complete"] is False
    assert out["reads"]["board"]["rows"] == 11
    assert out["cord"]["status"] == "incomplete"


def test_open_bugs_with_no_board_row_are_unpriced_and_not_the_cord(tmp_path: Path) -> None:
    issues = [_issue(n) for n in range(50, 62)] + [_issue(61, bug=True), _issue(62, bug=True)]
    issues = [i for i in issues if not (i["number"] == 61 and not i["labels"])]
    items = [_item(n, "Todo" if n in (57, 58) else "In Progress", "P2") for n in range(50, 61)]
    items.append(_item(50, "Todo", "P1", repo="acme/other"))
    code, out, err, _ = _read(tmp_path, {"issues": issues, "board": _board(items)})
    assert code == 0, err
    assert out["complete"] is True
    assert out["cord"] == {"status": "clear", "tickets": []}
    assert out["unpriced"] == [61, 62]
    rows = _rows(out)
    assert rows[61]["kind"] == "bug"
    assert rows[61]["priority"] is None
    assert rows[61]["state"] is None
    assert rows[50]["priority"] == "P2"
    assert [s["number"] for s in out["stateless"]] == [61, 62]
    assert out["priorities"] == ["P0", "P1", "P2", "P3"]


def test_unpriced_is_a_set_difference_not_a_count(tmp_path: Path) -> None:
    issues = [_issue(n) for n in range(40, 51)] + [_issue(51, bug=True)]
    issues.append(_issue(52, bug=True, state="closed"))
    items = [_item(n, "Todo", "P3") for n in range(40, 51)] + [_item(52, "Todo", "P1")]
    code, out, err, _ = _read(tmp_path, {"issues": issues, "board": _board(items)})
    assert code == 0, err
    assert out["unpriced"] == [51]
    assert out["cord"] == {"status": "clear", "tickets": []}
    assert 52 not in _rows(out)


def test_a_bug_priced_p1_is_the_cord(tmp_path: Path) -> None:
    issues = [_issue(88, issue_type="Bug"), _issue(92), _issue(93, bug=True)]
    items = [_item(88, "Todo", "P1"), _item(92, "Todo", "P2"), _item(93, "Todo", "P3")]
    code, out, err, _ = _read(tmp_path, {"issues": issues, "board": _board(items)})
    assert code == 0, err
    assert out["cord"]["status"] == "pulled"
    assert [t["number"] for t in out["cord"]["tickets"]] == [88]
    assert out["cord"]["tickets"][0]["claim"]["status"] == "none"


def test_a_refused_board_is_named_and_the_issue_half_still_reads(tmp_path: Path) -> None:
    issues = [_issue(1), _issue(2, bug=True)]
    refusal = "HTTP 403: GraphQL is not available"
    code, out, err, _ = _read(tmp_path, {"issues": issues, "board_error": refusal})
    assert code == 0, err
    assert out["cord"]["status"] == "unreadable"
    assert out["unreadable"][0]["read"] == "board"
    assert refusal in out["unreadable"][0]["error"]
    assert out["stateless"] is None
    assert out["unpriced"] is None
    rows = _rows(out)
    assert rows[2]["kind"] == "bug"
    assert rows[1]["priority"] is None
    assert rows[1]["state"] is None


def test_a_board_with_no_priority_field_is_unreadable(tmp_path: Path) -> None:
    board = {"items": [_item(1, "Todo", None)], "fields": [FIELDS[0]]}
    code, out, err, _ = _read(tmp_path, {"issues": [_issue(1)], "board": board})
    assert code == 0, err
    assert out["cord"]["status"] == "unreadable"
    assert [u["read"] for u in out["unreadable"]] == ["priority-field"]


def test_relations_are_open_ids_read_only_where_the_summary_counts_them(
    tmp_path: Path,
) -> None:
    issues = [
        _issue(10, blocking=2, parent=5),
        _issue(11, blocked_by=1, parent=5),
        _issue(12, parent=6),
        _issue(13, pull=True),
    ]
    fixture = {
        "issues": issues,
        "board": _board([_item(n, "Todo", "P2") for n in (10, 11, 12)]),
        "deps": {
            "10": {
                "blocking": [
                    {"number": 11, "state": "open"},
                    {"number": 20, "state": "open"},
                    {"number": 21, "state": "closed"},
                ]
            },
            "11": {"blocked_by": [{"number": 10, "state": "open"}]},
        },
        "sub_issues": {
            "5": [
                {"number": 10, "state": "open"},
                {"number": 11, "state": "open"},
                {"number": 9, "state": "closed"},
            ],
            "6": [{"number": 12, "state": "open"}],
        },
    }
    code, out, err, calls = _read(tmp_path, fixture)
    assert code == 0, err
    rows = _rows(out)
    assert sorted(rows) == [10, 11, 12]
    assert rows[10]["blocking"] == [11, 20]
    assert rows[11]["blocked_by"] == [10]
    assert rows[12]["blocked_by"] == [] and rows[12]["blocking"] == []
    assert rows[10]["parent"] == {"number": 5, "open_children": 2}
    assert rows[12]["parent"] == {"number": 6, "open_children": 1}
    dependency_calls = [c for c in calls if any("dependencies" in a for a in c)]
    assert len(dependency_calls) == 2
    assert not any("issues/12/" in a for c in calls for a in c)


def _claim_body(branch: str) -> str:
    return f"**Claim.** run: r1\ntaken: x\nbranch: {branch}\nhost: elsewhere 1234\n\nnotes"


def _park_body(branch: str) -> str:
    return f"**Parked.** branch: {branch}\ncommit: abc123\n\nwaits for the train"


def _claim_js(repo: Path, claimed_at: str, state: str, parked: bool) -> dict[str, Any]:
    proc = subprocess.run(
        [
            _node(),
            str(CLAIM),
            "status",
            "--claimed-at",
            claimed_at,
            "--state",
            state,
            "--held",
            "false",
            "--parked",
            "true" if parked else "false",
            "--host-line",
            "host: elsewhere 1234",
            "--now",
            NOW,
            "--repo",
            str(repo),
        ],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    result: dict[str, Any] = json.loads(proc.stdout)
    return result


def test_in_flight_tickets_carry_the_status_claim_js_gives(tmp_path: Path) -> None:
    issues = [_issue(70), _issue(71, labels=("parked",)), _issue(72), _issue(73), _issue(74)]
    items = [
        _item(70, "In Progress", "P2"),
        _item(71, "In Review", "P2"),
        _item(72, "In Review", "P2"),
        _item(73, "In Progress", "P2"),
        _item(74, "Todo", "P2"),
    ]
    comments = {
        "70": [
            {"body": _claim_body("old"), "created_at": "2026-12-09T08:00:00Z"},
            {"body": "a note", "created_at": "2026-12-09T13:00:00Z"},
            {"body": _claim_body("70-live"), "created_at": "2026-12-09T13:10:00Z"},
        ],
        "71": [
            {"body": _claim_body("71-park"), "created_at": "2026-12-09T12:00:00Z"},
            {"body": _park_body("71-park"), "created_at": "2026-12-09T12:05:00Z"},
        ],
        "72": [{"body": _claim_body("72-stale"), "created_at": "2026-12-09T09:00:00Z"}],
        "73": [{"body": "no claim here", "created_at": "2026-12-09T09:00:00Z"}],
    }
    events = {
        "71": [
            {"event": "labeled", "label": {"name": "parked"}, "created_at": "2026-12-09T12:05:00Z"},
            {"event": "labeled", "label": {"name": "other"}, "created_at": "2026-12-09T12:06:00Z"},
        ]
    }
    fixture = {"issues": issues, "board": _board(items), "comments": comments, "events": events}
    code, out, err, calls = _read(tmp_path, fixture)
    assert code == 0, err
    flight = {f["number"]: f for f in out["in_flight"]}
    assert sorted(flight) == [70, 71, 72, 73]
    repo = tmp_path / "repo"
    expected = {
        70: _claim_js(repo, "2026-12-09T13:10:00Z", "In Progress", False),
        71: _claim_js(repo, "2026-12-09T12:00:00Z", "In Review", True),
        72: _claim_js(repo, "2026-12-09T09:00:00Z", "In Review", False),
    }
    for number, answer in expected.items():
        claim = flight[number]["claim"]
        assert claim["status"] == answer["status"]
        assert claim["fresh"] == answer["fresh"]
        assert claim["age_minutes"] == answer["age_minutes"]
    assert [expected[n]["status"] for n in (70, 71, 72)] == ["live", "released", "stale"]
    assert flight[70]["claim"]["branch"] == "70-live"
    assert flight[70]["claim"]["claimed_at"] == "2026-12-09T13:10:00Z"
    assert flight[71]["parked"] is True
    assert flight[73]["claim"]["status"] == "none"
    assert not any("issues/74/comments" in a for c in calls for a in c)


def test_an_undeclared_claim_bound_reads_no_claims(tmp_path: Path) -> None:
    config = CONFIG.replace("loop:\n  cord_claim_minutes: 120\n", "")
    fixture = {
        "issues": [_issue(70)],
        "board": _board([_item(70, "In Progress", "P2")]),
        "comments": {"70": [{"body": _claim_body("b"), "created_at": "2026-12-09T13:10:00Z"}]},
    }
    code, out, err, calls = _read(tmp_path, fixture, config=config)
    assert code == 0, err
    assert out["claims"] == "undeclared"
    assert out["in_flight"][0]["claim"] is None
    assert not any("comments" in a for c in calls for a in c)


def test_a_tracker_with_no_queue_read_is_refused(tmp_path: Path) -> None:
    code, out, _, calls = _read(tmp_path, {}, config="tracker: jira\nrepo:\n  project: X\n")
    assert code == 2
    assert out["status"] == "unsupported"
    assert "jira" in out["reason"]
    assert "rows" not in out
    assert calls == []


def test_an_undeclared_github_address_is_refused(tmp_path: Path) -> None:
    code, out, _, calls = _read(tmp_path, {}, config="tracker: github\n")
    assert code == 2
    assert out["status"] == "invalid"
    assert calls == []


@pytest.mark.parametrize(
    "args", [("--limit", "0"), ("--limit", "x"), ("--bogus", "1"), ("--now", "yesterday")]
)
def test_a_bad_argument_is_a_usage_error(tmp_path: Path, args: tuple[str, ...]) -> None:
    code, out, err, calls = _read(tmp_path, {}, *args)
    assert code == 64
    assert out == {}
    assert "queue-read:" in err
    assert calls == []


def _declared(tmp_path: Path, config: str) -> tuple[dict[str, Any], list[str]]:
    repo = _repo(tmp_path, config)
    proc = subprocess.run(
        [
            _node(),
            "-e",
            "const c = require(process.argv[1]); const bad = [];"
            "const t = c.declaredTracker(process.argv[2], (s) => bad.push(s));"
            "process.stdout.write(JSON.stringify({t, bad}));",
            str(READER),
            str(repo),
        ],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    return payload["t"], payload["bad"]


def test_declared_tracker_reads_the_scalar_and_the_github_map(tmp_path: Path) -> None:
    tracker, bad = _declared(tmp_path, CONFIG)
    assert tracker == {
        "tracker": "github",
        "github": {"repo": "acme/app", "project": "acme/7"},
        "tracker_address": {},
        "env": {},
    }
    assert bad == []


def test_declared_tracker_reports_a_spelling_it_cannot_read(tmp_path: Path) -> None:
    tracker, bad = _declared(tmp_path, "tracker:\n  name: github\n")
    assert tracker == {"tracker": None, "github": {}, "tracker_address": {}, "env": {}}
    assert len(bad) == 1 and bad[0].endswith("harness.yaml")


def test_declared_tracker_is_empty_where_nothing_is_declared(tmp_path: Path) -> None:
    tracker, bad = _declared(tmp_path, "repo:\n  name: x\n")
    assert tracker == {"tracker": None, "github": {}, "tracker_address": {}, "env": {}}
    assert bad == []


def _one_claim(tmp_path: Path, comments: list[dict[str, str]], events: list[dict[str, Any]]) -> Any:
    fixture = {
        "issues": [_issue(80, labels=("parked",))],
        "board": _board([_item(80, "In Review", "P2")]),
        "comments": {"80": comments},
        "events": {"80": events},
    }
    code, out, err, _ = _read(tmp_path, fixture)
    assert code == 0, err
    return out["in_flight"][0]["claim"]


def test_a_park_comment_after_the_claim_releases_it_with_no_new_label_event(
    tmp_path: Path,
) -> None:
    """A re-park with the label still on emits no ``labeled`` event; the comment releases."""
    claim = _one_claim(
        tmp_path,
        [
            {"body": _claim_body("80-b"), "created_at": "2026-12-09T13:00:00Z"},
            {"body": _park_body("80-b"), "created_at": "2026-12-09T13:30:00Z"},
        ],
        [{"event": "labeled", "label": {"name": "parked"}, "created_at": "2026-12-09T11:00:00Z"}],
    )
    assert claim["status"] == "released"


def test_a_label_event_after_the_claim_without_a_park_comment_releases_nothing(
    tmp_path: Path,
) -> None:
    claim = _one_claim(
        tmp_path,
        [
            {"body": _claim_body("80-b"), "created_at": "2026-12-09T13:00:00Z"},
            {"body": "parked for now", "created_at": "2026-12-09T13:30:00Z"},
        ],
        [{"event": "labeled", "label": {"name": "parked"}, "created_at": "2026-12-09T13:30:00Z"}],
    )
    assert claim["status"] == "live"


def test_a_park_comment_before_the_claim_releases_nothing(tmp_path: Path) -> None:
    claim = _one_claim(
        tmp_path,
        [
            {"body": _park_body("80-a"), "created_at": "2026-12-09T12:30:00Z"},
            {"body": _claim_body("80-b"), "created_at": "2026-12-09T13:00:00Z"},
        ],
        [],
    )
    assert claim["status"] == "live"

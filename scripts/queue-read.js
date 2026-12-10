#!/usr/bin/env node
/**
 * The queue snapshot `work-discovery` reads before it ranks anything: the open
 * queue with each ticket's state, kind and priority, the andon cord, and what
 * the read could not see.
 *
 * Usage:
 *
 *     queue-read.js [--repo <dir>] [--limit <n>] [--now <instant>]
 *
 * Reads the backend `tracker:` names in `harness.yaml`, through
 * `harness-config.js`. Only `github` is read: issue fields come from the REST
 * API through `gh api`, Status and Priority from the Projects board through
 * `gh project`, which is GraphQL. Any other tracker is refused, so no partial
 * snapshot stands in for one.
 *
 * The issue read is given `--limit` (default 100). A read whose rows reach the
 * limit stopped rather than finished, so it is read once more at twice the
 * limit, and one still at the limit leaves `complete` false.
 *
 * The board holds every item ever added, Done history included, so its size
 * says nothing about the queue's. Its read starts at `--limit` and, where the
 * `totalCount` it reports is more than it returned, is read once more at that
 * count or twice the limit, whichever is larger; it is complete when it holds
 * as many items as it counts. A board that reports no count falls back to the
 * issue read's rule.
 *
 * Prints one JSON object:
 *
 * - `complete`, and `reads` with each read's final limit and row count;
 * - `unreadable`: `{read, error}` for each read that failed, with what it
 *   returned, and for a board that declares no Status or Priority field;
 * - `priorities`: the board's Priority options, highest first;
 * - `rows`: every open issue, pull requests dropped, with `number`, `title`,
 *   `state` and `priority` (null where the board has none), `kind` (`bug` or
 *   `other`), `held` (any assignee), `labels`, `blocked_by` and `blocking`
 *   (open ids), and `parent` (`{number, open_children}` or null);
 * - `cord`: `{status, tickets}`, where `status` is `pulled` (a bug whose
 *   priority reads back as `P1`), `unreadable`, `incomplete` or `clear`;
 * - `unpriced`: the open bugs with no priority, as the issue read's ids less
 *   the priced rows' ids, or null where the board is unreadable;
 * - `stateless`: unheld open issues with no board Status, or null likewise;
 * - `in_flight`: each In Progress or In Review row;
 * - `claims`: `declared`, or the answer `claim.js` gave where the repo writes
 *   no claims.
 *
 * A cord, in-flight or stateless entry carries `claim`: the latest comment
 * opening `**Claim.**`, its timestamp, its `branch:` and `host:` lines, and the
 * status `claim.js status` prints for it. Its `--parked` is whether the
 * `parked` label was last applied after the claim. A stateless ticket has no
 * state to judge a claim by, so its claim carries no status.
 *
 * Exit codes:
 *
 *   0  a snapshot, whatever it says
 *   2  refusal             `unsupported` tracker, or `invalid` configuration,
 *                          as JSON
 *   3  could not run       stderr only
 *   64 usage               stderr only
 *
 * It writes nothing to the tracker. Node standard library only, CommonJS, run
 * from the plugin root and never materialized into a consumer
 * (`.claude/rules/scripts.md`).
 */
"use strict";

const path = require("path");
const { spawnSync } = require("child_process");

const INSTANT = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:\d{2})$/;
const ACTIVE = ["In Progress", "In Review"];
const CLAIM = path.join(__dirname, "claim.js");

class Usage extends Error {}

class Refusal extends Error {
  constructor(status, reason) {
    super(reason);
    this.status = status;
  }
}

function parse(argv) {
  const options = {};
  for (let i = 0; i < argv.length; i += 2) {
    const name = /^--(repo|limit|now)$/.exec(argv[i])?.[1];
    if (name === undefined) throw new Usage(`unknown argument ${JSON.stringify(argv[i])}`);
    if (argv[i + 1] === undefined) throw new Usage(`${argv[i]} needs a value`);
    if (Object.hasOwn(options, name)) throw new Usage(`${argv[i]} given twice`);
    options[name] = argv[i + 1];
  }
  const limit = options.limit ?? "100";
  if (!/^\d+$/.test(limit) || Number(limit) === 0) {
    throw new Usage(`--limit must be a positive whole number, got ${JSON.stringify(limit)}`);
  }
  if (options.now !== undefined && (!INSTANT.test(options.now) || Number.isNaN(Date.parse(options.now)))) {
    throw new Usage(`--now must be an RFC 3339 instant with Z or an offset, got ${JSON.stringify(options.now)}`);
  }
  return {
    repo: path.resolve(options.repo ?? process.cwd()),
    limit: Number(limit),
    now: options.now ?? new Date().toISOString(),
  };
}

/** The checkout root, or the directory itself outside a checkout. */
function topLevel(dir) {
  const result = spawnSync("git", ["rev-parse", "--show-toplevel"], { cwd: dir, encoding: "utf8" });
  return result.status === 0 ? result.stdout.trim() : dir;
}

/** The GitHub address the repo declares, or a :class:`Refusal`. */
function address(top) {
  const unreadable = [];
  const declared = require("./harness-config.js").declaredTracker(top, (source) => unreadable.push(source));
  if (unreadable.length) {
    throw new Refusal("invalid", `the configuration cannot be read: ${unreadable.join(", ")}`);
  }
  if (declared.tracker === null) throw new Refusal("invalid", "harness.yaml declares no tracker");
  if (declared.tracker !== "github") {
    throw new Refusal("unsupported", `tracker ${declared.tracker} has no queue read; only github is read`);
  }
  const repo = /^([^/\s]+)\/([^/\s]+)$/.exec(declared.github.repo ?? "");
  const project = /^([^/\s]+)\/(\d+)$/.exec(declared.github.project ?? "");
  if (!repo || !project) {
    throw new Refusal("invalid", "harness.yaml must declare github.repo as <owner>/<name> and github.project as <owner>/<number>");
  }
  return { owner: repo[1], name: repo[2], slug: repo[0], boardOwner: project[1], board: project[2] };
}

/** One `gh` call: `{ok, stdout, error}`. */
function gh(args) {
  const result = spawnSync("gh", args, { encoding: "utf8", maxBuffer: 256 * 1024 * 1024 });
  if (result.error) return { ok: false, error: result.error.message };
  if (result.status !== 0) return { ok: false, error: (result.stderr || result.stdout || `gh exited ${result.status}`).trim() };
  return { ok: true, stdout: result.stdout };
}

/** A paginated list endpoint, one JSON value per line, or `{error}`. */
function list(endpoint) {
  const result = gh(["api", "--paginate", endpoint, "--jq", ".[]"]);
  if (!result.ok) return { error: result.error };
  return { items: result.stdout.split("\n").filter((line) => line.trim()).map((line) => JSON.parse(line)) };
}

/**
 * A limited read, retried once where it stopped short: at the count it reports,
 * or at twice the limit, whichever is larger. `complete` is whether it holds
 * all it counts, or, with no count, whether it stopped under its limit.
 */
function limited(read, limit) {
  const short = (answer) => (answer.total === null ? answer.rows.length >= answer.limit : answer.rows.length < answer.total);
  let answer = read(limit);
  if (!answer.error && short(answer)) answer = read(Math.max(answer.total ?? 0, limit * 2));
  if (!answer.error) answer.complete = !short(answer);
  return answer;
}

function readIssues(where, limit) {
  const size = Math.min(limit, 100);
  const rows = [];
  for (let page = 1; rows.length < limit; page += 1) {
    const result = gh(["api", `repos/${where.slug}/issues?state=open&per_page=${size}&page=${page}`]);
    if (!result.ok) return { error: result.error, limit };
    const batch = JSON.parse(result.stdout);
    rows.push(...batch);
    if (batch.length < size) break;
  }
  return { rows: rows.slice(0, limit), limit, total: null };
}

function readBoard(where, limit) {
  const result = gh(["project", "item-list", where.board, "--owner", where.boardOwner, "--format", "json", "--limit", String(limit)]);
  if (!result.ok) return { error: result.error, limit };
  const read = JSON.parse(result.stdout);
  return { rows: read.items ?? [], limit, total: Number.isInteger(read.totalCount) ? read.totalCount : null };
}

function issueNumber(url) {
  const match = /\/issues\/(\d+)$/.exec(url ?? "");
  return match ? Number(match[1]) : null;
}

/** `claim.js status` with these arguments, parsed, and its exit code. */
function claimStatus(options, args) {
  const result = spawnSync(process.execPath, [CLAIM, "status", ...args, "--now", options.now, "--repo", options.repo], {
    encoding: "utf8",
  });
  if (result.status !== 0 && result.status !== 2) {
    throw new Error(`claim.js exited ${result.status}: ${result.stderr.trim()}`);
  }
  return { code: result.status, answer: JSON.parse(result.stdout) };
}

function readClaim(where, options, row, unreadable) {
  const comments = list(`repos/${where.slug}/issues/${row.number}/comments`);
  if (comments.error) {
    unreadable.push({ read: `comments #${row.number}`, error: comments.error });
    return null;
  }
  const latest = comments.items.filter((c) => String(c.body ?? "").trimStart().startsWith("**Claim.**")).pop();
  if (!latest) return { claimed_at: null, branch: null, host_line: null, ...claimStatus(options, []).answer };
  const body = String(latest.body);
  const facts = {
    claimed_at: latest.created_at,
    branch: /^branch:\s*(.+?)\s*$/m.exec(body)?.[1] ?? null,
    host_line: /^host:.*$/m.exec(body)?.[0].trim() ?? null,
  };
  if (row.state === null) {
    return { ...facts, status: null, fresh: false, reason: "the ticket has no board state to judge the claim by", age_minutes: null };
  }
  let parked = false;
  if (row.labels.includes("parked")) {
    const events = list(`repos/${where.slug}/issues/${row.number}/events`);
    if (events.error) {
      unreadable.push({ read: `events #${row.number}`, error: events.error });
      return null;
    }
    const applied = events.items.filter((e) => e.event === "labeled" && e.label?.name === "parked").pop();
    parked = applied !== undefined && Date.parse(applied.created_at) > Date.parse(facts.claimed_at);
  }
  const args = ["--claimed-at", facts.claimed_at, "--state", row.state, "--held", String(row.held), "--parked", String(parked)];
  if (facts.host_line !== null) args.push("--host-line", facts.host_line);
  return { ...facts, ...claimStatus(options, args).answer };
}

function snapshot(where, options) {
  const unreadable = [];
  const reads = { issues: null, board: null };
  const completed = [];

  const issues = limited((limit) => readIssues(where, limit), options.limit);
  if (issues.error) unreadable.push({ read: "issues", error: issues.error });
  else {
    reads.issues = { limit: issues.limit, rows: issues.rows.length };
    completed.push(issues.complete);
  }

  let fields = null;
  let board = null;
  const fieldList = gh(["project", "field-list", where.board, "--owner", where.boardOwner, "--format", "json"]);
  if (!fieldList.ok) unreadable.push({ read: "board", error: fieldList.error });
  else {
    fields = JSON.parse(fieldList.stdout).fields ?? [];
    board = limited((limit) => readBoard(where, limit), options.limit);
    if (board.error) {
      unreadable.push({ read: "board", error: board.error });
      board = null;
    } else {
      reads.board = { limit: board.limit, rows: board.rows.length };
      completed.push(board.complete);
    }
  }
  const field = (name) => fields?.find((f) => String(f.name).toLowerCase() === name) ?? null;
  const statusField = field("status");
  const priorityField = field("priority");
  if (board && !statusField) unreadable.push({ read: "status-field", error: "the board declares no Status field" });
  if (board && !priorityField) unreadable.push({ read: "priority-field", error: "the board declares no Priority field" });
  const boardReadable = board !== null && statusField !== null && priorityField !== null;
  const priorities = priorityField ? (priorityField.options ?? []).map((o) => o.name) : [];

  const items = new Map();
  for (const item of board?.rows ?? []) {
    const content = item.content ?? {};
    if (content.type === "Issue" && content.repository === where.slug) items.set(content.number, item);
  }
  const value = (item, f) => (item && f ? item[String(f.name).toLowerCase()] ?? null : null) || null;

  const parents = new Map();
  const rows = (issues.rows ?? []).filter((issue) => !issue.pull_request).map((issue) => {
    const item = items.get(issue.number);
    const labels = (issue.labels ?? []).map((l) => (typeof l === "string" ? l : l.name));
    const summary = issue.issue_dependencies_summary;
    const relation = (kind) => {
      if (summary && !(summary[kind] > 0)) return [];
      const read = list(`repos/${where.slug}/issues/${issue.number}/dependencies/${kind}`);
      if (read.error) {
        unreadable.push({ read: `${kind} #${issue.number}`, error: read.error });
        return [];
      }
      return read.items.filter((i) => i.state === "open").map((i) => i.number);
    };
    const parent = issueNumber(issue.parent_issue_url);
    if (parent !== null && !parents.has(parent)) {
      const children = list(`repos/${where.slug}/issues/${parent}/sub_issues`);
      if (children.error) unreadable.push({ read: `sub_issues #${parent}`, error: children.error });
      parents.set(parent, children.error ? null : children.items.filter((c) => c.state === "open").length);
    }
    const bug = labels.some((l) => String(l).toLowerCase() === "bug") || String(issue.type?.name ?? "").toLowerCase() === "bug";
    return {
      number: issue.number,
      title: issue.title,
      state: boardReadable ? value(item, statusField) : null,
      kind: bug ? "bug" : "other",
      priority: boardReadable ? value(item, priorityField) : null,
      held: (issue.assignees ?? []).length > 0,
      labels,
      blocked_by: relation("blocked_by"),
      blocking: relation("blocking"),
      parent: parent === null ? null : { number: parent, open_children: parents.get(parent) },
    };
  });

  const complete = completed.every(Boolean);
  const claims = claimStatus(options, []);
  const declared = claims.code === 0;
  const withClaim = (row) => ({
    number: row.number,
    state: row.state,
    held: row.held,
    parked: row.labels.includes("parked"),
    claim: declared ? readClaim(where, options, row, unreadable) : null,
  });

  const pulled = rows.filter((row) => row.kind === "bug" && row.priority === "P1");
  let cord;
  if (!boardReadable || reads.issues === null) cord = { status: "unreadable", tickets: [] };
  else if (pulled.length) cord = { status: "pulled", tickets: pulled.map(withClaim) };
  else if (!complete) cord = { status: "incomplete", tickets: [] };
  else cord = { status: "clear", tickets: [] };

  const priced = new Set(rows.filter((row) => row.priority !== null).map((row) => row.number));
  return {
    complete,
    reads,
    unreadable,
    priorities,
    cord,
    unpriced: boardReadable ? rows.filter((row) => row.kind === "bug" && !priced.has(row.number)).map((row) => row.number) : null,
    stateless: boardReadable ? rows.filter((row) => row.state === null && !row.held).map(withClaim) : null,
    in_flight: rows.filter((row) => ACTIVE.includes(row.state)).map(withClaim),
    claims: declared ? "declared" : claims.answer.status,
    rows,
  };
}

function main(argv) {
  try {
    const options = parse(argv);
    let where;
    try {
      where = address(topLevel(options.repo));
    } catch (err) {
      if (!(err instanceof Refusal)) throw err;
      process.stdout.write(`${JSON.stringify({ status: err.status, reason: err.message })}\n`);
      return 2;
    }
    process.stdout.write(`${JSON.stringify(snapshot(where, options))}\n`);
    return 0;
  } catch (err) {
    if (err instanceof Usage) {
      process.stderr.write(`queue-read: ${err.message}\n`);
      return 64;
    }
    process.stderr.write(`queue-read: could not run: ${err && err.stack ? err.stack : err}\n`);
    return 3;
  }
}

if (require.main === module) {
  process.exitCode = main(process.argv.slice(2));
}

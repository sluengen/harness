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
 * `harness-config.js`. Two are read, into one snapshot shape:
 *
 * - `github`: issue fields come from the REST API through `gh api`, Status and
 *   Priority from the Projects board through `gh project`, which is GraphQL.
 * - `linear`: one team's Backlog, Todo, In Progress and In Review issues come
 *   from Linear's GraphQL API through `curl`, the transport
 *   `tracker` -> `references/linear.md` names. Access is probed in that file's
 *   order: a credential the host adds as the request leaves, then
 *   `LINEAR_API_KEY` in the environment, then the env file `env.file` names
 *   (else `.env`, then `.env.local`). A key reaches `curl` through its
 *   environment and `--expand-header`, never its command line. The team is the
 *   workspace's only one, or, among several, the one `tracker_address.team`
 *   names. A row is keyed by Linear's integer issue `number`, unique within the
 *   team, with its `identifier` (`CAL-12`) and `project` beside it; state comes
 *   from the workflow state's `type` (`backlog` is Backlog, `unstarted` Todo, a
 *   `started` state keeps its name); priority `1`..`4` is `P1`..`P4` and `0` is
 *   unpriced; `blocked_by` and `blocking` are the open `blocks` edges in
 *   `inverseRelations` and `relations`. No path reaching Linear is an
 *   `unreadable` cord, never an empty queue.
 *
 * Any other tracker is refused, so no partial snapshot stands in for one.
 *
 * The issue read is given `--limit` (default 100). A read whose rows reach the
 * limit stopped rather than finished, so it is read once more at twice the
 * limit, and one still at the limit leaves `complete` false. On Linear the
 * connection says so itself: `pageInfo.hasNextPage` at the limit is a read that
 * stopped.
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
 * status `claim.js status` prints for it. Its `--parked` is whether a comment
 * opening `**Parked.**` (`tracker` -> `park`) is later than the claim; the
 * `parked` label's event is not read, since a re-park with the label still on
 * emits none. A stateless ticket has no
 * state to judge a claim by, so its claim carries no status.
 *
 * Exit codes:
 *
 *   0  a snapshot, whatever it says
 *   2  refusal             `unsupported` tracker, or `invalid` GitHub address,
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
const LINEAR = "https://api.linear.app/graphql";
const LINEAR_PRIORITY = [null, "P1", "P2", "P3", "P4"];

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

/** The tracker address the repo declares, or a :class:`Refusal`. */
function address(top) {
  const unreadable = [];
  const declared = require("./harness-config.js").declaredTracker(top, (source) => unreadable.push(source));
  if (unreadable.length) {
    throw new Refusal("invalid", `the configuration cannot be read: ${unreadable.join(", ")}`);
  }
  if (declared.tracker === null) throw new Refusal("invalid", "harness.yaml declares no tracker");
  if (declared.tracker === "linear") {
    return {
      tracker: "linear",
      top,
      team: declared.tracker_address.team ?? null,
      envFile: declared.env.file ?? null,
    };
  }
  if (declared.tracker !== "github") {
    throw new Refusal("unsupported", `tracker ${declared.tracker} has no queue read; github and linear are read`);
  }
  const repo = /^([^/\s]+)\/([^/\s]+)$/.exec(declared.github.repo ?? "");
  const project = /^([^/\s]+)\/(\d+)$/.exec(declared.github.project ?? "");
  if (!repo || !project) {
    throw new Refusal("invalid", "harness.yaml must declare github.repo as <owner>/<name> and github.project as <owner>/<number>");
  }
  return { tracker: "github", owner: repo[1], name: repo[2], slug: repo[0], boardOwner: project[1], board: project[2] };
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

/**
 * The row's latest claim and its status. `comments(row)` answers `{items}`,
 * each `{body, created_at}` oldest first, or `{error, read}`.
 */
function readClaim(comments, options, row, unreadable) {
  comments = comments(row);
  if (comments.error) {
    unreadable.push({ read: comments.read, error: comments.error });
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
  const parked = comments.items.some(
    (c) => String(c.body ?? "").trimStart().startsWith("**Parked.**") && Date.parse(c.created_at) > Date.parse(facts.claimed_at),
  );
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

  const comments = (row) => {
    const read = list(`repos/${where.slug}/issues/${row.number}/comments`);
    return read.error ? { error: read.error, read: `comments #${row.number}` } : read;
  };
  return assemble(options, {
    complete: completed.every(Boolean),
    reads,
    unreadable,
    priorities,
    readable: boardReadable && reads.issues !== null,
    rows,
    comments,
  });
}

/**
 * The snapshot from rows either backend read: the cord, the unpriced bugs, the
 * stateless and in-flight tickets with their claims. `readable` is whether the
 * rows carry state and priority at all.
 */
function assemble(options, { complete, reads, unreadable, priorities, readable, rows, comments }) {
  const claims = claimStatus(options, []);
  const declared = claims.code === 0;
  const withClaim = (row) => ({
    number: row.number,
    state: row.state,
    held: row.held,
    parked: row.labels.includes("parked"),
    claim: declared ? readClaim(comments, options, row, unreadable) : null,
  });

  const pulled = rows.filter((row) => row.kind === "bug" && row.priority === "P1");
  let cord;
  if (!readable) cord = { status: "unreadable", tickets: [] };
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
    unpriced: readable ? rows.filter((row) => row.kind === "bug" && !priced.has(row.number)).map((row) => row.number) : null,
    stateless: readable ? rows.filter((row) => row.state === null && !row.held).map(withClaim) : null,
    in_flight: rows.filter((row) => ACTIVE.includes(row.state)).map(withClaim),
    claims: declared ? "declared" : claims.answer.status,
    rows,
  };
}

/**
 * One GraphQL request to Linear through `curl`: `{data}`, or `{error}` carrying
 * curl's error or Linear's `errors[].message`. `access.key`, where set, goes to
 * curl in its environment and is expanded into the header by curl itself.
 */
function linear(access, query, variables = {}) {
  const args = ["-sS", "-X", "POST", LINEAR];
  let env = process.env;
  if (access.key !== undefined) {
    args.push("--variable", "%LINEAR_API_KEY", "--expand-header", "Authorization: {{LINEAR_API_KEY}}");
    env = { ...process.env, LINEAR_API_KEY: access.key };
  }
  args.push("-H", "Content-Type: application/json", "-d", "@-");
  const result = spawnSync("curl", args, {
    input: JSON.stringify({ query, variables }),
    encoding: "utf8",
    env,
    maxBuffer: 256 * 1024 * 1024,
  });
  if (result.error) return { error: result.error.message };
  if (result.status !== 0) return { error: (result.stderr || result.stdout || `curl exited ${result.status}`).trim() };
  let answer;
  try {
    answer = JSON.parse(result.stdout);
  } catch {
    return { error: `not Linear's JSON: ${result.stdout.slice(0, 200).trim()}` };
  }
  if (Array.isArray(answer?.errors) && answer.errors.length) {
    return { error: answer.errors.map((e) => String(e?.message ?? JSON.stringify(e))).join("; ") };
  }
  if (!answer || typeof answer.data !== "object" || answer.data === null) return { error: "Linear answered no data" };
  return { data: answer.data };
}

/** `LINEAR_API_KEY` from an env file, one layer of matching quotes stripped, or null. */
function envFileKey(file) {
  let text;
  try {
    text = require("fs").readFileSync(file, "utf8");
  } catch {
    return null;
  }
  const line = text.split("\n").map((raw) => raw.replace(/\r$/, "")).find((raw) => /^\s*LINEAR_API_KEY=/.test(raw));
  if (line === undefined) return null;
  const value = line.replace(/^\s*LINEAR_API_KEY=/, "").replace(/^"(.*)"$/, "$1").replace(/^'(.*)'$/, "$1");
  return value === "" ? null : value;
}

/**
 * The first access path whose `viewer` probe answers, in the order
 * `references/linear.md` gives, as `{access}`, or `{error}` naming each failure.
 * Access is a non-empty `viewer.id`, never an HTTP status.
 */
function linearAccess(where) {
  const failures = [];
  const answers = (access, label) => {
    const probe = linear(access, "query Viewer { viewer { id } }");
    if (probe.data?.viewer?.id) return true;
    failures.push(`${label}: ${probe.error ?? "no viewer id"}`);
    return false;
  };
  if (answers({}, "host credential")) return { access: {} };
  const fromEnv = process.env.LINEAR_API_KEY;
  if (fromEnv) {
    if (answers({ key: fromEnv }, "LINEAR_API_KEY")) return { access: { key: fromEnv } };
  } else failures.push("LINEAR_API_KEY: unset");
  for (const file of where.envFile ? [where.envFile] : [".env", ".env.local"]) {
    const key = envFileKey(path.resolve(where.top, file));
    if (key === null) failures.push(`${file}: no LINEAR_API_KEY`);
    else if (answers({ key }, file)) return { access: { key } };
  }
  return { error: failures.join("; ") };
}

/** The team key: the workspace's only team, or among several the declared one. */
function linearTeam(access, where) {
  const read = linear(access, "query Teams { teams(first: 250) { nodes { id key name } } }");
  if (read.error) return { error: read.error };
  const keys = (read.data.teams?.nodes ?? []).map((t) => t.key);
  if (keys.length === 1) return { team: keys[0] };
  if (keys.length > 1 && where.team !== null && keys.includes(where.team)) return { team: where.team };
  if (keys.length === 0) return { error: "the workspace has no team" };
  return {
    error: `the workspace has ${keys.length} teams (${keys.join(", ")}); declare tracker_address.team as one of them`,
  };
}

const QUEUE = [
  "query Queue($team: String!, $first: Int!, $after: String) {",
  " issues(first: $first, after: $after, filter: {",
  ' team: { key: { eq: $team } }, state: { type: { in: ["backlog", "unstarted", "started"] } } }) {',
  " nodes { number identifier title priority state { name type } assignee { id }",
  " labels(first: 50) { nodes { name } } project { name } parent { number identifier }",
  " relations(first: 50) { nodes { type relatedIssue { number identifier state { type } } } }",
  " inverseRelations(first: 50) { nodes { type issue { number identifier state { type } } } } }",
  " pageInfo { hasNextPage endCursor } } }",
].join("");

/** Up to `limit` queue issues, and whether the connection had more. */
function readLinearIssues(access, team, limit) {
  const rows = [];
  let after = null;
  let more = false;
  while (rows.length < limit) {
    const read = linear(access, QUEUE, { team, first: Math.min(50, limit - rows.length), after });
    if (read.error) return { error: read.error, limit };
    const page = read.data.issues ?? {};
    rows.push(...(page.nodes ?? []));
    more = page.pageInfo?.hasNextPage === true;
    after = page.pageInfo?.endCursor ?? null;
    if (!more) break;
  }
  return { rows, limit, more };
}

function linearSnapshot(where, options) {
  const unreadable = [];
  const reads = { issues: null };
  const failed = (read, error) => {
    unreadable.push({ read, error });
    return assemble(options, { complete: false, reads, unreadable, priorities: [], readable: false, rows: [], comments: null });
  };

  const reached = linearAccess(where);
  if (reached.error) return failed("linear", reached.error);
  const { access } = reached;
  const found = linearTeam(access, where);
  if (found.error) return failed("team", found.error);

  let issues = readLinearIssues(access, found.team, options.limit);
  if (!issues.error && issues.more) issues = readLinearIssues(access, found.team, options.limit * 2);
  if (issues.error) return failed("issues", issues.error);
  reads.issues = { limit: issues.limit, rows: issues.rows.length };

  const open = (state) => state?.type !== "completed" && state?.type !== "canceled";
  const parents = new Map();
  const openChildren = (parent) => {
    if (!parents.has(parent.identifier)) {
      const read = linear(
        access,
        "query Children($id: String!) { issue(id: $id) { children(first: 250) { nodes { state { type } } } } }",
        { id: parent.identifier },
      );
      if (read.error) unreadable.push({ read: `children ${parent.identifier}`, error: read.error });
      const nodes = read.data?.issue?.children?.nodes;
      parents.set(parent.identifier, read.error || !nodes ? null : nodes.filter((c) => open(c.state)).length);
    }
    return parents.get(parent.identifier);
  };
  const rows = issues.rows.map((issue) => {
    const labels = (issue.labels?.nodes ?? []).map((l) => l.name);
    const state = issue.state ?? {};
    return {
      number: issue.number,
      identifier: issue.identifier,
      title: issue.title,
      state: state.type === "backlog" ? "Backlog" : state.type === "unstarted" ? "Todo" : state.name ?? null,
      kind: labels.some((l) => String(l).toLowerCase() === "bug") ? "bug" : "other",
      priority: LINEAR_PRIORITY[issue.priority] ?? null,
      held: issue.assignee != null,
      labels,
      project: issue.project?.name ?? null,
      blocked_by: (issue.inverseRelations?.nodes ?? [])
        .filter((r) => r.type === "blocks" && open(r.issue?.state))
        .map((r) => r.issue.number),
      blocking: (issue.relations?.nodes ?? [])
        .filter((r) => r.type === "blocks" && open(r.relatedIssue?.state))
        .map((r) => r.relatedIssue.number),
      parent: issue.parent ? { number: issue.parent.number, open_children: openChildren(issue.parent) } : null,
    };
  });

  const comments = (row) => {
    const read = linear(
      access,
      "query Comments($id: String!) { issue(id: $id) { comments(first: 250) { nodes { body createdAt } } } }",
      { id: row.identifier },
    );
    if (read.error) return { error: read.error, read: `comments ${row.identifier}` };
    const nodes = read.data?.issue?.comments?.nodes ?? [];
    const items = nodes.map((c) => ({ body: c.body, created_at: c.createdAt }));
    items.sort((a, b) => Date.parse(a.created_at) - Date.parse(b.created_at));
    return { items };
  };
  return assemble(options, {
    complete: !issues.more,
    reads,
    unreadable,
    priorities: LINEAR_PRIORITY.slice(1),
    readable: true,
    rows,
    comments,
  });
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
    const read = where.tracker === "linear" ? linearSnapshot(where, options) : snapshot(where, options);
    process.stdout.write(`${JSON.stringify(read)}\n`);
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

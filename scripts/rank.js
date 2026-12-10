#!/usr/bin/env node
/**
 * The order `work-discovery` takes its next ticket in, computed from a queue
 * snapshot.
 *
 * Usage:
 *
 *     rank.js [--snapshot <file>] [--state Todo|Backlog]
 *
 * Reads the JSON `queue-read.js` prints, from `--snapshot` or stdin, and ranks
 * the unheld rows in `--state` (default `Todo`). The order is strict, each key
 * breaking only a tie the keys before it left:
 *
 *   1. a row with an open blocker is dropped, never ranked lower;
 *   2. priority, in the board's declared order, every unpriced row after every
 *      priced one (a priority the board does not declare counts as unpriced);
 *   3. the longest `blocking` set;
 *   4. the parent with the fewest open children, only where every row still
 *      tied has a parent, so a row with none takes no part;
 *   5. the lowest id.
 *
 * Prints one JSON object: `status` (`ranked` or `empty`), `state`, `pick`,
 * `decided_by` (the first key on which the pick differs from the runner-up:
 * `only`, `priority`, `blocking`, `close-out` or `id`), `close_out` (the
 * pick's parent and its open children where that key decided, else null),
 * `order`, `blocked` (the ids step 1 dropped) and `unpriced_passed_over`.
 *
 * A snapshot that cannot support a ranking is refused with no order: an
 * incomplete read, a read that failed, or a cord that is not `clear`. The
 * answer is then `{status: "stopped", reason, cord}`, because a ranking made
 * under a stopped line is one nobody may act on.
 *
 * Exit codes:
 *
 *   0  ranked or empty
 *   2  refusal             `stopped`, or `invalid` for a snapshot that is not
 *                          one, as JSON
 *   3  could not run       stderr only
 *   64 usage               stderr only
 *
 * Node standard library only, CommonJS, run from the plugin root and never
 * materialized into a consumer (`.claude/rules/scripts.md`).
 */
"use strict";

const fs = require("fs");

const STATES = ["Todo", "Backlog"];

class Usage extends Error {}

class Refusal extends Error {
  constructor(answer) {
    super(answer.reason);
    this.answer = answer;
  }
}

function parse(argv) {
  const options = { state: "Todo" };
  const seen = new Set();
  for (let i = 0; i < argv.length; i += 2) {
    const name = /^--(snapshot|state)$/.exec(argv[i])?.[1];
    if (name === undefined) throw new Usage(`unknown argument ${JSON.stringify(argv[i])}`);
    if (argv[i + 1] === undefined) throw new Usage(`${argv[i]} needs a value`);
    if (seen.has(name)) throw new Usage(`${argv[i]} given twice`);
    seen.add(name);
    options[name] = argv[i + 1];
  }
  if (!STATES.includes(options.state)) {
    throw new Usage(`--state must be one of ${STATES.join(", ")}, got ${JSON.stringify(options.state)}`);
  }
  return options;
}

function invalid(reason) {
  return new Refusal({ status: "invalid", reason });
}

/** The snapshot, checked for the fields the ranking reads. */
function load(text) {
  let snapshot;
  try {
    snapshot = JSON.parse(text);
  } catch (err) {
    throw invalid(`the snapshot is not JSON: ${err.message}`);
  }
  if (snapshot === null || typeof snapshot !== "object" || Array.isArray(snapshot)) {
    throw invalid("the snapshot is not a JSON object");
  }
  if (typeof snapshot.complete !== "boolean") throw invalid("the snapshot has no boolean complete");
  for (const key of ["unreadable", "priorities", "rows"]) {
    if (!Array.isArray(snapshot[key])) throw invalid(`the snapshot has no ${key} list`);
  }
  if (typeof snapshot.cord?.status !== "string") throw invalid("the snapshot has no cord status");
  for (const row of snapshot.rows) {
    if (!Number.isInteger(row?.number)) throw invalid("a row has no integer number");
  }
  return snapshot;
}

/** Throws the `stopped` answer where the snapshot cannot support a ranking. */
function guard(snapshot) {
  const stopped = (reason) => new Refusal({ status: "stopped", reason, cord: snapshot.cord });
  if (!snapshot.complete) {
    throw stopped("the read is not complete: a read still stood at its limit after the retry");
  }
  if (snapshot.unreadable.length) {
    const names = snapshot.unreadable.map((entry) => entry?.read).join(", ");
    throw stopped(`a read failed, so the cord cannot be seen: ${names}`);
  }
  if (snapshot.cord.status !== "clear") {
    throw stopped(`the cord is ${snapshot.cord.status}, so nothing is ranked`);
  }
}

function rank(snapshot, state) {
  const levels = snapshot.priorities;
  const level = (row) => {
    const index = levels.indexOf(row.priority);
    return index === -1 ? levels.length : index;
  };
  const length = (list) => (Array.isArray(list) ? list.length : 0);
  const inState = snapshot.rows.filter((row) => row.state === state && !row.held);
  const blocked = inState.filter((row) => length(row.blocked_by) > 0).map((row) => row.number);
  const candidates = inState.filter((row) => length(row.blocked_by) === 0);

  const keyed = (a, b) => level(a) - level(b) || length(b.blocking) - length(a.blocking);
  candidates.sort((a, b) => keyed(a, b) || a.number - b.number);

  const groups = [];
  for (const row of candidates) {
    const group = groups[groups.length - 1];
    if (group && keyed(group[0], row) === 0) group.push(row);
    else groups.push([row]);
  }
  const closeOut = (group) => group.length > 1 && group.every((row) => row.parent && Number.isInteger(row.parent.open_children));
  const order = groups.flatMap((group) => {
    if (!closeOut(group)) return group;
    return [...group].sort((a, b) => a.parent.open_children - b.parent.open_children || a.number - b.number);
  });

  const [pick, runnerUp] = order;
  let decided = null;
  let closing = null;
  if (pick && !runnerUp) decided = "only";
  else if (pick) {
    if (level(pick) !== level(runnerUp)) decided = "priority";
    else if (length(pick.blocking) !== length(runnerUp.blocking)) decided = "blocking";
    else if (closeOut(groups[0]) && pick.parent.open_children !== runnerUp.parent.open_children) {
      decided = "close-out";
      closing = { parent: pick.parent.number, open_children: pick.parent.open_children };
    } else decided = "id";
  }
  return {
    status: pick ? "ranked" : "empty",
    state,
    pick: pick ? pick.number : null,
    decided_by: decided,
    close_out: closing,
    order: order.map((row) => ({
      number: row.number,
      priority: row.priority ?? null,
      blocking: length(row.blocking),
      parent: row.parent?.number ?? null,
      open_children: row.parent?.open_children ?? null,
    })),
    blocked,
    unpriced_passed_over: order.slice(1).filter((row) => level(row) === levels.length).map((row) => row.number),
  };
}

function main(argv) {
  try {
    const options = parse(argv);
    const text = fs.readFileSync(options.snapshot ?? 0, "utf8");
    let answer;
    try {
      const snapshot = load(text);
      guard(snapshot);
      answer = rank(snapshot, options.state);
    } catch (err) {
      if (!(err instanceof Refusal)) throw err;
      process.stdout.write(`${JSON.stringify(err.answer)}\n`);
      return 2;
    }
    process.stdout.write(`${JSON.stringify(answer)}\n`);
    return 0;
  } catch (err) {
    if (err instanceof Usage) {
      process.stderr.write(`rank: ${err.message}\n`);
      return 64;
    }
    process.stderr.write(`rank: could not run: ${err && err.stack ? err.stack : err}\n`);
    return 3;
  }
}

if (require.main === module) {
  process.exitCode = main(process.argv.slice(2));
}

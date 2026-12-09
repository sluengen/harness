#!/usr/bin/env node
/**
 * Did a ledger prune remove exactly what it named.
 *
 * `skills/tracker/references/ledger-prune.md` verifies a prune by reading the
 * thread back and comparing that read with the id list the pre-delete read
 * returned. This file is the one place that comparison is made; the rules for
 * what may be pruned stay in that reference.
 *
 * Usage, printing one JSON object on one line:
 *
 *     prune-check.js --before <file> --after <file> --pruned <file>
 *                    --before-complete true|false --after-complete true|false
 *
 * Each file holds one id per line: the pre-delete read, the post-prune read,
 * and the ids the prune removed. Lines are trimmed, blank lines are skipped, a
 * repeated id counts once, and ids are compared as whole strings. Whether each
 * read reached the end of the thread is the caller's answer, taken from the
 * signal the backend's transport reference names, and is required.
 *
 * The object carries `result` (`clean` or `failed`) and four lists, each in
 * the order its ids appear in the input:
 *
 *   missing    pruned ids still present after
 *   extra      ids the before read returned, not pruned, absent after
 *   unknown    pruned ids the before read never returned
 *   truncated  `before` and/or `after`, for each read that did not reach the end
 *
 * Exit codes follow `landing-window.js`'s predicate convention:
 *
 *   0  `clean`: every list is empty
 *   1  `failed`: some list is not
 *   3  could not run       stderr only
 *   64 usage               stderr only
 *
 * Node standard library only, CommonJS, run from the plugin root and never
 * materialized into a consumer (`.claude/rules/scripts.md`). It reads no
 * checkout and no configuration: every operand is on its command line.
 */
"use strict";

const fs = require("fs");

const FLAGS = ["before", "after", "pruned", "before-complete", "after-complete"];
const READS = ["before", "after"];

class Usage extends Error {}

/** The flags as an object, every one present exactly once. */
function parse(argv) {
  const options = {};
  for (let i = 0; i < argv.length; i += 2) {
    const match = /^--(.+)$/.exec(argv[i]);
    if (!match || !FLAGS.includes(match[1])) {
      throw new Usage(`unknown argument ${JSON.stringify(argv[i])}`);
    }
    if (argv[i + 1] === undefined) throw new Usage(`${argv[i]} needs a value`);
    if (Object.hasOwn(options, match[1])) throw new Usage(`${argv[i]} given twice`);
    options[match[1]] = argv[i + 1];
  }
  for (const flag of FLAGS) {
    if (options[flag] === undefined) throw new Usage(`--${flag} is required`);
  }
  for (const read of READS) {
    const value = options[`${read}-complete`];
    if (value !== "true" && value !== "false") {
      throw new Usage(`--${read}-complete must be true or false, got ${JSON.stringify(value)}`);
    }
  }
  return options;
}

/** The distinct ids in a file, in the order they first appear. */
function ids(file) {
  const seen = new Set();
  for (const line of fs.readFileSync(file, "utf8").split("\n")) {
    const id = line.trim();
    if (id !== "") seen.add(id);
  }
  return [...seen];
}

/** The comparison, as the object this script prints. */
function check(options) {
  const before = ids(options.before);
  const after = new Set(ids(options.after));
  const pruned = ids(options.pruned);
  const prunedSet = new Set(pruned);
  const beforeSet = new Set(before);
  const findings = {
    missing: pruned.filter((id) => after.has(id)),
    extra: before.filter((id) => !prunedSet.has(id) && !after.has(id)),
    unknown: pruned.filter((id) => !beforeSet.has(id)),
    truncated: READS.filter((read) => options[`${read}-complete`] === "false"),
  };
  const clean = Object.values(findings).every((list) => list.length === 0);
  return { result: clean ? "clean" : "failed", ...findings };
}

function main(argv) {
  try {
    const payload = check(parse(argv));
    process.stdout.write(`${JSON.stringify(payload)}\n`);
    return payload.result === "clean" ? 0 : 1;
  } catch (err) {
    if (err instanceof Usage) {
      process.stderr.write(`prune-check: ${err.message}\n`);
      return 64;
    }
    process.stderr.write(`prune-check: could not run: ${err && err.message ? err.message : err}\n`);
    return 3;
  }
}

if (require.main === module) {
  process.exitCode = main(process.argv.slice(2));
}

#!/usr/bin/env node
/**
 * What the test lock does not govern, and whether a frozen test changed.
 *
 * Usage, printing one JSON object on one line:
 *
 *     lock-coverage.js --repo <dir>
 *     lock-coverage.js --repo <dir> --changed <a> <b>
 *
 * The first form reports the tracked test-shaped files the declaration leaves
 * ungoverned: `{"declaration": <state>, "ungoverned": [<path>, ...]}`. A file is
 * test-shaped when its basename matches `*.test.*`, `*.spec.*`, `test_*` or
 * `*_test.*`, or a directory above it is named `tests`, `test` or `__tests__`.
 * The state is `ok`, `absent`, `unreadable` or `unusable`; in every state but
 * `ok` nothing is governed, so every test-shaped file is listed. A gap is a
 * report, never a refusal, so this form exits 0 whatever it finds.
 *
 * The second form names every governed path that commit `a` carries and `b`
 * modifies or deletes: `{"declaration": <state>, "changed": [<path>, ...]}`,
 * exiting 1 when the list is non-empty. A test `b` adds was not frozen at `a`,
 * so an addition is never named. Renames are not detected, so a moved test is
 * named by the path it left, inside the governed set or out of it.
 *
 * The governed set is the test-lock hook's own, read from the declaration in
 * `--repo`'s working tree through the hook's `declaration` and `governs`, so the
 * hook and this script cannot disagree about what is governed.
 *
 * Exit codes:
 *
 *   0  reported, or no governed path changed
 *   1  a governed path changed (`--changed` only)
 *   2  refusal, printed as `{"case": ...}`: `not-a-work-tree`, `unresolved-commit`
 *   3  could not run       stderr only
 *   64 usage               stderr only
 *
 * Node standard library only, CommonJS, run from the plugin root and never
 * materialized into a consumer (`.claude/rules/scripts.md`).
 */
"use strict";

const { spawnSync } = require("child_process");

const config = require("./harness-config.js");
const { declaration, governs } = require("../hooks/test-lock-guard.js");

const SHAPED_BASENAME = /^(?:.+\.(?:test|spec)\..+|test_.*|.+_test\..+)$/;
const SHAPED_DIRECTORY = new Set(["tests", "test", "__tests__"]);

class Usage extends Error {}

function testShaped(rel) {
  const parts = rel.split("/");
  const base = parts.pop();
  return SHAPED_BASENAME.test(base) || parts.some((part) => SHAPED_DIRECTORY.has(part));
}

function parseArgs(argv) {
  const args = { repo: null, changed: null };
  for (let i = 0; i < argv.length; i += 1) {
    const flag = argv[i];
    if (flag === "--repo" && i + 1 < argv.length) {
      args.repo = argv[i + 1];
      i += 1;
    } else if (flag === "--changed" && i + 2 < argv.length) {
      args.changed = [argv[i + 1], argv[i + 2]];
      i += 2;
    } else {
      throw new Usage(`unexpected or incomplete argument: ${flag}`);
    }
  }
  if (args.repo === null) throw new Usage("--repo <dir> is required");
  return args;
}

function git(dir, args) {
  const out = spawnSync("git", args, { cwd: dir, encoding: "utf8" });
  if (out.error) throw out.error;
  return out;
}

function nulList(text) {
  return text.split("\0").filter((entry) => entry !== "");
}

function emit(object) {
  process.stdout.write(JSON.stringify(object) + "\n");
}

function run(argv) {
  const args = parseArgs(argv);
  const top = git(args.repo, ["rev-parse", "--show-toplevel"]);
  if (top.status !== 0) {
    emit({ case: "not-a-work-tree", repo: args.repo });
    return 2;
  }
  const root = top.stdout.trim();
  const declared = declaration(config, root);
  const isGoverned = (rel) => governs(rel, declared.roots, declared.globs);

  if (args.changed === null) {
    const listed = git(root, ["ls-files", "-z"]);
    if (listed.status !== 0) throw new Error(`git ls-files failed: ${listed.stderr.trim()}`);
    const ungoverned = nulList(listed.stdout)
      .filter((rel) => testShaped(rel) && !isGoverned(rel))
      .sort();
    emit({ declaration: declared.state, ungoverned });
    return 0;
  }

  for (const commit of args.changed) {
    if (git(root, ["rev-parse", "--verify", "--quiet", `${commit}^{commit}`]).status !== 0) {
      emit({ case: "unresolved-commit", commit });
      return 2;
    }
  }
  const diff = git(root, ["diff", "--name-only", "--no-renames", "--diff-filter=a", "-z", ...args.changed, "--"]);
  if (diff.status !== 0) throw new Error(`git diff failed: ${diff.stderr.trim()}`);
  const changed = nulList(diff.stdout).filter(isGoverned).sort();
  emit({ declaration: declared.state, changed });
  return changed.length ? 1 : 0;
}

function main() {
  try {
    process.exitCode = run(process.argv.slice(2));
  } catch (err) {
    const usage = err instanceof Usage;
    const prefix = usage ? "lock-coverage: usage" : "lock-coverage: could not run";
    process.stderr.write(`${prefix}: ${err.message}\n`);
    if (usage) process.stderr.write("usage: lock-coverage.js --repo <dir> [--changed <a> <b>]\n");
    process.exitCode = usage ? 64 : 3;
  }
}

main();

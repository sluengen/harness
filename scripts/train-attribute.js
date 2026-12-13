#!/usr/bin/env node
/**
 * Which boarded ticket or park branch a red landing train's failure names, if any.
 *
 * When the train's batch gate is red and the integration tip is green, the
 * train asks whether the failure names a ticket. It does where the failing
 * paths fall in exactly one boarded ticket's diff against the base. A boarded
 * park branch is a candidate the same way, so its red is named as its own and
 * never put on a ticket whose diff merely touches a failing path. This file is
 * the one place that comparison is made; the train calls it rather than
 * comparing diffs in prose.
 *
 * Usage, printing one JSON object on one line:
 *
 *     train-attribute.js --base <ref> --branch <ticket>=<ref>... --park park/<name>=<ref>...
 *                        --failing <path>... [--repo <dir>]
 *
 * `--branch`, `--park` and `--failing` repeat. `--failing` is required at least
 * once, and so is one `--branch` or `--park`. A `--park` name starts `park/`,
 * so it never collides with a ticket id.
 * A failing path is repository-relative, as `git diff --name-only` prints it; a
 * leading `./` is dropped. An absolute path inside the checkout is taken as its
 * repository-relative form, with symlinks resolved on both sides, so a gate
 * that prints absolute paths still names a ticket. An absolute path outside the
 * checkout, or a relative one that leaves it, is a usage error, since it could
 * never match and would answer `none` for the wrong reason. Mapping a failing
 * test to its paths is the caller's.
 *
 * A branch's diff is `git diff --name-only --no-renames` from its merge base
 * with the base to its tip, so what the base changed after the branch was cut
 * is not in it, and a rename lists both of its paths. A ticket matches where
 * its diff holds any failing path, and a park branch likewise. The rule counts
 * candidates, never paths:
 *
 *   named  exactly one candidate matches: `branch` is its ref, and either
 *          `ticket` names it with `park` null, or `park` names it with
 *          `ticket` null
 *   none   no candidate matches (`reason: no-match`), or several do
 *          (`reason: several`); `ticket` is null
 *
 * Both answers carry `failing`, the normalised paths, and `matches`, each
 * matching ticket id or park name with the failing paths its diff holds.
 *
 * Exit codes:
 *
 *   0  an answer           `named` or `none`
 *   2  refusal             `not-a-work-tree`, `unresolved` (the base or a
 *                          branch names no commit), `no-merge-base` (a branch
 *                          shares no history with the base), as JSON; a
 *                          branch's refusal carries `ticket` or `park`
 *   3  could not run       stderr only
 *   64 usage               stderr only
 *
 * A refusal is never `none`: `none` lets a red ticket ride the next train, so a
 * malformed input must not read as one.
 *
 * Node standard library only, CommonJS, run from the plugin root and never
 * materialized into a consumer (`.claude/rules/scripts.md`).
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { spawnSync } = require("child_process");

class Usage extends Error {}

class CouldNotRun extends Error {}

function git(cwd, args) {
  const result = spawnSync("git", args, { cwd, encoding: "utf8", maxBuffer: 64 * 1024 * 1024 });
  if (result.error) throw result.error;
  return result;
}

function failingPath(value) {
  if (path.posix.isAbsolute(value) || path.win32.isAbsolute(value)) return { absolute: value };
  return relativePath(value, value);
}

function relativePath(given, value) {
  const normal = path.posix.normalize(value);
  if (normal === "." || normal === ".." || normal.startsWith("../")) {
    throw new Usage(`--failing ${given}: the path must name a file inside the repository`);
  }
  return normal;
}

/** ``target`` with symlinks resolved, through its longest existing ancestor. */
function physical(target) {
  let head = path.resolve(target);
  const tail = [];
  while (!fs.existsSync(head)) {
    const parent = path.dirname(head);
    if (parent === head) break;
    tail.unshift(path.basename(head));
    head = parent;
  }
  return path.join(fs.realpathSync(head), ...tail);
}

/** An absolute failing path as its path inside ``top``; usage where it is outside. */
function insideCheckout(top, absolute) {
  const rel = path.relative(physical(top), physical(absolute));
  if (rel === "" || rel.startsWith("..") || path.isAbsolute(rel)) {
    throw new Usage(`--failing ${absolute}: the path is outside the repository at ${top}`);
  }
  return relativePath(absolute, rel.split(path.sep).join("/"));
}

function ref(flag, value) {
  if (!value || value.startsWith("-")) throw new Usage(`${flag}: a ref is needed, and it may not start with -`);
  return value;
}

function boarded(branches, flag, value) {
  const park = flag === "--park";
  const shape = park ? "park/<name>=<ref>" : "<ticket>=<ref>";
  const at = value.indexOf("=");
  if (at <= 0) throw new Usage(`${flag} ${value}: write it as ${shape}`);
  const name = value.slice(0, at);
  if (park !== name.startsWith("park/") || name === "park/") {
    throw new Usage(`${flag} ${value}: write it as ${shape}`);
  }
  if (branches.has(name)) throw new Usage(`${flag} names ${name} twice`);
  branches.set(name, ref(`${flag} ${value}`, value.slice(at + 1)));
}

/** The keys a candidate's answer carries: a ticket's id or a park branch's name. */
function candidate(name) {
  return name.startsWith("park/") ? { ticket: null, park: name } : { ticket: name, park: null };
}

/** A refusal's key for one candidate, so it never reads a park branch as a ticket. */
function whose(name) {
  return name.startsWith("park/") ? { park: name } : { ticket: name };
}

function parse(argv) {
  const options = { branches: new Map(), failing: [] };
  for (let i = 0; i < argv.length; i += 1) {
    const flag = argv[i];
    if (!["--repo", "--base", "--branch", "--park", "--failing"].includes(flag)) {
      throw new Usage(`unknown argument ${flag}`);
    }
    const value = argv[i + 1];
    if (value === undefined || value.startsWith("--")) throw new Usage(`${flag} needs a value`);
    i += 1;
    if (flag === "--repo") options.repo = value;
    else if (flag === "--base") options.base = ref("--base", value);
    else if (flag === "--branch" || flag === "--park") boarded(options.branches, flag, value);
    else options.failing.push(failingPath(value));
  }
  if (options.base === undefined) throw new Usage("--base is required");
  if (options.branches.size === 0) {
    throw new Usage("at least one --branch <ticket>=<ref> or --park park/<name>=<ref> is required");
  }
  if (options.failing.length === 0) throw new Usage("at least one --failing <path> is required");
  return { ...options, repo: path.resolve(options.repo ?? process.cwd()) };
}

/** The checkout's root, or ``null`` where ``dir`` is in none. */
function topLevel(dir) {
  if (!fs.existsSync(dir)) return null;
  const result = git(dir, ["rev-parse", "--show-toplevel"]);
  return result.status === 0 ? result.stdout.trim() : null;
}

/** The commit ``name`` resolves to, or ``null`` where it names none. */
function commitOf(top, name) {
  const result = git(top, ["rev-parse", "--verify", "--quiet", `${name}^{commit}`]);
  return result.status === 0 ? result.stdout.trim() : null;
}

/** The merge base of two commits, or ``null`` where they share no history. */
function mergeBase(top, a, b) {
  const result = git(top, ["merge-base", a, b]);
  if (result.status === 0) return result.stdout.trim();
  if (result.status === 1) return null;
  throw new CouldNotRun(`git merge-base ${a} ${b}: ${result.stderr.trim() || `exit ${result.status}`}`);
}

function changedPaths(top, from, to) {
  const result = git(top, ["diff", "--name-only", "--no-renames", "-z", from, to]);
  if (result.status !== 0) {
    throw new CouldNotRun(`git diff ${from} ${to}: ${result.stderr.trim() || `exit ${result.status}`}`);
  }
  return new Set(result.stdout.split("\0").filter(Boolean));
}

function refusal(payload) {
  return { code: 2, payload };
}

function run(options) {
  const top = topLevel(options.repo);
  if (top === null) {
    return refusal({
      case: "not-a-work-tree",
      repo: options.repo,
      reason: "the directory is not inside a git checkout, so there are no diffs to read",
    });
  }
  const failing = [];
  for (const given of options.failing) {
    const normal = typeof given === "string" ? given : insideCheckout(top, given.absolute);
    if (!failing.includes(normal)) failing.push(normal);
  }
  options = { ...options, failing };
  const base = commitOf(top, options.base);
  if (base === null) {
    return refusal({ case: "unresolved", ref: options.base, reason: "the base names no commit" });
  }
  const tips = new Map();
  for (const [ticket, name] of options.branches) {
    const tip = commitOf(top, name);
    if (tip === null) {
      return refusal({ case: "unresolved", ...whose(ticket), ref: name, reason: "the branch names no commit" });
    }
    tips.set(ticket, tip);
  }

  const matches = {};
  for (const [ticket, tip] of tips) {
    const from = mergeBase(top, base, tip);
    if (from === null) {
      return refusal({
        case: "no-merge-base",
        ...whose(ticket),
        branch: options.branches.get(ticket),
        base: options.base,
        reason: "the branch shares no history with the base, so its diff cannot be read",
      });
    }
    const changed = changedPaths(top, from, tip);
    const held = options.failing.filter((failing) => changed.has(failing));
    if (held.length) matches[ticket] = held;
  }

  const named = Object.keys(matches);
  if (named.length === 1) {
    const [ticket] = named;
    return {
      code: 0,
      payload: {
        case: "named",
        ...candidate(ticket),
        branch: options.branches.get(ticket),
        failing: options.failing,
        matches,
      },
    };
  }
  return {
    code: 0,
    payload: {
      case: "none",
      ticket: null,
      reason: named.length === 0 ? "no-match" : "several",
      failing: options.failing,
      matches,
    },
  };
}

function main(argv) {
  try {
    const { code, payload } = run(parse(argv));
    process.stdout.write(`${JSON.stringify(payload)}\n`);
    return code;
  } catch (err) {
    if (err instanceof Usage) {
      process.stderr.write(`train-attribute: ${err.message}\n`);
      return 64;
    }
    const detail = err instanceof CouldNotRun ? err.message : err && err.stack ? err.stack : err;
    process.stderr.write(`train-attribute: could not run: ${detail}\n`);
    return 3;
  }
}

if (require.main === module) {
  process.exitCode = main(process.argv.slice(2));
}

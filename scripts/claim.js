#!/usr/bin/env node
/**
 * The claim a run writes on a ticket, and the status a reader takes from one.
 *
 * Starting or resuming a ticket claims it with a comment, and every run about
 * to claim reads the claims already there. `tracker` → *The andon cord* gives
 * the meaning of each status; this file is the one place the line is written
 * and the status is computed, so no reader works it out by hand.
 *
 * Usage:
 *
 *     claim.js line --run <id> --branch <b> [--now <instant>] [--repo <dir>]
 *     claim.js status [--claimed-at <instant> --state <state> --held true|false
 *                      --parked true|false] [--host-line <line>]
 *                     [--now <instant>] [--repo <dir>]
 *
 * `line` prints the claim comment body, four lines, the last of them
 * `host: <name> <boot id>`; a run may append its own notes below them.
 *
 * `status` prints one JSON object on one line: `status` (`live`, `stale`,
 * `released` or `none`), `fresh`, `reason`, `age_minutes` and
 * `cord_claim_minutes`. Its inputs are passed in, so it makes no tracker call:
 * `--claimed-at` is the claim comment's own timestamp from the tracker, never a
 * time written in its body; `--state` is the ticket's state; `--held` whether
 * it is held; `--parked` whether a `park` comment is later than the claim; and
 * `--host-line` the claim's `host:` line as written. Without `--claimed-at`
 * there is no claim and the answer is `none`; with it, the three facts after it
 * are required, so an omitted fact is a usage error and never a default.
 *
 * Order of the answer: a later `park` releases a claim at any age; a hold, or a
 * state other than In Progress and In Review, has ended the run that wrote it,
 * so it is released too; otherwise the age decides, live below
 * `loop.cord_claim_minutes` and stale at or above it. A timestamp ahead of the
 * clock counts as age 0. `fresh` is true only for a live claim whose `host:`
 * line carries a boot id and equals the line this host writes.
 *
 * Exit codes:
 *
 *   0  an answer           `live`, `stale`, `released`, `none`, or a claim line
 *   2  refusal             `undeclared` (no `loop.cord_claim_minutes`, so this
 *                          repo writes and reads no claims) or `invalid`, as JSON
 *   3  could not run       stderr only
 *   64 usage               stderr only
 *
 * Node standard library only, CommonJS, run from the plugin root and never
 * materialized into a consumer (`.claude/rules/scripts.md`).
 */
"use strict";

const fs = require("fs");
const os = require("os");
const path = require("path");
const { spawnSync } = require("child_process");

const MINUTE = 60 * 1000;
const STATES = ["Todo", "In Progress", "In Review", "Done", "Backlog", "Canceled"];
const ACTIVE = ["In Progress", "In Review"];
const INSTANT = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:\d{2})$/;
const FLAGS = {
  line: ["run", "branch", "now", "repo"],
  status: ["claimed-at", "state", "held", "parked", "host-line", "now", "repo"],
};

class Usage extends Error {}

class Refusal extends Error {
  constructor(status, reason) {
    super(reason);
    this.status = status;
  }
}

/** The text a source returns, trimmed, or `""` where it throws. */
function attempt(source) {
  try {
    return String(source() ?? "").trim();
  } catch (err) {
    void err;
    return "";
  }
}

/**
 * The `host:` line for the host the sources describe.
 *
 * The name is the host name up to its first dot, which is what `hostname -s`
 * prints. The boot id is the first source that reads non-empty; where neither
 * does, the line is the name alone.
 */
function hostLine(sources) {
  const name = attempt(sources.hostname).split(".")[0];
  const boot = attempt(sources.procBootId) || attempt(sources.sysctlBootId);
  return boot ? `host: ${name} ${boot}` : `host: ${name}`;
}

/** The sources of this host: the kernel's boot id on Linux, then on macOS. */
const HOST = {
  hostname: () => os.hostname(),
  procBootId: () => fs.readFileSync("/proc/sys/kernel/random/boot_id", "utf8"),
  sysctlBootId: () => {
    const result = spawnSync("sysctl", ["-n", "kern.bootsessionuuid"], { encoding: "utf8" });
    return result.status === 0 ? result.stdout : "";
  },
};

/** Whether a claim's `host:` line names this boot: equal, and carrying a boot id. */
function sameBoot(claimLine, thisLine) {
  const claim = String(claimLine).trim();
  return claim.split(/\s+/).length >= 3 && claim === String(thisLine).trim();
}

/** The repo's checkout root, or the directory itself outside a checkout. */
function topLevel(dir) {
  const result = spawnSync("git", ["rev-parse", "--show-toplevel"], { cwd: dir, encoding: "utf8" });
  return result.status === 0 ? result.stdout.trim() : dir;
}

/** The declared `loop.cord_claim_minutes`, or a :class:`Refusal`. */
function bound(repo) {
  const top = topLevel(repo);
  const unreadable = [];
  const loop = require("./harness-config.js").declaredLoop(top, (source) => unreadable.push(source));
  if (unreadable.length) {
    throw new Refusal("invalid", `the configuration cannot be read: ${unreadable.join(", ")}`);
  }
  if (!Object.hasOwn(loop, "cord_claim_minutes")) {
    throw new Refusal("undeclared", "harness.yaml declares no loop.cord_claim_minutes, so this repo writes and reads no claims");
  }
  const raw = loop.cord_claim_minutes;
  if (!/^\d+$/.test(raw) || Number(raw) === 0) {
    throw new Refusal("invalid", `loop.cord_claim_minutes must be a positive whole number, got ${JSON.stringify(raw)}`);
  }
  return Number(raw);
}

function instant(flag, text) {
  const ms = INSTANT.test(text) ? Date.parse(text) : NaN;
  if (Number.isNaN(ms)) {
    throw new Usage(`--${flag} must be an RFC 3339 instant with Z or an offset, got ${JSON.stringify(text)}`);
  }
  return ms;
}

function flag(options, name, values) {
  const value = options[name];
  if (value === undefined) throw new Usage(`--${name} is required with --claimed-at`);
  if (!values.includes(value)) {
    throw new Usage(`--${name} must be one of ${values.join(", ")}, got ${JSON.stringify(value)}`);
  }
  return value;
}

function parse(argv) {
  const [command, ...rest] = argv;
  if (!Object.hasOwn(FLAGS, command ?? "")) throw new Usage("the command must be line or status");
  const options = {};
  for (let i = 0; i < rest.length; i += 2) {
    const name = /^--(.+)$/.exec(rest[i])?.[1];
    if (!FLAGS[command].includes(name)) throw new Usage(`unknown argument ${JSON.stringify(rest[i])}`);
    if (rest[i + 1] === undefined) throw new Usage(`${rest[i]} needs a value`);
    if (Object.hasOwn(options, name)) throw new Usage(`${rest[i]} given twice`);
    options[name] = rest[i + 1];
  }
  const now = options.now === undefined ? Date.now() : instant("now", options.now);
  const repo = path.resolve(options.repo ?? process.cwd());
  if (command === "line") {
    for (const name of ["run", "branch"]) {
      if (!options[name]) throw new Usage(`line needs --${name}`);
    }
    return { command, now, repo, run: options.run, branch: options.branch };
  }
  const parsed = { command, now, repo, hostLine: options["host-line"] };
  if (options["claimed-at"] === undefined) return parsed;
  return {
    ...parsed,
    claimedAt: instant("claimed-at", options["claimed-at"]),
    state: flag(options, "state", STATES),
    held: flag(options, "held", ["true", "false"]) === "true",
    parked: flag(options, "parked", ["true", "false"]) === "true",
  };
}

function line(options) {
  const taken = new Date(Math.floor(options.now / 1000) * 1000).toISOString().replace(".000Z", "Z");
  return [
    `**Claim.** run: ${options.run}`,
    `taken: ${taken}`,
    `branch: ${options.branch}`,
    hostLine(HOST),
  ].join("\n") + "\n";
}

function status(options, minutes) {
  const answer = (value, reason, age) => ({
    status: value,
    fresh: value === "live" && options.hostLine !== undefined && sameBoot(options.hostLine, hostLine(HOST)),
    reason,
    age_minutes: age,
    cord_claim_minutes: minutes,
  });
  if (options.claimedAt === undefined) return answer("none", "no claim was given", null);
  const age = Math.max(0, options.now - options.claimedAt);
  const whole = Math.floor(age / MINUTE);
  if (options.parked) return answer("released", "a later park comment released the claim", whole);
  if (options.held) return answer("released", "the ticket is held, which ended the run that claimed it", whole);
  if (!ACTIVE.includes(options.state)) {
    return answer("released", `the ticket is ${options.state}, so no run is working it`, whole);
  }
  if (age >= minutes * MINUTE) return answer("stale", `older than ${minutes} minutes`, whole);
  return answer("live", `younger than ${minutes} minutes`, whole);
}

function main(argv) {
  try {
    const options = parse(argv);
    let minutes;
    try {
      minutes = bound(options.repo);
    } catch (err) {
      if (!(err instanceof Refusal)) throw err;
      process.stdout.write(`${JSON.stringify({ status: err.status, reason: err.message })}\n`);
      return 2;
    }
    if (options.command === "line") {
      process.stdout.write(line(options));
    } else {
      process.stdout.write(`${JSON.stringify(status(options, minutes))}\n`);
    }
    return 0;
  } catch (err) {
    if (err instanceof Usage) {
      process.stderr.write(`claim: ${err.message}\n`);
      return 64;
    }
    process.stderr.write(`claim: could not run: ${err && err.stack ? err.stack : err}\n`);
    return 3;
  }
}

module.exports = { hostLine, sameBoot };

if (require.main === module) {
  process.exitCode = main(process.argv.slice(2));
}

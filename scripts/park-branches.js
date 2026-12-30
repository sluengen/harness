#!/usr/bin/env node
/**
 * Which park branches the landing train boards, and which it may delete.
 *
 * A change with no ticket parks as a branch, `park/<stamp>-<slug>`, and the
 * landing train lands it. Each branch is in one of a few states, decided by git
 * alone: still waiting to land, already on the integration branch, pushed to
 * since the train read it, or deleted. This file is the one place those reads
 * live; the train calls it rather than listing and comparing branches in prose.
 *
 * Usage, printing one JSON object on one line:
 *
 *     park-branches.js [--repo <dir>] [--remote <name>] [--ticket-key <KEY>]
 *                      [--expect park/<name>=<sha>]…
 *     park-branches.js --check-name park/<name> [--repo <dir>] [--ticket-key <KEY>]
 *
 * `--check-name` checks the writer's destination locally before push. It
 * returns `valid-name` at exit 0 or an actionable refusal at exit 2 without
 * reading remote refs. A Linear checkout needs the team key in either mode.
 *
 * The integration branch is `branches.integration` in `harness.yaml`, read
 * through `harness-config.js`. `--remote` defaults to `origin`. The call makes
 * one fetch of two refspecs, the integration branch and `refs/heads/park/*`,
 * with `--prune`, and writes nothing but the remote-tracking refs that fetch
 * writes. A refspec matches the whole ref name, so `x/park/y`, `parking` and a
 * `park/` tag are never park branches. One fetch is one snapshot of the remote.
 *
 * States, against the integration tip this call fetched:
 *
 *   open      the tip is not on the integration branch: it boards
 *   landed    the tip is on the integration branch: it boards nothing, and the
 *             train deletes it
 *   id-named  not on the integration branch, and the name carries a ticket id:
 *             it never boards, and the train's report names it for renaming
 *
 * A park branch is a change with no ticket, so a ticket id in its name is always
 * a mistake, and the train's merge commit would name a ticket it must not close.
 * Only Linear's `<TEAM>-<n>` can appear in a ref, so `--ticket-key` gives the
 * team key the caller resolved, and the name matches where `<key>-<digits>`
 * stands as a whole hyphen-delimited run, case ignored: `cal-3032` is an id
 * under `CAL`, while `recal-7` and `node-24` are not. A repo declaring
 * `tracker: linear` refuses without it, rather than boarding what it cannot
 * check; any other tracker needs none.
 *
 * `--expect` (repeatable) names the branches a train read and the commit it read
 * each at, and restricts the answer to them. For those, two more states come
 * first:
 *
 *   gone    the remote no longer has the branch
 *   moved   its tip is not the expected commit: pushed to since, so it keeps its
 *           name, whatever the new tip's own state
 *
 * Exit codes:
 *
 *   0  answered            `valid-name` or `listed` (any state or empty list)
 *   2  refusal             `not-a-work-tree`, `unreadable-branches`,
 *                          `no-integration-branch`, `integration-absent`,
 *                          `shallow`, `no-ticket-key`, `unreadable-tracker`,
 *                          `id-named` (check mode)
 *   3  could not run       stderr only
 *   64 usage               stderr only
 *
 * **A shallow clone refuses**, naming the fetch that deepens it: an ancestry
 * check over missing history answers "not on the integration branch", which
 * reports a landed branch as `open`. Deepening a clone is the caller's act.
 *
 * Node standard library only, CommonJS, run from the plugin root and never
 * materialized into a consumer (`.claude/rules/scripts.md`).
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { spawnSync } = require("child_process");

const PREFIX = "park/";
const SHA = /^(?:[0-9a-f]{40}|[0-9a-f]{64})$/;
const TEAM_KEY = /^[A-Za-z][A-Za-z0-9]*$/;

class Usage extends Error {}

class CouldNotRun extends Error {}

function config() {
  return require(path.join(__dirname, "harness-config.js"));
}

function git(cwd, args) {
  const result = spawnSync("git", args, { cwd, encoding: "utf8" });
  if (result.error) throw result.error;
  return result;
}

function must(cwd, args) {
  const result = git(cwd, args);
  if (result.status !== 0) {
    throw new CouldNotRun(`git ${args.join(" ")}: ${result.stderr.trim() || `exit ${result.status}`}`);
  }
  return result.stdout;
}

function parse(argv) {
  const options = { expect: new Map() };
  for (let i = 0; i < argv.length; i += 1) {
    const flag = argv[i];
    if (!["--repo", "--remote", "--expect", "--ticket-key", "--check-name"].includes(flag)) {
      throw new Usage(`unknown argument ${flag}`);
    }
    const value = argv[i + 1];
    if (value === undefined || value.startsWith("--")) throw new Usage(`${flag} needs a value`);
    i += 1;
    if (flag === "--repo") options.repo = value;
    else if (flag === "--remote") options.remote = value;
    else if (flag === "--ticket-key") {
      if (!TEAM_KEY.test(value)) throw new Usage(`--ticket-key ${JSON.stringify(value)}: give the team key alone, as CAL`);
      if (options.ticketKey !== undefined) throw new Usage("--ticket-key given twice");
      options.ticketKey = value;
    } else if (flag === "--check-name") {
      if (options.checkName !== undefined) throw new Usage("--check-name given twice");
      if (!value.startsWith(PREFIX) || value.length === PREFIX.length) {
        throw new Usage("--check-name needs a branch in park/<name> form");
      }
      options.checkName = value;
    } else expectation(options.expect, value);
  }
  if (options.checkName !== undefined && (options.remote !== undefined || options.expect.size)) {
    throw new Usage("--check-name cannot be combined with --remote or --expect");
  }
  return { ...options, remote: options.remote ?? "origin", repo: path.resolve(options.repo ?? process.cwd()) };
}

function expectation(expect, value) {
  const at = value.lastIndexOf("=");
  if (at === -1) throw new Usage(`--expect ${value}: write it as park/<name>=<sha>`);
  const branch = value.slice(0, at);
  const sha = value.slice(at + 1);
  if (!branch.startsWith(PREFIX) || branch.length === PREFIX.length) {
    throw new Usage(`--expect ${value}: the branch must be park/<name>, without refs/heads/`);
  }
  if (!SHA.test(sha)) throw new Usage(`--expect ${value}: the commit must be a full object id`);
  if (expect.has(branch)) throw new Usage(`--expect names ${branch} twice`);
  expect.set(branch, sha);
}

/** The checkout's root, or ``null`` where ``dir`` is in none. */
function topLevel(dir) {
  if (!fs.existsSync(dir)) return null;
  const result = git(dir, ["rev-parse", "--show-toplevel"]);
  return result.status === 0 ? result.stdout.trim() : null;
}

function refusal(code, payload) {
  return { code, payload };
}

/** Fetch both refspecs; a missing integration branch refuses, anything else could not run. */
function fetch(top, remote, integration) {
  const result = git(top, [
    "fetch",
    "--quiet",
    "--no-tags",
    "--prune",
    remote,
    `+refs/heads/${integration}:refs/remotes/${remote}/${integration}`,
    `+refs/heads/${PREFIX}*:refs/remotes/${remote}/${PREFIX}*`,
  ]);
  if (result.status === 0) return null;
  const heads = git(top, ["ls-remote", "--heads", remote]);
  if (heads.status === 0) {
    const names = heads.stdout.split("\n").map((line) => line.split("\t")[1]);
    if (!names.includes(`refs/heads/${integration}`)) {
      return refusal(2, {
        case: "integration-absent",
        remote,
        branch: integration,
        reason: `the remote has no branch ${integration}, which harness.yaml declares as the integration branch`,
      });
    }
  }
  throw new CouldNotRun(`git fetch ${remote}: ${result.stderr.trim() || `exit ${result.status}`}`);
}

/** Every fetched park branch and its tip, in refname order. */
function parkBranches(top, remote) {
  const base = `refs/remotes/${remote}/`;
  const out = must(top, ["for-each-ref", "--format=%(objectname) %(refname)", `${base}${PREFIX}`]);
  const tips = new Map();
  for (const line of out.split("\n")) {
    if (!line) continue;
    const [commit, ref] = line.split(" ");
    tips.set(ref.slice(base.length), commit);
  }
  return tips;
}

/** Whether the branch's name carries `<key>-<digits>` as a whole hyphen-delimited run. */
function idNamed(branch, key) {
  const run = new RegExp(`(?:^|[-/_.])${key}-\\d+(?=$|[-/_.])`, "i");
  return run.test(branch.slice(PREFIX.length));
}

function checkName(top, branch, key) {
  const sources = new Set();
  const { tracker } = config().declaredTracker(top, (source) => sources.add(path.relative(top, source)));
  if (sources.size) {
    return refusal(2, {
      case: "unreadable-tracker",
      branch,
      sources: [...sources],
      reason: "fix the tracker configuration in the listed sources and check the branch name again",
    });
  }
  if (key === undefined && tracker === "linear") {
    return refusal(2, {
      case: "no-ticket-key",
      branch,
      reason: "resolve the Linear team key and pass --ticket-key <TEAM>",
    });
  }
  if (key !== undefined && idNamed(branch, key)) {
    return refusal(2, {
      case: "id-named",
      branch,
      reason: "remove the ticket ID from the slug and check the new branch name",
    });
  }
  return { code: 0, payload: { case: "valid-name", branch } };
}

function onIntegration(top, commit, integrationCommit) {
  const result = git(top, ["merge-base", "--is-ancestor", commit, integrationCommit]);
  if (result.status === 0) return true;
  if (result.status === 1) return false;
  throw new CouldNotRun(`git merge-base --is-ancestor ${commit}: ${result.stderr.trim()}`);
}

function run(options) {
  const top = topLevel(options.repo);
  if (top === null) {
    return refusal(2, {
      case: "not-a-work-tree",
      repo: options.repo,
      reason: "the directory is not inside a git checkout, so there is no harness.yaml to read",
    });
  }
  if (options.checkName !== undefined) return checkName(top, options.checkName, options.ticketKey);
  const unreadable = [];
  const branches = config().declaredBranches(top, (source) => unreadable.push(path.relative(top, source)));
  if (unreadable.length) {
    return refusal(2, {
      case: "unreadable-branches",
      sources: unreadable,
      reason: "a configuration source could not be read, so the integration branch is not known",
    });
  }
  const integration = branches.integration;
  if (!integration) {
    return refusal(2, {
      case: "no-integration-branch",
      reason: "harness.yaml declares no branches.integration, so landed cannot be decided",
    });
  }
  if (must(top, ["rev-parse", "--is-shallow-repository"]).trim() === "true") {
    return refusal(2, {
      case: "shallow",
      repo: top,
      reason: "the clone is shallow, and an ancestry check over missing history reports a landed branch as open",
      next: `git fetch --unshallow ${options.remote}`,
    });
  }
  if (options.ticketKey === undefined && config().declaredTracker(top).tracker === "linear") {
    return refusal(2, {
      case: "no-ticket-key",
      reason: "harness.yaml declares tracker: linear, so a park branch may carry a ticket id; pass --ticket-key <TEAM>",
    });
  }
  const absent = fetch(top, options.remote, integration);
  if (absent) return absent;
  const integrationCommit = must(top, ["rev-parse", `refs/remotes/${options.remote}/${integration}^{commit}`]).trim();
  const tips = parkBranches(top, options.remote);

  const names = options.expect.size ? [...options.expect.keys()].sort() : [...tips.keys()];
  const listed = names.map((branch) => {
    const commit = tips.get(branch) ?? null;
    const expected = options.expect.get(branch) ?? null;
    let state;
    if (commit === null) state = "gone";
    else if (expected !== null && commit !== expected) state = "moved";
    else if (onIntegration(top, commit, integrationCommit)) state = "landed";
    else state = options.ticketKey !== undefined && idNamed(branch, options.ticketKey) ? "id-named" : "open";
    return { branch, commit, expected, state };
  });
  return {
    code: 0,
    payload: {
      case: "listed",
      remote: options.remote,
      integration: { branch: integration, commit: integrationCommit },
      branches: listed,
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
      process.stderr.write(`park-branches: ${err.message}\n`);
      return 64;
    }
    const detail = err instanceof CouldNotRun ? err.message : err && err.stack ? err.stack : err;
    process.stderr.write(`park-branches: could not run: ${detail}\n`);
    return 3;
  }
}

if (require.main === module) {
  process.exitCode = main(process.argv.slice(2));
}

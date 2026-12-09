#!/usr/bin/env node
/**
 * Whether merging one branch into another is content-trivial.
 *
 * A release hop opens its pull request with `<src>` itself as the head when the
 * merge is content-trivial: merging `<src>` into `<dst>` leaves `<src>`'s own
 * tip tree, so `<dst>` contributes no content. The answer is a tree comparison,
 * never ancestry: a `<dst>` carrying a merge commit `<src>` lacks, but no
 * content, is still trivial.
 *
 * Usage, printing one line:
 *
 *     content-trivial.js [--repo <dir>] <dst> <src>
 *
 * Each ref is anything `git rev-parse` resolves to a commit in the checkout at
 * `--repo` (default: the working directory). It reads local refs only and
 * fetches nothing; the caller fetches first.
 *
 * Exit codes:
 *
 *   0  answered: `content-trivial: true` or `content-trivial: false`
 *   2  refusal, stdout empty: the merge conflicts, a ref resolves to no commit,
 *      or the directory is in no git checkout
 *   3  could not run, stderr only: any other git failure, including a git too
 *      old for `merge-tree --write-tree`
 *   64 usage, stderr only
 *
 * Node standard library only, CommonJS, run from the plugin root and never
 * materialized into a consumer (`.claude/rules/scripts.md`).
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { spawnSync } = require("child_process");

const USAGE = "usage: content-trivial.js [--repo <dir>] <dst> <src>";

class Usage extends Error {}

class Refusal extends Error {}

class CouldNotRun extends Error {}

function git(cwd, args) {
  const result = spawnSync("git", args, { cwd, encoding: "utf8" });
  if (result.error) throw new CouldNotRun(`git ${args[0]}: ${result.error.message}`);
  return result;
}

function parse(argv) {
  let repo = process.cwd();
  const refs = [];
  for (let i = 0; i < argv.length; i += 1) {
    if (argv[i] !== "--repo") {
      refs.push(argv[i]);
      continue;
    }
    if (i + 1 >= argv.length) throw new Usage("--repo needs a value");
    i += 1;
    repo = argv[i];
  }
  if (refs.length !== 2 || refs.some((ref) => ref === "")) throw new Usage("name two refs, <dst> then <src>");
  return { repo: path.resolve(repo), dst: refs[0], src: refs[1] };
}

/** The checkout's root; refuses where ``dir`` is in none. */
function topLevel(dir) {
  if (!fs.existsSync(dir)) throw new Refusal(`${dir} does not exist`);
  const result = git(dir, ["rev-parse", "--show-toplevel"]);
  if (result.status !== 0) throw new Refusal(`${dir} is not inside a git checkout`);
  return result.stdout.trim();
}

/** The object id ``ref`` peels to; refuses where it names none. */
function resolve(top, ref, peel) {
  const result = git(top, ["rev-parse", "--verify", "--quiet", "--end-of-options", `${ref}^{${peel}}`]);
  if (result.status !== 0) throw new Refusal(`${ref} does not resolve to a ${peel}`);
  return result.stdout.trim();
}

function run(options) {
  const top = topLevel(options.repo);
  const dst = resolve(top, options.dst, "commit");
  const src = resolve(top, options.src, "commit");
  const merged = git(top, ["merge-tree", "--write-tree", "--no-messages", dst, src]);
  if (merged.status === 1) {
    throw new Refusal(`merging ${options.src} into ${options.dst} conflicts, so there is no merged tree`);
  }
  if (merged.status !== 0) {
    throw new CouldNotRun(`git merge-tree: ${merged.stderr.trim() || `exit ${merged.status}`}`);
  }
  const tree = merged.stdout.split("\n")[0].trim();
  return tree === resolve(top, src, "tree");
}

function main(argv) {
  try {
    const trivial = run(parse(argv));
    process.stdout.write(`content-trivial: ${trivial}\n`);
    return 0;
  } catch (err) {
    if (err instanceof Usage) {
      process.stderr.write(`content-trivial: ${err.message}\n${USAGE}\n`);
      return 64;
    }
    if (err instanceof Refusal) {
      process.stderr.write(`content-trivial: ${err.message}\n`);
      return 2;
    }
    const detail = err instanceof CouldNotRun ? err.message : err && err.stack ? err.stack : err;
    process.stderr.write(`content-trivial: could not run: ${detail}\n`);
    return 3;
  }
}

if (require.main === module) {
  process.exitCode = main(process.argv.slice(2));
}

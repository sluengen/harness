#!/usr/bin/env node
/**
 * Workflow guard (PreToolUse: Write|Edit).
 * Advisory warning when editing source code on the default branch or outside a
 * git worktree — i.e. likely off-pipeline work that should be on a task branch.
 * Never blocks. Debounced once per session.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const os = require("os");
const crypto = require("crypto");
const { execFileSync } = require("child_process");

/**
 * A temp-directory path scoped to the repository this hook is running in.
 *
 * The advisory hooks keep their debounce and threshold state in `os.tmpdir()`,
 * which is machine-global: a fixed filename means two sessions in two checkouts
 * share one marker, and the second session's warning is suppressed by the
 * first's — silently, for the TTL, most often under the unattended concurrency
 * this guidance encourages. The digest of the working directory is what makes
 * the state per repository rather than per machine. Hashed rather than embedded
 * so the name stays a fixed length and carries no path a temp-directory listing
 * would expose.
 */
function scopedState(name) {
  const key = crypto.createHash("sha256").update(process.cwd()).digest("hex").slice(0, 16);
  return path.join(os.tmpdir(), `${name}-${key}`);
}

const DEBOUNCE = scopedState("guidance-workflow-guard-warned");
const TTL_MS = 4 * 60 * 60 * 1000;
// Paths that are not "source" — editing these off-branch is fine. The trailing
// `/\.md$/` covers every markdown file, so naming CONTEXT.md and README.md
// ahead of it was two patterns that could never fire; `test_workflow_guard_hook`
// measures all three paths behaviourally.
const NON_SOURCE = [/(^|\/)\.guidance-lock\.yaml$/, /\.md$/];
// The branches other people build on. This is `push-target-guard.js`'s
// `FALLBACK_PROTECTED`, and deliberately the same set: the two hooks answer the
// same question about a branch name — is this one shared — and answering it
// differently is how `staging` became a branch you could edit source on
// directly and could not push to. The set cannot be imported (that would make
// this hook depend on a sibling, which the bundle keeps to exactly one), so
// `test_workflow_guard_hook` derives its corpus from the export instead: adding
// a name there is what makes this list red.
const SHARED_BRANCH = /^(main|master|dev|develop|trunk|staging|release|production)$/;

function recentlyWarned() {
  try { return Date.now() - fs.statSync(DEBOUNCE).mtimeMs < TTL_MS; } catch { return false; }
}
function markWarned() { try { fs.writeFileSync(DEBOUNCE, String(Date.now())); } catch { /* best-effort: advisory debounce marker, ignore write failures */ } }
/**
 * Ask git about ``dir``, never about this process's working directory.
 *
 * The hook runs where the session stands, and the session usually stands in the
 * main checkout while every edit lands in a task worktree beside it. A probe
 * without a directory answers for the wrong checkout in both directions: an
 * isolated edit draws "you are on 'main'", and an edit to the shared checkout
 * from inside a worktree draws nothing. Taking the directory as a parameter is
 * what makes every caller ask about the checkout it edits.
 * `test-lock-guard.js` resolves the same way, from the edited file.
 */
function git(dir, args) {
  try {
    return execFileSync("git", args, { cwd: dir, stdio: ["ignore", "pipe", "ignore"] }).toString().trim();
  } catch { return ""; }
}

/** The nearest directory at or above ``dir`` that exists; a `Write` may create
 * the directories it names, and git cannot run in one that is not there yet. */
function existingAncestor(dir) {
  let current = dir;
  for (;;) {
    try { if (fs.statSync(current).isDirectory()) return current; } catch { /* absent: climb */ }
    const parent = path.dirname(current);
    if (parent === current) return current;
    current = parent;
  }
}

/** Why editing source under ``dir`` is off-pipeline, or null when it is not.
 *
 * A directory in no repository is null: the guard's subject is repository
 * source. */
function offPipeline(dir) {
  if (git(dir, ["rev-parse", "--is-inside-work-tree"]) !== "true") return null;
  const branch = git(dir, ["rev-parse", "--abbrev-ref", "HEAD"]);
  if (SHARED_BRANCH.test(branch)) return `you are on '${branch}'`;
  const common = path.resolve(dir, git(dir, ["rev-parse", "--git-common-dir"]));
  const own = path.resolve(dir, git(dir, ["rev-parse", "--git-dir"]));
  return common === own ? "you are not in a task worktree" : null;
}

function toolCall(input) {
  if (input && input.toolCall && typeof input.toolCall === "object") {
    return {
      tool: input.toolCall.name || "",
      args: input.toolCall.args || {},
    };
  }
  return {
    tool: (input && input.tool_name) || "",
    args: (input && input.tool_input) || {},
  };
}

function editedPaths(input) {
  const { tool, args } = toolCall(input);
  if (tool === "Write" || tool === "Edit") return args.file_path ? [args.file_path] : [];
  if (tool === "write_file" || tool === "edit_file") return args.Path ? [args.Path] : [];
  if (
    tool === "write_to_file" ||
    tool === "replace_file_content" ||
    tool === "multi_replace_file_content"
  ) {
    return args.TargetFile ? [args.TargetFile] : [];
  }
  if (tool !== "apply_patch" || typeof args.command !== "string") return [];
  return Array.from(
    args.command.matchAll(/^\*\*\* (?:Add|Update|Delete) File: (.+)$/gm),
    (match) => match[1]
  );
}

let runtime = "claude";

function detectRuntime(input) {
  if (Object.prototype.hasOwnProperty.call(input, "turn_id")) return "codex";
  if (
    Object.prototype.hasOwnProperty.call(input, "conversationId") ||
    Object.prototype.hasOwnProperty.call(input, "toolCall") ||
    Object.prototype.hasOwnProperty.call(input, "hookEventName")
  ) {
    return "antigravity";
  }
  return "claude";
}

function readStdin() {
  const input = JSON.parse(fs.readFileSync(0, "utf8"));
  runtime = detectRuntime(input);
  return input;
}

function main() {
  const input = readStdin();
  const { tool } = toolCall(input);
  const rt = runtime;
  if (
    tool !== "Write" &&
    tool !== "Edit" &&
    tool !== "apply_patch" &&
    tool !== "write_file" &&
    tool !== "edit_file" &&
    tool !== "write_to_file" &&
    tool !== "replace_file_content" &&
    tool !== "multi_replace_file_content"
  ) {
    return done(null, rt);
  }

  const source = editedPaths(input).filter((file) => !NON_SOURCE.some((p) => p.test(file)));
  if (!source.length) return done(null, rt);
  if (recentlyWarned()) return done(null, rt);

  // A relative path (an `apply_patch` names them so) is relative to the payload's
  // directory, which both hosts send; the process's own is the fallback.
  const base = (typeof input.cwd === "string" && input.cwd) || process.cwd();
  const dirs = new Set(source.map((file) => existingAncestor(path.dirname(path.resolve(base, file)))));
  const why = Array.from(dirs).map(offPipeline).find(Boolean);

  if (why) {
    markWarned();
    return done(
      `[WORKFLOW-GUARD] Editing source while ${why}. Per 'worktree-isolation', task work belongs ` +
      `on a feature branch in its own worktree, not on the default branch. If this is a deliberate ` +
      `quick fix, carry on; otherwise branch first.`,
      rt
    );
  }
  done(null, rt);
}

/**
 * Deliver the advisory, or the host's own empty answer.
 */
function passThrough(rt) {
  if (rt === "codex") return;
  if (rt === "antigravity") {
    process.stdout.write(JSON.stringify({}));
    return;
  }
  process.stdout.write(JSON.stringify({ continue: true }));
}

function done(additionalContext, rt) {
  if (additionalContext) {
    if (rt === "antigravity") {
      process.stdout.write(JSON.stringify({
        decision: "allow",
        reason: additionalContext,
      }));
      return;
    }
    process.stdout.write(JSON.stringify({
      hookSpecificOutput: {
        hookEventName: "PreToolUse",
        additionalContext,
      },
    }));
    return;
  }
  passThrough(rt);
}

/**
 * Fail open, loudly. See the identical helper in every other hook: the
 * approving payload still goes out, but stderr says this hook did not run, so a
 * disarmed hook is distinguishable from a clean pass-through. Built from hook-owned
 * constants and `err.message` only — never the payload, which is untrusted text.
 * Inlined per hook: a shared module would be a load-time dependency whose own failure
 * is the class being reported on.
 */
function failOpen(reason, err) {
  const cause = err && err.message ? String(err.message) : String(err || "no detail");
  process.stderr.write(
    `[WORKFLOW-GUARD] fail-open: ${reason}: ${cause.replace(/\s+/g, " ").slice(0, 200)}\n`
  );
}

try { main(); } catch (err) {
  failOpen("crashed before it could decide", err);
  passThrough(runtime);
}

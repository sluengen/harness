#!/usr/bin/env node
/**
 * Push-target advisory (PreToolUse: Bash).
 *
 * Warns when a `git push` names a branch this repository declared under
 * `branches:` in `harness.yaml`, and lets it through. Advisory only — it has no
 * refusal to reach.
 *
 * **Why it warns rather than refuses.** A plugin-shipped executable never reads
 * a verdict — whether a gate passed, a review happened, a tree was certified —
 * because finding a verdict is step one of a chain that ends in a marker to
 * mint, a tree to resolve and a parser in every hook that checks it. And a push
 * aimed at the wrong branch is neither unrecoverable nor silent: the operator
 * sees the push in the transcript, and the integration branch is revertible at
 * this repo's stage. So what a guard here is *for* is a warning.
 *
 * The asymmetry is the whole reason: **a refusal must not be bypassable and
 * therefore grows a parser** — deciding a push target from a raw command string
 * reliably needs a POSIX shell lexer. **An advisory tolerates false negatives
 * and stays small.**
 *
 * **The false negatives, named rather than discovered.** Each costs one
 * un-warned push, which the operator still sees:
 *
 *   - `git push` with no refspec — the target comes from upstream tracking
 *     configuration, not from the command line, so there is nothing here to read.
 *   - A push inside a command substitution, a heredoc, or behind a shell
 *     variable — this reads tokens, it does not evaluate them.
 *   - `git -C <elsewhere> push` — the declaration read is this working
 *     directory's, so a push aimed at another repository is compared against the
 *     wrong `harness.yaml`. It warns or stays silent on the wrong basis; either
 *     way it refuses nothing.
 *
 * **What it reads**, in full: the intercepted tool call, the
 * working directory git resolves for it, and the branch names `harness.yaml`
 * declares. No marker, no ref state, no verdict.
 */
"use strict";

//: The names assumed protected when a repository declares no `branches:` at all.
//: Kept from the refusing guard, and still exported, for a coupling rather than
//: for conservatism: ``workflow-guard.js`` hardcodes the same vocabulary — the
//: two answer the same question about a branch name, and answering it
//: differently is how ``staging`` became a branch you could edit source on
//: directly and could not push to. It cannot import this set (that would give
//: the advisory hooks a sibling dependency the bundle keeps to exactly one), so
//: ``test_workflow_guard_hook`` derives its corpus from this export instead:
//: adding a name here is what makes that hook's list red.
const FALLBACK_PROTECTED = [
  "main",
  "master",
  "dev",
  "develop",
  "trunk",
  "staging",
  "release",
  "production",
];

/**
 * Fail open, loudly. See the identical helper in the other hooks: the
 * approving payload still goes out, but stderr says this hook did not run, so a
 * silently-disarmed guard is distinguishable from a deliberate pass-through.
 * Built from hook-owned constants and `err.message` only — never the payload,
 * which carries untrusted text (law 6).
 *
 * Because this hook is advisory, failing open and deciding not to warn are the
 * same outcome. The notice is still worth writing: it distinguishes "nothing to
 * warn about" from "could not tell", and the second is the one that rots.
 */
function failOpen(reason, err) {
  const cause = err && err.message ? String(err.message) : String(err || "no detail");
  process.stderr.write(
    `[PUSH-TARGET-GUARD] fail-open: ${reason}: ${cause.replace(/\s+/g, " ").slice(0, 200)}\n`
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
  try {
    const input = JSON.parse(require("fs").readFileSync(0, "utf8"));
    runtime = detectRuntime(input);
    return input;
  }
  catch (err) { failOpen("could not parse the hook payload on stdin", err); return {}; }
}

/** The repository root for ``cwd``, or null when there is no repository.
 *
 * A fact about the tree in front of the hook — what is, not a verdict. `require`
 * sits inside the function for the ESM reason every hook in this bundle shares:
 * both `require` and `module` are undefined when a consuming repo
 * declares `"type": "module"` and `hooks/package.json` is missing.
 */
function toplevel(cwd) {
  // The `require` sits outside the `try` deliberately, exactly as
  // `test-lock-guard.js`'s `git()` helper does. A `try` body that loads a module
  // is a failure of the hook's own machinery and owes a `failOpen`; this probe
  // is not that. It is a decision input — a push issued outside any repository
  // is a legitimate silence, not a disarmed guard — and `test_hooks_fail_open_is_loud`
  // draws that line by the shape of the `try`, so the shape has to be right.
  const { execFileSync } = require("child_process");
  try {
    const top = execFileSync("git", ["rev-parse", "--show-toplevel"], {
      cwd,
      encoding: "utf8",
      stdio: ["ignore", "pipe", "ignore"],
    }).trim();
    return top || null;
  }
  catch { return null; }
}

/** The branch names this repository declared, or the fallback set.
 *
 * The one shared reader (`scripts/harness-config.js`), not a hand-rolled parser
 * of its own: each copy of a parser is a place for a bug only that copy has.
 */
function declaredBranches(top) {
  if (top === null) return FALLBACK_PROTECTED;
  try {
    const config = require("path").join(__dirname, "..", "scripts", "harness-config.js");
    const declared = Object.values(require(config).declaredBranches(top));
    return declared.length ? declared : FALLBACK_PROTECTED;
  }
  catch (err) {
    failOpen("could not read the branch declaration", err);
    return FALLBACK_PROTECTED;
  }
}

/** The branch names ``command`` appears to push to.
 *
 * A token scan, deliberately. Everything after a `push` token preceded by a
 * `git`-shaped token, up to the next shell operator, is treated as a candidate
 * operand: strip a leading `+`
 * (the force spelling of a refspec), take the segment after the last `:` (the
 * destination half of `src:dst`), and strip a `refs/heads/` prefix. Options and
 * the remote name fall out on their own — they match no declared branch.
 */
function targets(command) {
  const tokens = String(command).split(/\s+/).filter(Boolean);
  const found = [];
  for (let i = 0; i < tokens.length; i += 1) {
    if (tokens[i] !== "push") continue;
    if (!tokens.slice(0, i).some((t) => t === "git" || t.endsWith("/git"))) continue;
    // The push's operands end where the shell starts another command: a token
    // after `&&`, `||`, `;` or `|` belongs to that command, not to this push.
    for (const token of tokens.slice(i + 1)) {
      if (/^(&&|\|\|?|;)$/.test(token)) break;
      const operand = token.replace(/;$/, "");
      if (operand && !operand.startsWith("-")) {
        const dst = operand.replace(/^\+/, "").split(":").pop();
        found.push(dst.replace(/^refs\/heads\//, ""));
      }
      if (token.endsWith(";")) break;
    }
  }
  return found;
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

function main() {
  const input = readStdin();
  const rt = runtime;
  const { tool, args } = toolCall(input);
  if (tool !== "Bash" && tool !== "run_command") return done(null, rt);

  const command = tool === "run_command" ? args.CommandLine : args.command;
  if (!command) return done(null, rt);

  const named = targets(command);
  if (!named.length) return done(null, rt);

  // Resolved once, after a push target is in hand: a repository probe and a
  // config read on every Bash call would be a cost this hook has no reason to
  // spend, and the answer cannot change between operands.
  const declared = declaredBranches(toplevel(input.cwd || process.cwd()));
  const hit = named.find((name) => declared.includes(name));
  if (!hit) return done(null, rt);

  done(
    `[PUSH-TARGET-GUARD] This pushes to '${hit}', a branch this repo declares under ` +
    `'branches:'. Land there only with the gate run and read over this tree and the ` +
    `review passed on it (spine law 3). Carry on if that is where this belongs.`,
    rt
  );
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

// The `require.main === module` guard is what lets a test import this file to
// read `FALLBACK_PROTECTED` or drive `targets` without the hook running and
// writing its pass-through object onto the test's stdout. Kept from the refusing
// guard for exactly that reason: `test_workflow_guard_hook` reads the fallback
// set off this module, and without the guard it reads the JSON too.
if (require.main === module) {
  try {
    main();
  } catch (err) {
    // The hook could not run, so it has no opinion. Pass through, but loudly —
    // a disarmed guard must not look like a clean pass.
    failOpen("crashed before it could decide", err);
    passThrough(runtime);
  }
}

// Exported for two readers. `FALLBACK_PROTECTED` is the corpus
// `test_workflow_guard_hook` holds the sibling advisory's branch alternation
// against — the two hooks answer the same question about a branch name, and
// answering it differently is how `staging` became a branch you could edit
// source on directly and could not push to. `targets` and `declaredBranches` are
// exported so this hook's own tests drive the production predicates rather than
// re-implementing them and agreeing with themselves.
module.exports = {
  FALLBACK_PROTECTED,
  targets,
  declaredBranches,
};

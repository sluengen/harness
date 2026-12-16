#!/usr/bin/env node
/**
 * Comment advisory (PreToolUse: Write|Edit, and Codex apply_patch).
 *
 * Warns when an edit adds a comment outside the keep-list, and names the fix.
 * The judgement is `scripts/comment-check.js`'s, the same detector a gate runs
 * over a commit range, so the two never disagree. Advisory only: a comment is
 * neither unrecoverable nor silent, so this never refuses.
 *
 * The warning names paths and line numbers and never repeats comment text,
 * which is payload-derived.
 */
"use strict";

/**
 * Fail open, loudly: the approving payload still goes out, and stderr says this
 * hook did not run. Built from hook-owned text and `err.message` only.
 *
 * @param {string} reason
 * @param {unknown} err
 */
function failOpen(reason, err) {
  const cause = err && err.message ? String(err.message) : String(err || "no detail");
  process.stderr.write(
    `[COMMENT-GUARD] fail-open: ${reason}: ${cause.replace(/\s+/g, " ").slice(0, 200)}\n`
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

/**
 * Parse the hook payload, noting which runtime sent it.
 *
 * @returns {object}
 */
function readStdin() {
  try {
    const input = JSON.parse(require("fs").readFileSync(0, "utf8"));
    runtime = detectRuntime(input);
    return input;
  }
  catch (err) { failOpen("could not parse the hook payload on stdin", err); return {}; }
}

/**
 * Load the shared detector from the plugin's `scripts/`.
 *
 * @returns {object|null}
 */
function loadDetector() {
  try { return require("../scripts/comment-check.js"); }
  catch (err) { failOpen("could not load the comment detector", err); return null; }
}

/**
 * The file's text, or null where it cannot be read. A missing file is an
 * answer, not a fault, so this stays silent.
 *
 * @param {string} file
 * @returns {string|null}
 */
function readText(file) {
  const fs = require("fs");
  try { return fs.readFileSync(file, "utf8"); } catch { return null; }
}

/**
 * `text` with `oldText` replaced by `newText`, or null where it does not occur.
 *
 * @param {string} text
 * @param {string} oldText
 * @param {string} newText
 * @param {boolean} all
 * @returns {string|null}
 */
function afterEdit(text, oldText, newText, all) {
  if (!oldText || !text.includes(oldText)) return null;
  return all ? text.split(oldText).join(newText) : text.replace(oldText, () => newText);
}

/**
 * The before and after texts of each file a Codex patch touches.
 *
 * @param {string} patch
 * @param {string} cwd
 * @returns {{file: string, before: string, after: string}[]}
 */
function patchPairs(patch, cwd) {
  const path = require("path");
  const pairs = [];
  let current = null;
  let hunk = null;
  const flush = () => {
    if (!current || !hunk) { hunk = null; return; }
    const oldText = hunk.old.join("\n");
    const newText = hunk.new.join("\n");
    const applied = current.text === null ? null : afterEdit(current.text, oldText, newText, false);
    if (applied === null) pairs.push({ file: current.file, before: oldText, after: newText });
    else current.text = applied;
    hunk = null;
  };
  const close = () => {
    flush();
    if (current && current.text !== null && current.text !== current.original) {
      pairs.push({ file: current.file, before: current.original, after: current.text });
    }
    current = null;
  };
  for (const row of String(patch).split("\n")) {
    if (row.startsWith("*** Add File: ")) {
      close();
      pairs.push({ file: row.slice(14), before: "", after: "" });
      current = { file: row.slice(14), added: pairs[pairs.length - 1], text: null };
    } else if (row.startsWith("*** Update File: ")) {
      close();
      const file = row.slice(17);
      const text = readText(path.resolve(cwd, file));
      current = { file, text, original: text };
    } else if (row.startsWith("***")) {
      close();
    } else if (current && current.added) {
      if (row.startsWith("+")) current.added.after += row.slice(1) + "\n";
    } else if (current && row.startsWith("@@")) {
      flush();
      hunk = { old: [], new: [] };
    } else if (current) {
      if (!hunk) hunk = { old: [], new: [] };
      const mark = row[0];
      if (mark === " " || mark === "-") hunk.old.push(row.slice(1));
      if (mark === " " || mark === "+") hunk.new.push(row.slice(1));
    }
  }
  close();
  return pairs;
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

/**
 * Apply a list of `[before, after]` hunks to `disk` sequentially, returning
 * whole-file diff when every hunk matches and per-hunk pairs otherwise.
 *
 * @param {string} file
 * @param {string|null} disk
 * @param {{oldText: string, newText: string, all: boolean}[]} hunks
 * @returns {{file: string, before: string, after: string}[]}
 */
function applyHunkList(file, disk, hunks) {
  if (!hunks.length) return [];
  if (disk === null) {
    return hunks.map((h) => ({ file, before: h.oldText, after: h.newText }));
  }
  let cur = disk;
  const fallback = [];
  for (const h of hunks) {
    const next = afterEdit(cur, h.oldText, h.newText, h.all);
    if (next === null) fallback.push({ file, before: h.oldText, after: h.newText });
    else cur = next;
  }
  if (fallback.length) return fallback;
  return cur === disk ? [] : [{ file, before: disk, after: cur }];
}

/**
 * The before and after texts this tool call would produce.
 *
 * @param {object} input
 * @returns {{file: string, before: string, after: string}[]}
 */
function pairsFor(input) {
  const { tool, args } = toolCall(input);
  const cwd = input.cwd || process.cwd();
  if (tool === "apply_patch") return patchPairs(args.command || "", cwd);
  const file = String(args.file_path || args.Path || args.TargetFile || "");
  if (!file) return [];
  const disk = readText(require("path").resolve(cwd, file));
  if (tool === "Write") {
    return typeof args.content === "string" ? [{ file, before: disk || "", after: args.content }] : [];
  }
  if (tool === "write_file") {
    if (typeof args.Content !== "string") return [];
    const after = args.Append === true && disk !== null ? disk + args.Content : args.Content;
    return [{ file, before: disk || "", after }];
  }
  if (tool === "write_to_file") {
    return typeof args.CodeContent === "string" ? [{ file, before: disk || "", after: args.CodeContent }] : [];
  }
  if (tool === "edit_file") {
    const hunks = Array.isArray(args.Edits) && args.Edits.length
      ? args.Edits.map((e) => ({
          oldText: String((e && e.Target) || ""),
          newText: String((e && e.Replacement) || ""),
          all: true,
        }))
      : [{
          oldText: String(args.Target || ""),
          newText: String(args.Replacement || ""),
          all: true,
        }];
    return applyHunkList(file, disk, hunks);
  }
  if (tool === "multi_replace_file_content") {
    const chunks = Array.isArray(args.ReplacementChunks) ? args.ReplacementChunks : [];
    return applyHunkList(
      file,
      disk,
      chunks.map((c) => ({
        oldText: String((c && c.TargetContent) || ""),
        newText: String((c && c.ReplacementContent) || ""),
        all: false,
      }))
    );
  }
  if (tool === "replace_file_content") {
    return applyHunkList(file, disk, [{
      oldText: String(args.TargetContent || ""),
      newText: String(args.ReplacementContent || ""),
      all: args.AllowMultiple === true,
    }]);
  }
  const oldText = String(args.old_string || "");
  const newText = String(args.new_string || "");
  const applied = disk === null ? null : afterEdit(disk, oldText, newText, args.replace_all === true);
  if (applied === null) return [{ file, before: oldText, after: newText }];
  return [{ file, before: disk, after: applied }];
}

/**
 * A path fit to show: relative to `cwd` where it sits under it, odd bytes masked,
 * and its tail kept when it is long.
 *
 * @param {string} file
 * @param {string} cwd
 * @returns {string}
 */
function shown(file, cwd) {
  const path = require("path");
  const rel = path.relative(cwd, path.resolve(cwd, file));
  const name = rel && !rel.startsWith("..") ? rel : file;
  const masked = name.replace(/[^A-Za-z0-9._/-]/g, "?");
  return masked.length > 120 ? "..." + masked.slice(-117) : masked;
}

/**
 * Decide, and deliver the advisory or the host's empty answer.
 */
function main() {
  const input = readStdin();
  const { tool } = toolCall(input);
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
    return done(null, runtime);
  }
  const detector = loadDetector();
  if (!detector) return done(null, runtime);
  const cwd = input.cwd || process.cwd();
  const places = [];
  for (const pair of pairsFor(input)) {
    const found = detector.addedComments(pair.file, pair.before, pair.after) || [];
    for (const f of found) places.push(`${shown(pair.file, cwd)}:${f.line}`);
  }
  if (!places.length) return done(null, runtime);
  const listed = places.slice(0, 5).join(", ") + (places.length > 5 ? `, and ${places.length - 5} more` : "");
  done(
    `[COMMENT-GUARD] This edit adds ${places.length} comment(s) outside the keep-list: ${listed}. ` +
    "A comment stays only as a doc comment on a public interface, a tool directive, licence text, " +
    `or behaviour forced from outside the repo. ${detector.FIXES} Advisory only: the edit goes ahead.`,
    runtime
  );
}

function passThrough(rt) {
  if (rt === "codex") return;
  if (rt === "antigravity") {
    process.stdout.write(JSON.stringify({}));
    return;
  }
  process.stdout.write(JSON.stringify({ continue: true }));
}

/**
 * Deliver the advisory for the host runtime, or its empty answer.
 *
 * @param {string|null} additionalContext
 * @param {string} rt
 */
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

try { main(); } catch (err) {
  failOpen("crashed before it could decide", err);
  passThrough(runtime);
}

#!/usr/bin/env node
/**
 * Which comments does a change add outside the keep-list.
 *
 * One detector, two callers. `hooks/comment-guard.js` asks it about a single
 * edit at write time and warns; a gate runs it over a commit range and fails.
 * Both hand it whole before and after texts, so they cannot disagree.
 *
 * A comment is added when one of its lines is absent from the before-version's
 * comment lines, compared as a multiset of normalised text. A comment that moved
 * with its code, or kept its place beside edited code, was already there; a
 * rewritten one was written by this change. Each file is lexed whole by a small
 * per-family scanner, so a comment leader inside a string, a heredoc or a YAML
 * block scalar is text.
 *
 * A comment passes when it starts `external:`, when any line starts with a tool
 * directive, when it carries licence text, when the language marks it lexically
 * as a doc comment (`/**`, Rust `///` and `//!`), or when it is a shebang or a
 * Python coding cookie.
 *
 * Usage, from the repository root or with `--repo`:
 *
 *     comment-check.js [--repo <dir>] [--base <ref>] [-- <pathspec>...]
 *
 * The range is the merge base of `HEAD` and the base, to `HEAD`, read from
 * committed objects only. The base defaults to the integration branch
 * `harness.yaml` declares, preferring `origin/<branch>`. Exit codes:
 *
 *   0  no added comment outside the keep-list
 *   1  at least one, each named as `path:line`
 *   2  the range could not be resolved, so nothing was checked
 *   3  could not run (stderr only)
 *   64 usage (stderr only)
 */
"use strict";

const FIXES =
  "If it says what the code does, rename or extract until the code says it. " +
  "If it defends a workaround, fix the cause. " +
  "If it tells how the code came to be, move it to the commit body. " +
  "If something outside the repo forces the behaviour, keep it and start it with `external:`.";

const C_LIKE = { line: "//", block: true, quotes: { "'": false, '"': false, "`": true } };

const SYNTAX = {
  js: C_LIKE, mjs: C_LIKE, cjs: C_LIKE, jsx: C_LIKE,
  ts: C_LIKE, tsx: C_LIKE, mts: C_LIKE, cts: C_LIKE,
  rs: { line: "//", block: true, quotes: { '"': true }, rust: true },
  py: { hash: "any", triple: true, quotes: { "'": false, '"': false }, cookie: true },
  pyi: { hash: "any", triple: true, quotes: { "'": false, '"': false }, cookie: true },
  toml: { hash: "any", triple: true, quotes: { "'": false, '"': false }, rawSingle: true },
  sh: { hash: "word", quotes: { "'": true, '"': true }, heredoc: true, rawSingle: true },
  bash: { hash: "word", quotes: { "'": true, '"': true }, heredoc: true, rawSingle: true },
  yml: { hash: "space", quotes: { "'": false, '"': false }, yaml: true },
  yaml: { hash: "space", quotes: { "'": false, '"': false }, yaml: true },
};

const DIRECTIVE = new RegExp(
  "^(eslint(-disable|-enable|-env|\\s)|@ts-(ignore|expect-error|nocheck|check)|" +
  "prettier-ignore|biome-ignore|deno-lint-ignore|oxlint-disable|(istanbul|c8|v8) ignore|" +
  "@jsx|@vite-ignore|webpack[A-Z]|[#@] sourceMappingURL=|<reference|<amd-|[Nn][Oo][Qq][Aa]|" +
  "type:\\s*ignore|pyright:|mypy:|pragma:|fmt:\\s*(off|on|skip)|isort:|pylint:|ruff:|nosec|" +
  "shellcheck\\s|yaml-language-server:|yamllint\\s|size:)"
);

const LICENCE = /SPDX-License-Identifier:|\bcopyright\b|@license|@preserve/i;

/**
 * The comment syntax for `file`, by extension, or null where none is mapped.
 *
 * @param {string} file
 * @returns {object|null}
 */
function syntaxFor(file) {
  const match = /\.([A-Za-z0-9]+)$/.exec(String(file));
  return match && Object.prototype.hasOwnProperty.call(SYNTAX, match[1].toLowerCase())
    ? SYNTAX[match[1].toLowerCase()]
    : null;
}

/**
 * Every comment in `text`, in order, as `{ start, opener, offset, own, block, parts }`.
 *
 * `parts` holds `{ line, raw }` for each physical line the comment covers.
 *
 * @param {string} text
 * @param {object} syn
 * @returns {object[]}
 */
function scan(text, syn) {
  const comments = [];
  const n = text.length;
  let i = 0;
  let line = 1;
  let atLineStart = true;
  let indent = 0;
  let heredocs = [];
  let scalarIndent = -1;

  const skipLinesWhile = (keep) => {
    while (i < n) {
      const end = text.indexOf("\n", i);
      const stop = end === -1 ? n : end;
      if (!keep(text.slice(i, stop))) return;
      i = end === -1 ? n : end + 1;
      line += end === -1 ? 0 : 1;
    }
  };

  const newline = () => {
    i++;
    line++;
    atLineStart = true;
    indent = 0;
    for (const doc of heredocs) {
      let open = true;
      skipLinesWhile((row) => {
        if (!open) return false;
        if ((doc.dash ? row.replace(/^\t+/, "") : row) === doc.word) open = false;
        return true;
      });
    }
    heredocs = [];
    if (scalarIndent >= 0) {
      const parent = scalarIndent;
      scalarIndent = -1;
      skipLinesWhile((row) => row.trim() === "" || /^ */.exec(row)[0].length > parent);
    }
  };

  const lineComment = (offset) => {
    const end = text.indexOf("\n", offset);
    const stop = end === -1 ? n : end;
    const raw = text.slice(offset, stop).replace(/\r$/, "");
    comments.push({ start: line, offset, own: atLineStart, block: false, opener: raw, parts: [{ line, raw }] });
    i = stop;
  };

  const blockComment = (offset) => {
    const close = text.indexOf("*/", offset + 2);
    const stop = close === -1 ? n : close + 2;
    const body = text.slice(offset, stop);
    const parts = body.split("\n").map((raw, k) => ({ line: line + k, raw: raw.replace(/\r$/, "") }));
    comments.push({ start: line, offset, own: atLineStart, block: true, opener: body, parts });
    line += parts.length - 1;
    i = stop;
    atLineStart = false;
  };

  const string = (quote, multi) => {
    i += quote.length;
    while (i < n) {
      const ch = text[i];
      if (text.startsWith(quote, i)) { i += quote.length; return; }
      if (ch === "\\" && !(syn.rawSingle && quote[0] === "'")) { if (text[i + 1] === "\n") line++; i += 2; continue; }
      if (ch === "\n") { if (!multi) return; line++; }
      i++;
    }
  };

  while (i < n) {
    const ch = text[i];
    if (ch === "\n") { newline(); continue; }
    if (atLineStart && (ch === " " || ch === "\t" || ch === "\r")) { if (ch === " ") indent++; i++; continue; }
    const prev = i > 0 ? text[i - 1] : "\n";
    if (syn.line && text.startsWith(syn.line, i)) { lineComment(i); continue; }
    if (syn.block && text.startsWith("/*", i)) { blockComment(i); continue; }
    if (syn.hash && ch === "#") {
      const ok = syn.hash === "any" ||
        (syn.hash === "word" && /[\s;|&()]/.test(prev)) ||
        (syn.hash === "space" && /\s/.test(prev));
      if (ok) { lineComment(i); continue; }
    }
    if (syn.triple && (text.startsWith('"""', i) || text.startsWith("'''", i))) {
      atLineStart = false;
      string(text.slice(i, i + 3), true);
      continue;
    }
    if (Object.prototype.hasOwnProperty.call(syn.quotes, ch) && (!syn.yaml || /[\s:[{,-]/.test(prev))) {
      atLineStart = false;
      string(ch, syn.quotes[ch]);
      continue;
    }
    if (syn.heredoc && text.startsWith("<<", i) && text[i + 2] !== "<") {
      const doc = /^<<(-?)[ \t]*(['"]?)([A-Za-z_][A-Za-z0-9_]*)\2/.exec(text.slice(i, i + 200));
      if (doc) { heredocs.push({ dash: doc[1] === "-", word: doc[3] }); i += doc[0].length; atLineStart = false; continue; }
    }
    if (syn.yaml && (ch === "|" || ch === ">") && /[\s:-]/.test(prev)) {
      const rest = text.slice(i, text.indexOf("\n", i) === -1 ? n : text.indexOf("\n", i));
      if (/^[|>][-+0-9]*\s*(#.*)?$/.test(rest)) scalarIndent = indent;
    }
    if (ch === "\\" && !syn.hash) { i += 2; atLineStart = false; continue; }
    atLineStart = false;
    i++;
  }
  return comments;
}

/**
 * The comment's text lines with their leaders stripped, empty ones dropped.
 *
 * @param {object} comment
 * @returns {{line: number, text: string}[]}
 */
function normalise(comment) {
  const out = [];
  comment.parts.forEach((part, k) => {
    let raw = part.raw;
    if (comment.block) {
      if (k === 0) raw = raw.replace(/^\/\*+!?/, "");
      if (k === comment.parts.length - 1) raw = raw.replace(/\*+\/\s*$/, "");
      raw = raw.replace(/^\s*\*(?!\/)/, "");
    } else {
      raw = raw.replace(/^(\/\/+|#+)!?/, "");
    }
    const text = raw.trim();
    if (text) out.push({ line: part.line, text });
  });
  return out;
}

/**
 * Join consecutive own-line line comments into one, leaving a shebang alone.
 *
 * @param {object[]} comments
 * @returns {object[]}
 */
function group(comments) {
  const out = [];
  for (const c of comments) {
    const last = out[out.length - 1];
    const joinable = (x) => !x.block && x.own && !(x.offset === 0 && x.opener.startsWith("#!"));
    if (last && joinable(last) && joinable(c) && c.start === last.parts[last.parts.length - 1].line + 1) {
      last.parts.push(...c.parts);
    } else {
      out.push({ ...c, parts: [...c.parts] });
    }
  }
  return out;
}

/**
 * Does the keep-list admit this comment.
 *
 * @param {object} comment
 * @param {{line: number, text: string}[]} lines
 * @param {object} syn
 * @returns {boolean}
 */
function kept(comment, lines, syn) {
  const opener = comment.opener;
  if (comment.offset === 0 && opener.startsWith("#!")) return true;
  if (syn.cookie && comment.start <= 2 && /coding[:=]\s*[-\w.]+/.test(opener)) return true;
  if (lines.length && lines[0].text.startsWith("external:")) return true;
  if (lines.some((l) => DIRECTIVE.test(l.text))) return true;
  if (LICENCE.test(lines.map((l) => l.text).join("\n")) || opener.startsWith("/*!")) return true;
  if (comment.block && opener.startsWith("/**") && !opener.startsWith("/**/")) return true;
  if (syn.rust && !comment.block && /^\/\/(\/(?!\/)|!)/.test(opener)) return true;
  return false;
}

/**
 * The comments `after` adds to `before` outside the keep-list.
 *
 * @param {string} file the path, read only for its extension
 * @param {string|null|undefined} before
 * @param {string} after
 * @returns {{line: number, text: string}[]|null} null where no syntax is mapped
 */
function addedComments(file, before, after) {
  const syn = syntaxFor(file);
  if (!syn) return null;
  const seen = new Map();
  for (const c of group(scan(String(before || ""), syn))) {
    for (const l of normalise(c)) seen.set(l.text, (seen.get(l.text) || 0) + 1);
  }
  const found = [];
  for (const c of group(scan(String(after || ""), syn))) {
    const lines = normalise(c);
    let first = -1;
    lines.forEach((l, k) => {
      const count = seen.get(l.text) || 0;
      if (count > 0) seen.set(l.text, count - 1);
      else if (first < 0) first = k;
    });
    if (first < 0 || kept(c, lines, syn)) continue;
    found.push({ line: first === 0 ? c.start : lines[first].line, text: lines[0].text.slice(0, 100) });
  }
  return found;
}

/**
 * Run git in `cwd`, returning `{ status, stdout }` and never throwing.
 *
 * @param {string} cwd
 * @param {string[]} args
 * @returns {{status: number|null, stdout: string}}
 */
function git(cwd, args) {
  const result = require("child_process").spawnSync("git", args, {
    cwd, encoding: "utf8", maxBuffer: 64 * 1024 * 1024,
  });
  return { status: result.error ? null : result.status, stdout: result.stdout || "" };
}

/**
 * The gate: check the range, print what it compared and what it found.
 *
 * @param {string[]} argv
 * @returns {number} the exit code
 */
function main(argv) {
  const path = require("path");
  let repo = process.cwd();
  let base = null;
  let pathspecs = [];
  for (let k = 0; k < argv.length; k++) {
    const arg = argv[k];
    if (arg === "--") { pathspecs = argv.slice(k + 1); break; }
    if ((arg === "--repo" || arg === "--base") && k + 1 < argv.length) {
      if (arg === "--repo") repo = argv[++k];
      else base = argv[++k];
      continue;
    }
    process.stderr.write(`comment-check: usage: comment-check.js [--repo <dir>] [--base <ref>] [-- <pathspec>...]\n`);
    return 64;
  }
  const stop = (reason) => {
    process.stdout.write(`comment-check: could not resolve the range, nothing was checked: ${reason}\n`);
    return 2;
  };
  const top = git(repo, ["rev-parse", "--show-toplevel"]);
  if (top.status !== 0) return stop(`${repo} is not inside a git work tree`);
  const root = top.stdout.trim();
  const head = git(root, ["rev-parse", "--verify", "-q", "HEAD^{commit}"]);
  if (head.status !== 0) return stop("HEAD names no commit");
  let ref = base;
  if (ref === null) {
    const unreadable = [];
    const config = require(path.join(__dirname, "harness-config.js"));
    const integration = config.declaredBranches(root, (source) => unreadable.push(source)).integration;
    if (unreadable.length) return stop(`could not read the branch declaration in ${unreadable.join(", ")}`);
    if (!integration) return stop("harness.yaml declares no branches.integration; declare it or pass --base");
    ref = [`origin/${integration}`, integration].find(
      (r) => git(root, ["rev-parse", "--verify", "-q", `${r}^{commit}`]).status === 0
    );
    if (!ref) return stop(`neither origin/${integration} nor ${integration} resolves; fetch it or pass --base`);
  }
  const baseSha = git(root, ["rev-parse", "--verify", "-q", `${ref}^{commit}`]);
  if (baseSha.status !== 0) return stop(`${ref} names no commit`);
  const mb = git(root, ["merge-base", baseSha.stdout.trim(), head.stdout.trim()]);
  if (mb.status !== 0) return stop(`${ref} and HEAD share no merge base`);
  const mergeBase = mb.stdout.trim();
  process.stdout.write(
    `comment-check: HEAD ${head.stdout.trim().slice(0, 12)} against ${ref}, merge base ${mergeBase.slice(0, 12)}\n`
  );
  const diff = git(root, ["diff", "--name-status", "-z", "-M", mergeBase, "HEAD", "--", ...pathspecs]);
  if (diff.status !== 0) return stop("git diff over the range failed");
  const fields = diff.stdout.split("\0").filter((f, k, all) => k < all.length - 1 || f);
  const findings = [];
  const unchecked = new Set();
  let changed = 0;
  let checked = 0;
  const blob = (rev, file) => {
    const shown = git(root, ["cat-file", "blob", `${rev}:${file}`]);
    return shown.status === 0 && !shown.stdout.includes("\0") ? shown.stdout : null;
  };
  for (let k = 0; k < fields.length; k++) {
    const status = fields[k];
    const oldPath = status[0] === "R" || status[0] === "C" ? fields[++k] : null;
    const file = fields[++k];
    if (status[0] === "D") continue;
    changed++;
    if (!syntaxFor(file)) { unchecked.add(path.extname(file) || path.basename(file)); continue; }
    const after = blob("HEAD", file);
    if (after === null) continue;
    const before = status[0] === "A" ? "" : blob(mergeBase, oldPath || file) || "";
    checked++;
    for (const f of addedComments(file, before, after)) findings.push(`${file}:${f.line}: ${f.text}`);
  }
  process.stdout.write(
    `comment-check: ${changed} files changed, ${checked} checked, ${changed - checked} not checked` +
    (unchecked.size ? ` (no comment syntax for ${[...unchecked].sort().join(", ")})` : "") + "\n"
  );
  for (const f of findings) process.stdout.write(`${f}\n`);
  if (!findings.length) {
    process.stdout.write("comment-check: no added comment outside the keep-list.\n");
    return 0;
  }
  process.stdout.write(`comment-check: ${findings.length} added comment(s) outside the keep-list. ${FIXES}\n`);
  return 1;
}

module.exports = { addedComments, FIXES };

if (require.main === module) {
  try {
    process.exitCode = main(process.argv.slice(2));
  } catch (err) {
    process.stderr.write(`comment-check: could not run: ${err && err.message ? err.message : err}\n`);
    process.exitCode = 3;
  }
}

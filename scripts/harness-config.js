"use strict";
//
// The one reader of a repo's Harness configuration.
//
// Every hook and script that reads the configuration reads it here, because
// each copy of a parser is a place for a bug only that copy has, and copies held
// *equivalent* to each other can be wrong identically, which no comparison
// between them sees. One reader is what removes the class; equivalence cannot.
// The class is specific: a flow mapping read as nothing, a comma inside a quoted
// value cutting the value in half, a comment after a key skipping the block
// beneath it, and a quote-tracking stripper turning an unpaired quote into an
// executable fragment. Each is handled below where it would arise.
//
// **Why it lives in ``scripts/`` and not ``hooks/lib/``.** The reason is
// ``hooks/``: ``test_hooks_fail_open_is_loud`` and ``test_hooks_module_type``
// scan ``hooks/*.js`` non-recursively **as hooks**, so a library sitting there
// is either read as a hook and fails those guards, or forces an exemption into
// both. This module is not in that directory, so their meaning is unchanged. Its
// consumers span two directories either way — ``scripts/`` siblings require it
// as ``./harness-config.js`` and the hooks as ``../scripts/harness-config.js`` —
// so wherever it sits one side reaches across. ``scripts/`` is where that costs
// nothing.
//
// A shared module's own load failure would disarm every hook that requires it
// at once, and no hook may degrade to silence pretending to be a pass. So
// ``test-lock-guard.js``, the one refusing hook, requires this module inside a
// ``try`` and a load failure degrades it to an inactive lock; the push guard is
// advisory and degrades to its conservative fallback set, which over-warns.
//
// No dependencies, by constraint: hooks run from a plugin cache with no install
// step. This is a small reader of a small, declared configuration map, not a
// YAML implementation — every spelling it cannot read is reported rather than
// half-parsed, because a silently mis-derived branch name is a push the guard
// does not stop.

const fs = require("node:fs");
const path = require("node:path");

//: The configuration sources, in precedence order. ``harness.yaml`` is where a
//: repo declares its configuration; the three markdown spines are read behind
//: it because a consuming repo that has not migrated still declares it there,
//: and its hooks must keep working.
//:
//: **One rule walks this list.** :func:`readMap` searches on until a source
//: *declares* the key, because a missing ``branches:`` block falls back to a
//: conservative set and a repo mid-migration has its declaration in a later
//: file. Nothing here stops at the first source that merely exists.
const SOURCES = ["harness.yaml", "AGENTS.md", "CLAUDE.md", "CONTEXT.md"];

//: The two quote characters, written as escapes rather than as themselves. The
//: repo's source scanners blank string-literal contents to count delimiters, and
//: a lone quote inside a pattern throws their offsets off.
const DOUBLE = "\x22";
const SINGLE = "\x27";

//: One ``key: value`` pair. Matched against the ``\r``-stripped raw line: a
//: trailing ``(.*)$`` cannot cross a ``\r``, because JavaScript counts it as a
//: line terminator, so a CRLF spine would lose its whole block.
//: A key may carry dots. ``queue.projects.<name>.wip_limit`` is the path the
//: spine names for a per-project override, and this reader is flat by design —
//: a genuinely nested block is refused whole rather than half-read — so the path
//: is spelled as one key. A dot changes how no dotless line parses.
const PAIR = /^\s*([A-Za-z_][A-Za-z0-9_.-]*)\s*:\s*(.*)$/;

//: A key opening a block at the top level of the configuration map. Anchored at
//: column 0: an indented ``commands:`` is an example inside prose or a nested
//: mapping, and reading one would let a document's illustration decide what a
//: run treats as the repository's declaration.
function topLevelKey(name) {
  return new RegExp(`^${name}\\s*:(.*)$`);
}

//: A one-line yaml **flow mapping**. The body excludes braces, so only a flat
//: mapping is accepted: a nested one is left to the unreadable notice rather
//: than half-parsed, and a flow *sequence* declares no keys to begin with.
function flowMapping(name) {
  return new RegExp(`^${name}\\s*:\\s*\\{([^{}]*)\\}\\s*(?:#.*)?$`);
}

//: One pair inside a flow-mapping body, scanned rather than split. Cutting the
//: body on every comma is wrong for a comma inside a quoted value:
//: ``{release: "has,comma"}`` would yield the fragment ``"has`` — a name no
//: branch can have — and drop the name actually declared. The value
//: alternation tries both quoted forms before the bare one, so a quoted value is
//: taken whole and only an unquoted value stops at a comma.
const FLOW_PAIR = /\s*([A-Za-z_][A-Za-z0-9_.-]*)\s*:\s*(\x22[^\x22]*\x22|\x27[^\x27]*\x27|[^,]*)\s*/y;

//: The yaml indicators that make a value something other than the plain or
//: quoted scalar this reader understands: block and folded scalars, an anchor,
//: an alias, a flow mapping, a flow sequence. Refused rather than returned — a
//: line reader hands back the indicator itself, and a silent mis-derivation is
//: worse than a loud refusal.
const INDICATOR = /^[|>&*{[]/;

/** Classify ``raw`` as a yaml scalar: ``{value, quoted, malformed}``.
 *
 * ``value`` keeps its quotes attached, so :data:`INDICATOR` reads the same
 * characters yaml would.
 *
 * **Quoting is recognised only where yaml recognises it — at the first character
 * of the value**. A reader that tracks quote state anywhere fails twice at
 * once: ``verify: echo it's fine # x`` is a legal plain scalar whose apostrophe
 * is ordinary text, and such a reader never cuts the comment; and
 * ``verify: "a" && "b"`` has even parity, so stripping "one surrounding pair"
 * deletes two quotes that never delimited the whole value, leaving a fragment
 * ``sh`` re-tokenises into a different command.
 *
 * **In a plain scalar a ``#`` opens a comment only when whitespace precedes it**,
 * which is what yaml says. The two hook readers this module replaces cut at
 * ``indexOf("#")`` instead, so ``integration: dev#1`` declared a branch named
 * ``dev#1`` and they read ``dev`` — a branch the push guard then does not
 * protect. In a quoted scalar the ``#`` is inside the quotes and is data.
 */
function withoutComment(raw) {
  const text = String(raw).trim();
  const opener = text[0];
  if (opener !== DOUBLE && opener !== SINGLE) {
    for (let i = 0; i < text.length; i += 1) {
      if (text[i] === "#" && (i === 0 || /\s/.test(text[i - 1]))) {
        return { value: text.slice(0, i).trim(), quoted: false, malformed: false };
      }
    }
    return { value: text, quoted: false, malformed: false };
  }
  const close = text.indexOf(opener, 1);
  if (close === -1) return { value: text, quoted: true, malformed: true };
  const rest = text.slice(close + 1);
  // Only whitespace, or whitespace and a comment, may follow the closing quote.
  if (rest.trim() !== "" && !/^\s+#/.test(rest)) {
    return { value: text, quoted: true, malformed: true };
  }
  return { value: text.slice(0, close + 1), quoted: true, malformed: false };
}

/** ``value`` with its enclosing quote pair removed.
 *
 * Applied **only** to a value :func:`withoutComment` classified as one whole
 * enclosing quoted scalar. Its own first/last test is belt and braces: on a
 * value that merely begins and ends with a quote without being delimited by one
 * — ``"a" && "b"`` — that test is true and the result is a fragment.
 */
function unquote(value) {
  const first = value[0];
  const last = value[value.length - 1];
  if (value.length >= 2 && (first === DOUBLE || first === SINGLE) && last === first) {
    return value.slice(1, -1);
  }
  return value;
}

/** The plain string a scalar declares, or ``null`` when it declares none this
 * reader will hand back: empty, malformed quoting, or a yaml indicator. */
function plainScalar(raw) {
  const scalar = withoutComment(raw);
  if (scalar.malformed) return null;
  if (scalar.value === "" || INDICATOR.test(scalar.value)) return null;
  return (scalar.quoted ? unquote(scalar.value) : scalar.value) || null;
}

/** The yaml a source declares.
 *
 * A ``.yaml``/``.yml`` source is yaml throughout. A markdown spine declares its
 * configuration inside a fenced ``yaml`` block, and **only** the fenced blocks
 * are read: the three parsers this module replaces scanned the whole file, so a
 * ``branches:`` line in a prose example could decide the protected set. Every
 * spine the guidance has ever written fences the block, so nothing real loses a
 * declaration by this.
 *
 * A spine that declares a key **outside** any fence is the case that would go
 * silent: the extraction is empty, so the caller falls back with nothing on
 * stderr — a silent miss, the exact harm the unreadable notice exists to
 * prevent.
 * :func:`unfencedDeclaration` is what stops that, and :func:`readMap` reports
 * through it. The narrowing is still right; it just has to be audible.
 */
function configText(source, text) {
  if (/\.ya?ml$/i.test(source)) return text;
  const blocks = [];
  let open = false;
  for (const raw of text.split("\n")) {
    const line = raw.replace(/\r$/, "");
    if (/^\s*```/.test(line)) {
      // The opening fence names the language; the closing fence names nothing.
      open = open ? false : /^\s*```\s*ya?ml\s*$/i.test(line);
      continue;
    }
    if (open) blocks.push(line);
  }
  return blocks.join("\n");
}

/** True when ``text`` declares ``name`` at the top level somewhere the fenced
 * extraction did not reach — a markdown source whose configuration is outside any
 * ``yaml`` fence. Read from the **raw** text, and asked only when the fenced
 * extraction found nothing, so it can never widen what is parsed: its whole job
 * is to tell a silent miss from an honest absence.
 */
function unfencedDeclaration(text, name) {
  const KEY = topLevelKey(name);
  const FLOW = flowMapping(name);
  return text
    .split("\n")
    .some((raw) => {
      const line = raw.replace(/\r$/, "");
      return KEY.test(line) || FLOW.test(line.trim());
    });
}

/** Every top-level mapping declared under ``name``, as ``{key: value}``.
 *
 * Both legal spellings are read — the indented block and the one-line flow
 * mapping — and a quoted value in either is taken whole. Any
 * spelling this reader cannot read yields ``null``, never a partial map: a
 * half-read ``branches:`` block is a branch the push guard silently stops
 * protecting.
 *
 * The **first** declaration wins, matching the block arm's own stop at the end
 * of the first block it finds. :func:`declaredVerify` deliberately does not
 * share that rule; see its own docstring.
 */
function blockMap(text, name) {
  const KEY = topLevelKey(name);
  const FLOW = flowMapping(name);
  const found = {};
  let declares = false;
  let entryIndent = -1;
  let inBlock = false;
  for (const raw of text.split("\n")) {
    const line = raw.replace(/\r$/, "");
    // Tabs are expanded for the indentation measurement **only**. Expanding
    // across the whole line would rewrite a tab inside a declared value into two
    // spaces before the value is read, so a command the spine does not declare
    // would run.
    const tabsExpanded = line.replace(/\t/g, "  ");
    const lead = tabsExpanded.length - tabsExpanded.trimStart().length;
    const trimmed = line.trim();
    if (!inBlock) {
      const flow = FLOW.exec(trimmed);
      if (flow) {
        declares = true;
        return readFlowBody(flow[1]);
      }
      const key = KEY.exec(line);
      if (key === null) continue;
      declares = true;
      // A block opens when the key carries no value — asked through
      // :func:`withoutComment`, so the helper that decides comments on values
      // decides them in this position too. Requiring a literally empty key would
      // make ``branches:   # a comment`` skip the mapping beneath it.
      if (withoutComment(key[1]).value !== "") return null;
      inBlock = true;
      continue;
    }
    if (trimmed === "" || trimmed.startsWith("#")) continue;
    if (lead === 0) break; // back at the top level: the block ended
    if (entryIndent === -1) entryIndent = lead;
    if (lead !== entryIndent) return null;
    const pair = PAIR.exec(line);
    if (pair === null) return null;
    const value = plainScalar(pair[2]);
    if (value === null || Object.hasOwn(found, pair[1])) return null;
    found[pair[1]] = value;
  }
  if (!declares) return {};
  return Object.keys(found).length ? found : null;
}

/** The pairs inside a flow-mapping body, or ``null`` if any of it is unreadable. */
function readFlowBody(body) {
  const found = {};
  let cursor = 0;
  while (cursor < body.length) {
    FLOW_PAIR.lastIndex = cursor;
    const match = FLOW_PAIR.exec(body);
    if (match === null || match.index !== cursor) return null;
    const value = plainScalar(match[2]);
    if (value === null || Object.hasOwn(found, match[1])) return null;
    found[match[1]] = value;
    cursor = FLOW_PAIR.lastIndex;
    if (cursor === body.length) break;
    if (body[cursor] !== ",") return null;
    cursor += 1;
    if (cursor === body.length) return null; // a trailing comma declares nothing
  }
  return Object.keys(found).length ? found : null;
}

/** Every configuration source present under ``top``, in precedence order, as
 * ``{source, text}``. ``text`` is ``null`` for a source that exists but cannot be
 * read — a distinction both callers depend on and neither may skip past.
 * ``names`` narrows the search for a block that only ``harness.yaml`` may
 * declare; it defaults to every source. */
function configSources(top, names = SOURCES) {
  const present = [];
  for (const name of names) {
    const source = path.join(top, name);
    try {
      // ``lstatSync`` distinguishes a missing source from a dangling link. A
      // link is still a declaration path, so treating it as missing would let an
      // unreadable ``harness.yaml`` select a stale spine instead.
      fs.lstatSync(source);
    } catch (err) {
      if (err && err.code === "ENOENT") continue;
      present.push({ source, text: null, raw: null });
      continue;
    }
    try {
      const raw = fs.readFileSync(source, "utf8");
      present.push({ source, text: configText(name, raw), raw });
    } catch (err) {
      void err;
      present.push({ source, text: null, raw: null });
    }
  }
  return present;
}

/** Read one top-level mapping out of the repo at ``top``.
 *
 * **The sources are searched, and the first that declares ``name`` answers.** A
 * source that is readable and simply carries no such block is not an answer of
 * "nothing" — a repo mid-migration has its spine and its ``CONTEXT.md`` side by
 * side, and the block is in one of them. The rule is the failure economics, not
 * an oversight: a missing ``branches:`` block falls back to a conservative set
 * that over-protects, which is cheap.
 *
 * A source that exists but cannot be read, or that declares ``name`` in a
 * spelling this reader cannot parse, is **reported and stepped over** — the
 * shipped behaviour of the two parsers this replaces, kept deliberately. Nothing
 * is silent about it, because the notice names every such file, and the repo
 * whose spine is broken but whose ``CONTEXT.md`` still declares its real
 * integration branch keeps that branch protected rather than falling back to a
 * set that does not contain it.
 *
 * ``onUnreadable`` is called once with that source's path. Reporting is the
 * point of having it: without the notice, a declaration the parser could not
 * read is indistinguishable from one that agrees with the fallback. Each
 * caller passes its own reporter so it keeps its own stderr tag.
 *
 * ``names`` is :func:`configSources`'s narrowing, passed through.
 */
function readMap(top, name, onUnreadable, names = SOURCES) {
  for (const selected of configSources(top, names)) {
    if (selected.text === null) {
      if (onUnreadable) onUnreadable(selected.source);
      continue;
    }
    const map = blockMap(selected.text, name);
    if (map === null) {
      if (onUnreadable) onUnreadable(selected.source);
      continue;
    }
    if (Object.keys(map).length) return map;
    // Nothing was found. That is ordinary for a source carrying no such block —
    // and a silent miss for one that declares it outside a fence, which is the
    // one case the fenced narrowing can hide.
    if (selected.raw !== null && unfencedDeclaration(selected.raw, name)) {
      if (onUnreadable) onUnreadable(selected.source);
    }
  }
  return {};
}

/** The ``branches:`` map the repo at ``top`` declares — the branch roles. */
function declaredBranches(top, onUnreadable) {
  return readMap(top, "branches", onUnreadable);
}

/** The ``paths:`` map the repo at ``top`` declares — the tree's named directories.
 *
 * Read by ``hooks/test-lock-guard.js`` for ``paths.tests`` and the optional
 * ``paths.test_files``, which together are the only thing that tells the test
 * lock which files it governs. Guessing that set instead would make the hook a
 * false-deny factory, so an undeclared ``paths:`` leaves the lock inactive
 * rather than protecting a directory nobody named. Both are plain scalars here:
 * a repo declaring more than one root separates them with commas, because a
 * yaml sequence is a spelling this reader refuses and it takes the whole
 * ``paths:`` map down with it.
 */
function declaredPaths(top, onUnreadable) {
  return readMap(top, "paths", onUnreadable);
}

/** The ``cadence:`` map the repo at ``top`` declares, every key raw.
 *
 * Read by ``scripts/landing-window.js`` as the landing train's timetable,
 * which validates ``timezone``,
 * ``anchor`` and ``pitch`` and ignores any other key; this returns strings and
 * judges none of them. **It reads
 * ``harness.yaml`` alone.** The markdown spines are read behind it only for
 * repos that have not migrated, and no such repo has ever declared a cadence,
 * while a fenced ``yaml`` block in a spine *is* configuration to this reader: a
 * spine showing a ``cadence:`` example would otherwise become the cadence of
 * every consumer that declares none.
 */
function declaredCadence(top, onUnreadable) {
  return readMap(top, "cadence", onUnreadable, ["harness.yaml"]);
}

/** The ``loop:`` map the repo at ``top`` declares, every key raw.
 *
 * Read by ``scripts/claim.js`` for ``cord_claim_minutes``, the age past which a
 * ticket claim is stale; that script judges the value, and this returns strings.
 */
function declaredLoop(top, onUnreadable) {
  return readMap(top, "loop", onUnreadable);
}

/** The ``tracker:`` scalar and the maps a queue read addresses it by.
 *
 * Read by ``scripts/queue-read.js``, which reads the queue only from the
 * backend ``tracker:`` names, at the address ``github:`` gives or, for Linear,
 * through the team and env file the other two maps declare. **It reads
 * ``harness.yaml`` alone**, as :func:`declaredCadence` does: a spine's fenced
 * example would otherwise name the backend of every consumer that declares none.
 *
 * Returns ``{tracker, github, tracker_address, env}``. ``tracker`` is the plain
 * scalar, or ``null`` where none is declared or the spelling cannot be read; the
 * second case calls ``onUnreadable``, because an unread backend must not look
 * like an undeclared one. Each of the three maps is :func:`readMap`'s answer,
 * ``{}`` where nothing is declared: ``github`` addresses a GitHub tracker, and
 * ``tracker_address`` (its ``team``) and ``env`` (its ``file``) are what a Linear
 * read needs.
 */
function declaredTracker(top, onUnreadable) {
  const KEY = topLevelKey("tracker");
  let tracker = null;
  for (const selected of configSources(top, ["harness.yaml"])) {
    if (selected.text === null) {
      if (onUnreadable) onUnreadable(selected.source);
      continue;
    }
    const line = selected.text.split("\n").map((raw) => raw.replace(/\r$/, "")).find((raw) => KEY.test(raw));
    if (line === undefined) continue;
    tracker = plainScalar(KEY.exec(line)[1]);
    if (tracker === null && onUnreadable) onUnreadable(selected.source);
  }
  const only = ["harness.yaml"];
  return {
    tracker,
    github: readMap(top, "github", onUnreadable, only),
    tracker_address: readMap(top, "tracker_address", onUnreadable, only),
    env: readMap(top, "env", onUnreadable, only),
  };
}

/**
 * The public surface is five readers, each with a runtime caller.
 * `declaredBranches` serves the push-target advisory and `plugin-version.js`;
 * `declaredPaths` serves the test lock; `declaredCadence` serves
 * `landing-window.js`; `declaredLoop` serves `claim.js`; `declaredTracker` serves `queue-read.js`. Nothing else is
 * exported: an export with neither a caller nor a contract is a maintenance
 * obligation for nobody.
 *
 * **Narrow, not loose.** Each is read by a guard deciding something, so every
 * spelling this reader cannot parse is reported whole rather than half-read.
 */
module.exports = {
  declaredBranches,
  declaredPaths,
  declaredCadence,
  declaredLoop,
  declaredTracker,
};

/** The role keys a release-hop word may name: the canonical branch roles. */
const ROLE_KEYS = new Set(["integration", "staging", "release"]);

const USAGE = "usage: harness-config.js [--repo <dir>] branch <word>";

/** The command line: ``harness-config.js [--repo <dir>] branch <word>``.
 *
 * Prints the ref ``word`` names in the repo at ``--repo`` (default: the working
 * directory) on one line. A canonical role key the repo declares under
 * ``branches:`` names that branch; any other word names itself, including a
 * canonical key the repo does not declare and a non-canonical key it does.
 *
 * Exit codes:
 *
 *   0  answered
 *   2  refusal: ``--repo`` is not a directory, or a configuration source is
 *      unreadable, so a role key cannot be told from a literal ref; nothing is
 *      printed on stdout, because the literal fallback would name the wrong branch
 *   3  could not run (stderr only)
 *   64 usage (stderr only)
 *
 * It runs only as the main module, so the hooks that ``require`` this file see
 * the three readers above and nothing else.
 */
function main(argv) {
  let repo = process.cwd();
  const words = [];
  for (let i = 0; i < argv.length; i += 1) {
    if (argv[i] !== "--repo") {
      words.push(argv[i]);
      continue;
    }
    if (i + 1 >= argv.length) {
      process.stderr.write(`harness-config: --repo needs a value\n${USAGE}\n`);
      return 64;
    }
    i += 1;
    repo = argv[i];
  }
  if (words.length !== 2 || words[0] !== "branch" || words[1] === "") {
    process.stderr.write(`${USAGE}\n`);
    return 64;
  }
  const top = path.resolve(repo);
  if (!fs.existsSync(top) || !fs.statSync(top).isDirectory()) {
    process.stderr.write(`harness-config: ${top} is not a directory\n`);
    return 2;
  }
  const unreadable = [];
  const branches = declaredBranches(top, (source) => unreadable.push(source));
  if (unreadable.length) {
    process.stderr.write(
      `harness-config: could not read the branch roles in ${unreadable.join(", ")}, ` +
        "so a role key cannot be told from a literal ref\n",
    );
    return 2;
  }
  const word = words[1];
  const ref = ROLE_KEYS.has(word) && Object.hasOwn(branches, word) ? branches[word] : word;
  process.stdout.write(`${ref}\n`);
  return 0;
}

if (require.main === module) {
  try {
    process.exitCode = main(process.argv.slice(2));
  } catch (err) {
    process.stderr.write(`harness-config: could not run: ${err && err.stack ? err.stack : err}\n`);
    process.exitCode = 3;
  }
}

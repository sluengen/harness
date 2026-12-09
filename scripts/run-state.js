#!/usr/bin/env node
/**
 * The one writer of `.harness/run.json`, the state a build keeps about itself.
 *
 * `skills/build/references/run-state.md` gives each field its meaning and spells
 * the stage vocabulary once; this file makes every write valid by construction,
 * so no run rewrites the object by hand and drifts from that table.
 *
 * Usage:
 *
 *     run-state.js set <key>=<value> ... [--repo <dir>]
 *
 * The file is `<checkout root>/.harness/run.json`, the checkout root being the
 * one `git rev-parse --show-toplevel` names for `--repo` (default: the working
 * directory), which is where the test-lock hook looks for it. `set` reads the
 * file if it is there, applies each pair, stamps `updated_at`, and writes the
 * whole object back atomically, carrying through every key it does not know.
 * A file made from nothing starts at the supported `version`.
 *
 * The keys `set` accepts are the fields the *Fields* table in `run-state.md`
 * names, read at each run, so a field added to the table needs no edit here and
 * a misspelt `tests_locked` is refused rather than left silently unlocked.
 * `updated_at` is the script's to stamp.
 *
 * The fields the run declares about itself are typed and checked: `version` the
 * supported version, `ticket` a string or `null`, `lane` `fix` `change` or
 * `feature`, `stage` a name in the vocabulary, `tests_locked` `true` or
 * `false`, `base_commit` a hex oid, and `engine` `claude` or `codex`. Every
 * other field is written as given: `null`, `true`, `false` and a short whole
 * number take their JSON type, and anything else stays text. The script never
 * judges those values, because a shipped executable reads what the run is,
 * never what a review or a gate decided (`specs/architecture-principles.md`).
 *
 * Both the file already there and the result must be valid: an object, at the
 * supported version, with every checked field well typed. Anything else is
 * refused and the file is left as it was; `run-state.md` says what a run does
 * then.
 *
 * The supported version is the test-lock hook's own constant, and the stage
 * vocabulary and field names are read from `run-state.md`, so none of them has
 * a second copy here. A vocabulary that cannot be read stops the script; it
 * never guesses.
 *
 * On success the written object is printed on stdout as one JSON line.
 *
 * Exit codes:
 *
 *   0  written             the object, as JSON
 *   2  refusal             `{"status":"invalid","reason":...}` on stdout
 *   3  could not run       stderr only: no checkout, or no readable vocabulary
 *   64 usage               stderr only
 *
 * Node standard library only, CommonJS, run from the plugin root and never
 * materialized into a consumer (`.claude/rules/scripts.md`).
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { spawnSync } = require("child_process");
const { SUPPORTED_VERSION } = require("../hooks/test-lock-guard.js");

const VOCABULARY = path.join(__dirname, "..", "skills", "build", "references", "run-state.md");
const OID = /^[0-9a-f]{4,64}$/;

class Usage extends Error {}
class Refusal extends Error {}
class CannotRun extends Error {}

/**
 * The stage names the fenced block under `## Stages` in `run-state.md` lists,
 * and the field names its `## Fields` table gives, one per row.
 */
function vocabulary(file = VOCABULARY) {
  let text;
  try {
    text = fs.readFileSync(file, "utf8");
  } catch (err) {
    throw new CannotRun(`cannot read the run-state vocabulary at ${file}: ${err.message}`);
  }
  const section = (heading) => text.split(new RegExp(`^## ${heading}[ \\t]*$`, "m"))[1]?.split(/^## /m)[0];
  const block = /^```[^\n]*\n([\s\S]*?)^```/m.exec(section("Stages") ?? "");
  const stages = block ? block[1].split(/[\s·]+/).filter(Boolean) : [];
  if (!stages.length || !stages.every((name) => /^[a-z_]+$/.test(name))) {
    throw new CannotRun(`no stage vocabulary under "## Stages" in ${file}`);
  }
  const names = Array.from((section("Fields") ?? "").matchAll(/^\| `([a-z_]+)` \|/gm), (m) => m[1]);
  if (!names.length) throw new CannotRun(`no field table under "## Fields" in ${file}`);
  return { stages, names };
}

function oneOf(values) {
  return (text) => {
    if (!values.includes(text)) throw new Refusal(`must be one of ${values.join(", ")}`);
    return text;
  };
}

function nullable(parse) {
  return (text) => (text === "null" ? null : parse(text));
}

function oid(text) {
  if (!OID.test(text)) throw new Refusal("must be a lower-case hex object id");
  return text;
}

function nonEmpty(text) {
  if (text === "") throw new Refusal("must not be empty");
  return text;
}

const LANES = ["fix", "change", "feature"];
const ENGINES = ["claude", "codex"];

/** A field written as given: JSON's literals and short whole numbers typed, the rest text. */
const AS_GIVEN = {
  parse: (text) => {
    if (text === "null") return null;
    if (text === "true" || text === "false") return text === "true";
    return /^(?:0|[1-9]\d{0,14})$/.test(text) ? Number(text) : text;
  },
  valid: () => true,
};

/**
 * Each field the table names: how its text becomes a value, and whether a value
 * already in the file is well typed. Only the run's own declarations are checked.
 */
function fields({ stages, names }) {
  const isOid = (value) => typeof value === "string" && OID.test(value);
  const checked = {
    version: {
      parse: (text) => {
        if (text !== String(SUPPORTED_VERSION)) throw new Refusal(`must be ${SUPPORTED_VERSION}`);
        return SUPPORTED_VERSION;
      },
      valid: (value) => value === SUPPORTED_VERSION,
    },
    ticket: {
      parse: nullable(nonEmpty),
      valid: (value) => value === null || (typeof value === "string" && value !== ""),
    },
    lane: { parse: oneOf(LANES), valid: (value) => LANES.includes(value) },
    stage: { parse: oneOf(stages), valid: (value) => stages.includes(value) },
    tests_locked: {
      parse: (text) => oneOf(["true", "false"])(text) === "true",
      valid: (value) => typeof value === "boolean",
    },
    base_commit: { parse: oid, valid: isOid },
    engine: { parse: oneOf(ENGINES), valid: (value) => ENGINES.includes(value) },
    updated_at: {
      parse: () => {
        throw new Refusal("is stamped by this script on every write");
      },
      valid: (value) => typeof value === "string",
    },
  };
  return Object.fromEntries(names.map((name) => [name, checked[name] ?? AS_GIVEN]));
}

function parse(argv) {
  const [command, ...rest] = argv;
  if (command !== "set") throw new Usage("the command must be set");
  const pairs = new Map();
  let repo;
  for (let i = 0; i < rest.length; i += 1) {
    const arg = rest[i];
    if (arg === "--repo") {
      if (rest[i + 1] === undefined) throw new Usage("--repo needs a value");
      if (repo !== undefined) throw new Usage("--repo given twice");
      repo = rest[(i += 1)];
      continue;
    }
    const match = /^([A-Za-z_][A-Za-z0-9_]*)=(.*)$/s.exec(arg);
    if (!match) throw new Usage(`expected key=value, got ${JSON.stringify(arg)}`);
    if (pairs.has(match[1])) throw new Usage(`${match[1]} given twice`);
    pairs.set(match[1], match[2]);
  }
  if (!pairs.size) throw new Usage("set needs at least one key=value");
  return { pairs, repo: path.resolve(repo ?? process.cwd()) };
}

/** The checkout root `dir` sits in, as git names it. */
function topLevel(dir) {
  const result = spawnSync("git", ["rev-parse", "--show-toplevel"], { cwd: dir, encoding: "utf8" });
  if (result.status !== 0 || !result.stdout.trim()) {
    throw new CannotRun(`${dir} is not inside a git checkout`);
  }
  return result.stdout.trim();
}

/** Why `state` is not a valid run state, or null when it is. */
function invalid(state, known) {
  if (!state || typeof state !== "object" || Array.isArray(state)) return "it is not a JSON object";
  if (state.version !== SUPPORTED_VERSION) {
    return `its version is ${JSON.stringify(state.version)}, and only ${SUPPORTED_VERSION} is supported`;
  }
  for (const [key, field] of Object.entries(known)) {
    if (Object.hasOwn(state, key) && !field.valid(state[key])) {
      return `its ${key} is ${JSON.stringify(state[key])}`;
    }
  }
  return null;
}

function read(file, known) {
  let raw;
  try {
    raw = fs.readFileSync(file, "utf8");
  } catch (err) {
    if (err.code === "ENOENT") return null;
    throw new CannotRun(`cannot read ${file}: ${err.message}`);
  }
  let state;
  try {
    state = JSON.parse(raw);
  } catch (err) {
    throw new Refusal(`the existing ${file} is malformed: it is not JSON (${err.message})`);
  }
  const why = invalid(state, known);
  if (why) throw new Refusal(`the existing ${file} is malformed: ${why}`);
  return state;
}

function stamp() {
  return new Date().toISOString().replace(/\.\d{3}Z$/, "Z");
}

function set(options) {
  const known = fields(vocabulary());
  const file = path.join(topLevel(options.repo), ".harness", "run.json");
  const updates = {};
  for (const [key, text] of options.pairs) {
    if (!Object.hasOwn(known, key)) throw new Refusal(`unknown key ${JSON.stringify(key)}`);
    try {
      updates[key] = known[key].parse(text);
    } catch (err) {
      if (err instanceof Refusal) throw new Refusal(`${key}=${JSON.stringify(text)}: ${key} ${err.message}`);
      throw err;
    }
  }
  const state = read(file, known) ?? { version: SUPPORTED_VERSION };
  Object.assign(state, updates, { updated_at: stamp() });
  const why = invalid(state, known);
  if (why) throw new Refusal(`the result would be invalid: ${why}`);
  const text = `${JSON.stringify(state, null, 2)}\n`;
  fs.mkdirSync(path.dirname(file), { recursive: true });
  const temporary = `${file}.${process.pid}.tmp`;
  try {
    fs.writeFileSync(temporary, text);
    fs.renameSync(temporary, file);
  } catch (err) {
    fs.rmSync(temporary, { force: true });
    throw new CannotRun(`cannot write ${file}: ${err.message}`);
  }
  return state;
}

function main(argv) {
  try {
    const state = set(parse(argv));
    process.stdout.write(`${JSON.stringify(state)}\n`);
    return 0;
  } catch (err) {
    if (err instanceof Refusal) {
      process.stdout.write(`${JSON.stringify({ status: "invalid", reason: err.message })}\n`);
      return 2;
    }
    if (err instanceof Usage) {
      process.stderr.write(`run-state: ${err.message}\n`);
      return 64;
    }
    const detail = err instanceof CannotRun ? err.message : err && err.stack ? err.stack : err;
    process.stderr.write(`run-state: could not run: ${detail}\n`);
    return 3;
  }
}

module.exports = { vocabulary };

if (require.main === module) {
  process.exitCode = main(process.argv.slice(2));
}

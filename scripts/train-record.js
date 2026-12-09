#!/usr/bin/env node
/**
 * The landing train's `ejected:` and `train:` records, written and read by one file.
 *
 * The train writes an `ejected: <cause>` comment on a ticket it ejects and a
 * `train: <departure> landed <n>, <why>` comment on a ticket it leaves parked,
 * and a later train reads both back. This file is the one definition of both
 * shapes; what each cause and each why means stays in
 * `skills/promote/references/train.md`.
 *
 * Usage:
 *
 *     train-record.js render --input <file>
 *     train-record.js read --comments <file> [--cause <cause>] [--landed <n> --why <why>]
 *
 * `render` takes one JSON decision and prints the record. An ejection is
 *
 *   {"record": "ejected", "cause", "departure", "branch", "tip", "second", ...}
 *
 * with `parked_at` for cause `moved`; `files` and `met` for `merge`; and
 * `failing`, `at_tip` (`pass` or `cord still red`), `batch_gate` and `tail` for
 * `red`. A train record is
 *
 *   {"record": "train", "departure", "landed", "why", "closes", "gate"}
 *
 * where `gate` is `{started, ended, carried}`, the shape `train-fit.js` takes as
 * a line's gate, or null where no gate ran; with null, `time_left_seconds` and
 * `comparable_seconds` may say what the fit compared. The record is a header
 * line, one `key: value` line per field, a list as `- item` lines beneath its
 * key, and the tail last inside a tilde fence longer than any tilde run in it.
 * The tail is written with CRLF as LF and its trailing newlines dropped, so it
 * reads back as that text, not byte for byte.
 * A caller may append its own prose after a blank line.
 *
 * `read` takes a JSON array of comment bodies, or of objects carrying `body`,
 * or an array of such arrays, one per page, which is what a paginated read
 * slurped into one document returns. A file that starts with `[` or `{` and is
 * not one of those refuses, because an envelope read as text holds no record
 * and would answer that nothing was ejected before; any other file is one
 * record stream. It
 * prints one JSON object on one line: `records`, each the decision `render`
 * took; `unreadable`, each header line that starts a record and breaks its
 * grammar; `previous`, the train record with the latest departure, or null;
 * with `--cause`, `second`, whether an ejection already carries that cause; and
 * with `--landed` and `--why`, `two_in_a_row`, whether this train and
 * `previous` both landed nothing for a why other than `red base`.
 *
 * The header is strict and the lines beneath it are lenient: a record holding
 * only its header reads with its other fields null.
 *
 * Exit codes:
 *
 *   0  an answer           the record, or the read
 *   2  refusal             `invalid-input`, as JSON with a `reason`
 *   3  could not run       stderr only
 *   64 usage               stderr only
 *
 * Node standard library only, CommonJS, run from the plugin root and never
 * materialized into a consumer (`.claude/rules/scripts.md`). It reads no
 * checkout and no configuration: every operand is on its command line.
 */
"use strict";

const fs = require("fs");
const path = require("path");

const CAUSES = ["moved", "merge", "red"];
const AT_TIP = ["pass", "cord still red"];
const WHY = /^(?:missed|red base|setup: no merge base|stopped: \S.*|waiting on \S.*|left out: \S.*)$/;
const EJECTED = /^ejected:(.*)$/;
const TRAIN = /^train:(.*)$/;
const FIELD = /^([a-z][a-z ]*):(?: (.*))?$/;
const ITEM = /^- (.*)$/;
const SECONDS = /^(\d+(?:\.\d+)?)s$/;
const FENCE = /^~{3,}$/;

const KEYS = {
  ejected: ["record", "cause", "departure", "branch", "tip", "second"],
  moved: ["parked_at"],
  merge: ["files", "met"],
  red: ["failing", "at_tip", "batch_gate", "tail"],
  train: ["record", "departure", "landed", "why", "closes", "gate", "time_left_seconds", "comparable_seconds"],
};

class Usage extends Error {}

class Invalid extends Error {}

function instantPattern() {
  return require(path.join(__dirname, "landing-window.js")).INSTANT;
}

function isInstant(text) {
  return typeof text === "string" && instantPattern().test(text) && !Number.isNaN(Date.parse(text));
}

function plain(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

function one(value, where) {
  if (typeof value !== "string" || value === "" || value !== value.trim() || /[\r\n]/.test(value)) {
    throw new Invalid(`${where} must be one line of text with no surrounding space, got ${JSON.stringify(value)}`);
  }
  return value;
}

function instant(value, where) {
  if (!isInstant(value)) {
    throw new Invalid(`${where} must be an RFC 3339 instant with Z or an offset, got ${JSON.stringify(value)}`);
  }
  return value;
}

function list(value, where, nonEmpty) {
  if (!Array.isArray(value)) throw new Invalid(`${where} must be an array`);
  if (nonEmpty && value.length === 0) throw new Invalid(`${where} must name at least one item`);
  return value.map((item, i) => one(item, `${where}[${i}]`));
}

function only(decision, allowed) {
  for (const key of Object.keys(decision)) {
    if (!allowed.includes(key)) throw new Invalid(`${JSON.stringify(key)} is not a field of this record`);
  }
}

function seconds(value, where) {
  if (value === undefined || value === null) return null;
  if (typeof value !== "number" || !Number.isFinite(value) || value < 0) {
    throw new Invalid(`${where} must be a non-negative number of seconds, got ${JSON.stringify(value)}`);
  }
  return value;
}

function gateLines(gate) {
  if (gate === null) return ["gate: none"];
  if (!plain(gate)) throw new Invalid("gate must be an object or null");
  only(gate, ["started", "ended", "carried"]);
  const started = instant(gate.started, "gate.started");
  const ended = instant(gate.ended, "gate.ended");
  if (Date.parse(ended) < Date.parse(started)) throw new Invalid("gate ended before it started");
  const carried = list(gate.carried, "gate.carried", false);
  return [`gate started: ${started}`, `gate ended: ${ended}`, "gate carried:", ...carried.map((item) => `- ${item}`)];
}

function fenced(text) {
  const runs = text.match(/~+/g) ?? [];
  const longest = runs.reduce((most, run) => Math.max(most, run.length), 0);
  const fence = "~".repeat(Math.max(3, longest + 1));
  return [fence, ...(text === "" ? [] : text.split("\n")), fence];
}

function renderEjected(d) {
  if (!CAUSES.includes(d.cause)) throw new Invalid(`cause must be one of ${CAUSES.join(", ")}, got ${JSON.stringify(d.cause)}`);
  only(d, [...KEYS.ejected, ...KEYS[d.cause]]);
  if (typeof d.second !== "boolean") throw new Invalid("second must be true or false");
  const lines = [
    `ejected: ${d.cause}`,
    `departure: ${instant(d.departure, "departure")}`,
    `branch: ${one(d.branch, "branch")}`,
    `tip: ${one(d.tip, "tip")}`,
    `second: ${d.second ? "yes" : "no"}`,
  ];
  if (d.cause === "moved") {
    lines.push(`parked at: ${one(d.parked_at, "parked_at")}`);
  } else if (d.cause === "merge") {
    lines.push("files:", ...list(d.files, "files", true).map((item) => `- ${item}`), `met: ${one(d.met, "met")}`);
  } else {
    if (!AT_TIP.includes(d.at_tip)) throw new Invalid(`at_tip must be one of ${AT_TIP.join(", ")}, got ${JSON.stringify(d.at_tip)}`);
    if (typeof d.batch_gate !== "boolean") throw new Invalid("batch_gate must be true or false");
    if (typeof d.tail !== "string") throw new Invalid("tail must be text");
    lines.push(
      "failing:",
      ...list(d.failing, "failing", true).map((item) => `- ${item}`),
      `at tip: ${d.at_tip}`,
      `batch gate: ${d.batch_gate ? "yes" : "no"}`,
      "tail:",
      ...fenced(d.tail.replace(/\r\n?/g, "\n").replace(/\n+$/, "")),
    );
  }
  return lines;
}

function renderTrain(d) {
  only(d, KEYS.train);
  const departure = instant(d.departure, "departure");
  if (!Number.isInteger(d.landed) || d.landed < 0) throw new Invalid(`landed must be a whole number, got ${JSON.stringify(d.landed)}`);
  const why = one(d.why, "why");
  if (!WHY.test(why)) throw new Invalid(`why is not one train.md defines: ${JSON.stringify(why)}`);
  if (!Object.hasOwn(d, "gate")) throw new Invalid("gate is required, null where no gate ran");
  const lines = [`train: ${departure} landed ${d.landed}, ${why}`, `closes: ${instant(d.closes, "closes")}`, ...gateLines(d.gate)];
  const left = seconds(d.time_left_seconds, "time_left_seconds");
  const comparable = seconds(d.comparable_seconds, "comparable_seconds");
  if (d.gate !== null && (left !== null || comparable !== null)) {
    throw new Invalid("time_left_seconds and comparable_seconds belong only to a record where no gate ran");
  }
  if (left !== null) lines.push(`time left: ${left}s`);
  if (comparable !== null) lines.push(`comparable gate ran: ${comparable}s`);
  return lines;
}

function render(decision) {
  if (!plain(decision)) throw new Invalid("the decision must be a JSON object");
  if (decision.record === "ejected") return `${renderEjected(decision).join("\n")}\n`;
  if (decision.record === "train") return `${renderTrain(decision).join("\n")}\n`;
  throw new Invalid(`record must be ejected or train, got ${JSON.stringify(decision.record)}`);
}

/** The header's decision, or a reason it breaks its grammar. */
function header(line) {
  const ejected = EJECTED.exec(line);
  if (ejected) {
    const cause = ejected[1].trim();
    if (ejected[1] !== ` ${cause}` || !CAUSES.includes(cause)) return { reason: "the cause is not moved, merge or red" };
    return { record: { record: "ejected", cause } };
  }
  const train = TRAIN.exec(line);
  const parts = train && /^ (\S+) landed (\d+), (.+)$/.exec(train[1]);
  if (!parts) return { reason: "the line is not `train: <departure> landed <n>, <why>`" };
  if (!isInstant(parts[1])) return { reason: "the departure is not an RFC 3339 instant" };
  if (!WHY.test(parts[3])) return { reason: "the why is not one train.md defines" };
  return { record: { record: "train", departure: parts[1], landed: Number(parts[2]), why: parts[3] } };
}

/** The fields beneath a header, from `start`, and the index of the first line past them. */
function fields(lines, start) {
  const found = {};
  let i = start;
  while (i < lines.length) {
    const field = FIELD.exec(lines[i]);
    if (!field || EJECTED.test(lines[i]) || TRAIN.test(lines[i])) break;
    const [, key, value] = field;
    i += 1;
    if (key === "tail" && i < lines.length && FENCE.test(lines[i])) {
      const fence = lines[i];
      const close = lines.indexOf(fence, i + 1);
      const end = close === -1 ? lines.length : close;
      found.tail = lines.slice(i + 1, end).join("\n");
      i = close === -1 ? lines.length : close + 1;
      continue;
    }
    if (value === undefined || value === "") {
      const items = [];
      while (i < lines.length && ITEM.test(lines[i])) {
        items.push(ITEM.exec(lines[i])[1]);
        i += 1;
      }
      found[key] = items;
    } else {
      found[key] = value;
    }
  }
  return { found, next: i };
}

function text(found, key) {
  return typeof found[key] === "string" ? found[key] : null;
}

function items(found, key) {
  return Array.isArray(found[key]) ? found[key] : null;
}

function yesNo(found, key) {
  return found[key] === "yes" ? true : found[key] === "no" ? false : null;
}

function duration(found, key) {
  const match = SECONDS.exec(text(found, key) ?? "");
  return match ? Number(match[1]) : null;
}

function complete(record, found) {
  if (record.record === "ejected") {
    const out = { ...record, departure: text(found, "departure"), branch: text(found, "branch"), tip: text(found, "tip"), second: yesNo(found, "second") };
    if (record.cause === "moved") return { ...out, parked_at: text(found, "parked at") };
    if (record.cause === "merge") return { ...out, files: items(found, "files"), met: text(found, "met") };
    return {
      ...out,
      failing: items(found, "failing"),
      at_tip: text(found, "at tip"),
      batch_gate: yesNo(found, "batch gate"),
      tail: typeof found.tail === "string" ? found.tail : null,
    };
  }
  const started = text(found, "gate started");
  const ended = text(found, "gate ended");
  const carried = items(found, "gate carried");
  const out = { ...record, closes: text(found, "closes") };
  if (started !== null && ended !== null && carried !== null) return { ...out, gate: { started, ended, carried } };
  return { ...out, gate: null, time_left_seconds: duration(found, "time left"), comparable_seconds: duration(found, "comparable gate ran") };
}

function parseBody(body, comment, records, unreadable) {
  const lines = body.split(/\r?\n/);
  let i = 0;
  while (i < lines.length) {
    const line = lines[i];
    if (!EJECTED.test(line) && !TRAIN.test(line)) {
      i += 1;
      continue;
    }
    const head = header(line);
    if (head.reason) {
      unreadable.push({ comment, line, reason: head.reason });
      i += 1;
      continue;
    }
    const { found, next } = fields(lines, i + 1);
    records.push(complete(head.record, found));
    i = next;
  }
}

function body(entry, where) {
  if (typeof entry === "string") return entry;
  if (plain(entry) && typeof entry.body === "string") return entry.body;
  throw new Invalid(`${where} must be a string or an object carrying a string body`);
}

function bodies(raw) {
  if (!/^\s*[[{]/.test(raw)) return [raw];
  const doc = JSON.parse(raw);
  if (!Array.isArray(doc)) throw new Invalid("the comments must be a JSON array, or an array of pages, not an object");
  return doc.flatMap((entry, i) =>
    Array.isArray(entry) ? entry.map((item, j) => body(item, `comment ${j} of page ${i}`)) : [body(entry, `comment ${i}`)],
  );
}

function read(raw, options) {
  const records = [];
  const unreadable = [];
  bodies(raw).forEach((body, i) => parseBody(body, i, records, unreadable));
  let previous = null;
  for (const record of records) {
    if (record.record === "train" && (previous === null || Date.parse(record.departure) >= Date.parse(previous.departure))) {
      previous = record;
    }
  }
  const answer = { records, unreadable, previous };
  if (options.cause !== undefined) {
    answer.second = records.some((r) => r.record === "ejected" && r.cause === options.cause);
  }
  if (options.landed !== undefined) {
    const empty = (landed, why) => landed === 0 && why !== "red base";
    answer.two_in_a_row = empty(options.landed, options.why) && previous !== null && empty(previous.landed, previous.why);
  }
  return answer;
}

const FLAGS = { render: ["input"], read: ["comments", "cause", "landed", "why"] };

function parse(argv) {
  const [mode, ...rest] = argv;
  if (!Object.hasOwn(FLAGS, mode ?? "")) throw new Usage("the mode must be render or read");
  const options = {};
  for (let i = 0; i < rest.length; i += 2) {
    const name = /^--(.+)$/.exec(rest[i])?.[1];
    if (!FLAGS[mode].includes(name)) throw new Usage(`unknown argument ${JSON.stringify(rest[i])}`);
    if (rest[i + 1] === undefined) throw new Usage(`${rest[i]} needs a value`);
    if (Object.hasOwn(options, name)) throw new Usage(`${rest[i]} given twice`);
    options[name] = rest[i + 1];
  }
  const file = FLAGS[mode][0];
  if (options[file] === undefined) throw new Usage(`${mode} needs --${file}`);
  if (mode === "render") return { mode, file: options.input };
  if (options.cause !== undefined && !CAUSES.includes(options.cause)) {
    throw new Usage(`--cause must be one of ${CAUSES.join(", ")}, got ${JSON.stringify(options.cause)}`);
  }
  if ((options.landed === undefined) !== (options.why === undefined)) throw new Usage("--landed and --why go together");
  if (options.landed !== undefined) {
    if (!/^\d+$/.test(options.landed)) throw new Usage(`--landed must be a whole number, got ${JSON.stringify(options.landed)}`);
    if (!WHY.test(options.why)) throw new Usage(`--why is not one train.md defines: ${JSON.stringify(options.why)}`);
  }
  return {
    mode,
    file: options.comments,
    cause: options.cause,
    landed: options.landed === undefined ? undefined : Number(options.landed),
    why: options.why,
  };
}

function run(options) {
  try {
    const raw = fs.readFileSync(options.file, "utf8");
    if (options.mode === "render") return { code: 0, out: render(JSON.parse(raw)) };
    return { code: 0, out: `${JSON.stringify(read(raw, options))}\n` };
  } catch (err) {
    if (!(err instanceof Invalid || err instanceof SyntaxError || (err && err.code === "ENOENT"))) throw err;
    return { code: 2, out: `${JSON.stringify({ case: "invalid-input", input: options.file, reason: err.message })}\n` };
  }
}

function main(argv) {
  try {
    const { code, out } = run(parse(argv));
    process.stdout.write(out);
    return code;
  } catch (err) {
    if (err instanceof Usage) {
      process.stderr.write(`train-record: ${err.message}\n`);
      return 64;
    }
    process.stderr.write(`train-record: could not run: ${err && err.stack ? err.stack : err}\n`);
    return 3;
  }
}

module.exports = { render, read };

if (require.main === module) {
  process.exitCode = main(process.argv.slice(2));
}

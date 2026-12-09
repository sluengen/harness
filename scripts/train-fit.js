#!/usr/bin/env node
/**
 * Does the landing train's next gate fit what is left of its window.
 *
 * Before each gate the train compares the time left before its window closes
 * with the comparable gate: the latest gate it knows over no ticket or park
 * branch this candidate lacks. This file is the one place that comparison lives,
 * and the timeout the gate is given; the policy and what each answer means for a
 * ticket stay in `skills/promote/references/train.md`.
 *
 * Usage, printing one JSON object on one line:
 *
 *     train-fit.js --input <file> --closes <instant> --host-max <seconds> [--now <instant>]
 *
 * `--closes` and `--now` are the `closes` and `now` the window check printed;
 * `--now` defaults to the clock. `--host-max` is the longest timeout the host
 * grants a background command, in whole seconds. `--input` is a JSON object:
 *
 *   boarded    every ticket and park branch the train boarded, oldest first. A
 *              park branch is spelled `park/<name>`; anything else is a ticket
 *   candidate  what the gate about to run carries
 *   landed     optional: boarded items the integration branch has taken in since
 *   gates      optional: the gates this train ran, each
 *              `{started, ended, carried, outcome}`, outcome `green`, `red` or `killed`
 *   lines      optional: `train:` lines the caller read, each
 *              `{ticket, departure, gate}`, gate `{started, ended, carried}` or
 *              null where the line records that no gate ran
 *
 * The comparable gate is the first, in this order, whose every carried item is
 * in the candidate and not landed since: the train's own gates, latest end
 * first, then the one record, the first gate on the latest line of the oldest
 * boarded ticket. That record counts only where its gate gives a start, an end
 * and a carried set; no older line stands in. A gate the host killed counts,
 * its running time a lower bound like any other.
 *
 * Exit codes follow `landing-window.js`'s predicate convention:
 *
 *   0  run the gate        `fits`: time left is longer than the comparable gate;
 *                          `no-record`: nothing is comparable, so the gate runs
 *                          and becomes the observation
 *   1  do not run it       `no-fit`: time left is no longer than the comparable gate
 *   2  refusal             `invalid-input`, with a `reason`
 *   3  could not run       stderr only
 *   64 usage               stderr only
 *
 * `timeout_seconds` is printed in every case: twice the comparable gate,
 * rounded up and capped at `--host-max`, where the train itself ran that gate
 * green over exactly this candidate, and `--host-max` otherwise.
 *
 * Node standard library only, CommonJS, run from the plugin root and never
 * materialized into a consumer (`.claude/rules/scripts.md`). It reads no
 * checkout and no configuration: every operand is on its command line.
 */
"use strict";

const fs = require("fs");
const path = require("path");

const OUTCOMES = new Set(["green", "red", "killed"]);

class Usage extends Error {}

class Invalid extends Error {}

function instantPattern() {
  return require(path.join(__dirname, "landing-window.js")).INSTANT;
}

/** Milliseconds since the epoch, or ``NaN`` for text that is not an instant. */
function toMs(text) {
  return typeof text === "string" && instantPattern().test(text) ? Date.parse(text) : NaN;
}

function items(value, where) {
  if (!Array.isArray(value)) throw new Invalid(`${where} must be an array`);
  for (const item of value) {
    if (typeof item !== "string" || item === "") {
      throw new Invalid(`${where} must hold non-empty strings, got ${JSON.stringify(item)}`);
    }
  }
  return value;
}

function moment(value, where) {
  const ms = toMs(value);
  if (Number.isNaN(ms)) {
    throw new Invalid(`${where} must be an RFC 3339 instant with Z or an offset, got ${JSON.stringify(value)}`);
  }
  return ms;
}

/** A gate with its instants read, or ``null`` where a line's gate is incomplete. */
function gate(raw, where, fromTrain) {
  if (raw === null || typeof raw !== "object" || Array.isArray(raw)) {
    if (fromTrain) throw new Invalid(`${where} must be an object`);
    return null;
  }
  const complete = ["started", "ended", "carried"].every((key) => Object.hasOwn(raw, key));
  if (!complete) {
    if (fromTrain) throw new Invalid(`${where} needs started, ended and carried`);
    return null;
  }
  const started = moment(raw.started, `${where}.started`);
  const ended = moment(raw.ended, `${where}.ended`);
  if (ended < started) throw new Invalid(`${where} ended before it started`);
  const read = { started: raw.started, ended: raw.ended, carried: items(raw.carried, `${where}.carried`), ms: ended - started, end: ended };
  if (fromTrain) {
    if (!OUTCOMES.has(raw.outcome)) {
      throw new Invalid(`${where}.outcome must be green, red or killed, got ${JSON.stringify(raw.outcome)}`);
    }
    read.outcome = raw.outcome;
  }
  return read;
}

function read(doc) {
  if (doc === null || typeof doc !== "object" || Array.isArray(doc)) {
    throw new Invalid("the input must be a JSON object");
  }
  const optional = (key) => (Object.hasOwn(doc, key) ? doc[key] : []);
  const input = {
    boarded: items(doc.boarded, "boarded"),
    candidate: items(doc.candidate, "candidate"),
    landed: items(optional("landed"), "landed"),
  };
  const gates = optional("gates");
  if (!Array.isArray(gates)) throw new Invalid("gates must be an array");
  input.gates = gates.map((raw, i) => gate(raw, `gates[${i}]`, true));
  const lines = optional("lines");
  if (!Array.isArray(lines)) throw new Invalid("lines must be an array");
  input.lines = lines.map((raw, i) => {
    const where = `lines[${i}]`;
    if (raw === null || typeof raw !== "object" || Array.isArray(raw)) throw new Invalid(`${where} must be an object`);
    if (typeof raw.ticket !== "string" || raw.ticket === "") throw new Invalid(`${where}.ticket must be a non-empty string`);
    return {
      ticket: raw.ticket,
      departure: raw.departure,
      at: moment(raw.departure, `${where}.departure`),
      gate: gate(raw.gate ?? null, `${where}.gate`, false),
    };
  });
  return input;
}

/** The gates in the order they are considered, each tagged with its source. */
function considered(input) {
  const own = [...input.gates]
    .sort((a, b) => b.end - a.end)
    .map((g) => ({ ...g, source: "train" }));
  const oldest = input.boarded.find((item) => !item.startsWith("park/"));
  const latest = input.lines
    .filter((line) => line.ticket === oldest)
    .sort((a, b) => b.at - a.at)[0];
  if (latest === undefined || latest.gate === null) return own;
  return [...own, { ...latest.gate, source: "line", ticket: latest.ticket, departure: latest.departure }];
}

function shown(g, extra) {
  const out = { source: g.source };
  if (g.source === "line") Object.assign(out, { ticket: g.ticket, departure: g.departure });
  Object.assign(out, { started: g.started, ended: g.ended, carried: g.carried, seconds: g.ms / 1000 });
  if (g.outcome !== undefined) out.outcome = g.outcome;
  return Object.assign(out, extra);
}

function decide(input, timeLeftMs, hostMax) {
  const present = new Set(input.candidate.filter((item) => !input.landed.includes(item)));
  const rejected = [];
  let comparable = null;
  for (const g of considered(input)) {
    const missing = g.carried.filter((item) => !present.has(item));
    if (missing.length === 0) {
      comparable = g;
      break;
    }
    rejected.push(shown(g, { missing }));
  }
  const timeLeft = timeLeftMs / 1000;
  if (comparable === null) {
    return {
      code: 0,
      payload: {
        case: "no-record",
        time_left_seconds: timeLeft,
        comparable: null,
        why: "no gate the train knows carried only what this candidate carries, so the gate runs and is the next observation",
        rejected,
        timeout_seconds: hostMax,
      },
    };
  }
  const fits = timeLeftMs > comparable.ms;
  const sameSet =
    comparable.carried.length === input.candidate.length &&
    input.candidate.every((item) => comparable.carried.includes(item));
  const doubled = comparable.source === "train" && comparable.outcome === "green" && sameSet;
  return {
    code: fits ? 0 : 1,
    payload: {
      case: fits ? "fits" : "no-fit",
      time_left_seconds: timeLeft,
      comparable: shown(comparable, {}),
      why: fits
        ? "time left is longer than the comparable gate"
        : "time left is no longer than the comparable gate, so a gate could not end before the window closes",
      rejected,
      timeout_seconds: doubled ? Math.min(hostMax, Math.ceil((2 * comparable.ms) / 1000)) : hostMax,
    },
  };
}

function parse(argv) {
  const options = {};
  for (let i = 0; i < argv.length; i += 2) {
    const match = /^--(input|closes|now|host-max)$/.exec(argv[i]);
    if (!match) throw new Usage(`unknown argument ${JSON.stringify(argv[i])}`);
    if (argv[i + 1] === undefined) throw new Usage(`${argv[i]} needs a value`);
    if (Object.hasOwn(options, match[1])) throw new Usage(`${argv[i]} given twice`);
    options[match[1]] = argv[i + 1];
  }
  for (const flag of ["input", "closes", "host-max"]) {
    if (options[flag] === undefined) throw new Usage(`--${flag} is required`);
  }
  if (!/^[1-9]\d*$/.test(options["host-max"])) {
    throw new Usage(`--host-max must be a positive whole number of seconds, got ${JSON.stringify(options["host-max"])}`);
  }
  const instant = (flag) => {
    const ms = toMs(options[flag]);
    if (Number.isNaN(ms)) {
      throw new Usage(`--${flag} must be an RFC 3339 instant with Z or an offset, got ${JSON.stringify(options[flag])}`);
    }
    return ms;
  };
  return {
    input: options.input,
    closes: instant("closes"),
    now: options.now === undefined ? Date.now() : instant("now"),
    hostMax: Number(options["host-max"]),
  };
}

function run(options) {
  let input;
  try {
    input = read(JSON.parse(fs.readFileSync(options.input, "utf8")));
  } catch (err) {
    if (!(err instanceof Invalid || err instanceof SyntaxError || (err && err.code === "ENOENT"))) throw err;
    return { code: 2, payload: { case: "invalid-input", input: options.input, reason: err.message } };
  }
  return decide(input, options.closes - options.now, options.hostMax);
}

function main(argv) {
  try {
    const { code, payload } = run(parse(argv));
    process.stdout.write(`${JSON.stringify(payload)}\n`);
    return code;
  } catch (err) {
    if (err instanceof Usage) {
      process.stderr.write(`train-fit: ${err.message}\n`);
      return 64;
    }
    process.stderr.write(`train-fit: could not run: ${err && err.stack ? err.stack : err}\n`);
    return 3;
  }
}

if (require.main === module) {
  process.exitCode = main(process.argv.slice(2));
}

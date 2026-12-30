---
name: assess
description: "/assess — run one periodic assessment: dispatch the steward for a scope (`code`, `architecture`, or `process`), write a dated report, file its findings as tickets, and drain the improvement ledger. Use when the operator invokes `/assess`, or asks for a periodic health check, a codebase sweep, an architecture review, or an audit of what the tests and gate cost. Not for reviewing one change (`/review`) and not for fixing anything — the pass is read-only. Reachable by an unattended run, which reports the ledger's size rather than draining it, so `disable-model-invocation` is deliberately not set here."
model: inherit
effort: high
---

The portable plugin root is two directories above this SKILL.md. Resolve embedded paths beginning `skills/`, `agents/`, `templates/`, `hooks/`, or `.codex/` from that root; resolve repository artifacts from the workspace root.

# /assess — run a periodic assessment

Usage: `/assess <scope>` — `code`, `architecture`, or `process`.

Tracker operations follow the spine's contract (`AGENTS.md` → *Tracker dispatch* and *Filing*): `tracker` owns the semantics and its matching transport reference owns the API recipes. Do not embed provider API calls here.

## One steward, scope selects the standards

| Scope | Standards, pulled just-in-time | Audits | Report contract |
|---|---|---|---|
| `code` | `engineering`, `architecture` (+ the repo's `.claude/rules/design-system.md` when the layer is on) | The codebase: size and structure drift, duplication, dead code, stale TODOs, test health, security, architecture drift, dependencies, coverage quantity, design-system adherence (layer-gated), spec and doc coherence | A **finding engine** — findings that clear the bar become tickets; a clean pass files nothing |
| `architecture` | `architecture`, `engineering` | The system *shape*: purpose fit, boundary integrity, domain-model coherence, change ergonomics, operational and efficiency fit, verification architecture, spec-record health, watchlist recommendations | A **holistic judgement** — a verdict plus narrative (what is working, the risks, a watchlist); only actionable risks are filed |
| `process` | [`references/process-economy.md`](references/process-economy.md), `engineering` | The assurance machinery, not the product: vacuous checks, guards no occurrence justifies, ceremony that proves a stage ran rather than the property it protects, measured gate and CI waste | A **subtractive slate** — deletion and simplification candidates, each with a measurement, to the ledger; contradictions to the queue |

The steward diagnoses and reports. The driving run handles filing, retention and landing.

**Code scope.** Sweep recent changes and read one area in depth. Read *Read in depth* in the current code reports and the code entries’ `area:` fields in `assessments/LOG.md`. Pick an unread area or the one least recently covered. Record the area and any limits in the report.

## Target and cadence

Run code assessments periodically, architecture on demand, and process often enough to track its baseline.

## Steps

### 1. Run the steward
Start a general-purpose agent in this checkout without a new worktree (Claude Code uses Opus with high effort). Give the steward the scope and the absolute path to this skill and ask it to follow *One steward, scope selects the standards* using only the supplied context. Write a dated report using `templates/assessment.md` and [the finding bar](references/finding-bar.md). Record a clean pass with zero findings.

Start with attributable CI or gate logs and bounded probes. Record the commit, distance from base, age, host and scope. Run a fresh gate only to answer a question the existing evidence cannot, and name that question.

### 1b. Close the baseline — the `process` scope only
`/assess process` owes four standing measurements; `code` and `architecture` owe none, and a baseline table in their reports invents a series nothing reads.

They are the rows of the Baseline table in `templates/assessment.md`, under those names and in that order: `assessments/LOG.md`'s fold field carries exactly those four past the one prior report retention keeps. [`references/process-economy.md`](references/process-economy.md) → *The baseline* owns what each measures. Record each command verbatim beside its value and reuse it next pass: a delta between two differently-derived numbers measures the measuring, not the suite.

| Row | Derivation |
|---|---|
| Assurance lines per product line | `git ls-files '<paths.tests>*.py' \| xargs wc -l \| tail -1` over the same command on the repo's product globs; state both globs, and put the module count (`git ls-files '<paths.tests>*.py' \| wc -l`) beside the ratio. **`paths.tests` may declare several roots, comma-separated — pass one pathspec per root, or the glob matches nothing and the measurement reads as zero rather than as broken.** **Two denominators, both reported** — see `references/process-economy.md` → *The baseline*, item 1 |
| Gate wall-clock | the wall-clock and the slowest stage of the latest recorded gate run attributable to a commit whose invocation (the command, or the arm set it resolved to) matches the previous pass's, read from where it was recorded (step 1); with none matching, the latest run over the most arms, reported as a fresh series. Beside it go its commit, age, arm set, host and cold or warm state, each written `unknown` where the record does not carry it; this pass's own gate only where no recorded run exists. Where the repo appends runs, list every comparable one with its count and range, and claim no median; otherwise one run is one observation, and the report says so rather than implying a distribution |
| Checks with no nameable failure-reason | the ground-1 and burden-of-proof count from this pass's own sweep; state the subject set counted over, and hold it constant |
| Tickets filed per finding emitted | the sum of *tickets filed* over the sum of *findings emitted*, across every filing run after the previous `process` report. The `/assess` runs: `git log <commit that added the previous process report>..HEAD --diff-filter=A --name-only --format=%H -- assessments/` lists every report written since, each under the commit that added it, then `git show <commit>:<path>` reads each one's *Filed* line — from history, because retention may already have folded it out of the directory. The `/drain` runs: every disposition comment on the ledger thread dated after the previous report, read through `tracker` → *`ledger`*, each headed with its two counts. State the runs counted, one line each, so the next pass can see the set changed rather than the ratio |

Take the previous column from the last `process` report's Baseline table or its `assessments/LOG.md` fold line; where neither exists, write `first recorded baseline`. That includes a row the previous report did not carry: the first pass to record *tickets filed per finding emitted* writes `first recorded baseline` in its Previous column and leaves Δ empty, because one point has no predecessor to differ from. No starting value lives in this file: a measurement is true of one tree on one day, and this guidance installs into repos whose product globs it cannot know.

### 2. File the findings
File material findings as one set through `tracker` → `create`. Attach the Build project, use `review-finding`, and follow the spine for assurance and placement. With `tracker: none`, report the findings directly.

The *Filed* line gives the number of findings and new tickets, including zero. Extending an existing ticket counts as a finding and adds zero tickets.

Append systemic insights and *Below the floor* entries to the ledger with the reason, the work that raised them, and the file a fix would touch.

Append each risk as `Risk to approve · <report path> · <ID>`, with its trigger, consequence and kind, current cost, and proposed fix and file. The operator decides it at an attended drain. Risks count on neither side of the *Filed* line. With `tracker: none`, keep the risks in the report and surface them to the operator.

Use [process-economy’s filing rules](references/process-economy.md#filing--two-doors) for process scope. Its deletion and efficiency candidates are exempt from the three-insight cap. For architecture, file actionable risks and recommendations only.

### 3. Commit the report
Use a dedicated branch and worktree. Apply step 4 before committing the report and retention edits together. Run `commands.verify` exactly as declared over that range, then follow the spine’s landing or parking rules. An advisory report needs no pull request. Stop on a red integration base. Report the summary, finding count and filed ticket IDs.

If the gate runs the full product suite over the prose-only range, append the cost to the ledger as an efficiency candidate after the gate. Exclude report-only runs from the gate timing baseline.

### 4. Apply retention
Keep the latest report per scope and any report with an open finding or undecided risk. A risk stays undecided until you can read a ledger disposition naming its report and ID. Fold each superseded report into one line in `assessments/LOG.md` using `templates/assessment.md`. Copy risk outcomes from their disposition rows.

### 5. Drain the improvement ledger
With the operator present, invoke `drain` after the steward reports. Surface its dispositions, including risks that need approval.

Unattended, report the ledger size and stop.

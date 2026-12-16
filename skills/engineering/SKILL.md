---
name: engineering
description: Use while designing, implementing, or modifying any code, and again before claiming work done. The build half of how and what — the durable principles every change is measured against, the test-first method, scope discipline, structure, and the verification gate. The developer builds to this file; the reviewer holds the work to the same one. Not for deciding whether the work should happen, or for reviewing someone else's diff — those are the spine's lifecycle and `review-discipline`.
model: inherit
---
# Engineering

The principles a change is measured against, the test-first method, scope and structure discipline, and the evidence a completion claim requires. The reviewer applies the same rules, so the bar is identical on both sides.

Load [`references/principles.md`](references/principles.md) when you want the rationale or the worked case behind a rule, not to apply the rule.

## The principles

Universal. A repo extends them in `AGENTS.md` and records consequential choices as decisions in the spec they govern (`architecture`); a repo principle never contradicts one here without a recorded decision saying so.

| Principle | Because |
|---|---|
| Simplicity over cleverness | The reader is the constraint, not the writer. |
| Smallest change that satisfies the spec | One condition is usually enough, and removing code is often the right answer. |
| No premature abstraction | An abstraction serving one caller is a liability, not reuse. Duplicate twice before extracting. |
| Separation of concerns | Each module owns one responsibility and one layer. Name the layer before editing it. |
| Stable contracts, replaceable implementations | The interface is the asset; boundaries should outlast the code behind them. |
| Validate at boundaries, trust within | Untrusted input is checked once, at the edge, then flows as validated data. |
| Design for extension, not speculation | Leave room to add; do not build the addition until it is asked for. |
| Atomic, reversible increments | A change you cannot revert in one step is too big. |
| Tests own the state they mutate | The suite provisions its own instance; it never borrows state that outlives the run. |
| Minimal dependencies | Every dependency is a standing cost and must earn its keep. |
| Make the right thing the easy thing | When you find yourself adding a rule, ask whether structure could make it unnecessary. |
| Errors surface, never swallowed | A silently discarded exception is a bug in waiting. |

Before writing anything, stop at the first rung that holds: does this need to exist → does the standard library do it → does a native platform feature cover it → does an installed dependency solve it → can it be one line → only then, the minimum code that works. The ladder governs *what to build*; it never licenses skipping the failing test or trimming a criterion.

Resolving the tension between principles is the work. When a change knowingly relaxes one, record the decision — architecture-principles spec for cross-cutting, change spec for local — rather than drifting.

## Evidence before implementation

Use spine law 1 to choose the cheapest adequate evidence. A runtime floor needs functional execution on every supported environment.

### Interrogate the criterion before you satisfy it

Satisfying a wrong criterion costs more than challenging it. Two checks, in order.

*Is the quantity the outcome, or a proxy for it?* If a change could move the number without moving what the number stands for, the criterion is defective. "This module drops below 300 lines" is satisfied by shifting the overflow into a sibling, which pushes reader-load sideways rather than down. Name the outcome the number stood for, propose that instead, amend the ticket. Being forced to write a line-counting test is the tell that the number was never the requirement.

*Is the evidence reachable by whoever produces it?* A criterion needing a credential this run has not got, a second backend, a board it cannot write, or an operator at a keyboard cannot be closed by building. Say so at the criterion, and name who produces the evidence and when.

Challenge a wrong criterion **before** implementing: give the evidence, offer a smaller replacement, get the owner's agreement, amend the tracker issue. Never descope silently, and never leave the rationale in a commit body — the ticket is the canonical record, so a Done ticket whose current criteria the diff did not meet is false.

## Stop and say so

Criteria that contradict each other, or that cannot be met honestly with the evidence available, are an andon pull (spine P4) rather than a licence to build the closest thing that passes. A builder another run dispatched returns **DEFER**: the call is the operator's, and taking the pull is the correct outcome, not a failure. A gap in the ticket or the change spec is asked about, never guessed. Dispatched in a worktree of your own, start from the commit your brief names (`worktree-isolation` → *Taking the commit a brief names*), and hand off what was asked, what changed per file, and the evidence behind each criterion, loading `authoring` → `references/prose.md` immediately before writing it.

## Test-first

Write and run the failing test before production code. If implementation came first, remove it and establish RED.

- *RED* — one minimal test per criterion. Exercise real behavior with inputs production emits. Use mocks where an external dependency forces them.
- *Verify RED* — the assertion fails because the behavior is missing. Fix test errors before continuing.
- *GREEN* — the simplest code that passes. No untested edge cases, no optimisation.
- *Verify GREEN* — the change's tests and its dependents' (*Verification*): new test passes, nothing near it broke, no new warnings.
- *Refactor under green*, then repeat for the next criterion.

For a bug, reproduce it on demand and name the failing location and observed cause. Write a regression test that fails for that cause before fixing it.

Three shapes need more than one test: a loop needs proof it *stays* in the loop, separate from the terminal-exit test; a guard with independent trigger conditions needs one test per condition, proved by deleting each and watching a named assertion go red; a new lifecycle stage is exercised under every configuration the repo supports.

## Scope

Read first. Touch only what the task requires. Defer everything else.

- Name the current pattern in one sentence and confirm the task targets it. If you cannot name it, read more. If task and code disagree about where the change belongs, surface it first.
- A file is *required* — the task cannot complete without it — or *tempting*. Leave tempting alone: no renames in untouched paths, no reformatting files you did not need to open, no committing files another session left in `git status`.
- A function returning placeholder data must not be reachable from a live control except behind an off-by-default flag.
- Grep before writing a helper. One near-copy is named and justified in the change spec; two means extract.
- When a generator already writes the fact you need to a drift-guarded artifact, read the artifact rather than re-deriving it.
- An extraction sweeps for its copies, and a copy that *differs* is the finding, not the leftover.
- Out-of-scope discoveries are carried forward in the handoff, not fixed silently — except a reviewer-flagged small fix on code you already touched.

### A retirement sweeps for every home of what it retired

A removal sweeps for its dependents: grep the removed name and update every handler, config key and document that pointed at it. The diff of a removal includes its dependents.

A retired *claim* needs the same sweep and cannot use the same instrument. When a change makes a sentence false — an absolute like "this never pushes", a stated count, a described mechanism — there is no identifier to grep, so grep the retired phrase and the mechanism it described. Two things this needs which a name-sweep does not:

- *Derive the count; never remember it.* Report *n* homes because you just counted *n*. A recorded count is itself a claim, and a stale one hides the survivor.
- *Enumerate before repairing.* Fixing the instances a reviewer showed you leaves the siblings that reviewer did not see, and the next cycle finds one. Sweep the branch, fix the set, put the grep and its hits on the ticket.

## Structure

Defaults; a repo overrides the numbers in `harness.yaml`.

| Unit | Soft | Hard |
|---|---|---|
| Module / file | 300 lines | 500 (justify near the top, or ticket) |
| Function / handler | 40 lines | 60 |

Declarative files default to 1.5× the hard limit, declared as a linter override in the same change that mechanizes the rule. Load [`references/size-guard.md`](references/size-guard.md) when adding that tripwire guard to a repo.

- Maintain the declared layer separation: no business logic in transport, no transport concepts in services, no queries outside the data layer.
- Extract on the third strike; twice is coincidence. A permission check or domain rule that must stay in sync extracts on the *second* copy. A comment admitting a unit "mirrors" a sibling is the third strike on its own.
- Top-level units compose; they do not inline 500 lines of rendering.
- A comment says what is true and why it holds, in the present tense; how the code came to be belongs in the commit body, the decision record or the as-built record. The test: if the history had been different but the rule the same, would this comment change? If so, it is diary. A comment keeps only a contract on a public interface, behaviour forced by something outside the repo, or licence text.

Load [`references/untrusted-fetch.md`](references/untrusted-fetch.md) when fetching a URL derived from user input or page-declared content.

## Verification

No completion claim without fresh evidence. Identify the command that proves the claim, execute it *now* — "I ran it earlier" is not evidence, you have changed code since — read the full output, and confirm it supports the claim: "5 passed, 1 skipped" means explain the skip. Lint before types before tests.

**Capture the gate’s exit code directly.** Redirect output to a file and read it after the command exits. Run the final gate on a quiet machine.

**Commit the candidate before the certifying gate.** Index-based guards read staged bytes. See the spine’s *The two gates*.

| Claim | Required evidence |
|---|---|
| Tests pass, at hand-off | The change's tests and its dependents' — what imports or calls the changed code, or reads a changed file — output read |
| Tests pass, certified | The certifying gate, output read with what it selected: the reviewer's claim, or the builder's where no reviewer can run it — the fix lane, and `--engine codex` |
| Bug fixed | The regression test, shown passing |
| Measurable criterion met | A test measuring the quantity and asserting the bound — a structural change that ought to reduce it is not proof that it did |
| Ready for review | All of the above that apply at hand-off |

A builder hands off on the targeted set because the reviewer's certifying gate runs over the same tree, and a builder's own run of that gate, change-aware or not, is one the ticket would pay for twice — except where the reviewer cannot run the gate, and the builder's run is then the only one. A failure in either that the diff does not explain is attributed before it is fixed: `worktree-isolation` → *A red base*.

**Reading the certifying gate.** The spine's *The two gates* defines it; four obligations follow for whoever runs it.

- *Invoke it as declared.* Run `commands.verify` from the candidate's worktree after the commit, adding no flag, variable or scope its declaration does not carry. Forcing every check discards the selection the repository built and pays for checks its contract decided this range does not reach, and narrowing it certifies nothing. Two exceptions stand: the operator asks for another invocation in the session, or the repository's own `AGENTS.md` names one for that stage. An operator's invocation reaches a reviewer through its packet, as scope, and a landing reuses only a review's gate that ran it.
- *Read the selection.* Where the gate reports what it compared against, what it ran, what it omitted, and whether it fell back to a default set because the range mapped to nothing, read all four and carry them into the claim: "the gate is green over `<tree>`, running backend and records", never "the full suite passed". A gate that reports none of this is read as having run its whole contract; the harness knows nothing more about it and claims nothing more.
- *An omitted check has not passed.* The claim is the contract's, never one per check. A check this change's evidence needs that the selection did not reach — a dependent the builder or the certifier finds, a test a criterion names, a check the gate's output names as relevant and declines to run — the certifier runs directly, as that output names it or by the repository's own means for that check, and reports beside the gate's result, never inside it. A direct run is targeted evidence, not the certifying invocation, so the first obligation does not reach it. Where the direct run shows a dependent the repository's map missed, that is a finding against the repository's gate, routed as any out-of-scope finding is; it neither forces the gate nor fails a diff whose direct run is green. A direct run rides with the review that ran it: the landing train reads no review and runs the declared gate alone, so an omission the repository's map makes is that map's to fix, and the train does not repeat it.
- *The range is the candidate's; resolving its base is the gate's job.* The range is everything the committed candidate carries that the branch it lands on does not: the integration branch for a build, a review, a landing or the train, the target for a release hop. Bytes the integration branch already carries were gated in their own runs, and a change reaches them through the repository's dependency map. A gate whose output names another base, or says it could not resolve one — a shallow clone, a missing ref — has not covered the candidate, whatever it exits: fetch the branch, deepen the clone, and run it once more. Still uncovered, it is a gate that could not run, which is a stop, never a pass, and never a red attributed to the diff: a review issues no PASS over it and returns DEFER naming the base it could not resolve, and a single landing pushes nothing and holds the ticket `operator` with the same reason, leaving it In Review. At the release hop, run the invocation the repository's `AGENTS.md` names for it where it names one; a gate that reports running its whole contract covers the hop whatever base it names, and any other gate naming another base stops the hop (`promote` → *The loop* step 3).

**Name the instrument: measure the system, not a model of it.** Measure shipped output by calling the shipped code. If the entry point cannot expose the measurement, validate the alternate calculation against the shipped code across the shared input domain and report that validation beside the result.

Whether a guard is evidence at all is four further rules, in [`references/specialized-verification.md`](references/specialized-verification.md) → *What makes a guard evidence*. Load it whenever you add or edit one.

**Proving a guard by mutation: commit first, and restore one file at a time.** Resolve real paths, including temporary directories, before writing or comparing them. When recovering by hand, restore only each mutated path from its pre-run bytes.

**A guard is bounded by the change it guards.** State the guard-to-change ratio in the cost line (`templates/change.md` → *Cost*); above 3 : 1 the guard needs a recorded reason naming the user outcome it protects at this repo's stage. A second defence that shares an operand with the first is not a second defence, and an addition names what it retires — including the guard it has just made redundant (P0, P2).

**A contract a consumer-owned file participates in ships with its migration.** Carry the reconciliation in `/harness:hydrate` and exercise it against real consumer files from before their manual fix. This applies to repo-owned files, generated regions and the stamped comment-check copy. Follow hydrate’s ownership rules.

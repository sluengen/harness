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

Law 1 is the sole evidence matrix. Name what the change protects, then use its cheapest adequate evidence: executable behaviour and mechanically enforceable invariants begin RED and reach the smallest GREEN; a runtime floor needs its declaration plus functional execution on every supported environment. Review prose directly, and do not duplicate producer evidence in a consumer.

### Interrogate the criterion before you satisfy it

Satisfying a wrong criterion costs more than challenging it. Two checks, in order.

*Is the quantity the outcome, or a proxy for it?* If a change could move the number without moving what the number stands for, the criterion is defective. "This module drops below 300 lines" is satisfied by shifting the overflow into a sibling, which pushes reader-load sideways rather than down. Name the outcome the number stood for, propose that instead, amend the ticket. Being forced to write a line-counting test is the tell that the number was never the requirement.

*Is the evidence reachable by whoever produces it?* A criterion needing a credential this run has not got, a second backend, a board it cannot write, or an operator at a keyboard cannot be closed by building. Say so at the criterion, and name who produces the evidence and when.

Challenge a wrong criterion **before** implementing: give the evidence, offer a smaller replacement, get the owner's agreement, amend the tracker issue. Never descope silently, and never leave the rationale in a commit body — the ticket is the canonical record, so a Done ticket whose current criteria the diff did not meet is false.

## Stop and say so

Criteria that contradict each other, or that cannot be met honestly with the evidence available, are an andon pull (spine P4) rather than a licence to build the closest thing that passes. A builder another run dispatched returns **DEFER**: the call is the operator's, and taking the pull is the correct outcome, not a failure. A gap in the ticket or the change spec is asked about, never guessed. Dispatched in a worktree of your own, start from the commit your brief names (`worktree-isolation` → *Taking the commit a brief names*), and hand off what was asked, what changed per file, and the evidence behind each criterion, loading `authoring` → `references/prose.md` immediately before writing it.

## Test-first

No production code without a failing test first. If you wrote implementation before its test, delete it and start over; there is no exemption for "too simple" or "right after".

- *RED* — one minimal test, one criterion, real behaviour over mocks unless an external dependency forces otherwise. Drive it with inputs production actually produces: a test fed events no live path emits holds dead code falsely verified.
- *Verify RED* — confirm it *fails* rather than errors, and fails because the feature is missing. A test that passes immediately is testing existing behaviour.
- *GREEN* — the simplest code that passes. No untested edge cases, no optimisation.
- *Verify GREEN* — the change's tests and its dependents' (*Verification*): new test passes, nothing near it broke, no new warnings.
- *Refactor under green*, then repeat for the next criterion.

A bug fix starts with the root cause: *the failure occurs at [location] because [observation]*, on evidence — the full error, a reproduction you can trigger on demand, what changed since it last worked. Changing code to see if it helps is guessing, and a fix aimed at a symptom on the wrong layer makes two bugs out of one. The reproducing test written first is the regression guard, and it must fail for the cause you named. When stuck, widen the evidence rather than narrowing the guesses.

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

**Capture the gate's exit code directly; never pipe it.** A pipe reports the *last* command's status, so `verify.sh | tail` returns tail's — it masked a red gate three times across three consumer migrations. The idiom is `verify.sh > /tmp/gate.log 2>&1; echo EXIT=$?`, then read the log. And run the final gate on a quiet machine: a contended run stacked a load-induced subprocess timeout on top of a genuine defect, and separating the two cost five full gate runs.

**Stage before you gate, in every lane.** Some guards read the index rather than the working tree, so an edit left unstaged is invisible to them and the gate goes green over the old bytes. `/build` commits before its gates; a fix owes the same, so stage or commit the change before the run whose evidence you will claim. A fix-lane edit that skipped this went green locally and red on the integration branch.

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

**Name the instrument: measure the system, not a model of it.** A figure you publish about what shipped code produces, in a comment, a spec, a review finding, or a corrected number on a ticket, is measured by calling that code. A second implementation of the same arithmetic agrees with whoever wrote it, so its agreement confirms nothing, and every freshness rule above is satisfied while the instrument is wrong. Cross-language reimplementation is the case that gets through: rounding, integer division and float formatting differ between languages over a thin slice of the input domain and agree everywhere else, so a spot check passes and the one input that decides the figure does not. Where the measurement cannot go through the shipped entry point, because a floor has to vary or the interface does not expose a parameter, validate the reimplementation against the real one across the shared input domain first and report that validation beside the figure. This is the reverse of [`skills/review-discipline/references/craft.md`](../review-discipline/references/craft.md) → *A positive control must exercise the predicate, not re-implement it*, which governs a test's expected value, and it is distinct from `authoring` → *Grounding*, which governs choosing a probe that can falsify. Neither of those reaches a figure published about shipped output.

Whether a guard is evidence at all is four further rules, in [`references/specialized-verification.md`](references/specialized-verification.md) → *What makes a guard evidence*. Load it whenever you add or edit one.

**Proving a guard by mutation: commit first, and restore one file at a time.** A mutation run edits the tree in place and puts it back afterwards, so whatever is uncommitted when it starts is what a failed, partial or hand-rolled restore lands on. Commit before running one, and prefer a commit to a stash, because the stash stack is shared with every other worktree on the clone. Restore a mutated file by its own path, writing the pre-run bytes back, rather than reverting the directory that contains it, because a whole-directory revert discards every other change under it. On macOS such a restore can also land somewhere other than where it was aimed, because the temp roots are symlinks — `/tmp` resolves to `/private/tmp`, `os.tmpdir()` to `/private/var/folders/…` — so a path written or compared unresolved is not the path that was read. Calibrate shipped that root cause twice, as CAL-1409 and CAL-1825; in the second, an unresolved temp path left a control exiting zero having run nothing. A repo whose mutation tool already backs up and restores per declared target inherits the first half and still owes the second, because the hazard is in the recovery somebody performs by hand when a run is killed.

**A guard is bounded by the change it guards.** State the guard-to-change ratio in the cost line (`templates/change.md` → *Cost*); above 3 : 1 the guard needs a recorded reason naming the user outcome it protects at this repo's stage. A second defence that shares an operand with the first is not a second defence, and an addition names what it retires — including the guard it has just made redundant (P0, P2).

**A contract a consumer-owned file participates in ships with its migration.** Where a change moves a value, a variable's meaning, or a file's shape that a repo outside this one already carries — `harness.yaml`, the spine, a seeded rule — the change is not done until `/harness:hydrate`'s reconciliation carries the rewrite, and the evidence is a run against the **real** consumer files at the commit before their hand fix, never a scratch repo written to the new shape. A scratch repo is written by whoever is proving the point and agrees with them; the shapes that break are the ones nobody thought to write down. **The population this reaches is the repo-owned set and the generated regions inside it, plus the one stamped copy hydration refreshes, and nothing else.** The plugin's only executable inside a consumer's tree is the comment-check copy `/harness:hydrate` writes on request and rewrites from the plugin on every run, so it migrates itself and there are no other vendored plugin copies to migrate; reconciliation is hydrate's permanent job, not a transition step, and this rule never licenses adding one.

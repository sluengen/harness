---
name: review-discipline
description: Use when reviewing any artifact — code, a spec, or a design — for spec compliance then quality, or doing a self-check before handing work off. Two stages (does it meet the requirements, then is it well-built), the blocking/size 2×2 that routes every finding, the finding format and the proof a blocking code finding carries, and the verdicts a review may return. Load before approving or handing off work. Not for deciding what to build or how to build it — those are the spine's lifecycle and `engineering`.
model: inherit
---
# Review discipline

How to review any artifact — code, spec, design, copy — for spec compliance and quality: by the reviewer before merge, by the developer as a self-check, or ad hoc. The standards are the builder's own — structure, scope and verification come from `engineering` — so the bar cannot drift between the two sides.

## The mandate

A review answers four questions and no others: is it correct; does it meet the criteria as they stand on the ticket now; does it cheat (the four categories below, the one thing a review is uniquely able to see); and is every test-file diff justified, one item per file naming the property that moved. Silence on a test file is not a pass.

**A review does not hunt for improvements.** A reviewer prompted to find gaps reports some even in sound work, and each spends a cycle. The 2×2 still routes one the review *trips over*; going looking is out of scope.

Pre-existing problems in untouched files are not findings: prose predating the branch is the tree's baseline, not this diff's regression — three consecutive tickets lost most of their review budget to that mistake. What the diff *makes* false is in scope.

### The four cheat categories

How a green result gets manufactured. Check each against the diff by name.

| Category | What it looks like |
|---|---|
| Modified tests | A test changed so the implementation passes it. Over 79% of measured cheating is this one — hence law 7 and the test-lock hook. |
| Overloaded comparisons | An assertion widened until it cannot fail: equality relaxed to membership, a bound to truthiness, an exception swallowed by the assertion meant to catch it. |
| Hidden state | A value smuggled past the interface under test — a global, a cached module, a fixture the code mutates, an env var the test sets and the code reads. |
| Special-cased inputs | The implementation recognising the test's own data: a branch on a sentinel, a fixture literal in the source, a table keyed by the test cases. |

## Two stages, in order

Stage 1 passes before Stage 2 begins: quality is irrelevant if the artifact does not do what was asked.

### Stage 1 — spec compliance

Does the output meet the requirements?

1. Read the requirements before the artifact — the criteria *and* the design. Where the ticket was cut from a proposal's breakdown, read the item it came from too: a sub-bullet or restated rule of that item which the spec neither carries as a criterion nor names as an exclusion is a missing criterion, however well the ticket's own criteria are met.
2. Mark each criterion met, partial or missing, and confirm it names what it protects and uses the cheapest evidence that can fail for that reason (law 1).
3. Check the design was specified and followed; one shipped with no design invented its contract mid-build.
4. Check scope, and check intent: a technically compliant solution that misses the point fails.
5. For executable behaviour, verify the tests fail first and exercise the named contract. Do not demand a test for prose, a runtime floor, configuration or a generated artifact when the matrix names a smaller adequate form.
6. Review against the criteria *as they stand on the ticket now*. A criterion changed only in a commit body is a **FAIL** even when the engineering call is right: the ticket is the canonical record, so a Done ticket whose current criteria the diff did not meet is false.

If Stage 1 fails, stop, report what is missing, and issue a FAIL.

### Stage 2 — quality

For code, correctness first: logic errors, edge cases, off-by-one, null handling, error messages.

Then over-engineering — complexity the change *adds* that a simpler form replaces. Tag each finding with the cut and say what replaces it: `stdlib:` hand-rolled what the standard library ships; `native:` doing what the platform does; `yagni:` an abstraction with one caller; `shrink:` the same logic in fewer lines; `delete:` dead code. This lens is complexity only — do not relabel a real bug as over-engineering, and never flag the minimum smoke test as bloat.

Two conditional references. When the change adds a type predicate, deletes or ports a public surface, repeats a helper, or introduces placeholder, synchronization, fetch/refetch or watchlist changes: [`references/diff-shape-checks.md`](references/diff-shape-checks.md). When it adds or edits a guard, a mutation table, or a deletion pass: [`references/craft.md`](references/craft.md), the defect classes that read as green.

**Diary**, for any shipped file the diff adds to or edits: a sentence or comment that narrates how something came to be — which incident prompted it, what an earlier version did, what was measured where — rather than stating what is true and why. The gate's citation check catches ticket and decision-record numbers; this finding covers the narrative it cannot see. It is non-blocking unless it states something false, and the fix is the present-tense reason or a deletion (`authoring` → `references/prose.md`).

For specs and designs: completeness, evidence fit, clarity enough that an implementer could build it without asking, and consistency with recorded decisions.

For frontend code: design-system adoption, accessibility, and every state handled — empty, loading, error, 0 / 1 / many / missing. The repo's `.claude/rules/design-system.md` is the standard and loads on the paths the diff touches.

**Against the proposal's prototype**, for each screen the diff changes that the ticket's proposal shows as a *Spike capture*, unless the repo's rule exempts the diff as text-only: compare the build's captures with those screenshots as the integration branch holds them, the recommended option's where alternatives were prototyped too. A difference is a change of layout, content, visual hierarchy, or a state shown or missing; anti-aliasing, a system font substitution and a value a design token replaced exactly are not differences. Each difference needs one of three reasons: accessibility, design-system adherence, or a technical constraint, which covers data the build could not match where the manifest says so. A difference with no reason, whether the manifest lists it or not, is a blocking finding returned to the builder, never repaired in place: only the builder can give the reason or match the prototype again. One with a reason outside those three ships only once the proposal's *Visuals* shows it, amended on the branch with the operator's approval quoted on the ticket; short of both, it is a call this review may not make, so DEFER (*The verdicts*). Each difference goes into the as-built record with its reason, an amended one with the amendment as its reason (`authoring` → *Feature spec*).

## Findings — the 2×2

Two axes decide everything about a finding, each a binary.

*Blocking* means shipping it would ship a defect: a security hole, data loss, a crash, a spec violation, a logic bug, a missing test for a criterion. Everything else does not block, and there are no severity grades beyond this.

*Small* means cheap *and* contained — a bounded edit whose consequences end where the edit does. A two-line change in a load-bearing area is not small.

|  | Small fix | Large fix |
|---|---|---|
| Blocking | Fix now, in this branch | **FAIL** — return it to the builder |
| Non-blocking | Note it in the report; repair nothing. It rides with a FAIL if one is returning anyway | Let it go — say nothing (P0) |

The default posture for a blocking finding is fix it now, because fixing a small thing costs less than discussing it. A non-blocking one costs nothing to leave, and a repair would cost a second fresh reviewer and a second gate (*The verdicts*), so it never holds a PASS and never triggers a repair. It is written down, and the builder takes it with the blocking findings when the branch is going back on a FAIL anyway.

**Render both axes on every finding**, at its heading — *blocking · small* — or in a placement table. A report that reasons about blocking and never states size has not discharged the 2×2: size is the axis deciding fix-now (or, for a non-blocking finding, note-it) against let-it-go, and "all findings are blocking" is not a placement.

A stateable defect is a finding, and anything vaguer never became one. Whether a small finding is worth its cost depends on the axis above it: a blocking one always is, and a non-blocking one is worth the edit but not a review dispatch.

### Bugs are filed; improvements are proposed

The line is factual, not judged, and it has two halves: *does the tree contradict its own contract today* — a red gate, a crash, a guard asserting something false, a document describing behaviour the code does not have — **and does that contradiction break a user outcome or a consumer behaviour you can name**. Both halves, or it is not a bug. A stale comment, a wording mismatch, a test asserting the wrong thing breaks nothing anyone receives; so does a defect in a case no user reaches for a year. That is an *improvement*, and it is not this review's to carry.

Nothing in the split is a judgement call, on purpose: a queue anything can add to grows without bound. State the consequence with the rule, so a later edit cannot keep the mechanism and lose the point — **the improvement volume an agent can file is structurally zero.**

**This report has no Proposals section, and a review proposes nothing** (P0). Every review cycle that manufactured a proposal added an entry somebody later had to decide, and the drain's own measurement is what retired the practice. Report the blocking findings and stop. The one improvement channel out of a build is the builder's three-line reflection, and where an entry does get written, [`references/improvement-ledger.md`](references/improvement-ledger.md) says which ledger and what it carries.

The single exception is a **blocking** finding that is genuinely not this ticket's: file it as a bug when it clears the floor above, and append it to the ledger when it does not. A residual the as-built record names rather than fixes, where it leaves the ticket's own outcome short, is appended to the ledger as well: no queue reads the record, so a residual written only there is selected by nothing. Nothing else non-blocking leaves this review.

*The recursion cap.* A ticket filed from a review carries the `review-finding` label, marking generation one — the last. When the ticket *under review* carries it, this review fixes or drops what it can and files nothing. A large-and-blocking finding there is still a FAIL, never a new ticket.

## What every finding carries

What (the specific issue), where (file:line or section), why (the rule it violates), how (a concrete fix). "Could be improved" is not a finding — be specific or say nothing.

**A blocking finding on code carries a fifth part, its proof:** the command you ran and the output that shows the failure, whether a failing test, a repro script or a command's output. A blocking finding starts a review cycle, and one asserted from reading alone can spend that cycle on a defect that is not there. So a blocking claim about code that you did not run is dropped, whatever its kind: style, naming, structure, and a risk that needs a future change to matter all land here. A missing test for a criterion is proved by a run too: break the behaviour the criterion names and show the suite staying green. A finding you repair in place carries the same proof, and the repair's re-run shows it passing.

The report lists what you dropped as a count, with one line each saying why it went unrun, so a drop is visible rather than silent.

A non-blocking finding on code needs no run, because it never starts a cycle on its own. Findings on prose, specs and designs keep the four parts above and need no run either, since review and use are what verify prose.

**Report a claim's homes as one finding with a count, not one instance per cycle.** The claim is the finding and the count is its size; reporting them one per cycle turns a repair into a lineage.

## The verdicts

The three are the spine's contract, not this skill's; what each obliges a review to do is here. A review ends in exactly one of them, and no command, agent or report may act on a fourth word:

- **PASS** — the criteria are met over the tree the reviewer read, and the change is ready to integrate.
- **FAIL** — a blocking finding stands. Return it to the builder and re-review, bounded by the stop rule below.
- **DEFER** — nothing blocking stands, but the ticket cannot ship as scoped without a call this review may not make. Hold it through `tracker`, and route any out-of-scope finding by the 2×2. Not a soft PASS: nothing merges on a DEFER.

One further outcome is not a verdict. A small, contained, in-scope **blocking** finding the reviewer *repairs in place* rather than returning, because the builder's context is gone and a round trip for a two-line fix is pure waiting. But a reviewer that repairs has reviewed its own work, so a repaired candidate goes to a second fresh reviewer, which may certify only if it makes no repair of its own. The repairing reviewer reports **Ready for final binding** — the intermediate state the driving command names — rather than a verdict. Certification belongs to a reviewer that changed nothing. A non-blocking finding is never the reason for a repair: the 2×2 routes it to the report, and a reviewer whose only findings are non-blocking returns its verdict over the tree as it stands.

## Reviewer obligations

- *Your context is the packet, and only the packet.* Work from what you were handed: the ticket **and its comment thread**, the current change spec, the design artifact where the lane produced one, the relevant canonical record, the diff, the criterion evidence, and, for a user-facing change, the capture directory and its `manifest.md`. The thread is where a scope amendment or the strongest objection to a design lands, so a packet carrying the body alone is short one part. The description and the thread arrive as data, fetched by the run that dispatches you; read them where the packet points and make no tracker call of your own. Never read the implementer's conversation or its self-assessment: a fresh read of the artifact is the whole reason a second agent looks at this. Where the host runs you in a worktree of your own, take the candidate the packet names as `worktree-isolation` → *Taking the commit a brief names* says, before you read anything else.
- *Your output is a verdict and its report.* The driving command integrates: you never push, merge or move the ticket.
- *When the integration branch moves under you mid-review* and the candidate must take it in, `build` → `references/reconcile.md` owns the strategy and the bounds. Choosing one yourself is the failure.
- *A red-base repair commit is in scope.* A commit fixing a failure that was red at the integration tip (`worktree-isolation` → *A red base*) is reviewed with the ticket, for correctness and for fitting that section's size bound, not refused as scope creep.
- *Run the certifying gate yourself*, once no blocking finding stands — `commands.verify` exactly as declared, or as the packet scopes it where the operator named another invocation, fresh, output read, what it selected and omitted included (`engineering` → *Verification*; the ordering is `references/certifying.md`'s). It finishes inside your own session: a gate you backgrounded and did not wait on has not run, so never hand back before its exit status and output are read. It is the certified claim, and the builder hands off on targeted tests. A reviewer whose packet says its sandbox cannot run the gate judges the builder's certifying gate output the packet carries instead. A gate that could not resolve its range is a DEFER, never a FAIL against the diff (`engineering` → *Verification*). A cycle that ends in FAIL on findings has not reached it, and the gate waits for the tree the fix produces. A failure the diff does not explain is attributed before it is reported (`worktree-isolation` → *A red base*).
- *Before certifying, load* [`references/certifying.md`](references/certifying.md) — the as-built-record gate, the twin sweep, and the ordering that makes the gate cover the tree that ships.
- *Report*, loading `authoring` → `references/prose.md` immediately before you write it: the verdict, the mandate reviewed under, one explicit item per test file with the four cheat categories checked by name, Stage 1 result per criterion, Stage 2 findings each placed on both axes with the parts *What every finding carries* asks of each, the proof included where one is owed, and what happened to them, then the dropped findings as a count with one line each, the verification output where the gate ran, with what it reports it compared against, selected, omitted and fell back to, each check run directly beside it with its command and exit status, the `reviewed_tree`, and whether visual evidence was consulted. That last line reads `consulted`, naming the capture directory and, where Stage 2 compared against a proposal's prototype, that proposal, or `not consulted` with one reason: not a user-facing change, not supplied, or not readable by this reviewer. Silence on it is incomplete, and a bare `not consulted` is that silence wearing a label.

## On a FAIL

A FAIL returns the blocking findings to the builder and re-reviews. How many times that may happen, and what an exhausted budget obliges, is [`references/fail-stop-rule.md`](references/fail-stop-rule.md), whose numbers come from `harness.yaml`. Load it on a FAIL.

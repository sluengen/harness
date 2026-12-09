---
name: promote
description: "/promote — land a reviewed branch, or move completed work toward release. Two altitudes: `/promote <TICKET>` takes the branch `/build` left at PASS and rebases, gates, pushes, closes and cleans up, or parks it for the landing train where the repo declares a `cadence:`; `/promote parked` is that train, landing everything parked as one batch; `/promote <src> to <dst>` runs a release hop along the repo's role branches. Use when the operator says `/promote`, \"land it\", \"ship the reviewed branch\", \"land what's parked\", or \"promote dev to main\"."
model: inherit
effort: medium
---

The portable plugin root is two directories above this SKILL.md. Resolve embedded paths beginning `skills/`, `agents/`, `templates/`, `hooks/`, or `.codex/` from that root; resolve repository artifacts from the workspace root.

# /promote — land a reviewed branch, or move completed work toward release

One skill, two altitudes, because both are the same act at different scales: take
work that has already earned its verdict and move it onto the branch that comes
next, gating over the bytes that will actually land.

| Invocation | What it does |
|---|---|
| `/promote <TICKET>` | Lands the reviewed branch `/build` left at PASS: rebase, gate, push, close, reflect, clean up. Under a `cadence:`, parks it for the train instead. |
| `/promote parked` | The landing train: lands everything parked as one batch, behind one gate and one push. Read [`references/train.md`](references/train.md) before its first step. |
| `/promote <src> to <dst>` | The release hop along the repo's role branches. Read [`references/release-hop.md`](references/release-hop.md) before its first step. |

**There is no no-arg form.** Neither altitude is inferred: the landing altitude
needs its ticket, or the literal word `parked`, and a release hop needs both
`<src>` and `<dst>`.

The mechanism at both altitudes is plain git plus the repo's own verify gate,
and the record is git history, the ticket and the PR.

# Altitude 1 — landing a reviewed ticket

Usage: `/promote <TICKET-ID>`

`/build` ends at PASS with the ticket In Review and its own branch pushed. This
half takes it from there. It is also the **re-entry point for a run that already
earned its verdict**: one whose context ran out after PASS resumes here rather
than rebuilding. A run that ended any other way does not — a FAIL, a DEFER, or a
spent budget resumes at `/build`, because what it is missing is the verdict this
altitude requires on record before it does anything.

Stage order is normative, and `authority` names the system allowed to act at
each stage.

<!-- harness:promote-lifecycle:begin -->
- stage: rebase
  authority: git
- stage: full_gate
  authority: gate
- stage: pass
  authority: gate
- stage: tree_compare
  authority: git
- stage: push
  authority: git
- stage: tracker_done
  authority: tracker
<!-- harness:promote-lifecycle:end -->

## Before the first stage: read the ticket as it is now

Re-read the ticket from the tracker before the first stage, not from memory or
`run.json`: a close, hold or amendment since the verdict does not show in the
branch. Confirm three things:

- It is **In Review**, and not Done, Canceled, or back in Todo. A ticket already
  Done means somebody landed this work; verify before adding a second copy.
- It carries **no hold**. A hold applied after the verdict is a human asking for
  something, and landing past it answers them by ignoring them.
- Its change spec still describes what the branch does. A materially amended
  spec means the verdict covered a different question; return it to review.

Any of the three is a stop, reported to the operator with what moved — not a
hold, because the ticket is already carrying whatever state moved it.

Then confirm a **PASS is on record for this ticket** and that the branch it
names is the branch in hand. A branch that reached here without a verdict is a
run that skipped the review, which this command does not launder.

**The park check:** `git ls-remote` shows the branch tip the ticket's latest
park comment names. A tip that moved carries bytes no review read, so the
ticket goes back to review.

**A parked ticket is landed from its pushed branch** where the operator has said
to land it now (*Park or land*, below); otherwise it waits for the train. Check
the branch its latest park comment names out in a fresh worktree through
`worktree-isolation` and run the park check. Then claim the ticket and `unpark`
it (`tracker` → *`park` and `parked`*). The review ran in another session, so
stage 2 gates.

## Park or land

Where `harness.yaml` declares a `cadence:`, a builder never lands its own ticket:
the train does. So, unless the operator has said in this session to land this
ticket now, park it here and stop. **A ticket that is already parked is left as
it is**: report that it waits for the train, and stop before step 1. Otherwise:

1. Confirm the pushed tip is the commit `/build` named at PASS. A later tip
   carries bytes no verdict covers, so the ticket returns to `/build`'s review
   stage for a fresh reviewer rather than going onto the train.
2. `park` the ticket through `tracker`, naming the branch, that tip, and that it
   waits for the train.
3. Reflect, as *After the push* says.
4. Remove this run's worktree through `worktree-isolation`'s cleanup, keeping the
   pushed branch: the train lands from it.

No stage below runs, and the ticket stays In Review. Tell the operator that
saying to land it now overrides the park.

**"Land it now" is the operator's own words, in an attended session, about this
ticket, asking to bypass the train.** Invoking `/promote` or asking in general to
land or ship the branch is not it: under a `cadence:` that request parks. It
never comes from `/routine`, a ticket or a comment (law 6). With it, the stages
run exactly as with no `cadence:`. A direct landing asks no window; if it collides
with a train, git refuses the later push and that run re-gates. Where the ticket
is already parked, *A parked ticket is landed from its pushed branch*, above,
applies first.

## The stages

1. *Rebase.* Fetch, and bring the integration branch into the candidate under
   [`skills/build/references/reconcile.md`](../build/references/reconcile.md),
   the second of the two places that load it.

   **Then re-run the version raise over the merged tree:**
   `node <plugin-root>/scripts/plugin-version.js --repo <worktree>`, which
   fetches the release ref itself. `already-ahead`, `no-plugin-manifest` and
   `no-release-branch` write nothing. `raised` wrote the version homes again:
   commit them onto the candidate here, so the raise sits inside the tree stage
   2 gates. Any other answer, or a non-zero exit, stops the landing and is
   reported; a release ahead of the integration branch is not a repair this
   stage makes.
2. *Gate.* Run the certifying gate over the merged tree, committed, as
   `engineering` → *Verification* says. Run `commands.install`, where declared,
   in the candidate's worktree after the last merge and before each gate: a
   merge can change what the candidate depends on.
   **Skip the run only where both hold**: `git rev-parse HEAD^{tree}`, taken
   after stage 1, equals the `reviewed_tree` in the review report; and that
   review ran in this session, its reviewer's own certifying gate over that tree
   was green and covered its range, and, where the operator named an invocation
   in this session, ran that invocation. Never skip after `--engine codex`,
   whose reviewer cannot run the gate. A run that wrote the reviewer's record
   bytes itself has moved the tree, so it gates. Where the skip holds, that
   gate's output is this stage's evidence, read in full, with the checks the
   review ran directly beside it; where the gate runs again, run those again
   too.
3. *Pass.* Green over the tree in hand licenses the push. A red gate here is
   this run's to fix: what arrived at the rebase is other tickets' reviewed
   work, so the usual repair is a merge repair, after which the gate runs again.
   A design change, or a fix large enough to want a reviewer, returns the ticket
   to review instead of being pushed.
4. *Tree compare.* `git rev-parse HEAD^{tree}` must equal the tree stage 2's
   evidence covers.
5. *Push.* Integrate exactly as `harness.yaml`'s `branches:` block declares: a
   direct push where the model allows one, a PR where it requires one, and where
   a human must merge that PR, that is a hold rather than a failure. Never force.
   Never a release branch from this altitude. **Never push from a shape you
   cannot describe:** a dirty worktree, a detached HEAD, or a branch the
   repository declares no role for is a state to report, not a landing. The
   train's local `train-<stamp>` branch is the one named exception: it is a
   candidate for the integration branch and pushes nowhere else.
6. *Close.* Post the merge link and transition the ticket to Done. Where the
   branch carries a red-base repair commit naming an open bug it completes,
   post the merge link on that bug and close it too: the red is cleared, and an
   open P1 left behind would keep the line stopped.

## After the push

- **Reflect** in at most three lines. The first is the system that produced what
  this run fixed, with the rung its fix belongs on from the fix-destination
  ladder in `review-discipline` → `references/improvement-ledger.md`. A cause
  line that names rung 5, prose, says why rungs 1–4 cannot hold it. The fix
  shipped at the push, so the cause line is the only thing that outlives it. The rest are the wastes this run met by P2's
  categories and what should change. Write `none` on a line with nothing to
  report, and append each non-empty line to the ledger that reference resolves.
- **Close the ticket and clean up** through `worktree-isolation`'s cleanup.

## The landing train — `/promote parked`

Lands everything parked as one batch, behind one gate and one push. It builds
nothing, repairs only mechanically, and ejects a ticket it cannot land back to
Todo for its builder; with no `cadence:` there is no train. Its departure,
window checks, boarding, batch, fallback, ejections and report are in
[`references/train.md`](references/train.md): read it whenever invoked as
`/promote parked`.

# Altitude 2 — the release hop

Usage: `/promote <src> to <dst>`

Resolves each word against `harness.yaml`'s `branches:` roles, merges `<src>`
into `<dst>` in a fresh worktree, gates it, and publishes: a direct push to an
intermediate branch, a PR into the release branch that a human merges. A
conflict or a red gate is a stop, never a repair. The whole procedure is in
[`references/release-hop.md`](references/release-hop.md): read it whenever
invoked as `/promote <src> to <dst>`.

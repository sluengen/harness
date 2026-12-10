---
name: build
description: "/build — take one ticket from Todo to a reviewed branch: worktree, grounded change spec, test-first build, rebase, independent review, PASS. Use when the operator says `/build <TICKET>`, \"build TICKET-123\", \"implement that ticket\", or \"finish and ship it\". Handed an umbrella, a ticket whose children carry the work, it runs the umbrella's close-out audit instead of a build. It stops at PASS and hands the branch to `/promote`, which lands, closes and cleans up. Not for filing work (`/capture` and `/propose` do that), not for a one-line fix that needs no ticket, and not for moving branches toward release on their own (`/promote`)."
model: inherit
effort: high
---

The portable plugin root is two directories above this SKILL.md. Resolve embedded paths beginning `skills/`, `agents/`, `templates/`, `hooks/`, or `.codex/` from that root; resolve repository artifacts from the workspace root.

# /build — implement, verify and review a ticket

Usage: `/build <TICKET-ID> [--engine codex]`

The lifecycle's first half, attended or unattended. Review standards and the cycle stop rule are `review-discipline`'s, the build method and verification are `engineering`'s, and isolation is `worktree-isolation`'s. It has no wall-clock budget: it stops where `review-discipline` says to stop.

**It ends at PASS and lands nothing:** `/promote <TICKET>` takes the reviewed branch from there.

## 1. Set up

1. Read `AGENTS.md` and `harness.yaml`. Before any tracker write, check the andon cord and report a stopped line unless this is the cord; ask whether this host already holds the ticket (`worktree-isolation` → *Creating the worktree*). Open the ticket and stop, having written nothing, if it is Done, cannot be found, or names an unmet dependency (a parked blocker is not one: step 5 reads it). **Where `open` shows the ticket has children, it is an umbrella:** load [`references/umbrella-close-out.md`](references/umbrella-close-out.md) and run it instead of the steps below.
2. **Settle any hold, then transition and claim.** Where the ticket is assigned to a human with `input` or `operator`, load [`references/held-ticket.md`](references/held-ticket.md) before any write. Naming a held ticket is not answering its hold. Re-read the ticket immediately before the transition (`tracker` → *The andon cord*). Where it carries a live claim this run did not write, stop, unless the operator named this ticket in an attended run: then report the claim and take it over, naming it. Transition to In Progress with the claim, naming the branch step 6 will cut and any hold cleared and what cleared it.
3. **Refuse a change spec still carrying `[NEEDS CLARIFICATION: …]`.** Name the line. Attended, ask it. Unattended, hold it `input` and return it to Todo, since an In Progress ticket nobody can build is invisible to both the queue and the operator.
4. Cut the worktree off the integration branch, detached, and stop short of the branch cut (`worktree-isolation` → *Creating the worktree*). Everything after this happens inside it.
5. Complete the change spec on the ticket, grounded in current reality (`authoring` → *Grounding — measure it, do not recall it*). Ground from inside the worktree, so the bytes read are the tip the branch will be cut from; a fetch moves the remote-tracking ref and leaves the files where they were.
   - Where a blocked-by sibling has landed, or a related one is parked, read the diff it carries and re-state every criterion on a surface it touched. This ticket may build on a parked sibling's commit, named in the review packet, and then lands after it.
   - Where the linked proposal's *Visuals* labels a screen this ticket changes as *Spike capture*, load [`references/prototyped-screens.md`](references/prototyped-screens.md) now and again at build.
   - Require the grounding brief to mark each claim measured or carried forward, and admit as grounding only what this run can trace to a `path:line` or a measured value; label the rest as carried forward. A grounded-looking spec is what stops everyone downstream from checking. Skip the grounding sub-agent where the facts have been read this session.
   - Load `skills/authoring/references/prose.md` immediately before writing the spec.
   - If the work is unconfirmed or too big for one change, `/propose` it instead, removing the worktree first.
6. Cut the branch (`worktree-isolation` → *Creating the worktree*). A ticket carrying an `ejected:` comment from the landing train loads [`references/ejected.md`](references/ejected.md) and checks its branch out instead. Push the branch at once and after every commit, because a commit that exists only in a local worktree dies with its container, and the claim names the branch a later run looks in.
7. Run `node <plugin-root>/scripts/plugin-version.js --repo <worktree>` and read the JSON it prints. A non-zero exit stops the run, because content shipped at the released version reaches no consumer.
8. Write `.harness/run.json` with `node <plugin-root>/scripts/run-state.js set key=value … --repo <worktree>`, never by hand: fields, stages and resume rules in [`references/run-state.md`](references/run-state.md). `reviewed_tree` comes from `git write-tree` in the caller.
9. Resolve the review engine. Claude is the default; `--engine codex` loads [`references/codex-review.md`](references/codex-review.md).

## 2. Build

- *You are the builder.* Dispatch a `dev` only when the diff would flood this context or the feature lane wants a fresh one; a hand-off buys isolation, never independence. Commit the build, locked tests included, and name that commit in the brief (`worktree-isolation` → *Taking the commit a brief names*). The lock does not reach the dev's worktree, so take the result by fast-forward only once `node <plugin-root>/scripts/lock-coverage.js --repo <worktree> --changed <dispatched> <returned>` exits 0; a non-zero exit names the frozen tests the hand-back changed, refuses it, and returns the run to `tests`.
- *Feature lane first:* dispatch `architect` with the grounded spec and the as-built record. Put the returned design in the change spec's Design section on the ticket, never in the tree and least of all under `paths.proposals`, because the architect's worktree is torn down when it returns. A design that contradicts the spec amends the acceptance criteria on the ticket before implementation, with a comment naming the criterion it overturned (`authoring` → *The same obligation binds whoever amends someone else's ticket*). A design stage that produces nothing usable twice ends the run on DEFER, naming the design stage.
- *Tests first, checks, then lock.* Author the failing tests at stage `tests`, RED for the right reason (`engineering`). Before the lock, list every observable value this change alters and run each check the repo declares over the test files that measure them. The list is what finds the operand you would otherwise miss, because its assertion is green until the change lands, and after the lock you may no longer fix the test. Report what the lock does not cover before you set it: run `node <plugin-root>/scripts/lock-coverage.js --repo <worktree>` and put what it prints, the declaration's state and the tracked test-shaped files it leaves ungoverned, in the hand-off. A coverage gap is reported, not a stop. Then arm the lock as [`references/run-state.md`](references/run-state.md) says, before the first line of implementation. Moving or renaming a governed test is editing it.
- Where the implementation lands under the declared test roots, or the expected values can only be measured by running it, load [`references/test-lock-paths.md`](references/test-lock-paths.md) before stage `tests`.
- The builder's brief carries one sentence verbatim: *if the criteria contradict each other or cannot be met honestly, stop and say so*, returning as DEFER. Raising the lane is not a substitute for the protected-area hold; the diff trips it, not the spec's list.
- A user-facing change also renders visual evidence and answers every state, under the repo's own `.claude/rules/design-system.md`.
- Where the build probes its artefact with sub-agent rounds, load [`references/probe-rounds.md`](references/probe-rounds.md).
- Post a non-blocking question for the operator as a `tracker` `comment` on the parent umbrella, or to the `ledger` where there is none, never on the ticket, because a close-out reads children's state and records, not their comments. A question the work cannot be right without is a hold instead.

## 3. Rebase, review, PASS

Stage order is normative. The `authority` field names the system allowed to act at that stage.

<!-- harness:build-lifecycle:begin -->
- stage: in_review
  authority: tracker
- stage: rebase
  authority: git
- stage: substantive_review
  authority: reviewer
- stage: pass
  authority: reviewer
<!-- harness:build-lifecycle:end -->

- Transition to In Review, then take the integration branch in under [`references/reconcile.md`](references/reconcile.md), so the reviewer reads the branch as it will land.
- Commit the candidate, record `reviewed_tree`, and name the commit in the packet. Take a reviewer's record as `review-discipline` → `references/certifying.md` → *Close the candidate before you certify it* says. A reviewer that returns no verdict certified nothing: leave any commit it made untaken (`review-discipline` → `references/fail-stop-rule.md`). Where this run cannot dispatch a sub-agent, stop at `substantive_review` as [`references/run-state.md`](references/run-state.md) says.
- Dispatch a fresh `reviewer` per cycle with the packet `review-discipline` → *Reviewer obligations* defines, never this conversation and never its procedure. Fetch the ticket through `tracker`'s `open` into `.harness/ticket.md` each cycle and hand over the path, so the context that wrote the spec does not retype it; if that read fails, stop. A packet carries context, scope and the tree. The change and feature lanes dispatch the same `reviewer`: the feature lane gets its depth from the design stage and the as-built record.
- The reviewer runs the certifying gate and writes the as-built record under `review-discipline` → *Reviewer obligations*; on `--engine codex`, [`references/codex-review.md`](references/codex-review.md) says what the builder runs instead.

## 4. Hand off, or hold

- *PASS* ends this command. Push this ticket's branch, never the integration branch, and leave the ticket In Review. Name the branch and commit only as read back from git (`git rev-parse --abbrev-ref HEAD`, `git rev-parse HEAD`) and the push's confirmation, never from memory: a declined tool call or a hook refusal leaves the remembered commit intact and wrong. File a child for each criterion whose evidence can only follow landing and each limitation the reviewer says needs one; then invoke `/promote <TICKET>`.
- *FAIL.* Hand the findings to a fresh implementation pass and re-run the required stages. A finding that attributes a red gate to the integration tip goes to `worktree-isolation` → *A red base*. A FAIL that spends the cycle budget goes on operator hold under `review-discipline` → `references/fail-stop-rule.md`.
- *DEFER.* Push the branch, hold the ticket `input` with the reason and every carried-forward finding, and say in the run's summary what it waits on.
- *Resuming a held or deferred ticket* follows [`references/run-state.md`](references/run-state.md) → *Resume*.

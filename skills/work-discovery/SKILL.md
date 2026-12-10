---
name: work-discovery
description: Use when a run must choose its own next ticket off the Build queue rather than being handed one — reading the queue, checking the andon cord, ranking candidates, judging whether the top one is ready to build, and deferring it when it is not. Reach for it on "run a routine tick", "pick the next ticket", "what should I work on next", "is anything actionable". `/routine` owns a tick's control flow; this skill owns the judgment inside it. Not for building a ticket somebody named (`/build`), not for deciding whether work should exist or which lane it takes (the spine's lifecycle and `authoring`), and not for the tracker calls themselves (`tracker`).
model: inherit
---
# Work Discovery

This skill is the judgment an unattended run uses to choose its next ticket and decide whether it is ready.

## The queue

Work off the Build queue at the address `tracker` resolves from `harness.yaml`. Consider only Todo tickets: In Progress and In Review belong to another run unless its claim has aged out (*Stale runs*).

**Read the queue with one command:** `node <plugin-root>/scripts/queue-read.js --repo <checkout>`. It prints the snapshot every step below reads: the open queue with each ticket's state, kind, priority, relations and parent, the cord, the unpriced bugs, the stateless and in-flight tickets with their claims, and every read it could not complete. It retries an issue read that stopped at its limit once at twice the limit, and sizes the board read from the count the board reports, so Done history never fills the limit. A tracker it does not read refuses with no snapshot; build the same snapshot from `tracker`'s reads then, with the fields the script's header lists, and rank it the same way. Re-run it after any write this tick makes to the queue.

## Andon — an open P1 bug stops the line

Run this check **before ranking anything**. The snapshot's `cord` is the read `tracker` → *The andon cord* defines: `pulled` lists the open bugs whose priority reads back as P1, and `clear` is the only answer that lets the tick go on.

While a cord is open it is the only ticket this skill may return, and the limit step does not run. The line being stopped is one question; whether this run repairs it is a second, and *A claimed cord* answers it.

Where `cord.status` is `unreadable` or `incomplete`, stop the tick and name which it was, from `unreadable` (the read that failed and what it returned) or `reads` (the read that still stopped short after the retry): ranking cannot see a cord it could not read, so a run that degrades to ranking walks past an open P1 bug and says nothing.

Name each open bug in `unpriced`, once, so the operator can price it; it stops nothing. Under a stopped line, *What a stopped tick outputs* governs instead, and nothing is named.

### A claimed cord is somebody's repair

A cord another run is repairing stops the line for this run too: the open cord settles that. The claim answers only the second question, whether this run repairs it, and a second repair of one defect doubles the build, review and landing. Each cord ticket carries its `claim`, with the status `tracker` → *The andon cord* defines.

- **A live claim.** Report the stopped line and return no pick. This is the one case where the cord is not this run's to start.
- **A parked cord.** Its fix waits for the landing train: report the stopped line, the park's age and its branch, and return no pick.
- **A stale claim.** The cord is this run's pick, judged for actionability like any other.
- **No claim.** The cord is the pick.

### What a stopped tick outputs

When the cord is pulled, or a cord field will not read, the run reports three things: which cord (the ticket, or — where no ticket could be identified at all — the field the tracker refused, or the read that stopped at its limit), what would clear it — a live claim names the repair already running and how old its claim is — and that nothing was started.

**Produce nothing else.** Do not rank the remaining tickets, do not name a front-runner, and do not offer a likely next pick for a later tick, even as a table, a shortlist, or an aside. Nobody is permitted to act on a ranking made under a stopped line, and publishing one is exactly how an andon rule quietly becomes a ranking tweak.

Two consequences, where the rule usually gets dropped:

- **A held P1 bug is still the cord.** It is not this loop's to pick — a held ticket is always skipped — but it is also not permission to start something else. Report the stopped line and stop; the operator clears the hold. A cord that a hold releases is not a cord. A hold outranks a claim in that report, live or stale: the hold is the half a human has to clear.
- The cord itself still has to be actionable, and one that is not does not release the line. Judge it by Actionability below like any other pick. Where an ordinary ticket that cannot be actioned is deferred and the loop moves to the next candidate, this one is deferred and **the tick stops**.

## The limit — normalise, then pull

Run this after the andon check and before ranking, every tick: nothing else pulls from Backlog.

1. **Count the project's queue** and its free slots (spine *The queue and its limit*).
2. **Normalise a project over its limit.** Move the lowest-ranked Todo tickets (the ranking's `order`, read bottom-up) to Backlog through `tracker`, and report what moved.
3. **Pull, while a slot is free.** Take the project's highest-ranked **Backlog** ticket whose blockers are all closed and which is itself a buildable unit — ranked by the same steps below — move it to Todo through `tracker`, and repeat until no slot is free or no eligible Backlog ticket remains.

   Never pull a container (a ticket with children, per `tracker` → `open`): it has no diff of its own. Pull its first actionable child, judged by *Actionability* below, or skip it and take the next candidate.

   Where `queue.project_field` names a field, so the queue spans more than one project, read [`references/multi-project.md`](references/multi-project.md) before opening a project.
4. Then rank Todo, including anything you just pulled.

## Stale runs — report a ticket in flight whose claim has aged out

Run this beside step 1 of the limit. Name every unheld ticket in `in_flight` whose `claim.status` is `stale` or `none`: id, state, claim age, branch. Where `claims` is `undeclared`, no claim exists to age out: name every unheld in-flight ticket with its id and state, and say the repo declares no claim bound. An In Review one is a reviewed branch that only `/promote <ticket>` lands. The report carries this whatever else the tick does; under a stopped line, *What a stopped tick outputs* governs instead.

**Name, too, each ticket in `stateless`**, with its claim and branch where it has them: an unheld open ticket with no state on the board, which no state-scoped read will ever find.

Report a `parked` ticket as landable work (its park's age and branch), not as stranded.

**Report these and touch nothing** — not the ticket, not the branch: a claim's age suggests a dead run but cannot prove one. An operator who reads the line decides whether to resume it, and a stale claim on the cord is the one case handled elsewhere (*A claimed cord is somebody's repair*).

## Ranking — the next most logical ticket

With no P1 bug open, pick the single next most logical Todo ticket: `node <plugin-root>/scripts/rank.js --snapshot <file>` over the snapshot, `--state Backlog` for the limit step's pull. It drops every ticket with an open blocker, then orders by priority with every unpriced ticket after every priced one, then by the longest `blocking` set, then by the parent with the fewest open children, then by ID, and prints `pick`, the full `order`, and `decided_by`, the key that separated the pick from the runner-up. It refuses to rank a snapshot that is incomplete, names a failed read, or has a cord that is not `clear`, and prints no order then.

Report from its answer what the operator acts on: every ticket in `unpriced_passed_over`, so the operator can price it, and, where `decided_by` is `close-out`, the parent and its open-children count from `close_out` (P3: finish before starting).

Take one ticket and test it for actionability before reaching for the next.

## Actionability — is this ticket ready to build?

A ticket is wholly actionable when an agent can start it cold and know what done looks like: the goal is stated, the acceptance criteria are checkable, and nothing it depends on is still open. Judge it against `authoring` — a change spec needs problem, approach, and acceptance criteria.

**And its premise still holds.** All three tests above pass on a ticket whose reason for existing evaporated after it was filed, because nothing re-reads the premise. So ask one more question: **has anything landed on this ticket's surface since it was filed** — the files it names, the decision it assumed open, the criterion it says is unmet. Where nothing has, the ticket stands and the question cost one look. Where something has, re-state the premise in one line against the tree as it is now, and **cancel the ticket where the premise has dissolved** rather than building it: a criterion another ticket already satisfied, a defect already fixed under another id, a decision since made the other way.

Ask only when something has landed on the surface, so most tickets cost one look; the builder still grounds the spec in full once it starts.

**And it is worth its own run.** If the ticket is smaller than a build run costs (`AGENTS.md` → *Lanes*) and an unstarted ticket on the same surface could join it, extend this one, cancel the other as absorbed, and build the combination.

If it is actionable, return it as the pick.

If it needs a decision, a detail, or an open dependency, do not guess: hold it through `tracker`'s `hold`, naming what it needs, and take the next candidate.

## Held tickets

A ticket assigned to a human is never this loop's pick, in any state (spine *Holds*), and is not re-litigated every tick.

## Return path — when a held ticket is clearable

What makes a held ticket clearable, what *released* means, and what an answer can call for beyond it: read [`references/return-path.md`](references/return-path.md) when clearing a held ticket.

## When nothing is actionable

If nothing is wholly actionable, report an empty queue and invent no work.

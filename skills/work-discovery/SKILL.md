---
name: work-discovery
description: Use when a run must choose its own next ticket off the Build queue rather than being handed one — reading the queue, checking the andon cord, ranking candidates, judging whether the top one is ready to build, and deferring it when it is not. Reach for it on "run a routine tick", "pick the next ticket", "what should I work on next", "is anything actionable". `/routine` owns a tick's control flow; this skill owns the judgment inside it. Not for building a ticket somebody named (`/build`), not for deciding whether work should exist or which lane it takes (the spine's lifecycle and `authoring`), and not for the tracker calls themselves (`tracker`).
model: inherit
---
# Work Discovery

This skill is the judgment an unattended run uses to choose its next ticket and decide whether it is ready.

## The queue

Work off the Build queue at the address `tracker` resolves from `harness.yaml`. Consider only Todo tickets: In Progress and In Review belong to another run unless its claim has aged out (*Stale runs*).

## Andon — an open P1 bug stops the line

Run this check **before ranking anything**. Read the cord as `tracker` → *The andon cord* says: what the cord is, the positive read, completeness, and the unpriced set.

While a cord is open it is the only ticket this skill may return, and the limit step does not run. The line being stopped is one question; whether this run repairs it is a second, and *A claimed cord* answers it.

A cord read that stopped at its limit gets one re-read at a higher limit, and until that re-read finishes nothing is ranked and no later pick is planned. If the cord read is refused, cannot find the priority field, or is incomplete after the re-read, stop the tick and name which of those it was: ranking cannot see a cord it could not read, so a run that degrades to ranking walks past an open P1 bug and says nothing.

Name each open bug the cord read left unpriced, once, so the operator can price it; it stops nothing. Under a stopped line, *What a stopped tick outputs* governs instead, and nothing is named.

### A claimed cord is somebody's repair

A cord another run is repairing stops the line for this run too: the open cord settles that. The claim answers only the second question, whether this run repairs it, and a second repair of one defect doubles the build, review and landing. Read the claim as `tracker` → *The andon cord* defines it.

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
2. **Normalise a project over its limit.** Move the lowest-ranked Todo tickets (the ranking below, read bottom-up) to Backlog through `tracker`, and report what moved.
3. **Pull, while a slot is free.** Take the project's highest-ranked **Backlog** ticket whose blockers are all closed and which is itself a buildable unit — ranked by the same steps below — move it to Todo through `tracker`, and repeat until no slot is free or no eligible Backlog ticket remains.

   Never pull a container (a ticket with children, per `tracker` → `open`): it has no diff of its own. Pull its first actionable child, judged by *Actionability* below, or skip it and take the next candidate.

   Where `queue.project_field` names a field, so the queue spans more than one project, read [`references/multi-project.md`](references/multi-project.md) before opening a project.
4. Then rank Todo, including anything you just pulled.

## Stale runs — report a ticket in flight whose claim has aged out

Run this beside step 1 of the limit. Name every unheld In Progress or In Review ticket whose claim is stale or absent (`tracker` → *The andon cord*): id, state, claim age, branch. An In Review one is a reviewed branch that only `/promote <ticket>` lands. The report carries this whatever else the tick does; under a stopped line, *What a stopped tick outputs* governs instead.

**Name, too, each unheld open ticket that has no state on the board**, with its claim and branch where it has them: no state-scoped read will ever find it. The open-queue read the andon check already takes gives the set: that read, less every ticket the state read returned.

Report a `parked` ticket as landable work (its park's age and branch), not as stranded.

**Report these and touch nothing** — not the ticket, not the branch: a claim's age suggests a dead run but cannot prove one. An operator who reads the line decides whether to resume it, and a stale claim on the cord is the one case handled elsewhere (*A claimed cord is somebody's repair*).

## Ranking — the next most logical ticket

With no P1 bug open, pick the single next most logical Todo ticket. Apply the steps in order: each later step only breaks a tie the earlier ones left, and the first is a filter, not a weighing.

1. **Drop every blocked ticket.** One with an open blocked-by is not a lower-ranked candidate; it is not a candidate. Read the relationship through `tracker`, and never from ID order standing in for a dependency.
2. Prefer the higher priority among what is left. A ticket with no priority that reads back ranks after every priced ticket, whatever the priced one's level, and the tick names every unpriced Todo ticket it does not pick so the operator can price it.
3. Break a tie by what the pick unblocks: between two unblocked tickets of the same priority, take the one with the longest `blocking` set. Finishing it converts several blocked tickets into candidates, while finishing a leaf converts none (P3).
4. Break a tie that remains by what the pick finishes: between candidates still level on priority and blocking set, take the one whose parent has the fewest open children left. Read the parent and its children from the tracker's own field through `tracker` → `open`, on tied candidates only, never from a title or a body (law 6). Only an open child counts as left, so a canceled one counts as neither done nor left, and the umbrella's size does not enter it: a parent with one child left beats one with four, and a 1-of-2 parent ties a 9-of-10 one. A ticket with no parent takes no part, and two children of one parent tie here by construction, so in both cases the step is silent and ID order decides. Where this step decides the pick, say so in the report, naming the parent and the count (P3: finish before starting).
5. Fall back to ID order, the weakest signal: a lower ID usually comes first.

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

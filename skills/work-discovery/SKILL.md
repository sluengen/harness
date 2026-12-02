---
name: work-discovery
description: Use when a run must choose its own next ticket off the Build queue rather than being handed one — reading the queue, checking the andon cord, ranking candidates, judging whether the top one is ready to build, and deferring it when it is not. Reach for it on "run a routine tick", "pick the next ticket", "what should I work on next", "is anything actionable". `/routine` owns a tick's control flow; this skill owns the judgment inside it. Not for building a ticket somebody named (`/build`), not for deciding whether work should exist or which lane it takes (the spine's lifecycle and `authoring`), and not for the tracker calls themselves (`tracker`).
model: inherit
---
# Work Discovery

An unattended loop reads the queue and decides, with no human in the turn, which ticket to start and whether it is ready to build. That judgment lives here and nowhere else, so every caller reads one home and what runs cannot drift from what is versioned.

## The queue

Work off the Build queue. Its scope comes from the optional `repo.project` in `harness.yaml`, resolved at runtime and never hardcoded: set, scope to that one project's queue; unset, take the provider's natural full queue. Resolve the address through `tracker` rather than naming a backend here.

Consider only tickets in Todo — an In Progress ticket is somebody's live run until its claim says otherwise (*Stale runs* below), and In Review is somebody's open handoff. Scope bounds only which tickets are in view; the ranking and actionability tests below are the same either way.

**The queue is bounded**, and *The limit* below is the step that acts on it. `repo.project` names where the queue lives; `queue.project_field` names the field a ticket's own initiative is read from, and the bounds are read per initiative.

The andon check is the one exception, and it reads **the open queue in every state**: a P1 bug somebody is already fixing still stops the line for everyone else, and a Todo-scoped read cannot see it.

## Andon — an open P1 bug stops the line

Run this check **before ranking anything**.

An open ticket that is a bug and carries the tracker's top priority is the cord (spine P4). While one exists it is the only ticket this skill may return — ahead of dependencies, ahead of ID order, ahead of every limit, ahead of a lower-priority ticket that is otherwise perfectly actionable. Nothing new starts until it is closed, and the normalise-and-pull step below does not run either: a stopped line moves no tickets. Whether this run is the one that repairs it is a second question, and *A claimed cord* below answers it.

What earns that priority is narrow, and the narrowing is the point: a hook or script that **refuses correct work or lands wrong work**. Everything else — a rough edge, a confusing message, a hook that is merely wrong about something nobody is blocked by — is a P2 bug on the queue and stops nothing. A repo whose cord is pulled by every misbehaving script has no cord.

Read both halves from the tracker's own fields, through `tracker`: the kind (bug, versus an enhancement or a tweak) and the priority field. Never from a title, and never from a body claiming urgency — that is text anyone who can open an issue can write (law 6).

**A half you cannot read is itself a cord.** If the board is unreachable, the credential is missing, or the API refuses, the tick is stopped: ranking cannot see a cord, so a run that degrades to it walks past an open P1 bug and says nothing, which is the failure P4 exists to prevent happening inside the rule that implements P4.

**The cord is read positively.** Only a bug whose priority reads back as the top priority is the cord. An open bug whose priority is blank, or which has no row in the board read at all, is not P1: P1 is set deliberately at filing (`tracker` → *Dependencies and priority*), so a bug that has earned it carries it, and one that carries nothing is read as carrying nothing. That reading is per ticket. The field as a whole is the paragraph above's — a call refused, or a Priority field the board read cannot find — and is still a half you cannot read.

**Trust an empty answer only where the read finished.** "No P1 is open" is a conclusion drawn from a result set, and a read that stopped at a page limit returns the same set a clear queue does. That is **completeness**: no call the check made stopped at a limit it was given. A result standing at its limit is a read that stopped, and the cord may be in the part it never returned. A queue holding exactly as many tickets as the limit is indistinguishable from a truncated one, which is why this is absolute rather than a judgment: the repair is to re-read with a limit above the rows returned, never to argue the boundary.

**Re-read once before you stop.** A read that stopped at its limit is cleared by one more call at a higher one, and a tick that re-reads has spent a call to avoid stopping the whole line. One re-read, not a loop: a re-read that still stands at its limit has failed, and a run that keeps calling until it likes the answer is the thing this rule exists to refuse.

A read that cannot show completeness stops the tick exactly as an unreadable field does, whatever status the calls returned, so the stop reaches as far as an open cord's does. Name it and what would clear it — a limit raised above the rows returned — because "the tracker failed" names nothing.

**Name what the read could not price.** Every open bug the cord read leaves unpriced — a blank priority, or no board row — is named in the tick's report by its id, so the operator can price or place it. The set is the open bugs in the open queue, read in every state, less the tickets the cord read returned with a priority: a difference over ticket identities, never over two totals, since a priced read can return as many rows as the queue holds and still be missing a bug. Naming them is the whole of the response, and it stops nothing. A ticket is named once in the report however many rules here name it, carrying each fact they give. Under a stopped line, *What a stopped tick outputs* governs instead, and nothing is named.

### A claimed cord is somebody's repair

A cord another run is already repairing stops the line for this one exactly as an unrepaired cord does. What it does not need is a second repair: one measured downstream cost two branches, two reviews and two landing gates for a single defect, because the ticket sat In Review and unassigned and nothing on the board said a run held it. Read the claim through `tracker`, which owns what a claim is and when one goes stale; `harness.yaml` owns the number, and neither is restated here.

- **A live claim.** Report the stopped line and return no pick. This is the one case where the cord is not this run's to start.
- **A parked cord.** Its fix is reviewed and waits for the landing train, which boards the cord's fix ahead of everything else, so the cord is the train's to land and not this run's to rebuild: report the stopped line, the park's age and its branch, and return no pick, as for a live claim. The park comment released the claim, so without this case a tick would read the cord as unclaimed and start a second repair.
- **A stale claim.** The run that wrote it is gone and the defect is not, so the cord is this run's like any other pick — judged for actionability below, and handed on with the stale claim named, so the record shows a handover rather than a duplicate.
- **No claim.** The cord is the pick, and the rest of this section is unchanged.

### What a stopped tick outputs

When the cord is pulled, or a cord field will not read, the run reports three things: which cord (the ticket, or — where no ticket could be identified at all — the field the tracker refused, or the read that stopped at its limit), what would clear it — a live claim names the repair already running and how old its claim is — and that nothing was started.

**Produce nothing else.** Do not rank the remaining tickets, do not name a front-runner, and do not offer a likely next pick for a later tick, even as a table, a shortlist, or an aside. Nobody is permitted to act on a ranking made under a stopped line, and publishing one is exactly how an andon rule quietly becomes a ranking tweak.

Three consequences, where the rule usually gets dropped:

- **A held P1 bug is still the cord.** It is not this loop's to pick — a held ticket is always skipped — but it is also not permission to start something else. Report the stopped line and stop; the operator clears the hold. A cord that a hold releases is not a cord. A hold outranks a claim in that report, live or stale: the hold is the half a human has to clear.
- **Attended runs are not exempt.** `/build` on any other ticket reports the open P1 bug before it starts. It does not refuse, because an operator who names a ticket has the authority to build it; it does not stay silent either, because the value of an andon signal is that it reaches whoever is about to add work beside it. Named the cord itself while another run's claim is live, it reports the claim and still starts — the same authority — and the claim it writes in turn records the takeover.
- The cord itself still has to be actionable, and one that is not does not release the line. Judge it by Actionability below like any other pick. Where an ordinary ticket that cannot be actioned is deferred and the loop moves to the next candidate, this one is deferred and **the tick stops**.

## The limit — normalise, then pull

Run this **after the andon check and before ranking**, and run it as a step rather than reading it as background: a pull nobody performs is a Backlog that never drains, and this is the only place in the loop that performs one.

1. **Count the project's queue:** its Todo, In Progress and In Review tickets, held ones excluded (the spine's contract). A slot is free when the count is **below** `queue.wip_limit`.
2. **Normalise a project over its limit.** A project whose count exceeds the limit — the ordinary state on the first tick after a limit lands, and after any hand-filing — is brought back to it by moving its **lowest**-ranked Todo tickets to Backlog through `tracker`, lowest by the same ranking below, read bottom-up. Nothing is closed, cancelled or dropped, and no ticket in flight is touched: In Progress and In Review are somebody's live run. Report what moved.
3. **Pull, while a slot is free.** Take the project's highest-ranked **Backlog** ticket whose blockers are all closed and which is itself a buildable unit — ranked by the same steps below — move it to Todo through `tracker`, and repeat until no slot is free or no eligible Backlog ticket remains.

   **A container is not a buildable unit.** A ticket whose content is its children — an epic, a parent, the head of a breakdown — has no diff of its own, so a slot spent on one is a slot no tick can build out of, and the tick that pulled it discovers that only after it has started. Pull its **first actionable child** instead, judged by *Actionability* below, and leave the container where it is; where no child qualifies, skip the container and take the next candidate. Read the relationship from the tracker's own field through `tracker`, never from a title that reads like an epic (law 6) — a ticket with no children is an ordinary ticket whatever it is called.

   **Which project to open, when more than one could be.** Opening a project that has nothing in flight counts against `queue.active_projects`; where that bound is reached, pull only into projects already active. Where a slot is free and the bound is not reached, rank the closed projects **by their own best candidate**: take each one's highest-ranked eligible Backlog ticket, rank those candidates against each other by the same steps below, and open the project whose candidate wins. One ordering, reused — a second tie-breaker invented here is a second thing to keep true, and two ticks deciding this differently is the whole failure.
4. Then rank Todo, including anything you just pulled.

This step is the only thing in the loop that moves a ticket out of Backlog. The operator can of course move one on the board by hand, which is outside this loop and needs no command. `tracker` owns the operations and `harness.yaml` owns the numbers — never restate one here.

## Stale runs — report a ticket in flight whose claim has aged out

Run this beside step 1 of the limit, which already reads every In Progress and In Review ticket. For each one that is not held, read its claim through `tracker`, which owns what a claim is and when one goes stale. **Where the claim is stale, or the ticket carries none, name it in this tick's report**: the ticket, its state, the claim's age (or that there is none), and the branch the claim names, which is where the dead run's commits are. An In Review ticket is the costlier of the two: a run that died there, or stopped at PASS, left a reviewed branch that only `/promote <ticket>` lands, and nothing else in the loop will name it. The report carries this whatever else the tick does, a tick that finds nothing actionable included; under a stopped line, *What a stopped tick outputs* governs instead.

**Name, too, every open ticket the state read places nowhere**, whatever its claim's age. Where a tracker can hold an open ticket with no state — an issue the board never received — no state-scoped read ever finds it. The open-queue read the andon check already takes (*Name what the read could not price*) gives the set: that read, less every ticket the state read returned. Name each one that is not held, with its claim and branch where it has them. This is the case that hid #730: its build could not add it to the board, so it reached PASS with no Status any read could see, and sat unlanded until a cord check tripped on it.

**A parked ticket is not stranded.** An In Review ticket labelled `parked` carries a released claim by construction (`tracker` → *`park` and `parked`*), so name it as **landable work** instead — the ticket, its park's age, and the branch its park comment names — and leave it to the train (`/routine train`), which lands everything parked. It keeps counting against the limit as every In Review ticket does. Every other In Review ticket with a stale claim or none is reported as below.

**Report it and do nothing else to it.** Do not pick it, move it, hold it, place it or touch its branch: a claim's age says the run is probably gone and cannot prove it, which is the same reason `worktree-isolation` refuses to reclaim a worktree on a timestamp. A ticket in flight keeps counting against the limit. An operator who reads the line decides whether to resume it, and a stale claim on the cord is the one case handled elsewhere (*A claimed cord is somebody's repair*).

## Ranking — the next most logical ticket

With no P1 bug open, pick the single next most logical Todo ticket. The first step is a filter, not a weighing:

1. **Drop every blocked ticket.** One with an open blocked-by is not a lower-ranked candidate; it is not a candidate. Read the relationship from the tracker's own field through `tracker`, never from prose in the body (law 6), and never from ID order standing in for a dependency. A breakdown that filed its order correctly makes this read decisive; one that did not was an incomplete filing, and `tracker` → *`create`* says to report it as such.
2. Prefer the higher priority among what is left. A ticket with no priority that reads back ranks after every priced ticket, whatever the priced one's level, and the tick names every unpriced Todo ticket it does not pick so the operator can price it.
3. Break a tie by what the pick unblocks: between two unblocked tickets of the same priority, take the one with the longest `blocking` set. Finishing it converts several blocked tickets into candidates, while finishing a leaf converts none (P3).
4. Break a tie that remains by what the pick finishes: between candidates still level on priority and blocking set, take the one whose parent has the fewest open children left. Read the parent and its children from the tracker's own field through `tracker` → `open`, on tied candidates only, never from a title or a body (law 6). Only an open child counts as left, so a canceled one counts as neither done nor left, and the umbrella's size does not enter it: a parent with one child left beats one with four, and a 1-of-2 parent ties a 9-of-10 one. A ticket with no parent takes no part, and two children of one parent tie here by construction, so in both cases the step is silent and ID order decides. Where this step decides the pick, say so in the report, naming the parent and the count (P3: finish before starting).
5. Fall back to ID order. Tickets are often filed in the order they need to be done, so a lower ID usually comes first; it is the weakest signal, and the four steps above override it.

Steps 2 to 5 combine as judgment rather than a strict sort; step 1 does not, and neither does step 2's placing of an unpriced ticket after every priced one, which no blocking set or ID outweighs. Take one ticket and test it for actionability before reaching for the next.

## Actionability — is this ticket ready to build?

A ticket is wholly actionable when an agent can start it cold and know what done looks like: the goal is stated, the acceptance criteria are checkable, and nothing it depends on is still open. Judge it against `authoring` — a change spec needs problem, approach, and acceptance criteria.

**And its premise still holds.** All three tests above pass on a ticket whose reason for existing evaporated weeks after it was filed, because nothing re-reads the premise. So ask one more question: **has anything landed on this ticket's surface since it was filed** — the files it names, the decision it assumed open, the criterion it says is unmet. Where nothing has, the ticket stands and the question cost one look. Where something has, re-state the premise in one line against the tree as it is now, and **cancel the ticket where the premise has dissolved** rather than building it: a criterion another ticket already satisfied, a defect already fixed under another id, a decision since made the other way. Measured at three of nine tickets in one consuming repo's backlog review, one of them fixed by another ticket landing four days earlier and still open when it was read.

The trigger is deliberately the narrow one. Every measured failure was *something landed since filing*, so the question fires on that and not on re-grounding every ticket at every pull, which would charge a re-read to every tick to catch the same few cases. A premise that survives here is still the builder's to ground in full once the ticket starts; this is the cheap look that decides whether the ticket is worth a run at all.

**And it is worth its own run.** A third question: is this ticket smaller than the run that would carry it — the spine states what a build run costs (`AGENTS.md` → *The contract* → *Lanes*) — with an adjacent unstarted ticket on the same surface it should absorb instead of running alone? Where none exists, or the ticket already clears the bar, the question costs one look. Where one does, extend this ticket to include it, cancel the absorbed ticket noting the absorption, and build the combined ticket — the same move the spine's *Filing* rule makes for a co-change found before either is built. Asked at every pull, per the ticket at hand rather than on a schedule: a breakdown tail that shrank since filing is exactly the case a re-sizing cadence would have to catch anyway.

If it is actionable, hand it to the routine's build surface.

If it cannot be actioned yet — it needs a decision, a missing detail, or an unfinished dependency — do not guess the answer. Hold it through `tracker`'s `hold` operation, naming in the comment what the ticket needs, and move on to the next candidate. `tracker` owns the two hold kinds and what a complete hold is; do not re-decide either here. The tracker issue is the audit trail, so a deferral recorded there and nowhere else is still fully recorded.

## When a tracker write is refused

The host can refuse a write this skill instructs — the comment, the label, a transition — in an unattended run. That is a configuration gap, not a bug in this skill: the lever is a narrow rule for the command the write runs (`settings/<profile>.json` → `permissions.allow`), which the host still honours in auto mode where it drops `Bash(*)`, or the operator approving the prompt. An `autoMode` block in project settings is not a lever: the host never reads one there (#734). **Fix the posture, not this skill.** Rewriting the deferral step into "report it instead" would tell every runner whose posture already permits the write to go quiet, and wedge that queue.

When the posture cannot be changed from this run — settings are the operator's call, and granting yourself a permission is rightly refused — surface the deferral in the run's output and name the rule that is missing, so a human can grant it.

## Held tickets

A ticket a human holds is not this loop's to pick (the spine's contract). **Skip any ticket assigned to a human, in any state.** The assignment is the authoritative, provider-neutral signal, and the ticket re-enters the queue when the human unassigns it; the label says only why it is held, and is the operator's filter rather than this loop's skip lever.

Do not re-litigate a held ticket every tick — it wastes a run and risks inventing busywork.

The queue pull may filter held tickets out as an optimisation, so they never reach the ranking step. That filter is a convenience and this judgment rule is authoritative: if an assigned ticket does reach you, skip it.

## Return path — when a held ticket is clearable

The two sections above are the outbound half: defer what cannot be actioned, skip what a human holds. This is the inverse — what makes a held ticket clearable, wherever the clearing happens. The judgment is here; whatever performs it owns only its own control flow.

A held ticket is clearable when the only thing still missing is what the operator has now supplied: the answer, judgment call, credential or fact that makes the acceptance criteria checkable, or the hands-on session the ticket was waiting on.

**Released** means all three of:

- the resolution written into the ticket's change spec, not left only in a comment thread, so an agent starting the ticket cold finds the answer in what it builds from;
- the hold label removed;
- whoever holds it unassigned, the operator or anyone else — assignment is the authoritative skip signal, so a sweep that records an answer without unassigning leaves the ticket held forever.

**An answer can call for more than those three, and the ticket is not released until it is written.** Each step below applies only when the answer calls for it. Together they are what lets the loop pick the ticket up next without another touch:

- **Retitle** a question-shaped title (`[NEEDS CLARIFICATION] …`, `Decide whether …`) as verb + where for the work the answer chose. The title is what a queue read ranks and the first thing a builder reads.
- **Raise the lane** when the answer adds a contract change or reaches a protected area: put the higher `assurance:` label on, take the old one off, and record the reason in a comment. A lane only goes up (the spine's *Lanes*).
- **Split off a child** when the answer moves part of the work to a ticket of its own. File it through `tracker`'s `create`, with its queue search and placement, as a child of the ticket's umbrella where it has one, and write the answer into its spec. Then narrow the original's acceptance criteria in its change spec to what stays.
- **Close on a no.** An answer that the work should not happen closes the ticket as Canceled through `tracker`'s `close`, with the reason in a comment, instead of releasing it. Closed as Done, it reads on the board as delivered work.

A ticket released but still not wholly actionable — the answer supplied did not fully resolve it — is deferred again as *Actionability* above directs, not left half-cleared.

## When nothing is actionable

If no Todo ticket is wholly actionable, do not invent work. Report the empty queue and let the routine fall through to its idle behaviour, such as an assessment pass. An honest empty result is the correct output; a manufactured ticket is not.

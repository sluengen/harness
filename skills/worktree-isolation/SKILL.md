---
name: worktree-isolation
description: Use when starting or resuming work in an isolated checkout, handing an exact commit to another agent, diagnosing a suspected red integration branch, or cleaning up after a task.
model: inherit
---
# Worktree Isolation

## Creating the worktree

Before any tracker write, check this clone's worktrees for the ticket ID as a whole token in the path or branch. If another worktree already carries it, stop and report the path, branch and last recorded run state. Resume there only when the operator confirms it is their ended run.

Use the session's native worktree when it is dedicated to this task. For a fresh build, fetch the remote and confirm the starting commit is the tip of the integration branch declared in `harness.yaml`. If the host started at a different commit, move the unused worktree to that tip while preserving any existing work. A resume or handoff takes the task commit specified by its workflow.

If the session lacks an isolated checkout, create a Git worktree from the same intended commit. Follow the calling workflow's branch timing and name the branch for the task. Confirm the checkout and starting commit before editing. The base needs no separate gate.

## Giving the worktree its local state

Use the host's environment setup when available. If dependencies are missing, run `commands.install` inside the worktree. Keep writable dependencies and build state local. For small read-only inputs the repo expects to link, resolve the source from the main checkout.

## A red base

A red integration branch surfaces in the build that meets it — the builder's targeted tests, then the reviewer's certifying gate — or at the release hop, whose gate's range is everything the integration branch carries that the release branch does not. A repo whose CI runs on each integration push has an earlier detector of its own. This section governs a build; a red landing gate keeps its own posture (`skills/promote/SKILL.md` stage 3).

**Attribute a failure your diff does not explain before acting on it.** Rule this directory out first (*Giving the worktree its local state*, above). Then, with the work committed, fetch and run only the failing tests at the integration tip — `git fetch <remote>`, `git checkout --detach <remote>/<integration-branch>`, run them, `git checkout -` — rather than the whole gate. Green there, and the failure is this branch's: fix it. Red there, and the integration branch is red. Nothing lands over it (P4), and the build that meets it clears it where it can:

- **Fix it here where the repair is fix-lane sized** — describable in one sentence, reaching no protected area, and touching nothing under the declared test roots. A repair that must edit a test is not one: law 7's lock refuses it, and editing a test until it goes green is the shape the lock exists to stop. Take the tip in first, since another run's fix may already have landed (`skills/build/references/reconcile.md`). Otherwise make the repair as its own commit on this branch, its message naming the failing test, that it was red at the tip, and an open bug the repair completes, if there is one; the reviewer reviews it with the ticket. Where an open bug already covers the failure (`tracker` → *The andon cord* keys that search to the failing test), add your evidence to it and say this branch carries a fix. A fix-lane change runs no landing command, so it closes that bug itself, where the repair completes it, once its push lands. Under a `cadence:` it parks instead (the spine's *Parked*), and the train closes the bug when it lands the branch. Concurrent runs meeting the same red may each fix it: the first to land clears it, and the rest take the landed fix when they rebase. That pays for a duplicate repair where another run already holds one, deliberately — a run left waiting on a red it could clear is the costlier waste.
- **Otherwise hold the task and stop** — a larger repair, or one reaching a protected area, is not this ticket's to make. Search before you file, as above: an open P1 on this failure is already the cord and gains your evidence instead of the board gaining a twin. Hold naming what would clear it — the cord, and the age `tracker` reads from its claim — and return the ticket to Todo, where held confirmed work waits. The hold takes `operator`, because a repair clears it rather than an answer; take `input` only where the run cannot tell a host-local failure from a defect in the base. A ticket's branch is already pushed, so remove nothing. A fix-lane change has no ticket to hold: push nothing, report what blocks it, and stop, leaving the worktree for the retry.

A reviewer or a dispatched `dev` that meets one repairs nothing, files nothing and holds nothing: it attributes, and returns the result — a reviewer as a FAIL finding, a `dev` in its hand-off — for the run that dispatched it to act on.

## Parallel sub-agents

Give concurrent writers separate worktrees. A single sub-agent may use the orchestrator's worktree while the orchestrator leaves it idle for the entire handoff.

## Taking the commit a brief names

In a separate worktree, fetch the commit named in the packet or brief if needed, check it out detached, and confirm `HEAD` matches before starting. If the commit is missing from the brief, ask for it. If checkout is refused, report the commit and the refusal.

A reviewer commits its record at the detached `HEAD` and reports the new commit. A `dev` creates a branch at that `HEAD`, commits there and reports the branch and commit. The dispatcher takes either result by fast-forward. A sub-agent using the dispatcher's worktree stays on its task branch.

## Cleanup

After shipping, stop resources the task started using their recorded identifiers. Let the host manage its worktrees. For a manually created worktree, check for unsaved work before removing it and delete the task branch once its commits are preserved or deliberately discarded. Keep any branch still needed for landing.

Investigate unfamiliar edits or stashes before acting on them.

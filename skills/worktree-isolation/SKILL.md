---
name: worktree-isolation
description: Use when starting or resuming work in an isolated checkout, handing an exact commit to another agent, diagnosing a suspected red integration branch, or cleaning up after a task.
model: inherit
---
# Worktree Isolation

Work on a task branch in a worktree dedicated to the task. Each concurrent writer gets its own worktree.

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

A single sub-agent may use the orchestrator's worktree while the orchestrator leaves it idle for the entire handoff.

## Taking the commit a brief names

A reviewer or a `dev` the host runs in a worktree of its own starts from the commit its packet or brief names, never from that worktree's base. The host cuts the worktree from a base it chooses, in practice the remote's default branch. That base need not be an ancestor of the named commit, and where the default branch carries merge commits the integration branch lacks it never is, so no fast-forward from there reaches it; and the host refuses the agent's writes into the dispatching run's worktree.

- **Take it detached.** `git checkout --detach <commit>`, after `git fetch origin` where `git cat-file -t <commit>` finds no such commit. The worktree is clean on arrival, so this moves only `HEAD`, and git refuses it where it would overwrite a change. Confirm `git rev-parse HEAD` is the commit before you read anything else.
- **Never `git reset --hard` or `git switch -c <branch> <commit>` onto it.** The host refuses both as destroying local work, and a refused take spends the stage with nothing done. Where the checkout itself is refused, stop and report it, naming the commit and the refusal, rather than reaching for another way in.
- **Commit there, and report what the dispatching run takes.** A reviewer commits its record on the detached `HEAD` and reports that commit's sha. A `dev` names a branch of its own at `HEAD` (`git switch -c <branch>`, no start point, so nothing moves), commits there, and reports the branch and its commit. The dispatching run takes either by fast-forward.
- **A brief that names no commit is a gap to ask about.** An agent running in the dispatching run's worktree already takes that worktree's `HEAD` as the commit, stays on its branch and commits there.

## Cleanup

After shipping, stop resources the task started using their recorded identifiers. Let the host manage its worktrees. For a manually created worktree, check for unsaved work before removing it and delete the task branch once its commits are preserved or deliberately discarded. Keep any branch still needed for landing.

Investigate unfamiliar edits or stashes before acting on them.

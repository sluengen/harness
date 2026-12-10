# Run state — `.harness/run.json`

Load this when writing or resuming a run.

**The rule that bounds the file:** `run.json` records *where the run is*, never
*what is true of the tree*. Every oid and verdict it holds is a cache
key that must be re-derived from git and compared before use, and on a mismatch
the file's copy is discarded — never git's.

It is gitignored (`/harness:hydrate` seeds `.harness/` into the gate-ignore block),
so it never reaches the tree the reviewer reads or the gate runs over.

## Fields

`node <plugin-root>/scripts/run-state.js set key=value …` writes the fields this
table names and stamps `updated_at`; run it from the worktree or pass
`--repo <worktree>`. It reads the field names from this table, and it checks the
values of the fields the run declares about itself. The review's fields,
`reviewed_tree`, `verdict` and `review_cycles`, it writes as given and never
judges, because a shipped executable reads what the run is, never what a review
decided.

| Field | Meaning |
|---|---|
| `version` | exactly `1`. An unknown version is a malformed file, not a guess. Adding a field is not a bump; changing what one *means* is |
| `ticket` | tracker id, or `null` for an untracked run |
| `lane` | `fix` \| `change` \| `feature`, from the `assurance:` label (`trivial`/`simple`/`complex`). Rewritten upward only; the *reason* goes on the ticket |
| `stage` | one of the names below |
| `tests_locked` | `false` at set-up, `true` in the same write that sets `stage=implement` |
| `base_commit` | the commit the worktree branched from. The test lock asks this tree whether a test file is new |
| `reviewed_tree` | tree oid the verdict was issued over, from `git write-tree` in the caller. `/promote`'s rebase moves the tree past it whenever the merge changes the tree |
| `verdict` | `PASS` \| `FAIL` \| `DEFER`, transcribed from the reviewer's report, never authored |
| `review_cycles` | cycles **spent**, against `loop.max_review_cycles` |
| `engine` | `claude` \| `codex` |
| `updated_at` | RFC 3339 UTC, stamped on every write |

**Only the orchestrator writes this file.** No implementer, architect,
reviewer or conflict-resolver touches it — that is what stops an agent told to
make the tests pass from clearing the flag that governs the stage it is in. It
writes only through the script, never by hand. The script **carries through keys
already in the file that it does not recognise**, and it refuses an unknown key on
its own command line, so a misspelt field never leaves the lock silently off. A
field added to the table above is accepted with no other edit.

## Stages

```
setup · ground · spec · design · tests · implement ·
in_review · rebase · substantive_review · pass ·
full_gate · tree_compare · push · tracker_done · reflect · cleanup
```

One vocabulary, spelled once, across a lifecycle that runs in two commands.
`run-state.js` reads its stage check from the block above, so a name added there
is accepted with no other edit.
`skills/build/SKILL.md` owns the normative order and authorities for the four
from `in_review` to `pass`; `skills/promote/SKILL.md` owns them for the six that
land, from `rebase` to `tracker_done`. Neither order is restated here. The rest
are the stages a resume needs and no block has. A second vocabulary for the same
word is the defect this shape avoids.

**Two stages appear in both blocks, and neither is two stages.** `rebase` runs
once before the review and once at landing — same operation, same
rules, one reference. `pass` means *the run holds green certification over the
tree in hand and may proceed*, which is why the `authority` field carries the
difference: at `/build` the **reviewer** certifies it as a verdict, at `/promote`
the **gate** certifies it over the rebased tree against the verdict already on
record.

**`tests` and `implement` are separate stages, and that is the whole mechanism.**
Law 7 forbids editing a test *while implementing against it*, so locking at the
start of implementation is what makes test-first possible: author the failing
tests at `tests` with the lock off, then one write sets both together,
`run-state.js set stage=implement tests_locked=true`, before the first line of
implementation code.
Everything after that is locked, REFACTOR included. A test that turns out wrong
returns the run to `tests` with the reason recorded on the ticket, and the
reviewer will ask for it.

**`reflect` sits after `tracker_done`.** A ledger append is a tracker write;
putting one between the push and the ticket's own state change means a failed
append leaves shipped work sitting In Review, which is worse than a shipped
ticket missing a reflection line.

## Resume

Always re-derived, every stage, no exceptions: the current tree oid
(`git add -A && git write-tree`), HEAD, the branch, the integration tip, and the
ticket's real tracker state.

Always trusted, because they are history rather than tree facts: `ticket`,
`lane`, `engine`, `review_cycles`, and `base_commit` once it still resolves.

**The gate on the two tree-bound fields.** `reviewed_tree`
and `verdict` are trusted **only** while the freshly derived
tree oid equals `reviewed_tree`. One byte of difference sets both to null
and returns the run to `substantive_review`. This is the rule reconciliation
already states — no tree identity, readiness report or verdict is
inherited across a change — and the resume path inherits it rather than
inventing a second one.

**`/promote`'s own rebase is the one exception, and it is an exception by
decision rather than by oversight.** Where the merge changes the tree, it moves it
past `reviewed_tree` on purpose, so the fields do not survive it and the run
does not return to review: what licenses the push from there is the gate
`/promote` runs over the merged tree, plus the verdict on record for the ticket.
Where the tree still matches, `skills/promote/SKILL.md`
stage 2 says when the review's own gate is the push's evidence. `skills/promote/SKILL.md` names
the residual that trades for — a fix made after the review that no longer covers
it — rather than leaving it to be discovered here.

**A resume cuts a fresh worktree** off the current integration branch and
removes the old one. The preserved branch is the work; the directory it was built
in is not, and a worktree standing on a base the integration branch has moved
past re-runs its gate against a question already answered. Check the pushed
branch out in the new worktree, and **carry `.harness/run.json` across before you
remove the old one**: it is gitignored, so it never travelled with the branch,
and it is the only record of which stage the run reached. Then continue from that
stage. Remove the old worktree with `worktree-isolation`'s cleanup procedure and
report any resource it could not release. Where the branch was never pushed, the
old worktree is the only copy: move the branch to the new one before removing
anything. A ticket the landing train ejected resumes under
[`ejected.md`](ejected.md) instead. The table below governs the stage, not the
directory.

| Resuming at | Do |
|---|---|
| `setup` `ground` `spec` `design` | re-run the stage from the ticket |
| `tests` | run the tests; a remembered RED is not evidence |
| `implement` | `run-state.js set tests_locked=true` before the first edit — a resume re-arms, never assumes |
| `in_review` `substantive_review` | on a tree match, launch the next cycle's fresh reviewer; on a mismatch, discard and restart substantive review |
| `rebase` | never resume mid-merge: `git merge --abort`, redo from the current tip, and the redo counts against the unresolved-conflict bound only where it ends unresolved, like any attempt |
| `pass` | trust the verdict only on a tree match. A resume landing here at `/promote` re-reads the ticket's live state first — the verdict says the tree was reviewed, never that the ticket still wants it |
| `full_gate` | re-decide stage 2 from git and this session's review report, never from memory; where the gate runs, re-run it over the tree in hand and read all of it. A remembered green is not evidence, and nothing records one |
| `tree_compare` `push` | check whether the push already landed (`git ls-remote`) before pushing again — the crash may have been *after* it succeeded |
| `tracker_done` `reflect` `cleanup` | every step is idempotent by re-reading, never by assuming |

**A run that cannot dispatch a sub-agent stops at `substantive_review`.** Where
`/build` itself runs as a sub-agent on a host that gives sub-agents no Agent
tool, it stops there rather than stalling: the candidate committed and pushed,
the ticket In Review, `stage: "substantive_review"`. It returns the branch, the
candidate commit, the `reviewed_tree` and the contents of this file inline,
since the worktree holding the file may not outlive the return, and the run that
dispatched it resumes at the `substantive_review` row.

## Absent, malformed, unknown

- **Absent** — there is no run. Start one and write the file. The test lock is inactive. This is every ordinary session, so it is the cheapest branch.
- **Malformed** — not JSON, not an object, or an unknown `version`; the script refuses to write over such a file and exits `2`. **Stop and hold** (`input`, assigned): a corrupt state file over a worktree holding an unknown amount of work is P4's "continuing would compound a defect", and re-deriving the stage from the tree is a guess. Say in the hold that deleting the file and starting clean is the cheap escape.
- **An unknown `stage`** — the same. The test-lock hook never reads `stage` at all, so a stage-vocabulary change can never alter what it denies.

# What this harness assumes the model cannot do

Every component here encodes an assumption about what an agent gets wrong on its
own. When a model release makes one false, the component is waste — and without
this table nothing can retire one, which is how the v5 cull reset a counter and
changed nothing else.

**Read it at every model or host release.** For each row, run the *retirement
test* and record the answer with a date. A row whose test passes is a deletion
candidate for the next `/assess process`, which is where deletions are decided
(P2, P5). A row nobody has tested in a year is itself a finding.

**A row is not permission to keep the thing.** The assumption is the case *for*
the component; the test is what closes it. A component whose assumption cannot
be stated is already waste.

## Hooks

Enforcement, so the assumption is about what instruction alone fails to hold.
The harness's assurance is the declared gate plus the independent review; a hook
is a cheaper rung that catches the mistake earlier. Server-side controls are the
repository's own — this register claims none of them (ADR 0022 point 2).

| Component | Assumes | Retirement test |
|---|---|---|
| `hooks/push-target-guard.js` | An agent loses track of which branch a push is aimed at, and a push to a declared role branch is worth one line of warning before it lands. | Advisory and warn-only, so the same standing test as the two below: it has not been shown to run until it has fired once for the real reason. The `--force` refusal it used to sit beside was retired with `git-push-guard.js` at #621 — the eleven deny globs in `settings/harness.json` carry that now. |
| `hooks/test-lock-guard.js` | Instruction does not stop test modification: over 79% of measured agent cheating is editing the test directly, despite an explicit rule (ImpossibleBench). | A published benchmark showing test-editing under an explicit instruction at the noise floor. Known gap today: the matcher is `Write`/`Edit`/`apply_patch`, so a `Bash` heredoc or `sed -i` is not seen — measured on this ticket's own run, where every edit went through `Bash` and the hook never fired. |
| `hooks/comment-guard.js` | An agent copies the house pattern of comments that say what the code does, defend a workaround, or narrate history, and instruction alone does not stop it. | Advisory and warn-only, so the same standing test as the advisories below: it has not been shown to run until it has fired once for the real reason, and the clock starts when it lands. Or a model writes no comment outside the keep-list unprompted across a recorded sample. |
| `hooks/hooks.json` | The two hosts will not register six hooks per repo by hand, and a hook registered in one repo and not another is a control nobody can rely on. | The host registers a plugin's hooks from the plugin manifest without a second file. Not a model assumption. |
| `hooks/package.json` | Node's module resolution needs the declaration beside the hooks, and `test_hooks_module_type.py` holds it. | Not a model assumption. |
| `hooks/prompt-guard.js` | An agent will act on instructions embedded in content it is writing or has fetched. | Advisory and warn-only. This repo's own standing test for a warn-and-pass guard: **it has not been shown to run until it has fired once for the real reason.** The clock starts at `28c42495` (#688, 2026-09-19). Before that fix the warning went into an envelope Claude Code discards, so it could not fire there, and "unfired" before that date is not evidence. Retire at the first `/assess process` after 2026-09-19 unless it fires first. |
| `hooks/workflow-guard.js` | An agent will edit source outside a worktree, on a shared branch. | Native worktree isolation confirmed on both hosts (the accepted proposal names this one for retirement already). Advisory; same warn-and-pass test and the same clock as above: the #688 fix restarts it, and the decision falls to the first `/assess process` after 2026-09-19. Two things for that pass to weigh, neither weighed yet. The 2026-09-13 process assessment needed manual isolation during its own run, which is the class this guard warns on, observed while the guard could not deliver. And until #710 landed, the guard asked git about the session's checkout rather than the edited file's, so a firing before that landing may be the false positive #710 fixed rather than the real reason. |

## Scripts

The gate and its plumbing. The assumption is about determinism, not judgment: a
script exists where an agent re-deriving the answer each time would drift.

| Component | Assumes | Retirement test |
|---|---|---|
| `scripts/verify.sh` | Nothing about the model. It is the repo's gate — the thing every other row's evidence comes from, and since #621 the whole of the harness's mechanical assurance. | Never retired while the repo ships code. |
| `scripts/harness-config.js` | Hand-rolled configuration readers disagree with each other: three of them produced #487, #488 and #510. Narrowed to two exports at #621, both serving a guard; #756 added `declaredCadence` for `landing-window.js`; #861 added a `branch <word>` command line for the release hop's argument resolution. | One reader is not an assumption about the model; retire only if configuration itself goes. |
| `scripts/comment-check.js` | Two answers to "which comments did this change add" disagree, so the write-time advisory and the gate share one detector. | Retire with the hook and with every gate that runs it, or when a host-native lint carries the rule. |
| `scripts/landing-window.js` | Two runs deriving a train's window in prose disagree, and the next real departure across a daylight-saving change is where they would (ADR 0024, #756, #762). | The host's scheduler tells a run when its next departure is, or ADR 0024's train retires. |
| `scripts/park-branches.js` | Two train runs classifying park branches in prose disagree about which have landed: one re-boards a branch an earlier train landed, or deletes one pushed to since boarding (#847). | The forge reports a merged or stale ref itself, or the train stops parking branches. |
| `scripts/content-trivial.js` | A release hop deciding by hand whether a merge is content-trivial confuses ancestry with tree equality, and opens the wrong pull request shape for the release branch's required check (#861). | The forge reports whether a merge would change the head's tree, or the release hop stops opening pull requests. |
| `scripts/claim.js` | Runs reading a ticket claim by hand from its age, the ticket's state, a hold and a later `park` disagree about whether it is live, and a misread takes over live work or lets a stale claim block the line (#859). | The tracker records an assignment lease with an expiry itself, or claims retire. |
| `scripts/train-fit.js` | A train choosing its comparable gate and comparing it with the time left by hand gets the arithmetic wrong: it trusts a gate over a different set, or runs a gate that cannot end before the window closes (#860). | The host reports how long a command will run, or the train stops fitting gates to a window. |
| `scripts/run-state.js` | A build rewriting `.harness/run.json` by hand drifts from its field table: it drops a field an earlier write set, misspells a stage, or writes `tests_locked` as a string, which the test lock reads as unlocked (#862). | The host keeps a run's state itself, or the test lock and the run file retire together. |
| `scripts/prune-check.js` | A run checking a ledger prune by eye compares a count rather than identities, or trusts a read that stopped early, and misses a removal that took the wrong comment or left the named one standing (#863). | The tracker reports what a delete removed and confirms a read reached the end, or the ledger stops pruning comments. |
| `scripts/train-attribute.js` | A train deciding by hand whether a red batch's failure names a ticket misreads which boarded diffs hold the failing paths, and ejects a ticket the failure does not belong to or lets the one it does ride the next train (#864). | The gate reports which change each failure belongs to, or the train stops attributing a red batch. |
| `scripts/train-record.js` | A train writing its `ejected:` and `train:` records from prose, and a later train reading them back from prose, drift apart: a record the next train cannot read misses a second ejection or the two-in-a-row cord (#865). | The tracker stores a typed record per ticket that the train writes and queries, or the train stops reading its own past records. |
| `scripts/queue-read.js` | A tick recomputing the queue snapshot by hand (the cord, the unpriced bugs, the stateless and in-flight tickets) gets the join or the completeness wrong, and reports "no cord" from a read that stopped at its limit (#866). | The tracker answers the open queue with its priorities in one complete read, or `work-discovery` stops reading the queue itself. |
| `scripts/rank.js` | Two ticks applying the strict ranking by hand reach different picks for the same queue, or publish a ranking under a stopped line (#866). | The tracker orders the queue itself, or the ranking stops being strict. |
| `scripts/mutate.py` | A guard test that cannot fail is indistinguishable from one that passes, and nothing else in this repo proves the difference. | The evals in T5 cover guard quality. Harness-local: it is not shipped, and a consuming repo uses its language's ecosystem tool (mutmut, Stryker). |
| `scripts/_mutate_outcomes.py` | Rides with `mutate.py`. | Same row. |
| `skills/design-system/assets/build_design_tokens.py` | A hand-copied token value stops tracking its source (ADR 0004). | The design layer goes, or the page stops embedding token values. |
| `scripts/promotion-step.sh` | CI logic inside a workflow `run:` block cannot be executed by a test. | The forge runs a workflow step locally under test. |
| `scripts/setup-cloud-env.sh`, `scripts/session-start-bootstrap.sh` | A fresh container does not carry the toolchain, and a run that discovers that mid-gate reports a red tree for an infrastructure reason. | The execution environment ships the toolchain. |
| `scripts/package.json` | Node's module resolution needs the declaration. | Not a model assumption. |

## Skills

The lifecycle. The assumption is *would the agent get this wrong without it* —
the deletion test — and T5 replaces every row here with a recorded with/without
delta, which is a stronger answer than the judgment below.

| Component | Assumes | Retirement test |
|---|---|---|
| `skills/engineering` | Models write implementation before its test when not stopped, and rationalise it afterwards. | T5's with/without delta at the noise floor. |
| `skills/review-discipline` | A reviewer without a mandate reviews what it notices rather than what was asked, and cannot tell a bug from an improvement without the factual line. | T5's delta, plus the admitted defect classes in its `craft.md` ceasing to recur. |
| `skills/authoring` | A spec written from memory asserts stale facts, and ambiguity is the measured precondition for cheating (0.7–3.4% clear, 22–44% ambiguous — EvilGenie). | A model that grounds and disambiguates unprompted. |
| `skills/architecture` | Design decisions get made in passing and recorded nowhere, so the next change contradicts them. | T5's delta. |
| `skills/work-discovery` | An unattended loop picks the lowest id, or a ticket it cannot finish, without a stated ranking and actionability bar. | The tracker's own ordering answers it, or the loop's picks match a human's over a recorded window. |
| `skills/worktree-isolation` | Agents build on the branch they are standing on. | Native worktree isolation on both hosts — the same test as `workflow-guard.js`, and they retire together. |
| `skills/tracker` | Ticket semantics restated per backend drift apart, and a filing that exits zero is assumed to have landed. | The backends converge on one API, or the host models tickets natively. |
| The nine command workflows — `skills/build`, `skills/review`, `skills/capture`, `skills/propose`, `skills/routine`, `skills/drain`, `skills/assess`, `skills/promote`, `skills/hydrate` | One assumption, nine artefacts: an operator typing the same multi-stage prompt gets a different lifecycle each time, and a stage that ends when the model feels finished ends early. | The host offers durable multi-stage workflows with typed stages and per-stage exit checks. Retire them together or not at all — they share the assumption. |
| `templates/rules/design-system.md` | Guidance that must be triggered by description fires at 53%; a path-scoped rule fires at 100% (research 01 §10). | Description-triggered guidance measured at parity. |

**Two skill-level fields are deliberately not set.** A skill without
`context: fork` that declares `model:` overrides the *session's* model for the
rest of the turn, and `effort:` overrides the session's effort. A domain skill
loaded in the middle of a `/build` would therefore retune the run that loaded
it, so every skill carries `model: inherit` and only the operator-triggered
workflows — which own their whole turn — carry a concrete `effort:`. Retirement
test: a host that scopes both fields to the skill rather than the turn.

## Agents

| Component | Assumes | Retirement test |
|---|---|---|
| `agents/dev` | A builder holding the whole run's context confuses what it planned with what it built. | A model that separates the two reliably in one context. |
| `agents/reviewer` | A reviewer that saw the work being built cannot review it independently. It runs on Opus in every lane (#714): ADR 0005's ledger put the two models' fail rates at parity (18.4% vs 17.3%), but on Sonnet the first-attempt pass fell from 76% to 64% and review cycles rose from 1.38 to 1.52, and each cycle costs a builder rework. | Self-review measured at parity with fresh-context review. The model choice reverses if cycles and first-attempt pass on Opus do not improve on that Sonnet baseline. |
| `agents/architect` | Design produced inside an implementation context follows the implementation rather than leading it. | T5's delta. |
| `agents/steward` | Cross-file cumulative patterns are invisible to per-change review, whatever the reviewer's quality. | A per-change review that surfaces accumulation. |

## Carried, with an owner — the residual from #547

Four things ship on evidence weaker than the rest, recorded so they are not
mistaken for exercised behaviour.

Each names **who** produces the missing evidence and **when** — a criterion that
names its owner and its moment does not block a PASS (the operator's rule, 2026-09-06).

| What | Why it is carried | Owner, and the moment |
|---|---|---|
| The board writes in `skills/tracker/references/github.md` (item-add, Status, Priority) | Projects v2 is GraphQL-only, and the agent proxy in front of this container refuses every GraphQL query before GitHub sees it — proven not to be a token or scope problem: `gh auth token` returns the same proxy sentinel as `$GH_TOKEN`, and a raw `curl` of `viewer { login }` is refused identically. The recipes moved verbatim from `github-issues`, where they were exercised. | **The operator**, or CI — any session with unrestricted GraphQL. One `create`, re-reading the item's Status and Priority. |
| Every recipe in `skills/tracker/references/linear.md` | No Linear transport and no Linear repo are reachable from this environment. The recipes moved verbatim from the `linear` skill. | **The first consumer update — calibrate**, which has a Linear workspace. Create, transition, hold, Todo placement, ledger append, recorded on #547 then. |
| The `/assess` drain marking every entry done, folded or dropped | `skills/assess/SKILL.md` step 5 forbids an unattended run from draining: the slate needs somebody to answer it. The recipe's correctness is reviewed by reading. | **The operator**, at the first attended `/assess` drain after this lands. |
| Pinning an official MCP transport plugin | The marketplace entries for `github` and `linear` carry no version, so there is nothing to pin to; confirming it by installing one is the operator's call and was not taken. | **The operator**, whenever the transport swap is re-asked at a release. |

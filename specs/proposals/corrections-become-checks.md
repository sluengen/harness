---
proposal: corrections-become-checks
status: shipped          # draft | under-decision | accepted | shipped | rejected | split | superseded
date: 2026-12-05
shipped: 2026-12-11
related: [do-less-at-ingestion, vocabulary-not-rules]
---

# Corrections become checks, and history leaves the artefact

> **Shipped 2026-12-11.** All six breakdown items have landed (#844–#849), together with the five per-skill audits item 3 spawned (#851–#855) and the work the operator's two decisions of 2026-12-09 added: #857 copies the comment check into a consumer on request, and #858–#866 script every *Enforceable* procedure the audits named. All are children of umbrella #843. Its first close-out audit found one gap: #859's tests were red on macOS, because their expected `host:` line read a boot id only from Linux's `/proc`. #869 fixed it, and the second audit found no gap. The as-built records in `specs/features/plugin-surface.md` describe what each delivered; this file is the record of the decision, not of the behaviour. Two things did not ship as written. The comment check reaches a consumer as a stamped copy, `scripts/comment-check.cjs`, which `/harness:hydrate` writes and refreshes, instead of only as a line that runs the plugin's detector, because a consumer's CI has no plugin to run it from. And the first procedure script is `scripts/park-branches.js`, chosen by counting the newest 30 recorded failures and holds rather than the last 30 closed tickets, which carried only three. Skill and spine prose (every `SKILL.md` plus `AGENTS.md`) measured 59,164 words at `f747dba` and 39,830 at `5550a5e`, so the word-cap reopen trigger under *Not doing* is not met. Everything below describes the tree as it was on 2026-12-05 and is history.

## In brief

**So what.** When an agent gets something wrong, the harness's habit is to add a paragraph to a skill explaining what went wrong and why the rule now exists. Skills grew 17% in seven weeks this way, and stale explanations now cost review cycles. A team shipping 11,000 agent pull requests a month does the opposite: each correction becomes a check, and a rule's backstory stays in version history.

**What changes.**

| Today | After |
|---|---|
| A lesson usually lands as another skill paragraph | A lesson names the lowest rung it fits: code change, lint or type, test, script, and prose last with a reason |
| Skills and code carry ticket numbers and incident stories | Shipped files say what is true and why; the story lives in the commit or decision record |
| Nothing fails when a file narrates its history | A check in the gate fails on the common forms, with an error that says where the history belongs |
| Agents add comments freely | A check flags each comment an edit adds, as it is written |
| Fiddly multi-step procedures are described in prose | The most error-prone one becomes a small script the skill calls |

**What we need from you.** Nothing: accepted on 2026-12-06 with item 6 added.

## Settled already

| Question | Answer | Who, when |
|---|---|---|
| Take the fix-destination ladder, the prose problem and scripts for nuanced procedures forward? | Yes, all three | Scott, 2026-12-05 |
| A hard word or line limit per skill? | No. Some skills are procedural and long by nature; a fixed cap punishes the wrong thing | Scott, 2026-12-05 |
| What decides a skill's shape and length? | Anthropic's skill-creator guidance, not a harness-specific rule | Scott, 2026-12-05 |
| What is the real problem behind skill growth? | Agents turning every artefact into a diary of how it got there. Fix that and length follows | Scott, 2026-12-05 |
| Is a check for ticket numbers and incident markers "a guard over prose", which principle 2 refuses? | No. Principle 2 refuses guards that try to protect prose changes, which cannot be got right. A grep for a fixed pattern is a check that works. No principle change needed | Scott, 2026-12-05 |
| Is a lint banning comments worth pursuing for repos that use the harness? | Yes, think it through: how could the harness deliver one? | Scott, 2026-12-05 |
| How does the comment check reach a repo using the harness? | Both: a warning at write time in every repo, and an opt-in gate check the repo adds to its own gate, sharing one detector. A write-time refusal is out, because a hook refuses only where failure is unrecoverable or silent and consequential | Scott, 2026-12-05 |
| May shipped skills cite decision records? | No, banned with ticket numbers. A skill states the rule and its reason; an agent changing the rule finds the decision through the commit that introduced it | Scott, 2026-12-06 |
| Do review findings have to be proven by a run? | Yes, added as breakdown item 6 | Scott, 2026-12-06 |

## Why

**The principle is already ours, but the practice breaks it.** Principle 1 says enforcement sits on the lowest rung that can hold it, and prose comes last. Yet the improvement loop has no notion of a rung. The build reflection's cause line goes to the improvement ledger, the drain folds it into a ticket, and the ticket almost always amends a skill. So the default output of "we learned something" is more prose.

**The diary pattern, measured at `f747dba`.**

- **Skill and spine prose** (every `SKILL.md` plus `AGENTS.md`): about 49,600 words on 15 October, 54,000 on 5 November and 58,100 on 4 December. Skill references add another 36,400 words.
- **Ticket and decision numbers:** 55 ticket numbers and 30 decision-record numbers are cited inside shipped skill files. `build` alone has 8 ticket numbers and 14 history phrases ("retired", "burned", "which is why", "in a consuming repo"…). The phrase "measured in a consuming repo" appears 15 times.
- **Code:** comment lines make up half of `scripts/harness-config.js` (217 of 431 lines), with 26 ticket numbers. Its header spends 40 lines on which earlier readers existed, which tickets found which parser bugs, and why an earlier version of the comment gave a different reason for the file's location. The five hooks are 25–47% comment lines. `harness.yaml` carries ticket numbers in its comments too.
- **Line counts mislead.** `skills/build/SKILL.md` is 85 lines and 7,800 words, because each "line" is a paragraph. Skill-creator's "under 500 lines" guidance is met on paper and missed in substance.

**The stale history already costs review cycles.** `engineering` → *A retirement sweeps for every home* exists because "three consecutive tickets spent most of their review budget" chasing a retired sentence through docstrings and comments. The fix then was another rule: sweep harder. The cheaper fix is fewer homes. A sentence that narrates history goes stale on the next change, while a sentence that states the current rule only goes stale when the rule changes.

**Why agents do it, and why more prose won't stop it.** Agents copy the house pattern, and the house pattern is narration. They also confuse two things skill-creator asks for. "Explain the why" means stating the reason a rule holds, in general terms. It does not mean recounting which incident produced it. Nothing pushes back either: no check fails, and review treats a paragraph of history as harmless. An instruction saying "don't narrate" would be one more paragraph, competing with 85,000 words that demonstrate the opposite.

**What the Grok Bot team did** (Lauren Tan, AI Engineer, 14 November 2026; her open `pstack` skill set):

1. **Lint first.** About 99% of code comments are banned by a lint rule, and the error tells the agent to fix the root cause instead. A public example of the pattern (`totem/no-comments`) allows only doc comments on exported API, notes on behaviour forced by something outside the codebase, and suppressions that give a reason.
2. **An independent deletion pass.** `pstack`'s "Comment Sicko" agent deletes every comment outside a short keep-list: licence headers, behaviour forced by a dependency or platform we cannot change, public-API contracts, and links explaining a constraint code cannot express. Its rule: "a long justification without a proven keep-list exception is a confession." It flags the code the comment was defending for a rename, type or redesign that makes the comment unnecessary.
3. **The same treatment for markdown.** `pstack`'s `no-prose` classifies each claim in agent-facing prose as one of three kinds. If it restates code, delete it. If it is mechanically enforceable, encode it, then delete it. If it needs judgment, keep it only if a with-and-without trial shows it helps.
4. **History is retrieved, not stored.** A `why` skill "answers from the record, not the code": git history is the archive, queried when someone needs it.
5. **The ladder.** `pstack`'s `correct`: "Try architecture first, then types, then a lint whose error names the fix, then a test, and write docs last." Each new check is proven to fail on a real past mistake.

**Cost of doing nothing.** Growth continues at about 2.5% a week. Every skill read costs more tokens. Stale history keeps costing review cycles. And every consuming repo copies the pattern, because the harness's own files are the example its builders see most.

## Options

**Option A: a prose rule only.** Add "don't narrate history" to `engineering` and `authoring`. *Trade-offs:* cheapest, but it sits on the rung the evidence says fails. It competes with tens of thousands of words showing the opposite, and nothing fails when it's ignored.

**Option B: a size cap per skill.** A ratcheted word or line ceiling. *Trade-offs:* deterministic, but it treats the symptom and punishes long procedural skills that earn their length. Rejected by Scott on 2026-12-05.

**Option C (recommended): the ladder, applied to the loop and to the diary itself.** (1) The reflection and drain name a fix's rung, with prose last and justified. (2) History has one home, and a check in the gate fails on its common forms in shipped files. A clean-up pass removes what exists, and skill-creator's own guidance and with-and-without trials govern a deeper audit of what remains. (3) The most error-prone procedure becomes a script. *Trade-offs:* one new test in this repo, a one-time clean-up, and one new advisory hook. Consumers receive the rule, a review finding and a comment check the harness runs from its own plugin folder. Their lint configuration stays theirs.

**Option D: ship `pstack`-style commands to consumers** (`/no-comments`, `/no-prose`). *Trade-offs:* powerful, but it adds two commands to a surface we are trying to shrink, and it reaches into consumers' code style. Better adopted by a consumer directly from `pstack` if they want it.

## Recommendation

**Option C.** It applies principle 1 to the place the harness actually produces prose, and it removes the cause rather than capping the symptom. It traces to principle 0 (fewer homes for a sentence, fewer words read on every run), principle 1 (lowest rung that holds) and principle 5 (fix the system that produced the problem, not the instance).

**The ladder (cross-cutting; every item restates it).** A correction, whether a reflection's cause line, a drain fold or a review's suggested prevention, names the first rung that can hold it:

1. **Structure.** Change the code, interface or layout so the mistake cannot be written.
2. **Static check.** A lint rule or type, whose error names the fix.
3. **Test.** One that fails on the mistake, proven red against a real past instance.
4. **Script.** A deterministic helper the skill calls instead of describing steps.
5. **Prose.** A sentence in a skill or rule, for judgment only, stating the reason in the present tense. Choosing this rung carries one clause on why rungs 1–4 cannot hold it.

In a consuming repo, rungs 1–3 land in that repo's own code under its own ticket, which stays in our lane. The harness supplies the ladder, and the one check it ships for every repo is the comment check (breakdown item 5).

**The diary rule (cross-cutting).** A shipped file (skill, reference, agent, hook, script, template, the spine, configuration) says what is true and why it holds, in the present tense. How it came to be belongs in the commit body, the decision record or the as-built record, all of which exist already. Those are the sources to check when someone asks "why is it like this?" The test for a sentence: *if the history had been different but the rule the same, would this sentence change?* If so, it is diary. Code comments keep only this list: a contract on a public interface, behaviour forced by something outside the repo that we cannot change, and licence text. Specs, proposals, decision records and the as-built record are history by design and are exempt.

**Skill shape follows skill-creator.** For a skill's length, structure and wording, the authority is Anthropic's skill-creator guidance: keep the body lean and move depth into references, bundle a script for work every run repeats, explain the why rather than stacking MUSTs, and test a change with and without the skill. This repo adds no skill-shape rule of its own beyond a pointer to it.

## Not doing

- A word or line cap per skill. It treats the symptom and punishes legitimately procedural skills (Scott, 2026-12-05). Reopen if skills keep growing after the diary check and clean-up land.
- Shipping comment or prose commands to consumers. It adds surface and reaches into consumer style. Reopen if two consuming repos ask for it, or adopt `pstack` directly.
- Writing a comment rule into a consumer's own lint configuration (ESLint, Ruff). The plugin owns no file in a consumer's tree (decision 0022), ESLint needs a custom rule and Ruff has no such rule. Reopen if the hook and gate check prove too weak to change behaviour; a consumer can still ask its agent to write a native rule.
- Formal verification, property-based UI testing and auto-merged fix PRs from the same talk. They are calibrated for a product with users. Reopen when a consumer's stage line declares one.
- Checks over what prose *means*. Wording predicates stay refused. Only the form check below is proposed.

## Open decisions

| Decision | Options | Recommended | Who decides |
|---|---|---|---|
| Which procedure becomes the first script? | The landing step's gate-reuse decision · the drain's write, read back, prune sequence · whatever the review data shows | **Whatever the data shows.** Count which procedure the last 30 review failures and holds cite, then script the top one. The two named are hypotheses, not findings. | Builder, reported to Scott |

## Breakdown

1. **The fix-destination ladder.** Add the five rungs to `/promote`'s reflection cause line, `/build`'s close-out *reflect on prevention*, and the drain's fold. A fold on rung 5 states why 1–4 cannot hold it. Before a lesson is recorded at all, it passes two filters: it will still hold in six months, and it would change what a future agent does. Hashes, versions and counts drift, so they are left out (after `pstack`'s `reflect`). *Restates:* the ladder. · shares `skills/drain/SKILL.md` with item 4 · orphans none · `assurance:simple` · separable
2. **One home for history, and a check that holds it.** Add a unit test over tracked shipped files that fails on ticket numbers and a short list of incident markers, with an error naming where the history belongs. Clean up every current hit so the test lands green at zero: about 55 ticket numbers and 15 "measured in a consuming repo" lines in skills, ticket numbers and narrative in hook and script comments, and comments in `harness.yaml`. Move anything not already in a commit, decision record or as-built record into the relevant decision record. Add one present-tense sentence of the diary rule to `engineering` (code comments) and `authoring`'s prose reference (documents), and add a *diary* finding to `review-discipline` for narrative the check cannot see. Retire `engineering`'s "a docstring is a home" bullet and its measured paragraph, which exist only because history had many homes. *Restates:* the ladder and the diary rule. · shares `skills/engineering/SKILL.md` with item 3 · orphans none · `assurance:simple` · separable
3. **Skill audit against skill-creator.** For each skill, largest first (`build`, `promote`, `authoring`, `tracker`, `work-discovery`), classify its claims the `no-prose` way: restates code or config (delete); mechanically enforceable (send down the ladder, then delete); judgment (keep). Move procedure depth into references where skill-creator's progressive-disclosure guidance says to. Where a cut to judgment prose could change behaviour, run the skill's existing evals with and without the change before landing it. One ticket per skill, filed from this item's first pass. Add a path-scoped rule for `skills/**` that points to skill-creator as the authority on skill shape. *Restates:* the diary rule and skill-creator as the authority. · sequential after 2 (the check must hold first, or the audit's deletions regrow) · orphans none · `assurance:simple` per skill
4. **The first procedure script.** Measure which procedure the last 30 review failures and holds cite, write that procedure as a small script under `scripts/` (Node, no dependencies, run from the plugin root with `--repo`, like `landing-window.js`), and replace the skill's step-by-step prose with the call and its exit codes. Prove the script's test fails on a recorded past mistake. *Restates:* the ladder. · shares `skills/drain/SKILL.md` with item 1 if the drain sequence wins · orphans the prose it replaces · `assurance:complex` · separable

5. **A comment check, in the hook and in the gate.** One detector, a dependency-free Node script under `scripts/` run from the plugin folder, reports comment lines that a change *adds*, never existing ones. It works from a map of file extension to comment syntax, and passes a comment that carries a keep-list marker: licence text, a tool directive (`eslint-disable`, `noqa`, `type: ignore`, `prettier-ignore`) or an `external:` prefix for behaviour forced by something outside the repo. Doc comments on public interfaces pass in languages where they are lexically distinct (JSDoc blocks, Rust `///`). It has two callers. A `PreToolUse` `Write|Edit` advisory hook computes the edit's added lines and warns with a message that names the fix: rename or extract if the comment says *what*, fix the cause if it defends a workaround, move it to the commit body if it is history. A gate mode takes a commit range and exits non-zero. Harness's own `verify.sh` runs the gate mode, and `/harness:hydrate` offers it to a repo when interviewing for the gate, as one line the repo adds itself. Python docstrings are strings, not comments, so they are out of scope here: item 2's check and review cover them. *Restates:* the ladder and the diary rule. · shares the diary rule's wording with item 2 · orphans none · `assurance:complex` (a new hook and a new hydrate question) · separable

6. **Review findings are proven by a run.** In `review-discipline`, a blocking finding on code carries the command the reviewer ran and the output that shows the failure: a failing test, a repro script, or command output. A finding the reviewer did not run is dropped, including style, naming, structure and risks that need a future change to matter. The finding format becomes what, where, why, how and *proof*. Findings on prose, specs and designs are unchanged, because prose is verified by review or use, not by a run. *Restates:* the ladder (review is the verification rung). · shares `skills/review-discipline/SKILL.md` with item 2 · orphans none · `assurance:simple` · separable

## Risks

- **The reason disappears with the history.** Cutting a paragraph of incident narrative can also cut the one clause that told the agent *why* the rule exists, and skill-creator says the why is what makes a rule generalise. Mitigation: the clean-up rewrites each history passage to a present-tense reason rather than deleting it, and item 3 checks the large cuts with evals.
- **The check is gamed.** An agent writes "an earlier ticket" instead of a number. The marker list catches the common forms, review catches the rest, and the ladder says a recurrence moves the case down a rung. Accept some leakage; the aim is to stop the house pattern, not reach zero narrative.
- **Decision records bloat instead.** History moved out of skills could swell decision records. They are history by design and nobody reads them on every run, so this is the right place for the weight.
- **The comment detector is approximate.** It works line by line from a map of file extension to comment syntax, so a `#` inside a string or a shebang can be misread. As a warning, a false positive costs one ignored line. Where a repo makes it binding, the keep-list markers are the escape. A parser per language is not worth it at this stage.
- **Agents ignore the warning.** A warning can be read and dismissed. The gate check is the binding form for repos that want it, and harness runs it in its own gate.

## For the builder

Read against `f747dba` (main, 2026-12-05).

- Reflection: `skills/promote/SKILL.md` → *After the push* → **Reflect** (lines ~215–221). Close-out reflect: `skills/build/SKILL.md` §close-out step 5. Drain fold: `skills/drain/SKILL.md` outcome table.
- Counts in *Why*: `wc -w` over every skill's `SKILL.md` and `AGENTS.md` at `83c3f6f` (≤ 15 Oct), `1108910` (≤ 5 Nov) and `2debc9c` (≤ 4 Dec). Ticket numbers: `grep -o '#[0-9]\{3,4\}' -r skills --include=*.md`. Comment density: `grep -c -E '^\s*(//|#|\*)'` per file under `hooks/` and `scripts/`.
- Stale-home rule to retire: `skills/engineering/SKILL.md` → *A retirement sweeps for every home of what it retired*, the "docstring is a home" bullet and the "Measured:" paragraph.
- Hooks: `hooks/hooks.json` registers three `PreToolUse` `Write|Edit` hooks. An advisory reaches Claude Code only inside `hookSpecificOutput.additionalContext` (`tests/unit/test_advisory_hook_delivery_shape.py`). `Edit` carries `old_string` and `new_string`, and `Write` carries `content`, so an edit's added lines can be computed without reading the file. Codex hook compatibility is held by `tests/unit/test_codex_hook_compatibility.py`.
- Script precedent: `scripts/landing-window.js` and `tests/unit/test_landing_window_script.py`. Shipped JavaScript has no dependencies (`.claude/rules/scripts.md`).
- Guard evidence rules: a new test reads the index, not the working tree (`.claude/rules/scripts.md` → *Evidence*), and is proven able to fail with `scripts/mutate.py` or a staged probe.
- External sources: talk "All Code Is Slop (Except Mine)", Lauren Tan, AI Engineer, 14 Nov 2026 (youtube.com/watch?v=O_zcc6Xl12g). `pstack` skills `no-comments`, `no-prose`, `correct`, `why` and agent `comment-sicko` (github.com/backnotprop/pstack). Skill-creator guidance: *Progressive Disclosure* and *Improving the skill*.

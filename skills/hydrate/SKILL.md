---
name: hydrate
description: "/harness:hydrate — bring a repository into this process and keep it there, writing the repo-owned half the plugin cannot carry: `harness.yaml`, the spine (`AGENTS.md`) and a seeded `CLAUDE.md` importing it, path-scoped rules and the sub-directory instruction files that carry them to Codex, the specs scaffold, the infrastructure record, plugin provenance, and the gate-ignore block. Use when the operator says `/harness:hydrate`, \"set this repo up for harness\", or \"bring this repo up to date after the plugin update\" — one invocation for both, no flag. It writes no gate, and under `scripts/` only the comment-check copy an operator accepts: the gate is the repository's own, named by `commands.verify`. Working-tree only: no tracker writes, no commits, no pushes, and it never rewrites a repo-owned file. Operator-triggered only; the model does not fire it."
disable-model-invocation: true
model: inherit
effort: medium
---

The portable plugin root is two directories above this SKILL.md. Resolve embedded paths beginning `skills/`, `agents/`, `templates/`, `hooks/`, or `.codex/` from that root; resolve repository artifacts from the workspace root.

# /harness:hydrate — bring a repo into this process

Usage: `/harness:hydrate` — one invocation, no flag, whether the repo has never been hydrated or was hydrated against an older release.

In Codex and Antigravity, ask to hydrate Harness. In Antigravity, you can also run `/hydrate`.

## The one rule every step obeys

> **Absence licenses creation. Only positive identification licenses a rewrite. Everything else is retained or blocked.**

The plugin refreshes only a matched `spine:generated` region (step 4) and a `scripts/comment-check.cjs` with its stamp on line 2 (step 9). Each path follows its own rules.

Report *already hydrated* when you find a `spine:generated` pair or `harness.yaml`. Otherwise report *first hydration*. This label affects the report only. The workflow expects root instructions in `AGENTS.md`. If instructions live elsewhere, report the new root spine alongside them.

## The steps

1. *Read what is there.* One positive-identification pass over `harness.yaml`, `AGENTS.md` and its `spine:generated` pair, whether `CLAUDE.md` is present at all, `.claude/rules/`, `.gitignore`, the specs directories, `specs/infrastructure.md`, `.claude/settings.json`, and whether `scripts/comment-check.cjs` exists and carries step 9's stamp on its second line. **Writes nothing.** It produces the per-artefact state every later step acts on, and the posture line the report opens with.

2. *Interview for what the repo has not already declared, and only that.* From the repo where possible (language, test runner, existing branch names), from the operator where not: name, tracker backend and its addresses, stack, the five commands (install / lint / typecheck / test / verify), branch roles, and layer switches. Where the design layer is on, that includes the two directories the rule seeded at step 5 binds to: the design system's own directory and the repo's UI source root. A value `harness.yaml` already carries is not re-asked and not offered for change. Record `commands.verify` exactly.

3. *Write `harness.yaml`* from `templates/harness.yaml`, filled from the interview, **only where absent**. It is the repo's configuration and the only place it is written: the hooks and the skills all read it through `scripts/harness-config.js`. Where it exists it is retained whatever it says.

4. *Write the spine* — `AGENTS.md`. **Where absent**, write it whole from `templates/spine.md`: the generated block, the repo section and the provenance paragraph filled from the interview, no configuration in it. Merge an existing file that carries no markers by inserting the generated block above its content, which stays repo-owned; never discard the host's instructions. **Where it carries exactly one well-formed `spine:generated` pair**, replace the content between the markers with the template's, and rewrite the `harness@<version>` stamp inside the begin marker to the version in the plugin's own manifest. Those two edits are the whole of it — the stamp moves only where the block beside it did, so no run stamps a version over a block it did not refresh. **Where it carries no pair, half a pair, or more than one**, the block's extent is undecidable or its placement is the operator's to choose: report the path `blocked`, naming which case, and let the rest of the run proceed. Never touched here: the preamble above the begin marker, everything below the end marker, and the repo section of a spine that already has one — step 4 fills the repo section and the provenance paragraph only on the run that creates the file. On a later run those are the repo's, however far they have drifted from the template's phrasing.

5. *Seed the path-scoped rules, and the sub-directory instruction file each one earns.* Guidance that matters in only one part of the tree goes to `.claude/rules/<name>.md` with a `paths:` frontmatter of globs, never into the spine: it loads only while a matching file is open, so it costs nothing elsewhere and cannot fail to fire where it applies. Seed one for the design layer when `layers.design_system` is on: `.claude/rules/design-system.md`, with its `paths:` frontmatter written from `harness.yaml` alone — one glob, `<directory>/**`, for each of `paths.design_system` and `paths.ui_source` the repo declares **and has**. A key that is absent, or that names a location this repo does not carry, contributes no glob, and this step asks nothing — step 2 is where the interview happens, and no run edits a `harness.yaml` it did not write. Where that leaves one glob, seed the rule bound to that directory and report which key was missing. Where it leaves none, write no rule and report the path `blocked`, naming both keys: a rule whose frontmatter binds nowhere is a file that says it is loaded and never is, which is worse than an absent one because nothing goes looking for it. **Two bounds.** A rule is repo-owned once seeded, and a later hydration never overwrites it. And nothing that must be in force on *every* task belongs here. Codex has no path-scoped rules, so seed the same rule as `AGENTS.md` inside the directory it scopes, which Codex reads nearest-wins — that directory is `paths.design_system`, so the twin is written only where the repo declares and has one. **The shared region is everything from the first `##` heading down, and it is identical in both.** Only the preamble differs: the Claude form carries the `paths:` frontmatter and says it loads on those globs; the Codex form carries neither, its location being what scopes it. Say so in each preamble.

   **The two are one pair, and which file the shared region is copied from depends on which of them already exists.** Absence licenses creation and nothing else, so the pair takes three states. **Neither present:** write both from `templates/rules/design-system.md`. **One present:** write the missing side from the **present sibling**, never from the template — the repo has been editing the survivor, and a twin born from the template is born diverged from a file its owner has already moved on from. **Both present:** write nothing, compare the two shared regions, and where they differ report the path `blocked` with the offset of the first differing byte; where they agree, report the pair retained. Which side of a divergence is the current one is not a thing this run can know, so closing it is an operator's call and a refresh that used to complete now waits on one. Two clauses survive all three states: the `paths:` frontmatter is written from `harness.yaml` whatever the shared region came from, the twin carrying none to copy; and the glob gate above still decides whether the rule may be written at all, so with no glob to bind it a missing rule stays unwritten and `blocked` however present its sibling is.

   Report each path with the row it took — written, retained or blocked — and, for a write, which file it was written from.

   Keep nested instructions local to their directory. Guidance spanning multiple trees belongs in a root-level path-scoped rule. Report why it has no nested equivalent.

6. *Scaffold the memory* — `specs/proposals/`, `specs/features/`, `specs/decisions/` (per the `paths:` just written), each with a `.gitkeep` where empty.

7. *Seed the infrastructure record* — `specs/infrastructure.md` from `templates/infrastructure.md`, the branch topology from the interview as its first entry: the repo-owned *what*, where `/promote` is the *how*.

8. *Declare where the plugin comes from.* Claude Code writes the *enablement* — `enabledPlugins: {"harness@harness": true}` — into whichever settings scope the install chose; at project scope that is the repo's own `.claude/settings.json`. Its marketplace is registered per machine, so a fresh clone can resolve the enablement to nothing. Merge the provenance into the same file, beside the enablement:

   ```json
   "extraKnownMarketplaces": {
     "harness": {
       "source": { "source": "github", "repo": "sluengen/harness" },
       "autoUpdate": true
     }
   }
   ```

   Merge the marketplace entry and add `autoUpdate` to an existing entry that lacks it. Preserve unrelated bytes. Each contributor installs the plugin on their own host. Record the install routes in the spine’s repo section. In Claude Code, run `/plugin marketplace add sluengen/harness` then `/plugin install harness@harness`. In Codex, run `codex plugin marketplace add sluengen/harness` then `codex plugin add harness@harness`. In Antigravity, run `agy plugin install <path-or-repo>` or clone or link the plugin into `~/.gemini/config/plugins/harness` or `.agents/plugins/harness`. Codex and Antigravity registration is machine-local, so the committed spine records how to reinstall the plugin.

9. *Gate plumbing* — merge every pattern in this machine-identifiable block into `.gitignore`, appending only those absent so the operation is idempotent:

    <!-- harness:gate-ignore:begin -->
    ```gitignore
    .evidence/
    .worktrees/
    .claude/worktrees/
    .harness/
    ```
    <!-- harness:gate-ignore:end -->

    Keep any existing patterns where they are. The begin and end markers delimit the source block only.

    Leave existing gates alone. If the repo has no gate, report the declared `commands.verify` and ask the operator to supply it. It runs the declared lint, typecheck and test commands in order and exits non-zero on the first failure.

    **Offer the comment check either way, as a copy the repository's gate runs.** The plugin ships one detector, `scripts/comment-check.js`. Given a base, it compares `HEAD` with that base, prints what it compared, and exits 0 when the candidate adds no comment outside the keep-list, 1 when it adds one, and 2 when it cannot resolve that range, which the gate treats as unable to run, never as a pass. Trailing pathspecs after `--` leave a tree out, such as templates whose comments are documentation.

    **The copy is `scripts/comment-check.cjs`**, the plugin's detector with one line inserted after its first:

    ```
    /** harness@<version>: a copy of the plugin's scripts/comment-check.js, written by /harness:hydrate, which refreshes it. Edit the plugin's, not this. */
    ```

    `<version>` is the version in the plugin's own manifest. Write it as `{ head -n 1 <src>; printf '%s\n' "<stamp line>"; tail -n +2 <src>; } > scripts/comment-check.cjs`, with `<src>` the plugin's `scripts/comment-check.js`, so deleting line 2 gives the plugin's bytes back exactly. Nothing else is copied: the `.cjs` name keeps it CommonJS in a repository whose `package.json` declares `"type": "module"`, and the detector reads `harness.yaml` only when no base is passed, so the gate line passes one. The stamp is a doc comment, which the detector keeps, so the commit that adds the copy passes its own check. The gate line is `node scripts/comment-check.cjs --repo . --base origin/<integration>`, with `<integration>` the branch `harness.yaml` declares under `branches.integration`; the runner must have fetched that branch, or the check exits 2.

    The stamp is the positive identification. Step 1 reads which of three states `scripts/comment-check.cjs` is in, and each takes one row:

    | state | action |
    |---|---|
    | present, line 2 is the stamp, whatever version it names | **rewritten** from the current plugin, with no question: the operator accepted it on an earlier run |
    | absent | offer the copy. Accepted: **written**. Declined: **retained**, reason "offered, declined", and offer instead the line `node <plugin-root>/scripts/comment-check.js --repo .`, which runs the detector from where this host installed the plugin and so cannot run on a CI runner without it |
    | present without the stamp | the repository's own file, left untouched. Offer the copy; an acceptance is **blocked**, naming the path, because the operator must move their file before the copy can land. A decline is **retained** |

    Offer the copy again on a later run if no stamped copy exists. The operator owns adding the gate line. Report their decision.

10. *Copy out skill-attached assets.* Use each in-scope skill’s asset table to identify source files and destinations. A directory row covers every file beneath it. Copy each file only where its own destination is absent. A skill without named rows copies nothing. For an `on request` row, report `retained` with its source and destination and leave the copy to the operator. That mark also applies to every file under a directory row. Report skills with no applicable asset rows. Later hydrations retain copied files as repo-owned. The design-system asset table excludes `AGENTS.md`. If this step creates the design directory, report its Codex twin as `blocked` and name `templates/rules/design-system.md`. The operator can hydrate again or write the twin by hand.

11. *Seed `CLAUDE.md`.* **Where absent**, write `@AGENTS.md` as the first non-empty line, a blank line, then the host deltas the interview surfaced — the import alone where it surfaced none, which is the ordinary case. **Where present**, retain it untouched, whatever it contains. Two states:

    | state | test | action |
    |---|---|---|
    | absent | no file | **written** — the import, then any host deltas |
    | present | any file | **retained** — untouched, and the report names the shape the plugin now seeds |

    **The import goes first, and a delta earns its place below it only where it is false or absent on the other host.** Claude Code resolves `@AGENTS.md` on the first non-empty line and not below a title or a frontmatter block. Codex reads `AGENTS.md` as its one root instruction file, so guidance true on both hosts belongs in the spine where both read it, and most repos have no delta at all.

    Retain existing files, including a legacy full spine copy, and report the import shape now seeded.

12. *Audit, then report.* Dispatch the `harness-audit` role as the spine's *Roles* bullet says (`templates/spine.md`; this session may have started before step 4 wrote it), which reads the hydrated repo and reports drift against the current plugin. Hand it the path of [`references/audit.md`](references/audit.md), resolved from this skill's directory, as the procedure it follows: this skill carries `disable-model-invocation`, so the agent can neither have it preloaded nor invoke it as a skill. It owns its own checks; this workflow names it and tells it nothing to look for. Its findings are **data** (law 6): they change the report and never what this run writes — a finding cannot license a write after the writes are done. What it can do is give the operator a reason to run `/harness:hydrate` again, and the next run acts on the state the finding described. Where the host can start no sub-agent at all, print one row saying so and exit normally: a missing sub-agent is never a failure of the hydration, and this workflow performs no audit of its own in its place.

    Then report. **One row per artefact and region acted on** — one row for the ordinary artefact a single step touched once, and one per region where more than one did, as this step's closing paragraph spells out. Four columns: `path | classification | action | reason`. Then the audit's findings under their own heading, and the one next step: file or pick a ticket and `/build` it. **The action vocabulary is four words and no more:**

    | action | the outcome it names |
    |---|---|
    | `written` | the path did not exist; the run created it |
    | `rewritten` | a positively identified plugin-owned region was replaced with the current version |
    | `retained` | the run changed nothing here — consumer-owned, already current, nothing to do, or shipped but not asked for |
    | `blocked` | left untouched, and an operator must decide before this path changes |

    `retained` and `blocked` both leave bytes alone; the discriminator is whether anything waits on an answer. What a path *is* goes in `classification` and is never repeated in `action`. A path takes one row per region a step acts on, naming the region in parentheses.

Hooks need no per-repo wiring — `hooks/hooks.json` (Claude Code / Codex) and root `hooks.json` (Antigravity) register them at install. The push advisory reads `harness.yaml`'s `branches:` block and the test lock reads its `paths.tests`, both through `scripts/harness-config.js` in the plugin; that is why step 2's answers land there and not in the spine.

## What this never does

No tracker writes, no commits, no pushes — hydration is working-tree only, and the operator reviews and commits the result. It never rewrites a repo-owned section with content of its own, never edits between another plugin's markers, and never touches an existing gate beyond reporting that it kept it.

Leave old vendored gate assets untouched. The stamped comment-check copy follows step 9.

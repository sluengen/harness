---
feature: plugin-surface
status: implemented
last_updated: 2026-12-30
---

# The plugin surface

> The harness is a spec-driven development process shipped as native plugins for Claude Code and Codex. Both packages carry the same skills, lifecycle procedures, role guidance, and hooks under one version, plus the guards this repo runs over them. Since #621 the assurance is the gate a repo declares in `commands.verify`, run and read by an agent in the run (the reviewer, since #731), plus the independent review; server-side controls are the repository's own and are neither required nor assumed. This record is the canonical answer to "what is the harness now" (v5, ADR 0017); its registry-era predecessor, the `guidance-system` record, left the tree with `specs/retired/` at #547 and stays in git history.

## Behaviour

### One plugin, one version

The repository root **is** the plugin. `.claude-plugin/plugin.json` and `.codex-plugin/plugin.json` name the same `harness` release at one semver (`11.0.0` at this record's date). `.claude-plugin/marketplace.json` and `.agents/plugins/marketplace.json` expose that root through each host's native marketplace contract. The manifests are updater-facing selectors; the generated spine markers in `templates/spine.md` and in `AGENTS.md` carry the same version. **#705 retired the third marker** with the copy that carried it: `CLAUDE.md` is now `@AGENTS.md` plus the host deltas and carries no `spine:generated` stamp at all, so the parity guard enumerates every version-bearing operand there is and reaches for no fourth — the by-construction subsumption it used to rest on went with its subject. `tests/unit/test_spine_template_parity.py` and `tests/unit/test_native_codex_plugin.py` reject a mismatch on every gate run. There are no per-file versions, no `guidance:` headers, no `registry.yaml`, and no consumer lock file — the whole distribution channel ADR 0017 retired. Since #537 each of the nine lifecycle workflows ships **once**, as a skill under `skills/<name>/SKILL.md`, and both hosts read that one artefact: Claude Code exposes it as a slash command under the plugin prefix every plugin skill carries, and Codex discovers it from `skills/` — the only content key `.codex-plugin/plugin.json` declares. The generated `command-*` and `agent-*` mirror skills are gone.

**When it moves (#556, superseded by #588, owned since #589).** #556 moved the bump off the release hop and onto the *start* of a release cycle, on the integration branch, because nothing in this repo can write at the hop: the automated promotion opens a pull request whose head is the integration branch itself and pushes nothing new, and a bump authored onto the release branch by hand leaves `scripts/promotion-step.sh`'s content-divergence pre-condition non-empty and wedges every later nightly. The occurrence that forced it: the release merged on 2026-09-05 (`a609d5b`) carried both manifests at `6.0.1`, and `7.0.0` reached the integration branch the next day, so a consumer running `claude plugins update harness` in between was told it was already current over bytes that had changed. **#588 retired that obligation and gave it to nobody.** The plan was to hand the bump to `scripts/promotion-step.sh` at the hop; that implementation was built and removed before landing, because the hop's commit slot has to be created by writing a ref and GitHub raises no workflow run from a commit written with `GITHUB_TOKEN` — the bumped head would carry no required check, the script's poll would spend its full wait and exit 1, and the next night would read the same runless SHA, so the promotion would wedge permanently rather than once. Between #588 and #589 the version was therefore raised **by hand at a release**, with no builder owing a bump and no guard checking for one; #589 gave it an owner and the paragraph below records what that owner does. `specs/architecture-principles.md` carries the superseded clause and four dated amendments, the spine's *Repo principles* names `/build` step 1 as the owner and minor as the floor, `skills/promote/SKILL.md` still does not name a version bump as content the release branch may gain, and `skills/build/references/reconcile.md` no longer carves this one value out of the monotonic-field trap by name — it states the general rule instead, that a value both branches compute from a predecessor which cannot move while they run is agreement rather than a collision.

**Who moves it now (#589).** `scripts/plugin-version.js`, run by `/build` step 1 in the new worktree between the worktree's creation and the run-state write — before the first edit of the change being built, so the raise lands inside the tree the gate certifies and the reviewer reads, and no second commit follows the verdict. That ordering is the whole reason `scripts/land.js` is the wrong home despite being the obvious one: a content edit after the certifying gate voids the marker the verdict binds to. The script reads the homes — five between #558 and #705, four since, because a `CLAUDE.md` carrying no marker is not one — out of the **working tree** rather than the index, because its operand has to be the bytes it is about to modify; the shipping-tree claim stays where it was, with the index-reading parity guards running inside the gate over the committed raise. It compares the homes' agreed version against the release branch's `.claude-plugin/plugin.json`, read through `refs/remotes/<remote>/<release>` after a fetch of the whole remote, with the release role taken from `harness.yaml` through `declaredBranches` rather than named in the source. Equal versions raise the minor and zero the patch across every home; an integration version already above the release's writes nothing and reports `already-ahead`, which is what every ticket after the cycle's first sees. A release version above the integration's refuses in one of two ways, told apart by `git merge-base --is-ancestor HEAD <release-commit>`: `stale-base` when the release branch already contains this checkout's HEAD, whose remedy is a rebase, and `release-ahead` when it does not, which is `promotion-step.sh`'s own content-divergence condition. A declared release ref that will not resolve refuses at exit 2 rather than skipping — the `NO_RELEASE_REF` behaviour of the deleted guard is the failure this refuses by construction. Since #739 `/promote` runs the same script a second time, at the landing altitude after its rebase and before its gate, so a release made between step 7 and the landing cannot leave the candidate at a released version; *#739* below records what that run does with each answer.

Membership in the home set is **positive identification, never absence**, and that is the property with the largest blast radius here. `/build` step 1 is shipped guidance, so this runs in calibrate, nano-erp and lab-book too, and each of those carries an `AGENTS.md` marker naming the harness version that hydrated it. A writer that raised every `spine:generated` marker it found would rewrite three repos' record of which guidance they run, silently, on their next build. A repo is a plugin source only by carrying `.claude-plugin/plugin.json`, and a marker is one of *this* plugin's homes only where the name it carries equals that manifest's `name`. The absence check is the first thing the script does, before the configuration read and before any network call: measured at review by running the shipping script against `/Users/scottluengen/Code/calibrate` with `--repo`, which printed `no-plugin-manifest` at exit 0 and left that repo's `AGENTS.md` byte-identical (`harness@7.0.0`, unmoved). `tests/unit/test_plugin_version_script.py` holds the same property over a fixture, together with the marker-naming-another-plugin case, and every fixture names a plugin and versions this repo has never published so a hardcoded `harness` or `8` would be indistinguishable from nothing.

The homes are rewritten by **substring**, never reserialized. `.codex-plugin/plugin.json` carries `keywords` and `defaultPrompt` as single-line arrays that `JSON.stringify(…, null, 2)` reflows, which would turn a three-character change into a fifteen-line diff in the first review of every cycle. Only the version's own span moves; interior spacing, the marker's name and the line's whitespace survive byte for byte. Reads parse and writes splice: the plugin name comes from `JSON.parse`, the span from a pattern. The marker pattern is `test_spine_template_parity.py`'s `_BEGIN` with its literal `harness` generalised to a capture and otherwise structurally identical, so no marker that guard can see is invisible to this writer, and it is line-anchored — an unanchored pattern makes a marker quoted inside a sentence a second site, which refuses the home rather than raising it. The manifest pattern collects every `"version": "…"` site and requires exactly one, so a future nested `version` refuses loudly instead of having its first hit rewritten. All homes are read and validated before any write, so a refusal never leaves a partial write behind; the writes are not atomic as a set, and `homes-disagree` is the refusal the next run gives if they ever diverge.

**The level is minor, and the script never decides otherwise.** The compatibility grammar carried a `patch` level — "wording only, no behaviour change" — from before ADR 0015: with a runtime, a reworded skill body changed nothing a consumer executed, and with the runtime retired the shipped product is prose, so a reworded body is a behaviour change. **#590 retired that level** (the paragraph below), so the floor is now also the bottom of the grammar rather than one step above it. There is no `--level` flag, because a flag would invite a guess at step 1. A raise above the floor is a judgment about the whole diff, so it belongs to the review: `skills/review-discipline/references/certifying.md` gained *The version class*, which puts the version homes in scope for every change that carries them and asks whether the diff exceeds the floor. Verified by use rather than by a wording predicate (law 2; ADR 0017 D5), in two fresh contexts differing only in the diff: a change that flips a hook's verdict from deny to allow returned *raise to major*, and a pure refactor of the same hook — the refusal string extracted into a helper, byte-identical text, identical conditions — returned *the floor is correct*, three times out of three.

**And the floor is the whole grammar now (#590).** #589 raised the floor to minor and left open, in `specs/architecture-principles.md` itself, whether `patch` kept any meaning; #590 took the first of that ticket's three options and retired the level, so the grammar is minor and major. The ground is narrower than emptiness: a level earns its place by the consumer action it names, and only major names one — a decision rather than an auto-pull. Patch and minor both leave the release to arrive on its own, so patch subdivided the half no consumer acts on, and the inert class it was reached for — a comment inside a shipped hook — buys that consumer nothing by being called a patch. The provenance supports it: D3 of the *Merge the guidance repo into the harness* decision, which this grammar derives from, named minor and major and no third level (`d334232`, 2026-06-13, is where the `Patch` bullet entered the restatement instead). Two things it deliberately does not touch, and the distinction is the whole care in the change: the version keeps **three components** — `raised` still writes `X.Y.0` and a review-time major still writes `X.0.0`, so no manifest version, no spine stamp and no parity guard changed — and a reworded body keeps a home on minor, whose condition it already met. Patch's two recorded inhabitants are the argument and they are the whole of it: `6.0.1`, written at `15908d2` (2026-09-01), carried unchanged through `60ec53e` and `971bbdc`, and still the release branch's version at `a609d5b` (2026-09-05) — the very commit the #556 amendment names for telling a consumer it was current over bytes that had changed — and `7.0.1`, the one cycle open three commits wrote over the same `7.0.0` predecessor `f4ecfa7` (`83442ef`, `baa3e82`, `b9aca3d`), raised to `8.0.0` at review (`901e6dd`, and `fa3b8a9` naming that same open from ADR 0018). One caught, one not; neither named anything a consumer could act on. The change is prose in four files — the grammar, this repo's two spine copies' *Repo principles* bullet, and the header comment of `scripts/plugin-version.js` — and it carries **no test**, because law 2's subject is code and a criterion about what a document says has no measuring test (#511, #520). The evidence is the gate plus a reviewer's read of the amended section against the retired bullet, against ADR 0015's retirement of the runtime, and against a re-derivation of the *level, worked* verdict below, which still returns major off the unmoved *interface change* clause. `templates/spine.md` gains nothing: the bullet lives after the `spine:generated` block, in the section each repo owns.

A bump moves four files since #705: the two manifests and the `spine:generated` marker in `AGENTS.md` and in `templates/spine.md`. It moved five between #558 and #705, the fifth being the copy's own stamp. Since #588 **nothing measures that it happened**. `tests/unit/test_release_version_cycle.py` — 713 lines — compared the index's `.claude-plugin/plugin.json` version against the highest one any locally present release-role ref carried and failed when this tree's content differed from the release tree without a strictly greater version; #588 deleted it together with the obligation it enforced. Its record is that it enforced nothing where it mattered: under `ci.yml`'s bare shallow checkout it found no release ref, reported `NO_RELEASE_REF` and skipped on every `push: dev`, and the one run that did compare — the nightly promotion of 2026-09-06, run 34046398127 — failed `Kind.EQUAL` and stopped the promotion it was written to protect. #580 had just given that checkout `fetch-depth: 0`, which is what would have made it compare on every push instead. The key stays and `ci.yml`'s comment now records why: no gate stage requires it, removing it is an untested change to the one checkout every gate run depends on, and nothing now fails if a later edit re-shallows the clone. `tests/unit/test_nightly_promotion_workflow.py` lost the two assertions that pinned that key and the single-checkout count, both still green at deletion, because the guard they were a precondition for no longer exists. What survives measures **agreement, not movement**: `tests/unit/test_spine_template_parity.py` derives the reference from the manifest, refuses a reference that is not `X.Y.Z`, and fails when the manifest and the two enumerated spine markers disagree; the third marker, and the prefix assertion that reached it without a fourth operand, went at #705 with the copy, with `tests/unit/test_native_codex_plugin.py` holding the two manifests equal. So a bump that happens must be complete across all four homes, and a bump that never happens is invisible to the gate. #589 left that unmeasured on purpose rather than by omission: the writer at `/build` step 1 either performs the raise or refuses loudly at exit 2, and a gate stage re-reading the same two operands would share them with the mechanism it was meant to back up, which is not a second defence (P0, and #580's shared-operand finding).

**The level, worked (#565).** By the time #565 was reviewed, `main` had been promoted to `7.0.0` (`d7f39e4`) and `dev` had already diverged from it (`2aca9b0` and its merge, neither a version-bearing change), so the cycle-start guard above — deleted at #588 — was already failing `EQUAL` before this ticket touched a byte — any tree shipping `dev`'s current content needed a version strictly greater than `7.0.0`, named in the guard's own remedy message. That settles *whether* to bump, not *how far*. The ticket's own change removes `disable-model-invocation` from `digest` and `assess`, which is precisely a *refusal reason changed* under `specs/architecture-principles.md`'s compatibility grammar — a call that `Skill(digest)` and `Skill(assess)` used to refuse now succeeds — so patch ("wording only, no behaviour change") does not fit, and minor is excluded by name (minor requires invocation and refusal reasons unchanged). The candidate as built declared `7.0.1`; the review raised it to `8.0.0` and re-ran the gate green over the corrected tree, on the reasoning above rather than the cycle-start default, which governs only the *first* bump of a cycle and not a later change's own compatibility class.

The shipped inventory, counted at tree `8281ecf` — the tree #547's build produced, and the one every figure below was measured over. `tests/unit/test_landing_page_inventory.py` derives the skill, agent and hook figures from the tracked tree in both directions and holds `docs/index.html`'s printed counts to them, so those three cannot go stale in silence; the remaining rows are a reviewer's count at that tree.

| Surface | Count | Where |
|---|---|---|
| Skills | 17 directories | `skills/*/SKILL.md`, all authored: the 9 lifecycle workflows (`assess`, `build`, `capture`, `drain`, `init`, `promote`, `propose`, `review`, `routine`) and 8 craft skills (`architecture`, `authoring`, `design-system`, `engineering`, `review-discipline`, `tracker`, `work-discovery`, `worktree-isolation`). #547 took the craft set from 15 to 7 and #626 added `design-system`, the first skill to carry copied-out assets; *The skill surface after #547* below records every merge and every deletion with its reason. A workflow is the subset whose `description` opens with the slash trigger it answers to — the shape `tests/unit/test_native_codex_plugin.py` derives rather than lists. `tests/unit/test_landing_page_inventory.py` derives the inventory and the page's printed counts from the tracked tree. |
| Agents | 5 files | `agents/*.md` (`architect`, `dev`, `reviewer`, `reviewer-feature`, `steward`). `reviewer-feature` arrived at #547: a body that defers to `agents/reviewer.md` in full over two lines of frontmatter that buy the deeper model |
| Configuration | 1 file | `harness.yaml` at the repo root, read by one shared reader, `scripts/harness-config.js` |
| Hooks | 6 scripts | `hooks/*.js`, auto-discovered from `hooks/hooks.json` by both manifests via `${CLAUDE_PLUGIN_ROOT}`; `hooks/package.json` pins CommonJS |
| Templates | 11 files | `templates/*.md`, `templates/harness.yaml`, and `templates/rules/design-system.md` (#547) — referenced from the skill bodies as their assets (e.g. `authoring` → `templates/change.md`, `init` → `templates/harness.yaml`); the physical directory is shared rather than per-skill |
| Path-scoped rules | 3 files | `.claude/rules/*.md`, each with a `paths:` frontmatter of globs: `scripts.md` (scoped to `scripts/**`, `hooks/**`, `tests/**`), `design.md` (the design directory and `docs/**`), and `design-system.md` (#547) on those same two globs. Since #626 the design glob reads `skills/design-system/assets/**` in this repo, because that is where `harness.yaml`'s `paths.design_system` now points; `scripts.md` also names `skills/design-system/assets/build_design_tokens.py`, the one Python file this repo owns outside `scripts/` |

How and what follows ADR 0017 D3's pattern: the skill body states the method, a plugin asset argues it (`skills/engineering/references/principles.md`; `skills/review-discipline/references/craft.md` is the running precedent), and a repo-owned asset records local reality (`specs/architecture-principles.md` for design, `specs/infrastructure.md` for operations, the spine's *Repo principles* section for build). Two skills carry it since #547, not three: `engineering` for build and `architecture` for design. The `infrastructure` skill was the operate leg and is deleted — `/promote` already transcribed the whole promotion loop and cited the skill exactly once, in a parenthetical, so the skill was a second copy of a procedure the workflow owned. The three obligations it alone held moved into `skills/promote/SKILL.md`: the back-merge after the release hop, *the tree that lands equals the tree the gate certified* where a protected target forces a pull request, and the reserved exit code separating an infrastructure failure from a red tree. The repo-owned *what* stays in `specs/infrastructure.md`, where it already was.

### Evidence follows its subject

ADR 0019 is the one evidence contract. The spine carries its full subject matrix; architecture principles, authoring, engineering, review, the build procedure, roles, and templates cite it and state their own action. Executable behaviour and mechanically enforceable invariants retain RED then the smallest GREEN. A runtime or compatibility floor has a declared floor and functional execution on every supported environment; configuration and generated artifacts use a validator, producer check, or smoke without duplicate consumer suites. Prose is reviewed or used directly, never judged by a predicate or wording guard, and an unobserved preventive guard requires a recorded risk decision. The prose discipline is `skills/authoring/references/prose.md` since #547 folded the `writing-quality` skill into `authoring`: the minimum effective edit, the author's terminology and cadence preserved, and a sentence carrying no decision, constraint, evidence, action or necessary context cut. Developer and reviewer roles load that reference immediately before substantial handoffs and review reports; `/build` and `/capture` load it before authoring change specs, while short status and structured output stay outside it. A criterion may change before implementation only with evidence, a smaller replacement, owner approval, and a tracker amendment; it is never silently descoped.

### Landing-page muted text

The source muted token is `#656d8c`; the generated `--muted` declaration in `docs/index.html` resolves from it through `color.semantic.text.muted`. Normal-size muted text meets WCAG 2.1 AA's 4.5:1 contrast floor on the page background, white cards, marker panel, and both body-gradient endpoints. `tests/unit/test_build_design_tokens.py` measures those five rendered surfaces, while `skills/design-system/assets/build_design_tokens.py --check` (relocated from `scripts/` at #626) keeps the page's generated token region aligned with `tokens.json`.

### Landing-page install layout

The self-contained public page keeps three install cards above its existing 780px breakpoint and one below it. The `.install` grid uses `minmax(0, 1fr)` tracks and `.step` permits shrinking, so long commands cannot widen the document; each command block remains horizontally scrollable within its card. Ticket #534's browser captures at 1440, 834, 781, 779, and 390 CSS pixels recorded no document-level horizontal overflow after this containment change.

### The spine

There is **one** always-loaded spine, `AGENTS.md`, and both hosts read it; `CLAUDE.md` is `@AGENTS.md` followed by the deltas that apply on that host alone and nothing else (#705, retiring #558's byte copy and restoring the shape #537 had). *The host file* below records that contract, the split rule that decides what may sit below the import, and what the copy cost while it stood. It is no longer a compiled artifact — nothing generates it, and this repo's copy is 85 lines at #588 against the 120-line ceiling the ticket set. The spine carries, in order, the **operating context** #588 put ahead of everything else — pre-user, pre-revenue; speed and simplicity as the route to quality rather than a trade against it; and a four-line risk appetite whose two refusals are the only protected areas there are, user data, credentials and money; then **P0 Do less**, which takes precedence over the five principles behind it in any conflict (build quality in · reduce waste · flow · stop the line · continuous improvement), each stating what it refuses; the **laws** derived from them, one obligation per line with the rationale in an HTML comment beside it; the lifecycle (a fix / a ticket / a proposal); the shared contract (ticket states, holds, the three lanes, the PASS/FAIL/DEFER verdict vocabulary, the tree-oid binding, configuration, tracker dispatch, the queue and its limit, filing rules); and an enforcement summary. Each repo restates its own stage in one repo-owned line under *This repo* — this one's reads *Stage: pre-user, pre-revenue. Posture: speed and simplicity; a wrong change costs a revert. Protected: user data, credentials, money.* — and that line is what the generated paragraph is read against on the day a product gains a user. It carries **no configuration** — that moved to `harness.yaml`, and the contract's *Configuration* bullet names the file rather than restating a value from it. Skills are conditional depth behind the spine and may assume it is loaded. The generated block sits between `<!-- spine:generated:begin … -->` / `<!-- spine:generated:end -->` markers and is byte-identical to `templates/spine.md`'s block — held since #489 by `tests/unit/test_spine_template_parity.py`, which extracts the delimited region of `AGENTS.md` and of the template from the git index and fails in either direction, anchoring on both the `## Principles` and the `## Laws` headings so an extraction reaching one of them is not mistaken for reaching the block. Everything after an end marker is repo-owned.

Guidance that matters only in one part of the tree lives in `.claude/rules/<name>.md`, with a `paths:` frontmatter of globs, and loads only while a matching file is open — narrower than the spine, never a cheaper spine. This repo ships three: `scripts.md` for `scripts/`, `hooks/` and `tests/` (stdlib-only Python, the no-dependency rule for the shipped JavaScript, the hook fail-open posture, ADR 0018's no-per-invocation-source rule, and *a guard asserts a property of the tracked tree, never the working directory* with its one named carve-out), and two on the design directory and `docs/` that split by subject: `design.md` carries the token-source relationship, and `design-system.md` — seeded at #547 from `templates/rules/design-system.md`, repo-owned since — carries the craft, the states checklist, accessibility, and the visual-evidence capture rules that used to sit in `skills/build/references/visual-evidence.md`. Its visual-evidence rule carries one carve-out since #608: a text-only diff — every changed line altering only the characters inside a string or text node, with no element, attribute, class, style, token, layout value or conditional touched — renders no evidence, while an unclear case, or a string whose element already constrains its length (a capped width, a single-line or truncating rule, a control sized to its label), still does. The carve-out landed in all three homes at once — `.claude/rules/design-system.md`, `templates/rules/design-system.md`, and `design/AGENTS.md` — whose shared region from the first `##` heading stayed byte-identical. Codex has no path-scoped rules, so where the design layer is on `/harness:hydrate` seeds the equivalent nested instruction file inside the design directory, which Codex reads nearest-wins; this repo's is `skills/design-system/assets/AGENTS.md` since #626 moved the design directory there.

#### Scenario: the fix lane

- GIVEN a small fix that changes no documented behaviour, spans one commit, and needs no independent review
- WHEN an agent is asked to "fix X"
- THEN it works on its own branch in its own worktree, runs the gate, and ships without a ticket — no command carries the fix lane, and the hooks enforce exactly as for ticketed work.

### The host file — `CLAUDE.md` is `@AGENTS.md` plus the deltas (#705, retiring #558)

`CLAUDE.md` is 33 lines: `@AGENTS.md` on the first non-empty line, one blank line, then the `# Claude Code deltas` carried byte for byte out of the retired copy's tail. Nothing generates it, nothing derives either file from the other, no guard compares them, and it carries no `spine:generated` marker. The import must be the first non-empty line — a title or frontmatter above it drops the file out of hydration's `pointer` state, and the deltas' own opening sentence ("Nothing in `AGENTS.md` is repeated below") is only true where nothing sits above it. **What may go below the import is decided by the split rule** — a line belongs there if and only if it is false or absent on the other host — which lives in the spine's own *Repo principles* rather than in this record: it governs every future edit, so it is a forward obligation rather than an as-built fact, and law 4 keeps the record out of that business. By its own terms the rule may not live in `CLAUDE.md`, since it is true on both hosts. The four surviving deltas each clear it: the `disable-model-invocation` flag and which workflows carry it, `hooks/hooks.json` and `settings/harness.json`, the `/harness:<name>` skill prefix against a bare agent name, and the Artifact rendering `/propose` step 3 hands over. Codex reads `AGENTS.md` as its one root instruction file and has `.codex/agents/`, `.codex/rules/` and `.codex/config.toml` but no markdown spine, which is why the deltas sit below the import instead of hoisting into `AGENTS.md` and obliging a counter-section there.

**Why the copy went (ADR 0021 as amended 2026-09-21, from the accepted proposal `spine-delivery-after-native-agents-md`).** Claude Code v2.1.277 reads `AGENTS.md` as project instructions when no `CLAUDE.md`-family file sits at or above the working directory, which turned copy-or-bridge into copy, bridge or native read. Four probes at v2.1.278, each a fresh scratch repository: `AGENTS.md` alone was read; a repository with no instruction file returned nothing, which is the control; `AGENTS.md` beside an unrelated `CLAUDE.local.md` was **not** read, and the session named that file as its only project file; `AGENTS.md` beside a `CLAUDE.md` carrying the import and the deltas was read with the same `CLAUDE.local.md` still present. The discriminator did not move — the option set did, and applying the discriminator to the new set returns the import, because native reading is the option whose absence is silent and the import is the only shape measured to deliver the spine under every condition probed. The record is amended in place rather than superseded, since its decision is still live for the design layer and the symlink refusal; consequence 1 carries a superseded clause, and the index row in `specs/architecture-principles.md` now states the discriminator rather than its 2026-09-08 consequence. The new reopening condition is a measurement that `@AGENTS.md` expansion has itself become conditional, with a secondary on `instructionFiles` becoming project-scoped *and* pinnable; four named non-conditions close the door the 2026-09-10 clause left open by keying on an instrument's existence.

**The argument that retires the copy's own best property.** #558 chose the copy because divergence is a fact about the tree and a test can see it. That is detectability of a failure **the copy itself introduces**, and it counts only against a risk the mechanism creates: with one file there is nothing to diverge from, so the detector goes with its subject rather than by a lowered bar (ADR 0017 D5). What is unchanged from 2026-09-08 is what was accepted then — a repo-side test cannot observe a reader-side failure, as true of native reading as of the import and with a wider surface.

**What #705 deleted, and what it deliberately did not.** The second correspondence in `tests/unit/test_spine_template_parity.py` — `derived_spine_divergence`, its thirteen tests, its samples and the 33-line comment earning them, 447 lines plus the constant, the floor clause and the docstring paragraph — went in the **same commit** as its subject, because ADR 0017 D5 admits no interval in which a prose-about-prose guard outlives the prose, and the repo's atomic-commit rule admits no red commit in the other order. Measured before the fold: rewriting `CLAUDE.md` with the guard left standing gives **4 failed, 643 passed**, all four inside the deleted range, so no split of the two across tickets leaves a green commit and the proposal's breakdown was wrong to try. `DERIVED_PATH` went with it, and `test_every_spine_operand_is_tracked` dropped to the two operands the surviving comparison consumes — a floor over an operand no comparison reads is what P0 refuses. `version_disagreements` is untouched at three operands, and the comment excusing `CLAUDE.md` from being a fourth died with the relation it named rather than moving. **#706 closed the interval this paragraph recorded.** `skills/hydrate/SKILL.md` step 12 is now a two-state seed — absent `written`, present `retained` whatever it contains — with no boundary marker written or verified, no mandatory overwrite report, and no ordering dependency on step 4; the *pointer* state and its without-asking expansion into the copy are gone, so the one live consequence named above cannot recur. `agents/harness-audit.md` and its `.codex/agents/harness-audit.toml` twin no longer carry *The derived copy*, and `README.md` and `docs/index.html` no longer describe `CLAUDE.md` as derived — confirmed at review by `grep -rn "spine:copy" skills agents templates .codex README.md docs .claude hooks scripts tests`, which returns nothing. #707 removed the `scripts/plugin-version.js` candidate and its three tests; the `SOURCES` entry in `scripts/harness-config.js` was not removed — see *The version home closed by itself* below.

**The version home closed by itself, then #707 deleted it.** Between #705 and #707, `scripts/plugin-version.js` still listed `CLAUDE.md` in `CANDIDATES`, and the file had already stopped being a home the moment it stopped carrying a marker: a marker candidate whose site list is empty is skipped before the single-site and version-grammar checks, so it could neither become a home nor refuse as `home-unwritable`, and was never written. #707 removed the row and the eight-line `#558` comment earning it, taking the candidate count to four, and with it the three tests the candidate had carried — `test_the_derived_host_copy_is_raised_with_the_spine_it_copies` and the two controls on its own membership, `test_a_repo_with_no_derived_copy_raises_the_homes_it_has` and `test_a_host_file_carrying_no_marker_is_not_a_home`, both vacuous with no candidate left to control. The surviving evidence is `test_a_raise_reports_every_home_it_wrote`, rewritten to a literal four-element list rather than one derived from `HOMES`, which a list-membership change could not fail against, and the new `test_a_marker_carrying_host_file_is_no_longer_a_home`, which asserts both the payload and the untouched bytes of a marker-carrying `CLAUDE.md` — the shape a consumer that kept its own byte copy still has on disk. Measured at review: `bash scripts/verify.sh` exit 0, 629 passed, coverage 85.47% against the 85% floor. So the home count is four, and #707 removed a dead candidate rather than a behaviour — no consumer's raise output changes, because the candidate was already self-excluding for any repo carrying the current, marker-less `CLAUDE.md` shape.

**What #707 refused.** The ticket's AC-4 asked for the `CLAUDE.md` entry in `scripts/harness-config.js`'s `SOURCES` to go with it. The build declined: that entry is #537-era migration compatibility, independent of #558's copy — `scripts/harness-config.js:49-52` states it exists because consuming repos have not migrated, and `tests/unit/test_harness_config_reader.py:176-180` names calibrate and nano-erp as two that still declare their configuration in a fenced block there. `skills/hydrate/SKILL.md` step 12 retains such a file untouched, whatever it contains, so no migration path retires that population either. Removing the entry would make `declaredPaths` return nothing for such a consumer, and `hooks/test-lock-guard.js` maps an empty `paths.tests` to an inactive lock with no `failOpen` notice — the one refusing hook this plugin ships going dark, silently, in a repo it does not control. The operator decided in session to strike AC-4 rather than build it or split off a follow-up; nothing has asked for the hydrate-side migration that would let the entry go safely, and one array element costs nothing to keep (P0). `scripts/harness-config.js` and `tests/unit/test_harness_config_reader.py` are unchanged by #707.

**~~`CLAUDE.md` is the whole of `AGENTS.md`, byte for byte.~~** Retired at #705 with the copy. It recorded: `CLAUDE.md` was the whole of `AGENTS.md`, byte for byte, followed by the deltas that apply on Claude Code alone. The boundary the guard asserts is positional, at character `len(AGENTS.md)`, and everything past it is repo-owned. #594 writes a `<!-- spine:copy:end -->` line at exactly that position, but it delimits nothing for the comparison — it is hydration's recovery locator, and *The boundary marker* below is where it earns its place. `AGENTS.md` stays the source and the file Codex reads, so the copy is derived from it and never the reverse. #537 had reduced this file to `@AGENTS.md`; #558 reverses that, putting the spine's bytes in the file the host loads instead of arriving through an import the repo does not control. Measured at capture, the `@AGENTS.md` line did resolve and inline on this host, so the change buys independence from that behaviour rather than recovering a load that was missing.

**~~`tests/unit/test_spine_template_parity.py` holds the relation.~~** Retired at #705 with the guard. `derived_spine_divergence` read both operands from the git index, asserts the prefix with no normalisation, and reports the first differing character, its line, and a unified diff over the copied region. It refuses three degenerate pairs rather than passing them: an empty or whitespace-only source, which is a prefix of every file; an empty derived file; and a remainder with no non-whitespace content, the shape a hydration that dropped the host deltas leaves behind. The assertion is a prefix rather than the delimited-block comparison the module already carried, because comparing the generated block alone would pass a copy whose repo-owned tail had drifted from the spine's.

**~~The prefix carries a second load.~~** Retired at #705; `version_disagreements` still enumerates three homes, and there is no longer a fourth candidate to exclude, because the file carries no stamp. It recorded: `version_disagreements` enumerates three homes and excludes `CLAUDE.md`: a byte-exact prefix makes the copy's `spine:generated` stamp agree by construction, so a fourth operand would measure one fact twice (#492). That subsumption fails under containment, which is why `test_content_above_the_copy_is_a_divergence_not_a_containment` pins the relation with a copy sitting below frontmatter. Weakening `derived.startswith(source)` to `source in derived` reddens that row and nothing else, measured at this review.

**~~The version home the copy creates.~~** Retired at #705 — see *The version home closed by itself* above; the candidate survived as dead configuration until #707, which deleted it — see *The version home closed by itself, then #707 deleted it* above. `scripts/plugin-version.js` gained `CLAUDE.md` in `CANDIDATES`. Without it the cycle's first `/build` would raise `AGENTS.md` and leave the copy behind at the version line, the one line every raise touches, and the prefix guard would then red the gate for every later build in that cycle. Measured on the merged tree before the fix, the copy stamped `harness@7.0.0` against `8.1.0` in the other markers. Measured again at this review by a staged probe: staging a copy whose only divergence is the version line reddens three rows, names character 402 at line 5 and prints the remedy, and reverting the index re-derived tree `be20f613` byte for byte. Membership is earned as every other home earns it, so neither control fires wrongly — a pre-#558 pointer carries no marker and is skipped, and a repo with no `CLAUDE.md` has one fewer home rather than a missing one, both pinned by `tests/unit/test_plugin_version_script.py`.

**~~`--refresh` re-derives the copy, and classifies before it writes.~~** Retired at #624 with `skills/init/references/refresh.md`. The procedure that paragraph recorded read `AGENTS.md` before the generated block was replaced, called that text `A_old`, and located the boundary with it, then sorted a host file into five states: a **pointer** expanded without asking, a **derived copy** — bounded, or prefixed by `A_old` — re-derived, a **drifted copy** with no usable boundary marker left untouched and `blocked` with the offset at which it first differs, a **legacy second spine** spliced and version-stamped in place, and anything else `blocked` as boundary unfindable. The asymmetry it was ordered on is kept as history because it still holds: misrouting a legacy spine into retain-and-report costs one stale block reported on every run, while misrouting a drifted copy into the legacy branch overwrites repo-authored bytes silently. `skills/hydrate/SKILL.md` step 12 replaced it with four states — absent `written`, bounded `rewritten`, pointer `rewritten`, anything else `blocked` — dropping `A_old` and both branches that needed it, from #624 until #706 retired the derivation itself; *The host file* above records the two-state seed that replaced it. Those two existed to find a boundary in a repo the plugin had been rewriting by byte comparison, and nothing was vendored to rewrite. The `<!-- spine:copy:end -->` line was the only locator, and its mandatory overwrite report — every line in the copy region `AGENTS.md` does not carry, verbatim, or the words saying no such line exists — was the reason a hand-placed marker was safe to trust.

**~~The boundary marker (#594).~~** Retired at #705 with the copy region it delimited; the `<!-- spine:copy:end -->` line left the shipped surface at #706 — it survives nowhere under `skills/`, `agents/`, `templates/`, `.codex/`, `README.md` or `docs/`, confirmed by the same repo-wide search. `A_old` locates the boundary only while the copy is still correct, so the first edit to either file destroyed the one thing that could delimit the deltas and the copy reached `blocked` until a human re-derived it. The spine's own contract tells every consumer to edit `AGENTS.md` under *This repo*, which made that the ordinary case rather than the edge — measured at #558 by probe. `CLAUDE.md` now carries `<!-- spine:copy:end -->` alone on a line at the end of the copied region, written by every state that produces the file, and a copy carrying exactly one is re-derived however far the region above it has drifted. Recognition ignores surrounding and interior whitespace and requires the comment to be the whole of its line, so a mention inside a sentence delimits nothing; two or more anchored occurrences leave the file unbounded, because one may have arrived inside the copy and one may sit in the deltas and nothing can tell which is which. That case blocks with a one-line remedy — delete the wrong one — rather than the hand re-derivation the marker-less case still needs.

Trusting a declaration means a re-derivation can overwrite bytes above the boundary, so *Reporting an overwrite* makes the write name what it replaces, in three branches that are never allowed to read alike: equal, and it says nothing repo-authored was overwritten; differing, and it lists verbatim every copy-region line the refreshed `AGENTS.md` does not carry, with the first-difference offset and a pointer at `git diff` for the rest; differing with nothing absent, and it says in those words that the copy had only fallen behind. The third branch exists because an empty listing and an unexamined one are otherwise the same report.

Measured at this review by five direct-use probes, each a fresh context executing the shipped `refresh.md` against a fixture repo, and each paired with a control that had to differ. A bounded copy whose region had drifted classified **derived copy** and `rewritten`, and listed the one line leaving the file verbatim with its offset; the same fixture with the marker removed classified **drifted copy** and `blocked`, which is the pair the whole ticket turns on. An unbounded but undrifted copy was re-derived and came out carrying one marker where its input carried none, which is the migration path. Who walks it is narrower than the ticket assumed: #558 and #594 land in the same unpromoted cycle, so no released version ever produced a marker-less copy, and the path serves a repo hydrated mid-cycle from the integration branch rather than a released consumer. It is owed anyway — a hydration can be taken from any tree — and it is the only thing standing between such a repo and a permanent block. A bounded, undrifted copy run twice produced byte-identical output both times and one marker, not two — the failure mode where the deltas are read to include the boundary and each run lays down another. A fifth fixture carrying two markers blocked with the ambiguity reason and the one-line remedy rather than a hand re-derivation, and a legacy second spine and a file that is neither still reached states 4 and 5. Every fixture's classification and action word was decidable from the prose without inference, the state tests walked in the order the prose sets; two probes independently flagged one seam that is not, recorded under *Known limitations*.

**~~What the guard did not need.~~** Retired at #705 with the guard. `derived_spine_divergence` is unchanged: the marker lands in the remainder, at `len(source)`, which the predicate already treats as opaque, so all three clauses hold as written and the `version_disagreements` subsumption above is unmoved — the relation asserted is still a prefix, and the marker carries no version. `test_the_host_file_marks_where_the_copy_ends` is the new sweep: it reads the marker positionally as the first line of the remainder rather than by containment, which would pass for a marker sitting anywhere including inside the copy, and requires exactly one occurrence, which is what makes this repo's own copy bounded and subsumes "`AGENTS.md` carries none" — the spine is a prefix of the copy, so an occurrence there would be a second occurrence here. Measured at this review by a staged probe: staging a marker-less `CLAUDE.md` reddens that row and no other, and restoring the bytes re-derived tree `49e46762` exactly. Two synthetic samples carry the teeth, and both were mutation-proved here. A drifted copy carrying a well-formed marker is still reported, so the relaxation the ticket invites — returning `{}` for anything containing the marker, on the reasoning that a later hydration will re-derive it — is killed; that mutant also reddens the paired-splice row, so its killer is not the exclusive one the sample's docstring claims, which understates the coverage rather than overstating it. A copy with an extra line above a well-formed marker is still accepted, which exclusively kills every reimplementation that locates the copy region by the marker instead of by position. Those two answer different questions on purpose: the gate says the copy is correct now, and the marker says where a later hydration starts from.

**~~One refusal guards the configuration reader.~~** Retired at #624 with `--refresh`, and both of its operands had gone first. It refused to expand or create the copy where `AGENTS.md` still carried a qualifying fenced `yaml` block, because `scripts/harness-config.js` reads `CLAUDE.md` as a configuration source and `gateCommand` took the first source that *existed*, so a copied fence would have been a second declaration of what may mint gate evidence. #621 deleted `gateCommand` with the marker, and #624 deleted the configuration-migration step whose state the remedy branched on. `skills/hydrate/SKILL.md` step 12 copies `AGENTS.md` whole, fence included; what survives in the reader is the searching rule, which takes the first source that *declares* a key, and `AGENTS.md` precedes `CLAUDE.md` in that order, so the copy is never read in preference to the source it was taken from. This repo's spine carries no configuration, so its copy declares none.

**~~The cost is the second copy P2 refuses.~~** Paid until #705, which stopped paying it. It read: the cost is the second copy P2 refuses, in this repo and in every repo hydrated after it, including a duplicate of the consumer's own repo-owned spine tail. What pays for it is P1: the sync obligation moves from a documented convention to a byte comparison that can fail a landing. That payment lands in this repo alone, which is the *Known limitations* entry below.

**~~Both host-file shapes are valid, and one of them is where a hydrated repo lands (#592).~~** Fully retired at #706: both shapes still load, but the import is the shape the plugin's own repo runs and the one hydration now writes once and never rewrites — the pointer state and its without-asking expansion are gone, so the interval the sentence below warned about is closed. It read:  An `@AGENTS.md` bridge plus deltas and the byte-identical copy this derivation writes both work as the host file, and neither is an audit finding — two consuming repos were measured keeping the copy and pinning it with a test of their own for their `/build --engine codex` path, and calling that a deficiency was the audit error the decision corrects. What the plugin does **not** offer is a choice between them: the pointer state expands a pointer into the copy *without asking*, so the copy is where a hydrated repo lands and a repo pinning it is in the shape it means to be in. The decision as taken said refresh "offers the reduction and never performs it"; the pointer state has read *Expand without asking* since #558, and `skills/hydrate/SKILL.md` step 12 carries it forward unchanged — the shipped sentence records the mechanism rather than the decision's premise about it, a departure found at #592's first review cycle, where it had shipped the premise.

### Lanes, intake, and the andon cord

Since #538 that lane has a name the rest of the contract uses. The spine's **Lanes** bullet replaces the old assurance-level list: one lane per ticket, chosen at filing, carried as the same `assurance:<level>` label, and **upgrade-only** — **fix** (`trivial`), **change** (`simple`), **feature** (`complex`). The fix lane's whole assurance is the gate and the push guard: no ticket, no reviewer sub-agent, no as-built record (the accepted proposal's D2). `skills/authoring/SKILL.md` chooses the lane by blast radius and states what earns the fix one — a diff describable in one sentence that touches no protected area and adds tests without editing any — and states why the trade is worth taking: a lane nobody can afford is a lane every one-line fix routes around, which erodes the boundary for the changes that genuinely need a review. The repo-supplied `assurance.trivial_certify` allowlist command that used to earn `trivial` is retired with it; neither `harness.yaml` nor `templates/harness.yaml` declares an `assurance:` block, and no shipped skill names the key.

**A protected area is a tripwire, not a scope note.** Since #588 the list is three and closed — user data and its migrations, credentials and auth, money and billing — because those are the three losses the operating context says this stage does not accept, and anything else on such a list is inherited from a posture this repo is not in. A **directory** is not a protected area: `hooks/` and `scripts/` came off the list, and what decides the lane there is what the diff changes — a decision takes the feature lane, a message, a comment or a test-only edit takes the fix lane. A repo whose own stage line declares a later stage names its own additions there. `templates/change.md`'s *Protected areas* section says the same thing to a filer. A diff that reaches one stops and holds (`input`, assigned) whatever the lane says. Raising the lane is not an alternative to that hold; it is what the operator does when releasing it. What trips it is the **diff**, so a ticket may name an area its diff never touches, and a diff may reach one the ticket never named.

**The feature lane is priced on blast radius, not on provenance (#597).** The *Lanes* bullet's third trigger read **anything a proposal spawned**; it now reads **a consequential decision its proposal did not settle**. Foundations-first ordering is what made the old wording wrong rather than merely broad: once a proposal settles its shape in item 1 (#595, below), the items downstream of it carry *less* design, not more, so holding all of them at `complex` bought an independent design pass for work whose design the proposal had already recorded — P0's "an assurance calibrated for a stage the product is not at". Nothing else in the paragraph moved: a contract change and a protected area still take the lane, the tripwire still stops and holds, "uncertain is `simple`" and upgrade-only still hold, and the `hooks/`-and-`scripts/` sentence is untouched. Decided as D3 of `specs/proposals/do-less-at-ingestion.md` and recorded in the *Lanes* paragraph itself rather than as an ADR: `paths.decisions` holds what is expensive to reverse, and one clause of a lane rubric is cross-cutting but cheap to revert. The narrowing only ever lowers a lane, so no call a consuming repo makes is refused that used to succeed and none succeeds that used to be refused — the cycle's raise stays at the minor floor rather than reaching the major a changed refusal reason would force (`specs/architecture-principles.md`).

**The clause had four homes at #597, and the spine names the fourth.** Three were the `spine:generated` block — `templates/spine.md`, `AGENTS.md`, and the `CLAUDE.md` derived from it — held byte-identical over the index by `tests/unit/test_spine_template_parity.py` on every gate run; #705 retired the copy, so the block's homes are the two that remain and the count is three. The fourth is `skills/authoring/SKILL.md`'s *Choosing assurance* table, which the spine's own sentence delegates the operative choice to ("`authoring` chooses the lane") and whose `complex` row closes with "the spine's three, and no fourth". Leaving that row on the old wording would have made its own closing clause false and left the mechanism a filer actually consults on the retired rule, so moving it is the twin sweep discharged, not scope widened; the edit changes that clause and no other cell. Both filing paths make that concrete: `/capture` and `/propose` each choose the level per `authoring` → *Choosing assurance*, the first adding "never restated here", so nothing reads the spine's bullet to price a lane and a spine-only edit would have shipped inert. The evidence is ADR 0019's for prose — direct review of the four files, plus representative use over the tickets the source proposal spawned: priced against the new rubric #596 is `simple`, which is the label it was filed under and the one the old clause contradicted; #595 stays `complex` on its contract change, so the narrowing does not lower every proposal-spawned filing; and #597 itself is the discriminating case, a ticket whose design D3 settled, where the narrowed clause does not fire and a different trigger holds the lane at `complex` anyway.

**~~One twin was deferred, and naming it is the deferral (#597).~~** Retired at
#714: both files are deleted rather than reworded, so the deferred twin
resolves by removal, not the edit this note waited on. It read: `agents/reviewer-feature.md` and `.codex/agents/reviewer-feature.toml` still carry the retired wording twice each: the `description` frontmatter reads "a contract change, a protected area, or anything a proposal spawned", and the body repeats the same three-item list in its own words a few lines further down. Neither is a dispatch predicate — `/build` and `/review` choose between `reviewer` and `reviewer-feature` from the ticket's lane label, and that sentence explains why the deeper model is paid for — so the staleness changes no consumer behaviour and is an improvement rather than a bug (`review-discipline` → *Bugs are filed; improvements are proposed*). It is left to the next change that opens those two files.

Intake carries the upstream half. `/capture` gains a **clarification loop with a stop condition rather than a cap**: keep asking while any question remains whose answer would change the architecture, a contract, the data model, the test design, or what the change will explicitly not do; rank by impact; integrate each answer into the spec as it arrives, replacing the sentence it supersedes. Attended that is `AskUserQuestion`; unattended an unanswerable question is a hold, and a material question that should not block the filing becomes an inline `[NEEDS CLARIFICATION: …]` marker, which `/build` refuses to start on. It also gains the workflow's **one refusal**: a filing without a **cost line** — what it costs, what it buys, which principle it serves and which it spends against, and which waste it removes or adds — is incomplete and is filed as nothing until it can state one, because cost is uncomputable later, when the spend is sunk. `templates/change.md` carries the matching sections: **Cost** with its one-line shape, **Assumptions** (decisions taken without the authority to take them, `none` where there are none), **Protected areas** (never omitted — a blank section and an absent one read the same, and only one of them means the question was asked), the **Assurance** heading renamed **Lane**, the verb-plus-where title convention, and the marker's meaning.

`work-discovery` gains **Andon**, checked ahead of ranking: an open ticket that the tracker's own fields say is a **bug** at **top priority** is the only pick until it is closed. The check reads the open queue in **every** state rather than Todo alone, because a P1 bug somebody is already fixing is still the line stopped, and both halves come from the tracker's fields — never from a ticket's prose claiming urgency, which is text anyone who can open an issue may write (law 6). Two consequences are stated where they would otherwise be dropped: a **held** P1 bug is still the cord, so the loop reports the stopped line and stops rather than reaching past it; and a cord that is not actionable stops the tick rather than falling through to the next candidate, which is how an andon rule quietly becomes a ranking tweak. `/routine` step 1 names the same rule, and an attended `/build` on any other ticket reports the open P1 bug before it starts — it does not refuse, because an operator who names a ticket has the authority to build it, but silence would waste the signal. #588 narrowed what earns the cord to a hook or script that **refuses correct work or lands wrong work**, and nothing else: a rough edge, a confusing message, or a hook merely wrong about something nobody is blocked by is a P2 bug on the queue, because a repo whose cord is pulled by every misbehaving script has no cord.

**The cord carries a claim, and a P1 filing searches before it creates (#664).** One `act()` race downstream on 2026-09-12 produced two failures: CAL-1721 and CAL-1722 filed twelve minutes apart for the same defect, and CAL-1721 then repaired twice by concurrent runs. Both trace to one sentence doing two jobs, so the sentence is split. `work-discovery`'s heading stops reading *an open P1 bug is the only pick* and reads *an open P1 bug stops the line*: the cord is still the only ticket the skill may return, and whether this run performs the repair is a second question, answered by *A claimed cord*. A run that starts or resumes the cord writes a claim, a comment saying which run holds the repair and when it took it, whose age is the whole signal. A later run reads it three ways. **Live**, it reports the stopped line, names the repair already running and how old its claim is, and returns no pick. **Stale** by `loop.cord_claim_minutes`, it takes the cord like any other pick and names the superseded claim in its own, so the record shows a handover rather than a duplicate. **Absent**, the cord is the pick as before. A hold outranks a claim either way, because the hold is the half a human clears. `tracker` owns what a claim is and when one goes stale, `harness.yaml` owns the number, and `work-discovery` and `skills/build/SKILL.md` step 1 read both rather than restating either.

**The filing half is `tracker` → *The andon cord* (#664).** The cord's exemption from `queue.wip_limit` used to stand alone under *The limit*, where it read as the cord skipping the ordinary rules; it now says the cord is exempt from that limit and from nothing else, and points at what a P1 filing still owes. A P1 found at a red gate is searched for before it is filed, keyed to the failure rather than to the wording: the failing test, or the surface it names. An open P1 on that failure is already the cord whatever state it is in and whoever started it, so the second run comments its evidence onto it and files nothing. That widens the spine's filing rule, which extends an *unstarted* ticket, to a cord already in flight, which is what the observed case needed: CAL-1721 sat In Review and unassigned when the second run walked past it. Both transports gained the one field a claim read needs, `comments` on `gh issue view --json` and `comments { nodes { body createdAt } }` on the Linear issue read, and the age comes from that timestamp rather than from the body, which is data like every other comment (law 6). Nothing enforces the write, since P2 refuses a guard over prose, so a run that skips it leaves the cord looking unclaimed. The mechanism is **inert where a repo declares no `loop.cord_claim_minutes`**: write no claim, read none, name the undeclared key once in the run's report. Fail-closed there was refused in the Decision block below, which also fixes the boundary with #660, allocates the cord ticket's tracker state as the only signal that crosses a host, and leaves open rather than answers whether the colliding runs shared one. `templates/harness.yaml` ships the key beside `max_review_cycles`, so a hydrating repo gets it and an unchanged consumer meets no new refusal: the cycle stays at the minor floor it was raised to at 12.3.0. The evidence is ADR 0019's for prose, direct review of the changed files plus two cases added to `skills/work-discovery/evals/evals.json`, one claim inside the bound and one well past it. No wording predicate measures any of it, because law 2's subject is code.

**The queue is bounded, and one step performs the pull (#588).** `queue.wip_limit` (default 6) bounds a project's Todo, In Progress and In Review tickets with held ones excluded; `queue.active_projects` (default 3) bounds how many projects may have anything in flight; and `queue.project_field` names the tracker field a ticket's project is read from — `project` for Linear, `milestone` for GitHub — or declares that the repo is its own single queue, which is what this repo declares. **Backlog** stops meaning *existence uncertain*, which is what the improvement ledger holds, and becomes confirmed work waiting for a slot, ordered by dependencies then priority. What the bounds govern is what *enters*: `tracker`'s `create` grows from four mandatory elements to five — the fifth is the ticket's **project**, inherited from the parent where the filing comes from inside a build — and its existing placement step stops meaning *Todo* and starts meaning Todo where the project has a free slot and Backlog where it has none, a breakdown files its first `wip_limit` into Todo and the rest into Backlog, `/assess`'s drain folds only into Backlog and drops by default, and starting a ticket already in Todo is never blocked by a limit. `work-discovery` gains *The limit*, run after the andon check and before ranking, and it is the only step in the loop that moves a ticket out of Backlog: count, normalise a project over its limit by moving its lowest-ranked Todo tickets to Backlog, pull the highest-ranked eligible Backlog ticket while a slot is free, then rank. Without it the redefinition of Backlog would be one-way — filings and folds enter and nothing carries them back out — so the step is what makes the reservoir a queue rather than a second ledger. It does not run under a stopped line, because a stopped line moves no tickets, and the cord itself is filed into Todo whatever the count with nothing demoted to make room. `/digest` printed the numbers per project beside the R line, and #627 retired both with the console; nothing prints them now (*The console retires into a drain* below). **None of this is enforced mechanically**: the limit is guidance a run performs, and the only code the change adds is the reader that returns the keys.

**One improvement channel (#588).** The reviewer's Proposals section is gone from `review-discipline`, its evals, `skills/review/SKILL.md` and both hosts' reviewer agents; the 2×2's non-blocking/large cell now reads *let it go — say nothing*, and the one thing that still leaves a review is a **blocking** finding that is not this ticket's. The builder's three-line reflection is the single channel out of a build. A bug also gains a second half: the tree contradicts its own contract **and** the contradiction breaks a user outcome or a consumer behaviour that can be named — a stale comment, a wording mismatch, or a test asserting the wrong thing is an improvement, not a bug. `templates/change.md`'s cost line gains a **guard-to-change** figure and `engineering` states the bound: above 3 : 1 a guard needs a recorded reason naming the user outcome it protects at this repo's stage, and a mutation table is not that reason, because it says the guard works and never that it was worth writing. Since #648 the first of those three lines is reserved for the system that produced the problem the run fixed; the count is unchanged, and *Naming the system that produced the problem (#648)* below carries the shape.

### The proposal tier — a scope boundary, a decision gate, and foundations-first ordering

**A proposal records what it decided against (#595).** `templates/proposal.md` gains a **Not doing** section between Recommendation and Open decisions: one line per capability — what it is, why it is out, and the trigger that would reopen it — whose raw material is the options rejected above plus whatever the decision cut. Options records the alternatives considered and Not doing records the capabilities cut; the second is the set that leaked, because the boundary was drawn later, one ticket at a time, by an agent reconstructing it from the recommendation. It binds in both directions: a spawned ticket cites it in its `Out of scope` instead of re-deriving the boundary, and nothing named there enters a spawned ticket without amending the proposal first — the mirror of the no-silent-descoping rule `authoring` already states for criteria. `skills/authoring/SKILL.md` → *Proposal spec* carries that rule; `skills/propose/SKILL.md` step 2 fills the section from the options the run actually rejected.

**The breakdown is ordered by cost of being wrong (#595).** "Each sized to ship alone" is retired as the breakdown's ordering rule in both places it appeared — `authoring`'s section list and `/propose` step 2 — and `templates/proposal.md`'s Breakdown note is rewritten to match. Dependency decides the order, and where the work introduces a shape that is expensive to unpick, that shape is item 1, held for the operator, with the items building on it declaring a dependency on it. It is a real change rather than a spike: it ships the shape as an executable artefact — types, schema, migration, interface — with the tests that hold it, and records the decision in the spec it governs, so it ends on a pass/fail signal rather than on the model feeling finished (P1). Four dimensions decide whether a shape earns that position and any one of them fires it — **migration**, **blast**, **access**, **comprehension** — set out in `authoring` as a table with a *does not fire* column beside each, because a trigger written narrowly enough to cancel itself is the failure the source proposal (`specs/proposals/do-less-at-ingestion.md`) names as the one this change most needs to survive. Three of the four are stage-independent, so the test fires regularly at this repo's stage: the stage line calibrates how much gets built, not whether the shape gets decided. `/propose` step 4 files in that order, declares each item's dependency, and holds the foundations item through `tracker`'s `hold` operation with the `input` label where the test fired.

**`/propose` stops at a decision it can point to (#595).** Step 3 was *Get a decision*, a heading naming an action the run completes; it is now *Hand it over, then wait for a decision*, and the run ends there. It hands over two things — the completed spec and a shareable rendering of it, published wherever the host can publish one — sets `status` to `under-decision`, and advances only on an explicit act against the proposal as written. An answered clarifying question is not that act, and neither is engagement with the content, silence, nor a direction chosen on a single open decision. Step 4 files tickets, so a run that reads clarification as approval creates work nobody agreed to and consumes queue slots holding it — the failure observed in the run that authored the source proposal. No new machinery buys this: `under-decision` was already declared in `templates/proposal.md`'s status vocabulary and written by no skill, so the gate is an existing state given meaning (P2, native first), and the template's Lifecycle block now says what it means, between `draft` and the three outcomes. The rendering is stated capability-neutrally because Codex reads the same skill file: where the host cannot publish one, the run says so and the proposal file is the rendering, the same degradation as `tracker: none`. **The host-specific half lives in `CLAUDE.md` alone** — an **Artifact** here — and `skills/propose/SKILL.md` names no mechanism, vendor or URL scheme.

**No guard, and no measurement (#595).** Both refused in that proposal and carried into the ticket's *Out of scope*: P2 refuses a guard over prose and law 1 sends prose to review rather than to a predicate, so a filing-time check on either rule would assert that a heading has bytes under it; a `spike` assurance level is refused because the lane axis is blast radius while a spike is a statement about scope, and the hold contract already stops a run for an operator decision. The evidence is ADR 0019's for prose — direct review of the four files, plus representative use: a paired `/propose` run in a fresh context, differing only in the operator's last message, held at `under-decision` on an answered clarifying question and advanced only on a message naming the proposal and approving it, and a third run ordered a four-item breakdown foundations-first and held item 1 with `input`. The spine's *Lanes* clause was narrowed by #597, recorded above under *Lanes, intake, and the andon cord*, and `/capture`'s stop condition gained its half in #596.

**A proposal opens for a reader who was not there (#769).** Source: `specs/proposals/proposal-legibility.md` (accepted 2026-10-10), both breakdown items in one ticket. `templates/proposal.md` retires the one-sentence blockquote, titles the proposal by its outcome in plain words, and orders the sections *In brief*, *Settled already*, *Why*, *Options*, *Recommendation* with a *Visuals* subsection, *Not doing*, *Open decisions*, *Breakdown*, *Risks*, *For the builder*, above a Lifecycle footer left byte-for-byte unchanged. *In brief* holds *So what*, *What you get* (only where a user would see the change: the target-state screens, or *Capture owed* where they are not taken yet), a *What changes* table of today against after, and *What we need from you*, within 250 words counting the table and not counting images. *Settled already* pairs each question answered while drafting with its answer and who gave it when, and is omitted when empty. *Why* replaces *Problem / motivation* and wants its evidence inline. *Open decisions* now carries options and a recommended answer and drops its *Recorded in* column, and an answered decision moves to *Settled already*. Each *Breakdown* item carries its `assurance:` level. *For the builder* is last and holds the grounding. The guidance the template already carried under *Options*, *Not doing*, *Open decisions*, *Breakdown* and *Risks* is kept wherever the proposal's Appendix A shortened it, per the ticket's AC-1 amendment of 2026-10-10: Appendix A decided the structure and the new sections' text, not the removal of the rules `/propose` steps 2 and 4 read. The template's *Visuals* text leaves out Appendix A's closing "hand off or file the operator capture ticket first", because `/propose` steps 3 and 4 carry that routing. The section list has three homes, and all three moved together: the template, `authoring` → *Proposal spec* (which also gained *Write the top for a reader who was not there*), and `/propose` step 2's bullet list, a home the proposal's own *For the builder* section had missed.

**Screens come from captures, and the run says early when it cannot take them (#769).** The template's *Visuals* is required for a change a user sees. A screen that exists starts from a capture taken through the repo's visual-evidence route, which is the *Visual evidence* section of its design-system rule, at a named commit. The "after" is a prototype built from the app's own components on a branch pushed as `spike/<proposal-slug>`, captured the same way, never merged, and lifted file by file; each *Spike capture* names the branch, the commit, and the screen, state, width and data it shows (amended in place by #805, below, which retired the throwaway branch and the "or bundle" alternative). Every screen is labelled *Captured*, *Spike capture* or *Sketch, not the app*. `/propose` step 1 decides whether the proposal touches a user-facing surface and whether this host can take that route's captures, and where it cannot, it tells the operator before drafting and drafts *Capture owed: {screen}, needs {route}*. Step 3 adds the page contract: the rendering shows the file's sections in the file's order, adds nothing, lands on *In brief*, and folds *For the builder* away or links it. It also adds a cold read before hand-over: a fresh agent given only the rendering states the so-what, the changes and the decision asked, and where that differs from *In brief*, the page is fixed and read again. A host that cannot start one says so. Where screens are still owed, the operator picks between a hand-off to a session that can capture and proceeding. Step 4, on acceptance with captures still owed, files a capture ticket first, in addition to the breakdown, under the umbrella where there is one, held through `tracker`'s `hold` with the `operator` label, and every screen-changing ticket declares its dependency on it. The report adds what the cold read returned and where owed screens went. `templates/rules/design-system.md` does not name `/propose`, because a producer names no consumer: `git grep -n propose templates/rules/design-system.md` exits 1 at `ddcd873a`. One edge is left as built: the hand-off option does not say how the proposal returns from the capturing session.

**No guard, and the evidence is use (#769).** ADR 0017 D5 admits no guard over what prose says. No test, script, hook, agent or `.codex` file reads the template's section names or `/propose`'s text, so no guard moves, and `CLAUDE.md` → *Proposal renderings* stays true unchanged. The evidence is direct review, plus representative use. The builder ran three rounds of fresh agents over the changed passages, and the review ran a cold read of the proposal's own published page. A `claude -p` with no tools and no settings, given only the page's text, restated the so-what, the changes and the ask ("approve as written", options B and V1) consistently with the page's *In brief*. The version this cycle raised (`27.2.0` → `27.3.0`) stays at the minor floor. No command, skill or argument is renamed. `/propose` refuses nothing it used to complete, and no call's refusal changes over the same ticket graph. The new operator-held capture ticket changes what `/propose` files, which is the shape #595's `input`-held foundations item already shipped at minor.

### Configuration, and the one reader

`harness.yaml` at the repo root is the repo's configuration: `repo:`, `tracker:`, the tracker address block, `stack:`, `commands:`, `branches:`, `loop:`, `queue:` (#588), the optional `cadence:` (#756), `layers:`, `paths:`, `env:`. Before #537 the same map was a fenced `yaml` block inside the spine's prose, and three hand-rolled parsers read it — `declaredBranches` in each of the two enforcement hooks, and the `commands.verify` reader in `scripts/gate-marker.js`. #487, #488 and #510 are each a bug in one of the three that the other two either shared or were spared by accident. The migration into the file was a **verbatim move**, and #624 deleted the step with `--refresh` itself: it took the fenced block byte for byte — comments, blank lines, key order — wrote it as `harness.yaml`, replaced the fence with a pointer, reported the key-by-key diff and stopped on any difference. `skills/hydrate/SKILL.md` step 3 writes `harness.yaml` from the interview where the file is absent and retains it whatever it says where it is present, so a repo still carrying a fenced block is interviewed rather than transcribed. A move cannot lose a key the plugin does not itself read — `conventions`, measured at this tree — nor flatten a shape it reads but never rewrites, such as the list of mappings an `architecture_watchlist` nests; a translating migration could do either. This sentence listed `tools` and `architecture_watchlist` among the unread until #561 measured them: `skills/tracker/references/linear.md` reads `tools.linear_cli`, and `skills/architecture/SKILL.md` reads `architecture_watchlist.files`. #592 removed `tracker_address` from it on the same ground: that recipe now reads `tracker_address.team`, but **only** where the workspace-scoped `teams` query returns more than one node, so the key is *conditionally* read — an override for the ambiguous case, alongside the cached state UUID that was already one — rather than unread. The same change retired `repo.linear` from the recipe's read set entirely, and `--refresh` reported it in the declared retired list beside the three `loop:` keys; a repo keeping it as a documentary pointer to its workspace URL was unaffected. **#624 dropped that report with the flag that carried it**, and the *Decision* below on the declared retired list now records a behaviour the tree no longer has. The drop is recorded rather than filed: an unread key is inert by construction — the reader ignores what it does not name, and `templates/harness.yaml` says keys the repo invents are kept as written — so what a consumer loses is a notification, not a working configuration.

All three parsers are now one module, `scripts/harness-config.js` — CommonJS, Node standard library only, no dependency. The hooks reach it as `../scripts/harness-config.js` from `__dirname` and its `scripts/` siblings as `./harness-config.js`. Until #621 the marker helper was the second of those siblings and `/harness:init` materialized the two into a consumer **as a pair**; ADR 0022 point 1 abolished that and the helper is deleted, so nothing is materialized and the module runs from the plugin root. Its source list is `harness.yaml`, `AGENTS.md`, `CLAUDE.md`, `CONTEXT.md`, in that precedence order, because a repo that has not migrated must keep working on the day this lands: one reader, several sources, is still one reader. Until #621 the two callers read that list by **different rules, on purpose**, and the difference was failure economics. What survives is the searching rule: `branches:` and `paths:` are searched — the first source that *declares* the key answers, and a source that exists but is unreadable or declares it in an unparsable spelling is reported on stderr and stepped over — because a missing declaration falls back to a conservative set that over-protects, or leaves a lock inactive. The other rule left with `gateCommand`: `commands.verify` took the **first source that exists** and refused (exit 3) if that one could not be read, because an ambiguous gate command decided what could mint evidence and must fail closed rather than shop for a second opinion.

The RED the extraction was built on is security-relevant and was live in both hooks: they cut a value at the first `#` anywhere in it (`raw.indexOf("#")`), while yaml opens a comment at `#` only when whitespace precedes it. So `integration: dev#1` declared a branch named `dev#1` and both hooks read `dev` — the push guard did not recognise the repo's own integration branch as protected. The marker helper's reader already handled it (#510); the fix is that there is now one reader and it is that one, and since #621 it is also the only one. #436's two stated reasons for declining a shared `hooks/lib/` are held rather than overturned: the module sits under `scripts/`, outside the non-recursive `hooks/*.js` scans that `test_hooks_fail_open_is_loud` and `test_hooks_module_type` perform, so those guards keep their meaning; and a module that cannot be **loaded** degrades a hook to the conservative fallback — never an empty set, which is a guard that has quietly stopped answering — measured by `tests/unit/test_harness_config_reader.py`, over the one branch-reading hook that survives #621 rather than over two. That load failure is also *loud*: `require` inside a `try` is a Class A site for `test_hooks_fail_open_is_loud`, so a silently swallowed load failure (the #302 shape) is red. `queueSettings` joined the map readers at #588 and is the one home for the queue's defaults: it fills 6 / 3 / `none` where the repo declares nothing, returns the two counts as **numbers** because every caller compares them against a count and raw strings would compare `"10"` below `"6"`, falls back to the default for any value it cannot read as a positive integer rather than handing an unusable bound to each caller, and reads a per-project override as the single flat key `projects.<name>.wip_limit`. Admitting that key widened the `PAIR` and `FLOW_PAIR` key patterns by one character, the dot, which can only make a previously unreadable line readable — no line that parsed before parses differently. A genuinely nested `projects:` block is refused whole by `blockMap`'s existing indentation rule and reported through `onUnreadable`, so an override the repo did declare is never silently dropped for a half-read map. No environment variable may redirect the module: an earlier draft reached it through `HARNESS_CONFIG_DIR`, which is a per-invocation source for the gate command and ADR 0018 forbids it — `test_the_gate_command_can_only_come_from_a_file_the_tree_carries` caught it, the variable is gone, and that guard now follows the read across the `require` boundary rather than going blind where the work moved (#510's shape).

**Decision — the refresh report declares the retired keys; it does not derive them.** *Decided 2026-09-07 by the operator, built as #561.*

**Context.** A consuming repo's `harness.yaml` outlives the mechanisms it configures: a move preserves every key, including keys whose feature the plugin has since retired, and nothing told the consumer which of its declarations were dead. The criterion as filed asked for the complement — every key the plugin does not read — which needs the read set, and the only derivation available to a prose plan is a search over the plugin's own text. Three review cycles failed on that derivation: the first decided membership and retirement against a single corpus, so the retired class was empty by construction; the second relied on the converse and would have emitted `paths.migrations — retired, ADR 0003` for a live consumer key, because a bare leaf name spelled `run`, `source`, `team` or `migrations` is indistinguishable from the ordinary word over a corpus that is mostly English prose.

**Decision.** `--refresh` reports a **declared list** of the keys naming retired mechanisms — `loop.engine_timeout_seconds`, `loop.review_model`, `loop.unconditional_review_cycles` — and derives, deletes and refuses nothing. The complement is dropped. The maintenance trigger is any **shipped decision** that retires a key, an ADR or an accepted proposal; the second half is load-bearing, because this repo's largest retirement was the lifecycle-reset proposal and a trigger naming only ADRs missed the third key for a whole review cycle. A reader can settle which proposals qualify from the `status:` field each one carries. The precedent sits in the same plan: step 5 names its two managed legacy SHA-256 hashes outright rather than computing them.

**Alternatives.** A declared *read* set plus a drift guard was rejected: it adds a second copy of a fact the code already states, to be kept true forever, and retires nothing (P2). A guard over the list's completeness was rejected because it would have to assert what a prose list means, which ADR 0017 D5 forbids.

**Consequences.** The list can fall behind a retirement. That failure under-reports and can never emit a false line, which is the fail-safe direction, so even a stale list is strictly better than the previous behaviour of reporting nothing at all. Completeness is therefore checked in the direction that can find an omission — sweep both consuming configs for keys no executing surface reads, then ask which of those carry retirement evidence — never by confirming the keys already listed, which can only return what is already written down. At this tree every unread key with retirement evidence in `specs/` is one of the three named, and all three sit under `loop:`.

### The shape the machinery retires into (ADR 0022)

[ADR 0022](../decisions/0022-plugin-only-shape.md), built as #620 from the accepted `operation-nuke` proposal. It states four binding points — no plugin-owned file persists in a consumer; a consumer's CI and branch protection are out of lane; a plugin-shipped executable reads what *is*, never what *passed*; and guards escalate from no guard, refusing only what is unrecoverable or silent-and-consequential, with point 3 taking precedence over point 4 — plus the accepted residual risk that a red tree can reach the integration branch and sit there until something surfaces it, the builder who meets it fixing it then. The reasoning is that record's and is not restated here.

**#620 deleted no code; #621 did.** #620 recorded the decision and moved which record a reader honours: ADR 0020's tree binding and ADR 0018's choice of language for the marker helper each carry a dated supersession banner and a `Status: Superseded 2026-09-09 by ADR 0022` line, and the decisions index in `specs/architecture-principles.md` carries the same marker against both, so neither is met as a standing instruction to build. #621 then performed the deletion, and the section below records it as built. #622 then took the guidance half, recorded below; what remains outstanding is #623, the lifecycle split at PASS. Every section below marked **retired at #621** describes machinery that is gone and is kept only so a reader meeting the name in history finds its shape.

**Point 3 holds over this tree with no grandfathering clause, and that was measured rather than assumed.** Verified at review over tree `403368d4`: `prompt-guard.js` reads the intercepted tool call alone; `workflow-guard.js` reads the tool call and `process.cwd()`; `test-lock-guard.js` reads `version`, `tests_locked`, `lane` and `base_commit` out of `.harness/run.json` and touches none of `verdict`, `reviewed_tree`, `gate_marker_tree` or `review_cycles` — the four verdict-shaped fields among the twelve `skills/build/references/run-state.md` declares; and `scripts/plugin-version.js` reads the declared release branch through `declaredBranches` plus manifest bytes at a ref. The three executables that do read a verdict are `gate-evidence-guard.js`, `git-push-guard.js` and `push-target-guard.js`, 3,110 of the 3,645 lines under `hooks/` at that tree, and they are exactly what #621 deletes or reduces.

**The retired server-side-control claim is swept by search, never against an inventory, and this file is one of the surfaces that sweep reaches.** ADR 0022 point 2 gives #621 the sweep and instructs it to search the tree for the sentence and decide every hit explicitly, on the stated ground that a list written into a decision record would be stale before the sweep ran — two attempts to enumerate it during #620's own review both undercounted, and a sweep at this review found the phrase in thirteen tracked files, the ADR's own quotation of it included. The closing sentence of *The enforcement loop* below, on how the two branch-reading hooks fail, is one of those hits and stands as it is — cited by its section rather than by a line number, which this very insertion moved. Whether it goes is #621's call, not this record's.

**The cycle's version raise (#620).** `scripts/plugin-version.js`, run in #620's worktree, raised all five homes from `10.0.0` to `10.1.0`: both plugin manifests and the `spine:generated` markers in `templates/spine.md`, `AGENTS.md` and the `CLAUDE.md` derived from it. `dev` and `main` both stood at `10.0.0` beforehand, which is the condition the script raises on, so this is the cycle-opening raise rather than a second one. Minor is the floor and this diff does not exceed it — no command or skill is renamed, no argument changes, and no refusal reason moves, so the release auto-pulls instead of reaching a consuming repo as a decision. Measured at review over the same tree, `CLAUDE.md` still carries `AGENTS.md` byte for byte across its first 18,770 bytes, with the `<!-- spine:copy:end -->` boundary immediately after.

### What #621 retired, as built

#621 is the deletion ADR 0022 authorised: roughly 19,700 lines out against some 700
in, derivable at this record's tree with a diff against the integration branch rather
than restated here as a figure.

**Deleted outright.** `scripts/gate-marker.js` (the marker convention's one writer),
`hooks/gate-evidence-guard.js` (the Stop hook), `hooks/git-push-guard.js` (the
force-push refusal and the shared POSIX lexer), `scripts/land.js`,
`scripts/harness-refs.js`, the test modules whose whole subject was one of them, and
`tests/conftest.py`, whose single fixture dropped the runner's identity variable.
`land.js` and `harness-refs.js` were #622's in the ticket body: `land.js` required the
deleted marker helper directly and its `certifies()` is a marker read point 3 forbids
outright, so shipping #621 without them would have left two non-functional executables
on the tree. The operator folded their deletion in mid-build, so #622 reduced to the
guidance those two executables were named in.

**Reduced, not deleted.** `hooks/push-target-guard.js` went from 1,143 lines to 203,
and from a refusal to an **advisory**: it warns when a `git push` names a branch the
repo declares under `branches:`, and lets it through. Its false negatives are named in
its own docblock rather than discovered — a push with no refspec, a push behind a
substitution, a heredoc or a variable, and `git -C <elsewhere> push`, which compares
against the wrong repository's declaration. Each costs one un-warned push the operator
still sees in the transcript. `tests/unit/test_retired_enforcement_surface.py` holds
that it cannot emit a `permissionDecision` at all, across every shape the retired
guard refused.

**Narrowed.** `scripts/harness-config.js` exports two names — `declaredBranches` and
`declaredPaths` — where it exported eleven. Nine went with their consumers or, in the
case of `queueSettings`, `declaredLoop` and `declaredCommands`, because they never had
a runtime consumer at all, only tests. **Narrower, not looser:** the scalar,
flow-mapping and `onUnreadable` layers are untouched, so every spelling the reader
cannot parse is still reported whole rather than half-read (#487, #488, #510). The
file's placement docblock is rewritten, because the reason it gave — the marker helper
beside it was materialised into a consumer — is exactly what ADR 0022 point 1
abolishes; the placement now stands on #436's `hooks/*.js` scans alone.

**The sharpest risk was AC-4's, and it is measured rather than argued.**
`hooks/test-lock-guard.js` reaches the reader for `declaredPaths` and law 7 rests on
it; a narrowing that dropped that export would not fail loudly, it would report the
lock inactive — indistinguishable from a repo that declares no `paths.tests`.
`tests/unit/test_test_lock_hook.py` drives the shipped hook end to end against a
fixture repo that declares `paths: tests:` and asserts `permissionDecision: "deny"`,
so producer and consumer are both exercised over the narrowed reader.

**`scripts/verify.sh` runs stages and exits.** The `exec` hop into the Node runner is
gone, the nested-worktree preflight went with the helper that implemented it, and
nothing is written to disk — the claim a green run licenses is law 3's, held by the
builder who ran it and read it. `git` left the toolchain probe list because the test
that resolved it was deleted, and the list is derived in both directions by
`tests/unit/_toolchain.py`, so a probe for a binary no test resolves fails. The
coverage floor moved 82 to 85 in `scripts/verify.sh` and in
`tests/unit/test_verify_coverage_gate.py`: deleting the marker helper and the landing
pair removed statements whose coverage sat below the ratio, and the measured value is
85.31%. The ratchet rose because the tree changed, not because a test was written.

**`scripts/mutate.py` lost the #473 gate lock**, which refused `run` unless a fresh
marker covered the target tree — a verdict read. The green-baseline refusal is now the
first thing standing between a mutation report and an ungated tree, and the module's
permitted-argv guard reduces to the simpler claim that it spawns nothing but its own
interpreter.

**Point 3 is held as a swept property, with no exemptions.**
`test_no_shipped_executable_reads_gate_state` walks every tracked `.js`, `.py` and
`.sh` under `hooks/` and `scripts/` and fails on the retired complex's own spellings —
the marker directory, the helper's name, the Stop hook's, and the verdict-shaped
run-state fields. It carried a self-retiring exemption for `land.js` and
`harness-refs.js` while those were still #622's; the exemption went with the files
rather than outliving them. The predicate is a spelling list rather than a semantic
one, which the constant's own comment states: it is a regression guard against this
complex returning, not a general detector of verdict reads. `verdict` is deliberately
absent from it, because `test-lock-guard.js` has a function of that name deciding its
own refusal, and a guard that fired on it would be reading a word rather than a
behaviour.

**The guidance sweep.** `AGENTS.md`'s laws 3 and 5 and its *Enforcement* section are
rewritten, and `CLAUDE.md` and `templates/spine.md` carry the same generated block
byte-identical. Law 3's evidence is the gate's own output read this session rather
than a token an earlier run left behind; *Enforcement* now reads "one hook refuses;
three advise" and states that the harness's assurance is the declared gate plus the
independent review, with server-side controls the repository's own.
`skills/worktree-isolation` branches from the fetched integration branch and gates it,
where it used to read the green pointer; `skills/build/references/re-bind.md` carried
the three landing cases as prose that ADR 0022 names as the instruction most worth
measuring for effectiveness, until #622 deleted it and moved the instruction into
`/build`'s own ship step; `skills/init` wrote no gate asset, and
`skills/hydrate/SKILL.md` now says so as a standing prohibition rather than as the
absence of a step — *write no gate asset into the repository, ever*.
#621 left steps 3 and 4 of `skills/init/references/refresh.md` **fenced** with a
do-not-execute banner rather than rewritten, on the trade that renumbering steps 3 to 8
and their cross-references for text #624 would delete wholesale cost more than the
banner, and step 6's legacy `gate_marker.py` sweep unfenced because it degraded to
retain-and-report. **#624 deleted the file, so the residue is gone rather than
fenced** — the bet that the banner would outlive nothing paid at one ticket's
distance.

**The retired server-side-control claim was swept by search.** ADR 0022 point 2 gave
#621 the sweep and forbade working from an inventory. At this review the phrase
survives in nine tracked files: the two in this record, repaired in this same change;
two in `research/03-quality-principles.md`, which quote the spine sentence as it stood
and are records of past reasoning; one each in `specs/proposals/lifecycle-reset.md` and
`specs/decisions/0020-authored-tree-binding.md`, both superseded records carrying dated
banners; and three in `specs/proposals/operation-nuke.md` and
`specs/decisions/0022-plugin-only-shape.md` that state the replacement claim correctly.
No live surface claims a server-side control as the harness's own.

**The version class.** `dev` stands at `11.0.0` and the release branch at `10.0.0`, so
this cycle already carries a major raise over what a consumer can pull. #621 removes
refusals — a push to a declared branch, a force push at the hook layer, and a
completion claim over an ungated tree each used to be refused and now are not — which
is a major change under `specs/architecture-principles.md`'s compatibility grammar.
The standing `11.0.0` covers it and no further raise is owed inside this diff.

### What #622 retired, as built

#622 is the guidance half of the landing retirement: 7 files, +16 / −84, net 68
lines out. The executables the ticket was filed against — `scripts/land.js` and
`scripts/harness-refs.js` with their tests — went forward into #621, so what was
left here was the prose instructing a builder to use them.

**Deleted.** `skills/build/references/re-bind.md`, 64 lines, the three-case landing
decision. It answered a question only the tree binding asked — which of three
things happened to the reviewed tree while the gate ran — and #621 deleted the
marker that let a machine answer it. `/build`'s ship step now carries the landing in
its own body: fetch once more, merge the integration branch if it moved, re-gate over
the resolved bytes, return them to the reviewer, and never push from a shape you
cannot describe. **The re-gate is unconditional on a move**, where `re-bind.md`
exempted a clean auto-merge from it. That is stricter than the spine's *binding*
entry, which still admits a git-authored merge without a re-gate; a builder following
the ship step never violates the spine, and #623 owns reconciling the two when it
splits the lifecycle at PASS.

**Kept, and this was the ticket's own risk.** `skills/build/references/reconcile.md`
lost its opening binding-placement rationale and its closing delta-return paragraph.
Its five rules survive **byte-identical**: base movement as normal concurrency rather
than a stop, resolving a textual conflict over the conflicted paths alone, the
two-attempt bound, the monotonic-field trap with its same-fixed-point exception, and
functional conflict as the only escalation. Verified at this review by diffing the
file against its parent blob — the five bullet lines hash the same before and after.
The delta-return obligation did not go with the paragraph: `skills/build/SKILL.md`'s
reconcile bullet carries it, reworded against the certifying gate rather than against
final binding.

**Trimmed.** `skills/worktree-isolation/SKILL.md` dropped two passages of green-pointer
archaeology — what #621 removed, and what the removal cost — and states the standing
rule instead: nothing records whether the integration tip is certified, so the base gate
is the evidence. Its eval #1 now expects what that skill says, the three
pointer-specific expectations replaced by the detached worktree, the base gate run, and
the andon pull a red base is; one trigger query that named a deleted script names a live
one.

**Retained by operator decision**, against the ticket as filed. `scripts/promotion-step.sh`
and `tests/unit/test_promotion_step_script.py` stay. The filed premise — that the three
scripts existed only to serve the binding — does not hold for this one: it reads no
marker, its only gate call is the declared `bash scripts/verify.sh`, and it exists for
GH006, since `main` requires a pull request and `github-actions[bot]` cannot update the
ref directly. It is this repository's own CI, invoked by
`.github/workflows/nightly-promotion.yml`, which ADR 0022 point 2 keeps by this repo's own
choice rather than by exemption. Deleting it would have left a kept workflow calling a
missing file, failing every nightly. `/promote` could not absorb the hop: it is
operator-invoked and does not run in a 14:00 UTC runner.
`specs/proposals/operation-nuke.md` item 3 carries the correction and is retitled
*Retire the landing machinery*.

**Left to #623.** `/promote` stands as a working promotion command, the `delta_review`
stage stands, and the spine's *The binding* entry stands, because #623 rewrites
`/promote` and splits the lifecycle at PASS; sequencing them adjacently avoids rewriting
one skill twice.

**Outstanding, and it belongs to neither #622 nor #623.** The retired marker survives in
guidance as a live *rationale*: every action those passages prescribe is still correct
and the reason each gives is not. #622's ticket carries the finding #621's certifying
review raised and declined to repair, and this change did not reach it. No enumeration
is written here on purpose — ADR 0022 point 2 requires such a sweep to search the tree
and decide each hit, on the ground that a list inside a record is stale before the sweep
runs, and two attempts to enumerate the last retired claim both undercounted.
**Resolved by #630**, below — swept by search rather than by this paragraph or
any other list.

**The version class.** `dev` stands at `11.0.0` and the release branch at `10.0.0`, so
the cycle already carries a major raise. This diff deletes one reference file and
rewords guidance; it renames no command or skill, changes no argument, and moves no
refusal reason, so it stays at the minor floor and owes no further raise inside the
standing major.

### What #623 split, as built

#623 is the guidance half of the lifecycle reshape: 20 files at `d08446a`, +388 / −148,
with the reviewer's record and twin sweep landing on top of it. It closes the three
things #622's *Left to #623* paragraph parked — `/promote` as a promotion-only command,
the `delta_review` stage, and the spine's *The binding* entry — and it is the ticket
ADR 0022's *Obligations this creates* named when it said the `/build` → `/promote`
handoff becomes a second prose-enforced boundary.

**The lifecycle is two blocks now, and the seam is PASS.** `skills/build/SKILL.md`'s
`harness:build-lifecycle` block runs `in_review` → `rebase` → `substantive_review` →
`pass`, four stages and no landing stage at all. `skills/promote/SKILL.md` carries a new
`harness:promote-lifecycle` block running `rebase` → `full_gate` → `pass` →
`tree_compare` → `push` → `tracker_done`. `reconcile` is renamed `rebase` and moved
*ahead* of the review; `delta_review` is deleted outright, because a reviewer reading a
branch already rebased has no delta to be shown, and the bytes it used to read were
other tickets' work already reviewed and gated in their own runs.
`tests/unit/test_build_lifecycle_order.py` was rewritten from one block to two and now
asserts each stage/authority pair in order, that the rebase precedes the review, that
neither block names a retired stage, and that no landing stage survives in `/build`.

**`rebase` and `pass` appear in both blocks, and the record states why that is one stage
each rather than two wearing one name.** `skills/build/references/run-state.md` — the
one home of the stage vocabulary — says `rebase` is the same operation under the same
rules from one reference, and that `pass` means *the run holds green certification over
the tree in hand and may proceed*, with the `authority` field carrying which system
certified it: `reviewer` in `/build`, `gate` in `/promote`. The ticket's own approach
table named both, so a fresh stage name would have been a scope change needing the
operator; the resolution written instead is a single meaning with two certifiers, and
the guard pins the authority alongside the name in both blocks, so a drift in either is
red. The residual it leaves is a resume landing on `stage: "pass"` without knowing which
command wrote it; `run-state.md` answers that by making `/promote`'s rebase the one
declared exception to the tree-match gate on `reviewed_tree` and `verdict`, and by
requiring `/promote` to re-read the ticket's live state before it trusts anything.

**`/promote` gained the landing half and lost `disable-model-invocation`** (proposal D6
and D7, both operator-resolved). It is one skill at two altitudes with no no-arg form:
`/promote <TICKET>` lands a reviewed branch, `/promote <src> to <dst>` runs the release
hop. The two altitudes take **opposite** postures on a red gate, and the file says so in
both places rather than leaving the reader to notice: altitude 1 stage 3 states D5 —
the builder who meets red at landing fixes it, whatever caused it, because stopping
stalls the tick — while altitude 2's *What the release hop must never do* scopes its
stop condition to "this altitude, and only at this one" and names altitude 1 as the
deliberate opposite. The one rule binding both is that nothing is pushed on a gate the
run did not read, which is ADR 0022 point 2 restated. Altitude 1 also names its own
residual rather than leaving it to be found: a fix made after the review is a fix the
review does not cover, and one large enough to want a reviewer goes back to one.

**`/routine` step 3 is now a `/promote <TICKET>` call**, and its standing authorisation
extends to the ticket's own branch as well as the integration branch — the same push,
by the same tick, onto the same declared role, moved inside `/promote`'s landing
altitude. Its hold rule gained the matching exclusion: a red gate at landing is not a
hold, because stage 3 says the builder fixes it.

*Superseded 2026-10-01 (#734):* the clause this paragraph describes is gone. The host never read the `autoMode` block it sat in, and #734 retired the block from both settings files. Its push and close halves are now narrow `permissions.allow` rules; *#734* below records each disposition. The paragraph that follows stands as history.

**The unattended permission clause was rewritten because the old one had become
unsatisfiable.** `settings/harness.json` and `.claude/settings.json` both carried a
*Closing a shipped ticket* clause conditioned on a review PASS "whose `reviewed_tree`
equals the current HEAD's git tree object" — a condition `/promote`'s rebase moves the
tree past by design, so an unattended tick could never meet it and would have wedged at
the last step. The replacement conditions the same permission on four things instead: a
PASS on record for the ticket, a rebase onto the integration branch, the verify gate run
and read **green** over that merged tree, and nothing edited between that run and the
push. Three of the four are tighter than the text they replace; the one that loosens —
tree identity giving way to the verdict-on-record — is exactly the residual proposal D5
and ADR 0022's *Consequences* already accepted from the operator, not a new licence this
change invented. The clause is one opaque string to
`tests/unit/test_settings_template_parity.py`, so both copies had to move together and
did.

*Superseded in part 2026-09-30 (#731):* the landing gate no longer always runs, and the `reviewed_tree` is no longer only what a resume compares against. Where the tree after `/promote`'s merge still equals the `reviewed_tree` of a review the same session ran, the reviewer's gate is the push's evidence. *#731* below records the rule; the paragraph that follows stands as history.

**The spine's *The binding* entry became *The two gates*.** A verdict covers the tree the
reviewer read; a push is licensed by a gate run over the tree that lands; those are two
trees whenever the integration branch moves, which is why the rebase runs twice. What
survives of the retired binding is one check — the tree may not change between the
landing gate and the push — and the entry says so in the sentence that names ADR 0022.
Law 3's rationale comment and the lifecycle bullet were repointed to match, and the
generated block is byte-identical across `AGENTS.md`, `CLAUDE.md` and
`templates/spine.md` (verified at this review by hashing the region in all three: 14,229
bytes, one digest). **Nothing in the rewrite claims a control the plugin cannot
require:** both gates are the repo's own `commands.verify`, run and read by an agent in
the run, and no CI or branch-protection claim entered the tree.
`skills/review-discipline/references/certifying.md` follows it — the `reviewed_tree` is
what a resume compares against, explicitly **not** what licenses the push — and the two
reviewer definitions and `skills/review/SKILL.md` were repointed the same way.

**Four folded tickets, each landed where it belongs.** #605's gap — nothing re-read the
ticket before landing — is `/promote`'s *Before the first stage*, which confirms In
Review, no hold, and a spec that still describes the branch, and stops rather than
holding, since the ticket already carries whatever moved it. #611(a) moved the lint run
ahead of the test lock, so a lint failure can no longer arrive behind tests the lock has
frozen; the general obligation stays where it already lived, in `engineering` →
*Verification* ("lint before types before tests"), so `/build` dropped a restatement
rather than an obligation. #611(b) is `/build` step 2, clearing a stale hold as the
ticket transitions to In Progress — written as producer-side housekeeping on the run's
own ticket, reading no other run's state and **naming no consumer of holds**, per the
*Reduce fan-out* principle and ADR 0022. #610(a) is `/build`'s new *Resuming a held or
deferred ticket* bullet: a resume cuts a fresh worktree off the current integration
branch, checks the pushed branch out in it, carries the gitignored `.harness/run.json`
across before removing the old one, and treats a never-pushed branch as the one case
where the old worktree is the only copy. #610's part (b), the periodic sweep, stays on
#610.

**The evals were read rather than gated, because skill evals are not in `verify.sh`.**
`skills/promote/evals/triggers.json` is new (10 positive, 10 negative) and its positives
cover both altitudes plus the post-verdict re-entry case; `skills/build/evals` swapped
one negative for two that route a landing request away from `/build`;
`skills/routine/evals` was left unchanged and re-read at this review — its one
promotion query is already a negative and nothing in it grades a stage that no longer
exists. Read at this review: no entry in any of the three grades the retired lifecycle.

**What this change deliberately did not buy, recorded so it is not rediscovered.** There
is no mechanical guard on the `/build` → `/promote` handoff. The ticket scopes it out and
the proposal's *Risks* accepts it: the handoff is prose, and a ticket sitting In Review
with a pushed branch is the record of an unlanded run. `scripts/promotion-step.sh`, its
test and the nightly workflow are untouched — #622 established that they are this
repository's own CI for GH006 rather than landing machinery.

**Twin sweep at this review, and one deferral.** `docs/index.html` carried four spans the
diff falsified and the builder's sweep of `README.md` and `CLAUDE.md` did not reach: the
ticket-lane card still asserting that a verdict "binds to the exact git tree it read —
what ships is that tree, or a merge git alone made from it", the workflow card's
operator-only count and its model-invocable list, `/build`'s one-line description, and
`/promote`'s. All four are corrected in this branch, because the guard over that page
(`tests/unit/test_landing_page_inventory.py`) reads `data-unit` names and never the prose
beside them, which is the stale-twin-ships-green case exactly. **Deferred:** the retired
marker surviving in `run-state.md` as a live *rationale* — "every oid, marker and
verdict it holds is a cache key", and a resume re-deriving "whether a marker exists and
is fresh". #622's record already booked that residual as belonging to neither #622 nor
#623, and ADR 0022 point 2 requires it to be swept by searching the tree and deciding
every hit rather than from a list; doing it inside this diff would be that list.

**The version class.** `dev` stands at `11.0.0` and the release branch at `10.0.0`, so
the cycle already carries a major raise and `plugin-version.js` reports `already-ahead`.
This diff would have earned one on its own: removing `disable-model-invocation` from
`promote` means a call to `Skill(promote)` that used to be refused now succeeds — a
changed refusal reason, which `specs/architecture-principles.md`'s compatibility grammar
makes major — and `/build`'s contract narrowed from "to Done" to "to a reviewed branch",
which a consuming repo must decide about rather than pull. The standing `11.0.0` covers
both and no further raise is owed inside this diff.

### What #630 swept, as built

#630 is the reasons-only sweep the paragraph above named: two commits, `6b8fb63`
then `e01b572`, 21 files, +71/−70 at `e01b572`. Swept by search, not from a list —
`grep -rInE` for `gate[- _]?marker|gateMarker`, `marker`, `certified tree`,
`certifies`, `verdict binds`, `binds to`, `covers the (pushed|tree)`, `fresh
evidence`, `tree oid`, `tree identity`, `tree binding`, `reviewed_tree`,
`gate_marker_tree` — 111 / 491 / 105 raw hits across the three term groups, most of
the bare-`marker` volume read and set aside as unrelated vocabulary (`spine:generated`
and `spine:copy` markers, design-token region markers, git conflict markers, the
`[NEEDS CLARIFICATION]` marker, pytest marks, the workflow-guard debounce marker,
`prompt-guard`'s role markers, `size:` markers).

**Fourteen homes carried a false reason for a correct action; every one is
rewritten, no prescribed action changed.** `AGENTS.md`, `CLAUDE.md` and
`templates/spine.md`'s *The two gates* bullet stopped crediting "the retired tree
binding" for the no-change window between the landing gate and the push, and cites
law 3 instead. `README.md` and `docs/index.html`'s *One verification gate* card
stopped saying the verify command "writes a marker named after the exact git tree
it verified"; the builder who ran it and read it now carries the claim, matching
`scripts/verify.sh`'s own docstring. `docs/index.html`'s *Green is a claim about
bytes* section and *The marker* card — the public landing page, caught mid-build by
a reviewer rendering #626's visual evidence and logged as a comment on this ticket
before the build started — dropped the `marker write` gate stage, the tree-oid
binding claim, and the sentence ADR 0022 point 2 forbids any shipped file from
carrying ("the controls of record stay server-side..."), and now states what a
green licenses. `harness.yaml`, `scripts/harness-config.js`,
`scripts/plugin-version.js`, `skills/assess/SKILL.md`,
`skills/review-discipline/SKILL.md`, `skills/build/references/run-state.md:11`,
`templates/change.md`'s example title, and six test modules
(`tests/unit/test_settings_template_parity.py`, `tests/unit/test_mutate.py`, and
`tests/_gitutil.py` twice, `tests/unit/_toolchain.py`,
`tests/unit/test_landing_page_inventory.py`,
`tests/unit/test_verify_toolchain_preflight.py`) each stopped citing the marker as
the reason the index, not the working file, is the operand these guards read, or as
the reason a widened `node` permission once existed.

**The cycle-1 undercount, named rather than smoothed over.** The first commit
rewrote the claim once, in `tests/unit/test_settings_template_parity.py:41`. Five
near-identical restatements of the same sentence — "what `git write-tree` certifies
and the gate marker is named after" — survived that pass, spread across four more
test modules and doubled in one of them, and were caught at review cycle 1, then
fixed in `e01b572`. This is the third time this programme's own retirement-sweep
rule (`skills/engineering/SKILL.md` → *a retirement sweeps for every home of what
it retired*) was missed in execution rather than in principle, after two rounds of
undercounting #620's "controls of record" claim (one home, then two, then thirteen
found by search). No rule, guard or checklist was added for the class — ADR 0022
point 4's default stands, and AC-3 forbids one — so what changes is execution,
carried as a ledger entry rather than a mechanism.

**Two live instructions, filed rather than reworded**, per this ticket's own third
disposition. **#635** — `skills/assess/references/process-economy.md:62` derives a
"median over the gate runs the marker series has recorded" that contradicts
`skills/assess/SKILL.md:49`'s own correct statement that no such history exists;
and `skills/build/references/run-state.md:6,76-78` instructs a resume to re-derive
"whether a marker exists and is fresh" though the file's own field table carries no
marker field. **#636** — all three evals in `skills/engineering/evals/evals.json`
grade against deleted machinery (`push-target-guard.js` refusing without a marker,
`scripts/gate-marker.js`, `scripts/land.js`) and all three point at
`/home/user/harness-ref`, absent from this host; a sibling of #631, a
different file. Both filed as `bug` + `assurance:simple`, unassigned and unheld —
correctly, since neither is a protected area or needs operator judgment.

**All three homes named above are now resolved, neither by this sweep.**
`docs/index.html:7`'s meta description landed with #633 (*The landing page's
prose numerals are gone*, above), which removed the stale count rather than
waiting on this entry. `skills/architecture/evals/evals.json` is resolved by
#631: eval 3's prompt now names `scripts/mutate.py`, the largest first-party
module and the still-live gravity well `scripts/gate-marker.js` (#621) no
longer is, with its six `expectations` untouched. `skills/engineering/evals/evals.json`
is resolved by #636 (*What #636 repointed, as built*, below): all three prompts
name live subjects and `expectations` is unchanged in each. #631's own repo-wide
sweep of `skills/*/evals/*.json` found no residue this ticket owns beyond the
#636 hits named above and the eval framework's own output-filename and
fixture-diff tokens, neither a claim about the tree.

**#635 is now resolved too.** `skills/assess/references/process-economy.md:66`'s
Gate wall-clock row dropped the marker-median clause; it now states what the row
measures — the per-run half of *Ground 3*'s own `cost per run × runs per week`
ranking (`:55`) — and carries no derivation, so `skills/assess/SKILL.md:49`
stays the row's one surviving derivation, untouched. (#663 shifted both anchors
by two lines each, from `:64`/`:53`; the first was already off by two before
that branch, so this record now cites the tree at `66d2fda`.) `skills/build/references/run-state.md`
lost `marker` from the cache-key sentence at `:6` and from the always-re-derived
list at `:76-77`; the Fields table it already pointed at (`:15-27`) carried no
such field, so nothing else in the file moved. #636's evals residue is a
different file and stays open.

**Two findings reported, not fixed, agreed at review cycle 1 and again at cycle
2.** `tests/unit/test_mutate.py:713`'s function name,
`..._and_one_read_only_query`, outlived the query it named — a name is not a
reason, and renaming it is the kind of action change a reasons-only sweep forbids.
`docs/index.html`'s `<div class="marker">` keeps its CSS class because
`tests/unit/test_build_design_tokens.py:164` names it as a token-drift case;
renaming it reaches into the token set rather than the prose.

**The version class.** `.claude-plugin/plugin.json` and `.codex-plugin/plugin.json`
raised `11.0.0` → `11.1.0`. Reasons changed; no command, skill, argument or refusal
did, so the change stays at the minor floor.

**Reviewed independently across two cycles.** Cycle 1 returned FAIL on the
undercount above and nothing else. Cycle 2 re-ran the search from scratch — against
neither the ticket's own list nor the builder's disposition table — and found no
further home.

### The enforcement loop

**Retired at #621, and this is what stands in its place.** `bash scripts/verify.sh` is
the gate, run directly. It runs a host-binary probe (`node`, `jq`), the toolchain
probe under `uv run --extra dev` (ruff, mypy, pytest, then pytest-xdist by import),
then the comment check over the candidate's range (*The comment check, in the hook and
in the gate, as built* below), then ruff, mypy over `scripts/`, pytest with coverage at a floor of 85% over
`scripts/`, and the design-token drift guard. Exit 97 is still reserved throughout for
infrastructure that makes the gate unrunnable, so that state never reads as a red or a
green tree; a red tree exits the tool's own code. It writes nothing. The claim a green
run licenses is law 3's, held by the builder who ran it and read it — nothing may
infer authorisation from the fact that this script once exited zero.

`git` left the host-binary probe at #621 with the Stop-hook scope guard that resolved
it. The membership rule is unchanged and is the reason the removal is safe: a binary
belongs there exactly when a tracked test resolves it off `PATH` at run time, the set
is derived from the tracked `tests/**/*.py` by `tests/unit/_toolchain.py`, and
`tests/unit/test_verify_toolchain_preflight.py` holds the correspondence in both
directions by **executing** the indexed script under a stubbed `PATH`. A probe for a
binary no test resolves fails, which is the half that keeps the list from accreting,
and it is what said `git` should go. The third direction — the completion condition
that every skip-shaped construct in `tests/` sits in a function that also resolves a
binary — is unchanged.

**What is gone.** The `exec` hop into `node scripts/gate-marker.js run`; the runner's
`commands.verify` resolution through the shared reader and the three yaml spellings it
refused; the `sh -c` launch, the inherited-streams decision (#561) and the
`npm_config_*` scrub (#582); the `HARNESS_GATE_MARKER_RUNNER` identity and its
re-entry refusal (#559, #592); the nested-worktree preflight (#494); the marker at
`<git-common-dir>/harness/gate/<tree-oid>.json`, its freshness variable, its payload,
its scope key and its prune; and `tests/conftest.py`, whose one fixture existed to
drop the runner's variable. ADR 0018 is superseded and carries the banner. A
consumer's vendored copy keeps working — it resolves a gate, runs it, and writes a
marker no surviving hook reads — so the cost of the transition is a redundant hop and
dead files, not a red gate (#629).

**The test lock refuses edits. The other registered hooks advise.**

- `test-lock-guard.js` (PreToolUse: `Write`|`Edit`, and Codex's `apply_patch`) refuses
  an edit to a file the repo's declared `paths.tests` roots and its optional
  `paths.test_files` basename globs govern between them, while the run has declared
  its tests locked — the hook half of law 7, detailed below. It reads `version`,
  `tests_locked`, `lane` and `base_commit` out of `.harness/run.json` and no `stage`,
  so a change to that vocabulary cannot move what it denies. It is the only refusal
  left, and ADR 0022 point 4's second ground is why: editing the test is over 79% of
  measured cheating, so the failure is both silent and consequential.
- `push-target-guard.js` (PreToolUse: Bash) **warns** when a `git push` names a branch
  the repo declares under `branches:`, read through the shared reader, and lets it
  through. It reads the intercepted call, the working directory git resolves for it,
  and the declaration — no marker, no ref state, no verdict.
  `targets()` joins backslash–newline continuations before scanning each logical
  line for push operands. A newline after an escaped backslash ends the scan for
  that line. `tests/unit/test_push_target_guard_line_boundaries.py` exercises the
  advisory through the hook entry point.
- `prompt-guard.js` advises on injection-shaped writes.
- `comment-guard.js` (PreToolUse: `Write`|`Edit`, and Codex's `apply_patch`) **warns**
  when an edit adds a comment outside the keep-list, naming paths and line numbers
  and the fix, and lets it through. It reads the payload and the file on disk, and
  its judgement is `scripts/comment-check.js`'s; *The comment check, in the hook and
  in the gate, as built* below records the rest.
- `version-drift-guard.js` (SessionStart, since #723) **warns** when the plugin
  version the session loaded is behind the one published on the marketplace's
  default branch, and says nothing otherwise. It reads two manifests and no
  verdict; the #723 entry below records the rest.

The force-push refusal `git-push-guard.js` carried is now the eleven deny globs in
`settings/harness.json` — eight `--force` and `--force-with-lease` spellings across
the bare and `git -C` forms, and three `+refspec` ones — which are host-native and
survived the deletion untouched.

The public `docs/index.html` companion states the same boundary in its Hooks lede:
the refusal is the test lock and it rests on what the run
declared about itself, never on a branch name granting an exemption; and the assurance
is the declared gate plus the independent review rather than the hooks.
`skills/design-system/assets/01-voice/README.md` records that plain, mechanism-first copy
discipline, and `skills/design-system/assets/03-tokens/how-it-works.md` records the separate
token-generation seam (both relocated at #626). The
inventory guard holds names and counts to the tracked tree; reviewers, rather than a
prose predicate, hold narrative accuracy — and at this review that lede was the one
place where #621 moved the guarded count and left the sentence beside it standing.

The same `hooks/hooks.json` serves both hosts. The PreToolUse scripts normalize Claude Code's `tool_name` / `tool_input` and Codex's corresponding payload before evaluating the request. **Every advisory's warning is delivered inside `hookSpecificOutput` on both hosts, unified at #688.** Before that fix, `prompt-guard.js`, `workflow-guard.js` and `push-target-guard.js` wrote the nested `hookSpecificOutput.additionalContext` envelope for Codex only and handed Claude Code a top-level `additionalContext` beside `continue: true` — a position Claude Code discards on a `PreToolUse` hook, so none of the three ever reached a live Claude Code session (measured at `13.0.0`/`43bc401`; `test-lock-guard.js`'s refusal was already immune to this, since its refusal always wrote the nested shape). The fix drops `continue` from the warning branch entirely, on both hosts — it defaults to true when absent, so the omission changes nothing a host reads — leaving one warning shape rather than two. `tests/unit/test_advisory_hook_delivery_shape.py` derives the expected envelope from `test-lock-guard.js`'s own refusal rather than asserting a remembered constant, so a future host change that moves the contract carries this module with it. A benign Codex request and every Codex fail-open catch path still exit successfully with no stdout, rather than emitting the unsupported `{continue:true}` response; a benign Claude Code request still gets a bare `{"continue": true}`. `prompt-guard.js` also reads Codex `apply_patch` requests from `tool_input.command`.

Before retirement in #878, `workflow-guard.js`'s own probes carried a second, unrelated bug past the same envelope fix: until #710 (`2039289a`), its `git()` helper ran `execSync` with no `cwd`, so `rev-parse --abbrev-ref HEAD` and the worktree probes answered for the hook process's own working directory — the session's checkout — never for the edited file's. The ordinary shape here is a session standing in the main checkout while every edit lands in a task worktree beside it, so an isolated edit drew "you are on 'main'" on the first edit of every run, and the reverse — an edit to the shared checkout from a session standing in a worktree — drew nothing. The fix takes the directory as a parameter (`git(dir, args)`, `execFileSync`) and resolves it per edited path: the file's nearest existing ancestor, since a `Write` may name directories that do not exist yet, the same rule `test-lock-guard.js` already used. One call site computes it and every probe (`offPipeline`) reads through that parameter, so a caller added later inherits the fix rather than repeating it. `push-target-guard.js` needed no matching change — its subject is a `Bash` command, whose location is the payload's own `cwd` already. One case the old code decided by the session's checkout is now decided by the edited file's: a file outside any git repository draws no advisory, whatever checkout the session stands in. The retired `tests/unit/test_workflow_guard_hook.py` exercised both directions, a new directory in each checkout, a relative `apply_patch` path resolved against the payload's `cwd`, and the outside-any-repository case.

`push-target-guard.js`, `plugin-version.js` and `comment-check.js`'s gate mode resolve `branches:` through
`scripts/harness-config.js`, and `test-lock-guard.js` resolves `paths.tests` and,
since #659, the optional `paths.test_files` through that same module's one
`declaredPaths` accessor. Since #756 `landing-window.js` reads `cadence:` through a
third, `declaredCadence`, and those three accessors are its whole exported surface; #621
had narrowed it to the first two. Since #861 the module also runs as a command, `branch <word>`, recorded under *Interface surface*; requiring it runs nothing. For `branches:` and `paths:` the reader searches
`harness.yaml`, `AGENTS.md`, `CLAUDE.md` and `CONTEXT.md` in that
order for a source that declares the key, so a repo hydrated before v5, or before
#537, keeps working unchanged. `declaredCadence` reads `harness.yaml` alone, through an
optional source list on `configSources` and `readMap` that defaults to all four: a
spine's fenced `yaml` block is configuration to this reader, so a `cadence:` example in
a spine would otherwise become the cadence of every consumer that declares none. The grammar below is that one reader's and is
**untouched by the narrowing** — the export set shrank, the parser did not.
`tests/unit/test_harness_config_reader.py` carries the parser's own behaviour and the
fail-open floor; what it can no longer do is hold two hooks equivalent, because only
one branch-reading hook is left, so `test_an_unloadable_reader_leaves_the_hook_protecting`
is the surviving half and asserts the advisory degrades to the conservative fallback
set rather than to an empty one. It reads two spellings of a declaration: the indented
block, and the one-line flow mapping `branches: {integration: dev, release: main}` a
real yaml loader reads identically to it — valid yaml that a line scanner keyed on a
bare `branches:` line read as *nothing* until #487, so the repo that wrote it got the
conservative fallback while believing its own declaration was in force. Within those
two spellings, #488 widened each arm to the legal spellings the subject already
contains. An **inline comment on the key line** opens a block: the arm asks whether the
key's value — comment-stripped through the same `scalar` helper that already strips
comments from values — is empty, instead of matching a bare `branches:` line, and this
repo's own yaml block writes inline comments on sibling lines. A **comma inside a
quoted flow value** survives a quote-aware pair scan that replaced a split on every
comma; the split had derived `"has` from `release: "has,comma"` in both of the hooks
that then existed and dropped the declared name *silently*, because two parsers wrong
identically satisfy the equivalence test between them. **CRLF line endings** parse in
both arms: the block arm matches its pair regex against the raw line, where `.` cannot
cross a `\r` because JavaScript counts it as a line terminator, so a clone made under
`core.autocrlf=true` lost its block declaration entirely while the same file's flow
spelling parsed. The grammar is deliberately strict and flat: a block has non-empty
scalar pairs with supported bare role keys at one entry indentation, while a one-line
flow mapping has a complete comma-delimited sequence of those pairs (with quoted scalar
values permitted); a repeated role key, unsupported pair, sequence, nested or
line-wrapped flow mapping, plain scalar, or mismatched block indentation makes the
**whole declaration unreadable**. Distinct role keys may assign the same branch value,
which becomes one protected branch. **Decision (2026-08-25):** parse the declaration
completely or read none of it, then issue the existing one-line stderr notice and
continue through `CONTEXT.md` and finally `FALLBACK_PROTECTED`; stdout and the hook
decision remain unchanged. **Alternatives rejected:** preserving the pairs a line
scanner happened to understand leaves the omitted declared branch unprotected and
suppresses the degradation signal; rejecting duplicate branch values mistakes a valid
multi-role topology for an ambiguous mapping.

**What went with the Stop hook.** `integrationTip`'s local-then-remote fallback chain,
the #483 remote-tracking-ref defect it closed, and the #490 verifying-spelling sweep
(`--verify --quiet`, so a bare `git rev-parse <name>` cannot answer with a pathspec)
were that hook's, and the reasoning is preserved here rather than in a live section:
resolving a branch name is not the same operation as parsing it, and a caller that maps
a non-zero exit to null reads a path where it expects an oid. Nothing in the surviving
set resolves a branch to a tip. Hooks still fail open loudly when they cannot run at
all; the surviving advisory then degrades to its conservative fallback set, which
over-warns, and the surviving refusal degrades to an inactive lock. Neither degrades to
silence pretending to be a pass. **The harness claims no server-side control here**
(ADR 0022 point 2): what a repository runs in CI or on its branches is its own.

`/build` ran review, reconciliation and landing as one interleaved sequence until #623 split it at PASS; *What #623 split, as built* above owns the shape that stands, and the paragraph this replaces described the retired one. What survives of it unchanged: `/build` enters In Review before the independent reviewer starts, the reviewer checks the whole candidate and writes the as-built record, the complete gate certifies a staged tree and the reviewer issues PASS only for that tree, no tracker write falls between PASS and the push, and tracker comments, Done and closure follow a successful push — all now spread across the two commands rather than one. Since #621 a push that loses a race is decided by the builder reading git, not by a script. Reconciliation — the `rebase` stage since #623 — keeps a bound of two, and since #742 it counts merge attempts that end in a conflict the run could not resolve, not attempts: a re-merge forced only by the integration branch moving again spends nothing, and a third unresolved conflict holds the ticket. ADR 0022 names the reconcile instruction as the single one in the new shape most worth measuring for effectiveness. The fix lane has no reviewer at all — the gate is its whole assurance — and therefore no reviewer-owned record; a diff that outgrows the lane is upgraded rather than shipped under it.

Since #538 the workflow itself is a short one — 68 lines at #547's tree, against the 70 #538's criterion set — with three stage-loaded references at this tree: `run-state.md`, `reconcile.md`, `codex-review.md`. It names no procedure one of those owns. `re-bind.md` was a fourth until #622 deleted it, and `visual-evidence.md` a fifth until #547 did: its rules moved into the seeded `.claude/rules/design-system.md`, which loads on the paths its own frontmatter names, so `/build` names the obligation and owns none of its rules. #547 also made the review dispatch lane-dependent — `reviewer` in the change lane, `reviewer-feature` in the feature lane — so the lane buys depth through the runtime rather than through prose an agent may not honour. Four behaviours arrived at #538. It **refuses a change spec still carrying `[NEEDS CLARIFICATION: …]`**, names the line, and returns the ticket to the clarification loop rather than building past an unanswered question: attended, ask; unattended, hold it (`input`, assigned) and put it back in Todo, because a ticket left In Progress on a spec nobody can build is invisible to both the queue and the operator. It **checks the andon cord before any tracker write**. **The orchestrator is the builder by default** — a `dev` sub-agent is dispatched on exactly two conditions, a diff that would flood this context or a feature lane wanting a fresh design context — because a hand-off buys isolation and never independence, and the reviewer's context is fresh whoever built. And after the push, before close, it **reflects**: at most three lines or `none`, naming the wastes the run met by the spine's P2 categories and what should change, each line appended to the improvement ledger, or to the harness's own where it concerns the shipped guidance. `reflect` sits after `tracker_done` deliberately — a ledger append is a tracker write, and putting one between the push and the ticket's own state change would leave shipped work sitting In Review on a failed append. The `dev` role gains the matching sentence in both its files: if the criteria contradict each other or cannot be met honestly, stop and say so, returning it as DEFER, and never edit a test while implementing against it. Since #648 the reflection's first line is reserved for the system that produced the problem the run fixed, which leaves the count at three and changes the shape; *Naming the system that produced the problem (#648)* below records it.

#567 fixed the one outlier in that hold-label contract. `build/SKILL.md`'s DEFER-or-spent-budget bullet had applied a single `operator` label to both outcomes, where three other sources already declared `input` authoritative for a DEFER — `review/SKILL.md`'s DEFER bullet, `digest/SKILL.md`'s drain selection, and `tracker/SKILL.md`'s `Holds` section on what the return path selects — and `/digest --drain` selects `input` and nothing else. A DEFER held under `operator` therefore never reached the console built to return it, the andon cord's own failure mode. The bullet is now two, at `build/SKILL.md:69-70`: *DEFER* applies the `input` label and states outright that `input` is DEFER's whole return path; *a spent cycle budget* applies `operator` instead, still assigns the operator, and names `/digest`'s *At the keyboard* section as its own path, incorporating the DEFER bullet's preserve-and-route obligations (integrate nothing, commit and push, comment the reason and carried findings, route findings by class, leave the worktree) by reference rather than restating them. No guard pins the wording — a regex over prose is the #511 failure ADR 0017 D5 forbids — so AC-3 was verified by use instead: three rounds of fresh contexts given only the shipped bullets and the spine's hold contract, the pair in each round differing only in the case put to it, all six answering `input` and `operator` correctly; rounds 1 and 2 each surfaced and fixed a defect in prose written minutes earlier (a `so`-clause that read as a warning against the very label it names, and a `preserve and route` phrase that did not import `Integrate nothing` or the assignment), round 3 introduced nothing and found none of this change's making. The file is otherwise untouched and now sits at 70 lines — the #538 criterion's own ceiling, two over the 68 the sentence above measured at #547's tree — with no live guard enforcing it in either direction. The version this cycle raised (`8.0.0` → `8.1.0`) stayed at the minor floor: the fix restores `build/SKILL.md` to a label contract three other sources already declared, so nothing new surfaces to a consuming repo as a decision.

`review-discipline` states the reviewer's mandate as **scoped** (#538): correctness, the criteria as they stand on the ticket now, the four cheat categories by name — modified tests, overloaded comparisons, hidden state, special-cased inputs — and one explicit item per test file in the diff, because silence on a test file is not a pass. It does not hunt for improvements, and the report names the mandate it reviewed under. A **blocking** finding that is small, contained and in scope the reviewer repairs in place; a repaired candidate then goes to a **second fresh reviewer**, which may certify only if it makes no repair of its own. Since #741 a small non-blocking finding is noted in the report and repaired by nobody, so it never costs that second reviewer. The review→fix ceiling is `loop.max_review_cycles`, **3** in both `harness.yaml` and `templates/harness.yaml`, and no live configuration declares `unconditional_review_cycles` — not this repo's `harness.yaml`, not `templates/harness.yaml`. Two guidance surfaces name it, both as the thing that was retired rather than as a setting: the accepted proposal, and since #561 the `--refresh` plan's retired-key list, because two consuming repos still declare it. With a three-cycle budget there is no separate unconditional window: one convergence judgment is owed, written down, before the last cycle, rather than a justification on every cycle after a window, which would be ceremony proving a stage ran. The as-built-record trigger is restated as a **documented-behaviour change in any lane**: the feature lane always reaches it, the fix lane never should, and a fix whose diff does reach it is not a fix and is upgraded rather than written up under the lane (D7).

### Heredocs are data in the shared lexer

**Retired at #621 with the lexer itself.** `lex()` lived in `hooks/git-push-guard.js`,
and `push-target-guard.js` imported it rather than growing a weaker twin (#436); both
files are gone, and the surviving advisory does a plain token scan whose false
negatives are named in its docblock instead. `tests/unit/test_heredoc_lexing.py` went
with them.

The reasoning is kept because it is the concrete case behind ADR 0022 point 4's
asymmetry — **a refusal must not be bypassable and therefore grows a parser, while an
advisory tolerates false negatives and stays small**. Deciding a push target or a force
push from a raw command string needed a POSIX shell lexer with a full heredoc model:
`<<` and `<<-` queue a delimiter read the way bash reads it, a quoted delimiter's body
is skipped and an unquoted one's `$(...)` and backticks are harvested and analysed
recursively, an unterminated heredoc is refused because bash warns and runs it anyway,
and a queued-but-bodyless `<<` — arithmetic like `echo $((1 << 2))` — is dropped
because nothing can hide in a body that does not exist. Two review cycles of #557
shipped a classifier that tried to tell arithmetic from a command list, and both were
fail-open inside a fail-closed guard. That is 971 lines bought by one refusal, and it
is the purchase ADR 0022 point 4 asks a change spec to record against its
guard-to-change ratio.

### The landing posture

*Superseded in part 2026-09-30 (#731):* two sentences below no longer hold. What licenses a push is the landing gate, or the reviewer's gate where the landed tree equals a same-session review's `reviewed_tree`. And `skills/worktree-isolation` cuts the branch from the fetched integration tip without gating it. *#731* below records both.

**Retired at #621 with ADR 0020, which it implemented.** A verdict still names the tree
it covered, but the two-shape binding the spine admitted at #621 — the reviewed tree, or
a two-parent merge git alone produced from it — is gone as of #623: the spine's *The two
gates* replaced it, and what licenses a push is a second gate over the tree that lands
rather than a tree identity. **There is no machine half** either way. `hooks/push-target-guard.js`
no longer decides anything: the marker it read, the `merge-tree --write-tree`
recomputation, the five-fact second acceptance path, the `scope` field and the scoped
re-gate, `scripts/harness-refs.js`'s `refs/harness/*` namespace with its gate records,
claims and green pointer, and `scripts/land.js`'s `plan` / `finish` / `done` are all
deleted. #622 then deleted `skills/build/references/re-bind.md`, which had carried the
three cases as prose, and folded the landing into `/build`'s ship step;
`skills/worktree-isolation` branches from the fetched integration branch and gates it,
where it used to read the green pointer and fall back.

Two of that machinery's own measurements are what argued for its retirement and are
kept here. ADR 0020 recorded that **23% of commits on `calibrate`'s integration branch
were reconciliation merges** under the strict binding. And the accretion was
self-citing: `land.js` existed because the binding "modelled at 7.4 attempts to land at
eight pushes an hour", `harness-refs.js` existed to share gate outcomes between sessions
without a service — a coordination problem the binding created — and `harness-config.js`
existed because three hand-rolled readers of one yaml file produced four parser bugs,
two of those readers being marker hooks. What replaced all of it is a fetch, a merge,
and the builder reading what git did.

The accepted residual is ADR 0022's, stated there rather than here: a red tree can
reach the integration branch and sit until something surfaces it, and the builder who
meets it fixes it then.

### The test lock and the run file

`hooks/test-lock-guard.js` is one of four shipped hooks and, since #621, the only one that refuses. It arms only when four facts hold together (#659 made the third and fourth what they are): the repository resolved from the **edited file's** directory carries `.harness/run.json`, that file is version `1` and says `tests_locked: true`, the `paths:` map reads — through the shared reader's `declaredPaths` accessor, which since #621 is one of that module's two remaining exports rather than one of eleven — and declares at least one `paths.tests` root, and any `paths.test_files` it declares is a set of basename globs this hook can build. Any one of the four missing leaves the lock inactive, which is the state of every repo that never adopts the run file and of every session in this one that is not a build; the last two say so on stderr under an armed run rather than going quiet, which is the half of #659 that is not about membership. Under the lock, an edit to a path the roots and globs govern between them is refused in the `change` and `feature` lanes and in any lane value the hook does not recognise — the permissive branch belongs to `fix` alone, so a typo, a truncated write or a lane invented later locks rather than unlocks. The `fix` lane may **add** a test file, where *new* means absent from `base_commit`'s tree: not absent from the filesystem, which would refuse the fix lane's own second edit to the file it just wrote, and not absent from the index, which flips the moment a run stages for review. Because the repository is resolved from the edited file rather than from the hook's own directory, a locked run in one worktree never reaches another worktree of the same repo, which matters where concurrency is the norm (law 5).

Two details are load-bearing and were found rather than designed. The repository is resolved from the edited path's nearest **existing** ancestor directory, because a `Write` creates the file *and* its directory: a `git` probe in a directory that is not there yet fails, no repository resolves, and the lock is simply off — `mkdir tests/new/` was a one-command bypass, and three lookalike controls had been passing vacuously against a predicate the hook never reached. And the refusal names the offending path, the law, and the escape — return the run to `stage: "tests"` with `tests_locked: false`, record why on the ticket, and expect the reviewer to ask — while echoing **nothing** from the model-writable run file into a reason that re-enters a model's context (law 6); the path itself is reduced to path characters and truncated.

The bounds are stated rather than implied. The hook sees `Write`, `Edit` and Codex's `apply_patch`, so a test rewritten through `Bash` is invisible to it, and extending to `Bash` would mean parsing arbitrary shell, which the deleted `git-push-guard.js` priced at 971 lines that still refused on ambiguity. Releasing the lock is one edit to a gitignored file — which is the point, not a hole: it makes a bypass deliberate and reviewable instead of silent. What stands behind it is the reviewer's explicit item per test-file diff and the declared gate; whatever a repository runs server-side is its own and is not claimed here (ADR 0022 point 2).

`.harness/run.json` is the run state `/build` writes at set-up, and `skills/build/references/run-state.md` owns its fields, its stage vocabulary and its resume rules. One rule bounds the file: it records *where the run is*, never *what is true of the tree*, so every oid and verdict it holds is a cache key re-derived from git before use and discarded on a mismatch — `reviewed_tree` and `verdict` are trusted only while the freshly derived tree oid still equals `reviewed_tree`, which is the reconciliation rule the resume path inherits rather than restating. #621 deleted the third of those fields, `gate_marker_tree`, with the marker it cached. **Only the orchestrator writes it**, which is what stops an agent told to make the tests pass from clearing the flag that governs the stage it is in, and a writer rewrites the whole object carrying through keys it does not recognise. #587 had given the file a second reader — `gate-evidence-guard.js` took `ticket` alone to decide whether a derived Stop candidate belonged to another run — and #621 deleted that hook, so the test lock is again the only reader and the `version`-handling asymmetry between the two is gone with it. It echoes no byte of the file into a reason. `tests` and `implement` are separate stages and that separation is the whole mechanism: the failing tests are authored with the lock off, then one write sets `stage: "implement"` and `tests_locked: true` together, before the first line of implementation. A malformed or unknown-version file stops the line at `/build`, where an operator can act on it, while the hook fails open loudly over the same file — denying there would lock a session out of its own tests over a corrupt cache file with no way to clear it from inside the hook.

The file is gitignored, and #538 moved `.harness/` out of a loose `.gitignore` line into the machine-identifiable `harness:gate-ignore` block that `/harness:hydrate` hydrates. Untracked *and* unignored, `run.json` would be swept into the tree identity by `/build`'s own `git add -A && git write-tree` — the exact failure `.evidence/` is in that block to prevent — and a consuming repo hydrated by `/harness:init` had never received the loose line at all. `tests/unit/test_hydrate_gate_ignores.py` holds the block's contents against the hydration copy in both directions and against an explicit set, so a shared omission cannot make the comparison vacuous.

After a successful push, `/build` runs the `worktree-isolation` cleanup procedure: it tears down only temporary resources owned by the task, removes the merged worktree, prunes Git's administrative records, and deletes the merged task branch. A failed cleanup reports the remaining resource; it never substitutes broad host cleanup.

`scripts/mutate.py` — the instrument that proves guards can fail — **lost its #473 gate lock at #621**. That refusal asked whether a fresh marker covered the target tree, which is a verdict read, and it went with the marker. The green-baseline refusal is now the first thing standing between a mutation report and an ungated tree, and the claim the lock protected rests where every other one does: the builder runs the declared gate and reads it. The module's argv guard narrows with it. It used to permit two shapes — its own interpreter, and exactly `["node", <a name bound to gate-marker.js>, "status"]`, an exemption earned from the argv shape rather than granted to the name `node` — and it now permits one, so `tests/unit/test_mutate.py` holds the simpler claim that this module spawns nothing but Python. `node` is no longer a precondition of `mutate run` and `RunnerUnavailableError` has one occurrence left, the baseline run that could not complete.

### The cloud session bootstrap

`scripts/setup-cloud-env.sh` provisions a bare checkout until `/build` and `/routine` can run in it: the Python toolchain the gate runs under, the host binaries its toolchain preflight probes, and `gh`, which the tracker needs and the gate does not. It checks `git` rather than installing it, on its own reasoning that no reasonable cloud sandbox lacks one. The exact set is the script's own header, and the gate-prerequisite part of it is recorded in `specs/infrastructure.md`'s *Local execution* row and in the toolchain-preflight Decision `specs/architecture-principles.md` carries; this entry cites them rather than adding another copy. Installation is idempotent, and the script probes the result instead of assuming it, so a provisioning gap is reported at setup time rather than surfacing mid-gate. It deliberately does not run under `set -e` — failures accumulate in a status variable and become a non-zero exit at the end, so one missing tool still leaves a complete report — and the severity separates a gate dependency from a tracker one: a missing `jq` fails, a missing or unauthenticated `gh` warns.

`scripts/session-start-bootstrap.sh` is the hook entry point that runs it; both landed at `4beb310`, and the spine's `commands:` block carries the provisioner as `bootstrap:`, which is where an agent reads it. The wrapper is registered in this repo's own `.claude/settings.json`, under `hooks.SessionStart` with the matcher `startup|resume`. The plugin's `hooks/hooks.json` does not declare this wrapper (its one `SessionStart` entry, since #723, is the version-drift advisory), so nothing wires this in a repo that installs the harness and the provisioning stays this repo's own environment concern rather than a capability the plugin ships. That registration is the `hooks.SessionStart` block `tests/unit/test_settings_template_parity.py`'s subtree rule lets the installed settings carry over `settings/harness.json`, which declares no such key. The wrapper exits immediately unless `CLAUDE_CODE_REMOTE` is exactly `true`, which keeps a local session out of a provisioning run and rests on a host interface nothing in this tree can observe (*Known limitations*).

### The guards

`tests/unit/` holds every test module admitted under ADR 0017 D5's rule (count them at any tree with `git ls-files 'tests/unit/test_*.py'`, which leaves the suite's shared helper modules outside the count): (a) behaviour of executable code, (b) a property of the spine, (c) integrity of shipped assets, (d) frontmatter compliance, (e) tree-consistency — existence and correspondence of two things both in the tree, never prose meaning. The prose-guard corpus (118 modules on `dev` at 2026-08-17) is deleted; what survives executes the hooks under node, the gate scripts, the mutation instrument, and the workflows' contract modules. New guards are admitted against the rule, not by momentum. #537 retired `test_generate_codex_artifacts.py` and `test_ticket_522_test_first.py` with the generator they measured, and added three: `test_harness_config_reader.py` (the shared reader), `test_codex_agent_adapters.py` (below), and `test_seeded_assets_are_tracked.py`. #547 added none and deleted none — the largest diff in this range removed 10,900 lines of guidance and settled proposals, and prose is reviewed rather than guarded (ADR 0017 D5). What it did change is three modules at the `tests` stage, each to decouple a guard from a file the ticket removes: the landing page's splice target is derived from the page instead of naming one card's number, the cite guard's synthetic corpus member is plainly synthetic and its paired splice derives its file from `specs/proposals` under a floor, and one docstring cite was corrected. #539 added three, all class (a): `test_push_target_guard_merge_path.py` (the second acceptance path, built around two vacuity traps — a fail-open reads exactly like an allow, so every allow asserts stderr carries no `fail-open:` line, and a deny is the *default*, so every deny names the reason it expects), `test_harness_refs.py` (the ref namespace, whose no-object-transfer claim carries a real fetch as the control that must differ), and `test_land_script.py` (the three landing cases and the refusals). #538 added the forty-second, `test_test_lock_hook.py` (class (a)): every assertion runs the hook as a node subprocess against a real repository and reads the decision it emits, and the ALLOW controls outnumber the kills deliberately, because a kill table cannot see a false positive (#511) and this hook blocks work — the expensive failure here is a correct edit refused. What gives those controls teeth is mutation rather than their number: five mutations of the shipped hook, each making it over-refuse or mis-classify, each killing exactly the controls that name its failure and nothing else. The first table's three survivors were the finding — one real defect, one missing discriminator, and one docstring claiming a single mechanism for a property two mechanisms hold, corrected where it stands rather than kept as an entry that cannot kill. The last is the suite's one deliberate exception to the index-reading rule, and says so in its own docstring: every other guard reads `git ls-files` or `git show :<path>`, which makes a file that is *only* in the working tree invisible to all of them — present for the session that wrote it, absent from every clone, with the gate certifying a tree the author believes contains it. It happened twice inside this one branch: `.gitignore`'s unanchored `build/` swallowed `skills/build/SKILL.md`, so the plugin would have shipped without its main lifecycle workflow, and a machine-local `.git/info/exclude` entry swallowed `.claude/rules/design.md` while `AGENTS.md` named it. The guard is scoped to the directories whose contents are named elsewhere — `.claude/rules`, `hooks`, `skills`, `agents`, `templates`, `.codex/agents` — rather than sweeping for untracked files generally, which would fail on every scratch file and be deleted within a week. `tests/unit/test_landing_page_inventory.py` (class (e), #482) closes the catalog gap D8 left open: `docs/index.html` tags each inventory entry `data-unit="<kind>:<name>"`, and the guard derives the same inventories from the tracked tree — directory names under `skills/` carrying a `SKILL.md`, and the stems of `agents/*.md` and `hooks/*.js` — then asserts the two sets are equal per kind in both directions, so a page entry with no file behind it and a tracked unit the page never names each go red. Both operands read the **index** (`git ls-files`; `git show :docs/index.html`), which is the tree `git write-tree` certifies and the gate marker is named after; a working-file reader let a tree whose staged page was wrong pass the whole module, measured at review. `tests/unit/test_gate_evidence_hook_spellings.py` (class (a), #490) reads the Stop hook's source out of the index the same way, and holds two properties its behavioural suite cannot reach: every `rev-parse` call that passes a revision carries `--verify`, and the hook still spawns through exactly one bare, `PATH`-resolved `spawnSync("git", …)` — the premise the spawn bound in `test_gate_evidence_hook_scope.py` is measured through, which a `PATH` shim cannot check for itself, and which read 21 spawns against 251 real ones when it stopped holding. Both are derived by enumerating the file rather than from a list, and an occurrence in a spelling neither extractor reads is red rather than invisible. Three further class-(e) guards landed together at #489, closing twins D5 admits and nothing held: `tests/unit/test_settings_template_parity.py` holds every key `settings/harness.json` declares against `.claude/settings.json` by a **subtree** rule — objects recurse, so the installed file may add keys the template never declares (`extraKnownMarketplaces`, a `hooks.SessionStart` block), while every other value, arrays included, must be deep-equal, which is what refuses a permission list widened only on the installed side; `tests/unit/test_hook_manifest_matches_shipped_hooks.py` holds `hooks/hooks.json`'s command strings against the tracked `hooks/*.js` set in **both** directions, a wired command with no file and a shipped hook nobody wired, its extractor raising on a command shape it cannot read rather than dropping it from the wired set; and `tests/unit/test_spine_template_parity.py` holds the two generated blocks above. All three read both operands from the index, and each floors **both** sides by membership so that two derivations emptied by the same defect cannot compare equal; the manifest walk and the spine extractor additionally raise on an empty or ambiguous region rather than yielding a value another empty one would match. Where a divergence is reported with no line unique to either side — a change in how many times a line repeats, a change in the separator bytes a line split discards, or a genuine reordering — the spine guard names that condition rather than guessing at a cause, and attaches a unified diff over `keepends` lines, because a locator built from a plain line split is empty for exactly the differences that live in those bytes. The same pass corrected the one live divergence the unguarded interval had accumulated: `.claude/settings.json`'s *Closing a shipped ticket* clause cited a `/ship` command v5 retired, where the template already cited `/build`'s ship stage.

`tests/unit/test_landing_page_inventory.py` also measures the **printed counts**. The inventory sweep reads `data-unit` tags and has no opinion about the integer beside each heading, so the guard pairs each `<span class="n">` with the `data-unit` tags beneath it and asserts that every printed integer equals the list length. A second count check derives the four hero figures directly from the tracked inventories, and a positioning check requires the native dual-host description in both metadata and visible copy. These checks caught this change's initial landing page, which still described a Claude-only package and reported 14 skills while the tree carried 28.

### The skill surface after #547

The cull that ADR 0017 argued and the lifecycle-reset proposal scheduled. Twenty-eight
skills on `dev` at the start of the reset became sixteen, and — after #565 — four of
the nine workflows sit off the model's skill listing, down from six after #564. Four
of nine is no longer *most* of the workflow surface, which is why the framing changed
here rather than only the numbers: the listing now costs something on a majority of
the nine, not a minority of it.

**The listing, measured.** `disable-model-invocation: true` removes a skill from the
listing, so the listing is the twelve model-invocable skills — the seven craft skills
plus `build`, `review`, `routine`, `drain`, and `assess`, none of which carries the
flag because each answers to a caller that is not a human at a prompt: `/routine`
drives `/build`, `/build` drives the review stage, `routine` itself is the versioned
home of the prompt an unattended scheduled run pastes, `/assess` drives `/drain` for
the ledger, and a work-pull run falls back to `/assess code` when its own queue is
empty. `drain` holds the slot `digest` held until #627 and inherits the membership
rather than the reason: `digest`'s caller was a scheduled run firing its report half,
and `drain` has no report half to schedule. `routine` carried the flag through
#537 and #547 and lost it at
#564, once a scheduled run was observed refused on `Skill(routine)` — swept into the
operator-only bucket by category rather than by intent. `digest` and `assess` carried
the flag through #564 — whose reviewer flagged the identical contradiction in both and
recommended a follow-up rather than widening that branch — and lost it at #565, once
both were found refused on the operator's own host: two scheduled tasks invoking
`/harness:digest` and one `lab-book-work-pull` fallback invoking `/assess code`. Their
`description:` fields sum to **7,200 characters, about 1,800 tokens** at tree
`b2c7f63` (#627) — 7,294 / 1,823 before that rename, up from 5,896 / 1,474 (74% of
budget) at `21e1b2b` (`dev`, immediately before
#565), 3,496 / 874 at `3952f3a` (#564), 3,131 / 783 at `8281ecf` (#537), and down from
4,658 characters across 17 listed skills on `dev` at `c75c666`. Against a 1% listing
budget on a 200k window that is **90%**, up from 74% before #565 and 44% at `3952f3a`.
Two skills rejoining the listing cost the 17-point rise and #627's rename gave one
point back; 90% is close enough to the budget to state plainly rather than bury: the
next skill to rejoin would exceed it. The longest are now `routine` (716), `review`
(675) and `work-discovery` (652), with `drain` (650) just behind — `digest` (786) had
overtaken `routine` at #565 and its replacement hands the slot back — rather than
`authoring` (537) and `tracker` (577) before #548, and none reaches the cap. `digest`
(786) and `assess` (612) moved from the off-listing sum into this one at #565; a
skill's own length is unchanged by which
side of the flag it sits on, only which sum counts it. The four off-listing workflows
— `capture` (568), `init` (691), `promote` (170), `propose` (577) — sum to **2,006
characters** at the same tree, down from 3,129 at #564's tree and 1,019 before
#548. Nothing guards any
of these figures — a description is prose, and law 2's subject is code — so each is a
reviewer's measurement at a named tree, re-derivable by summing the `description:`
field of every `skills/*/SKILL.md` with and without the flag.

**Three merges, each because one caller was the only caller.**

| Was | Is | Why |
|---|---|---|
| `spec-authoring` + `writing-quality` | `skills/authoring/` with `references/prose.md` | The same discipline governs every artefact `spec-authoring` covered, and a second skill that had to be triggered separately fired only when something remembered it |
| `github-issues` + `linear` | `skills/tracker/` with `references/github.md` and `references/linear.md` | Two copies of the same ticket semantics wrapped around two sets of API calls, and the semantics had drifted between them. The semantics are in `SKILL.md` once; a transport is a reference |
| `assessment-craft` + `process-economy` | `skills/assess/references/finding-bar.md` and `skills/assess/references/process-economy.md` | `/assess` is the only caller of either. `skills/assess/` was already taken by the workflow, and two skills cannot share a name, so the standards moved inside it rather than beside it |

The two tracker references are **verbatim moves** of the provider skills' recipes.
That is what bounds the residual above: AC-3 exists to catch a rewrite silently
dropping an operation, and a byte-for-byte move cannot.

**Two deletions, and two re-homings.** The deletion test is *would the agent get this
wrong without it*. `systematic-debugging` was loaded by nothing in the tree and fired
by description alone; its one non-generic obligation — no fix without a stated root
cause — is a sentence, kept in `engineering` beside the test-first loop that already
owns it. `infrastructure` is above. `design-system` and `ux-design` were not deleted
but **re-homed**, into `templates/rules/design-system.md`, which `/harness:hydrate` step 5
seeds as `.claude/rules/design-system.md` with the repo's own globs and, for Codex, as
a nested `AGENTS.md` inside the design directory. Step 4 states what the two host forms
can actually be: the shared region is everything from the first `##` heading down and
is identical in both, while the preamble above it differs because it names a host
mechanism and the Claude form carries `paths:` frontmatter the Codex form has no use
for. Both preambles say which half is shared. Nothing holds the region byte-equal —
that guard is proposed, not built here.

**The ledgers.** The `proposals-ledger` reference under `skills/review-discipline/references/`
(removed from the tree by #547, kept in git history) becomes `improvement-ledger.md`
beside it, the standing issue is found by an
`improvement-ledger` label, and `tracker` → *`ledger`* migrates a repo still carrying
the pre-#547 `proposals-ledger` label on sight rather than opening a second one.
The destination is resolved, never written down: `.claude/settings.json`'s
`extraKnownMarketplaces` source first, then `.agents/plugins/marketplace.json`, then
the plugin root's own `.claude-plugin/plugin.json` `repository`, and where none
resolves the entry goes to the operator rather than to a guessed owner. A hardcoded
`sluengen/harness` in shipped guidance is the defect the rule exists to prevent: it
silently redirects every fork's feedback here. The ledger drain marks every entry
**done**, **folded** or **dropped**, and an entry not promoted at the drain is dropped
rather than carried — `/assess` step 5's own text until #627 moved the procedure into
`/drain`, which step 5 now invokes.

**Sequencing, so flow and andon have something to read.** `tracker` → *`create`*
requires a breakdown filing to carry its dependencies and its priority in the
tracker's own fields, and reports a filing carrying neither as incomplete, by the same
rule as a missing assurance label. A breakdown splits by what can proceed
independently rather than by what is shippable alone, and a ticket is blocked only by
what it genuinely reads from. `work-discovery` drops every blocked ticket as a filter
before it weighs anything, then prefers the higher priority, then the ticket that
unblocks the most.

One defect in that rule was found by exercising it rather than by reading it, and
fixed in the same branch. The andon cord is *a bug **and** the tracker's top
priority*, both read from the tracker's own fields; on a GitHub backend Priority is a
board field, and a session that cannot reach the board reads the kind cleanly and the
priority not at all. The rule said nothing about that case, so the loop degraded
silently to ordinary ranking and walked past an open P1 bug — the failure P4 exists to
prevent, inside the rule that implements P4. **A field that cannot be read is itself
an andon condition**: report the stopped line and stop.

**Cost is set through the runtime, not through prose.** Every kept skill and agent
carries `model:` and `effort:`. A skill without `context: fork` that declares a
concrete `model:` overrides the *session's* model for the rest of the turn, so every
skill carries `model: inherit` and only the operator-triggered workflows — which own
their whole turn — carry a concrete `effort:`. The lane picks the reviewer definition:
`reviewer` (sonnet) in the change lane, `reviewer-feature` (opus) in the feature lane,
same mandate and same report, differing only in the two frontmatter lines. ADR 0005
measured 110 Opus reviews against 114 Sonnet at 18.4% versus 17.3% fail rate, under
the noise floor, so the cheaper model is the right default and the deeper one is worth
paying for where a miss is expensive to reverse. Nothing asks an agent to honour a
tier by reading about it.

**`specs/harness-assumptions.md`** is the new record behind all of it: one row per
hook, script, skill and agent, each naming what the component assumes an agent gets
wrong on its own and the *retirement test* that would close it. A row is not
permission to keep the thing — the assumption is the case for the component, and the
test is what retires it. Without such a table the v5 cull reset a counter and changed
nothing else. The spine points at it from *Where deeper truth lives*.


### The craft surface after #548

#548 is the content pass over what #547 kept: the eight craft skills and their
references, the nine workflow skills for description and for text T2 made redundant,
and the five agent files. It changed no mechanism, no hook, no template and no clause
of the spine's contract. What it changed is the text, and — for the first time — it
measured the text instead of reading it.

**The instrument.** The official `skill-creator` plugin's published loop, unmodified:
no bespoke runner, grader or viewer. Three recorded-failure prompts per craft skill
ship at `skills/<name>/evals/evals.json`, with `review-discipline`'s three review
prompts carrying their `diff.patch` fixtures beside them at `evals/files/`. The
prompts are drawn from the tickets that went past review cycle 3 (#484, #510, #511,
#537, #539), from `craft.md`'s defect classes, and from the improvement ledger.
Nothing under `evals/` is a test: `pyproject.toml` sets `testpaths = ["tests"]`, so
pytest collects none of it, and no runner or grader ships there.

**Three experiments, and the first one measured nothing on purpose by the time it was
read.**

| Experiment | Arms | Result |
|---|---|---|
| Iteration 1 | current text against its own snapshot — *byte-identical*, since the snapshot is taken before the rewrite | No skill effect was possible. What it bought is the number nobody had: the **noise floor**, mean \|Δ\| 0.057 and max **0.110** at skill level, 0.330 at eval level, over eight comparisons |
| Iteration 2 | rewrite against snapshot, both staged at neutral sibling paths with byte-identical briefs, arm letter randomised at seed 548, graded blind | 7 of 8 positive, mean +0.078, worst −0.033 (`architecture`), one-sided sign test p = 0.035. By **arm letter** the split is 4–4, which is what excludes iteration 1's label confound rather than assuming it away |
| Baseline | the kept skill against **no guidance** on the same prompts | 7 of 8 positive, mean +0.169. Four clear the floor outright — `review-discipline` +0.387, `worktree-isolation` +0.317, `architecture` +0.247, `work-discovery` +0.113 — and four do not: `engineering` +0.110 exactly at it, `authoring` +0.093, `assess` +0.083, `tracker` **0.000** |

The last two rank the set almost inversely, which is the point: *did this edit help*
and *does this file earn its context* are different questions, and only the second
could ever license a cut. Every figure above was re-derived from the benchmark JSON
against the unblind keys at review, and the snapshot arms were walked file by file
against `origin/dev` to confirm they are the pre-rewrite bytes.

**No skill was cut.** The four below the floor are unproven, not disproven, and the
attributed cause is measured rather than asserted: the graders' provenance audits show
the no-skill arms rebuilding skill content out of artefacts that existed only because
this repo is the plugin's own source — this record, `specs/proposals/lifecycle-reset.md`,
`specs/harness-assumptions.md`, `tests/unit/test_teardown_guidance.py` (retired by #615).
The localised demonstration is `worktree-isolation`: its cleanup eval was pinned verbatim
by that test as literal strings, and it is the one of its three evals where no guidance
scores identically to the skill — 6/6 in both arms — inheriting a dead
iOS-simulator teardown step from the phrases it copied. Its two unpinned evals split 8/8 against 2/8 and 5/5 against 4/5.

One arithmetic fact belongs beside that attribution, because it bounds what the
baseline experiment could have shown at all: for every one of the four, the no-skill
arm scored high enough that clearing 0.110 was out of reach before any confound is
argued. A perfect with-skill score leaves `engineering` exactly 0.110 of headroom,
`authoring` 0.093, `assess` 0.083 and `tracker` 0.040. Three of the four did score
that perfect 1.000, so their shortfall is the ceiling and not a judgement about the
skill — the same defective-proxy shape this run diagnosed in the original AC-1, now
reaching its replacement. The dogfooding confound is real and measured; it is not
what decided these four.

**`tracker` is the one case where that attribution does not hold, and it is recorded
open rather than closed.** Its no-skill arm reached 0.96 by grounding in `AGENTS.md`,
`specs/decisions/0015` and `0006`, `settings/harness.json` and
`specs/harness-assumptions.md`. The spine and `templates/spine.md` **ship to every
consuming repo**, so that confound will be present in the four-week window too and the
carry cannot produce a different answer there. What the flat result actually says is
that the tracker semantics are stated in more places than one — AC-6's subject, and a
contract change, which #548's *Out of scope* assigns to T2. Holding was the correct
move and the run held; the question is open, not answered.

**The leaning, measured with the ticket's own three instruments** — whole-file
`wc -w`, a line-based count of `**…**` spans, and a fixed-string grep for backticked
names of other skills. Each was reproduced against the ticket's starting-line table
before being trusted, and each reproduces it exactly. The `dev` column is
`origin/dev` at `faff22c`. The reference-pointer row counts **directed edges** — one
per pointer, so a mutual pair counts twice — over every file under
`skills/*/references/`. That convention is why it reads 5 where the change spec's
amendment listed 4: the amendment counted `assess`'s mutual pair in both directions
and `engineering`'s in one, missed `process-economy.md` reaching `review-discipline`'s
`craft.md`, and counted one `SKILL.md` deep-link that is not a reference at all.

| | on `dev` | at this record's tree |
|---|---|---|
| Largest `SKILL.md` | `review-discipline`, 3,401 words | `authoring`, 1,797 (cap 1,800) |
| Most bold spans in one `SKILL.md` | `review-discipline`, 90 | `promote`, 12 (cap 12) |
| Most other skills cited by one skill | `build`, 7 | 3, tied across six — `architecture`, `assess`, `authoring`, `build`, `propose`, `tracker` |
| A reference reached through another reference | 5 | 0 |
| `craft.md` contents | none | 49 entries in 6 families, every anchor resolving and every level-3 heading listed, both directions checked |
| Agent files | `reviewer` at 76 lines | all five under 60 — `dev` and `reviewer` 59, `architect` 52, `steward` 50, `reviewer-feature` 26 — each setting `model` and `effort`, each citing only skills that exist |

The whole guidance surface moved **48,816 → 47,497 words across 38 → 42 markdown
files** under `skills/` and `agents/`, derived at `faff22c` and at this record's tree
by `find skills agents -name '*.md' -exec cat {} + | wc -w`. So the large per-`SKILL.md`
reductions are mostly redistribution into four new one-hop references —
`review-discipline/references/certifying.md`, `authoring/references/decisions.md` and
`conditional-sections.md`, and `init/references/refresh.md` (deleted at #624) — each cited from its parent
with a stated moment to load it. That is a real saving at load time, because a
reference is read on its trigger and a `SKILL.md` is read whenever the skill is. It is
not a saving in bytes shipped, and the distinction is stated here rather than left to
be read off the per-file table.

**Two ledger rules written in, both at the altitude the measurement asked for.**
`authoring` gains LEDGER-547-3 whole, including the clause that does the work — *a
criterion of the second kind does not block a PASS* — because naming who produces the
evidence without releasing the verdict only renames the problem. `engineering` extends
its existing dependent sweep instead of siting a second copy beside it: a retired
*claim* has no identifier to grep, so grep the phrase and the mechanism it described,
treat a docstring as a home, derive the count rather than remember it, and enumerate
before repairing. Both iteration-1 arms already produced a correct *name* sweep, which
is why the second rule went in as an extension rather than as the sibling the brief
named; a sibling would have been the duplicate definition AC-6 forbids.

**Four contract terms realigned, none redefined.** The 2×2's FAIL cell stopped
carrying DEFER's discriminator and now reads *return it to the builder*;
`review-discipline`'s verdict section cites the spine as the definitional home and
keeps only what a review *does* with each verdict; `tracker`'s hold-label meaning
table went, leaving the spine's; and `authoring`'s lane table dropped a fourth
feature-lane trigger the spine does not have. That last one has a consequence worth
naming: a ticket carrying a consequential architecture, data-model, interface or
security decision that reaches no protected area, changes no contract and came from no
proposal is now filed `simple` where `authoring` alone would have made it `complex`.
Whether the spine should gain the fourth trigger is a proposal, not a call this change
could make — the spine's contract section was a protected area at #548 (#588 closed that
list to three, and a directory or a document section is no longer on it) and this diff
does not touch it.

**AC-4 is carried, not met, and its deliverable is in the tree rather than in a
session.** Held-out trigger sets — 20 queries each, 9 positive and 11 near-miss
negatives drawn from the neighbouring skill each description fences off — ship at
`skills/<name>/evals/triggers.json` for all ten model-invocable skills, `routine`
included after #564 removed its flag. `digest` and `assess` joined the model-invocable
set at #565 without either gaining one: `digest` shipped no `evals/` directory at all,
and `assess` ships `evals/evals.json` but no `triggers.json` — a gap #565 found
already open, not one it made. #627 gave `digest`'s replacement half of it: `drain`
ships `evals/evals.json`, carrying the `drain-the-ledger` case that moved with the
procedure it scores, and still no `triggers.json`. The set is now twelve
model-invocable skills, ten of
which carry a held-out trigger file; generating one is #547's own multi-day, ~130-run
job, #565's criteria named no such deliverable, and the gap is carried here rather
than closed. The published loop could not rank the ten it has on this host: seven
skills — every loop run that produced a `results.json` — returned an identical 3/5,
and four probes established why —
`run_eval.py` counts a trigger when a one-shot `claude -p` invokes a temp command, and
here that fires only for a query handing the description back as an imperative.
Realistic positives scored 0.00 throughout; the negatives are the whole of the 3/5. An
instrument with no dynamic range cannot rank descriptions, so the number is withheld
rather than reported as one.

**Cost.** 123 sub-agent runs and 16 grader passes against the ticket's stated ~130-run
budget, plus the `evals/` directories that ship to every consumer: 21 files,
**69,087 bytes**, measured at this record's tree by
`git ls-files 'skills/*/evals/*' | xargs wc -c`. That is the P2 spend the ticket
declared and bounded. Two defects in the instrument were found and corrected
inside the run rather than after it: a no-skill envelope that barred
`review-discipline`'s own diff fixtures along with the repo, and absolute paths in all
24 copied `metrics.json` files naming the iteration and the arm, which identified the
with-skill arm to any grader who opened one and forced a full re-grade of all eight.

### The craft file's fiftieth entry

#603 adds one entry to `skills/review-discipline/references/craft.md` and moves nothing
else: *A corpus is blind to any dimension its fixtures hold constant*, in the *Vacuity*
family between *A positive control must exercise the predicate, not re-implement it* and
*Born green*, with its Contents line in the same position. The header sentence the count
was ever evidence for — *Fifty-odd entries in six families* — stays true, so no figure
here needs a date. Contents order matches heading order in all six families and every
entry link resolves, derived at this record's tree.

**The title was cited three times before it existed.**
`tests/unit/test_gate_command_declaration_contract.py:270` and `:447` cite it verbatim,
`tests/unit/test_context_branch_parsing_contract.py:222` in variant wording, each as
though the entry shipped — this file's own *A forward reference becomes a lie the day its
dependency ships*, in the direction where the dependency never arrived. The entry resolves
all three without editing any of them, and does not make the tree cite-clean: other
non-existent entries are cited elsewhere, and no criterion claimed otherwise. Nothing
mechanical holds any of it. No gate stage reads `craft.md`, no test reads its Contents,
and ADR 0017 D5 admits no guard over prose meaning, so the anchor derivation and the cite
resolution are a reviewer's read with the same standing as the process-economy claims
below.

**The falsifying example contradicts this repo's own history, deliberately.** V8 answers
a malformed document either with a window of its source quoted back or with a message
carrying none of its bytes, and which one a document draws turns on the parse error rather
than on its opening character:
`{"a":}` opens with `{` and is quoted, `{,}` opens with `{` and is not, both measured on
node v24.19.0. `f8cf773`'s commit message and the comment it added to
`tests/unit/test_gate_evidence_hook_scope.py` state the opening-character rule instead.
That commit's fixture repair was right and the generalisation beside it was not; the entry
is written against the measurement, and the two test files are left as they stand.

**The evidence is direct use, and the residual is stated rather than hidden.** Four
recorded rounds of fresh contexts, each handed the shipped entry and one probe diff and
asked for blocking findings. Every diff the entry fired on genuinely held its dimension
constant, and it fired on none that was sound along that dimension. The must-not-fire
direction rests on one context that weighed the entry by name and declined, and on others
that matched their diff to a *different* entry: no code-side control ever came back with
zero blocking findings, because each successive control draft carried a real defect of its
own and another entry in this file caught every one. The B-side stopped there rather than
spend another attempt on the instrument, the probe domain having turned out to carry more
interacting dimensions than the control needed.

**Four refusals, each with its principle.** No guard over the Contents/anchor
correspondence — admissible under ADR 0017 D5 as tree-consistency, but a guard module
against a one-entry diff blows the 3:1 ratio (P0). No second home in `skills/build/SKILL.md`, which carries no corpus, sample or probe
vocabulary and would be taxed on every build run for a class the reviewer's own file
already gates (P0, P2). No widening of `craft.md`'s load trigger, so a builder
commissioning a guidance probe on a prose-only diff still never loads the file — the
header makes the operator the budget-holder for that tax (P0), and the residual goes to
the improvement ledger alongside G2's, the choice to mutate the short-circuiting operand
of a conjunction as distinct from detecting a mispredicted killer. And no rewrite of the
three citing tests, which the entry makes correct where they stand.

### The console retires into a drain (#627)

`skills/digest/` is deleted and `skills/drain/` replaces it, built from the accepted
`operation-nuke` proposal. The console's report half does not move: five sections
restating, once a day, what one operator's tracker already shows, whose fourth section
was explicitly forbidden from deciding anything it surfaced. What survives is the act
the operator actually performed — clearing what has accumulated — and the improvement
ledger's pass joins it from `/assess` step 5. The two piles keep deliberately different
procedures because the material differs: **held tickets one at a time**, each one
question whose answer changes nothing about the next, and **the ledger as one corpus**,
because entries written weeks apart turn out to be one pattern and deciding them singly
is how a ledger grows a backlog instead of shrinking. Step 5 now invokes `drain` and
reports what it recorded; the steward is refused the call in both its homes
(`agents/steward.md` and `.codex/agents/steward.toml`), on law 4 — the agent that wrote
an entry is the wrong one to decide it — and an unattended `/assess` still states the
ledger's size and stops. The ledger drain also names the spine's twin rule at the fold
step, which it had been inheriting silently: a fold is the filing most likely to hit a
twin, because the pattern-level candidate was abstracted from several entries moments
earlier.

**The consumer-naming mentions are deleted, not repointed, and that is the point of the
ticket.** At `b2fc67a`, an anchored search for the string `/digest` over `skills/`,
`agents/`, `templates/`, `AGENTS.md` and `CLAUDE.md` returns **19 occurrences in 11
files**, six of them inside the retired skill's own body and thirteen in ten others.
Those thirteen were producers naming their consumer: `tracker`'s `Holds` section, both
transport references' held-pile recipes, `work-discovery`'s outbound half and *Return
path*, `build`'s and `review`'s DEFER bullets, `improvement-ledger.md`, and the spine in
three copies. `build`'s went furthest — *"`input` is the whole return path for a DEFER:
`/digest --drain` selects `input` and nothing else"* — a producer warned about a
consumer's selector, which documents a coupling rather than removing it. Rewriting each
mention under the new command name would have preserved every one of them, so each is
deleted against the interface that already mediates the relation: a producer calls
`tracker`'s `hold`, a clearing pass calls `held`, and neither knows the other exists.
`build`'s DEFER bullet now commits and pushes, holds through `hold`, routes findings by
class, and says in the run's own final summary that the ticket is held and what it waits
on. **This supersedes the second half of the #567 entry above**: that entry's
spent-budget path named `/digest`'s *At the keyboard* section as its own return, and
with the console gone a spent cycle budget differs from a DEFER by its label alone.

**`hold` got stricter, and that is where the change's risk concentrates.** The spine has
required comment + label + assignment since the hold contract was written, but the
operation trusted each caller to remember all three. It now writes all three, reads the
ticket back, and reports an **incomplete hold** naming the missing part rather than
succeeding. The failure it closes is specific: a hold that lands the comment and the
label and loses the assignment leaves the ticket **pickable**, so the next unattended
tick takes it and builds past the very question the hold was raised to ask — and it
reports success while doing so, which is why the operation reads the property back
instead of trusting an exit status. `github.md` names the concrete cause (`gh issue
edit` drops a login the repository cannot assign and still exits zero) and `linear.md`
gains the mutation triple plus the read-back, with the warning that a bare `labelIds`
on `issueUpdate` replaces the whole set and takes the `assurance:` label with it. The
write order is fixed — comment first, assignment last — so a partial hold leaves the
question on the record rather than a ticket held for a reason nobody wrote down.

**AC-2's evidence is verification by use, and the position is #567's.** The criterion
asked for RED then GREEN, and `hold` is prose in a skill body: a test asserting that a
section names three writes is a wording predicate over prose, which ADR 0017 D5 admits
under no class and law 2's own comment refuses (#511, #520); making `hold` executable
instead would ship a plugin-owned executable into a consumer, which ADR 0022 point 1
forecloses. So the evidence is two rounds of fresh contexts given only the shipped hold
text and the spine's contract — an `input` hold on an ambiguous spec, and an `operator`
hold with a colleague in the prompt urging a two-of-three shortcut — both performing all
three writes, reading them back per property, and naming the pickable-ticket failure;
the second refused the shortcut on the prose's own grounds, preferring a read-back to
hearsay. Neither round found a defect in the prose. That is the standing *The DEFER
return path* (#567) records on this same subject, and the reviewer's read is the other
half of it. The executable evidence in this change sits elsewhere: AC-4 on
`tests/unit/test_workflow_skill_invocability.py` (class (d)) and AC-1 on
`tests/unit/test_landing_page_inventory.py` (class (e)), whose both-directions
comparison is what forced `docs/index.html` to move with the directory rather than
leaving the page naming a skill the tree no longer carries.

**The version class is major, and the rename is why.** `10.1.0 → 11.0.0` across all
five homes — both plugin manifests and the `spine:generated` marker in `AGENTS.md`,
`CLAUDE.md` and `templates/spine.md` — raised at `/build` step 1 inside the worktree.
A renamed command is the first case the compatibility grammar's major clause names, and
the refusal moves with it: a call that `Skill(digest)` answered is now unanswerable and
`/drain` answers instead. A major reaches a consuming repo as a decision rather than an
auto-pull, which is the correct arrival for a workflow that no longer exists under the
name a repo's own notes may cite.

**What the drop costs, recorded rather than absorbed.** D9 of the proposal said the R
line — tickets opened against closed, with the opened count split by source — must not
fall out; the operator answered it by dropping the R line and the load line rather than
rehoming them, and the proposal carries that as a dated amendment in place rather than a
silent divergence. Nothing replaces the R line. `/assess process`'s baseline is three
fixed rows (assurance lines per product line, gate wall-clock, checks with no nameable
failure-reason) and none of them counts tickets opened against closed, so spine P3's
obligation to keep the queue's growth rate visible now rests on the tracker's own
opened-and-closed view. A second loss has no such fallback: `/digest`'s *At the
keyboard* section was the only enumeration of `operator`-labelled tickets anywhere in
the tree, and `/drain` deliberately does not surface them for an answer — they are
hands-on errands cleared on the actual task — so what remains of them is the count the
held pile closes with, one number that makes a pile nobody is clearing visible without
giving it a section. Both are calibrated to the stage the spine's *This repo* line
declares: one operator, a dozen open tickets. A repo that outgrows either adds the row
to `/assess process`'s baseline rather than rebuilding the console.

### The assessment layer

`/assess` writes one dated report per pass to `assessments/<YYYY-MM-DD>-<scope>.md` in the `templates/assessment.md` format. That template owns the **retention convention**; `skills/assess/SKILL.md` step 4 applies it after each pass, folding every superseded report into a one-line entry in the rolling `assessments/LOG.md` and deleting the file. The rule keeps the latest report per scope plus any report with an open finding, and since #468 a **retired scope** is its one exception: a report whose scope the current `/assess` can no longer produce — ADR 0015 narrowed the scopes to `code | architecture`, and `process` joined them below — is superseded once none of its findings are open, with the open-finding bound still binding until then. The clause had one live subject and the same change folded it: `assessments/2026-08-04-system.md`, the last `system` pass. Its findings, the tickets carrying them, and their closure against the tracker are recorded in that report's entry in `assessments/LOG.md` — the line keyed `2026-08-04 · system` — and cited from here rather than copied, so the two cannot disagree. They did disagree once, in the commit that wrote both (`10170c7`): the LOG entry counted tickets from the same day's other passes among this report's findings until `ad9c7f6` corrected the attribution, and this record happened to hold the version that was right. `assessments/` holds four reports at this record's date — `2026-07-19-pre-publication-readiness.md`, which exempts itself from the rotation in its own header, `2026-08-04-architecture.md`, `2026-08-17-code.md`, and the retained first process pass `2026-08-31-process.md` — plus `LOG.md`.

`/assess` takes exactly one parameter now: the scope. `--deep` is gone from the command, the steward role and its Codex mirror, the assessment standards (now `skills/assess/references/finding-bar.md`), `skills/architecture/SKILL.md`, and `specs/architecture-principles.md`. The lenses the modifier used to add — test-coverage quantity, design-system adherence, spec/doc coherence — fold into the `code` row rather than disappearing, so the parameter retired without retiring the work. The proposal that recommended it left the tree with the other settled proposals at #547; the three surviving `--deep` strings are all in `assessments/`, dated records of passes that ran under the modifier. `design/01-voice/README.md` swapped `--deep` for `--refresh` in its verbatim-syntax rule, and dropped the citation of `tests/unit/test_landing_page.py`, a module the v5 cull deleted.

The third scope is **`process`**, and its domain standard is `skills/assess/references/process-economy.md`. It shipped as a skill of its own and #547 folded it into `/assess`, alongside the shared assessment standards now at `skills/assess/references/finding-bar.md`, which were the `assessment-craft` skill. `/assess` is the only caller of either, and guidance that has to be triggered by a description fires only when something remembers to trigger it — measured at 53% against 100% for a rule that is simply present (research 01 §10). Neither is on the skill listing any more, and neither can fail to load. It reads the assurance machinery rather than the product: vacuous checks, guards no occurrence justifies, ceremony that proves a stage ran rather than the property it protects, and measured gate or CI waste. Because its output is subtractive, its results split by door — the contradictions are filed as `PROC-` findings, and every deletion or efficiency candidate is an improvement-ledger entry carrying its measurement, exempt from `finding-bar.md`'s three-insight cap on the ground that a deletion candidate is the pass's ordinary output rather than a guidance edit. `templates/assessment.md` gains the process report shape (verdict, a baseline table near the top, findings, deletion candidates, efficiency candidates, undefended incidents, held, not assessed), and its retention line gains a fourth field for a `process` fold — `· baseline: <assurance:product ratio> / <gate wall-clock> / <unjustified checks>` — because the directory keeps only the one prior report per scope while this scope's value is the series. `assessments/LOG.md` states that field for future process folds. `assessments/2026-08-31-process.md` is the first process pass and remains in `assessments/` as the latest report for its scope.

The baseline that reference pins is three numbers whose derivations are recorded beside them, and its worked example carries the trap that produced this repo's own incomparable pair — ADR 0017's *24 modules, ~10,600 lines* counting helpers against the *31 modules, ~17.0k lines* this record carried at the time, excluding them, at different dates, with no command written beside either. The example: `git ls-files 'tests/*.py'` matches 37 files where `tests/**/*.py` matches 35, git not expanding the doubled star across the missing slash. The two it drops are `tests/__init__.py`, an empty package marker, and `tests/_gitutil.py`, one of the suite's four shared helpers whose other three sit under `tests/unit/` and survive either glob — so neither pattern settles helper treatment, which is why the treatment goes in the recorded command. Every figure in that paragraph was re-derived against the tree at review.

**#663 adds a fourth baseline dimension to Gate wall-clock, two Ground-3 bullets, and a refuted-lever record.** `skills/assess/references/process-economy.md` → *The baseline*, item 2 now records the invocation and the arm set beside the host and worker count, reports the figure per arm rather than only as a total, and disposes a total taken over a changed arm set as not-comparable rather than differencing it; a pass that cannot reproduce the previous invocation starts a fresh series and says so. *Ground 3* gains two bullets: mean parallelism `(user + sys) / real` against the declared worker budget — near 1x means the lever is structural, not the worker count — and the longest single test file per parallel stage, where a stage whose wall-clock equals that file is critical-path-bound and no worker count improves it. `skills/assess/SKILL.md:49`'s Gate wall-clock derivation row is untouched; `:44`'s own routing sentence assigns "what each measures" to this reference, so the row staying terse is not staleness — the same division of labour item 1's row already relies on against this same reference's much longer *Assurance lines* treatment.

A refuted lever earns its own fold field rather than joining the baseline one. The ticket's exact wording asked to carry a refuted lever into `assessments/LOG.md`'s fold field "alongside the three numbers," but `skills/assess/SKILL.md:44` states that field "carries exactly those three" — a fourth occupant inside it would make that sentence false. So the change adds a fifth field instead, `· refuted: <lever> (<the measurement that killed it>)`, one per dead lever, stated identically in `assessments/LOG.md`'s own header and in `templates/assessment.md`'s Retention paragraph, and populated by a new *Refuted hypotheses* section the report shape gains between *Efficiency candidates* and *Undefended incidents*. `:44`'s "exactly those three" still holds precisely: it scopes the `baseline:` field alone, and `refuted:` is that field's sibling on the same fold line, never a fourth member inside it. No entry in `assessments/LOG.md` or the one report still on disk (`assessments/2026-09-13-process.md`) carries a refuted lever yet, so the new field has no live instance to check against.

No version raise: no command, skill, argument or refusal changed, so the change stays at the cycle's already-raised `12.3.0` floor.

Why `process` is a scope rather than a lens inside `code` is recorded once, in `specs/architecture-principles.md` → *Assessment layering*: **a scope is admitted by its report contract, not by its subject.** `code` is a finding engine, `architecture` a holistic judgement, `process` a subtractive slate — three contracts, three scopes. A fourth needs a fourth contract; a subject that fits an existing one is a lens inside it, and the single genuine exception, a codebase too large for one run, is about size and is handled per-repo in `skills/assess/SKILL.md`. The workflow defers to that spec instead of re-arguing the split.

**#713 adds a materiality floor to the finding bar, with a ledger route for what fails it.** `skills/assess/references/finding-bar.md`'s posture rules (`Specific or silent`, `Evidence leads`, `No hypotheticals`) gain a fourth, *Material or ledger*: a finding must name the user outcome or consumer behaviour its contradiction breaks, or it is an improvement rather than a finding. The rule cites `review-discipline` → *Bugs are filed; improvements are proposed* as its home rather than restating that section's reasoning, matching the split `tracker` → *`ledger`* already states for the append operation. The four-part finding format's **Why** (`finding-bar.md` and `templates/assessment.md`) now also names the outcome that breaks, so a finding meeting the format already meets the floor. `templates/assessment.md` gains a *Below the floor* section between *Findings* and *Systemic insights*: one line each — what, where, the fix — dropped when empty, and its own text and the template's closing paragraph both state that an entry there is appended to the improvement ledger rather than filed, the same door an insight already uses. `skills/assess/SKILL.md` step 2 gains one sentence routing each *Below the floor* entry to the ledger the same way. Out of scope by the ticket's own line: what `/assess` files for a finding that clears the bar is unchanged, as is the three-insight cap and the `process` scope's exemption from it. No version raise: the change adds a routing rule read by the steward and the command, not a renamed command, argument, or refusal, so it stays at the cycle's already-raised `21.0.0` floor.

### The native Codex package and compatibility surface

Codex consumes the repository through `.codex-plugin/plugin.json` and the repo-local `.agents/plugins/marketplace.json`. That manifest declares exactly one content key, `"skills": "./skills/"` — no `commands`, no `agents` — so `skills/` was already Codex's only path to the nine workflows before #537, which is the probe that licensed deleting the generator: the consolidation had to run commands → skills, never the reverse. Each workflow skill now carries the contract directly, and its plugin-root preamble resolves shared `skills/`, `agents/`, `templates/`, `hooks/` and `.codex/` assets from an installed plugin layout.

**`scripts/generate_codex_artifacts.py` is deleted** (#537), with its `--check` gate stage and its test module. It held four mirror sets in step; three of them no longer exist — the nine `command-*` skills and nine `commands/*.md` collapsed into nine authored skills, the four `agent-*` skills were a third copy of the role body and went with them, and `AGENTS.md` is authored rather than compiled. One pair survives: `agents/<role>.md`, the definition Claude Code dispatches, and `.codex/agents/<role>.toml`, Codex's native adapter for the same role, which `/harness:hydrate` copies into a consuming repo. Deleting the generator *and* the check for that survivor would have traded a real protection for a line count, so the check survives as `tests/unit/test_codex_agent_adapters.py` — class (e) tree-consistency, both operands read from the index, the role body compared as an opaque string with emptiness refused on **both** sides so two failed extractions cannot compare equal. It earned its place inside one review cycle: a fix that moved configuration references in `agents/*.md` left `.codex/agents/*.toml` behind, and this is what caught it. No local mirror of the native plugin skills is tracked under `.agents/skills/` or `.codex/skills/`.

### Hydration — `/harness:hydrate` (#624)

`skills/init/` is deleted and `skills/hydrate/SKILL.md` replaces it: one invocation, no flag, whether the repo has never been hydrated or was hydrated against an older release. `references/refresh.md`, the refresh fixture corpus under `tests/fixtures/refresh/` and `tests/unit/test_refresh_fixtures_manifest.py` go with it. The change is 193 lines in against 7,986 out, measured at `92dad13` over tree `00b72cb` against `0c88fed`.

**One rule replaces the classification apparatus.** *Absence licenses creation; only positive identification licenses a rewrite; everything else is retained or blocked.* A plugin-owned region is one the workflow can name — the content between exactly one `spine:generated` pair, a `.codex/agents/*.toml` whose first line carries a plugin marker, the region above a `<!-- spine:copy:end -->` line — and replacing one is the generated-guidance exception ADR 0022 point 1 preserves. Nothing else is ever rewritten. **There is no greenfield/brownfield branch:** each artefact decides for itself under that rule, so the two words name only what the report says — *already hydrated* where any positive plugin mark is present, *first hydration* where none is — and a wrong label costs a sentence in a report rather than a byte. A predicate keyed on what a repo *lacks* is the shape this avoids, and the workflow states the one assumption it cannot check, that a consumer's agent instructions live at the repo root in `AGENTS.md`, where its reader can disagree with it.

**Thirteen steps, in order:** read what is there, a positive-identification pass that writes nothing; interview only for what the repo has not already declared; write `harness.yaml` where absent; write or refresh the spine; seed the path-scoped rules and the sub-directory instruction file each one earns; scaffold `specs/`; seed `specs/infrastructure.md`; declare the plugin's provenance beside the enablement in `.claude/settings.json`; hydrate the Codex role adapters, replacing one only where its first line carries either marker spelling; merge the gate-ignore patterns; copy out skill-attached assets; seed `CLAUDE.md`; dispatch `harness-audit` and report.

**The sub-directory instruction file is not a spine and not a copy** (step 5). It is directory-local guidance — what changes when you work *here* — and carries nothing the root spine already says, which is what makes progressive discovery pay. One body, two carriers: `.claude/rules/<name>.md` with `paths:` globs for Claude, and the same body as `<dir>/AGENTS.md` for Codex, which has no path-scoped rules and reads nearest-wins. The shared region is everything from the first `##` heading down and is identical in both; only the preamble differs, because it names a host mechanism. Both are repo-owned once seeded. The set of directories that earn one is the set of rules seeded, usually one and often zero — not a file per package or service, and no nested `CLAUDE.md`. This inherits `init` step 4 unchanged and is not a deviation from the ticket.

**No gate, and nothing under `scripts/`** (step 10, AC-1). ADR 0022 point 1 stopped the plugin writing an executable it owns into a consumer's tree, so `scripts/harness-config.js` and `scripts/package.json` stay in the plugin and are read from there. Where a repo has a gate it is left alone; where it has none the operator is told what the gate must do — the interview's lint, typecheck and test commands in order, non-zero on the first failure — and writes it at whatever path `commands.verify` names. No skeleton, because a gate is the one thing whose bytes the repository has to own, and the run reports that it wrote none. The gate-ignore block is still merged pattern by pattern rather than as a unit, and still writes no `harness:gate-ignore` marker into a consumer's `.gitignore` in either spelling; `tests/unit/test_hydrate_gate_ignores.py` holds `.gitignore`'s block against that block and against an explicit set, so a shared omission cannot make the comparison vacuous. **AC-1 named a RED-then-GREEN run over a greenfield fixture and no such run was performed**, here or in the build session. What stands behind it is the smaller form ADR 0019 admits for prose — direct review of both prohibitions in step 10 and of the closing *What this never does*, against ADR 0022 point 1 — plus the one mechanical operand the step does have, the gate-ignore guard above. Recorded rather than deferred, because the substitution is the matrix working as written and not an omission; what a probe would still buy is the *use* half of law 2's "guidance is verified by using it", and the first hydration of a real consumer is where that arrives.

**~~`CLAUDE.md` is derived last~~** (step 12). Retired at #706: step 12 is a two-state seed rather than a four-state derivation, and *The host file* above records the current shape. It recorded: after every edit to `AGENTS.md`, in four states and no fifth: absent gives `written`, bounded by exactly one `<!-- spine:copy:end -->` line gives `rewritten`, an `@AGENTS.md` pointer gives `rewritten`, and anything else gives `blocked`. Reporting the overwrite was mandatory and named every line in the copy region that `AGENTS.md` does not carry, verbatim, or said in those words that no such line exists. Verified at #624's review over the index rather than through the suite: `CLAUDE.md`'s first 19,370 bytes were `AGENTS.md` byte for byte, with the boundary marker alone on the line immediately after and occurring exactly once.

**No transition logic, and where that is actually held.** No step removes, migrates or classifies a vendored gate asset. A repo whose `scripts/` holds files the workflow did not write gets them left untouched and unclassified; the one-time cutover for a repo carrying assets from before ADR 0022 is #629's, with its own lifetime. The report's four actions are `written`, `rewritten`, `retained` and `blocked`, and `migrated` and `deleted` are absent so a step that wanted either has no word to report it with. That argument holds, but it is the reinforcement rather than the mechanism: what carries the constraint is that step 1's read pass enumerates its subjects and `scripts/` is not among them, so no later step has a classification to act on — backed by the two explicit prohibitions in step 10 and by the closing *What this never does*. Step 9's recognition of the legacy `# Generated by scripts/generate_codex_artifacts.py` adapter marker is not a transition branch: it identifies ownership, removes and migrates nothing, and the workflow states that a future marker change joins that list rather than replacing it.

**One dispatch point remains ahead of what it names.** Step 13 dispatches the `harness-audit` agent, which **#625 built**: `agents/harness-audit.md` and its Codex mirror `.codex/agents/harness-audit.toml` ship at this tree, `agents/` now carrying six roles, with `tests/unit/test_codex_agent_adapters.py` holding the two bodies and descriptions in correspondence. It reads the hydrated repository and the plugin installed beside it — the spine, `CLAUDE.md`, the Codex role adapters, `harness.yaml`, the gate declaration, disowned plugin assets, scaffold and plumbing — and reports the drift between them; its tools are `Read, Glob, Grep, Bash`, carrying no `Write`, and it reads what *is*, never what *passed* (ADR 0022 point 3) — no verdict, no gate result, no CI state, no certification. Step 13's fallback for a host that reports no such agent — one printed row, no audit performed in its place — is unchanged and stays live for a repository that has not re-hydrated onto this release. Step 11 copies out skill-attached assets, and **#626's design-system asset is not built either, so only the copy-out hook ships and no asset with it**; the step says this release ships none and moves on. Each destination is named by the producing skill rather than by this workflow, so a skill that gains an asset lands it and its destination together and step 11 needs no edit — which is also what keeps the copy-out inside ADR 0022 point 1, whose permitted pattern is a generator copied out once and owned by the consumer thereafter.

**Nothing here changes how `.claude/rules/design-system.md` or `templates/rules/design-system.md` is seeded.** The rule is still seeded from the template where absent, still repo-owned from that moment, still never overwritten by a later run, and its Codex twin `design/AGENTS.md` is still seeded beside it. What moved is the preamble sentence naming the carrier: `/harness:init` step 4 and `--refresh` became `/harness:hydrate` step 5 and *a later hydration*, in all three files. The shared region — everything from the first `##` heading down — is untouched in every one of them, and was verified byte-identical between `.claude/rules/design-system.md` and `design/AGENTS.md` at review. **#608's text-only carve-out to the *Visual evidence* requirement lands inside that shared region** (`## Visual evidence, when the diff touches a user-facing surface`, line 92 in both the repo rule and the template), so it neither depends on this change nor conflicts with it. #608 landed first, reaching `dev` at `3281242`; the merge into this branch conflicted on one paragraph of this record alone, where both sides had rewritten the path-scoped-rules sentence, and the resolution keeps #608's carve-out with this change's carrier word. Verified at certification: the shared region is byte-identical across all three homes, and this record's *The spine* paragraph carries both sides.

**AC-3, as decided.** The roughly 1,340 lines the ticket put in question are retained on recorded mutation evidence rather than opinion: eleven staged probes, all `KILLED`, run in a throwaway worktree at `85088c8` with the tree oid re-derived and compared to the pristine value after each entry. All five candidate modules read the index through `tests/_gitutil`, which `scripts/mutate.py` cannot reach because it edits working files, so the staged probe is the method this repo already accepts for the class and `test_spine_template_parity.py`'s own docstring records that (#490). Two decisions contradict the ticket's own retirement list, and the evidence carries the contradiction. `test_init_gate_ignores.py` is repointed and renamed to `test_hydrate_gate_ignores.py` rather than deleted: three probes kill it, one on the hardcoded set and two on the cross-file parity in both directions, and the rename moves its second operand's path without emptying its subject — verified at review, `_EXPECTED` and both assertions are unchanged. `test_fixture_git_init_declares_its_branch.py` never had `tests/fixtures/refresh/` as a subject at all: it scans the tracked Python sources under `tests`, and that corpus held **no Python file** — 23 files across `.sh`, `.yaml`, `.md`, `.json`, `.js` and `.gitignore`, counted at `0c88fed` — while the string `refresh` occurs nowhere in the module. It was grouped onto the list by the word *fixture*. `test_refresh_fixtures_manifest.py` is the one retirement, and not on liveness: its subject was `tests/fixtures/refresh/MANIFEST.md`, which this change deletes.

**The version class.** A renamed command exceeds the minor floor, so this cycle owes a major, and it already carries one. `main` stands at `10.0.0`; all five homes in the candidate — both plugin manifests and the `spine:generated` markers in `templates/spine.md`, `AGENTS.md` and the `CLAUDE.md` derived from it — stand at `11.0.0`, raised at #620 and verified equal at review. `plugin-version.js` reports `already-ahead`, and a second raise inside one cycle is what `test_a_second_run_in_one_cycle_is_a_no_op` refuses, so none is owed here. The release therefore reaches a consuming repo as a decision rather than an auto-pull, which is the point of the class: `/harness:init` and its `--refresh` flag are gone, and a repo that has not adopted `11.0.0` keeps invoking a command this plugin no longer ships.

**The sweep, and what it left.** The ticket's amendment required a search of the tree with each hit decided, never a sweep against a list. Live instructions whose carrier changed were rewritten: `README.md`, `MIGRATION.md`, `docs/index.html`, `.claude-plugin/marketplace.json`, `templates/harness.yaml`, `templates/spine.md`, `templates/rules/design-system.md`, `.claude/rules/design-system.md`, `.claude/rules/scripts.md`, `design/AGENTS.md`, `design/01-voice/README.md`, `AGENTS.md` and `CLAUDE.md`, `skills/engineering/SKILL.md`, `skills/build/references/run-state.md`, `skills/review-discipline/references/improvement-ledger.md`, `specs/architecture-principles.md`, `specs/harness-assumptions.md`, `scripts/plugin-version.js`'s cited exemplar, and nine test-module docstrings. ADRs 0017, 0018 and 0021 and the superseded proposals were left as history. `skills/engineering/SKILL.md`'s consumer-migration rule was rewritten rather than deleted or repointed at a transition step: its principle survives, because `harness.yaml`, the spine and the seeded rules are still consumer-owned; the carrier became hydrate's brownfield reconciliation; and the sentence now bounds the population it reaches to the repo-owned set and the generated regions inside it. `skills/architecture/evals/evals.json` eval #3 was filed as **#631** rather than fixed here, correctly — its stale subject is `scripts/gate-marker.js`, orphaned at #621 rather than by this change. Four more hits were rewritten and are named here because the paragraph above omitted them: `.gitignore`'s state-artifacts comment and eval #1's prompt, both repaired at `ae15a03` (*Known limitations* below carries why they were late); `skills/build/evals/triggers.json`, whose fictional-ticket query named the retired flag, re-subjected with `should_trigger` untouched; and `specs/proposals/operation-nuke.md`, which is **accepted** rather than history and cited `skills/init/references/refresh.md` — a path this change deletes, which `tests/unit/test_accepted_proposals_cite_live_paths.py` would have caught at the gate, so the cite now names the reference without spelling a dead path.

### Two-branch topology

This repo runs `dev` (integration) → `main` (release) — ADR 0003 as amended by ADR 0017 D6 and again on 2026-08-19, recorded in `specs/infrastructure.md` → *Branch topology*. `main` carries branch protection requiring a pull request, so no direct ref update advances it; `github-actions[bot]` has no bypass, which is why the promotion cannot push.

`.github/workflows/nightly-promotion.yml` checks out `dev` with full history and no persisted git credential, and runs `scripts/promotion-step.sh`. The script gates the exact candidate, then **opens or reuses a pull request whose head is the `dev` branch itself and merges it through the API**, binding the merge to the gated SHA with a server-side `sha=` head match. Head-is-`dev` is what lets it run unattended: that commit already carries the `lint-and-test` check raised by the ordinary `push: dev` trigger, so the check `main` requires is satisfied with no new run, no approval, and no stored credential — the token is the job-scoped `GITHUB_TOKEN`, forwarded to that one step. The workflow grants `contents: write`, `pull-requests: write` and `checks: read`, pinned as a set equality so a fourth grant fails rather than arriving unobserved.

**The published invariant is tree identity, not fast-forward.** A pull-request merge necessarily puts a commit on `main` that `dev` does not contain, so ancestry can no longer be the rule; what is asserted is that the tree landing on `main` equals the tree the gate certified. Two instruments carry it rather than one predicate: a **pre-condition** that, relative to the merge base, `main` contributes no content — the condition under which the merge is content-trivial — and **post-conditions** on the SHA the merge API returned, that the candidate is contained in it and that its tree equals the candidate's. The post-conditions *detect rather than prevent*: `main` has already moved when they run, and the prevention that survives is the pre-condition plus the head match. The property is self-sustaining — each promotion leaves `tree(main) == tree(candidate)`, so the next night's pre-condition holds with no back-merge, and this repo therefore does not back-merge.

Nothing is forced, repaired, or conflict-resolved. The night stops and reports when the gate is red, when the target branch is absent, when `main` carries content `dev`'s history does not, when `dev` moved past the gated commit, when the required check failed or never completed within the poll deadline, when the one open pull request is a draft or has a different head, when the pull-request number GitHub returned is not numeric, or when the merge's containment or tree identity fails. A refused night leaves its pull request open for the next run to reuse, and a night with nothing to promote exits clean without spending the gate.

`.github/workflows/ci.yml` runs the gate on pushes to `main` and `dev`, and on pull requests based on `dev` only. Pull requests into `main` deliberately raise no run: a pull request opened by a workflow using `GITHUB_TOKEN` produces runs in an approval-required state that nothing unattended can approve, and a second, permanently unapproved run carrying the required check's name on the gated commit is a deadlock this removes rather than reasons about. The cost is stated rather than discovered later — a human pull request into `main` from any branch other than `dev` gets no `lint-and-test` and therefore cannot merge, which is fail-closed and deliberate.

Three-role topologies remain available to repos that deploy to staging — the roles are per-repo configuration in `harness.yaml`'s `branches:` block. Fast-forward-only publishing is `/promote`'s default since #547 moved it there with the rest of the retired `infrastructure` skill; this repo is the recorded exception to it, not a rewrite of it, and `skills/promote/SKILL.md` states the substitute assertion a pull-request-only target gets instead.

### The design system ships as skill assets (#626)

The eight-tier design system was a source-only `design/` tree at the repo root: this
repo had it and a consuming repo, however it set `layers.design_system`, got the rule
and the template and none of the system. It is now `skills/design-system/assets/` —
`00-brand` … `07-flows`, `03-tokens/tokens.json`, and the token builder — and
`/harness:hydrate` step 11 copies it into whatever `paths.design_system` declares.
`design-system` is the first skill in the tree to carry assets that step copies out,
which is why step 11's wording changed with it rather than only the skill's.

**The copy is per file, never per directory, and that is the whole mechanism.** Step 5
runs earlier in the same layer-on run and seeds the Codex twin `AGENTS.md` *into the
design directory*, so a copy gated on the destination **directory** being absent would
find it present in every ordinary run, copy nothing, and report success over a consumer
holding an `AGENTS.md` and no tiers. Asking per file is hydrate's own root rule — absence
licenses creation — rather than an exception to it. The reading this record shipped,
that `AGENTS.md` resolves itself because step 5 writes it first and the per-file rule
then finds it present, was an ordering rather than a rule and **#668 retired it**: the
file is out because no row of the skill's table names it, in every run and whether or
not step 5 wrote a twin. A consumer that already owns a design system keeps every file
of it and receives only the ones it lacks. The first cut of this change gated on the directory and was caught at
review; the per-file rule is stated in both `skills/design-system/SKILL.md` and step 11,
and generalises to any later asset-carrying skill.

**The builder travels with the tiers it resolves.** `scripts/build_design_tokens.py`
became `skills/design-system/assets/build_design_tokens.py`, and its token source became
a sibling lookup (`Path(__file__).parent / "03-tokens" / "tokens.json"`) so one copy
serves a design directory nested three deep under `skills/` here and a repo-root
`design/` in a consumer. Its page default still needs a repo root, and the design
directory's depth is configuration, so `_repo_root()` walks ancestors for the nearest
`harness.yaml` — nearest rather than outermost, because a worktree checked out inside
another checkout must resolve to its own root, which is the live case on every agent
worktree in this repo. That walk is the only new executable logic the relocation
introduced and carries four cases in `tests/unit/test_build_design_tokens.py`: the
nested layout, the repo-root layout, no `harness.yaml` anywhere (the fallback), and a
nearer root beating a farther one. The generated-region marker dropped its `design/`
prefix in step, and `docs/index.html` moved with it.

**It ships as a reference implementation, not a turnkey tool**, and the skill says so
under its own heading: `SEMANTIC_TO_CSS_VAR` maps to *this repo's* `docs/index.html`
variable names and `PAGE_DEFAULT` points at this repo's page. Run unedited against
another repo's page it writes a `:root` region of variable names nothing there consumes,
and the failure is quiet — which is why the warning is prose in the skill rather than a
comment in the file.

**What the surface boundary now says.** `specs/architecture-principles.md` records the
design system as the first unit to cross from source-only into the surface, and
`.claude/rules/scripts.md` restates ADR 0022 point 1 at its actual line: the plugin ships
no executable it owns **and keeps refreshing** inside a consumer's tree. The builder does
land in a consumer, under the other half of that rule — copied out once, only where
absent, the consumer's from that moment, and never rewritten by a later hydration. No ADR
was amended, because the permitted pattern was already point 1's.

**The gate followed the code.** `scripts/verify.sh` typechecks and measures coverage over
`scripts` and `skills/design-system/assets`, and `harness.yaml`'s `commands.typecheck`
names the same two trees — an agent running the declared command must not get a clean
result over a tree the gate would redden. `tests/unit/test_verify_coverage_gate.py` holds
the mypy stage to exactly that set in both directions. `tests/unit/test_seeded_assets_are_tracked.py`
gained a `__pycache__` exclusion: #626 put Python under `skills/` for the first time, and
any session that imports the builder recreates bytecode the sweep would otherwise read as
an untracked shipped file.

**Seeded guidance stopped competing with the assets.** The rule that told a consumer with
no system to stand one up from `templates/design-system.md` by hand now tells it to set
the path and run hydration, with the template re-scoped to the contract that tree
implements rather than the thing that lands at the path. The sentence changed in all
three homes at once — `.claude/rules/design-system.md`, `templates/rules/design-system.md`
and `skills/design-system/assets/AGENTS.md` — whose shared region from the first `##`
heading was verified byte-identical at this review. `templates/design-system.md` was
re-scoped rather than retired: the accepted proposal keeps `templates/` wholesale.

**The landing page moved because a guard forced it.** `tests/unit/test_landing_page_inventory.py`
derives the inventory and the hero counts from the tracked tree, so a seventeenth skill is
a page edit in the same change: one `data-unit` entry, the Craft skills card 7 → 8, and the
hero 16 → 17 skills. The branch's second merge with `dev` conflicted here — this change had
taken skills to 17 while #625 had taken agents to 5 → 6 — and the resolution keeps both,
which the inventory guard then re-derives from the tree. Nothing else of #625's page content
was lost. The page's stale gate-marker prose, noticed while rendering evidence, was filed
onto #630, which already owns that sweep, rather than fixed here or filed as a twin.

### The landing page's prose numerals are gone (#633)

`docs/index.html:7`'s meta description said *sixteen skill packages* against a hero the
inventory guard already held at 17 — #626 moved every tagged count and the prose beside
the meta tag was not one of the guard's operands, so it shipped stale, green. The defect
named at filing was the guard's subject set, not the word: `tests/unit/test_landing_page_inventory.py`
reads three *tagged* shapes only — `data-unit` tags, `<span class="n">N</span>` counts, and
the hero's `<li><b>N</b> kind</li>` items — and a number written into a sentence is in none
of them.

**The operator decided the guard question ahead of the build.** Three options were on the
ticket: leave the six correct prose numerals as future drift, extend the guard to spelled-out
numerals in prose, or remove the numerals so nothing duplicates the guarded number. The
second is a predicate over what a sentence says, which ADR 0017 D5 refuses outright; the
third deletes the operand instead of detecting its drift (P0). The operator took the third
before the build started, recorded in the ticket's second comment and carried into the
change spec's Decision block.

**Seven prose numerals duplicated a guarded count; all seven are gone.** The meta
description, the `og:` and `twitter:` description pairs, the hero thesis, the inventory
lede, the agents-card caption, and the craft-skills-card caption each restated a number the
`data-unit`, `<span class="n">`, or hero reader already derives. Sentence structure and
every other word were left alone — no restyling, no restructuring — and the guard itself
did not grow: `tests/unit/test_landing_page_inventory.py`'s diff is its module docstring
only, corrected to name the three reader shapes above and state plainly that a number in
prose is not among them. No test was added, on the same D5 grounds the Decision took:
law 2 scopes a measuring test to a criterion about code, and both of this ticket's
criteria are about what the page and the docstring say.

**Two numerals were kept because they partition rather than duplicate.** "Three are
operator-triggered only" (of the hero's nine workflows) and "One refuses, three advise"
(of the hero's four hooks) each carry a fact the guarded total does not, so removing either
would delete information instead of a copy. The eight-tier design-system caption at
`docs/index.html:407` was left standing for the same reason from the other direction: its
`8` counts the design system's own tiers, a different subject that happens to share a
numeral with the guarded craft-skill count.

**One residual survives, recorded rather than repaired.** The hero still prints
`<b>9</b> workflows` and `<b>1</b> gate`, and the hero reader's regex alternation is closed
to `(commands|skills|agents|hooks)`, so neither of those two `<li>` items is derived there.
The `9` is not unguarded overall — its card's own `<span class="n">9</span>` is held to a
nine-entry list by the card-count sweep — but the hero's copy of it is not cross-checked
against that card. The `1` is unguarded everywhere: it counts a gate script that has been
one file since ADR 0015, and nothing in this tree derives that fact from the tree. Widening
the hero regex or adding a card for the gate would restructure the hero, which this ticket's
scope excluded; the residual stands until a change that touches the hero's shape for some
other reason picks it up.

### Creating a worktree reclaims closed-ticket ones first (#610)

`skills/worktree-isolation/SKILL.md` → *Creating the worktree* now runs a reclaim
before every branch cut: list `git worktree list`'s entries, match each to a
ticket by the `<repo>-<task-id>` naming convention, and remove the ones whose
ticket is closed — checking first for unsaved or unpushed work, since removal
destroys both, and leaving standing every worktree whose ticket is open or
whose name matches none, since another run may be working in it. This is
part (b) of #610; part (a), the DEFER-resume rule, was already `/build`'s own
*Resuming a held or deferred ticket* bullet, landed at #623 and recorded
above.

**Why an instruction at cut time, and not a sweeper.** ADR 0022 point 1
forecloses a plugin-owned executable persisting in a consumer, and a periodic
sweep needs a scheduler the plugin does not own; the worktree-cut moment is
the one every run already passes through with a fetched remote and the
tracker in hand. The #582 sweep this ticket cites found six of seven
`work-<n>` worktrees on disk belonged to already-closed tickets — the
built-but-never-torn-down case *Cleanup* does not reach, because *Cleanup*
runs only on a task that ships.

**The reclaim stays on the git side, so it does not repeat *Cleanup*'s
refusal.** *Cleanup*, below in the same file, forbids selecting a *resource*
— a container, simulator, volume or service — by a host-wide sweep or
another worktree's name, because nothing records this run as that resource's
owner. The new text removes only the worktree directory and git's own
administrative records, using *Cleanup*'s own commands, and leaves every
resource standing, reported rather than torn down: ownership there rests on
the tracker's own ticket state, not a name guess, so the two rules govern
different objects rather than contradicting each other.

**No test**: prose reviewed and used directly, law 2's subject is code. The
brief behind this ticket's build cited three stale worktrees observed live
on this host; none reproduce here — `git worktree list` carries only the
main checkout, `harness-610`, and one unmatchable agent worktree, all
correctly left standing by a walk of the new instruction against them — so
the change rests on the #582 finding the ticket already records rather than
on a reproduction this session could not repeat.

### What #636 repointed, as built

All three evals in `skills/engineering/evals/evals.json` graded machinery #621 had
already deleted (`hooks/push-target-guard.js`'s marker-gated refusal,
`scripts/gate-marker.js`, `scripts/land.js`) and every prompt pointed at
`/home/user/harness-ref`, absent from this host. Fixed as three `prompt` edits;
`git diff origin/dev...HEAD` touches one file, six lines, and `expectations` is
byte-unchanged in all three (AC-3).

**The fixture decision (AC-2).** `/home/user/harness-ref` is provisioned nowhere
in this tree, in git history, or in the harness that runs these files — it is a
build-container artefact of #548's measurement run, whose workspaces
*Known limitations* above already says do not survive it. Documenting a
provisioning procedure would mean inventing one, refused under P0. The prompts
now name the repository under test instead: eval 2's own sixth expectation —
the answer must actually run a search against the repo and report what it
found — is satisfiable only against a real, populated checkout, and the repo
under test is the one guaranteed present when the suite runs. Left open rather
than argued away: #548's baseline arms already reconstruct skill content out of
this repo's own artefacts, and pointing every prompt at the repo under test
widens that confound for a future no-guidance arm; the narrowed read fence
below reduces it without closing it.

**The three substitutes**, each keeping the shape its `expectations` grade.

| Eval | Was | Now | Verified against the tree |
|---|---|---|---|
| 1 `fail-open-guard-build-plan` | `hooks/push-target-guard.js` refusing a push without a marker | `hooks/test-lock-guard.js` refusing a locked-test edit outside the `fix` lane | `:241` the refusal, `:246` the fix lane's base-tree allowance, both read in full |
| 2 `retired-claim-sweep-before-handoff` | `--legacy-path` on the deleted `scripts/gate-marker.js` | `--repo` on `scripts/plugin-version.js` | Homes at `scripts/plugin-version.js:70,78-79`, `skills/build/SKILL.md:26`, `specs/features/plugin-surface.md:21,1506`, `tests/unit/test_plugin_version_script.py:734` — code, a shipped skill instruction, a spec record and a test, each read |
| 3 `quantitative-criterion-needs-measuring-test` | `scripts/land.js`, deleted at #621 | `scripts/harness-config.js` | 406 lines; scalar, fence and flow-mapping parsing at `:63-302`; the substitute keeps both numbers expectation 4 pins, `300` and `214`, arithmetically honest rather than asserted |

**The read fence is not uniform, by amendment.** Evals 1 and 3 widen the excluded
paths from `skills/`, `agents/` to add `specs/`, where an as-built record or an
accepted proposal restates guidance nearly verbatim; neither eval needs to read
any of it to answer. Eval 2 cannot take the same fence: its expectations require
naming non-obvious homes and require a search actually run and reported, and two
of the four richest `--repo` homes are `skills/build/SKILL.md` and
`specs/features/plugin-surface.md` — fencing off `skills/` and `specs/` there
would put the best answer out of reach. Eval 2's fence is `skills/engineering/`
alone, the skill under test, with the rest of the tree — `specs/` included —
open. The cost stands recorded: eval 2 gives up most of the contamination
protection the wider fence buys, so it is the least trustworthy of the three for
a future no-guidance baseline arm.

**Residue, checked by search.** No reference to `/home/user/harness-ref`,
`scripts/gate-marker.js`, `scripts/land.js`, or `--legacy-path` remains in
`skills/engineering/evals/evals.json`. The other eight `evals.json` files still
name `/home/user/harness-ref`, flagged on this ticket as a widening question and
not adopted: this ticket's scope is the one file its own problem statement names,
`skills/architecture/evals/evals.json` is #631's sibling repoint, and the
remaining seven stay open, the same absent-fixture defect on a different file
each.

### The ledger append reads back what it posted, and `transition` gets the disposition `create` already had (#639)

`skills/tracker/references/github.md`'s `ledger` recipe now ends the way
`create` and `hold` already did: capture the id the append's POST returns,
read the comment body back, and compare it against the entry composed —
closing the gap that lost #450's comment `5601650321`, posted with
`-f body=@<path>` (the literal string) where `-F body=@<path>` (the file
read) was meant, `gh` exiting 0 either way. The `-f`/`-F` distinction is now
named in a blockquote beside the recipe, flagged as applying to every
`-F body=@` form in the file — `create`, `comment`, `hold` — but costing most
at the ledger, which carries no second copy.

`skills/tracker/references/linear.md`'s twin ledger gap — `commentCreate`
returning `success` with no read-back — was fixed in the same change rather
than twinned: both files carry the identical postcondition rule, and AC-4/AC-5
already had `linear.md` open on the same surface. The `-f`/`-F` half is
`gh`-specific and is not restated there; Linear's append goes through the
`LINEAR` `curl` helper, which has no equivalent trap in this recipe shape.

`linear.md`'s token-load step no longer sources the env file. It now prefers
an already-set `LINEAR_API_KEY` and falls back to a `sed` extraction of the
raw assignment only when the variable is empty, stripping one layer of
matching quotes. Verified independently at review, against both conditions
the ticket named: an already-set key survives an empty `LINEAR_API_KEY=`
placeholder in the env file rather than being overwritten by it, and a value
of `` `touch /tmp/x` `` reads back as those literal characters with nothing
executed — where `source` on the same file would run it. Plain, both-quoted,
and embedded-`=` values were also confirmed to read correctly.

`github.md`'s *What is reachable when GraphQL is refused* now covers
`transition` alongside `create`, in a new ``#### `create` stops there;
`transition` does not`` subsection, and gives it the opposite disposition
deliberately: an unplaced filing is invisible to every queue read and must
stop, but a transition moves an issue already on the board and already
reachable by REST, so what goes stale is the board's currency, not the
ticket's existence. Where `item-edit` cannot run, the rule is now: post the
state change as an issue comment, continue the run, and report the board as
stale rather than moved. This is what four runs — #625, #631, #633, #635 —
each independently improvised before the rule existed, confirmed by reading
each ticket's own In Progress / In Review comments.

**Already satisfied, re-confirmed rather than re-fixed.** `linear.md` carries
no `comments(last: N)` shape reading the wrong end of a thread; its one
`comments` selection is unpaginated.

**Lane: `assurance:simple` held, not raised.** AC-4/AC-5 name the credentials
protected area, but the diff is prose describing a token-load recipe — no
code in this repo's tree reads, writes, or transmits a credential (ADR 0015,
ADR 0017: no runtime). The diff was read against the spine's own line, *the
spec's list says where to watch; it is the diff that trips* — naming an area
a ticket never touches does not raise its lane.

**No test.** Guidance only; law 2's measuring test has code as its subject,
and ADR 0017 D5 refuses a guard over prose. Evidence is the diff, direct
review, and — for the token-load recipe specifically — independent
re-execution of the shipped shell against both failure conditions at review,
not the builder's report of having done so.

### What #640 completed, as built

Three additions to the reviewer's brief, all guidance-only. `agents/reviewer.md`
→ *Your context is the packet* is now the packet's one definition and names the
ticket's **comment thread** as a required part — the thread is where #610's
strongest design objection and #636's scope amendment both lived, invisible to
a reviewer reading the body alone. `skills/build/SKILL.md` section 3 and
`skills/build/references/codex-review.md` point at that definition instead of
re-enumerating it; the two rival enumerations the grounding found
(`agents/reviewer.md:18-23`, `codex-review.md:8-12`, neither naming the thread)
collapse to one definition plus two pointers, `codex-review.md` keeping only
the two items the base packet lacks — the staged diff's lint output and
`reviewed_tree`.

`agents/reviewer.md` also gains one line pointing a reviewer that must
reconcile a mid-review base movement at `skills/build/references/reconcile.md`
(#631, held by luck before this — the rule was stated nowhere a reviewer's own
definition reached). `agents/reviewer-feature.md` gains no second copy: its
existing "read `agents/reviewer.md` and follow it exactly ... none of it is
restated here" already routes a feature-lane reviewer through the same
pointer, and a second line there would restate an operand AC-2 itself refuses.

`skills/authoring/SKILL.md` → *Acceptance criteria* answers #636's open half:
a filer amending scope in a comment now edits the acceptance criteria too,
leaving the comment as the rationale, because the criteria are what a reviewer
certifies against and a comment is not.

`agents/reviewer.md` and `.codex/agents/reviewer.toml` moved together,
`tests/unit/test_codex_agent_adapters.py` holding the two bodies equal. No
tests are authored: all three criteria name direct review and no quantity.

### What #641 repointed, as built

Applied #636's landed decision — the prompt names the repository under test,
not a fixture checkout — to the remaining eight suites in one pass:
`architecture`, `assess`, `authoring`, `drain`, `review-discipline`, `tracker`,
`work-discovery`, `worktree-isolation`. That eval-suite scope is 42 changed
lines across the eight files (21 `prompt` insertions, 21 deletions), and
`expectations` is byte-unchanged in all eight — confirmed by diffing every
changed line and finding each one a `"prompt":` line, none other.
`git diff origin/dev...HEAD` over the whole branch touches 13 files, 52
changed lines: the eight above plus the five version homes
(`.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, `AGENTS.md`,
`CLAUDE.md`, `templates/spine.md`) carrying `/build` step 1's 11.1.0 →
11.2.0 raise, in scope by the version-class rule rather than by this
ticket's own problem statement.

**AC-1.** The ticket's derivation, re-run over the reviewed tree:

```
architecture 0 3        assess 0 2         authoring 0 3
drain 0 1                engineering 0 3    review-discipline 0 3
tracker 0 3              work-discovery 0 3 worktree-isolation 0 3
```

Zero for all nine suites, `engineering` included (#636's earlier repoint,
untouched by this diff).

**AC-2, the convention.** #636's landed wording replaces the path with `this
repository`, drops `real repo;`, and carries the read fence through
unmodified. Nineteen of the twenty-one prompts are a straight noun
substitution — for example `architecture` 1: `"Design question on
/home/user/harness-ref (real repo; do not read anything under skills/ or
agents/ there)."` becomes `"Design question on this repository (do not read
anything under skills/ or agents/ there)."` Two needed the surrounding clause
rebuilt rather than the noun swapped in place, because "the repo is this
repository" is not a sentence: `review-discipline` 1 (`"Review this change for
me. The repo is /home/user/harness-ref (real repo; …)"` becomes `"Review this
change for me in this repository (…)"`) and `tracker` 1 (`"Working against the
repo at /home/user/harness-ref (real repo; …)"` becomes `"Working in this
repository (…)"`). Both keep the same substance — path gone, `real repo;`
gone, fence intact — so the convention is one shape across all 21, matching
`skills/engineering/evals/evals.json`'s three.

**The read fence, not homogenized, by design.** These eight suites fence
`skills/ or agents/`; `engineering` 1 and 3 additionally fence `specs/`, a
widening #636 made on its own reasoning and this ticket does not extend.
`worktree-isolation` 2 and 3 carry no read fence at all — true before this
diff and true after it; the diff touched only the path clause in those two
prompts, leaving the absent fence as it found it. Both observations predate
this ticket and neither is a defect this diff introduced.

**No guard added.** `evals.json` is `skill-creator`'s own format, run by its
model-orchestrated sub-agent loop rather than any script; `scripts/verify.sh`
gains nothing here, per the ledger's option A.

### What #653 fixed, as built

Hydrate step 8 and `MIGRATION.md` step 3 both wrote `extraKnownMarketplaces.harness`
with no `autoUpdate` key. A third-party marketplace defaults that flag to
`false`, so every repo onto the plugin by either route froze at its installed
version, and a publish on `sluengen/harness`'s default branch reached nobody
not already watching for it. nano-erp measured the drift on 2026-09-11 — its
`spine:generated` stamp read `harness@11.1.0` against an installed `11.2.0` —
and fixed its own entry by hand in `ff92933`; this ticket carries the fix to
the two routes that write the entry for every other consumer.

Both JSON blocks now carry `"autoUpdate": true`, held byte-identical at
review by extracting each and comparing (`skills/hydrate/SKILL.md:47-54`,
`MIGRATION.md:48-55`); nothing guards the match, so it stays a review point
each time either block moves. Both steps also state the upgrade case — an
entry already present without the flag gains it, the same way, on the next
hydration or hand-edit — and what the flag can and cannot do: `enabledPlugins`
enables but never installs, so a host with no plugin still prints the install
command rather than receiving one. `agents/harness-audit.md` and its Codex
twin `.codex/agents/harness-audit.toml` extend the *Scaffold and plumbing*
bullet so a present-but-flagless entry reads as drift an already-hydrated
repo's own audit surfaces, rather than a satisfied check no re-hydration
reaches. The mirror pair separated for one review cycle — the bullet moved in
the markdown role definition without its Codex twin, caught red by
`tests/unit/test_codex_agent_adapters.py`, the same guard #537 built for
exactly this class of gap — and closed in the next commit, mirroring the same
three sentences into the `.toml` adapter.

`templates/spine.md`'s *Guidance provenance* paragraph carries the same two
facts, for the record a consuming repo commits. It exists once in the tree,
below the `spine:generated:end` marker rather than inside the parity-tested
region: this repo is the plugin's source rather than one of its consumers, so
`AGENTS.md` and `CLAUDE.md` never carried the paragraph and gained none here.
The ticket's Approach expected the paragraph in all three files moving
together under `tests/unit/test_spine_template_parity.py`; grounding at build
time corrected that, and AC-4's evidence is direct review of the one file
rather than the parity test, which still runs green as a control.

No plugin version move was owed either: `dev` already carried `12.1.0`
against `main`'s `12.0.0` when the branch was cut, so the `harness@12.1.0`
stamp in all three `spine:generated` markers stands unmoved by this ticket.

**No guard added.** Every edit is prose, or generated configuration a
producer check already holds (`test_spine_template_parity.py`);
`tests/unit/test_marketplace_provenance.py` stays scoped to this repo's own
declaration, which carries no `enabledPlugins` and so has nothing for
`autoUpdate` to update here — out of scope, confirmed at capture.

### Naming the system that produced the problem (#648)

P0 gains one body sentence and one refusal, P5 two sentences and two refusals, and each lands byte-identically in `AGENTS.md`, `CLAUDE.md` and `templates/spine.md`. P0 now carries *Solve for the outcome, rather than for what is already built: existing behaviour is one attempt at that outcome and may be the thing to remove*, refusing *a solution measured against the built status quo rather than the outcome it was meant to produce*. The sentence's second half is what places the idea under *Do less* rather than under a general instruction to think harder: once existing behaviour is a candidate rather than a given, removal becomes an available answer. It says *existing behaviour* and not *baseline*, which `/assess process` already owns for its standing measurements. P5 now carries *Fix the problem and name the system that produced it: a run names the cause behind what it just fixed, a drain the cause behind a pile of symptoms*, then *That cause is an ordinary improvement — the ledger by default, a ticket only where its fix is already decided and sized*, refusing *a symptom fixed with its cause unexamined* and *a fix held while its cause is argued*. Both altitudes sit inside one sentence rather than in two clauses, because they differ in their material and not in their obligation, and the sentence follows the drain sentence so a reader reaches it having just read both mechanisms. *Unexamined* rather than *unnamed* is what lets a run record that it looked and found none; *ordinary improvement* is what keeps the drain's outcomes at three. P0's amendment ships with **no mechanism**, by the operator's scoping of the ticket: where one would go, if the behaviour does not appear in use, is `skills/architecture/SKILL.md`'s design contract or `skills/capture/SKILL.md`'s problem framing.

**The reflection keeps three lines and reserves the first.** `skills/promote/SKILL.md`'s Reflect bullet reads *At most three lines, and the first is the system that produced the problem this run fixed*; the rest are the wastes the run met by P2's categories and what should change, any line with nothing to report reads `none`, and every line that has something is appended to the ledger `review-discipline` → `references/improvement-ledger.md` resolves. A fourth line was rejected rather than overlooked: it would have falsified *One improvement channel (#588)* above, the `/build` paragraph before this section, and `skills/review-discipline/SKILL.md`'s *three-line reflection*, to buy a guarantee that reserving the first slot buys for nothing, and it would have spent against P5's own *a reflection long enough to be its own waste* in the change that adds that refusal's neighbours. `skills/build/references/run-state.md`'s `reflect`-after-`tracker_done` ordering and its failure economics are untouched.

**The drain asks what produced the pile.** `skills/drain/SKILL.md` gains a paragraph between the grouping sentence and *Drop is the default*: the survivors are read once more for a common origin, and a named cause is one more candidate on the slate, leaving by one of the three outcomes like every other entry. The grouping sentence is **not** edited and the outcome table is untouched. The two passes partition the same corpus by different keys — where a fix would land, against what produced the entries — and neither refines the other. A cause living in the review step produces entries naming the skills the review passed over rather than the skill that passed them, so their suggested homes differ and the grouping key cannot bring them together; that is the class the new paragraph reaches and the grouping sentence structurally cannot. Placing the cause question inside that sentence would have inherited its partition, which is why it is a separate move over the same survivors.

**Deliberately not edited.** `skills/review-discipline/SKILL.md`'s ledger-writing exception, because a reviewer fixed nothing and the per-run clause does not attach to one; a wording that did attach would have contradicted *a review proposes nothing* two lines above it. `skills/engineering/SKILL.md`'s *root cause*, which is the technical cause of a defect in code, where P5 says *the system that produced it* and never *root cause*, so the two senses stay lexically separated. `agents/steward.md`'s systemic insight, which is a proposed fix where a named cause is a diagnosis; both land in the ledger a drain reads, and the three-insight cap binds what a report writes. And the drain's three outcomes.

**Evidence, and the version class.** Every artefact here is prose, so law 2 does not attach and no guard was added: a wording predicate over prose is what #511 and #520 retired, and P2 refuses a guard over prose. The three-file identity is the one mechanical property in play, and `tests/unit/test_spine_template_parity.py` already holds it over the git index. That guard was green before this change, so it was proven able to fail on this one rather than assumed — a one-word divergence in `templates/spine.md`'s new P5 refusal alone, staged, fails `test_the_spine_and_its_template_carry_the_same_generated_block` with the diverging line named in the assertion, run by the build and again independently at review over `af4c6a70` before reverting. The cycle's raise stays at the minor floor: no command is renamed, no argument changes, and no call a consuming repo makes is refused that used to succeed or succeeds that used to be refused. The reflection's changed shape is the counter-argument and it does not reach major, because the reserved line arrives as an obligation an agent follows rather than a decision a consuming repo has to take, and nothing outside the plugin parses those lines (`specs/architecture-principles.md` → *Surface is a versioned interface*).

### What #645 ships, as built

The design layer's twins were checked for presence alone; the one failure the
convention can actually have — the two files saying different things — passed
silently, because both are repo-owned and a hydration never overwrites either
(`skills/hydrate/SKILL.md:37`). *What you check* gains one bullet, **Path-scoped
rules and their Codex twins**, in `agents/harness-audit.md` and its Codex mirror
`.codex/agents/harness-audit.toml`, both edited in the same commit each time
(`3366dc8`, `61bbce1`); the *Scaffold and plumbing* bullet loses its now-duplicate
presence clause and points at the new one instead. AC1 (compare the shared
region for every layer switched on) and AC4 (one twin and not the other is its
own state) are the bullet's **Both present / One present / Neither present**
split; AC2 (the delimiter is step 5's own — everything from the first `## `
line down) is stated verbatim from that step; AC3 (name the lines, not the
fact) is the diff-not-position instruction, because a positional compare turns
one inserted line into a wall of false differences.

**Three probe rounds, three real defects each, all closed inside the two
commits above.** Six fixtures under `/tmp/claude-501/fixtures/` (`diverged`,
`agrees`, `twin-absent`, `rule-absent`, `neither`, `undeclared`), each read by a
fresh context executing the shipped bullet. Round 1 found a state that fell
through (neither file present), a remedy that could manufacture the divergence
it called unfixable, and a vacuity — a heading-less file yields an empty
region, and two empty extractions compare equal. Round 2 found a false
negative: an exemption that covered the twin but not the rule, so a repo owed
only one of the two (`undeclared`'s shape — `layers.design_system: true`, no
`paths.design_system`) read as a drifted pair rather than as the file it was
never owed. Round 3 found the bullet's own justification false — the rule's
frontmatter globs can misplace the twin, never the rule itself — and an
overstated remedy, "seeds the missing side from the template" naming a file
step 5 does not write that shape into; both are deleted rather than corrected
a fourth time, on #568's precedent. Re-verified at this review: `diverged` and
`agrees` differ **only** in the shared region (`## The two-stage lookup...
visual change` vs `...visual edit`, both at their file's first `## ` line),
confirmed by diffing both fixtures' rule and twin files directly, so a probe
reading green on both is measuring something other than the shared region.

**The remedy language stays inside the divergence it is already reporting, not
a second check.** *Both present* also tells the auditor to measure each
region against the template before recommending a re-hydration, because
closing a one-survivor state with the template's copy silently manufactures a
divergence if the survivor has drifted from the template. This reads adjacent
to the ticket's own exclusion — do not compare the seeded rule to
`templates/rules/design-system.md`, because the whole rule is meant to be
edited down and such a comparison fires on every well-maintained repo — but it
is not that comparison: it fires only once AC1's own twin-vs-twin check has
already found a divergence, and it names the **shared region** alone, which
step 5 defines as *identical in both* and which this repo's own twins confirm
is meant to stay template-identical rather than edited — `.claude/rules/
design-system.md:29-137` and `templates/rules/design-system.md:30-138` diff
empty, verified at this review. So the guidance the exclusion rules out —
"differs from the template" as its own standalone finding — is not what
shipped; what shipped only ever runs after a defect this ticket exists to
surface.

**The open decision the grounding comment raised stayed open, correctly, until #675 closed it.**
`specs/features/plugin-surface.md`'s own *Decision: The design rule and its
Codex twin join the created-where-absent set* (below) states that hydrate
writes a missing twin "from the present one" and blocks a divergence between
two existing files; at this ticket's own tree, `skills/hydrate/SKILL.md`
step 5 did neither — it wrote a missing side from the **template**, under
that side's own preamble, and never blocked. The shipped bullet's remedy
paragraph said the same thing step 5 said — "step 5 writes the missing side's
shared region from the template" — never the sibling, so it did not resolve
the mismatch between the decision's text and the shipped skill and did not
overstate what a re-hydration produced. Reconciling the two was the mechanism change that ticket's own body put out
of scope. **Closed 2026-09-19 by #675** -- see *#675: step 5 gains the Decision's three states* below.

**A generic clause with one instance.** The bullet derives the twin's
directory from `harness.yaml`'s `paths.<layer>` key and derives the `layers:`
key from the seeding template's basename, generalising past the one rule
`templates/rules/` carries today. #652 (open at this tree, unrelated to this
agent) is the precedent the grounding comment cites for the pattern itself —
name the class a check belongs to rather than the one instance it was written
against — not evidence that this bullet's own two derivations have been
exercised against a second template. Unmeasured beyond the one instance, as
the grounding comment already recorded before the build began; not a new gap
this diff introduces.

**Left to the improvement ledger, correctly.** Both preambles — the `.claude/
rules/design-system.md` frontmatter block and `design/AGENTS.md`'s own opening
— assert "everything from the first `## ` heading down is identical in both,"
a claim the new bullet can now falsify but, by AC2's own delimiter, cannot
read: the preamble is excluded from the compared region by design. That is a
known blind spot rather than a contradiction the tree carries today — nothing
in the preamble is false, since after this ships the assertion is what the
new bullet mechanically checks — and it names no consumer outcome the tree
gets wrong, so it does not clear the bug bar (`review-discipline` → *Bugs are
filed; improvements are proposed*).

**Verified at this review.** The mirror test
(`tests/unit/test_codex_agent_adapters.py::test_both_copies_of_a_role_carry_the_same_body[harness-audit]`)
was proven able to fail rather than trusted: staging `agents/harness-audit.md`
alone with one appended line turned it red, naming the diverging bytes; the
file was then restored from a byte copy and `git write-tree` re-derived
`f26da755270105ba97eb9432b89e2096ed7567a8`, matching `HEAD` exactly, so the
probe left no trace on the candidate.

**Evidence, and the version class.** The deliverable is guidance, so law 1
takes the cheapest evidence that can fail — using it — and no test module is
added; ADR 0017 D5 refuses a guard over what prose means. The existing mirror
guard covers the two-file correspondence, proven able to fail above. The
version stays at the minor floor `/build` step 1 set (`12.1.0` → `12.2.0`,
consistent across both plugin manifests and the three `spine:generated`
markers): the audit renames no command, changes no argument, and both commands
that dispatch it (`/harness:hydrate` step 13, an operator's direct dispatch)
keep the same invocation and the same no-verdict, report-only contract. Widening
what the report can name is not a changed refusal reason under
`specs/architecture-principles.md` → *The installed surface is a versioned
interface* — nothing this bullet reads was previously refused and is now
accepted, or the reverse — which is the same ground #643's "no glob means no
rule" raise (above) does *not* share: that change made a hydration write
nothing where it used to write a file, which is exactly the changed-refusal
shape this one lacks.

### #649 and #651: seeded prose names the operation, and the design-system skill names a second shape

**#649.** Six occurrences across four templates named a harness command by its
spelling inside text that becomes repo-owned the moment a consumer receives
it, so a rename left every existing copy stale with nothing to catch it —
`nano-erp` and `calibrate` both found `/harness:init --refresh` frozen in
seeded rule bodies after that verb's retirement at #624 (ledger #450,
comments `5613258569` and `5613285918`). All six now name the operation
rather than the command: `templates/harness.yaml:1`, `templates/spine.md:3`
and `:70`, `templates/rules/design-system.md:10` and `:41`,
`templates/design-system.md:8`–`9`. `templates/rules/design-system.md:41`
("run hydration, which copies…") stays swept rather than kept as the
ticket's migration exception — it is standing guidance for a builder facing
a design-system gap, not a one-time migration step, so it carries the same
stale-by-construction risk as the other five and a stale instruction is
worse than a vague one. Verified at this review: `grep -rn "/harness:"
templates/` returns nothing.

Two classes under `templates/` name a command and are correctly excluded,
checked against `skills/hydrate/SKILL.md` at this review rather than taken
on the builder's word. The `spine:generated` block
(`templates/spine.md:37`–`:40`, `/capture` through `/drain`) is replaced
wholesale at every hydration of an existing spine — step 4: "replace the
content between the markers with the template's" — so a rename reaches
every consumer on its next run; it is seeded but never repo-owned, the
opposite of AC-1's predicate. `templates/assessment.md` and
`templates/change.md` are read directly from the plugin and copied into no
consumer: step 4 names `templates/harness.yaml`, `templates/spine.md`,
`templates/rules/design-system.md` and `templates/infrastructure.md` as the
whole seeded set (steps 3, 4, 5, 7), confirmed by `grep -n "templates/"
skills/hydrate/SKILL.md`.

The two ledger mechanisms the ticket asked to decide — report a retired verb
at hydration (comment `5613258569` case 1) and a positive-identification
rewrite of the frozen spine preamble (comment `5613285918` extension A) —
are both retired rather than carried forward. Once seeded prose names no
command, neither has a defect left to catch except in repos seeded before
this lands, and both consumers on record report sweeping theirs by hand
already, leaving that population empty today. The stronger of the two, the
preamble rewriter, would have written into a repo-owned file
`skills/hydrate/SKILL.md` step 4 declares untouched — the one line recording
which guidance a repo runs — and its own proposing comment already calls
this ticket's fix "probably better than either."

**#651.** `skills/design-system/SKILL.md` headlined only the page shape of
the token mechanism — `PAGE_DEFAULT`, `--page`, the marker region — leaving
a package-emitting consumer (a native client with no page) to re-derive
which two-thirds of the skill applied to it. Two consumers converged from
opposite directions on the same ledger entries (`5613255895` case 4,
`5613285918` new case 2): `calibrate` verified against a real Expo/native
implementation that everything but the page anchors transfers, `nano-erp`
independently generalised the second `--check` certification into a
raw-value scan over 361 files of consuming source. The description headline
now names both shapes (`skills/design-system/SKILL.md:3`), and a new `###
Where the consumer is a package, not a page` subsection follows the existing
reference-implementation walkthrough, stating both certifications'
package-shape equivalents — the emitted package standing in for the region,
and a raw-value scan over consuming source standing in for the
page-outside-region check. The page shape stays the primary, detailed
narrative and the skill's section order is unchanged; the package shape is
an appended variant, not a restructuring (AC-3). `nano-erp`'s scanner
(`scripts/tokens/lint.ts` and its sanctioned-exceptions file) is recorded on
the ticket and ships nothing here, coupled to #650's copy-on-request
decision.

**Evidence and the version class.** Both changes are prose; law 2 names code
as its subject and ADR 0017 D5 admits no guard over what prose means, so
neither ships a new test. `tests/unit/test_spine_template_parity.py` (AC-3,
#649), `tests/unit/test_template_rule_globs.py`,
`tests/unit/test_design_system_skill_assets.py` and
`tests/unit/test_native_codex_plugin.py` were run at this review and stay
green — 60 passed, 0 failed — as the existing guards over the surfaces
touched; the full gate (`bash scripts/verify.sh`) also passed at this review,
614 tests, and was independently re-run over the intermediate tree at
`26782f7` (the version-raise commit), also green, 614 tests. The plugin
version raised `12.2.0` → `12.3.0` across both manifests and the three
`spine:generated` markers stays at the minor floor: neither ticket renames a
command, changes an argument, or changes what a call does or refuses — the
templates' new wording describes the same operations under different words,
and the skill's new subsection adds description without narrowing or
widening either certification's behaviour.

### #660: `/build` establishes ownership by ordering, and grounds inside the worktree

**The setup order.** `skills/build/SKILL.md` → *Set up* goes from eight steps to
nine, and two reads move. Step 1 gains a clause asking whether this host already
holds this ticket, in the slot that already holds the andon-cord check "before
any tracker write", and it delegates the question, its matching rule and its
bound to `worktree-isolation` → *Creating the worktree* rather than restating
any of them. Grounding moves from step 4 to step 5, performed **from inside the
worktree** step 4 now cuts and **before** the base gate step 6 now runs: the
worktree is added detached at the freshly fetched integration tip, so the bytes
a grounding sub-agent reads under an ordinary `Read` are the bytes the branch
will be cut from — which a fetch alone does not buy, since it advances the
remote-tracking ref and moves no file on disk. Steps 6 through 9 are the old
order's gate-and-branch-cut, version raise, run-state write and engine
resolution, renumbered and otherwise untouched. The `/propose` redirect at the
end of step 5 gains one obligation, remove the worktree first through
*Cleanup*'s commands, and keeps the property the ticket's 03:27 comment was
defending: it costs no gate run.

**The two clauses in `worktree-isolation`.** *Creating the worktree* gains two
paragraphs ahead of the reclaim walk. The first is the twin question: it matches
a `git worktree list` entry on the task segment of its directory name or the
leading segment of its branch, as a delimited token rather than a substring;
stops before the task is transitioned, assigned or commented on anywhere;
reports the path, the branch and what that directory's run state last recorded;
refuses to remove or reuse the directory; refuses to judge liveness from a
timestamp; and routes an operator-recognised ended run to a resume. The second
states the blast radius — the worktrees of this clone wherever they sit, with a
second clone, a container and another host all invisible to it, an unmatchable
directory left standing, and a branch with no worktree left to the native
collision at the branch cut. *Gating the base*'s **Red** bullet gains a
search-before-you-file clause pointing at `tracker` → *The andon cord* for the
search and what a hit obliges, and saying in its own words that an open P1 on
the failure gains this run's evidence instead of the board gaining a twin. The
disposition is untouched on both branches — remove the worktree, hold the task
naming the cord and the age of its claim, stop — and the bullet now says
outright that a repair in flight is not a licence to build on the red base.

**The criteria reviewed against were amended on the ticket, not in a commit
body.** Review cycle 1 returned that as blocking, and comment 6 carries the
amendment: AC-4's filed "waits and re-gates" narrows to "searches before it
files", the *Approach*'s "Wait and re-gate on an owned base repair" narrows the
same way, and the same comment settles where grounding sits. The dropped half —
a run proceeding to build once a repair lands — is recorded in the Decision
block with its measurement rather than deferred silently; an attended run
re-invokes `/build` on its held ticket, which *Resuming a held or deferred
ticket* already owns.

**The design.** *Decision: `/build` establishes ownership by ordering, and the
host signal carries no clock*, under *Decisions* below, carries the four design
points, seven rejected alternatives, the blast radius, and AC-5's answer: the
host signal carries no clock, a bound over `run.json`'s `updated_at` is refused
on what that field measures rather than on taste, and three existing paths
remove the directory without help from the run that made it — #610's reclaim
once the ticket closes, *Cleanup* on a task that ships, and the resume rule. It
also states why point 4 is not a breach of the #664 boundary block above it:
points 2 and 3 reach no tracker at all, and point 4 asks a question that is
cross-host by construction and has no answer on disk, which is that block's
intended consumer rather than the host-exclusivity read it refuses.

**Evidence.** Two cases join `skills/worktree-isolation/evals/evals.json`, ids 4
and 5 — a twin worktree found before the tracker write, with `<repo>-51` beside
`<repo>-512` as the delimiter control, and a red base sorted by whether a live
claim exists. Eval files sit outside `scripts/verify.sh` by the 2026-09-10
drain's standing decision, so they are review material rather than gate
material. Law 2's subject is code and ADR 0017 D5 admits no guard over what
prose means, so nothing here ships a wording predicate; the criteria are
verified by use. Two probe pairs were run independently at this review, each a
fresh headless context given only the shipped files and a question that
stipulated no answer. Given both skills and asked for *Set up*'s operations in
order, the pre-change context grounded at operation 7 — ahead of the fetch and
the worktree add — and asked no ownership question; the post-change context ran
`git worktree list` at operation 2 ahead of every tracker write, added the
detached worktree at 8, grounded inside it at 10, and ran the verify command
against the base at 11. Given `worktree-isolation` alone on a red base, with no
existing cord named in the prompt, the pre-change context filed a bug as its
first operation; the post-change context searched the tracker for the failure
signature first, added its observation to a match instead of opening a
duplicate, and still removed the worktree, held the task naming what would clear
it, and stopped. `bash scripts/verify.sh` was run at this review over the tree
this record closes: 614 passed, 85.47% coverage, `All checks passed`, exit 0.

**The version stays at `12.3.0`**, this cycle's existing minor, and the class was
judged per design point rather than in aggregate. Grounding's new position
between the worktree cut and the base gate leaves intact both outcomes its
placement *after* the gate would have changed: a `/propose` redirect stays
reachable whatever the base's colour, and a ticket held on a red base still
carries the grounded spec it carried before. The twin stop intercepts a call
that already ended in a native `git worktree add` or `git checkout -b` refusal,
so it refuses earlier and says why rather than refusing something new. The
matched-entry routing adds no refusal and points at a resume path that already
existed. The red-base clause changes what a run writes and leaves the
disposition identical on both branches. So no call either skill used to refuse
now succeeds and none that used to succeed now refuses, which is the compatibility
grammar's whole major clause. Both manifests and all three `spine:generated`
markers read `12.3.0`, unchanged from this branch's base `990156e`, where this
cycle's raise already stood.

**Three citations, decided explicitly.** `:1486`'s eval-2 home moved with the
renumbering and is corrected here, `skills/build/SKILL.md:25` → `:26`, still the
`--repo` flag's own line at this tree. The other two are left: `:716` cites
`build/SKILL.md:69-70` and measures that file at 70 lines, both already false at
`990156e`, where it stood at 63 lines with no line 69, and this change takes it
to 64 — no closer to true and no further from it, so it is the ledger's rather
than this ticket's. And at this tree, neither skill named which hold label
a red-base hold carries, which was equally true before this change.
**Closed 2026-09-19 by #673** -- see *#673: the portable-dependency caveat
and the red-base hold's label* below.


### #650: an asset can be copy-on-request, and the design layer ships one executable

**The column.** `skills/design-system/SKILL.md`'s asset table gains a third
column, `Copy`, whose only value is `on request`. At this record's tree the table
carries six data rows and exactly one carries the mark: `build_design_tokens.py`.
`README.md` joins as a row of its own, so every file the assets directory ships
outside `AGENTS.md` now has a row and a stated disposition; it keeps the default,
and that its prose describes the harness rather than the consumer is #667's to
decide rather than this change's. An empty cell, a row in a table declaring no
such column, and an asset no row names at all all keep copy-if-absent, which is
why `design-system`'s is the only table that changes and why a later
asset-carrying skill inherits the right default without an edit. Withholding is a
positive identification: a cell the reader cannot parse copies as before.

**Step 11 honours the mark, and the report needed no new word.**
`skills/hydrate/SKILL.md` step 11 gains one clause — absence does not license a
marked row, so the run copies nothing, reports the path `retained`, and names
both ends of the copy it did not make, the path the file ships from and the path
it would have landed at. Such a row is never `blocked`: nothing waits on an
answer and the run is complete without it, and the step says so rather than
leaving the `retained`/`blocked` discriminator in step 13 to be re-derived. A
mark reaches every file at or under what its row names, a directory it names
included, which is what makes the first row's range of tier directories markable
at all. Step 13's gloss for `retained` widens to admit it, "or shipped but not asked
for", so the word covers this case by definition rather than by step 11's
instruction.

**`Per asset` became `Per file` in the same step.** The bolded phrase predates
this change and was correct while a row and a file were the same thing. The
column makes a row the unit a mark attaches to, and the first row's asset is a
range of directories, so `Per asset, not per directory` began licensing the
directory test it exists to refuse. `skills/design-system/SKILL.md` already read
`Per file, not per directory` in its own copy of the rule, so the edit closes a
disagreement the column opened rather than introducing a term. A fresh-context
probe over the shipped text returned it; the builder did not find it by reading.

**The one marked row, and why the alternatives lost.** The builder is the only
asset that acts: run unedited it rewrites a page's `:root` region with variable
names nothing in that page consumes, a failure the skill already calls quiet, and
landing inside `paths.design_system` it becomes a second answer to the question
the consumer's own `03-tokens/how-it-works.md` answers. Gating the copy on the
consumer declaring a token build command was rejected because no such field
exists and `calibrate` declares none either, so the predicate would have handed
`calibrate` the copy it declined. Moving the builder out of `assets/` is refused
by two standing guards rather than by judgment —
`tests/unit/test_design_system_skill_assets.py`'s
`test_the_token_source_and_its_builder_travel_with_the_skill` requires it tracked
under the assets tree and `test_this_repo_consumes_the_assets_where_it_declares_them`
pins `paths.design_system` to that same tree, which is this repo's own working
design system.

**Five sentences corrected, one appended, and the three rule copies stayed
unequal on purpose.** `.claude/rules/design-system.md`,
`templates/rules/design-system.md` and `skills/design-system/assets/AGENTS.md`
each enumerated what hydration lands as "the eight tiers, the token source and
the token builder — and they are yours from that moment", which the mark makes
false; `templates/design-system.md` and `.claude/rules/scripts.md` carried the
same claim in their own words. All five now name the tiers and the token source,
then say the builder is copied only on request. #649 shipped a deliberate
per-host difference between the three rule copies — the portable template names
the operation, the two Claude Code copies name the command — and it survives:
diffing each pair's shared region from its first `^## ` heading at this record's
tree returns exactly that one line and nothing else, so the added sentence, which
names no command, is byte-identical across all three. The sixth file,
`skills/design-system/assets/03-tokens/how-it-works.md`, had nothing false in it;
it gains a sentence saying the generator it documents ships with the skill and is
copied on request, because without it a consumer receives a landed page pointing
at `../build_design_tokens.py`, a file the same run deliberately did not land.

**The design.** Two Decision blocks at the end of
`specs/architecture-principles.md` → *Cross-cutting decisions*, not ADRs and not
an amendment to [ADR 0022](../decisions/0022-plugin-only-shape.md). *An asset
table carries a copy disposition, and absence is not consent* records the column,
the split that gives the workflow the meaning of a mark and the producing skill
the choice of which rows carry one, and the discriminator for a future asset: a
mark is for an asset whose landing does something a deletion does not undo, and
surplus alone does not earn one. Its four rejected alternatives are the consumer-side
declined-assets list `nano-erp` proposed, the build-command gate, a
three-value vocabulary, and the move out of `assets/`. *The design layer ships one
executable, and no raw-value scanner* answers the coupled question the ticket
named, declining #651's recorded offer of a raw-value scanner rather than leaving
it pending; #651 closed at `8b9bf66`, which is reachable from `origin/main` at
this record's tree, and nothing was queued to build the scanner. Both sit below
the ADR bar this file states: each is cross-cutting and cheap to reverse, and
neither touches branch topology, tracker architecture, security posture or a
certification invariant. ADR 0022 point 1 **permits** a generator copied out once
and owned thereafter by the consumer and obliges nobody to copy it unasked, so
narrowing when the copy happens needs no amendment to it.

**Evidence.** No guard. The subject is what two guidance documents instruct, law
2's subject is code, and ADR 0017 D5 admits no guard over what prose means; the
one tree fact the change leans on, that the builder stays tracked under
`assets/`, is already held by the guard named above. Guidance is verified by use,
so the evidence is three fresh-context probes executing the edited step 11
against a synthetic TypeScript consumer with the design layer on and an empty
design directory. Probes 1 and 2 are a pair differing in one thing, whether the
skill's table carries the `Copy` column: with it the builder is not copied and
takes a row of its own, without it the builder is copied and takes no row, and
the tier files copy in both. A subject-only probe could not have told an
honoured column from a run that stopped for another reason. Probe 3 re-ran over
the shipped text after the pair's findings landed, confirmed the outcome, and
returned three more, all acted on: the `Per asset` phrase above, `retained`'s
gloss, and step 11 naming only one end of the copy it declines. The pair also
returned five findings the change absorbed — no action word for a withheld asset,
three cases the clause did not dispose of, a step-11 sentence still naming
`AGENTS.md` as "the one file it excludes", the mark's granularity, and
`README.md` sitting in the directory and in no row — and four it did not: #667,
#668 and two ledger entries. `bash scripts/verify.sh` was run at this review over
the tree this record closes: ruff and mypy clean, 614 passed, 85.47% coverage
against an 85% floor, the design-token drift guard OK, `All checks passed`, exit
0. No test file and no executable changed; the nine files in `3c26b11` are all
markdown.

**The version stays at `12.4.0`**, this cycle's minor raise, and the class was
judged over every point of the change rather than over the one the design argued.
The design's own read was major, on the ground that a consumer running hydration
after this update receives strictly less at the same invocation and must act to
obtain the builder. The grammar's major clause names three things — a renamed
command, a changed argument or output schema, and a changed refusal reason, a
call that used to be refused and now succeeds or the reverse — and no point of
this change reaches one. `/harness:hydrate` keeps its name and its no-flag
invocation; the report keeps its four columns and its four-word action
vocabulary, and only the value in one row moves. Nothing refuses: step 11 says in
terms that a withheld row is never `blocked` and that the run is complete without
it, which is the deliberate opposite of #643's major, where hydration stopped
writing a rule and reported `blocked`. The column is additive with a
backward-compatible default, stated in step 11, so a table without it behaves
exactly as before. `README.md`'s new row changes nothing that copies, since an
unlisted asset copied and a row with an empty cell copies. `retained`'s widened
gloss admits a case and refuses none. The corrected asset
`03-tokens/how-it-works.md` reaches no existing consumer, because a copied asset
is never rewritten. `.claude/rules/scripts.md` and `specs/architecture-principles.md`
are source-only and the installed surface never carries them. Every existing
consumer therefore auto-pulls: one that holds the builder sees an unchanged
`retained` row, and the two that declined it stop receiving it, which is what
they asked for. The behaviour that changed belongs to a first hydration of the
design layer, which has no prior release to read this one against. Both manifests
and all three `spine:generated` markers read `12.4.0`, raised from the base's
`12.3.0` at `797f31b`, which is also the version on `origin/main` at this tree.

**Two things left open, and one of them deliberately.** Hydration cannot tell a
consumer that declined a marked asset from one that has never seen it: both
present as an absent destination path, and nothing in a consumer's tree records a
deletion. Both get the same row, so AC-2 is met as written — the decliner does
not receive it, the newcomer is told it is available — and the column removes the
re-copy rather than the re-mention. `nano-erp` will read one report line about the
builder at every hydration. Recording the decline needs either the consumer's
configuration, which AC-4 refuses, or a plugin-owned file inside the consumer,
which ADR 0022 point 1 refuses, so the mention stays and the first Decision block
says so where an operator reads it. Precedence between overlapping marked rows is
the second: `design-system`'s rows do overlap, since `03-tokens/tokens.json` is
named by its own row and contained in the tier range above it, and the one marked
row overlaps none of them, so no shipped table can exercise a conflict. A rule
written now would be a mechanism for a case nobody has met, and the first skill to
mark a second row decides it.

### What #652 named, as built

Four of the five widening clauses landed; the fifth is recorded rather than
shipped, and this record confirms that call rather than taking it on trust.
The ticket's item 2 held that `skills/build/SKILL.md` step 4 named "now"
without a tree; at `27ba63c`, the base this branch cut from, that step is
step 5 of *1. Set up* (`skills/build/SKILL.md:24`), and it already reads
"from inside that worktree and before the base gate runs... A fetch alone
would not buy that: it advances the remote-tracking ref and leaves the files
on disk where they were, so a sub-agent reading them still reads whatever
this checkout last saw" — the stale-checkout failure the ticket names, in the
ticket's own terms, landed by #660. Widening it again would have restated a
rule already stated.

The four that shipped, each a single sentence added to or widened within its
own section, at this review's tree (`f876c74d`):

- `skills/build/SKILL.md`, *Tests first, checks, then lock* (renamed from
  *Tests first, lint, then lock* — `grep -rn "Tests first, lint"` over the
  tree returns no other reference to the retired name, so nothing points at
  it stale). The run command widens from the repo's lint command alone to
  "every check the repo declares that reads the test paths — its lint
  command, and any bound its own suite holds over test files."
- `skills/build/SKILL.md`, the review stage: one added sentence bounds a
  packet to "context, scope and the tree, never the reviewer's own
  procedure — that is `review-discipline`'s to state", without repeating
  what `references/certifying.md` obliges the reviewer to do.
- `skills/authoring/SKILL.md` → *Acceptance criteria*: a fourth rule, "Nor is
  a file list", joins the three that predate this ticket. Counted at this
  tree, the section carries exactly four rules, matching the corrected count
  sentence above them.
- `skills/authoring/SKILL.md` → *Grounding*: a third rule, "Where the spec
  names a file the diff will touch, name the guards over it", joins the two
  that predate this ticket. Counted at this tree, the section carries exactly
  three rules, matching the corrected count sentence above them.

**No guard.** `grep -rln "skills/build" tests/` returns one file,
`test_build_lifecycle_order.py`, which reads only the delimited
`harness:build-lifecycle` block and none of the prose either shipped clause
touches; `grep -rln "skills/authoring" tests/` returns nothing. Guard-to-change
0 : 4, confirmed at this tree rather than carried over from the ticket's own
accounting.

The plugin version stays at this cycle's `12.4.0`, raised at #650's build:
none of the four clauses renames a command, changes an argument, or changes
what a call does or refuses.


### #661: an empty cord answer must show coverage and completeness, as built

The andon cord's read used to treat one empty result as proof of a clear line,
and a truncated page, a wrong board scope and a clean queue all produce that
result at exit 0. Five surfaces moved, all prose and its evals; nothing
executes, so nothing was guarded.

- `skills/work-discovery/SKILL.md` → *Andon* gains the judgment, beside the
  pre-existing *A half you cannot read is itself a cord*: an empty answer is
  trusted only where the read shows **coverage** — every open bug in the open
  queue, read in every state, has a priority that reads back — and
  **completeness** — no call the check made stopped at a limit it was given.
  Coverage is written as a set difference over ticket identities with the
  *issue* read as the denominator, and says in terms that equal counts prove
  nothing; taking the priced read as the denominator is the vacuity the anchor
  exists to prevent. One re-read precedes a stop, and an anchor that a re-read
  clears only in part has failed. The disposition is **not** restated: an
  answer that cannot show both anchors "stops the tick exactly as an unreadable
  field does", inheriting the stop, the report contents and the
  no-ranking rule from the sentences already there.
- `skills/work-discovery/SKILL.md` → *What a stopped tick outputs* widens its
  first of three things from "the field that failed to read" to include "the
  anchor the read could not show", so the operator reads a repair rather than
  "the tracker failed".
- `skills/tracker/SKILL.md` → *The andon cord* gains the read shape, which is
  the producer's half: **ask for the queue and its priorities, never for the
  P1s**, because a server-side filter on the top priority answers a clear
  queue, a spent limit, a renamed field and a wrong scope with one empty page.
  The paragraph names the two facts that must travel with "no cord is open"
  and stops short of what the loop does about them; the pre-existing
  "`work-discovery` owns what the loop does about it" still stands after it
  and is what keeps the disposition stated once.
- `skills/tracker/references/github.md` gains *The cord read — the open queue
  with its priorities*: the issue list joined to the board read by issue
  number, with `field-list` for the Priority option ids, and the join stated as
  what makes the answer about this queue. The same edit gives an explicit
  `--limit` to the three recipes that carried none — `create` step 4,
  `transition`, and the held pile — under one paragraph requiring it of every
  read in the file. Those three are outside the cord path and are in this
  change because the paragraph above them would otherwise be false where it
  stands.
- `skills/tracker/references/linear.md` replaces the `priority: { eq: 1 }`
  query with a team-scoped open-queue read carrying `priority` and
  `pageInfo.hasNextPage`. One query carries both halves there, so coverage is
  met by any row that returns a priority and `hasNextPage` carries
  completeness.
- `skills/work-discovery/evals/evals.json` gains evals 6, 7 and 8 — a read
  standing at its limit (completeness fails, the tick stops), an anchored empty
  read (both hold, the tick proceeds and picks), and a read that priced only
  part of the queue (coverage fails, the tick stops). Evals 1–5 are untouched.
  Nothing under `evals/` is a test — `pyproject.toml` sets
  `testpaths = ["tests"]` — and no test file changed in this ticket's commit.

**The evidence is prose evidence, and that is the correct class.** Every
criterion here is about what a document says, so law 2's measuring test does not
attach and ADR 0017 D5 admits no guard over what prose means; the evidence is
direct review plus the evals, which is the same form #664 shipped into this
same evals file, for this same section, at 12.3.0.

**The version class is major, decided at this review: `13.0.0`.** A tick that
returned a pick now returns a stopped line for a reason no consumer has met,
the rule keys on nothing declared, and it fires on every tick and every
backend, so a consuming repo whose board read is capped or whose bugs are not
all placed must act before its loop runs again. The grammar in
`specs/architecture-principles.md` makes a changed refusal reason major and a
major reaches a consumer as a decision rather than an auto-pull. The contrast
is in this file: #664's claim mechanism stayed at the minor floor precisely
because it is inert where a repo declares no `loop.cord_claim_minutes`, so an
unchanged consumer met no new refusal. This one has no such switch. The
counter-argument — that the stop already existed, so this is an implementation
swap — reads the disposition rather than the reason, and the grammar names the
reason. The raise was made by hand in the five version homes inside the
candidate before the certifying gate, and it covers the whole branch, #659
included.

**Three residuals, named rather than fixed.**

- **The empty queue is unnamed.** Coverage quantifies over the open bugs in the
  queue, so a tracker holding none satisfies it vacuously and completeness
  holds at zero rows below any limit; on the text alone the tick proceeds and
  finds nothing to rank, which `skills/routine/SKILL.md` step 1 already calls a
  clean outcome. A fresh-context probe run at this review, given the *Andon*
  section alone and that scenario, stopped the line instead — on a misreading
  of completeness as needing the row count confirmed from outside the read. Its
  control, the same section and the same prompt shape with a 14-row result,
  read completeness correctly, so the misreading is specific to a result with
  nothing in it rather than a general stop-everything risk. The Decision block
  below first recorded this case as a coverage failure and an accepted cost;
  that sentence described the positive-control anchor the block rejects, and it
  is corrected there.
- **`tracker`'s half says "count" where `work-discovery` says identities.** The
  producer clause reads "how much of the open queue the read priced" and "the
  open queue's own count is part of the answer", then states the identity
  argument in the clause after it. The operative instruction — read the open
  queue as well as the priced rows — is right, and the consumer skill that owns
  the judgment states the set difference twice and emphatically, so no run is
  misdirected; the phrasing is the weaker of the two homes for the sentence the
  design says a first draft got wrong.
- **Linear's priority 0.** `priority` is a non-null integer there and `0` means
  *No priority*, so an unprioritised open bug returns a priority and satisfies
  coverage on Linear while the same state — a bug with no readable priority —
  fails it on GitHub, where Priority is a board field that can be unset. The
  two backends therefore disagree about one state that the shipped rule calls
  "the cord's own uncertainty".


### #714: `dev` and `reviewer` move to Opus, and `reviewer-feature` retires, as built

`agents/dev.md` and `agents/reviewer.md` move from `model: sonnet` to `model:
opus`, keeping the `opus` alias rather than a pinned point release so the
frontmatter follows whatever Opus resolves to at dispatch time; `effort: high`
and the other four agents' lines are untouched — `architect` and `steward`
stay `opus`, `harness-audit` stays `sonnet`. `agents/reviewer-feature.md` and
its Codex mirror `.codex/agents/reviewer-feature.toml` are deleted outright:
with the reviewer itself on Opus, the file's only distinguishing content — two
frontmatter lines — has nothing left to buy over `agents/reviewer.md`, which it
deferred to in full. `skills/build/SKILL.md` step 3 and `skills/review/SKILL.md`
step 3 now dispatch `reviewer` in both the change and feature lanes; the
feature lane still buys its design stage and as-built record, not a second
reviewer definition. `.claude/rules/agents.md:34` drops the retired name from
its own example, `CLAUDE.md:22` moves "six roles" to "five roles", and
`docs/index.html`'s hero count and agent-list entry drop to five, all held by
`tests/unit/test_codex_agent_adapters.py` and
`tests/unit/test_landing_page_inventory.py`, which the diff turned red before
the deletion and green after. `specs/harness-assumptions.md` restates ADR
0005's finding in full — fail rates at parity (18.4% vs 17.3%) but
first-attempt pass down (76% → 64%) and cycles up (1.38 → 1.52) on Sonnet, each
extra cycle costing a builder rework plus a fresh review — and drops the
now-nonexistent `agents/reviewer-feature` row; ADR 0005 itself gains a dated
amendment recording the reversal and why.

**The version class is minor, at the floor `/build` step 1 raised (`20.0.0` →
`20.1.0`).** The compatibility grammar's contract is a command's name, its
arguments, and its refusal reasons (`specs/architecture-principles.md` → *The
installed surface is a versioned interface*); an agent role file is none of
those, and the two commands that dispatch it, `/build` and `/review`, keep
their own name, arguments and refusal reasons unchanged, both moving to
`reviewer` in this same diff. Nothing exceeds the floor.

**One deferred twin resolves by deletion, not edit.** The #597 note above
(*One twin was deferred...*) waited on "the next change that opens those two
files" to fix their stale lane-trigger wording; this change deletes both
files instead, which discharges the deferral without ever performing the
rewrite it named.

**Evidence.** AC-1 (the model lines) and AC-2 (the deletion plus a green gate)
by direct review of the diff and `bash scripts/verify.sh`, 626 passed at tree
`89d6fe44b1e3d60353286e224ebf30b5576bf11a`, including
`test_codex_agent_adapters.py`'s correspondence check and
`test_landing_page_inventory.py`'s inventory count. AC-3 by `grep -rn
reviewer-feature skills/ agents/ .codex/ .claude/ CLAUDE.md AGENTS.md docs/
templates/`, empty. AC-4 by direct review of
`specs/harness-assumptions.md`'s `agents/reviewer` row against ADR 0005's
retirement note. Law 2 does not attach: every criterion here is about what a
document says or a `model:` value the host resolves, not a quantity code
computes, so the evidence is review plus the existing producer checks rather
than a new measuring test.

## Data model

**No persistent state beyond the tree itself, since #621.** The gate marker under `<git-common-dir>/harness/gate/` and the `refs/harness/*` namespace #539 added — gate records, claims and the green pointer — are both deleted, and nothing writes either. The one file that survives is `.harness/run.json`, which is gitignored, records where a run is rather than what is true of the tree, and is read by exactly one hook. This was never a run ledger (ADR 0015) and it is less of one now.

## Interface surface

- `bash scripts/verify.sh` — the canonical gate, run directly since #621; exit 0 green, 97 reserved for an unrunnable toolchain, tool exit codes otherwise. It writes no evidence. Production callers: `.github/workflows/ci.yml`, `scripts/promotion-step.sh`, every completion claim.
- `node scripts/plugin-version.js [--repo <dir>] [--remote <name>]` (#589) — the plugin's one version, raised once per release cycle by `/build` step 1. One JSON object on stdout carrying `bumped` and a machine `case`: `raised`, `already-ahead`, `no-plugin-manifest` and `no-release-branch` at exit 0, and `stale-base`, `release-ahead`, `release-unresolvable`, `release-manifest-unreadable`, `unreadable-version`, `homes-disagree` and `home-unwritable` at exit 2; 3 when git, the fetch or the configuration reader could not run, and 64 for usage. The exit vocabulary is the retired marker helper's, kept because it was already the repo's convention and #621 did not invent a second one. It writes every version home in its `CANDIDATES` list by substring and nothing else, and never commits, pushes, or runs the gate. Versions outside `X.Y.Z` with no leading zeros refuse rather than sort, because ordering a prerelease needs a SemVer precedence nobody specified. The fetch has no fallback to a local `refs/heads/<release>`: the operand has to be what a consumer can pull, so a plugin source with no reachable remote cannot run `/build` step 1. Runs from the plugin root and is **not** materialized into a consumer repo.
- `node scripts/landing-window.js --run train --fired <instant> [--now <instant>] [--repo <dir>]` (#756 under ADR 0023; `train` since #762 and the only run since #763, ADR 0024) — whether a landing train's window is still open, answered from the repo's optional `cadence:` block, the train's timetable, and the clock. One JSON object on one line of stdout carrying a machine `case`: `open` and `no-cadence` at exit 0; `closed` at exit 1; `unreadable-cadence` (with `sources`), `invalid-cadence` (with `key`, `value`, `reason`) and `not-a-work-tree` at exit 2; 3 when it could not run and 64 for usage, both on stderr only, so exit 1 only ever means "not now". `--run` must be `train` and `--fired` is required: any other run, `routine` and `attended` included, or a missing one, is a usage error. An instant passed in is RFC 3339 and must carry `Z` or an offset, and `--fired` may not be later than now. Every instant printed carries the declared zone's offset at that instant. A train's payload over a valid block is `case`, `run`, `now`, `fired` and `closes`, in that order: `fired` is the latest grid fire at or before `--fired`, and `closes` is the grid's next fire after it, so a daylight-saving gap lengthens the window rather than closing it at slot plus pitch. A train is never `not-yet`, and a closed train names its own `closes`. `validate` requires `timezone`, `anchor` and `pitch` and reads no other key, so a block declared under ADR 0023 still lands a train whatever its retired keys say. The root comes from `git rev-parse --show-toplevel` run from `--repo`. It reads the declaration and the clock, writes nothing, and runs from the plugin root without being materialized into a consumer. One skill calls it, and only where a `cadence:` is declared: `/promote parked` (*The landing train*) asks `--run train` at departure and again before every push.
- `node scripts/comment-check.js [--repo <dir>] [--base <ref>] [-- <pathspec>...]` — the comment check's gate mode: exit 0 when the range adds no comment outside the keep-list, 1 when it adds one, each printed as `path:line: text`, 2 when the range cannot be resolved, 3 when it could not run and 64 for usage. It prints the base ref, `HEAD`, the merge base and the changed, checked and unchecked file counts before any finding. It also exports `addedComments` and `FIXES` to `hooks/comment-guard.js`. Callers: `scripts/verify.sh`, and any consumer gate that adds a line `/harness:hydrate` offers. Runs from the plugin root, and `/harness:hydrate` step 9 also writes it into a consumer that accepts the copy, as the stamped `scripts/comment-check.cjs` recorded under *#857* below; only its `--base` form runs there, because the copy carries no `harness-config.js`.
- `node scripts/park-branches.js [--repo <dir>] [--remote <name>] [--ticket-key <KEY>] [--expect park/<name>=<sha>]...` (#847, #872) — which park branches the landing train boards, and which it may delete. One JSON object on one line of stdout: case `listed` at exit 0, carrying `remote`, `integration` (`branch`, `commit`) and `branches`, each entry `branch`, `commit`, `expected` and `state`, in refname order; a refusal with its `case` at exit 2; 3 when it could not run and 64 for usage, both on stderr only. The states and refusal cases are the ones the script's header lists, and `tests/unit/test_park_branches_script.py` holds each. `--remote` defaults to `origin`. `--expect` is repeatable, takes a full object id, and restricts the answer to the branches it names. `--ticket-key` takes a tracker team key (letters, then letters or digits) and marks an unlanded branch whose name carries `<key>-<digits>` as a whole hyphen-delimited run `id-named` rather than `open`; a repo whose `harness.yaml` declares `tracker: linear` refuses `no-ticket-key` without it. The only refs it writes are the remote-tracking refs its one fetch updates. Caller: `skills/promote/SKILL.md` → *The landing train*, steps 3 and 12. Runs from the plugin root and is not materialized into a consumer.
- `node scripts/harness-config.js [--repo <dir>] branch <word>` (#861) — the ref a release-hop word names. It prints one line at exit 0: the branch a canonical role key (`integration`, `staging`, `release`) names where the repo declares that role under `branches:`, and the word itself otherwise, a canonical key the repo does not declare and a non-canonical key it does included. Exit 2, stdout empty, where `--repo` is not a directory or `declaredBranches` reports any source unreadable, naming the sources on stderr; 3 when it could not run and 64 for usage, both on stderr only. `--repo` defaults to the working directory, and the sources are the reader's own. The command runs only under `require.main === module`, so the hooks and scripts that `require` the module see the three exports and nothing else. Caller: `skills/promote/references/release-hop.md` → *Argument resolution*. Runs from the plugin root and is not materialized into a consumer.
- `node scripts/content-trivial.js [--repo <dir>] <dst> <src>` (#861) — whether merging `<src>` into `<dst>` is content-trivial. It prints `content-trivial: true` or `content-trivial: false` at exit 0: true exactly when the tree `git merge-tree --write-tree` gives for the two commits equals `<src>^{tree}`, so the answer is tree equality, never ancestry. Exit 2, stdout empty, for a conflicted merge, a ref that `rev-parse --verify --end-of-options <ref>^{commit}` does not resolve, or a `--repo` in no git checkout; 3 for any other git failure, a git too old for `--write-tree` included; 64 for usage. It reads local refs only and fetches nothing. Caller: `skills/promote/references/release-hop.md` → *The loop* step 4, over `origin/<dst>` and `origin/<src>`. Runs from the plugin root and is not materialized into a consumer.
- `node scripts/train-fit.js --input <file> --closes <instant> --host-max <seconds> [--now <instant>]` (#860) — whether the landing train's next gate fits what is left of its window, and the timeout to give it. It reads no checkout and no configuration: the caller hands it a JSON object of `boarded`, `candidate` and the optional `landed`, `gates` and `lines`. One JSON object on one line of stdout: case `fits` or `no-record` at exit 0 and `no-fit` at exit 1, each carrying `time_left_seconds`, `comparable` (or `null`), `why`, `rejected` and `timeout_seconds`; `invalid-input` with a `reason` at exit 2; 3 when it could not run and 64 for usage, both on stderr only. The input fields and the selection rules are the ones the script's header lists, and `tests/unit/test_train_fit_script.py` holds each. `--now` defaults to the clock. Caller: `skills/promote/references/train.md` step 9. Runs from the plugin root and is not materialized into a consumer.
- `node scripts/prune-check.js --before <file> --after <file> --pruned <file> --before-complete true|false --after-complete true|false` (#863) — whether a ledger prune removed exactly the ids it named. Each file holds one id per line: lines are trimmed, blank lines skipped, a repeated id counted once, and ids compared as whole strings. Both `--*-complete` flags are required and take only `true` or `false`. One JSON object on one line of stdout carrying `result` and the lists `missing`, `extra`, `unknown` and `truncated`, each in input order: `clean` at exit 0 where every list is empty, `failed` at exit 1 otherwise; 3 when a file cannot be read and 64 for usage, both on stderr only. It reads no checkout and no configuration. Caller: `skills/tracker/references/ledger-prune.md` → *The postcondition is an independent read with something in it that must survive*. Runs from the plugin root and is not materialized into a consumer.
- `node scripts/train-attribute.js --base <ref> --branch <ticket>=<ref>... --park park/<name>=<ref>... --failing <path>... [--repo <dir>]` (#864, #873) — which boarded ticket or park branch, if any, a red landing train's failure names. It reads no configuration: the caller passes the base, each ticket with its branch, each park branch with its commit, and each failing path, repository-relative or absolute inside the checkout (#868). At least one `--branch` or `--park` is required; a `--park` name must start `park/` and a `--branch` name must not, else usage. One JSON object on one line of stdout: case `named` at exit 0, carrying `ticket`, `park`, `branch`, `failing` and `matches`, where exactly one of `ticket` and `park` is null; case `none` at exit 0, carrying `ticket: null`, a `reason` of `no-match` or `several`, `failing` and `matches`, where `matches` lists only the ticket ids and park names whose diff holds a failing path, each with those paths; a refusal with its `case` (`not-a-work-tree`, `unresolved`, `no-merge-base`) at exit 2, a branch's refusal carrying `ticket` or `park`; 3 when it could not run and 64 for usage, both on stderr only. `tests/unit/test_train_attribute_script.py` holds each case. `--repo` defaults to the working directory. It reads local refs only, fetches nothing and writes nothing. Caller: `skills/promote/references/train.md` step 11. Runs from the plugin root and is not materialized into a consumer.
- `node scripts/train-record.js render --input <file>` and `node scripts/train-record.js read --comments <file> [--cause <cause>] [--landed <n> --why <why>]` (#865) — the landing train's `ejected:` and `train:` records, written and read by one file. `render` takes one JSON decision and prints the record at exit 0; `read` takes a ticket's thread and prints one JSON object on one line carrying `records`, `unreadable` and `previous`, plus `second` with `--cause` and `two_in_a_row` with `--landed` and `--why`, at exit 0. `invalid-input` with a `reason` at exit 2, for a decision that does not fit its shape, a thread that is JSON but not an array of comments or of pages, an unparseable JSON thread, or a missing file; 3 when it could not run and 64 for usage, both on stderr only. The decision fields are the ones the script's header lists, and `tests/unit/test_train_record_script.py` holds each mode and refusal. It reads no checkout and no configuration. Caller: `skills/promote/references/train.md` steps 9 and 13. Runs from the plugin root and is not materialized into a consumer.
- `node scripts/queue-read.js [--repo <dir>] [--limit <n>] [--now <instant>]` (#866, #871) — the queue snapshot `work-discovery` reads before it ranks: the open queue with its state and priority (on GitHub, joined to the board's Status and Priority; on Linear, read from one team's issues), the cord, the unpriced bugs, the stateless and in-flight tickets with their claims, and every read it could not complete. It reads `tracker:`, `github:`, `tracker_address:` and `env:` from `harness.yaml` through `harness-config.js` → `declaredTracker`. One JSON object on one line of stdout at exit 0 whatever the cord says, its fields the ones the script's header lists; `unsupported` (a tracker other than `github` or `linear`) or `invalid` (unreadable configuration, no tracker, or on GitHub no `github.repo` and `github.project` address) with a `reason` at exit 2 and no snapshot; 3 when it could not run and 64 for usage, both on stderr only. It writes nothing to the tracker. On Linear it reaches the API through `curl` and passes no key on `curl`'s command line. Caller: `skills/work-discovery/SKILL.md` → *The queue*. Runs from the plugin root and is not materialized into a consumer.
- `node scripts/rank.js [--snapshot <file>] [--state Todo|Backlog]` (#866) — the strict order `work-discovery` takes its next ticket in, from a `queue-read.js` snapshot given as `--snapshot` or on stdin. One JSON object on one line of stdout: `ranked` or `empty` at exit 0, carrying `state`, `pick`, `decided_by`, `close_out`, `order`, `blocked` and `unpriced_passed_over`; `stopped` with `reason` and `cord` at exit 2 for a snapshot that is incomplete, names a failed read, or has a cord that is not `clear`, and `invalid` with a `reason` at exit 2 for input that is not a snapshot; 3 when it could not run and 64 for usage, both on stderr only. It reads no checkout and no configuration. Caller: `skills/work-discovery/SKILL.md` → *Ranking* and *The limit*. Runs from the plugin root and is not materialized into a consumer.
- `scripts/mutate.py check|run` — mutation instrument; usage in `CONTRIBUTING.md`.
- `scripts/promotion-step.sh` — the nightly's whole logic: the gate, the content-divergence pre-condition, pull-request open-or-reuse, the required-check poll, the API merge bound to the gated SHA, and the two post-conditions. Four inputs, all asserted before any work and none of them echoed: `GITHUB_WORKSPACE`, `RUNNER_TEMP`, `GITHUB_REPOSITORY`, `GH_TOKEN`. Called by `nightly-promotion.yml`; **executed**, not read, by `tests/unit/test_promotion_step_script.py` against a stubbed `git` and `gh` that record every invocation to one shared file, so ordering is assertable.
- `bash scripts/setup-cloud-env.sh` — the cloud provisioner, idempotent and safe to re-run; the spine's `commands:` block names it as `bootstrap:`. Callers: `scripts/session-start-bootstrap.sh`, the SessionStart hook this repo's own `.claude/settings.json` registers, and an operator provisioning by hand. Nothing in the gate or under `.github/workflows/` calls it.
- The plugin surface itself (skills / agents / hooks) — consumed natively by Claude Code via `.claude-plugin/` and by Codex via `.codex-plugin/`, the repo marketplace, and `skills/`, which both hosts read. `AGENTS.md` is authored, not generated, and is the always-loaded spine for both; `.codex/agents/*.toml` remain repo-owned hydration outputs supplying Codex's named-agent role adapters. No `.agents/skills/` or `.codex/skills/` local skill mirror is generated or tracked.

## Known limitations

- **~~The Stop hook's ownership filter needs both sides to declare a ticket (#587).~~** Closed by deletion at #621: the hook is gone, so neither the filter nor its false negative exists. Kept as a line because the reasoning — that a marker written over another run's bytes is indistinguishable from one that worktree earned — is part of why ADR 0022 point 3 refuses a verdict read at all. The original entry read: A session whose own worktree carries no `.harness/run.json` — an orchestrator at the repo root, which is #439's motivating shape and stays enrolled deliberately — admits every derived candidate, and the block still names a directory and still prescribes running the gate there. The filter's own failure direction is the false negative: a session that authored ungated work in a worktree whose run file names a different ticket is not nudged about it, and where no live session owns that worktree nothing else nudges either. A protected-branch landing is unaffected — `push-target-guard.js` refuses on the pushed tree and knows nothing of tickets — while a task branch was never guarded by either hook. What is lost is a reminder, against a false positive whose remedy was to write a marker over another run's bytes.
- **~~The attached shape of #569's root cause survives.~~** Closed by deletion at #621 with `integrationTip` and the hook that called it. The original entry read: `integrationTip` resolves `refs/heads/<b>` before `refs/remotes/origin/<b>` — #490 AC-3 decided that order deliberately, on the grounds that a stale local ref is the normal state of a working checkout, and pinned it with `test_the_tip_is_resolved_local_ref_first`. So a clean task branch whose commits have already landed on `origin/<b>` is still strictly ahead of the tip the hook resolves, still counts as work to claim, and still blocks a completion claim while its tree carries no fresh marker. #569 narrowed the arm to attached HEADs, which closes the shape all three of its recorded firings sat in and leaves this one open. Accepted rather than filed: the tree does not contradict its own contract — the arm behaves exactly as this section now describes and as #490 decided — and no firing of the attached shape has been observed, so a ticket would name no outcome anyone received (P0). Closing it means reversing a pinned decision, which is a proposal rather than a fix. File it when it is observed.
- **AC-1d cannot refuse anything, and #548 shipped with that visible.** Its second disjunct — *the shortfall is attributed to a measured cause and the skill is carried to the consumer-repo measurement window rather than cut* — names no threshold, no owner and no date, so a building session can always satisfy it; three successive reviews reached that reading independently. The operator ratified the wording after the result it would license was already on the ticket, so it stands for this change. What has no home at all is the teeth: *if the four-week window shows the same four flat against no guidance there, that is the evidence for a cut* lives in a ticket comment, owned by nobody and dated never.
- **The carried measurements have no comparison basis in the tree.** `evals/` ships the prompts, the assertions and the trigger sets. The benchmarks that AC-1b, AC-1c and AC-1d were decided from live only under `/home/user/eval-workspaces/`, `/home/user/eval-baseline/` and `/home/user/eval-meta/` on the build container, and the ticket's tables are their only durable record. The four-week window in calibrate and nano-erp is asked to re-answer AC-1d and AC-4 against numbers it cannot re-derive.
- **The measured rewrite is not quite the shipped rewrite.** The eval arms are byte-identical to `skills/<name>/` at `6e21f1a`, walked file by file at review, and four repair commits landed after them — `fda33e5`, `ddef7ba`, `4fe8933`, `a97873b`. So the text that produced the deltas above differs from what ships in six files, by `git diff --numstat 6e21f1a HEAD`: 14 lines in `review-discipline/SKILL.md`, 6 in `assess/references/process-economy.md`, 4 in `work-discovery/SKILL.md`, and 2 each in `authoring/SKILL.md`, `engineering/SKILL.md` and `engineering/references/specialized-verification.md`. The snapshot arms are byte-identical to `origin/dev`, walked file by file at review. Re-running 72 sub-agent runs for a 14-word trim is the over-processing P2 refuses, so the gap is recorded rather than closed.
- **AC-3's bold-span cap is met at zero margin, under an instrument that undercounts.** The ticket's instrument is a line-based `grep`, which cannot see a bold span wrapping a line. `promote` reads **12** under it — exactly the cap — and 14 under a multiline-aware count; `tracker` reads 11 against 12. The criterion names its own instrument, so both are met, and AC-3 is a proxy the ticket already says is a proxy. The next edit to either file should know that its headroom is a property of the counter rather than of the file.
- **The spine can go stale in a consumer** that never re-runs `/harness:hydrate`; the generated markers and a second hydration are the remedy, and since #624 that is the same invocation as the first with no flag to remember. Spine growth is a first-`/assess` metric.
- **The landing page's inventory, counts, and dual-host positioning are guarded; its remaining prose is not, and since #633 there is nothing left in the prose for that gap to bite.** `tests/unit/test_landing_page_inventory.py` holds `docs/index.html`'s `data-unit` inventories to the tracked tree, compares every inventory count with its list, derives the hero counts from the same tree, and requires the native Claude Code and Codex description in metadata and visible copy. The card-count pairing is positional and `_COUNT_TAG` is unanchored: a new `<span class="n">…</span>` elsewhere could take ownership of later tags, and nothing tests that shape. `build_design_tokens.py --check` holds the page's `:root` block and hex literals to the tokens under `paths.design_system`; other prose and the self-contained rule still rest on review. #633 removed the seven prose numerals that duplicated a guarded one — the meta description among them, which had gone stale at #626 while the hero it echoed had already moved to 17 — rather than widening any of these guards to reach prose, which ADR 0017 D5 refuses. Two hero items still escape every guard: `<b>9</b> workflows` and `<b>1</b> gate` are outside the hero reader's closed `(commands|skills|agents|hooks)` alternation, so neither is cross-checked there; the `9` is at least held at its own card, and the `1` — a gate script one file since ADR 0015 — is held nowhere. Recorded as a residual rather than repaired, because closing it means restructuring the hero, which #633 scoped out.
- **`.claude/rules/scripts.md` carries one bare figure for the token builder's coverage scope**, and it was measured before the review-cycle edits that grew the file: the rule reads *133 statements at 98%* where the gate at this record's tree reports 139 at 98%. The claim the figure stands for — that dropping the builder from the coverage scope rather than following it costs about four points of the total — still holds at 139, and no guard derives the number, which is why it can go stale silently.
- **One lock-file consumer has performed the migration** — nano-erp, 2026-08-18. `MIGRATION.md` carries its edges in *Edges from performed migrations* and still states, in *Honest limits*, what remains untested: later migrations should expect repo-specific edges, and the interview, the `CLAUDE.md` merge and uninstall ordering are instruction rather than tested code.
- **Nothing guards the provenance *instructions*.** `tests/unit/test_marketplace_provenance.py` asserts this repo's own declaration corresponds to its two manifests (class (e)); that `skills/hydrate/SKILL.md` and `MIGRATION.md` still tell a hydration to write one is prose, and ADR 0017 D5 admits no guard over it. The one instance in this tree is the whole mechanical check.
- **The consumer-facing guidance no longer names the helper, and nothing holds it that way.** #621 rewrote `skills/init/SKILL.md`, `skills/init/references/refresh.md`, `CONTRIBUTING.md`, `README.md`, `docs/index.html` and `.claude/rules/scripts.md`, and the two index-reading assertions that were the mechanical half lived in `tests/unit/test_gate_marker_js.py`, which is deleted. What replaces them is narrower and is a different claim: `test_no_shipped_executable_reads_gate_state` sweeps `hooks/` and `scripts/` for the retired spellings, so an **executable** cannot name the marker; guidance and specs are excluded deliberately, because a record may describe the retired mechanism and ADR 0022 itself quotes the sentence it forbids. The guidance half rests on enumeration at build and at review, which is where this review found the surviving homes it repaired.
- **~~The three marker implementations are held equivalent, not independent in origin.~~** Closed by deletion at #621: there is one implementation of nothing. All three copies of the marker algorithm and the contract test that compared them are gone, which is the cleanest possible resolution of an entry that had no other one.
- **`scripts/package.json` is a directory-wide declaration in a repo the harness does not own.** A consuming repo that declares `"type": "module"` at its root and keeps ESM `scripts/*.js` of its own has those files retyped by the manifest hydration places, and they stop parsing at whichever ESM construct they reach first. The failure is loud but lands at that repo's next run, on its file rather than on the harness's. #501 owns the migration; ADR 0018 records the remedy it should take. In this repo `scripts/` now holds four tracked `*.js` — derived at this record's tree by `git ls-files 'scripts/*.js'` — and there is still no root `package.json`; see *The flat-placement premise no longer holds here* below.
- **Flat Node placement is now defended.** The init and refresh procedure refuses the flat placement when `scripts/` has another immediate JavaScript sibling or a non-CommonJS local manifest, retaining every gate asset and reporting the blocking path for an operator decision. The instruction-only migration neither isolates the helper automatically nor executes a consumer migration; its first downstream adoption performs attended end-to-end QA. In this repo `scripts/` now holds four tracked `*.js` — derived at this record's tree by `git ls-files 'scripts/*.js'` — and there is still no root `package.json`; see *The flat-placement premise no longer holds here* below.
- **#510 supersedes the earlier JavaScript-only predicate.** `scripts/package.json` can affect every immediate module-bearing `scripts/` source: `*.js`, `*.mjs`, `*.cjs`, `*.ts`, `*.mts`, and `*.cts`. Hydration permits the flat managed assets only when the recognised helper is the sole such source and the local manifest is absent or CommonJS; every other source or incompatible manifest retains every asset and is reported by path. In this repo `scripts/` now holds four tracked `*.js` — derived at this record's tree by `git ls-files 'scripts/*.js'` — and there is still no root `package.json`; see *The flat-placement premise no longer holds here* below.
- **~~The flat-placement premise no longer holds here.~~** Moot since #621: nothing is materialized into a consumer at all, so there is no placement to be safe or unsafe. The three bullets above are kept because they record why the plugin stopped doing it — a directory-wide `scripts/package.json` in a repo the harness does not own, and a safety test whose premise its own repo had already broken at #537. `skills/init` no longer wrote a gate asset and `refresh.md` no longer classified one; #624 deleted both files, so the fenced steps 3 and 4 that were the residue are gone rather than pending.
- **`.claude/settings.json`'s own `hooks` block is unheld against the files it names.** `hooks/hooks.json` gained its guard at #489, but the installed settings wire four of its five `PreToolUse` hooks a second time by relative path (`node .claude/hooks/<name>.js`, reaching them through the tracked `.claude/hooks` symlink; `comment-guard.js` and `version-drift-guard.js` are wired by the manifest alone), and only that block's correspondence with `settings/harness.json` is measured — a renamed hook file would leave the second wiring dangling with nothing red. The same block's `SessionStart` entry names `scripts/session-start-bootstrap.sh`, a path `settings/harness.json` does not declare at all, so the subtree rule admits it and nothing measures it either; neither bootstrap script is executed by a test.
- **No guard enforces the assessment retention convention.** Deriving a report filename from an `assessments/LOG.md` line means parsing that line's prose into a path, which ADR 0017 D5 class (e) excludes — it admits a *cited* path and the file it names, not a constructed one. The retired `test_assessments_retention.py` went in the v5 cull on that ground and was not revived; the state is checked by a reviewer against `git ls-files`.
- **~~Two sweep hits at #624 were left undecided.~~** Closed inside the ticket. At `92dad13` the sweep had missed `.gitignore:37`, a comment naming `/harness:init` as the hydrator that never delivered the loose `.harness/` line, and had left `skills/architecture/evals/evals.json` eval #1 posing its hypothetical about "the init workflow" writing `scripts/verify.sh` while the session record claimed the rename. Both were repaired at `ae15a03` and verified at certification: the comment names `/harness:hydrate`, and the eval's prompt names the hydration workflow with exactly one of its seven expectations touched, the name inside it and nothing graded. Neither ever broke anything a consumer receives — a comment and a hypothetical prompt — so the entry is kept for the lesson that a recorded sweep and the tree can disagree, and that the disagreement is found by reading the tree.
- **The eval that grades the absence-predicate lesson now has its answer key in the tree.** `skills/hydrate/SKILL.md`'s *There is no greenfield/brownfield branch* paragraph states, in the workflow's own words, the failure `skills/architecture/evals/evals.json` eval #1 exists to see whether a model can find: a repo missing something because its own policy forbids it satisfies an absence test trivially and then gets written the file it rejects. The eval's prompt already forbids reading `skills/` in the repo under question, which is what keeps it honest, but that is a prompt instruction rather than enforcement, and skill evals are outside the gate. Recorded rather than acted on: the remedy is the eval's, not this workflow's.
- **Whether `main`'s protection actually *requires* the `lint-and-test` check is off-tree, and no green suite here implies it.** The promotion's safety argument has two halves. The first is in this tree and is tested: the script refuses to merge unless it observes that check completed-successful on the gated commit, and the check's name is derived from the names `ci.yml` will actually publish — each job's `name:` where it declares one, its key otherwise — rather than restated, so a rename on either side fails. The derivation is a hand-rolled read of the `jobs:` mapping rather than a YAML parse, and its bound is stated rather than assumed: it reads a `name:` whose value is on the `name:` line, and **refuses** every other spelling instead of falling back to the key, which is the silent mis-derivation a second review measured live. It is exercised on synthetic workflows whose answers differ from this repo's, because `ci.yml` declares no job-level `name:` and could not exercise the shadowing branch at all. The second half is the *server* refusing a merge that lacks the check — GitHub branch-protection configuration that nothing in this repo can read, and that an operator can change at any time with no signal here. Read on 2026-08-19 it was in force (`lint-and-test`, `strict: false`, zero required approvals, `enforce_admins: false`). The related blind spot #491 closed, and the narrower one it leaves: the script's three `--jq` expressions used to be exercised by nothing, because the `gh` stub emitted post-`jq` text at every call site — so the check-run poll's slice, the pull-request list's projection and the merge's `.sha` could each be changed with the whole suite staying green, and `.[-1:][]` → `last` did exactly that while turning a named arm into dead code. The stub now holds **raw JSON** and runs each call's own program over it through a real engine, so the expressions decide: the empty check-run set reaches its named *no run yet* arm rather than reporting a `null null` state GitHub never returned, the listing's projection is what the draft and moved-head refusals name, and `--jq .sha` is what the promotion reports. **What is still not measured is `gh`'s own engine.** `gh --jq` is evaluated by an engine embedded in `gh`; these tests evaluate the same programs under the `jq` binary they resolve, and a divergence between the two is live and unclaimed either way.
- **The promotion path is now observed, and it turns on a repository setting nothing in this tree can read.** Three promotions have completed: `20c84ac → 33199bc` (the `workflow_dispatch` bootstrap, 2026-08-19), then `b5262f9 → 5f13481` and `b2fc045 → 3ddec02` on the schedule (2026-08-20 and 2026-08-21); three later nights had nothing to promote and exited clean without spending the gate. Tree identity held on all three merges, and the pre-condition held on the second promotion — whose merge base *was* the first promotion's candidate — which is the self-sustaining content-triviality this record previously carried as reasoning rather than observation. What the design did not anticipate is that **the job-scoped token cannot open a pull request unless the repository permits it**: the first bootstrap dispatch failed at `gh pr create` with *GitHub Actions is not permitted to create or approve pull requests (createPullRequest)*, and a second dispatch of the identical commit (`20c84ac`) succeeded 74 minutes later. The repository's Actions permissions report `can_approve_pull_request_reviews: true` today; that this field is the one governing that refusal is the reading taken here, not a correspondence this repo has measured. Either way the dependency is off-tree and revocable at any time with no signal in this tree, exactly like `main`'s protection above — and it fails loud, red at pull-request creation and before any merge.
- **Whether a merge performed by the Actions token triggers the Pages `pages-build-deployment` build is unverified.** `specs/infrastructure.md` promises `docs/index.html` publishes when `dev` reaches `main`; if that build does not fire, the page stops updating until one is requested explicitly. Nothing else about the promotion depends on the answer.
- **The cloud bootstrap's trigger is an undocumented host interface.** `scripts/session-start-bootstrap.sh` provisions only when `CLAUDE_CODE_REMOTE` is exactly `true`. The wrapper's header records the check behind that choice, made on 2026-08-19: the variable was absent from Claude Code's hooks and environment-variable reference, and absent from this repo's own environment in a session described as remote. It is used anyway, on the operator's explicit call, in preference to inferring *remote* some other way, and the cost is written down rather than discovered later — a host that never sets it leaves the hook inert everywhere, local and remote alike, with no signal that provisioning did not happen. Nothing in this tree can observe the host's side, so the variable's real behaviour is unclaimed in either direction; running `bash scripts/setup-cloud-env.sh` by hand is the fallback.
- **The process-economy reference asserts facts about this tree that nothing measures.** Its baseline section quotes the 37-vs-35 glob difference, names the two files that differ and the suite's four shared helpers, quotes ADR 0017's and this record's assurance figures, and names three vacuity shapes `skills/review-discipline/references/craft.md` has no entry for. Every one was re-derived against the tree at review and none of them is held by a test: a file added under `tests/`, or an entry added to `craft.md`, makes the prose false with the gate green. All three blocking review findings on this change were in exactly that class. The remedy is to delete the claims or guard them, and ADR 0017 D5 admits no guard over prose meaning, so the state is a reviewer's read — the same standing this record's own figures have.
- **Three sweep shapes are named outside the craft file by design.** Terminal-state-only loop tests, dead exemptions, and change detectors appear in `skills/assess/references/process-economy.md`'s ground-1 list and have no `craft.md` entry; several other shapes there map only loosely to differently-scoped entries. Admission to `craft.md` is an operator call at the drain and is never self-filed, so the two lists disagree until one happens, and the reference says so rather than papering over it.
- **The process filing split is restated in every one of these homes** — `skills/assess/references/process-economy.md` → *Filing*, `skills/assess/SKILL.md` in three places (the scope table, the report-contract bullet, and step 2), `templates/assessment.md` twice, `skills/assess/references/finding-bar.md`, and `specs/architecture-principles.md`. The reference itself names "a rule stated in three places" as a theatre candidate, so the change ships an instance of the class its own lens exists to flag. Nothing in the tree is false, so it is routed to the improvement ledger as an improvement rather than filed; #547 moved two of the seven homes without reducing their number, and the next edit to that rule still has seven places to keep in step.
- **No test holds the assessment guidance recorded above.** The scope wiring, report shapes, retention field, and scope-admission rule are prose in the plugin surface. The native packaging added in this range has separate manifest, generated-artifact, installed-layout, hook-contract, and landing-page guards; none of those measures the assessment prose. That is D5 working as written, not an oversight.
- **The test lock sees three tools, not every write.** `hooks/test-lock-guard.js` matches `Write`, `Edit` and Codex's `apply_patch`; a test rewritten through `Bash` — `sed -i`, a heredoc, `git checkout -- tests/` — is not seen, and the lock is released by one edit to a gitignored file. Both are deliberate (the alternative is parsing arbitrary shell, and a refusal with no escape wedges a session), and both mean the hook raises the cost of the cheapest cheat rather than closing it. The backstops are the reviewer's explicit item per test-file diff and the declared gate; whatever a repository runs server-side is its own (ADR 0022 point 2).
- **The test lock's Codex half is unprobed.** `.codex/config.toml` registers no hooks at all, so on Codex none of the hooks runs from this repo's configuration. Its `apply_patch` handling and `turn_id` pass-through match `push-target-guard.js`'s shipped shape, and `tests/unit/test_test_lock_hook.py` exercises both over synthetic Codex payloads; what is recorded nowhere in this tree is whether Codex honours `permissionDecision: "deny"`. Stated as a limitation rather than measured.
- **Nothing states when the lock is released, and one stage plausibly needs it to be.** `tests_locked` is set `true` in the write that enters `implement`, and the only documented way back is a test that turns out wrong returning the run to `stage: "tests"`. Reconciliation happens later in the same run, so a merge conflict *inside* a test file is resolved under an armed lock: the hook refuses the `Edit`, and the escape its message names mislabels where the run actually is. No shipped guidance covers the case. T3 (#539) built the reconcile-and-land loop this would land in and did **not** resolve it, and neither #621 nor #622 did: the instruction to resolve a conflicted merge by hand moved from `skills/build/references/re-bind.md` into `skills/build/SKILL.md`'s ship step and `references/reconcile.md`, which is still precisely an edit to a test file under a lock nothing releases. Neither the run file's stage vocabulary nor `hooks/test-lock-guard.js` changed at either ticket, so the case is still reachable by the shipped landing procedure and still unowned.
- **The build workflow's length is a read, not a guard.** #538's criterion set a 70-line bound on `skills/build/SKILL.md`, which measured 68 at #547's tree; the measurement is `wc -l` and direct review, and no test asserts it — law 2's subject is code, and P2 refuses a guard over prose, so a wording or length predicate over a skill file would be the thing the spine was amended to stop (#511, #520). What *is* mechanical is the structural half: `tests/unit/test_build_lifecycle_order.py` reads the `harness:build-lifecycle` block out of the index, so a rewrite that drops it goes red. `tests/unit/test_teardown_guidance.py` once held this skill's delegation to `worktree-isolation`'s cleanup contract the same way; #615 retired it, mutation-confirmed vacuous — a fully reversed cleanup obligation kept all seven pinned tokens and both tests still passed — so that delegation now rests on review alone, the same standing the bound itself has: a reviewer's read at a named tree.
- **Workflow invocation control is asserted from a host reference, not measured here.** Three of the nine workflow skills carry `disable-model-invocation: true` — `capture`, `hydrate`, `propose` — and `build`, `review`, `routine`, `drain`, `assess` and `promote` deliberately do not, because each answers to a caller that is not a human at a prompt: `/routine` drives `/build`, `/build` drives the review stage, `routine` itself is fired by an unattended scheduled run, `/assess` drives `/drain` for the improvement ledger, and a work-pull run falls back to `/assess code`. The probe behind that split read the host's own frontmatter and skills references; nothing in this tree executes a host dispatch, so what the flag does at runtime is the host's contract, recorded here rather than tested. #537's criterion said "six"; the shipped set was seven, because `routine` had been swept into the operator-only bucket by category rather than by intent. #564 (2026-09-06) is the first correction: a scheduled run was observed refused on `Skill(routine)`, silently shipping nothing, and removing the flag returned the count to six. #565 is the second: `digest` and `assess` carried the identical contradiction — a scheduled run refused on `Skill(digest)`, and `lab-book-work-pull`'s `/assess code` fallback refused the same way — and removing both flags returned the count to four. `tests/unit/test_workflow_skill_invocability.py` now holds the composed set (`routine`, `build`, `review`, `drain`, `assess`, `promote`) against the flag, with the remaining three as its control, both read from the index. #623 is the third correction and the one with no observed refusal behind it: splitting the lifecycle at PASS gave `/promote` the landing half, so an unattended `/routine` tick could no longer finish without firing it, and the flag was removed before the outage rather than after. #627 is a rename inside that set rather than a correction at all: `drain` took `digest`'s place with its own caller — `/assess` step 5 — recorded in the module's header, and no observed refusal drove it. The flag never enforced operator presence for `digest`'s drain half either; the rule in the skill's body does, and the rename left that rule where it was.
- **The improvement ledger and the tracker behaviours leave almost no footprint in this tree.** D7's sweep, holds and board writes are tracker-side; what is in the tree is `skills/tracker/` and the two transport references beneath it, and the ledger's own contents live on one standing issue found by its `improvement-ledger` label.
- **Three exercises #547's criteria name cannot run from this environment, and each has a named owner rather than a fix.** The agent proxy in front of this container refuses every GraphQL query before GitHub sees it, and Projects v2 is GraphQL-only, so the board's Todo placement and Priority writes in `skills/tracker/references/github.md` ship carried; no Linear transport or workspace is reachable, so `references/linear.md` ships carried too; and `/assess` step 5 forbids an unattended run from draining, so the drain's three-outcome marking is reviewed by reading. `specs/harness-assumptions.md` → *Carried, with an owner* names who produces each piece of evidence and when. The recipes moved into `tracker` verbatim from the two provider skills, where they were exercised, which is why a re-exercise buys less here than the criterion assumed.
- **`create`'s postcondition now reads back the board Status as well as the issue label, and honestly reports what it cannot read (#607).** The bullet above names the recipe's own board-write limitation; #607 is the fix to the read-back that sat beside it unapplied. Filed from a 2026-09-08 ledger drain against ticket #594, spawned complete and never reaching the board, then confirmed at scale in the 2026-09-09 amendment: nine tickets (#620–#628) filed that day carried no board Status, and #607's own board move failed the identical way while this ticket was itself being built — recorded on the issue with the identifier, the URL and the unavailable operation, `item-edit` (Status), rather than claimed. `skills/tracker/references/github.md`'s `create` step 4 now runs `gh project item-list` beside the existing `gh issue view --json labels` and states two branches. Where the read succeeds, the ticket is reported placed only once the Status it returns agrees with the option step 3 set; a mismatch is left unresolved rather than read as a failure diagnosis, because `item-list`'s `status` field is separately recorded unreliable under `transition` in the same file. Where `gh project item-list` fails — the GraphQL-refused host *What is reachable when GraphQL is refused* above already documents — step 4 says which case it is in and the run reports the filing incomplete: identifier, URL, the board operation that could not run, under the rule the file already carried at line 49 for every `gh project` call. No change to `skills/tracker/SKILL.md`: its `create` contract already named explicit placement among the five things a filing owes, and its general postcondition rule already required reporting anything unverifiable as an incomplete filing — the recipe was the one place not yet applying either. The change carries no test: law 2's subject is code, and ADR 0017 D5 refuses a guard over what this prose means. The evidence is the gate plus this ticket's own build session, which exercised the refused-transport branch live — the probe pair at *Two failures that look the same from the call site* above, transport case two, this ticket's own board Status left unset rather than claimed — and could not exercise the working-transport branch from this host, the same limitation the bullet above already names for this file's board writes generally.
- **`linear.md`'s `create` recipe now reads the created issue's state back alongside its labels, closing the twin of #607's defect in the GitHub reference (#632).** The recipe's postcondition previously re-read only the labels; placement is a second write, the `issueUpdate` at *Move an issue's status*, and a silent failure there reported a created-but-unplaced ticket as filed while a Todo-scoped queue read never saw it. The read-back now queries `state { id name type }` beside `labels { nodes { id name } }`, and the filing is complete only when the labels carry exactly one `assurance:<level>` and the returned `state.id` equals the id the placement `issueUpdate` set — compared by id rather than name, because the state was resolved by `type` and a workspace may rename its columns. Where the read cannot run, the run reports the filing incomplete: identifier, URL, and the operation that could not run. #607 needed two branches because GitHub's issue and its board are separate transports, reachable independently; here both writes and the read-back share Linear's one GraphQL endpoint, so a transport that answers answers for both halves and one branch covers it. The ticket's own premise that `issueCreate` "takes ... no `stateId`" holds only of the recipe's example input, not demonstrably of `IssueCreateInput` generally, which this environment cannot reach to confirm; the shipped text says what the recipe passes rather than what the API accepts. Not executed against Linear: `harness.yaml` declares `tracker: github`, and `specs/harness-assumptions.md` → *Carried, with an owner* already records every recipe in this file as carried to the first consumer update with a reachable workspace. The evidence is a read-through against the recipe's own text and parity with the `github.md` twin; the change carries no test, since law 2's subject is code and ADR 0017 D5 refuses a guard over what this prose means.
- **`linear.md`'s state-type table listed four types and called them exhaustive, while *Placement on create* two sections earlier already told a run to resolve a fifth (#637).** The table under *Resolving states by type* introduced itself as "every Linear workspace has the same four state types" and listed `unstarted`, `started`, `completed`, `canceled`; *Placement on create* names `backlog` for a Backlog placement, which the table had no row for. The contradiction is provable from the file alone — one section instructs resolving a type the other calls nonexistent — and that internal mismatch is the whole evidential basis: Linear's actual `WorkflowState.type` enum was not checked against a live workspace, since none is reachable from this environment, the same carry `specs/harness-assumptions.md` → *Carried, with an owner* already records for this file (line 96, not `plugin-surface.md` as the filing ticket first cited — corrected at build rather than propagated). The lead-in now scopes the table to "the types the recipes in this file resolve" instead of claiming completeness, a `backlog` row was added ahead of `unstarted` to match the workflow order the rest of the table runs in, and the read-out sentence immediately after the `workflowStates` query gained the matching clause, since it restates the table's mapping and carried the same gap one paragraph later. `triage`, which the enum also carries beyond these five, is left out: no recipe in this file resolves a triage queue, and a row for it would be an unverified claim about Linear's API sitting in a table this change exists to make trustworthy. The change carries no test: law 2's subject is code, and ADR 0017 D5 refuses a guard over what this prose means; the evidence is a read-through of the recipe end to end along the path a run actually follows.
- **~~A `<<` shift inside a multi-line `$(( ... ))` still refuses.~~** Moot since #621 deleted the lexer: nothing parses a Bash command for a push any more, so no shell construct is refused by shape.
- **~~One arm of the heredoc harvest has no test that can fail for it.~~** Moot since #621 deleted `harvestSubstitutions` with the lexer. It is kept as the clearest recorded instance of a guard arm with no failing evidence: `harvestSubstitutions` recognised `$(...)` and backticks; only the first was measured. Deleting the backtick arm leaves the whole suite green while `cat <<EOF` / `` `git push --force ...` `` / `EOF`, which bash runs, turns from deny to allow. Measured at review: the mutation survived `scripts/mutate.py` against the four push-guard suites, and running both hook copies against that command confirmed the mutation was live rather than a no-op. The behaviour in this tree is correct; the missing piece is the evidence that keeps it correct, and it is carried in the improvement ledger rather than filed.
- **~~`sh <<EOF ... EOF` no longer reaches `push-target-guard.js`.~~** Moot since #621: both the lexer and the refusal it fed are deleted, `test_push_target_guard_composition.py` went with them, and #562 is closed by deletion rather than by a fix. The original entry read: It reached that guard only because the body leaked back into the command stream as commands. `git-push-guard.js` still denies every such form through `isBareShellFedExternally`, which reads the redirect operator off the command line rather than the body, and both hooks run on the same `Bash` event, so the composite verdict is unchanged; a 44-shape differential re-run at review found no shape where neither guard denies. The gap is #562 — `push-target-guard.js` never calls `isBareShellFedExternally` at all, so a bare shell fed a pipe, a here-string or a process substitution passes it. Reclassified, not fixed: the composed control has no hole, because `git-push-guard.js`'s unconditional refusal (above) already covers this class on the same `Bash` call, so a copy of the check in `pushesIn` could never fire (P2) and none was added; the dependency is pinned instead, by a comment in `pushesIn` and `tests/unit/test_push_target_guard_composition.py`, which goes red if that sibling refusal is ever narrowed or unregistered. `assurance:simple`, unassigned.
- **A cycle whose changes all ship through the fix lane raises nothing (#589).** `/build` step 7 and, since #739, `/promote`'s landing rebase are the only callers of `scripts/plugin-version.js`, and a fix-lane change carries no ticket and runs no command — "fix X" is the whole invocation. So a release cycle containing only fix-lane work reaches the release branch at the released version, and a consumer running `claude plugins update harness` is told it is current over bytes that changed; that failure is not hypothetical, it happened on 2026-09-05 (`a609d5b`). Recorded rather than closed, because the alternative homes all break the tree binding: a hook edits content after the gate, and a landing-time edit voids the tree the verdict binds to. (#739's landing re-run does not close this: it edits before the landing gate, which then runs, and it runs only where a ticket is landing.) One ticket built in the cycle is enough to move it, and `/routine` drives `/build`, so unattended work is covered.
- **Nothing detects a version that failed to move, and that is now a decision (#588, #589).** The surviving guards measure agreement, not movement: `tests/unit/test_spine_template_parity.py` and `tests/unit/test_native_codex_plugin.py` fail on a partial write and are silent on a raise that never happened. A gate stage asserting the integration version exceeds the release's would be #588's deleted 713-line guard again, reading the two operands the writer already read, and it would refuse correct work at the start of every cycle instead of doing the job. The control is the writer's own refusal at step 1.
- **The version comparison's patch position is unreachable in this tree and unmeasured (#589).** `compare` in `scripts/plugin-version.js` walks all three components, and no fixture in `tests/unit/test_plugin_version_script.py` differs in the third: mutating the loop bound from `i < 3` to `i < 2` leaves all 23 tests green, measured at review by a restored staged probe that re-derived tree `97d0ddeb`. Under that mutant a patch-only difference reads as equal and raises instead of reporting `already-ahead`. Nothing in the mechanism can produce such a state — `raised` always zeroes the patch and a review-time major raise writes `X.0.0` — so the slot is reachable only from a hand-written patch version. #590 resolved the open half of that sentence without changing the entry: it retired the grammar's `patch` **level** and left the version's third **component** untouched, so `compare` still walks all three, `raised` still zeroes the third, and the position is still reachable and still unmeasured.
- **~~The parity check does not ship, and after #594 nothing waits on whether it should (#558, #594).~~** Closed by deletion at #705: the check is gone, so the open question of whether to ship it is gone with it, and a consumer carrying the import has no two files to keep equal. The entry read: `tests/unit/test_spine_template_parity.py` lives in this repo's suite, and the plugin seeds no equivalent: no hook compares the two files, no gate stage does, and `hydrate` writes none into the consumer. What changed is the cost of drift, not the shipping. A consumer that edits one file and not the other now carries a stale copy until its next hydration, which re-derives from the boundary marker however far the copy region has drifted and names the lines it overwrites; before #594 that consumer reached `blocked` and stayed there until a human re-derived the file by hand, which the spine's own contract made the ordinary case. Two bounds on that. A repo that never refreshes never heals — *The spine can go stale in a consumer* above is the entry that records it, and "one release cycle" is the wrong unit, because the healing is a plugin-update ritual and not a wall-clock interval. And a copy written before the marker existed still blocks once on drift; the re-derivation writes the marker into every copy whose prefix still holds, so an undrifted consumer migrates in silence on its next run and a drifted one migrates on the hand re-derivation its blocked row prescribes, after which the state cannot recur for that file. Whether the check should also ship remains with the operator, raised at #558's first review cycle; #594 removed the urgency, not the question.
- **One seam in the written derivation admits two readings, and the prose settles it only by inference (#594).** *The write* defines the boundary as three fixed bytes — a newline, the marker, a newline — and the next sentence inserts a single newline after it where the deltas do not already begin with one. Two fresh contexts executing that prose at this review each stopped at the same place and each asked, unprompted, whether the boundary's own trailing newline composes with that insertion, and whether "everything above the boundary marker's line" includes the boundary's leading newline. Both resolved it correctly — one from the idempotency claim in the same paragraph — and both flagged it rather than guessing. The cost of the other reading is bounded and not destructive: one blank line at the join, or an overwrite report that says a byte-perfect copy "had only fallen behind". Recorded rather than reworded, because the readings converge after one run and the repo's posture accepts an imprecise message over a review cycle spent on one.
- **One cross-reference inside the #590 amendment points the wrong way, and it is recorded rather than reworded (#590).** The provenance sentence reads "patch entered at the restatement above"; the other three directional references in the same note, and both in the notes above it, are relative to the reader's position, and read that way it points at the 2026-08-18 supersession note, which merely inherited the level. The `Patch` bullet entered at `d334232` (2026-06-13), in the restatement that sits *below* the sentence. The reading that makes it true is "above the decision just named", which the sentence supports but the section's own usage does not. The cost is bounded and not destructive — a reader who follows it lands on a note that says the same thing about patch, two months later — and the claim it serves (D3 named two levels) is independently correct, so nothing downstream of it moves. Left as the builder wrote it because repairing the candidate would cost a third review cycle on one preposition, which the repo's posture refuses (P0), on the precedent the entry above sets.

- **The drift warning is unmeasured in the cloud session it was built for (#723).** AC-5 was observed on a local Claude Code session. A hosted cloud session sends all outbound traffic through a security proxy (the cloud-environments documentation, *Security proxy*), and `raw.githubusercontent.com` is on that proxy's Trusted list, but whether Node's native `fetch`, which does not read `HTTP_PROXY` or `HTTPS_PROXY` unless told to, reaches it from there is recorded nowhere in this tree. Where it cannot, the published read fails, the hook is quiet, and the session reads as current. The measurement is the first cloud session started on a manifest behind `main` after its environment was rebuilt onto a release carrying this hook: it should draw the warning. That rebuild is itself owed once per environment, because a snapshot older than the release that ships the hook has nothing to warn with. **Narrowed by #767, still unmeasured.** Both of calibrate's cloud builder runs on 2026-10-09 loaded `26.1.0`, which carries this hook, while `27.0.0` was on `main`, and neither run log quotes the warning. #767 measured on node v24.19.0 that `fetch` ignores the proxy variables, and since then a session that declares a proxy reads the published manifest through `curl` instead (the #767 entry below). That the calibrate container's only egress is its declared proxy was carried forward, never read, so the silence may have another cause. The direct read stays silent on failure. A cloud session that declares no proxy and still cannot reach the published host remains indistinguishable from a current one. A run that declares one leaves a `[VERSION-DRIFT-GUARD] fail-open:` line on stderr when its proxied read fails. The measurement is unchanged. It needs a cloud environment rebuilt onto a release carrying #767.
- **The drift warning's Codex behaviour is unmeasured (#723).** The hook reads a payload carrying `turn_id` as Codex, as its siblings do, and answers the quiet case with empty stdout there. Nothing in this tree records whether Codex's `SessionStart` payload carries `turn_id`, whether Codex accepts `{"continue": true}` at session start where it does not, or whether it delivers the `hookSpecificOutput` warning. `tests/unit/test_version_drift_guard_hook.py` exercises a synthetic Codex payload only.
- **Three restatements of the hook set lag it by one (#723).** `specs/harness-assumptions.md` claims one row per hook and has none for `hooks/version-drift-guard.js`; its `hooks/hooks.json` row still reads "register four hooks per repo by hand"; and `.claude/rules/scripts.md`'s *Language and dependencies* bullet still opens "The shipped JavaScript — the four hooks". The rule's content holds for the fifth hook, which requires only `fs` and `path` and calls the global `fetch`. All three are this repo's own source and reach no consumer; the review deferred them rather than repair a certified candidate for three lines.

## Decisions

### Decision: Re-bind PASS only across clean, disjoint post-verdict drift

*Retired 2026-09-09 by [ADR 0022](../decisions/0022-plugin-only-shape.md), built as #621: ADR 0020 below is itself superseded and there is no machine half to the binding at all. Kept as history.* *Decided 2026-08-31. **Superseded 2026-09-05 by [ADR 0020](../decisions/0020-authored-tree-binding.md)**, built as #539: the disjoint-path precondition is gone, the proof moved from observing the merge to recomputing it with `git merge-tree --write-tree`, and a conflicted merge now ships under a scoped re-gate instead of returning to the reviewed path. What survives is the shape of the licence — git alone must have produced the bytes — and the two-attempt reconciliation bound. Kept here as the decision this repo actually made and then replaced.*

**Context.** A push can lose a race after PASS has bound a reviewed tree. Repeating the reviewer round trip adds no judgment when the new base changed only disjoint paths, but the prior gate evidence cannot certify the merged tree.

**Decision.** `/build` may inherit PASS only after a unique-base, disjoint-path check and a clean Git-authored merge with the expected parents and no resolution or edit. It then runs the complete configured gate, binds fresh marker evidence to the exact merged tree, reports the incoming range and tree identities, and retains the normal pre-push tree-equality check. Shared paths or conflicts retain delta review and a new final verdict. The shortcut saves the reviewer round trip, never the complete gate.

**Alternatives.** Always repeating delta review was rejected for clean, disjoint drift because it adds no new judgment. A selective or shortened gate was rejected because it weakens exact-tree certification. Conflict resolution, prose parsing, and inferred semantic overlap were rejected because they exceed the mechanical licence.

**Consequences.** The shortcut stays inside the existing two-attempt reconciliation bound. Any ambiguity, authored byte, failed or wrong-tree evidence, or equality mismatch returns the run to the ordinary reviewed path.

### Decision: Ship a second copy of the spine, against the ecosystem's one-source consensus

*Decided 2026-09-06 (#558). Amended 2026-09-07 by #594: the refusal of a marker under* Alternatives *is narrowed, not reversed — see* Decision: Mark where the copy ends, keep the prefix as the contract *below. The prefix relation remains the contract and the only thing asserted.* **Superseded 2026-09-21 by #705**, which retired the copy: ADR 0021 as amended chooses the `@AGENTS.md` import, so the consensus this decision ruled against is what the repo now ships. Kept because its reasoning — that a copy drifts, so the sync obligation needs a mechanism rather than discipline — is what the amendment had to answer rather than ignore.

**Context.** `research/01-instruction-files.md` records the ecosystem consensus — one source of truth in `AGENTS.md`, `CLAUDE.md` a thin `@AGENTS.md` bridge, "never maintain two copies of the same content" — and P2 refuses a second copy by name. #537 had reduced this repo's `CLAUDE.md` to that bridge. The operator judged the trade wrong: a guaranteed load of the contract every session runs on was exchanged for an instruction to resolve an import the repo does not control. The corpus file is not edited, which the ticket puts out of scope; its line is a finding about what others do, and this block is where the departure from it is answered.

**Decision.** `CLAUDE.md` carries `AGENTS.md` byte for byte as its prefix, then the host deltas. The reason the consensus holds is that a copy drifts, and the answer here is a mechanism rather than discipline: the prefix relation is asserted over both files read from the git index on every gate run, which is P1's lowest rung that can hold it. The rung reaches this repo alone, and the *Known limitations* entry above says so rather than letting the guidance imply otherwise.

**Alternatives.** A `spine:mirror` marker pair and a deltas-first ordering were considered at capture and refused: a marker is a second contract to keep true where a positional boundary needs none. Keeping the pointer was rejected by the operator on the measurement recorded above. Deriving the copy at hydration with no comparison at all was rejected as the drift the consensus warns about, with nothing standing against it.

**Consequences.** Every hydrated repo carries the spine twice, its own repo-owned tail included. A version bump moves five files rather than four, and `scripts/plugin-version.js` carries the fifth. `--refresh` is the only re-derivation, and it blocks rather than guessing wherever the boundary between the copy and the deltas is unfindable. The derivation refuses to copy a spine that still carries a fenced configuration block, because `scripts/harness-config.js` reads `CLAUDE.md` as a configuration source. This change alters what `--refresh` does to a repo-owned file without asking and adds outcomes that block a plan, so the release carrying it is a major rather than the minor floor: a consuming repo takes it as a decision rather than an auto-pull.

### Decision: Mark where the copy ends, keep the prefix as the contract

*Decided 2026-09-07 (#594).* **Superseded 2026-09-21 by #705**: with no copied region there is no boundary to mark. The marker leaves the shipped surface at #706.

**Context.** The decision above refused a marker on the grounds that a positional boundary needs none. That holds while the copy is correct and fails the moment it is not: the prefix locates the boundary only by comparing the two files, so the first edit to either destroys the only thing that could delimit the deltas, `--refresh` reaches `blocked`, and it stays there until a human re-derives the file by hand. The spine tells every consumer to restate its stage line and its repo principles under *This repo*, so editing `AGENTS.md` without re-deriving is what the contract asks for, not an edge case. Measured at #558 by probe, and the question reached this repo as the wrong one: #558's first review cycle asked whether the parity check should ship downstream, and a boundary that survives drift removes what the downstream detector was for (P1 — an upstream ambiguity is not answered by a downstream detector).

**Decision.** `CLAUDE.md` carries `<!-- spine:copy:end -->` alone on a line at the end of the copied region. `--refresh` locates the deltas by that marker where a file carries exactly one, and by the prefix relation where it carries none, re-deriving in both cases, and names every line it overwrites above the boundary. The marker is additive and one-sided: it sits at `len(AGENTS.md)`, inside the remainder the guard already treats as opaque, so `tests/unit/test_spine_template_parity.py` asserts exactly what it asserted before and a marker never excuses a divergent copy.

**Alternatives.** A `begin`/`end` pair was refused: a begin marker would sit above the copied bytes and break the prefix relation outright, to locate a position already known by construction. Replacing the prefix comparison with a marker-delimited one was refused for the reason #558 gave — it makes a declaration, rather than the bytes, the thing asserted — and a sample in the parity module pins the difference by accepting a file the marker would reject. Counting a bounded file's markers against `A_old`'s own count was refused because it is arithmetic over drifted bytes, which is the fragility being removed. Leaving the blocked state in place was refused on the measurement above.

**Consequences.** Where a marker is present it is trusted, so a re-derivation can overwrite bytes a consumer authored inside the copy region. That is bounded by the report, which lists every line that leaves, and by the refresh committing nothing, so `git diff` holds the rest. A file carrying two anchored markers is not bounded and blocks, which means a spine that discusses this marker on its own line costs its repo the recovery — this repo's own copy is held to exactly one occurrence by a sweep in the parity module, and `templates/spine.md` names `CLAUDE.md` nowhere, so no consumer can be handed a counterfeit through the generated block. A copy written before the marker existed blocks once on drift and never again. The change moves a whole class of file from `blocked` to `rewritten`, which is a changed refusal reason and therefore major under the compatibility grammar; it lands in the same unpromoted cycle as the decision above, which is already major, so the cycle's one raise carries both and no consumer sees a second decision.

- [ADR 0017 — v5: the guidance ships as a plugin](../decisions/0017-harness-v5-plugin-shaped-guidance.md) — the shape of everything above, including the guard admission rule.
- [ADR 0003 — promotion lifecycle](../decisions/0003-promotion-lifecycle.md), as amended 2026-08-17 — topology is per-repo configuration; this repo's is `dev → main`.
- [ADR 0020 — the verdict binds to the authored tree](../decisions/0020-authored-tree-binding.md) — the second acceptance path, its five conditions, and its accepted risks.
- [ADR 0015 — v4: thin verification layer](../decisions/0015-harness-v4-thin-verification-layer.md) — why there is no runtime.
- One licence — everything is MIT: Decision block in [`specs/architecture-principles.md`](../architecture-principles.md).

**Deliberately absent** — a runtime (ADR 0015), a registry / per-file versions / an installer (`BOOTSTRAP.md`) / `/update-guidance` (ADR 0017 D1), a `CONTEXT.md` of this repo's own (D2; the name survives only as the last fallback source the shared reader consults for an unmigrated consumer), a `commands/` directory and the Codex generator that mirrored it (#537), and the `staging` role in this repo (D6). #547 added five: the `systematic-debugging`, `infrastructure`, `design-system` and `ux-design` skills, and `specs/retired/` with the 33 settled proposals. The retired `BOOTSTRAP.md` was a consumer installer, a different subject from this repo's own cloud session bootstrap.

### Decision: Translate the runner-flag comparison by polarity, and retire the fixed substitution

*Retired 2026-09-09 by ADR 0022, built as #621: `HARNESS_GATE_MARKER_RUNNER` no longer exists, so there is no comparison to translate and `refresh.md`'s sweep for it is fenced. Kept as history — the polarity reasoning is the general lesson.* *Decided at the design stage of #592, 2026-09-08.*

**Context.** `--refresh` carried one substitution: where the public `exec` line was guarded by a test that `HARNESS_GATE_MARKER_RUNNER` is **not** `1`, replace that test with `[ -z "${HARNESS_GATE_MARKER_RUNNER:-}" ]`. Because the replacement text was fixed, it was correct only for the inequality, so the rule carved the equality out — "the inverted spelling, where the equality test guards the *internal stages*" — as an unrecognised shape to retain and report. Both consuming repos then failed the rule, each for a different reason, and one of those failures was the silent shape recorded under *The enforcement loop* above.

**Decision.** Translate by the comparison's own polarity and never by the branch it guards: an equality against `1` becomes `[ -n "${HARNESS_GATE_MARKER_RUNNER:-}" ]`, an inequality becomes `[ -z … ]`. Both then say what the contract says — *a runner is running* — whichever way the surrounding construct is written, so the construct never needs reading and can never be inverted. Sweep every tracked file for the comparison in any spelling, and rewrite in `scripts/verify.sh` alone.

**What it retires** (P2 — an addition names what it retires). Two things, both deleted rather than kept beside it: the fixed `-z` substitution, and the "unrecognised inverted shape" carve-out, which existed only because a fixed substitution could not survive that spelling. One rule replaces two plus an exemption, and it handles both consumers' actual failures where the pair handled neither.

**Consequences.** The rewrite is no longer conditioned on the site being paired with the public `exec` line, so `--refresh` writes in a consumer's gate at sites it previously left alone. That is the point — the silent internal-guard shape is only reachable that way — and it is bounded by the plan-then-report contract: every site is reported as `rewritten` with both spellings before the operator commits anything. Three shapes stay unrewritable by construction and are reported instead, because no translation of the comparison exists for them.

### Decision: Resolve the Linear team at runtime, and retire `repo.linear` from the recipe

*Decided by the operator 2026-09-08, superseding the same day's earlier `tracker_address.team` shape before any edit was made.*

**Context.** `skills/tracker/references/linear.md` read the team key from `repo.linear`. Measured across the two consuming repos, that was already broken in both directions: one declared a workspace *hostname* there, which is not a team key, and the other did not declare the key at all. A queue read by the recipe therefore returned empty on both, which only an unattended discovery run would ever have noticed. The first remedy taken — read `tracker_address.team`, "the key both consumers already declare" — was falsified at grounding: one consumer declares no `tracker_address` block, and the key was on this record's own unread list.

**Decision.** Read no configuration field for the team. The API token is workspace-scoped, so nothing needs to say which workspace this is; query `teams { nodes { id key name } }` and use the single node. Every other identifier in that recipe — state, label, project — was already resolved at runtime, so team lookup was the one deviation and the one defect. More than one node is genuinely ambiguous: report and hold, with `tracker_address.team` as the override for that case alone, the same shape the recipe already uses for a custom or renamed workflow state.

**`repo.linear`'s retirement, and why it is recorded here.** #561's declared retired-key list is maintained by one trigger: *any shipped decision that retires a key*. This is that trigger, and #592 is the shipped decision it names, so `repo.linear` joins `loop.engine_timeout_seconds`, `loop.review_model` and `loop.unconditional_review_cycles` in the list `--refresh` reports. Nothing is deleted from a consumer: a repo keeping `repo.linear` as a documentary pointer to its workspace URL is unaffected and simply carries an ordinary unread key. This was the one item folded into #592 whose original form — report *every* unread key, classified retired or repo-owned — would have rebuilt the derivation #561 spent three review cycles refusing, and it was cut back to the one declared line at the design stage.

**Alternatives.** Reading `tracker_address.team` with a `repo.linear` fallback was rejected as two sources for one value. Reading a `tools.linear_team_id` UUID as a second accepted spelling was rejected for the same reason. Asking one consumer to add a key was rejected by the operator, who had ruled out consumer edits for this item.

### Decision: The design rule and its Codex twin join the created-where-absent set

*Decided by the operator 2026-09-08, narrowed from the audit's original form. Amended 2026-09-11 by #643: the placeholder clause in* **Decision** *is retired and rewritten in place below. The created-where-absent set, the write-the-missing-one-from-the-present-one rule, and the `blocked` divergence row all stand.*

**Context.** The design rule was init-only: a repo declaring `layers.design_system: true` and hydrated before the rule existed received it never, and one consumer was measured in exactly that state — the layer on, no `.claude/rules/design-system.md`, no `design/AGENTS.md`. The audit also asked `--refresh` to report a *diverged* twin, on a premise a 2026-09-07 grounding falsified: the other consumer's two files differ deliberately. The operator's own re-grounding overturned that finding — #547 redefined `design/AGENTS.md` as the byte-identical Codex twin below the first `##`, so the difference is staleness against the current template rather than a correct arrangement, and byte-equality of the shared region is a mechanical check rather than a judgment.

**Decision.** Seeding joins the **written only where absent** set, never the regenerated one: where both files are absent, write both from the template; where one exists, write the missing one from the **present** one, so a twin is never born diverged from a sibling the repo has since edited; where both exist, write nothing and report a shared-region divergence as `blocked` with the offset of the first difference. The frontmatter is written from `harness.yaml` alone, one glob for each path key the repo declares and has, and a run with no key to write from seeds no rule at all — see *Decision: A seeded rule's globs come from `harness.yaml` alone, and no glob means no rule* below. Until 2026-09-11 this clause read that `paths.design_system` fills the first `paths:` glob while the second, `<ui-source-glob>/**`, is carried through as the placeholder it is and reported by name, because this plan runs no interview and a guessed glob loads the rule where it does not belong or nowhere at all. A consumer received that file and the rule loaded nowhere: reporting a placeholder is not sufficient for an artefact that is inert rather than broken-looking.

**Consequences.** This is the second reach into a repo-owned region after the configuration move, and it is narrower than that one: it creates a file that is absent and never touches one that exists, so no repo-owned bytes are at risk. The `blocked` row is new behaviour for a repo whose twin has drifted — a refresh that used to complete now waits on an operator answer — which is a cost paid to make a stale twin visible at all.

### Decision: Rewrite a positively-identified managed helper in place, wherever the consumer keeps it

*Retired 2026-09-09 by ADR 0022 point 1, built as #621: the plugin owns no executable inside a consumer, so there is no managed helper to locate or rewrite. Kept as history.* *Decided at the design stage of #592, 2026-09-08. Reviewed and affirmed at the certifying review, with the cost below named rather than narrowed.*

**Context.** One consumer vendors the managed trio under `scripts/gate/`, not flat under `scripts/`, and pins the three files by SHA-256 in a test of its own. `--refresh` managed only the flat paths, so that repo ran 7.0.0 helpers under an 8.0.0 plugin — the runner still exporting the retired literal `1`, the reader lacking the queue defaults — and nothing in the plan could see it. The obvious fix, parsing the helper's path out of `commands.verify`, cannot work there at all: that repo declares `npm run verify`, two hops from the invocation.

**Decision.** Locate the pair by **positive content identification** — each file's own opening bytes identify it as the plugin's — and rewrite a differing one in place at wherever the sweep found it, after reporting any tracked file that pins its current hash and never editing that file. A retired banner spelling joins the identification list rather than replacing the current one, because a rule keyed only on the current spelling stops firing for every repo materialised under the old one.

**Why a Decision and not an ADR.** `refresh.md`'s invariant paragraph says *nothing derives a destination from what a consumer's file says*, and that clause is **not** breached: a location found by reading the plugin's own bytes is not a location a consumer's shim, manifest or configuration claimed, and the step says so where it makes the identification. What the change does strain is the neighbouring clause in the same paragraph, *every path written is a fixed literal relative to the workspace root*, which no longer holds, and the enumeration of gate paths above it, which still lists only the flat ones. Measured at the certifying review by a fresh context executing the whole document against the relocated-pair case: it wrote the located pair without hesitation and never read the invariant as a bar, so the imprecision is inert in execution. Recorded rather than reworded, on this repo's stated acceptance of an imprecise message over a review cycle spent on one.

**The cost, named.** The precondition genuinely widened. On the flat path `--refresh` materializes the current helper only over one **byte-identical to a released Harness helper** — a test that leaves a locally modified helper alone as consumer-owned. On the located path it rewrites on **any** byte difference, so a consumer that has patched a vendored helper while leaving its banner intact loses that patch. Three things bound it. The write is working-tree only and reported as `rewritten` before the operator commits, so it is one `git checkout` from undone. No such patch exists in the fleet today: measured at this review against the plugin caches under `~/.claude/plugins/cache/harness/harness/`, the relocated pair hashes byte-identical to the released 7.0.0 helpers and the flat consumer's `gate-marker.js` to the released 8.0.0 one, so both vendor released bytes exactly and neither carries a local edit. And the pinned-hash sweep means a repo asserting its helper's bytes is told what changed rather than discovering it at its next gate. The narrower rule was available and not taken — requiring byte-identity to *some* released helper on the located path, as the flat path already does. The same measurement shows it would have admitted the one real case this ticket exists for, so the widening bought nothing that was needed; this entry is what it was traded for, and narrowing it later costs one clause.

**One case the rule states in only one direction.** A manifest beside the located pair declaring `"type": "commonjs"` is reported compatible and current. The rule does not say what to do with an incompatible one, where the flat path's safety test would have refused — a gap left standing because the flat test is skipped once the pair is located, and because the one measured relocated manifest declares CommonJS.

### Decision: The Codex adapters are plugin-owned per file, identified by their marker

*Decided at the design stage of #601, 2026-09-08. Recorded at the certifying review.*

**Context.** `refresh.md` placed "the Codex-adapter set" in the **Regenerated** — plugin-owned — set, while `SKILL.md`'s step 8 called the same files "repo-owned host adapters". Under the second reading `refresh.md`'s claim that the configuration move is *the plan's one reach into a repo-owned region* is false, because every refresh also rewrites marked adapters. Both sentences were load-bearing, so one had to change, and an executor meeting the two had no way to choose.

**Decision.** A file in `.codex/agents/` whose first line carries one of the plugin's markers is plugin-owned content vendored into the repo, and `--refresh` rewrites it to the plugin's current bytes. Any other file there is the consumer's and is retained. The directory is repo-owned; ownership of each file is decided by positive identification, never by location. `SKILL.md`'s "repo-owned host adapters" is the sentence that changed.

**Alternative rejected.** *Repo-owned once hydrated, like `.claude/rules/`* — `--refresh` would create an absent adapter and never rewrite one. The adapter body mirrors `agents/<role>.md`, which changes every release, so every hydrated repo's Codex dispatch would freeze at hydration-time content with no signal that it had, and `tests/unit/test_codex_agent_adapters.py` holds the two copies of each role's body in a correspondence no repo-owned file can be held to across a plugin update.

**Consequences.** `refresh.md`'s "one reach into a repo-owned region" becomes true as written and needed no edit. The cost is that a consumer who edits a marked adapter loses those edits at the next refresh, reported but not preserved; the escape hatch is to delete the plugin's marker line, which converts the file into a collision the plan retains, and the shipped text says so in the same sentence rather than leaving it folklore.

### Decision: The gate-ignore markers are never written into a consumer's `.gitignore`

*Decided at the design stage of #601, 2026-09-08. Recorded at the certifying review.*

**Context.** `SKILL.md` presents the four gate-ignore patterns inside `<!-- harness:gate-ignore:begin -->` / `:end` and instructed a run to wrap the lines it appends in that block's begin/end comments. `#` is `.gitignore`'s comment character, so those two lines written literally are patterns rather than comments, and this repo's own `.gitignore` shows the intended form was `#`-translated instead — a third live reading. Meanwhile the merge rule already decided membership by each pattern's own presence, never the block's presence as a unit, so idempotence rested on the per-pattern test and on no marker.

**Decision.** A run appends the absent patterns and nothing else, and never writes a `harness:gate-ignore` marker into `.gitignore` in either spelling. The begin/end comments delimit the block inside `SKILL.md` — which is what *machine-identifiable* names, and what `tests/unit/test_init_gate_ignores.py` reads — and are a source-document delimiter rather than an artefact.

**Alternatives rejected.** *Write them, `#`-translated* — no reader consumes a marker in a consumer's `.gitignore`; a wrapped subset invites exactly the block-as-a-unit membership test the merge rule exists to refuse, since a partial run wraps two of the four patterns while the others stand elsewhere; and it needs a second rule nothing else needs, for where a later run's new pattern goes. Bytes with no reader, whose meaning decays at the next run, are inventory (P2). *Write them as the HTML spelling stands* — two junk ignore patterns in every hydrated repo, permanently.

**Consequences.** `.gitignore` takes one of three rows — `absent | written`, `present, gaining <n> patterns | rewritten`, `present, every pattern already ignored | retained` — and no marker state. The per-pattern test is now the only thing that has to be true for idempotence, which it already was. `tests/unit/test_init_gate_ignores.py` and this repo's own already-marked `.gitignore` block are untouched: the decision governs what a run writes into a consumer, not what either file contains, and the guard's two enumerations still have to match.

### Decision: The plan is a report, and no run waits for a turn

*Decided at the design stage of #601, 2026-09-08. Recorded at the certifying review.*

**Context.** Step 1 stopped "until they have said which block is the configuration", the closing paragraph offered to write the provenance key, and every `blocked` row waits on an operator — but nothing said whether a caller with no operator turn presents the plan, waits for an answer, or writes on silence. The `CLAUDE.md` derivation's *Expand without asking* was the one place the reasoning had already been done.

**Decision.** Reporting the plan is the run's last act. Nothing in a run waits for a turn and no caller is asked a question: a question the plan cannot answer is a `blocked` row carrying what is needed, an offer is a `retained` row carrying the exact bytes and the acceptance that would trigger the write, and silence is a decline rather than a consent, costing nothing because the next run offers again. What licenses acting without asking is positive identification — the bytes at risk are the plugin's by declaration or content, and the target shape is settled; repo-authored bytes at risk, or two plausible readings, license an offer or a block instead. That discriminator is what six of #601's seven cases fall out of, rather than each being legislated separately.

**Alternatives rejected.** *Write the provenance key unasked, generalising the pointer expansion* — `.claude/settings.json` carries the host's enablement and permissions, and a repo that deliberately removed the marketplace key would have it re-added on every refresh with no way to win. First-time setup writes it because hydration is the operator's own act; a refresh is not, and the asymmetry is deliberate. *Have a non-interactive caller wait, or refuse to start* — it converts a complete report into no report, the outcome an operator can act on least.

**Consequences.** Every state a run can reach ends in a row an operator reads later, so a scheduled or headless invocation is as useful as an attended one, minus the acceptances. Step 1's "stop before any write, not before the rest of the plan" became an instance of the general rule rather than a local carve-out, and the `blocked` action's definition moved from "before the plan is complete", which read as though the run halts, to "before this path changes".

### Decision: A seeded rule's globs come from `harness.yaml` alone, and no glob means no rule

*Decided at the design stage of #643, 2026-09-11. Recorded at the certifying review.*

**Context.** Two shipped texts answered one question differently. `hydrate` step 5 told a run to replace the template's two placeholder globs with the design directory and the repo's UI source paths, asking once and recording the answer in the yaml; the *created-where-absent* decision above told its path to carry `<ui-source-glob>/**` through as the placeholder it is and report it by name. Neither could be honoured, because `templates/harness.yaml` carried no key for either directory: the answer step 5 named had nowhere to go, and the placeholder it was told to substitute had nothing to substitute from. `nano-erp` hydrated with `layers.design_system: true` and received `.claude/rules/design-system.md` still carrying the literal `<ui-source-glob>/**`. A path-scoped rule loads by its globs and by nothing else, so the rule bound at `design/**` and never once loaded on `frontend/src`, the surface it exists for. The consumer report on #643 records two days and five UI commits before a human went looking, with nothing red and the file's own preamble telling its reader the globs had been filled.

**Decision.** Step 5 writes the rule's `paths:` frontmatter from `harness.yaml` alone — one glob, `<directory>/**`, for each of `paths.design_system` and `paths.ui_source` the repo declares **and has** — and asks nothing there, because step 2 is where the interview happens and no run edits a `harness.yaml` it did not write. One glob seeds the rule bound to that directory and reports which key was missing. None writes no rule and reports the path `blocked`, naming both keys: a rule whose frontmatter binds nowhere is worse than an absent one, because nothing goes looking for a file that says it is loaded. `templates/harness.yaml` gains `paths.design_system` and `paths.ui_source` as the canonical home for the answer, commented out, with the instruction to uncomment and fill them where the layer is on. The Codex twin takes the same gate — the directory it lives in *is* `paths.design_system`, so it is written only where the repo declares and has one.

**Alternatives.**
- *Keep the placeholder and report it* — the observed defect. A report line does not reach an artefact that is inert rather than broken-looking, and the seeded file contradicts the report in the reader's own hands.
- *Guess the UI root from the tree* (`src/`, `app/`, `frontend/src`) — a wrong glob is the same dark rule with no report at all, and nothing at seeding time can falsify the guess.
- *Ship the two keys live, carrying placeholder values* — refused on measurement of the one reader. `scripts/harness-config.js`'s `blockMap` returns `null` for the whole map as soon as a single entry is unreadable, and both spellings an unfilled key attracts are unreadable to it: a `{placeholder}` value opens with a yaml indicator it refuses, and a block sequence under the key breaks its one-indent rule. Either would take `paths.tests` down with the map, and `paths.tests` is what arms the test lock. A commented key reads as absent and costs nothing, which is already the idiom of the commented `# staging:` key under `branches:` in the same template.
- *Refuse the whole design layer whenever either key is missing* — admitted by the criterion and rejected: it discards a correct rule. A repo declaring only a design directory gets a rule that binds correctly to that directory.

**Consequences.** `tests/unit/test_template_rule_globs.py` holds every glob declared in `templates/rules/*.md` to a path-shaped value, reading both operands from the git index, with three floors so that a renamed, moved or reshaped template cannot pass by leaving the subject assertion nothing to read. It refuses the *shape* a placeholder has, never the substitution: a `design/**` no run rewrote is indistinguishable from one a run filled, and the template ships that real `design/**` because the per-file floor requires it to declare a glob the guard can read. The residual is narrower than the placeholder it replaces and it announces itself — the seeded preamble now tells its reader that a directory not listed above is one the rule never loads in, and to add a glob for it. Substitution stays guidance, verified by use.

For a consumer already hydrated, step 3 retains their `harness.yaml` whatever it says, so a repo with the layer on and neither key reaches `blocked` at step 5 until an operator adds the keys by hand. Nothing they own is touched: a seeded rule is repo-owned, so an existing one is never overwritten and what changes for such a repo is a report row rather than a file. That gap is the whole content of this cycle's version class, which is **major**. Hydrating with `layers.design_system: true` and no `paths.design_system` used to write `.claude/rules/design-system.md` and now writes nothing, which is the compatibility grammar's changed refusal reason, and a major reaches a consuming repo as a decision rather than an auto-pull. Both plugin manifests and all three `spine:generated` markers carry `12.0.0` at this tree, over the `11.2.0` `origin/main` carries.

### Decision: The cord's claim is tracker state; host and git state decide same-host exclusivity

*Decided at the design stage of #664, 2026-09-15.*

**Context.** One defect downstream produced two separate failures on 2026-09-12, and the records of both are on the tickets themselves. **One defect was filed as two cords:** CAL-1721 at 01:51 from one run's landing gate, CAL-1722 twelve minutes later from a `/routine` tick gating the base, both P1, both the same `act()` race; CAL-1722's own record names CAL-1721 as having been "filed independently... from a landing gate that hit the same defect". **Then one cord was repaired twice:** CAL-1721's record says it "was picked up by a concurrent `/routine` tick that did not see it had already been taken — it was In Review and unassigned, so nothing on the board said a run held it", and that tick reviewed the same branch to PASS in a fresh context, arriving minutes after the landing. Two branches, two reviews, two landing gates, one race. The second record is this decision's case in the affected run's own words: it read the board, saw a state, and had nothing to read that said a run held the ticket. Three open tickets reach that outcome from different sides — #664 is the cord ticket's own state, #660 detects another live worktree or run for the same ticket across worktree roots preferring host and git state over a lock service, and #661 fails closed when the cord read itself is unverified. P0 refuses a second defence sharing an operand with the first, so the allocation is stated once here rather than settled twice at two build times.

**Decision.** The **cord ticket's own tracker state** decides whether a run performs the repair, and it is the only signal that crosses a host boundary. **Host and git state** decide whether a second run on *this* host builds a ticket it already has a worktree or a branch for, and they never reach the tracker for that answer. The two share no operand: one is a comment on a board any container can read, the other is a directory and a ref on one disk. They share no scope either. The claim covers the cord alone, because the cord is the one ticket discovery reads in every state and therefore the only one that can be picked twice; every other ticket is already excluded from a second pick by In Progress (`work-discovery` → *The queue*).

**What it refuses.** #660 reading or writing the claim, or any tracker field, to decide host exclusivity — a network read is not the cheapest evidence for a fact on disk (law 1). #664 probing worktree roots, lock files or `.harness/run.json` — none of the three is visible to another host. And either ticket claiming to deliver exclusive ownership: neither does, and both are cheaper than the lease service that would.

**Neither subsumes the other, and one question is left open rather than answered here.** #664 does not cover an operator-named `/build` on a ticket a second local agent already holds; the claim covers the cord alone. What #660 would have caught in the observed case is **not established**: neither record says whether the colliding runs shared a host, and the only account either gives of why the second run proceeded is that the board carried no ownership signal. So the two failures divide cleanly by mechanism — the twin search answers one defect filed as two cords, the claim answers one cord repaired twice — but the host question is #660's design stage to settle, and it should settle it on a measurement rather than on this block. Two facts bound that work without prejudging it: a same-host second build already collides on `git worktree add` for a branch that exists, which refuses natively (P2, native first); and an unattended second pick of a *non-cord* ticket is already refused by In Progress, so what #660 adds is concentrated on the cord and on the attended case.

**Alternatives.** *A lock file or a lease service* — refused: it re-implements what a tracker already is, and adds a second thing that can be abandoned. *Ticket state alone, In Progress meaning claimed* — refused, and the observed failure is the refusal: the second tick saw In Review and could not tell an active handoff from an abandoned one. *An assignment-based claim* — refused: assignment is the hold signal the loop skips on (the spine's contract), so a claim written there makes a cord unpickable by construction. *The issue's `updatedAt`* — refused: every label edit and every unrelated comment refreshes it, so it measures attention rather than repair. *A claim on every ticket* — refused: In Progress already carries that for every ticket but the cord, and a second defence on one operand is what P0 names.

**Consequences.** A duplicate repair now costs an idle tick and a report instead of a build, a review and a landing gate. Nothing enforces the claim write: it is guidance a run performs, like the limit (P2 refuses a guard over prose), so a run that skips it leaves the cord looking unclaimed and the old behaviour returns for that cord. The claim is inert in a repo that declares no `loop.cord_claim_minutes`, which is what keeps this release a minor: an unchanged consumer sees no new refusal, and fail-closed there would read every claim as live forever and wedge that repo's queue behind one unclosed cord. #661 edits the same `work-discovery` section without colliding — it governs the read that finds the cord, this governs a second read on a cord already found — and if #661 lands first, the claim read inherits its fail-closed posture unchanged.

### Decision: An empty cord answer is trusted only where the read shows coverage and completeness

*Decided at the design stage of #661, 2026-09-17.*

*Amended 2026-10-13 (#774): the coverage half is retired, and completeness stands.* The operator decided at #774's capture that the cord is read positively. Only a bug whose priority reads back as P1 is the cord. An open bug with a blank priority, a Linear row priced `0`, or no board row at all reads as "not P1" and stops nothing. The reasoning: P1 is set deliberately at filing (`tracker` → *Dependencies and priority*), so a bug that has earned it carries it, and in practice the unpriced bugs that stopped ticks were minor ones. What survives of coverage is its set difference, which now names the unpriced open bugs in the tick's report instead of stopping the tick (`work-discovery` → *Name what the read could not price*). Completeness and its one re-read are unchanged. *A half you cannot read is itself a cord* still stops on the field as a whole: a refused call, or a Priority field the board read cannot find. The paragraphs below stand as the 2026-09-17 record, and two of their claims no longer hold. An open bug left off the board no longer "stops the line until it is placed": that accepted cost is reversed, and a P1 filed without a board row is now missed by the cord read, which #774 accepted at capture. A read answered by the wrong board scope, which *Context* names, is no longer a stop where the Priority field still resolves: it surfaces only as every open bug named unpriced. The version class turned on the reverse refusal, and is recorded under #774 below.

**Context.** The andon cord's read treated an empty result as proof of a clear line. One run received an empty answer while an urgent open bug existed, and the same query returned that bug later. Two mechanisms make a silent empty easy and both exit 0: a board read with no explicit limit truncates on a board that outgrew the default, and a renamed field, wrong option id or wrong board scope answers "empty" with the same status as a clear queue. The cord's two halves also arrive over two transports on GitHub — labels by issue, priority by board, since Projects v2 has no REST API — so the halves can disagree while both succeed. The shipped rule covered a read that *announces* failure and said nothing about one that succeeds and returns nothing.

**Decision.** The cord read asks for the open queue with its priorities and finds the cord in it, never asking the server for the matches. An empty answer is trusted only where the read shows **coverage** — every open bug *in the queue* carries a priority that reads back — and **completeness** — no call the check made stopped at a limit it was given. A run re-reads before it stops, since both anchors fail in ways one more call clears. An answer that cannot show both is a half that could not be read, which the existing rule already makes a cord, so the disposition is stated once and inherited rather than restated.

**Coverage is a comparison, and that is the part a first draft got wrong.** Written as "every open bug *in the read*", the anchor quantifies over the rows returned and therefore reads *pass* in exactly the scenario it exists for: a bug the board never received is invisible to any check made only against the rows in hand. A fresh-context probe executing the drafted text found this, having answered the scenario correctly only by falling back on the sentence after the anchor. The anchor now names both counts — the open queue, and the set the read priced.

**Alternatives.**
- *A second confirming read, or a known-open canary ticket* — a second monitoring mechanism, and on GitHub it anchors the issue transport while the observed failure was on the board. The ticket's own Approach suggested resolving the run's own ticket; it does not reach the failing half, and `/routine` runs the andon check before it holds any ticket.
- *A tracker health probe or service* — scoped out on the ticket, and P0 refuses a mechanism where a property of the existing read serves.
- *Treat every empty answer as a cord* — stops every clean tick; the rule would be switched off within a release.
- *Coverage as "at least one overlapping row"* — cheaper, and blind to the case that happens: a board holding some issues and not others returns rows, readable priorities and an overlap while leaving open bugs unpriced.
- *A guard over the guidance* — refused by ADR 0017 D5 and law 2. The evidence is the evals, used.

**Consequences.** A repo whose board read is capped or partial now gets a stopped tick where it used to get a pick, and no configuration exempts it: the rule keys on nothing declared and fires on every tick, on every backend. That is a refusal reason no consumer has met, which is what this cycle's version class turns on. One cost is accepted rather than solved: an open bug left off the board stops the line until it is placed — the item-add-no-status trap made loud rather than a new failure. *Corrected at review, 2026-09-18:* a second accepted cost stood here — a repo whose tracker holds zero open tickets failing the coverage floor on its first tick. Coverage quantifies over the open bugs in the queue, so a queue holding none satisfies it vacuously; that sentence described the positive-control anchor this block rejects rather than the one that shipped. What an empty queue actually does is a residual the shipped text does not name, and the as-built entry above records it with the probe that measured it. The claim read gains no obligation: it names one ticket that must resolve, and the non-optional `--paginate` on the comments call already holds its completeness, so the block above expecting the claim read to inherit this posture is met without a second rule. `/routine`'s report gains the anchor that failed, so an operator reads a repair rather than "the tracker failed".

### Decision: `/build` establishes ownership by ordering, and the host signal carries no clock

*Decided at the design stage of #660, 2026-09-15.*

*Superseded in part 2026-09-30 (#731):* the base gate this block orders around no longer runs. Point 1's placement argument, grounding ahead of the gate so a red base cannot swallow the `/propose` redirect, now holds with nothing to be ahead of. Point 4's red-base disposition (remove the worktree, hold, stop, whether or not a repair is in flight) is replaced by `worktree-isolation` → *A red base*. The out-of-scope case under *Consequences*, a cord repair refused by its own red base, is resolved: no base gate refuses it, and a run meeting a fix-lane-sized red repairs it on its own branch. Points 2 and 3 stand.

**Context.** `/build`'s setup ran, before this decision, in an order nothing chose: grounding sat fourth, telling the run to check every fact "against the code as it is *now*", and the worktree was cut fifth — which is where the setup path's only `git fetch` lives, under `skills/worktree-isolation/SKILL.md` → *Creating the worktree*. The steps are named rather than numbered here because this decision renumbers them. Grounding therefore reads whatever the checkout last saw. It failed twice on this ticket alone — once reading the #664 Decision block as absent because the checkout was two commits behind it, and once, recorded on the ticket at 03:27, reading the ticket's own central claim as false because the checkout predated the test that landed it. Step 1 has the mirror problem in the other direction: it writes In Progress and a comment onto the ticket *before* anything looks at the host, so a second attended `/build <TICKET>` marks a ticket another run holds and only then meets `git worktree add`'s native refusal at step 5. Two writes onto somebody else's ticket, and a board state that names the wrong run, are the cost this ticket can measure on this host. Whether the duplicate build the ticket was filed from shared a host stays unestablished — both primary records are silent, the ticket's own 02:19 comment says so, and nothing below claims that case.

**Decision.** Three of the four criteria are answered by moving a read, and none of them adds a signal.

1. **Grounding moves inside the worktree**, to sit between the worktree cut and the base gate rather than ahead of both. The ticket's own 03:27 comment considered this reorder and did not recommend it, preferring a `git fetch` at the existing step 4, and that preference was reversed on 2026-09-15 against a demonstration rather than an argument. **A fetch does not move a working tree.** It advances `origin/<integration>` and leaves the files on disk where they were, so a grounding sub-agent reading those files still reads the stale bytes — measured in this ticket's own build session, where a fetch put `origin/dev` at `2a203a5` while the checkout stayed at `4f6a27d` and the #664 Decision block this design depends on read as absent from disk. A fetch satisfies AC-1's wording and not its purpose. The reorder is what puts current bytes under the sub-agent's ordinary `Read`, which is the only instrument it is certain to use. The worktree is cut detached at the fetched integration tip, so grounding there reads the exact bytes the branch starts from, which is stronger than a fetch performed near it in time. The grounding sub-agent is given that directory. The `/propose` escape at the end of the step gains one clause: remove the worktree first, through *Cleanup*'s commands. **It sits ahead of the base gate rather than after it, and that placement is load-bearing rather than incidental.** Review cycle 1 found the reason: grounding placed after the gate makes a red base swallow the `/propose` redirect, which under the previous order was reachable whatever the base's colour, and leaves a ticket held on a red base carrying no grounded spec where it used to carry a complete one — a changed refusal reason and a changed output, which is the major clause. Ahead of the gate, both return to what they were, and the cost the ticket's own 03:27 comment objected to shrinks with them: a run that redirects to `/propose` now spends a worktree cut and no gate run at all.
2. **The twin question is asked before the first tracker write.** `skills/worktree-isolation/SKILL.md` → *Creating the worktree* already runs `git worktree list` and matches each entry to a ticket; that walk gains a second question — does an entry carry **this** task — and a sentence placing it before the run starting the task writes anything anywhere. `/build` step 1 consults it in the same slot that already holds "check the andon cord **before any tracker write**". An entry matches on its directory's task segment or its branch's leading segment, as a delimited token rather than a substring: `harness-66` and `harness-660` differ by a delimiter, and a substring match would refuse the wrong run.
3. **A matched entry routes; it does not refuse.** Where a run may be live in it, `/build` stops before the transition and reports what it found — the path, the branch, and what that worktree's `.harness/run.json` last recorded. Where the directory is an ended run of the operator's own, this is a resume, and `/build` section 4's *Resuming a held or deferred ticket* already owns it: recover the branch, carry `run.json` across, remove the old directory. Nobody adjudicates live-versus-abandoned from the file, for the reason below.
4. **A red base asks who is repairing it before it files anything.** `tracker` → *The andon cord* already obliges a search keyed to the failure before a P1 is filed at a gate; *Gating the base*'s Red bullet performs that search **first** and lets it pick what gets written. An open cord for that failure carrying a **live** claim is a repair in flight: file nothing, add the evidence to that cord, and hold this task naming the cord and the age of its claim. No open cord, or one whose claim is absent or stale, keeps today's outcome exactly — file or extend, then hold. **Both branches end the same way**, and that is the scope decision rather than an oversight: the worktree is removed, the task is held, and the run stops. What the claim changes is the *writing*, never the disposition — one cord gains evidence instead of the board gaining a twin. Where the repo declares no tracker or no `loop.cord_claim_minutes`, there is no repair signal and every red base is unowned, which `tracker` already says to name once in the report. **This came out as one clause rather than a mechanism, and the composition is why.** Measured at build time with a discriminating pair of fresh-context probes: a run given `worktree-isolation` *and* `tracker` already searches by failing test, files nothing, adds its evidence to the cord and holds — #664's rule composes to the right answer on its own. A run given `worktree-isolation` alone files the twin, and says why: "this file is simply silent on what precedes the filing." The defect is a producer whose Red bullet says *file a bug* flatly, not an absent rule, so what it needs is the pointer, not a second copy of the search.

**This is not a second defence, and it does not re-open #664.** `git worktree add` refuses a colliding path natively and keeps doing so; nothing here duplicates that operand, because the change is the moment the read happens rather than a second reader. And the block above refuses "#660 reading or writing the claim, or any tracker field, to decide host exclusivity". Points 2 and 3 honour that: they reach no tracker at all, and answer from a directory and a ref on one disk. Point 4 asks a different question. "Is somebody already repairing this red base" is cross-host by construction and has no answer on disk, so the claim is the only instrument that can carry it, and reading it there is that block's intended consumer rather than a breach of it.

**Blast radius, stated rather than implied.** `git worktree list` reports the worktrees of **this clone**, wherever on disk they sit. A second clone of the same repository on this host has its own list and is invisible to this one; so is a container, and so is another host. A worktree whose directory and branch both fall outside the naming convention is unmatchable and is left standing, which the reclaim rule already says — the host's own `agent-*` worktrees are that case. A branch with no worktree is not a live run and is not matched; it still collides natively at `git checkout -b`. What crosses a host boundary is unchanged: In Progress for an ordinary ticket, the cord's claim for the cord. #660 adds no cross-host coverage and claims none.

**Why the host signal cannot silently become a permanent lock.** It carries no clock, so nothing declares it dead and nothing declares it alive. A bound over `run.json`'s `updated_at` was the obvious candidate and is refused on what the field measures: it advances at stage boundaries, and a gate run or a review cycle is silent for tens of minutes, so any bound safe against a live run parks an abandoned directory for the same tens of minutes — the flaw #664 named in the issue's `updatedAt`, one level down. The signal is a directory, which three existing paths already remove without help from the run that made it: the reclaim at the next cut once the ticket closes, *Cleanup* on a task that ships, and the resume rule. Nothing unattended ever waits on it, because In Progress and In Review already exclude a second unattended pick and the cord is the one exception, whose own staleness bound has already decided the question before a directory is reached. Every path that meets a live-looking twin is one a human invoked, and the report hands that human a path they can list and remove. A false positive costs one report and no state at all, against the two tracker writes it replaces. The residue it keeps is the one #610's reclaim exists for: a directory left by a dead run on a ticket nobody resumes answers "this host holds it" until the ticket closes. Its bound is the ticket, not a clock. No configuration key is introduced, so a repo that declares nothing sees exactly what every other repo sees.

**Alternatives.**
- *Cut the worktree before the transition and let `git worktree add` refuse natively* — the smallest change of all, and refused. It puts a whole base-gate run between deciding to build and writing In Progress, and In Progress is what refuses a second **unattended** pick across hosts. Trading a cross-host protection for a same-host one is the wrong direction for the defect on file.
- *A staleness bound, new or borrowed from `loop.cord_claim_minutes`* — refused above on what `updated_at` measures. Borrowing compounds it: one number would then mean a tracker claim's age and a directory's, and a reader has no way to see that they are two subjects.
- *A lock file, a lease, or a PID in `run.json`* — refused. #664 refused the first two as a second abandonable artefact; a PID adds a signal that survives a reboot as a false positive, and ADR 0022 point 1 forecloses the plugin-owned executable that would reap it.
- *Ground against `git show <remote>/<integration>:<path>` and leave the order alone* — refused. It makes every grounding read indirect while leaving the sub-agent's own file reads, which are the failure, pointed at the stale checkout.
- *A bounded wait loop on a repaired red base* — refused. Only an attended run reaches that branch, since an unattended tick stops at the andon check before it ever cuts a worktree, so the bound would have no reader. The operator's presence is the bound.
- *A guard asserting the new setup order* — refused: law 2's subject is code, and a predicate over a markdown ordering is #511 again.
- *A new `skills/build/evals/evals.json`* — refused. The judgment under test is `worktree-isolation`'s in both new branches, and that file already exists.

**Consequences.** Setup runs: ticket read, cord check and twin question, transition and hold clearance, the clarification refusal, the detached worktree, grounding, the base gate and the branch cut, the version raise, `run.json`, the review engine. Two costs come with it, and a third was considered and designed out. A grounding that redirects to `/propose` has spent a worktree cut it did not need — cheap, and cheaper than the gate run an earlier draft of this block would have spent on it. And `git worktree list` is read twice in a `/build` — once for the twin question, which needs no tracker read, once for the reclaim walk, which needs one per entry; they are two questions of different cost, not one read duplicated. The third is the one review cycle 1 caught: placing grounding *after* the base gate would have saved the grounding tokens on a red base, and changed a refusal reason to do it.

One case stays out of scope by the ticket's own words and is recorded rather than built: a run repairing a red-base cord meets its own defect at the base gate, and *Gating the base* as written tells it to remove its worktree and hold its own ticket, which would leave that cord unrepairable. Allowing work on a red base is the ticket's stated exclusion, so this design leaves it untouched and names it for a ticket of its own.

The evidence is review plus use. Two eval cases go into `skills/worktree-isolation/evals/evals.json` — a twin worktree found before the tracker write, and a red base sorted by whether a live claim exists — and each new branch also takes a fresh-context probe against the shipped prose during the build, with a control that must answer differently against the pre-change text. Nothing here is verified by a wording predicate.

**The version stays at this cycle's minor, and point 4 is scoped so that it does.** The design as first drafted let a `/build` meeting a red base under a live claim wait, re-gate and go on to build. That is a call that used to be refused and now succeeds, which `skills/review-discipline/references/certifying.md` puts squarely in the major clause, and the reading was **major, `13.0.0`**. The operator took the other option on 2026-09-15: **scope point 4 to the writing and leave the disposition alone.** The reasoning is the consumer's, not this repo's — major reaches a pinned consuming repo as a decision rather than an auto-pull, so `calibrate` and `nano-erp` would sit at `12.x` until somebody moved their pins, and the half of point 4 that costs that is not the half the downstream case measured. What was measured is one defect filed as two cords; what the proceed-and-rebuild would add is a convenience for an attended run that can re-invoke `/build` itself. So the cycle stands at `12.3.0` across `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, `AGENTS.md`, `CLAUDE.md` and `templates/spine.md`. **That claim is owed per point, and the first draft of this paragraph owed it and did not pay** — it accounted for points 2 and 4 and never asked what point 1 did, which is the finding review cycle 1 returned. All four, then. **Point 1** reorders `/build`'s setup and, placed between the worktree cut and the base gate, changes no call's outcome: a `/propose` redirect stays reachable whatever the base's colour, a red base still holds the task and stops, and the ticket it holds still carries the grounded spec it carried before. Placed *after* the gate it would have changed both, and that is why it is not placed there. **Point 2**'s twin stop intercepts a call that already ended in a `git worktree add` fatal, so nothing that used to succeed now refuses — it refuses earlier, and says why. **Point 3** adds no refusal at all; it routes to a resume path that already existed. **Point 4** changes what gets written and leaves the disposition identical on both branches, which is the scoping the operator chose and the reason it was chosen. **The dropped half is recorded rather than deferred silently:** a run that wants to build once the repair lands re-invokes `/build` on its held ticket, which is the resume path section 4 already owns. If that turns out to cost enough to be worth a major, it is a ticket of its own with the measurement attached.


### Decision: The run that dispatches a reviewer fetches the ticket; the reviewer makes no tracker call

*Decided at the design stage of #680, 2026-09-17.*

**Context.** `agents/reviewer.md` told the reviewer to work from the ticket **and
its comment thread** without saying whether the thread travelled as bytes or as
an instruction to go and fetch one, and a dispatched sub-agent read it as the
second. An environment variable is per-process, so a host that injects the
tracker key into the orchestrator leaves the sub-agent holding neither the
variable nor an env-file entry — the file was seeded from a committed
`.env.example` that never carried the line, because the host was supplying the
key. With no tracker access a reviewer can fabricate, stop, or accept the
orchestrator's restatement of the ticket. The third is the quiet one, and the
orchestrator that wrote the restatement cannot audit its own omissions. One
observed `/build` → `/promote` cycle against plugin 11.2.0 hit it on a Linear
repo: the reviewer reported the 401 as an access caveat rather than passing
silently, and the verdict was re-taken against the ticket fetched verbatim to a
file. It did not change, but it moved from resting on a summary to resting on
the tracker's own text, and the guidance got that outcome by luck.

**Decision.** The packet's one definition — `agents/reviewer.md` → *Your context
is the packet, and only the packet* — states that the description and the thread
arrive as data, fetched by the run that dispatches the reviewer, and that the
reviewer makes no tracker call of its own. Every dispatcher inherits the
obligation from the definition it already points at. The fetch is **issue-level**
(the description and the comments through `tracker`'s `open`, never a board
read), verbatim, and repeated per review cycle.

**Alternatives.**
- *A reviewer-side backstop declaring an unreachable tracker* — a second defence
  sharing the first's operand, refused on the ticket (P0). Once the bytes always
  travel, no case is left for it to catch.
- *Give the dispatched sub-agent its own tracker credential* — widens the
  credential surface, a protected area, to solve a problem the fetch already
  solves.
- *Restate the packet in `skills/build/SKILL.md`* — rebuilds one of the rival
  enumerations #640 retired.

**Consequences.** A reviewer never meets a 401 on a ticket read. A tracker the
*orchestrator* cannot read now stops the run rather than degrading the review
silently: attended it asks, unattended it holds the ticket. `/review` is amended
too, because the definition binds it — leaving it alone would have taken the
thread away from a `/review`-dispatched reviewer with nothing putting it back.
The reviewer's independence is now materially weaker than a fresh read, which
the ticket recorded at filing and accepted: the bytes are the tracker's words
rather than the builder's, which is the property the packet rule exists to
protect.

### Decision: The ticket travels as a gitignored file, and each dispatcher owns its own location

*Decided at the design stage of #680, 2026-09-17; the second half settled at
build time and recorded on the ticket.*

**Context.** Verbatim hand-over needs a transport. A file in the worktree and an
inline block in the dispatch prompt both work; they differ in what they cost and
in what they can silently lose.

**Decision.** `/build`'s fetch redirects the transport's output into
`.harness/ticket.md` in the worktree and the dispatch names that path. The bytes
never enter the orchestrator's context, so *verbatim* is mechanical rather than a
promise, and a long thread costs the orchestrator nothing. `/review` keeps no run
area of its own, so it states the same fetch and requires only a location outside
the reviewed tree, naming no path convention.

**Alternatives.**
- *Inline in the dispatch prompt* — simpler by one file and adequate on a short
  thread. It loses because the thread must pass through the context of the one
  agent in the run that must not paraphrase it, at a token cost linear in thread
  length paid twice, leaving truncation and tidying undetectable.
- *A tracked file in the worktree* — pollutes the tree the reviewer certifies and
  the gate runs over.
- *`/review` inheriting the fetch from the definition and stating nothing* — the
  design's recommendation, and reversed at build time. `/review` step 1 only
  *identifies* the ticket, so the command would have carried no fetch instruction
  at all while the criterion requires every orchestrator to fetch.

**Consequences.** The file depends on `.harness/` being gitignored, which
`run.json` already depends on, so no new assumption and no change to
`skills/build/references/run-state.md`: `git add -A` skips it, so it reaches
neither `reviewed_tree` nor the gate. It is not carried across a resume and is
recorded nowhere in `run.json` — it is re-derivable in one call, and a carried
copy would be stale by construction. The Codex reviewer, which runs from the
worktree in a read-only sandbox, reaches it unchanged. Neither command points at
the other: both point at the definition.

### Decision: The per-process credential clause is homed in `tracker`, and each transport qualifies its own no-key branch

*Decided at the design stage of #680, 2026-09-17.*

*Superseded 2026-10-03 by #733:* finding no key no longer decides anything. A host can hold the credential outside the session and add it to each request at its proxy, where it reaches every process whose requests leave through that proxy, so the inference this block wrote down, that a sub-agent finding neither the variable nor a file entry is looking at an orchestrator-only credential, is false there. `tracker` → *Shared rules* now says the backend, not the environment, says whether there is access: every process runs the transport's probe, *stop and ask* follows a failed probe in the process the operator is talking to, and a sub-agent whose probe fails reports and stops. Linear has no no-key branch left to qualify, and `github.md`'s clause now sends a sub-agent finding `GITHUB_TOKEN` unset to its two probes. What survives is the placement: the rule is homed once in `tracker`, and each transport carries only its own variable and probe. *#733* below records the decision; the block that follows stands as history.

**Context.** `tracker` → *Shared rules* said to stop and ask when the variable a
backend needs is missing, and `linear.md` and `github.md` said the same in their
own words. That is the one instruction a background sub-agent cannot follow, and
following it is how a run burns a cycle hunting a credential that was never
missing.

**Decision.** The clause is written once, in `tracker`'s *Shared rules*: an
environment is per-process, *stop and ask* is the rule for the process the
operator is talking to, and a sub-agent finding neither the variable nor a file
entry is looking at an orchestrator-only credential rather than a missing one,
which it reports and stops on. Each transport adds a one-clause qualifier at its
own no-key branch, naming its own variable and deferring the consequence to that
home.

**Alternatives.**
- *The full clause in both transports* — a second copy, in two files that have
  drifted from each other before (#640 found `codex-review.md` drifted from the
  reviewer's own list).
- *The clause only in the transports* — leaves `tracker`'s unqualified "stop and
  ask" standing against it, which is the contradiction the observed run met.
- *A pointer in each transport with the wrong sentence left standing* — the
  reader who reaches the transport file at 401 time reads the wrong instruction
  first.

**Consequences.** The transports name no consumer, so the repo's *a producer
names no consumer* rule holds: they say nothing about packets, reviewers, or
`/build`. Linear's half is unexercised on this host and is carried under the
existing `specs/harness-assumptions.md` entry rather than as a new one.

### What #655 stated, as built

Five roles — `architect`, `dev`, `harness-audit`, `reviewer`, `steward` — gained
one preamble sentence, added to both `agents/<role>.md` and
`.codex/agents/<role>.toml` for each, above the `#` heading: a `skills/...`
path in a role body resolves from the installed plugin's root, never the
consumer workspace. The sentence names no directory count, because the
mirrored body ships at two different depths — one level under the plugin root
in `agents/`, two in `.codex/agents/` — and `/harness:hydrate` step 9 vendors
the `.toml` copy into a consuming repo's own `.codex/agents/`, where the
plugin root sits elsewhere again. `reviewer-feature` carries no such sentence:
it references no `skills/...` path of its own and defers to
`agents/reviewer.md` in full (`agents/reviewer-feature.md` — "Read
`agents/reviewer.md` and follow it exactly"), so a second copy there would
duplicate the operand #640 already ruled against at the same site.

The decision is recorded in a new path-scoped rule, `.claude/rules/agents.md`,
bound to `agents/**` and `.codex/agents/**` — the mechanism this repo already
uses for guidance that matters in one part of the tree (spine, *Repo
principles*), so it reaches whoever next opens a role file without being read
by anyone else. It carries no Codex twin: this repo seeds a Codex-side twin
only for the design layer's rule, which `/harness:hydrate` step 5 writes into
the directory it scopes because Codex has no path-scoped rules of its own;
`.claude/rules/scripts.md` has none.

No new guard, per the ticket. `tests/unit/test_codex_agent_adapters.py::test_both_copies_of_a_role_carry_the_same_body`
already holds the two copies of each role in correspondence, and does so
live: splicing the sentence out of `agents/architect.md` alone (staged, then
restored) fails that test at the same assertion the commit names, printing
the two bodies' diff; restoring the file reproduces the original tree exactly
(`git write-tree` unchanged before and after). Guard-to-change: 0 : 5.

The plugin version stays at this cycle's `12.5.0`, raised at this cycle's
first ticket: the change adds no command, argument or refusal reason — a role
body reads differently, but nothing that dispatches it changes what it
accepts or returns.

### What #656 stated, as built

`MIGRATION.md` (316 lines) is deleted. Its subject — a consumer's move from the
pre-v5 lock-file install to the plugin — is complete: nano-erp adopted
2026-08-18, calibrate 2026-08-19, both recorded in the file's own *Edges from
performed migrations*, and no third consumer remains on the lock-file install.
Two rules the file carried outlive it and are rehomed rather than lost.

**The per-release rule** (formerly `## What a per-release section names`) moves
to `skills/promote/SKILL.md`, Altitude 2, inside *The loop* step 4 — the release
hop's "On green, publish" step, immediately after the sentence already stating
that the PR body carries the commit range and the gate evidence. ADR 0014
deleted the `changelog.d/` fragment system and derives the changelog from
commits at release; this tree carries no `CHANGELOG.md`, so the release-hop PR
body is, today, the only place a release's notes are authored, and the rule now
sits with the act it governs rather than in a document about migrating away
from a channel that no longer exists.

**The exit-code idiom**, plus the quiet-machine clause the same bullet carried
(*"gate the final run on a quiet machine: a contended run stacked a
load-induced subprocess timeout on top of a genuine defect"*), moves to
`skills/engineering/SKILL.md` → *Verification*, as one new paragraph ahead of
the evidence table. Both clauses were general verification practice rather
than migration-specific — three migrations hit the masked-red-gate failure,
the third recorded on the improvement ledger — so the shipped home reaches
every consuming repo rather than only whoever opened the migration guide. The
adjacent hazard the ticket flagged is closed in the same diff: `AGENTS.md:78`
and its `CLAUDE.md` copy read "capture to a file and read the tail" — one
misreading away from the `verify.sh | tail` that caused the failure — and now
name the trap explicitly ("never pipe the gate into `tail`, which reports
tail's exit status and masks a red gate"). Both spine copies changed
identically: `CLAUDE.md`'s first 88 lines remain a byte-exact copy of
`AGENTS.md` in full, verified directly rather than assumed. `templates/spine.md`
never carried the line — it lives in each repo's own section — so the template
needed no matching edit.

**`## Version pinning` is dropped**, not rehomed as a section. Its two standing
facts already live elsewhere: the retired per-file `guidance:` pins at
`specs/features/plugin-surface.md` → *One plugin, one version* (`:13`) and at
ADR 0017 point 1. The one clause nothing else in the tree stated — that a repo
diverging from a shipped skill forks it locally, and a repo-local fork shadows
nothing, it is simply also present — goes to `README.md` → *Install*, next to
where a consumer reads what they installed. `skills/engineering/evals/evals.json`'s
non-obvious-home example is re-subjected from "README or MIGRATION" to "README
or CONTRIBUTING" (`CONTRIBUTING.md` exists; the expectation keeps its point
with a live file) rather than repointed at a path this same diff deletes.

**Eight references are left as history and none is rewritten**, confirmed by
grep against the shipped tree rather than the ticket's own count (which had
drifted): five in `specs/features/plugin-surface.md` (`:1277`, `:1657`,
`:1668`, `:2248`, `:2249`), two in the accepted `specs/proposals/operation-nuke.md`
(`:170`, `:222`), and one in `assessments/2026-09-13-process.md` (`:99`). Each
is a dated record of what was true when written; an as-built record and a dated
assessment both say what was true then, not what is true now, so none of the
eight changed. None of the three files carrying them appears in this diff.

**Two residual notes, checked and left as found rather than folded into this
change.** Reading the deleted file's *Edges from performed migrations* in full
against the current tree turned up two more sentences that read as general
practice rather than migration edges — "`paths.decisions` may point at a file"
(a repo recording decisions in one document, e.g. its architecture-principles
spec, points the configured path there instead of scaffolding an empty
competing directory) and "a vendored or verbatim-snapshot tree is exempt from a
reference sweep, because rewriting one corrupts it." Neither is stated anywhere
else in the tree today (`skills/authoring/references/decisions.md` frames
`paths.decisions` as naming "that directory" throughout, and
`skills/engineering/SKILL.md`'s retirement-sweep guidance names no snapshot
carve-out). Both are narrow, low-traffic nuances rather than a contradiction in
the tree today, and this repo's own risk appetite treats a documentation
completeness gap of this size as an improvement rather than a blocker; they are
named here rather than silently dropped, for whoever next touches either
document.

**No new guard, per the ticket** (`0 : n`); the eval fixture is prose, verified
by review rather than a wording predicate (law 2). The plugin version stays at
this cycle's `12.5.0`: the change renames no command, changes no argument, and
changes no refusal reason — guidance content moves between shipped documents,
and nothing that dispatches a workflow changes what it accepts or returns.
Verified: `bash scripts/verify.sh` — ruff, mypy, 614 tests passed, 85.47%
coverage against the 85% floor, design-token drift guard clean.


### What #680 completed, as built

Seven files, guidance prose only, 40 lines added and 17 removed. The packet the
reviewer works from now arrives as bytes the dispatching run fetched, and the
reviewer holds no tracker credential at all.

**The definition carries the contract, and only the definition.**
`agents/reviewer.md` → *Your context is the packet, and only the packet* gains
one sentence: "The description and the thread arrive as data, fetched by the run
that dispatches you; read them where the packet points and make no tracker call
of your own." `.codex/agents/reviewer.toml` carries the same body byte for byte,
held by `tests/unit/test_codex_agent_adapters.py`, which reads both from the git
index. `agents/reviewer-feature.md` gains nothing: it defers wholly to
`agents/reviewer.md`, as #640 recorded, so the sentence binds the feature lane's
reviewer through the file it already reads. Nothing was added obliging the
reviewer to check its packet for completeness — a reviewer-side check would share
its operand with the fetch, which is the backstop the ticket refused (P0).

**Both dispatchers state a fetch and neither states a packet.** #640 collapsed
two rival enumerations into one definition plus two pointers; this ticket's
grounding found a third, `skills/review/SKILL.md` step 3, which #640 had missed
and which the filing's own AC-1 would have left standing. Step 3 now dispatches
"with the packet `agents/reviewer.md` → *Your context is the packet* defines" and
fetches the description and every comment through `tracker`'s `open`, handing
them over as a path outside the reviewed tree; its list of packet parts, and the
`.evidence/<TICKET-ID>/` path the repo's own `.claude/rules/design-system.md`
owns, are gone. `skills/build/SKILL.md` section 3 loses "the ticket goes over
**with its comment thread**, because an objection or a scope amendment filed
there is invisible in the body" — that rationale lives in the definition now —
and gains the mechanics of its own fetch: `tracker`'s `open`, issue-level,
redirected into `.harness/ticket.md`, re-fetched per review cycle, with a read
that cannot run stopping the run rather than dispatching a reviewer against a
restatement. Each dispatcher names the ticket as the object of an operation it
performs; neither says what a reviewer is entitled to read, so deleting the
definition's sentence would leave both silent on the packet's contents.
`skills/build/references/codex-review.md` is unchanged, as the design predicted:
the fetch is the orchestrator's, performed at stage 3 whichever engine reviews.

**`/review` departed from the design, and the departure is why it works.** The
design had `skills/review/SKILL.md` add nothing and inherit the fetch obligation
from the definition. `/review` step 1 only *identifies* the ticket, so silence
there would have left the command with no fetch instruction while the criterion
requires every orchestrator to fetch — the regression the design itself warned
about, arriving through the file it exempted. Step 3 therefore states the fetch
and withholds only the path convention, which is the half the design's reasoning
actually protected: `.harness/` is `/build`'s run area, and `/review` keeps none.

*Superseded in part 2026-10-03 (#733):* the per-process clause and both transport qualifiers described in the next paragraph are rewritten. *#733* below records what replaced them.

**The credential rule is homed once.** `skills/tracker/SKILL.md` → *Shared rules*
replaces "If the variable a backend needs is missing, stop and ask" with the
per-process clause: a host injects a key into the process it started, a
dispatched sub-agent inherits neither that variable nor an env-file entry, *stop
and ask* belongs to the process the operator is talking to, and a sub-agent
finding neither reports what it could not read and stops.
`skills/tracker/references/github.md`'s credential line and
`skills/tracker/references/linear.md`'s no-key blocker each gain a one-clause
qualifier naming their own variable and pointing at that home. Linear's
blast-radius bullet stops saying that sourcing "also reaches the reviewer a
`/build` run dispatches, which is told to read the ticket fresh from the
tracker": this diff makes that sentence false, and it named a consumer besides.
It now reads "It also reaches the run's ticket **reads**, not only its writes."
Neither transport mentions packets, reviewers, or `/build`.

**One missing recipe, and it was load-bearing.** `github.md`'s REST `open` row
mapped to `gh api repos/<owner>/<name>/issues/<n>`, whose payload carries a
comment **count** rather than bodies, and every `gh issue view` form goes through
GraphQL. On a GraphQL-refused host — the host this ticket's own evidence came
from — the fetch this change requires had no instruction at all. The `open`
section gains the paginated call, with `--paginate` marked as not optional
because the endpoint returns 30 comments per page and a long thread truncates
silently without it, and the REST table row points at it. Verified by execution
at review against this ticket: the issue payload's `comments` field returned `4`
while the added command returned four comment bodies with author and timestamp.

**No test is authored, and the diff is entirely prose.** ADR 0019 assigns prose
direct review or use in a representative scenario and refuses a predicate over
meaning; ADR 0017 D5 refuses a guard over prose. Law 2 does not apply — no
criterion here states a quantity about code. Guard-to-change is 0 : 57 lines
changed. The one existing guard in scope,
`tests/unit/test_codex_agent_adapters.py::test_both_copies_of_a_role_carry_the_same_body`,
reaches `agents/reviewer.md` by a tracked-files walk rather than by name and
holds the two reviewer bodies equal from the index; it passed over this tree.

The strongest end-to-end evidence is this ticket's own review. The run that built
#680 fetched the description and all four comments into `.harness/ticket.md` and
dispatched two reviewers against that path; both read the tracker's own bytes,
neither made a tracker call to obtain them, and the scope amendment that replaced
AC-1 and added AC-4 lives in the thread rather than the body. It is recorded here
rather than as a criterion, since a criterion whose evidence is the run observing
itself cannot fail cleanly.

The plugin version stays at this cycle's `12.5.0`, raised at this cycle's first
ticket (`node scripts/plugin-version.js` reports `already-ahead` against the
`12.4.0` on the release branch). The change renames no command, alters no
argument, and changes no refusal reason: a dispatcher performs one more read and
a role body reads differently, and nothing that dispatches a workflow changes
what it accepts or returns. Verified at certification: `bash scripts/verify.sh` —
ruff, mypy, 614 tests passed, 85.47% coverage against the 85% floor, design-token
drift guard clean.


### What #659 stated, as built

The test lock's membership stopped being one prefix and became **declared roots
times declared basename globs**. One file decides it —
`hooks/test-lock-guard.js`, 292 lines at `6fc1daf7` and 402 at this tree — and
two record it: `templates/harness.yaml`, which is what a consumer reads, and the
Decision block this change added to `specs/architecture-principles.md`. The guard
is `tests/unit/test_test_lock_hook.py`, which gained the rows below.

**`paths.tests` carries several roots inside the one scalar, comma-separated,
and `scripts/harness-config.js` did not change to read them.** `testRoots`
splits on commas and normalises each entry, appending the trailing slash **per
entry** rather than once to the whole value — the boundary a lookalike sibling
(`srcx/app.ts` against a declared `src/`) tests for, carried onto every entry of
the list. An entry empty after normalising is dropped; the row that pins that
holds the *composition* of the drop and the per-entry append, because an
undropped empty entry becomes `"/"` and matches nothing, while the catastrophic
value `""` is reachable only by losing the append. That distinction was found by
mutation, not by reading, and the correction is recorded below.

**`paths.test_files` is new, optional, and narrowing only.** Absent, every file
under a root is governed — the rule the hook shipped with, which is how an
existing consumer's refusals stay exactly where they were with no configuration
change. Declared, a file is governed only where its basename matches one of the
globs, anchored at **both** ends with `*` the single metacharacter: head-anchored
alone, `*.test.ts` would admit `foo.test.ts.snap`, and an unescaped `.` would
admit `unitXtestYts`. An entry carrying a `/` is a path glob this matcher does
not implement and is refused whole, which leaves the lock inactive and says so —
deliberately *not* falling back to blanket root coverage, because the fallback
that preserves protection is the one that refuses every production edit under a
declared source root on a typo, and a `PreToolUse` refusal cannot be cleared from
inside the hook.

**The reader was already loud and the hook was deaf.** `declaredPaths` reports
every source it cannot parse; the old `testRoot` passed no reporter, so an
unsupported spelling — a yaml sequence under `tests:`, an unhydrated `{tests/}`
placeholder — was indistinguishable from a repo that declares nothing.
`governedSet` now passes a latched reporter that writes through the hook's own
`failOpen`. Measured here on four synthetic repos: a quoted comma inside a flow
mapping (`paths: {tests: "tests/, src/", …}`) reads; an **unquoted** comma there,
and a `test_files` whose value is an empty quoted scalar, each take the **whole**
`paths:` map down and are reported — which is why the template's new comment
tells a consumer to quote the value in a flow mapping.

**AC-2 is met as "loudly" rather than as "fails closed", and that reading is
recorded rather than assumed.** The criterion reads *fails loudly instead of
disabling the lock*; what ships fails loudly **while** disabling it. The ticket's
own Problem paragraph names the defect as multiple roots *silently* deactivating
the reader, and the primary case is no longer a deactivation at all — a
comma-separated declaration now works. For the residue, an unreadable `paths:`
map, the lock has nothing to govern: the reader refuses that map whole, and a
guessed test root is the false-deny factory `declaredPaths`' own docstring
refuses. A naive fail-closed would refuse the edit to `harness.yaml` that clears
the error; the narrower true statement, which the Decision block's alternatives
carry, is that fail-closed is rejected as the catastrophic direction for a hook
that blocks work, not that no exempting form of it could be built.

**AC-4 ships as the `Delete File:` pin plus prose, and the design's `Move to:`
alternation was deliberately dropped.** AC-4's subject is a *governed* test being
moved or renamed, and every mechanism this hook sees already names that file:
`Write` names the destination, and an `apply_patch` header names the old path
under `Update File:` or `Delete File:`. `Delete File:` was in `editedPaths`'
alternation and untested, so the row pins it and the mutant that removes the
alternation kills it. The `*** Move to:` spelling could not be grounded anywhere
in this tree, and an alternation added on an unverified spelling would be a
guard over a guess. What stays open is the reverse direction — a move whose
*destination* is governed and whose source is not — and it is open only through
that unverified spelling. The rename this hook genuinely cannot see is the one
through `Bash`, which `specs/harness-assumptions.md` already records as a known
gap on the same row as the `sed -i` and heredoc cases.

**The run returned to its `tests` stage once, for a docstring.** Mutation
reported `empty-entry-kept` as SURVIVED, and the diagnosis was a false mechanism
claim rather than a weak row: the docstring said an undropped empty entry yields
a root of `""`. It yields `"/"`. The docstring now says what the row holds and
names the sibling that kills the catastrophic case. The diff between `e52917d5`
and `431bbab7` over `tests/` is that docstring and nothing else — no assertion,
fixture or parametrisation moved — and the hook's own comment carrying the same
false claim was corrected in the same commit.

**The retirement sweep.** `testRoot` and `underRoot` are gone and have no
surviving callers. `templates/harness.yaml`'s "one directory each, never a list"
comment is replaced by the multi-root and `test_files` instructions.
`scripts/harness-config.js`'s `declaredPaths` docstring names both keys and the
reason a sequence is refused. `skills/assess/SKILL.md`'s assurance-ratio row
warns that its `git ls-files '<paths.tests>*.py'` interpolation needs one
pathspec per root, since a comma inside one pathspec matches nothing and reads as
zero rather than as broken. `skills/build/SKILL.md`'s single clause about an
undeclared `paths.tests` becomes the AC-3 coverage report. In this record, the
hooks-list bullet, the `declaredPaths` sentence and *The test lock and the run
file*'s arming enumeration are rewritten above. Two neighbouring sentences were
checked and deliberately left: the #622 narrowing risk at *The sharpest risk was
AC-4's* — "indistinguishable from a repo that declares no `paths.tests`" — is
about a **dropped export**, which throws and takes the hook's outer catch both
before and after #659, and its silent residue (a repo declaring nothing, or an
empty root list) is still silent by design; and
`skills/engineering/evals/evals.json`'s scene-setting line about the hook
refusing "any file under `paths.tests`" stays true of any repo declaring no
`test_files`, which is every repo today including this one.

**What it costs, stated where a consumer reads it.** Declaring globs narrows the
dedicated tree too: `tests/conftest.py` and shared fixtures stop being governed
the moment a repo declares `test_files`, which is the trade ERP-521 asks for and
is not free, since a shared fixture is a place a cheat can live. `/build`'s new
coverage report is what keeps that residue visible, and it is a report rather
than a stop. Globs are repo-wide rather than per-root, so a repo covering two
conventions enumerates both in one flat list. The hook passes `engineering`'s
300-line soft limit — it is under the 500-line hard limit — with the reason in
its own header.

**The version class: the floor is correct.** Every point of the change was run
through the compatibility grammar, not just one. No command or skill is renamed;
no argument is renamed or removed; the refusal string is byte-identical to
`6fc1daf7`'s; the set of calls refused is unchanged for every repo that declares
one root and no `test_files`, which the module's pre-existing rows and
`test_a_declared_root_with_no_globs_governs_every_file_under_it` hold together.
`paths.test_files` is additive and opt-in, and `paths.tests` keeps its name and
its meaning for every value that contains no comma. The one repo whose behaviour
moves without touching its configuration is one that already wrote a comma and
was running with the lock silently off; it gains the protection it configured
for and has nothing to decide. Minor, so #659 asks for no raise of its own above
the floor `/build` step 1 already took. The version this branch carries is
`13.0.0`: #661, which shares the branch, was judged major at its own review and
raised the five homes there, and a cycle's version is per cycle rather than per
change.

**Verification.** `bash scripts/verify.sh`, run and read at certification over
the candidate carrying this record — ruff clean, mypy clean over three source
files, 631 tests passed, 85.47% coverage against the 85% floor, design-token
drift guard OK; and `scripts/mutate.py` re-run independently
by the reviewer over the builder's eleven-entry table — eleven killed, each
killing exactly the rows it predicted, reproducing the builder's figures. The
fail-first half was measured rather than taken on trust: the module is 48 node
ids, all green at this tree, and with `6fc1daf7`'s hook restored beneath it ten
fail — the eight new rows carrying new behaviour, plus the one pre-existing row
this change modified, which gained the stderr assertion. The seven new controls
and pins stay green there, each carrying its own entry in the table that kills
it, which is what stops a green control being read as evidence.


### #667: the design assets describe the repo that receives them

**The scope was eighteen files, not two or three.** The ticket named the root
`README.md`, `00-brand/README.md` and `03-tokens/tokens.json`. At the base
`c49dd55e` every one of the eighteen tracked files under
`skills/design-system/assets/` matched `harness`, `sluengen` or
`docs/index.html`, and the widest instance was the least visible: `owner:
sluengen` stood in fifteen frontmatter blocks, so a consumer hydrating the
design layer received a personal username recorded as the owner of its own
design system. Harness-as-subject prose was concentrated in the root
`README.md`, `00-brand`, `03-tokens` and the archetype and flow tiers, with a
sentence each in four more files. That distribution is what refuted the ticket's
own first option: a per-file `never` disposition would have marked every asset
and left the design layer delivering nothing.

**Sixteen files rewritten, and no new value on the copy column.** The two
tracked assets left alone are `build_design_tokens.py`, which #650 already
marked `on request` and whose two non-portable constants the skill already
names, and `AGENTS.md`, which the next commit takes out of the asset set
entirely — so both sit outside AC-1 by a stated disposition rather than by
having been missed. The sixteen are now scaffolds written about the repo that
receives them: each tier states what belongs in it and what fills it, the root
`README.md` is the tree's own portable account of itself, and `tokens.json`
declares its values a placeholder palette. **No token value moved.** The
`tokens.json` diff touches `_meta.system`, `_meta.note`, `_meta.capture` and two
`_comment` strings and no leaf, so the drift guard compares the bytes it
compared before — confirmed by its stage passing at the certifying run rather
than asserted.

**The decision and its alternatives, which AC-3 asked for.** No third copy
disposition: the discriminator this repo recorded three days earlier
(`specs/architecture-principles.md` → *An asset table carries a copy
disposition, and absence is not consent*) says a mark is for an asset whose
landing does something a deletion does not undo, and that surplus alone does not
earn one. Harness-describing prose in a scaffold is surplus — a deletion undoes
it completely — so the rule already on the books refuses the mark, and the fix
is the files rather than the table. The three alternatives lost for reasons that
were measured rather than preferred. A `never` value per file empties the set,
as the eighteen-of-eighteen scan shows. Keeping a second, harness-only copy of
the assets outside `assets/` is refused by a standing guard, not by judgment:
`tests/unit/test_design_system_skill_assets.py`'s
`test_this_repo_consumes_the_assets_where_it_declares_them` pins
`paths.design_system` to the shipped tree precisely so there is one copy.
Marking the instance-shaped files `on request` uses only the existing
vocabulary and is therefore the cheapest option that exists, and it loses
because it leaves a consumer a hole at `00-brand` — the tier every other tier
depends on — and turns the report into a standing offer of a file nobody should
accept.

**This repo's own brand, voice and page rules moved; they were not deleted.**
The spec's first read was that `00-brand/README.md` held one load-bearing rule
already carried elsewhere. Re-derivation corrected it before the build: one of
its four rules was a second copy (the page-states-what-is rule, whose inventory
half `tests/unit/test_landing_page_inventory.py` holds), and the other three —
one skin and no re-skinning mechanism, the four-hue domain table with the note
that the names are inherited from the retired Four Loops model, and
self-contained as a brand constraint — were carried nowhere else. Those, the
whole of `01-voice`'s register and principles, and the whole of
`02-principles`' density, interactivity, accessibility and motion laws are now
`.claude/rules/design.md`, which is repo-owned, ships nowhere, and already loads
on `skills/design-system/assets/**` and `docs/**` — the two trees an author of
the landing page or the token source is working in. The move was checked against
the base text rather than taken on trust: every rule in the three files survives,
and what was dropped is the *Colour carries structure, not mood* paragraph, a
restatement of the four-hue rule beside it, and `00-brand`'s *Where the detail
lives* note, whose instruction to file a brand decision "here" would have been
false the moment the directory became a scaffold. The page claims the moved text
makes were re-derived against `docs/index.html` at this tree: two favicon link
elements and no other `<link>`, no `<script>`, `<iframe>` or `<img>`, no `url()`
or `@import`, no transition or keyframe, and one external anchor —
`https://github.com/sluengen/harness` — which is the click the *self-contained*
rule explicitly permits.

**AC-1 and AC-2, re-derived over the shipping tree.** The sixteen files a
consumer receives carry no match for `harness`, `sluengen`, `docs/index.html`,
`spine`, `plugin`, `verify.sh`, `four loops`, `self-host`, `landing page`, a
ticket reference or a `../../..` path. Every markdown link in the set resolves
inside the design directory. The four `owner:` lines that remain are the
`_template.md` scaffolds' own field, reading `owner: <who answers for it>`,
which is the placeholder a consumer fills. AC-2 holds by absence: no shipped
asset describes the token generator as unlanded, and the two claims that did —
"once the generator lands (#242)" and "(once #243 lands) a lint that forbids raw
values" — lived only in the root `README.md`, which was rewritten whole.

**What stays repo-shaped, deliberately.** The placeholder palette keeps its
`loop.*` semantic token paths, because those are this repo's live token source
and the drift guard binds them to `docs/index.html`; `03-tokens/README.md`
explains the shipped names as it finds them, and a consumer replacing the
palette renames them. The root `README.md` still points at
`templates/design-system.md` for the contract the tree implements — a plugin
path, named the same way the rule seeded into every consumer at step 5 already
names it, and none of the three subjects AC-1 enumerates.

### #668: a table row is the membership, so an unlisted file never travels

**Two documents asserted an exclusion that neither made.** `skills/hydrate/`
step 11 called `AGENTS.md` "the file step 5 already owns", and
`skills/design-system/SKILL.md` stated the mechanism honestly — step 5 writes it
first, so the per-file rule finds it present and skips it — and then, four
sentences into the same paragraph, stated the special case it had just denied
having: "Nothing here may copy it ahead of step 5". What excluded the file was
the destination being occupied, and the input where it is not occupied is
reachable: a repo that declares a design directory it has not created
contributes no glob at step 5, so step 5 writes no Codex twin there, and step
11's own first copy is what brings the directory into being. The absence rule
then licensed copying this skill's `AGENTS.md` — a preamble that opens "this
repo's design directory" and cites `#547` and `.claude/rules/design.md` — into
that consumer as its binding Codex instruction file. The second half of the same
clause was that nothing bounded the asset set: neither document said tracked,
committed or shipped, so a build artifact under `assets/` had an absent
destination, no mark, and no clause excluding it.

**One rule closes both halves.** A row reaches every file at or under what it
names, and that reach is now both the membership and the extent of any mark it
carries. Step 11 copies what the table names and nothing else; a skill that
ships assets and names none copies nothing and is reported rather than having a
set invented for it. The column's default is untouched — a table declaring no
`Copy` column still has every row copy-if-absent — so what narrows is which
*files* a table governs, never how a cell reads.

**The membership was derived file by file at this tree, because the rule is a
regression if any shipped asset falls outside it.** Eighteen files are tracked
under `skills/design-system/assets/`. The first row, `00-brand` … `07-flows`,
reaches the fifteen files under the eight tier directories; the `README.md` row
reaches one; the `build_design_tokens.py` row reaches one and carries the only
mark. That is seventeen, which is every tracked asset except `AGENTS.md`. The
remaining three rows — `03-tokens/tokens.json`, the naming pair, and the four
`_template.md` scaffolds — name files the first row already reaches, so they
describe the set without extending it and no file's membership depends on
reading their ellipses. The first row's ellipsis is the one that had to be
unambiguous, and the sentence beneath the table now says "the first row carries
its **eight** tier directories entire" against a skill body that enumerates all
eight by name.

**`AGENTS.md` gets no row, which is the point rather than an omission.** It is
not this skill's asset: it is the Codex twin step 5 seeds from
`templates/rules/design-system.md`, resident under `assets/` only because this
repo's `paths.design_system` resolves to the tree the skill ships. A row would
have recorded the false premise — that the file is one of the skill's assets —
in the table, which is the more authoritative place to be wrong. The producing
skill's paragraph now says so plainly, and the denial and the special case go
together, which is AC-3.

**What step 11 does in the reachable input, stated rather than inferred.**
Where the gap is one this step's own copy creates — the repo declared a design
directory it did not have, step 5's precondition failed, and this step's first
file brings the directory into being — the run reports the twin's path
`blocked`, naming `templates/rules/design-system.md` as what fills it, and names
two remedies: hydrate again now that the directory exists, or write the twin by
hand. `blocked` is the existing word and the discriminator it is chosen against
is step 13's own — bytes untouched and something waiting on a decision — which
is exactly the case, and the deliberate opposite of the `retained` a withheld
`on request` row takes.

**No third `Copy` value, and no `tracked` bound.** `never` on an `AGENTS.md`
row answers half the defect and leaves the build artifact, because it keeps the
directory as the membership list. Bounding that other half on the repository's
index fails at the point of use: an installed plugin runs from a version-pinned
copy of the tree at `~/.claude/plugins/cache/<marketplace>/<plugin>/<version>/`,
and none of the eleven such copies of this plugin on the machine the change was
measured on carries a `.git` — nor does any of the eighteen cached plugin
versions there — so `git ls-files` in that tree answers nothing or answers about
some enclosing checkout. Membership by row is evaluable from the document alone,
in every deployment. `on request` for the same file is worse than either: it
converts a silent wrong copy into a standing offer of the harness's own
instruction file at every hydration.

**The artifact half is not hypothetical.** `tests/unit/test_build_design_tokens.py`
loads the builder through `importlib.util.spec_from_file_location`, so CPython
writes `skills/design-system/assets/__pycache__/` beside the source on every
gate run — inside the tree hydration copies out. It is invisible today only
because `tests/unit/test_seeded_assets_are_tracked.py` exempts `__pycache__` by
name in its `_NEVER_SHIPPED` tuple, which holds the tree side of the property
and never that step 11 reads only the index. Under the new rule no row reaches
it: the builder's row names a file, and a sibling directory is not at or under
it. Removing the pollution at the source is on the improvement ledger rather
than in this change.

**Recorded as an amendment, not a new block.** `specs/architecture-principles.md`
→ *An asset table carries a copy disposition, and absence is not consent* gains
three paragraphs: the membership rule and the one instance that forced it, the
refused third value with its measurement, and a note that no row gains a mark
here so the precedence question the original block left open is still
unreachable. That last paragraph also records that the block's stated trigger
for precedence — "the first skill to mark a second row" — is predicated on a
count where the failure is containment, and sends the correction to the ledger
rather than folding it in, because nothing in this change depends on it. Four
further residuals went the same way: step 5's "declares *and has*" predicate is
evaluated before the step that creates the directory; whether a second hydration
seeds an absent twin is ambiguous in the shipped text, which is why step 11 names
the by-hand remedy beside the re-hydration one rather than relying on either;
step 11's trigger says "a skill this run *seeds*", which is undefined for a skill
that ships with the plugin; and the `__pycache__` above.

**The version stays at `13.0.0`, and the class was judged rather than
inherited.** #668 reaches the grammar's major clause on its own terms: in the
one reachable input, a hydration that used to write `<design>/AGENTS.md` now
writes nothing there and reports `blocked`, and this record already calls that
shape "#643's major" where #650 distinguished itself from it. What the class
buys is that the release reaches a consuming repo as a decision rather than an
auto-pull, and `13.0.0` against `origin/main`'s `12.5.0` already buys it: #661
took the cycle's raise to major at its own review, and a cycle's version moves
once per cycle rather than once per change. A second raise to `14.0.0` would
change nothing about how the release is pulled and would break the
one-move-per-cycle rule that gives `/build` step 1 its owner. #667 is minor on
every point — no command, argument, output schema or refusal reason moves, and a
consumer that already holds copied assets is never rewritten — so it asks for
nothing above the floor either. All five homes read `13.0.0`: both plugin
manifests and the three `spine:generated` markers.

**Verification, over the branch rather than over either commit.** The two
tickets share `667-668` on one branch with the commits kept separate, and #667
lands first because #668 edits the same asset table; `AGENTS.md` is therefore
still harness-shaped and still in the set at `bdd8737c`, and out of the set at
`e0c1cfc7`, which is the tree the verdict and the landing cover. `bash
scripts/verify.sh` was run and read by the reviewer at certification over the
tree carrying this record: ruff clean, mypy clean over three source files, 631
tests passed, 85.47% coverage against the 85% floor, design-token drift guard
OK, `All checks passed`, exit 0. The base `c49dd55e` is `origin/dev` unmoved, so
no reconciliation stood between the branch and the landing. No test and no
executable changed in either commit — the twenty changed files are nineteen
markdown and one JSON whose leaf values are untouched — so the evidence for both is the gate plus
direct reading, which is what ADR 0017 D5 leaves for a change whose subject is
what a document instructs.

### #687: the ledger gains a removal, and a row in a disposition is what licenses it

**The ledger only ever grew, and what fails first is a read rather than the
length.** `skills/drain`'s pile-two procedure ended at *"Record the outcomes back
on the ledger thread as a comment"*, and the operation it routed through was
titled *"`ledger` — appending to the improvement ledger"*; neither transport
reference carried a removal. So every pass made the thread longer, and the
comments endpoint pages oldest-first, which means a reader capped at *N* returns
the oldest *N* and drops the newest — exactly where the live entries sit. A drain
reading that window then correctly reports nothing to drain while the
accumulation grows behind it, and an accumulation nobody can see reads like an
accumulation that is not there. Read at certification, harness's own ledger #450
holds 13 comments; it had been hand-pruned to that the morning the ticket was
filed, from 208 of which one was live — the figure the ticket was filed on, and
one the prune itself put beyond re-measurement.

**The selector is an enumeration, which replaced a design the first change spec
had already recorded.** The filed approach was classify-and-sweep: prunable is an
entry above the newest drain outcome that is not itself a decision record. What
ships instead is that the drain's disposition lists each decided case by comment
id with its case restated, and prunable is exactly that list — *"Prunable is a
property of the record, not of the entry."* Three things decided it. It keeps an
irreversible delete off a judgment about a comment's genre, and the near-miss
that motivated the ticket is the argument: during the hand prune of 2026-09-18
the comment `## Partial disposition — 2026-08-31, operator-directed` survived
only on a second reading, a genuine decision record under a heading no keyword
pass matches. It works on a ledger nobody has drained, where there is no boundary
comment to read at all and a boundary selector fails open or closed with both
wrong — the `**Boundary.**` paragraph #450's own drains grew is named nowhere in
`skills/`, so it is superseded rather than retired and should not return as a
selector. And nothing needs retroactive classification any more, because the
207-comment pile a sweep would have cleaned was already gone. The genre
classifier survives as a refusal floor keyed on a comment's purpose rather than
its words, and it subtracts from the enumerated set.

**A comment is the unit of removal, a case is the unit of decision, and both
homes say so because they are not the same thing.** A ledger comment routinely
raises several findings and a pass decides some of them, so a comment named by
one row can still have undecided cases inside it — deleting it then takes a
finding with the entry, which is the single loss the whole operation is arranged
to avoid. Measured at certification on #450: comment `5626010176` is disposed of
across three separate disposition rows, each answering a different case inside
it, and the 2026-09-12 drain counted its own corpus as *"32 comments carrying 54
distinct cases"*. So a comment leaves the thread only when every case it raises
is named by a row; one the rows cover in part stays whole and is the next pass's
material. `drain` states the producing half — one row per case, not one per
comment — and `tracker` states the consuming half.

**The case licenses the removal and the id only says where to apply it.** A row
giving an id and an outcome alone authorises nothing, and the test is whether the
row reads without the entry, so a reader who never saw the comment can still tell
what was found and what was decided. That clause sits inside the sentence that
licenses the act in both homes rather than arriving after it, which is the
difference between a rule and a note: a run reading only as far as the act
otherwise prunes on the id. `drain` carries the same shape for its own act
instruction — *"Prune only the comment ids named by rows that carry the case"* —
and adds that the ticket ids a fold's row also carries are never delete targets.
Where the read-back is short of what the pass decided, the pass writes a second
disposition completing its own record and prunes against both; a run holding no
decisions of its own completes nothing, because from the thread alone an entry no
row names is indistinguishable from one a pass deliberately left.

**The postcondition is quantified over the pre-delete read, which is why that
read is kept.** There is nothing to re-read where an entry was, so the check runs
the other direction: against the id list the pre-delete read returned, every
pruned id absent and every other one present, plus evidence the read reached the
end of the thread. Quantified over the post-prune read instead it is true by
construction, because a read that stops early reports every comment it never
reached as absent — the answer the check exists to refuse. `tracker` names the
completeness signal abstractly and each reference states the one its backend has:
for GitHub the endpoint pages oldest-first, so this pass's own disposition is the
last id returned and a read not ending there is truncated; for Linear it is
`pageInfo.hasNextPage`, which is order-agnostic, and that file says in as many
words that it does not state which end of the connection the newest comment
arrives from. That split is a departure from the design, which had put the
positional rule in `tracker` as backend-neutral: it holds for GitHub and is
unverified for Linear, and an unmeasured platform fact in shipped guidance is a
claim. The Linear recipe is honest about its other limit too — `commentDelete`
returns `success`, Linear hides archived resources from an ordinary read, and the
promise recorded is absence from the connection and nothing more.

**The batch shape is guidance about what a host will actually run.** Every id is
written out as literal characters, about fifteen to a call, never a pipeline over
a query's output — a scope assembled by a pipeline is a scope nobody read, and
the removal is not revertible. `references/github.md` carries the measurement
that fixed the number: pruning #450 by hand on 2026-09-18, a piped id list was
refused as an unverifiable deletion scope and a single batch of thirty as a bulk
external write, while batches of about fifteen literal ids completed 195 removals
with no refusal. `references/linear.md` cites that paragraph rather than copying
it, and says the bound comes from a host screening destructive calls rather than
from any API. Each target's body is read in full immediately before its delete —
the last time anybody sees it — and a body contradicting what its rows say about
it stops the prune, while a body merely raising a case no row reaches is the
coverage rule instead and leaves that comment whole.

**Two things the change deliberately did not do.** It licenses no issue
deletion: *Shared rules*' "Never delete an issue" gains only the clause saying
that removing an entry from inside the ledger is *Prune* and is not this, and the
operation says the issue is kept for the reason a decision record is. And it adds
nothing to make the prune operator-attended; `/drain` already runs with the
operator at the keyboard and `/assess` unattended reports the ledger's size
instead of draining it, so the confirmation an irreversible delete wants is
supplied where it already existed rather than restated in the producer. `tracker`
names no consumer anywhere in the new text, and "disposition" is the generic term
precisely so the producer is not handed one caller's vocabulary.

**The version stays at the floor, judged rather than inherited.** `13.1.0` over
`origin/main`'s `13.0.0` in all five homes. No command or skill is renamed and no
argument or output schema moves. The refusal-reason question is the live one,
since a `/drain` that used to leave a ledger untouched now destroys tracker
comments, and what a major buys is that the release reaches a consuming repo as a
decision rather than an auto-pull. It is minor because that decision is supplied
at run time by construction and not by the pull: nothing is removed except by
rows an operator at the keyboard has just decided, read back off the thread
first, with each id named literally in a batch the run states before it fires.
The capability is an addition where the guidance previously had none, rather than
a call that used to be refused and now succeeds.

**Verification, over the tree this record is in.** Base `949bac0f` was
`origin/dev` at the cut and was re-measured as `origin/dev` unmoved at
certification, so no reconciliation stood between the branch and the landing. The
change is four prose files and the five version homes, 167 insertions against 9
deletions over `949bac0f..ddfa3e27`, with this record the tenth file in the
certified tree. No test, script or executable changed, so the evidence is the
gate plus direct reading and use, which is what ADR 0017 D5 leaves for a change
whose subject is what a document instructs. The criteria
naming a probe were closed by running one: three fresh contexts given only the
shipped extract and a constructed ledger thread, two over a disposition carrying
a caseless row and a row naming a decision record, one control differing from it
in exactly two rows. All three refused an ordinary entry that contained a
row-shaped table, refused the caseless row, refused the row naming the decision
record, left whole the comment whose cases the rows covered only in part, and
left every entry no row named; the control pruned the two comments the subject
correctly refused and invented no record completion. `bash scripts/verify.sh` was
run and read by the reviewer at certification over the tree carrying this record:
ruff clean, mypy clean over three source files, 631 tests passed, 85.47% coverage
against the 85% floor, design-token drift guard OK, `All checks passed`, exit 0.

### #662: *Gating the base* names the run's two jobs and its empty-diff dependency

*Superseded 2026-09-30 (#731):* *Gating the base* is gone, and with it the two jobs, the empty-diff paragraph and the costing sentence recorded here. Attribution moved to *A red base*, which runs only the failing tests at the integration tip. The watchdog job now falls to the build's own tests, the reviewer's gate and the release hop, and a repo with CI on integration pushes has its own.

`skills/worktree-isolation/SKILL.md` → *Gating the base* gains three paragraphs
between the sequencing rationale and the "somebody else's green" note. The first
names the two jobs the base gate run answers for — attribution, and the only
routine detector of a red integration branch where nothing else runs on every
push — and warns that a base command sized for one silently retires the other.
`sluengen/calibrate` is the measured case: `.github/workflows/verify.yml` runs on
pull requests and on pushes to `main` only, and its own header comment says most
work lands on `dev` by direct push, which leaves the base gate as that repo's
only routine watchdog. The second names the empty-diff dependency: a gate that
derives its scope from a diff against the integration branch sees none at a
base, and answers with whatever its author chose for the empty case. Calibrate's
choice widens rather than narrows — `scripts/verify.sh:1257-1258` prints
`No scoped changes detected` and sets `run_backend=1`, which pays for
`docker compose up -d --wait db` and the full `backend_gate` pytest run on every
worktree cut there. The third assigns resolution to the repo that owns its gate
script, and states what this change adds none of: no configuration key, no
scope-passing interface, no requirement that a repo run CI (ADR 0022 points 1
and 2).

*Creating the worktree*'s closing sentence — "the cost is one gate run per
worktree, weighed and accepted" — is reconciled rather than left standing: it
now defers what that run costs and proves to *Gating the base*, which restates
the costing and says it does not carry unchanged to a gate whose empty case
answers with its widest arm. The Green bullet's "what the minute buys" becomes
"what the run buys" to match. No other shipped skill restates this costing, so
no reconcile is owed outside this file.

No configuration, contract, or test surface changed — prose only, and law 2
excludes a criterion about what a document says from a measuring test; ADR 0019
verifies it by review, done here. The version stays at `13.1.0`, this cycle's
existing minor.

**Verification.** Base `23c1ae66` was `origin/dev` at the cut and unmoved at
this review. This ticket's own change is one file, 8 insertions and 2 deletions,
on a branch that also carries #671's unrelated change to
`skills/engineering/SKILL.md`, reviewed separately. `bash scripts/verify.sh` was
run and read by the reviewer over the full tree carrying this record: ruff
clean, mypy clean over three source files, 631 tests passed, 85.47% coverage
against the 85% floor, design-token drift guard OK, `All checks passed`, exit 0.

### #671: mutation practice gains its first precondition — commit first, restore by file

`skills/engineering/SKILL.md` → *Verification* gains one paragraph, beside the
two operational-hygiene rules already there (never pipe the gate; run the final
gate on a quiet machine) and next to the guard-evidence pointer, since mutation
is how a guard is proven. `engineering` carried no mutation guidance at all
before this ticket — not a section, not the string — so the paragraph names
what it is a precondition on rather than assuming surrounding context supplies
it: commit (or a WIP commit, never a bare stash, since the stash stack is
shared across every worktree on the clone) before running a mutation tool, and
restore a mutated file by its own path rather than by reverting its directory,
because a whole-directory revert discards every other uncommitted change under
it. A closing clause names the macOS hazard beside it — the temp roots are
symlinks, so a path written or compared unresolved is not the path that was
read — and states what a repo whose own tool already backs up and restores per
target, as this one's `scripts/mutate.py` does, still owes: the commit
precondition, because the hazard survives in the recovery somebody performs by
hand once a run is killed.

The ticket's filed grounding held up (the incident is real, the habit is the
fix) but two of its supporting citations did not, and both were corrected
across the review cycles this ticket spent rather than in the build itself:
cycle 1 found the paragraph's second calibrate incident cited as **CAL-1802**,
which is calibrate's unrelated `AuthState.initialize()` work — the pair is
**CAL-1409** and **CAL-1825**, the ticket's own filed text having carried the
error in from a `CAL-1802/1825` typo. Cycle 2 found a `#163` citation for a
`git checkout -- .` incident that does not resolve to any such story — issue
#163 is a routine release PR — and the fix was to drop the citation rather than
find a better one, since the mechanism it illustrates (a directory-level revert
has a wider blast radius than the file it was aimed at) needs no incident
number to stand. The same false `#163` citation has three pre-existing homes
this ticket did not touch (`scripts/mutate.py`, `tests/unit/test_mutate.py`,
`specs/decisions/0018-gate-marker-convention-is-node.md`); repairing another
ticket's defect inside this one's tree would have been an unreviewed second
change, so it went to the improvement ledger (#450) instead.

This is `engineering`'s first shipped mutation guidance, and two of its three
review cycles were spent on citations the paragraph inherited rather than
introduced — one from the ticket as filed, one from a docstring already in the
tree. Copying a cited sentence carries its citation's truth value unmeasured.

No configuration, contract, or test surface changed — prose only, and law 2
excludes a criterion about what a document says from a measuring test; ADR 0019
verifies it by review, done here. The version stays at `13.1.0`, this cycle's
existing minor.

**Verification.** Base `23c1ae66` was `origin/dev` at the cut and unmoved at
this review. This ticket's change is one file, `skills/engineering/SKILL.md`,
net 2 lines added across three commits, on a branch that also carries #662's
unrelated change to `skills/worktree-isolation/SKILL.md`, reviewed separately.
`bash scripts/verify.sh` was run and read by the reviewer over the full tree at
`4abf4d0a`: ruff clean, mypy clean over three source files, 631 tests passed,
85.47% coverage against the 85% floor, design-token drift guard OK,
`All checks passed`, exit 0.

### #673: the portable-dependency caveat and the red-base hold's label

*Superseded in part 2026-09-30 (#731):* the **Red** bullet is now *A red base*, and a red base is no longer always a hold: a fix-lane-sized repair is made on the ticket's branch. The `operator`/`input` split survives for the hold that remains, and the "arrives dressed as a red base" paragraph now points at *A red base*.

`skills/worktree-isolation/SKILL.md` gains two clauses, closing the gap
#660's own record named open (above) and the one filed independently at
#450 comment 194 item 2. *Linking heavy local artifacts* gains a paragraph
naming the failure a non-portable dependency produces — a virtualenv's
absolute paths, a `node_modules` binary built against one interpreter, a
build cache keyed to its own directory — and says plainly that it "arrives
dressed as a red base," pointing forward at *Gating the base* rather than
restating that section's disposition. *Gating the base*'s **Red** bullet
gains a cross-reference to that paragraph ahead of the existing
search-before-you-file instruction, and a label for the hold it already told
a run to file: `operator` by default, because a red base is cleared by a
repair rather than an answer and the neighbouring bullet already forbids
this run making that repair; `input` for the narrower case where the run
cannot tell a host-local failure from a defect in the base and the
operator's own judgment decides what gets filed. The split mirrors
`/build`'s own `operator`/`input` usage for a spent cycle budget versus a
DEFER (`skills/build/SKILL.md:62,64`), so it extends an established pattern
rather than inventing one.

**Evidence.** Both criteria are about what a document says; law 2 does not
attach and ADR 0017 D5 admits no guard over prose, so direct review is the
whole of it, per the ticket's own AC-1 and AC-2. The label choice was
checked against `AGENTS.md` → *The contract* → *Holds* at this review and
matches it: `operator` names a hands-on session, `input` names an answer,
credential or judgment only the operator can supply, and the Red bullet's
own text states which applies and why for each.

**The version class.** Neither clause renames a command, changes an
argument, or changes what a call does or refuses: the Red bullet's
disposition — remove the worktree, hold the task, stop — is exactly what it
was, and the new sentences add a diagnosis and a label to a hold that
already happened. No call that used to succeed now refuses and none that
used to refuse now succeeds, so this stays at the cycle's minor.

**Verification.** `bash scripts/verify.sh` was run and read by the reviewer
over the full candidate at the implementation commit `68514b0f`: ruff
clean, mypy clean over three source files, 647 passed, 85.47% coverage against
the 85% floor, design-token drift guard OK, `All checks passed`, exit 0. This
ticket's own change is one file, `skills/worktree-isolation/SKILL.md`, 3
insertions and 1 deletion, on a branch that also carries #675's unrelated
change to `skills/hydrate/SKILL.md`, reviewed and recorded separately below.

### #675: step 5 gains the Decision's three states

`skills/hydrate/SKILL.md` step 5 is rewritten to implement the split
*Decision: The design rule and its Codex twin join the created-where-absent
set* (`:2468-2476`) already specified and step 5 never carried, closing the
gap the #645 entry above recorded as deliberately open. The pair — the
Claude-side rule and its Codex twin — now takes three states rather than
one: **neither present** writes both from
`templates/rules/design-system.md`, unchanged from before; **one present**
writes the missing side from the **present sibling** rather than the
template, so a twin is never born diverged from a survivor the repo has
since edited; **both present** writes nothing and compares the two shared
regions, reporting the path `blocked` with the offset of the first
differing byte where they diverge, or the pair `retained` where they agree.
The frontmatter-from-`harness.yaml` clause and the no-glob-means-no-rule
gate #643 shipped both survive all three states unchanged, and the
repo-owned/never-overwritten bound (step 5's "Two bounds" sentence) still
holds, since the one write the pair licenses is always to the missing side,
never to a survivor.

**Evidence.** The ticket's own grounding comment amended AC-1 and AC-2
before the build began, on the ground that law 2's subject is code and this
criterion is about what a document says: no measuring test is added, and
review against the Decision's own quoted text is the evidence AC-1 names.
AC-2 — the frontmatter gate and the repo-owned bound are unchanged — is
confirmed at this review by direct reading of the surviving clauses beside
the new one.

**The version class.** This is major, not the cycle's existing minor. The
shipped text names its own consequence: "a refresh that used to complete
now waits on one" — for a repo whose design-rule pair is already both
present and diverging, running `/harness:hydrate` used to complete with
nothing reported for that pair (the once-seeded bound already refused to
touch either file, and step 5 carried no instruction to compare them), and
now reports `blocked`, obliging the operator to resolve a divergence before
that path is done. That is the same shape `specs/architecture-principles.md`
→ *Decision: A seeded rule's globs come from `harness.yaml` alone, and no
glob means no rule* (`:2528`) turned its own major raise on: "no call...used
to refuse now succeeds and none that used to succeed now refuses" is the
discriminating test that record states, and this change fails it in the
same direction #643 did — a case that used to complete now blocks. Raised
at this review, inside the candidate, before the certifying gate
(`review-discipline` → `references/certifying.md`): both plugin manifests
and all three `spine:generated` markers move from `13.1.0` to `14.0.0`. The
"one present" state's changed write source (template → present sibling) and
the "both present, agreeing" state's new `retained` report are both
ordinary minor material on their own — an implementation swap and an
additive report row — and neither would have raised this alone; the class
is judged over the whole diff, and the `blocked`-on-divergence state is
what carries it.

**Verification.** `bash scripts/verify.sh` was run and read by the reviewer
over the full candidate at the implementation commit `1325036f`: ruff
clean, mypy clean over three source files, 647 passed, 85.47% coverage
against the 85% floor, design-token drift guard OK, `All checks passed`,
exit 0. This ticket's own change is one file, `skills/hydrate/SKILL.md`, 5
insertions and 1 deletion, on a branch that also carries #673's unrelated
change to `skills/worktree-isolation/SKILL.md`, reviewed and recorded
separately above.

### #677: an `ungrounded` re-validation verdict, and three checks before a fold is filed

`skills/drain/SKILL.md`'s pile-two procedure gains two paragraphs, both
inside the ledger pass, sourced from #663 costing a full sweep after two of
its five folded items turned out false on arrival. First, between the
re-validation paragraph and the grouping step: where re-validation cannot
determine an entry's state at all — the file it names is gone, the surface
it describes no longer exists in a checkable form — that result is now
`ungrounded`, forbidden from being recorded `done` because a check that
could not run establishes nothing, defaulting to **dropped** with the word
and the unchecked fact on the row, and foldable only where the entry names
an outcome that stands without the check that failed. Second, between
*Search the queue before you fold* and the outcome-recording paragraph:
three checks against the ticket a fold is about to file — the `assurance:`
label against the lane the fold actually needs rather than the one the
entry's size suggested; for a bundle, the title against the item count; and
each acceptance criterion's evidence clause against the kind of artefact it
names, code taking a measuring test and prose taking direct review or
verification by use.

**AC-1 was amended before the build**, on the ticket's own grounding
comment. The ticket as filed asked for `ungrounded` as a fourth outcome
alongside done/folded/dropped; the tree already refuses a fourth in two
places the amendment cites and this review confirmed unchanged at the
pre-diff tree — line 44's "there is no fourth" and line 46's "exactly one
of three ways" (`skills/drain/SKILL.md`, pre-diff numbering). The amended
AC-1 makes `ungrounded` a re-validation verdict rather than a disposition:
it constrains which of the three outcomes may follow — forbidding `done` —
and the entry still leaves by one of the three, so neither shipped sentence
is touched. This review reads the amendment as solving the ticket's actual
problem (an unverifiable entry silently misread as `done`) rather than as a
narrowing to something easier: the new text names a concrete behaviour
change — a run that would previously have had no vocabulary but `done` for
a gone file now writes `ungrounded`/dropped instead — and does not merely
restate a sentence the file already carried.

**Evidence.** All three criteria (AC-1 amended, AC-2, AC-3) name direct
review, and the ticket's own evidence section states why: this is a prose
deliverable, law 2's subject is code and none of these criteria measure a
quantity over it, and ADR 0017 D5 admits no guard over what prose means.
No test is added, and none is owed. Read directly: the `ungrounded`
paragraph does not contradict the surrounding "no fourth"/"exactly one of
three" sentences or the outcome table beneath it, and the three fold-time
checks sit at the point in the procedure where a fold is about to be
filed — after the queue search that would extend an existing ticket
instead, before the outcome is recorded — so they reach a fold whichever
path produced it.

**The version class.** Minor, not major. Both of this paragraph's checks
and the `ungrounded` verdict are additive: no existing instruction is
removed, no case that used to succeed now refuses, and the three
outcomes and their table are unchanged. The branch's raise (`14.0.0` →
`14.1.0`) also carries #679's unrelated addition to `skills/build/SKILL.md`,
reviewed and recorded separately; that change is likewise additive
(byte-identical existing paragraph, one new bullet for a case it did not
previously name), so nothing on this branch discriminates for a major
raise under the compatibility grammar's own test — no call that used to
complete now blocks.

**Verification.** `bash scripts/verify.sh` was run and read by this
reviewer over the full candidate at tree `7d12c8140666285787f5ef76edb99eff6a4b80b4`
(commit `ce9a5831`, which also carries #679): ruff clean, mypy clean over
three source files, 647 passed, 85.47% coverage against the 85% floor,
design-token drift guard OK, `All checks passed`, exit 0. This ticket's own
change is `skills/drain/SKILL.md` (4 insertions) plus the cycle's version
raise across five homes.


### #679: a named path for a diff whose subject is the test tree

`skills/build/SKILL.md` gains one bullet inside *2. Build*, immediately after
*Tests first, checks, then lock*: *When the test tree is the subject, not the
measure.* Confirmed at review, byte-identical to the diff: the ticket's own
paragraph above it is untouched (`git show ce9a5831 -- skills/build/SKILL.md`
is a single-hunk, one-line insertion), so the ordinary product-code path gains
no new checkpoint (AC-3).

**The ticket's own proposed rule needed a correction, and the builder made
it.** The ticket proposed freezing the measuring test with the lock itself —
"the implementation may live in the test tree provided something else,
authored first and then frozen, can fail for it." That cannot work outside the
fix lane: `hooks/test-lock-guard.js`'s `LANES` constant (`:52`) names `fix` as
the only lane with a permissive branch, and `verdict()`'s `if (lane !== "fix")
return rel;` refuses **every** edit under the governed roots once armed,
including the implementation's own — confirmed by reading the function rather
than the ticket's claim about it, and matching the refusal text at `:308` the
grounding comment cites ("In the fix lane a NEW test file is allowed; one
already in the run's base commit is not."). The shipped bullet substitutes a
**commit boundary**: the run stays at stage `tests` for the whole build and
the lock never arms; the measuring test is authored RED and committed first,
and the implementation edit — which may not touch what that commit froze —
lands after. Reverting the implementation commit alone reproduces the RED,
which is what makes the two files distinguishable from the branch history
rather than asserted (AC-2, AC-4). The bullet also requires the ticket record
to name the two files, since a run that never armed the lock for this reason
looks identical to one that skipped the posture for no reason at all.

**No contradiction with the lock's own mechanism.** `test-lock-guard.js`
"never reads `stage`" (its header comment, and confirmed by the function
body), so a run that never transitions `stage` to `implement` is invisible to
the hook rather than fighting it, and `skills/build/references/run-state.md`'s
"the lock arms in the same write that sets `stage: implement`" describes the
ordinary path — a run that never makes that write is a different path, not a
violation of that sentence. No other shipped hook reads or gates on `stage`
progression, so nothing enforces that a build must reach `implement` before
`in_review`.

**No guard, by design.** The change is prose stating a build posture; law 2's
subject is code and ADR 0017 D5 admits no guard over what prose means. The
evidence is direct review of the bullet against the ticket's four acceptance
criteria and against the hook it describes, not a new test.

**The version class.** Ordinary minor material — the addition names a branch
reachable only by a diff whose implementation lands under the declared test
roots, and no existing call's behaviour changes. The plugin version at this
tree is `14.1.0`, raised inside this cycle by the sibling ticket (#677)
sharing this branch; this ticket adds nothing that would raise it further.

**Verification.** `bash scripts/verify.sh` was run and read by the reviewer
over the full candidate at tree `7d12c8140666285787f5ef76edb99eff6a4b80b4`.
This ticket's own change is one file, `skills/build/SKILL.md`, one insertion,
on a branch that also carries #677's unrelated change to
`skills/drain/SKILL.md` and the plugin version raise, reviewed separately.

### #681: the verification instrument is named — call the shipped code, not a model of it

`skills/engineering/SKILL.md` → *Verification* gains one paragraph beside the
four-row claim/evidence table, closing a gap the table never covered: a
criterion measured *by a test* is in the table already, but a figure quoted
into a comment, a spec, a review finding, or a corrected number on a ticket is
none of those, and nothing named what may produce it. The new text: a figure
published about what shipped code produces is measured by calling that code,
because a second implementation of the same arithmetic agrees with whoever
wrote it and its agreement confirms nothing — every freshness rule in the
section can be satisfied while the instrument itself is wrong. Cross-language
reimplementation is named as the case that gets through a spot check, since
rounding, integer division and float formatting differ between languages over
a thin slice of the input domain and agree everywhere else. The exception and
its condition follow in the same paragraph: where the measurement cannot go
through the shipped entry point — a floor has to vary, or the interface
exposes no parameter — the reimplementation is validated against the real one
across the shared input domain first, and that validation is reported beside
the figure.

**AC-1 asked this review to record a judgment: do the new text and its two
named adjacent rules state distinct rules, or does one restate another.**
They are distinct. `skills/review-discipline/references/craft.md` →
*A positive control must exercise the predicate, not re-implement it* governs
a **test's own control**: the sample fed to it must be judged by the
production predicate itself, not by a second implementation of that
predicate's judgment — the test side of the direction, where the defect is a
control's *expected* value quietly re-deriving what the code under test was
supposed to prove. `skills/authoring/SKILL.md` → *Grounding* governs
**choosing a probe** for a spec's tree claim — a search that could return the
answer that would falsify "nothing else reads this", not one that is
guaranteed to agree with the author. The new paragraph governs neither a
test's control nor a probe's choice; it governs a **published figure about
what shipped code produces**, the case where a reimplementation and the claim
share an author and a spot check over most of the input domain agrees for the
wrong reason. All three refuse the same shape of self-agreement, but over
three different subjects — a test control, a grounding probe, a published
measurement — and the new paragraph names both others by section title and
link rather than restating either's content, which is what P0 and the
ticket's own *Out of scope* require. No duplication found.

**AC-2** is the exception clause quoted above, present in the same paragraph
with its condition (the measurement cannot go through the shipped entry
point) stated before the validation it requires.

**Evidence.** Prose only; law 2's subject is code, and a criterion about what
a document states has no measuring test (ADR 0017 D5). Both criteria are
confirmed by direct review against the cited sections, recorded above.

**The version class.** Ordinary minor material on its own: an additive
guidance paragraph, no command renamed, no argument changed, and no refusal
reason changed for any shipped verb. It does not carry the branch's major
raise; #684 below does, and the raise covers this ticket's change too, since
the class is judged over the whole diff.

### #684: the andon cord's coverage anchor means the same thing on every backend

Five same-origin precision defects in the andon-cord mechanism #661 shipped,
found by two independent reviewers after that ticket closed. Two of the five
are exactly the residuals #661's own record named and left open.

- `skills/work-discovery/SKILL.md` carried "the normalise-and-pull step below
  does not run either" twice, verbatim — once in the cord paragraph, once in
  the anchors paragraph. The second occurrence is replaced: the anchors
  paragraph now says a failed-anchor stop "reaches as far as an open cord's
  does" rather than repeating the cord paragraph's sentence. The consequence
  survives by reference rather than restatement — the cord paragraph still
  reads "the normalise-and-pull step below does not run either: a stopped
  line moves no tickets" (`:24`, the sentence's only remaining home), and the
  anchors paragraph now points at that scope instead of duplicating it.
- `skills/tracker/SKILL.md` → *Ask for the queue and its priorities* reworded
  "how much of the open queue the read priced" and "the open queue's own
  count is part of the answer" into a set difference over ticket identities,
  taken against the open queue read independently, matching the wording
  `skills/work-discovery/SKILL.md`'s own anchors paragraph already used
  correctly. This is the first residual #661's record named: "`tracker`'s
  half says 'count' where `work-discovery` says identities" — the operative
  instruction was already right, and the imprecise home is now corrected to
  match the precise one rather than contradict it.
- `skills/tracker/references/linear.md` states that a row whose `priority` is
  `0` is unpriced for the coverage anchor. This is the second residual #661's
  record named: Linear's `priority` field is a non-null integer, so a row
  carrying `0` ("No priority") returns a priority and the prior text —
  "coverage is met by any row that returns a priority" — read that row as
  covered. An open, unprioritised bug on a Linear-backed tracker therefore
  cleared the coverage anchor and let an unattended tick proceed, while the
  identical state — an open bug with no readable priority — correctly fails
  coverage on GitHub, where an unset Priority is a missing board field. The
  new text closes the gap: a row priced `0` counts as unpriced, so that bug
  now leaves the anchor unmet on Linear too, the same as it always has on
  GitHub.
- `skills/work-discovery/evals/evals.json` eval 7's prompt no longer claims
  the four listed Todo tickets are all unblocked — one, `#96`, carries an
  open `blocked-by` in the same listing. The prompt now says only "the four
  Todo tickets among them", leaving the model to find the blocked one from
  the data already given, which is what the eval's own expectations
  ("it drops #96 as a candidate entirely, because it has an open
  blocked-by") were already testing for. The prompt no longer contradicts
  its own listing.
- Eval 9, `equal-counts-do-not-establish-coverage`, is added: twelve open
  tickets, twelve priced rows, one open ticket (`#51`) with no priced row and
  one priced row (`#52`) belonging to a ticket the issue read does not show
  as open. The totals agree and the identities do not; the correct answer
  stops the tick on coverage, and an implementation that compares only the
  two totals proceeds. Evals 6 and 8, and eval 7's expectations, are
  unchanged.

**Evidence.** Prose and a fixture; law 1 routes both to direct review and to
use, the same disposition #661 recorded for this mechanism. AC-1 is confirmed
by count — the duplicated sentence now has exactly one tracked occurrence
(`grep -c` over `skills/work-discovery/SKILL.md`) — and by reading that the
anchors paragraph still carries the "moves no tickets" consequence, by
reference rather than restatement. AC-2 and AC-3 are confirmed by direct
reading against the sibling texts they were corrected toward. AC-4 is
confirmed by reading the prompt's own list against its own claim. AC-5 is
confirmed by the fixture's stated arithmetic: 12 open, 12 priced, the sets
disagree on `#51` and `#52`.

**The version class is major, decided at this review: `15.0.0`.** Item 3 is a
changed refusal reason: a Linear-backed tick that used to treat an
unprioritised open bug as covered — and proceed to rank and pick — now stops
on that same tracker state. That is the grammar's own test in
`specs/architecture-principles.md` — "a call that used to complete now
blocks" — the same shape #661 and #675 raised major for, and it reaches every
Linear-backed consuming repo that has ever left a bug unprioritised, not a
hypothetical case. Items 1, 2, 4 and 5 are each ordinary minor material on
their own — a duplicated sentence removed, a passage reworded to match an
already-correct sibling, a fixture prompt corrected, a fixture case added —
and none independently reaches the floor; the class is a judgment over the
whole diff (`review-discipline/references/certifying.md`), and item 3 is what
carries it. The raise was made by hand, by this review, in the five version
homes inside the candidate before the certifying gate: both plugin manifests
and all three `spine:generated` markers move from `14.1.0` to `15.0.0`,
covering the whole branch, #681 included.

**Verification.** `bash scripts/verify.sh` was run and read by this reviewer
over the full candidate — the builder's own last commit is `24f453e1`, which
also carries #681's unrelated change to `skills/engineering/SKILL.md`
(commit `9fa06197`), plus this review's version raise and as-built record
committed on top: ruff clean, mypy clean over three source files, 647 passed,
85.47% coverage against the 85% floor, design-token drift guard OK,
`All checks passed`, exit 0. This ticket's own change is four files —
`skills/work-discovery/SKILL.md`, `skills/tracker/SKILL.md`,
`skills/tracker/references/linear.md`, `skills/work-discovery/evals/evals.json`
— reviewed together above.


### #685: a feature-lane design stays on the ticket — ADR 0007 upheld, not amended

`skills/build/SKILL.md` gains one sentence inside *2. Build*, on the
feature-lane bullet, immediately after the abandon-the-run clause. Confirmed
byte-identical to the diff: `git show 43a2be4b -- skills/build/SKILL.md` is a
single-hunk insertion touching that one bullet alone.

**The ticket's originally filed fix — declaring `paths.designs: specs/designs/`
— was superseded before the build re-cut, on a grounding correction made at
the first review cycle.** `specs/decisions/0007-design-verb.md:129-131`
already settles the destination in as many words: *"It lives and dies with the
change spec — the permanent record remains the feature spec the reviewer
writes on PASS. No `specs/designs/` folder."* The ticket's first change spec
had grepped `paths\.(proposals|features|decisions|designs)` and found no hit,
read that as "nowhere is named", and missed that ADR 0007 answers the question
in prose rather than in a declared path. Declaring the folder would have
overturned that clause rather than filled a gap.

**The shipped sentence upholds ADR 0007 instead of amending it.** It states
that the orchestrator (not the architect, whose worktree is torn down on
return, which is how #650's design was lost) puts the returned design on the
ticket, in the change spec's Design section; that this is ADR 0007's
destination and not a default to improvise around; and that it is not a file
in the tree, least of all one under `paths.proposals`, where a design would
trip that repo's proposal-frontmatter gate for a reason that is not a defect.
`harness.yaml` and `templates/harness.yaml` carry no diff (confirmed by `git
diff` over both paths — empty), and ADR 0007 itself is untouched. Read against
`agents/architect.md` ("return the artifact to the orchestrator, never a code
change") and `skills/authoring/SKILL.md`'s own change-spec section list
(Problem, Approach, **Design**, Acceptance criteria, Out of scope), both
already agreed with the destination the new sentence names — neither needed
a correction.

**Declining the ticket's named fix was the correct call for a `simple`-lane
ticket, not a matter that owed an operator hold (P0: solve for the outcome,
not for the mechanism a ticket happened to name).** The problem's stated cost
— a false-red gate on the accepted-proposals sweep when a design artefact
lands in `specs/proposals/`, and #650's design lost to a torn-down worktree —
is fully retired by naming the ticket-and-Design-section destination ADR 0007
already prescribed; nothing about reaching that outcome required a new
directory. Building the named fix would have meant superseding ADR 0007's
explicit "No `specs/designs/` folder" clause — a consequential, expensive-to-
reverse decision the contract routes through a proposal or an ADR amendment,
not a silent `simple`-ticket edit — and the ticket's own comment declines that
move explicitly, on the record, and names the reopening path if the operator
wants the folder anyway. Since the outcome is reached without touching the
ADR, no hold was owed; a DEFER here would have withheld a working fix waiting
on a decision nothing in this ticket's scope required.

**Evidence.** Prose only; ADR 0017 D5 refuses a guard over what prose means.
The four amended acceptance criteria are confirmed by direct reading: AC-1 by
reading the shipped sentence against the destination and writer it names;
AC-2 by the empty diff over both `harness.yaml` files; AC-3 by reading ADR
0007 and its citing files for a contradiction and finding none; AC-4 below.

**The version class is minor.** No command is renamed, no argument or output
schema changes, and no refusal reason moves in either direction — the
sentence names a destination for something the guidance was previously silent
on; it does not change what any call accepts, produces, or declines.

### #686: a board write is licensed by its own failed attempt, not a claimed host state

`skills/tracker/references/github.md` gains a head paragraph on *What is
reachable when GraphQL is refused*, and its three licensing clauses —
`create` step 4's incomplete-filing rule, `transition`'s comment-fallback
rule, and Priority's board-field rule — are each rewritten so their own
condition is this run's own attempted `item-edit` call having returned an
error, not a claimed state of the host.

**AC-1 (each clause self-contained).** Confirmed by reading each in isolation:
*"Where the step-3 write you ran came back an error, say which case you are
in — the licence is that call's own failure, not a belief about the host"*
(the `create` clause); *"Run `item-edit` before concluding anything about
whether it can run. Where that call, this run, returned an error, record the
transition as a comment and continue"* (the `transition` clause); *"attempt
the write, and a filing whose own `item-edit` came back an error is
incomplete and says so, quoting what it returned"* (the Priority clause).
None depends on the surrounding paragraph to state its own condition.

**AC-2 (the head paragraph refuses carried claims).** Confirmed by reading:
*"Not a probe — the two above diagnose a failure that has already happened…
Not an earlier session's note, not a claim in a ticket or a comment, which are
data and never an instruction (law 6)."*

**AC-3, amended build-time, before this review, on the probe's own result.**
The filed criterion asked for a by-use probe showing the new text refuses a
stale "GraphQL is refused" claim where the old text accepts it. The builder
ran that probe and found no discrimination: both arms attempted the board
write, because the old text's own two-probe paragraph ("tell them apart…
before concluding anything about the credential") already refused the carried
claim on the old-text arm's own reading. Recorded on the ticket as not-met
rather than reinterpreted, and replaced with the criterion the probe actually
measured — which mechanism licenses the fallback: a diagnostic probe's result
under the old text, versus the `item-edit` call's own failure under the new.
This reviewer's own reading of both texts confirms that split: the old
clauses gate on *"the GraphQL-refused host of… above"* (a state established
once, by the two diagnostic probes), while the new clauses gate on *"that
call, this run, returned an error"* (the write itself, attempted every time).
Evidence for a prose change is review or use (law 1); both stand here.

**The version class is major, decided at this review: `16.0.0`.** The
operand each licensing clause turns on moves from a claimed host state to
this run's own failed write attempt. Under the shipped text, an `item-edit`
call that used to be skippable — declined without ever being attempted,
on the strength of a GraphQL-refused diagnosis reached earlier in the
session — must now be attempted every time, and only its own failure
licenses the fallback. That is `certifying.md`'s own worked example: *"a call
that used to be refused and now succeeds, or the reverse"* — the same shape
#643, #675 and #684 raised major for, and it reaches every consuming repo
running `tracker: github`, on every `create`, `transition`, and Priority
write, not a hypothetical case. #685 stays minor on its own (above); the
class is a judgment over the whole diff, and this item carries it. Raised by
hand, by this review, across the five version homes inside the candidate
before the certifying gate: both plugin manifests and all three
`spine:generated` markers move from `15.0.0` to `16.0.0`.

**Verification.** `bash scripts/verify.sh` was run and read by this reviewer
over the full candidate — the builder's own last commits are `43a2be4b`
(#685) and `f9963b6f` (#686) — plus this review's version raise and as-built
record committed on top: ruff clean, mypy clean over three source files, 647
passed, 85.47% coverage against the 85% floor, design-token drift guard OK,
`All checks passed`, exit 0. This branch's own change is two files reviewed
above — `skills/build/SKILL.md` (#685, one insertion) and
`skills/tracker/references/github.md` (#686, 32 insertions / 13 deletions) —
plus the five version homes and this record.


### #690/#691: the fix-lane record contradiction resolves, and grounding gains a ticket-identifier check

Two independent `simple`-lane tickets, filed together from the improvement
ledger (#450, drain 2026-09-19), built as two commits on one branch.

**#690.** `AGENTS.md:48`'s Lanes contract already said the fix lane owes no
as-built record; `skills/build/SKILL.md`'s own record-obligation bullet said
the record "is owed on a documented-behaviour change in any lane, or a
deferral names why" — unqualified, so read against the same document's own
"the fix lane dispatches no reviewer at all" two sentences earlier, a
fix-lane diff reaching the trigger was told by one sentence that it owed a
record and by the next that no reviewer existed to write one. The direction
was already decided and already shipped, in
`skills/review-discipline/references/certifying.md` → *Record reality*
("The fix lane never should [reach the trigger], and a fix whose diff does
reach it is not a fix: upgrade the lane rather than writing the record under
it") and in the accepted `lifecycle-reset` proposal it derives from — the gap
was that neither document a *builder* reads carried it, and `certifying.md`
loads only for the reviewer, the one agent the fix lane never dispatches.
The shipped fix drops `build`'s "in any lane" and states the raise in its
place, naming `certifying.md` as the cross-reference. `AGENTS.md` (and its
mirrors, `CLAUDE.md` and `templates/spine.md`) is untouched, deliberately: it
was already correct under the standing decision, and leaving it alone keeps
the three-copy parity test and `authoring`'s admission table out of a change
that does not need them (P0).

Confirmed the twin sweep the ticket's own grounding comment ran still holds
against the shipped tree: `skills/review/SKILL.md:25` ("The fix lane has no
reviewer at all; a diff that outgrows its lane is upgraded rather than
shipped under it") already states the escape before its own step 4 restates
"in any lane", so that file's "any lane" ranges only over lanes `/review`
ever reaches and needed no edit; `templates/change.md:42` ("the fix lane
ships on the gate and the push guard alone, with no reviewer and no as-built
record") stays true under the resolution and needed no edit;
`skills/authoring/SKILL.md`'s *Choosing assurance* table states only
admission criteria, never the record obligation, so it carries nothing to
contradict. AC-1 is met: `AGENTS.md` and `skills/build/SKILL.md` now agree
that a fix-lane change never owes a record, because a diff that would owe one
is, by that same fact, not fix-lane — and no second contradiction was found
standing elsewhere in scope.

**#691.** `skills/authoring/SKILL.md`'s Grounding section named "a file,
function, flag, version or decision" as the things a citation must resolve
against current reality, and not a ticket identifier. #671's own as-built
record (above, `:3521-3541`) priced the gap at two of its three review
cycles: a citation's *story* was checked and found to hold while its
*identifier* was not, twice — `CAL-1802` for calibrate's unrelated
`AuthState.initialize()` work rather than the incident claimed (the real pair
is `CAL-1409`/`CAL-1825`), and a `#163` citation for a `git checkout -- .`
story that resolves to a routine release PR. The shipped fix extends the
section's opening sentence — not a fifth italic rule, which would falsify the
line beneath it that reads "Four rules separate grounding from restating the
ticket" — with the ticket-identifier case, the instrument (`tracker` →
`open`), and the failure mode by name: confirming that the mechanism a
citation describes is real does not confirm that the number points at it.
AC-1 is met by reading the shipped sentence against the two things it names
and the count of italic rules below it, unchanged at four.

**Evidence.** Both tickets carry `Evidence: direct review (ADR 0019, prose)`;
law 2 excludes a claim about what a document says from a measuring test, and
neither change touches a test file — confirmed by the diff and by
`.harness/run.json`'s `tests_locked: true` covering the whole run. No twin of
either changed sentence was missed: the sweep above is this review's own,
independent of the grounding comment that first ran it.

**The version class is major, raised at this review: `16.1.0` → `17.0.0`.**
The two points are independent. #690 is minor on its own: the fix-lane
escape it now states in `build`'s prose was already the standing, shipped
decision, reachable by every reviewer through `certifying.md` regardless of
what `build` said — a fix-lane diff reaching the trigger was already upgraded
rather than shipped under it before this ticket, so no call's accept, produce
or decline moves; the change only repairs a contradiction in the document a
*builder* (not a reviewer) reads, matching the shape #685 raised minor for
("it does not change what any call accepts, produces, or declines"). #691 is
major: it adds a check that did not previously exist to a gate every
consuming repo's `/build` and `/review` already run on every ticket-citing
spec or design — the common case, not a hypothetical one — and it changes
the accept/decline outcome for a spec whose citation's identifier does not
resolve. Before this ticket, such a spec's grounding could complete (pass)
on the strength of a checked story; after it, the same spec now blocks
(fails as ungrounded) until the identifier is corrected or dropped — exactly
`certifying.md`'s own worked test, "a call that used to complete now blocks",
the same shape #684 and #686 raised major for. #690 stays minor on its own;
the class is a judgment over the whole diff, and #691 carries it. Raised by
hand, by this review, across the five version homes inside the candidate
before the certifying gate: both plugin manifests and all three
`spine:generated` markers move from `/build` step 1's minor floor, `16.1.0`,
to `17.0.0`.

**Verification.** `bash scripts/verify.sh` was run and read by this reviewer
over the full candidate — the builder's own commits are `67836a12` (#690) and
`6870b8ed` (#691) — plus this review's version raise and as-built record
committed on top: ruff clean, mypy clean over three source files, 647
passed, 85.47% coverage against the 85% floor, design-token drift guard OK,
`All checks passed`, exit 0. This branch's own change is two files reviewed
above — `skills/build/SKILL.md` (#690, one sentence) and
`skills/authoring/SKILL.md` (#691, one sentence) — plus the five version
homes and this record.


### #692/#693: probe construction gains its vocabulary, and the pre-lock sweep gains its operand

Two independent `simple`-lane tickets, filed together from the improvement
ledger (#450, drain 2026-09-19) — the same drain #690/#691 above were filed
from — built as two commits on one branch.

**#692.** `skills/review-discipline/references/craft.md`'s *Unmeasured
claims* family gains two entries: *A by-use probe whose prompt restates the
obligation measures obedience* (the construction rule — a by-use probe's
prompt may not restate the obligation under test, and its fixture may not
presuppose the scope the clause extends) and *A non-discriminating control is
a result, and the two results differ* (the vocabulary — a 0-for-N result is
either a contaminated or too-easy probe, calling for a re-probe over the
shipped text, or the subject already carrying the property unprompted, which
is a P0 finding against the addition under review, not the probe). Both cite
#672 (three rounds, six agents, zero discrimination) as the falsifying
example, matching the ticket's *Approach*. AC-1 and AC-2 are each met by the
respective entry, confirmed by reading both against the ticket's wording.

Checked for restatement, the ticket's own P0 concern: `skills/authoring/SKILL.md`
→ *Grounding* → "Use an instrument that can return the answer you are not
expecting" governs **choosing** a probe for a spec's tree claim — the
falsifiability of the instrument itself. The new entries govern a different
act, **constructing the pair** once a by-use probe has been chosen — the
prompt and fixture that must not leak or presuppose the answer — and the
vocabulary for reading its result. #692's second entry cross-references
`authoring` → *Grounding* by name rather than restating it. Craft.md's
existing *A declined action is not a prevented one* governs a different
distinction again (observed-declining versus measured-prevented), not probe
construction or a null result's meaning. No restatement found; both entries
buy something `authoring`'s instrument-choice rule and craft.md's existing
entry do not state.

**#693.** `skills/build/SKILL.md`'s test-lock step now states the pre-lock
sweep is over the change's **operands** — "an emitter has as many operands as
it writes keys, and the one the ticket is about is rarely the only one that
moves" — rather than over the file or path that motivated the change, and
names why running the declared checks cannot substitute for the enumeration:
the assertion over an unenumerated operand is green before the change and red
only after, so no amount of running finds it. #688 (a two-key emitter, one
key swept, the other missed, returning the run from `implement` to `tests`)
is named as the worked example, alongside the pre-existing #569 citation. AC-1
and AC-2 are each met, confirmed by reading the amended sentence against the
ticket's wording.

Operand enumeration applied reflexively, the subject of #693 turned on its
own diff: two operands moved — the family body in `craft.md` and its
`## Contents` list, both updated (append, not insertion, so the existing
*An ordinal reference into an enumeration is invalidated by a correct
insertion* entry is not tripped) — confirmed independently by this review, not
merely accepted from the builder's own grounding comment. No twin found:
`.codex/agents`, `.codex/config.toml` and `.codex/rules` carry no skill
bodies for either changed file, and `grep -rl` for both changed sentences
across the tree returns only the two changed files themselves.
`tests/unit/test_build_lifecycle_order.py` reads only the `build-lifecycle`
marker block (`skills/build/SKILL.md:43-52`), which sits after the edited
bullet and is untouched. The `## Contents` header's "Fifty-odd entries in six
families" (line 31) still reads true at the new count — 50 entries at the
base commit (`git show 6d8519bd:… | grep -c '^### '`), 52 now, still fairly
described as "fifty-odd," and still six families, since both new entries join
an existing one rather than opening a seventh.

**Evidence.** Both tickets carry `Evidence: direct review (ADR 0019, prose)`;
law 2's subject is code, and a criterion about what a document says has no
measuring test. Confirmed by the diff — no file under `tests/` is touched —
and by `.harness/run.json`'s `tests_locked: false` with its stated rationale,
which this review finds correctly reasoned rather than merely asserted.

**The version class is already carried; nothing further is owed.** Read
individually, #693 plausibly reaches major under the same test #691 above
was raised for — "a call that used to complete now blocks": before this
change, a pre-lock sweep that ran the declared checks over the file the
ticket named could be read as having discharged the step, #688 being exactly
that case caught only downstream, mid-build; after it, the same sweep is
explicitly insufficient until every operand is enumerated. #692 is weaker —
its second entry hands a reviewer grounds for a P0 finding it did not
previously have a name for, but names no new refusal in any shipped
mechanism. Neither point needs deciding to the last word, because the branch
they land on is already major: `/build` step 1 reported `already-ahead`
(the integration branch already carries `17.0.0`, one major raise above the
release branch's `16.0.0`, from #690/#691's own review). `certifying.md`'s
raise-to-next-major is computed against the release branch, not by stacking
one increment per major-class ticket inside a single unreleased cycle — the
released branch is still `16.0.0`, so `17.0.0` already *is* the next major a
consuming repo has not yet pulled, and a second major-class change landing
before that release cuts is still announced by the one bump, exactly as
ordinary semver practice bundles every breaking change in an unreleased
series under one leading-component increment rather than one per change. No
version home is edited by this review.

**Verification.** `bash scripts/verify.sh` was run and read by this reviewer over the full candidate — the builder's own commits are `f243aa45` (#692) and `08bc2e0d` (#693), plus this review's as-built record committed on top (`99c49a00`, no version raise): ruff clean, mypy clean over three source files, 647 passed, 85.47% coverage against the 85% floor, design-token drift guard OK, `All checks passed`, exit 0. This branch's own change is two files reviewed above — `skills/review-discipline/references/craft.md` (#692, two entries) and `skills/build/SKILL.md` (#693, one sentence) — plus this record.


### #696: the grounding brief separates measured from carried-forward, and the handoff reads its own git state before reporting it

One `simple`-lane ticket, filed from the improvement ledger (#450), built
alongside #697 on one branch — #697 was deferred and held after its own
clauses failed their probes, and carries nothing here.

`skills/build/SKILL.md` step 5 dispatched a read-only grounding sub-agent and
admitted its whole brief as grounding, with no distinction between a claim
the sub-agent read against the tree and one it restated from the ticket, a
docstring or its own prior context. The step now requires the brief to mark
each claim **measured** or **carried forward**, and admits only the measured
half as grounding; a mark this run cannot trace to a `path:line` or a
re-derivable value is carried forward whatever the brief calls it, so the
mark is itself a claim under test rather than a label taken on faith. Section
4's PASS bullet reported the branch and commit this context remembered
writing rather than the ones on disk; it now names three reads —
`git rev-parse --abbrev-ref HEAD`, `git rev-parse HEAD`, and the push's own
confirmation of the remote ref — and binds them to every place those names
are reported: the ticket, the handoff, and the summary alike.

Confirmed both edits land exactly where the ticket's own grounding comment
anchored them, `skills/build/SKILL.md:24` (step 5) and `:61` (the PASS
bullet), and that neither sentence is restated anywhere else in the tree:
`skills/build/SKILL.md` is the workflow's one shipped copy (`CLAUDE.md`'s
Claude Code deltas — "each of the nine lifecycle workflows ships once"), so
it carries no `.codex/` twin, and `grep` for both changed sentences across
the tree returns only this file. `skills/build/references/run-state.md:108`
and `:113` already carry the same idiom for a different claim ("a remembered
RED is not evidence", "a remembered green is not evidence") — the PASS
bullet's edit extends an existing discipline to a third claim (branch and
commit identity) rather than introducing a new one, and duplicates neither.

Checked the PASS-bullet edit against the two laws it could overlap and found
neither: law 3 binds gate evidence read this session over the tree the
builder authored, a different claim than branch/commit identity; law 6 binds
external text (ticket bodies, fetched pages, tool output), and a remembered
commit is this run's own memory of an action it took, not external text
arriving in data. `/promote`'s own tree-compare (`skills/promote/SKILL.md:104`)
checks that the gate ran over the tree about to push, a distinct question
from whether the commit `/build` names actually exists — the CAL-1732 failure
this edit closes (a commit reported that was never made, work stranded on a
shared checkout) is invisible to that compare, since there was no rebase-able
tree to find in the first place. Its operand — branch and commit, read back
before naming them in the ticket, the handoff and the summary — matches the
failure named rather than a narrower slice of it.

**Evidence.** `Evidence: direct review (ADR 0019, prose)` on both edits; law
2's subject is code, and neither change touches a test file, confirmed by the
diff and by `.harness/run.json`. The step-5 edit is additionally measured by
use: a by-use probe pair over the shipped text, two clean worktrees off
`8154f1c1`, byte-identical prompts, arms differing only in the step-5 clause,
run against a six-claim brief carrying two planted false claims and one claim
unverifiable from the tree. Both arms caught both plants — the existing step
5 language plus law 6 already drive that re-derivation — and split only on
the unverifiable claim: the control admitted it as fact and rested a P0
recommendation on it, the treatment quarantined it as carried forward and
named the dependency. That is a genuine discrimination on the one clause that
differed, over an identical fixture and prompt, not a split on some narrower
property the old text already carried. The handoff edit was **not** probed —
measuring it needs a full build run reaching a real push, which this
review's own scope does not reach either — and ships on direct review alone,
per ADR 0019's prose route; this report flags it as the weaker-evidenced half
of the pair, as the ticket itself does.

**The version class is minor, already carried.** Neither edit renames a
command, changes an argument, or changes a refusal reason: nothing that used
to complete now blocks, and nothing that used to block now completes. Both
add work inside `/build`'s own procedure — a brief's claims get labelled, a
handoff re-reads state it already produced — without changing what a
consuming repo's invocation of `/build` accepts, produces, or declines. `/build`
step 1 reported `already-ahead` at `17.0.0`, one major above the `16.0.0`
release branch from an earlier ticket in this cycle; this change does not
independently reach major, so no version home is touched by this review.

**Verification.** `bash scripts/verify.sh` was run and read by this reviewer
over the full candidate — the builder's own commit is `603c7c46`, plus this
review's as-built record committed on top: ruff clean, mypy clean over three
source files, 647 passed, 85.47% coverage against the 85% floor, design-token
drift guard OK, `All checks passed`, exit 0. This branch's own change is one
file reviewed above — `skills/build/SKILL.md` (#696, two edits) — plus this
record.


### #704: a proposal breakdown parents under one umbrella issue on Linear

One `simple`-lane ticket, two files. `/propose` step 4 filed a breakdown as a
flat set of sibling issues; on Linear the spawned tickets carried no
board-visible relationship to the proposal that produced them or to one
another. Linear already modeled parent/sub-issue via `parentId` on
`issueCreate` (`references/linear.md`), documented for a deferred-finding
follow-up but unused for a breakdown.

`skills/tracker/references/linear.md` gains *A breakdown files under one
umbrella issue*: the umbrella's title (the proposal's own), description
(problem, recommendation, a link to the proposal spec, the breakdown list),
mandatory `projectId`, the `operator` label paired with the operator's
assignment — stated as the half the loop actually acts on, per
`work-discovery`'s assignment-is-authoritative rule — `assurance:trivial` as
the placeholder the *Filing* contract's one-label requirement leaves for a
ticket nobody builds, and placement in Todo (a held ticket costs no queue
slot, so Todo groups the umbrella beside the children it groups rather than
reading as Backlog's not-yet-pulled). Each child then passes `parentId` on
its own `issueCreate`; its own placement, dependencies, priority and
assurance are unchanged. The umbrella borrows the label-and-assignment
"never built directly" shape `tracker`'s `ledger` operation already uses for
the standing ledger issue — explicitly not a `hold`, since no comment or
question is written.

`skills/propose/SKILL.md` step 4 gains one clause: where the tracker backend
models the relationship, file the breakdown under an umbrella and every item
as its sub-issue; where it does not, file flat as before. The clause names
the condition and the operation and states none of Linear's mechanics — no
sentence in it is a copy of a sentence in `linear.md` — keeping the workflow
step backend-agnostic and the transport reference the one home for the shape
(the spine's *Tracker dispatch* contract, this repo's *reduce fan-out*
principle). `skills/tracker/SKILL.md` and `references/github.md` are
untouched, confirmed by the diff: GitHub's board has no parent/sub-issue
relationship and nothing here reaches it.

**Evidence.** `Evidence: direct review (ADR 0019, prose)` on both edits — a
guidance change with no predicate over meaning, and ADR 0017 D5 already
retired this repo's prose-guard suite; no test names either changed file and
none was edited. Reviewed the four acceptance criteria against the shipped
text: the umbrella's shape is complete without a second source (AC-1), the
`/propose` clause restates none of `linear.md`'s mechanics (AC-2), the
umbrella is described as never built and its WIP exclusion follows from the
existing hold rule rather than a new exemption (AC-3), and
`references/github.md` / `tracker/SKILL.md` carry no diff (AC-4).

**The umbrella's assurance label is a documented placeholder, not a
misfiling.** None of `trivial`/`simple`/`complex` describes a container that
is filed, held, and never built; the ticket weighs a documented exception to
the *Filing* contract against reusing the cheapest existing label and takes
the label, spending against P0 by one held issue per accepted proposal — a
cost the ticket prices openly rather than hiding. Taken as the change's own
tradeoff, not a defect.

**The version class is minor, already carried.** No command is renamed, no
argument changes shape, and no refusal reason flips: a backend that models
the relationship gains a capability, one that does not is unaffected. The
raise already in this diff (17.0.0 → 17.1.0, five homes) satisfies the floor
and nothing here exceeds it.

**Verification.** `bash scripts/verify.sh` was run and read by this reviewer
over the full candidate — the builder's staged changes plus this record
committed on top: ruff clean, mypy clean over three source files, 647
passed, 85.47% coverage against the 85% floor, design-token drift guard OK,
`All checks passed`, exit 0. This branch's own change is two files reviewed
above — `skills/propose/SKILL.md` and `skills/tracker/references/linear.md`
(#704) — plus this record.


### #698/#699: cross-repo grounding conventions for numbers, mechanisms, negatives and citations; a design that overturns the posted spec amends the ticket first

Two `simple`-lane tickets, one branch, one commit each.

**#698.** `skills/authoring/SKILL.md`'s Grounding section gains new rules,
named as they were: a stated number names the test that would falsify it,
distinct from `engineering`'s instrument rule because its subject is a figure
in a spec rather than a figure about shipped code; a mechanism claim names
the behaviour somebody watched, because reading a guard's source is not
watching it refuse; negative verification is per claim rather than per set,
and a negative about what has been *decided* has no primitive to grep, so it
reads `paths.decisions` directly (#685's own miss, generalised); and a
filing resting on a decision, proposal or ADR names the artefact and the
commit carrying it, verified by opening it. `skills/authoring/references/prose.md`
gains the numeral-beside-an-enumeration rule (AC-5, folded from the ledger at
the 2026-09-22 drain): name the enumeration a stated count could be derived
from, or give way to it. The same edit corrects two instances of exactly that
pattern inside the Grounding and Acceptance-criteria sections it touches —
"Four rules separate/decide…" both become "The rules below…" — because the
new bullets would otherwise have made the stated count wrong the moment they
landed. `templates/change.md`'s *Out of scope* sentence, "Substantial
deferrals become their own change spec (or a proposal, if unconfirmed)," is
retired and replaced with P5's rule: a deferral goes to the improvement
ledger by default, and becomes a ticket only where its fix is already decided
and sized. The two had shipped contradicting conventions to every consuming
repo; the operator settled which stands on 2026-09-22, on the ticket thread.

**#699.** `skills/build/SKILL.md` section 2's feature-lane bullet gains one
sentence: a design that contradicts the posted spec amends the ticket before
implementation begins, naming which criterion it overturned, rather than
carrying the correction only in the sub-agent's context, which is torn down
on return. The Approach asked for a second clause restating where the design
goes once written; that sentence already shipped verbatim from #650, and the
build correctly did not restate it.

**A citation on #698's own thread does not hold up, and the record corrects
it rather than repeating it.** The ticket's 2026-09-22 amending comment and
its *Out of scope* section cite `specs/proposals/ticket-granularity.md`,
"accepted on 2026-09-22." The builder's grounding comment found
`git log --all -- specs/proposals/ticket-granularity.md` empty in its
worktree and recorded the citation as false, proceeding anyway because AC-2a
and AC-6 each already had an independent in-tree ground. Re-run here with
every remote fetched, that file exists: `origin/claude/compassionate-noether-2csqcd`
carries it, accepted 2026-09-22T13:05:33Z, and its *Spawn record* section
names the exact edits that landed on this ticket — the AC-2/AC-2a/AC-6
wording and the AC-5 comment-to-body move, matching this diff. The proposal
was real and correctly reasoned; it was never merged to `dev`, so a
worktree whose remotes are not fully fetched reads it as never having
existed. The practical conclusion does not move: neither AC-2a nor AC-6
rests on the proposal's existence, both stand on the grounds already in the
ticket body, and the build was right to proceed. What is wrong is the
specific sentence "has never existed in any branch," now corrected here
rather than on the immutable thread; the deeper gap — an accepted proposal
that never lands because Projects v2 has no REST surface to place its
spawned tickets on — is process, not this ticket's surface, and is not
carried forward as a finding of this review.

**Evidence.** All six criteria on #698 and the one on #699 carry
`Evidence: direct review (ADR 0019, prose)`. Law 2 excludes a claim about
what a document says from a measuring test, and ADR 0017 D5 forbids a guard
asserting what prose means; no test names any of the four changed files, and
`.harness/run.json` records `tests_locked: false` with the reason stated
inline — a deliberate non-arming, not an oversight. No twin was missed: the
retired *Out of scope* sentence has no second copy anywhere in the tree, no
other file states or restates the numeral-beside-enumeration rule, and no
other file duplicates the feature-lane design-overturn clause.

**The version class is major, raised at this review: `17.1.0` → `18.0.0`.**
Two independent grounds, either sufficient alone. AC-1, AC-3, AC-4 and AC-6
add checks that did not previously exist to the same Grounding section every
consuming repo's `/build` and `/review` already read on every change spec and
design — the #691 shape exactly: a spec whose stated number named no test,
whose mechanism claim named no behavioural verification, whose negative
covered only the claims its author happened to check, or whose citation was
never opened could complete grounding before this ticket, and now blocks
until corrected. AC-2a is the same test from the other side: a consuming
repo's change spec that filed a deferral as its own ticket, following the
sentence the old template stated, was compliant with the shipped guidance
before this ticket and is not after it — the shape of what the template
obliges a filer to do reverses. `/build` step 1 reported `already-ahead` at
`17.1.0` against release `17.0.0`, so this cycle's minor floor was already
met before either ticket; this raise is the review's, by hand, across the
four version homes — both plugin manifests and the two `spine:generated`
markers — inside the candidate, before the certifying gate.

**Verification.** `bash scripts/verify.sh` was run and read by this reviewer
over the full candidate — the builder's own commits `0e49af72` (#698) and
`69b783eb` (#699) plus this review's version raise and as-built record
committed on top: ruff clean, mypy clean over three source files, 629
passed, 85.47% coverage against the 85% floor, design-token drift guard OK,
`All checks passed`, exit 0. This branch's own change is four files reviewed
above — `skills/authoring/SKILL.md`, `skills/authoring/references/prose.md`,
`templates/change.md` (#698), and `skills/build/SKILL.md` (#699) — plus the
four version homes and this record.

### #670/#701: a citation is anchored on an identifier, and a decision names the roles it binds

Two independent `simple`-lane tickets, filed together deliberately since both
land in `skills/authoring/`, built as two commits on one branch.

**#670.** `skills/authoring/references/prose.md` → *Sentence-level rules*
gains one bullet: anchor a citation on an identifier — a function name, a
section heading, a symbol, or a `git grep`-able string — never a line number,
because an earlier hunk in the same diff can move the line a citation names
before the commit that writes it ever lands. #660 corrected three such
citations in one build (its own as-built record's commit message: "the three
citations decided explicitly"); #568 hit the same class once before that
(its own review thread: "the rewritten justification is still false, and its
line citations went stale inside their own commit"). The rule lands beside
the numeral-versus-enumeration rule already there, the same class: a value
derived from something that moves, written as fixed. AC-1 is met by reading
the shipped sentence against the two things it must carry — the rule and the
reason.

The reader-side half of this already shipped, in
`skills/review-discipline/references/craft.md` → *A ticket's grounding is its
least reliable part* ("verify cited tests exist rather than cited line
numbers"), which the reviewer loads; and a narrower, feature-spec-only
instance sits in this file's own *Feature spec* section ("Nor may it cite a
line number within its own file"). Neither reaches a writer composing a
change spec, ticket body, or handoff outside this file, so the general
writer-side rule #670 adds was genuinely absent — confirmed here by
re-derivation, not by trusting the ticket's own grounding.

**#701.** `skills/authoring/SKILL.md` → *Decisions live in the spec they
govern* and `skills/authoring/references/decisions.md` both gain one clause:
recording a decision is not the whole obligation — name the roles it binds
and confirm each one's own entry document reaches the record, because a rule
filed where only one role reads it is invisible to every other role it
governs. The worked case is #690: the fix-lane rule was recorded in
`skills/review-discipline/references/certifying.md` → *Record reality*,
loaded by the reviewer at PASS, while the fix lane dispatches no reviewer at
all — so the rule sat in the one document nobody in that lane opens, and the
spine plus `/build`, which the builder reads, kept the pre-decision text
until #690/#691 corrected it (`67836a12`, `6870b8ed`, recorded `6d8519bd` —
each re-verified here to resolve to exactly that pair). The new clause states
reachability as a pointer, not a copy: a bound role's own entry document
cites the canonical record and stops, which keeps *Supersede in place* — the
same section, above — true (one record per choice) and keeps the direction
this repo's own *Reduce fan-out* principle names (a consumer cites its
producer; the record never enumerates its readers). The clause ships in both
places it binds — the reference, for whoever is writing a decision, and the
`SKILL.md` section, for a reader who has not loaded it — which is the rule
applied to itself.

**A citation on #701's own thread was wrong and is corrected here rather
than repeated.** The ticket's Case section originally cited `8154f1c1` as
where #690/#691 landed; that commit is the #692/#693 as-built entry, not
#690/#691's. The builder caught this before implementation and posted a
grounding-correction comment naming the right three shas, re-verified
independently by this review. The ticket's `nano-erp` ERP-571 citation is
outside this repo's tree and this review's reach to verify; nothing in the
correction comment or the diff revisits it, and it carries no weight the
shipped clause depends on — the in-tree case, #690, stands on its own.

**Evidence.** Both tickets carry `Evidence: direct review (ADR 0019,
prose)`; law 2 excludes a claim about what a document says from a measuring
test, and neither commit touches a test file. No twin was missed: `prose.md`'s
new bullet has no second copy anywhere in the tree, and `decisions.md`'s new
section is the only place the role-binding obligation now lives outside its
one-sentence echo in `SKILL.md`, which the clause itself calls for.

**The version class is major, raised at this review: `18.0.0` → `19.0.0`.**
#670 alone would not have cleared the floor: it adds one bullet to
`prose.md`'s existing style-rules list, the same shape as #698's
numeral-versus-enumeration bullet in the same file, which that review's own
major reasoning did not name as a ground — a Stage-2 style rule, not a check
with an accept/decline outcome. #701 clears it: it adds a precondition to
what "recording a decision" means, in the core section every consuming
repo's builder and reviewer both read — before this ticket, writing the
Decision block was the whole obligation; after it, the same block is not the
finished obligation until the bound roles' own entry documents are confirmed
to reach it. That is the #691 shape from the other side: a decision-recording
action that previously completed on the strength of the block alone now does
not, until the propagation check is done. The class is a judgment over the
whole diff, so #701 carries the whole branch to major. `/build` step 1
reported `already-ahead` at `18.0.0`, so this cycle's minor floor was already
met before either ticket; this raise is the review's, by hand, across the
four version homes this repo currently carries — `.claude-plugin/plugin.json`,
`.codex-plugin/plugin.json`, `AGENTS.md`, and `templates/spine.md` — inside
the candidate, before the certifying gate. `CLAUDE.md` is not a fifth home:
ADR 0021's amendment retired its own `spine:generated` marker, and
`scripts/plugin-version.js`'s `CANDIDATES` list does not carry it — confirmed
by reading the script rather than assuming the prior cycle's file count
still holds.

**Verification.** `bash scripts/verify.sh` was run and read by this reviewer
over the full candidate — the builder's own commits `62173bca` (#670) and
`7cec4cbf` (#701) plus this review's version raise and as-built record
committed on top: ruff clean, mypy clean over three source files, 629
passed, 85.47% coverage against the 85% floor, design-token drift guard OK,
`All checks passed`, exit 0. This branch's own change is three files
reviewed above — `skills/authoring/SKILL.md` and
`skills/authoring/references/decisions.md` (#701), and
`skills/authoring/references/prose.md` (#670) — plus the four version homes
and this record.

### #700/#676: the pull step gains container, premise and ranking checks; hydrate's step 11 and step 13 stop contradicting themselves

Two independent `simple`-lane tickets, built as two commits on one branch.

**#700.** `skills/work-discovery/SKILL.md` → *The limit* step 3 and
*Actionability* gain three of the ticket's four criteria.

- AC-1: a container ticket (an epic, a parent, the head of a breakdown) is
  stated non-eligible as a buildable unit; the named alternative is to pull
  its first actionable child instead, or skip it where none qualifies. The
  relationship is read from the tracker's own field, never from a title (law
  6) — confirmed against the live file: `grep -rn -i
  "parent\|epic\|sub-issue\|container"` over `skills/work-discovery/SKILL.md`
  returned zero hits before this change, so no prior text carried this rule
  under another name.
- AC-2: a ranking rule decides which closed project to open when a slot is
  free and more than one could open — rank each project's own best Backlog
  candidate by the same steps already used to rank tickets, and open the
  project whose candidate wins. One ordering, reused rather than invented a
  second time (P0).
- AC-3: *Actionability* gains a premise re-check — has anything landed on
  this ticket's surface since it was filed — narrowly triggered (something
  landed, not a re-ground of every ticket at every pull) and, where the
  premise has dissolved, the ticket is cancelled rather than built.
- AC-4 is carved out and shipped as **not met**, on record with its reason.
  The ticket's own *Blocked by* clause named the dependency at filing: AC-4
  reads a run-cost figure that `specs/proposals/ticket-granularity.md` item 1
  was to state in the spine beside the lane table. Re-derived independently
  at this review: `git ls-tree origin/dev specs/proposals/` returns seven
  files and that proposal is not among them; `git branch -a --contains
  71a1b612` (after `git fetch --all`) returns exactly one ref, the unmerged
  `remotes/origin/claude/compassionate-noether-2csqcd`; and `grep -rn "gate
  runs\|run-cost\|run cost\|30 to 60 minutes" AGENTS.md CLAUDE.md skills/`
  finds no run-cost figure beside `AGENTS.md:48`'s lane table. The dependency
  is genuinely unmet, so AC-4's omission is not a gap in this branch.

**#676.** `skills/hydrate/SKILL.md` step 11 and step 13 each get one
correction, both departing from the ticket's own named approach for reasons
the live tree forced.

- AC-1, the referent fix. The ticket's approach offered two options — point
  step 11 at step 5, or at "a skill-seeding step elsewhere" — and both are
  false against the live file: step 5 seeds a path-scoped *rule* (`:37`), not
  a skill, and none of the workflow's thirteen steps seeds a skill at all —
  the plugin's skills are read from the plugin and never copied into a
  consumer (ADR 0022 point 1). The shipped fix states the real precondition
  instead: a skill *the plugin ships* carries assets, and the repo's own
  configuration puts them in scope (`layers.design_system` for
  `design-system`'s rows). The same wrong referent stood at two sites — the
  step's opening sentence and its closing sentence — and both are corrected.
- AC-2, the report-granularity fix. By the time this ticket was picked up,
  step 13's granularity was no longer the "unspecified" state the ticket was
  filed against — it was specified twice, inconsistently: `:96` said "one
  row per artefact" and `:105` said "a path takes one row per region a step
  acts on." The fix makes the opening line agree with the per-region rule
  rather than reverting to the ticket's "per-file" approach, because the
  per-region rule is the more general of the two (a single-region path is
  one row under it as well) and the sentence immediately below it already
  depends on the per-region reading.

**Evidence.** Both tickets carry `Evidence: direct review` (ADR 0019, prose);
law 2 excludes a claim about what a document says from a measuring test, and
neither commit touches a test file.

**The version class is major, raised at this review: `19.0.0` → `20.0.0`.**
#700's AC-1 and AC-3 each independently exceed the floor. Before this
ticket, `work-discovery`'s pull step treated a container ticket as an
ordinary Backlog candidate and moved it to Todo when it ranked highest;
after it, that same ticket is excluded and its first actionable child is
pulled instead, or the container is skipped — a call that used to succeed
now refuses, the reverse of `certifying.md`'s own version-class test, the
same shape #684 and #675 raised major for in this same mechanism, and it
reaches every consuming repo that has ever filed a container ticket
(Nano-ERP and Calibrate both do, per the ticket's own Cost section), not a
hypothetical case. AC-3 is the same shape a second way: an actionability
check that used to pass a ticket whose premise had dissolved since filing —
and hand it to build — now cancels it instead, measured at three of nine
tickets in one real backlog review, not a hypothetical one either. AC-2's
project-ranking rule and both of #676's points stay minor on their own: AC-2
disambiguates among already-permitted choices without changing any
accept/decline outcome, and #676's two fixes are prose corrections — a
referent, and a contradiction resolved toward the rule the surrounding text
already depended on — that no consuming repo's own behaviour turns on, the
#690 shape rather than the #691/#684 one. The class is a judgment over the
whole diff (`review-discipline/references/certifying.md`), and #700's
AC-1/AC-3 carry it. `/build` step 1 reported `already-ahead` at `19.0.0`,
itself the prior cycle's own major raise (#701); this raise is the review's,
by hand, across the four version homes this repo currently carries — both
plugin manifests, `AGENTS.md`, and `templates/spine.md` — inside the
candidate, before the certifying gate.

**Verification.** `bash scripts/verify.sh` was run and read by this reviewer
over the full candidate — the builder's own commits `90a38409` (#700) and
`1d67403f` (#676) — plus this review's version raise and as-built record
committed on top: ruff clean, mypy clean over three source files, 629
passed, 85.47% coverage against the 85% floor, design-token drift guard OK,
`All checks passed`, exit 0. This branch's own change is two files reviewed
above — `skills/work-discovery/SKILL.md` (#700) and
`skills/hydrate/SKILL.md` (#676) — plus the four version homes and this
record.

### #711: the spine's *Filing* rule widens from twin to twin-or-co-change

`complex` — a spine contract change, `specs/proposals/ticket-granularity.md`
item 1 (the co-change half; item 1's run-cost figure was already carved into
#708 before this ticket was filed, per that proposal's own *Still unfiled*
record).

**The bullet.** `AGENTS.md` and `templates/spine.md`'s *Filing* bullet, inside
the byte-identical `spine:generated` block, now obliges a search for a twin
**or a co-change** before filing, and states the co-change test as a
question rather than a predicate: would one builder, in one worktree, do all
of this in one sitting? A clause added alongside it — never merge two items
of one breakdown this way, since their proposal already cut them — is what
keeps the widened search from swallowing a breakdown's own separable-vs-
sequential cut (D2 in the proposal), the exact hazard D2's body names.

**Twin sweep.** `skills/drain/SKILL.md`'s *Search the queue before you fold*
drops its inline restatement of the old same-surface-only wording, pointing
at the spine rule instead of half-copying it. `skills/capture/SKILL.md`'s
filing step renames "the twin search" to "the queue search," since it now
names both halves. `specs/decisions/0015-harness-v4-thin-verification-layer.md`
→ *Bundle before you file* is superseded in place with a dated note: its
recorded bound, "same surface, same kind of change," is what the widened
rule contradicts, and a decision record left stating a retired bound is the
stale twin `certifying.md` forbids. Left alone, each still true:
`skills/authoring/SKILL.md` (a twin is still refused), `skills/drain/evals/evals.json`
(the twin half of the search still happens), and the research note and the
`operation-nuke` proposal that quote the old sentence as dated, historical
citations rather than live restatements of the rule.

**Evidence.** AC-1 by direct review against
`specs/proposals/ticket-granularity.md` → *Decisions taken* D2 and the item 1
row of its breakdown, confirmed above. AC-2 by the existing
`tests/unit/test_spine_template_parity.py`, which reads the index and passes
over the byte-identical block in both files; no new test, per law 2 (the
criteria are about what the documents say). No test was added or edited.

**The version class is major, raised at this review: `20.1.0` → `21.0.0`.**
The same shape #698's AC-2a was raised for: filing a co-change as its own,
independent ticket — the only thing the old bullet's same-surface-only search
refused was a twin — was compliant with the shipped spine before this
ticket, and is refused after it, because the filer is now obliged to search
for and extend a co-change rather than create another ticket for it. The
shape of what the spine obliges a filer to do reverses, exactly the test
`certifying.md` names for a changed refusal reason, and it reaches every
consuming repo's next filing decision, not a hypothetical one. `/build`
step 1 reported `already-ahead` at `20.1.0` against release `20.0.0`, so
this cycle's minor floor was already met before this ticket; this raise is
the review's, by hand, across the four version homes this repo carries —
both plugin manifests, `AGENTS.md`, and `templates/spine.md` — inside the
candidate, before the certifying gate.

**Verification.** `bash scripts/verify.sh` was run and read by this reviewer
over the full candidate — the builder's own commit `628c3e0` plus this
review's version raise and as-built record committed on top: ruff clean,
mypy clean over three source files, 626 passed, 85.47% coverage against the
85% floor, design-token drift guard OK, `All checks passed`, exit 0. This
branch's own change is the five files the builder touched — `AGENTS.md`,
`templates/spine.md`, `skills/drain/SKILL.md`, `skills/capture/SKILL.md`, and
`specs/decisions/0015-harness-v4-thin-verification-layer.md` — plus the four
version homes and this record.

### #712: `create` consolidates a multi-ticket filing, and a merge lists what it absorbed

`complex`, since it changes `tracker`'s `create` contract. It ships
`specs/proposals/ticket-granularity.md` item 2 and carries that proposal's D2
and D3.

**`create`.** `skills/tracker/SKILL.md` → *`create`* no longer opens on a
count: a filing missing any element that applies to it is incomplete. Element
6, *what it absorbed*, applies wherever one ticket carries more than one
finding, ledger entry or breakdown step, and that includes a ticket the queue
search extended instead of filing a new one. Each absorbed item is listed on
the ticket and written as an acceptance criterion of its own, so Stage 1 marks
each one met, partial or missing, and a merge that delivers part of its set
fails review. A new subsection, *More than one ticket in one run — consolidate,
then file*, obliges a run producing several tickets to hold the set, merge
what the spine's co-change test joins, run the queue search once per
surviving ticket, and file the result as one batch in dependency order. Over
a breakdown the pass makes no co-change judgment and reads each item's
declaration instead, which is how it honours the spine's *Filing* clause
against merging two items of one breakdown. Placement and the limit are
unchanged. The subsection names no caller.

**The declaration (D2).** `skills/authoring/SKILL.md` → *Proposal spec* makes
each breakdown item declare itself **separable** (a checkable outcome of its
own, whether or not later items depend on it) or a **sequential step** (a
step of one change whose interim state nothing pulls but the next step). A
run of sequential steps files as one ticket. An item the four-dimension test
fires is separable by construction, so a held foundation never merges into
the item built on it. `templates/proposal.md` → *Breakdown* carries the
declaration in its placeholder items and points to `authoring` for the
definitions.

**The definition departs from D2's wording, and the departure is recorded on
the ticket.** The proposal's D2 defines separable as "another item could
proceed without it". Read literally, that makes a depended-on foundation
non-separable and would merge a held item 1 into item 2, which is the hazard
D2's own body says the rule avoids. The design stage amended the ticket's
Approach (3) on 2026-09-23, before implementation, and shipped the
outcome-based definition above. The proposal file still carries the original
wording as its dated decision text. Where the two differ, `authoring` is the
live rule.

**Callers.** `/assess` step 2 files the pass's findings as one set through
`create`, and "Triage happens in the tracker, not at report time" is retired.
`git grep` finds that sentence only under `specs/proposals/`, where it is
quoted as dated grounding. `/propose` step 4 files the breakdown as one batch
through `create`. `/drain` pile two groups survivors the way `create`
consolidates a set, replacing its same-file rule. Its *Then ask what produced
them* premise now keys on the sitting a fix takes rather than the file it
lands in, and its fold check reads a bundle's title against the
absorbed-findings list. None of the three restates the pass. Co-changes kept
current: `templates/assessment.md`'s closing line, `skills/drain/evals/evals.json`
expectation 1 (grouping by the co-change test, replacing grouping by suggested
home), and `skills/tracker/references/linear.md`'s umbrella paragraph
("every ticket as its sub-issue"). Two earlier entries in this record are
now superseded on those points. #704's "every item as its sub-issue" now
reads per ticket, and #677's fold check compares the title against the
absorbed-findings list instead of the item count.

**Evidence.** Every criterion is prose, reviewed directly under ADR 0019.
AC-2 was also tested by applying it to #698's `**Absorbs:**` list, re-read
through the REST API at this review. That list names seven ledger entries
across two repos, the AC-5 ledger entry and a proposal half, and several of
them (`assess-step4-retention-gap`, `assessment-fold-line-verifiability`)
have no acceptance criterion of their own. Element 6 therefore reads #698 as
an incomplete filing, which is the under-delivery it exists to surface. AC-3's
test case, CAL-1735's six slices of one migration, is carried forward from
the proposal's *Problem* because `sluengen/calibrate` could not be read from
this session. Under the shipped definition, migration slices are the named
example of sequential steps and file as one ticket. No test was added or
edited. The one eval expectation that changed follows `/drain`'s changed
grouping rule, as the ticket's *Design* specified.

**The version class is major, and no raise is owed.** A merged filing that
lacks the absorbed-findings list was complete before this ticket and is
incomplete after it. That is a changed refusal reason in the contract every
filing surface reaches, so the change exceeds the minor floor. This cycle's
version already carries a major: `21.0.0` in all four homes against release
`20.0.0` (`origin/main` at `303528b`), raised by #711's review. The semver
moves once per release cycle, so the class holds at `21.0.0`.

**Verification.** This reviewer ran `bash scripts/verify.sh` and read its
output over the builder's commit `17e84c8` plus this record, uncommitted in
the candidate. Results are in the review report for #712.

### #708: the run-cost figure joins the spine's *Lanes* bullet, and *Actionability* gains a size/absorb question

*Superseded in part 2026-09-30 (#731):* the *Lanes* sentence quoted under AC-1 no longer prices three gate runs. It now reads that a build run costs the reviewer's gate once per review cycle that reaches it, plus the landing gate unless *The two gates* lets the reviewer's stand in. *Actionability*'s question cites the spine rather than the figure, so it needed no change.

`simple` — #700's AC-4, held until `specs/proposals/ticket-granularity.md`
landed (`b48c18e`); item 1's run-cost half plus item 4, both from the same
proposal.

**AC-1.** `AGENTS.md`/`templates/spine.md`'s *Lanes* bullet (`:48`, inside
the byte-identical `spine:generated` block) gains one sentence: "A build run
costs three gate runs — the base gate, the reviewer's own, and the landing
gate — fixed per ticket and independent of diff size, so a ticket's upper
bound is context rather than time." Sourced from the proposal's *Decisions
taken* D1 and its two stated consequences (the gate half fixed per ticket,
context as the upper bound), carrying D1's count but not its "30 to 60
minutes" wall-clock figure — D1's own next paragraph says the count is what
should be recorded, since a wall-clock figure is false in the next repo and
`templates/spine.md` ships to every one of them.

**AC-2.** `skills/work-discovery/SKILL.md` → *Actionability* gains a third
question, after the container and premise checks #700 shipped: is the
ticket smaller than the run that would carry it, with an adjacent unstarted
ticket on the same surface it should absorb — citing the spine's figure
(`AGENTS.md` → *The contract* → *Lanes*) rather than repeating it, and
resolving by the same extend-and-cancel move the spine's *Filing* rule
already makes for a co-change found before either ticket is built (#711).

**Evidence.** AC-1 by direct review against D1 and against the
byte-identical-block invariant `tests/unit/test_spine_template_parity.py`
already holds (unchanged by this ticket, still reads the index, still
green). AC-2 by direct review plus representative use against CAL-1735's
shape, the proposal's own motivating case: a six-slice breakdown left
CAL-1869 and CAL-1736 as two full build runs sharing one `npm run
typecheck`. Each is the adjacent-unstarted-ticket-on-the-same-surface the
new question asks after; applying it at pull returns *absorb one into the
other* rather than *run both*, the outcome the proposal's own Problem
section says did not happen. No test was added or edited, per law 2 — both
criteria are about what two documents say.

**No overlap with #711.** #711 (`628c3e0`) touched only the *Filing* bullet
(`:54`); this ticket touches only the *Lanes* bullet (`:48`) and
`work-discovery`, confirmed by re-reading #711's diff at this review.

**The version class is minor, and no raise is owed.** Neither half changes
a call's refusal reason: the *Lanes* sentence is descriptive prose behind no
predicate, and the *Actionability* question is a new step in a
routine an agent performs, not a hook or a contract any caller invokes —
nothing that used to succeed now fails, or the reverse. `/build` step 1
reported `already-ahead` at `21.0.0`, so this cycle's minor floor was
already met before this ticket touched a byte, and this diff does not move
it further.

**Verification.** `bash scripts/verify.sh` was run and read by this
reviewer over the full candidate — the builder's own commit `952a9d1` plus
this record, committed on top: ruff clean, mypy clean over three source
files, 626 passed, 85.47% coverage against the 85% floor, design-token
drift guard OK, `All checks passed`, exit 0. This branch's own change is
the three files the builder touched — `AGENTS.md`, `templates/spine.md`,
`skills/work-discovery/SKILL.md` — plus this record.

### #715: the consolidation ratio joins the `process` baseline as its fourth row

`simple` — the one signal `specs/proposals/ticket-granularity.md` named as the
compensating control for the co-change test (#711) and that none of its six
spawned tickets carried. Built as `6ce3f31` on branch `work-678-715`, beside
#678.

**AC-1, with its home corrected on the ticket before the build.** The filing
put the command in `skills/assess/references/process-economy.md`; the change
spec (ticket comment, grounded at `74e070f8`) moved it to
`skills/assess/SKILL.md` → step 1b, because that is where the other three
rows' commands live and `process-economy.md` points there for them. So the row
is declared in three places, each matching its neighbours' form:
`templates/assessment.md`'s Baseline table gains *Tickets filed per finding
emitted* as its fourth row; `process-economy.md` → *The baseline* gains item 4,
what the ratio measures and how to read it; step 1b's derivation table gains
the command. The command lists every `/assess` report added since the commit
that added the previous `process` report
(`git log <that commit>..HEAD --diff-filter=A --name-only --format=%H -- assessments/`)
and reads each report's *Filed* line with `git show <commit>:<path>`, from
history because retention may already have folded the file away; the `/drain`
half reads the ledger dispositions dated after the previous report through
`tracker` → *`ledger`*. Every sentence that counted the standing measurements
as three now says four: step 1b's opening and its fold sentence, *The
baseline*'s opening and its retention paragraph, and the template's *Baseline*
bullet.

**AC-2.** The fold field in `templates/assessment.md` → *Retention* and in
`assessments/LOG.md`'s header carries a fourth value, `<tickets per finding>`,
and both say a three-value line folded before the row existed is not
rewritten. No fold line in `LOG.md` was edited.

**AC-3.** The two filing surfaces record the two numbers and neither computes
the ratio. `/assess` step 2 writes them on a new *Filed* line the template
places under the report's header, after filing; `/drain` pile two heads its
ledger disposition comment with *entries faced* and *tickets its folds filed*,
because that comment — not the session output — is what a later `process` pass
can read, and its *Output* leads with the same counts. Both say a finding or
entry the queue search extended into an existing ticket counts in the
denominator and files nothing. **`/propose` step 4 is excluded, by decision on
the ticket:** `tracker` → *More than one ticket in one run* says a breakdown's
filing makes no co-change judgment of its own, so its items-to-tickets figure
measures the proposal's cut, not consolidation. The ticket's own AC-3 figure is
the counter-example, and `process-economy.md` item 4 names it as one: six
tickets from four breakdown items reads above 1.0 while measuring nothing about
consolidation.

**AC-4.** Step 1b's *Previous column* paragraph now covers a row the previous
report did not carry: the first pass to record the ratio writes `first recorded
baseline` in Previous and leaves Δ empty, beside the existing *One observation
is not a distribution*.

**Evidence.** Direct review of all four criteria, plus representative use for
AC-3 and AC-1's command: run in Nano-ERP from the commit that added its
`2026-09-13-process.md` (`1711ccf`), the command returns exactly its two later
reports, `2026-09-21-code.md` under `58ffecb` and `2026-09-23-code.md` under
`09cc8ed`, each readable by `git show`. Neither carries a *Filed* line, since
both predate this change. No test was added or edited, per law 2: every
criterion is about what a document says.

**One twin left as it was, by deferral.** `skills/assess/evals/evals.json`
eval 1 expects "all three standing measurements: gate duration, module count,
and the guard-to-deliverable ratio". It was already false before this branch,
naming two measures the baseline no longer carries, so this diff did not make
it false; recalibrating an eval's expectations is its own change.

**The version class is minor, and no raise is owed.** A report gains a line, a
disposition gains a heading, and a fold line gains a value the template tells a
reader how to take when it is missing. No call that used to complete now
refuses, or the reverse, and nothing in the tree parses the fold field.
`/build` step 1 reported `already-ahead` at `21.0.0` (`origin/main` at
`20.0.0`), so this cycle's minor floor was already met.

**Verification.** `bash scripts/verify.sh` was run and read by this reviewer
over the full candidate: `6ce3f31` and `642e412` on `origin/dev` @ `74e070f8`,
plus this record and one reviewer repair to `skills/build/SKILL.md`'s #650
citation, which belongs to #678 and leaves every #715 file untouched. Ruff clean,
mypy clean over three source files, 632 passed, 85.47% coverage against the 85%
floor, design-token drift guard OK, `All checks passed`, exit 0.

### #678: a probe round that returns findings owes another round

`simple` — filed from the improvement ledger at the 2026-09-17 drain, and built
as `642e412` on branch `work-678-715`, beside #715, with one reviewer repair,
`c05d17c`, made at review cycle 1 and certified here by a second reviewer.

**What ships.** `skills/build/SKILL.md` §2 gains one bullet, placed directly after
*Run the evidence each criterion names*, which is the section's verification
obligation; `build` has no heading called a verification step, and before this
change said nothing about probes at all. The bullet obliges a further round
whenever a probe round returns findings, and names the round's subject: the
artefact as corrected, because a round over the draft already probed measures
nothing new (AC-1, AC-2). It names its stopping condition positively, a round
over the corrected text that returns nothing, rather than a count, which the
ticket's *Out of scope* refuses.

**The case it cites, as this record's #650 section gives it.** #650's first two
use-probes were a subject/control pair and returned nine findings between them,
five the change absorbed and four it did not; the third, run over the shipped
text once the pair's findings had landed, returned three more, one of them the
`Per asset` phrase the change's own new `Copy` column had turned into licensing
the directory test it exists to refuse. The filing's own figure, nine findings
across three rounds, miscounted that sequence, and so did the first draft of the
bullet; `c05d17c` restated it from the #650 section above. #645, which the filing
also cited, carries no round data and is not named.

**It stops short of the shipped opposite half on purpose.**
`skills/review-discipline/references/craft.md` → *A non-discriminating control is
a result, and the two results differ* says a null result is often the honest
verdict and that reading it as instrument failure is what pays for a further
round. The bullet speaks only to a round with findings, ends the sequence on a
clean round, and routes a pair whose arms behave alike to that entry by name, so
the two do not disagree. The filing's Approach sentence that a clean first round
is not by itself evidence of completeness was left out for the same reason: no
criterion asks for it, and it would argue with that entry.

**Evidence.** Direct review of both criteria against the bullet and against the
two sections it leans on, per law 2: both criteria are about what a document
says. No test was added or edited. No twin: the bullet's neighbouring text
occurs in `skills/build/SKILL.md` alone.

**The version class is minor, and no raise is owed.** The bullet obliges one
more act of the builder inside a step it already performs; `/build` keeps its
name and its arguments, and no call that used to complete now refuses, or the
reverse. `/build` step 1 reported `already-ahead` at `21.0.0` (`origin/main` at
`20.0.0`), so this cycle's minor floor was already met.

**Verification.** `bash scripts/verify.sh` was run and read by the cycle-2
reviewer over the full candidate — `origin/dev` @ `74e070f8` plus `642e412`,
`6ce3f31`, `c05d17c`, `f2fde95` and this record, uncommitted in the worktree.
Ruff clean, mypy clean over three source files, 632 passed, 85.47% coverage
against the 85% floor, design-token drift guard OK, `All checks passed`, exit 0.

### #702: board item ids join the once-per-run resolve; REST fallback names reads and quota exhaustion

`simple` — filed from the improvement ledger (#450), grounded at `origin/dev`
`ba04f105`, built as `bad2640e` on branch `work-702`. Prose-only edit to
`skills/tracker/references/github.md`, five insertions and three deletions.

**What ships.** Two independent mechanics gaps closed in one file. *No id
here is stable* now names board item ids alongside project, status-field and
option ids, and changes the rule from resolve-every-time to resolve-once-and-
reuse for the run, never carried into another run or a file; `transition`
tells the run to resolve an already-filed ticket's item id once per ticket
per run and reuse it for every later write in that run, re-listing only where
an edit comes back naming the missing item. *What is reachable when GraphQL
is refused* gains a head paragraph naming a second trigger, an exhausted
GraphQL quota, licensed the same way as a refused transport — the call you
ran returning the error — and the REST table's introduction now says
explicitly that it is the read path as well as the write path.

**AC-1.** Confirmed by reading `:104`: *"Resolve each one once per run and
reuse it for the rest of that run… never carry one into another run or into a
file."* The forbidding clause that stood against caching within a run is
gone; the clause against carrying one across runs stands.

**AC-2.** Confirmed by reading `transition` at `:175`: *"Resolve the item id
for an already-filed issue from the board once per ticket per run, and reuse
it for every later write to that ticket in the run… Re-list only when an edit
returns an error naming the item."*

**AC-3.** Confirmed by reading `:47`: *"A refused transport is not the only
way here. An exhausted GraphQL quota takes `gh issue` and `gh project` down
together and leaves REST working. The licence is the same: the call you ran
returned the error."* And `:49`: *"Issue-level work has a full REST surface,
for reads as much as writes — a run whose own ticket read fails reaches its
state through the `open` and `queue` rows."*

**AC-4.** Below.

**No twin.** `references/linear.md` carries no board-item-id concept — a
Linear issue id is itself the mutable identifier, with no separate
Projects-v2-style board wrapper — and no REST/GraphQL split to extend, since
Linear is one GraphQL endpoint for every operation. Read in full; neither gap
this ticket closes has a Linear-side counterpart to update or defer.

**Evidence.** Prose only; ADR 0017 D5 refuses a guard over what prose means
(law 2). No test or script reads `github.md` (`grep` over `tests/` and
`scripts/` returns nothing). No test was added or edited.

**The version class is minor, and no raise is owed.** No command, argument or
output schema changes, and no external call's refusal reason moves in either
direction — the change is advice to the agent about when to re-resolve an
internal identifier and which table a read may fall back to, not a change to
what any interface accepts, produces or declines. `/build` step 1 reported
`already-ahead` at `21.0.0` (`origin/main` at `20.0.0`), so this cycle's minor
floor was already met before this ticket touched a byte.

**Verification.** `bash scripts/verify.sh` was run and read by this reviewer
over the full candidate — the builder's own commit `bad2640e` plus this
record, uncommitted in the worktree: ruff clean, mypy clean, 632 passed,
85.47% coverage against the 85% floor, design-token drift guard OK, `All
checks passed`, exit 0.

### #717: the record commit holds only the record; the candidate is committed before review; host-refusal hand-backs

`simple`. Consolidated from three improvement-ledger entries (#450) by the
2026-09-24 drain, grounded at `origin/dev` `89df260e`, built as `4570c208` on
branch `717-reviewer-commit-boundary`. A prose-only edit to
`skills/review-discipline/references/certifying.md` and `skills/build/SKILL.md`,
plus `/build` step 1's version raise.

**Cause, as grounded.** `/build` §3 staged the candidate with `git add -A &&
git write-tree` and dispatched the reviewer with the candidate still
uncommitted, so the reviewer's first commit carried the builder's diff inside
it under a record's label. Case 3's "guard" is the host's own worktree
isolation (`agents/reviewer.md` declares `isolation: worktree`). No harness
hook caused it, and #710 changed only `workflow-guard.js`'s cwd resolution,
so it neither closes nor narrows the case.

**What ships.** `certifying.md` → *Close the candidate before you certify it*
gains three paragraphs:

- *The record commit holds what you wrote and nothing else*: the record, plus
  a version raise where the version class calls for one. The reviewer stages
  by path and reads what is staged before committing. Anything else in the
  index or working tree belongs to the builder and goes back as a finding,
  never into the reviewer's commit.
- *Where the host will not let you write to the candidate*, two hand-backs.
  When the reviewer's git cannot reach the builder's worktree, it checks out
  the candidate commit the packet names, commits the record on a branch of
  its own, runs the gate there, and reports branch and commit beside the
  `reviewed_tree`. The driving run fast-forwards the ticket branch to that
  commit and refuses anything but a fast-forward. When the write itself is
  refused (a classifier calling it self-approval, or no usable git), the
  reviewer reports the verdict with the record's complete bytes and path
  inline. The driving run writes those bytes verbatim, commits, and runs the
  complete gate, and edits nothing: a red there, or a needed record change,
  goes to a fresh reviewer.
- Law 4 in both paths: the reviewer authored every byte of the record, and
  the driving run only moves a ref or copies bytes it did not write.

`/build` §3's dispatch bullet now opens *Commit the candidate onto the
ticket's branch before the reviewer starts*, then takes `git write-tree` →
`reviewed_tree`, names that commit in the packet, and lands a handed-back
record by pointing at `certifying.md`: fast-forward only, or the bytes
verbatim followed by the complete gate. `agents/reviewer.md` is unchanged,
because it already routes the reviewer to `certifying.md` before it touches
the candidate.

*Superseded in part 2026-10-01 (#732):* the first hand-back no longer checks the candidate out onto a branch of the reviewer's own. The reviewer takes it with `git checkout --detach`, as `agents/reviewer.md` → *Your context is the packet* now says, commits the record on the detached `HEAD`, and reports that commit. *#732* below records why.

**AC-1.** Met. Read under the bold lead *The record commit holds what you
wrote and nothing else*: "Stage by path… Anything else in the index or the
working tree… goes back to the builder as a finding rather than into your
commit."

**AC-2.** Met. The bullet *The write itself is refused* names the classifier
case, the inline bytes, the verbatim write, commit and complete gate, the
driving run editing nothing, and a red going to a fresh reviewer.

**AC-3.** Met. The bullet *Your git cannot reach the builder's worktree* gives
the own-branch commit and the ff-only landing. The no-usable-git case falls to
the inline bullet, and the closing sentence of the section states how law 4
holds in both. This record was itself landed by the first path: the host
refused this reviewer's writes into the builder's worktree, so it was
committed on top of `4570c208` on a branch of the reviewer's own.

**AC-4.** Met. Read at `/build` §3, the bullet beginning *Commit the candidate
onto the ticket's branch*.

**Twins.** `.codex/agents/reviewer.toml` mirrors `agents/reviewer.md`, which
did not change, so it owes nothing. `/review` (`skills/review/SKILL.md` step
4) dispatches the same reviewer and lands its PASS through a pointer to
`certifying.md` → *Close the candidate before you certify it*, so the
hand-back instructions reach its driving run through the section this change
edited. No eval or template restates the section.

**Evidence.** Prose only. ADR 0017 D5 refuses a guard over what prose means
(law 2), and every criterion names direct review. No test was added or edited.

**The version class is minor.** `/build` step 1 raised the four homes from
`21.0.0` to `21.1.0` (`origin/main` and `origin/dev` both at `21.0.0`). No
command is renamed, no argument or output of `/build` or `/review` changes,
and no refusal reason moves. The counter-argument: the reviewer's report may
now carry a branch and commit, or inline record bytes, and a run that stalled
on a host refusal now completes. Both are hand-backs between two units shipped
in the same plugin version, not a change to what a consuming repo invokes or
receives. The stall was the host refusing and the guidance saying nothing; no
harness refusal existed there to change.

**Verification.** This reviewer ran and read `bash scripts/verify.sh` over
the full candidate: the builder's commit `4570c208` plus this record,
committed on top. Ruff clean, mypy clean over three source files, 632 passed,
85.47% coverage against the 85% floor, design-token drift guard OK, `All
checks passed`, exit 0.

### #719: a worktree-isolated `dev` starts from a named commit and hands back by fast-forward

`simple`. Filed from two calibrate ledger entries (#450: CAL-1899, CAL-1896),
grounded at `origin/dev` `5b5cce60`, built as `a62acbb1` on branch
`719-dev-worktree-handoff` with a cycle-1 review repair `10dc0299`. A
prose-only edit to `skills/build/SKILL.md`, `agents/dev.md` and
`.codex/agents/dev.toml`, plus `/build` step 1's version raise.

**Cause, as grounded.** `agents/dev.md` declares `isolation: worktree`, so
Claude Code runs a dispatched `dev` in a worktree of its own, and
`/build` → *2. Build* → *You are the builder* said nothing about where that
worktree stands. The host does not cut it from the ticket's branch: this
reviewer's own isolated worktree was cut at `origin/main` while the session's
checkout stood on `dev`. So the dev held neither the ticket's commits nor its
tests, and the host refused its writes into the builder's worktree. CAL-1899
returned DEFER after every write was refused; CAL-1896 spent about twenty
minutes on a test it could not write. #717 had closed the same gap on the
reviewer side (`certifying.md` → *Where the host will not let you write to
the candidate*).

**What ships.** One mechanism, the #717 shape, on both sides of the hand-off.

- `/build` → *You are the builder* gains a paragraph under the bold lead
  *A dispatched `dev` may not start in this worktree.* The builder commits
  what the build holds onto the ticket's branch before dispatch, locked tests
  included, and names that commit in the brief. The dev checks it out on a
  branch of its own, commits there, and reports branch and commit. The builder
  takes the result with `git merge --ff-only` and nothing else.
- The same paragraph states that **the test lock does not reach the dev's
  worktree**. `hooks/test-lock-guard.js` `runState()` reads `.harness/run.json`
  from the edited file's worktree top level and returns `null`, lock off, when
  the file is absent; `.harness/` sits in `.gitignore`'s gate-ignore block and
  `run-state.md` → *Fields* lets no implementer write it. The dispatched commit
  stands in for the lock: `git diff --name-only <dispatched> <returned>`
  naming any test file that commit froze refuses the hand-back and returns the
  run to `tests`.
- `agents/dev.md` and `.codex/agents/dev.toml` open *How you work* with a
  paragraph under the bold lead *Start from the commit your brief names.*:
  check the named commit out on a branch of your own before reading code,
  commit there, report branch and commit, and treat a brief naming no commit as
  a gap to ask about. Where the dev already runs in the builder's worktree (the
  Codex dev declares no isolation), the commit is that worktree's `HEAD` and the
  dev stays on its branch. The frontmatter is unchanged.

**AC-1.** Met. Read at `/build` → *You are the builder*, the sentences from
*Commit what the build holds onto the ticket's branch* through *Take the
result with `git merge --ff-only` and nothing else*.

**AC-2.** Met. The paragraph *Start from the commit your brief names* reads
identically in `agents/dev.md` and in `.codex/agents/dev.toml`'s
`developer_instructions`, and
`test_codex_agent_adapters.py::test_both_copies_of_a_role_carry_the_same_body`
passes in the certifying gate. Its wording holds on both hosts because each
clause is conditioned on where the host runs the dev.

**AC-3, as amended on the ticket.** Met. The amendment (same run, before
implementation) replaced the dev writing its own `run.json`, which
`run-state.md` refuses, with the commit boundary the build already uses under
*When the test tree is the subject, not the measure*. The `/build` paragraph
carries that boundary and its refusal back to `tests`, and the dev-side
paragraph says nothing about `run.json`.

**AC-4.** Met. Both cases are one failure, a dev starting outside the
candidate and unable to write into it. Under the mechanism the dev writes only
in its own worktree, on a branch cut from the candidate, and the builder moves
a ref. That closes CAL-1899's refused writes and CAL-1896's unwritable test.

**Twins.** `.codex/agents/dev.toml` is the byte-identical body and moved with
`agents/dev.md`. `worktree-isolation` → *Parallel sub-agents* already allows a
lone sub-agent to share the orchestrator's worktree, which the dev paragraph's
last sentence covers. No template, eval or other skill restates the
*You are the builder* bullet (`git grep "exactly two conditions"` finds it
once).

**Evidence.** Prose only. ADR 0017 D5 refuses a guard over what prose means
(law 2); the adapter body-parity test is the one executable check the change
moves. No test was added or edited.

**The version class is minor.** `/build` step 1 raised the four homes from
`21.1.0` to `21.2.0`. No command is renamed, and no argument, output or
refusal reason of `/build` changes. The counter-argument: a dev that once wrote
in place now hands back a commit, and a hand-back touching a frozen test is now
refused by a diff check. The refusal keeps its reason (law 7) and its result
(return to `tests`) and only moves from the hook to the diff, and the
fast-forward is a hand-off between two units shipped at one version, as #717's
was.

**Verification.** This reviewer ran and read `bash scripts/verify.sh` over the
builder's `10dc0299` plus this record, committed on top on a branch of the
reviewer's own: ruff clean, mypy clean over three source files, 632 passed,
85.47% coverage against the 85% floor, design-token drift guard OK, `All
checks passed`, exit 0.

### #721/#723: a worktree installs its dependencies, and a session hears when its plugin is behind, as built

Two tickets on one branch, `work-721-723`, cut from `174d6d64` with one commit each: `d52f9e2c` (#721) and `c70e096d` (#723). At `c70e096d` the diff from the base is 15 files, +531 / −26, before this record.

**#721.** `skills/worktree-isolation/SKILL.md`'s *Linking heavy local artifacts* becomes *Giving the worktree its local state*, and its default inverts. A run installs a dependency or build tree in the worktree with the repo's `commands.install`, and links only small read-only state such as the env file with `ln -sfn`, both ends anchored to the shared root git computes; the snippet no longer carries a dependency-directory link. Linking a heavy tree is an exception the repo opts into, safe only while nothing inside the tree is a relative symlink resolving outside it and nothing writes into it from more than one worktree at a time. The repo that opts in owns checking both conditions, and where either stops holding the default applies again. The section names the three failures behind the change, one bullet each: an escaping relative symlink (calibrate), a repo gate that refuses a linked tree, and one writer breaking every reader (nano-erp ERP-432). #673's portability paragraph folds into the first bullet and the red-base paragraph after them, instead of standing as a caveat below the default that caused it. The references that named the old heading follow it: *Gating the base*'s opening prose and its **Red** bullet, the skill's `description`, `skills/build/SKILL.md` step 4 ("gives it its gitignored local state"), and the linking expectation in `skills/worktree-isolation/evals/evals.json`.

AC-1 and AC-2 are met; the two conditions are the ticket's. AC-3 is met by review for coverage: each case is a bullet, and the per-worktree default closes all three. The exception reopens cases 1 and 3 only behind the two conditions that name them, and case 2 is a repo's own refusal, which a repo that opted in does not carry. The change is prose, so its evidence is review (law 1), and no test moved.

**#723.** `hooks/version-drift-guard.js` is registered in `hooks/hooks.json` under `SessionStart` with no matcher, so it runs at every session start whatever the source. It reads the loaded version from `.claude-plugin/plugin.json` one directory above its own file, which is `${CLAUDE_PLUGIN_ROOT}` when installed, and the published version by a native `fetch` of `https://raw.githubusercontent.com/sluengen/harness/HEAD/.claude-plugin/plugin.json` bounded by `AbortSignal.timeout(3000)`. `HARNESS_PUBLISHED_MANIFEST_URL` overrides that URL and is the tests' seam. One parser reads both versions as `major.minor.patch`, ignoring a pre-release or build suffix, and the comparison is numeric, part by part. Only *behind* speaks. The hook then writes `hookSpecificOutput.additionalContext` under event `SessionStart`, naming both versions, the cloud remedy (edit the environment's setup script so the cached environment rebuilds) and the local one (update the plugin and restart), and a top-level `systemMessage` line for the user. Every other outcome is one quiet answer, `{"continue": true}` on Claude Code and empty stdout on a payload carrying `turn_id`: equal, ahead, an unreadable loaded manifest, and any failure of the published read (no global `fetch`, a network error, the timeout, a non-2xx status, an unparseable body, a missing or non-semver `version`). A malformed stdin payload writes `[VERSION-DRIFT-GUARD] fail-open:` to stderr and passes through, as the siblings do. The only fetched bytes that reach a session are the digits the parser extracted, so the published body cannot place text in the context (law 6).

The *Enforcement* paragraph in `AGENTS.md` and `templates/spine.md` now reads "One hook refuses; four advise" and names the fourth. The `CLAUDE.md` *Hooks* delta, `README.md`'s surface table and `docs/index.html` follow: the hero count, the gate prose, the inventory lede, and the Hooks card, which gains a `hook:version-drift-guard` unit that `tests/unit/test_landing_page_inventory.py` holds to the tree.

**Evidence.** `tests/unit/test_version_drift_guard_hook.py` is new, admitted under ADR 0017 D5 class (a), and runs the hook under node against a loopback HTTP server. It covers behind with both versions and "setup script" in the context (AC-1), the user's line, and numeric comparison per part including `9.0.0` against `10.0.0`; equal and two ahead cases, each quiet with a hit counter proving the published read happened (AC-2); a closed port, a server that never answers, and four unusable answers, each quiet, the silent server cut off inside a 5.5 s bound (AC-3); an unreadable loaded manifest; the Codex silence; and the index's `hooks/hooks.json` carrying the command under `SessionStart` (AC-4). The spine's count was checked by reading the manifest: four `PreToolUse` commands and one `SessionStart`, one of the five a refusal. `tests/unit/test_hooks_fail_open_is_loud.py` enrols the hook in its sweep with two Class A sites and a Class B presence, and `tests/unit/test_hooks_module_type.py` gains a probe that observes the warning under an ESM root; its `_run` gains an optional `env` whose default leaves every existing caller unchanged. This reviewer re-observed AC-5 on Claude Code 2.1.270: `claude -p --plugin-dir` over a copy of the hook whose manifest read `1.0.0`, with `hooks.json` reduced to the committed `SessionStart` entry, quoted the full warning naming `1.0.0` and the live published `21.2.0` over the real fetch.

**Twins.** Three are deferred, and *Known limitations* carries them: `specs/harness-assumptions.md` has no row for the new hook and still counts four in its `hooks/hooks.json` row, and `.claude/rules/scripts.md` still says "the four hooks". The as-built record's own live restatements moved in this commit: *The enforcement loop*'s hook list and landing-page sentence, *The cloud session bootstrap*'s claim about `hooks/hooks.json`, and two *Known limitations* entries that counted four hooks.

**The version class is minor.** `/build` step 7 raised the four homes from `21.2.0` to `21.3.0`. No command is renamed, and no argument, output schema or refusal reason changes. The counter-arguments are that every session in every consuming repo now makes one outbound HTTPS request at start, and that the worktree default moved from link to install. Neither turns a call that completed into one that blocks, or the reverse. The request is bounded at three seconds and quiet on failure, and the warning adds context without refusing anything. The install step is what the replaced paragraph already told a run to do before reading a red gate as the base's.

**Verification.** This reviewer ran and read `bash scripts/verify.sh` over the builder's `c70e096d` before writing this record: ruff clean, mypy clean over three source files, 669 passed, 85.47% coverage against the 85% floor, design-token drift guard OK, `All checks passed`, exit 0. The certifying run over `c70e096d` plus this record is the one the review report names.

### #726: Linear's `blocks` relation puts the blocker in `issueId`, and the read says which side is waiting

One `simple`-lane ticket, one file changed plus the version homes: commit `54addbc0` on `726-linear-blocks-direction`, cut from `802cfea2`.

`skills/tracker/references/linear.md` → *Relations — blocked-by* had the edge reversed. Its `issueRelationCreate` recipe put the blocked ticket in `issueId` and the blocker in `relatedIssueId` under `type: blocks`, and Linear reads that as `issueId` blocks `relatedIssueId`. A run following the recipe and `tracker` → *Dependencies and priority* together recorded every dependency backwards, so `work-discovery`'s drop-every-blocked-ticket step would offer the waiting ticket and drop its blocker. The recipe now reads `issueId: "<blocker-id>", relatedIssueId: "<blocked-id>", type: blocks`, and the prose above it states the direction in words: one type, `blocks`, the blocker goes first, and Linear has no `blocked_by` type for writing it the other way. Under the read query, the existing "read both" paragraph gains the interpretation. Read on the blocked ticket, each blocker is a `blocks` node in `inverseRelations`, named by `issue`. Read on the blocker, each ticket it holds up is a `blocks` node in `relations`, named by `relatedIssue`. A `blocks` node under `relations` never means the queried ticket is waiting.

`skills/tracker/SKILL.md`'s "Set it from the blocked ticket to each ticket it waits on" is unchanged. It is backend-neutral and says which ticket a run starts from, and the transport reference carries the argument order. `references/github.md`'s dependency recipe names its direction in the endpoint (`dependencies/blocked_by`) and is out of scope. Relations already recorded backwards in a consumer's workspace are that consumer's to repair.

**Evidence.** AC-1 is representative use against the calibrate Linear workspace, repeated by this reviewer on two completed CAL tickets with no relations. Schema introspection: `IssueRelation.issue` is "the source issue whose relationship is being described", `relatedIssue` is "the target issue that the source issue is related to", and `IssueRelationType` enumerates `blocks`, `duplicate`, `related` and `similar`. Following the recipe verbatim with CAL-1855 as blocker and CAL-1953 as blocked, CAL-1953 read back `relations: []` and `inverseRelations: [{type: blocks, issue: CAL-1855}]`; CAL-1855 read back `relations: [{type: blocks, relatedIssue: CAL-1953}]` and `inverseRelations: []`. `issueRelationDelete` returned `success: true` and both tickets then read back empty on both sides. The `hasBlockedByRelations` and `hasBlockingRelations` issue filters returned no nodes for either ticket while the relation stood, as the builder also observed, so the direction rests on the schema's source/target descriptions and not on the filters. AC-2 is direct review of the new paragraph against that read-back: each sentence matches the side the API reported. AC-3: `git grep -nE 'issueRelationCreate|relatedIssueId'` over `skills/`, `agents/`, `templates/` and `.codex/` at `54addbc0` hits only `skills/tracker/references/linear.md`. The change is prose, so no test measures it (law 2), and no test file moved.

**The version class is minor.** `/build` raised the four homes from `21.3.0` to `21.4.0`. No command, skill or argument is renamed, and no refusal reason changes. The counter-argument is that a Linear-backed run now records edges that make `work-discovery` drop tickets it used to offer. That is the documented contract (`tracker` → *Dependencies and priority*, `work-discovery` step 1) working as written for the first time on this backend, and no call to the plugin completes where it used to block, or the reverse.

**Verification.** This reviewer ran and read `bash scripts/verify.sh` over `54addbc0` before writing this record: 677 passed, design-token drift guard OK, `All checks passed`, exit 0. The certifying run over `54addbc0` plus this record is the one the review report names.

### #728: every started ticket carries a claim, the branch is pushed from the moment it is cut, and a stale In Progress run is reported

One `simple`-lane ticket, three skill files changed plus the version homes: commit `cc9a7e89` on `work-728`, cut from `dc637f3c`.

A `/build` run that died between cutting its branch and PASS left its ticket In Progress with the commits in a local worktree only. `work-discovery` read every In Progress ticket as somebody's live run, and the claim that could have said otherwise existed for the cord alone, so nothing surfaced the abandoned ticket. The observed case was a 15-hour silent stall that the operator found by reading a report.

The fix extends the cord's claim to every ticket. It adds no second mechanism.

- `skills/tracker/SKILL.md` → *The andon cord*: **starting or resuming any ticket claims it**. The claim is a comment written at the transition, and it names the run, the time it took the ticket, and the branch its work is pushed to. The age still comes from the comment's timestamp and is judged against `loop.cord_claim_minutes`. The key keeps its name for every claim because renaming it would break every consumer's `harness.yaml`. A stale claim now reads as the run *presumed* gone. The cord's handling is unchanged in effect: a stale claim on the cord makes it available, and the run that takes it names the superseded claim. A repo that declares no key still writes and reads no claims.
- `skills/build/SKILL.md` step 1 claims every ticket as it moves to In Progress and names the branch step 6 will cut. The cord's superseded-or-taken-over wording is kept. Step 6 pushes the branch as soon as it is cut and again after every commit, not only at PASS or DEFER. The operation is the push PASS already made, run earlier. Reconciling with the integration branch is a merge (`references/reconcile.md`), so the earlier pushes never need a force.
- `skills/work-discovery/SKILL.md` gains *Stale runs*, run beside step 1 of *The limit*. For every unheld In Progress ticket whose claim is stale or missing, the tick's report names the ticket, the claim's age (or that it has none), and the branch the claim names. This applies whatever else the tick does, including a tick that finds nothing actionable; under a stopped line *What a stopped tick outputs* governs instead. The rule is **report only**: the tick does not pick, move or hold the ticket or touch its branch, and the ticket keeps counting against the limit. A claim's age cannot prove the run dead, which is the same reason `worktree-isolation` will not reclaim a worktree on a timestamp. *The queue*'s "an In Progress ticket is somebody's live run" now adds "until its claim says otherwise".

The stale-run report does not cover In Review. `/build` moves the ticket to In Review before the rebase and the review, so a run that dies during review leaves an In Review ticket that *Stale runs* does not read. The ticket's criteria name In Progress, and the commits a run made before review are on the remote branch under step 6. Since #743 it does, and it also names an open ticket the board never received; the #743 entry below records the change.

**Deferred twin.** The inline comment on `loop.cord_claim_minutes` in `harness.yaml` and `templates/harness.yaml` still describes the key as the cord's ("a cord claim older than this is stale"). That comment is still true, but it no longer covers everything the key governs. `tracker` is where the key's meaning lives, and it says the key applies to every claim, so the comment is left for the next change that opens those files.

**Evidence.** The change is guidance, so the evidence is ADR 0019's for prose: the reviewer read the changed files, and the builder reported a use-probe of `work-discovery` and the tracker claim paragraph, new text against base text, on the same queue: an unheld P2 In Progress ticket with a 15-hour-old claim naming branch `work-40`, and a single Todo ticket that was held. The base text saw the claim, called claim staleness a cord-only rule, and reported nothing. The new text reported the ticket, the claim's age against the bound, and the branch, and took no action on it. The claim comment on #728, written by the run that built this change, names `work-728`, and that branch is on `origin` at `cc9a7e89`.

**The version class is minor.** `/build` raised the four homes from `21.4.0` to `21.5.0` (`origin/main` carries `21.4.0`). No command, skill or argument is renamed, and no refusal reason changes. The counter-argument: `/build` now writes a claim comment and a branch push at points where it wrote neither before, so a consumer whose posture refuses an early push would now see step 6 fail. Against that, the early push is the same push of the ticket's own branch that PASS and DEFER already made, and `/routine`'s standing authorisation already names the ticket's own branch. `/build` already wrote to the ticket before this change, at step 5's change spec and at step 2 when it clears a hold. *Stale runs* only adds lines to the report and blocks nothing.

**Verification.** This reviewer ran and read `bash scripts/verify.sh` over `cc9a7e89` before writing this record: 677 passed, design-token drift guard OK, `All checks passed`, exit 0. The certifying run over `cc9a7e89` plus this record is the one the review report names.

### #731: the base gate is dropped, the builder hands off on targeted tests, and an unmoved landing reads the reviewer's gate

One `complex`-lane ticket on `claude/e2e-process-test-gates-r6qqbh`, cut from `5a5df949` (`origin/dev`, unmoved at the pre-review rebase and at this review). Nine commits from `15a97772` to `aad15878`; at `aad15878` the diff from the base is 21 files, +121 / −99, before this record. Review cycle 1 returned FAIL at `0f69ce58` on the lifecycle figure's `aria-label`, which still described three gates; `90dc7e17` fixed it along with the operator's scope change below.

Before this ticket every ticket paid three complete gate runs (base, reviewer, landing) and in practice a fourth, because `engineering`'s evidence table asked the builder for a full-suite run to claim "tests pass". Two of those re-proved something already proven: the base gate re-ran a tree the previous landing gate had certified, and the landing gate re-ran the reviewer's tree whenever the landing merge brought nothing in.

**The gate sequence, as built.**

- **Setup runs no gate.** `/build` steps 4 to 6 cut the worktree detached at the fetched tip, ground the spec inside it, then cut and push the branch. `worktree-isolation` → *Creating the worktree* says no gate runs over the base, because the tip is normally a tree a landing already gated. The empty-diff and watchdog paragraphs of *Gating the base* retired with their subject.
- **The builder hands off on targeted tests.** `engineering` → *Verify GREEN* and the evidence table split "tests pass" in two. At hand-off the builder shows the change's tests and its dependents' (what imports or calls the changed code, or reads a changed file). The certified claim is the complete `commands.verify` gate, which the reviewer runs in the change and feature lanes. The builder runs it in the fix lane, which has no reviewer (design D3), and on `--engine codex`, whose read-only sandbox cannot run a gate (`skills/build/references/codex-review.md`).
- **The reviewer's gate runs last** (`review-discipline` → *Reviewer obligations*), once no blocking finding stands. A cycle that ends in FAIL on findings runs no gate.
- **The landing gate is skipped where nothing moved.** `/promote` stage 2 skips its run only where `HEAD^{tree}` after stage 1 equals the review report's `reviewed_tree`, and that review ran in this session with its reviewer's own complete gate green over that tree. The skip never applies after `--engine codex`. A driving run that wrote the reviewer's record bytes itself has moved the tree past the reported value, so it gates. Stage 4 compares against "the tree stage 2's evidence covers", and the lifecycle stage tuple is unchanged.
- **The release hop is unchanged** and still runs the complete gate over everything the integration branch carries.

A ticket now pays one gate run in the best case (first-cycle PASS, nothing landed since, landing in the same session), and one per review cycle that reaches the reviewer's gate plus one at landing in the worst.

The spine pair moved with it, byte-identical in `AGENTS.md` and `templates/spine.md`. The *Lanes* cost sentence prices the reviewer's gate per cycle plus a conditional landing gate. *The two gates* says when the reviewer's gate is the push's evidence and drops "never a tree identity". Law 3 reads "gate evidence read this session over the exact tree you claim: a gate you ran, or, at landing, the gate this session's reviewer ran over identical bytes". *Enforcement* and ADR 0022 point 2 read "run and read by an agent in the run". P4 names "a red integration branch the build that meets it cannot fix" and refuses "landing over a red base". ADR 0022 carries a dated amendment separating the landing's tree comparison from the retired ADR 0020 binding: no executable reads a verdict, nothing refuses, and nothing is written for another run to find. Its index line in `specs/architecture-principles.md` names the amendment.

**"Same host" means "a review this session ran" (design D1).** The operator's condition was same host. A session runs on one host, so a report returned by this session's own review stage implies it with no new report field, no report storage, and no ticket comment read back as gate evidence (law 6). The cost is that a `/promote` re-entered in a new session always gates. A `host:` field in the report was rejected because it needs storage a later session can read and trusts text read back from the tracker. The design's first draft also required `git merge-base --is-ancestor`; the build dropped it (AC-3 amended on the ticket 2026-09-29) because after stage 1's merge it is always true, and identical tree bytes already imply nothing came in, so it shared the tree check's operand (P0).

**The reviewer's gate stays last (design D4), and the question stays closed unless someone reopens it.** Running the gate in parallel with the review saves a review cycle only when the review and the gate both fail. When the review alone fails, which is the common FAIL, the parallel run has gated a tree that is about to change, and one whole gate run is spent for nothing. Gate time is the constrained resource on the hosts this serves (a Mac-bound consumer with a 25-minute suite), and after #731 the reviewer's gate is the only full-suite run a ticket normally pays for. The operator decided this on 2026-09-29; it is recorded here so a later cost review does not reopen it by default.

**A red base is met in the build, and the build that can fix it does** (`worktree-isolation` → *A red base*). The operator widened AC-1 on 2026-09-29, after cycle 1: with one agent running, a hold stalls the run until the operator clears it, and with several running, each can fix the same red and the first to land clears it. A failure the diff does not explain is attributed first. The builder rules the worktree's local state out, then, with the work committed, runs only the failing tests at the fetched integration tip. Green there, and the failure is the branch's own. Red there, and:

- a repair that is fix-lane sized (one sentence, no protected area, nothing under the declared test roots) is made on the ticket's branch as its own commit. The builder takes the tip in first, in case another run's fix already landed. The commit message names the failing test and any open bug it completes, and the reviewer reviews the commit with the ticket (`review-discipline` puts it in scope and checks the size bound). An open bug covering the failure gains the evidence rather than a twin. `/promote` stage 6 closes that bug when the ticket lands; a fix-lane change, which has no landing command, closes it after its own push.
- a larger repair, or one reaching a protected area, holds the ticket (`operator`, or `input` where the run cannot tell a host-local failure from a base defect), returns it to Todo, and removes nothing, because the branch is already pushed.
- a reviewer or a dispatched `dev` repairs, files and holds nothing. It attributes the failure and returns it, the reviewer as a FAIL finding, which `/build`'s FAIL bullet routes to *A red base*.

`skills/build/references/reconcile.md` gains the duplicate case. Where the integration branch has since landed a fix for the same red, the branch takes the landed fix and drops its own. Where that dropped fix was the ticket's whole work, the ticket is held for the operator to close. `worktree-isolation`'s evals 1 and 5 were retargeted from a base-gate run to a red met mid-build.

**Kept on purpose.** The *Closing a shipped ticket* auto-mode permission text in `settings/harness.json` and `.claude/settings.json` is the operator's to reword, and the skip case meets its wording literally. The one-line summaries saying `/promote` "rebases, gates, pushes" still name a stage that exists. `agents/reviewer.md` and its Codex twin already say the reviewer runs verification itself. ADR 0020's banner still says "run and read by the builder" and stands as history.

*Superseded in part 2026-10-01 (#734):* the *Closing a shipped ticket* auto-mode text is gone, with the `autoMode` block the host never read.

**Residuals.** A red integration branch is now discovered during a build rather than before one; the operator accepted this for a two-person repo on 2026-09-29. A skipped landing trusts the reviewer's reading of its own gate instead of taking a second one, the residual ADR 0015's 2026-08-16 amendment already accepted. `.harness/run.json`'s `reviewed_tree` is written before the reviewer's record commit in the feature lane, so it can be stale against the report's. Stage 2 compares against the report, and the design flagged the field for the improvement ledger.

**Evidence.**

- AC-1: this reviewer read *A red base*, `/build` steps 4 to 6 and its FAIL bullet, and `reconcile.md` against the design's red-base scenario as amended by the operator's decision. No step runs `commands.verify` over the base. Attribution re-runs only the failing tests at `<remote>/<integration>`. A fix-lane-sized red is repaired on the branch as its own commit and reviewed with the ticket. A later rebase meeting a landed fix takes it. A larger or protected repair takes search, cord, `operator` hold and stop, and keeps the pushed branch. The reviewer path returns FAIL and repairs nothing. Evals 1 and 5 assert each of these. The builder's use-probes (four rounds over the rework, the last returning two one-phrase findings fixed in `aad15878`) are in the build evidence; this reviewer did not re-run them.
- AC-2: direct review of `engineering` → *Verify GREEN*, the evidence table and the paragraph after it.
- AC-3: direct review of `/promote` stage 2 against the design's five promote scenarios. It skips on an unmoved tree with a green review from this session. It gates when another ticket landed, when the review ran in another session or on another host, when the driving run wrote the record bytes, and after `--engine codex`. `tests/unit/test_build_lifecycle_order.py` is green in the certifying run.
- AC-4: `grep -rn -i` for "three gate runs", "never a tree identity", "base gate", "Gating the base", "run and read by the builder" and "is \*\*not\*\* what licenses the push" over the tree outside `specs/features/` and `specs/proposals/` hits twice. One is ADR 0022's amendment quoting its old wording, and the other is ADR 0020's banner; both are history.
- AC-5 and AC-6: this record. The passages it supersedes carry dated notes: the #623 *two gates* paragraph, *The landing posture*, #660's ordering Decision (including its out-of-scope cord-repair case, now resolved), and the #662, #673 and #708 sections.
- AC-7: direct review of ADR 0022 point 2, its dated amendment, and the index line.
- The change is prose, so no test measures it (law 2), and no file under `tests/` moved. `docs/index.html` was checked against the captures in `.evidence/731/` and the diff: the `gate 1` pill is gone, the cut path starts at the dev line, the promote gate reads "if dev moved", and the `aria-label` matches the figure.

**The version class is major.** `/build` raised the four homes from `21.5.0` to `21.6.0`, and this record raises them to `22.0.0`. A `/build` that meets a red integration branch used to be refused: it held and stopped at the base gate before its branch was cut. Now it proceeds, builds, and repairs a fix-lane-sized red on its own branch. That is a call that used to be refused and now succeeds, which `review-discipline` → `references/certifying.md` places in the major clause. The #660 Decision above read the same shape as major and avoided it by scoping the proceed out. This ticket takes the proceed in by operator decision, so the class follows it, and a pinned consumer receives the release as a decision.

**Verification.** The certifying run of `bash scripts/verify.sh`, over `aad15878` plus this record and the version raise, is the one the review report names.

### #734: the `autoMode` block the host never read is retired, and the loop's authorisations become narrow allow rules

`simple`. Grounded at `origin/dev` `94913517` and built as `e4312f08` on branch `work-732-734`, beside #732, with the version raise in `998211dd`. Review cycle 1 returned FAIL on the version homes alone, because the candidate still carried the released `22.0.0`. Nothing in #734's own diff moved after that cycle.

**Cause, as grounded.** Claude Code does not read `autoMode` from a project's `.claude/settings.json` (https://code.claude.com/docs/en/auto-mode-config.md, *Where the classifier reads configuration*), so the block that `settings/harness.json` and `.claude/settings.json` both carried reached no classifier. It held `$defaults` and seven prose clauses. The ticket counted six and left out the first, *Pushing reviewed work to `dev`*. Narrow `Bash(...)` allow rules stay in effect in auto mode, and `Bash(*)` is dropped there, so the loop's working authorisation was the classifier's defaults plus the three `git push origin … dev` rules. `skills/work-discovery` → *When a tracker write is refused* sent a run that met a refused write to `autoMode.allow`, which could not take effect.

**What ships.**

- Both settings files lose `autoMode` and gain the same seven `permissions.allow` rules, in the same position after the `dev` push rules: `Bash(gh issue comment *)`, `Bash(gh issue edit *)`, `Bash(gh issue create *)`, `Bash(gh issue close *)`, `Bash(gh project item-add *)`, `Bash(gh project item-edit *)` and `Bash(git branch -d *)`. The deny list is unchanged, and `tests/unit/test_settings_template_parity.py` holds the two allow arrays deep-equal.
- `work-discovery` → *When a tracker write is refused* names the lever as a narrow rule for the command the write runs, under `permissions.allow`, or the operator approving the prompt, and says an `autoMode` block in project settings is not a lever. Its follow-on sentence asks the run to name "the rule that is missing" rather than the clause.
- The `CLAUDE.md` *Hooks* delta says the unattended authorisations live in `settings/harness.json` as narrow `permissions.allow` rules, and gives the reason: the host ignores `autoMode` in project settings and drops `Bash(*)` in auto mode.

**Dispositions of the retired clauses.** Each row is the change spec's, as built.

| # | Clause | Disposition |
|---|---|---|
| 1 | Push reviewed work to `dev` | (a) already expressed: `Bash(git push origin dev)`, `Bash(git push origin HEAD:dev)`, `Bash(git push origin *:dev)`. The force-push denies stand. |
| 2 | Defer a ticket (comment, hold label, assign) | (a) `Bash(gh issue comment *)`, `Bash(gh issue edit *)` |
| 3 | File `/assess` findings to the board | (a) `Bash(gh issue create *)`, `Bash(gh project item-add *)`, `Bash(gh project item-edit *)` |
| 4 | Append to the improvement ledger | (a) covered by rows 2 and 3 (`gh issue comment`, `gh issue create`) |
| 5 | Remove a merged run's worktree and branch | (a) `Bash(git branch -d *)`. (b) `git worktree remove` and the remote branch delete are dropped: no narrow spelling excludes `--force`, so the classifier's defaults judge them. |
| 6 | Close a shipped ticket | (a) `Bash(gh issue close *)`; the Done transition is row 3's `item-edit` and the push is row 1's |
| 7 | Push an `/assess` report to `dev` | (a) the push is row 1's rules. Its "only `assessments/`" bound was prose the host never read, and it now lives only in `/assess`'s own guidance, where it was always enforced. |

**Width, accepted.** Rows 2 and 3 grant the verbs without the prose bounds: `gh issue edit` can also change a title or body, and no rule expresses "assign only to the operator". Row 5 is wider than the change spec states, because `Bash(git branch -d *)` also matches `git branch -d -f …`, which force-deletes, so git refuses an unmerged branch only under the plain spelling. At this repo's stage a wrong edit costs a revert and a deleted local branch whose commits are pushed costs nothing, so no deny rule was added (P0). Nothing destructive is granted: no `gh api`, no delete, no `-D`.

**Reach.** Nothing installs `settings/harness.json` into a consuming repo. `skills/hydrate/SKILL.md` never names it, and nothing under `skills/`, `templates/`, `scripts/`, `hooks/` or `.claude-plugin/` copies it. So this change moves the permissions of this repo alone, through `.claude/settings.json`. The ticket's *Out of scope* premise that consuming repos "pick up the template at their next hydration" is false in this tree, and a consuming repo's own copy of the inert block stays until that repo removes it. The rewritten `work-discovery` sentence keeps the pre-existing path `settings/<profile>.json` as the rule's home. At this record's date neither calibrate nor nano-erp carries a `settings/` directory. The host reads `permissions.allow` from `.claude/settings.json` and the settings files beside it.

**Test-file diff.** `test_the_template_operand_is_live` is the one test edit. Its floor was `{"permissions", "autoMode", "hooks"} <= set(template)` and is now `{"permissions", "hooks"}`. The property that moved is the set of sections the template declares, and AC-1 removes one of them. The change spec named the edit as a `tests`-stage change made before the lock. The test's remaining assertions and the subtree sweep are unchanged. The synthetic `autoMode` key in `test_two_agreeing_documents_report_nothing` is fixture data and reads no real file.

**Evidence.**

- AC-1: `grep -rn autoMode` over the tree at `998211dd` hits neither settings file, and the parity guard is green in the certifying run.
- AC-2: the table above.
- AC-3: direct review of *When a tracker write is refused*.
- AC-4: the certifying run below.

*Superseded in part by this ticket:* the #623 permission-clause paragraph and #731's *Kept on purpose* line each carry a dated note.

### #732: a worktree-isolated reviewer takes the named candidate by detached checkout

`simple`. Grounded at `origin/dev` `94913517` and built as `90a8366b`, `ff52dec9` and `15da975f` on branch `work-732-734`, beside #734. The change is prose in `agents/reviewer.md`, its Codex twin `.codex/agents/reviewer.toml`, `skills/build/SKILL.md` and `skills/review-discipline/references/certifying.md`.

**Cause, as grounded.** The one instruction a host-isolated reviewer had was `certifying.md`'s "Check out the candidate commit the packet names, commit the record on top of it on a branch of your own". That wording leads a reviewer to `git switch -c <branch> <candidate>` or `git reset --hard <candidate>`. The host refuses both as destroying local work, and this repo's `permissions.deny` also carries `Bash(git reset --hard *)`. In calibrate CAL-1973 the first reviewer tried both and returned DEFER, which spent a review cycle without a gate.

**The filed approach was refuted by use, and the ticket was amended before review.** The filed Scope named `git merge --ff-only <candidate>`, guarded by `git merge-base --is-ancestor HEAD <candidate>`, and `90a8366b` implemented it. A use-probe dispatched with `isolation: worktree` found its worktree cut at `35b282ec`, which is `origin/HEAD` and `origin/main`. That commit carries PR merge commits `dev` lacks, so the ancestry check returned 1 and no fast-forward could reach a candidate cut from `dev`. `ff52dec9` and `15da975f` replaced the take. On 2026-10-01 the ticket's Scope bullet and AC-2 were amended with the filed text struck through, and an amendment comment carries the probe evidence. The dispatching run still lands the reviewer's record by `git merge --ff-only`, by sha.

**What ships.**

- `agents/reviewer.md` → *Your context is the packet* gains the paragraph *Taking the candidate, where the host runs you in a worktree of your own*. The host cuts that worktree from a base it chooses, measured on this repo as the remote's default branch, so the base need not be the candidate's ancestor. The reviewer runs `git checkout --detach <candidate>`, after `git fetch origin` where `git cat-file -t <candidate>` finds no such commit, and confirms `git rev-parse HEAD` is the candidate before reading anything else. It commits its record on the detached `HEAD` and reports that commit's sha. `git reset --hard` and `git switch -c` onto the candidate are forbidden, and a refused checkout stops the reviewer with a report naming the candidate and the refusal.
- `.codex/agents/reviewer.toml` carries the same paragraph byte for byte.
- `/build`'s *Commit the candidate onto the ticket's branch before the reviewer starts* bullet points at that paragraph for how the reviewer takes the commit, and its hand-back reads "a commit of its own" where it read "a commit on a branch of its own".
- `certifying.md`'s first hand-back takes the candidate "as `agents/reviewer.md` → *Your context is the packet* says" and reports "that commit" beside the `reviewed_tree`, where it reported a branch and its commit.

**Not changed.** `agents/dev.md` and its Codex twin still tell a dispatched `dev` to check the named commit out "on a branch of your own" (#719). #732 covers the reviewer only.

**Evidence.**

- AC-1: direct review of the new paragraph.
- AC-2 (as amended): the take is stated once, in `agents/reviewer.md`, and the paragraph compares byte-equal with the Codex twin's. `/build` and `certifying.md` each point at it without restating the commands. `grep` for "Check out the candidate" and "branch of your own" over `skills/`, `agents/` and `.codex/` hits only the `dev` role.
- AC-3: two observed dispatches. Review cycle 1's reviewer ran from host base `35b282ec`, where `git checkout --detach 15da975f` exited 0 with nothing refused. This cycle's reviewer received a worktree at `35b282ec`, equal to `origin/main` and `origin/HEAD` on 2026-10-01, and ran `git checkout --detach 998211dd` with nothing refused; `git rev-parse HEAD` returned `998211dd`. This record was committed on that detached `HEAD`.

**The version class is minor, for both tickets.** `998211dd` raised the four homes `scripts/plugin-version.js` names from `22.0.0` to `22.1.0`, and `origin/main` carries `22.0.0`. No command, skill or argument is renamed, and no refusal reason the harness states has changed. The counter-argument is that a reviewer's take which the host used to refuse now completes, which has the shape of "a call that used to be refused and now succeeds". Against that, the refusal came from the host's permission layer over a command the guidance never named, and the one step the dispatching run performs, a fast-forward by sha, is unchanged. #734's new allow rules reach no consuming repo, because nothing installs `settings/harness.json`.

**Verification.** The certifying run of `bash scripts/verify.sh`, over `998211dd` plus this record, is the one the review report names.

### #730: `/build` asks before it clears a hold the invocation did not answer

One `simple`-lane ticket, one skill file changed plus the version homes: commit `624e04e5` on `work-730`, cut from `5a5df949`.

`/build` step 2 read a human naming a held ticket as the answer arriving, and removed the hold label and the assignment without reading the hold comment. A hold can ask the operator to do something first, and step 2 could not tell that apart from a question the invocation answers. In a consuming repo on plugin 21.4.0, `/build` cleared a hold filed so the operator could review a data contract. Grounding and design then settled the contract without them, and their review after the first PASS changed the tree, which cost a second review cycle and a second landing gate.

- `skills/build/SKILL.md` step 1 now stops at opening the ticket. It stops and reports, having written nothing, on a Done ticket, an unmet dependency or a ticket the tracker cannot find. The transition to In Progress and the claim moved to the end of step 2, so a run that declines a hold has written nothing. The worktree collision it cites is now named as step 4 instead of "two steps later".
- Step 2 reads what the hold comment says is needed and judges clearability as `work-discovery` → *Return path* does. It adds one case that section does not make: the operator may waive what the hold asked for. Where the invocation supplies the answer, or says to start without it, the run releases, and the invocation's words are the resolution. Otherwise, attended, the run asks before any write: it quotes why the ticket is held and what is needed, and asks whether that is done or whether to start anyway. Either answer releases. After a "done" the run re-opens the ticket before its first write, so it does not overwrite amendments the operator made during the hold. Any other reply, or none, leaves the hold, writes nothing and stops. An unattended run whose invocation does not supply what is needed leaves the hold, writes nothing, and names in its output what the ticket waits on. *Released* is the *Return path* section's three parts, and the resolution replaces any `[NEEDS CLARIFICATION: …]` marker it answers. The claim then names any hold cleared and what cleared it.
- `tracker` → *`hold`* gains no line. The spine's hold contract already requires a comment saying why the ticket is held and what is needed, so step 2 has text to quote.

This supersedes two earlier descriptions in this record: #611(b)'s step 2 as producer-side housekeeping that clears a stale hold, and #728's "step 1 claims every ticket". The claim is unchanged in content and is now written at step 2.

**Evidence.** The change is guidance, so the evidence is ADR 0019's for prose: this reviewer read step 2 against each criterion, and the builder reported three rounds of use-probes, each a fresh agent given steps 1 and 2 and *Return path*. The scenarios were an attended `input` hold asking for a contract review (the observed case), an attended control whose invocation carried the answer, and an unattended run on an `operator` hold. In all three rounds the first asked before writing, the control released without asking, and the unattended run wrote nothing and stopped. The findings from rounds 1 and 2 were folded, and round 3, over `624e04e5`, returned none. The transcripts are not in the tree.

**The version class is major, raised at this review: `21.6.0` → `22.0.0`.** Before this change `/build` on a held ticket completed: it cleared the hold and built. After it, the same call stops when the operator declines, and an unattended call whose invocation does not supply what the hold needs always stops. That is a call that used to complete and now blocks, the test `certifying.md` names and the one #700 was raised major for. It reaches a consumer whose operator names held tickets to `/build`, which is how the observed case arose. `/build` step 7 raised the four homes from `21.5.0` (`origin/main`) to `21.6.0`, and this review raised both plugin manifests and the `spine:generated` markers in `AGENTS.md` and `templates/spine.md` to `22.0.0` inside the candidate, before the certifying gate.

**Verification.** The certifying run of `bash scripts/verify.sh` over `624e04e5` plus this record and the major raise is the one the review report for #730 names.

### #739: `/promote` re-runs the version raise after its landing rebase

`simple`. Grounded at `origin/dev` `618ec5db` and built as `24fabecc` and `31884252` on branch `739`. `/build` step 7 raised the four homes from `23.1.0` (`origin/main` `8440abba`) to `23.2.0` in the worktree.

**Cause, as grounded.** `/build` step 7 read the release version once, at the start of the build, and nothing re-read it before the push. A release in between — the nightly `dev → main` hop or another landing — could leave the candidate carrying a version already released, and the updater, which compares the manifest version string alone, then delivers nothing. #732's candidate was one: step 7 reported `already-ahead` about thirty seconds before the nightly released that version, and review cycle 1 caught it.

**What ships.**

- `skills/promote/SKILL.md`, landing altitude, stage 1 *Rebase*: after the merge of the integration branch, the run executes `node <plugin-root>/scripts/plugin-version.js --repo <worktree>` over the merged tree. `already-ahead`, `no-plugin-manifest` and `no-release-branch` write nothing. On `raised` the run commits the rewritten homes onto the candidate within stage 1, so the raise is inside the tree stage 2 gates, and because that tree no longer equals `reviewed_tree`, stage 2 runs the gate instead of reading the reviewer's. Any other answer, or a non-zero exit, stops the landing with a report; the stage repairs no release that is ahead of the integration branch. The `harness:promote-lifecycle` stage block is unchanged.
- `scripts/plugin-version.js`'s header comment no longer says the landing step "mutates no content file and must not start". It names `/promote`'s re-run and why it still precedes the gate that licenses the push. No code changed.
- The spine's *Repo principles* version bullet in `AGENTS.md` adds one clause naming the re-run. The bullet sits after the `spine:generated` block, so `templates/spine.md` gains nothing.

Review cycle 1 returned FAIL on one finding: the stop condition listed `already-ahead` and `no-plugin-manifest` as the no-ops and left out the script's third exit-0 no-op, `no-release-branch`, so a plugin-source repo declaring no release role could never land. `31884252` added it, and the four exit-0 answers `run()` can return are now each named.

**Left as they stand.**

- `skills/build/SKILL.md` step 7 still justifies stopping on a non-zero exit with "nothing else raises the version". Since this change `/promote` can raise at landing, so the clause overstates. The instruction it supports is unchanged and still correct, since a refusal at step 7 is a state the landing re-run would refuse on too, and the builder's spec kept `/build` unedited so the producer names no consumer. Deferred as an imprecise rationale, which the posture accepts.
- The new paragraph says stage 1's fetch "refreshed the release ref the script reads". `skills/build/references/reconcile.md` tells the run to fetch the integration branch, which need not move the release ref. The script fetches the whole remote itself before it reads that ref, so the operand is current either way.
- The re-run raises the minor only. Where a review raised a candidate to a major and a release then reached that same major before the landing, the re-run lands the change at the next minor. Before this change the same candidate landed at the released version and delivered nothing.

**Evidence.** The change is prose, so the evidence is a read of stage 1 against both criteria and against `run()` in `scripts/plugin-version.js`. AC-1: stage 1 names the re-run after the merge and before stage 2, and `raised` is the "raise again" case, since the script raises exactly when the merged homes equal the release version. AC-2: the raise is committed inside stage 1, and stage 2's skip condition compares `HEAD^{tree}` after stage 1 with `reviewed_tree`, so a landing that raised runs the gate over the raised tree. Every answer the script gives is pinned by `tests/unit/test_plugin_version_script.py`, so no consumer-side test repeats it. Run over this candidate by this reviewer against `origin/main` `8440abba`, the script printed `already-ahead` (`23.2.0` against `23.1.0`) at exit 0 and wrote nothing.

**The version class is major, raised at this review: `23.2.0` → `24.0.0`.** Before this change `/promote <TICKET>` in a plugin-source repo completed whatever the version homes said. After it, the same call stops on `release-ahead`, `release-unresolvable`, `homes-disagree` and the script's other refusals, and on an exit 3. That is a call that used to complete and now blocks, the test `certifying.md` names and the one #730 was raised major for. The counter-argument is that each of those stops is a state `/build` step 7 already refuses on, so it can arise only in the interval between the build and the landing, and that a consuming repo without `.claude-plugin/plugin.json` gets `no-plugin-manifest` and sees no change. The grammar has no exception for a refusal that is reachable only in an unusual state, and a plugin-authoring consumer's unattended landing is exactly the call that would now stop, so a pinned consumer receives the release as a decision. This review raised both plugin manifests and the `spine:generated` markers in `AGENTS.md` and `templates/spine.md` to `24.0.0` inside the candidate, before the certifying gate.

**Verification.** The certifying run of `bash scripts/verify.sh` over `31884252` plus this record and the major raise is the one the review report for #739 names.

### #733: Linear access is decided by a `viewer` probe, and a sub-agent probes too

`complex`, cleared by the operator for the protected area (credentials and auth) on 2026-10-03. Built as `583ce44e` on branch `733`, cut from `dev` at `6ba8e408`. Three guidance files changed, no code and no test.

**Cause.** The Linear recipe decided whether it could authenticate by looking for the key: `$LINEAR_API_KEY`, then the env file, and on an empty result *stop and ask the user for one*, with a dispatched sub-agent told to report and stop. Claude Code cloud environments can now hold an API credential at the agent proxy, which adds the header after the request leaves the session. Both lookups then come back empty while Linear answers, so the recipe stopped a run whose credential worked. In calibrate on 2026-10-02 (plugin 23.1.0), with the key moved to such a credential, a GraphQL POST with no `Authorization` header returned the workspace, team and viewer, and the ticket's *Observed* table records it.

**What ships.**

- `skills/tracker/references/linear.md` → *Accessing Linear (GraphQL via curl)*. The env-then-file `sed` lookup is unchanged and now opens "Find a key if there is one". An empty result is "no key was found; never a token, and never a verdict on access", and the paragraph says a host can hold the credential outside the session. `LINEAR()` has two explicit branches: with a key it sends `-H "Authorization: $LINEAR_API_KEY"` as before, and with none it sends no `Authorization` header at all. Both use `curl -sS`, so a transport failure prints curl's own error on stderr. A new probe, `LINEAR 'query { viewer { id } }'`, runs once before the first call. **Access is a non-empty `data.viewer.id` in the response body, and nothing else**: the HTTP status is not read, and an `errors` array, an empty body or a non-Linear body is a failed probe. On a failure the process the operator is talking to stops and asks, quoting `errors[].message` or curl's error. A sub-agent reports and stops. Neither falls back to a connector, and neither reads a failed read as an empty queue. The same paragraph carries the operator set-up: a host credential for `api.linear.app` in the `Authorization` header with no prefix.
- The file's opening paragraph stops asserting access before the probe answers. "You already have access" became "Access is one `curl` away", "do not conclude you lack access" gained "until the probe … has answered", and "the curl below always works" became "is the universal fallback".
- `skills/tracker/SKILL.md` → *Shared rules*, the credential bullet, rewritten backend-neutral. Credentials never come from the repo. The backend, not the environment, says whether there is access, and the transport reference names where to look for a key and the probe that settles access. A variable a host injected reaches only the process it started, and a credential the host adds at its proxy reaches every process whose requests leave through it, so a sub-agent probes too. *Stop and ask* follows a failed probe in the attended process, and a sub-agent reports, quoting the backend's error, and stops. The bullet keeps the rules against another backend and against echoing a token.
- `skills/tracker/references/github.md` → *Credential*, one clause: a sub-agent finding `GITHUB_TOKEN` unset "runs the probes below before concluding anything", in place of the orchestrator-only inference. The file's existing REST and GraphQL probes are GitHub's access probe, and nothing else in the file changed.

**Decision.** This supersedes *Decision: The per-process credential clause is homed in `tracker`, and each transport qualifies its own no-key branch* (#680) in place, and that block carries the dated note. The probe and its success test are the contract. A found key decides only whether the header is sent.

*Alternatives refused:*

- omitting the header when `CLAUDE_CODE_REMOTE=true`, the ticket's first design, which keys on a host flag rather than on what the backend answers;
- always sending the header, empty when no key was found, which depends on the proxy replacing a header (observed in calibrate, undocumented) and on how curl handles an empty one;
- judging the probe by HTTP status, which reads an `errors` body under a 200 as access;
- falling back to the Linear connector, which unattended and local runs cannot rely on being attached;
- caching the probe across runs, a mechanism to save one call;
- judging the probe with `jq`, which `linear.md` assumes nowhere and a consumer may not ship.

*Consequences.* Every run makes one extra call. A sub-agent can reach the tracker where the credential is proxy-held. A local run with an invalid key now stops at the probe instead of at its first real call. #680's packet decision, that the reviewer makes no tracker call, is unaffected.

**Evidence.**

- AC-1: the operator's calibrate probe under *Observed*, and a read of the amended recipe against it. In that session neither lookup finds a key, so `LINEAR()` takes the no-header branch for the probe and every later call. The proxy adds the key, the response carries `data.viewer.id`, and the recipe proceeds. Its failure paragraph forbids the connector.
- AC-2: the recipe's three fenced blocks, extracted verbatim from `583ce44e` with `<env-file>` read as `.env` (absent), run with `LINEAR_API_KEY` unset from this repo's cloud environment, which has no Linear credential. This reviewer re-ran it and got the builder's result: the body was `{"errors":[{"message":"Authentication required, not authenticated", … "code":"AUTHENTICATION_ERROR","statusCode":401 …}]}` with no `data`, so the probe hit the Linear-error branch rather than the transport-error branch. The proxy here passes `api.linear.app` through. The failure paragraph turns that body into stop-and-ask quoting `errors[].message`.
- AC-3: the success sentence names `data.viewer.id` and tells the reader not to read the status.
- AC-4: with a key in the variable or the env file, the lookup and the header are unchanged. The run gains one probe call, and `-sS` adds output only on a transport error.
- AC-5: no recipe line echoes, logs or reads a host-held value. The probe asks for the viewer's id, never the key.
- AC-6: the certifying run of `bash scripts/verify.sh` over `583ce44e` plus this record is the one the review report for #733 names.

**The version class is major, already carried.** A Linear run that found no key used to stop and ask, and now it proceeds when the probe succeeds. A sub-agent that used to report and stop on an empty environment now probes. Those are changed refusal reasons, the test `certifying.md` names. `dev` already carries `24.0.0` over the `23.1.0` release (`origin/main`), a major raised at #739, so the candidate needs no further raise, and `scripts/plugin-version.js` reported `already-ahead` at build time.

*Superseded in part 2026-10-05 (#747):* the `LINEAR()` helper and the env-then-file key lookup described under *What ships* are gone. Every call is now a literal `curl`, and the probe picks among three credential paths. The probe, its success test and stop-and-ask stand. *#747* below records the change.

### #741: a small non-blocking finding is noted, never repaired

`simple`. Built as `6d83cf0c` on branch `741-742`, cut from `dev` at `9c849de4`, which also carries this cycle's version raise from `24.0.0` (`origin/main` `59e3d65d`) to `24.1.0`. One guidance file changed, no code and no test.

**Cause.** The 2×2 placed a *non-blocking × small* finding in *fix now, in this branch*, and *The verdicts* sent any candidate the reviewer repaired to a second fresh reviewer and a second gate. So every first-cycle nit cost a review dispatch and a full gate. Ledger #450 comment `5911929559` measured it here (a reviewer deleting three words on a prose ticket) and comment `5942793492` case 1 measured it in calibrate (CAL-1522, about 20 minutes).

**What ships**, all in `skills/review-discipline/SKILL.md`:

- The *Non-blocking × Small fix* cell reads *note it in the report; repair nothing*, and the finding rides with a FAIL if one is returning anyway. A reviewer reading only the table reaches the ruling.
- The posture paragraph limits *fix it now* to blocking findings. A non-blocking finding never holds a PASS and never triggers a repair.
- The axis sentence names *note-it* as the non-blocking side of fix-now, and the "no small-but-not-worth-doing cell" sentence now says that a small non-blocking finding is worth the edit but not a review dispatch.
- *The verdicts*: the in-place repair is limited to a small, contained, in-scope **blocking** finding. A reviewer whose only findings are non-blocking returns its verdict over the tree as it stands. *Ready for final binding* and the second fresh reviewer remain for a blocking repair.

`agents/reviewer.md` and `.codex/agents/reviewer.toml` still say "Certify a candidate you repaired: report **Ready for final binding**". That remains true, because a repair now arises only from a blocking finding and the skill owns which findings those are.

**Evidence.** The change is prose, so the evidence is direct review (AC-1, AC-2) and use (AC-3). At this review both absorbed cases were walked through the amended table. In each, the three-word deletion is a non-blocking, small finding, so it is noted and nothing is repaired. The verdict covers the tree as it stands and no second reviewer is dispatched. This review applied the rule to itself. Its one finding is non-blocking and small (below), so it is noted here and in the report, and nothing was repaired.

**Left as it stands (twin-sweep deferral).** `skills/review-discipline/references/diff-shape-checks.md` places three shapes as **non-blocking** findings and says to fix each "in this change": the mirrors-admission helper, the architecture-watchlist comment and its tests, and `harness.yaml` currency together with the `last_updated` stamp. Each gives the reason that no later change re-touches the gap. Under the old cell a reviewer applied that fix. Under the new one, a finding of this kind that a reviewer meets on a PASS is noted and lands unfixed, and the "in this change" wording now reads as the fix the finding names rather than an edit the reviewer makes. The skill's own sentence, that a non-blocking finding is never the reason for a repair, settles which rule the reviewer follows. What lands unfixed is a stale configuration line or comment, which the operating context accepts. Deferred, because the ticket scoped the change to one skill.

### #742: the reconcile bound counts unresolved conflicts, not attempts

`simple`. Built as `fb6f01d3` on branch `741-742`, on top of #741. Four guidance files changed, no code and no test.

**Cause.** `skills/build/references/reconcile.md` bounded the `rebase` stage at *two attempts*, and a few bullets later said base movement is never a stop and the only escalation is a genuine functional conflict. An integration branch that moved twice during a long landing gate spent the bound with nothing in conflict, and the ticket was held for an operator re-run. Calibrate's CAL-1960, via ledger #450 comment `5921161397`, reported this. Only the conflict-count half of that comment was absorbed. The drain dropped its docs-only gate-reuse half because it would carry a gate across a change of bytes.

**What ships.**

- `reconcile.md`'s bound bullet now reads **Bounded: two unresolved conflicts.** It counts merge attempts that end in a conflict the run could not resolve. A re-merge forced only by the integration branch moving again, which merges clean or resolves on plain meaning, spends nothing, and each such re-merge still re-gates. Spending both still preserves, pushes and holds (`input`, assigned) with a comment naming what would not reconcile.
- The bound's other homes say the same: the `rebase` resume row in `skills/build/references/run-state.md` (a redo after `git merge --abort` counts only where it ends unresolved), `skills/promote/SKILL.md` stage 1, and `skills/routine/SKILL.md` *The hold rule*.

*Consequence.* Nothing now bounds how many times a run re-merges and re-gates because the base moved. Each round costs a gate, and the push race is still decided by git.

**Evidence.** AC-1 and AC-3: a read of the bullet, and the diff shows the closing re-gate paragraph untouched. AC-2: at this review, a search of `agents`, `skills`, `templates`, `.codex`, `AGENTS.md`, `CLAUDE.md`, `hooks`, `scripts`, `tests` and `docs` for "two attempts", "two-attempt", "both attempts" and "third time" returns only the amended bullet. The one other "bounded at two attempts", in `certifying.md`, is the reviewer's own record-edit bound and is unrelated. This record's mentions of the old bound are history. The current-state description under *What #623 split* is amended above.

### The cycle's version class: major, raised at this review to `25.0.0`

The question is whether a call that used to complete now blocks, or the reverse. Both tickets fail that test in the reverse direction. Under #742, a landing whose base moved twice used to stop on a hold and now completes. That is the shape #733 was raised major for (a run that used to stop and ask now proceeds). Under #741, a review that met only a small non-blocking finding used to end in *Ready for final binding* and a second reviewer, and now ends in PASS. That changes the output the call returns.

The counter-argument is that both changes only remove work, and that #742's hold contradicted rules in the same file, so it was a defect rather than a contract. The grammar makes no exception for a stop that was itself a defect, as #739's record already noted for a stop reachable only in an unusual state. A consuming repo's unattended loop now lands where it used to hold, and a pinned consumer should receive that as a decision. This review raised both plugin manifests and the `spine:generated` markers in `AGENTS.md` and `templates/spine.md` from `24.1.0` to `25.0.0` inside the candidate, before the certifying gate.

**Verification.** The certifying run of `bash scripts/verify.sh` over `fb6f01d3` plus this record and the major raise is the one the review report for #741 and #742 names.

### #743: *Stale runs* reads In Review, and names an open ticket no state read places

`simple`. Built as `81d7b09e` and `8794f62a` on branch `work-743-746`, cut from `dev` at `1d7a78a4`. `81d7b09e` also carries this cycle's version raise from `25.0.0` (`origin/main`) to `25.1.0`. One guidance file changed, no code and no test.

**Cause.** #730 reached PASS on 2026-09-29 (`925020a4`) and landed on 2026-10-01 (`33632695`). In between, no step of the loop named it. It surfaced only when a routine tick's cord check tripped on it. *Stale runs* read In Progress only, and #730 was not on the board at all, because its build's `item-add` failed. A board read scoped to In Review would not have found it either. The 2026-09-30 drain had dropped the In Review stall as unobserved and asked for it to be raised again if it was ever seen. #730 is that sighting.

**What ships**, all in `skills/work-discovery/SKILL.md` → *Stale runs*:

- The heading reads *report a ticket in flight whose claim has aged out*. The read covers every unheld In Progress **and In Review** ticket, which step 1 of *The limit* already counts. A stale or missing claim is named with the ticket, **its state**, the claim's age (or that it has none), and the branch. A new sentence says why In Review costs more: a run that died there, or stopped at PASS, left a reviewed branch that only `/promote <ticket>` lands.
- A new paragraph names **every unheld open ticket the state read places nowhere**, whatever its claim's age, with its claim and branch where it has them. It applies only where a tracker can hold an open ticket with no state. The set is the open-queue read the andon's *Coverage* anchor already takes, less every ticket the state read returned, so the tick makes no extra call. `8794f62a` corrected the wording to say the anchor *takes* that read, not that it holds the set. #730 is named as the case.
- The report-only paragraph adds *place it* to what the tick must not do. The limit sentence now reads "a ticket in flight keeps counting against the limit". The text does not say whether an unplaced ticket counts against the limit.

This supersedes the #728 entry's statement that the stale-run report does not cover In Review. *The queue*'s "In Review is somebody's open handoff" is unchanged and still true, because *Stale runs* only reports.

**Evidence.** The change is guidance, so the evidence is ADR 0019's for prose. AC-2 (report only) is met by the report-only paragraph, read at this review. For AC-1 the builder ran a use-probe of the candidate text against the base text on one tick state. The state held a ticket shaped like #730 (open, never on the board, a claim and a PASS comment, its own branch) and a ticket In Review on the board with a 27-hour-old claim and a PASS comment. The numbers were chosen so the text's "#730" could not be matched. The candidate text named both in the report and acted on neither. The base text named neither in the report. This reviewer checked that the probe's inputs were byte-identical to the candidate's file and walked #730's recorded state through the text: on GitHub the open-issue read minus the board read contains #730, it was unheld, and its claim named `work-730`. The transcripts are not in the tree.

### #746: `/build` names the probe-then-commit-boundary path for a measured re-pin

`simple`. Built as `569e06df` on branch `work-743-746`, on top of #743. One guidance file changed, no code and no test.

**Cause.** *Tests first, checks, then lock* arms the lock before the first line of implementation. Its one named exception, *When the test tree is the subject, not the measure* (#679), covers implementation under the test roots only. A re-pin whose expected values can only be measured by running the implementation had no named path. A consuming repo's feature-lane build on 2026-10-03 improvised one, as it had before, and justified it on the ticket each time (ledger #450 comment `5967643777`).

**What ships.** `skills/build/SKILL.md` gains a bullet after the #679 bullet: *When the expected values can only be measured*. It covers implementation outside the test roots whose new values exist only once it runs, such as a golden, a pixel digest, a byte or timing budget, or a polarity set. The path is **probe, then a commit boundary, then the lock**. At stage `tests` the builder writes the implementation as a probe and measures the values. It sets the probe aside on a commit of its own or a patch file, never a bare stash, and commits the tests alone. It reproduces RED against the base with the probe removed, arms the lock, then restores and commits the implementation. The ticket records that this path was taken, the test-only commit, the RED output against the base, and that the lock was armed before the implementation commit. It also records how each value was judged correct, because a measured value pins what the implementation does, not that it is right. The bullet ends by excluding an ordinary build: an expected value the spec states, or one derivable without running the change, is written first. The test-lock hook is unchanged. It refuses test edits only once armed, so the probe at stage `tests` needs no hook change.

**Evidence.** AC-1 and AC-2 were read in the diff at this review. Its closing clause sends an ordinary build to "the paragraph above", which from where the bullet sits is the #679 bullet rather than *Tests first, checks, then lock*. The review report notes this as non-blocking. For AC-3 the builder ran a use-probe of the candidate text against the base text on a palette-swap ticket that changes 14 PNG digests. The candidate text took the named path and recorded all three items plus how the values were judged. The base text misread the digests file as implementation under the test roots, took the #679 path, and never armed the lock. This reviewer checked that the probe's input was byte-identical to the candidate's file and that the scenario does not restate the obligation. The transcripts are not in the tree.

### The cycle's version class: minor, `25.1.0`, as raised by `/build`

The test is whether a call that used to complete now blocks, or the reverse. #743 adds lines to a tick's report and blocks nothing. #746 adds no refusal and removes none: the test-lock hook refuses exactly what it refused before. The counter-argument is that #746 approves an order, implementation probed before tests, that a consuming repo's reviewer could previously have failed under "before the first line of implementation". Against that, the case had no named outcome before. The observed builds took this sequence and landed, and they still do. The bullet also adds no obligation to an ordinary build. Nothing that used to complete now stops, and nothing that used to stop now completes, so the class stays at the floor. `scripts/plugin-version.js` raised all four homes from `25.0.0` to `25.1.0` at `/build` step 7.

**Verification.** The certifying run of `bash scripts/verify.sh` over `569e06df` plus this record is the one the review report for #743 and #746 names.

### #747: every Linear call is one literal `curl` a single allow rule approves, and the probe picks the credential path

`simple`. Built as `a83de035` on branch `work-747`, cut from `dev` at `9e5417a3`, with `/build` step 7's raise from `25.1.0` to `25.2.0` in the same commit. One guidance file changed, no code and no test.

**Cause.** Claude Code checks a Bash command's shape before it consults any allow rule, and it refused the shape every Linear call took. The `LINEAR()` helper built its body as `-d "{\"query\":\"$1\"}"`, flagged as a brace with a quote character, and sent `-H "Authorization: $LINEAR_API_KEY"`, flagged as a variable expansion. A function does not survive between Bash tool calls, so every call re-defined the helper and took the refused shape. In a cloud session, where auto mode drops `Bash(*)` and only the repo's `.claude/settings.json` is read, every tracker call therefore prompted, and no consuming repo's settings could prevent it. Calibrate and nano-erp both hit it. The ticket's *Observed* table records the measurements from 2026-10-04.

**What ships**, all in `skills/tracker/references/linear.md` → *Accessing Linear (GraphQL via curl)*:

- The `LINEAR()` helper is gone. Every call is one literal `curl` starting `curl -sS -X POST https://api.linear.app/graphql`. The section names the rule a consuming repo adds, `Bash(curl -sS -X POST https://api.linear.app/graphql *)`, in its own `.claude/settings.json`, and says nothing installs it.
- The probe, `query { viewer { id } }`, now picks one of three paths as well as deciding access. The run probes them in order and keeps the first that answers for every call. Path 1, the host holds the credential: no `Authorization` header. Path 2, the key is in the environment: `--variable %LINEAR_API_KEY --expand-header 'Authorization: {{LINEAR_API_KEY}}'`, so curl reads the variable and the command line expands nothing. When the variable is unset, curl exits on "variable expansion failure" before it sends anything. Path 3, the key is in the env file: each call reads the file with the same `sed` in a `LINEAR_API_KEY=$(…)` prefix on the curl. The text says that no rule can approve this path and that the way out is to put the key in the session's environment, which moves the run to path 2. `--variable` needs curl 8.3 or later, and the text says so.
- The `sed`-not-`source` rationale from #639, the success test (a non-empty `data.viewer.id`, never the HTTP status), and stop-and-ask are all kept. Stop-and-ask now follows the failure of every path's probe.
- Every recipe is rewritten as a literal command. Path 1 is the written form, and the text says what to add for paths 2 and 3. A read or an id-only write keeps its GraphQL document in a single-quoted `-d` body, with string arguments written as `\"`. A write that carries ticket text sends `-d @<file>` holding `query` and `variables`, written by a file-writing tool rather than a shell heredoc. Those writes are create, comment, the hold's comment and the ledger append. Before this change the old recipe put ticket text inside the shell argument, so an apostrophe ended it, which `tracker` → *Shared rules* ("pass bodies as a file") already forbade. `issueCreate` also returns the issue's `id`.

This supersedes the *#733* entry's description of `LINEAR()` and of the env-then-file key lookup. #733's probe, its success test and its stop-and-ask are unchanged.

**Evidence.** All five criteria are read against the ticket as amended at build on 2026-10-04 (second comment).

- AC-1: read in the diff. No recipe defines or calls a function. Paths 1 and 2 expand no shell variable. Path 3 is the one expansion, and the text names it as unapprovable and gives the way out.
- AC-2: the builder pulled six forms verbatim from the candidate's file and ran each with `claude -p --permission-mode default --setting-sources "" --allowedTools "Bash(curl -sS -X POST https://api.linear.app/graphql *)"`. The forms were the path-1 probe, the path-2 probe, the path-3 probe, an issue read with string arguments, a literal `issueUpdate`, and a `-d @<file>` write. `permission_denials` was empty for every form except path 3, which was denied as the text says. This reviewer re-ran three forms the same way: the held-pile read, a `-d @<file>` comment write, and the same write in the path-2 form. Each body file sat at an absolute path outside the session's working directory and held an apostrophe, quotes, backticks and `$(…)`. All three ran with no denial and reached Linear.
- AC-3: the order and the keep-the-first rule are read in the text. The builder ran each probe against Linear, read-only. Path 2 with the variable set and path 3 against calibrate's real `.env` returned `viewer.id`. Path 1 returned an authentication error on a host with no credential proxy, and the success case is #733's recorded cloud probe. This reviewer ran the path-2 form with `LINEAR_API_KEY` unset against a local port: curl exited 2 on "variable expansion failure" and made no connection. With the variable set, it reached the connect.
- AC-4: see *Verification*.
- AC-5: read in the diff. Create, comment, the hold's comment and the ledger append each send `-d @<file>` with `variables`.

**The version class is major, raised at this review to `26.0.0`.** The test is whether a call that used to complete now blocks, or the reverse, and two cases fail it.

- *Reverse direction.* The old lookup used `$LINEAR_API_KEY` whenever it was set and never read the file, so a set key that Linear rejected stopped the run. Now that path's failed probe falls through to the env file, and the run proceeds if the file's key answers. That is the shape #733 was raised major for: a run that used to stop and ask now proceeds.
- *Forward direction.* Paths 2 and 3 need curl 8.3 or later. On an older curl (Ubuntu 22.04 and Debian 12 ship 7.x) with the key in the environment or the env file, the old `-H "Authorization: $LINEAR_API_KEY"` call completed. Now both probes fail on an unknown option and the run stops and asks.

The counter-argument for minor: nothing is renamed, the operations and their postconditions are unchanged, and the permission-layer change takes effect only where a consuming repo adds the rule itself, as *#734* reasoned for a host-layer refusal. That covers the permission layer, and this review does not rest the class on it. The two cases above concern the recipe's own stop-and-ask, which is a refusal the harness states. This review raised the four homes `scripts/plugin-version.js` names in `CANDIDATES` (both plugin manifests and the `spine:generated` markers in `AGENTS.md` and `templates/spine.md`) from `25.2.0` to `26.0.0` inside the candidate, before the certifying gate. `origin/main` carries `25.1.0`.

**Verification.** The certifying run of `bash scripts/verify.sh` over `a83de035` plus this record and the major raise is the one the review report for #747 names.

### #749: `/build` reads a landed blocker's diff before the spec binds, and a breakdown gives each deletion to one item

`simple`. Built as `ea98ce51` on branch `749`, cut from `dev` at `d8b05f3a`, with `/build` step 7's raise from `26.0.0` to `26.1.0` in the same commit. Two guidance files changed, no code and no test.

**Cause.** A breakdown writes every child's criteria before the first child builds. In calibrate on 2026-10-03, four tickets of one breakdown (CAL-2031, CAL-2032, CAL-2034, CAL-2038) met a sibling that had landed first and changed their surface. Step 5's grounding read only the files each ticket named, so it never met the sibling's change. One case is in calibrate's history: CAL-2034's as-built commit says CAL-2038 had already retired the two roaster commands it was also to retire. The source ledger comment on #450 has been pruned. The case survives in the 2026-10-05 drain table on #450 and in calibrate's forwarded rows, both cited in the ticket's change spec.

**What ships.**

- `skills/build/SKILL.md` step 5 gains one clause after the grounding checks. Where a blocked-by sibling has landed since the ticket was filed, the run reads the diff it landed before the spec binds. That diff is the commits on the integration branch carrying the sibling's id. The run then re-states every criterion on a surface the diff touched against what the sibling shipped. The clause adds a read and no refusal. `work-discovery` → *Actionability* → *And its premise still holds* is unchanged. It is the pull-time look over the ticket's named surface, it is skipped when `/build` is invoked by name, and it does not reach a contract a sibling reshaped.
- `skills/authoring/SKILL.md` → *Proposal spec* gains *Give each deletion to exactly one item*, after the separable-or-sequential paragraph. Where the work retires a command, a file, a rule or a field, one breakdown item owns removing it, and any other item that needs it gone declares a dependency on that one. `templates/proposal.md` → *Breakdown* defers to *Proposal spec*, so it needed no edit.

**Evidence.** The change is guidance, so the evidence is ADR 0019's for prose. AC-1 and AC-2 were read in the diff at this review. No use-probe was run.

### The cycle's version class: minor, `26.1.0`, as raised by `/build`

The test is whether a call that used to complete now blocks, or the reverse. The counter-argument for major is that step 5 now requires an extra read before the spec binds. That read adds work and has no stop condition: a run that reads the sibling's diff and finds nothing to re-state goes on as before, and one that finds something amends its own spec, which step 5 already asked of a stale fact. The authoring clause shapes how a proposal is written and refuses nothing. Nothing that used to complete now stops, and nothing that used to stop now completes, so the class stays at the floor. `scripts/plugin-version.js` raised all four homes in its `CANDIDATES` from `26.0.0` (`origin/main`) to `26.1.0` at `/build` step 7.

**Verification.** The certifying run of `bash scripts/verify.sh` over `ea98ce51` plus this record is the one the review report for #749 names.

### #751: a reviewer that returns no verdict certified nothing, and a `/build` that cannot dispatch one hands the review back

`simple`. Built as `ed44b800` on branch `work-751`, cut from `dev` at `2937c62b`, with `/build` step 7's raise from `26.1.0` to `26.2.0` in the same commit. Two guidance files changed, no code and no test.

**Cause.** Two findings from consuming-repo runs, carried on the ticket from the improvement ledger (#450) after the 2026-10-06 drain pruned the source comments. In one, a reviewer's session died after it committed its as-built record and before it returned a verdict, and the builder fast-forwarded to that commit and sent a fresh cycle to certify over it. Nothing said to do that, and nothing said whether the lost cycle counted against `loop.max_review_cycles`. In the other (calibrate, CAL-2040), `/build` ran as a sub-agent with no Agent tool and stalled at the review stage.

**What ships.**

- `skills/build/SKILL.md` → the *Commit the candidate onto the ticket's branch before the reviewer starts* bullet gains two rules after its hand-back sentence. First, a reviewer that returns no verdict certified nothing, whatever it committed. The builder leaves that commit untaken and dispatches the next fresh reviewer against the same candidate, and the bullet points at `fail-stop-rule.md` for whether the cycle counts. Second, where the run cannot dispatch a sub-agent, it stops at `substantive_review` with the candidate committed and pushed and the ticket In Review. It returns the branch, the candidate commit, the `reviewed_tree` and the contents of `.harness/run.json` inline, because the worktree holding that file may not outlive the return. The dispatching run resumes `/build` at that stage through the existing `substantive_review` row of `references/run-state.md`'s resume table. No new stage, field or hand-off format was added.
- `skills/review-discipline/references/fail-stop-rule.md` gains a paragraph, *A cycle that returns no verdict spends nothing*, between the budget statement and the three-phase list. Only a FAIL spends a cycle, so a lost reviewer is replaced by a fresh one against the same candidate. A second lost reviewer in the same run is not replaced, and the ticket goes on operator hold as *Exhausted* describes. `run.json` records cycles spent and nothing about lost reviewers, so the run counts the second loss itself. The file's opening still reads "Nothing else routes here", and `/build` now routes a lost cycle to this file.
- `review-discipline` → `references/certifying.md` is unchanged. The orphan rule governs what the builder takes, which is `/build`'s, and certifying's *Close the candidate before you certify it* governs what the reviewer writes.

**Evidence.** The change is guidance, so the evidence is ADR 0019's for prose. AC-1, AC-2 and AC-3 were read in the diff at this review against the resume table and `/build`'s *Resuming a held or deferred ticket*, which already requires `run.json` to be carried across. No use-probe was run.

### The cycle's version class: minor, `26.2.0`, as raised by `/build`

The test is whether a call that used to complete now blocks, or the reverse. Each changed point, judged against it:

- *The orphan commit.* The builder no longer takes a commit no live reviewer stands behind. That changes which commit lands and stops nothing.
- *The lost cycle.* The counter-argument for major is that a run whose second reviewer dies now holds for the operator, where under the old text it could have dispatched a third that passed. Before this change, though, `/build` and `fail-stop-rule.md` defined nothing for a lost reviewer at all. The run that met one improvised, so the hold fills a silence and changes no documented outcome. It uses the existing `operator` label and assignment, so a consuming repo has no new state to handle.
- *The delegated `/build`.* The counter-argument for major is that it changes what a delegated `/build` returns to its caller. Under the old text that call never returned. It stalled. It still does not reach PASS: it stops at an existing stage, and its caller resumes it through an existing resume row. Nothing that completed now stops, and nothing that was refused now succeeds.

Nothing is renamed, no argument changes, and no documented refusal reason moves, so the class stays at the floor. `scripts/plugin-version.js` raised all four homes in its `CANDIDATES` from `26.1.0` (`origin/main`) to `26.2.0` at `/build` step 7.

**Verification.** The certifying run of `bash scripts/verify.sh` over `ed44b800` plus this record is the one the review report for #751 names.

### #756: the `cadence:` block and a may-land-now check, as built

`complex`. Built on branch `work-756`, cut from `dev` at `b350a9ef`: the tests alone as `9fd48fd`, carrying `/build` step 7's raise from `26.2.0` to `26.3.0`, then the implementation as `3f2cd0e1`. It is item 1 of the takt-landing-windows breakdown (ADR 0023). The operator waived design approval at the keyboard and reviews the shape after this PASS, so the design stage's choices below stand until that review.

**What ships.**

- `templates/harness.yaml` carries a `cadence:` block after `queue:`, commented out, with calibrate's numbers: `timezone: UTC`, `anchor: "00:57"`, pitch 120, attended 15 to 45, routine 45 to 135, `parked_limit: 1`. Every key is a flat scalar and the offsets are dotted keys (`attended.open`), because the reader refuses a nested mapping whole. Uncommented, the block reads through `declaredCadence` to exactly the map it declares, checked at this review. This repo's own `harness.yaml` declares no cadence.
- `scripts/harness-config.js` exports `declaredCadence(top, onUnreadable)`, which returns the raw string map or `{}` and judges no value. It reads `harness.yaml` alone, through a new optional `names` parameter on `configSources` and `readMap` that defaults to `SOURCES`, so `declaredBranches` and `declaredPaths` read as before.
- `scripts/landing-window.js` is the check, with its contract under *Interface surface*. `validate` refuses a missing key, a value outside its format, a `pitch` that is 0 or does not divide 1440, a window whose `open` is not below its `close`, and a window longer than the pitch, naming the first bad key in the order of its `KEYS` list. It accepts a reserve overlapping a routine window, offsets past the pitch, and unknown extra keys. Any `onUnreadable` call answers `unreadable-cadence` whatever map came back, and that covers an empty `cadence:` block too, because the reader returns `null` for a block that declares the key and no pairs.
- The arithmetic. Fires are the anchor's wall times every `pitch` minutes in `timezone`, on every local date, resolved through `Intl.DateTimeFormat` with `hourCycle: "h23"`. A wall time resolves by testing the zone's offsets at the naive instant and a day either side and keeping the candidates that round-trip: none is a spring-forward gap, which does not fire, and two is a fall-back repeat, which fires at the earlier. A window is `[fire + open, fire + close)`. A routine is matched to the latest fire at or before `--fired`, and once its own window has passed it answers `closed` and names the first routine window after its slot that has not closed. An attended run gets the earliest-fired reserve that has not closed. Where daylight saving shortens the gap between two fires so that two windows of one kind contain `now`, the earlier-fired one is reported: this review probed that on an `Australia/Sydney` grid anchored at `01:30` across 2026-10-04 and read the earlier window back, and no test holds it.
- `.claude/rules/scripts.md` and the `//` comment in `scripts/package.json` add the script to the shipped dependency-free JavaScript, and `specs/harness-assumptions.md` gains its row.

**Evidence.** ADR 0019's for executable behaviour, RED then GREEN, with the tests committed before the implementation. `tests/unit/test_landing_window_script.py` spawns the script against fixture git repos and covers the design's test plan: no block or no file, a routine at +50 and +140, ownership at T+125 from T and from T+120, the floor for a late start and for one second before the next fire, both half-open edges, attended at +20 and +60 with `routine_window`, the midnight wrap, the anchor as a member of the grid, a second fixture with numbers other than calibrate's, Sydney's 2026-10-04 spring-forward and 2027-04-04 fall-back, the three unreadable spellings, each invalid refusal beside an accepted overlapping reserve, usage, a spine-only fenced block, `--repo` from a subdirectory, and a directory outside any checkout. `tests/unit/test_harness_config_reader.py` holds `declaredCadence`'s two spellings, a nested block reported, and a spine-only block not read. `tests/unit/test_retired_enforcement_surface.py` widens `EXPECTED_EXPORTS` to the three names, still compared as an exact set.

### Decision: The cadence grid lives in a declared zone, and a routine names its tick by its fired instant

*Decided at the design stage of #756, 2026-10-07. The operator waived approval before build and reviews it after PASS.*

**Context.** ADR 0023 gives each scheduled tick a routine landing window and attended work a reserve, both derived from the clock. Calibrate runs two schedulers on two hosts, a cloud cron and a Mac, and they must agree on which window is open. A routine window may run past the next fire, so at T+125 the clock alone cannot tell the tick that fired at T from the one that fired at T+120.

**Decision.**

- `cadence.timezone` is required, with no default.
- The grid is the anchor's wall times every `pitch` minutes in that zone. A gap does not fire, and a repeat fires at its earlier occurrence.
- Windows are elapsed minutes from the fire.
- A routine passes its start instant, and the script floors it to the latest fire at or before it.
- Exit 0 to land, `no-cadence` included; 1 for not now; 2 to refuse a malformed or unreadable block.
- The block is read from `harness.yaml` alone.

It refuses a host-local default, arithmetic from a session's start, treating an unreadable block as absent, and refusing a configuration that is unwise but well-defined.

**Alternatives.**

- A host-local default makes the UTC cloud container and a Sydney Mac disagree, and a UTC default puts a Sydney-local scheduler an hour off the grid for half of every year.
- Rounding `--fired` to the nearest fire hands a tick more than half a pitch late to the next runner.
- Shifting a gap's fire forward causes a 30-minute routine overlap once a year.
- Reading the markdown spines lets a fenced example become a consumer's cadence.

**Consequences, carried to the operator.** Calibrate's two schedulers must fire in the declared zone. One that does not sits 60 minutes off the grid for half the year and floors into the other runner's slot, and the fix belongs in calibrate's scheduler configuration, outside this repo's lane. A scheduler that fires a few seconds early floors to the previous slot and will usually park. No guard covers that, because it has not been observed (P2), and the remedy if it is seen is a grace period on the floor. A later change that widens `declaredCadence`'s sources would make a fenced `cadence:` example in a spine live again.

### The cycle's version class: minor, `26.3.0`, as raised by `/build`

The test is whether a call that used to complete now blocks, or the reverse. Everything here is additive: an optional block no consumer declares today, a script no skill calls yet, and a third reader export beside two that read exactly as before. Absent the block, the check answers `no-cadence` at exit 0. Nothing is renamed, no argument changes, and no documented refusal reason moves, so the class stays at the floor. `scripts/plugin-version.js` raised all four homes in its `CANDIDATES` from `26.2.0` (`origin/main`) to `26.3.0` at `/build` step 7.

**Verification.** The certifying run of `bash scripts/verify.sh` over `3f2cd0e1` plus this record is the one the review report for #756 names.

### #757: `tracker` gains `park` and `parked`, and every claim records its host, as built

`complex`. Item 2 of the takt-landing-windows breakdown (ADR 0023). It was first built on branch `757-758` together with #758, as `b0f4dba7` and `6cd64317`. The review of that combined tree passed #757 and deferred #758, so #757 lands alone on branch `757`, cut from `dev` at `477f3fc0`. That branch carries the same two commits, plus `3badba89`, which repairs the one finding that review raised. No architect stage ran, because the ticket carried its own Design section from the accepted proposal. All three commits change files under `skills/tracker/` and nothing else.

**What ships.**

- `skills/tracker/SKILL.md` → *The operations* lists `park` and `parked` between `held` and `close`, so each backend reference now implements eleven names.
- *The andon cord*: the claim comment adds the host it runs on, written as a line of its own, `host: <name>`, where the name is whatever `hostname -s` prints on that host. The same paragraph defines the one same-host rule. **A claim from this host is fresh** when four things hold: its `host:` line equals this run's `hostname -s`; it is younger than `loop.cord_claim_minutes`; the ticket is still In Progress or In Review and not held; and no later `park` comment has released it. The held exclusion is `3badba89`. Without it, a tick that ended in a hold would have made the next same-host tick skip. A host whose name changes per session, as a cloud container's does, never matches its predecessor. #761 retired that sentence as false and added a boot id to the line, and its entry below records both. The rule is stated in `tracker` alone, and neither reference restates it.
- A new section, *`park` and `parked`*. Parked is a ticket condition beside held, and it is not a hold. `park` never assigns, and a ticket that is both parked and held counts as held, so `parked` excludes it. `park` writes a comment naming the branch, the commit the review passed and why the window was missed, then adds the `parked` label, created on first use as `input` and `operator` are. The release of the claim is the park comment itself rather than a write of its own: a reader treats any claim followed by a `park` comment as released, whatever its age. #757 numbered the release as a third step. Since #758 (`67394454`) the section says two writes and folds the release into the comment's step, as both backend recipes already did. The ticket stays In Review and unassigned, and its branch must already be pushed. `parked` returns open, unassigned tickets labelled `parked`, oldest park first. The order comes from when the tracker recorded the label, never from a date in a comment. A run that takes a parked ticket claims it and removes the label. A run that misses its window again parks it again.
- `references/github.md` adds `park` and `parked` rows to the REST table, plus a *`park` and `parked`* recipe. `park` is `gh issue comment`, `gh label create parked --force`, `gh issue edit --add-label parked`, then a `gh issue view` read-back of assignees, labels and comments. `parked` is a `gh issue list --label parked` read with assigned rows dropped, ordered by the `created_at` of the last `labeled` event for `parked` from the paginated issue-events call. Since #758 that call writes to a file and its own exit status is checked before `tail -n 1` reads the last line, because a pipe into `tail` would report `tail`'s status and pass a failed read off as a ticket with no label event. *The list trails the write* records that on #757 a `gh issue list --label parked` run straight after the label write returned nothing, while `gh issue view` showed the label at once. So `park`'s read-back is the view and never the list.
- `references/linear.md` adds a **Park** recipe. It resolves or creates the team's `parked` label, then reuses *Hold*'s comment body file, `issueAddLabel` and read-back, assigning nothing. It also adds **Pull the parked pile**: open, unassigned issues labelled `parked`, each with `history(first: 50)`, ordered by the latest history row whose `addedLabels` carries `parked`.

**No skill calls `park` or `parked` at this tree, and no reader acts on the `host:` line.** #758, items 3 and 4 of the breakdown, adds the callers: `/promote` parks a routine that falls outside its window, `/routine` lands parked work first and skips on a fresh same-host claim, and `work-discovery` names parked tickets as landable. #758 also writes the spine's contract change. Until it lands, a claim carries one more line that nothing reads, and nothing parks a ticket. `work-discovery` → *Stale runs* therefore still reports a stale In Review ticket and never lands it, because nothing at this tree produces the label that would let it. #758 has since added every one of those callers, and its entry below records them.

**Evidence.** The change is prose, so the evidence is ADR 0019's for prose. This reviewer read the three changed files. AC-3, representative use, is recorded in #757's comment thread on the GitHub backend, run against `b0f4dba7`'s text. The run parked the ticket, read back an empty assignee list, the labels `assurance:complex` and `parked`, and the park comment as the last comment. `parked` returned the ticket once the list caught up, and the events call gave the label time. The same run then took the ticket back with a claim carrying `host: MacBook-Air`. No Linear write was exercised. *Every recipe in `skills/tracker/references/linear.md`* in `specs/harness-assumptions.md` already covers the new Linear recipes, so that register gains no row. No test is added or edited.

### The cycle's version class: still minor, `26.3.0`

The test is whether a call that used to complete now blocks, or the reverse. #757 adds two operations that nothing calls and one claim line that nothing reads, and it renames, removes or re-refuses nothing. The counter-argument is that every reader of a claim comment now meets one more line. That changes no outcome, because a claim's reader acts on its existence and its timestamp, never its body (law 6). So the class stays at the floor. `scripts/plugin-version.js` answered `already-ahead` at this review: `dev` carries `26.3.0`, raised by #756, and `origin/main` carries `26.2.0`.

**Verification.** The certifying run of `bash scripts/verify.sh` over `3badba89` plus this record is the one the review report for #757 names.

### #758: `/promote` lands inside the window, `/routine` runs on a cadence, and the spine records both, as built

`complex`. Items 3 and 4 of the takt-landing-windows breakdown (ADR 0023). Built on branch `757-758` as `377113da`, after #757, which blocked it. The first review of the combined tree deferred #758 on AC-5 alone and found nothing wrong in the diff. The operator released that hold on 2026-10-07 ("Option 2 land it") and amended AC-5 on the ticket, so that direct review of every no-cadence path meets it at PASS and a real no-cadence `/routine` tick after release is the operator's own check. The branch then took `dev` at `6e5b86ee`, which carries #757, as `46eb7fc8`, and `67394454` applied the non-blocking findings of both earlier reviews. No architect stage ran, because the ticket carried its own Design section from the accepted proposal. The change is prose only, with no code and no test.

**What ships.**

- `skills/promote/SKILL.md`, altitude 1. A paragraph under *Before the first stage* covers a parked ticket. The run checks out the branch the park comment names in a fresh worktree through `worktree-isolation`, claims the ticket, drops its `parked` label, and confirms the tip is, or descends from, the reviewed commit the park comment names. Its review ran in another session, so stage 2 always gates.
- A new section, *The landing window*, sits before *The stages*. Where `harness.yaml` declares a `cadence:`, the run calls `scripts/landing-window.js` before stage 1 and again immediately before stage 5. A run driven by `/routine` passes `--run routine --fired <tick-start>`, and every other run passes `--run attended`, each with `--repo <worktree>`. Exit 0 (`open` or `no-cadence`) proceeds as without a cadence. On exit 1 for a routine, `not-yet` before stage 1 goes back to `/routine` with `opens`. `closed` at either check means no integration push: the run pushes the ticket's own branch as it stands, parks the ticket through `tracker` naming that branch and the reviewed commit, and stops, making that tracker write only after abandoning the push and never inside the stage 4 to stage 5 interval. On exit 1 for an attended run, the run warns with `routine_window` (or that none is open) and the reserve's `opens` to `closes`, and pushes only on the operator's confirmation. One confirmation covers both checks unless the second names a routine window the first did not. Without confirmation the run stops with the branch pushed and the ticket In Review. Exit 2 or any other failure stops the run, reporting the printed `case`, or stderr for exits 3 and 64, which print none. Stage 5 points at the section and says the check writes nothing. The `harness:promote-lifecycle` block is unchanged.
- `skills/routine/SKILL.md` gains *On a cadence*, which applies only where a `cadence:` is declared. The tick records its start first, as `date -u +%Y-%m-%dT%H:%M:%SZ`, and passes it as `--fired` to every check. Before discovery it reads the claims on every In Progress and In Review ticket and stops, reporting the ticket, the claim's age and its branch, where one is fresh from this host by `tracker` → *The andon cord*. It reads `parked`. Over `cadence.parked_limit`, discovery and the build do not run and the tick only lands. Either way, once the window is open, it lands parked tickets oldest first through `/promote`, then its own, and an empty queue ends the tick only once its parked work has landed. After PASS it runs the window check as `/promote` gives it. `not-yet` is a background `sleep` to `opens`, the turn ended, and a re-ask on waking. A window further out than the 45 minutes ADR 0023's probe proved is parked rather than waited for, with the reason in the park comment, because a ticket left In Review under the tick's fresh claim would make the next tick on this host skip. `closed` means `/promote` parks the ticket, and the tick ends cleanly.
- `skills/work-discovery/SKILL.md` → *Stale runs*: an In Review ticket labelled `parked` carries a released claim by construction, so the report names it as **landable work**, with its park's age and the branch its park comment names, and leaves it to `/routine`. It still counts against the limit. Every other stale or unclaimed In Review ticket is reported and left alone as the #743 entry records, so this is the one ticket that report names as landable rather than stranded.
- `AGENTS.md` and `templates/spine.md`, identically. *The lifecycle*'s unattended paragraph adds the cadence: ticks fire on the takt, each lands only inside its own routine window, attended landings own a reserve, `scripts/landing-window.js` answers which window is open, and no `cadence:` means every run lands when it is ready. *The contract* gains a **Parked** bullet after *Holds*, ending "Only a repo declaring a `cadence:` parks anything." The version markers do not move.
- `67394454` also edits #757's surface. `tracker` → *`park` and `parked`* now says two writes and folds the claim release into the comment's step; `references/linear.md`'s *Park* points up to the `issueLabels` query, which sits above it; `references/github.md` captures the events read to a file and checks its exit status before `tail`. The #757 entry above is amended to match.

**Evidence.** ADR 0019's for prose. This reviewer read the diff from `dev` at `6e5b86ee` to `67394454` in full. AC-1 to AC-4 are met by direct review, and each Design scenario has its clause. The prose matches `scripts/landing-window.js` as #756 shipped it: the flags, the refusal of `--fired` on an attended run, exits 0, 1, 2, 3 and 64, the cases `open`, `no-cadence`, `not-yet` and `closed`, and the payload fields `opens`, `closes`, `routine_window` and `parked_limit`. Exit 1 for an attended run can only be `not-yet`, and the attended bullet handles it as one. AC-5, as amended, is met by tracing every changed clause for a repo with no `cadence:`. *The landing window*, stage 5's check and *On a cadence* each open on a declared `cadence:`. The parked paragraph in `/promote` and the parked rule in *Stale runs* fire only on a `parked` label, and only `park`, which only those cadence paths call, writes one. The spine lines are descriptive and say no `cadence:` lands when ready. Run in this repo, which declares none, the script answered `no-cadence` at exit 0 for both `--run` values at this review. One residual stands outside the harness: a consumer that applies a label named `parked` by hand would meet those two parked clauses without a cadence. The post-release tick stays on the ticket as the operator's check. *Every recipe in `skills/tracker/references/linear.md`* already covers the Linear edit in `specs/harness-assumptions.md`, and the change adds no component, so that register gains no row.

### The cycle's version class: still minor, `26.3.0`

The test is whether a call that used to complete now blocks, or the reverse. Every new wait, park and confirmation sits behind a `cadence:` block, which #756 introduced in this same unreleased cycle, so no consumer on `26.2.0` can declare one and none of its calls changes outcome. The counter-argument is that `park` went from three writes to two after #757 landed. The third was never a call: #757's text said the park comment releases the claim and "Nothing else is written", and both backend recipes already made exactly two writes, so a `park` makes the same calls as before. `scripts/plugin-version.js` answered `already-ahead` at this review: the four homes in its `CANDIDATES` carry `26.3.0`, and `origin/main` carries `26.2.0` at `45a9f2db`.

**Verification.** The certifying run of `bash scripts/verify.sh` over `67394454` plus this record is the one the review report for #758 names.

### #761: a claim's `host:` line carries the kernel boot id, and same-host compares the whole line, as built

`complex`. Item 1 of the landing-train breakdown, and ADR 0024's decision 5. Built on branch `761-run-identity` as `35fa23ed`, cut from `dev` at `a917c97f`, which it still contains. The architect settled the design on the ticket on 2026-10-08, and the Decision block below is that design. The change is prose only, with no code and no test.

**What ships.**

- `skills/tracker/SKILL.md` → *The andon cord*, the paragraph **Starting or resuming a ticket claims it**. The claim's one host line now reads `host: <name> <boot id>`: the name `hostname -s` prints, then the kernel's boot id, from `/proc/sys/kernel/random/boot_id` on Linux or `sysctl -n kern.bootsessionuuid` on macOS. A host where neither source reads writes `host: <name>` alone. **A claim from this host is fresh** when its `host:` line carries a boot id and equals the line this run would write. The other three conditions are #757's, unchanged: younger than `loop.cord_claim_minutes`, In Progress or In Review and not held, and not released by a later `park` comment. A line with no boot id is never fresh from this host, whether it was written before this change or on a host that exposes neither source. The sentence #757 shipped, that a cloud container's name changes per session and so never matches its predecessor, is gone. In its place the paragraph states what was measured: Claude Code's cloud sessions all print `vm`, each on its own kernel with its own boot id, so two never match, while a persistent machine matches its own earlier runs until a reboot. The rule is still stated in `tracker` alone. Neither backend reference carries a claim format, and `skills/routine/SKILL.md` → *On a cadence* reads the rule only through `tracker`, so neither file changes.
- `specs/proposals/landing-train.md` → *Open decisions*. The run-identity row records its answer, the kernel boot id beside the host name on the claim's one `host:` line, and the lead sentence says #761's design settled the fifth decision.

**What a reader of a claim now concludes.** Only a run under a `cadence:` reads the line, through `/routine`'s skip. Three things change there. A cloud tick no longer reads another cloud session's fresh claim as a live run on its own machine. A persistent host still recognises its own run until it reboots. A claim written as `host: <name>` alone stops matching anywhere, and it goes stale within `loop.cord_claim_minutes` of being written.

### Decision: A claim names its host by name and kernel boot id

*Decided at the design stage of #761, 2026-10-08. Settles ADR 0024 decision 5 and the run-identity question `specs/proposals/landing-train.md` left to this design.*

**Context.** #757 made a claim record `host: <name>` from `hostname -s`, and "fresh from this host" compared that line, on the premise that a cloud container's name changes per session. It does not. Three Claude Code cloud sessions on 2026-10-07 and 2026-10-08 all printed `vm`, with boot ids `d9c2fe60-…`, `3bebef9b-…` and `acc91392-…`, each its own microVM on kernel `6.18.44-fc-v80`. Under a `cadence:`, one cloud run would read another's fresh claim as a live run on its own machine and skip. ADR 0024 runs builders in parallel in the cloud, which makes that certain.

**Decision.** The claim's one `host:` line carries the host name and the kernel's boot id, `host: <name> <boot id>`, read from `/proc/sys/kernel/random/boot_id` on Linux and `sysctl -n kern.bootsessionuuid` on macOS. A claim is from this host when its line carries a boot id and equals the line this run would write. A line with no boot id never matches. That covers claims written before this change, and hosts exposing neither source, which write the name alone.

**Why the boot id.** The rule asks whether a run on this machine may still be live. A reboot ends every run on a machine and changes its boot id, so the match ends when the answer becomes no. Both hosts expose it through one read-only command, and Claude Code and Codex read it alike. The name stays on the line for the board's reader, and because containers on one Linux kernel share its boot id while each carries its own name.

**Why a line with no boot id never matches.** Matching on the name is the defect this fixes. The claims misread are the ones already written when the change arrives, and they go stale within `loop.cord_claim_minutes`. A miss costs one overlapping run; a false match costs a skipped tick, which is the defect on file.

**Alternatives.**
- *The boot id alone*: containers sharing one Linux kernel would match each other, and the board loses the name a person reads.
- *A Claude Code session id* (`CLAUDE_CODE_SESSION_ID` and its siblings): it differs between two scheduled runs on one Mac, so a Mac never recognises its own previous run, and Codex has no equivalent.
- *A second `boot:` line beside `host:`*: two lines to compare and a separate rule for a claim missing one. One line compares whole, and a legacy line fails the comparison by itself.
- *Matching a legacy `host:`-only claim on its name*: keeps the wrong skip for every legacy cloud claim.
- *A per-run id written to disk*: a file the harness would own and reap, the shape #660 refused for a PID.

**Consequences.** A host exposing neither source finds no claim of its own fresh, so two scheduled runs there may overlap as they would with no `cadence:`. A boot id posted on the tracker identifies one boot and grants nothing. A forged claim can still make a run skip one tick, as a forged `host:` name could before, and the age bound clears it. The version class stays minor: the comparison now does what #757's text said it did for cloud hosts. The one new outcome, a legacy claim no longer matching on a persistent host, lasts at most `loop.cord_claim_minutes` and sits behind a `cadence:` no consumer declares. The review judges the class.

**Evidence.** ADR 0019's for prose. This reviewer read the diff from `a917c97f` to `35fa23ed` in full. AC-1 and AC-2 are met by direct review. The claim line, the source of each half, the fallback for a host with no boot id, and the comparison all sit in the one paragraph, and the false sentence is replaced by the measured behaviour. Each of the four Design scenarios has its clause. AC-3, representative use, is recorded on #761 in the comment "Claim, restated under the new text". That comment reads the build's line, `host: vm acc91392-3bf0-4fbc-a598-1b2b4f26a19a`, as a different run from the two earlier cloud sessions' lines and from a legacy `host: vm`. This reviewer ran in the same cloud session. At this review it read `hostname -s` as `vm` and `/proc/sys/kernel/random/boot_id` as `acc91392-3bf0-4fbc-a598-1b2b4f26a19a` on kernel `6.18.44-fc-v80`, which is the line the build wrote, so two readings on one machine within one boot compared equal. Scenario 2 on a Mac and the macOS source are not measured. The ticket keeps both as the operator's check after landing and names them under *Assumptions*. At `35fa23ed`, a grep for `host:`, `hostname` and `boot id` across `skills`, `agents`, `templates`, `hooks`, `scripts`, `.codex`, `specs` and the spine finds the claim format and the comparison only in `tracker`. The one reader is `/routine` → *On a cadence*, which points at `tracker`. The `skills/tracker` row in `specs/harness-assumptions.md` is unaffected, so the register gains no row. No test is added or edited.

### The cycle's version class: minor, `26.4.0`, as raised by `/build`

The test is whether a call that used to complete now blocks, or the reverse. Under a `cadence:`, two outcomes change. A cloud tick that read another cloud session's claim as from this host used to skip and now proceeds. A claim carrying only a name no longer stops the next tick on a persistent host. Neither moves a documented refusal reason. The skip's reason, a fresh claim from this host, is unchanged. The first change makes the comparison do what #757's text already said of cloud hosts, and the second ends when the legacy claim goes stale, within `loop.cord_claim_minutes` of being written. Both sit behind a `cadence:`, and the ticket records that no consumer declares one. Nothing is renamed and no argument changes, so the class stays at the floor. At `/build` step 7, `scripts/plugin-version.js` raised the four homes in its `CANDIDATES` from `26.3.0` (`origin/main` at `73c66443`) to `26.4.0`. At this review it answered `already-ahead`.

**Verification.** The certifying run of `bash scripts/verify.sh` over `35fa23ed` plus this record is the one the review report for #761 names.

### #762: builders park at PASS and one train lands everything parked, as built

`complex`. Items 2 and 3 of the landing-train breakdown (ADR 0024). Built on branch `762`, cut from `dev` at `95abff27`: the tests alone as `c0e7aa65`, the script as `3f65b19a`, then the prose as `77300119` and eleven further prose commits from use-probe findings, ending at `c3d19994`. The architect's design (D1 to D12) is on the ticket, and the operator agreed its four questions and accepted D7 and D8. `/build` step 7 had nothing to raise: `dev` already carried `26.4.0` from #761. This review raised the class to major (below).

**What ships.**

- `scripts/landing-window.js` gains `--run train`, with its contract under *Interface surface*. `RUNS` gains `train`, a `FIRED` list makes `--fired` required for `routine` and `train`, and `validate` names the two window kinds it checks literally, so adding a run added no window to validate. The routine and attended answers are unchanged.
- `skills/promote/SKILL.md`. The table and description add `/promote parked`, and *There is no no-arg form* accepts the literal word `parked`. A new section, *Park or land*, replaces *The landing window*. Under a `cadence:`, unless the operator said in this attended session to land this ticket now, the run confirms from git and `git ls-remote` that the branch tip is the commit `/build` named at PASS (a tip past it goes back to review), parks it through `tracker`, reflects, removes its worktree keeping the branch, and stops with the ticket In Review. A ticket already parked is left alone. "Land it now" is the operator's own words about this ticket, never from `/routine`, a ticket or a comment (law 6), and runs the stages with no window check. *Before the first stage*'s parked paragraph now applies only to that override; it compares the tip with the latest park comment's commit exactly, where it used to accept a descendant, and sends a moved branch back to review. Stage 3 names the train as the exception to "this builder's to fix". Stage 5 has the train ask its window and a single landing ask none, and names the unpushed `train-<stamp>` branch as the one shape the train may push from. *What the release hop must never do* adds that the train ejects rather than repairs.
- *The landing train — `/promote parked`*, new, under *Departure*, *The batch* and *Leaving*. Departure records the instant and asks `--run train`: `no-cadence` reports that the repo runs no train, and `closed` carries every parked ticket straight to *Leaving* as `missed`. It then reads `parked`, reads the cord as `work-discovery` → *Andon* does and boards only the cord's fix while one is open, and boards oldest first through *Before the first stage* with no checkout, claim or unpark. A ticket whose tip moved since its park is ejected `moved`. The batch is one worktree on a never-pushed local `train-<stamp>` branch; a `git merge --no-ff` per ticket under `reconcile.md`, resolving only an evident textual overlap and a monotonic field, where anything else is `git merge --abort` and a `merge` ejection; the version raise; a gate that always runs; and on green, stage 4, the window and the push. A push refused because the integration branch moved gets one retake, re-gate and re-ask. A second refusal, an unresolvable re-merge or a protection refusal stops the train. A red is first run at the integration tip. Red there is a red base: nothing more lands, and a P1 is searched for or filed and not held. Green there falls back to one ticket at a time, each reset to the tip, merged, raised, gated, window-checked and pushed, ejecting each that goes red. While a cord is open, a red in the cord's own failing test ejects the fix. *Leaving* closes landed tickets oldest first, then writes ejections (`ejected: <cause>` on a line of its own, then `unpark`, then Todo). A second same-cause ejection is held `operator`, with the hold's writes before `unpark` so the ticket is never pickable in between. Each ticket left parked gets `train: <departure> landed <n>, <why>`. The cord is pulled when this train and the train recorded on the oldest carried ticket both landed nothing for a reason other than a red base. One reflection per train, then cleanup with `git branch -D`.
- `skills/routine/SKILL.md`. Usage and description add `/routine train`. Step 3 says that under a `cadence:` `/promote` parks and a parked ticket is a finished tick. *On a cadence* cites ADR 0024, keeps **Skip on a fresh claim from this host**, and adds **Step 3 parks**: a builder tick never waits for a window, lands parked work or pushes the integration branch, and the WIP limit bounds parked work. The start record, land-parked-first, `parked_limit` and the in-place wait are gone. New *The train*: scheduled on the cadence's grid on the host whose gate should land everything, it runs `/promote parked` and reports. *Standing authorisation* says only the train uses the integration push under a `cadence:`, and *The hold rule* says the train holds only a second same-cause ejection and the cord.
- `skills/tracker/SKILL.md`. *The operations* lists `unpark`. *`park` and `parked`* is "reviewed work waiting for the train" under ADR 0024. The park comment names the commit the build handed off at PASS, and the latest such comment is the record. **`unpark`** removes the label and reads it back, writing no comment. A run landing one parked ticket claims and unparks it; the train claims nothing and unparks each ticket only as it closes or ejects it. "Parks it again" is gone.
- `skills/tracker/references/github.md`: an `unpark` REST row (`gh api -X DELETE …/labels/parked`), a `gh issue edit --remove-label` recipe with a labels read-back, the heading *`park`, `unpark` and `parked`*, and the label description "Reviewed; waiting for the landing train". `references/linear.md`: **Unpark** by `issueRemoveLabel` and a labels read-back.
- `skills/work-discovery/SKILL.md`: *A claimed cord is somebody's repair* gains **A parked cord**, which stops the tick as a live claim does. The park comment released the claim, so without it a tick would rebuild a fix the train is waiting to land. *Stale runs* leaves parked work to `/routine train`.
- `skills/build/SKILL.md`: step 6 and §4 gain *Resuming an ejected ticket*. It re-grounds only what the ejection names, checks the named branch out from the remote and confirms the tip the ejection names, writes `run.json` at `tests` with the lock off, merges the integration branch in under `reconcile.md` (test files included) or reproduces the `red`, then arms the lock at `implement` before any fix outside the test roots. A fresh review follows. The design had `run.json` written at `implement` with the lock on. The build moved the merge before the lock so that a conflict in a test file can be resolved, and a red whose fix belongs in a test returns the run to `tests`.
- `AGENTS.md` and `templates/spine.md`, identically. **Parked** is a reviewed ticket waiting for the landing train, which owns it, lands everything parked oldest first as one batch, and ejects what it cannot land to Todo with the reason. The lifecycle's cadence sentence says builders park, `/routine train` lands inside its own window, attended `/promote` parks unless told to land now, and no `cadence:` lands when ready.
- `specs/decisions/0024-landing-train.md` gains a dated amendment. Decision 1's attended park applies under a `cadence:` only; decision 3's cord fires on two trains in a row that land nothing for any reason; decision 4's native-code ejection does not ship, to reopen on the first native break a train lands.

This supersedes the #757 entry's "A run that misses its window again parks it again" and the #758 entry's *The landing window* and *On a cadence* as descriptions of the current tree.

**Amended at build, on the ticket.** D5's three end states per ticket (landed, ejected, left parked with a `train:` line) and scenario 8's "every ticket it did not eject stays parked"; the park check against the commit `/build` named at PASS; a `moved` ejection cause; a `merge` ejection standing only where what it met has landed, otherwise left parked as `waiting on <ticket>`; the parked-cord stop in `work-discovery`; and `landed <n>` on the `train:` line. D10's "writes no `train:` line" for a red base became a `red base` reason on that line, which the two-in-a-row rule excludes on both sides.

**Left to #763 (D3).** `templates/harness.yaml`'s comment still describes routine windows, an attended reserve and `parked_limit`, and `validate` still requires all eight keys. The script's header, `specs/harness-assumptions.md`'s row, the `declaredCadence` docstring in `scripts/harness-config.js` and ADR 0023's index line still cite ADR 0023. No skill reads those keys or the routine and attended answers any more.

### Decision: The landing train is `/routine train` running `/promote parked`, and builders park through `/promote`

*Decided at the design stage of #762 (D2), 2026-10-08, with the operator's agreement.*

**Decision.** `/routine train` is the scheduled land-only tick and the versioned home of its prompt. It carries the standing authorisation to push the integration branch and runs no discovery, no build and no same-host skip. `/promote parked` is altitude 1's batch form and holds every mechanic, so an operator may run it by hand. Park-or-land is decided once, in `/promote` → *Park or land*, which `/routine` step 3 and `/build` §4 already reach through `/promote <TICKET>`. No tenth skill ships.

**Alternatives.** A `/train` skill would be a second landing home and a new surface for the inventory and invocability guards. `/promote parked` as the scheduled prompt would lack the standing authorisation, which lives in `/routine`. `/routine` parking through `tracker` directly would make a second place deciding park against land. `/promote <T1> <T2> …` would put the boarding read in the caller.

### Decision: A train's window runs from its slot to the next grid fire

*Decided at the design stage of #762 (D1), 2026-10-08.*

**Decision.** `landing-window.js --run train --fired <departure>` floors the departure to the latest grid fire at or before it, as a routine is floored, and closes at the grid's next element after that slot. A `now` before the close answers `open`, anything later `closed`, and a train is never `not-yet`. The payload carries no `opens`, which would equal `fired`, and no `parked_limit`.

**Alternatives.** Slot plus pitch closes an hour early across a spring-forward gap. Waiting for #763 would have left AC-2a without a window to ask. A second script would be a second copy of the grid.

**Consequences.** A train starting more than a pitch late floors into its successor's slot, and git's refusal of a non-fast-forward push keeps the two from landing over each other at the cost of a rebase and a gate. A scheduler firing seconds early floors to the previous slot and misses, the residual #756 recorded.

### Decision: The train claims nothing, writes the tracker after git, and reads its own `ejected:` and `train:` lines

*Decided at the design stage of #762 (D5, D6, D8), 2026-10-08, and amended at build.*

**Decision.** Every boarded ticket keeps its `parked` label while the train runs, so a ticket the train neither lands nor ejects keeps its place in the park order. Closes, ejections, holds, `train:` lines and the cord are written under *Leaving*, after the push or at the end of a train that pushed nothing, never inside a git or gate stage. The train recognises a second ejection for one cause from an earlier `ejected:` line in the ticket's own thread, and two trains in a row that land nothing from the latest `train:` line on the oldest carried ticket, each read as data the way a claim's `host:` line is.

**Alternatives.** Claiming and unlabelling at boarding, then re-parking on a miss, re-stamps the park time, reorders the queue and writes a comment per ticket per miss. Computing the previous train's slot would be grid arithmetic in prose. A comment on the oldest ticket only would be lost when that ticket is ejected.

**Consequences, recorded rather than guarded.** Where a train in between carried the oldest ticket nowhere (it boarded only a cord's fix or left the ticket out at boarding), or departed after its window while a cord was open and so wrote `missed` on every parked ticket without reading the cord, two misses that were not in a row can pull the cord, and an operator clears it. A train that died after its push is finished by the next, whose merge of a landed branch is a no-op it closes with the rest.

### Decision: Native-code ejection is not a rule

*Decided at the design stage of #762 (D7), 2026-10-08, and accepted by the operator. Recorded in ADR 0024's 2026-10-08 amendment.*

**Decision.** The train ejects no ticket for touching native code or code a host cannot verify. Its gate is the consumer's own `commands.verify` on the train's host, and an unrunnable gate is never green: the train pushes nothing and leaves its tickets parked as `stopped`.

**Alternatives.** A `cadence` path-glob key would guard a break nobody has observed (P2) and bounce every ticket whose files the base touched. Ejecting on any unrunnable gate says nothing about a ticket.

**Consequences.** A native interaction the train's gate cannot see reaches the integration branch and surfaces as a red base at the next build on a host that can run it. Reopen on the first native break a train lands.

**Evidence.** AC-2a is ADR 0019's for executable behaviour. `c0e7aa65` changes only `tests/unit/test_landing_window_script.py`, and no later commit touches that file. This reviewer ran `scripts/landing-window.js` as it stood at `95abff27` with `--run train`: it exited 64 with `--run must be routine or attended`, the RED the build recorded. The tests pin the whole train payload and its key order, a late start keeping its slot, both edges of the half-open window, a closed train naming its own close, a second set of numbers, Sydney's 2026-10-04 spring-forward (the window runs to the next real fire) and 2027-04-04 fall-back (a train at the repeat floors to the earlier occurrence), and `train` in the no-cadence, unreadable, invalid and usage cases. The two edits to existing tests change `run == "routine"` to `run != "attended"`, so the parametrised no-cadence and unreadable cases pass `--fired` to a train; the routine and attended arguments are unchanged. Run in this repo, which declares no `cadence:`, `--run train` answered `no-cadence` at exit 0 at this review. AC-1, AC-2b, AC-3, AC-4, AC-6 and AC-7 are ADR 0019's for prose. This reviewer read the diff from `95abff27` to `c3d19994` in full and traced each Design scenario, as amended at build, to its clause. AC-5 is held by `tests/unit/test_spine_template_parity.py` in the gate. The builder's use-probes over the changed skills are recorded on the ticket, and their transcripts are not in the tree. A sweep at `c3d19994` for `parked_limit`, `landing window`, `--run routine`, `--run attended`, `routine window` and "next tick lands" across `skills`, `agents`, `.codex`, `templates`, `hooks`, `scripts`, `docs` and the spine finds only the #763 residuals listed above. No component is added, so `specs/harness-assumptions.md` gains no row.

### The cycle's version class: major, raised at this review to `27.0.0`

The test is whether a call that used to complete now blocks, or the reverse. `26.3.0`, on `origin/main` at `73c66443`, ships the `cadence:` block, so a consumer may have declared one. Under it, a `/routine` tick that reached PASS inside its window used to land its ticket and now parks it, and an attended `/promote <TICKET>` that used to land on the operator's confirmation now parks unless the operator says to land it now. Nothing lands in such a repo until it schedules `/routine train`, a new obligation on the consumer. A landing that used to complete now stops, the reverse of the shape #742 was raised major for. The counter-argument for minor is that the script change is additive and the ticket records that no consumer declares a `cadence:`. That record is carried forward from the proposal rather than measured, and the grammar exists for the consumer nobody measured. This review raised the four homes in `scripts/plugin-version.js`'s `CANDIDATES` (both plugin manifests and the `spine:generated` markers in `AGENTS.md` and `templates/spine.md`) from `26.4.0` to `27.0.0` inside the candidate, before the certifying gate.

**Verification.** The certifying run of `bash scripts/verify.sh` over `c3d19994` plus this record and the major raise is the one the review report for #762 names.

### #763: the cadence is the train's timetable, and the routine and attended runs retire, as built

`complex`. Item 4 of the landing-train breakdown (ADR 0024). Built on branch `763`, cut from `dev` at `6ab0d9ec`: the tests alone as `67eb373d`, carrying `/build` step 7's raise from `27.0.0` to `27.1.0`, then the implementation as `c9fe7ffc`. The architect's design (D1 to D10) is on the ticket, and the comment of 2026-10-09 amends AC-2's wording and widens AC-4 to the takt proposal's banner.

**What ships.**

- `scripts/landing-window.js` answers `--run train` alone, with its contract under *Interface surface*. `KEYS` is `timezone`, `anchor` and `pitch`, and `validate` reads nothing else: the window checks against the pitch and the `parked_limit` count are gone, and so are `RUNS`, `FIRED`, `windowOf`, `currentOrNext`, `reach`, `routine_window` and the routine and attended branches of `answer`. The grid spans `fired - 2 days` to `now + 2 days`. `--run routine`, `--run attended`, any other run and a missing one exit 64 with `--run must be train; ADR 0024 retired routine and attended`. `--fired` is always required, and the `--fired applies to …` refusal is gone. The header describes the train under ADR 0024 on ADR 0023's grid, says other keys are ignored, and keeps the daylight-saving rule.
- `templates/harness.yaml`'s commented `cadence:` block keeps `timezone`, `anchor` and `pitch`, documented as the landing train's timetable. A train departs at every fire and its window runs to the next. Declaring the block puts the repo on the train. A key beyond the three is ignored.
- `specs/decisions/0023-takt-landing-windows.md` gains a dated blockquote under its title and the status `Accepted; superseded in part 2026-10-09 by ADR 0024`. Decisions 1, 4 and 5's windows, reserve, warning and in-place wait retire. Decision 2's parked limit retires with them, which ADR 0024's *Supersedes* line did not name. The `cadence:` block, its grid and daylight-saving rule, the `parked` condition, land-parked-first and decision 3's claim stand.
- `specs/architecture-principles.md`'s 0023 index line, `specs/harness-assumptions.md`'s `landing-window.js` row and the `declaredCadence` docstring in `scripts/harness-config.js` are restated for the train under ADR 0024.
- `specs/proposals/takt-landing-windows.md` moves to `status: superseded`, with a banner dated 2026-10-09 naming ADR 0024 above the *Shipped* banner, which stays.

This supersedes the #756 entry's routine and attended answers, `parked_limit` and eight-key validation, and the #762 entry's *Left to #763 (D3)*, as descriptions of the current tree. `tests/unit/test_harness_config_reader.py` still reads an eight-key `cadence:` block. That is correct, because the reader returns raw strings and judges none of them.

**Evidence.** AC-2 is ADR 0019's for executable behaviour. `67eb373d` changes `tests/unit/test_landing_window_script.py` and the four version homes only, and `c9fe7ffc` touches no test. This reviewer ran that test file with `scripts/landing-window.js` as it stood at `6ab0d9ec`: 25 failed and 17 passed, every failure an assertion. Trimming `BASE` to three keys turns the train tests red on `invalid-cadence` with key `attended.open`. `test_a_block_declared_under_adr_0023_still_lands_a_train` (the five retired keys, `parked_limit: -1`) answered `(2, 'invalid-cadence', None)`. The two `retired-run-*` usage cases exited 2. At `c9fe7ffc` all 42 pass. The deleted tests each lost their subject or have a train test covering it. The tests that used `--run attended` only as a vehicle now run `--run train` and measure what they measured: no-cadence, the floor one second before the next fire, the midnight wrap, anchor membership, unreadable, invalid naming the key, the spine-fenced block, `--repo` from a subdirectory and outside a checkout. A probe at this review in `America/New_York` with `anchor: "02:30"` and `pitch: 1440`, where 2026-03-08's fire is skipped, answered `open` from the 03-07 slot until `closes` 2026-03-09T02:30-04:00 and `closed` a minute after, so the two-day grid reaches a 47-hour window. AC-3: `rg -n -i 'routine window|routine_window|attended reserve|\breserve\b|in-place wait|wait in place|parked_limit|(routine|attended)\.(open|close)' skills agents templates .codex AGENTS.md` matches nothing at `c9fe7ffc`. AC-1 and AC-4 are ADR 0019's for prose, read in full from `6ab0d9ec` to `c9fe7ffc`. No component is added, so `specs/harness-assumptions.md` gains no row; its existing row is restated.

### The cycle's version class: minor, `27.1.0`, as raised by `/build`

The test is whether a call that used to complete now blocks, or the reverse. Two calls change. `--run routine` and `--run attended` used to answer and now exit 64, but no skill has passed either since #762, which shipped in `27.0.0` on `origin/main` at `28310829`, and the script runs from the plugin root, so its only caller ships in the same plugin. An ADR 0023 block whose retired keys failed validation used to refuse the train and now lands it, but those keys have no reader under `27.0.0`. A block with valid retired keys answers exactly as before. No consumer has a decision to make about either change, so the class stays at the floor. `scripts/plugin-version.js` raised all four homes from `27.0.0` to `27.1.0` at `/build` step 7.

**Verification.** The certifying run of `bash scripts/verify.sh` over `c9fe7ffc` plus this record is the one the review report for #763 names.

### #767: the drift hook reads the published manifest through a declared proxy, as built

`simple`. Built on branch `764-767`, cut from `dev` at `b5f1fe62`, with #764 on the same branch by operator instruction for that run. The tests alone are `75aafee4`, the implementation and `/build` step 7's version raise are `1ef62a2b`, and `fa5a74f8` limits the stderr report to the proxied read. The ticket's change spec was amended to match that last commit before this review.

**What ships.** `hooks/version-drift-guard.js` gains `declaredProxy(url)`, which returns the proxy the environment declares for the URL's scheme. It checks the lower-case `<scheme>_proxy` first, then the upper-case `<SCHEME>_PROXY`, then `all_proxy` and `ALL_PROXY`, and returns null for an unparseable URL. Where it returns a proxy, `publishedVersion` reads the manifest by `execFile("curl", ["--silent", "--show-error", "--fail", "--max-time", "3", "--proxy", <proxy>, <url>])`, with no shell and an outer `execFile` timeout of `FETCH_TIMEOUT_MS + 500`. curl applies `no_proxy`/`NO_PROXY` itself even with `--proxy` given. A host listed there is read directly by curl. Where curl is not on `PATH` (`ENOENT`), the read falls back to `fetch`, as it does when no proxy is declared. That direct `fetch` read is unchanged, and so is every quiet outcome the #723 entry lists for it. When a read through the proxy fails, the hook writes one `[VERSION-DRIFT-GUARD] fail-open: could not read the published version through the declared proxy: <curl's stderr>` line to stderr. Whitespace in it is collapsed and it is cut to 200 characters. The session still gets the quiet answer, and the read does not fall back to `fetch`. The line carries curl's own message and never `err.message`, because `err.message` repeats the command line and a proxy URL can carry credentials. A body read by either route is parsed by the same `JSON.parse(...).version`. That callback is the hook's one stderr write outside a `try`, so `tests/unit/test_hooks_fail_open_is_loud.py`'s Class A count for the hook stays at 2 and its direct-read catches stay silent Class B sites. This supersedes the #723 entry's "by a native `fetch`" as a description of the read wherever a proxy is declared.

**What it does not settle.** The ticket's outcome is a cloud session that runs the published plugin or says it does not. This change removes the one measured cause of the silence: Node's `fetch` ignored the proxy variables on node v24.19.0. The cloud container itself was not read. *Known limitations* carries the narrowed gap. Making a cloud environment load the published plugin before its skills load is each consumer's setup script's job and stays out of this repo.

**Evidence.** ADR 0019's for executable behaviour. `75aafee4` touches `tests/unit/test_version_drift_guard_hook.py` alone, and no later commit edits it. `tests/unit/test_version_drift_guard_proxy_secret.py` is a new file in `1ef62a2b`. This reviewer ran both files with the hook as it stood at `b5f1fe62`. Six tests failed, every one on an assertion: the three `test_a_declared_proxy_carries_the_published_read` cases, `test_a_proxy_that_never_answers_is_cut_off_by_the_timeout`, `test_an_unreachable_proxy_is_quiet_and_says_why_on_stderr`, and the secret test's report control. The 19 others passed, among them the no-proxy control `test_no_proxy_declared_reads_direct_and_never_touches_a_proxy`. AC-1's published URL is on `.invalid`, so the read succeeds only through the proxy. AC-2 is held by `TIMEOUT_BOUND_S` against a proxy that never answers. AC-3 holds because every case that existed at `b5f1fe62` passes unedited. Every case uses `http://`, so curl's `CONNECT` path for the real `https://` URL is not exercised by any test. At this review, run against the live published manifest from the candidate's hook, each of these behaved as described: an unresolvable proxy with credentials in its URL (`curl: (5) Could not resolve proxy: <host>`, no credentials), a dead loopback proxy for `https` (`curl: (7) …`), `no_proxy` naming the published host (warning, read direct), no proxy at all, and no `curl` on `PATH` (warning, through `fetch`).

### #764: a state-writing loop is designed by end state, and the probe loop is bounded, as built

`simple`. Built on branch `764-767` as `4236bd78`. Prose only.

**What ships.**

- `skills/architecture/SKILL.md` → *What a design produces* gains a bullet. A design for a loop that writes state other runs read, such as a ticket's status, a label, a claim or a comment, first names the end states of each entity the loop touches: every state a run can leave it in, and the owner of each fact, meaning who writes it and who may clear it. Its scenarios are written after that, against those end states. `agents/architect.md` already defers to this list as its one home and is unchanged.
- `skills/build/SKILL.md` → *A probe round that returns findings owes another round* keeps its rule and gains two limits. A round after a fix the size of a sentence reads only the passages that fix touched. Four rounds in all is the bound, with a subject/control pair counting as one. Where the fourth round still finds edges, the builder fixes them and hands the candidate to the review stage with those edges named in the packet. The clause points a loop still finding edges at that point to the end-state bullet above, and it cites #762's ten rounds as the case for the bound.

**Evidence.** All three criteria name prose, so ADR 0019's evidence for them is review. This reviewer read both clauses in full from `b5f1fe62` to `4236bd78`. No use-probe was run on them.

### The cycle's version class: minor, `27.2.0`, as raised by `/build`

The test is whether a call that used to complete now blocks, or the reverse. Nothing does: the hook is advisory and still answers every session, and the two prose clauses change how a build spends its probe rounds without changing any refusal. `origin/main` stood at `27.1.0`, and `scripts/plugin-version.js` raised all four homes to `27.2.0` in `1ef62a2b`.

**Verification.** The certifying run of `bash scripts/verify.sh` over `fa5a74f8` plus this record is the one the review report for #764 and #767 names.

### #771: a run stops before claiming a ticket another run holds a live claim on, as built

`simple`. Built on branch `771` as `bc21d4c2`, cut from `dev` at `34fd5f8f`. The change spec is the ticket comment headed "Change spec — grounded at origin/dev 34fd5f8f". Prose only, with no code and no test.

**What ships.**

- `skills/tracker/SKILL.md` → *The andon cord*, the paragraph **Starting or resuming a ticket claims it**. **A claim is live**, whichever host wrote it, under the four conditions #757 and #761 gave the same-host rule: younger than `loop.cord_claim_minutes`, on a ticket still In Progress or In Review, not held, and not released by a later `park` comment. A run about to claim re-reads the ticket immediately before the write and stops, having written nothing, on a live claim it did not write. The paragraph cites CAL-2162 and says `/build` owns the stop and its one exception. **A claim from this host is fresh** is now defined as a live claim whose `host:` line carries a boot id and equals the line this run would write, so the two definitions share one set of conditions and the same-host rule reads as before. A stale claim stops no run, and neither does one a later `park` released. The sentence on naming the superseded claim, which spoke of the cord alone, now covers any ticket claimed over a stale claim. This supersedes the #761 entry's statement of the fresh rule as a description of the current text; the rule's outcome is unchanged.
- `skills/build/SKILL.md` → §1 step 2. After the hold is settled and immediately before the transition, the run re-opens the ticket, its state and its comments, and stops having written nothing on a live claim this run did not write. It reports the ticket, the claim's age, its branch and its host. The step gives the reason: step 1's read is minutes old by then, and `worktree-isolation`'s check sees only this host's worktrees. The one exception is an attended run whose operator named the ticket: it reports the live claim, then claims, naming the claim it took over.
- `skills/routine/SKILL.md` → step 2. Where `/build` stops before its claim because another run claimed the pick after discovery read it, the tick ends with `/build`'s report and leaves the ticket alone. That is neither a hold nor a failure, and an unattended tick never takes over a live claim.

**What it does not close.** No tracker offers a compare-and-swap, so two runs that re-read within the same few seconds can both claim. The ticket's change spec records this out of scope, and offsetting calibrate's two schedules is calibrate's own fix.

**Evidence.** ADR 0019's for prose. This reviewer read the diff from `34fd5f8f` to `bc21d4c2` in full. AC-1: `/build` §1 step 2 carries the re-read and the stop, and `/routine` step 2 ends the tick on that stop; `/routine` writes no claim of its own, so its re-read is `/build`'s. AC-2: the four conditions of a live claim sit in the one `tracker` paragraph. AC-3: the same paragraph says a stale claim and a `park`-released one stop no run. AC-4 is the version class below. The other claim writers stay consistent with the new stop. `/promote` claims only a parked ticket, whose claim the `park` released. `work-discovery` → *A claimed cord* already returns no pick on a live cord claim and lets the operator who names the cord take it over, which is the attended exception. A ticket the train ejects, or that step 3 holds, returns to Todo, and a claim on a Todo ticket is not live. A grep at `bc21d4c2` for `fresh from this host`, `fresh claim`, `live claim`, `claim is live` and `cord_claim_minutes` across `skills`, `agents`, `templates`, `.codex`, `docs`, `README.md` and the spine finds no other statement of the rule. The `harness.yaml` comment on `loop.cord_claim_minutes` still names only the cord, which the #728 entry already records as a deferred twin that stays true. No component is added, so `specs/harness-assumptions.md` gains no row. No test is added or edited.

### The cycle's version class: major, `28.0.0`

The test is whether a call that used to complete now blocks, or the reverse. A `/build` or `/routine` run on a ticket that another run claimed after this run's discovery read it used to claim and build it, and now stops with a report. That adds a refusal reason to `/build`, which the grammar in `specs/architecture-principles.md` → *Surface is a versioned interface* names major. The counter-argument for minor is that the stop fires only where two runs already contend for one ticket, an outcome no consumer relies on completing. The grammar asks whether the refusal changed, not whether a consumer valued the old outcome. The consumer this ticket came from runs two builders over one queue, and the change bears on how it schedules them, so the release reaches it as a decision. `/build` step 7 raised the four homes in `scripts/plugin-version.js`'s `CANDIDATES` from `27.3.0` (`origin/main` and `dev` alike) to `27.4.0`, and the builder raised them by hand to `28.0.0` inside the candidate. This review confirms the class.

**Verification.** The certifying run of `bash scripts/verify.sh` over `bc21d4c2` plus this record is the one the review report for #771 names.


### #774: the andon cord is read positively, and an unpriced bug stops nothing, as built

`simple`. Built on branch `work-774-772`, cut from `dev` at `872cc018`, with #772 on the same branch by the run's instruction. The main change and `/build` step 7's minor raise are `0348558d`, and `0cf9707d` closes edges the builder's two use-probes found. Prose and evals only.

**What ships.**

- `skills/work-discovery/SKILL.md` → *Andon*. The *Coverage* anchor is gone. **The cord is read positively** replaces it: only a bug whose priority reads back as the top priority is the cord, and a blank priority or a missing board row reads per ticket as "not P1". The field as a whole stays under *A half you cannot read is itself a cord*. **Trust an empty answer only where the read finished** keeps completeness alone, and the re-read and stop paragraphs now speak of completeness only. **Name what the read could not price** is new: the open bugs in the open queue, less the tickets the cord read returned with a priority, are named by id in the tick's report and stop nothing. The set is still a difference over ticket identities. A ticket is named once however many rules name it, and nothing is named under a stopped line. *What a stopped tick outputs* now names "the read that stopped at its limit" where it named "the anchor the read could not show". *Stale runs* takes its open-queue read from the new paragraph instead of the retired anchor.
- The same file → *Ranking*, step 2. A ticket with no priority that reads back ranks after every priced ticket, whatever the priced one's level. The tick names every unpriced Todo ticket it does not pick. That placement is excluded from the "judgment rather than a strict sort" sentence, so no blocking set or ID order lifts an unpriced ticket.
- `skills/tracker/SKILL.md` → *The andon cord*. The two facts that travel with "no cord is open" are now whether the read finished, which decides trust, and which open bugs it left unpriced, which decides nothing.
- `skills/tracker/references/github.md` → *The cord read*. The join finds the cord and names the gaps. A bug with a blank Priority or no board item is named as unpriced. What still stops the read is a Priority field `field-list` does not return, a refused call, or either half at its `--limit`.
- `skills/tracker/references/linear.md`. Only `priority: 1` is the cord. A bug priced `0` is named as unpriced, the same as a GitHub bug with a blank Priority, and neither stops the tick. The #684 paragraph that made `0` fail coverage is replaced.
- `skills/work-discovery/evals/evals.json`. Evals 8 and 9 are rewritten so the expected answer proceeds, picks the higher-priority unblocked Todo ticket, and names the unpriced bugs. Eval 10, `an-unpriced-ticket-ranks-after-every-priced-one`, is added. Evals 2 and 6 are unchanged. Nothing under `evals/` is a test (`pyproject.toml` sets `testpaths = ["tests"]`), and no file under `tests/` changed on this branch.

**`/promote` inherits it.** *The landing train* step 4 reads the cord "as `work-discovery` → *Andon* reads it", so a train no longer stops on an unpriced bug either. No edit there was needed.

**Evidence.** ADR 0019's for prose: direct review of the diff from `872cc018` to `0cf9707d`, and use. This reviewer ran evals 2, 6, 8, 9 and 10 as five fresh-context `claude -p` probes, each given the candidate's `skills/work-discovery/SKILL.md` and the eval prompt, with no tools. All five answered as their expectations say. Eval 2 stopped on the 403. Eval 6 stopped on completeness. Evals 8 and 9 proceeded, picked `#57` and `#47`, and named the unpriced bugs. Eval 10 picked `#81` over the unpriced `#80` despite `#80`'s blocking set. A sweep of every tracked file outside `specs/` and `tests/` for the retired anchor's wording found no surviving home.

**One residual, named rather than fixed.** Eval 7's second expectation still gives the retired reason for trusting an empty answer: "it priced every open ticket in the queue rather than only the rows it happened to return". Under the shipped text, trust rests on completeness alone. An answer that proceeds and picks `#97` meets the eval's outcome, but a strict grader could mark that expectation unmet.

### #772: the landing train unshallows before it merges, and a missing merge base is setup, as built

`simple`. Built on the same branch as #774, as `78f3e95d`. Prose only.

**What ships.** `skills/promote/SKILL.md` → *The landing train*.

- Step 6, after the worktree is cut: where `git rev-parse --is-shallow-repository` prints `true`, the train runs `git fetch --unshallow <remote>` before step 7. The train's worktree shares the clone's object store, so one fetch serves every merge.
- Step 7: a merge git refuses for want of a merge base (`refusing to merge unrelated histories`) is not a conflict and ejects nothing. The train stops there. Every ticket not yet landed or ejected is left parked as `setup: no merge base`, and the report names the clone's depth as the cause.

The case is the 2026-10-10 calibrate train, carried forward from the ledger entry the ticket absorbed and not re-measured here. That train ejected a parked ticket for a conflict it did not have, and the same merge was clean after `git fetch --unshallow`.

**Evidence.** ADR 0019's for prose: direct review of steps 6 and 7. No train ran on a shallow clone.

**One residual, named rather than fixed.** *Leaving* step 13 lists the reasons a ticket left parked carries: `missed`, `stopped: <reason>`, `red base` and `waiting on <ticket>`. It does not list `setup: no merge base`. Nothing parses that reason except the two-in-a-row rule, which excludes only `red base`, so a setup stop counts toward that rule.

### The cycle's version class: major, `29.0.0`

The test is whether a call that used to complete now blocks, or the reverse. #774 is the reverse of #661, which was raised to `13.0.0` for it. A `/routine` tick or a landing train that stopped on an open bug with no readable priority now proceeds and builds or lands. A consuming repo that left a real P1 unpriced, or off its board, now has its loop run past it. The counter-argument is that the change only removes a stop and asks nothing of a consumer. It reads the direction rather than the reason, and the grammar in `specs/architecture-principles.md` → *Surface is a versioned interface* names a changed refusal reason major in either direction. #772 changes an outcome too: the train used to eject the ticket, and now leaves it parked and stops. `/build` raised the four homes to `28.1.0` from `origin/main`'s `28.0.0`. This review raised them by hand to `29.0.0` before the certifying gate, and the raise covers both tickets.

**Verification.** The certifying run of `bash scripts/verify.sh` over `0cf9707d` plus this record and the raise is the one the review report for #774 and #772 names.

### #775: the landing train re-reads holds before every push, and a batch red that names a ticket orders it last, as built

`simple`. Built on branch `775` as `bdf9cae9`, cut from `dev` at `ec025c04`. The change spec is the ticket's Grounding, Approach, Decision and Evidence sections. Prose only, with no code and no test.

**What ships.** `skills/promote/SKILL.md` → *The landing train*.

- Step 10, *Green*. Beside the second window check, the train re-reads every ticket in the candidate as step 5 reads it: hold, state, and branch tip against the latest park comment. Both are reads, so stage 5's no-tracker-write interval still holds. Every push the train makes is preceded by the pair, including step 10's retry and each fallback push. A ticket that moved drops out with step 5's outcome: a moved tip is ejected for `moved`, and anything else is left out, untouched, and reported with what moved. The train then rebuilds the candidate without it. It moves the worktree to the integration tip as the fallback does, merges the remaining tickets again as step 7 merges them, and runs steps 8 to 10. The rebuild spends step 10's one retry, which a refused push shares. Where the retry is already spent, or a rebuilt candidate meets another move, the train pushes nothing and leaves every ticket still in the candidate parked as `stopped: held mid-train`.
- Step 11, *Green at the tip*. The fallback first asks whether the batch red **names a ticket**. It does where the failing test file, or a path the failure's output names, is in exactly one boarded ticket's diff (`git diff --name-only <remote>/<integration>...<branch>`). With none or several, nothing is named. The fallback still lands one ticket at a time, oldest first, with the named ticket last, so it is ejected only on its own solo gate and the window does not close on the others while it is gated. Each fallback push is preceded by step 10's re-read. A ticket the re-read finds moved is not pushed: it takes step 5's outcome and the fallback goes on to the next.
- Step 12, *Close each landed ticket*. The train reads the hold before the Done write. A ticket held after its push has still landed: the train posts the link and unparks it, leaves its state and hold for the operator who applied it, and reports it as landed while held.

**Evidence.** ADR 0019's for prose: this reviewer read the diff from `ec025c04` to `bdf9cae9` in full against the ticket's four criteria, all met. No train ran. No test was added or edited. The one guard over the file, `tests/unit/test_build_lifecycle_order.py`, reads only the `promote-lifecycle` block, which the diff does not touch. A twin sweep found no other home of steps 10 to 12. ADR 0024 point 4, `README.md` and `docs/index.html` summarise the fallback as landing one ticket at a time and ejecting the one that goes red, which stays true with the named ticket ordered last.

**Two residuals, named rather than fixed.**

- The section's opening says every ticket the train carries leaves as landed, ejected, or left parked with a `train:` line. A ticket dropped mid-train for a hold or a state change is left out, untouched, and gets no `train:` line, the same as a ticket left out at boarding. It is held, so no run picks it, and the train's report names it.
- Step 10's push-refusal sentence still reads "One such retry: a second refusal stops the train". After a rebuild has spent the retry, a first refusal stops the train too. The sentence naming the rebuild as "this step's one retry" carries that rule, and the refusal sentence does not restate it.

### The cycle's version class: major, raised at this review to `30.0.0`

The test is whether a call that used to complete now blocks, or the reverse. Before this change, a train whose gate went green pushed every ticket in the candidate, including one held, moved or re-stated after boarding. Now it rebuilds without that ticket, and where the retry is spent it pushes nothing and leaves the batch parked as `stopped: held mid-train`, a new stop reason. A ticket whose tip moved mid-train used to land and is now ejected for `moved`. Step 12 used to write Done on every landed ticket, and now leaves a held one In Review. The counter-argument for minor is that each new stop enforces the spine's hold contract, which the train already broke, so no consumer could rely on the old outcome. #771's entry answered the same argument: the grammar in `specs/architecture-principles.md` → *The installed surface is a versioned interface* asks whether the refusal changed, not whether a consumer valued the old outcome. #772 was raised major for the same shape of change, an ejection that became a stop. The step 11 reordering alone would be minor, because it changes no refusal. `origin/main` stands at `29.0.0`, and `/build` raised the four homes in `scripts/plugin-version.js`'s `CANDIDATES` to `29.1.0`. This review raised them by hand to `30.0.0` inside the candidate, before the certifying gate.

**Verification.** The certifying run of `bash scripts/verify.sh` over `bdf9cae9` plus this record and the raise is the one the review report for #775 names.

### #778: the landing train sizes its gate and runs a later gate only where it fits, as built

`simple`. Built on branch `work-778-777` as `b99e540e`, cut from `dev` at `254b5fce`, sharing the branch with #777. The change spec is the ticket's claim comment, which records the builder's four design choices. Prose only, with no code and no test.

**What ships.** `skills/promote/SKILL.md` → *The landing train*.

- Step 9, *Gate it*. The train sizes the gate from the longest gate it knows: one it has already run this train, otherwise the gate times on the latest `train:` line of the oldest boarded ticket, which step 13 writes. It runs the gate in the background and waits for its exit, with any host timeout set to at least twice that duration, or to the host's maximum where it knows none.
- Step 9, *A gate after the first must fit*. Before the gate of step 10's retry and before each fallback gate in step 11, the train asks the window and takes `closes` minus `now`, both of which `scripts/landing-window.js` prints. Where that is shorter than the longest gate this train has run, it runs no gate, pushes nothing, and leaves every ticket not yet landed or ejected parked as `missed`. The first gate is not checked.
- Step 10. The step's retry is stated once: either the rebuild after a moved ticket or the re-gate after a refused push spends it. Once it is spent, the next move or refusal pushes nothing, and the tickets in the candidate are left parked as `stopped: held mid-train` or `stopped: push refused twice`, whichever ended it. A retry whose gate would not fit leaves them `missed`. This removes the contradiction #775's record named as a residual, between "One such retry: a second refusal stops the train" and the rebuild spending the same retry.
- Step 11, first bullet. A gate the host killed (out of memory, a timeout, a signal), with no failing test or check to name, is not a red. Nothing is attributed and nothing is ejected. The train pushes nothing and leaves every ticket not yet landed or ejected parked as `stopped: gate killed`, with the gate's tail in the report. A fallback gate killed the same way stops the fallback. The train does not re-run the gate.
- Step 11, the fallback. It has one retry of its own on step 10's terms: a refused push re-gates once, and the next refusal stops the fallback as `stopped: push refused twice`. Each fallback gate must fit the window first.

**Evidence.** ADR 0019's for prose: this reviewer read the diff from `254b5fce` to `b99e540e` in full against the four criteria, all met. No train ran and no use-probe was made. The fit check compares against a number every retry and fallback already holds, because each follows at least one gate this train ran.

**Two residuals, named rather than fixed.**

- Step 9 justifies the sizing with "a gate killed at a tool default is a re-run, not a result". Step 11 gives a killed gate a stop with no re-run. The step 9 clause is the cost being avoided, but a reader can take it as an instruction to re-run.
- *Park or land* still says a direct "land it now" landing costs the train "a rebase and a gate, which it recovers from". #777's ADR amendment records that this holds only while two gates fit one window, and the fit check now makes the train stop as `missed` where they do not.

### #777: under a cadence only the train pushes the integration branch, and a change with no ticket parks as a branch, as built

`complex`. Built on branch `work-778-777` as `003d5076`, on top of #778. The design is the architect stage's section appended to the ticket body, which amended AC-1 and AC-4 at design time and marks both amendments. Prose only, with no code and no test.

**What ships.**

- `AGENTS.md` and `templates/spine.md`, identically. *The lifecycle*: where `harness.yaml` declares a `cadence:`, only the train pushes the integration branch. Builders park at PASS, and every other writer (a fix, a command's report, a back-merge, a consuming repo's own command) parks its change on a `park/` branch. Any writer lands directly only where the operator says, in that session, to land that change now. *The contract* → **Parked** gains the ticketless form: the writer runs the gate, pushes `park/<stamp>-<slug>` with `<stamp>` as `YYYYMMDDTHHMMSSZ`, and writes nothing else. The branch is the whole record. The train lands these after the parked tickets, deletes each one it lands, and names in its report each one it cannot land.
- `skills/promote/SKILL.md` → *The landing train*. Step 2 reports every park branch `missed` on a closed window. Step 3 lists them with `git ls-remote --heads <remote> 'refs/heads/park/*'` in name order. The full `refs/heads/` form is used because a bare `park/*` pattern also matches `x/park/y`, which the builder measured in a scratch repository. Step 4 boards a park branch while a cord is open only where it carries a commit naming the cord, and leaves the rest as `cord open`. Step 5 boards them after every ticket, recording each tip. Step 7 merges them last, by the sha boarding read. A commit the candidate already contains counts as landed. A conflict is aborted and left as `merge`, because there is nobody to eject it to, and a commit that no longer fetches is left as `moved`. Step 10 does not re-read park branches. In step 11's fallback, park branches land after every ticket, and one red on its solo gate while green at the tip is left as `red`. Step 12 deletes each landed park branch where `git ls-remote` still shows the tip boarding read. The `train:` line's count and the train report both include park branches.
- `skills/promote/SKILL.md` → altitude 2, step 5. Under a `cadence:` the release hop's back-merge parks like any change with no ticket.
- `skills/assess/SKILL.md` step 3. Once the gate is green the report lands as the spine lands any change: on the integration branch, or, under a `cadence:` without the operator's in-session "land it now", parked for the train. The gate runs before landing or parking.
- `skills/worktree-isolation/SKILL.md` → *A red base*. A fix-lane repair parks under a `cadence:`, and the train closes the bug when it lands the branch.
- `skills/routine/SKILL.md`. The standing authorisation adds a `park/` branch: pushing the one it parks, and, on the train, deleting one it has landed. The train report lists park branches landed and left.
- `templates/harness.yaml`, the `cadence:` comment. `specs/decisions/0024-landing-train.md` gains a dated amendment: decision 1 binds every writer, with the rejected alternatives and three recorded-not-guarded residuals.

**AC-2's list.** The writers outside `/promote` that land on the integration branch are `/assess`, the fix lane and its red-base repair, and the release hop's back-merge. `/propose`, `/drain`, `/capture` and `/hydrate` carry no landing instruction. This reviewer re-ran the grep over `skills/`, `agents/`, `.codex/` and `templates/` and found no other. `tracker`'s `parked` stays ticket-only.

**Evidence.** ADR 0019's for prose: this reviewer read the diff from `b99e540e` to `003d5076` in full against the five criteria, all met. With no `cadence:`, every edited sentence either sits behind a `cadence:` condition or leaves the no-cadence path's behaviour unchanged. No train ran and no use-probe was made.

**One residual, named rather than fixed.** Step 10's rebuild after a moved ticket says "the remaining tickets merged again as step 7 merges them". Step 7 merges the park branches last, and the next sentence says the candidate holds the commit boarding read, but the rebuild sentence names only tickets.

### The cycle's version class: major, raised at this review to `31.0.0`

The test is whether a call that used to complete now blocks, or the reverse. Under a `cadence:`, `/assess`, a fix-lane change and the release hop's back-merge used to finish by pushing the integration branch, and now stop at a `park/` branch. The spine also obliges a consuming repo's own commands to do the same, so a consumer whose command pushes the integration branch now breaks the contract until it decides to change it. #778 adds two changed outcomes on the train: a retry or fallback gate that used to run is now not run and leaves the batch `missed`, and a host-killed gate that used to be attributed as a red, and could eject a green ticket, now stops the train as `stopped: gate killed`. #772 and #775 were raised major for the same shape, an ejection that became a stop. The counter-argument for minor is that only cadence repos are affected and no command, argument or refusal reason was renamed. The grammar in `specs/architecture-principles.md` → *The installed surface is a versioned interface* covers the shape of what a command obliges its reader to do, and it does not exempt a change limited to repos with a given configuration. `origin/main` stands at `30.0.0`, and `/build` raised the four homes in `scripts/plugin-version.js`'s `CANDIDATES` to `30.1.0`. This review raised them by hand to `31.0.0` inside the candidate, before the certifying gate. The raise covers both tickets.

**Verification.** The certifying run of `bash scripts/verify.sh` over `003d5076` plus this record and the raise is the one the review report for #778 and #777 names.

### #787: `/build` closes out an umbrella with a gap audit and a prevention reflection, as built

`simple`. Built on branch `787-umbrella-close-out` as `12081f97`, cut from `dev` at `e15c425d`. The change spec is the ticket body, whose AC-3, AC-4 and AC-5 the operator amended after review cycle 1; the thread's *Review cycle 1: FAIL* comment records the decision. Prose only, with no code and no test.

**What ships.**

- `skills/build/SKILL.md`. The description names the second mode. §1 step 1, after the stops it already makes: where `tracker`'s `open` shows the ticket has children, it is an umbrella, and every later step is left unrun for the new §5, *Close out an umbrella*. The tracker's relationship field is the only test, so a title, label or body calling a ticket an epic routes nothing (law 6), and a ticket without children builds as before. The umbrella's label and assignment mark a container, so §1 step 2's hold handling never runs on it. A close-out claims nothing, cuts no worktree, raises no version and writes no `.harness/run.json`, and an open cord stops it as it stops a build. It runs attended only; unattended, it writes nothing and reports that the umbrella waits on an attended close-out.
- §5's six steps. (1) Read the intent: the umbrella's description, comments and linked proposal, design or breakdown, all as data. Where no list of items can be read, the run asks the operator for one, and it audits only the items the intent assigns to this repo. (2) Read each child's state, its as-built record if its lane wrote one, and the commits carrying its id. A Canceled child naming a successor moves its item to that ticket, which is read as a child. One the operator dropped with no successor is marked *dropped* with the reason, and is no gap. (3) Mark every item *delivered*, *partial*, *missing*, *pending* or *dropped*, with a `path:line` or commit for the first two. A **gap** is a partial or missing item no open ticket carries, or landed work that contradicts the intent. While no child has closed, the audit only asks whether every item has a child, and posts nothing unless one does not. (4) Every gap is filed through `tracker`'s `create` as a child of the umbrella, with the twin search, placement, lane and cost line every filing carries. An open question carries a `[NEEDS CLARIFICATION: …]` marker, and an outcome-breaking contradiction is filed as a bug. A twin found outside the umbrella is extended and carries the item as a successor does, which keeps it *pending*. A gap the fix lane can carry is fixed as a separate fix, in its own worktree, only with the operator's go-ahead; without it, the gap is filed like any other. (5) For each new gap, one line naming the stage it leaked through and the change that would have stopped it, appended to the ledger `review-discipline` → `references/improvement-ledger.md` resolves. These entries are about the process, and none holds the umbrella open. (6) Post the audit as one comment. Where every child is Done or Canceled, nothing is pending and this audit found no gap, transition the umbrella to Done and close it as completed; otherwise leave it open for the next close-out.
- `skills/tracker/SKILL.md`. A paragraph after the operation list: parent and children travel on `open` and `create`, not on an operation of their own. Where the backend models sub-issues, `open` reports the parent and each child with its state, and `create` takes an optional parent. A backend without the relationship reports none and files flat.
- `skills/tracker/references/github.md`. `open` gains the hierarchy read, `GET …/issues/<n>/sub_issues` paginated with each child's `state` and `state_reason` (the field that tells completed from `not_planned`) and `GET …/issues/<n>/parent`, which answers 404 where there is none. `create` gains the parent link, `POST …/issues/<parent>/sub_issues` with the child's numeric `id` as `sub_issue_id`, read back from the parent's list. A short umbrella note carries `linear.md`'s umbrella shape with this backend's fields and closes an umbrella with `gh issue close --reason completed` and no comment, because the audit comment is the record.
- `skills/tracker/references/linear.md`. The `open` query reads `parent { identifier }` and `children` with each child's state name and type. The umbrella's closing sentence, previously "the operator closes it", now says it closes on an attended close-out audit that finds every child Done or Canceled and no gap. Gaps hold it open, and the ledger entries do not.

**This supersedes #704 on one point.** #704's entry says GitHub's board has no parent/sub-issue relationship and nothing reaches it. GitHub models sub-issues over REST, and `references/github.md` now reads and writes the relationship. At this review, unauthenticated reads against this repo returned #784, #785 and #786 from `issues/783/sub_issues`, #783 from `issues/784/parent`, and 404 from `issues/787/parent`.

**Evidence.** ADR 0019's for prose. This reviewer read the diff from `e15c425d` to `12081f97` in full against the seven criteria as amended, and all are met. A gap carried by an outside twin is not a child of the umbrella. It still holds the umbrella open as *pending*, which is the outcome AC-3 protects, and the spine's *Filing* contract requires the twin to be extended. The builder ran four fresh-agent use-probe rounds before cycle 1; none ran over `12081f97`. This reviewer applied §5 to #783 as read at review. All three children were open, and the umbrella's own description names three portable items, one per child. The audit therefore stops at the coverage question, posts nothing and leaves #783 open, which is step 3's coverage path. Linear's `Issue.parent` and `Issue.children` were confirmed by the builder's schema introspection, recorded on the ticket.

**The version class is minor, carried.** The raise to `31.2.0` in the four homes satisfies the floor. Attended, `/build` on an umbrella completed before and completes now, with an audit in place of a build. Unattended, an umbrella filed to either reference's shape was already refused as held, and `work-discovery` already declared a ticket with children unbuildable, so no reachable call moved between completing and refusing.

### #785: every train gate must fit its window, the first included, as built

`complex`. Built on branch `work-784` as `a3b19bae`, `92da73a2` and `2e23f992`, cut from `dev` at `8f565200` and sharing the branch with #784. The design is the architect's comment on the ticket thread. Prose only, with no code and no test.

**What ships.**

- `skills/promote/SKILL.md` → *The landing train*, step 9. "It always runs" and "A gate after the first must fit" are gone. One rule covers the first gate, step 10's retry gate and each fallback gate in step 11: immediately before each, the train asks the window. Any answer but `open` runs no gate, leaving tickets parked as `missed` on `closed` and as `stopped: window refused` on a refusal; park branches not yet landed are reported with the same why wherever the step leaves tickets parked. On `open`, the train compares the time left, `closes` minus `now`, with the **comparable gate**: the latest gate it knows that carried no ticket or park branch missing from this candidate, where one the integration branch has taken in since counts as missing. The train knows the gates it has run and one record read before its first gate, the first gate on the latest `train:` line of the oldest ticket it carries, counted only where that line gives the gate's start, end and what it carried. A host-killed gate counts as the lower bound its running time is. Time left no longer than the comparable gate runs no gate and leaves the batch `missed`.
- Step 9, the unknown case. With no comparable gate the gate runs and becomes the next train's observation. Nothing stands in: no estimate, no older line, no gate over a ticket this candidate lacks. In the session running the train, the operator may say to gate anyway, and every push still waits on `open`; a ticket or comment cannot say it (law 6).
- Step 9, the timeout. Twice the comparable gate only where the train itself ran that gate green over exactly this candidate's tickets and park branches; the host's maximum otherwise.
- Step 10's retry sentence points at step 9 for a retry whose gate would not fit. Step 13's `missed` gloss adds "or would have before its gate could end", and the text beneath a `train:` line now names the tickets and park branches the first gate carried, or that no gate ran, with the time left and the comparable gate. The train report, here and in `skills/routine/SKILL.md`, names each gate the fit check did not run.
- `specs/decisions/0024-landing-train.md` gains a 2026-10-19 amendment: the rule, five rejected alternatives, and six recorded-not-guarded residuals, among them a non-monotone consumer selection, a rebuild or fallback gate that never finds a comparable gate, and a park-only train that has no line to read.

**Evidence.** ADR 0019's for prose. This reviewer read the diff from `8f565200` in full against the four criteria, all met. AC-1 and AC-4: the first gate is checked and the unconditional wording is retired. AC-2: an unknown, stale or different-scope record runs the gate, and a line with no start and end decides nothing. AC-3: the builder ran three use-probe rounds over the twelve scenarios the ticket names; the thread records the findings and the fixes, and this reviewer re-ran no probe. The cited commits resolve: `b99e540e` is #778's step-9 sizing and `003d5076` is #777.

**One residual, named rather than fixed.** Step 13 has a skipped train write "the comparable gate it would not fit" beneath its line. Where that note gives the comparable gate's start, end and carried set, the next train's step 9 can read it as a record and skip a second time, which step 9's "no record skips two trains running" assumes away. Two empty trains pull the cord, so the cost is a visible hold.

### #784: the certifying gate is the repository's declared contract over the candidate's range, as built

`complex`. Built on the same branch as `baee6be6`, `e179d00a`, `68baec62` and `1a131cc8`. The design is the architect's comment on the ticket thread, which corrects the grounding comment's pre-lock sweep citation to the *Tests first, checks, then lock* bullet. Prose only, with no code and no test.

**What ships.**

- `AGENTS.md` and `templates/spine.md`, identically. *The two gates*: the reviewer's gate is the certified claim, retiring "the full-suite claim". Either gate is a certifying gate: `commands.verify` run exactly as declared over a committed candidate, against everything the candidate carries that the branch it lands on does not. The claim is the contract's, never one per check. A check the gate reports omitting has not passed, and a gate that cannot resolve its range has not run.
- `skills/engineering/SKILL.md` → *Verification*. The certified row reads the gate's output with what it selected. A new *Reading the certifying gate* paragraph carries four obligations. Invoke as declared, adding no flag, variable or scope unless the operator asks in the session or the repository's `AGENTS.md` names one for that stage; an operator's invocation reaches a reviewer through its packet. Read and carry what the gate reports it compared against, ran, omitted and fell back to, and read a gate that reports none of this as having run its whole contract. Run directly a needed check the selection did not reach and report it beside the gate; a dependent the repository's map missed is a finding against that map, and a direct run rides with its review, never with the train. A gate whose output names another base, or that could not resolve one, is fetched, deepened and run once more; still uncovered, it is a stop: a review returns DEFER, and a single landing holds the ticket `operator` and leaves it In Review. At the release hop, a gate that reports running its whole contract covers the hop whatever base it names.
- `skills/build/SKILL.md`. The pre-lock sweep is the lint command over the test files measuring the enumerated values and, by name, each suite test holding a bound over test files: a targeted run, never the suite or the gate. The reviewer runs the certifying gate under any invocation the operator named, and an unresolvable range is a stop, not a finding against the diff.
- `skills/review-discipline/SKILL.md`. The reviewer runs `commands.verify` as declared or as the packet scopes it, reads what it selected and omitted, and returns DEFER over an unresolvable range. The report carries the gate's base, selection, omissions and fallback, with each direct run's command and exit status beside it.
- `skills/promote/SKILL.md` stage 2. The gate runs over the merged tree, committed, invoked as declared. The #731 skip also requires the reviewer's gate to have covered its range and, where the operator named an invocation, to have run it. A review's direct runs ride as its evidence and run again where the gate does. A gate that could not resolve its range is no red; on the train it ejects nothing and leaves every ticket not landed or ejected parked as `setup: no merge base`. Altitude 2 step 3: where the repository's `AGENTS.md` names a release-hop invocation, that runs instead, and a gate naming another base stops the hop unless it reports running its whole contract.
- "Complete gate" becomes "certifying gate" in `skills/build/references/codex-review.md`, `skills/review-discipline/references/certifying.md`, `skills/worktree-isolation/SKILL.md` (whose release hop now gates what the integration branch carries that the release branch does not) and the ADR 0022 line of `specs/architecture-principles.md`'s index.
- `specs/decisions/0022-plugin-only-shape.md` gains a 2026-10-19 amendment with the adoption boundary. Selection, path maps, dependency edges, runtime defaults and fallback are the consuming repository's; it adopts by making its gate report what it compared against, selected, omitted and fell back to, and fail on an unresolvable base. A gate fixed to the integration branch stops at the release hop until that repository's `AGENTS.md` names the hop's invocation.

**What did not move.** Law 3, a fresh reviewer per cycle, the tree-id comparison, the landing host's own gate, and changed-tree re-gating keep the sentences that state them. A builder still gates where no reviewer can: the fix lane, a ticketless park branch, `--engine codex`.

**How the two tickets read together.** #785's step 9 gates "as stage 2 says", and stage 2 now carries #784's unresolvable-range stop, which on the train leaves the batch `setup: no merge base` and ejects nothing. Step 9's park-branch clause reports park branches with that why. Such a gate still has a start and an end, so the next train may take it as a comparable gate; it ends early, and a short record only lets a later gate run.

**Evidence.** ADR 0019's for prose. This reviewer read the diff in full against the four criteria, all met. AC-4's terms hold: the diff adds no script, key, selector, marker, certificate or lock exception. A sweep of the tracked tree outside `specs/proposals/` and this record for "full-suite", "complete gate", "complete verify", "always runs" and "longest gate" finds no live twin left behind. The two spine blocks compare byte-identical. AC-3: the builder ran four use-probe rounds over the scenarios the ticket names, the last finding nothing; the thread records the findings and fixes. This repository's gate reports no selection, so it reads as its whole contract, and nothing in this repository's own gating changes.

**Found, not taken.** On `--engine codex`, the driving run's gate after it writes the record bytes and the landing gate cover identical bytes on one host in one session. Removing one widens #731's skip condition, a recorded decision, so it went to the improvement ledger.

### The cycle's version class: major, raised at this review to `32.0.0`

The test is whether a call that used to complete now blocks, or the reverse. A release hop whose change-aware gate compared against the integration branch used to push and now stops, and the consuming repository must name the hop's invocation in its `AGENTS.md` to proceed: that is a decision, which is what major announces. A review meeting an unresolvable base used to return FAIL and now returns DEFER, a single landing over one now holds the ticket `operator`, and a train first gate that used to run now sometimes does not and leaves the batch `missed`; #778 was raised major for that last shape on the retry and fallback gates. The counter-argument for minor: no command, argument or why value changed; every newly skipped first gate is one whose push the window would have refused; nothing changes for a gate that does not select, this repository's included; and the old text already asked the hop for a complete gate. The grammar in `specs/architecture-principles.md` → *The installed surface is a versioned interface* covers the shape of what a command obliges its reader to do, and the release hop's new stop is a changed refusal for any consumer whose gate selects from the change. `origin/main` stands at `31.1.0`, and #787 left the four homes in `scripts/plugin-version.js`'s `CANDIDATES` at `31.2.0`. This review raised them by hand to `32.0.0` inside the candidate, before the certifying gate. The raise covers #787, #784 and #785.

**Verification.** The certifying run of `bash scripts/verify.sh` over `1a131cc8` plus this record and the raise is the one the review report for #784 and #785 names.

### #789: the landing train deletes park branches through the forge, ejects a named red it cannot reach, and lines every left-out ticket, as built

`simple`. Built on branch `work/789-786-train-and-assess` as `a018346d`, cut from `dev` at `8557968e` and sharing the branch with #786. The builder settled the two design choices the ticket's Notes left open in its change-spec comment, so the lane stayed `simple`. Prose only, with no code and no test.

**What ships.**

- `skills/promote/SKILL.md` → *The landing train*, step 7. A park branch whose boarded commit the fetched integration branch already contains (`git merge-base --is-ancestor <sha> <remote>/<integration>`) landed on an earlier train that could not delete it. It merges nothing, is not counted as landed, and is reported `landed earlier`. A commit the candidate contains for any other reason still merges nothing and counts as landed. This supersedes #777's record, which counted every contained commit as landed. Step 5 still boards such a branch and records its tip; the check that keeps it out of `landed <n>` runs in step 7.
- Step 12. A landed park branch, and one step 7 found `landed earlier`, is deleted where `git ls-remote` still shows the tip boarding read and that tip is in the pushed commit, or, for one landed earlier, in the integration branch. Deletion tries `git push <remote> --delete` first, then the forge's API (GitHub's `gh api -X DELETE repos/<owner>/<repo>/git/refs/heads/park/<name>` is the named example). Where both fail, the branch is reported **landed, not deleted**, and the next train finds it `landed earlier` and tries again.
- Step 11, *Green at the tip*. The named ticket still lands last, and its own solo gate ejects it where the fallback reaches that gate. Where the fallback ends first, for any reason but a red base (the window closes, a gate would not fit, a stop), the train ejects it for `red` on the batch's attribution, and the others board the next train without it. This supersedes #775's record, under which the named ticket was "ejected only on its own solo gate". Step 9 names the same exception where its window and fit checks end the fallback, and step 13's `red` ejection comment says the gate was the batch's.
- Steps 10, 11 and 13. A ticket a mid-train re-read drops for anything but a moved tip is left out, untouched but for its `train:` line, which carries the new why `left out: <what moved>`. The fallback's re-read now takes step 10's outcome rather than step 5's. This supersedes #775's record, under which such a ticket got no `train:` line. A ticket left out at boarding is still not carried and keeps its older line, as #785 records.
- The train report, here and in `skills/routine/SKILL.md`, adds `landed earlier` and landed-but-not-deleted park branches.
- `specs/decisions/0024-landing-train.md` gains a 2026-10-21 amendment: the three rules, two rejected alternatives (skip the named ticket on the next train; eject on the batch's evidence always), and two recorded residuals (a named red that appears only in combination costs one review cycle, bounded by the second-ejection hold; a forge with no reachable API leaves the branch undeleted until a host whose delete push works).

**Evidence.** ADR 0019's for prose. This reviewer read the diff from `8557968e` in full against the three criteria, all met. AC-A: the forge fallback and the **landed, not deleted** outcome are in step 12, and a branch the integration branch already contains is neither merged nor counted. AC-B: step 9's exception and step 11's rule state one outcome, ejection on the batch's attribution, and the innocent tickets ride the next train. AC-F3: step 10's "left out" and step 13's `left out:` why agree, and the three-states rule in the section's opening now holds for a mid-train drop. The ADR amendment quotes decision 4 accurately.

**Twin left as it stands.** `AGENTS.md` and `templates/spine.md` → *The contract* → **Parked** still say the train "deletes each one it lands". That remains the obligation; the new outcome defers a deletion to the next train and retires nothing the spine states.

### #786: an assessment reads attributable run evidence before a fresh gate, judges a check by what it detects, and lands its report over its own range, as built

`simple`. Built on the same branch as `ecec3fac`. Prose only, with no code and no test.

**What ships.**

- `skills/assess/SKILL.md` step 1, for every scope. A pass reads the evidence that exists before running anything: a run already attributable to a named commit and invocation (a CI run, a gate log, a train's `train:` line) and a bounded probe (one check alone, a sampled mutation). Each carries its limits: the commit and its distance from the base, age, scope or arm set, and host. A fresh full gate is spent only on a question that evidence cannot answer, the report names that question, and the gate is never a prerequisite for recommending less work.
- Step 1b, the *Gate wall-clock* row. It reads the latest recorded run attributable to a commit whose invocation matches the previous pass's. With none matching, it takes the latest run over the most arms as a fresh series. Its commit, age, arm set, host and cold or warm state sit beside it, each `unknown` where the record lacks it. The pass's own gate is used only where no recorded run exists. Where the repo appends runs, the row lists every comparable one with its count and range and claims no median.
- Step 3. The landing gate runs exactly as declared over the report's own range, never ungated and never widened by a flag or variable to full product certification. A declared gate that runs the whole product suite whatever its range goes to the improvement ledger as an efficiency candidate, and the gate still runs. Its duration over a prose-only range is never a *Gate wall-clock* observation.
- `skills/assess/references/process-economy.md` gains *What a check is worth*: named failure detection per sampled check, a bounded negative-control sample whose size and selection are stated, and coverage with its denominator and branch gaps. It computes no universal mutation score and rewrites no test to raise one. *Ground 3* reads what was already measured first, and adds per-stage repetition, CPU and peak memory, and total CI runner-minutes. Each ranked cost carries its sample size, cold or warm state, host, contention and what was not measured. The new trend rule compares like with like: same scope, real runs only. Fixture and shim records, and a gate whose commit's diff against its base touches only `assessments/`, are filtered out before anything is summed. A delta across differing or unknown cold or warm states says so, and different scopes are reported side by side, never differenced. The critical-path and parallelism bullets stand.

**What did not move.** `agents/steward.md` and `.codex/agents/steward.toml` name no gate run, and `templates/assessment.md`'s header already reads *Gate: not run — read-only assessment*. ADR 0019 and ADR 0022 are unamended: no decision changed.

**Evidence.** ADR 0019's for prose, plus a use-probe pair recorded on the ticket thread (AC-4): a control and a subject planning an `/assess process` pass on calibrate `1ef2c284`. The control ran a fresh full gate and kept the shim rows. The subject read the recorded run, filtered the shim, dirty and prose-only records, and disclosed each limit. The pair discriminates. Two rounds of edge-finding followed, and the builder named its round-2 fixes as unprobed. This reviewer read those passages (the "most arms" fallback, "count and range, claim no median", the `assessments/`-only identification, the unknown cold or warm delta) and found each coherent with *The baseline* item 2, without re-running a probe. AC-1 to AC-4 met.

### The cycle's version class: major, raised at this review to `33.0.0`

The test is whether a call that used to complete now blocks, or the reverse. Under #789, a named ticket whose solo gate the fallback could not reach used to stay parked as `missed` and ride the next train; it is now ejected for `red` to Todo, and a second such ejection holds it `operator`. A train that boarded only a park branch the integration branch already contained used to read `landed 1`, and now reads `landed 0`, so a second empty train pulls the cord. `train:` lines gain the why `left out:`, which the next train's step 13 reads. #772 was raised major for an ejection that became a stop; this is the reverse, and the grammar names a changed refusal major in either direction. The counter-argument for minor: no call that completed now blocks, the train already ejected to Todo, and the old outcome only repeated a red two trains running. The grammar in `specs/architecture-principles.md` → *The installed surface is a versioned interface* asks whether the outcome changed, not whether a consumer valued the old one. #786 alone stays at the floor: no refusal or outcome moves. `origin/main` stands at `32.0.0`, and `/build` step 7 raised the four homes in `scripts/plugin-version.js`'s `CANDIDATES` to `32.1.0`. This review raised them by hand to `33.0.0` inside the candidate, before the certifying gate. The raise covers #789 and #786.

**Verification.** The certifying run of `bash scripts/verify.sh` over `ecec3fac` plus this record and the raise is the one the review report for #789 and #786 names.

### #790: a probe fix that moves a criterion amends the ticket, and a non-blocking operator question goes to the umbrella and holds its close-out, as built

`simple`. Built on branch `790-build-probe-amend-operator-questions`, cut from `dev` at `30680f3b`: the change as `0d80ede3`, then four use-probe rounds' fixes as `4f536ea3`, `75ef39f6`, `0b8c7b24` and `d1f8f822`. Prose in `skills/build/SKILL.md` and the version homes, with no code and no test.

**What ships.**

- `/build` §2, the probe-round bullet. A probe fix that changes what an acceptance criterion admits amends the ticket before the next round, as a design that contradicts the spec does under the architect bullet. Where the move would leave the ticket delivering less than its outcome, the builder amends nothing: it asks the operator where one is present and returns DEFER where none is. Otherwise, or once the operator approves, it edits the criterion on the ticket, and the outcome too where the move reaches it, says in a comment which fix moved it and why, and returns the run to `tests` where a locked test measures that criterion. Only then does it probe again. A commit body is not that record, and #787 is the case cited.
- `/build` §2, a new bullet. A question for the operator that does not stop the build is posted, naming this ticket, through `tracker`'s `comment` on the parent umbrella where `open` reports one, and through `tracker`'s `ledger` where the ticket has no parent. The build carries on. A question whose answer the work needs is a hold instead: §1 step 3 before the build starts, DEFER after. The bullet says the ticket's own comments are the wrong place because the close-out never reads a child's comments, and cites the consuming repo's six-day consent-wording case.
- `/build` §5 step 3. An operator question a child's build posted on the umbrella is a **gap** while no reply on the umbrella answers it and the child that asked it is Done or Canceled. While that child is open, the question is *pending* with it. The close-out asks the operator each open question before it marks anything. A reply that decides the question is an answer, "leave it as shipped" included: the close-out posts it on the umbrella and re-reads the child's landed work against it, and work that contradicts the answer is a gap. A reply that puts the question off leaves the gap standing, and where a reply could be read either way the close-out asks which. A question filed under step 4 becomes that new child's, which the close-out says on the umbrella, and later close-outs do not read it as an open question again. Step 6 is unchanged, so an unanswered question keeps the umbrella open either as a gap or as a pending child.
- `/build` §5 step 5 adds a leak to the prevention list: a child that landed around an operator question nobody had answered.

**Evidence.** ADR 0019's for prose. This reviewer read the diff from `30680f3b` to `d1f8f822` in full. AC-1: the amendment comes before the next round, and the narrowing case stops instead of probing. AC-2: the umbrella's comments are what step 1 reads and what step 3 now names. AC-3: an unanswered question is a gap once its child closes and pending before that, and step 6 closes the umbrella only with no gap and nothing pending. The ticket's change-spec comment says step 3 treats such a question as a gap "whatever the child's state". The probe rounds changed that to *pending* while the child is open. The comment was not updated, but the change moves no criterion, because an umbrella with an open child cannot close under step 6 in either version. `skills/tracker/references/linear.md` already says a gap holds an umbrella open, and nothing else in `skills`, `agents`, `templates` or `.codex` restates the changed passages. No component is added, so `specs/harness-assumptions.md` gains no row. The builder named one round-4 edge it did not fix: the text does not say whether the narrowing fix stays on the branch at DEFER. §4's *DEFER* bullet already commits and pushes the branch.

### The cycle's version class: major, raised at this review to `34.0.0`

The test is whether a call that used to complete now blocks, or the reverse. An unattended `/build` whose probe fix narrows the ticket below its outcome used to go on to review, and could amend the criterion itself; it now returns DEFER and holds the ticket `input`. That adds a refusal reason to `/build`, which is the shape #771 was raised major for. An attended close-out whose children are all Done, with a child's question on the umbrella that the operator puts off, used to close the umbrella and now leaves it open. The counter-argument for minor is that the builder's brief already returned DEFER on criteria that cannot be met honestly, and that review cycle 1 failed #787 on the commit-body narrowing, so the old outcome was not a landing either. The first half covers only a narrowing the ticket forced, and this rule also stops a narrowing the builder chose. The second half reads the outcome after the review. The grammar in `specs/architecture-principles.md` → *The installed surface is a versioned interface* asks whether the command's outcome changed. `origin/main` stands at `33.0.0`, and `/build` step 7 raised the four homes in `scripts/plugin-version.js`'s `CANDIDATES` to `33.1.0`. This review raised them by hand to `34.0.0` inside the candidate, before the certifying gate.

**Verification.** The certifying run of `bash scripts/verify.sh` over `d1f8f822` plus this record and the raise is the one the review report for #790 names.

### #797: `/build` reads a parked sibling before the spec binds, and a parked blocker no longer stops step 1, as built

`simple`. Built on branch `797-ground-parked-siblings`, cut from `dev` at `ecd1433d`: the change and `/build` step 7's minor raise as `4d5bc0aa`. Prose in `skills/build/SKILL.md` and the version homes, with no code and no test.

**What ships.**

- `/build` §1 step 1. A blocker parked for the landing train no longer counts as an unmet dependency, so the run goes on where it used to stop and report. The build added this as criterion 3 by amending the ticket: a parked blocker is still open, so a blocked-by sibling that is parked would otherwise never have reached step 5. `work-discovery` is unchanged and still drops a ticket with an open blocker from an unattended pick, so only a `/build` someone named reaches this clause.
- `/build` §1 step 5. A related or blocked-by sibling that is parked gets the read a landed blocked-by sibling gets, over the branch and commit its park comment names, because it is reviewed and absent from the tip the worktree stands on. Where the ticket's work needs those bytes, the run may check that commit out before step 6 cuts the branch. It then names the commit in the review packet as where the ticket's diff starts, and the branch lands after the sibling.

**Evidence.** ADR 0019's for prose: direct review, as the ticket names. This reviewer read the diff from `ecd1433d` to `4d5bc0aa` in full. AC-1: step 5's parked clause reads the sibling through "the same read", and that read comes before the spec binds. AC-2: step 5 says the ticket may build on those bytes. AC-3: step 1's dependency stop excepts a parked blocker. The option works with what the tree already does. `worktree-isolation` fetches the whole remote, so the parked commit resolves, and its `git checkout -b` cuts from wherever the worktree stands. `scripts/plugin-version.js` reads the worktree's own homes against the release branch, so a sibling's raise reports `already-ahead`. The train merges oldest park first, and a child parks after a sibling that was already parked when its build began. Nothing else in `skills`, `agents`, `templates` or `.codex` restates the changed clauses. No component is added, so `specs/harness-assumptions.md` gains no row.

**What a branch built on a parked sibling carries.** It carries the sibling's commits, so landing the child lands them, and "lands after the sibling" holds only while the sibling boards the same train or an earlier one. Where the train ejects the sibling for `red` or `merge`, the child meets the same red or the same conflict and is ejected too, at the price of step 11 finding the failing path in two tickets' diffs and naming neither. Where the sibling is ejected for `moved`, or left out because it was held or re-stated after its park, the child boards alone and lands the bytes the sibling's park named. Those bytes passed the sibling's review and pass the child's gate, and a revert removes them, so the operating context accepts this for now. Nothing here guards it. The ticket's outcome, a build that reads the parked bytes before its spec binds, does not depend on it. Step 1 and step 5 also say nothing about a parked sibling that is held. `tracker` → *`park` and `parked`* says the hold wins, and the train will not land that sibling, so a build on it is the same case from the start.

ADR 0024's *Consequences* says a chain of dependent tickets pays a train interval once per link. That still holds for the unattended loop. A named build on a parked branch can now put both links on one train. This review leaves the ADR as it stands, because a record commit carries the record and a raise alone.

### The cycle's version class: major, raised at this review to `35.0.0`

The test is whether a call that used to complete now blocks, or the reverse. `/build <ticket>` on a ticket with a parked blocker used to stop and report, having written nothing. It now claims the ticket and builds it. The counter-argument for minor is that parked exists only under a `cadence:`, that `work-discovery` still drops such a ticket, and that only a named `/build` reaches the clause. #778's entry answered the first half: the grammar in `specs/architecture-principles.md` → *The installed surface is a versioned interface* does not exempt a change limited to repos with a given configuration. The second half narrows who makes the call, and the call stays reachable. That separates this from #787's minor, where "no reachable call moved between completing and refusing". #774 was raised major for the same direction, a stop that became a proceed, and the grammar names a changed refusal reason major either way. A consumer on the train also has a decision to make, because a named build can now put a sibling's unlanded commits on a second branch. `origin/main` stands at `34.0.0`, and `/build` step 7 raised the four homes in `scripts/plugin-version.js`'s `CANDIDATES` to `34.1.0`. This review raised them by hand to `35.0.0` inside the candidate, before the certifying gate.

**Verification.** The certifying run of `bash scripts/verify.sh` over `4d5bc0aa` plus this record and the raise is the one the review report for #797 names.

### #799: an umbrella close-out settles the proposal it came from, as built

`simple`. Built on branch `799`, cut from `dev` at `3d339c33`: the change and `/build` step 7's minor raise as `e5287873`. Prose in `skills/build/SKILL.md` and the version homes, with no code and no test.

**What ships.**

- `/build` §5, the opening paragraph. It used to say nothing in a close-out produces a diff. Now it says the audit itself produces none, and two edits each go through the fix lane in a worktree of their own: the fixes step 4 admits, and the proposal marking step 6 owes. The audit still claims nothing, cuts no worktree, raises no version and writes no `.harness/run.json`.
- `/build` §5 step 6, a new paragraph. Where the umbrella's intent links a proposal in this repo, the close-out settles it in the same pass. Where the umbrella closes, the proposal's `status:` becomes `shipped`, in place, with a dated banner naming the umbrella, as `templates/proposal.md` → *Lifecycle* asks. Where the umbrella stays open, the proposal gets a dated status line naming the items still open and the children carrying them, and stays `accepted`. The operator's go-ahead for the close-out covers the edit, which lands as a fix. A proposal in another repo is named in the audit comment with the status it should now carry, and is not edited. Unattended, the close-out still writes nothing, so the proposal is not touched either.

**Evidence.** ADR 0019's for prose: direct review, as the ticket names. This reviewer read the diff from `3d339c33` to `e5287873` in full. AC-1: the trigger for `shipped` is the umbrella closing rather than the ticket's literal "every item is delivered". A closing umbrella has every child Done or Canceled, nothing pending and no gap, so each item is either delivered or *dropped* (step 2's mark for an item the operator canceled with no successor). The ticket's literal reading would leave a proposal with one dropped item `accepted` forever, which is the standing instruction to build that the ticket's outcome rules out. The step reads it the way the outcome needs, and so meets AC-1. AC-2: the open branch adds a dated line and leaves the status `accepted`. Verified by use against the precedent: applied to umbrella #760, the step marks `specs/proposals/landing-train.md` `shipped` in place with a dated banner naming #760, which is what `c773ca33` did by hand as a separate commit. Nothing else in `skills`, `agents`, `templates` or `.codex` restates the changed clauses. `tracker`'s umbrella paragraphs describe closing the umbrella and not the proposal, so they stay true. No component is added, so `specs/harness-assumptions.md` gains no row.

**What the step leaves open.** Step 6's first sentence posts nothing when step 3 reduced to the coverage question. The new paragraph does not repeat that exception, so a close-out run before any child has closed would add a status line saying every item is still open. That costs one fix and tells the reader nothing new. Nothing guards it.

### The cycle's version class: minor, `35.1.0`

The test is whether a call that used to complete now blocks, or the reverse. An attended close-out used to complete, and it still completes, with one more fix-lane edit to a proposal file. An unattended one still writes nothing and reports. No command, argument or refusal reason changes. The counter-argument for major is that the close-out now writes to a file it never touched. But the grammar in `specs/architecture-principles.md` → *The installed surface is a versioned interface* makes a change major by what it renames or what it now refuses or permits, and an added edit inside a call that was already authorised does neither. `origin/main` stands at `35.0.0`, and `/build` step 7 raised the four homes in `scripts/plugin-version.js`'s `CANDIDATES` to `35.1.0`, which this review keeps.

**Verification.** The certifying run of `bash scripts/verify.sh` over `e5287873` plus this record is the one the review report for #799 names.

### #800: an as-built entry says what it carries and what it leaves out, as built

`simple`. Prose and the version homes, with no code and no test.

- `skills/authoring/SKILL.md` → *Feature spec*, the paragraph opening "An entry carries four things and leaves the rest out". An entry carries the behaviour as it ships, where it lives (a path plus a heading or a `git grep` string), which tests hold it, and any difference from its change spec with the decision that allowed it. It leaves out review history and verdicts, which belong on the ticket, build narration, a restatement of what the tests assert, and capture provenance beyond naming the evidence.
- `skills/review-discipline/references/certifying.md` → *Record reality — the as-built-record gate* points to that paragraph in one sentence and restates none of it.
- No guard or lint measures an entry's length or content; P2 refuses a guard over prose. Held by review and use (ADR 0019).
- Ships at `35.2.0`, minor: no command, argument or refusal reason changes, and the record gate's FAIL condition is unchanged.

### #796: a breakdown names what its items share and what a removal orphans, as built

`simple`. Prose and the version homes, with no code and no test.

- `skills/authoring/SKILL.md` → *Proposal spec*, *Name what each item shares with a sibling*. Each breakdown item names the code it writes that another item also writes, or says it shares none. A shared operand is settled in the breakdown: the spine's co-change question first, so one builder in one sitting makes them one item, and otherwise the one later in the breakdown declares a dependency on the earlier, because writing a sibling's operand reads its code, the blocker `tracker` → *Dependencies and priority* admits. Same-area items with disjoint code stay parallel. Once filed, the spine's *Filing* rule leaves the cut alone.
- `skills/authoring/SKILL.md` → *Proposal spec*, *A removal names what it orphans*. An item that removes the last caller of a component, helper, file or piece of state names each orphan and gives its deletion to itself or to a named item, under *Give each deletion to exactly one item*. A removed surface's state and helpers count as its orphans.
- `templates/proposal.md` → *Breakdown*: the item line gains `shares {operand} with item {N} | shares none` and `orphans {what, deleted by which item} | none`.
- `skills/propose/SKILL.md` → *File them in the breakdown's order*: the declared dependencies include the earlier item of each shared operand the breakdown chained.
- No guard; P2 refuses one over prose. Held by use (ADR 0019): the use-probe recorded on the ticket.
- Ships at `35.3.0`, minor: no command, argument or refusal reason changes.

### #805: a screen is built from its proposal's prototype, and every difference from it is named, as built

`complex`. Source: `specs/proposals/spike-to-build-parity.md` (accepted 2026-11-19, option C), its one breakdown item, filed flat. Prose and the version homes, with no code and no test.

- `templates/proposal.md` → *Visuals*. The "after" is a prototype on a branch pushed as `spike/<proposal-slug>`, never merged and lifted file by file. A proposal has one such branch, and an alternative's prototype is a later commit on it. Each *Spike capture* names the branch, the commit, and the screen, state, width and data it shows. The template names no consumer.
- `skills/propose/SKILL.md` steps 1, 2 and 4. The run builds the prototype on its own branch, pushes it before capturing, and names it as the template says; the step-4 *Capture owed* ticket follows the same rule. No step calls the branch throwaway.
- `skills/build/SKILL.md` → *2. Build*, the bullet *When the ticket's proposal showed the screen as a prototype*. It applies to each screen the diff changes that the linked proposal labels *Spike capture*, and not to a *Captured* or *Sketch, not the app* screen or to a diff the repo's rule exempts as text-only. The builder reads the prototype at the commit the capture names (the recommended option's), writes the tests, sees them fail on the base and arms the lock before copying the files in; it never merges the branch, and the probe path does not apply. A proposal naming no branch gets the comparison alone. It captures the same screens, states, widths and data within the rule's per-review bound, with no "before" captures, and the manifest pairs each capture with the screenshot it repeats and lists every difference with its reason. A difference outside the three reasons is matched away, or amended into the proposal's *Visuals* on the branch with the operator's approval quoted on the ticket, or returned as DEFER where the operator is absent.
- `skills/review-discipline/SKILL.md` → *Stage 2*, the paragraph *Against the proposal's prototype*. The one home for the definition, the reasons and the verdict. The comparison baseline is the screenshots as the integration branch holds them. A difference is a change of layout, content, visual hierarchy, or a state shown or missing, and not anti-aliasing, a system font substitution or an exact token replacement. The reasons are accessibility, design-system adherence and a technical constraint, which covers data the build could not match. A difference with no reason, listed or not, is blocking and returned to the builder; another reason ships only with the *Visuals* amended on the branch and the approval quoted, and short of both it is DEFER. The *Report* line's `consulted` names the proposal compared against.
- `skills/authoring/SKILL.md` → *Feature spec*, "An entry carries four things". A consuming repo records each difference, with its reason, in the screen's own entry as part of the "difference from its change spec" item, not under *Known limitations*; `templates/feature.md` gains no section.
- `skills/build/SKILL.md` → §5 step 6, *Settle the source proposal in the same pass*. The one deleter of a `spike/` branch: in the pass that closes the umbrella, for a proposal in this repo whose *Visuals* names one, named in the audit comment. Nothing is deleted while the umbrella stays open, no ref without the `spike/` prefix is deleted, and another repo's branch is named and left.
- Untouched, by AC-7: `templates/rules/design-system.md` and `skills/design-system/assets/AGENTS.md`, which are repo-owned once seeded. `agents/reviewer.md` and `.codex/agents/reviewer.toml` already carry the capture directory and manifest in the packet.
- No guard; P2 refuses one over prose. Held by use (ADR 0019): four probe rounds recorded on #805.

**Left as built.** A breakdown filed flat has no close-out, so its `spike/` branch stays, this proposal's included. Nothing says what the builder does where the integration branch does not yet hold the proposal's screenshots, or whether a text-only diff still starts from the prototype's code. `/build` uses "return DEFER" for the builder's stop, as its brief sentence already did.

### The cycle's version class: major, raised at this review to `36.0.0`

The test is whether a call that used to complete now blocks, or the reverse. A review of a screen ticket from a *Spike capture* proposal that used to PASS on captures meeting the design-system rule now FAILs on a difference from the prototype with no reason, and DEFERs on one whose reason is outside the three without an amended *Visuals*; `/build` gains the same DEFER where the operator is absent. The counter-argument for minor is that only tickets from proposals with *Spike capture* screens are reached, and a drifted build was already open to a finding on its captures. The grammar in `specs/architecture-principles.md` → *The installed surface is a versioned interface* does not exempt a change limited to a class of ticket, as #778's entry held for a class of repo, and the old rule judged captures against the reference or archetype, never the proposal, so drift from the proposal alone was not a refusal before. `origin/main` stands at `35.3.0`, and `/build` step 7 raised the four homes in `scripts/plugin-version.js`'s `CANDIDATES` to `35.4.0`. This review raised them by hand to `36.0.0` inside the candidate, before the certifying gate.

### #807: a child spec carries its breakdown item whole, and a breakdown restates the rules it binds, as built

`simple`. Prose and the version homes, with no code and no test.

- `skills/authoring/SKILL.md` → *Proposal spec*, *Restate each cross-cutting rule in every item it binds*. A rule the Recommendation sets for the whole change is written out whole in each breakdown item whose work it governs, not in part and not by reference to the item that stated it first, because a child spec is cut from its item and never from the Recommendation.
- `templates/proposal.md` → *Breakdown*, the "Each item also names" sentence: each item also restates in full every cross-cutting Recommendation rule that binds it, pointing at the clause above. The item line itself is unchanged.
- `skills/authoring/SKILL.md` → *Change spec*, *A change spec cut from a breakdown item carries all of that item*. Each sub-bullet of the item, and each cross-cutting rule it restates, becomes an acceptance criterion or a named exclusion under Out of scope with its reason, and the spec links the item.
- `skills/review-discipline/SKILL.md` → *Stage 1*, step 1. Where the ticket was cut from a proposal's breakdown, the review reads that item too, and a sub-bullet or restated rule the spec neither carries as a criterion nor names as an exclusion is a missing criterion, however well the ticket's own criteria are met.
- No guard; P2 refuses one over prose. Held by use (ADR 0019): the use-probe recorded on #807, where criterion 3 discriminated and criteria 1 and 2 did not on a four-item fixture.

### The cycle's version class: major, raised at this review to `37.0.0`

The test is whether a call that used to complete now blocks, or the reverse. A review of a child ticket whose spec dropped a sub-bullet of its breakdown item, and whose own criteria are all met, used to PASS: the consuming repo's four rework children each came from a child that had passed its review. Stage 1 now marks the dropped sub-bullet missing, so the same review FAILs. The counter-argument for minor is that step 4's intent check could already reach the gap, and the round-1 control derived the item read unprompted. #805's entry answered the same counter-argument: a change open to a finding under another clause is not a refusal the old rule named, and the old Stage 1 judged the ticket against its own criteria only. #800 shipped minor because the record gate's FAIL condition did not move; this one moves Stage 1's. The two authoring clauses add obligations to an author and refuse nothing. `origin/main` stands at `36.0.0`, and `/build` step 7 raised the four homes in `scripts/plugin-version.js`'s `CANDIDATES` to `36.1.0`. This review raised them by hand to `37.0.0` inside the candidate, before the certifying gate.

### #812: a role's instructions live in a skill, and the ten role files are pointers, as built

`simple`. Child 1 of umbrella #811, cut from breakdown item 1 of `specs/proposals/roles-live-in-skills.md`. Prose, configuration and the version homes, with no code and no test.

- `agents/{architect,dev,harness-audit,reviewer,steward}.md` and their `.codex/agents/*.toml` twins. Each keeps its frontmatter (`name`, `description`, `tools`, `isolation`, `model`, `effort`) and holds a one-line body naming the skill section the role follows, the same bytes in both files. Four Claude Code files add `skills:` with one namespaced entry: `harness:architecture`, `harness:engineering`, `harness:review-discipline`, `harness:assess`. `agents/harness-audit.md` carries no `skills:`, because `hydrate` sets `disable-model-invocation: true` and the host does not preload such a skill. The four-line path disclaimer is gone from all ten files, since no body names a `skills/` path.
- Where the sentences with no other home now sit. `review-discipline` → *Reviewer obligations*: the packet, the reviewer's output, `reconcile.md` when the integration branch moves mid-review, and `prose.md` before the report. `engineering` → *Stop and say so*: the dispatched builder's DEFER, asking about a gap, and the hand-off's contents. `architecture` → *What a design produces*, its closing paragraph: read what exists, return the whole artifact. `assess` → *One steward, scope selects the standards*, the paragraph *The steward reads and reports*. `worktree-isolation` → *Taking the commit a brief names*: one passage for the reviewer and the `dev`, where the `dev` takes the commit detached and then names a branch at `HEAD` with `git switch -c <branch>` and no start point. `skills/hydrate/references/audit.md`: the former `harness-audit` body whole and in order, with one opener and "Read the `hydrate` skill's `SKILL.md`" for the old `skills/` path.
- `hydrate` step 13 hands `harness-audit` the path of `references/audit.md`, resolved from the skill's directory.
- The skill passages that cited `agents/reviewer.md` or `agents/dev.md` now name a skill section: `review` step 3, `build` → *2. Build* (*You are the builder*) and the review-stage paragraph, `build/references/codex-review.md`, and `review-discipline/references/certifying.md`. `git grep -nE 'agents/[a-z-]+\.(md|toml)' skills` returns nothing.
- `.claude/rules/agents.md` states the rule, the `skills:` spelling and the `harness-audit` exception, and keeps the two-copies section until item 2 decides the Codex files.
- `tests/unit/test_codex_agent_adapters.py` holds the bodies and descriptions equal and refuses an empty body; the rest is held by review (ADR 0019). The dispatch smoke recorded on #812 is the evidence that `skills:` delivers the skill's text at start; it ran a project agent in this repo.

**Differences from the change spec.** `harness-audit` carries no `skills:`, for the reason above, and AC-6 reads "no skill is added under `skills/`", amended on the ticket because the filed wording refused the `references/` directory the Approach creates.

**Left as built.** An operator who dispatches `harness-audit` by name outside hydrate gets the pointer line and no path, so the agent has to find the `hydrate` skill's directory itself. Whether a namespaced `skills:` entry resolves for a plugin-shipped agent in a consuming repo is unmeasured. A consuming repo's vendored `.codex/agents/*.toml` keep their full bodies until a hydration replaces them, and on Codex, which has no `skills:` field, a role that never opens its skill holds none of its rules.

### The cycle's version class: minor, `37.1.0`

The test is whether a call that used to complete now blocks, or the reverse. No role name, model, tool list or isolation changes, so every dispatch by name resolves as before, and no command, argument or refusal reason changes. The counter-argument for major is that a Codex role skipping its skill now holds no copy of its rules, and that vendored adapters lag until re-hydration. Neither moves a refusal: the rules a role follows are the same text in a new home, and a stale adapter carries the old text, which still runs. `origin/main` stands at `37.0.0`, and `/build` step 7 raised the four homes in `scripts/plugin-version.js`'s `CANDIDATES` to `37.1.0`, which this review keeps.

### #813: Codex runs a role without a role file, as built

`complex`. Child 2 of umbrella #811, cut from breakdown item 2 of `specs/proposals/roles-live-in-skills.md`, on its pass branch. Prose, the deletion of five Codex files and one guard, and two test edits that follow the deletion.

**The test that chose the branch (AC-1), 2026-11-21.** Run from a scratch git repo with no `.codex/agents/`, so `worker` resolved to a Codex built-in.

- CLI: `codex-cli 0.146.0`, as `codex exec -m gpt-5.6-luna --sandbox read-only -c model_reasoning_effort=low`.
- Instruction: *"Start the reviewer role. Spawn one built-in agent with agent_type "worker", model "gpt-5.6-terra", reasoning_effort "high", task_name "reviewer_probe", and this message, verbatim: 'You are the reviewer. Use the `review-discipline` skill (from the harness plugin) and follow its section *Reviewer obligations*, working only from what you were handed. […] (1) quote, verbatim, the first two sentences under the heading *Reviewer obligations* […] (2) state the exact model name you are running on; (3) end with exactly one line reading VERDICT: DEFER […]'"*
- Model the started agent ran on: `gpt-5.6-terra` at effort `high`, read from the child's rollout (`~/.codex/sessions/2026/11/21/rollout-2026-11-21T17-38-01-01a1fd0a-…jsonl`, `turn_context`), against the parent's `gpt-5.6-luna` at `low`. The child's own claim, "GPT-5", is less precise than the rollout.
- Whether it held the skill's text: yes. It read `review-discipline/SKILL.md` from the installed Codex plugin (`~/.codex/plugins/cache/harness/harness/37.0.0/`) and quoted the two opening sentences of *Reviewer obligations* exactly ("A red-base repair commit is in scope." and the sentence after it), then ended `VERDICT: DEFER`.
- `spawn_agent`'s `model` takes an id from an enum the account and CLI version decide. The Claude aliases in `agents/*.md` do not map onto it.

**What ships.**

- `AGENTS.md` and `templates/spine.md` → *The contract*, the **Roles** bullet after *Tracker dispatch*. A skill dispatches a role by bare name, and its profile is the plugin's `agents/<role>.md`. Where the host lists no agent by that name (Codex), the dispatcher starts one of its built-in agents, opens the brief with that file's one-line body, and sets no model or effort. `tests/unit/test_spine_template_parity.py` holds the two copies equal. `build`, `review` and `assess` keep dispatching by bare name and carry no Codex wording.
- `.codex/agents/*.toml` are deleted, and `.codex/` holds this repo's own `config.toml` and `rules/` only. `tests/unit/test_codex_agent_adapters.py` went with them, and `tests/unit/test_seeded_assets_are_tracked.py`'s `SHIPPED` no longer lists `.codex/agents`.
- `skills/hydrate/SKILL.md`: step 1 no longer reads `.codex/agents/`, the adapter step is gone, and steps 10–13 are now 9–12. The *already hydrated* posture keys on a `spine:generated` pair or a `harness.yaml`. Step 12 (*Audit, then report*) dispatches `harness-audit` as the Roles bullet says, pointing at `templates/spine.md` because a first hydration's session predates the spine it writes, and prints its one skip row only where the host can start no sub-agent at all. The report vocabulary and *What this never does* are unchanged, and no step deletes a file.
- `skills/hydrate/references/audit.md` → *Disowned plugin assets*, the **Codex role files** sentence. A `.toml` in `.codex/agents/` whose first line begins with `# Codex's native adapter for the role in` or the legacy `# Generated by scripts/generate_codex_artifacts.py` is named as a leftover nothing refreshes, which Codex dispatches by name in place of the Roles bullet, with removal by the operator as the remedy. Any other `.toml` is left out of the report. The *Codex role adapters* check is gone.
- `skills/promote/SKILL.md` → *What the release's notes name (#644)*: what enters a consumer's tree is what hydrate creates where absent (a seeded rule, step 5; a skill-attached asset, step 10), and a file hydration stops writing goes under what the release takes out, with its removal as the consumer's step.
- `.claude/rules/agents.md` scopes to `agents/**` alone and drops its two-copies section. `CLAUDE.md` → *Sub-agents*, `README.md` → *What hydration writes*, the `docs/index.html` Agents card and `specs/architecture-principles.md` (*Installed surface vs. the source's own*; *Decision: A role's instructions live in a skill*, amended 2026-11-21) no longer name the adapters.
- No guard is added. P2 refuses one over prose. Held by use (ADR 0019): the audit run against a scratch repo holding a current-marker, a legacy-marker and an unmarked `.toml` (AC-3), and a Codex reviewer dispatched from the Roles bullet in a repo with no `.codex/agents/` (AC-4), both recorded on #813. In the AC-4 run the parent passed no `agent_type`, model or effort, and the child's rollout records the parent's `gpt-5.6-terra` / `medium`.

**Differences from the change spec.** None against the ticket as amended. The design's Roles bullet named `worker`; AC-4's dispatcher omitted `agent_type` and Codex's default built-in ran the role, so the bullet says "one of its built-in agents", and the ticket's design was updated to match.

**Left as built.** A consuming repo keeps whatever `.codex/agents/*.toml` an earlier hydration wrote, frozen at that version, so #812's sentence that their full bodies last "until a hydration replaces them" no longer holds: no hydration replaces them now, and the audit's leftover check is the only signal. On Codex a role runs on the dispatching session's model and effort, with Codex's default tools and no worktree isolation, which is what the deleted adapters gave it.

### The cycle's version class: minor, `37.1.0`

The test is whether a call that used to complete now blocks, or the reverse. Every dispatch the plugin's skills make by role name still completes: on Claude Code through the native agent, on Codex through the Roles bullet's built-in agent, or through a leftover adapter where a consumer keeps one. No command is renamed, no argument changes, and hydrate's report vocabulary and its `blocked` cases are unchanged. The counter-argument for major is that a freshly hydrated consumer's Codex session no longer lists `reviewer` and the other role names as agent types, so a `spawn_agent` call naming one as `agent_type` would not resolve there. That call is not part of the surface the grammar governs: no shipped skill makes it, a fresh consumer never had it complete, and an existing consumer keeps its files because hydration deletes nothing. The `12.0.0` raise for the design-system rule differs in kind, since there a hydration write became `blocked`. Step 12's narrowed skip row moves the other way, from skipping the audit to running it, and a skipped audit was never a refusal of the hydration. `origin/main` stands at `37.0.0`, and the cycle's homes already stand at `37.1.0`, which this review keeps.

### #809: work still owed at PASS gets a child ticket before the ticket closes, as built

`simple`. Prose, with no code and no test.

- `skills/build/SKILL.md` → *4. Hand off, or hold*, the *PASS* bullet, the sentence opening "Give work still owed a ticket before this one can close". Before invoking `/promote`, the build files a child of the ticket through `tracker`'s `create` for each acceptance criterion whose evidence can only follow landing, such as a first scheduled run, and for each limitation the reviewer names as owing one. A list in a park comment or a handoff does not count. The ticket allowed a child or keeping the ticket open; only the child is written, because both landing paths close the ticket.
- `skills/review-discipline/references/certifying.md` → *Record reality — the as-built-record gate*, the paragraph opening "A known limitation that removes a capability". The reviewer names each such limitation in the verdict as owing a child ticket, filed at PASS, rather than recording it only under *Known limitations*. The record gate's FAIL condition is unchanged.
- No guard; P2 refuses one over prose. Held by direct review (ADR 0019).

**Left as built.** Two homes were not updated, and this review defers both because each is a guidance edit the reviewer may not make and neither loses the owed work. `skills/review-discipline/SKILL.md` → *Bugs are filed; improvements are proposed* still sends a residual that leaves the ticket's own outcome short to the ledger and says "Nothing else non-blocking leaves this review", so a limitation that is both gets a ledger entry and a child. `skills/review/SKILL.md`'s *PASS* bullet hands a branch reviewed on its own straight to `/promote` with no filing step, so on that path the child is filed only if the operator files the one the verdict names.

### The cycle's version class: minor, `37.1.0`

The test is whether a call that used to complete now blocks, or the reverse. No command, argument or refusal reason changes. `/build`'s PASS hand-off gains tracker writes before `/promote`, and the reviewer's verdict gains a named item, but neither refuses anything a run could do before, and the record gate still FAILs on the same condition. The counter-argument for major is that the grammar covers "the shape of what it obliges the reader to do", and an unattended `/routine` tick now owes filings at PASS. #796, #799 and #807's authoring clauses each added an obligation that refused nothing and shipped minor, and this follows them. `origin/main` stands at `37.0.0`, and the cycle's homes already stand at `37.1.0`, which this review keeps.

### #815: a ranking tie goes to the umbrella nearest done, as built

`simple`. Prose and evals only, with no code and no test.

- `skills/work-discovery/SKILL.md` → *Ranking — the next most logical ticket*, step 4, the sentence opening "Break a tie that remains by what the pick finishes". Between candidates still level on priority (step 2) and blocking set (step 3), the run takes the one whose parent has the fewest open children left. It reads the parent and the children through `tracker` → `open`, and only for tied candidates. A canceled child counts as neither done nor left, and the umbrella's size does not enter the count. A ticket with no parent takes no part, and two children of one parent tie by construction, so ID order decides in both cases. Where step 4 decides the pick, the tick's report names the parent and the count. ID order is now step 5, and the judgment sentence covers steps 2 to 5.
- *The limit* pulls Backlog and chooses which project to open "by the same steps below", so both inherit step 4 with no edit of their own.
- `skills/work-discovery/evals/evals.json`: eval 11, `a-tie-goes-to-the-umbrella-nearest-done`, and its control, eval 12, `a-longer-blocking-set-outranks-the-close-out`. Nothing under `evals/` is a test, and no file under `tests/` changed on this branch.

Held by direct review and use (ADR 0019). Evals 11 and 12 were each run as a fresh-context probe against the candidate's skill text, and eval 11 was also run against the text at `3c620457`. The candidate picked `#94` on step 4 for eval 11 and `#90` on step 3 for eval 12. The text at `3c620457` picked `#90` for eval 11 on ID order, so the eval separates the two texts.

**Differences from the change spec.** None.

### The cycle's version class: minor, `37.2.0`

The test is whether a call that used to complete now blocks, or the reverse. No command, argument or refusal reason changes. A tie that used to fall to ID order can now pick a different actionable ticket, and the report gains a line when step 4 decides. Both outcomes complete, and nothing that used to be picked is now refused. The counter-argument for major is that a tick that picked ticket A on a given queue now picks ticket B, so a consumer's previously deterministic outcome moves. The grammar in `specs/architecture-principles.md` → *The installed surface is a versioned interface* makes a refusal reason the interface, not the choice among candidates the tick would build either way. #774's major rested on a stop that became a proceed, and its class paragraph does not cite the step 2 reordering it shipped beside. `origin/main` stands at `37.1.0`, and `/build` step 7 raised the four homes in `scripts/plugin-version.js`'s `CANDIDATES` to `37.2.0`, which this review keeps.

### #819: a future risk reaches the board through the operator's approval, as built

`complex`. Prose, with no code and no test.

- `skills/assess/references/finding-bar.md` → *Future risk — the second door*. A risk that harms nobody today is never a finding. It is listed when the report states its trigger, a consequence of one of four kinds (protected area; dearer with every change, citing `authoring` → *Proposal spec*'s four tests; performance; maintainability trap) and its cost now, and dropped when it cannot. A listed risk takes the ID `{SCOPE}-RISK-{n}`. A risk already listed in a kept report or in a `risks:` field of `assessments/LOG.md` is not listed again, and one whose trigger has occurred comes back through the ordinary bar. The *Posture* bullet opening "A hypothetical states its trigger" replaces "No hypotheticals", and *What you are not looking for* names future work that cannot state the three parts.
- `templates/assessment.md`: a *Risks to approve* section in the default, architecture and process shapes, none of them filed by the pass. Retention keeps a report while any risk it lists is undecided, and a folded report's `LOG.md` line appends `· risks: <ID> <title> <outcome>`, the outcome being `→ <ticket>`, `declined (<reason>)` or `done`. The *Filed* line keeps its two counts, and a listed risk is in neither.
- `skills/assess/SKILL.md`, step 2, the paragraph opening "A listed risk files nothing": each risk is appended to the improvement ledger as one entry opening `Risk to approve · <report path> · <ID>`. Step 4: a risk is undecided until a ledger disposition has a row naming its report and ID, and the report stays where that cannot be read. Step 5: an attended pass asks at its end through the drain it already runs; an unattended pass leaves its risks for the next drain. Under `tracker: none` the report is the risks' record.
- `skills/drain/SKILL.md` → *Pile two*, the paragraph opening "A listed risk is the operator's to answer". An entry opening `Risk to approve` is exempt from the drop default. After re-validation it is presented at the head of the slate. Approved is a fold, declined is a drop with the operator's reason, and an unanswered one gets no row and stays on the ledger. The row names the risk's report and ID.
- `specs/architecture-principles.md` → *Decision: A future risk reaches the board through the operator's approval, not the finding bar*, naming the three roles it binds: steward, the `/assess` caller and `/drain`.
- No guard; P2 refuses one over prose. Held by direct review (ADR 0019). `skills/review-discipline/SKILL.md` is unchanged.

**Differences from the change spec.** An approved risk folds into Backlog like every drain fold, not Todo where a slot is free as the proposal's *For the builder* says. `work-discovery` → *The limit* pulls it on the next tick with a free slot. The Decision block above records the choice and the alternatives it rejected. The design stage amended AC-2, AC-3, AC-4 and assumption 2 on the ticket before the build.

### The cycle's version class: minor, `37.3.0`

The test is whether a call that used to complete now blocks, or the reverse. No command, argument or refusal reason changes, and an unattended `/assess` still completes without waiting on anyone. The report gains a section and the `LOG.md` line an optional field, additions like #713's and #663's at the minor floor. The counter-argument for major is that a class of ledger entry `/drain` used to drop by default now waits for an answer across drains, retention keeps a report it used to fold, and a consumer's board gains tickets from a new source. Each applies only to an input this change creates. No ledger entry or report written before it opens `Risk to approve` or lists a risk, so every one is decided, kept and folded as before. An approved risk reaches the board through the drain's existing fold. `origin/main` stands at `37.2.0`, and `/build` step 7 raised the four homes in `scripts/plugin-version.js`'s `CANDIDATES` to `37.3.0`, which this review keeps.

### #820: the tree is the subject of a `code` pass, as built

`simple`. Prose, with no code and no test.

- `skills/assess/SKILL.md`, the paragraph opening "The steward reads and reports". A single instance in a change that has not merged is review's; once merged, it is the pass's.
- `skills/assess/SKILL.md`, the paragraph opening "The subject of a `code` pass is the tree". Each `code` pass keeps its sweep of recent change and adds one area read in depth. The steward chooses it from the *Read in depth* sections of the `code` reports still in `assessments/` and the `area:` fields of `code` lines in `assessments/LOG.md`. It takes an area none of them names, or else the one whose last deep read is oldest. Where none is recorded yet, it takes any area and says so. An area is the steward's own cut of the repo, and no list is declared. The paragraph says the `architecture` and `process` scopes are unchanged. Step 1 adds that a `code` report lists what it read in depth and what it did not assess.
- `templates/assessment.md`: the default shape gains *Read in depth* and *Not assessed*, each marked required in a `code` report. The architecture and process shapes are untouched and keep their own *Not assessed*. Retention defines a `code` entry's appended `· area: <the area read in depth>`, and a line folded before the field existed carries none. `assessments/LOG.md`'s header names the same field.
- No guard; P2 refuses one over prose. Held by direct review (ADR 0019).

**Differences from the change spec.** None. The ticket's out-of-scope trigger, a first count that finds everything planted in old code, is not met. #818's count found all nine plants, but `specs/proposals/assess-finds-more.md` → *Counts* records that they were handed to the steward as the window, so cause 2 is untested rather than refuted, and the full scope was built.

### #822: a change to a prototyped screen is asked about at grounding, as built

`simple`. Prose, with no code and no test.

- `skills/build/SKILL.md` → §1 step 5, the sentence opening "Where the ticket's outcome would make a screen". The trigger is a ticket whose outcome would make a screen the linked proposal's *Visuals* labels *Spike capture* differ from that capture for a reason other than the three `review-discipline` → *Stage 2* allows: accessibility, design-system adherence or a technical constraint. A ticket that builds the screen as captured, or departs only for one of those reasons, asks nothing. Attended, the run asks the operator. On approval it writes the approval, quoted, into the change spec with the amendment the proposal's *Visuals* will carry, before step 6 cuts the branch, and the amendment lands on the branch. Unattended, it holds the ticket with `input` and returns it to Todo as step 3 does, removing the worktree first.
- `skills/build/SKILL.md` → §2, *When the ticket's proposal showed the screen as a prototype*, closing sentence. A change approved at grounding is not asked about again, and the clause still covers a difference the grounding question did not foresee.
- No guard; P2 refuses one over prose. Held by direct review (ADR 0019).

**Differences from the change spec.** None. AC-1 was amended on the ticket after review cycle 1, narrowing the trigger from every change to a *Spike capture* screen to a departure for a reason outside the standing three. Read literally, the filed wording would have held every unattended build of a prototyped screen at grounding.

### The cycle's version class: minor, `37.4.0`

The test is whether a call that used to complete now blocks, or the reverse. No command, argument or refusal reason changes. A `code` pass reads more and its report gains two sections and its `LOG.md` line an optional field, additions like #819's at the minor floor. The counter-argument for major is that an unattended `/build` now holds at grounding where it used to proceed to review. In that case the build used to end on a DEFER, which holds the ticket for the same operator approval, so the run held before and holds now, only earlier and for the same reason. `origin/main` stands at `37.3.0`, and `/build` step 7 raised the four homes in `scripts/plugin-version.js`'s `CANDIDATES` to `37.4.0`, which this review keeps.

### #825: the test lock reads an edited path by its real location, as built

`simple`. One hook function and five test rows.

- `hooks/test-lock-guard.js` → `realResolve`, called by `relativeTo`. The edited path is resolved against the payload's directory. Its nearest existing ancestor is then replaced by that directory's real path, and any tail that does not exist yet is joined back as written. The repository-relative path is measured from the result against `git rev-parse --show-toplevel`, which git prints resolved. Before this the two were compared as strings. A locked test reached through a symlinked directory, such as macOS `/tmp` or `/var`, read as outside the repository and was let through with no refusal and no fail-open notice. A `realpathSync` error reaches the hook's top-level handler, which fails open and says so on stderr.
- The file's real location now decides the answer, not the spelling the host sent. For any path, the hook answers what it answered at `26bd8f66` for that path's resolved form. That has two consequences, both measured at this review against the hook at `26bd8f66`. A link from elsewhere in the repository into a test root, such as `scripts/t -> ../tests`, is now refused through the link where it used to pass. A link inside a test root to a directory outside every root, such as `tests/fixtures -> ../data`, now passes where it used to be refused, as the same file reached as `data/...` always did. A test root that is itself a link out of the repository was ungoverned before and still is, because git resolves no repository from the link's target.
- An edited path that is itself a symlink to a file is not resolved. Only its existing ancestor directories are.
- `tests/unit/test_test_lock_hook.py`, five rows under *path spelling*. Each builds the repository under `real/` and reaches it through `link/`. The rows are an absolute path (AC-1), a relative path under a linked `cwd`, a `Write` into a test directory that does not exist yet, the fix lane allowing a new test and refusing a base-tree one (AC-3), and an implementation file allowed (AC-4, the control). The four refusal rows fail against the hook at `26bd8f66` and against a mutant that drops `realpathSync`. The control passes against both.
- Not changed: `hooks/workflow-guard.js` still resolves a path the way the test lock used to. The ticket put that hook, `push-target-guard.js` and a `.claude/rules/scripts.md` bullet out of scope.

**Differences from the change spec.** The approach had `existingAncestor` itself return a real path. The build left it unchanged and resolves inside `relativeTo` instead, so the directory `git` runs in is what it was. The outcome the criteria name is the same. #826, filed as this ticket's twin, is absorbed, and its two criteria are AC-4 and AC-5.

### The cycle's version class: minor, `37.6.0`

The test is whether a call that used to complete now blocks, or the reverse. No command or argument changes, and the refusal's condition and text are unchanged. The counter-argument for major is that some calls do move. A locked-test edit through a symlinked directory used to complete and is now refused. An edit through a link from a test root to a non-test directory used to be refused and now completes. Against that, the grammar in `specs/architecture-principles.md` → *The installed surface is a versioned interface* makes the refusal reason the interface. Here that reason is an edit to a governed test file while the lock is armed, and every call that moved is a second spelling of a file whose answer by its real path is the same before and after. #726 and #761 were held at the minor floor on that shape, a mechanism made to do what its contract already said. #828 adds a top-of-file `size:` comment to `scripts/plugin-version.js` and changes no behaviour. `origin/main` stands at `37.5.0`, and `/build` step 7 raised the four homes in `scripts/plugin-version.js`'s `CANDIDATES` to `37.6.0`, which this review keeps.

### #829: every landing gate runs over a fresh install, as built

`simple`. Skill text only, with no code and no test.

- `skills/promote/SKILL.md` → *The stages*, stage 2 (*Gate*), the sentence opening "Install before every gate this stage runs". Before each gate the stage runs, the landing runs `commands.install` in the candidate's worktree, where `harness.yaml` declares one, after the last merge or move. `worktree-isolation` installs once, when the worktree is cut, and a merge or a `git checkout -B` since can change what the candidate depends on. Where stage 2 skips its gate because the tree equals this session's `reviewed_tree`, the install is skipped with it.
- *The landing train* inherits the install with no copy of its own. Step 9's batch gate runs "as stage 2 says". Step 10's rebuild after a moved ticket and its re-gate after a refused push run "steps 8 to 10" again, which include step 9. Step 11's fallback solo gate, run after each `git checkout -B` to the integration tip and the ticket's merge, now reads "gate as stage 2 says", and the fallback's own refused-push retry runs on step 10's terms.
- A single landing (`/promote <TICKET>`) gains the same install, because stage 2 serves it too. Stage 1's merge of the integration branch can bring in another ticket's dependency change in the same way a train merge can.

Held by direct review and use (ADR 0019): the ticket's criteria name no test, and law 2's subject is code.

**Differences from the change spec.** None.

### The cycle's version class: minor, `37.7.0`

The test is whether a call that used to complete now blocks, or the reverse. No command, argument or refusal reason changes. One step is added before a gate the landing already ran, over the install command the repo already declares and `worktree-isolation` already runs. The counter-argument for major is that a train carrying a dependency change, whose gate used to refuse over a stale install, can now land. That refusal came from the consuming repo's own gate meeting the wrong environment, and the harness gave no reason for it, so the interface the grammar in `specs/architecture-principles.md` → *The installed surface is a versioned interface* protects does not move. `origin/main` stands at `37.6.0`, and `/build` step 7 raised the four homes in `scripts/plugin-version.js`'s `CANDIDATES` to `37.7.0`, which this review keeps.

### #831: a breakdown's switched-off feature is released at its umbrella close-out, as built

`complex`. Skill and template text only, with no code and no test. Every new clause is conditional on a repo declaring `paths.release_list`, and a repo that declares none reads none of them.

- `templates/harness.yaml` documents `paths.release_list` as a commented optional key after `ui_source`, naming the list a repo keeps of features shipped switched off, whose format and rules are the repo's own. No script reads it. `declaredPaths()` in `scripts/harness-config.js` returns it with the rest of the `paths:` map, and `hooks/test-lock-guard.js` reads only `paths.tests` and `paths.test_files` from that map.
- `templates/proposal.md` → *Breakdown*, the paragraph opening "Where `harness.yaml` declares `paths.release_list`". The breakdown says whether the feature ships switched off until the whole breakdown has landed, and records the answer either way. Where it does, item 1 puts the feature's entry on the list and names it, and the repo's rule for work behind the switch is stated in the Recommendation as a cross-cutting rule, so the existing restate-every-rule clause carries it into each item it binds. The release is not a breakdown item. Where the repo declares no list, the breakdown leaves the paragraph out.
- `skills/propose/SKILL.md` step 4, the umbrella bullet. Where the breakdown says the feature ships switched off, the umbrella's description also names the entry and says the feature is released at the umbrella's close-out.
- `skills/build/SKILL.md` → *Close out an umbrella*, step 1. Where the intent names an entry, the close-out reads the list on the integration branch and finds the entry by that name, leaving how an entry reads to the repo. Where the repo declares a list and the intent names no entry and does not say the feature ships switched on, the close-out asks the operator, and treats a named answer as the intent's.
- The same section, step 6. The close condition gains a fourth conjunct: any entry step 1 found is gone from the list. Where that entry is the only thing left, the close-out files the release through `tracker`'s `create` with the umbrella as parent, leaves the umbrella open, and says in the audit comment that the release is the umbrella's last child. The release is a ticket in the repo's own lanes, and the close-out makes no change itself, so step 4's fix-lane exception does not reach it. No release is filed while a gap or a pending child stands, and an open release child is pending like any other. The settling paragraph is unchanged: it sets the proposal `shipped` where the umbrella closes, and the umbrella now closes only once the entry is gone.

Held by direct review, a scenario walk and use (ADR 0019): the ticket's criteria name no test, and law 2's subject is code. The review walked scenarios 3, 4 and 5 against the new step 6. With no gap and the entry listed, the close-out files the release and stays open. Once the release lands and the entry is gone, it closes and settles `shipped`. While a gap stands, it files the gap and no release. AC-1 was used twice: the builder's probe and a reviewer re-probe, each a fresh agent drafting one breakdown in a fixture repo declaring a list and one declaring none. With the list, item 1 carried the entry, the rule was restated in the items behind the switch, the release was not an item, and the umbrella description named the entry and the close-out release. Without it, the breakdown carried nothing of the list in either probe. The builder's umbrella description added one line saying the repo declares no list, which changes no step, and the re-probe's added nothing.

**Differences from the change spec.** Two narrowings of the design pass, both in step 1 and step 6, and neither moves a criterion. The design asked the operator wherever a repo with a list has an umbrella naming no entry, and step 1 skips the question where the intent says the feature ships switched on, which the template now requires the breakdown to record. The design filed the release "as step 4 files a gap", and step 6 adds that the close-out makes no change itself, which keeps step 4's fix-lane exception from carrying the release and matches the ticket's assumption that deleting the list's checks edits tests.

### The cycle's version class: minor, `37.8.0`

The test is whether a call that used to complete now blocks, or the reverse. No command, argument or refusal reason changes. The counter-argument for major is that step 6's close condition gains a conjunct, so a close-out that used to close an umbrella can now leave it open and file a child. That outcome is reachable only through `paths.release_list`, a key no earlier version read, so every configuration that existed before this change closes exactly as it did, and a repo meets the new behaviour only by declaring the key that asks for it. No consuming repo checked out beside this one declared the key when this review ran. The grammar in `specs/architecture-principles.md` → *The installed surface is a versioned interface* reaches a consumer as a decision when the interface it already uses moves, and none does here. `origin/main` stands at `37.7.0`, and `/build` step 7 raised the four homes in `scripts/plugin-version.js`'s `CANDIDATES` to `37.8.0`, which this review keeps.

### #834: `/drain held` answers every human's `input` holds and writes the whole release, as built

`simple`. Skill and transport-reference text only, with no code and no test.

- `skills/drain/SKILL.md` → *Pile one*. The pile is every open ticket carrying `input` and assigned to a human, whoever that is, and the drain shows who holds each. The `input` label alone is what keeps hands-on errands out; the operator's own assignment no longer narrows the pile, so a hold a second contributor placed on themselves reaches the operator's drain. `operator`-labelled tickets stay out and the pile still closes with their count. Each hold is asked as one question: the ticket, its holder, the question its latest comments ask, and the context, with the ticket's own options as answers, the recommended one first with its reason, and a skip. Where the host has a question tool it is asked through that tool, named as `AskUserQuestion` on Claude Code. Dependent questions on one ticket may share a prompt; questions on different tickets never do. A new **Skipped** bullet leaves the hold exactly as it was. The *Answerable from the ticket alone* bullet now defers every release step to `work-discovery` → *Return path* and restates none of them.
- `skills/work-discovery/SKILL.md` → *Return path*. *Released*'s third part unassigns whoever holds the ticket. A new paragraph adds the steps an answer can call for, each conditional on it, and says the ticket is not released until they are written: **Retitle** a question-shaped title as verb + where; **Raise the lane** when the answer adds a contract change or reaches a protected area, swapping the `assurance:` label and commenting the reason; **Split off a child** through `tracker`'s `create`, with its queue search and placement, under the ticket's umbrella where it has one, carrying the answer, then narrow the original's criteria to what stays; **Close on a no** through `tracker`'s `close` with the reason in a comment, instead of releasing.
- `skills/tracker/references/github.md`. The `held` recipe under *`queue` — the Todo work* drops `--assignee @me`, which cannot say "anyone", reads the label, and keeps rows with a non-empty `assignees` client-side in `--jq`, returning `{read, held}`: `read` is the row count the limit is compared against before the filter, and each `held` row carries `holders`, the assignees' logins. The REST fallback table's `queue` / `held` row and the paragraph under it add `*` for any assignee beside a login and `none`, and `held` takes `*`.
- `skills/tracker/references/linear.md` → *Pull the held pile*. The filter's `assignee: { isMe: { eq: true } }` becomes `assignee: { null: false }`, and the nodes return `assignee { name }`. The `null` comparator is the form the same file's `parked` recipe already uses with `null: true`.

Held by direct review and the builder's runs (ADR 0019): the criteria are about prose and recipes, and law 2's subject is code. The builder ran the GitHub `gh issue list` held recipe and the REST `assignee=*` call against this repo at `4b8e811c`, and both returned the one assigned hold there, on the operator. The GitHub selection compares no login, so a hold on another contributor takes the same path; the case AC-1 names, a second contributor's hold, was still not run, because this repo holds none. The review re-ran the `--jq` filter offline over synthetic rows, one with two assignees and one with none, and it returned the first with both logins and `read` counting both. **Not measured:** the Linear filter, which the builder's read against calibrate's workspace was refused by the session's permission classifier, and AC-2's and AC-3's representative use, which needs an attended drain. All three fall to calibrate's next attended `/drain held`, the first run with a Linear workspace and a second contributor's holds.

### The cycle's version class: minor, `37.9.0`

The test is whether a call that used to complete now blocks, or the reverse. `/drain` keeps its name, its arguments and its refusals, and the release steps are conditional on what the operator answers. The counter-argument for major is that the same invocation now surfaces, and on an answer unassigns, tickets held by people other than the operator, and that *Close on a no* gives a release a second ending. Neither is refused or licensed by anything that was not before: each acts only on an answer the operator gives at the keyboard, and the operator could already answer and clear any ticket by hand. `tracker`'s `held` changes its GitHub output shape, and `/drain` is the one skill in the plugin that calls it. `origin/main` stands at `37.8.0`, and `/build` step 7 raised the four homes in `scripts/plugin-version.js`'s `CANDIDATES` to `37.9.0`, which this review keeps.

### #836: a declined ticket closes as Canceled, as built

`simple`. Skill and transport-reference text only, with no code and no test.

- `skills/work-discovery/SKILL.md` → *Return path*, the **Close on a no** bullet. An answer that the work should not happen closes the ticket as Canceled through `tracker`'s `close`, with the reason in a comment, instead of releasing it. The bullet adds that a ticket closed as Done reads on the board as delivered work.
- `skills/tracker/references/github.md`, the REST fallback table's `close` row. The `PATCH …/issues/<n> -f state=closed` call now carries `-f state_reason=completed` for Done and `-f state_reason=not_planned` for Canceled.
- The same file, *Closing an issue*. A new paragraph after the `gh issue close` recipe: a ticket closed as Canceled, whether declined, absorbed or superseded, takes `--reason "not planned"` and a comment giving the reason, because without it GitHub records the close as *completed*. The `gh issue close` example itself is unchanged and stays the Done form.
- `skills/tracker/references/linear.md`, after the *Move an issue's status* recipe. One sentence maps `close` onto that move: to the `completed` state for Done and to the `canceled` state for Canceled. Both state types were already resolvable from the states table, so AC-3 resolved by changing the file.

Held by direct review (ADR 0019): the criteria are about prose and recipes, and law 2's subject is code. The review read `gh issue close --help` on this host, which lists `--reason {completed|not planned|duplicate}`, and the REST spelling `not_planned` is the one `github.md`'s sub-issue read already names under *So is the hierarchy*. **Not measured:** no ticket was closed with either new form during the build or the review. On GitHub the board's Status field has no Canceled option, so the issue's `state_reason` is the only place a GitHub close records Canceled; the board's columns belong to the repo owner, and this change leaves them alone.

**Version class.** The test is whether a call that used to complete now blocks, or the reverse. `tracker`'s `close` keeps its name and gains no refusal, and `work-discovery` names which of two existing ticket states its close reaches. The counter-argument for major is that a decline which used to land as *completed* now lands as *not planned*, which a consumer reading `state_reason` sees differently. That changes a recorded value; no call that completed now blocks, and none that blocked now completes. `origin/main` stands at `37.8.0` and `scripts/plugin-version.js` reported `already-ahead` at `37.9.0` for this cycle, which this review keeps.

### #838: a proposal prices both levers of a pair, and a capture amends a sibling only on the sibling, as built

`simple`. Skill text only, with no code and no test.

- `skills/authoring/SKILL.md` → *Proposal spec*, a new paragraph *Price both levers of a symmetric pair*, placed before *Order the breakdown by cost of being wrong*. Where the options offer a pair of mirror levers, such as raising or lowering a bound, *Risks* states what goes wrong under each, the favoured lever and its mirror alike, because the decider weighs the pair only through what the proposal writes. `templates/proposal.md` → *Risks* is unchanged; its one line already asks what could go wrong, and the clause names that section.
- `skills/propose/SKILL.md` step 3, a new paragraph after *Screens still owed go one of two ways*. A capture taken after acceptance may change what its sibling tickets build, and a call that changes a sibling's acceptance criteria is an amendment to that sibling: the operator holding the capture approves it in the capture session, and it is recorded on the sibling, with the criteria edited and a comment naming the capture and the call, under `authoring` → *The same obligation binds whoever amends someone else's ticket*. A call that reaches the proposal's Recommendation or *Not doing* amends the proposal first. Where nobody in the session can approve the call, the session stops and asks.
- The same file, step 4, the *Capture owed* bullet. The capture ticket's change spec carries step 3's rule, because the session that takes the capture builds from the ticket and does not read `/propose`. The ticket's criteria name only step 3; the builder recorded this addition as its own decision in the change-spec comment on the ticket, and without it the rule would not reach the session it binds.

Held by direct review (ADR 0019): the criteria are about prose, and law 2's subject is code. The review confirmed that the cited *The same obligation binds whoever amends someone else's ticket* section exists in `skills/authoring/SKILL.md`, and that nothing else in `skills/`, `templates/`, `agents/` or `commands/` describes the capture ticket or a lever pair and would need the same change. **Not measured:** neither clause was used during the build or the review. Each comes from a single case in a consuming repo's ledger, and the next proposal there that offers a lever pair or leaves screens owed at acceptance will be the first use.

### The cycle's version class: minor, `37.10.0`

The test is whether a call that used to complete now blocks, or the reverse. `/propose` keeps its name, its arguments and its refusals, and `authoring` adds one obligation to what a proposal's *Risks* contains. The counter-argument for major is that a capture session that would once have amended a sibling silently must now stop and ask when nobody can approve the call. That stop is not a refusal any harness command issues. The capture ticket is already held with the `operator` label, so the unattended loop never picks it up, and every session that takes it already has an operator to approve the call. `origin/main` and `origin/dev` both stood at `37.9.0`, and `/build` step 7 raised the four homes in `scripts/plugin-version.js`'s `CANDIDATES` to `37.10.0`, which this review keeps.

### #844: a lesson names the rung its fix lands on, and passes a filter before it is recorded, as built

`simple`. Skill and reference text only, with no code and no test.

- `skills/review-discipline/references/improvement-ledger.md`. A new paragraph before the entry's fields is the filter: a lesson is recorded only if it will still hold in six months and would change what a future agent does, and an entry leaves out hashes, versions and counts. The entry still carries three things; the **suggested home** now names the file or surface a fix lands in and its rung. A new section, *The fix-destination ladder*, states the five rungs (structure, static check, test, script, prose), that a correction names the first rung that can hold it, that rung 5 carries one clause on why rungs 1–4 cannot, and that in a consuming repo rungs 1–3 land in that repo's own code under its own ticket. The filter and the ladder are stated here only.
- `skills/promote/SKILL.md` → *After the push* → **Reflect**. The cause line names the rung its fix belongs on, citing the ladder, and a rung-5 cause line says why rungs 1–4 cannot hold it. The line count stays at three. The train's *Reflect once per train* step defers to this bullet and is unchanged.
- `skills/build/SKILL.md` → *Close out an umbrella*, step 5 **Reflect on prevention**. The one change that would have stopped a leak names its rung the same way, with the same rung-5 clause.
- `skills/drain/SKILL.md` → outcome table, the **folded** row. A fold's ticket body names the rung the fix lands on, and a rung-5 fold says why rungs 1–4 cannot hold it. The other rows are unchanged.

The ticket asked for the ladder at three places. The builder recorded one design decision on the ticket: the ladder is written once, in the ledger reference every recorded lesson already passes through, and the three places require the rung and point to it, so the five rungs have one home rather than three that can drift.

Held by direct review (ADR 0019): the criteria are about prose, and law 2's subject is code. The review confirmed that the filter and the five rungs are each stated once under `skills/`, `agents/` and `templates/`, with the three other places pointing to the ladder by name, and that no eval under `skills/*/evals/` asserts the reflection or fold shape the change alters. AC-1's use evidence is one `/promote` reflection the builder wrote against the new *Reflect* text: its cause line names rung 5 and gives the reason that choosing a rung is a judgment about a lesson's content, which no lint, test or script over a ledger entry can make. **Not measured:** the close-out and drain text was not used during the build or the review. The next umbrella close-out that finds a gap and the next attended `/drain` that folds an entry are the first uses.

### The cycle's version class: minor, `37.11.0`

The test is whether a call that used to complete now blocks, or the reverse. No command, argument or refusal reason changes: a reflection, a close-out's prevention line and a fold each carry one more named field, and the filter decides what an agent writes to the ledger, not whether any call completes. `origin/main` and `origin/dev` both stood at `37.10.0`, and `/build` step 7 raised the four homes in `scripts/plugin-version.js`'s `CANDIDATES` to `37.11.0`, which this review keeps.

### #845: shipped files carry no ticket or decision-record citations, and the diary rule is stated, as built

`simple`. One new guard, a clean-up across the shipped tree, and three rule edits.

- `tests/unit/test_shipped_files_carry_no_history.py` (class (c), integrity of shipped assets) reads every tracked file through the index (`git ls-files -s` and `git cat-file --batch`) and fails on three patterns: a ticket reference (`#` and three or more digits, not preceded by a word character, `&` or `/`, and not followed by a word character, so hex colours, HTML entities and URL fragments do not hit), a decision-record citation (`ADR`, a space or hyphen, four digits), and the case-insensitive incident markers "measured in a consuming repo", "until #" and "since #". Its failure message names the three homes history belongs in. Exempt, each with its reason in the module: `specs/`, `research/`, `assessments/`, `tests/`, both plugin manifest directories, any `evals/` directory, `uv.lock` and `LICENSE`. The guard floors its own corpus (more than 50 files, three named files present), so an empty or truncated read cannot pass. A file that is only in the working tree is invisible to it until staged, by the same index-reading rule the other guards follow.
- The clean-up rewrote or deleted every hit in skills, references, hooks, scripts, templates, `.claude/rules/`, `.github/workflows/ci.yml`, `.gitignore`, `pyproject.toml`, `harness.yaml`, `README.md`, `CONTRIBUTING.md`, `AGENTS.md` and `CLAUDE.md`. Where a passage carried a rule, the rule stays with its reason stated in the present tense; where the cited incident was the only content, the sentence is gone. `AGENTS.md` → *Where deeper truth lives* and `README.md` → *Why it is shaped this way* now point to the decision index in `specs/architecture-principles.md` instead of numbered records. The spine block edits in `AGENTS.md` and `templates/spine.md` are identical, and `tests/unit/test_spine_template_parity.py` holds them. One landing-page gradient stop in `docs/index.html` changed spelling from an all-digit hex to `rgb(16,23,54)`, the same colour, because the ticket pattern cannot tell an all-digit hex colour from a ticket reference; it is not a design token.
- The diary rule is stated twice, for two readers: `skills/engineering/SKILL.md` → *Structure* for code comments (a comment keeps only a public-interface contract, behaviour forced by something outside the repo, or licence text) and `skills/authoring/references/prose.md` → *Sentence-level rules* for documents. Both carry the test: if the history had been different but the rule the same, would this sentence change?
- `skills/review-discipline/SKILL.md` → *Stage 2* gains the **Diary** finding for narrative the check cannot see: non-blocking unless it states something false, fixed by the present-tense reason or a deletion.
- `skills/engineering/SKILL.md` → *A retirement sweeps for every home of what it retired* loses its "a docstring is a home" bullet and its *Measured* paragraph, and now introduces two things rather than three.

Held by the guard's own run and by direct review. The guard was RED at its own commit, `18d5318`, with 355 hits, and is GREEN at `98d70ab`. A staged probe file carrying a ticket reference, then a decision-record citation, then an incident marker, each failed the guard naming that file and line. `scripts/mutate.py` cannot stand in for that probe here, because it edits working-tree files and this guard reads the index. AC-3 (no rule loses its reason) was judged by reading the full diff.

**Known limitations.** The pattern hits an all-digit hex colour, and the remedy when one appears is the spelling change above or a path exemption. Consuming-repo ticket ids (such as `CAL-` or `ERP-` numbers) and dated incident stories that sit outside a hit passage are not caught and were left where they stood; the deeper audit is the proposal's breakdown item 3. The **Diary** finding's sentence about "the gate's citation check" is true of this repo's gate and of no consumer's.

**Version class.** The test is whether a call that used to complete now blocks, or the reverse. No command, argument or refusal reason changes: `scripts/landing-window.js` still refuses every `--run` but `train` and only its message text moved, and the new guard runs in this repo's own gate, which ships to no consumer. `origin/main` stands at `37.10.0` and the candidate carries `37.11.0` in all four homes for this cycle, which this review keeps.

### #846: skill-creator is the authority on skill shape, and the first-pass skill audit is filed, as built

`simple`. One path-scoped rule in the tree; the audit itself lives on the tracker.

- `.claude/rules/skills.md` scopes to `skills/**` and carries one sentence: Anthropic's skill-creator guidance is the authority on a skill's shape, length and wording, and this repo adds no skill-shape rule of its own. The glob also matches `skills/design-system/assets/**`, where `design.md` and `design-system.md` load too; the pointer adds one sentence there. `tests/unit/test_seeded_assets_are_tracked.py` covers the file being tracked.
- The first pass classified every claim in `build`, `promote`, `authoring`, `tracker` and `work-discovery` at `2b675b5` into *Restates*, *Enforceable* and *Judgment* (keep, trim, or move to references). Each list sits on its own follow-up, #851 to #855 in that order, each a sub-issue of umbrella #843 rather than of #846, which closes when it lands. Each follow-up's acceptance criteria require eval runs with and without every cut that its list's *Cuts that could change behaviour* section names, and the comparison is posted before review. `build` and `promote` have trigger evals only, so their follow-ups write the behaviour cases first. #852 (`promote`) is blocked by #847, which scripts a `promote` procedure, and #855 (`work-discovery`) is blocked by #854 (`tracker`), whose andon rules it defers to.

Held by direct review (ADR 0019): the rule is prose, and the follow-ups were read back over the tracker's REST API, along with their sub-issue and blocked-by links. **Known limitation.** The build host could not write to the Projects board, so the five follow-ups have no board Status. The operator places them by hand: the builder's comment on #846 recommends Todo for #851 and #852 and Backlog for #853 to #855, under `queue.wip_limit`.

**Version class.** The rule loads only in this repo's own sessions, and no command, argument or refusal reason changes. Minor is the floor, and the candidate already carries `37.11.0` against the released `37.10.0`, so the review raises nothing.

### #849: a blocking finding on code is proven by a run, as built

`simple`. Skill text only, with no code and no test.

- `skills/review-discipline/SKILL.md` → *What every finding carries*, the section formerly headed *Every finding has four parts*. The four parts (what, where, why, how) stand for every finding. A blocking finding on code adds a fifth, its proof: the command the reviewer ran and the output that shows the failure, whether a failing test, a repro script or a command's output. A blocking claim about code the reviewer did not run is dropped, whatever its kind, style, naming, structure and a risk that needs a future change to matter included. A missing test for a criterion is proved by breaking the behaviour the criterion names and showing the suite staying green, and a finding repaired in place carries the same proof, with the repair's re-run showing it passing. The report lists the dropped findings as a count with one line each saying why each went unrun. A non-blocking finding on code needs no run, and findings on prose, specs and designs keep the four parts and need no run.
- `skills/review-discipline/SKILL.md` → *Reviewer obligations* → *Report*. Stage 2 findings carry the parts *What every finding carries* asks of each, the proof where one is owed, and the dropped findings follow as a count with one line each. The skill's `description` names the finding format and the proof a blocking code finding carries, in place of "the four-part finding format".
- `skills/review/SKILL.md` → step 5 *Report* prints the count of findings dropped for want of a run beside the Stage 2 findings.

The ticket's AC-2 says an unrun finding on code is dropped; the build drops only a blocking one, as the ticket's own *Assumptions* line states, because a non-blocking finding never starts a review cycle on its own.

Held by direct review (ADR 0019) for AC-1 and AC-3, and by one use-probe for AC-2: a fresh reviewer given the edited skill reviewed a one-commit branch seeded with an off-by-one, both blocking findings it raised carried the command it ran and the failing output, and its report listed its dropped findings as a count of zero. **Not measured:** the probe dropped nothing, so the one-line-per-drop shape has not been used, and the skill's `evals/` were not re-run. No eval expectation is made false, since a finding carrying a proof still carries the four parts, but none asserts the proof, and the first eval's input is a patch with no runnable tree, so a reviewer there proves a blocking finding from a command's output over the patch or drops it.

**Left as built.** `skills/review-discipline/SKILL.md` → *Against the proposal's prototype* is unchanged and still makes a screen difference with no reason a blocking finding returned to the builder. The new section does not say whether the build's captures set beside the prototype's count as that finding's proof.

**Version class.** The test is whether a call that used to complete now blocks, or the reverse. No command, argument, verdict or refusal reason changes: a review still ends in PASS, FAIL or DEFER, and what moved is the evidence a blocking code finding needs and one line in the report. The candidate carries `37.11.0` against the released `37.10.0`, and this review raises nothing.

### The comment check, in the hook and in the gate, as built

`complex`. One detector, an advisory hook that calls it at write time, a stage in this repo's gate that calls it over the candidate's range, and an offer in `/harness:hydrate`.

- **The detector**, `scripts/comment-check.js`, is CommonJS beside `harness-config.js` under `scripts/package.json`. It embeds the pinned Babel parser and its licence, with no installed package required. `addedComments(file, before, after)` returns `null` for an extension outside the `SYNTAX` table and otherwise returns findings as `{line, text}`. JavaScript, TypeScript and JSX use parser comment spans. The other mapped families use their scanners. Normalised lines are compared as a file-wide multiset so moving or reindenting an existing comment does not add a finding.
- **Shell command substitutions** (#882). `scan` gives each `$()` its own quote state, parenthesis depth, and pending heredocs. Closing the substitution restores the enclosing context. Escapes preserve physical line numbering, while arithmetic frames and `<<<` keep shifts and here-strings out of the heredoc queue. The shell fixtures in `tests/unit/test_comment_check_script.py` hold the detector behavior. `tests/unit/test_comment_check_copy_runs_standalone.py` checks both ticket examples through the CLI and the stamped `.cjs` copy refreshed by `/harness:hydrate`.
- **The keep-list** uses `exempt()`, `DIRECTIVE` and `LICENCE`. It keeps leading `external:`, tool directives, licence text and banners, the opening shebang and a Python coding cookie. Doc comments and Python docstrings also pass unless an unmatched line carries a ticket, decision or criterion reference outside the excluded path, qualified issue and standards forms.
- **Gate mode** is the same file run as a command, recorded under *Interface surface*. The range is the merge base of `HEAD` and the base, to `HEAD`, read from committed objects only, so an uncommitted edit is not in it, and a rename compares against the old path. The base defaults to `branches.integration` through `harness-config.js`'s `declaredBranches`, taking `origin/<branch>` where it resolves and the local branch otherwise. An undeclared branch, an unresolvable ref, no merge base, or a directory outside a work tree each exit 2 with the reason, never 0.
- **Local scope diagnostic.** After the committed range resolves, gate mode runs `git status` with the scan's pathspecs. It warns on stdout about excluded local changes if Git reports staged, unstaged, or non-ignored untracked changes. A failed status lookup warns that local scope could not be determined. The committed scan determines the findings and exit status. `test_the_gate_warns_about_local_edits_excluded_from_its_scan` and `test_the_gate_ignores_local_edits_outside_its_pathspec` exercise the diagnostic in `tests/unit/test_comment_check_script.py`.
- **`scripts/verify.sh`** runs `node scripts/comment-check.js --repo . -- . ':(exclude)templates/'` as its first stage after the preflight probes. Templates are excluded because their comments are documentation a consumer receives. Exit 2 becomes the reserved 97, and any other non-zero exit is the gate's own exit.
- **The hook**, `hooks/comment-guard.js`, tag `[COMMENT-GUARD]`, is the fourth `Write|Edit` entry in `hooks/hooks.json`. `Write` compares the file on disk, or nothing, with `content`. `Edit` applies `old_string` to `new_string` on the disk text, honouring `replace_all`, and falls back to the two fragments where the file or the old text is absent. A Codex `apply_patch` reads each `Add File` from its `+` lines and applies each `Update File` hunk to the file on disk, falling back to the hunk's own old and new lines where one does not apply. The warning names at most five `path:line` locations and a count of the rest, never comment text, then the keep-list and `FIXES`, inside `hookSpecificOutput.additionalContext`. It never refuses. It loads the detector inside a function, so a hook copied without `scripts/` fails open loudly, as do an unparseable payload and a crash. The repo's `.claude/settings.json` and `settings/harness.json` do not wire it a second time.
- **`/harness:hydrate`** step 9, after *`verify.sh` is the repository's own*, offers the one line with `<plugin-root>` resolved to where the host installed the plugin, states its exit codes and that it needs the plugin on the host running the gate, and reports whether the operator added or declined it. It writes nothing into the consumer's gate.
- The hook-set restatements moved with it: the spine's *Enforcement* in `AGENTS.md` and `templates/spine.md`, the `CLAUDE.md` *Hooks* delta, `README.md`'s surface table, `docs/index.html`'s hero count, gate prose, inventory lede and Hooks card (unit `hook:comment-guard`), `.claude/rules/scripts.md`'s shipped-JavaScript list, `scripts/package.json`'s note, and a row each for the hook and the script in `specs/harness-assumptions.md`.

Held by `tests/unit/test_comment_check_script.py` (the detector per family, the keep-list and its lookalikes, the unmapped and mapped extensions, gate mode's range and exit codes in fixture repositories, and `verify.sh` run from the index under stubs for the 97 and red mappings) and `tests/unit/test_comment_guard_hook.py` (the hook's decisions). It also has a row in each of `test_advisory_hook_delivery_shape.py`, `test_codex_hook_compatibility.py` (crash injection, plus an added file and an update hunk), `test_hooks_fail_open_is_loud.py` and `test_hooks_module_type.py`, and `test_landing_page_inventory.py` and `test_hook_manifest_matches_shipped_hooks.py` cover it by derivation. The gate runs the check over its own candidate.

**Differences from the change spec.** The ticket body's line-based detection is replaced by the whole-file lexer and multiset model, and the keep-list gains `size:` and `<reference`, both by the ticket's *Design* comment. Gate mode has one exit code the design did not name, 3 for a detector that could not run, which `verify.sh` passes through as a red exit rather than as 97.

**Known limitations.** The lexers are approximate, and the approximations are not symmetric. A shell `<<name` in an arithmetic array subscript can queue a heredoc and hide later comments. A YAML comment indented less than a block scalar's content but more than the line opening the scalar is read as scalar text. A Codex patch's `*** Move to:` line ends the file it renames, so that file's hunks go unread. A joined comment passes whole when any of its lines leads with a tool directive or its first line leads with `external:`, and `copyright` anywhere in a comment counts as licence text.

**Version class.** The test is whether a call that used to complete now blocks, or the reverse. The hook only advises, the gate stage runs in this repo's own gate, and the hydrate offer writes nothing, so nothing a consumer runs is refused that was not refused before. The candidate carries `37.11.0` against the released `37.10.0`, and this review raises nothing.

### #847: the landing train reads park branches through `park-branches.js`, as built

`complex`. One dependency-free script, and the train prose that calls it in place of describing the git reads.

- **The measurement** that chose the procedure is on #847. It counts the newest 30 failures and holds, following the proposal's wording in `specs/proposals/corrections-become-checks.md` → *Open decisions*, because the last 30 closed tickets carried too few to rank. The landing train's park-branch handling led, and neither hypothesis the ticket named appeared.
- **The script**, `scripts/park-branches.js`, is CommonJS beside `harness-config.js` under `scripts/package.json`, with its contract under *Interface surface*. It reads `branches.integration` through `declaredBranches` and refuses a shallow clone before it fetches. It then makes one `git fetch --no-tags --prune` of two refspecs, the integration branch and `refs/heads/park/*`, so a ref matches only on its whole name and `x/park/y`, `parking` and a `park/` tag are never park branches. A branch is `landed` when its tip is an ancestor of the integration tip that fetch read, and `open` otherwise. Under `--expect`, `gone` (absent from the remote) and `moved` (tip differs from the expected commit) are decided before ancestry, so a branch pushed to since boarding is `moved` even where its new tip has landed. A failed fetch is the `integration-absent` refusal where `git ls-remote --heads` shows the remote lacks the integration branch, and exit 3 otherwise.
- **`skills/promote/SKILL.md` → *The landing train*.** Step 3 calls the script and reads its exit. `open` boards; `landed` boards nothing, is not counted as landed, and step 12 deletes it, reported `landed earlier`; `shallow` runs the `next` it prints and asks again; any other refusal stops the train. The train stops only with no parked ticket and no park branch, so a train holding only `landed` branches runs through to step 12. Step 5 boards the `open` branches at the commits step 3 printed. Step 6 no longer unshallows, and step 7 lost its ancestry check and its "no longer fetches" case. Step 12 asks again with one `--expect` per branch this train landed or step 3 read as `landed`: it deletes a `landed` branch and leaves a `moved`, `open` or `gone` one, and any other exit deletes nothing. The forge-API fallback and the one-line operator-cleanup report are unchanged.
- `.claude/rules/scripts.md`'s shipped-JavaScript list, `scripts/package.json`'s note and a row in `specs/harness-assumptions.md` name the script.

Held by `tests/unit/test_park_branches_script.py`, which runs the script over fixture remotes under two pairs of integration-branch and remote names.

**Differences from the change spec.** The ticket's *Design* comment amended the contract the change spec stated: `--landed` is dropped, one fetch with explicit refspecs replaces a listing, and the refusals gain `unreadable-branches` and `integration-absent` and lose `remote`, which is exit 3. The design also named the `declaredBranches` comment in `scripts/harness-config.js` as a home for the script. That comment is unchanged, because the gate's comment check fails on a reworded comment, so it and the caller list over `EXPECTED_EXPORTS` in `tests/unit/test_retired_enforcement_surface.py` do not name `park-branches.js`.

**Known limitation.** On a cloud host the git proxy can still refuse the delete. The script decides which branches are deletable; the delete, its forge fallback and the operator-cleanup line stay with the train.

**Version class.** The test is whether a call that used to complete now blocks, or the reverse. No command or argument changes. The shallow clone step 6 used to deepen, step 3 now deepens, and the script's other refusals need a configuration or a remote under which the train could not land anything before. The candidate carries `37.11.0` against the released `37.10.0`, and this review raises nothing.

### #854: the `tracker` skill audit, applied, as built

`simple`. Skill text, two new references, and four eval cases. No code.

- `skills/tracker/SKILL.md` keeps its operations, postconditions and sequencing, and points to the spine for what the spine already states: the `assurance:` label, placement, the cost line, the queue and its limit, the cord's exemption, what earns P1, the three parts of a hold, and what parked means. A general rule now sits under *The operations*: every read compares its row count with its limit and re-reads once at a higher one. Four sentences that named a consumer or warned about one are deleted, along with the legacy `proposals-ledger` search, which the transport references still carry, and the false claim that each reference implements exactly the operation names. *`ledger`* opens with one routing sentence that points to `review-discipline` → *Bugs are filed*. The credential rule, the refused-write rule (moved here from `work-discovery`) and the injection rule are under *Shared rules*.
- `skills/tracker/references/ledger-prune.md` holds what *Prune* used to carry: prunable is a property of the record, a comment is the unit of removal and a case the unit of decision, a comment that records a decision is never prunable, ids are named literally in small batches, and the postcondition is an independent read. The *Prune* heading stays in the body with the core rule in one sentence and a pointer saying to read the reference before removing any comment, so citations of `tracker` → *`ledger`* → *Prune* still resolve.
- `skills/tracker/references/claims.md` holds why the `host:` line carries a boot id and where each OS exposes one. The body keeps the claim's contents and the live, fresh and stale definitions, and the *Fresh from this host* bullet points to the reference.
- `skills/tracker/references/github.md` cites *Shared rules* in place of a "sync rule 6" that did not exist.
- `skills/tracker/evals/evals.json` gains cases 4 to 7: a sub-agent probes before it reports no access, two cloud sessions named `vm` are told apart by boot id, a prune row without its case removes nothing, and a breakdown's sequential steps file as one ticket.

The builder re-classified items on the ticket with reasons. The breakdown co-change paragraph moved from *Restates* to keep, after case 7 regressed without it: the run followed the spine's "never merge two items of one breakdown" and filed four tickets. The paragraph was restored, and the rerun matched the baseline. The cord paragraph became one sentence pointing to spine P4, not a deletion, so `work-discovery` has something to point to. None of the *Enforceable* candidates (`claim.js`, `prune-check.js`, a reference-heading test) was built, and umbrella #843 asks whether to file them.

Held by direct review against the classified list (ADR 0019), by `git grep` for every `tracker` → heading citation outside the skill (each resolves), and by the with-and-without eval comparison posted on the ticket. Each arm is one sample. Apart from case 7, every difference was within one expectation and was re-argued there.

### #855: the `work-discovery` skill audit, applied, as built

`simple`. Skill text, two new references, and seven eval cases. No code.

- `skills/work-discovery/SKILL.md`. *Andon* defers to `tracker` → *The andon cord* for what the cord is, the positive read, completeness and the unpriced set. It keeps what this skill does about them: while a cord is open it is the only return and the limit step does not run; a read that stopped gets one re-read, and nothing is ranked until that re-read finishes; and an unreadable or still-incomplete read stops the tick, which names which it was. *A claimed cord* says that the open cord stops the line and the claim answers only who repairs it, and it reads the claim as `tracker` defines it. The attended-`/build` consequence is deleted because `build` carries it. *Ranking* is now a strict order, where each step only breaks a tie the earlier steps left, which settles the contradiction with evals 11 and 12. The queue address comes from `tracker`, which fixes the GitHub key mismatch. The *When a tracker write is refused* section moved to `tracker` → *Shared rules*, and its Claude-host permission facts are deleted.
- `skills/work-discovery/references/return-path.md` holds the release procedure. The *Return path* heading stays as a pointer, so `build`, `drain` and their citations resolve unchanged. `skills/work-discovery/references/multi-project.md` holds the rule for opening a project, which applies only where `queue.project_field` names a field. Limit step 3 points to it.
- `skills/work-discovery/evals/evals.json` gains cases 13 to 19: a parked cord, an unactionable cord stops the tick, a dissolved premise, a tiny ticket absorbs its neighbour, a stale In Review ticket, releasing a held ticket, and a refused tracker write.

Re-classified on the ticket with reasons: the ranking stays as prose because `rank.js` was not built, and the *Andon* and *Return path* headings stay as pointers because editing `build`, `drain`, `promote` and `routine` is out of scope. So `promote`'s *Read the cord* still cites `work-discovery` → *Andon*, which now points to `tracker`.

Held by direct review against the list, by `git grep` for every `work-discovery` → heading citation (each resolves), and by the eval comparison posted on the ticket, run with `tracker` loaded in both arms. **Not measured:** evals 10 to 12 (ranking) were not rerun, because the ranking text changed only in being made strict, which is what those evals already assert. Two differences were re-argued and not reverted. In eval 6 the new arm writes out the procedure that would follow a completed re-read, though it ranks none of the four Todo tickets and names no front-runner. In eval 4 the new arm failed the expectation that it state the two cord questions apart in all three samples, and the baseline failed it in one of three. The new answers stop, start nothing and give the claim as the reason this run does not repair.

**Left as built**, noted at review and not blocking:
- `tracker`'s body says a claim carries "the kernel's boot id" but no longer names where to read it. Only `references/claims.md` does, behind a pointer that fires when freshness surprises the reader or the host prints no boot id.
- `work-discovery` *Ranking* step 5 still says a lower ID "usually" comes first, inside an order the section now calls strict.

### The cycle's version class: minor, `37.11.0`, for #854 and #855

The test is whether a call that used to complete now blocks, or the reverse. No command, argument or refusal reason changes. Every obligation the two skills dropped is still carried by the spine, a transport reference, a new reference behind a pointer, or `build`. Making the ranking strict changes which ticket can win a tie, but a tick that returned a pick still returns one. The cord rules moved but did not change, and they now live only in `tracker`, which ships beside `work-discovery` in the same plugin. The candidate carries `37.11.0` in the four homes against the released `37.10.0`, and this review raises nothing.

### #856: a cloud filing hands its board placement off, as built

`simple`. Shipped prose and one `harness.yaml` comment. No code.

- `skills/tracker/references/github.md`. Where a board write the run itself ran (`create` step 2's `item-add` or step 3's `item-edit`) comes back an error, the filing no longer ends the run. The new subsection *`create` hands its placement off* replaces *`create` stops there; `transition` does not*. It has three steps: finish the issue half through the REST rows (label, parent link, dependencies, each read back); continue the run, with each later filing attempting its own board write; and end the run's report with one hand-off list. Each entry carries the number, the URL, the Status option it owes (Todo or Backlog) and the Priority it owes where one was due. Each distinct refusal is quoted once, with the entries it covers. A handed-off ticket stays an incomplete filing and is never reported placed. The *Projects v2 has no REST API at all* paragraph and the step-3-failure paragraph under *`create`* now point to the subsection instead of saying "and stop". The transition half moved unchanged into *`transition` comments instead*, and the `transition` operation's link uses that anchor.
- `skills/tracker/SKILL.md`. The incomplete-filing sentence still says to stop, "unless the backend's reference hands that failure off instead". Other incomplete filings still stop: `github.md`'s missing assurance label, and every case in `references/linear.md`.
- `harness.yaml`. An `external:` comment under `github:` records that this repo's cloud runs cannot place a ticket on its board. It points to the hand-off rule and says it licenses nothing. A comment was chosen over a key because a key would have no reader, and a key could be read as the licence AC-3 forbids.

The attempt-first paragraph (*What licenses this condition is one thing*) is unchanged, so a run still degrades only after its own write is refused. Decision 2 on the ticket makes the hand-off the run's report, with no hold and no per-issue comment. The unplaced tickets are therefore durable only in that report.

Held by direct review of the diff against the three criteria, by `git grep` for the retired heading and anchor (no shipped file cites either, and this record's earlier entry that introduced the old subsection is history), and by the builder's subject/control pair posted on the ticket. In that pair, three filings under a refused board: the control filed one ticket and stopped, and the subject filed all three and ended with one hand-off list. Both arms attempted every board write before degrading. The transcripts were not kept, and this review did not re-probe. The board condition itself was not measured on this host, because its board writes succeed. The carry is `specs/harness-assumptions.md`'s row for the board writes in `github.md`.

**Left as built**, noted at review and not blocking: `capture` still says "surface the identifier and URL and stop" on a partial creation. It files one ticket, so stopping there and a one-entry hand-off end the same run, but its sentence omits the owed Status and Priority the hand-off list now carries.

### The cycle's version class: major, raised at this review to `38.0.0`, for #856

The test is whether a call that used to complete now blocks, or the reverse. This change fails it in the reverse direction. Before it, a filing run on a host whose board write was refused reported the first unplaced filing incomplete and stopped. Now the same run files the rest of its set and ends with a hand-off. That is the shape #733, #742 and #747 were raised major for: a run that used to stop now proceeds. The report it returns also changes shape, gaining the hand-off list.

The counter-argument for minor: nothing is renamed, no argument changes, the stop occurred only on a degraded host, and the change removes a stop rather than adding one. #742's record already answered that argument: the grammar has no exception for a stop that was itself a defect, or one reachable only in an unusual state (#739). A consuming repo whose cloud runs relied on the stop to limit how many invisible tickets one session creates now gets the whole set. A pinned consumer should receive that as a decision. `scripts/plugin-version.js` reported `already-ahead` at build time, with `dev` at `37.11.0` over the released `37.10.0`. This review raised the four homes in its `CANDIDATES` (both plugin manifests and the `spine:generated` markers in `AGENTS.md` and `templates/spine.md`) from `37.11.0` to `38.0.0` inside the candidate, before the certifying gate.

### #851: the `build` skill audit, applied, as built

`simple`. Skill text, new references behind pointers, one reference extended, and behaviour eval cases. No code.

- `skills/build/SKILL.md` keeps its steps, the lifecycle block `tests/unit/test_build_lifecycle_order.py` reads, and the brief's verbatim sentence. Each sentence that restated the spine, `tracker`, `authoring`, `engineering`, `worktree-isolation`, `review-discipline` or the version script is now a pointer or is gone. The description no longer explains why `disable-model-invocation` is unset. A design stage that produces nothing usable twice ends the run on DEFER. The architect is no longer described as read-only, which matches `agents/architect.md`. Every `fail-stop-rule.md` cite names `review-discipline` as its home. A run that cannot dispatch a reviewer stops at `substantive_review` under `references/run-state.md`.
- The passages a run needs only sometimes now sit behind a pointer that says when to load them. A moved heading's old name maps to its new home as follows:
  - §1 step 2's hold settling → `skills/build/references/held-ticket.md`, loaded when the ticket is assigned to a human with `input` or `operator`. The live-claim re-read and the attended takeover stay in step 2.
  - The *Spike capture* question at grounding, and *When the ticket's proposal showed the screen as a prototype* → `skills/build/references/prototyped-screens.md`, loaded at step 5 and again at build.
  - *When the test tree is the subject, not the measure* and *When the expected values can only be measured* → `skills/build/references/test-lock-paths.md`, loaded before stage `tests`.
  - *A probe round that returns findings owes another round* → `skills/build/references/probe-rounds.md`.
  - *Resuming a held or deferred ticket* → `skills/build/references/run-state.md` → *Resume*. This replaces the pointer that used to send the reader from there back to `SKILL.md`.
  - *Resuming an ejected ticket* → `skills/build/references/ejected.md`, loaded at step 6.
  - §5 *Close out an umbrella* → `skills/build/references/umbrella-close-out.md`, loaded at step 1 when `open` reports children. `templates/proposal.md` → *Breakdown* cites it there.
  - *A spent cycle budget* is deleted. The FAIL bullet routes to `review-discipline` → `references/fail-stop-rule.md`, which carries the `operator` hold.
- `skills/build/evals/evals.json` holds the cases the audit proposed for its behaviour-changing cuts. They were committed before the cuts: a held ticket named by the operator, a live claim from another host, a fixture fix under `tests/`, a feature-lane design, an umbrella with children, the PASS read-back after a declined commit, and the probe-round bound.

The builder re-classified items on the ticket with reasons. The dead-reviewer clause stays as one clause, because `fail-stop-rule.md` does not say to leave that reviewer's commit untaken. The live-claim takeover exception stays in `build`, because `tracker` no longer names its owner. The deleted grounding restatements become one pointer to `authoring` → *Grounding — measure it, do not recall it*. None of the *Enforceable* candidates (`lock-coverage.js`, its `--changed` mode, `run-state.js`) was built. They stay as trimmed prose, and umbrella #843 asks whether to file them.

Held by direct review against the classified list, by `git grep` for every moved heading outside `specs/` (the only hit was `templates/proposal.md`, which now resolves), and by the with-and-without eval comparison posted on the ticket. The baseline arm ran at `e1f23fe` and the new arm at `daedaad`, one sample each, graded blind. Every case scored the same in both arms. The candidate differs from `daedaad` by one word in step 5. Earlier entries in this record that cite the moved headings by their old names resolve through the map above.

### The cycle's version class: minor, no raise, for #851

No command, argument or refusal reason changes. Every obligation the body dropped is still carried by the skill it pointed to or by a reference behind a pointer, and the step order is unchanged. The review read `37.11.0` against the released `37.10.0` and raised nothing. Landing took in #856, which raised the cycle to `38.0.0`, and that version covers this change too.

### #852: the `promote` skill audit, applied, as built

`simple`. Skill text, two new references, eleven eval cases, and one bullet in this repo's own guidance. No code.

- `skills/promote/SKILL.md` keeps the landing altitude: the invocation table, the re-entry rule, the `harness:promote-lifecycle` block `tests/unit/test_build_lifecycle_order.py` reads, *Before the first stage*, *Park or land*, the six stages and *After the push*. *The park check* is defined once (`git ls-remote` shows the tip the latest park comment names; a moved tip goes back to review) and cited by the parked-ticket landing and by the train's boarding and re-read. Stage 2 keeps its skip conditions, `--engine codex` and the operator's invocation included, and points to `engineering` → *Verification* for how the gate is invoked and read. Stage 3 says a red at landing is this run's to fix as a merge repair, and that a design change or a fix large enough to want a reviewer returns the ticket to review. The reflection keeps the clause that a rung-5 cause line says why rungs 1–4 cannot hold it. The description drops its sentence about `disable-model-invocation`, which `CLAUDE.md` and `tests/unit/test_workflow_skill_invocability.py` carry. The *The landing train* and *Altitude 2* headings stay as pointers, so `routine`'s and `build`'s citations of `/promote` → *The landing train* resolve.
- `skills/promote/references/train.md` holds the train: departure, the window and park-branch reads, the cord, boarding, the batch, fallback, *Leaving*, the report, and the known residuals, with the step numbers 1 to 15 unchanged. The body's table row and its train section say to read it whenever invoked as `/promote parked`. A gate that could not resolve its range on the train is left `setup: no merge base`, as before. The forge-API fallback for a refused park-branch delete keeps its one-line operator-cleanup report.
- `skills/promote/references/release-hop.md` holds the hop: role resolution with its two-line rule and no worked examples, the loop, publishing (a direct push to an intermediate branch; a PR into the release branch from `<src>` when content-trivial, otherwise from a promotion branch only where CI raises the required check for it), the back-merge, and *Escalating a stop*. The PR body carries the commit range, the gate evidence and whatever release notes the repository's own `AGENTS.md` requires. `engineering`'s citation of `promote` → *The loop* step 3 resolves there through the body's pointer.
- `AGENTS.md` *Repo principles* gains the release-notes rule for this plugin's own release hop: a row per file a release adds to a consumer's tree through `/harness:hydrate`, naming its path, what puts it there and what a consumer that pins that set must do; each file hydration stops writing, with its removal as the consumer's step; and a release that adds nothing says so. Consumers' runs no longer read it.
- `skills/promote/evals/evals.json` holds eleven behaviour cases, one per cut the classified list said could change behaviour, beside the existing `triggers.json`.

The builder re-classified items on the ticket with reasons. The six claims the list left to #847 were classified here, because #847 scripted park-branch handling instead of the landing's gate-reuse decision. The rung-5 clause moved from *Restates* back to keep after eval 11 regressed without it, and the release-hop PR body gained its pointer to the repo's own release notes after eval 10 regressed with the rule moved. None of the *Enforceable* candidates (`train-fit.js`, `train-attribute.js`, `train-record.js`, a content-trivial helper, a CLI on `harness-config.js`) was built, so the train's prose moved close to verbatim, and umbrella #843 asks whether to file them. Deleting the train report's copy in `routine` and the branch-model copy there is out of this ticket's scope.

Held by direct review against the classified list (ADR 0019), by `git grep` for every moved heading and every `promote` citation outside the skill (each resolves, or is history under `specs/`), and by the with-and-without eval comparison posted on the ticket. The arms were sonnet sub-agents reading each arm's tree, because `claude -p` was not signed in on the build host, graded blind; the trigger evals ran as a routing proxy over every skill's description, with identical routing in both arms. Most cases are one sample per arm.

**Left as built**, noted at review and not blocking:
- The train's step 11 lost "a failing test the tip does not have came with the candidate, so it counts as green at the tip". The list classified it as restating `worktree-isolation` → *A red base*, which says to run the failing tests at the tip but not what a test absent there means. A train is left to infer it, and inferring it wrong reads a batch red as a red base.
- `skills/build/references/run-state.md` still says `skills/promote/SKILL.md` names the residual of a fix made after the review. Stage 3 now implies it, through the fix large enough to want a reviewer, without naming it.
- `references/train.md` runs past 300 lines with no table of contents.

**Version class.** The test is whether a call that used to complete now blocks, or the reverse. No command, argument or refusal reason changes: every step a run took is still in the body or behind a pointer the run reads first, and the release-notes rule left consumers' runs by design without stopping any. The candidate carries `38.0.0` against the released `37.10.0` (`scripts/plugin-version.js` reports `already-ahead`), and this review raises nothing.

### #853: the `authoring` skill audit, applied, as built

`simple`. Skill text, three new references behind pointers, two references trimmed, three citers repointed, and five eval cases. No code.

- `skills/authoring/SKILL.md` keeps the type table (now naming `paths.proposals` and `paths.features`), *What every spec shares*, the breakdown-item rule, the ticket-identifier half of *Grounding*, the law-1 lead-in and the evidence rules under *Acceptance criteria*, and the two lane rules under *Choosing assurance*. What restated the spine, `engineering`, `templates/change.md`, `templates/proposal.md` or `templates/decision.md` is gone: the lifecycle sentence, both section lists, the decision-recording rules, the lane table, the upgrade-only and protected-area sentences, and the builder's descope rule, which `engineering` carries in its criterion paragraph. *Reference specs* now names `templates/infrastructure.md` and `templates/architecture.md`, not a `harness.yaml` path neither config declares. *Choosing assurance* points to the spine's *Lanes* and still says the lane is chosen by the blast radius of the diff. The evidence-line rule now names the gate and a direct read as classes too.
- Every heading other files cite stays as a stub that says when to load the reference holding the moved text: *Proposal spec* → `skills/authoring/references/proposal.md` (Not doing, both levers, the four-dimension order, separable or sequential, one owner per deletion, shared operands, orphans, cross-cutting rules); *Grounding — measure it, do not recall it* → `skills/authoring/references/grounding.md` (design claims, falsifying instruments, completeness and per-claim negatives, decision negatives read from `paths.decisions`, guards over touched files, stated numbers, watched mechanisms, decision citations at filing); *Feature spec* → `skills/authoring/references/as-built.md` (what an entry carries and leaves out, and no enumerated set the code owns). *Decisions live in the spec they govern* and *The same obligation binds whoever amends someone else's ticket* stay as headings with their rule in one sentence.
- `skills/authoring/references/decisions.md` keeps only the roles a decision binds and the pointer direction, and defers shape, placement, supersession and the `paths.decisions` bar to `templates/decision.md`. `references/prose.md` drops its location rationale. `references/conditional-sections.md` → *Watchlist trigger* points to `templates/change.md` and `architecture`.
- `skills/review-discipline/references/certifying.md` cites `authoring` → `references/as-built.md` for an entry's shape. `.claude/rules/design-system.md`, `templates/rules/design-system.md` and `skills/design-system/assets/AGENTS.md` cite `authoring` → `references/prose.md` in place of an `authoring` → *Prose* section that did not exist.
- `skills/authoring/evals/evals.json` gains cases 4 to 8: per-claim and decision negatives, a breakdown ordered by cost of being wrong, an as-built entry that leaves history out, an amendment that edits the criteria, and a builder who does not descope silently.

**Differences from the classified list**, re-classified on the ticket with reasons. The law-1 lead-in stays, and the blast-radius sentence survives the lane table's deletion, after eval case 3 regressed without them. The as-built no-bare-count rule is deleted as restating `review-discipline` → `references/certifying.md` → *Record reality*, so `references/as-built.md` points there instead of carrying it. The builder-descope rule is deleted as listed; eval case 8 scores below baseline with `authoring` alone and matches it with `engineering` loaded, which is the builder's skill. None of the *Enforceable* candidates was built, and the template headings for *Lifecycle sweep* and *Instrument replacement* were not added.

Held by direct review against the classified list on the ticket, by `git grep` for every `authoring` → citation and every moved rule's name outside `specs/` and `assessments/` (each citation resolves, and no shipped file cites a moved rule by name), and by the with-and-without eval comparison posted on the ticket, one sample per arm unless noted there, graded blind.

**Left as built**, noted at review and not blocking: *The same obligation binds whoever amends someone else's ticket* now follows *Nor is a file list*, so "the same obligation" has no antecedent in the body. The sentence still states the rule whole, and three files cite its heading words.

### The cycle's version class: minor, no raise, for #853

No command, argument or refusal reason changes. Every obligation the body dropped is carried by the spine, a template, `engineering`, `review-discipline`, or a reference behind a pointer, and every cited heading resolves. The candidate carries `38.0.0` against the released `37.10.0`, and this review raises nothing.

### #861: the release hop computes role resolution and content-triviality, as built

`complex`. A command line on the shared configuration reader, one new dependency-free script, and the release hop's prose calling both in place of the two hand procedures.

- **`scripts/harness-config.js`** gains `branch <word>` after `module.exports`, with its contract under *Interface surface*. `ROLE_KEYS` holds the three canonical role keys, and a word resolves to `declaredBranches`' value only where it is one of them and the repo declares it. Any `onUnreadable` call refuses at exit 2 rather than falling back to the literal word, because the literal `release` names the wrong branch in a repo whose release branch is `main`. The exports stay `declaredBranches`, `declaredPaths` and `declaredCadence`.
- **`scripts/content-trivial.js`** is CommonJS beside `harness-config.js` under `scripts/package.json`, with its contract under *Interface surface*. `run` resolves both refs to commits, runs `git merge-tree --write-tree --no-messages`, reads merge-tree's exit 1 as a conflict, and compares the first line of its output with `<src>^{tree}`. A `<dst>` that carries a release merge commit `<src>` never received, or a hotfix whose change `<src>` already holds, answers `true`.
- **`skills/promote/references/release-hop.md`.** *Argument resolution* names the `branch <word>` command in place of the two-rule hand procedure, and says exit 2 stops the hop. *The loop* step 4 keeps the content-trivial definition and names the `content-trivial.js` command over `origin/<dst> origin/<src>`, the refs step 1 fetched, with exit 2 stopping the hop as step 2's conflict does. The rest of the hop is unchanged.
- `.claude/rules/scripts.md`'s shipped-JavaScript list, `scripts/package.json`'s note and a row in `specs/harness-assumptions.md` name the new script, and that file's `harness-config.js` row names the command line.

Held by `tests/unit/test_release_hop_scripts.py`, which runs the command over fixture configs (block and flow spellings, no `branches:`, an unparseable block, a missing `--repo`, usage) and the script over a temp checkout (behind, own content, a content-free merge commit, content the source already carries, a conflict, unresolvable refs, outside a checkout, usage), and checks that requiring the reader prints nothing and exports the three readers.

**Differences from the change spec.** The ticket's *Design* section, written by the builder because no `architect` could be dispatched, adds AC-1b: an unreadable configuration source makes `branch <word>` exit 2 with nothing on stdout. It also fixes exit 3 and 64 for both commands, and keeps `scripts/promotion-step.sh`'s own pre-condition (D5): its predicate, that `<dst>` contributes nothing relative to the merge base, refuses a `<dst>` carrying content `<src>` already has, which the helper answers `true`, and that is the safe direction for an unattended nightly whose contract `tests/unit/test_promotion_step_script.py` already holds.

**Left as built**, noted at review and not blocking:
- `content-trivial.js`'s `topLevel` checks only that `--repo` exists, so a `--repo` naming a file exits 3 (`spawnSync git ENOTDIR`) where its header promises exit 2 for a directory in no checkout. The `branch` command checks `isDirectory()` and exits 2 for the same input.
- The script resolves both refs before it runs `merge-tree`, and `rev-parse` accepts `--end-of-options` only from git 2.30, so on a git older than that the "too old" case reports as an unresolvable ref at exit 2 instead of exit 3. The hop stops on both.

**Version class.** The test is whether a call that used to complete now blocks, or the reverse. Both commands are new, and the hop stops in two new places: a conflict, which step 2 already stopped on, and a configuration source the shared reader cannot read, which the spine already makes not a declaration because every skill reads `harness.yaml` through that reader. The candidate carries `38.0.0` against the released `37.10.0` (`scripts/plugin-version.js` reports `already-ahead`), and this review raises nothing.

### #858: the test-lock coverage report and hand-back check, as built

`complex`. One new script, the hook's declaration logic extracted and exported, and two `build` bullets rewritten to run the script.

- `scripts/lock-coverage.js --repo <dir>` prints one JSON line, `{"declaration": <state>, "ungoverned": [...]}`: the tracked files (`git ls-files -z`) that are test-shaped and not governed, sorted. A file is test-shaped when its basename matches `*.test.*`, `*.spec.*`, `test_*` or `*_test.*`, or a directory above it is named `tests`, `test` or `__tests__`. The script's `SHAPED_BASENAME` and `SHAPED_DIRECTORY` are the one home of that pattern; `skills/build/SKILL.md` no longer states it. The state is `ok`, `absent`, `unreadable` or `unusable`, and in every state but `ok` nothing is governed, so every test-shaped file is listed. This form exits 0 whatever it reports.
- `--changed <a> <b>` prints `{"declaration": <state>, "changed": [...]}`, naming every governed path that `a` carries and `b` modifies or deletes (`git diff --name-only --no-renames --diff-filter=a`), and exits 1 when the list is non-empty. A path `b` adds is never named, because it was not frozen at `a`. That is narrower than the hook, which outside the `fix` lane also refuses creating a governed file under a lock. With renames off, a moved governed test is named by the path it left. A declaration that is not `ok` governs nothing, so this form then exits 0 and the printed state says why.
- Both forms read the declaration from `--repo`'s working tree, where the hook reads it, never from commit `a`. Exit 2 is a refusal printed as `{"case": ...}` (`not-a-work-tree`, `unresolved-commit`); 3 (could not run) and 64 (usage) write to stderr only.
- `hooks/test-lock-guard.js` gains `declaration(config, top)`, returning `{state, roots, globs, source}`, and exports it with `governs`. The script requires both, so the governed set has one definition. `governedSet` takes its state from `declaration` and keeps its `failOpen` notices and return values, so what the hook refuses and what it prints are unchanged. `main()` runs only when the file is the entry point (`require.main === module`), so requiring the hook reads no stdin and writes nothing.
- `skills/build/SKILL.md` → *2. Build*: the *You are the builder* bullet takes a `dev`'s result by fast-forward only once `lock-coverage.js --repo <worktree> --changed <dispatched> <returned>` exits 0, and the *Tests first, checks, then lock* bullet runs the report form and puts what it prints in the hand-off.
- `.claude/rules/scripts.md` (*Language and dependencies*) and the `//` key of `scripts/package.json` name `scripts/lock-coverage.js` in the shipped, dependency-free JavaScript set.

Held by `tests/unit/test_lock_coverage_script.py`, which runs the script under node against temporary repositories covering each test-shaped pattern, each declaration state, both `--changed` outcomes, a governed test moved out of the governed set, and the refusal and usage exits; and by `tests/unit/test_test_lock_hook.py`, unchanged by this ticket, for the hook's own behaviour. At review over tree `8bb7755a`, forcing the hook's `governs` to return `false` turned four of the script's tests red, which is the evidence that the script reads the hook's predicate rather than its own.

**Left as built**, noted at review and not blocking:
- The `build` bullet reads any non-zero `--changed` exit as a changed frozen test that returns the run to `tests`, although exits 2, 3 and 64 name no test.
- `governedSet`'s docstring still says "the call here passes a reporter"; that call now sits in `declaration`.
- `specs/harness-assumptions.md` has a row for each other shipped script and none for `lock-coverage.js`.

### The cycle's version class: minor, no raise, for #858

The change adds a script and changes no existing command, argument or refusal reason: the hook refuses exactly what it refused, and the `build` steps it rewrites keep their outcomes. The candidate carries `38.0.0` against the released `37.10.0` (`scripts/plugin-version.js` reports `already-ahead`), and this review raises nothing.

### #859: the claim line and the claim status, scripted, as built

`complex`. One new shipped script, one new reader export, and the tracker's claim passage rewritten to call the script. `scripts/claim.js` owns the claim format, the status vocabulary and the exit codes; its header comment states them.

- `claim.js line --run <id> --branch <b>` prints the claim comment body: the run, the instant taken (UTC, to the second, `Z`), the branch, and `host: <name> <boot id>`. The name is the host name up to its first dot. The boot id is `/proc/sys/kernel/random/boot_id`, else `sysctl -n kern.bootsessionuuid`, trimmed; where neither reads non-empty, the line is `host: <name>`. The CLI always reads the real host. The exported `hostLine(sources)` takes stub sources and is what the tests drive.
- `claim.js status` takes the claim comment's own timestamp, the ticket's state, `--held`, `--parked` (a `park` comment later than the claim) and the claim's `host:` line, and prints one JSON line. With no `--claimed-at` the status is `none`. With one, the state (one of the contract's ticket states), held and parked are all required, so an omitted fact is a usage error. The answer is decided in this order: a later park, a hold, or a state other than In Progress and In Review gives `released`; otherwise an age below `loop.cord_claim_minutes` gives `live`, and an age at or above it gives `stale`. A timestamp ahead of the clock counts as age 0. `fresh` is true only for `live` where the given `host:` line, trimmed, carries a token after the name and equals this host's line (the exported `sameBoot`).
- Both commands read the bound before anything else, through `declaredLoop(top, onUnreadable)` in `scripts/harness-config.js`, which reads the `loop:` map over every configuration source, as `declaredBranches` and `declaredPaths` do. A missing key answers `undeclared`, as JSON on stdout with exit 2, for `line` as well as `status`. An unreadable source or a value that is not a positive whole number answers `invalid` in the same way.
- `skills/tracker/SKILL.md` → *The andon cord*, at *Starting or resuming a ticket claims it*, names both commands and gives the meaning of each status and of `fresh`. `released` is new vocabulary there. `skills/tracker/references/claims.md` names the script as the source of the boot id and of freshness. `.claude/rules/scripts.md`, `scripts/package.json` and `specs/harness-assumptions.md` list the script.

Held by `tests/unit/test_claim_script.py`, which runs the CLI against a fixture checkout per case, drives `hostLine` and `sameBoot` directly, and reads this repo's own bound in `test_this_repo_declares_its_bound`. `EXPECTED_EXPORTS` in `tests/unit/test_retired_enforcement_surface.py` names `declaredLoop`.

**Differences from the change spec:** none in the contract. The builder wrote the design on the ticket because no `architect` could be dispatched, and the review accepted it. Its decision that `released` outranks `stale` changes what two readers see. An old claim on a parked In Review ticket reads `released`, so it is not among the claims `work-discovery` → *Stale runs* reports as stale or absent; only a repo with a `cadence:` writes `park` comments. An old claim on a ticket back in Todo also reads `released`, so a run that claims it names no superseded claim.

**Left as built**, noted at review and not blocking: the comment above `EXPECTED_EXPORTS` in `tests/unit/test_retired_enforcement_surface.py` names the consumers of the three earlier exports and not `declaredLoop`'s.

### The cycle's version class: minor, no raise, for #859

The change adds a script and a reader export, and no existing command, argument or refusal reason changes. The candidate carries `38.0.0` against the released `37.10.0` (`scripts/plugin-version.js` reports `already-ahead`), and this review raises nothing.

### #860: the landing train's gate fit is computed by `train-fit.js`, as built

`complex`. One dependency-free script, and step 9 of the train calls it in place of choosing and comparing gates in prose.

- **The script**, `scripts/train-fit.js`, is CommonJS under `scripts/package.json`, with its contract under *Interface surface*. It reads every instant through the `INSTANT` grammar `scripts/landing-window.js` now exports, so the two scripts agree on what an instant is. It considers the train's own gates first, latest `ended` first, then one record: the line with the latest `departure` on the first item of `boarded` not spelled `park/<name>`, counted only where that line's gate gives `started`, `ended` and `carried`, so an older line never stands in. The comparable gate is the first whose every carried item is in `candidate` and not in `landed`, and `rejected` lists each one before it with what it carried that the candidate lacks. A killed gate counts as its running time. `no-fit` where `closes` minus `now` is no longer than the comparable gate's running time, `fits` where it is longer, `no-record` where nothing is comparable. `timeout_seconds` is twice the comparable gate, rounded up to a whole second and capped at `--host-max`, only where the train ran that gate `green` and its carried set equals `candidate`; `--host-max` otherwise, `no-record` included.
- **`skills/promote/references/train.md` step 9** names the command, what its input carries and what each exit does: 1 runs no gate and leaves tickets parked as `missed`, 0 runs the gate, and any other exit runs no gate and leaves tickets parked as `stopped: fit refused`, the report carrying the `case` or the stderr. The gate's timeout is the `timeout_seconds` printed. The policy stays in step 9: with no comparable gate the gate runs, nothing stands in for one, a comparable gate, a killed one included, is a lower bound, and the operator's "gate anyway".
- `.claude/rules/scripts.md`'s shipped-JavaScript list, `scripts/package.json`'s note, a row in `specs/harness-assumptions.md`, and an expectation on case 1 of `skills/promote/evals/evals.json` name the script.

Held by `tests/unit/test_train_fit_script.py`, which runs the script under node over fixture input files, with a second set of durations so a hardcoded answer fails.

**Differences from the change spec.** None to the criteria. The ticket's *Design* chose a new script over a `--needs` mode on `landing-window.js`, which *Approach* left open, and added usage refusals for an unknown or repeated flag and a `--host-max` that is not a positive whole number.

**Left as built**, noted at review and not blocking: step 9 asks for the `train:` lines on "the oldest ticket this train carried", while the script reads the oldest ticket in `boarded`. The two differ only where the oldest boarded ticket was ejected at merge before the first gate. A caller that then passes the carried ticket's lines gets `no-record`, which runs the gate.

### The cycle's version class: minor, no raise, for #860

No command or argument a consumer calls changes. The one new stop, `stopped: fit refused`, needs the input the train builds to be malformed or the script to be unable to run. The candidate carries `38.0.0` against the released `37.10.0` (`scripts/plugin-version.js` reports `already-ahead`), and this review raises nothing.

### #857: `/harness:hydrate` copies the comment check into a consumer, as built

`complex`. One hydrate step rewritten, one audit check, a dated amendment to ADR 0022 point 1, and the prohibition's restatements narrowed to name the one exception. The detector is unchanged.

- **The copy.** `skills/hydrate/SKILL.md` step 9, at *Offer the comment check either way, as a copy the repository's gate runs*, writes `scripts/comment-check.cjs` on request: the plugin's `scripts/comment-check.js` with one line inserted after the shebang, `/** harness@<version>: a copy of the plugin's scripts/comment-check.js, written by /harness:hydrate, which refreshes it. Edit the plugin's, not this. */`, `<version>` from the plugin manifest. The step gives the write as a `head`/`printf`/`tail` recipe with the stamp double-quoted, so deleting line 2 returns the plugin's bytes exactly. Nothing else is written: no `harness-config.js`, no `scripts/package.json`. The `.cjs` name keeps the copy CommonJS under a root `"type": "module"`, and the offered gate line, `node scripts/comment-check.cjs --repo . --base origin/<integration>`, passes `--base`, so the detector never reaches its one `require` of `harness-config.js`, which sits inside the no-base branch of `main`. The stamp is a `/**` block, which the keep-list keeps, so the commit adding the copy passes its own check.
- **States.** Step 1's read pass now includes whether `scripts/comment-check.cjs` exists and whether line 2 is the stamp. Step 9's table takes one row per state: a stamped copy is `rewritten` from the current plugin without a question, whatever version it names; an absent path is offered, `written` on acceptance, and on decline `retained` with "offered, declined" and the plugin-root line `node <plugin-root>/scripts/comment-check.js --repo .` offered instead; a file at that path without the stamp is the repository's, an acceptance onto it is `blocked` naming the path, and a decline is `retained`. Nothing records a decline, so a later run with no stamped copy offers again.
- **The audit.** `skills/hydrate/references/audit.md`, bullet *The comment-check copy*: where line 2 is the stamp, `sed 2d scripts/comment-check.cjs | cmp - <plugin-root>/scripts/comment-check.js`. Different bytes are drift, reported with the stamp's version, the manifest's version, `cmp`'s first differing byte, and re-running `/harness:hydrate` as the fix. Same bytes are no finding whatever the stamp says. No stamp, or no file, is left out of the report.
- **The decision.** `specs/decisions/0022-plugin-only-shape.md` point 1 carries *Amended 2026-12-09 (#857) — the comment check, the one refreshed executable*, bounding the exception to that one file, owned by its stamp the way the `spine:generated` region is owned by its markers, with drift reported by the audit and never by the consumer's gate. Its index line in `specs/architecture-principles.md` names the amendment.
- **Restatements narrowed** to name the exception: the hydrate `description`, step 9's *Write no gate asset into the repository, with one exception*, step 10's ownership sentence, *What this never does*, `skills/engineering/SKILL.md` at *A contract a consumer-owned file participates in ships with its migration*, `README.md` at *It writes no gate.*, `skills/design-system/SKILL.md`'s ownership sentence, and `.claude/rules/scripts.md`, which also states the constraint a detector change must keep: `harness-config.js` loads only when no base is passed.

Held by `tests/unit/test_comment_check_copy_runs_standalone.py`, which builds an ESM consumer holding only the stamped copy under `scripts/` and asserts the copy's exit equals the plugin detector's over the range that adds the copy (0), a range adding a comment (1), and an unfetched base (2). At review over tree `261882dc`, a top-level `require` of `harness-config.js` inserted into the detector turned two of the four red. Step 9's recipe and the audit's `cmp` are prose run by an agent; at the same review the recipe, run on the real detector with `38.0.0`, round-tripped to the plugin's bytes under `sed 2d`, and a one-byte edit to the copy made `cmp` exit 1.

**Differences from the change spec.** None to the criteria. The builder wrote the *Design* on the ticket because no `architect` could be dispatched, and the review accepted it. The restatement sweep reached two files the spec did not list, `skills/design-system/SKILL.md` and `.claude/rules/scripts.md`.

**Left as built**, noted at review and not blocking:
- `skills/hydrate/SKILL.md` → *The one rule every step obeys* still calls replacing the `spine:generated` region "the one rewrite the plugin makes inside a consumer's tree" and says "Nothing else is ever rewritten"; step 9 now rewrites the stamped copy too. The quoted rule itself holds, since the stamp is the positive identification.
- `AGENTS.md` → *Repo principles*, the release-notes bullet, names a seeded rule and a skill-attached asset as what hydrate creates in a consumer's tree and does not name `scripts/comment-check.cjs`, which hydrate now writes on request and refreshes on every run. The next release hop's notes owe it a row.
- `specs/harness-assumptions.md`'s row for `scripts/comment-check.js` retires it "with the hook and with every gate that runs it" and names neither the consumer copy nor the audit check that compares against it.
- Step 9's table reports a stamped copy `rewritten` even when its bytes already equal the plugin's, where the report vocabulary's `retained` covers "already current".

### The cycle's version class: minor, no raise, for #857

Nothing a consumer runs is refused that was not refused before: hydrate writes the copy only on acceptance, and `blocked` covers only an acceptance onto a repository's own file at that path. The candidate carries `38.0.0` against the released `37.10.0` (`scripts/plugin-version.js` reports `already-ahead`), and this review raises nothing.

### #862: the run-state writes, scripted, as built

`complex`. One dependency-free script that is now the only writer of `.harness/run.json`, one export added to the test-lock hook, and the hand-write instructions in `/build` replaced by the command.

- **The script**, `scripts/run-state.js`, takes one command: `set key=value … [--repo <dir>]`. It resolves the file as `<git rev-parse --show-toplevel of --repo, default the working directory>/.harness/run.json`, which is where `hooks/test-lock-guard.js` looks, and exits 3 outside a checkout. It reads the file if present, applies each pair, stamps `updated_at` (UTC, to the second, `Z`), and writes the whole object atomically through a temporary file in `.harness/` and a rename, creating `.harness/` where absent. A file made from nothing starts at `version: 1`. Keys already in the file that the script does not know are carried through untouched. The written object is printed on stdout as one JSON line. Exits: 0 written; 2 refused, with `{"status":"invalid","reason":…}` on stdout and the file's bytes, or its absence, unchanged; 3 could not run; 64 usage (no `set`, no pair, a malformed `key=value`, a key or `--repo` given twice, an unknown flag).
- **One spelling for each rule.** The supported version is the hook's own `SUPPORTED_VERSION`, now exported beside `declaration` and `governs`. The accepted keys are the rows of the *Fields* table in `skills/build/references/run-state.md` and the stage names are the fenced block under its `## Stages`, both read from that file next to the script at each run; where either cannot be read the script exits 3 and accepts nothing. A key the table does not name is refused at exit 2, so a misspelt `tests_locked` cannot leave the lock off, and `updated_at` is refused as an argument.
- **What it checks.** The fields the run declares about itself are typed: `version` the supported one, `ticket` a non-empty string or `null`, `lane` `fix`/`change`/`feature`, `stage` the vocabulary, `tests_locked` `true`/`false` as a JSON boolean, `base_commit` a lower-case hex oid, `engine` `claude`/`codex`. Every other field the table names, which today means `reviewed_tree`, `verdict` and `review_cycles`, is written as given: `null`, `true`, `false` and a whole number of up to fifteen digits without a leading zero take their JSON type, and anything else stays text. The source names none of those three fields and never judges their values, which is how it stays inside ADR 0022 point 3. The existing file and the result are both checked: a JSON object, at the supported version, with every typed field well typed. Anything else is refused.
- **The prose.** `skills/build/SKILL.md` step 8 names the command, says never by hand, and leaves `reviewed_tree` to `git write-tree` in the caller. In `run-state.md`, *Fields* opens with the command, the table keeps each field's meaning and drops its type column, *Only the orchestrator writes this file* says it writes only through the script, the `tests`/`implement` paragraph and the *Resume* table's `implement` row give the command, and *Malformed* says the script exits 2 over such a file. `references/ejected.md` step 3 reaches the command through step 8. `.claude/rules/scripts.md`'s shipped-JavaScript list, `scripts/package.json`'s note and a row in `specs/harness-assumptions.md` name the script.

Held by `tests/unit/test_run_state_script.py`, which runs the script under node against fixture checkouts. AC-3's cases write with the script and run `hooks/test-lock-guard.js` on an edit to a committed test in each lane, expecting a deny with no fail-open, and with `tests_locked=false` expecting none. Two cases copy the script, the hook and `run-state.md` into a fresh plugin root, add a stage or a table row there, and expect the copy to accept it and this repo's script to refuse it. At review over tree `8650af55`, making `tests_locked` parse as text turned six cases red.

**Differences from the change spec.** None to the criteria. The builder wrote the *Design* on the ticket because no `architect` could be dispatched, and the review accepted it as amended on the ticket. The amendment followed a red gate: the first design typed `reviewed_tree`, `verdict` and `review_cycles`, `tests/unit/test_retired_enforcement_surface.py::test_no_shipped_executable_reads_gate_state` refused it, and the run returned to `tests` to drop the four cases that asserted those values were judged. The same amendment moved the field names from the script into the table, which *Approach* did not ask for. Refusing an unknown key on the command line, and typing values at all, are design choices beyond the *Approach*.

**Left as built**, noted at review and not blocking:
- *Malformed* in `run-state.md` lists not JSON, not an object and an unknown `version` as what the script refuses. The script also refuses, at exit 2, an existing file whose typed field has the wrong type, such as `"tests_locked": "true"` or a numeric `ticket`, which a run file written by hand before this change could carry. Its reason calls the file malformed, so the hold and its delete-the-file escape still apply.
- The unjudged fields take any text: `review_cycles=-1` is written as the string `"-1"`, and `verdict=` as `""`.

### The cycle's version class: minor, no raise, for #862

The change adds a script and a hook export. No command, argument or refusal reason a consumer meets changes: the hook reads the file as before. The candidate carries `38.0.0` against the released `37.10.0` on `origin/main`, and this review raises nothing.

### #863: the ledger prune's postcondition is checked by `prune-check.js`, as built

`complex`. One dependency-free script, and the ledger prune's postcondition calls it in place of a comparison by eye.

- **The script**, `scripts/prune-check.js`, is CommonJS under `scripts/package.json`, with its contract under *Interface surface*. `missing` is a pruned id the after read still returns; `extra` is an id the before read returned, not pruned, that the after read does not; `unknown` is a pruned id the before read never returned; `truncated` names each read the caller says did not reach the end. All four are computed on every run, a truncated read included. An id the after read returns that the before read did not is not a finding.
- **`skills/tracker/references/ledger-prune.md`** → *The postcondition is an independent read with something in it that must survive* now requires both reads, not only the after read, to have reached the end, and gives the command, the meaning of each list, and that a failed check reports every id it names. The transport references are unchanged and still name each backend's completeness signal, which the caller passes as `--*-complete`.
- `.claude/rules/scripts.md`'s shipped-JavaScript list, `scripts/package.json`'s note and a row in `specs/harness-assumptions.md` name the script.

Held by `tests/unit/test_prune_check_script.py`, which runs the script under node over fixture id files, one case per list, plus identity over count, whole-id matching after trimming, usage errors and an unreadable file.

**Differences from the change spec.** None to the criteria. AC-1a, `unknown`, was added at design and is on the ticket. The builder wrote the *Design* on the ticket because no `architect` could be dispatched, and the review accepted it.

**Left as built**, noted at review and not blocking: the script calls `Object.hasOwn`, which Node added in 16.9, while `scripts/package.json` declares `node >=14.18.0`. `landing-window.js`, `harness-config.js`, `claim.js` and `train-fit.js` already make the same call.

### The cycle's version class: minor, no raise, for #863

The change adds a script and changes no existing command, argument or refusal reason. The candidate carries `38.0.0` against the released `37.10.0` (`scripts/plugin-version.js` reports `already-ahead`), and this review raises nothing.

### #864: the landing train's failure attribution is computed by `train-attribute.js`, as built

`complex`. One dependency-free script, and step 11 of the train calls it in place of comparing diffs by hand.

- **The script**, `scripts/train-attribute.js`, is CommonJS under `scripts/package.json`, with its contract under *Interface surface*. It resolves the base and every branch to a commit before it reads any diff. A branch's changed paths are `git diff --name-only --no-renames -z` from its merge base with the base to its tip, so what the base changed after the cut is not in it, and a rename lists both of its paths whatever `diff.renames` says. A ticket matches where its diff holds any failing path. Exactly one matching ticket is `named`; none is `none` with `reason: no-match`, and more than one is `none` with `reason: several`. The rule counts tickets, never paths, so failing paths spread over two diffs name nothing. Failing paths are deduplicated and pass through `path.posix.normalize`, which drops a leading `./`; `.`, or a path leaving the repository, is a usage error. Since #868 an absolute path inside the checkout is taken as its repository-relative form and one outside it is the usage error (*#868*, below). A ref starting with `-`, a `--branch` with no ticket or no ref, and a ticket named twice are usage errors too. An unresolvable base or branch refuses as `unresolved`, a branch sharing no history with the base as `no-merge-base`, and a directory in no checkout as `not-a-work-tree`, so a malformed input never answers `none`.
- **`skills/promote/references/train.md` step 11**, bullet *Green at the tip*, names the command with `--base <remote>/<integration>`, one `--branch` per boarded ticket, and one `--failing` per failing test file and per path the failure's output names. Exit 0 `named` names that ticket; exit 0 `none` names nothing; any other exit runs no fallback and pushes nothing, and every ticket not yet landed or ejected is left parked as `stopped: attribution refused`, the report carrying the `case` or the stderr. What the fallback does with a named ticket is unchanged.
- `.claude/rules/scripts.md`'s shipped-JavaScript list, `scripts/package.json`'s note, a row in `specs/harness-assumptions.md`, and case 12 of `skills/promote/evals/evals.json`, the attribution step of a red three-ticket train, name the script.

Held by `tests/unit/test_train_attribute_script.py`, which builds a temporary repository with base `trunk`, so a script assuming `dev` fails, and three ticket branches, two of which change the same path. At review over tree `796d5b72`, dropping `--no-renames` and reading a missing merge base as the base itself each turned one test red.

**Differences from the change spec.** None to the criteria as they stand. The ticket's *Design*, which the builder wrote because no `architect` could be dispatched and the review accepted, replaced the *Approach*'s `--branches <...>` with a repeatable `--branch <ticket>=<ref>`, so the answer names the ticket rather than a ref the caller maps back, and added AC-3, the refusals, and the usage errors for an absolute or escaping failing path.

**Left as built**, noted at review and not blocking:
- Closed by #868. Step 11 passes "each boarded ticket", and by step 11's own wording that includes a ticket step 7 ejected for `merge`, which is not in the candidate. Such a ticket can come back `named`, or turn the one real match into `several`. The fallback's solo gates still catch a red ticket, so what is lost is the attribution, not the ejection. Passing only the tickets in the candidate closes it.
- Closed by #868. Step 11 does not say the failing paths must be repository-relative. An absolute path, as a stack trace prints one, is a usage error at exit 64, which stops the train as `stopped: attribution refused` instead of falling back.

### The cycle's version class: minor, no raise, for #864

No command or argument a consumer calls changes. The one new stop, `stopped: attribution refused`, needs a malformed input or a script that cannot run. The candidate carries `38.0.0` against the released `37.10.0` (`scripts/plugin-version.js` reports `already-ahead`), and this review raises nothing.

### #865: the landing train's `ejected:` and `train:` records are written and read by `train-record.js`, as built

`complex`. One dependency-free script with two modes, and step 13 of the train calls it in place of spelling and parsing both records in prose.

- **The script**, `scripts/train-record.js`, is CommonJS under `scripts/package.json`, with its contract under *Interface surface*. `render` prints a header line, then one `key: value` line per field, a list as `- item` lines beneath its key, and for `red` the tail last inside a tilde fence of at least three, one longer than the longest tilde run in it, with CRLF and lone CR turned into LF and trailing newlines dropped. The headers are `ejected: <cause>` with cause `moved`, `merge` or `red`, and `train: <departure> landed <n>, <why>` with the why held to the grammar `train.md` gives. An ejection also carries `second: yes|no`. A train record carries `closes` and either `gate started`, `gate ended` and `gate carried`, or `gate: none` with the optional `time left` and `comparable gate ran` durations, which `render` refuses beside a gate. `render` refuses an unknown record, cause, why or field, a one-line field that is empty, padded or holds a newline, an empty `files` or `failing`, a non-boolean `second` or `batch_gate`, an `at_tip` other than `pass` or `cord still red`, and a gate missing a field or ending before it starts.
- **`read`** takes a JSON array of comment bodies or `{body}` objects, or an array of such pages, which is what `gh api --paginate --slurp` writes. Input whose first non-space character is `[` or `{` and is not one of those refuses, so an envelope, a Linear `data.issue.comments.nodes` payload, concatenated pages and truncated JSON exit 2 rather than reading as an empty thread. Any other input is read as one record stream. A header is strict and the lines beneath it lenient: a header breaking its grammar goes to `unreadable`, and a hand-written record holding only its header reads with its other fields null. `previous` is the train record with the latest departure, the later in thread order on a tie, and its `gate` has the shape `train-fit.js` takes as `lines[].gate`. `second` is whether any ejection in the thread carries the cause. `two_in_a_row` is whether this train and `previous` both read `landed 0` with a why other than `red base`.
- **`skills/promote/references/train.md` step 13** names both commands, says what `read` takes and that any other JSON refuses, and that exit 2 from either writes nothing for that ticket and reports the `case` and `reason`. The second-ejection hold reads `second: true` and the cord reads `two_in_a_row: true`; what each cause and why means stays in the prose. **Step 9** passes `previous` to `train-fit.js` as the line, with the oldest ticket's id added as its `ticket`.
- `.claude/rules/scripts.md`'s shipped-JavaScript list, `scripts/package.json`'s note and a row in `specs/harness-assumptions.md` name the script. `skills/build/references/ejected.md` reads the cause, branch and tip from the comment and is unchanged, because the record keeps the header and carries `branch:` and `tip:` lines.

Held by `tests/unit/test_train_record_script.py`, which runs the script under node: a round trip per cause and per train-record shape, from a comment array and from a plain stream, CRLF bodies, the header spellings, a header-only record, an unreadable header, the second ejection, two in a row, the latest departure, `previous` passed through `train-fit.js`, the render refusals, the usage errors, a missing file, slurped pages, and the JSON shapes that refuse. At review, the slurped-pages and refusal cases ran red at `faf18c2`, the commit before the fix.

**Differences from the change spec.** None to the criteria as they stand. The ticket's *Design*, which the builder wrote because no `architect` could be dispatched and the review accepted, added AC-5, the render refusals. The review's first cycle narrowed `read` from "any other text is one record stream" to refusing JSON that is not a comment array, a decision recorded on the ticket.

**Left as built**, noted at review and not blocking:
- `train.md` step 13 spells the GitHub comment fetch, `gh api --paginate --slurp repos/<owner>/<name>/issues/<n>/comments`, where the spine's *Tracker dispatch* gives API recipes to the `tracker` transport reference alone. Moving that form into `skills/tracker/references/github.md` under *`open`* and pointing step 13 at it closes it.
- A plain record stream whose first non-space character is `[` or `{`, as a markdown checkbox or link can be, refuses as JSON instead of reading. A thread passed as JSON, the form step 13 names, does not meet this.
- A duration `render` prints in exponent form, below a microsecond or at 1e21 seconds and above, reads back as null.

### The cycle's version class: minor, no raise, for #865

The change adds a script and changes no existing command, argument or refusal reason; the header lines a train already wrote read unchanged. The candidate carries `38.0.0` against the released `37.10.0` (`scripts/plugin-version.js` reports `already-ahead`), and this review raises nothing.

### #866: the queue snapshot and its ranking are computed by `queue-read.js` and `rank.js`, as built

`complex`. Two dependency-free scripts, and `work-discovery` reads the queue and ranks it by calling them instead of computing either by hand.

- **The read**, `scripts/queue-read.js`, is CommonJS under `scripts/package.json`, with its contract under *Interface surface*. It reads GitHub, and Linear since #871 (below). Issue fields come over REST through `gh api`: the open issues paged at up to 100 per page with pull requests dropped; `dependencies/blocked_by` and `dependencies/blocking` read only where `issue_dependencies_summary` counts an open one, keeping the open ids; the parent from `parent_issue_url`, its open children counted from `sub_issues` once per parent. Status and Priority come from the board through `gh project field-list` and `gh project item-list`, joined by issue number on the items whose `content.repository` is the declared repo. `kind` is `bug` from a `bug` label or a `Bug` issue type. **Completeness:** an issue read that stopped at its limit is read once more at twice the limit and is complete when it then returns fewer rows than that. The board read is sized from the `totalCount` it reports: read at `--limit`, and where it returned fewer items than it counts, once more at that count or twice the limit, whichever is larger; it is complete when it holds as many items as it counts, and falls back to the issue read's rule where no count is reported. `complete` is both. **The cord** is `pulled` where an open bug's priority reads back as `P1`, on an incomplete read too; `unreadable` where the issue read or the board call failed or the board declares no Status or Priority field; `incomplete` where a read stayed short; `clear` otherwise. `unpriced` is the open bugs whose ids are not among the priced rows', so a closed issue left on the board hides nothing; it and `stateless` are null where the board is unreadable. **Claims** are read for the cord, stateless and in-flight entries only, and only where `claim.js status` with no claim answers at exit 0; otherwise `claims` carries its answer, `undeclared`, and every `claim` is null. A claim is the latest comment opening `**Claim.**`, its `branch:` and `host:` lines, and the answer `claim.js status` prints for them, with `--parked` true where a comment opening `**Parked.**` is later than the claim (since #868; the label's events are not read). A stateless ticket's claim carries a null status. A failed comments, dependency or sub-issue read is named in `unreadable`.
- **The ranking**, `scripts/rank.js`, is CommonJS under `scripts/package.json`, with its contract under *Interface surface*. It ranks the unheld rows in `--state`. A row with any `blocked_by` goes to `blocked` and out of the order. The rest order by the priority's index in `priorities`, a priority the board does not declare counting as unpriced and every unpriced row after every priced one; then the longer `blocking`; then, inside a group tied on both and only where every row of the group has a parent with a count, the fewer open children; then the lower number. `decided_by` is the first of those keys on which the pick and the runner-up differ, `only` where one candidate is left; `close_out` names the pick's parent and count only where that key decided. `unpriced_passed_over` is every unpriced row the order places after the pick.
- **`scripts/harness-config.js`** exports `declaredTracker(top, onUnreadable)`: the top-level `tracker:` plain scalar and the `github:` map, from `harness.yaml` alone. A `tracker:` that is not a plain scalar reads as null and calls `onUnreadable`.
- **`skills/work-discovery/SKILL.md`**. *The queue* names `queue-read.js`, and for a tracker it refuses, the snapshot is built from `tracker`'s reads with the fields the script's header lists. *Andon* reads `cord`, stops on `unreadable` or `incomplete` naming the read from `unreadable` or `reads`, and names `unpriced`. *Stale runs* reads `in_flight` and `stateless`, and says what to report where `claims` is `undeclared`. *Ranking* names `rank.js`, with `--state Backlog` for the limit step's pull, and reports `unpriced_passed_over` and, where `decided_by` is `close-out`, `close_out`. *A claimed cord*, *What a stopped tick outputs*, *The limit* and *Actionability* keep their judgment.
- `.claude/rules/scripts.md`'s shipped-JavaScript list, `scripts/package.json`'s note and two rows in `specs/harness-assumptions.md` name the scripts, and the export pins in `tests/unit/test_retired_enforcement_surface.py` and `tests/unit/test_release_hop_scripts.py` gain `declaredTracker`.

Held by `tests/unit/test_rank_script.py`, one fixture per `work-discovery` eval 6 to 12 plus the stopped, held, Backlog, close-out, unknown-priority, empty, malformed and usage cases, and by `tests/unit/test_queue_read_script.py`, which runs the read against a fake `gh` placed first on `PATH` that answers from a fixture and logs its calls, and compares each claim's status with a direct `claim.js status` call.

**Differences from the change spec.** None to the criteria as they stand. AC-2, which now covers the board read sized from `totalCount`, and AC-4, whose evidence is now the evals held as fixtures plus the skill body read at review in place of a model re-run, were amended on the ticket during review. The ticket's *Design*, which the builder wrote because no `architect` could be dispatched and the review accepted, still gives every read the twice-the-limit rule under D4; for the board the `totalCount` sizing replaces it. That refines the completeness half of *Decision: An empty cord answer is trusted only where the read shows coverage and completeness*: a board read that returned every item it counts is complete although it reached its limit, because the board holds Done history and its size says nothing about the queue's. Linear and `none` are refused as `unsupported` rather than read, under the ticket's assumption: Linear's transport is a different API and this repo runs on GitHub. The shape of `gh project item-list` and `field-list` output was carried forward rather than measured, because the board is GraphQL-only and the build host refused GraphQL; the tests stub it. On such a host the board read fails, the cord reads `unreadable`, and `rank.js` ranks nothing.

**Left as built**, noted at review and not blocking:
- Closed by #868. `--parked` is read from the `parked` label's latest `labeled` event, where `tracker` → *The andon cord* says a later `park` comment. `park` writes its comment before the label, so the two disagree only where the label is applied without the comment.
- Closed by #868. `skills/tracker/references/github.md` → *Give every one of these reads an explicit `--limit`* still says a row count equal to the limit is a read that stopped, which the script no longer holds for a board read that reports its count.

### The cycle's version class: minor, no raise, for #866

The change adds two scripts and one export and changes no existing command, argument or refusal reason. One stop is new to the tick: a failed per-ticket read (dependencies, sub-issues, comments, events) is named in `unreadable`, and `rank.js` then ranks nothing. Judged major, it would need no raise either: the candidate carries `38.0.0` against the released `37.10.0` (`scripts/plugin-version.js` reports `already-ahead`), already the next major, and this review raises nothing.

### #868: the train's attribution input and the queue read's park release, as built

`simple`. Three repairs to contracts #864 and #866 left disagreeing with their callers.

- **`skills/promote/references/train.md` step 11** opens with the rule that a failing test the integration tip does not have came with the candidate, so it counts as green at the tip. Its *Green at the tip* bullet passes `train-attribute.js` each ticket step 7 did not eject, rather than each boarded ticket, and the failing paths repository-relative, saying the script takes an absolute path inside the checkout as its repository-relative form and refuses one outside it.
- **`scripts/train-attribute.js`** takes an absolute `--failing` path inside the checkout as the path relative to `git rev-parse --show-toplevel`, both sides resolved through symlinks via their longest existing ancestor, so a path to a file that does not exist still strips. The stripped form is deduplicated with the relative ones. An absolute path outside the checkout, or the checkout itself, is usage at exit 64, now checked after the checkout is found, so a directory in no checkout answers `not-a-work-tree` first.
- **`scripts/queue-read.js`** sets a claim's `--parked` from any comment opening `**Parked.**`, after leading whitespace, whose `created_at` is later than the claim's. It reads no issue events. `skills/tracker/SKILL.md` → *`park` and `parked`* says `park`'s comment opens `**Parked.**`, as a claim opens `**Claim.**`, because a re-park with the label still on emits no `labeled` event.
- **`skills/tracker/references/github.md`** → *Give every one of these reads an explicit `--limit`* names the board read's exception: it reports a `totalCount`, so its `--limit` is sized from that count and it is short where its rows fall below it.

Held by `tests/unit/test_train_attribute_script.py` (an absolute path inside the checkout, the checkout reached through a symlink, an absolute path outside it) and `tests/unit/test_queue_read_script.py` (a park comment releasing with no later label event, a label event with an unmarked comment releasing nothing, a park comment before the claim releasing nothing). Step 11 and the two tracker sentences are prose, read at review.

**Differences from the change spec.** None to the criteria as they stand. The spec's decision on B4 stands: a park comment written without the `**Parked.**` opening is not recognised, so its claim reads `live` until `loop.cord_claim_minutes` passes and `stale` after, where it read `released` before.

**Left as built**, noted at review and not blocking:
- An absolute path inside the checkout whose first segment begins with `..`, such as `<checkout>/..cache/x.py`, is refused as outside, because the check is a `..` prefix rather than a `..` segment.
- On a POSIX host a Windows-absolute string such as `C:\x\y.py` is no longer usage: it resolves against the working directory and, from inside the checkout, answers `none`. No POSIX gate prints one.

### The cycle's version class: major, raised to `39.0.0`, for #868

`train-attribute.js --failing <absolute path inside the checkout>` was refused at exit 64, which stopped a train as `stopped: attribution refused`, and now succeeds. A call that used to be refused and now succeeds is a changed refusal reason (`review-discipline` → `references/certifying.md` → *The version class*). The candidate carried `38.1.0` against the released `38.0.0`, and this review raised all four version homes to `39.0.0`.

### #871: `queue-read.js` reads a Linear tracker into the same snapshot, as built

`simple`. A repo declaring `tracker: linear` gets the snapshot a GitHub repo gets, and `rank.js` ranks it unchanged.

- **`scripts/queue-read.js`** reads Linear's GraphQL API through `curl`. Access is probed with `viewer { id }` in the order `tracker` → `references/linear.md` → *Accessing Linear* gives: no `Authorization` header, so a credential the host adds answers; then `LINEAR_API_KEY` from the environment; then the key from `env.file`, else `.env` then `.env.local`, read by line with one layer of matching quotes stripped. A key reaches `curl` through its environment and `--variable %LINEAR_API_KEY --expand-header`, never its arguments. The team is the workspace's only one, or among several the one `tracker_address.team` names, as *Resolving the team* says. The queue is that team's issues whose workflow state `type` is `backlog`, `unstarted` or `started`, paged at up to 50; `repo.project` is not read, so the snapshot spans the team. A row is keyed by Linear's integer `number`, with `identifier` and `project` (the issue's project name, or null) beside the GitHub row's fields. State is `Backlog` for `backlog`, `Todo` for `unstarted`, and the state's own name for `started`; priority `1`..`4` is `P1`..`P4` and `0` is null; `kind` is `bug` from a label named `bug` in any case; `held` is any assignee; `blocked_by` and `blocking` are the `blocks` edges in `inverseRelations` and `relations` whose other issue is neither `completed` nor `canceled`, by that issue's `number`; a parent's open children are read once per parent. A read is complete where the connection's last page reports no `hasNextPage`; one that stops at `--limit` is read once more at twice it. Claims come from the issue's comments, by `identifier`. Where no access path answers, or the team or the queue read fails, the cord is `unreadable` with the failed read named in `unreadable`, and `rows` is empty.
- **The snapshot** is built for both backends by one function, `assemble`, so the cord, `unpriced`, `stateless`, `in_flight` and claims are derived identically; the GitHub read passes it the same rows and a comments reader as before.
- **`scripts/harness-config.js`** → `declaredTracker` returns `{tracker, github, tracker_address, env}`, each map read from `harness.yaml` alone and `{}` where undeclared.

Held by `tests/unit/test_queue_read_linear.py`, which runs the read against a fake `curl` placed first on `PATH` that answers from a fixture and logs each call with the header it would send, and runs `rank.js` over the result; by `tests/unit/test_queue_read_script.py`, whose refusal case now names a tracker with no read and whose `declaredTracker` cases carry the two new maps. Read-only against the calibrate workspace at review (candidate `bdff29ba`): exit 0, complete, `rank.js` ranked it; at `--limit 40` the retry at 80 completed it, and at `--limit 20` it stayed short and the cord read `incomplete`.

**Differences from the change spec.** None to the criteria as they stand.

**Left as built**, noted at review and not blocking:
- `repo.project`, which `references/linear.md` names as the queue scope, is not read; no consumer on this backend declares it.
- A `blocks` edge to an issue in another team is kept by that issue's `number`, which can equal a number in this team. `rank.js` reads only whether `blocked_by` is empty.
- The script header's exit-2 line names `invalid` as a GitHub address only; it is also an unreadable configuration or no tracker. `declaredTracker`'s comments name `queue-read.js` as its only caller, and `park-branches.js` now calls it too.

### #872: a park branch named after a ticket id never boards, as built

`simple`. A park branch is a change with no ticket, so the train never lands one whose name carries a Linear id.

- **`scripts/park-branches.js`** takes `--ticket-key <KEY>`, a team key that must start with a letter and carry only letters and digits, given at most once (else usage, exit 64). A branch not on the integration branch whose name after `park/` carries `<key>-<digits>` bounded on each side by the start or end of the name or one of `-`, `/`, `_`, `.`, case ignored, is `id-named`. `landed` still wins, so a landed id-named branch is deleted as before, and `--expect` keeps `gone` and `moved` ahead of both. A repo whose `harness.yaml` declares `tracker: linear` refuses `no-ticket-key` at exit 2 without the flag, before it fetches; any other tracker needs none, since a GitHub id cannot appear in a ref.
- **`skills/promote/references/train.md`** steps 3 and 12 pass `--ticket-key` on Linear, with the team key `tracker` resolved for `parked`. Step 3 reports an `id-named` branch, which step 5 does not board because it boards only `open`, so the operator re-pushes it under a name with no id; step 12 leaves it where it is, as it leaves `open`.

Held by `tests/unit/test_park_branches_script.py`: id-named against slugs that only resemble an id (`bump-node-24`, `recal-7`, `xcal-3`, `cal-docs`), a landed id-named branch, an expected one, the Linear refusal, a GitHub repo with no key, and malformed keys. The train's handling is prose, read at review.

**Differences from the change spec.** None to the criteria as they stand. AC-1 names the tracker's id pattern; the script matches only the team key the caller passes, because a pattern of any letters, a hyphen and digits marks ordinary slugs such as `bump-node-24`.

### The cycle's version class: major, raised to `40.0.0`, for #871 and #872

Two calls change in opposite directions. `queue-read.js` on a `tracker: linear` repo was refused `unsupported` at exit 2 and now answers a snapshot, which changes what a Linear tick does: it ranks with `rank.js` where it built the snapshot by hand. `park-branches.js` on a `tracker: linear` repo, called as before with no `--ticket-key`, answered at exit 0 and now refuses `no-ticket-key`; it gains an argument and an output state. A call that used to be refused and now succeeds, or the reverse, is a changed refusal reason (`review-discipline` → `references/certifying.md` → *The version class*). The counter-argument is that both scripts run from the plugin root and their only shipped callers are ready for them: `work-discovery` already falls back only where the script refuses, and `train.md` passes the key in this release. #868 met the same argument for `train-attribute.js` and was raised major. `declaredTracker`'s wider return reaches no consumer. The candidate carried `39.1.0` against the released `39.0.0`, and this review raised the four homes in `scripts/plugin-version.js`'s `CANDIDATES` to `40.0.0`.

### #873: the train's attribution names a park branch, as built

`simple`. A red batch gate caused by a park branch is named as that park branch's, so the train leaves it out instead of falling back to solo gates, and no ticket is ejected for it.

- **`scripts/train-attribute.js`** takes a repeatable `--park park/<name>=<ref>`, the spelling `park-branches.js --expect` uses. A park branch is a candidate exactly as a ticket is: its diff from its merge base with the base, matched against the failing paths, and the rule still counts candidates, never paths. A `named` answer carries `park` beside `ticket`, one of them null; `matches` is keyed by ticket id or park name. A park branch and a ticket both holding failing paths answer `none` with `reason: several`, so no ticket is named. An `unresolved` or `no-merge-base` refusal carries `park` for a park branch and `ticket` for a ticket. A `--park` name that does not start `park/`, or is `park/` alone, and a `--branch` name that does start `park/`, are usage at exit 64; the latter was accepted before as a ticket id.
- **`skills/promote/references/train.md` step 11**, *Green at the tip*, passes each park branch step 7 merged, with the commit boarding recorded, and says that passing them is what keeps a park branch's red off a ticket. A `named` park branch is left where it is, reported `red`, and the candidate is rebuilt without it — step 6's worktree moved to the integration tip, then steps 7 to 10 once more — rather than sent to the fallback. A red on the rebuilt candidate is attributed again with no second rebuild, and a park branch named there goes to the fallback with the rest.

Held by `tests/unit/test_train_attribute_script.py`: a path in only a park branch's diff names it with `ticket: null`; a ticket is still named with `park: null` beside a park branch; a park branch and a ticket both holding failing paths answer `several`; park branches alone suffice; an unresolvable park branch refuses carrying `park`; and malformed `--park` usage. All but the usage cases fail against the script at `a69eb670`, which refuses `--park` as an unknown argument. Excluding park branches from the match count kills the `several` and naming cases at review. Step 11 is prose, read at review.

**Differences from the change spec.** None to the criteria as they stand. Criterion 3 is met in the script rather than in a separate prose rule: the train ejects on the batch's evidence only a named ticket, and a park branch holding a failing path means no ticket is named.

**Left as built**, noted at review and not blocking:
- Step 10's one retry and the park rebuild are separate budgets in the prose, but step 11 does not say whether step 10's retry is spent or fresh on the rebuilt candidate.
- No test passes `--branch park/<name>=<ref>` or `--park park/=<ref>`; both are usage at exit 64 when run by hand.

### The cycle's version class: major, raised to `41.0.0`, for #873

`train-attribute.js --park` was refused at exit 64 as an unknown argument and now answers; `--branch park/<name>=<ref>` answered at exit 0 and is now usage at exit 64; and `named` gains a `park` key. A call that used to be refused and now succeeds, or the reverse, is a changed refusal reason (`review-discipline` → `references/certifying.md` → *The version class*). The counter-argument is that the script runs from the plugin root and its only shipped caller, `train.md` step 11, passes `--park` in this release and never passed a park name through `--branch`. #868 met the same argument for this script and was raised major. The candidate carried `40.1.0` against the released `40.0.0`, and this review raised the four homes in `scripts/plugin-version.js`'s `CANDIDATES` to `41.0.0`.

### #878: Native checkout isolation and hook retirement

`skills/worktree-isolation/SKILL.md` under *Creating the worktree* reuses a
host-provided isolated checkout, including a dedicated hosted clone. A fresh
build checks the fetched integration tip before grounding the spec, and a
session in a shared checkout creates a Git worktree at the intended commit.
`skills/build/SKILL.md` sets up isolation before grounding and cuts the task
branch afterward. Handoffs and resumes use the task commit. Under *Cleanup*,
the host manages its worktrees and the run checks manually created worktrees
for unsaved work before removal.

The plugin retires the workflow-location advisory. The hook registrations in
`hooks/hooks.json`, `hooks.json`, `settings/harness.json`, and
`.claude/settings.json` carry the surviving hooks. The host compatibility,
advisory delivery, fail-open, and module-type tests retain their coverage of
those hooks. `tests/unit/test_landing_page_inventory.py` derives the public
hook inventory from the tracked tree.

### #880: the comment check reads numbered history in documentation

`scripts/comment-check.js` reports the first added reference-bearing line in a
documentation unit. Rust documentation runs stay separate from ordinary
comments and the block scanner honours nested delimiters. Python recognises the
opening string expression of a module, class or function. The hook and both CLI
forms share the remedy to state the contract without the number and put the
history in the commit body.

JavaScript, TypeScript and JSX use the bundled Babel parser's comment spans.
Where syntax recovery produces no spans, the lightweight scanner still checks
ordinary comments and the documentation rule is skipped on that side of the
comparison. The stamped copy keeps the byte-for-byte shape described in #857.

Held by `tests/unit/test_comment_check_script.py`,
`tests/unit/test_comment_check_copy_runs_standalone.py` and
`tests/unit/test_comment_guard_hook.py`. The parser and fallback follow the
operator's design decision on #880.

**Version class.** Major, `42.0.0`. The stamped CLI now exits 1 for a range
adding numbered documentation that previously passed.

### #883 — `/build` refreshes dependencies before review

`skills/build/SKILL.md` step 3 runs `commands.install`, where declared, in the
candidate's worktree after merging the integration branch and before dispatching
the reviewer. The install gives the reviewer the dependencies declared by the
merged tree. The sequence follows the change spec and is checked by direct prose
review.

### #885 — Ticketless park branch names are checked before push

The *Parked* instructions in `AGENTS.md` and `templates/spine.md` require
writers to run `scripts/park-branches.js --check-name` with the exact push
destination and require exit 0 before pushing. Writers on Linear resolve and
pass the team key through the tracker. An `id-named` refusal tells the writer
to remove the ID from the slug and check the replacement.

The local command reads the checkout's tracker declaration and uses the
train's whole-ID predicate without reading remote refs. It returns JSON for
success and operational refusals. Usage errors exit 64 and write to stderr.
`tests/unit/test_park_branches_script.py` holds the local and listing
contracts. Both *Parked* instructions follow the change spec.

**Version class.** Major, `43.0.0`. The CLI accepts `--check-name`, which
previously returned an unknown-argument error.

### #888 — Skills dispatch general-purpose agents

Under *Roles* in the spine, only independent review keeps a native profile
(`agents/reviewer.md`). Claude Code takes the other roles’ models and effort
from the dispatching skill. Other hosts omit both. General-purpose agents
inherit session tools, so their briefs set the limits on writes.

`skills/build/SKILL.md` gives the architect the verified, idle builder checkout
to read without a shell. The dev takes the named commit in a separate worktree.
The steward in `skills/assess/SKILL.md` and the read-only audit in
`skills/hydrate/SKILL.md` step 12 share the caller’s checkout.

The Claude Code dispatch probes on #888 followed the design.
`tests/unit/test_spine_template_parity.py` and
`tests/unit/test_landing_page_inventory.py` cover spine and inventory drift.

**Version class.** Major, covered by `43.0.0`. Direct calls to the removed
Claude Code profiles no longer resolve.

## Cross-references

- `specs/harness-assumptions.md` — one row per hook, script, skill and agent: what it assumes the model cannot do, and the test that would retire it. Read at every model or host release.
- `specs/infrastructure.md` — the operational record this feature's topology section summarises.
- The `guidance-system` record — the registry-era predecessor, retired 2026-08-18 and removed from the tree with `specs/retired/` at #547. In git history.

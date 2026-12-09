---
name: authoring
description: "Use when writing anything a downstream agent or person will read and act on — a proposal, a change spec or ticket body, a design hand-off, an as-built or reference spec, a decision record, a review report, a commit body, a handoff. Covers the shape of the artefact and the prose it is written in: what each spec type must contain, how to ground it in current reality, how to choose its assurance lane, and how to state it plainly. Not for code, structured data, or deciding whether the work should happen — that is the spine's lifecycle."
model: inherit
---
# Authoring

How to write anything a downstream agent reads and acts on. The spine owns the lifecycle; this skill is the craft.

The same discipline covers artefacts that are not specs — a ticket body is a prompt, a hand-off is a brief, an as-built record is a report. Load [`references/prose.md`](references/prose.md) immediately before writing any substantial prose.

## Lifecycle specs — three moments in a task's life

| Spec | Answers | Lives in | When |
|---|---|---|---|
| Proposal | "Should we do this, and how big is it?" | `paths.proposals` | Before it is confirmed work — needs a decision, carries real unknowns, or is too large for one change |
| Change | "What exactly will this one piece of work do?" | The tracker issue | While the work is in flight |
| Feature | "What does the product do today?" | `paths.features` | Permanent, as-built record |

## Reference specs — standing documentation

Reference specs document a standing part of the system and are updated when it changes: an infrastructure spec (`templates/infrastructure.md`) and an architecture-principles spec (`templates/architecture.md`), which extends `engineering`.

## What every spec shares

- *Actionable.* A reader can act without asking: a decider can decide a proposal, an implementer can build a change spec test-first.
- *Design, not just acceptance.* State how it works, not only what the user can do. Criteria check the outcome; the design says how it is produced. A spec with criteria and no design pushes the hard decisions onto the implementer mid-build, where they are made fastest and worst.
- *Scaled to size.* A one-line fix is one line. Depth earns its place, and no TBD stands in for a decision.

## Decisions live in the spec they govern

Load [`references/decisions.md`](references/decisions.md) when writing or superseding a decision; `templates/decision.md` is its shape, and `architecture` decides whether a choice rises to a decision at all.

## Proposal spec

For an idea that is not yet confirmed work; sections per `templates/proposal.md`. Load [`references/proposal.md`](references/proposal.md) when writing a proposal's *Not doing*, *Risks* or *Breakdown*, or filing tickets from one: it holds the four-dimension test that decides which item goes first, the separable-or-sequential declaration, and the rules for deletions, shared operands, orphans and cross-cutting rules.

## Change spec

A single, concrete piece of work, on the tracker issue, with the headings `templates/change.md` carries. If the design rests on a cross-cutting decision, settle that in a proposal first.

Write the Design section to the depth the decision needs: thin where design was never the hard part, full where the change carries a real decision, because the lane, not the writer, decides whether a separate design pass happens.

*A change spec cut from a breakdown item carries all of that item.* Each sub-bullet of the item, and each cross-cutting rule it restates, becomes an acceptance criterion or a named exclusion under Out of scope with its reason, and the spec links the item it was cut from. A sub-bullet the spec drops is invisible to the build and to a review that reads only the spec, so the first reader to meet it is the umbrella's close-out.

### Grounding — measure it, do not recall it

Check every ticket identifier the spec cites against the tracker (`tracker` → `open`), as well as every fact about the tree. **Confirming that the mechanism a citation describes is real does not confirm that the number points at it**: a citation's story can hold while its identifier does not, and a wrong identifier that reaches review costs a cycle to correct.

Load [`references/grounding.md`](references/grounding.md) when writing a Grounding section, a design's claims about the tree, or a filing that cites a decision: it holds the rules that separate grounding from restating the ticket — the instrument that can falsify, completeness and negative claims, guards over touched files, stated numbers, mechanism claims, and decision citations.

### Acceptance criteria

Each criterion names what it protects and uses the cheapest evidence that can fail for that reason, as law 1 sets out. The rules below decide whether one is writable at all.

**A criterion names evidence the building session can produce, or it names who produces it and when — and a criterion of the second kind does not block a PASS.** Evidence needing a credential, a second backend, a board the run cannot write, or an operator at a keyboard cannot be closed by building, so marking it operator-supplied at filing turns a review-time surprise into a known precondition.

*Every evidence line names an artefact and its producer, not a class* — a line resting on the gate or a direct read included. "Direct review", "representative use" and "the gate is green" are categories, not evidence. Write the read or the run, the anchors it is read against, and where the result is recorded — *the reviewer reads the new text against `templates/change.md` → Acceptance criteria and records the comparison in the review report*.

*File size is never a criterion.* State the structural outcome the size stands for, checkable by import structure and tests.

*Nor is a file list.* Name the outcome and the surface it must be reachable from, never the files a fix is expected to touch — a list is a guess at the implementation made before the grounding runs.

*The same obligation binds whoever amends someone else's ticket:* the comment carries the rationale, and the acceptance criteria are edited, because the criteria are what a reviewer certifies against and an amendment left in a comment cannot be certified.

### Three conditional sections

A change spec may owe a **Watchlist trigger**, a **Lifecycle sweep**, or an **Instrument replacement** section, each present only when its trigger fires. Load [`references/conditional-sections.md`](references/conditional-sections.md) while writing the spec to decide which apply.

## Feature spec

The canonical as-built record answers "how does X work, and why is it that way?", plus the Decision blocks that shaped it. Load [`references/as-built.md`](references/as-built.md) when writing or editing an entry in one.

## Choosing assurance

The lanes and what each obliges are the spine's *Lanes*; this section is how the choice is made. The lane is chosen by the blast radius of the diff.

*Uncertain is `simple`*, always: guessing high costs one design pass, guessing low costs the independent read that would have caught the guess.

*Never infer `trivial` from a ticket calling the work minor, a short description, or a small estimated diff:* those are properties of text anyone who can open an issue writes, and only the diff earns the fix lane.

## Quality bar

A spec is ready when its type is right, its design is specified to the depth the work needs, its decisions are recorded in place, each criterion names what it protects and has producible evidence, and no unresolved decision is presented as settled. The reviewer checks it against this bar (`review-discipline`).

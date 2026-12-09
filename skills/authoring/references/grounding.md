# Grounding rules

Load this when writing a Grounding section, a design's claims about the tree, or a filing that cites a decision. `templates/change.md` → *Grounding* says what the section records; these rules separate grounding from restating the ticket.

## A design is grounded too

A design makes tree claims as a spec does: this decision is settled, this is the only caller, nothing else touches this surface. Re-derive each against the tree it will be built on, because a design resting on a recalled claim can instruct reverting a decision that shipped deliberately.

## Use an instrument that can return the answer you are not expecting

A comparison that follows a symlink cannot tell a copy from a link; a search matching only file paths cannot see a retired flag name. Choose the probe by what would falsify the claim, not by what would confirm it.

## Completeness and negative claims

*A completeness claim names the method that produced it and that method's blind spot.* "Every consumer", "the only home", "nothing else reads this" are claims about the whole call graph, so cite the enumeration — the grep, or the type followed to its readers. If it finds a second consumer, the invariant is not recorded: it *is* a finding. A scope claim without its enumeration launders an open violation into a documented invariant that later review trusts.

*Verify a negative by grepping the primitive, not by recalling the surface.* Name the call, import, type, decorator or field that anything doing X would have to reach for, grep that, and read every hit. Searching the vocabulary instead finds whatever named itself after X and misses the sibling doing the same work under another name.

*Negative verification is per claim, not per set.* A spec asserting several negatives owes one search each: a set cleared in a single pass is a set where every claim but one was assumed. **A negative about what has been *decided* has no primitive to grep** — only prose in a decision record — so read `paths.decisions` directly rather than letting the rule degrade into a keyword scan. A grep for the field a decision would have introduced matches only if the decision went that way; a decision that settled the question otherwise says so in prose the grep cannot see.

## Where the spec names a file the diff will touch, name the guards over it

A test that mirrors or bounds that file is a fact about current reality, and a run that leaves it out spends a gate cycle discovering it.

## A stated number names the test that would falsify it

A count of call sites, a guard-to-change ratio, a coverage figure: each is a claim about something that moves, and the Cost line and acceptance criteria are where they cluster. Give the command or the enumeration that recomputes it, so a later reader runs the number instead of trusting it; a figure that names no test goes stale in silence. `engineering` → *Name the instrument* governs a figure about what shipped code produces; this governs a number asserted in a spec, whose subject may never have run.

## A mechanism claim names the behaviour somebody watched

Reading a guard's source is not watching it refuse. Where the spec says a hook fires, a script writes, or a check rejects, name the run behind it — the input, the output read, and where that happened. Source read alone yields what the code appears to do, and a defect looks identical from there.

## A filing resting on a decision names it and opens it

A filing that rests on a proposal or decision names the artefact and the commit carrying it, and whoever writes it opens that artefact. Filing leaves Grounding empty, so a citation from recall stays unchecked until build, after an unattended run may already have started on it.

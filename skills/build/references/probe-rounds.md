# Probe rounds

Load this where the build probes its artefact with sub-agent rounds.

**A round that returns findings owes another round, over the artefact as
corrected.** The fixes are new prose written minutes ago, and a round over the
draft you already probed measures nothing new. Fixes written minutes ago carry
edges of their own, sometimes a clause the change itself has turned against its
purpose. Keep probing until a round over the corrected text comes back with
nothing, under two limits:

- **A round after a fix the size of a sentence reads only the passages that fix
  touched.** The rest was read by the round that found it.
- **Four rounds in all is the bound**, a subject/control pair counting as one.
  Each round is expensive, and past the fourth the edges it finds shrink without
  reaching zero. Where the fourth still returns findings, fix them and hand the
  candidate to the review stage with the edges that round found named in the
  packet. A loop still finding edges by then is usually measuring a design
  specified by scenario rather than by end state (`architecture` → *What a
  design produces*), and another round will not fix that.

**A fix that changes what an acceptance criterion admits amends the ticket
before the next round**, under `authoring` → *The same obligation binds whoever
amends someone else's ticket*. Where the move would leave the ticket delivering
less than its outcome, amend nothing yet: that is the operator's call, asked
where they are present and DEFER where they are not. Where a locked test
measures that criterion, return the run to `tests` as for a wrong test, and only
then probe again.

A subject/control pair whose arms behave alike is a different result with its
own reading, in `review-discipline` → `references/craft.md` → *A
non-discriminating control is a result, and the two results differ*.

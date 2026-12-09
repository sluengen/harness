# Screens the proposal showed as a prototype

Load this where the linked proposal's *Visuals* labels a screen this ticket
changes as *Spike capture*: once at grounding (step 5) and again at build. A
*Captured* or *Sketch, not the app* screen has no prototype code to reuse and no
target to match, and a diff the repo's rule exempts as text-only owes no
comparison, so neither reaches this file.

## At grounding: ask about a departure before the branch is cut

Where the ticket's outcome would make a *Spike capture* screen differ from that
capture for a reason other than accessibility, design-system adherence or a
technical constraint (`review-discipline` → *Stage 2*), it changes what the
operator approved: **ask the operator about it now, not at review.** A ticket
that builds the screen as captured, or departs from it only for one of those
reasons, asks nothing here.

- **Attended:** ask. On their approval, write it into the change spec, quoting
  them, with the amendment the proposal's *Visuals* will carry, before step 6
  cuts the branch. The amendment itself lands on this branch, under *At build*
  below.
- **Unattended:** hold the ticket with the `input` label and put it back in Todo,
  as step 3 does for an open question, removing the worktree first as the
  `/propose` exit does.

Left to review, an unapproved change to a prototyped screen ends the cycle on a
DEFER with no finding against the code: the approval is one attended question,
and asking it late costs a whole review cycle.

## At build: start from the prototype, capture what it showed

**Start from the prototype's code**, read at the commit that screen's capture
names on the `spike/` branch *Visuals* names, the recommended option's capture
where alternatives were prototyped too. Write the tests against the behaviour it
shows, see them fail on the base, and arm the lock; only then copy its files in
and harden them. Its code reaches this branch after the lock, so the probe path
in `references/test-lock-paths.md` does not apply. A proposal that names no
branch gets the comparison alone.

**Capture what the proposal showed:** the same screens, states, widths and data
as the *Spike capture* screenshots you read from, inside the rule's per-review
bound, and no "before" captures, since the proposal holds them. In the manifest,
pair each capture with the screenshot it repeats, name any screenshot not
repeated and why, and list every difference between each pair with its reason.

A difference with none of the reasons `review-discipline` → *Stage 2* admits
either goes, by matching the prototype again, or changes what the operator
approved. For the second, ask them where they are present, and on their approval
amend the proposal's *Visuals* on this branch to show the screen as built, with
the reason, quoting their approval in a ticket comment. Where they are not
present, return DEFER. A change the operator approved at grounding is not asked
about again; this covers the difference that question did not foresee.

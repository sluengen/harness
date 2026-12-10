# Return path — when a held ticket is clearable

Read this when clearing a held ticket. It is the inverse of deferring: what
makes a held ticket clearable, wherever the clearing happens.

A held ticket is clearable when the only thing still missing is what the
operator has now supplied: the answer, judgment call, credential or fact that
makes the acceptance criteria checkable, or the hands-on session the ticket was
waiting on.

**Released** means all three of:

- the resolution written into the ticket's change spec, not left only in a
  comment thread, so an agent starting the ticket cold finds the answer in what
  it builds from;
- the hold label removed;
- whoever holds it unassigned, the operator or anyone else — assignment is the
  skip signal (spine *Holds*), so a sweep that records an answer without
  unassigning leaves the ticket held forever.

**An answer can call for more than those three, and the ticket is not released
until it is written.** Each step below applies only when the answer calls for
it. Together they let the loop pick the ticket up next without another touch:

- **Retitle** a question-shaped title (`[NEEDS CLARIFICATION] …`, `Decide
  whether …`) as verb + where for the work the answer chose. The title is what a
  queue read ranks and the first thing a builder reads.
- **Raise the lane** when the answer adds a contract change or reaches a
  protected area: put the higher `assurance:` label on, take the old one off,
  and record the reason in a comment.
- **Split off a child** when the answer moves part of the work to a ticket of
  its own. File it through `tracker`'s `create`, with its queue search and
  placement, as a child of the ticket's umbrella where it has one, and write the
  answer into its spec. Then narrow the original's acceptance criteria in its
  change spec to what stays.
- **Close on a no.** An answer that the work should not happen closes the
  ticket as Canceled through `tracker`'s `close`, with the reason in a comment,
  instead of releasing it. Closed as Done, it reads on the board as delivered
  work.

A ticket released but still not wholly actionable — the answer supplied did not
fully resolve it — is deferred again, not left half-cleared.

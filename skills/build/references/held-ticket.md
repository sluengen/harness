# Settling a held ticket before `/build` writes

Load this at step 2 when the ticket is assigned to a human with `input` or
`operator`. Settle the hold before any tracker write.

A queue read skips held work, so a held ticket reaches `/build` only because
whoever invoked it named it, and **naming it is not what the hold asked for**. A
hold can ask for an answer the invocation carries, or for something the operator
has to do first, such as reviewing a design, amending a contract or supplying a
credential. Only its comment says which.

Read what the comment says is needed and judge the ticket clearable as
`work-discovery` → *Return path* does, with one addition that section does not
make: the operator may waive what the hold asked for and start without it, and
that decision is theirs rather than the run's.

- **The invocation supplies what is needed**, or says to start without it:
  release, and the invocation's words are the resolution.
- **Attended, otherwise:** ask before any write. Quote why the ticket is held and
  what is needed, and ask whether it is done or whether to start anyway. Release
  on either answer, and the resolution is which one it was and who gave it.
  After a "done", re-open the ticket before the first write: the operator may
  have amended it since step 1 read it, and a write built from that read
  overwrites the very change the hold was for.
- **Anything else** (a no, a partial answer, no reply) leaves the ticket held,
  and the run writes nothing and stops.
- **Unattended**, with nothing in the invocation that supplies what is needed:
  leave the hold, write nothing, and say in the run's output that the ticket is
  held and what it waits on.

*Released* is the three parts *Return path* names, the resolution written into
the change spec among them, replacing any `[NEEDS CLARIFICATION: …]` marker it
answers. Then return to step 2's live-claim re-read.

Taking the naming as the answer would let a build settle what the hold kept for
the operator, such as a data contract they were to review, and their review
after PASS would then cost a second review cycle and a second landing gate.

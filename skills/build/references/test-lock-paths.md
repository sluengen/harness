# When the test lock cannot arm the ordinary way

Load this before stage `tests` where the implementation lands under the declared
test roots, or where the expected values can only be measured by running the
implementation. Every other build takes §2's *Tests first, checks, then lock*
unchanged.

## The test tree is the subject, not the measure

A diff whose implementation lands **under the declared test roots** (a fixture,
a shim, a false-red repair, an argv inside a test) cannot arm the lock and
proceed: outside the fix lane the hook refuses every edit under those roots, this
diff's own implementation included, so arming it would refuse the ticket its own
subject.

**The run stays at `tests` for the whole build and the lock never arms.** A
commit boundary stands in for it: author the measuring test RED, commit it, and
only then make the implementation edit, which may not touch what that commit
froze. Revert the implementation alone and the RED reproduces, so which file
measured and which file changed is readable from the branch rather than
asserted.

Record on the ticket that this path was taken and name the two files, because a
run that merely never armed the lock looks identical to one that skipped it.

## The expected values can only be measured

A re-pin whose new values exist only once the implementation runs (a golden, a
pixel digest, a byte or timing budget, a polarity set) cannot have its tests
written first, though its implementation lives outside the test roots. An
expected value the spec already states, or one derivable without running the
change, is not this case: write it first.

**Probe, then a commit boundary, then the lock:**

1. At stage `tests`, write the implementation as a probe and measure the values.
2. Set the probe aside on a commit of its own or a patch file, never a bare stash.
3. Write the tests with the measured values and commit them alone.
4. Reproduce RED against the base with the probe removed.
5. Arm the lock.
6. Restore the implementation and commit it.

Record on the ticket that this path was taken, with the test-only commit, the
RED output against the base, and that the lock was armed before the
implementation commit. Without that record a reviewer sees tests that agree with
code written first, which is what a lock bypass looks like. A value measured
from the implementation pins what it does, never that it is right, so say on the
ticket how each value was judged correct: rendered evidence, a hand calculation,
or the spec's own figure.

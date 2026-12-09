# Resuming an ejected ticket

Load this when the ticket carries an `ejected:` comment from the landing train
(`/promote` → *The landing train* says what each cause means). The comment names
the cause (`moved`, `merge` or `red`) and the branch. The run is `/build` as
usual, with four differences.

1. **Step 5 re-grounds only what the ejection names**, since the spec was
   grounded and reviewed once already.
2. **Step 6 checks the named branch out from the remote** instead of cutting
   one (`git checkout -B <branch> <remote>/<branch>`), and confirms its tip is
   the one the ejection comment names: a local copy a host kept may predate a
   commit pushed since, which a `moved` ejection is about.
3. **Step 8 writes `.harness/run.json` afresh at `tests`, lock off**, because
   the run that parked it removed its worktree and the file with it.
4. **Then take the integration branch in** under
   [`reconcile.md`](reconcile.md), resolving the conflict with this build's own
   context, test files included, and commit the merge; reproduce a `red` there.
   Then one write arms the lock at `implement` before any fix outside the test
   roots. A red whose fix belongs in a test is a wrong test, and returns the run
   to `tests` with the reason on the ticket.

From there it is ordinary: In Review, the rebase, a fresh reviewer and PASS,
carrying nothing from the earlier verdict. A second ejection for the same cause
holds the ticket, which is what bounds the round trip.

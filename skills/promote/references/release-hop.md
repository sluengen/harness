# The release hop — `/promote <src> to <dst>`

Read this whenever invoked as `/promote <src> to <dst>`. A release hop carries
many tickets and owns none, so a conflict or a red gate is a finding against
`<src>`: fix it there and re-promote. A promotion that needs a code decision is
a ticket, not a retry.

## Argument resolution

Resolve each word with the shared configuration reader, never by reading
`harness.yaml` yourself:

```bash
node <plugin-root>/scripts/harness-config.js --repo <checkout> branch <word>
```

It prints the branch a canonical role key (`integration`, `staging`,
`release`) names where the repo declares that role, and the word itself
otherwise. **Exit 2 stops the hop**: a configuration source could not be read,
so a role key cannot be told from a literal ref, and guessing could push the
wrong branch.

## The loop

1. *Fetch and branch.* `git fetch origin`, then create a promotion worktree
   off the *target* branch (`<dst>`, resolved above) at its remote tip. Work
   in the worktree, never in the main checkout.
2. *Merge the source in.* Merge `<src>` into it. **On conflict: stop and
   report** the conflicting files and a diff summary. This path has no repair
   authority.
3. *Gate it.* Run the certifying gate in that worktree (`engineering` →
   *Verification*). Where this repository's `AGENTS.md` names an invocation for
   its release hop, run that instead. Its range is everything `<src>` carries
   that `<dst>` does not. **On red: stop and report** the captured output. No
   retry.
4. *On green, publish.* The hop selects the mechanism:
   - `<dst>` is an *intermediate* branch (e.g. `staging`): push the merged
     tree directly to the target ref. No PR — the gate already made the call.
   - `<dst>` is the *release* branch (e.g. `main`): check whether the merge is
     *content-trivial*: `<dst>` contributes no content, so the merge's tree
     equals `<src>`'s own tip tree. Compute it over the refs step 1 fetched:

     ```bash
     node <plugin-root>/scripts/content-trivial.js --repo <worktree> origin/<dst> origin/<src>
     ```

     It prints `content-trivial: true` or `content-trivial: false`; exit 2 is
     a conflict or a ref that resolves to nothing, and stops the hop as step 2
     does. A protected release branch's required check usually comes from a push to
     a named branch or a PR against particular bases, so a synthetic head may
     never get one; a PR whose head is `<src>` inherits the check its tip
     already carries.
     - *Content-trivial:* open the PR with **head `<src>` itself** and push
       nothing new.
     - *Not content-trivial* (`<dst>` carries commits `<src>` does not): push
       the merge to a promotion branch and open the PR from it, but first
       confirm the target repo's CI raises the required check for a PR shaped
       that way (a `pull_request` trigger whose base matches `<dst>`, or a
       `push` trigger matching the promotion branch's name). If it does not,
       stop and report: do not open a PR nothing can ever check.

     Either way, the PR body carries the commit range, the gate evidence and
     whatever release notes the repository's own `AGENTS.md` requires, and a
     human merges it — this command never merges or auto-merges its own
     PR, and never pushes the release branch directly. A repo's own promotion
     automation may advance the release branch where its recorded topology says
     so; how it does that is its own business.

   A protected target that can only advance through a pull request cannot be
   fast-forwarded: a merged PR always writes a commit the source does not
   carry. Assert instead that **the tree that lands equals the tree the gate
   certified**, on the merge the API returns, and record in the repo's
   infrastructure spec that you did.

5. *Back-merge after the release hop.* When the release branch gains commits
   the integration branch does not have — the merge commit, a hotfix — merge
   release back into integration promptly. Skipping it makes every later
   promotion carry a phantom divergence that surfaces as a conflict on
   somebody else's ticket. Where `harness.yaml` declares a `cadence:`, the
   back-merge parks like any change with no ticket (the spine's *Parked*), and
   a train lands it.

## Escalating a stop

A stopped hop is a normal outcome, not an error. Report it: the source and
target branches, the conflicting files or the gate output tail, and the branch
and worktree left in place to inspect. Never patch the candidate. An
**infrastructure** failure (a missing toolchain, absent credentials, an unclean
base) is a different outcome from a red tree: the gate reserves an exit code for
it, and it stops the run without filing blame against the code. Where the repo
has a tracker, file that report as a ticket through `tracker` so it is not lost
when the session ends. Where it does not, the report to the operator is the
record.

A promotion that needs conflict classification or a repair budget needs a human;
do not grow either here.

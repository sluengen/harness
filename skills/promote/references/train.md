# The landing train — `/promote parked`

Read this whenever invoked as `/promote parked`. `/routine train` runs it on the
cadence's timetable, and an operator may run it by hand. Stages, the park check
and *After the push* are the landing altitude's, in `SKILL.md`.

**The tracker waits for git.** What the train decides for a ticket — a close, an
ejection, a hold, a `train:` line, the cord — is written under *Leaving*, after
the push or at the end of a train that pushes nothing, and never inside a stage.
**Every ticket the train carries leaves it in one of three states**: landed,
ejected, or left parked with a `train:` line saying why. An ejection is a fact
about that ticket: a branch moved since its park, a merge that would not resolve
against what lands (step 13), or a red of its own (one the integration tip does
not share, or, for a cord's fix, the cord's failure left red), so it is written
whether or not the train pushed; a ticket left parked keeps its label and its
place in the order. A train that died after its push is finished by the next
one, whose merge of an already-landed branch is a no-op it closes with the rest.
The train needs a branch model that lets it push the integration branch
directly, because a pull request a human merges cannot land inside a window.

## Departure

1. **Record the departure first**, as an RFC 3339 instant with `Z`
   (`date -u +%Y-%m-%dT%H:%M:%SZ`). It is the `--fired` of every window check
   this train makes, so a late start shortens the train rather than moving its
   window.
2. **Ask the window.**

   ```bash
   node <plugin-root>/scripts/landing-window.js --run train --fired <departure> --repo <checkout>
   ```

   Read the JSON line and the exit code; never re-derive a window in prose.
   Exit 0 `open`: go on. Exit 0 `no-cadence`: report that this repo runs no
   train, and stop. Exit 1 `closed`: the train departed after its own window
   closed (a train is never `not-yet`). Run `tracker`'s `parked`, carry every
   ticket it returns, and go straight to *Leaving*, every one of them left
   parked as `missed`, and every park branch reported `missed`. Exit 2 or any
   other failure refuses: stop and report the `case` it printed, or its stderr
   for exits 3 and 64, which print no `case`.
3. **Run `tracker`'s `parked`, and read the park branches:**

   ```bash
   node <plugin-root>/scripts/park-branches.js --repo <checkout> --remote <remote> [--ticket-key <team-key>]
   ```

   On Linear, pass the team key `tracker` resolved for `parked`; the script
   refuses `no-ticket-key` without it. Read the JSON line and the exit code;
   never list or classify park branches in prose. Exit 0: each entry in
   `branches` is `open`, which boards; `landed`, already on the integration
   branch, which boards nothing, is not counted as landed, and step 12 deletes,
   reported `landed earlier`; or `id-named`, a name carrying a ticket id, which
   never boards and is left where it is, reported `id-named` so the operator
   re-pushes it under a name with no id. Exit 2
   `shallow`: run the `next` it prints and ask again; the merges in step 7 need
   that history too, and the train's worktree shares the clone's objects. Any
   other exit 2, or exit 3 or 64, refuses: stop and report the `case`, or the
   stderr where it prints none. No parked ticket and no park branch: report
   it and stop. An empty train is not a miss. A train with only `landed`
   branches still runs: nothing boards, step 7 finds nothing to land, and step
   12 deletes them.
4. **Read the cord** as `work-discovery` → *Andon* reads it, and stop on a half it
   cannot read. While a cord is open the train boards only its fix: the cord
   ticket where it is parked, and any parked ticket whose branch carries a commit
   naming the cord as the open bug it completes, identified as stage 6 identifies
   one. A park branch boards only where it carries such a commit; every other
   is left where it is, reported `cord open`. With none parked, report the
   stopped line and stop; that is not a miss.
5. **Board, oldest first.** Each ticket passes *Before the first stage* and the
   park check. Boarding checks nothing out, claims nothing and unparks nothing.
   A ticket whose tip moved since its park is ejected for `moved`, so its
   builder takes it back through review. Any other ticket that fails is left
   out, untouched, and reported with what moved. Then board every park branch
   step 3 read as `open`, in the order it listed them, after every ticket,
   recording the `commit` it printed for each. A park branch carries no review,
   no hold and no park comment, so boarding checks nothing else about it.

## The batch

6. **Cut one worktree** through `worktree-isolation`, at `../<repo>-train-<stamp>`
   off the fetched integration branch, on a local branch `train-<stamp>` that is
   never pushed, where `<stamp>` is the departure as `YYYYMMDDTHHMMSSZ` (git
   refuses the colons of the RFC 3339 form).
7. **Merge each boarded branch, oldest first**, with `git merge --no-ff` and a
   message naming the ticket.
   [`skills/build/references/reconcile.md`](../../build/references/reconcile.md)
   governs each merge, and the train resolves only two of the things that
   reference resolves: an evident textual overlap, and a monotonic field. A
   version raise that several branches carry was derived from one released
   value, so its identical text is agreement; values that differ across a
   release conflict, and the higher wins. Anything else, including two repairs
   of one red base, which can leave a ticket with nothing of its own to land, is
   `git merge --abort`, and that ticket is **ejected** for `merge`: the
   candidate keeps what it held before it, and the rest continue. There is no
   second attempt, because the two-conflict bound is the builder's. A merge the
   train resolved names the resolved files in its commit message, since no
   reviewer reads them. **Merge the boarded park branches last**, the same way:
   merge the commit boarding recorded, by its sha, with a message naming the
   branch. One whose commit the candidate already contains merges nothing and
   counts as landed. One that will not resolve is `git merge --abort` and left
   where it is, reported `merge` with the conflicting files: there is nobody to
   eject it to. Where nothing boarded is left in the candidate, nothing is left
   to land: go to *Leaving*.
   **A merge git refuses for want of a merge base** (`refusing to merge
   unrelated histories`) is not a conflict, and ejects nothing: the clone is
   missing history, which no builder can repair from the ticket's branch. Stop
   the train there. Every ticket not yet landed or ejected is left parked as
   `setup: no merge base`, and the report names the clone's depth as the cause,
   so the operator fixes the checkout rather than re-reviewing a branch. A gate
   that could not resolve its range is handled the same way: it ejects nothing,
   and leaves every ticket not yet landed or ejected parked as
   `setup: no merge base`.
8. **Raise the version** over the whole candidate, as stage 1 says.
9. **Gate it**, as stage 2 says, noting when the gate starts and ends. The train
   ran no review in this session, so a review's gate never stands in for it.

   **Every gate must fit the window, the first included.** Immediately before
   this gate, step 10's retry gate and each fallback gate in step 11, ask the
   window (step 2's call). Any answer but `open` runs no gate and pushes
   nothing: every ticket not yet landed or ejected is left parked as `missed`
   on `closed`, and as `stopped: window refused` on a refusal, whose case or
   stderr the report carries; every park branch not yet landed is left where it
   is, reported with the same why, wherever this step leaves tickets parked.
   The one exception is a ticket a batch red named: where this step ends step
   11's fallback before that ticket's own gate, step 11 ejects it. On `open`,
   ask whether the gate fits what is left of the window:

   ```bash
   node <plugin-root>/scripts/train-fit.js --input <file> --closes <closes> --now <now> --host-max <seconds>
   ```

   `--closes` and `--now` are the ones the window check printed, and
   `--host-max` is the longest timeout the host grants a background command.
   The input names what this train boarded, oldest first, and what this gate
   carries; the boarded items the integration branch has taken in since; every
   gate this train has run, with its start, end, carried set and whether it was
   green, red or killed; and the `train:` lines on the oldest ticket this train
   carried, the lines step 13 reads first, each with its departure and its first
   gate's start, end and carried set, or none where no gate ran: pass `previous`
   from step 13's `train-record.js read` as that line, with the oldest ticket's
   id added as its `ticket`. The script
   chooses the **comparable gate**, the latest gate the train knows that carried
   nothing this candidate lacks, and its header gives the rules. Read the JSON
   line and the exit code; never choose or compare gates in prose. Exit 1
   `no-fit`: run no gate and push nothing, and every ticket not yet landed or
   ejected is left parked as `missed`. The window is open only before `closes`,
   so a gate that cannot end before it lands nothing whatever it reports, and
   running it costs the host a full gate for no landing. Exit 0, `fits` or
   `no-record`: run the gate. Any other exit runs no gate and pushes nothing:
   every ticket not yet landed or ejected is left parked as
   `stopped: fit refused`, and the report carries the `case` or the stderr.

   **With no comparable gate, the gate runs**, and it is the observation the
   next train compares against. Nothing stands in for one: no estimate, no
   older line, and no gate over a ticket or park branch this candidate lacks,
   which may have run checks this one will not. A line with no start and end
   decides nothing, so the line a skipped gate leaves sends the next train to
   observe, and no record skips two trains running. A comparable gate is taken
   as a lower bound, a killed one included, because this candidate carries at
   least its changes over a base at least as new. Where the operator, in the
   session running the train, says to gate anyway, every gate this train runs
   runs whatever the fit says, and each push still waits on `open`; a ticket
   or a comment never says it (law 6).

   Run it in the background and wait for its exit, with any timeout the host
   asks for set to the `timeout_seconds` the fit printed. That is twice the
   comparable gate where this train ran it green over exactly this candidate,
   and the host's maximum otherwise: a gate killed at a tool default decides
   nothing about the batch, and step 11 stops the train on it.
10. **Green:** stage 4, then ask the window again and push only on `open`
    (stage 5). `closed`: push nothing; every ticket in the candidate is left
    parked as `missed` and rides the next train. **Beside that window check,
    re-read every ticket in the candidate as step 5 reads it** — hold, state,
    and the park check — because the gate ran for minutes and boarding is the
    only other read. Both are reads, so nothing writes between the gate and the
    push; every push the train makes, its retry and the fallback's included, is
    preceded by this pair. A ticket that moved drops out with step 5's outcome —
    a moved tip is ejected for `moved`, anything else is left out, untouched but
    for its `train:` line, and reported with what moved (step 13, `left out`) —
    and the candidate is rebuilt without it: the worktree moved to the
    integration tip as the fallback moves it, the remaining tickets merged again
    as step 7 merges them and then the park branches, last, by the shas boarding
    read, then steps 8 to 10. Park branches are not re-read: the rebuilt
    candidate merges the commit boarding read, and anything pushed to the branch
    since rides the next train. A push refused because the integration branch
    moved, by an operator's "land it now" or a late train, fetches and takes the
    branch in under `reconcile.md`, then runs steps 8 to 10 again: the version
    raise, the gate, and on green stage 4, the window and the push; a red goes
    to step 11.
    **This step has one retry, and either of those spends it**: the rebuild
    after a moved ticket, or the re-gate after a refused push. Once it is spent,
    the next move or refusal pushes nothing, and every ticket still in the
    candidate is left parked as `stopped: held mid-train` or
    `stopped: push refused twice`, whichever ended it. A retry whose gate would
    not fit the window leaves them parked as `missed` instead (step 9). A
    re-merge that will not resolve names no culprit, so the train stops the same
    way and the next train's ordered merges name it. A push the remote refuses
    for protection stops it the same way too: the train needs a direct push to
    keep its window.
11. **Red: attribute it first.** Run what failed at the current integration tip
    (`worktree-isolation` → *A red base*). A failing test the tip does not have
    came with the candidate, so it counts as green at the tip.
    - **A gate the host killed is not a red.** Where the gate ended with no
      failing test or check to name, because the host stopped it (out of
      memory, a timeout, a signal), there is nothing to attribute and no ticket
      is ejected for it. Push nothing: every ticket not yet landed or ejected is
      left parked as `stopped: gate killed`, and the report carries the gate's
      tail so the operator can see what the host did. A fallback gate killed the
      same way stops the fallback the same way.
    - **While a cord is open**, the batch is the cord's fix, and a red in the
      cord's own failing test or check is that fix not fixing it: eject it for
      `red` rather than extending the cord with it.
    - **Red at the tip** is otherwise a red base. Nothing more lands: every
      ticket not yet landed or ejected is left parked as `red base`, and the
      train goes to *Leaving*, which files or extends its P1.
    - **Green at the tip:** fall back. First ask whether the failure **names a
      ticket**. Pass each failing test file and each path the failure's output
      names, repository-relative (the script takes an absolute path inside
      the checkout as its repository-relative form and refuses one outside
      it), each ticket step 7 did not eject, with its branch, and each park
      branch step 7 merged, with the commit boarding recorded:

      ```bash
      node <plugin-root>/scripts/train-attribute.js --repo <checkout> --base <remote>/<integration> --branch <ticket>=<branch> … --park park/<name>=<commit> … --failing <path> …
      ```

      Passing the park branches is what keeps a park branch's red off a
      ticket: where one holds a failing path, the script names no ticket, so
      no ticket is ejected on the batch's evidence for it.
      Read the JSON line and the exit code; never compare diffs in prose.
      Exit 0 `named` with a `park`: that park branch is the named one. Leave
      it where it is, reported `red`, and rebuild the candidate without it
      rather than fall back: step 6's worktree moved to the integration tip,
      then steps 7 to 10 once more over the same tickets and the other park
      branches. A red on that candidate is attributed again, with no second
      rebuild: a `named` park branch there goes to the fallback with the
      rest. Exit 0 `named` with a `ticket`: that `ticket` is the named one.
      Exit 0 `none`: the failure names nothing, whether no boarded diff holds
      a failing path or several do. Any other exit runs no fallback and pushes nothing: every
      ticket not yet landed or ejected is left parked as
      `stopped: attribution refused`, and the report carries the `case` or
      the stderr. Land the boarded tickets that step 7 did not
      eject one at a time, oldest first, with the named ticket last, so the
      window cannot close on the others while it is being gated. Its own solo
      gate ejects it where the fallback reaches one. **Where the fallback ends
      before that gate runs**, for any reason but a red base — the window
      closes, a gate would not fit, a stop — the batch's attribution is the
      evidence: it is ejected for `red` on it, so the next train boards the
      others without it rather than meeting the same red. Park branches land
      after every ticket, the named one included; one red on its own solo gate
      while green at the tip is left where it is, reported `red`. Each lands in
      the train's worktree moved to the integration tip as it now stands
      (fetch, then `git checkout -B train-<stamp> <remote>/<integration>`
      before each): merge that ticket's branch (a merge that will not resolve
      ejects it for `merge`), raise the version, gate as stage 2 says, and on
      green stage 4, the window, step 10's re-read and the push. A ticket the
      re-read finds moved is not pushed; it takes step 10's outcome and the
      fallback goes on to the next. Each fallback gate must fit the window first
      (step 9). The fallback has one retry of its own, on step 10's terms: a
      refused push re-gates once, and the next refusal stops the fallback, every
      ticket not yet landed or ejected left parked as
      `stopped: push refused twice`. A red is attributed the same way against
      the tip as it now stands: green there ejects the ticket for `red`; red
      there is a red base, as above. A window that closes during the fallback
      stops it there: what landed stays landed, what was ejected stays ejected,
      and the rest are left parked as `missed`. There is no bisection.

## Leaving

12. **Close each landed ticket**, oldest first: post a link to the first
    integration commit that contains its tip, `unpark` it, transition it to Done,
    and close it where the backend separates closing. Close a red-base bug that a
    landed branch completes once, as stage 6 says. **Read the hold before the
    Done write.** A ticket held after its push has still landed: post the link
    and `unpark` it, then leave its state and its hold for the operator who
    applied it, and report it as landed while held. **Delete each park branch
    this train landed, and each step 3 read as `landed`**, asking again with one
    `--expect` per branch, naming the commit step 3 printed for it:

    ```bash
    node <plugin-root>/scripts/park-branches.js --repo <checkout> --remote <remote> [--ticket-key <team-key>] --expect park/<name>=<commit> …
    ```

    `landed`: delete it, `git push <remote> --delete refs/heads/park/<name>`.
    `moved`: it was pushed to since, keeps its name, and the next train lands
    the rest. `open` or `id-named`: it never landed, and is left where it is. `gone`: there
    is nothing to delete. Any other exit deletes nothing, and the report carries
    its `case` or stderr. Where the delete push fails, delete the ref through the
    forge's API (on GitHub, `gh api -X DELETE
    repos/<owner>/<repo>/git/refs/heads/park/<name>`). Where both fail, report
    them as one line, **`<N> landed park branches await operator cleanup`**,
    never one line per branch; the next train reads each as `landed` and tries
    again.
13. **Write what the train decided**, comment first every time. One script
    writes and reads both records, so never spell or parse either line in
    prose. Each comment body is what `render` prints for the decision, with any
    prose of the train's own after a blank line:

    ```bash
    node <plugin-root>/scripts/train-record.js render --input <decision.json>
    node <plugin-root>/scripts/train-record.js read --comments <comments.json> [--cause <cause>] [--landed <n> --why <why>]
    ```

    The script's header gives each decision's fields. `read` takes the ticket's
    whole thread as one JSON array of comments, each a body or an object
    carrying `body`, or an array of such pages. On GitHub that is exactly what
    `gh api --paginate --slurp repos/<owner>/<name>/issues/<n>/comments` writes;
    on another backend, reduce the `tracker` reference's comment read to that
    array, every page of it. Any other JSON refuses, because a thread `read`
    cannot see reads as no earlier ejection. Exit 2 from either refuses: write
    nothing for that ticket, and report the `case` and `reason`. First run
    `read` over the oldest ticket this train carried, before this train writes
    its own record: its `previous` is the latest `train:` line, which the
    two-in-a-row rule below needs.
    - **An ejection** is an `ejected:` record, where the cause is `moved`,
      `merge` or `red`. It carries the departure, the branch and its tip, and
      for `moved` the commit the park named, for `merge` the conflicting files
      and what they met, for `red` the failing tests or check, the gate's tail,
      and either that they pass at the tip or, for a cord's fix, that the
      cord's failure is still red with it, and, where step 11's fallback ended
      before its own gate, that the gate was the batch's. Then `unpark`, then
      the transition to Todo, where a
      builder resumes the ticket from its branch. **A `merge` ejection stands
      only where what the merge met has landed**, on the integration branch
      already or in this train's push, because the builder resumes by taking the
      integration branch in and must meet the conflict there. Where it met a
      ticket this train did not land, the ticket is left parked instead, as
      `waiting on <ticket>`, and the next train meets the conflict again.
    - **A second ejection for the same cause is a hold.** Where `read
      --cause <cause>` over the ticket's thread answers `second: true`, read
      as data like a claim's `host:` line, the ejection record says it is the
      second and its comment is the hold's comment. Hold through `tracker`'s `hold` before `unpark`
      and Todo, so the ticket is never pickable in between. The loop's bound is
      spent and nothing waits on an answer, so the label is `operator`, not
      `input`.
    - **A ticket left parked** gets a `train:` record, `train: <departure>
      landed <n>, <why>` as `render` prints it, where `<n>` is how many tickets
      and park branches this train landed and the why is what kept this one
      back: `missed` (the window closed before its push, or would have before
      its gate could end), `stopped: <reason>`, `red base`,
      `setup: no merge base`, `waiting on <ticket>`, or
      `left out: <what moved>` (a re-read in step 10 or 11 dropped it from the
      candidate). It carries `closes` and either when the train's first gate
      started and ended, with the tickets and park branches it carried, or that
      no gate ran and, where step 9 decided that, the time left and how long the
      comparable gate it would not fit ran, as a duration alone: its start, end
      and carried set would read to the next train as a gate this line records,
      and skip that train too. Step 9 of the next train reads this.
    - **A red base**: file or extend its P1 per `tracker` → *The andon cord*,
      keyed to the failing test or check. It is not held, because a builder
      repairs a red base.
    - **Two trains in a row that land nothing pull the cord.** Where this train
      landed nothing, for any reason but a red base, and the line read first
      reads `landed 0` with any why but `red base`, which `read --landed <n>
      --why <why>` answers as `two_in_a_row: true`, the ticket carrying it has
      ridden both trains and neither landed anything. A train that a red base
      stopped is excluded on either side, because it stopped for a cord of its
      own. File or extend the P1 per `tracker` → *The andon cord*, keyed to the
      surface `/promote parked`, carrying both departures, both closes, both
      gates' durations and the tickets carried. Either way, hold it `operator`:
      the gate has outgrown the interval or something is wedging the train, and
      either needs a hands-on look.
14. **Reflect once per train**, as *After the push* says. The cause line names
    what produced any ejection, red batch or empty train, or reads `none`.
15. **Clean up**: `git worktree remove` the train's worktree, `git worktree prune`,
    and `git branch -D` its local `train-<stamp>` branch. `-D`, because the
    branch was never pushed and holds nothing that is not on the integration
    branch or a parked ticket's branch.

## The report

Report what the train did: landed (ticket, commit), ejected (ticket, cause),
held, left out and what moved, left parked and why, park branches landed
(branch, commit), landed earlier, the count of landed branches awaiting operator
cleanup, and left where they are and why, the departure, `closes`, the gates'
durations, each gate step 9 did not run with the time left and the comparable
gate, and any cord filed or extended.

## Known residuals

The line read first can belong to a train that skipped this ticket, so two
non-consecutive misses can pull the cord; an operator clears it. A train that
starts more than a pitch late floors into its successor's slot, and git's
non-fast-forward refusal keeps the two from landing over each other. A scheduler
that fires seconds early floors to the previous slot and misses.

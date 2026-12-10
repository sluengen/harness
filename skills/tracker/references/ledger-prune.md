# Prune — removing a decided entry from the ledger

Read this before removing any comment from the improvement ledger. The
transport reference says how its backend performs each step.

A disposition is followed by a removal, so the ledger holds the entries still
waiting plus the records of what was decided about the rest. Those records
accumulate too; one per pass against many entries per pass is the trade.

## Prunable is a property of the record, not of the entry

An entry comes off only where a row in a disposition already on the thread
names its comment id **and** carries its case well enough to be read on its own
— **the case is what licenses the removal, and the id only says where to apply
it**. A row giving an id and an outcome alone authorises nothing: act on it and
the entry is gone with its finding. The test is whether the row reads without
the entry, so that a reader who never saw the comment can still tell what was
found and what was decided. That disposition is the authority and the only
place the finding survives, so it is written, read back, and only then acted
on. The caller that composed it supplies the ids; nothing infers one from an
entry's wording, and a comment no disposition names is undecided rather than
old — it stays, and it is the next pass's material.

## A comment is the unit of removal, a case the unit of decision

One comment can raise several cases. A comment leaves only when a row names
every case it raises; one covered in part stays whole, its decided cases
recorded in the disposition and the rest left for the next pass. A row names
the case it decided and carries the comment id as where that case lives, which
is not the same as disposing of the comment.

## A comment that records a decision is never prunable

A drop is a decision written down (spine P5), and after a prune that comment is
the only place it is written; removing it turns a decided drop into an entry
nobody can see was answered. What makes a comment one of these is its purpose —
it disposes of other entries rather than raising a finding — never the words or
heading it uses. The issue itself is never removed either (`tracker` → *Shared
rules*): a prune removes an item inside the record, never the record.

## Name every id literally, in small batches

A scope assembled by a pipeline over a query's output is a scope nobody read,
and a removal is not revertible, so the call carries the ids as written
characters and the run can say, before it fires, exactly which entries it is
about to lose. Read each one's body immediately beforehand: that read confirms
the id is the entry the disposition says it is, and it is the last time anybody
sees it. **A body that contradicts what its rows say about it stops the prune**
— the disposition and the thread disagree about what was decided, and no
removal is safe until that is resolved. A body merely raising a case no row
reaches is the coverage rule above: that comment stays whole, and the prune
carries on.

## The postcondition is an independent read with something in it that must survive

There is nothing to re-read where the entry was, so verify the other direction:
read the thread back and compare it against the id list the pre-delete read
returned, which is why that read is kept. Every pruned id must be absent, every
other id on that list still present, and **both reads must have reached the end
of the thread**. Quantified over the post-prune read instead, "everything else
is present" is true by construction, because a read that stops early reports
every comment it never reached as absent.

Save the three id lists one per line, the pre-delete read, the post-prune read
and the ids this pass removed, and run the comparison rather than making it by
eye:

```bash
node <plugin-root>/scripts/prune-check.js --before <file> --after <file> \
  --pruned <file> --before-complete true|false --after-complete true|false
```

The transport reference names its backend's signal that a read reached the
end, and that signal is what each `--*-complete` answers. The script compares
identities, not a count. Exit 0 prints `clean`. Exit 1 prints `failed` and
names the ids: `missing`, pruned and still present; `extra`, not pruned and
gone; `unknown`, pruned but never on the pre-delete read, so the delete may
have reached a comment on another thread; and `truncated`, a read that stopped
early. A failed check means the prune removed something it should not have,
missed something it should have, or cannot tell which: report every id it
names, because a removal cannot be undone and the report is the only record of
what went wrong.

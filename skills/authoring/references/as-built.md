# Writing an as-built entry

Load this when writing or editing an entry in a feature spec. `templates/feature.md` gives the record's shape; `review-discipline` → `references/certifying.md` says when an entry is owed and that it states no bare count.

## What an entry carries

The behaviour as it ships; where it lives, as a path plus a heading or a string `git grep` finds; which tests hold it; and any difference from its change spec, with the decision that allowed it, or from its proposal's *Spike capture* screens, with its reason.

## What it leaves out

The review's history and verdicts, which belong on the ticket; build narration; a restatement of what the tests assert, which the tests already say; and capture provenance beyond naming the evidence. Every builder grounding against the record and every close-out audit reads it in full, so a sentence findable on the ticket or in the test is a cost charged to every later ticket on the surface.

## Do not enumerate a set the code owns

A class family, a command surface, a reason vocabulary: name the module that owns it, or pair the list with a guard that derives the set and fails when the two disagree. A prose list with no derivation goes stale at the commit adding the next member.

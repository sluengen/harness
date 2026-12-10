---
paths:
  - "scripts/**"
  - "hooks/**"
  - "tests/**"
  - "skills/design-system/assets/build_design_tokens.py"
description: The rules that only bind while editing this repo's executable code.
---

# Executable code in this repo

Loaded when a file under `scripts/`, `hooks/`, or `tests/` is opened, and for
`skills/design-system/assets/build_design_tokens.py` — Python this repo owns and
gates, kept outside `scripts/` so it travels with the design system it resolves.
The always-loaded obligations are in `AGENTS.md`; these are narrower and would be
dead weight on every other task.

## Language and dependencies

- Python under `scripts/` — and the design-system token builder, wherever the
  design directory sits — is **standard library only**, and `mypy --strict` passes with
  no ignores.
- The shipped JavaScript — the six hooks, `scripts/harness-config.js`,
  `scripts/plugin-version.js`, `scripts/landing-window.js`, `scripts/comment-check.js`, `scripts/park-branches.js`, `scripts/content-trivial.js`, `scripts/lock-coverage.js`, `scripts/claim.js`, `scripts/train-fit.js`, `scripts/run-state.js`, `scripts/prune-check.js`, `scripts/train-attribute.js`, `scripts/train-record.js`, `scripts/queue-read.js` and `scripts/rank.js` — has **no dependencies at all**, not even dev ones. It runs from a plugin cache with no install
  step, so a `require` of anything but a Node builtin or a sibling in the same shipped set
  is a runtime failure in a consumer's repo, not a build error here.
- **Nothing here is materialized into a consumer repo *and kept refreshed*.** The line
  falls at ownership, not execution: the plugin ships no executable it owns and
  rewrites inside somebody else's tree. Every file above runs from the plugin
  root and takes `--repo <dir>` where it needs to name a checkout. The token builder is
  the one that does land in a consumer, and lands under the other half of that rule —
  `/harness:hydrate` copies it out **once**, on request and only where the destination
  is absent, and it is the consumer's from that moment. It is a reference
  implementation they edit, which is why it carries no `--repo` flag and why
  `skills/design-system/SKILL.md` says plainly which two constants they must rewrite.
  `scripts/comment-check.js` is the one exception, under an amendment to that decision
  record: on request `/harness:hydrate` writes a stamped copy of it into a consumer as
  `scripts/comment-check.cjs` and refreshes it on every later run, because a consumer's
  CI has no plugin to run it from. That copy must run standalone under plain `node`
  when given `--base`, so the detector loads `harness-config.js` only when no base is
  passed. Any other change that proposes writing an executable the plugin then keeps
  rewriting is a new decision record, not a change to `hydrate`.

## Hooks

- A hook **fails open on its own error** and says so on stderr — a hook that blocks on its
  own bug wedges every tool call in the session, which is worse than one that approves. A
  silent fail-open is indistinguishable from a deliberate pass-through.
- Failing open never means failing to an **empty** protected set. When the shared reader
  cannot be **loaded**, degrade to the conservative fallback — the state an unadopted repo
  is in — because an empty set is a guard that has quietly stopped answering. A throw from
  inside a read takes the hook's ordinary outer catch instead; the guarantee is scoped to
  the load, and saying otherwise would be a claim no test holds.
- Configuration is read through `scripts/harness-config.js` and nowhere else. A
  hand-rolled copy of that parser grows its own bugs, and holding two copies *equivalent
  to each other* cannot see a bug they share, because both are wrong identically.

## Evidence

- **No per-invocation source may decide the gate command**: not an operand, not
  argv, not an environment variable — including one naming where a module is loaded from.
  Rewriting a checked-in file is the same local trust domain as rewriting `verify.sh`;
  setting a variable is not.
- A guard asserts a property of the **tracked tree**, never the working directory. Read
  both operands through the index (`git show :<path>`, or `tests._gitutil.indexed_text`) —
  a guard over the working tree passes on bytes that are not the bytes that ship. The one
  carve-out is a guard whose *subject is the gap between them*: `test_seeded_assets_are_tracked.py`
  must read the working tree, because a file that never entered the index is exactly what
  it looks for. Such a guard states that in its docstring; anything else reads the index.
- Prove a guard can fail before trusting it: `scripts/mutate.py`, or a staged probe where
  the guard reads the index and is out of its reach. A guard that has never gone red is a
  claim, not a control.
- Coverage measures `scripts/` and the token builder; the floor is a ratchet, not a
  target. The builder is 133 statements at 98%, so dropping it from the scope
  rather than following it costs about four points of the total.

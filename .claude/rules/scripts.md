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
- Shipped JavaScript uses Node builtins and shipped siblings only. Plugin caches have no dependency install step.
- The comment detector embeds the pinned Babel parser source and its license so both CLI forms run without an installed parser package.
- Run shipped executables from the plugin root with `--repo <dir>` where supported. The token builder is copied once on request and becomes repo-owned.
- The stamped `scripts/comment-check.cjs` is the only executable hydrate refreshes. It runs under plain Node with `--base`, so load `harness-config.js` only when that option is absent. Record an ADR before adding another refreshed executable.

## Hooks

- A hook **fails open on its own error** and says so on stderr — a hook that blocks on its
  own bug wedges every tool call in the session, which is worse than one that approves. A
  silent fail-open is indistinguishable from a deliberate pass-through.
- Failing open never means failing to an **empty** protected set. When the shared reader
  cannot be **loaded**, degrade to the conservative fallback — the state an unadopted repo
  is in — because an empty set is a guard that has quietly stopped answering. A throw from
  inside a read takes the hook's ordinary outer catch instead; the guarantee is scoped to
  the load, and saying otherwise would be a claim no test holds.
- Read configuration through `scripts/harness-config.js`.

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
- Coverage measures `scripts/` and the token builder. Raise the floor with measured coverage.

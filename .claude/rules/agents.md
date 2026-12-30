---
paths:
  - "agents/**"
description: What binds while authoring a role definition.
---

# Authoring a role

**A role's instructions live in a skill; an agent file is a runtime profile.**
The file holds the role's settings — `name`, `description`, `tools`,
`isolation`, `model`, `effort`, and on Claude Code `skills:` — and a one-line
body naming the skill section the role follows. Nothing a second host would need
a copy of goes in it. A rule a role needs is written into that skill, never into
the body. `specs/architecture-principles.md` → *Decision: A role's instructions
live in a skill; an agent file is a runtime profile* records why.

**The body names its skill by name, never by a `skills/` path.** A name
resolves on both hosts. A path does not: the body is read in a consuming repo's
workspace, by Claude Code as the agent's prompt and by Codex at the head of a
built-in agent's brief (the spine's *Roles* bullet), and that workspace has no
`skills/` tree.

**`skills:` preloads `harness:review-discipline` for the reviewer.** Check a preload change by asking the reviewer for a line of the skill it was never told to open. An unresolved name produces only a debug warning.

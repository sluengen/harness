@AGENTS.md

# Claude Code deltas

Nothing in `AGENTS.md` is repeated below. These are the differences that apply on
this host alone.

- **Slash commands are skills.** Each of the nine lifecycle workflows ships once,
  as a skill under `skills/`, so one artefact serves both hosts. Three carry
  `disable-model-invocation: true` and are yours to trigger; `routine`, `build`,
  `review`, `drain`, `assess` and `promote` stay model-invocable because each
  answers to a caller that is not a human at a prompt — a scheduled run fires
  `/routine`, a work-pull run falls back to `/assess`, `/routine` drives `/build`
  and then `/promote`, `/build` drives the review stage, and `/assess` drives
  `/drain` — and the flag would refuse that caller.
  What keeps `/drain` at the keyboard, and `/promote`'s release hop deliberate,
  is the rule in each one's own body, not the flag.
- **Hooks.** `hooks/hooks.json` registers the five hooks at install; no per-repo
  wiring. Permissions and the unattended authorisations live in
  `settings/harness.json` as narrow `permissions.allow` rules: the host ignores
  `autoMode` in project settings and drops `Bash(*)` in auto mode.
- **Sub-agents.** Dispatch `reviewer` by bare name to load its native profile.
  For general-purpose agents, pass the model and effort from the dispatching
  skill. Omit isolation for a shared checkout.
- **Proposal renderings.** `/propose` step 3 hands over a shareable rendering
  alongside the spec file, and here that rendering is an **Artifact**, so the
  operator reads and decides against it in the session instead of opening a path
  in the repo. The portable skill names no mechanism, because a host without one
  falls back to the file.

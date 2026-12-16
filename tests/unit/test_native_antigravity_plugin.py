"""The repository ships one plugin identity across Claude, Codex, and Antigravity.

These are tree-consistency checks over the tracked Antigravity distribution
artifacts: ``.antigravity-plugin/plugin.json`` must declare the same release
and allowed manifest fields as ``.claude-plugin/plugin.json``, and the root
``hooks.json`` must follow Antigravity's native hook schema and wire every
shipped ``hooks/*.js`` script in both directions.
"""

from __future__ import annotations

import json
import re

from tests._gitutil import indexed_text
from tests.unit.test_hook_manifest_matches_shipped_hooks import (
    manifest_difference,
    shipped_hook_names,
)

CLAUDE_MANIFEST = ".claude-plugin/plugin.json"
ANTIGRAVITY_MANIFEST = ".antigravity-plugin/plugin.json"
ANTIGRAVITY_HOOKS = "hooks.json"

ALLOWED_MANIFEST_KEYS = {
    "name",
    "displayName",
    "version",
    "description",
    "logo",
    "suggestedPrompts",
    "author",
    "homepage",
    "repository",
    "disabled",
}

_HOOK_COMMAND = re.compile(
    r"^node\s+\./hooks/(?P<name>[A-Za-z0-9][A-Za-z0-9._-]*)\.js$"
)


def _antigravity_hook_names(manifest: object) -> set[str]:
    assert isinstance(manifest, dict) and manifest, (
        f"{ANTIGRAVITY_HOOKS} must be a non-empty JSON object keyed by hook name"
    )
    names: set[str] = set()
    for hook_key, spec in manifest.items():
        assert isinstance(spec, dict), f"{ANTIGRAVITY_HOOKS}[{hook_key!r}] must be an object"
        matched_event = False
        for event in ("PreToolUse", "PostToolUse"):
            if event not in spec:
                continue
            matched_event = True
            groups = spec[event]
            assert isinstance(groups, list) and groups, (
                f"{ANTIGRAVITY_HOOKS}[{hook_key!r}].{event} must be a non-empty list"
            )
            for group in groups:
                assert isinstance(group, dict) and isinstance(group.get("matcher"), str), (
                    f"{ANTIGRAVITY_HOOKS}[{hook_key!r}].{event} group missing string matcher"
                )
                entries = group.get("hooks")
                assert isinstance(entries, list) and entries, (
                    f"{ANTIGRAVITY_HOOKS}[{hook_key!r}].{event} group missing hooks list"
                )
                for entry in entries:
                    assert isinstance(entry, dict) and entry.get("type") == "command"
                    cmd = entry.get("command")
                    assert isinstance(cmd, str)
                    match = _HOOK_COMMAND.match(cmd.strip())
                    assert match is not None, (
                        f"{ANTIGRAVITY_HOOKS}[{hook_key!r}] uses unsupported command {cmd!r}"
                    )
                    names.add(match.group("name"))
        for event in ("SessionStart", "PreInvocation", "PostInvocation", "Stop"):
            if event not in spec:
                continue
            matched_event = True
            entries = spec[event]
            assert isinstance(entries, list) and entries, (
                f"{ANTIGRAVITY_HOOKS}[{hook_key!r}].{event} must be a non-empty flat list"
            )
            for entry in entries:
                assert isinstance(entry, dict) and entry.get("type") == "command"
                cmd = entry.get("command")
                assert isinstance(cmd, str)
                match = _HOOK_COMMAND.match(cmd.strip())
                assert match is not None, (
                    f"{ANTIGRAVITY_HOOKS}[{hook_key!r}] uses unsupported command {cmd!r}"
                )
                names.add(match.group("name"))
        assert matched_event, (
            f"{ANTIGRAVITY_HOOKS}[{hook_key!r}] declares no supported lifecycle event"
        )
    return names


def test_antigravity_manifest_matches_claude_release_and_allowed_fields() -> None:
    claude = json.loads(indexed_text(CLAUDE_MANIFEST))
    antigravity = json.loads(indexed_text(ANTIGRAVITY_MANIFEST))

    unknown = set(antigravity) - ALLOWED_MANIFEST_KEYS
    assert not unknown, f"unsupported Antigravity manifest fields: {sorted(unknown)}"
    assert antigravity["name"] == claude["name"] == "harness"
    assert antigravity["displayName"] == "Harness"
    assert antigravity["version"] == claude["version"]
    assert antigravity["description"] == claude["description"]


def test_root_hooks_manifest_matches_shipped_hooks_in_both_directions() -> None:
    manifest = json.loads(indexed_text(ANTIGRAVITY_HOOKS))
    wired = _antigravity_hook_names(manifest)
    shipped = shipped_hook_names()

    assert "test-lock-guard" in wired
    diff = manifest_difference(wired, shipped)
    assert diff == {}, f"root {ANTIGRAVITY_HOOKS} and hooks/ disagree: {diff}"

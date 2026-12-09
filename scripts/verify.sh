#!/usr/bin/env bash
# Canonical verification gate — run before merging or tagging.
# All checks must pass; any failure exits immediately.
set -euo pipefail

# This repository's own gate, declared at `commands.verify` in `harness.yaml` and
# run directly. It writes no marker naming the tree it verified, because a
# plugin-shipped executable reads what *is*, never what *passed*.
#
# So this script runs stages and exits, and it writes no evidence. The claim a
# green run licenses is law 3's, held by the agent who ran it and read it, not
# by a token left on disk for a later hook to find. Nothing may infer
# authorisation from the fact that this script once exited zero.

# Toolchain preflight (CAL-1160). The checks below need ruff, mypy, and pytest
# runnable under `uv run --extra dev`. If the toolchain cannot even launch (a
# missing tool, a broken venv — infrastructure, not a red tree; the observed live
# failure was `error: Failed to spawn: ruff`), exit with a reserved code distinct
# from a red tree, so a caller can tell "the gate could not run" from "the gate
# ran and the tree is red". A red tree still exits the tool's own non-zero
# code (1).
GATE_UNRUNNABLE_EXIT=97

# The host binaries the suite resolves off PATH. The membership rule is recorded in
# specs/architecture-principles.md -> "The gate's toolchain preflight probes
# what the suite resolves off PATH": a binary belongs here exactly when a test
# resolves it with shutil.which at run time. That set is *derived* from the
# tracked test sources by tests/unit/_toolchain.py and held against this list in
# both directions by tests/unit/test_verify_toolchain_preflight.py, which
# executes this script under a stubbed PATH rather than reading its text — so
# adding a resolution to the suite without a probe here fails, and a probe here
# for a binary no test resolves fails too.
#
# Why resolution and not spawning: a binary the suite spawns by name is absent
# *loudly* (FileNotFoundError, a red test), while a binary it resolves and skips
# on is absent *invisibly* — the run then reports green over a suite that
# silently dropped every guard needing that binary, and green is what the builder
# reads law 3's claim off. Same reserved code as the probes below: this is the
# toolchain, not the tree.
#
#   node — the suite executes the enforcement and advisory hooks (hooks/*.js)
#          under it and skips those tests without it.
#   jq   — the promotion guards evaluate scripts/promotion-step.sh's three
#          `--jq` programs with a real engine, instead of asserting pre-filtered
#          fixture text past them.
#
# `git` is not on this list because no test resolves it off PATH. The
# derivation above is what says so — a probe for a binary no test resolves fails
# this list in the second direction, which is the half that keeps it from
# accreting.
#
# This loop runs FIRST because a node that is present but unrunnable turns a
# green tree into dozens of failures plus a collection error, as the suite
# executes the hooks under it. Establishing that here reports the runtime once,
# plainly, instead of as a wall of red tests.
# These are `--version` probes, not stages: everything expensive runs under `uv`
# below.
for _tool in node jq python3; do
  if ! "$_tool" --version >/dev/null 2>&1; then
    echo "gate precondition failed: '$_tool' is not runnable — the suite resolves it off PATH and skips or degrades without it, so a gate without $_tool verifies a tree minus the guards that need it (toolchain unavailable, not a code failure)" >&2
    exit "$GATE_UNRUNNABLE_EXIT"
  fi
done

for _tool in ruff mypy pytest; do
  if ! uv run --extra dev "$_tool" --version >/dev/null 2>&1; then
    echo "gate precondition failed: '$_tool' is not runnable under 'uv run --extra dev' — toolchain unavailable (infrastructure, not a code failure)" >&2
    exit "$GATE_UNRUNNABLE_EXIT"
  fi
done

# `-n` is pytest-xdist's flag. Without the plugin installed pytest exits 4
# (usage error) — indistinguishable from a red tree to anything reading only the
# exit code. A venv predating the parallel gate is infrastructure, not a code
# failure, so it gets the same reserved code as a missing ruff/mypy/pytest
# above. Probed by import rather than by `pytest --help`, so the answer does not
# depend on parsing help text.
if ! uv run --extra dev python -c "import xdist" >/dev/null 2>&1; then
  echo "gate precondition failed: 'pytest-xdist' is not importable under 'uv run --extra dev' — run 'uv sync --extra dev' (toolchain unavailable, not a code failure)" >&2
  exit "$GATE_UNRUNNABLE_EXIT"
fi

echo "=== comment check ==="
comment_rc=0
node scripts/comment-check.js --repo . -- . ':(exclude)templates/' || comment_rc=$?
if [ "$comment_rc" -eq 2 ]; then
  echo "gate precondition failed: the comment check could not resolve the candidate's range (see above), so it has not run" >&2
  exit "$GATE_UNRUNNABLE_EXIT"
fi
[ "$comment_rc" -eq 0 ] || exit "$comment_rc"

echo "=== ruff ==="
uv run --extra dev ruff check .

echo "=== mypy ==="
# `scripts` and the design-system assets are the only Python trees;
# `templates/` holds markdown and yaml templates.
uv run --extra dev mypy scripts skills/design-system/assets

echo "=== pytest ==="
# One stage, across the host's cores: no test needs a container image, so the
# suite has no partition to run apart. HARNESS_TEST_WORKERS overrides the
# worker count; unset, xdist's `auto` derives it from the host. Set it to 0 to
# run in the controller when reproducing an order-dependence failure.
#
# Coverage measures `scripts/` — the only executable code the repo still owns.
# The floor is set just under the measured value and is a ratchet, not a target:
# raise it when coverage rises, and treat a drop below it as the regression it
# is. A floor left below the measured value banks slack that hides a drop.
uv run --extra dev pytest -n "${HARNESS_TEST_WORKERS:-auto}" --durations=20 --cov=scripts --cov=skills/design-system/assets --cov-fail-under=85

echo "=== design-token drift guard ==="
# Fail the gate if docs/index.html's generated :root block has drifted from
# skills/design-system/assets/03-tokens/tokens.json — the source of truth.
# The guidance catalog stays guarded and hand-authored; this block is
# mechanical, generated content, so it is built from the tokens and held to them
# here instead.
uv run --extra dev python skills/design-system/assets/build_design_tokens.py --check

echo ""
echo "All checks passed."

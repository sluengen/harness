#!/usr/bin/env bash
set -euo pipefail

GATE_UNRUNNABLE_EXIT=97

for _tool in node jq; do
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
uv run --extra dev mypy scripts skills/design-system/assets

echo "=== pytest ==="
uv run --extra dev pytest -n "${HARNESS_TEST_WORKERS:-auto}" --durations=20 --cov=scripts --cov=skills/design-system/assets --cov-fail-under=85

echo "=== design-token drift guard ==="
uv run --extra dev python skills/design-system/assets/build_design_tokens.py --check

echo ""
echo "All checks passed."

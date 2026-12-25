"""The comment check a consumer copies in runs with no plugin beside it.

Admitted under ADR 0017 D5 class (a), behaviour of executable code: every
assertion runs a detector under node in a fixture repository and reads its exit
code. Nothing here reads the script's source.

``/harness:hydrate`` step 9 writes, on request, the plugin's
``scripts/comment-check.js`` into a consumer as ``scripts/comment-check.cjs``,
with a stamp line inserted after its first line, and offers a gate line that runs
it with ``--base``. The consumer's CI runner has no plugin installed, so the copy
must run with nothing the plugin keeps beside the detector: no
``harness-config.js`` and no ``scripts/package.json``. The fixture makes that
hard by declaring ``"type": "module"`` at its root, which is what a ``.js`` copy
would trip over. Each exit must equal the plugin detector's over the same range.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from tests.unit._prose import REPO_ROOT

DETECTOR = REPO_ROOT / "scripts" / "comment-check.js"
COPY = "scripts/comment-check.cjs"
STAMP = (
    "/** harness@0.0.0: a copy of the plugin's scripts/comment-check.js, written by "
    "/harness:hydrate, which refreshes it. Edit the plugin's, not this. */\n"
)


def _node() -> str:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node not available")
    return node


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=True)


def _commit(repo: Path, files: dict[str, str], message: str) -> None:
    for name, text in files.items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", message)


def _stamped_copy() -> str:
    first, rest = DETECTOR.read_text(encoding="utf-8").split("\n", 1)
    return f"{first}\n{STAMP}{rest}"


def _consumer(tmp_path: Path) -> Path:
    """An ESM consumer on ``main`` whose ``dev`` sits at its first commit, then the copy added."""
    repo = tmp_path / "consumer"
    repo.mkdir()
    subprocess.run(["git", "init", "-b", "main"], cwd=repo, capture_output=True, check=True)
    _git(repo, "config", "user.email", "t@example.com")
    _git(repo, "config", "user.name", "t")
    _commit(
        repo,
        {"package.json": '{"type": "module"}\n', "app.js": "export const a = 1;\n"},
        "base",
    )
    _git(repo, "branch", "dev")
    _commit(repo, {COPY: _stamped_copy()}, "vendor the comment check")
    return repo


def _exits(repo: Path, base: str) -> tuple[int, int]:
    """The copy's exit and the plugin detector's, each over ``base`` to ``HEAD``."""
    runs = []
    for script in (repo / COPY, DETECTOR):
        proc = subprocess.run(
            [_node(), str(script), "--repo", ".", "--base", base],
            cwd=repo,
            capture_output=True,
            text=True,
            timeout=60,
        )
        runs.append(proc.returncode)
    return runs[0], runs[1]


def test_the_copy_stands_alone_in_the_fixture(tmp_path: Path) -> None:
    """Nothing the plugin keeps beside its detector is beside the copy."""
    repo = _consumer(tmp_path)
    assert sorted(p.name for p in (repo / "scripts").iterdir()) == ["comment-check.cjs"]


def test_the_commit_adding_the_copy_passes_its_own_check(tmp_path: Path) -> None:
    """The range that vendors the copy adds no comment outside the keep-list."""
    repo = _consumer(tmp_path)
    assert _exits(repo, "dev") == (0, 0)


def test_a_range_adding_a_comment_fails_both(tmp_path: Path) -> None:
    """A range adding a comment exits 1 from the copy, as from the plugin's detector."""
    repo = _consumer(tmp_path)
    _commit(repo, {"lib.js": "export const b = 2;\n// says what b is\n"}, "add")
    assert _exits(repo, "dev") == (1, 1)


def test_shell_substitution_reports_comments_and_ignores_heredocs(tmp_path: Path) -> None:
    repo = _consumer(tmp_path)
    substitution = r'x="$(eval "echo \"a\"")"'
    heredoc = substitution + '\necho "b"\ncat <<\'EOF\'\na 5" pipe\n# generated text\nEOF\n'
    _commit(repo, {"run.sh": heredoc}, "add shell script with heredoc data")
    heredoc_exits = _exits(repo, "dev")
    _commit(repo, {"run.sh": substitution + "\n# a plain comment\n"}, "add a shell comment")
    assert (heredoc_exits, _exits(repo, "dev")) == ((0, 0), (1, 1))


def test_an_unresolvable_base_exits_two_from_both(tmp_path: Path) -> None:
    """A base the runner never fetched exits 2 from the copy, as from the plugin's detector."""
    repo = _consumer(tmp_path)
    assert _exits(repo, "origin/dev") == (2, 2)


def test_a_range_adding_a_docstring_reference_fails_both(tmp_path: Path) -> None:
    repo = _consumer(tmp_path)
    _commit(repo, {"app.py": '"""Contract.\nCAL-123.\n"""\n'}, "add")
    assert _exits(repo, "dev") == (1, 1)


def test_regex_text_passes_and_real_comments_fail_both(tmp_path: Path) -> None:
    repo = _consumer(tmp_path)
    _commit(repo, {"app.js": "const f = async () => await /[/** #123 */]/;\n"}, "regex")
    assert _exits(repo, "dev") == (0, 0)
    _git(repo, "branch", "after-regex")
    _commit(repo, {"division.js": "const speed = distance / /** CAL-123. */ time;\n"}, "division")
    assert _exits(repo, "after-regex") == (1, 1)

"""The release hop's two mechanical decisions, computed by scripts.

``/promote <src> to <dst>`` makes two decisions that need no judgement:

* **Which branch each word names.** ``scripts/harness-config.js branch <word>``
  resolves a canonical role key the repo declares under ``branches:`` to its
  branch, and any other word to itself. A configuration source the reader cannot
  parse refuses with exit 2 and an empty stdout, because the literal fallback
  would push a branch named ``release`` when the declared release branch is
  ``main``.
* **Whether the merge is content-trivial.** ``scripts/content-trivial.js <dst>
  <src>`` answers true exactly when merging ``<src>`` into ``<dst>`` leaves
  ``<src>``'s own tip tree, which decides whether the release PR can take
  ``<src>`` itself as its head. The answer is a tree comparison, not ancestry: a
  ``<dst>`` carrying a merge commit ``<src>`` lacks, but no content, is still
  trivial. A conflict or a ref that does not resolve is exit 2, never an answer.

These run the scripts over fixture checkouts, whose operand is the checkout
itself; the index rule in ``.claude/rules/scripts.md`` governs guards over what
ships, and this module is not one.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from tests.unit._prose import REPO_ROOT

READER = REPO_ROOT / "scripts" / "harness-config.js"
HELPER = REPO_ROOT / "scripts" / "content-trivial.js"


def _node() -> str:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node not available")
    return node


def _run(script: Path, *args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [_node(), str(script), *args],
        capture_output=True,
        text=True,
        timeout=60,
        cwd=cwd,
    )


def _resolve(repo: Path, word: str) -> subprocess.CompletedProcess[str]:
    return _run(READER, "--repo", str(repo), "branch", word)


def _config_repo(tmp_path: Path, yaml: str) -> Path:
    repo = tmp_path / "cfg"
    repo.mkdir()
    (repo / "harness.yaml").write_text(yaml)
    return repo


DECLARED = "branches:\n  integration: dev\n  release: main\n  hotfix: hf\n"


@pytest.mark.parametrize(
    ("word", "expected"),
    [
        ("integration", "dev"),
        ("release", "main"),
        ("staging", "staging"),
        ("hotfix", "hotfix"),
        ("feature/x", "feature/x"),
        ("dev", "dev"),
    ],
)
def test_a_word_resolves_to_its_declared_role_branch_or_to_itself(
    tmp_path: Path, word: str, expected: str
) -> None:
    """AC-1: a declared canonical role key names its branch; every other word,
    an undeclared canonical key and a non-canonical declared key included, is the
    literal ref."""
    proc = _resolve(_config_repo(tmp_path, DECLARED), word)
    assert (proc.returncode, proc.stdout) == (0, expected + "\n"), proc.stderr


def test_the_flow_spelling_resolves_the_same(tmp_path: Path) -> None:
    """AC-1: the CLI reads through the shared reader, so the one-line spelling a
    repo may declare resolves like the block spelling."""
    repo = _config_repo(tmp_path, "branches: {integration: dev, release: trunk}\n")
    proc = _resolve(repo, "release")
    assert (proc.returncode, proc.stdout) == (0, "trunk\n"), proc.stderr


def test_a_repo_declaring_no_branches_resolves_every_word_to_itself(tmp_path: Path) -> None:
    """AC-1: with no ``branches:`` declared, a role key is undeclared and literal."""
    repo = _config_repo(tmp_path, "tracker: none\n")
    proc = _resolve(repo, "integration")
    assert (proc.returncode, proc.stdout) == (0, "integration\n"), proc.stderr


def test_an_unreadable_branches_block_refuses_rather_than_guessing(tmp_path: Path) -> None:
    """AC-1b: a ``branches:`` block the reader cannot parse is exit 2 with nothing
    on stdout, so no caller can read the literal word as an answer."""
    repo = _config_repo(tmp_path, "branches:\n  integration: dev\n  release: |\n    main\n")
    proc = _resolve(repo, "release")
    assert proc.returncode == 2
    assert proc.stdout == ""
    assert "harness.yaml" in proc.stderr


def test_a_repo_that_is_not_a_directory_refuses(tmp_path: Path) -> None:
    """AC-1b: a mistyped ``--repo`` would otherwise read as a repo with no config."""
    proc = _resolve(tmp_path / "absent", "release")
    assert proc.returncode == 2
    assert proc.stdout == ""


@pytest.mark.parametrize(
    "argv",
    [(), ("branch",), ("branch", "a", "b"), ("resolve", "release"), ("--repo",)],
)
def test_a_malformed_invocation_is_a_usage_error(tmp_path: Path, argv: tuple[str, ...]) -> None:
    proc = _run(READER, *argv, cwd=_config_repo(tmp_path, DECLARED))
    assert proc.returncode == 64
    assert proc.stdout == ""


def test_the_repo_defaults_to_the_working_directory(tmp_path: Path) -> None:
    proc = _run(READER, "branch", "release", cwd=_config_repo(tmp_path, DECLARED))
    assert (proc.returncode, proc.stdout) == (0, "main\n"), proc.stderr


def test_requiring_the_reader_runs_no_command(tmp_path: Path) -> None:
    """The hooks ``require`` this module, so the CLI must stay behind
    ``require.main`` and the exports must stay the three readers."""
    proc = subprocess.run(
        [
            _node(),
            "-e",
            "const m = require(process.argv[1]);"
            "process.stdout.write(Object.keys(m).sort().join(','));",
            str(READER),
            "branch",
            "release",
        ],
        capture_output=True,
        text=True,
        timeout=60,
        cwd=_config_repo(tmp_path, DECLARED),
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == (
        "declaredBranches,declaredCadence,declaredLoop,declaredPaths,declaredTracker"
    )


def _git(cwd: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout.strip()


def _commit(cwd: Path, name: str, text: str) -> None:
    (cwd / name).write_text(text)
    _git(cwd, "add", name)
    _git(cwd, "commit", "-q", "-m", f"{name}: {text.strip()}")


@pytest.fixture
def hop(tmp_path: Path) -> Path:
    """A ``main`` and a ``dev`` that has moved one commit past it."""
    repo = tmp_path / "hop"
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
    _commit(repo, "app.txt", "one\n")
    _git(repo, "checkout", "-q", "-b", "dev")
    _commit(repo, "feature.txt", "new\n")
    return repo


def _trivial(repo: Path, dst: str, src: str) -> subprocess.CompletedProcess[str]:
    return _run(HELPER, "--repo", str(repo), dst, src)


def test_a_destination_behind_the_source_is_content_trivial(hop: Path) -> None:
    """AC-2: ``main`` contributes nothing, so the merge's tree is ``dev``'s."""
    proc = _trivial(hop, "main", "dev")
    assert (proc.returncode, proc.stdout) == (0, "content-trivial: true\n"), proc.stderr


def test_a_destination_carrying_its_own_content_is_not(hop: Path) -> None:
    """AC-2: a hotfix on ``main`` that ``dev`` lacks makes the merged tree differ."""
    _git(hop, "checkout", "-q", "main")
    _commit(hop, "hotfix.txt", "fix\n")
    proc = _trivial(hop, "main", "dev")
    assert (proc.returncode, proc.stdout) == (0, "content-trivial: false\n"), proc.stderr


def test_a_merge_commit_carrying_no_content_is_still_trivial(hop: Path) -> None:
    """AC-2: the release merge commit ``dev`` never received leaves ``main``
    ahead by ancestry and equal in content, which is the case an ancestry check
    gets wrong."""
    _git(hop, "checkout", "-q", "main")
    _git(hop, "merge", "-q", "--no-ff", "-m", "release", "dev")
    _git(hop, "checkout", "-q", "dev")
    _commit(hop, "next.txt", "later\n")
    proc = _trivial(hop, "main", "dev")
    assert (proc.returncode, proc.stdout) == (0, "content-trivial: true\n"), proc.stderr


def test_content_the_source_already_carries_is_trivial(hop: Path) -> None:
    """AC-2: a hotfix on ``main`` whose change ``dev`` already carries adds
    nothing to the merge, so the answer is the tree comparison's."""
    _git(hop, "checkout", "-q", "main")
    _commit(hop, "feature.txt", "new\n")
    proc = _trivial(hop, "main", "dev")
    assert (proc.returncode, proc.stdout) == (0, "content-trivial: true\n"), proc.stderr


def test_a_conflict_exits_2_with_no_answer(hop: Path) -> None:
    """AC-2: a conflicted merge has no tree to compare, so nothing is printed as one."""
    _commit(hop, "app.txt", "dev side\n")
    _git(hop, "checkout", "-q", "main")
    _commit(hop, "app.txt", "main side\n")
    proc = _trivial(hop, "main", "dev")
    assert proc.returncode == 2
    assert proc.stdout == ""
    assert "conflict" in proc.stderr


@pytest.mark.parametrize(("dst", "src"), [("nope", "dev"), ("main", "nope"), ("main", "--all")])
def test_an_unresolvable_ref_exits_2(hop: Path, dst: str, src: str) -> None:
    """AC-2: a ref that names no commit is a refusal, never ``false``."""
    proc = _trivial(hop, dst, src)
    assert proc.returncode == 2
    assert proc.stdout == ""


def test_a_directory_outside_any_checkout_exits_2(tmp_path: Path) -> None:
    proc = _trivial(tmp_path, "main", "dev")
    assert proc.returncode == 2
    assert proc.stdout == ""


@pytest.mark.parametrize("argv", [(), ("main",), ("main", "dev", "extra"), ("--repo",)])
def test_a_malformed_helper_invocation_is_a_usage_error(hop: Path, argv: tuple[str, ...]) -> None:
    proc = _run(HELPER, *argv, cwd=hop)
    assert proc.returncode == 64
    assert proc.stdout == ""


def test_the_helper_defaults_to_the_working_directory(hop: Path) -> None:
    proc = _run(HELPER, "main", "dev", cwd=hop)
    assert (proc.returncode, proc.stdout) == (0, "content-trivial: true\n"), proc.stderr

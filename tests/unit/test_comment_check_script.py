"""The comment detector, ``scripts/comment-check.js``, as a module and as a gate.

Admitted under ADR 0017 D5 class (a), behaviour of executable code: every
assertion runs the detector under node, either through its exported
``addedComments`` or through its command line in a fixture repository, and reads
what it returns. Nothing here reads the script's source.

The detector answers one question for the hook and the gate alike: which
comments does the after-version carry that the before-version does not, outside
the keep-list. A comment that already existed is never reported, wherever it
moved, and a comment leader inside a string, a heredoc or a block scalar is not a
comment.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from tests._gitutil import indexed_text
from tests.unit._prose import REPO_ROOT

DETECTOR = REPO_ROOT / "scripts" / "comment-check.js"

DRIVER = """
const m = require(process.argv[1]);
const cases = JSON.parse(require("fs").readFileSync(0, "utf8"));
process.stdout.write(JSON.stringify(cases.map(
  (c) => m.addedComments(c.file, c.before, c.after)
)));
"""


def _node() -> str:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node not available")
    return node


def _detect(cases: list[tuple[str, str, str]]) -> list[list[dict[str, object]] | None]:
    """Run ``addedComments`` over each ``(file, before, after)`` and return the answers."""
    payload = [{"file": f, "before": b, "after": a} for f, b, a in cases]
    proc = subprocess.run(
        [_node(), "-e", DRIVER, str(DETECTOR)],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    result: list[list[dict[str, object]] | None] = json.loads(proc.stdout)
    return result


def _lines(found: list[dict[str, object]] | None) -> list[object]:
    assert found is not None, "the extension should be mapped"
    return [f["line"] for f in found]


FAMILIES = [
    ("app.js", "const a = 1;\n", "const a = 1;\n// says what a is\n", 2),
    ("app.ts", "let a = 1;\n", "let a = 1; // says what a is\n", 1),
    ("lib.rs", "fn a() {}\n", "fn a() {}\n/* says what a is */\n", 2),
    ("app.py", "a = 1\n", "a = 1\n# says what a is\n", 2),
    ("pyproject.toml", "[tool]\nx = 1\n", "[tool]\n# says what x is\nx = 1\n", 2),
    ("run.sh", "echo hi\n", "echo hi\n# says what echo does\n", 2),
    ("ci.yaml", "a: 1\n", "a: 1  # says what a is\n", 1),
]


@pytest.mark.parametrize(
    ("file", "before", "after", "line"), FAMILIES, ids=[f[0] for f in FAMILIES]
)
def test_a_comment_an_edit_adds_is_reported(file: str, before: str, after: str, line: int) -> None:
    """Each mapped family reports the comment the after-version adds, at its line."""
    (found,) = _detect([(file, before, after)])
    assert _lines(found) == [line]


@pytest.mark.parametrize(
    ("file", "before", "after", "line"), FAMILIES, ids=[f[0] for f in FAMILIES]
)
def test_an_existing_comment_is_never_reported(
    file: str, before: str, after: str, line: int
) -> None:
    """The same text on both sides reports nothing: only what the change adds counts."""
    (found,) = _detect([(file, after, after + "\n")])
    assert _lines(found) == []


def test_a_moved_comment_is_not_reported() -> None:
    """A comment carried to another line with its code already existed."""
    before = "function a() {}\n// keeps b honest\nfunction b() {}\n"
    after = "// keeps b honest\nfunction b() {}\nfunction a() {}\n"
    (found,) = _detect([("app.js", before, after)])
    assert _lines(found) == []


def test_editing_code_beside_a_trailing_comment_is_not_reported() -> None:
    """Changing the code on a line leaves its trailing comment pre-existing."""
    (found,) = _detect([("app.py", "a = 1  # unit: metres\n", "a = 2  # unit: metres\n")])
    assert _lines(found) == []


def test_a_rewritten_comment_is_reported() -> None:
    """New comment text is a comment this change wrote, wherever it sits."""
    (found,) = _detect([("app.py", "a = 1  # unit: metres\n", "a = 1  # unit: feet\n")])
    assert _lines(found) == [1]


STRINGS = [
    ("app.js", 'const u = "https://example.com";\nconst s = "/* no */";\n'),
    ("app.js", "const t = `line\n// still a string\n`;\n"),
    ("app.js", "const r = /a\\/\\/b/;\n"),
    ("app.py", 'a = "#"\nb = """\n# inside a string\n"""\n'),
    ("app.py", "a = f'{x}#{y}'\n"),
    ("run.sh", "echo '#' \"#\" $# ${#x} a#b\n"),
    ("run.sh", "cat <<EOF\n# heredoc text\nEOF\necho done\n"),
    ("run.sh", "cat <<-'END'\n\t# heredoc text\n\tEND\n"),
    ("ci.yaml", "a: '#'\nb: \"#\"\nc: a#b\n"),
    ("ci.yaml", "run: |\n  echo hi\n  # shell inside a block scalar\nnext: 1\n"),
    ("pyproject.toml", 'a = """\n# inside a string\n"""\nb = \'#\'\n'),
]


@pytest.mark.parametrize(("file", "after"), STRINGS)
def test_comment_leaders_inside_strings_are_not_comments(file: str, after: str) -> None:
    """A leader inside a string, a regex, a heredoc or a block scalar is text."""
    (found,) = _detect([(file, "", after)])
    assert _lines(found) == []


@pytest.mark.parametrize("file", ["run.sh", "run.bash"])
def test_comments_after_shell_command_substitution(file: str) -> None:
    substitution = r'x="$(eval "echo \"a\"")"'
    heredoc_input = substitution + '\necho "b"\ncat <<\'EOF\'\na 5" pipe\n# generated text\nEOF\n'
    (found, heredoc) = _detect(
        [
            (file, "", substitution + "\n# a plain comment\n"),
            (file, "", heredoc_input),
        ]
    )
    assert (found, heredoc) == ([{"line": 2, "text": "a plain comment"}], [])


def test_nested_shell_substitution_restores_the_enclosing_quote() -> None:
    after = (
        'x="$(\n'
        '  # a comment inside the command\n'
        '  (printf "%s" "$(cat <<\'EOF\'\n'
        ')"\n'
        '# generated text\n'
        'EOF\n'
        '  )")\n'
        '  printf "%s" \\\n'
        r'    \) \" \#' + '\n'
        ') # outer string text"\n'
        '# a real comment\n'
    )
    (found,) = _detect([("run.sh", "", after)])
    assert found == [
        {"line": 2, "text": "a comment inside the command"},
        {"line": 11, "text": "a real comment"},
    ]


def test_shell_substitution_can_close_before_the_heredoc_body() -> None:
    after = "x=$(cat <<EOF)\n# generated text\nEOF\n# a real comment\n"
    (found,) = _detect([("run.sh", "", after)])
    assert found == [{"line": 4, "text": "a real comment"}]


def test_shell_heredoc_can_start_in_the_enclosing_double_quote() -> None:
    after = 'x="$(cat <<EOF)\n# generated text\nEOF\n"\n# a real comment\n'
    (found,) = _detect([("run.sh", "", after)])
    assert found == [{"line": 5, "text": "a real comment"}]


def test_arithmetic_command_ends_at_a_shell_comment_boundary() -> None:
    after = "((1))# a real comment\nx=$((1))#word\n"
    (found,) = _detect([("run.bash", "", after)])
    assert found == [{"line": 1, "text": "a real comment"}]


@pytest.mark.parametrize("command", ["cat <<<word", "echo $((1<<n))", " ((1<<n)) "])
def test_shell_substitution_distinguishes_heredoc_openers(command: str) -> None:
    after = f'x="$({command})"\n# a real comment\n'
    (found,) = _detect([("run.bash", "", after)])
    assert found == [{"line": 2, "text": "a real comment"}]


def test_python_docstrings_without_references_pass() -> None:
    """A docstring can state the contract."""
    after = 'def f():\n    """Say what f is."""\n    return 1\n'
    (found,) = _detect([("app.py", "", after)])
    assert _lines(found) == []


def test_a_block_comment_is_one_finding_at_its_first_added_line() -> None:
    """A block comment reports once, however many lines it spans."""
    after = "const a = 1;\n/*\n one\n two\n*/\n"
    (found,) = _detect([("app.js", "const a = 1;\n", after)])
    assert _lines(found) == [2]


def test_consecutive_line_comments_are_one_finding() -> None:
    """Adjacent own-line comments are one comment; a trailing one stands alone."""
    after = "# one\n# two\na = 1  # three\n"
    (found,) = _detect([("app.py", "", after)])
    assert _lines(found) == [1, 3]


KEPT = [
    ("app.js", "// external: the API returns 200 on failure\n"),
    ("app.js", "// eslint-disable-next-line no-console\n"),
    ("app.ts", "// @ts-expect-error the types lag the runtime\n"),
    ("app.js", "// prettier-ignore\n"),
    ("app.js", "/* istanbul ignore next */\n"),
    ("app.js", "/* c8 ignore next */\n"),
    ("app.js", "// biome-ignore lint: reason\n"),
    ("app.ts", '/// <reference types="node" />\n'),
    ("app.js", "//# sourceMappingURL=app.js.map\n"),
    ("app.js", "/**\n * Say what f returns.\n */\nfunction f() {}\n"),
    ("app.js", "/*! keep this banner */\n"),
    ("app.js", "// SPDX-License-Identifier: MIT\n"),
    ("app.js", "// Copyright 2026 Example\n"),
    ("app.js", "#!/usr/bin/env node\nconst a = 1;\n"),
    ("lib.rs", "/// Say what f returns.\nfn f() {}\n"),
    ("lib.rs", "//! Crate docs.\n"),
    ("app.py", "import os  # noqa: F401\n"),
    ("app.py", "x = y  # type: ignore[attr-defined]\n"),
    ("app.py", "if x:  # pragma: no cover\n    pass\n"),
    ("app.py", "# fmt: off\n"),
    ("app.py", "# pylint: disable=invalid-name\n"),
    ("app.py", "# -*- coding: utf-8 -*-\n"),
    ("app.py", "#!/usr/bin/env python3\n# -*- coding: utf-8 -*-\n"),
    ("app.py", "# size: generated table, split would scatter it\n"),
    ("run.sh", "#!/usr/bin/env bash\necho hi\n"),
    ("run.sh", "# shellcheck disable=SC2086\n"),
    ("ci.yaml", "# yaml-language-server: $schema=x.json\n"),
    ("ci.yaml", "# external: the runner image fixes this path\n"),
]


@pytest.mark.parametrize(("file", "after"), KEPT)
def test_each_keep_list_marker_passes(file: str, after: str) -> None:
    """Licence text, tool directives, ``external:``, doc comments, shebangs and cookies pass."""
    (found,) = _detect([(file, "", after)])
    assert _lines(found) == []


NOT_KEPT = [
    ("app.js", "// see external: x\n"),
    ("app.py", "a = 1\n#!/usr/bin/env python3\n"),
    ("app.js", "/**/\n"),
    ("app.js", "/* plain block */\n"),
    ("app.js", "/// three slashes, no reference\n"),
    ("app.py", "#: what the constant is\nA = 1\n"),
    ("app.js", "//: what the constant is\nconst A = 1;\n"),
]


@pytest.mark.parametrize(("file", "after"), NOT_KEPT)
def test_a_lookalike_of_a_keep_marker_is_reported(file: str, after: str) -> None:
    """A marker that does not lead its comment, or a doc mark the language lacks, is no keep."""
    (found,) = _detect([(file, "", after)])
    assert len(_lines(found)) == 1


@pytest.mark.parametrize("file", ["README.md", "index.html", "data.json", "main.go", "style.css"])
def test_unmapped_files_are_not_checked(file: str) -> None:
    """A file with no mapped syntax answers null rather than a clean empty list."""
    (found,) = _detect([(file, "", "<!-- x --> // y # z\n")])
    assert found is None


@pytest.mark.parametrize(
    "ext",
    [
        ".js",
        ".mjs",
        ".cjs",
        ".jsx",
        ".ts",
        ".tsx",
        ".mts",
        ".cts",
        ".rs",
        ".py",
        ".pyi",
        ".toml",
        ".sh",
        ".bash",
        ".yml",
        ".yaml",
    ],
)
def test_every_named_extension_is_mapped(ext: str) -> None:
    """Each extension the design names answers a list, so it is checked."""
    (found,) = _detect([("f" + ext, "", "")])
    assert found == []


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=True)
    return proc.stdout.strip()


def _commit(repo: Path, files: dict[str, str], message: str) -> None:
    for name, text in files.items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", message)


def _repo(tmp_path: Path, *, declared: bool = True) -> Path:
    """A repository on ``main`` with an ``integration`` branch ``dev`` at its first commit."""
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-b", "main"], cwd=repo, capture_output=True, check=True)
    _git(repo, "config", "user.email", "t@example.com")
    _git(repo, "config", "user.name", "t")
    config = "repo:\n  name: fixture\n"
    if declared:
        config += "branches:\n  integration: dev\n  release: main\n"
    _commit(repo, {"harness.yaml": config, "app.py": "a = 1  # unit: metres\n"}, "base")
    _git(repo, "branch", "dev")
    return repo


def _gate(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [_node(), str(DETECTOR), "--repo", str(repo), *args],
        cwd=repo,
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_the_gate_exits_one_and_names_each_added_comment(tmp_path: Path) -> None:
    """A range adding a comment fails, naming the file and line."""
    repo = _repo(tmp_path)
    _commit(repo, {"lib/new.js": "const a = 1;\n// says what a is\n"}, "add")
    proc = _gate(repo)
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert "lib/new.js:2" in proc.stdout


def test_the_gate_exits_zero_when_the_range_adds_no_comment(tmp_path: Path) -> None:
    """A range of code alone, beside an existing comment, passes."""
    repo = _repo(tmp_path)
    _commit(repo, {"app.py": "a = 2  # unit: metres\n", "b.js": "const b = 1;\n"}, "code")
    proc = _gate(repo)
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_the_gate_prints_what_it_compared_against(tmp_path: Path) -> None:
    """The output names the base ref, the merge base and the head it read."""
    repo = _repo(tmp_path)
    base = _git(repo, "rev-parse", "dev")
    _commit(repo, {"b.js": "const b = 1;\n"}, "code")
    head = _git(repo, "rev-parse", "HEAD")
    proc = _gate(repo)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "dev" in proc.stdout
    assert base[:12] in proc.stdout
    assert head[:12] in proc.stdout


def test_the_gate_reads_committed_head_not_the_working_tree(tmp_path: Path) -> None:
    """An uncommitted comment is not in the candidate, so it is not reported."""
    repo = _repo(tmp_path)
    _commit(repo, {"b.js": "const b = 1;\n"}, "code")
    (repo / "b.js").write_text("const b = 1;\n// uncommitted\n", encoding="utf-8")
    proc = _gate(repo)
    assert proc.returncode == 0, proc.stdout + proc.stderr


@pytest.mark.parametrize("state", ["unstaged", "staged", "untracked"])
def test_the_gate_warns_about_local_edits_excluded_from_its_scan(
    tmp_path: Path, state: str
) -> None:
    repo = _repo(tmp_path)
    warning = "warning: local changes matching the pathspec were excluded from the scan"
    args = ("--", "*.py")
    clean = _gate(repo, *args)
    assert clean.returncode == 0, clean.stdout + clean.stderr
    assert warning not in clean.stdout

    path = repo / ("new.py" if state == "untracked" else "app.py")
    edit = "a = 1\n# describes the assignment\n"
    path.write_text(edit, encoding="utf-8")
    if state == "staged":
        _git(repo, "add", path.name)

    local = _gate(repo, *args)
    assert local.returncode == 0, local.stdout + local.stderr
    assert warning in local.stdout
    assert "0 files changed, 0 checked" in local.stdout
    assert f"{path.name}:2:" not in local.stdout

    _commit(repo, {path.name: edit}, "add comment")
    committed = _gate(repo, *args)
    assert committed.returncode == 1, committed.stdout + committed.stderr
    assert warning not in committed.stdout
    assert f"{path.name}:2: describes the assignment" in committed.stdout


def test_the_gate_ignores_local_edits_outside_its_pathspec(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    (repo / "app.py").write_text("# local comment\n", encoding="utf-8")
    proc = _gate(repo, "--", ".", ":(exclude)app.py")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "warning:" not in proc.stdout


def test_the_range_starts_at_the_merge_base(tmp_path: Path) -> None:
    """A comment the integration branch gained after the branch point is not the candidate's."""
    repo = _repo(tmp_path)
    _git(repo, "checkout", "-q", "dev")
    _commit(repo, {"dev.py": "# landed on dev\n"}, "dev work")
    _git(repo, "checkout", "-q", "main")
    _commit(repo, {"b.js": "const b = 1;\n"}, "code")
    proc = _gate(repo)
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_a_renamed_file_keeps_its_comments(tmp_path: Path) -> None:
    """A rename compares against the old path, so its comments are not new."""
    repo = _repo(tmp_path)
    _git(repo, "mv", "app.py", "renamed.py")
    _git(repo, "commit", "-q", "-m", "rename")
    proc = _gate(repo)
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_the_remote_integration_branch_is_preferred(tmp_path: Path) -> None:
    """``origin/<integration>`` is the branch the candidate lands on, when it exists."""
    repo = _repo(tmp_path)
    _commit(repo, {"b.py": "# says what b is\nb = 1\n"}, "comment")
    _git(repo, "update-ref", "refs/remotes/origin/dev", "HEAD")
    proc = _gate(repo)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "origin/dev" in proc.stdout


def test_a_base_flag_overrides_the_declaration(tmp_path: Path) -> None:
    """``--base`` names the base outright."""
    repo = _repo(tmp_path)
    _commit(repo, {"b.py": "# says what b is\nb = 1\n"}, "comment")
    _git(repo, "branch", "later")
    proc = _gate(repo, "--base", "later")
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_a_pathspec_excludes_a_tree(tmp_path: Path) -> None:
    """Trailing pathspecs pass to git, so a repo can leave a tree out of its gate."""
    repo = _repo(tmp_path)
    _commit(repo, {"templates/t.yaml": "# a consumer-facing note\na: 1\n"}, "template")
    assert _gate(repo).returncode == 1
    proc = _gate(repo, "--", ".", ":(exclude)templates/")
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_an_undeclared_integration_branch_exits_two(tmp_path: Path) -> None:
    """With no declaration and no ``--base``, the range cannot be resolved."""
    repo = _repo(tmp_path, declared=False)
    _commit(repo, {"b.py": "# says what b is\n"}, "comment")
    assert _gate(repo).returncode == 2


def test_an_unknown_base_exits_two(tmp_path: Path) -> None:
    """A base that names no commit is a range that could not be resolved, never a pass."""
    repo = _repo(tmp_path)
    assert _gate(repo, "--base", "no-such-ref").returncode == 2


def test_a_directory_that_is_not_a_repository_exits_two(tmp_path: Path) -> None:
    """Outside a work tree there is no range at all."""
    plain = tmp_path / "plain"
    plain.mkdir()
    assert _gate(plain, "--base", "dev").returncode == 2


def test_unrelated_history_exits_two(tmp_path: Path) -> None:
    """No merge base means no range."""
    repo = _repo(tmp_path)
    _git(repo, "checkout", "-q", "--orphan", "island")
    _commit(repo, {"c.py": "c = 1\n"}, "island")
    assert _gate(repo, "--base", "dev").returncode == 2


def test_usage_errors_exit_64(tmp_path: Path) -> None:
    """An unknown flag is a usage error, distinct from findings and from an unresolved range."""
    repo = _repo(tmp_path)
    assert _gate(repo, "--no-such-flag").returncode == 64


def _stub(bindir: Path, name: str, body: str) -> None:
    stub = bindir / name
    stub.write_text("#!/bin/sh\n" + body + "\n")
    stub.chmod(0o755)


def _run_verify(tmp_path: Path, node_exit_on_check: int) -> subprocess.CompletedProcess[str]:
    """Run the indexed ``verify.sh`` under stubs; ``node`` answers the comment check."""
    bindir = tmp_path / f"bin-{node_exit_on_check}"
    bindir.mkdir()
    for name in ("uv", "jq", "ruff", "mypy", "pytest"):
        _stub(bindir, name, "exit 0")
    _stub(
        bindir,
        "node",
        'case "$*" in *comment-check.js*) exit ' + str(node_exit_on_check) + " ;; esac\nexit 0",
    )
    script = tmp_path / "verify-from-index.sh"
    script.write_text(indexed_text("scripts/verify.sh"), encoding="utf-8")
    return subprocess.run(
        ["/bin/bash", str(script)],
        cwd=REPO_ROOT,
        env={"PATH": str(bindir)},
        capture_output=True,
        text=True,
        timeout=100,
    )


def test_verify_maps_an_unresolved_range_to_the_unrunnable_exit(tmp_path: Path) -> None:
    """The gate runs the comment check, and a range it cannot resolve is 97, not red or green."""
    proc = _run_verify(tmp_path, 2)
    assert proc.returncode == 97, proc.stdout + proc.stderr


def test_verify_fails_on_an_added_comment(tmp_path: Path) -> None:
    """Findings from the comment check fail the gate."""
    proc = _run_verify(tmp_path, 1)
    assert proc.returncode == 1, proc.stdout + proc.stderr


@pytest.mark.parametrize(
    ("file", "source", "expected"),
    [
        ("app.js", "/** Contract.\n * CAL-123 added this.\n */\n", [2]),
        ("app.js", "const matcher = /[/** #123 */]/;\n", []),
        ("app.ts", "if (enabled) /[/** #123 */]/.test(value);\n", []),
        ("app.js", "function f() { return /[/** #123 */]/; }\n", []),
        ("app.js", "const speed = distance / /** CAL-123. */ time / scale;\n", [1]),
        ("app.js", "const of = 10; const speed = of / /** CAL-123. */ 2;\n", [1]),
        ("app.js", "const value = { valueOf() { return 6; } } / /** CAL-123. */ 2;\n", [1]),
        ("app.js", "const await = 10; const speed = await / /** CAL-123. */ 2;\n", [1]),
        ("app.js", "for (const item of /[/** #123 */]/.source) {}\n", []),
        ("app.js", "if (enabled) {} /[/** #123 */]/.test(value);\n", []),
        ("app.js", 'function f() {}\n/[/** #123 */]/.test("x");\n', []),
        ("app.js", 'class Example {}\n/[/** #123 */]/.test("x");\n', []),
        ("app.js", "const await = 10; const speed = await / [/** CAL-123. */ 2][0] / 1;\n", [1]),
        ("app.js", "async function f() { await /[/** #123 */]/; }\n", []),
        ("app.js", "function* f() { yield /[/** #123 */]/; }\n", []),
        ("app.js", "const f = function() {} / [/** CAL-123. */ 2][0] / 1;\n", [1]),
        ("app.js", "const f = async () => await /[/** #123 */]/;\n", []),
        ("app.js", "const o = { async f() { await /[/** #123 */]/; } };\n", []),
        ("app.js", "const o = { *f() { yield /[/** #123 */]/; } };\n", []),
        ("app.js", 'const n = 1\nfunction f() {}\n/[/** #123 */]/.test("x");\n', []),
        ("app.ts", "const v = <number>input / /** CAL-123. */ 2;\n", [1]),
        ("app.tsx", "const v = <div>/** CAL-123 */{/* Ordinary. */}</div>;\n", [1]),
        ("app.jsx", "const v = <div>/** CAL-123 */</div>;\n", []),
        ("app.js", "const v = `${1 / /** CAL-123. */ 2}`;\n", [1]),
        ("app.js", "const broken = ;\n/** CAL-123. */\n// Ordinary.\n", [3]),
        ("lib.rs", "/// Contract.\n/// ADR 0022.\n", [2]),
        (
            "lib.rs",
            "/** Contract.\n * Example: /* outer /* inner */ end */\n * CAL-123.\n */\n"
            "pub fn f() {}\n// Separate comment.\n",
            [3, 6],
        ),
        ("lib.rs", "//! ADR-022.\n// unrelated comment\n", [1, 2]),
        (
            "lib.rs",
            'const TEXT: &str = r#"A quote: "\n"#;\n/// CAL-123.\npub fn f() {}\n',
            [3],
        ),
        (
            "lib.rs",
            'const TEXT: &[u8] = br##"A quote: "#\n/// CAL-123 is text.\n"##;\n',
            [],
        ),
        (
            "lib.rs",
            "const QUOTE: char = '\"';\n/// CAL-123.\npub fn f<'a>(s: &'a str) {}\n",
            [2],
        ),
        ("app.py", '"""Contract.\nAC-3.\n"""\n', [2]),
        ("app.py", '\ufeff"""CAL-123."""\n', [1]),
        ("app.py", '# external: generated\r"""CAL-123."""\r', [2]),
        ("app.py", '# external: generated\r\n"""CAL-123."""\r\n', [2]),
        ("app.py", 'class C:\n    """See #123."""\n', [2]),
        ("app.py", 'def f():\n    """CAL-123."""\n', [2]),
        ("app.pyi", 'async def f(\n    x: str,\n):\n    r"""CAL-123."""\n', [4]),
        ("app.py", 'class C: "CAL-123"; pass\n', [1]),
        ("app.py", 'def f():\n    ("Contract."\n     "CAL-123")\n', [3]),
        ("app.py", 'def f():\n    x = """CAL-123."""\n', []),
        ("app.py", 'def f():\n    f"""CAL-123."""\n    """AC-3."""\n', []),
        ("app.py", 'def f():\n    b"CAL-123"\n', []),
        ("app.py", 'def f():\n    """CAL-123.""" + suffix\n', []),
        ("app.py", 'def f() -> lambda: str:\n    """CAL-123."""\n', [2]),
        ("app.py", 'value = f"""{row["""# CAL-123"""]}"""\n', []),
        (
            "app.py",
            'value = f"""{item:{width}} {f"""{row["""# CAL-123"""]}"""}"""\n'
            'def f():\n    """AC-3."""\n',
            [3],
        ),
        ("app.py", 'if True:\n    """CAL-123."""\n', []),
        ("app.py", 'x = 1; """CAL-123."""\n', []),
        ("app.py", '"""UTF-8, ISO-8601, SHA-256, RSA-2048, RFC-2119."""\n', []),
        ("app.py", '"""See owner/repo#123 and app/CAL-123.md."""\n', []),
        ("app.js", "/** See `app/CAL-123.md` and AC-3. */\n", [1]),
        ("app.js", "/** external: CAL-123 identifies the upstream behavior. */\n", []),
        ("lib.rs", "/// SPDX-License-Identifier: CAL-123\n", []),
        ("app.py", '"""pragma: CAL-123."""\n', []),
    ],
)
def test_added_references_in_documentation(file: str, source: str, expected: list[int]) -> None:
    (found,) = _detect([(file, "", source)])
    assert _lines(found) == expected


@pytest.mark.parametrize(
    ("file", "original", "moved", "extended", "line"),
    [
        (
            "app.js",
            "/** Contract.\n * CAL-123.\n */\nconst f = 1;\n",
            "const g = 2;\n/** Contract.\n * CAL-123.\n */\nconst f = 2;\n",
            "const g = 2;\n/** Contract.\n * CAL-123.\n * CAL-123.\n */\nconst f = 2;\n",
            4,
        ),
        (
            "app.py",
            'def f():\n    """Contract.\n    CAL-123.\n    """\n    return 1\n',
            'x = 2\ndef f():\n    """Contract.\n    CAL-123.\n    """\n    return 2\n',
            'x = 2\ndef f():\n    """Contract.\n    CAL-123.\n'
            '    CAL-123.\n    """\n    return 2\n',
            5,
        ),
    ],
)
def test_documentation_uses_the_existing_reference_multiset(
    file: str, original: str, moved: str, extended: str, line: int
) -> None:
    kept, added = _detect([(file, original, moved), (file, original, extended)])
    assert _lines(kept) == []
    assert _lines(added) == [line]

"""The PATH class (CI-2), the empty-HOME smoke, and the dash-readable shell
lines (CI-4) of the light round ci-tool-path.

Four guards live here, and one rule for every one of them
(ci-tool-path-r2-C1-1): a guard fails only when the round's regression is
back — a pre-round arrangement restored, the helper's promise broken — and it
passes when an owner reshapes or removes its own line in a way that keeps the
round's work.

The first holds the round's own work and the helper's own claims, and
nothing it did not write: test_the_converted_arrangements_stay_converted
reads the eleven files the round converted and no other file of the suite,
and holds that no line of a converted file gives PATH a /usr/bin string
literal beyond the row's at-most count — one grammar of the pre-round
arrangement (``_PRE_ROUND_PATH``: a dict entry, an assignment or keyword
argument, a named constant with or without parentheses, or a setenv call);
test_the_helper_adds_one_directory_with_one_link and
test_the_session_folder_is_removed_at_exit hold the helper's own promises.
None of the four can fail for a line of a file another unit holds or adds: a
converted line its owner rewrote around the helper call, removed, or
replaced by the ambient environment matches the grammar nowhere and passes,
a shell line its owner renamed is met with a skip that still holds the
pre-round form is not back — sought on any line the ``{prefix}`` placeholder
reaches, renamed or not — and a row whose file an owner removed passes.
(ORCH-69 -- a round's guard never pins what another unit owns; the author of
a later test finds its answer in the helper's docstring.)

The second starts the real launcher, ``sh py/launch.sh cli --version``,
under a with_uv() PATH with an empty HOME and holds exit 0: the helper, not
the machine's Homebrew cellar, is what the launcher may lean on.

The third holds the two shell lines of CI-4 by reading the line from the
test file that carries it and running it under /bin/dash (present on this
machine; skipped where it is not) and under /bin/sh: the old forms erred only
under dash, which /bin/sh is on ubuntu ('shift: can't shift that many'; a
printf that knows no \\x escape), so the line itself must be what dash reads.
Where the owner's line has moved the guard skips, but holds that the
pre-round form — ``shift`` after the prefix, on any line the ``{prefix}``
placeholder reaches, renamed or not, and ``\\xff\\xfe`` in the lint
command — is not back.

The fourth reads the breaks table (ci_tool_path_breaks.json) and holds that
each break's ``old`` stands at most once in its file — exactly once where
the file is the round's own (the ``own`` lines of wave-3/paths.txt), and
only at most once where the file is another unit's, whose owner may reshape
or remove the line (ci-tool-path-r2-C1-1) — the property
rewrite/tools/run_breaks.py demands of every row. The walk and the lint
walk's not-found return are exercised over a stand-in repository by
test_the_table_walk_relaxation_over_a_tmp_repo, which fails when the
relaxation is taken back to exactly-once for every row or the not-found
return is made a stranger (the second confirmation of the round).
"""

from __future__ import annotations

import ast
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests.tool_path import with_tools, with_uv
from tests.tree import repository, tree_path

TESTS = Path(__file__).resolve().parents[1]

requires_dash = pytest.mark.skipif(
    not Path("/bin/dash").exists(), reason="/bin/dash does not exist on this machine"
)

# The files the round itself owns (the ``own`` lines of wave-3/paths.txt at
# the round's landing: today next/tests/tool_path.py, the file of rows B14,
# M4, M1 and C1-1-atexit). A row that names one of these is pinned exactly:
# the file is the round's own work. Every other row names a file another
# unit holds or adds, and is pinned at most once, passing at 0.
OWNED = {"next/tests/tool_path.py"}

# The eleven arrangements the round converted (the breaks B1 to B11), one row
# apiece. The pre-round arrangement is one grammar, `_PRE_ROUND_PATH` below:
# PATH given a string literal that begins with /usr/bin and is not wrapped in
# a helper call — as a dict entry (`"PATH": "/usr/bin..."`), an assignment or
# keyword argument (`path="/usr/bin..."`), a named constant with or without
# parentheses (`_PATH_FLOOR = ("/usr/bin...")`, the spelling of
# unit/test_delivery_pr_cmd.py at df1669a3, ci-tool-path-r2-C1-2), or a
# setenv call (`setenv("PATH", "/usr/bin...")`). `at_most` is how many lines
# of that grammar may stand in the file (measured on this round's tree,
# 2026-12-02, the first round's commit c64d2e16: exactly one real line of the
# same text stands beside the converted one in test_cycles_cmd.py;
# re-measured under the grammar on this tree, 2026-12-04: in
# hooks/test_hook_core_caller.py the subprocess environment of
# test_tc_rewrite_quotes_plugin_root, and in hooks/test_launcher.py the three
# launch(path="/usr/bin:/bin", ...) calls of the off-path and missing-uv
# tests, stand beside the converted lines). Each file's exact pre-round line
# is the `new` of its break in ci_tool_path_breaks.json. The round's guard
# reads these eleven files and no other: a line of any other file, whatever
# it spells, is not this round's to pin.
CONVERTED = [
    {"file": "hooks/test_hook_core_caller.py", "at_most": 1},
    {"file": "hooks/test_hook_core_prompt.py", "at_most": 0},
    {"file": "hooks/test_launcher.py", "at_most": 3},
    {"file": "hooks/test_sibling_import.py", "at_most": 0},
    {"file": "unit/test_delivery_cmd.py", "at_most": 0},
    {"file": "unit/test_delivery_pr_cmd.py", "at_most": 0},
    {"file": "unit/test_cycles_cmd.py", "at_most": 1},
    {"file": "unit/test_gate_plan_route.py", "at_most": 0},
    {"file": "unit/test_verdicts_rest_review.py", "at_most": 0},
    {"file": "unit/test_delivery_governed_cmd.py", "at_most": 0},
    {"file": "unit/test_delivery_pr_flow.py", "at_most": 0},
]

# The grammar of the pre-round arrangement (ci-tool-path-r2-C1-1): a name
# that carries ``path`` given a quoted literal by ``=``, a quoted ``PATH`` key
# given a quoted literal by ``:``, or a ``setenv("PATH", ...)`` call — the
# literal in each case beginning /usr/bin directly, an optional opening
# parenthesis between the two sides at most, so a helper call
# (``with_uv(...)``, ``with_tools(...)``, the conversion) is matched nowhere.
_PRE_ROUND_PATH = re.compile(
    r'(?:["\']PATH["\']\s*:|setenv\(\s*["\']PATH["\']\s*,'
    r'|[A-Za-z_0-9]*path[A-Za-z_0-9]*\s*=)'
    r'\s*\(?\s*["\']/usr/bin',
    re.IGNORECASE,
)


def _conversion_strangers(root: Path) -> list[str]:
    """The strangers of the converted-arrangements walk over the tests tree
    ``root`` (the real one, or a stand-in a test builds). The pre-round
    arrangement is the grammar, counted line by line against the row's
    at_most: a line the owner removed, rewrote around the helper call, or
    replaced by the ambient environment matches nowhere and passes, and the
    pre-round literal put back in any of its spellings is the round's
    regression (ci-tool-path-r2-C1-1)."""
    strangers = []
    for row in CONVERTED:
        path = root / row["file"]
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        stood = sum(1 for raw in text.splitlines() if _PRE_ROUND_PATH.search(raw))
        if stood > row["at_most"]:
            strangers.append(
                f'{row["file"]}: {stood} lines give PATH a /usr/bin literal of '
                f"the pre-round arrangement, at most {row['at_most']} may"
            )
    return strangers


def test_the_converted_arrangements_stay_converted():
    """The eleven conversions stay converted: no line of a converted file
    gives PATH a /usr/bin string literal beyond the row's at-most count — the
    grammar of the pre-round arrangement, not the helper call, is what is
    counted. A file its owner has since removed, renamed, reshaped around
    the helper, or handed to the ambient environment makes its row pass: the
    guard holds the round's own work, not the tree's shape, and reads these
    eleven files and no other -- it holds no line number and no line's text
    but the rows' own grammar (ORCH-69)."""
    strangers = _conversion_strangers(TESTS)
    assert not strangers, "converted arrangements undone:\n" + "\n".join(strangers)


def _table_strangers(repo: Path | None, table: Path) -> list[str]:
    """The strangers of the breaks-table walk over the repository root
    ``repo``, whose rows are read from ``table``. With no root given, every
    row's file is resolved by the tree's one resolver of a row -- the rows of
    the round's own table name their file from the repository root, ``next/``
    staged, bare promoted."""
    rows = json.loads(table.read_text(encoding="utf-8"))
    strangers = [] if rows else ["the table holds rows"]
    seen = set()
    for row in rows:
        if row["id"] in seen:
            strangers.append(f'{row["id"]}: two breaks are named {row["id"]}')
        seen.add(row["id"])
        if row["old"] == row["new"]:
            strangers.append(f'{row["id"]}: old and new are the same text')
        if not row["tests"] or not row["why"]:
            strangers.append(f'{row["id"]}: the row names no test or no why')
        path = tree_path(row["file"]) if repo is None else repo / row["file"]
        if row["file"] not in OWNED and not path.exists():
            continue  # a file its owner removed: the row passes
        text = path.read_text(encoding="utf-8")
        count = text.count(row["old"])
        if row["file"] in OWNED and count != 1:
            strangers.append(
                f'{row["id"]}: the old text stands {count} times '
                f'in {row["file"]}, not once'
            )
        elif row["file"] not in OWNED and count > 1:
            strangers.append(
                f'{row["id"]}: the old text stands {count} times '
                f'in {row["file"]}, at most once'
            )
    return strangers


def test_breaks_table_rows_stand_once_in_their_files():
    """The table the round hands to run_breaks.py: every row's ``old`` stands
    exactly once in a file the round owns, and at most once anywhere else --
    an owner's reshape of its own line leaves the row to run_breaks.py's
    CANNOT APPLY, not to a red guard (ci-tool-path-r2-C1-1)."""
    strangers = _table_strangers(
        None, Path(__file__).parent / "ci_tool_path_breaks.json")
    assert not strangers, "the breaks table drifted:\n" + "\n".join(strangers)


def test_owner_reshapes_pass_and_the_pre_round_line_fails(tmp_path):
    """The owner reshapes the confirmers measured — a converted line
    reworded around the helper call, the import of the helper respelled, the
    shell line's variable renamed, the converted line replaced by the
    ambient environment — leave every guard green, where the pre-round line
    put back fails its guard, renamed or not (ci-tool-path-r2-C1-1)."""
    root = tmp_path / "tests"
    (root / "unit").mkdir(parents=True)
    (root / "hooks").mkdir()
    # (1) a converted line reworded around the helper call (B8's file)
    (root / "unit" / "test_gate_plan_route.py").write_text(
        "from tests.tool_path import with_uv\n"
        '_BASE = "/usr/bin:/bin"\n'
        '            env={"HOME": str(Path(root).parent), "PATH": with_uv(_BASE)},\n',
        encoding="utf-8",
    )
    # (2) the import respelled and the helper called through the module
    # (B2's file)
    (root / "hooks" / "test_hook_core_prompt.py").write_text(
        "from tests import tool_path\n"
        "    result, code = cmd_hooks.selftest("
        'plugin_root, {"PATH": tool_path.with_uv()}, rules=entry)\n',
        encoding="utf-8",
    )
    # (3) the shell line's variable renamed, the line itself kept (B12's
    # file), beside the converted environment line the round left (B1's)
    (root / "hooks" / "test_hook_core_caller.py").write_text(
        "from tests.tool_path import with_uv\n"
        "    environment = dict(os.environ, PATH=with_uv())\n"
        "        line = f\"{prefix} :; printf '%s\\\\n' \\\"$PATH\\\"\"\n",
        encoding="utf-8",
    )
    # the reshapes pass: no stranger anywhere, and the renamed shell line is
    # met with the moved-line skip, the pre-round form not being back
    assert _conversion_strangers(root) == [], _conversion_strangers(root)
    caller_source = (root / "hooks" / "test_hook_core_caller.py").read_text(
        encoding="utf-8")
    command, strangers = _caller_command(caller_source)
    assert (command, strangers) == (None, []), (command, strangers)

    # (1b) the owner replaces the converted line by the ambient environment,
    # helper import dropped: no /usr/bin literal stands, and the walk — the
    # grammar alone now — passes (ci-tool-path-r2-C1-1, the second
    # confirmation)
    (root / "unit" / "test_gate_plan_route.py").write_text(
        "            env=dict(os.environ, HOME=str(Path(root).parent)),\n",
        encoding="utf-8",
    )
    assert _conversion_strangers(root) == [], _conversion_strangers(root)

    # the pre-round lines put back fail their guard
    (root / "unit" / "test_gate_plan_route.py").write_text(
        '            env={"HOME": str(Path(root).parent), "PATH": "/usr/bin:/bin"},\n',
        encoding="utf-8",
    )
    (root / "hooks" / "test_hook_core_prompt.py").write_text(
        "    result, code = cmd_hooks.selftest("
        'plugin_root, {"PATH": "/usr/bin:/bin"}, rules=entry)\n',
        encoding="utf-8",
    )
    (root / "hooks" / "test_hook_core_caller.py").write_text(
        "        script = f\"{prefix} shift; printf '%s\\\\n' \\\"$PATH\\\"\"\n",
        encoding="utf-8",
    )
    strangers = _conversion_strangers(root)
    assert any("test_gate_plan_route.py" in one for one in strangers), strangers
    assert any("test_hook_core_prompt.py" in one for one in strangers), strangers
    _, caller_strangers = _caller_command(
        (root / "hooks" / "test_hook_core_caller.py").read_text(encoding="utf-8"))
    assert caller_strangers, "the pre-round shift form is not reported"

    # (3b) the variable renamed AND the pre-round shift put back: the
    # pre-round form is sought on any line the placeholder reaches, renamed
    # or not — a stranger, never a skip (ci-tool-path-r2-C1-1)
    (root / "hooks" / "test_hook_core_caller.py").write_text(
        "        line = f\"{prefix} shift; printf '%s\\\\n' \\\"$PATH\\\"\"\n",
        encoding="utf-8",
    )
    _, renamed_strangers = _caller_command(
        (root / "hooks" / "test_hook_core_caller.py").read_text(encoding="utf-8"))
    assert renamed_strangers, "the renamed pre-round shift form is not reported"


def test_the_table_walk_relaxation_over_a_tmp_repo(tmp_path):
    """The breaks-table walk and the lint walk over a stand-in repository
    (ci-tool-path-r2-C1-1, the second confirmation): a row on a file the
    round owns is pinned exactly, a row on another unit's file passes at 0 —
    the owner's reshape, the with_uv(_BASE) spelling — and is a stranger
    standing twice, a row whose file the owner removed passes, the lint
    command the owner reshaped away is no stranger, and the pre-round
    \\xff\\xfe printf put back is one."""
    repo = tmp_path / "repo"
    (repo / "next" / "tests" / "unit").mkdir(parents=True)
    (repo / "next" / "tests" / "tool_path.py").write_text(
        "# the helper: with_uv(base) appends one directory\n", encoding="utf-8")
    (repo / "next" / "tests" / "unit" / "test_gate_plan_route.py").write_text(
        "from tests.tool_path import with_uv\n"
        '_BASE = "/usr/bin:/bin"\n'
        '_BASE = "/usr/bin:/bin"\n'
        '            env={"HOME": str(Path(root).parent), "PATH": with_uv(_BASE)},\n',
        encoding="utf-8",
    )

    def row(break_id: str, where: str, old: str) -> dict:
        return {"id": break_id, "file": where, "old": old, "new": "the break",
                "tests": ["tests/unit/test_any.py::test_any"], "why": "held"}

    table = repo / "next" / "tests" / "unit" / "stand_in_breaks.json"
    table.write_text(json.dumps([
        row("owned-ok", "next/tests/tool_path.py", "with_uv(base) appends"),
        row("owned-gone", "next/tests/tool_path.py",
            "the line the owner rewrote away"),
        row("other-reshaped", "next/tests/unit/test_gate_plan_route.py",
            'env={"HOME": str(Path(root).parent), "PATH": "/usr/bin:/bin"},'),
        row("other-twice", "next/tests/unit/test_gate_plan_route.py",
            '_BASE = "/usr/bin:/bin"'),
        row("file-gone", "next/tests/unit/test_taken_by_its_owner.py",
            "anything at all"),
    ]), encoding="utf-8")

    strangers = _table_strangers(repo, table)
    assert len(strangers) == 2, strangers
    assert any("owned-gone" in one for one in strangers), strangers
    assert any("other-twice" in one for one in strangers), strangers

    # the lint walk: a command the owner reshaped away is no stranger, the
    # pre-round \\xff\\xfe printf put back is
    moved, not_found = _lint_command('    "commands.lint": RUN_LINT,\n')
    assert (moved, not_found) == (None, []), (moved, not_found)
    back, back_strangers = _lint_command(
        "    \"commands.lint\": \"printf '%s' '\\xff\\xfe' >> trace\",\n")
    assert back is None and back_strangers, (back, back_strangers)


def test_the_helper_adds_one_directory_with_one_link():
    """with_uv() appends exactly one directory, its single entry a link to the
    ambient uv, that directory neither the ambient uv's own nor one of the
    checkout's; with_tools() answers a directory of its own whose entries are
    the named tools and nothing more. Both work whatever the order of calls:
    the uv link's directory and a with_tools() directory are sub-folders of
    the session's folder, side by side (CI-2)."""
    real_uv = shutil.which("uv")
    if real_uv is None:
        pytest.skip("uv is not installed")
    checkout = repository()[0]
    tools_dir = with_tools(["git", "sh"])
    one_dir = None
    for base in ("/usr/bin:/bin", ""):
        answer = with_uv(base)
        parts = answer.split(os.path.pathsep)
        stem = base.split(os.path.pathsep) if base else []
        assert parts == stem + [parts[-1]], (base, answer)
        one_dir = Path(parts[-1])
        assert sorted(os.listdir(one_dir)) == ["uv"], one_dir
        assert os.path.realpath(one_dir / "uv") == os.path.realpath(real_uv)
        ambient = os.path.dirname(os.path.abspath(real_uv))
        assert one_dir.resolve() != Path(ambient), (one_dir, ambient)
        assert not one_dir.resolve().is_relative_to(Path(checkout).resolve()), one_dir
        assert Path(tools_dir).parent == one_dir.parent, (tools_dir, one_dir)
    assert one_dir is not None
    assert sorted(os.listdir(tools_dir)) == ["git", "sh"], tools_dir


def test_the_session_folder_is_removed_at_exit(tmp_path):
    """The session's folder is a folder of the process's own under the system
    temp folder (the temp root the TMPDIR of the process names), never under
    the checkout, and gone when the process that made it ends."""
    temp_root = tmp_path / "t"
    temp_root.mkdir()
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["TMPDIR"] = str(temp_root)
    code = (
        "import tests.tool_path as t;"
        "t.with_uv(); tools_dir = t.with_tools(['sh']);"
        "print(t._session_root()); print(tools_dir)"
    )
    done = subprocess.run(
        [sys.executable, "-B", "-c", code], cwd=str(TESTS.parent), env=env,
        capture_output=True, text=True, timeout=120,
    )
    assert done.returncode == 0, done.stderr
    printed = [line for line in done.stdout.splitlines() if line.strip()]
    assert len(printed) == 2, done.stdout
    checkout = repository()[0]
    for line in printed:
        folder = Path(line)
        resolved = folder.resolve()
        assert resolved.is_relative_to(temp_root.resolve()), line
        assert not resolved.is_relative_to(Path(checkout).resolve()), line
        assert not folder.exists(), f"the session folder outlived the process: {line}"


def test_real_launcher_reaches_uv_through_the_helper():
    """sh py/launch.sh cli --version under with_uv() with an empty HOME exits
    0: the session's uv link answers, where the runners' old arrangements
    answered 'uv is not installed' (run 46810807935, CI-2)."""
    if shutil.which("uv") is None:
        pytest.skip("uv is not installed")
    plugin = TESTS.parent / "plugins" / "vsdd-factory"
    env = dict(os.environ)
    env["PATH"] = with_uv()
    # the helper must have appended a directory of its own whose single entry
    # is the link to the real uv: a base alone is what starved the runners
    uv_dir = Path(env["PATH"].rsplit(os.path.pathsep, 1)[-1])
    assert uv_dir != Path("/bin"), env["PATH"]
    assert (uv_dir / "uv").is_symlink(), env["PATH"]
    env["HOME"] = ""
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    done = subprocess.run(
        ["sh", str(plugin / "py" / "launch.sh"), "cli", "--version"],
        capture_output=True, text=True, env=env, timeout=120, cwd=str(plugin),
    )
    assert done.returncode == 0, done.stderr
    assert "vsdd 1.0" in done.stdout


def _caller_command(source: str) -> tuple[str | None, list[str]]:
    """The shell line of test_tc_rewrite_quotes_plugin_root, read from the
    source given, and the strangers met on the way: the pre-round ``shift``
    form back in the file — sought on any line the ``{prefix}`` placeholder
    reaches, the variable renamed or not — is the round's regression
    (ci-tool-path-r2-C1-1), while a line its owner renamed or reshaped away
    is no stranger at all."""
    back = [line for line in source.splitlines()
            if re.search(r'\{prefix\}\s+shift\b', line)]
    if back:
        return None, ["the pre-round shift form is back in the caller test"]
    found = re.findall(r'script = f"\{prefix\} ([^;]+); printf', source)
    if found:
        return found[0], []
    return None, []


@requires_dash
def test_caller_shell_line_reads_the_same_under_dash(tmp_path):
    """CI-4 (1): the shell line of test_tc_rewrite_quotes_plugin_root, read
    from its file, must be one every POSIX sh reads after an assignment: under
    dash the old ``shift`` died with 'can't shift that many' (exit 2), where
    macOS sh let it pass. ``:`` is a special built-in, so the assignment stays
    for the printf that follows, in a POSIX sh. A line its owner has since
    renamed or reshaped skips the run, the pre-round form held not back."""
    source = (TESTS / "hooks" / "test_hook_core_caller.py").read_text(encoding="utf-8")
    command, strangers = _caller_command(source)
    assert not strangers, strangers
    if command is None:
        pytest.skip("the caller quote test's shell line moved")
    bindir = tmp_path / "plugín root" / "bin"
    bindir.mkdir(parents=True)
    script = f"PATH='{bindir}' {command}; printf '%s\\n' \"$PATH\""
    for shell in ("/bin/dash", "/bin/sh"):
        done = subprocess.run(
            [shell, "-c", script], capture_output=True, text=True, timeout=30,
            env={"PATH": "/usr/bin:/bin", "HOME": str(tmp_path)},
        )
        assert done.returncode == 0, (shell, done.stderr)
        assert done.stdout.strip().split(":")[0] == str(bindir), (shell, done.stdout)


def _lint_command(source: str) -> tuple[str | None, list[str]]:
    """The lint command of test_tail_capped_and_replacement_decoded, read from
    the source given, and the strangers met on the way: the pre-round
    ``\\xff\\xfe`` printf back in the file is the round's regression, while a
    command its owner reshaped away is no stranger at all."""
    back = [line for line in source.splitlines()
            if "commands.lint" in line and "printf" in line and "\\xff" in line]
    if back:
        return None, ["the pre-round \\xff\\xfe form is back in the lint test"]
    found = re.findall(r'"commands\.lint": ("printf [^"]*")', source)
    if found:
        return ast.literal_eval(found[0]), []
    return None, []


@requires_dash
def test_printf_lint_line_is_octal_so_dash_emits_the_bytes(tmp_path):
    """CI-4 (2): the lint command of test_tail_capped_and_replacement_decoded,
    read from its file, must spell its bytes in escapes every printf reads.
    dash's printf knows no \\x escape, so the old '\\xff\\xfe' printed the
    four characters and the assertion that the bytes were decoded failed on
    ubuntu. '\\377\\376' is the same two bytes in octal. A command its owner
    has since reshaped skips the run, the pre-round form held not back."""
    source = (TESTS / "unit" / "test_init_detect_trials.py").read_text(encoding="utf-8")
    command, strangers = _lint_command(source)
    assert not strangers, strangers
    if command is None:
        pytest.skip("the lint command moved")
    for shell in ("/bin/dash", "/bin/sh"):
        done = subprocess.run(
            [shell, "-c", command], capture_output=True, timeout=30,
            env={"PATH": os.environ.get("PATH", ""), "HOME": str(tmp_path)},
        )
        assert done.returncode == 0, (shell, done.stderr)
        assert done.stdout[:2] == b"\xff\xfe", (shell, done.stdout)
        assert b"binary" in done.stdout
        assert b"\\x" not in done.stdout, (shell, done.stdout)

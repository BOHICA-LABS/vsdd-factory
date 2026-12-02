"""The PATH class (CI-2), the empty-HOME smoke, and the dash-readable shell
lines (CI-4) of the light round ci-tool-path.

Four guards live here.

The first holds the round's own work and the helper's own claims, and
nothing it did not write: test_the_converted_arrangements_stay_converted
reads the eleven files the round converted and no other file of the suite,
and holds that each still calls tests.tool_path the way the round left it;
test_the_helper_adds_one_directory_with_one_link and
test_the_session_folder_is_removed_at_exit hold the helper's own promises.
None of the three can fail for a line of a file another unit holds or adds:
the first round's walker walked every test file for a PATH literal against an
allow table of other units' lines, went red on a stacked level's file, and is
gone (ORCH-69 -- a round's guard never pins what another unit owns; the
author of a later test finds its answer in the helper's docstring).

The second starts the real launcher, ``sh py/launch.sh cli --version``,
under a with_uv() PATH with an empty HOME and holds exit 0: the helper, not
the machine's Homebrew cellar, is what the launcher may lean on.

The third holds the two shell lines of CI-4 by reading the line from the
test file that carries it and running it under /bin/dash (present on this
machine; skipped where it is not) and under /bin/sh: the old forms erred only
under dash, which /bin/sh is on ubuntu ('shift: can't shift that many'; a
printf that knows no \\x escape), so the line itself must be what dash reads.

The fourth reads the breaks table (ci_tool_path_breaks.json) and holds that
each break's ``old`` stands exactly once in its file — the property
rewrite/tools/run_breaks.py demands of every row.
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

TESTS = Path(__file__).resolve().parents[1]

requires_dash = pytest.mark.skipif(
    not Path("/bin/dash").exists(), reason="/bin/dash does not exist on this machine"
)

# The eleven arrangements the round converted (the breaks B1 to B11), one row
# apiece. `gone` is the pre-round line's exact stripped text (the `new` of the
# file's break in ci_tool_path_breaks.json), `at_most` how many lines of that
# text may stand in the file (measured on this round's tree, 2026-12-02, the
# first round's commit c64d2e16: exactly one real line of the same text stands
# beside the converted one in test_cycles_cmd.py), and `uses` the helper call
# the conversion left in the file. The round's guard reads these eleven files
# and no other: a line of any other file, whatever it spells, is not this
# round's to pin.
CONVERTED = [
    {"file": "hooks/test_hook_core_caller.py",
     "gone": 'environment = dict(os.environ, PATH="/usr/bin:/bin")',
     "at_most": 0,
     "uses": "with_uv("},
    {"file": "hooks/test_hook_core_prompt.py",
     "gone": 'result, code = cmd_hooks.selftest(plugin_root, {"PATH": "/usr/bin:/bin"}, rules=entry)',
     "at_most": 0,
     "uses": "with_uv("},
    {"file": "hooks/test_launcher.py",
     "gone": 'path="/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin",',
     "at_most": 0,
     "uses": "with_uv("},
    {"file": "hooks/test_sibling_import.py",
     "gone": '"PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin",',
     "at_most": 0,
     "uses": "with_uv("},
    {"file": "unit/test_delivery_cmd.py",
     "gone": 'env={"HOME": str(tmp_path), "PATH": "/usr/bin:/bin:/usr/local:/usr/local/bin:/opt/homebrew/bin"},',
     "at_most": 0,
     "uses": "with_uv("},
    {"file": "unit/test_delivery_pr_cmd.py",
     "gone": '_PATH_FLOOR = "/usr/bin:/bin:/usr/local:/usr/local/bin:/opt/homebrew/bin"',
     "at_most": 0,
     "uses": "with_uv("},
    {"file": "unit/test_cycles_cmd.py",
     "gone": 'environ = {"HOME": str(root.parent), "PATH": "/usr/bin:/bin", "TERM": "dumb"}',
     "at_most": 1,
     "uses": "with_uv("},
    {"file": "unit/test_gate_plan_route.py",
     "gone": 'env={"HOME": str(Path(root).parent), "PATH": "/usr/bin:/bin"},',
     "at_most": 0,
     "uses": "with_uv("},
    {"file": "unit/test_verdicts_rest_review.py",
     "gone": 'environ = {"HOME": str(root.parent), "PATH": "/usr/bin:/bin", "TERM": "dumb"}',
     "at_most": 0,
     "uses": "with_uv("},
    {"file": "unit/test_delivery_governed_cmd.py",
     "gone": 'ENV = {"HOME": "", "PATH": "/usr/bin:/bin:/usr/local:/usr/local/bin:/opt/homebrew/bin"}',
     "at_most": 0,
     "uses": "with_uv("},
    {"file": "unit/test_delivery_pr_flow.py",
     "gone": 'monkeypatch.setenv("PATH", "/usr/bin:/bin")',
     "at_most": 0,
     "uses": "with_tools("},
]


def test_the_converted_arrangements_stay_converted():
    """The eleven conversions stay converted: the pre-round arrangement (the
    break's ``new``) stands no more often than the row allows, and the helper
    call that replaced it is in the file. A file its owner has since removed
    or renamed makes its row pass: the guard holds the round's own work, not
    the tree's shape, and reads these eleven files and no other -- it holds
    no line number and no line's text but the rows' own (ORCH-69)."""
    strangers = []
    for row in CONVERTED:
        path = TESTS / row["file"]
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        stood = sum(1 for raw in text.splitlines() if raw.strip() == row["gone"])
        if stood > row["at_most"]:
            strangers.append(
                f'{row["file"]}: {stood} lines read the pre-round arrangement, at '
                f'most {row["at_most"]} may: {row["gone"]}'
            )
        missing = [token for token in ("from tests.tool_path import", row["uses"])
                   if token not in text]
        if missing:
            strangers.append(f'{row["file"]}: the conversion is gone, {missing}')
    assert not strangers, "converted arrangements undone:\n" + "\n".join(strangers)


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
    checkout = TESTS.parents[1]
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
    checkout = TESTS.parents[1]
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


@requires_dash
def test_caller_shell_line_reads_the_same_under_dash(tmp_path):
    """CI-4 (1): the shell line of test_tc_rewrite_quotes_plugin_root, read
    from its file, must be one every POSIX sh reads after an assignment: under
    dash the old ``shift`` died with 'can't shift that many' (exit 2), where
    macOS sh let it pass. ``:`` is a special built-in, so the assignment stays
    for the printf that follows, in a POSIX sh."""
    source = (TESTS / "hooks" / "test_hook_core_caller.py").read_text(encoding="utf-8")
    found = re.findall(r'script = f"\{prefix\} ([^;]+); printf', source)
    assert found, "the caller quote test's shell line moved"
    command = found[0]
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


@requires_dash
def test_printf_lint_line_is_octal_so_dash_emits_the_bytes(tmp_path):
    """CI-4 (2): the lint command of test_tail_capped_and_replacement_decoded,
    read from its file, must spell its bytes in escapes every printf reads.
    dash's printf knows no \\x escape, so the old '\\xff\\xfe' printed the
    four characters and the assertion that the bytes were decoded failed on
    ubuntu. '\\377\\376' is the same two bytes in octal."""
    source = (TESTS / "unit" / "test_init_detect_trials.py").read_text(encoding="utf-8")
    found = re.findall(r'"commands\.lint": ("printf [^"]*")', source)
    assert found, "the lint command moved"
    command = ast.literal_eval(found[0])
    for shell in ("/bin/dash", "/bin/sh"):
        done = subprocess.run(
            [shell, "-c", command], capture_output=True, timeout=30,
            env={"PATH": os.environ.get("PATH", ""), "HOME": str(tmp_path)},
        )
        assert done.returncode == 0, (shell, done.stderr)
        assert done.stdout[:2] == b"\xff\xfe", (shell, done.stdout)
        assert b"binary" in done.stdout
        assert b"\\x" not in done.stdout, (shell, done.stdout)


def test_breaks_table_rows_stand_once_in_their_files():
    """The table the round hands to run_breaks.py: every row's ``old`` stands
    exactly once in its file, old and new differ, and the row names tests."""
    table = Path(__file__).parent / "ci_tool_path_breaks.json"
    rows = json.loads(table.read_text(encoding="utf-8"))
    assert rows, "the table holds rows"
    seen = set()
    repo = TESTS.parents[1]
    for row in rows:
        assert row["id"] not in seen, row["id"]
        seen.add(row["id"])
        assert row["old"] != row["new"], row["id"]
        assert row["tests"] and row["why"], row["id"]
        text = (repo / row["file"]).read_text(encoding="utf-8")
        assert text.count(row["old"]) == 1, (
            f'{row["id"]}: the old text stands {text.count(row["old"])} times '
            f'in {row["file"]}, not once'
        )

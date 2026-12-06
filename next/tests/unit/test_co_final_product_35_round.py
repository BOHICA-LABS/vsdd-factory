"""The selftest's ``launch_failed`` detail carries the launcher's own sentence.

``vsdd hooks selftest`` starts every case through the real launcher (``sh
py/launch.sh hook gate``). When the launcher cannot start the hook it exits 2
and writes its own sentence with the remedy to stderr — no Python at the
floor, no uv, a broken install — and that line is no block line, so ``_judge``
answered the status ``launch_failed`` with the fixed detail ``exit 2 with no
block line on stderr`` and threw the sentence away (ORCH-160): the person who
ran the selftest, or reads the hooks.selftest line of ``vsdd doctor``, was
told that a hook failed to launch and not why or what to do, although the
launcher said both. The detail now carries the launcher's first non-empty
stderr line — the product's ``vsdd-factory: `` prefix taken off, bounded to
200 characters — and keeps the fixed text only where the launcher said
nothing. Measured on the base (round co-final-product-35, 2026-12-06): under
the runner stand-in with the ``VSDD_FACTORY_SELFTEST_NO_UV`` seam the case
read ``{'status': 'launch_failed', 'detail': 'exit 2 with no block line on
stderr'}``, the same answer the hosted macOS leg of run 46950733850 printed.

Round co-final-product-35 (close-out, last pass). Every other case's verdict
and detail stay byte for byte the base's: the blocked line still reads
``blocked``, and a case whose launcher says nothing keeps the fixed detail.

Second pass of the round: the launcher's sentence is not always the first
non-empty line of stderr. On the py_floor path launch.sh leaves uv's own
stderr unredirected, and on a broken install the runner's traceback comes
first, so a carry of the first line rode uv's ``error:`` or
``Traceback`` in and dropped the remedy all the same. ``_judge`` now takes
the first non-empty line that starts with the product's ``vsdd-factory: ``
prefix and only falls back to the first non-empty line.

Third pass of the round (co-final-product-67). The prefix is not the
launcher's alone: on the exit-13 path hook.py's own floor check writes a
``vsdd-factory: `` line before the launcher's ``fail`` sentence, and the
first prefixed pick carried the runner's line and dropped the remedy
(co-final-product-35-C2-2). The sentence is now known by the grammar
``launch.sh``'s ``fail()`` writes in gate mode, and the LAST line of that
form is carried — its message without the fixed tail, the code in
brackets, under a bound of 300 that holds the longest sentence whole, a
cut line ending in ``' ...'`` (ORCH-842). The carried line is cleaned of
every character that is not printable and stderr is split at the newline
alone (ORCH-843), and the launcher's child output decodes with
``errors='replace'``, so a line that is no UTF-8 is that case's
``launch_failed`` and never an internal error of the command (ORCH-844).

Fourth pass of the round (the close-out's last). The capture of the
launcher's child is byte-level with a replacement decode, so a carriage
return inside the launcher's own sentence is no newline of the capture's
own making (ORCH-843); the pick of the carried line runs on the cleaned
text, so a line made only of characters that are not printable is passed
over and a readable line behind it is carried
(co-final-product-67-C1-1); and the order of the picks — the LAST line of
the launcher's fail form, the FIRST prefixed line, the first non-empty
line — is pinned by tests of its own (co-final-product-35-C2-2).
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

from vsdd.cli import cmd_hooks


#: The launcher's gate-mode sentence for a Python below the floor (launch.sh
#: ``fail py_floor``): the remedy first, the blocked-until clause last.
MSG_PY_FLOOR = (
    "vsdd-factory: uv found no Python 3.11 or newer. In your own terminal run: "
    "uv python install 3.12, then restart Claude Code. If the problem persists, "
    "check: uv --version, and: uv cache dir. Guarded tool calls are blocked "
    "until this is fixed. [py_floor]"
)

STATUS_TEXT = "exit 2 with no block line on stderr"


def _case():
    return SimpleNamespace(rule="fixture-decide", code="no_decision")


def test_launch_failed_detail_carries_the_launchers_sentence():
    """A launcher line that is no block line rides in the detail, the
    product's prefix taken off, after the fixed status text."""
    detail = cmd_hooks._judge(_case(), 2, "vsdd-factory: boom, the runner is gone\n", {})
    assert detail == (
        "launch_failed",
        "exit 2 with no block line on stderr: boom, the runner is gone",
    )


def test_launch_failed_detail_names_the_floor_remedy():
    """The real py_floor sentence: the remedy is named in the text, the
    prefix is gone, and a blank line ahead of it is skipped."""
    status, detail = cmd_hooks._judge(_case(), 2, "\n \n" + MSG_PY_FLOOR + "\n", {})
    assert status == "launch_failed"
    assert detail.startswith(STATUS_TEXT + ": "), detail
    carried = detail[len(STATUS_TEXT) + 2 :]
    assert "uv found no Python 3.11 or newer" in carried, detail
    assert "uv python install 3.12" in carried, detail
    assert not carried.startswith("vsdd-factory: "), detail


def test_launch_failed_detail_carries_the_launchers_line_past_uv_noise():
    """The py_floor path measured on this worker: launch.sh leaves uv's own
    stderr unredirected, so uv's ``error:`` line and its hint are written
    before the launcher's ``fail`` sentence — and the detail carries the
    launcher's sentence with the remedy, not uv's first line."""
    stderr = (
        "error: No interpreter found for Python >=3.11 in virtual environments "
        "or managed installations\n"
        "\n"
        "hint: A managed Python download is available at "
        "https://docs.astral.sh/uv/getting-started.md\n" + MSG_PY_FLOOR + "\n"
    )
    status, detail = cmd_hooks._judge(_case(), 2, stderr, {})
    assert status == "launch_failed"
    assert detail.startswith(STATUS_TEXT + ": "), detail
    carried = detail[len(STATUS_TEXT) + 2:]
    assert "uv found no Python 3.11 or newer" in carried, detail
    assert "uv python install 3.12" in carried, detail
    assert not carried.startswith("error:"), detail


def test_launch_failed_detail_carries_the_runner_line_past_a_traceback():
    """A broken install (msg_launch_failed through ``launch_rc_1``): the
    hook runner raises at import and its traceback fills stderr first, and
    the detail carries the launcher's sentence, not the traceback's."""
    stderr = (
        "Traceback (most recent call last):\n"
        "  File \"hook.py\", line 3, in <module>\n"
        "ImportError: the factory's hook module is broken\n"
        "vsdd-factory: the hook runner could not run (exit 1). In your own "
        "terminal check: uv --version, then reinstall the plugin, and restart "
        "Claude Code. Guarded tool calls are blocked until this is fixed. "
        "[launch_rc_1]\n"
    )
    status, detail = cmd_hooks._judge(_case(), 2, stderr, {})
    assert status == "launch_failed"
    assert detail.startswith(STATUS_TEXT + ": "), detail
    carried = detail[len(STATUS_TEXT) + 2:]
    assert "the hook runner could not run" in carried, detail
    assert "Traceback" not in carried, detail


def test_launch_failed_detail_bounds_the_carried_sentence():
    """A chatty stderr cannot flood the FAIL line: the bound holds and a line
    cut by it ends in the cut mark ``' ...'`` (ORCH-842). The bound is 300,
    over the longest sentence launch.sh's ``fail()`` writes (measured 210
    characters on 2026-12-06, base 92fe6a4b)."""
    line = "vsdd-factory: " + "x" * 5000
    status, detail = cmd_hooks._judge(_case(), 2, line + "\n", {})
    assert status == "launch_failed"
    assert detail == (
        STATUS_TEXT + ": " + "x" * cmd_hooks._DETAIL_CARRY + cmd_hooks._DETAIL_CUT_MARK
    )
    uncut = "vsdd-factory: " + "y" * 100
    assert cmd_hooks._judge(_case(), 2, uncut + "\n", {}) == (
        "launch_failed",
        STATUS_TEXT + ": " + "y" * 100,
    )


def test_launch_failed_prefers_the_last_launcher_sentence_over_a_prefix_only_runner_line():
    """The prefix is not the launcher's alone: hook.py's own floor check
    (the exit-13 path, defence in depth) writes a ``vsdd-factory: `` line
    before the launcher's ``fail`` sentence, and the runner's line must not
    take the remedy's place (co-final-product-35-C2-2)."""
    stderr = (
        "vsdd-factory: the hook runner needs Python 3.11 or newer; this is 3.10.\n"
        + MSG_PY_FLOOR
        + "\n"
    )
    status, detail = cmd_hooks._judge(_case(), 2, stderr, {})
    assert status == "launch_failed"
    carried = detail[len(STATUS_TEXT) + 2:]
    assert "uv python install 3.12" in carried, detail
    assert "this is 3.10" not in carried, detail
    assert carried.endswith("[py_floor]"), detail


def test_launch_failed_falls_back_to_the_first_non_empty_line():
    """Where no line has the product's prefix and none is the launcher's
    sentence, the first non-empty line is carried (co-final-product-35-C2-1)."""
    detail = cmd_hooks._judge(_case(), 2, "warning: one\nwarning: two\n", {})
    assert detail == (
        "launch_failed",
        "exit 2 with no block line on stderr: warning: one",
    )


def test_launch_failed_takes_the_last_fail_form_line_over_a_forged_one():
    """co-final-product-35-C2-2: among two lines of the launcher's own fail
    form, the LAST is carried — a line of the same form written before the
    launcher's sentence, its code forged, does not take its place."""
    forged = MSG_PY_FLOOR.replace("[py_floor]", "[forged]")
    status, detail = cmd_hooks._judge(_case(), 2, forged + "\n" + MSG_PY_FLOOR + "\n", {})
    assert status == "launch_failed"
    carried = detail[len(STATUS_TEXT) + 2:]
    assert carried.endswith("[py_floor]"), detail
    assert "[forged]" not in carried, detail


def test_launch_failed_takes_the_first_prefixed_line_over_a_later_one():
    """co-final-product-35-C2-2: two lines with the product's prefix and no
    fail form — the FIRST prefixed line is carried, not the last."""
    assert cmd_hooks._judge(
        _case(), 2, "vsdd-factory: first one\nvsdd-factory: second one\n", {}
    ) == ("launch_failed", STATUS_TEXT + ": first one")


def test_launch_failed_skips_a_line_that_cleans_to_nothing():
    """co-final-product-67-C1-1: the picks run on the cleaned text, so a
    stderr line made only of characters that are not printable does not
    carry — the fixed detail stands with nothing after the colon."""
    assert cmd_hooks._judge(_case(), 2, "\x07\n", {}) == ("launch_failed", STATUS_TEXT)


def test_launch_failed_carries_the_readable_line_behind_a_bare_escape():
    """co-final-product-67-C1-1: a first line that is one escape character
    cleans to nothing and is passed over; the readable line behind it is
    carried."""
    assert cmd_hooks._judge(_case(), 2, "\x1b\nwarning: real\n", {}) == (
        "launch_failed",
        STATUS_TEXT + ": warning: real",
    )


def _launcher_sentences():
    """Every gate-mode sentence launch.sh's ``fail()`` can write: the
    message variables read out of the launcher itself, ``$rc`` as 1, so a
    longer message added later is measured by this test too."""
    launch = Path(cmd_hooks.__file__).resolve().parents[2] / "launch.sh"
    text = launch.read_text(encoding="utf-8")
    variables = dict(re.findall(r'^(msg_\w+)="([^"]*)"', text, re.M))
    sentences = []
    for code, template in re.findall(r'\bfail\s+(\S+)\s+"([^"]*)"', text):
        code = code.strip('"').replace("$rc", "1")
        message = re.sub(
            r"\$(\w+)", lambda match: variables.get(match.group(1), match.group(0)), template
        )
        sentences.append((code, message.replace("$rc", "1")))
    return sentences


def test_launch_failed_carries_every_fail_sentence_whole():
    """ORCH-842: each gate-mode sentence launch.sh writes is carried whole
    through ``_judge`` — the message without the fixed tail, the code in
    brackets, nothing cut by the bound."""
    sentences = _launcher_sentences()
    assert sentences, "no fail() sentence read out of launch.sh"
    for code, message in sentences:
        stderr = (
            f"vsdd-factory: {message} Guarded tool calls are blocked until "
            f"this is fixed. [{code}]\n"
        )
        status, detail = cmd_hooks._judge(_case(), 2, stderr, {})
        assert status == "launch_failed"
        assert detail == f"{STATUS_TEXT}: {message} [{code}]", detail


def test_launch_failed_cleans_control_characters_from_the_carried_line():
    """ORCH-843: the carried line reaches the FAIL line printable — a
    colour, a window-title or a clear-screen sequence, a bell, a backspace,
    a carriage return, a C1 control, U+2028 and U+2029 become spaces and
    runs of spaces fold — and stderr is split at the newline alone, so a
    sentence carrying such a character inside itself is not cut in two."""
    noisy = (
        "vsdd-factory: \x1b[31mgate\x1b[0m \x1b]0;title\x07 \x1b[2J "
        "\x08\x0b\x0c\r\x85\u2029\u2028bell"
    )
    status, detail = cmd_hooks._judge(_case(), 2, noisy + "\n", {})
    assert status == "launch_failed"
    carried = detail[len(STATUS_TEXT) + 2:]
    for ch in carried:
        assert ord(ch) >= 0x20 and not 0x7F <= ord(ch) <= 0x9F, repr(ch)
    assert "  " not in carried, detail
    assert carried.isprintable(), repr(carried)

    odd = MSG_PY_FLOOR.replace("uv python install", "uv\rpython\x0binstall")
    status, detail = cmd_hooks._judge(_case(), 2, "noise\n" + odd + "\n", {})
    carried = detail[len(STATUS_TEXT) + 2:]
    assert "uv python install 3.12" in carried, detail
    assert carried.endswith("[py_floor]"), detail
    for ch in carried:
        assert ord(ch) >= 0x20, repr(ch)


def test_selftest_answers_when_the_launchers_line_is_not_utf8(tmp_path):
    """ORCH-844: a line on the launcher's stderr that is no UTF-8 is that
    case's ``launch_failed`` — the bytes read as U+FFFD — never an internal
    error of the command: the selftest answers for every gate and exits 1."""
    from tests.hooks import runner_helpers as helpers
    from tests.hooks.test_hook_core_prompt import selftest_env

    plugin_root = tmp_path / "plugin"
    (plugin_root / "py").mkdir(parents=True)
    launch = plugin_root / "py" / "launch.sh"
    launch.write_text(
        "#!/bin/sh\nprintf '\\377\\376 not utf-8\\n' >&2\nexit 2\n", encoding="utf-8"
    )

    source = (
        "from vsdd.hooks.model import Block\n"
        "SELFTEST_CASES = ({\n"
        "    'code': 'no_decision',\n"
        "    'payload': {\n"
        "        'hook_event_name': 'UserPromptExpansion',\n"
        "        'command_name': 'vsdd-factory:fixture-choose',\n"
        "        'command_args': 'spec approve variant=B',\n"
        "        'session_id': 'selftest',\n"
        "        'cwd': '{root}',\n"
        "    },\n"
        "    'files': {},\n"
        "},)\n"
        "def check(ctx, cfg):\n"
        "    return Block('no_decision', 'no context was given', 'give context')\n"
    )
    row = {
        "id": "fixture-decide",
        "on": (("UserPromptExpansion", ()),),
        "kind": "gate",
        "fail": "closed",
        "module": "vsdd.rules.fixture_decide_case",
    }
    helpers.rule_module("fixture_decide_case", source)
    entry = helpers.entries_for((row["id"], "fixture_decide_case", dict(row)))

    environment = selftest_env()
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True)
    environment["HOME"] = str(home)
    environment["CLAUDE_CONFIG_DIR"] = str(home / ".claude")

    result, code = cmd_hooks.selftest(plugin_root, environment, rules=entry)
    cases = [case for case in result["cases"] if case["rule"] == "fixture-decide"]
    assert cases and cases[0]["status"] == "launch_failed", cases
    assert "�� not utf-8" in cases[0]["detail"], cases
    assert result["gates"] and all(
        gate["status"] == "launch_failed" for gate in result["gates"]
    )
    assert code == 1


def test_selftest_carries_a_sentence_with_a_carriage_return_whole(tmp_path):
    """ORCH-843: the launcher's child is captured as bytes and decoded with
    replacement, so a carriage return inside the launcher's own sentence is
    no line break of the capture's own — text mode translated a lone CR to
    a newline before _judge could split stderr at the newline alone, and
    the sentence was judged in two. Through the real selftest with a
    stand-in launcher (the real claude is never started) the sentence is
    carried whole: the CR a space, the remedy named, the code last."""
    from tests.hooks import runner_helpers as helpers
    from tests.hooks.test_hook_core_prompt import selftest_env

    plugin_root = tmp_path / "plugin"
    (plugin_root / "py").mkdir(parents=True)
    launch = plugin_root / "py" / "launch.sh"
    sentence = (
        "vsdd-factory: uv found no Python 3.11 or newer. In your own terminal run: "
        "uv python\rinstall 3.12, then restart Claude Code. Guarded tool calls are "
        "blocked until this is fixed. [py_floor]"
    )
    launch.write_text(
        "#!/bin/sh\nprintf '%s\\n' '" + sentence + "' >&2\nexit 2\n", encoding="utf-8"
    )

    source = (
        "from vsdd.hooks.model import Block\n"
        "SELFTEST_CASES = ({\n"
        "    'code': 'no_decision',\n"
        "    'payload': {\n"
        "        'hook_event_name': 'UserPromptExpansion',\n"
        "        'command_name': 'vsdd-factory:fixture-choose',\n"
        "        'command_args': 'spec approve variant=B',\n"
        "        'session_id': 'selftest',\n"
        "        'cwd': '{root}',\n"
        "    },\n"
        "    'files': {},\n"
        "},)\n"
        "def check(ctx, cfg):\n"
        "    return Block('no_decision', 'no context was given', 'give context')\n"
    )
    row = {
        "id": "fixture-decide",
        "on": (("UserPromptExpansion", ()),),
        "kind": "gate",
        "fail": "closed",
        "module": "vsdd.rules.fixture_decide_case",
    }
    helpers.rule_module("fixture_decide_case", source)
    entry = helpers.entries_for((row["id"], "fixture_decide_case", dict(row)))

    environment = selftest_env()
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True)
    environment["HOME"] = str(home)
    environment["CLAUDE_CONFIG_DIR"] = str(home / ".claude")

    result, code = cmd_hooks.selftest(plugin_root, environment, rules=entry)
    cases = [case for case in result["cases"] if case["rule"] == "fixture-decide"]
    assert cases and cases[0]["status"] == "launch_failed", cases
    detail = cases[0]["detail"]
    assert detail.startswith(STATUS_TEXT + ": "), detail
    carried = detail[len(STATUS_TEXT) + 2:]
    assert "uv python install 3.12" in carried, detail
    assert carried.endswith("[py_floor]"), detail
    assert "\r" not in carried, detail
    assert code != 0


def test_launch_failed_fixed_detail_when_stderr_has_nothing():
    """Where the launcher said nothing the fixed detail stands byte for byte
    as the base read it."""
    assert cmd_hooks._judge(_case(), 2, "", {}) == ("launch_failed", STATUS_TEXT)
    assert cmd_hooks._judge(_case(), 2, "\n \n\t\n", {}) == ("launch_failed", STATUS_TEXT)


def test_blocked_line_still_reads_blocked():
    """A block line is a block line: the carry branch takes nothing away
    from the blocked verdict."""
    line = "vsdd-factory blocked this Bash call. [fixture-decide/no_decision b-abcdef]"
    assert cmd_hooks._judge(_case(), 2, line, {}) == ("blocked", "")


def test_selftest_launch_failed_detail_carries_the_launchers_remedy(tmp_path):
    """The whole selftest over a fixture gate whose launcher call runs with
    the ``VSDD_FACTORY_SELFTEST_NO_UV`` seam (the launcher behaves as if uv
    were not installed): the case reads ``launch_failed`` and its detail
    carries the launcher's own remedy, not the fixed text alone."""
    from tests.hooks import runner_helpers as helpers
    from tests.hooks.test_hook_core_prompt import selftest_env

    if shutil.which("uv") is None:
        pytest.skip("uv is not installed")

    source = (
        "from vsdd.hooks.model import Block\n"
        "SELFTEST_CASES = ({\n"
        "    'code': 'no_decision',\n"
        "    'payload': {\n"
        "        'hook_event_name': 'UserPromptExpansion',\n"
        "        'command_name': 'vsdd-factory:fixture-choose',\n"
        "        'command_args': 'spec approve variant=B',\n"
        "        'session_id': 'selftest',\n"
        "        'cwd': '{root}',\n"
        "    },\n"
        "    'files': {},\n"
        "},)\n"
        "def check(ctx, cfg):\n"
        "    return Block('no_decision', 'no context was given', 'give context')\n"
    )
    row = {
        "id": "fixture-decide",
        "on": (("UserPromptExpansion", ()),),
        "kind": "gate",
        "fail": "closed",
        "module": "vsdd.rules.fixture_decide_case",
    }
    launch, plugin_root = helpers.launch_copy(tmp_path / "copy", [(row, source)])
    assert launch.is_file()
    helpers.rule_module("fixture_decide_case", source)
    entry = helpers.entries_for((row["id"], "fixture_decide_case", dict(row)))

    environment = selftest_env()
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True)
    environment["HOME"] = str(home)
    environment["CLAUDE_CONFIG_DIR"] = str(home / ".claude")
    environment["VSDD_FACTORY_SELFTEST_NO_UV"] = "1"
    result, code = cmd_hooks.selftest(plugin_root, environment, rules=entry)
    cases = [case for case in result["cases"] if case["rule"] == "fixture-decide"]
    assert cases and cases[0]["status"] == "launch_failed", cases
    detail = cases[0]["detail"]
    assert detail.startswith(STATUS_TEXT + ": "), detail
    assert "uv is not installed" in detail, detail
    assert "restart Claude Code" in detail, detail
    assert code != 0


def test_selftest_py_floor_detail_carries_the_floor_remedy(tmp_path):
    """The whole selftest through the real launcher under an environment in
    which uv itself runs but finds no interpreter at the floor (only
    managed installations, an empty install dir): uv's ``error:`` line is
    written before the launcher's ``fail`` sentence, and the case's detail
    carries the sentence with the remedy, not uv's first line. Measured red
    on this worker (Ubuntu 24.04, /usr/bin/python3 3.12) before the fix."""
    from tests.hooks import runner_helpers as helpers
    from tests.hooks.test_hook_core_prompt import selftest_env

    if shutil.which("uv") is None:
        pytest.skip("uv is not installed")

    source = (
        "from vsdd.hooks.model import Block\n"
        "SELFTEST_CASES = ({\n"
        "    'code': 'no_decision',\n"
        "    'payload': {\n"
        "        'hook_event_name': 'UserPromptExpansion',\n"
        "        'command_name': 'vsdd-factory:fixture-choose',\n"
        "        'command_args': 'spec approve variant=B',\n"
        "        'session_id': 'selftest',\n"
        "        'cwd': '{root}',\n"
        "    },\n"
        "    'files': {},\n"
        "},)\n"
        "def check(ctx, cfg):\n"
        "    return Block('no_decision', 'no context was given', 'give context')\n"
    )
    row = {
        "id": "fixture-decide",
        "on": (("UserPromptExpansion", ()),),
        "kind": "gate",
        "fail": "closed",
        "module": "vsdd.rules.fixture_decide_case",
    }
    launch, plugin_root = helpers.launch_copy(tmp_path / "copy", [(row, source)])
    assert launch.is_file()
    helpers.rule_module("fixture_decide_case", source)
    entry = helpers.entries_for((row["id"], "fixture_decide_case", dict(row)))

    environment = selftest_env()
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True)
    environment["HOME"] = str(home)
    environment["CLAUDE_CONFIG_DIR"] = str(home / ".claude")
    environment["PATH"] = environment["PATH"] + ":/usr/bin:/bin"
    managed = tmp_path / "managed"
    managed.mkdir()
    environment["UV_PYTHON_PREFERENCE"] = "only-managed"
    environment["UV_PYTHON_INSTALL_DIR"] = str(managed)
    result, code = cmd_hooks.selftest(plugin_root, environment, rules=entry)
    cases = [case for case in result["cases"] if case["rule"] == "fixture-decide"]
    assert cases and cases[0]["status"] == "launch_failed", cases
    detail = cases[0]["detail"]
    assert detail.startswith(STATUS_TEXT + ": "), detail
    assert "uv found no Python 3.11 or newer" in detail, detail
    assert not detail[len(STATUS_TEXT) + 2:].startswith("error:"), detail
    assert code != 0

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

Fifth pass of the round (r2, the unit's last pass of its own). The second
pass had put a window of 500 characters before the mask for a cost minor,
and a value the window split was no longer masked whole (in 15 measured
worlds the base showed none of that string): the window is taken out again
and the mask reads the whole carried line (co-final-product-99-C2-1). And
the cleaning no longer comes before every masking: the line that is
carried is masked as it came first, then cleaned, then masked again, so a
colour's escape or a zero-width character turned to a space no longer
stands between a name's ``=`` and its value or cuts a value in two
(ORCH-986). Every secret-shaped sample in this file is built from parts at
run time and named by its kind and its place; none is written whole.

Third pass on the unit (r3, the pass after the further pass). The two
masking orders were carried together by a similarity match over the whole
line, which guessed: where the line's public tail also stood inside the
dropped value, the match took the value's own characters for the tail and
the detail moved, and its cost grew with the square of the line (47 s for
one selftest case of 10,000 characters against 0.3 s on the base). Each
order's carried characters are now known for certain or not carried — the
masked text split at the mark, every piece placed exactly with ``str.find``
and ``str.count``, or the piece carried by nobody — and on the two orders'
one masked text that text is the detail as it stands. The detail carries
only what stood in the first 300 characters of the cleaned line after the
pick's shape (the third pass's ruling on ORCH-1102), so nothing that stood
behind the bound the base read moves up because a masked value shortened
the text, and the unit shows nothing on any line its base did not show.

Second pass of the third pass (r3-2). The placement of a piece between two
marks asks where a pass from the left and a pass from the right agree — a
piece that stands twice in overlapping runs is carried by nobody, pieces
that recur are carried all the same, and the time grows with the line once
and not with the marks times the line. The 300 characters of the bound are
counted on what the base carries, the bracket a place of its own, so a
wrapped line ends where its plain twin ends. The recorder test judges in a
child bounded in time, the exact-length token world is built beside the
quoted kinds, and the world of the trailing value runs through the real
selftest's two answers.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
import time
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
    characters on 2026-12-06, base 92fe6a4b). The bound's number and the
    mark's text are pinned here in words: the close-out measured (mark
    3f2ba7c3, 2026-12-06) that a bound raised by one and a mark emptied in
    the module's constant turned no test red, because the expected text was
    built from the constants themselves."""
    assert cmd_hooks._DETAIL_CARRY == 300
    assert cmd_hooks._DETAIL_CUT_MARK == " ..."
    line = "vsdd-factory: " + "x" * 5000
    status, detail = cmd_hooks._judge(_case(), 2, line + "\n", {})
    assert status == "launch_failed"
    assert detail == (STATUS_TEXT + ": " + "x" * 300 + " ...")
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
    sentence carrying such a character inside itself is not cut in two.
    The format characters — a right-to-left override, its pop and a
    zero-width space — are spaces in the carried text too (ORCH-931: the
    close-out measured that a break of the cleaning that kept them turned
    no landed test red, for the landed samples held none)."""
    noisy = (
        "vsdd-factory: \x1b[31mgate\x1b[0m \x1b]0;title\x07 \x1b[2J "
        "\x08\x0b\x0c\r\x85\u2029\u2028bell "
        "bi\N{RIGHT-TO-LEFT OVERRIDE}di po"
        "\N{POP DIRECTIONAL FORMATTING}p zw\N{ZERO WIDTH SPACE}sp"
    )
    status, detail = cmd_hooks._judge(_case(), 2, noisy + "\n", {})
    assert status == "launch_failed"
    carried = detail[len(STATUS_TEXT) + 2:]
    for ch in carried:
        assert ord(ch) >= 0x20 and not 0x7F <= ord(ch) <= 0x9F, repr(ch)
    assert "  " not in carried, detail
    assert carried.isprintable(), repr(carried)
    # ORCH-931: each format character became one space between its words.
    assert "bi di" in carried, detail
    assert "po p" in carried, detail
    assert "zw sp" in carried, detail
    for name, ch in (
        ("the right-to-left override", "\N{RIGHT-TO-LEFT OVERRIDE}"),
        ("the directional pop", "\N{POP DIRECTIONAL FORMATTING}"),
        ("the zero-width space", "\N{ZERO WIDTH SPACE}"),
    ):
        assert ch not in carried, f"{name} rode the detail raw: {carried!r}"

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

    try:
        result, code = cmd_hooks.selftest(plugin_root, environment, rules=entry)
    except UnicodeDecodeError as error:
        # the strict-decode break must be caught by an assertion, not by
        # the crash it causes (ORCH-844, the close-out's ruling on row B9)
        raise AssertionError(
            "the selftest crashed on a stderr byte that is no UTF-8 instead "
            f"of answering for the case: {error}"
        ) from error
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


def test_selftest_masks_a_token_shaped_line_in_both_answers(tmp_path):
    """ORCH-930: the line ``vsdd hooks selftest`` carries out of the
    launcher's standard error is masked before it is bound — the fallback
    takes whatever a runner or uv wrote first, and a credential named there
    must not ride the FAIL line or the JSON. Through the real selftest with
    a stand-in launcher (the real claude is never started), one plain line
    holding a made-up string in the shape of a hosting token — built here
    from its parts, a forge prefix and eight repetitions of a three-letter
    group, and never written whole in any file, record or row — is answered
    with the mask in its place and the words around it, in the text answer
    and in the ``detail`` of the --json answer. The launcher's own five
    sentences pass through the same masking untouched, word for word
    (``test_launch_failed_carries_every_fail_sentence_whole``)."""
    from tests.hooks import runner_helpers as helpers
    from tests.hooks.test_hook_core_prompt import selftest_env

    token = "ghp_" + "ka7" * 8
    plugin_root = tmp_path / "plugin"
    (plugin_root / "py").mkdir(parents=True)
    launch = plugin_root / "py" / "launch.sh"
    launch.write_text(
        "#!/bin/sh\nprintf 'forge contact %s done\\n' '" + token + "' >&2\nexit 2\n",
        encoding="utf-8",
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
    carried = cases[0]["detail"][len(STATUS_TEXT) + 2:]
    assert carried == "forge contact <redacted> done", cases
    assert code != 0

    # the command's own answers: the FAIL line a person reads, and the case
    # record a reader of the --json answer reads — both masked, both with
    # the words around the mask kept.
    reply = cmd_hooks._run(
        SimpleNamespace(plugin_root=plugin_root, environ=dict(environment)), None
    )
    assert "forge contact <redacted> done" in reply.text, reply.text
    assert token not in reply.text, reply.text
    # every case that carried the line carries it masked, as the finding
    # measured the world: the detail of every case of the --json answer
    carrying = [c for c in reply.data["cases"] if "forge contact" in c["detail"]]
    assert carrying, reply.data
    assert all(
        token not in c["detail"] and "<redacted>" in c["detail"] for c in carrying
    ), reply.data


def test_selftest_judges_a_block_line_with_a_non_utf8_byte_in_the_tool_name(tmp_path):
    """The close-out's ruling on the world the report named `blockbytes`: a
    well-formed block line whose tool name holds one byte that is no UTF-8
    is judged by its rule and code as any block line is — the child's
    output decodes with replacement (ORCH-844), and the block-line grammar
    takes the replacement character — so the case reads ``blocked`` with
    the empty detail and the selftest exits 0. Through the real selftest
    with a stand-in launcher; the byte reaches the launcher's stderr from
    the launcher itself, one raw octet, never a decoded file."""
    from tests.hooks import runner_helpers as helpers
    from tests.hooks.test_hook_core_prompt import selftest_env

    plugin_root = tmp_path / "plugin"
    (plugin_root / "py").mkdir(parents=True)
    launch = plugin_root / "py" / "launch.sh"
    launch.write_bytes(
        b"#!/bin/sh\n"
        b"printf 'vsdd-factory blocked this Gro\xffup call. "
        b"[fixture-decide/no_decision b-abcdef]\\n' >&2\n"
        b"exit 2\n"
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

    try:
        result, code = cmd_hooks.selftest(plugin_root, environment, rules=entry)
    except UnicodeDecodeError as error:
        # the strict-decode break must be caught by an assertion, not by
        # the crash it causes (ORCH-844, the close-out's ruling on row B9)
        raise AssertionError(
            "the selftest crashed on a stderr byte that is no UTF-8 instead "
            f"of judging the block line: {error}"
        ) from error
    cases = [case for case in result["cases"] if case["rule"] == "fixture-decide"]
    assert cases, result["cases"]
    assert cases[0]["rule"] == "fixture-decide", cases
    assert cases[0]["code"] == "no_decision", cases
    assert cases[0]["status"] == "blocked", cases
    assert cases[0]["detail"] == "", cases
    assert code == 0, code


def _fail_form_line(msg: str) -> str:
    """A line of the launcher's gate-mode fail grammar around ``msg``: what
    ``launch.sh``'s ``fail()`` writes, the code in brackets last."""
    return (
        f"vsdd-factory: {msg} Guarded tool calls are blocked until this is "
        f"fixed. [py_floor]"
    )


def _stderr_line_with_token(kind: str, offset: int, token: str, pad: int) -> str:
    """A stderr line whose carried text holds ``token`` at ``offset``: the
    token, a head of ``offset`` letters and a tail of ``pad`` letters, in the
    shape ``kind`` names — a bare line (the fallback pick), the product's
    prefix (the prefixed pick) or the launcher's fail form."""
    body = "a" * offset + token + "b" * pad
    if kind == "fallback":
        return body
    if kind == "prefixed":
        return "vsdd-factory: " + body
    return _fail_form_line(body)


def _stderr_line_with_long_secret_value(kind: str) -> str:
    """A line whose carried text is one secret-shaped assignment whose value
    runs 600 letters: the masking shortens it under the bound
    (co-final-product-99-C1-3)."""
    body = "TOKEN=" + "a" * 600
    if kind == "fallback":
        return body
    if kind == "prefixed":
        return "vsdd-factory: " + body
    return _fail_form_line(body)


def _reference_detail(stderr: str, planted=()) -> str:
    """The carried-line pipeline written out as the reference of the sweep:
    clean each line; pick the LAST line of the launcher's fail form, else the
    FIRST line with the product's prefix, else the first non-empty line, and
    pair each pick with the line as it came, ``came_whole`` where the pick
    could take its own text only from the cleaned line; put the pick's own
    shape on the base itself (the fail form's message with its code, the
    product's prefix taken off); the union written here from the planted
    spans' known places — a mark over every planted span, the line's own
    characters around them, each run without its characters one
    ``<redacted>``, a run that ends the carried text included — and never
    the product's carry helper, whose insides the sweep's equality could not
    see (co-final-product-99-r2-C2-2); carry only what stood in the first
    ``_DETAIL_CARRY`` characters of the shaped base; bound at
    ``_DETAIL_CARRY``, the cut mark appended where the line or the carried
    text was cut."""
    raws = stderr.split("\n")
    lines = [cmd_hooks._clean_carried(line) for line in raws]
    carried = None
    came_as = None
    how = None
    came_whole = False
    for raw, line in zip(raws, lines):
        form = cmd_hooks._LAUNCH_LINE.match(line)
        if form:
            carried = f"{form.group('msg')} [{form.group('code')}]"
            raw_form = cmd_hooks._LAUNCH_LINE.match(raw)
            came_whole = raw_form is None
            came_as = (
                f"{raw_form.group('msg')} [{raw_form.group('code')}]"
                if raw_form
                else raw
            )
            how = "fail-form"
    if carried is None:
        for raw, line in zip(raws, lines):
            if line.startswith(cmd_hooks._LAUNCH_PREFIX):
                carried = line[len(cmd_hooks._LAUNCH_PREFIX):]
                came_whole = not raw.startswith(cmd_hooks._LAUNCH_PREFIX)
                came_as = (
                    raw[len(cmd_hooks._LAUNCH_PREFIX):]
                    if raw.startswith(cmd_hooks._LAUNCH_PREFIX)
                    else raw
                )
                how = "prefixed"
                break
    if carried is None:
        for raw, line in zip(raws, lines):
            if line:
                carried, came_as, how = line, raw, "fallback"
                break
    if not carried:
        return STATUS_TEXT
    base = cmd_hooks._clean_carried(came_as)
    shape = list(enumerate(base))
    if came_whole and how == "fail-form":
        form = cmd_hooks._LAUNCH_LINE.match(base)
        if form:
            # the inserted characters are separate places, as the product's
            # shape holds them since ORCH-1102, so the bound counts what the
            # base carries
            shape = (
                [(i, base[i]) for i in range(*form.span("msg"))]
                + [(None, " ")]
                + [(None, "[")]
                + [(i, base[i]) for i in range(*form.span("code"))]
                + [(None, "]")]
            )
    elif came_whole and how == "prefixed" and base.startswith(cmd_hooks._LAUNCH_PREFIX):
        shape = shape[len(cmd_hooks._LAUNCH_PREFIX):]
    kept = set(range(len(base)))
    for start, end in planted:
        kept.difference_update(range(start, end))
    out, run = [], False
    for index, ch in shape[: cmd_hooks._DETAIL_CARRY]:
        if index is None or index in kept:
            if run:
                out.append("<redacted>")
                run = False
            out.append(ch)
        else:
            run = True
    if run:
        out.append("<redacted>")
    masked = "".join(out)
    cut = len(shape) > cmd_hooks._DETAIL_CARRY
    if len(masked) > cmd_hooks._DETAIL_CARRY:
        masked, cut = masked[: cmd_hooks._DETAIL_CARRY], True
    if cut:
        masked += cmd_hooks._DETAIL_CUT_MARK
    return f"{STATUS_TEXT}: {masked}"


def test_judge_matches_a_reference_over_the_pick_mask_bound_pipeline():
    """The class behind the break rows, swept (co-final-product-99-C1-2). The
    close-out measured on mark 228f8fe3 (2026-12-06) that three breaks of
    this pipeline turned no landed test red: the bound's comparison widened
    to at-least (a whole 300-character line took the cut mark), the masking
    moved after the bound (a token straddling the 300th character was cut
    before it was masked and its head rode the detail, too short for the
    token grammar) and the masking moved into the fallback pick alone (a
    token on a prefixed or fail-form line rode whole). A reference written
    here performs the passes in their order and ``_judge`` is compared
    against it: a 299-, a 300- and a 301-character line of each pick form;
    a token built here from its parts — never written whole in any file,
    record, row or return — at every offset from 280 to 300 of a fallback,
    a prefixed and a fail-form line, where no forge prefix may ride the
    detail, and at every offset from 440 to 500 of the carried text of each
    pick, plain and behind an earlier masked value of 250 characters, where
    the second pass's window used to cut the masking short
    (co-final-product-99-C2-1); and a secret-shaped line long enough for the
    masking to shorten it under the bound (co-final-product-99-C1-3). The
    reference carries the planted values by their known places, the union of
    its own, and calls no helper of the product's carry
    (co-final-product-99-r2-C2-2). Beside the equality with the reference,
    the sweep asserts directly that no part of the planted string stands in
    the detail."""
    token = "ghp_" + "ka7" * 8  # 28 characters, built from its parts
    body = token[len("ghp_"):]
    cases = []  # (a stderr line, the planted spans of its carried text)
    planted = []  # the lines whose detail must not hold a part of the token
    for length in (299, 300, 301):
        cases.append(("f" * length, ()))  # the fallback pick
        cases.append(("vsdd-factory: " + "p" * length, ()))  # the prefixed pick
        cases.append((_fail_form_line("m" * (length - 11)), ()))  # the fail form
    for kind in ("fallback", "prefixed", "fail-form"):
        for offset in range(280, 301):
            line = _stderr_line_with_token(kind, offset, token, 20)
            cases.append((line, ((offset, offset + len(token) + 20),)))
            planted.append(line)
        cases.append((_stderr_line_with_long_secret_value(kind), ((6, 606),)))

    filler = "plain words of a chatty tool " * 40
    early = "NOTE_KEY=" + "n" * 250 + " "
    for kind in ("fallback", "prefixed", "fail-form"):
        for offset in range(440, 501):
            for shrunk in (False, True):
                if shrunk:
                    lead = early + filler[: offset - len(early) - 1] + " "
                    spans = ((9, 259), (offset, offset + len(token)))
                else:
                    lead = "a" * offset
                    spans = ((offset, offset + len(token)),)
                if kind == "prefixed":
                    lead = "vsdd-factory: " + lead
                line = lead + token + " and more words behind it"
                cases.append(
                    (_fail_form_line(line) if kind == "fail-form" else line, spans)
                )
                planted.append(cases[-1][0])
    assert cases
    for stderr, spans in cases:
        got = cmd_hooks._judge(_case(), 2, stderr + "\n", {})
        expected = ("launch_failed", _reference_detail(stderr + "\n", spans))
        assert got == expected, (stderr[:72], got, expected)
        if stderr in planted:
            carried = got[1][len(STATUS_TEXT) + 2:]
            assert "ghp_" not in carried, (stderr[:72], got)
            assert body[:12] not in carried, (stderr[:72], got)
            assert body[-12:] not in carried, (stderr[:72], got)


# ---------------------------------------------------------------- the r2 pass
# (co-final-product-99-C2-1 and ORCH-986). Every sample below is built from
# parts at run time and named by its kind and its place; none is written
# whole in any file, record, row or return.


def _made_up_words(count: int) -> list:
    """Made-up words of six letters, each beginning with the same two letters,
    for a quoted value a window or a bound could split: built at run time."""
    words = []
    letter = "abcdefghij"
    for index in range(count):
        words.append("zq" + letter[index % 10] + "bdfg"[index % 4] + "aceg"[index % 4])
    return words


def _quoted_world(kind: str, words: list) -> str:
    """A stderr line whose carried text holds a quoted value of ``words``
    words begun past the 500-character mark of the line: ``kind`` names the
    shape — a double-quoted assignment, a single-quoted assignment or a
    flag's quoted value (the three quoted kinds of the redactor)."""
    opener = {
        "double": 'PASSWORD="',
        "single": "API_SECRET='",
        "flag": "--token '",
    }[kind]
    closer = opener[-1]
    return "a" * 100 + " " + opener + " ".join(words) + closer + " tail"


def test_launch_failed_masks_a_quoted_value_whose_close_lies_past_the_window():
    """co-final-product-99-C2-1: a quoted value of 80 words whose closing
    quote lies far past the detail's window is masked whole. The mask reads
    the whole carried line: no word of the value rides, the value is one
    mark, and — the third pass's ruling on what stands behind the base's
    bound — the tail behind the closing quote stood behind character 300 of
    the cleaned line and is not carried: the cut mark ends the detail. Three
    quoted kinds, through ``_judge``."""
    words = _made_up_words(80)
    for kind in ("double", "single", "flag"):
        line = _quoted_world(kind, words)
        close_at = len(line) - len(" tail") - 1  # the closing quote's place
        assert close_at > 500, kind  # it lies past the window's end
        status, detail = cmd_hooks._judge(_case(), 2, line + "\n", {})
        assert status == "launch_failed"
        carried = detail[len(STATUS_TEXT) + 2:]
        riding = [w for w in words if w in carried]
        assert not riding, (
            f"{kind}: {len(riding)} of {len(words)} words of the quoted "
            f"value ride the detail"
        )
        assert carried.count("<redacted>") == 1, (
            f"{kind}: the value is not one mark: {carried!r}"
        )
        assert carried.endswith(cmd_hooks._DETAIL_CUT_MARK), (
            f"{kind}: the detail does not end in the cut mark: {carried!r}"
        )


def test_launch_failed_masks_a_quoted_value_whole_through_the_real_selftest(tmp_path):
    """co-final-product-99-C2-1 through the real ``vsdd hooks selftest`` (the
    real claude is never started): a stand-in launcher writes a line whose
    quoted value of 80 words closes past the 500-character window, and no
    word of the value rides the FAIL line or the ``detail`` of the --json
    answer, whichever quoted kind the line holds."""
    from tests.hooks import runner_helpers as helpers
    from tests.hooks.test_hook_core_prompt import selftest_env

    words = _made_up_words(80)
    for kind in ("double", "single", "flag"):
        plugin_root = tmp_path / f"plugin-{kind}"
        (plugin_root / "py").mkdir(parents=True)
        launch = plugin_root / "py" / "launch.sh"
        launch.write_text(
            "#!/bin/sh\nprintf '%s\\n' '" + _quoted_world(kind, words) + "' >&2\nexit 2\n",
            encoding="utf-8",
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
        (home / ".claude").mkdir(parents=True, exist_ok=True)
        environment["HOME"] = str(home)
        environment["CLAUDE_CONFIG_DIR"] = str(home / ".claude")

        result, code = cmd_hooks.selftest(plugin_root, environment, rules=entry)
        cases = [c for c in result["cases"] if c["rule"] == "fixture-decide"]
        assert cases and cases[0]["status"] == "launch_failed", (kind, result)
        carried = cases[0]["detail"][len(STATUS_TEXT) + 2:]
        riding = [w for w in words if w in carried]
        assert not riding, f"{kind}: {len(riding)} words of the value ride the detail"

        reply = cmd_hooks._run(
            SimpleNamespace(plugin_root=plugin_root, environ=dict(environment)), None
        )
        assert not any(
            w in reply.text for w in words
        ), f"{kind}: a word of the value rides the FAIL line"
        assert all(
            w not in c["detail"] for c in reply.data["cases"] for w in words
        ), f"{kind}: a word of the value rides a case detail of the --json answer"


def test_launch_failed_masks_a_token_the_earlier_value_puts_under_the_bound():
    """co-final-product-99-C2-1: an earlier assignment whose value is 250
    characters is masked and shortens the carried text. The token-shaped
    string placed 12 and 19 characters before character 500 stands behind
    character 300 of the cleaned line, and — the third pass's ruling on what
    stands behind the base's bound — nothing of it is carried: no forge
    prefix, no part of its body, and beside the earlier value's one mark no
    second mark."""
    token = "ghp_" + "ka7" * 8  # built from its parts, never written whole
    filler = "plain words of a chatty tool " * 40
    for before in (12, 19):
        at = 500 - before
        early = "NOTE_KEY=" + "n" * 250
        line = early + " " + filler[: at - len(early) - 1] + token + " tail"
        assert len(filler[: at - len(early) - 1]) == at - len(early) - 1
        status, detail = cmd_hooks._judge(_case(), 2, line + "\n", {})
        assert status == "launch_failed"
        carried = detail[len(STATUS_TEXT) + 2:]
        assert "ghp_" not in carried, (
            f"a token standing {before} characters before character 500 "
            f"leaves its forge prefix in the detail"
        )
        assert "ka7" * 4 not in carried, (
            f"a token standing {before} characters before character 500 "
            f"leaves a part of its body in the detail"
        )
        assert carried.count("<redacted>") == 1, (
            f"beside the earlier value's one mark, a token standing {before} "
            f"characters before character 500 leaves a second mark, though "
            f"it stood behind character 300 of the cleaned line"
        )


def _cleaning_worlds():
    """The worlds of ORCH-986: four shapes of a secret on a launcher's stderr
    line — an assignment, a flag with ``=``, a basic-auth pair and a cookie
    pair — each with a colour's escape sequence right behind the name and
    with a zero-width space inside the value. Every string is built from
    parts at run time; a world is named by its kind and its place."""
    value = "vx" + "q3" * 9  # 20 characters, made up here
    cut = "sx" + "qm" * 8  # the value a zero-width space cuts in two
    escape, reset = "\x1b[31m", "\x1b[0m"
    zero_width = "\u200b"
    halves = (cut[: len(cut) // 2], cut[len(cut) // 2:])
    worlds = []
    for kind, head in (
        ("assignment", "error: seen PASSWORD="),
        ("flag", "error: seen --api-token="),
        ("auth", "error: seen -u builder:"),
        ("cookie", "error: seen Cookie: session="),
    ):
        worlds.append((
            f"{kind} colour right behind the name",
            f"error: seen {head}{escape}{value}{reset} in the output",
            (value,),
        ))
        worlds.append((
            f"{kind} zero-width space inside the value",
            f"error: seen {head}{halves[0]}{zero_width}{halves[1]} in the output",
            halves,
        ))
    return worlds


def _header_worlds():
    """The header kinds of ORCH-1336 (the round fix-selftest-fail-form-shape):
    a cookie pair, a bare header whose value names a scheme and a header
    inside a quoted argument, each standing in a launcher's sentence. The
    redactor of the tree decides how much of the value's line one mask
    takes; every string is built from parts at run time and named by its
    kind. The quoted kind pins the code kept behind a value masked within
    its quotes: the redactors of both trees stop that mask at the closing
    quote, so the kind is green on both trees by design — it is the guard
    that stays green while the value's quotes stand, where the two
    unquoted kinds are red first on a tree that masks to the line's end."""
    value = "cc" + "r9" * 9  # 20 characters, made up
    token = "ghp_" + "u8" * 10  # the credential, made up from its parts
    quoted = "ghp_" + "v2" * 10
    return [
        (
            "cookie pair",
            f"error: seen Cookie: session={value} in the output",
            (value,),
        ),
        (
            "bare header with a scheme word",
            f"error: seen authorization: Bearer {token} in the output",
            (token,),
        ),
        (
            "header in a quoted argument",
            f"error: seen -H 'authorization: Bearer {quoted}' in the output",
            (quoted,),
        ),
    ]


def test_launch_failed_masks_a_value_a_character_of_the_cleaning_hides():
    """ORCH-986, red first on the unit as sealed: the cleaning writes a space
    where a colour's escape sequence or a zero-width character stood, and
    the space stands between a name's ``=`` and its value or cuts the value
    in two — the value then rode whole or in its pieces. The carried line is
    masked as it came before the cleaning: no part of the value rides, for
    an assignment, a flag with ``=``, a basic-auth pair and a cookie pair."""
    for name, line, parts in _cleaning_worlds():
        status, detail = cmd_hooks._judge(_case(), 2, line + "\n", {})
        assert status == "launch_failed", name
        carried = detail[len(STATUS_TEXT) + 2:]
        assert carried.isprintable(), name  # the cleaning still ran
        assert "<redacted>" in carried, f"{name}: the value is not masked"
        for part in parts:
            assert part not in carried, f"{name}: a part of the value rides"


def test_launch_failed_masks_a_value_a_character_of_the_cleaning_hides_in_the_selftest(
    tmp_path,
):
    """ORCH-986 through the real ``vsdd hooks selftest`` (the real claude is
    never started): a stand-in launcher writes each world's line, and no
    part of the value rides the FAIL line or the ``detail`` of the --json
    answer, for an assignment, a flag with ``=``, a basic-auth pair and a
    cookie pair, each with the colour's escape behind the name and with the
    zero-width space inside the value."""
    from tests.hooks import runner_helpers as helpers
    from tests.hooks.test_hook_core_prompt import selftest_env

    for name, line, parts in _cleaning_worlds():
        plugin_root = tmp_path / "plugin"
        (plugin_root / "py").mkdir(parents=True, exist_ok=True)
        launch = plugin_root / "py" / "launch.sh"
        launch.write_text(
            "#!/bin/sh\nprintf '%s\\n' '" + line + "' >&2\nexit 2\n", encoding="utf-8"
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
        (home / ".claude").mkdir(parents=True, exist_ok=True)
        environment["HOME"] = str(home)
        environment["CLAUDE_CONFIG_DIR"] = str(home / ".claude")

        result, code = cmd_hooks.selftest(plugin_root, environment, rules=entry)
        cases = [c for c in result["cases"] if c["rule"] == "fixture-decide"]
        assert cases and cases[0]["status"] == "launch_failed", (name, result)
        carried = cases[0]["detail"][len(STATUS_TEXT) + 2:]
        for part in parts:
            assert part not in carried, f"{name}: a part of the value rides"

        reply = cmd_hooks._run(
            SimpleNamespace(plugin_root=plugin_root, environ=dict(environment)), None
        )
        for part in parts:
            assert part not in reply.text, f"{name}: a part of the value rides the FAIL line"
            assert all(
                part not in c["detail"] for c in reply.data["cases"]
            ), f"{name}: a part of the value rides a case detail of the --json answer"


# --------------------------------------------------------------- the r2-2 pass
# (co-final-product-99-r2-C1-1 to -C1-6). Every sample below is still built
# from parts at run time and named by its kind and its place; none is written
# whole in any file, record, row or return.


def _lone_character_worlds():
    """The worlds of co-final-product-99-r2-C1-1 (1): a lone character the
    cleaning turns to a space stands where the redactor allows a space before
    a value — right behind the API-key header's colon, right behind the
    cookie header's colon, between two spaces behind that colon, between two
    spaces behind a password flag's space form — and the first mask, reading
    the line as it came, took the character into its value and let the real
    value ride. Two characters (a zero-width space and a bell) by four
    placements."""
    value = "pk" + "w5" * 11  # 24 characters, made up here
    worlds = []
    for separator in ("​", "\x07"):
        for head, behind in (
            ("error: x-api-key:", " right behind the api-key colon"),
            ("error: Cookie:", " right behind the cookie colon"),
            ("error: x-api-key: ", " between two spaces behind the colon"),
            ("error: seen --password ", " behind a password flag's space form"),
        ):
            worlds.append((
                f"{separator!r} {behind}",
                f"{head}{separator} {value} done",
                (value,),
            ))
    return worlds


def _joined_anchor_worlds():
    """The worlds of co-final-product-99-r2-C1-1 (2): a first assignment
    joined by a zero-width space to a second secret's anchor — a password
    flag's space form and the API-key header. The first mask reads the line
    as it came, its value run swallows the anchor, and the second value
    rides."""
    first, second = "mr" + "j8" * 11, "tn" + "k4" * 11
    return (
        (
            "an assignment joined to a password flag's space form",
            f"NOTE_KEY={first}​--password {second} done",
            (first, second),
        ),
        (
            "an assignment joined to the api-key header",
            f"NOTE_KEY={first}​x-api-key: {second} done",
            (first, second),
        ),
    )


def test_launch_failed_masks_a_value_the_first_pass_takes_into_its_own():
    """co-final-product-99-r2-C1-1, red first on the round as it stood: the
    first mask reads the line as it came, and a character the cleaning turns
    to a space is no space there — the first pass takes it into a value and
    the mark is weaker than the first mark. The two maskings are carried
    together over the cleaned line: no part of any value rides, for a lone
    zero-width space and a lone bell behind a header's colon and behind a
    password flag's space form, and for a first assignment joined by a
    zero-width space to a second secret's anchor."""
    worlds = _lone_character_worlds() + list(_joined_anchor_worlds())
    for name, line, parts in worlds:
        status, detail = cmd_hooks._judge(_case(), 2, line + "\n", {})
        assert status == "launch_failed", name
        carried = detail[len(STATUS_TEXT) + 2:]
        assert "<redacted>" in carried, f"{name}: no value is masked"
        for part in parts:
            assert part not in carried, f"{name}: a part of the value rides"


def test_launch_failed_masks_a_value_the_first_pass_takes_in_the_selftest(tmp_path):
    """co-final-product-99-r2-C1-1 through the real ``vsdd hooks selftest``
    (the real claude is never started): a stand-in launcher writes each
    world's line, and no part of any value rides the FAIL line or the
    ``detail`` of the --json answer."""
    from tests.hooks import runner_helpers as helpers
    from tests.hooks.test_hook_core_prompt import selftest_env

    for name, line, parts in _lone_character_worlds() + list(_joined_anchor_worlds()):
        plugin_root = tmp_path / "plugin"
        (plugin_root / "py").mkdir(parents=True, exist_ok=True)
        launch = plugin_root / "py" / "launch.sh"
        launch.write_text(
            "#!/bin/sh\nprintf '%s\\n' '" + line + "' >&2\nexit 2\n", encoding="utf-8"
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
        (home / ".claude").mkdir(parents=True, exist_ok=True)
        environment["HOME"] = str(home)
        environment["CLAUDE_CONFIG_DIR"] = str(home / ".claude")

        result, code = cmd_hooks.selftest(plugin_root, environment, rules=entry)
        cases = [c for c in result["cases"] if c["rule"] == "fixture-decide"]
        assert cases and cases[0]["status"] == "launch_failed", (name, result)
        carried = cases[0]["detail"][len(STATUS_TEXT) + 2:]
        for part in parts:
            assert part not in carried, f"{name}: a part of the value rides"

        reply = cmd_hooks._run(
            SimpleNamespace(plugin_root=plugin_root, environ=dict(environment)), None
        )
        for part in parts:
            assert part not in reply.text, f"{name}: a part rides the FAIL line"
            assert all(
                part not in c["detail"] for c in reply.data["cases"]
            ), f"{name}: a part rides a case detail of the --json answer"


def _cleaned_order_worlds():
    """The worlds of co-final-product-99-r2-C1-2: a value only the mask of
    the cleaned line reaches — the bearer scheme, a space, a lone zero-width
    space, a space and a 24-character body; the curl user flag, a space, a
    lone bell, a space and a basic-auth pair. In the line as it came the
    character stands where the redactor's own forms want a value's first
    character, and no form of theirs matches."""
    body = "q3" * 12  # 24 characters of the token charset, made up here
    pair = "builder:" + "mx" + "v2" * 9
    return (
        (
            "the bearer scheme with a lone zero-width space behind its space",
            f"error: seen Bearer ​ {body} done",
            (body,),
        ),
        (
            "the curl user flag with a lone bell behind its space",
            f"error: -u \x07 {pair} done",
            (pair,),
        ),
    )


def test_launch_failed_masks_a_value_only_the_cleaned_mask_reaches():
    """co-final-product-99-r2-C1-2, red first: the second masking — of the
    cleaned line — reaches a value the mask of the line as it came cannot,
    for the character the cleaning turns to a space stands where a value's
    first character should be. With the mask of the cleaned line carried
    beside it, no part of the value rides."""
    for name, line, parts in _cleaned_order_worlds():
        status, detail = cmd_hooks._judge(_case(), 2, line + "\n", {})
        assert status == "launch_failed", name
        carried = detail[len(STATUS_TEXT) + 2:]
        assert "<redacted>" in carried, f"{name}: the value is not masked"
        for part in parts:
            assert part not in carried, f"{name}: a part of the value rides"


def test_launch_failed_masks_a_value_only_the_cleaned_mask_reaches_selftest(
    tmp_path,
):
    """co-final-product-99-r2-C1-2 through the real ``vsdd hooks selftest``
    (the real claude is never started): a stand-in launcher writes each
    world's line, and no part of the value rides the FAIL line or the
    ``detail`` of the --json answer."""
    from tests.hooks import runner_helpers as helpers
    from tests.hooks.test_hook_core_prompt import selftest_env

    for name, line, parts in _cleaned_order_worlds():
        plugin_root = tmp_path / "plugin"
        (plugin_root / "py").mkdir(parents=True, exist_ok=True)
        launch = plugin_root / "py" / "launch.sh"
        launch.write_text(
            "#!/bin/sh\nprintf '%s\\n' '" + line + "' >&2\nexit 2\n", encoding="utf-8"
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
        (home / ".claude").mkdir(parents=True, exist_ok=True)
        environment["HOME"] = str(home)
        environment["CLAUDE_CONFIG_DIR"] = str(home / ".claude")

        result, code = cmd_hooks.selftest(plugin_root, environment, rules=entry)
        cases = [c for c in result["cases"] if c["rule"] == "fixture-decide"]
        assert cases and cases[0]["status"] == "launch_failed", (name, result)
        carried = cases[0]["detail"][len(STATUS_TEXT) + 2:]
        for part in parts:
            assert part not in carried, f"{name}: a part of the value rides"

        reply = cmd_hooks._run(
            SimpleNamespace(plugin_root=plugin_root, environ=dict(environment)), None
        )
        for part in parts:
            assert part not in reply.text, f"{name}: a part rides the FAIL line"


def test_launch_failed_masks_the_raw_line_the_pick_could_not_shape():
    """co-final-product-99-r2-C1-3: where the pick's own grammar does not
    stand in the raw line — a fail-form line ending in a carriage return,
    one beginning with a space, a prefixed line behind a leading space, a
    bell or a zero-width space — the pick paired the raw line whole with the
    masking, and the fail form's shape is parted by place on the cleaned
    line before the masks read it (ORCH-1336), never from a masked text.
    Each wrapper's whole carried text equals its plain
    twin's — the fail form plain, ending in a carriage return and behind a
    leading space carry one text, the message with the value masked and the
    fixed tail taken off once; a prefixed line behind a leading space, a
    bell or a zero-width space carries the plain prefixed text without the
    prefix — and no part of the value rides, through ``_judge``."""
    for world_name, line, parts in _cleaning_worlds() + _header_worlds():
        status, detail = cmd_hooks._judge(
            _case(), 2, _fail_form_line(line) + "\n", {}
        )
        assert status == "launch_failed", world_name
        plain_fail = detail[len(STATUS_TEXT) + 2:]
        assert "<redacted>" in plain_fail, f"{world_name}: no value is masked"
        assert plain_fail.endswith(" [py_floor]"), (
            f"{world_name}: the plain fail form's detail does not end in its "
            f"code: {plain_fail!r}"
        )
        assert "Guarded tool calls" not in plain_fail, (
            f"{world_name}: the fixed tail stands in the fail form's detail"
        )
        assert not plain_fail.startswith("vsdd-factory: "), (
            f"{world_name}: the product's prefix stands in the fail form's detail"
        )
        status, detail = cmd_hooks._judge(_case(), 2, "vsdd-factory: " + line + "\n", {})
        assert status == "launch_failed", world_name
        plain_prefix = detail[len(STATUS_TEXT) + 2:]
        assert "<redacted>" in plain_prefix, f"{world_name}: no value is masked"
        assert not plain_prefix.startswith("vsdd-factory: "), (
            f"{world_name}: the product's prefix stands in the prefixed detail"
        )
        worlds = (
            ("fail-form plain", _fail_form_line(line)),
            ("fail-form carriage return", _fail_form_line(line) + "\r"),
            ("fail-form leading space", " " + _fail_form_line(line)),
            ("prefixed plain", "vsdd-factory: " + line),
            ("prefixed leading space", " vsdd-factory: " + line),
            ("prefixed leading bell", "\x07vsdd-factory: " + line),
            ("prefixed zero-width space", "​vsdd-factory: " + line),
        )
        for name, raw in worlds:
            status, detail = cmd_hooks._judge(_case(), 2, raw + "\n", {})
            assert status == "launch_failed", (world_name, name)
            carried = detail[len(STATUS_TEXT) + 2:]
            if name.startswith("fail-form"):
                assert carried == plain_fail, (
                    f"{world_name}/{name}: the fail form's detail is not its "
                    f"plain twin's: {carried!r}"
                )
            else:
                assert carried == plain_prefix, (
                    f"{world_name}/{name}: the prefixed detail is not its "
                    f"plain twin's: {carried!r}"
                )
            for part in parts:
                assert part not in carried, f"{world_name}/{name}: a part of the value rides"
    # A world with no character of the cleaning: the two masking orders are
    # one masked text, and the fail form's shape is parted by place on the
    # cleaned line before the masks read it, for a pick that took the raw
    # line whole (ORCH-1336).
    plain_line = "error: seen PASSWORD=" + "vq" * 10 + " in the output"
    status, detail = cmd_hooks._judge(
        _case(), 2, _fail_form_line(plain_line) + "\n", {}
    )
    assert status == "launch_failed"
    plain_fail = detail[len(STATUS_TEXT) + 2:]
    assert "Guarded tool calls" not in plain_fail, plain_fail
    assert plain_fail.endswith(" [py_floor]"), plain_fail
    assert not plain_fail.startswith("vsdd-factory: "), plain_fail
    for name, raw in (
        ("fail-form carriage return", _fail_form_line(plain_line) + "\r"),
        ("fail-form leading space", " " + _fail_form_line(plain_line)),
    ):
        status, detail = cmd_hooks._judge(_case(), 2, raw + "\n", {})
        assert status == "launch_failed", name
        carried = detail[len(STATUS_TEXT) + 2:]
        assert carried == plain_fail, (name, carried)
        assert "Guarded tool calls" not in carried, (name, carried)
        assert not carried.startswith("vsdd-factory: "), (name, carried)


def test_launch_failed_carries_the_shape_the_first_mark_carries(tmp_path):
    """co-final-product-99-r2-C1-4 (1), red first: the shape the pick gave
    back was stripped a second time — a doubled product prefix lost its
    inner prefix, a fail-form line whose message itself ends in the fixed
    tail carried only the inner message. The pick's masked text is carried
    as it is, and the prefix is taken off once, where the pick worked on the
    raw line whole. The guard 'came_whole and' is held on the long path's
    shape too, and the two short cases and the two long-path cases run
    through the real selftest's two answers as well."""
    detail = cmd_hooks._judge(
        _case(), 2, "vsdd-factory: vsdd-factory: boom went the launcher\n", {}
    )[1]
    assert detail == (
        STATUS_TEXT + ": vsdd-factory: boom went the launcher"
    ), detail
    doubled = (
        "vsdd-factory: vsdd-factory: the runner stumbled twice Guarded tool "
        "calls are blocked until this is fixed. [py_floor]"
    )
    detail = cmd_hooks._judge(_case(), 2, doubled + "\n", {})[1]
    assert detail == (
        STATUS_TEXT
        + ": vsdd-factory: the runner stumbled twice [py_floor]"
    ), detail
    inner_tail = (
        "vsdd-factory: vsdd-factory: inner Guarded tool calls are blocked "
        "until this is fixed. [zz] Guarded tool calls are blocked until this "
        "is fixed. [py_floor]"
    )
    detail = cmd_hooks._judge(_case(), 2, inner_tail + "\n", {})[1]
    assert detail == (
        STATUS_TEXT
        + ": vsdd-factory: inner Guarded tool calls are blocked until this "
        "is fixed. [zz] [py_floor]"
    ), detail
    # (2) the fail form whose message itself ends in the fixed sentence: the
    # guard 'came_whole and' keeps the re-match off a pick that already
    # shaped the raw line, and the message keeps its own fixed sentence.
    sentence = (
        "vsdd-factory: vsdd-factory: X. Guarded tool calls are blocked until "
        "this is fixed. Guarded tool calls are blocked until this is fixed. "
        "[made_up]"
    )
    detail = cmd_hooks._judge(_case(), 2, sentence + "\n", {})[1]
    assert detail == (
        STATUS_TEXT + ": vsdd-factory: X. Guarded tool calls are blocked "
        "until this is fixed. [made_up]"
    ), detail
    # (3) a prefixed line behind a leading space, a bell and a zero-width
    # space carries the plain prefixed line's text, with no prefix: the
    # strip is owed to a pick that took the raw line whole.
    for lead in (" ", "\x07", "​"):
        raw = "vsdd-factory: vsdd-factory: boom went the launcher"
        detail = cmd_hooks._judge(_case(), 2, lead + raw + "\n", {})[1]
        assert detail == (
            STATUS_TEXT + ": vsdd-factory: boom went the launcher"
        ), (repr(lead), detail)
    # (4) the long path's shape holds the same two conditions: where the two
    # masking orders differ — a zero-width space inside a value of the
    # message — the doubled fail-form sentence (its message ending in the
    # fixed sentence) keeps its inner product prefix and its inner tail, and
    # the doubled prefixed line keeps its inner prefix too
    # (co-final-product-99-r2-C1-4, the second pass of the third round).
    zero_width = "​"
    value = "vh" + "w6" * 4
    split = value[: len(value) // 2] + zero_width + value[len(value) // 2 :]
    doubled_fail = (
        "vsdd-factory: vsdd-factory: X. PASSWORD=" + split
        + " Guarded tool calls are blocked until this is fixed. Guarded tool "
        "calls are blocked until this is fixed. [made_up]"
    )
    plain_double = (
        "vsdd-factory: vsdd-factory: X. PASSWORD=" + value
        + " Guarded tool calls are blocked until this is fixed. Guarded tool "
        "calls are blocked until this is fixed. [made_up]"
    )
    expected = cmd_hooks._judge(_case(), 2, plain_double + "\n", {})[1]
    assert expected == (
        STATUS_TEXT
        + ": vsdd-factory: X. PASSWORD=<redacted> Guarded tool calls are "
        "blocked until this is fixed. [made_up]"
    ), expected
    detail = cmd_hooks._judge(_case(), 2, doubled_fail + "\n", {})[1]
    assert detail == expected, detail
    doubled_prefixed = (
        "vsdd-factory: vsdd-factory: boom PASSWORD=" + split + " went"
    )
    plain_prefixed = "vsdd-factory: vsdd-factory: boom PASSWORD=" + value + " went"
    expected = cmd_hooks._judge(_case(), 2, plain_prefixed + "\n", {})[1]
    assert expected == (
        STATUS_TEXT + ": vsdd-factory: boom PASSWORD=<redacted> went"
    ), expected
    detail = cmd_hooks._judge(_case(), 2, doubled_prefixed + "\n", {})[1]
    assert detail == expected, detail
    # the two short cases and the two long-path cases through the real
    # selftest's two answers with a stand-in launcher (the real claude is
    # never started)
    for name, raw, shape in (
        (
            "the doubled prefix",
            "vsdd-factory: vsdd-factory: boom went the launcher",
            "vsdd-factory: boom went the launcher",
        ),
        (
            "the doubled fail form",
            "vsdd-factory: vsdd-factory: the runner stumbled twice Guarded "
            "tool calls are blocked until this is fixed. [py_floor]",
            "vsdd-factory: the runner stumbled twice [py_floor]",
        ),
        (
            "the doubled fail form with a zero-width space in a value",
            doubled_fail,
            "vsdd-factory: X. PASSWORD=<redacted> Guarded tool calls are "
            "blocked until this is fixed. [made_up]",
        ),
        (
            "the doubled prefixed line with a zero-width space in a value",
            doubled_prefixed,
            "vsdd-factory: boom PASSWORD=<redacted> went",
        ),
    ):
        carried_probe, reply, _ = _seeded_selftest_probe(tmp_path, raw)
        assert carried_probe == shape, (name, carried_probe)
        assert all(
            shape in c["detail"] for c in reply.data["cases"]
        ), (name, reply.data)


def test_launch_failed_keeps_the_punctuation_around_a_masked_value():
    """co-final-product-99-r2-C1-4 (2), red first: a masking that reads the
    first mask's own ``<redacted>`` as a value eats the characters behind it
    — a quoted value followed by a closing parenthesis lost the
    parenthesis. The two maskings carried together never re-read the first
    pass's output: the parenthesis stands."""
    for name, line in (
        ("double", 'error: seen PASSWORD="word1 word2") tail'),
        ("single", "error: seen API_SECRET='word1 word2') tail"),
        ("flag", "error: seen --token 'word1 word2') tail"),
    ):
        status, detail = cmd_hooks._judge(_case(), 2, line + "\n", {})
        assert status == "launch_failed", name
        carried = detail[len(STATUS_TEXT) + 2:]
        assert "<redacted>)" in carried, f"{name}: the parenthesis is eaten"
        assert "word1" not in carried, f"{name}: a word of the value rides"


#: The child's own peak resident set, answered by ``_CHILD_BOUND`` on
#: standard error in kib, is read by one reader, so that no place that
#: starts a bounded child is left without the assertion (ORCH-1728).
_PEAK_MARK = "PEAK_RSS_KIB "

#: The bounded children's address-space limit, in a form every hosted system
#: takes (ORCH-1388): macOS refuses the limit (``ValueError: current limit
#: exceeds maximum limit``), and the child ended before the judge ran. Where
#: the system refuses it, the child says so on standard error and goes on
#: under the parent's time bound alone, which is the bound that turns a slow
#: placement red. The child also answers its own peak resident set, in kib
#: and always, at its exit (ORCH-1728): where the system refused the limit,
#: that peak is the bound that held, and the reader holds it against the
#: same 4 GiB. The figure is read in the form of round co-final-product-
#: 338's reader: VmHWM of ``/proc/self/status`` where that file exists
#: (Linux); elsewhere the ru_maxrss of the child's own process, divided on
#: macOS, where the figure is bytes.
_CHILD_BOUND = f"""
import atexit

try:
    resource.setrlimit(resource.RLIMIT_AS, (4 * 1024 * 1024 * 1024, 4 * 1024 * 1024 * 1024))
except (ValueError, OSError) as refused:
    sys.stderr.write("the 4 GiB bound is refused on this system (%s): the time bound alone holds\\n" % (refused,))


def _peak_at_exit():
    _peak = 0
    try:
        _lines = open("/proc/self/status").readlines()
    except FileNotFoundError:
        _peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        if sys.platform == "darwin":
            _peak //= 1024
    else:
        for _line in _lines:
            if _line.startswith("VmHWM"):
                _peak = int(_line.split()[1])
                break
    sys.stderr.write("{_PEAK_MARK}%d\\n" % (_peak,))


atexit.register(_peak_at_exit)
"""


def _hold_the_child_peak(name: str, stderr: str) -> None:
    """The one reader of the children's answers (ORCH-1728): every place
    that starts a bounded child hands the child's standard error here, and
    the child's own peak — answered by ``_CHILD_BOUND`` in kib — is held
    against the same 4 GiB the child set as its address-space limit. Where
    the system refused the limit, the peak is the bound that held: a child
    bounded in neither way — no limit taken and no peak answered — fails
    here, loudly, and so does a child whose peak stands above the bound."""
    _the_childs_peak_is_held(name, stderr)


def _the_childs_peak_is_held(name: str, stderr: str) -> None:
    """The peak's assertion itself, its own function so that a breaks table
    can take it out whole: the answer is spoken exactly once, and the
    figure it carries stands under the 4 GiB bound."""
    spoken = [one for one in stderr.splitlines() if one.startswith(_PEAK_MARK)]
    assert spoken, (
        f"{name}: the child answered no peak of its own"
        + (
            " while the system refused the 4 GiB bound: it is bounded in"
            " neither way"
            if "the 4 GiB bound is refused on this system" in stderr
            else ""
        )
    )
    assert len(spoken) == 1, (name, spoken)
    peak_kib = int(spoken[0][len(_PEAK_MARK):])
    assert peak_kib * 1024 <= 4 * 1024 * 1024 * 1024, (
        f"{name}: the child's own peak was {peak_kib} KiB, above the 4 GiB"
        " bound the child was held to"
    )

_RECORDER_CHILD = (
    """
import json, resource, sys
"""
    + _CHILD_BOUND
    + """sys.path.insert(0, sys.argv[1])
from vsdd.cli import cmd_hooks

calls = []


def recorder(text):
    calls.append(text)
    return text


cmd_hooks.redact = recorder
line = sys.stdin.read()
cmd_hooks._judge(type("C", (), {"rule": "r", "code": "c"})(), 2, line, {})
print(json.dumps(sorted(calls)))
"""
)


def test_launch_failed_masks_read_the_whole_carried_line(tmp_path):
    """co-final-product-99-r2-C1-5, red first: the whole-line rule is guarded
    only for lines of a few hundred characters unless the test says it.
    ``redact`` is replaced by a recorder that answers its text unchanged:
    for a fallback line of 200,000 characters, each masking pass is handed
    the whole carried line — the line as it came, and the cleaned line.
    The judge runs in a child bounded at 4 GiB and 30 s, so a slow placement
    answers red here instead of never ending (co-final-product-99-r2-C2-1,
    the second pass of the third round)."""
    import subprocess

    raw = "w" * 90000 + "  " + "t" * 109998  # 200,000 characters, two words
    assert len(raw) == 200000
    cleaned = cmd_hooks._clean_carried(raw)
    assert cleaned != raw and len(cleaned) == 199999
    environment = dict(os.environ)
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    environment["TMPDIR"] = str(tmp_path)
    py_dir = str(Path(cmd_hooks.__file__).resolve().parents[2])
    run = subprocess.run(
        [sys.executable, "-B", "-c", _RECORDER_CHILD, py_dir],
        input=raw + "\n",
        capture_output=True,
        text=True,
        timeout=30,
        env=environment,
        cwd=str(tmp_path),
    )
    assert run.returncode == 0, run.stderr
    _hold_the_child_peak("the recorder child", run.stderr)
    calls = json.loads(run.stdout)
    assert len(calls) == 2, (
        f"the masking read the carried line {len(calls)} times, not twice"
    )
    assert calls == sorted([raw, cleaned]), (
        "the masking passes were not handed the whole carried line: "
        f"a pass read {[len(call) for call in calls]} characters, the line "
        "as it came is 200,000 and its cleaned text 199,999"
    )


# --------------------------------------------------------------- the r3 pass
# (the third pass: co-final-product-99-r2-C2-1, ORCH-1102, co-final-product-
# 99-r2-C1-3, co-final-product-99-r2-C1-4, co-final-product-99-r2-C2-2). Every
# sample below is still built from parts at run time and named by its kind
# and its place; none is written whole in any file, record, row or return.


def _tail_twin_worlds(zero_width: str = ""):
    """The report's class R: the public tail of the line also stands inside
    the value — it is the value's last word, its last two words, or the value
    holds the whole tail, in the three quoted kinds, and an exact-length
    token followed at once by its own first six characters. ``zero_width``,
    when given, stands inside the value, so the two masking orders differ.
    Each world names its kind and carries the value's words and how many of
    them the line's public tail holds, for the no-ride asserts."""
    words = _made_up_words(6)
    value = " ".join(words)
    if zero_width:
        cut = len(value) // 2
        value = value[:cut] + zero_width + value[cut:]
    body = "kd3ke4kf5kg6kh7ki8kj9k0a"  # 24 characters of the token charset
    # the chunks the detail must not carry, the value's first six — the
    # line's public tail — last, named by its place
    chunks = [body[6:12], body[12:18], body[18:24], body[:6]]
    tail_of_token = 1 if zero_width else 0
    return (
        (
            "double, the tail is the value's last word",
            f'error: seen PASSWORD="{value}" {words[-1]}',
            words,
            1,
        ),
        (
            "single, the tail is the value's last two words",
            f"error: seen API_SECRET='{value}' {words[-2]} {words[-1]}",
            words,
            2,
        ),
        (
            "flag, the value holds the whole tail",
            f"error: seen --token '{value}' {value}",
            words,
            6,
        ),
        (
            "token, exact length, followed at once by its own first six characters",
            f"error: seen ghp_{body}{zero_width}{body[:6]}",
            chunks,
            tail_of_token,
        ),
    )


def test_launch_failed_carries_the_first_marks_detail_on_tail_twin_lines():
    """co-final-product-99-r2-C2-1, red first on the unit as sealed: on a
    line whose public tail also stands inside the dropped value, the two
    masking orders were placed on the line by a similarity match whose
    earliest-longest rule took the value's own characters for the tail, and
    the detail moved off the first mark's. Where the two orders give one
    masked text, that text is the detail's line, character for character,
    with one mark and nothing placed: no word of the value rides and the
    public tail stands once — through ``_judge``."""
    for name, line, words, tail in _tail_twin_worlds():
        base = cmd_hooks._clean_carried(line)
        expected = cmd_hooks.redact(base)
        assert expected != base, name  # the value is masked
        assert expected.count("<redacted>") == 1, (name, expected)
        status, detail = cmd_hooks._judge(_case(), 2, line + "\n", {})
        assert status == "launch_failed", name
        carried = detail[len(STATUS_TEXT) + 2:]
        assert carried == expected, (name, carried, expected)
        for word in words[: len(words) - tail]:
            assert word not in carried, f"{name}: a word of the value rides"
        for word in words[len(words) - tail :]:
            assert carried.count(word) == 1, (
                f"{name}: the public tail does not stand once: {carried!r}"
            )


def test_launch_failed_hides_a_value_with_a_cleaning_character_before_its_tail():
    """co-final-product-99-r2-C2-1 (2), red first on the unit as sealed: the
    same tail twins with a zero-width space inside the value, so the two
    masking orders differ — the detail is the union of the two orders placed
    exactly, no word of the value rides, and the public tail stands once.
    Through ``_judge``."""
    zero_width = "​"
    for name, line, words, tail in _tail_twin_worlds(zero_width):
        status, detail = cmd_hooks._judge(_case(), 2, line + "\n", {})
        assert status == "launch_failed", name
        carried = detail[len(STATUS_TEXT) + 2:]
        assert "<redacted>" in carried, f"{name}: the value is not masked"
        assert zero_width not in carried, f"{name}: the zero-width space rode raw"
        for word in words[: len(words) - tail]:
            assert word not in carried, f"{name}: a word of the value rides"
        for word in words[len(words) - tail :]:
            assert carried.count(word) == 1, (
                f"{name}: the public tail does not stand once: {carried!r}"
            )


def _seeded_selftest_probe(tmp_path, line):
    """One stand-in launcher writing ``line``, the selftest run over it: the
    case detail, the command's text answer and the --json answer."""
    from tests.hooks import runner_helpers as helpers
    from tests.hooks.test_hook_core_prompt import selftest_env

    plugin_root = tmp_path / "plugin"
    plugin_root.mkdir(parents=True, exist_ok=True)
    (plugin_root / "py").mkdir(exist_ok=True)
    # the line is handed to the launcher by way of a file: a world's line
    # holds single quotes, which would end the printf's own quoting.
    line_file = plugin_root / "stderr_line.txt"
    line_file.write_text(line + "\n", encoding="utf-8")
    launch = plugin_root / "py" / "launch.sh"
    launch.write_text(
        f"#!/bin/sh\ncat '{line_file}' >&2\nexit 2\n", encoding="utf-8"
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
    (home / ".claude").mkdir(parents=True, exist_ok=True)
    environment["HOME"] = str(home)
    environment["CLAUDE_CONFIG_DIR"] = str(home / ".claude")

    result, code = cmd_hooks.selftest(plugin_root, environment, rules=entry)
    cases = [c for c in result["cases"] if c["rule"] == "fixture-decide"]
    assert cases and cases[0]["status"] == "launch_failed", result
    reply = cmd_hooks._run(
        SimpleNamespace(plugin_root=plugin_root, environ=dict(environment)), None
    )
    return cases[0]["detail"][len(STATUS_TEXT) + 2:], reply, code


def test_launch_failed_carries_the_tails_in_the_selftest(tmp_path):
    """The tail-twin worlds, plain and with a zero-width space inside the
    value, through the real ``vsdd hooks selftest`` (the real claude is
    never started): the value is one mark, no word of it rides either
    answer, and the public tail stands."""
    zero_width = "​"
    worlds = list(_tail_twin_worlds()) + list(_tail_twin_worlds(zero_width))
    for name, line, words, tail in worlds:
        carried, reply, _ = _seeded_selftest_probe(tmp_path, line)
        assert "<redacted>" in carried, f"{name}: the value is not masked"
        for word in words[: len(words) - tail]:
            assert word not in carried, f"{name}: a word of the value rides"
            assert word not in reply.text, f"{name}: a word rides the FAIL line"
        for word in words[len(words) - tail :]:
            assert carried.count(word) == 1, (
                f"{name}: the public tail does not stand once: {carried!r}"
            )
        for case in reply.data["cases"]:
            for word in words[: len(words) - tail]:
                assert word not in case["detail"], (
                    f"{name}: a word of the value rides a case detail of "
                    f"the --json answer"
                )


_JUDGE_CHILD = (
    """
import json, resource, sys
"""
    + _CHILD_BOUND
    + """sys.path.insert(0, sys.argv[1])
from vsdd.cli import cmd_hooks

case = type("C", (), {"rule": "r", "code": "c"})()
line = sys.stdin.read()
status, detail = cmd_hooks._judge(case, 2, line, {})
print(json.dumps([status, detail]))
"""
)


def test_launch_failed_judges_a_hundred_thousand_character_line_in_time(tmp_path):
    """co-final-product-99-r2-C2-1 (the cost, (M4)): a fallback line of
    100,000 characters with one masked value is judged in a child process
    bounded at 4 GiB and 20 s, inside a generous wall-clock bound, and no
    part of the value stands in the detail — a value in the middle of the
    line stood behind character 300 of the cleaned line and is not carried
    at all, and its twin with a zero-width space inside the value is judged
    the same way. A second pair carries the value inside the first 300
    characters, where its one mark stands. The similarity match this pass
    replaced took 487 s at this length."""
    import subprocess

    py_dir = str(Path(cmd_hooks.__file__).resolve().parents[2])
    zero_width = "​"
    whole = "d" * 49960
    # the zero-width space stands at the value's middle: the cleaning makes
    # a space of it, the first masking reads the value up to that space, and
    # the run behind it begins far past character 300 of the cleaned line.
    halved = "d" * 25000 + zero_width + "d" * 24960
    middles = (
        ("plain value", "HEAD " + "TOKEN=" + whole + " " + "w" * 50028),
        ("value with a zero-width space", "HEAD " + "TOKEN=" + halved + " " + "w" * 50027),
    )
    heads = (
        ("value inside the window", "TOKEN=" + "d" * 200 + " " + "w" * 99793),
        (
            "value inside the window with a zero-width space",
            "TOKEN=" + "d" * 200 + zero_width + " " + "w" * 99792,
        ),
    )
    environment = dict(os.environ)
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    environment["TMPDIR"] = str(tmp_path)
    for name, line in middles + heads:
        assert len(line) == 100000, (name, len(line))
    for name, line in middles + heads:
        started = time.monotonic()
        try:
            run = subprocess.run(
                [sys.executable, "-B", "-c", _JUDGE_CHILD, py_dir],
                input=line + "\n",
                capture_output=True,
                text=True,
                timeout=20,
                env=environment,
                cwd=str(tmp_path),
            )
        except subprocess.TimeoutExpired as error:  # pragma: no cover - timing
            raise AssertionError(f"{name}: the judge ran over 20 s: {error}") from error
        elapsed = time.monotonic() - started
        assert elapsed < 5.0, f"{name}: one judged case took {elapsed:.1f} s"
        _hold_the_child_peak(name, run.stderr)
        status, detail = json.loads(run.stdout)
        assert status == "launch_failed", (name, status, detail)
        carried = detail[len(STATUS_TEXT) + 2 :]
        assert "dddddddddd" not in carried, (name, detail)
        assert "<redacted>" in carried, (name, detail)
        assert chr(0x200B) not in carried, (name, detail)
    for name, line in middles:
        run = subprocess.run(
            [sys.executable, "-B", "-c", _JUDGE_CHILD, py_dir],
            input=line + "\n",
            capture_output=True,
            text=True,
            timeout=20,
            env=environment,
            cwd=str(tmp_path),
        )
        _hold_the_child_peak(name, run.stderr)
        _, detail = json.loads(run.stdout)
        carried = detail[len(STATUS_TEXT) + 2 :]
        assert carried == "HEAD TOKEN=<redacted> ...", (name, carried)
    # a second pair whose value lies wholly behind character 300 of the
    # cleaned line: the value is not carried at all — no part of it and no
    # mark of its own (the third pass's reading of (M4), the second pass of
    # the round).
    behind = (
        ("value behind the bound", "HEAD " + "w" * 394 + " TOKEN=" + "d" * 200 + " " + "w" * 99393),
        (
            "value behind the bound with a zero-width space",
            "HEAD " + "w" * 394 + " TOKEN=" + "d" * 100 + zero_width + "d" * 99 + " " + "w" * 99393,
        ),
    )
    for name, line in behind:
        assert len(line) == 100000, (name, len(line))
        run = subprocess.run(
            [sys.executable, "-B", "-c", _JUDGE_CHILD, py_dir],
            input=line + "\n",
            capture_output=True,
            text=True,
            timeout=20,
            env=environment,
            cwd=str(tmp_path),
        )
        _hold_the_child_peak(name, run.stderr)
        status, detail = json.loads(run.stdout)
        assert status == "launch_failed", (name, status, detail)
        carried = detail[len(STATUS_TEXT) + 2 :]
        assert "dddddddddd" not in carried, (name, detail)
        assert "TOKEN" not in carried, (name, detail)
        assert "<redacted>" not in carried, (name, detail)
        assert carried.endswith(cmd_hooks._DETAIL_CUT_MARK), (name, carried)


def test_launch_failed_masks_a_value_that_ends_the_line_to_its_last_word(tmp_path):
    """co-final-product-99-r2-C2-2, red first on the round's table: the mark
    of a run that ends the line — the last branch of the carry, reached by
    every value whose span runs to the carried text's end — had no test that
    failed on its break, and the sweep's reference called the product's
    helper, where the fault hid. A value of the assignment, flag, header and
    token forms that ends the line carries ``<redacted>`` as the detail's
    last word, and no part of the value rides — through ``_judge`` and,
    with the order-differing world beside them, through the real selftest's
    two answers with a stand-in launcher (the real claude is never started),
    where the case detail and every case detail of the --json answer end in
    the mark as well (co-final-product-99-r3-C1-2)."""
    body = "qs7v" + "m2" * 8  # made up here, built from its parts
    worlds = (
        ("assignment", f"error: seen TOKEN={body}", (body,)),
        ("flag", f"error: seen --password {body}", (body,)),
        ("header", f"error: seen x-api-key: {body}", (body,)),
        ("token", f"error: seen ghp_{body}", (body, "ghp_")),
    )
    for name, line, parts in worlds:
        status, detail = cmd_hooks._judge(_case(), 2, line + "\n", {})
        assert status == "launch_failed", name
        carried = detail[len(STATUS_TEXT) + 2:]
        assert carried.endswith("<redacted>"), (name, detail)
        for part in parts:
            assert part not in carried, f"{name}: a part of the value rides"
        status, detail = cmd_hooks._judge(_case(), 2, line + " done\n", {})
        assert status == "launch_failed", name
        carried = detail[len(STATUS_TEXT) + 2:]
        assert "<redacted>" in carried, (name, detail)
    # the same trailing world on the path where the two masking orders
    # differ: a first value the cleaning splits, then the value that ends
    # the line — the mark of its run is the detail's last word
    zero_width = "​"
    body = "qs7v" + "m2" * 8
    line = "error: seen NOTE_KEY=z9" + zero_width + "w8 TOKEN=" + body
    status, detail = cmd_hooks._judge(_case(), 2, line + "\n", {})
    assert status == "launch_failed"
    carried = detail[len(STATUS_TEXT) + 2:]
    assert carried.endswith("<redacted>"), detail
    assert "z8" not in carried, detail
    assert body not in carried, detail
    for part in ("TOKEN=", "NOTE_KEY="):
        assert part in carried, (part, detail)
    # the five worlds through the real selftest's two answers: the case
    # detail and every case detail of the --json answer end in the mark, and
    # no part of any value stands in the FAIL line or the --json answer
    # (co-final-product-99-r3-C1-2).
    probe_worlds = [(name, line, parts) for name, line, parts in worlds]
    probe_worlds.append(
        ("order-differing", line, (body, "z9", "w8"))
    )
    for name, probe_line, parts in probe_worlds:
        carried_probe, reply, _ = _seeded_selftest_probe(tmp_path, probe_line)
        assert carried_probe.endswith("<redacted>"), (name, carried_probe)
        for part in parts:
            assert part not in carried_probe, (name, part)
            assert part not in reply.text, (name, part)
            assert all(
                part not in c["detail"] for c in reply.data["cases"]
            ), (name, part)
        assert all(
            c["detail"].endswith("<redacted>") for c in reply.data["cases"]
        ), (name, reply.data)


def _behind_the_bound_worlds():
    """The worlds of ORCH-1102: an earlier assignment of 250 characters is
    masked and shortens the carried text, and the string stands at character
    360 of the cleaned line — a token form cut by a zero-width space inside
    its body, a token form with a colour's escape between its prefix and its
    body, a quoted value that is never closed, the header that names a
    scheme — each built from parts and named by its kind and its place."""
    early = "NOTE_KEY=" + "n" * 250
    body = "h8" * 12  # made up here, built from its parts
    padded = early + " " + "p" * (360 - len(early) - 1)
    return (
        padded,
        (
            (
                "a token cut by a zero-width space inside its body",
                "ghp_" + "d1" * 9 + "​" + "d1" * 9,
                ("d1", "ghp_"),
            ),
            (
                "a token with a colour's escape behind its prefix",
                "ghp_\x1b[31m" + "d1" * 18,
                ("d1", "ghp_"),
            ),
            (
                "a quoted value that is never closed",
                'CONFIG="kw1a kw2b kw3c kw4d kw5e kw6f',
                ("kw1a", "kw2b", "kw3c", "kw4d", "kw5e", "kw6f"),
            ),
            (
                "the header that names a scheme",
                f"authorization: Bearer {body}",
                (body,),
            ),
        ),
        "peekaboo7",
    )


def test_launch_failed_hides_what_stood_behind_the_base_bound():
    """ORCH-1102, red first on the unit as sealed: the masks read the whole
    carried line, and the detail carries only what stood in the first 300
    characters of the cleaned line after the pick's shape — nothing that the
    redactor does not know rides up from behind the base's bound because a
    masked value shortened the text. Through ``_judge``: at character 360
    behind an earlier masked value, no character of the string's body and no
    forge prefix rides, and a public word planted at character 320 is not
    carried either."""
    early, strings, word = _behind_the_bound_worlds()
    for name, string, parts in strings:
        line = early + " " + "p" * (360 - len(early) - 1) + " " + string + " more"
        status, detail = cmd_hooks._judge(_case(), 2, line + "\n", {})
        assert status == "launch_failed", name
        carried = detail[len(STATUS_TEXT) + 2:]
        assert carried.startswith("NOTE_KEY=<redacted> "), (name, detail)
        assert "<redacted>" in carried, f"{name}: the earlier value is not masked"
        for part in parts:
            assert part not in carried, f"{name}: a part of the string rides"
    word_line = early + " " + "p" * (320 - len(early) - 1) + word + " tail words"
    status, detail = cmd_hooks._judge(_case(), 2, word_line + "\n", {})
    assert status == "launch_failed"
    carried = detail[len(STATUS_TEXT) + 2:]
    assert word not in carried, detail


def test_launch_failed_hides_what_stood_behind_the_base_bound_in_the_selftest(
    tmp_path,
):
    """ORCH-1102 through the real ``vsdd hooks selftest`` (the real claude is
    never started): a stand-in launcher writes each world's line, and no part
    of any string at character 360 rides the FAIL line or the ``detail`` of
    the --json answer."""
    early, strings, _ = _behind_the_bound_worlds()
    for name, string, parts in strings:
        line = early + " " + "p" * (360 - len(early) - 1) + " " + string + " more"
        carried, reply, code = _seeded_selftest_probe(tmp_path, line)
        del code
        assert carried.startswith("NOTE_KEY=<redacted> "), (name, carried)
        for part in parts:
            assert part not in carried, f"{name}: a part of the string rides"
            assert part not in reply.text, f"{name}: a part rides the FAIL line"
            assert all(
                part not in c["detail"] for c in reply.data["cases"]
            ), f"{name}: a part rides a case detail of the --json answer"


def test_kept_indices_places_each_piece_by_knowledge_not_similarity():
    """co-final-product-99-r2-C2-1, the helper: the piece before the first
    mark is the line's exact beginning, the piece behind the last mark its
    exact end, and a piece between two marks is carried only where it stands
    exactly once between the pieces already placed — placed with ``str.find``
    and ``str.count``, never by a similarity match."""
    # one mark: the piece before is the exact prefix ...
    assert cmd_hooks._kept_indices(
        "head=SECRET tail", "head=" + cmd_hooks._MARK
    ) == set(range(5))
    # ... and the piece behind is the exact suffix
    assert cmd_hooks._kept_indices(
        "SECRET tail", cmd_hooks._MARK + " tail"
    ) == set(range(6, 11))
    # a middle piece carried where it stands exactly once between the
    # pieces already placed
    kept = cmd_hooks._kept_indices(
        "head=x tail", "head=" + cmd_hooks._MARK + " tail"
    )
    assert kept == set(range(5)) | set(range(6, 11)), sorted(kept)
    # a middle piece that stands twice in the region is carried by nobody:
    # the earliest match would take the twin inside the dropped stretch
    base = "p=x mid x mid y end"
    masked = "p=" + cmd_hooks._MARK + " mid " + cmd_hooks._MARK + " end"
    kept = cmd_hooks._kept_indices(base, masked)
    assert kept == {0, 1} | set(range(15, 19)), sorted(kept)
    # the piece behind the last mark is anchored at the line's end: a last
    # piece that is no suffix of the line is carried by nobody
    kept = cmd_hooks._kept_indices(
        "AB tail C", "AB" + cmd_hooks._MARK + "tailC"
    )
    assert kept == {0, 1}, sorted(kept)
    # a piece that stands twice in overlapping runs is placed by nobody: the
    # non-overlapping count takes the earlier twin, inside the dropped value
    # (co-final-product-99-r2-C2-1, the second pass) — 'aba' stands at 2..4
    # and at 4..6; the piece's place is 4..6, its twin's characters are the
    # dropped value's own
    kept = cmd_hooks._kept_indices(
        "h=ababaz end", "h=" + cmd_hooks._MARK + "aba" + cmd_hooks._MARK + " end"
    )
    assert kept == {0, 1} | set(range(8, 12)), sorted(kept)
    # a last piece that also stands earlier inside a dropped value is
    # anchored at the line's end, never taken from the left
    kept = cmd_hooks._kept_indices(
        "preZtailmid tail", "pre" + cmd_hooks._MARK + "mid" + cmd_hooks._MARK + "tail"
    )
    assert kept == {0, 1, 2} | {8, 9, 10} | set(range(12, 16)), sorted(kept)
    # a first piece that is not the line's beginning is carried by nobody
    kept = cmd_hooks._kept_indices("xyz tail", "pre" + cmd_hooks._MARK + "tail")
    assert kept == set(), sorted(kept)
    # pieces that recur — every gap the same text — are placed all the same,
    # where a pass from the left and a pass from the right agree
    base = "error: KEY=a KEY=b KEY=c tail"
    masked = "error: KEY=" + cmd_hooks._MARK.join(
        ["", " KEY=", " KEY=", ""]
    ) + " tail"
    kept = cmd_hooks._kept_indices(base, masked)
    assert kept == set(range(11)) | set(range(12, 17)) | set(range(18, 23)) | set(
        range(24, 29)
    ), sorted(kept)


def test_launch_failed_masks_the_wrappers_through_the_real_selftest(tmp_path):
    """co-final-product-99-r2-C1-3: the fail form ending in a carriage return
    and behind a leading space, and the prefixed line behind a leading
    zero-width space, through the real ``vsdd hooks selftest``'s two answers
    with a stand-in launcher (the real claude is never started): each
    wrapper's carried text equals its plain twin's, and no part of the value
    rides."""
    for world_name, line, parts in _cleaning_worlds()[:2]:
        plain_twins = {}
        for plain_name, raw in (
            ("fail-form", _fail_form_line(line)),
            ("prefixed", "vsdd-factory: " + line),
        ):
            status, detail = cmd_hooks._judge(_case(), 2, raw + "\n", {})
            assert status == "launch_failed", (world_name, plain_name)
            plain_twins[plain_name] = detail[len(STATUS_TEXT) + 2:]
        for name, plain_name, raw in (
            ("fail-form carriage return", "fail-form", _fail_form_line(line) + "\r"),
            ("fail-form leading space", "fail-form", " " + _fail_form_line(line)),
            ("prefixed zero-width space", "prefixed", "​vsdd-factory: " + line),
        ):
            carried, reply, _ = _seeded_selftest_probe(tmp_path, raw)
            assert carried == plain_twins[plain_name], (world_name, name, carried)
            for part in parts:
                assert part not in carried, (
                    f"{world_name}/{name}: a part of the value rides"
                )
                assert part not in reply.text, (
                    f"{world_name}/{name}: a part rides the FAIL line"
                )
                assert all(
                    part not in c["detail"] for c in reply.data["cases"]
                ), f"{world_name}/{name}: a part rides a case detail"
    # A world with no character of the cleaning: the two masking orders are
    # one masked text, and the fail form's shape is parted by place on the
    # cleaned line before the masks read it, for a pick that took the raw
    # line whole (co-final-product-99-r2-C1-3, ORCH-1336).
    plain_line = "error: seen PASSWORD=" + "vq" * 10 + " in the output"
    status, detail = cmd_hooks._judge(
        _case(), 2, _fail_form_line(plain_line) + "\n", {}
    )
    assert status == "launch_failed"
    plain_fail = detail[len(STATUS_TEXT) + 2:]
    assert "Guarded tool calls" not in plain_fail, plain_fail
    assert plain_fail.endswith(" [py_floor]"), plain_fail
    assert not plain_fail.startswith("vsdd-factory: "), plain_fail
    for name, raw in (
        ("fail-form carriage return", _fail_form_line(plain_line) + "\r"),
        ("fail-form leading space", " " + _fail_form_line(plain_line)),
    ):
        status, detail = cmd_hooks._judge(_case(), 2, raw + "\n", {})
        assert status == "launch_failed", name
        carried = detail[len(STATUS_TEXT) + 2:]
        assert carried == plain_fail, (name, carried)
        assert "Guarded tool calls" not in carried, (name, carried)
        assert not carried.startswith("vsdd-factory: "), (name, carried)


def test_launch_failed_judges_a_hundred_thousand_assignments_in_time(tmp_path):
    """co-final-product-99-r2-C2-1 (2), red first: a fallback line of
    100,000 characters made of short name assignments — about sixteen
    thousand of them, so the pieces between the marks recur — is judged in
    a child bounded at 4 GiB and 20 s inside a wall-clock bound the quadratic
    count over the whole rest of the line cannot meet (measured 4.3 s for
    one judged case when each piece counted over ``[position, high)``). The
    twin with a zero-width space inside each value — the two masking orders
    differ there — is judged the same way, and no character of any value
    rides either detail."""
    import subprocess

    py_dir = str(Path(cmd_hooks.__file__).resolve().parents[2])
    zero_width = "​"
    plain = ("KEY=v " * 20000)[:100000]
    # each assignment 'KEY=v<v><v>' with a zero-width space inside its value
    # is eight characters, so twelve thousand five hundred of them make the
    # line of 100,000 characters whole
    zw_unit = "KEY=v" + zero_width + "v "
    zw_line = zw_unit * 12500
    assert len(plain) == len(zw_line) == 100000
    environment = dict(os.environ)
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    environment["TMPDIR"] = str(tmp_path)
    for name, line in (("plain", plain), ("value with a zero-width space", zw_line)):
        assert len(line) == 100000, (name, len(line))
        started = time.monotonic()
        try:
            run = subprocess.run(
                [sys.executable, "-B", "-c", _JUDGE_CHILD, py_dir],
                input=line + "\n",
                capture_output=True,
                text=True,
                timeout=20,
                env=environment,
                cwd=str(tmp_path),
            )
        except subprocess.TimeoutExpired as error:  # pragma: no cover - timing
            raise AssertionError(f"{name}: the judge ran over 20 s: {error}") from error
        elapsed = time.monotonic() - started
        assert elapsed < 2.0, f"{name}: one judged case took {elapsed:.1f} s"
        _hold_the_child_peak(name, run.stderr)
        status, detail = json.loads(run.stdout)
        assert status == "launch_failed", (name, status, detail)
        carried = detail[len(STATUS_TEXT) + 2 :]
        assert carried.startswith("KEY=<redacted> "), (name, detail)
        assert "v" not in carried, (name, detail)


def test_launch_failed_hides_the_value_when_a_colour_sits_behind_the_name(
    tmp_path,
):
    """co-final-product-99-r2-C2-1 (2), the place: a password assignment
    whose value follows a colour's escape right behind the ``=``, repeated
    twice in public text and followed by a token. The piece between the
    marks is placed where a pass from the left and a pass from the right
    agree, and no character of the masked value rides behind the name —
    through ``_judge`` and through the real selftest's two answers with a
    stand-in launcher (the real claude is never started)."""
    escape, reset = "\x1b[31m", "\x1b[0m"
    value = "qv1qv2"
    token = "ghp_" + "ka7" * 8
    line = f"error: seen PASSWORD={escape}{value}{reset} {value} {value} {token}"
    status, detail = cmd_hooks._judge(_case(), 2, line + "\n", {})
    assert status == "launch_failed"
    carried = detail[len(STATUS_TEXT) + 2:]
    assert carried == (
        "error: seen PASSWORD=<redacted> qv1qv2 qv1qv2 <redacted>"
    ), detail
    carried_probe, reply, _ = _seeded_selftest_probe(tmp_path, line)
    assert carried_probe == carried, (carried_probe, carried)
    # the value's own characters stand behind the name in neither answer:
    # the public repeats of the line stand, the masked span does not
    behind = "PASSWORD=" + value
    assert behind not in reply.text, reply.text
    assert all(behind not in c["detail"] for c in reply.data["cases"]), reply.data


def test_launch_failed_keeps_the_first_marks_detail_on_three_assignments(
    tmp_path,
):
    """co-final-product-99-r2-C2-1 (3), the one-text guarantee: a short
    printable line with three assignments of one name — the public words
    between the marks recurring — carries the first mark's detail, character
    for character, through ``_judge`` and through the real selftest's two
    answers with a stand-in launcher (the real claude is never started)."""
    line = "error: KEY=w1 KEY=w2 KEY=w3 tail"
    expected = cmd_hooks.redact(cmd_hooks._clean_carried(line))
    assert expected.count("<redacted>") == 3, expected
    status, detail = cmd_hooks._judge(_case(), 2, line + "\n", {})
    assert status == "launch_failed"
    carried = detail[len(STATUS_TEXT) + 2:]
    assert carried == expected, (carried, expected)
    carried_probe, reply, _ = _seeded_selftest_probe(tmp_path, line)
    assert carried_probe == expected, carried_probe
    assert all("<redacted>" in c["detail"] for c in reply.data["cases"]), reply.data


def test_launch_failed_carries_every_public_name_between_two_marks(tmp_path):
    """co-final-product-99-r3-C1-1, red first: where several values carry the
    same name, the piece between two marks recurs, and a placement that
    asked ``str.count`` for uniqueness over the whole rest of the line
    refused it — the public names then hid behind one mark. The two-pass
    placement carries every public name the first mark carries inside the
    first 300 characters, and no part of any value, through ``_judge`` and
    through the real selftest's two answers with a stand-in launcher (the
    real claude is never started)."""
    zero_width = "​"
    worlds = (
        # forty-odd short assignments of one name on a printable line of
        # 319 characters
        ("forty assignments", ("KEY=v " * 53)[:318] + "x"),
        # three assignments of one name in the first 50 characters of a
        # 320-character printable line
        ("three assignments", "KEY=v KEY=v KEY=v " + "x" * 302),
        # a 60-character line of three such assignments, with a zero-width
        # space in the first value
        (
            "three assignments behind a zero-width space",
            "KEY=" + "v" + zero_width + "v KEY=v KEY=v done",
        ),
    )
    for name, line in worlds:
        base = cmd_hooks._clean_carried(line)
        expected = cmd_hooks.redact(base)
        assert expected.count("<redacted>") >= 3, (name, expected)
        status, detail = cmd_hooks._judge(_case(), 2, line + "\n", {})
        assert status == "launch_failed", name
        carried = detail[len(STATUS_TEXT) + 2:]
        assert "<redacted>" in carried, (name, detail)
        # every public name the first mark carries inside the first 300
        # characters stands in the detail
        first_names = expected[:300].count("KEY=")
        assert carried.count("KEY=") == first_names, (
            f"{name}: {carried.count('KEY=')} of {first_names} public names "
            f"stand in the detail: {carried!r}"
        )
        for part in ("v ", "vv"):
            assert part not in carried.replace("<redacted>", ""), (
                f"{name}: a part of a value rides: {carried!r}"
            )
    carried_probe, reply, _ = _seeded_selftest_probe(tmp_path, worlds[2][1])
    assert carried_probe == "KEY=<redacted> KEY=<redacted> KEY=<redacted> done", (
        carried_probe
    )
    assert all(
        "<redacted>" in c["detail"] for c in reply.data["cases"]
    ), reply.data


def test_launch_failed_wrapped_fail_form_ends_where_its_plain_twin_ends():
    """ORCH-1102, red first: the 300 characters of the bound are counted on
    what the base carries — the fail form's message and its code, the
    inserted bracket a place of its own — so a fail-form line behind a
    trailing carriage return or a leading space ends where its plain twin
    ends, at the boundary lengths too, and the prefixed line plain and
    behind a leading bell agrees at 300 to 302. Through ``_judge``."""
    value = "pqpqpq"
    for carried_length in (299, 300, 301, 302, 303, 304, 310):
        filler = "x" * (carried_length - len(" [py_floor]") - 15 - 1 - 5)
        message = "PASSWORD=" + value + " " + filler + " done"
        assert len(message) + len(" [py_floor]") == carried_length
        details = {}
        for name, raw in (
            ("plain", _fail_form_line(message)),
            ("carriage return", _fail_form_line(message) + "\r"),
            ("leading space", " " + _fail_form_line(message)),
        ):
            status, detail = cmd_hooks._judge(_case(), 2, raw + "\n", {})
            assert status == "launch_failed", (carried_length, name)
            details[name] = detail[len(STATUS_TEXT) + 2:]
            assert value not in details[name], (carried_length, name)
            assert "<redacted>" in details[name], (carried_length, name)
        assert details["carriage return"] == details["plain"], (
            (carried_length, "carriage return", details)
        )
        assert details["leading space"] == details["plain"], (
            (carried_length, "leading space", details)
        )
    for carried_length in (300, 301, 302):
        body = "e" * carried_length
        plain = cmd_hooks._judge(_case(), 2, "vsdd-factory: " + body + "\n", {})[1]
        belled = cmd_hooks._judge(_case(), 2, "\x07vsdd-factory: " + body + "\n", {})[1]
        assert plain == belled, (carried_length, plain, belled)
    # the same boundary without a masked value, where no mark widens the
    # carried text: the fail form wrapped and plain end alike
    for carried_length in (299, 300, 301, 302, 303, 304, 310):
        message = "x" * (carried_length - len(" [py_floor]"))
        assert len(message) + len(" [py_floor]") == carried_length
        details = {}
        for name, raw in (
            ("plain", _fail_form_line(message)),
            ("carriage return", _fail_form_line(message) + "\r"),
            ("leading space", " " + _fail_form_line(message)),
        ):
            status, detail = cmd_hooks._judge(_case(), 2, raw + "\n", {})
            assert status == "launch_failed", (carried_length, name)
            details[name] = detail[len(STATUS_TEXT) + 2:]
        assert details["carriage return"] == details["plain"], (carried_length, "carriage return")
        assert details["leading space"] == details["plain"], (carried_length, "leading space")
    # ORCH-1102, the guard itself (the report's repair of the third pass):
    # with a masked value LONGER than the mark the carried text is shorter
    # than what the base carries, so nothing cuts it a second time and the
    # count of the bound shows.  The detail is what stood in the first 300
    # characters of the message and its code, the value one mark, and the
    # cut mark wherever the base carried more: plain and behind either
    # wrapper, character for character.  The six-character value above
    # cannot show it: its mark lengthens the text past the bound.
    long_value = "".join(("Zx9", "Kq7", "Lm3", "Vt5")) * 2
    assert len(long_value) == 24
    for carried_length in (299, 300, 301, 302, 303, 304, 310):
        filler = "y" * (
            carried_length - len(" [py_floor]") - len("PASSWORD=") - len(long_value) - 1 - 5
        )
        message = "PASSWORD=" + long_value + " " + filler + " done"
        assert len(message) + len(" [py_floor]") == carried_length
        expected = (message + " [py_floor]")[:300].replace(long_value, "<redacted>")
        if carried_length > 300:
            expected += " ..."
        for name, raw in (
            ("plain", _fail_form_line(message)),
            ("carriage return", _fail_form_line(message) + "\r"),
            ("leading space", " " + _fail_form_line(message)),
        ):
            status, detail = cmd_hooks._judge(_case(), 2, raw + "\n", {})
            assert status == "launch_failed", (carried_length, name)
            assert detail[len(STATUS_TEXT) + 2:] == expected, (carried_length, name, detail)


def test_a_bounded_child_goes_on_where_the_system_refuses_its_limit(tmp_path):
    """ORCH-1388: the two bounded children of this file set an address-space
    limit of 4 GiB before the judge runs. The hosted macOS legs refuse that
    limit, and the child ended there with ``ValueError: current limit exceeds
    maximum limit`` before any product line ran. Here a stand-in on the
    child's path makes ``resource.setrlimit`` raise the same error: each
    child still runs the judge on its line, exits 0 with its answer on
    standard output, and says on standard error that the bound is refused.
    What a system that takes the limit prints there is not asserted. Since
    ORCH-1728 each child also answers its own peak on standard error, and
    the one reader of the children's answers holds that peak against the
    same 4 GiB — where the limit is refused, it is the bound that held."""
    import subprocess

    stand_in = tmp_path / "refuses"
    stand_in.mkdir()
    (stand_in / "sitecustomize.py").write_text(
        "import resource\n\n\ndef _refused(*args, **kwargs):\n"
        "    raise ValueError('current limit exceeds maximum limit')\n\n\n"
        "resource.setrlimit = _refused\n",
        encoding="utf-8",
    )
    environment = dict(os.environ)
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    environment["TMPDIR"] = str(tmp_path)
    environment["PYTHONPATH"] = str(stand_in)
    py_dir = str(Path(cmd_hooks.__file__).resolve().parents[2])
    for name, child in (("recorder", _RECORDER_CHILD), ("judge", _JUDGE_CHILD)):
        run = subprocess.run(
            [sys.executable, "-B", "-c", child, py_dir],
            input="a plain line with no block line on it\n",
            capture_output=True,
            text=True,
            timeout=30,
            env=environment,
            cwd=str(tmp_path),
        )
        assert run.returncode == 0, (name, run.stderr)
        assert "the 4 GiB bound is refused on this system" in run.stderr, (name, run.stderr)
        assert "current limit exceeds maximum limit" in run.stderr, (name, run.stderr)
        _hold_the_child_peak(name, run.stderr)
        answer = json.loads(run.stdout)
        assert answer, (name, run.stdout)


def test_the_bounded_children_hold_the_bound_where_the_system_grants_it(tmp_path):
    """Beside the refusal test (ORCH-1388), the bound held loud where the
    system grants it: since the repair, a mis-edit of the limit's own values
    is quiet on a system that takes the limit — the child goes on as on a
    system that refuses it. The test asks the system first, in a child of
    its own, whether the limit as written is granted, and asserts only
    then: each of the two children, run as the three tests run them, writes
    no refusal sentence to its standard error and ends with the
    address-space limit the text names. Where the soft value stands above
    the hard one (the break row of the unit's own table), ``setrlimit``
    refuses the pair and the refusal sentence stands in the child's
    standard error again. Each child's own peak, answered on standard
    error, is held by the reader against the same 4 GiB beside the limit
    the child ends under (ORCH-1728)."""
    import subprocess

    probe_source = (
        "import resource, sys\n"
        "try:\n"
        "    resource.setrlimit(resource.RLIMIT_AS,"
        " (4 * 1024 * 1024 * 1024, 4 * 1024 * 1024 * 1024))\n"
        "except (ValueError, OSError) as refused:\n"
        "    sys.exit(1)\n"
        "granted = resource.getrlimit(resource.RLIMIT_AS)\n"
        "if granted != (4 * 1024 * 1024 * 1024, 4 * 1024 * 1024 * 1024):\n"
        "    sys.exit(2)\n"
        "sys.exit(0)\n"
    )
    environment = dict(os.environ)
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    environment["TMPDIR"] = str(tmp_path)
    probe = subprocess.run(
        [sys.executable, "-B", "-c", probe_source],
        capture_output=True,
        text=True,
        timeout=30,
        env=environment,
        cwd=str(tmp_path),
    )
    if probe.returncode != 0:
        # a system that refuses the limit as written: the refusal is the
        # other test's business; nothing is asserted here
        return
    py_dir = str(Path(cmd_hooks.__file__).resolve().parents[2])
    # a stand-in that says, at the child's exit, what address-space limit the
    # child ended under: the bound the child set is the bound it holds
    limits = tmp_path / "holds"
    limits.mkdir()
    (limits / "sitecustomize.py").write_text(
        "import atexit, resource, sys\n\n\n"
        "def _report():\n"
        "    sys.stderr.write('RLIMIT_AT_EXIT %r\\n' % (resource.getrlimit(resource.RLIMIT_AS),))\n\n\n"
        "atexit.register(_report)\n",
        encoding="utf-8",
    )
    held_environment = dict(environment)
    held_environment["PYTHONPATH"] = str(limits)
    wanted = 4 * 1024 * 1024 * 1024
    for name, child in (("recorder", _RECORDER_CHILD), ("judge", _JUDGE_CHILD)):
        run = subprocess.run(
            [sys.executable, "-B", "-c", child, py_dir],
            input="a plain line with no block line on it\n",
            capture_output=True,
            text=True,
            timeout=30,
            env=held_environment,
            cwd=str(tmp_path),
        )
        assert run.returncode == 0, (name, run.stderr)
        assert "the 4 GiB bound is refused on this system" not in run.stderr, (
            name,
            run.stderr,
        )
        _hold_the_child_peak(name, run.stderr)
        answer = json.loads(run.stdout)
        assert answer, (name, run.stdout)
        spoken = [
            one for one in run.stderr.splitlines() if one.startswith("RLIMIT_AT_EXIT ")
        ]
        assert spoken == ["RLIMIT_AT_EXIT (%d, %d)" % (wanted, wanted)], (
            name,
            run.stderr,
        )

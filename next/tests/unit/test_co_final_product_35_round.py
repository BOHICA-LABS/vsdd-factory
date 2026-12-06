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
"""

from __future__ import annotations

import shutil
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
    """A chatty stderr cannot flood the FAIL line: 200 characters of the
    launcher's line, no more."""
    line = "vsdd-factory: " + "x" * 500
    status, detail = cmd_hooks._judge(_case(), 2, line + "\n", {})
    assert status == "launch_failed"
    assert detail == STATUS_TEXT + ": " + "x" * 200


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

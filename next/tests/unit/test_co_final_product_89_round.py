"""The round's bound for the liveness reader's program law and its docstring
(finding co-final-product-20-C2-4, rider of 2026-12-06 07:20).

The five plays the rider fixes, played against
:func:`vsdd.hooks.liveness.run_of` and green on the round's base
(5ab7e497) and after it alike: ``run_of`` gives ``R-9`` for ``./vsdd status
--run R-9``, ``/tmp/evil/vsdd status --run R-9``, ``vsdd status --run R-9``
and ``cd x && ./vsdd status --run=R-9``, and ``""`` for ``echo --run
R-9`` — no answer changes with the docstring's repair, and a break that
puts the permit law (``caller._is_plugin_tool``) in the reader's place turns
the relative and evil-path plays red
(``tests/unit/co_final_product_89_breaks.json``). The reader passes the run
a call names to ``vsdd.state.locks.lock_seen``, which refreshes the ``seen``
time of a lock the call belongs to; it grants nothing and blocks nothing.

The docstring of ``_is_vsdd_program`` names the law the function really
keeps: :func:`vsdd.hooks.caller.is_tool_program`, the walls' basename law
([[topic:caller-identity]]), not the permit law ``is_vsdd_call`` reads by.
That test fails on the base, where the docstring still named the permit.
"""

from __future__ import annotations

import inspect

from vsdd.hooks.liveness import _is_vsdd_program, run_of
from vsdd.hooks.model import Ctx


def _bash_ctx(command: str, cwd) -> Ctx:
    """One ``Bash`` call's context, the fields ``run_of`` reads."""
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "tool_input": {"command": command},
        "cwd": str(cwd),
        "session_id": "sess_round_89",
    }
    return Ctx(payload, {}, "gate", str(cwd))


def test_run_of_names_the_run_for_a_relative_vsdd(tmp_path):
    assert run_of(_bash_ctx("./vsdd status --run R-9", tmp_path)) == "R-9"


def test_run_of_names_the_run_for_an_evil_path_vsdd(tmp_path):
    assert run_of(_bash_ctx("/tmp/evil/vsdd status --run R-9", tmp_path)) == "R-9"


def test_run_of_names_the_run_for_the_bare_word_vsdd(tmp_path):
    assert run_of(_bash_ctx("vsdd status --run R-9", tmp_path)) == "R-9"


def test_run_of_names_the_run_behind_a_cd_segment(tmp_path):
    (tmp_path / "x").mkdir()
    assert run_of(_bash_ctx("cd x && ./vsdd status --run=R-9", tmp_path)) == "R-9"


def test_run_of_names_no_run_without_a_vsdd_program(tmp_path):
    assert run_of(_bash_ctx("echo --run R-9", tmp_path)) == ""


def test_reader_docstring_names_the_walls_basename_law():
    """The docstring's cross-reference names the law the function keeps
    (co-final-product-20-C2-4): ``is_tool_program``, the walls' basename law
    — not ``is_vsdd_call``, which since ORCH-701 reads the program by the
    narrower permit law."""
    doc = inspect.getdoc(_is_vsdd_program) or ""
    assert ":func:`vsdd.hooks.caller.is_tool_program`" in doc
    assert "the walls' basename law" in doc
    assert "is_vsdd_call" not in doc

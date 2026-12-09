"""The close-out's round co-final-product-408: the gate guard's tool_only
refusal names the accepted quoting (finding WR-agents-product-F1-1, USER row
86's answer (a)).

Held here, measured on the base f37e9911 on 2026-12-09 through the real hook
with the whole registry and, end to end, through the shipped ``bin/vsdd`` in
a project under a path with a space: for each of the five ``tool_only``
callers the walls table names (product-owner, architect, ux-designer,
story-writer, clerk), a double-quoted ``-C`` argument is refused as
``gate-guard/tool_only`` with the fix line below, while the bare and the
single-quoted spellings pass wherever the caller's grant allows the
subcommand (``path`` and ``validate`` for all five; ``gate red --story`` for
the clerk). The break row of this round's table
(``co_final_product_408_breaks.json``) restores the words without the
quoting clause; ``test_double_quoted_argument_refused_and_the_line_names_
quoting`` is the test that fails under it.

Widened by the check's finding co-final-product-408-C1-1: the argument
grammar (hooks/caller.py ``ARGUMENT_PATTERN``, the bare-word set
``A-Za-z0-9_@%+=:,./-``) refuses a bare word holding any character outside
that set, a space among them but also, with no space at all, a non-ASCII
letter or ``$`` — measured on 2026-12-09 through the real hook with the
whole registry: the bare roots ``projé/factory-project`` and
``proj$x/factory-project`` exit 10 as ``gate-guard/tool_only``, each of
their single-quoted twins exits 0.
``test_bare_unsafe_root_refused_and_single_quoted_twin_passes`` is the test
that fails while the line still names the space alone.
"""

from __future__ import annotations

import pytest
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env, bash_call
from vsdd.rules import gate_guard as gg

#: The wording of the ``tool_only`` refusal's ``Instead:`` line, verbatim.
#: It keeps the opening the landed rule tests assert (tests/hooks/
#: test_gate_guard_subcommands.py::test_s6_fix_lines_work) and names the form
#: the rule accepts (a bare word, or a single-quoted argument when the value
#: holds a space or any character outside the bare-word set) and the one it
#: refuses (a double-quoted argument), as measured in the module docstring.
FIX_LINE = (
    "Run it alone: vsdd -C <dir> <subcommand> ..., an argument holding a "
    "space or any character other than A-Z, a-z, 0-9 and _@%+=:,./- in "
    "single quotes (a double-quoted argument is refused); no cd, pipe or "
    "redirect."
)

TOOL_ONLY_CALLERS = (
    "vsdd-factory:product-owner",
    "vsdd-factory:architect",
    "vsdd-factory:ux-designer",
    "vsdd-factory:story-writer",
    "vsdd-factory:clerk",
)


def _instead_line(err: str) -> str:
    for line in err.splitlines():
        stripped = line.strip()
        if stripped.startswith("Instead:"):
            return stripped[len("Instead:"):].strip()
    return ""


def _hook(project, command: str, caller: str):
    payload = bash_call(project, command)
    payload["agent_type"] = caller
    payload["agent_id"] = "agent-1"
    code, _out, err = helpers.run_hook(payload, "gate", env=base_env(project))
    return code, err


@pytest.fixture(scope="module")
def worlds(tmp_path_factory):
    """Four projects: one under a path that needs quoting (a space in it,
    the proof's plan 7 shape 'pro j é'), one that does not, and two under
    bare roots that hold a character outside the bare-word set with no
    space ('é', '$'), the shape co-final-product-408-C1-1 measures."""
    spaced = helpers.make_project(tmp_path_factory.mktemp("pro j é"))
    plain = helpers.make_project(tmp_path_factory.mktemp("plain"))
    accented = helpers.make_project(tmp_path_factory.mktemp("projé"))
    dollar = helpers.make_project(tmp_path_factory.mktemp("proj$x"))
    return {"spaced": spaced, "plain": plain,
            "accented": accented, "dollar": dollar}


def test_double_quoted_argument_refused_and_the_line_names_quoting(worlds):
    """A double-quoted -C argument is refused as tool_only, and the refusal's
    fix line names the accepted quoting (WR-agents-product-F1-1)."""
    assert gg._FIX_LINES["tool_only"] == FIX_LINE
    spaced = worlds["spaced"]
    command = 'vsdd -C "%s" path BC-1.01.001 --json' % spaced
    for caller in TOOL_ONLY_CALLERS:
        code, err = _hook(spaced, command, caller)
        assert code == 10, (caller, err)
        assert "gate-guard/tool_only" in err, (caller, err)
        assert _instead_line(err) == FIX_LINE, (caller, err)
    # A root without a space is refused in the double-quoted spelling too
    # (measured on the base: the quotes, not the space, are the refusal).
    plain = worlds["plain"]
    code, err = _hook(plain, 'vsdd -C "%s" status' % plain, "vsdd-factory:clerk")
    assert code == 10
    assert _instead_line(err) == FIX_LINE


def test_the_forms_the_line_names_pass(worlds):
    """Every form the fix line holds out as accepted is granted: the bare
    spelling of a plain root and the single-quoted spelling of a spaced
    root."""
    spaced, plain = worlds["spaced"], worlds["plain"]
    single_spaced = "vsdd -C '%s' %%s" % spaced
    bare_plain = "vsdd -C %s path BC-1.01.001 --json" % plain
    for caller in TOOL_ONLY_CALLERS:
        for sub in ("path BC-1.01.001 --json", "validate"):
            code, err = _hook(spaced, single_spaced % sub, caller)
            assert code == 0, (caller, sub, err)
        code, err = _hook(plain, bare_plain, caller)
        assert code == 0, (caller, err)
    # The clerk runs the gate as well, from a quoted spaced root.
    code, err = _hook(spaced, single_spaced % "gate red --story S-1",
                      "vsdd-factory:clerk")
    assert code == 0, err


def test_bare_unsafe_root_refused_and_single_quoted_twin_passes(worlds):
    """A bare root whose path holds a character outside the bare-word set
    ('é', '$') and no space is refused as tool_only with the round's line
    verbatim (co-final-product-408-C1-1); the single-quoted twin of the
    same call passes."""
    assert gg._FIX_LINES["tool_only"] == FIX_LINE
    accented, dollar = worlds["accented"], worlds["dollar"]
    for caller in TOOL_ONLY_CALLERS:
        # The bare spelling of a root that holds 'é' and no space.
        code, err = _hook(
            accented, "vsdd -C %s path BC-1.01.001 --json" % accented, caller)
        assert code == 10, (caller, err)
        assert "gate-guard/tool_only" in err, (caller, err)
        assert _instead_line(err) == FIX_LINE, (caller, err)
        # Its single-quoted twin passes.
        code, err = _hook(
            accented, "vsdd -C '%s' path BC-1.01.001 --json" % accented,
            caller)
        assert code == 0, (caller, err)
    # A '$' in a bare word is outside the set too, with no space (measured
    # on the clerk): refused bare, granted single-quoted.
    code, err = _hook(dollar, "vsdd -C %s validate" % dollar,
                      "vsdd-factory:clerk")
    assert code == 10, err
    assert "gate-guard/tool_only" in err, err
    assert _instead_line(err) == FIX_LINE, err
    code, err = _hook(dollar, "vsdd -C '%s' validate" % dollar,
                      "vsdd-factory:clerk")
    assert code == 0, err

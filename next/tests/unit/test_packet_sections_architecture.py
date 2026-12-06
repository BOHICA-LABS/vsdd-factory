"""The class of :func:`vsdd.state.toolchain._states_command_or_path`: every
arm's answer as the base of the tree gives it (ORCH-484's ruling, way (A)),
over the placements and shapes a toolchain file can take: the top-level
``[commands]`` and ``[paths]`` arms and each ``[[repo]]`` entry's own arm
with its emptiness guard.

TESTS ONLY, this round's rulings (4) and (5): the function is read, never
edited, and its behaviour here is the base's b2e87baa in every world. The
``[[repo]]`` arm's emptiness guard is held by the break row
``cfp21-repo-arm-emptiness-dropped`` in next/tests/unit/
co_final_product_21_breaks.json: with the guard's truthiness half dropped,
``repo_entry_with_empty_tables`` turns whole and this test is red.

Not judged here: a keyless sub-table — ``[commands.env]`` with no key, or
an empty ``[repo.commands.env]`` in an entry. On the base such a body is
read as a stated command (the whole case), which conflicts with the spec's
word, artifacts/toolchain.md's "tables with no key"; closing that reading
through a ``_holds_a_key`` helper is the finding this round returns for the
package S3 (co-final-product-21-C1-2's resolution), with its own test and
break rows — not asserted in this file.

Measured on the base b2e87baa (2026-12-06): the eight cases below answer
as pinned, through ``green_minimum_refusal`` and
``green_minimum_absent_refusal``."""

from __future__ import annotations

import pytest

from .test_packet_sections_units import _mounted, _write_toolchain
from vsdd.state.toolchain import (
    green_minimum_absent_refusal,
    green_minimum_refusal,
)

#: The absent file's case: the file states no command key and no path key,
#: so the minimum stays silent and the close's absent hold speaks.
ABSENT_CASES = (
    ("comment_only", "# only a comment\n"),
    ("empty_commands_and_paths", "[commands]\n[paths]\n"),
    ("repo_entry_without_tables", '[[repo]]\nname = "sub"\n'),
    ("repo_entry_with_empty_tables",
     '[[repo]]\nname = "sub"\n[repo.paths]\n[repo.commands]\n'),
)

#: Judged whole: the file states one key, so the minimum's ask speaks —
#: the pair's sentence where one of the pair stands alone, else the
#: less-than walk — and the close's absent hold stays silent.
WHOLE_CASES = (
    ("commands_test", '[commands]\ntest = "p"\n',
     "test and test_report stand together or not at all"),
    ("paths_tests_glob", '[paths]\ntests = ["tests/**"]\n',
     "supplies less than an empty repository needs"),
    ("commands_env_with_a_value", '[commands.env]\nFOO = "1"\n',
     "supplies less than an empty repository needs"),
    ("repo_entry_with_paths_glob",
     '[[repo]]\nname = "sub"\n[repo.paths]\ntests = ["tests/**"]\n',
     "supplies less than an empty repository needs"),
)

CASES = (
    [(body, "absent", "") for _, body in ABSENT_CASES]
    + [(body, "whole", needle) for _, body, needle in WHOLE_CASES]
)
IDS = [name for name, _ in ABSENT_CASES] + [name for name, _, _ in WHOLE_CASES]


@pytest.mark.parametrize(("body", "expectation", "needle"), CASES, ids=IDS)
def test_states_command_or_path_judges_keys_not_tables(
    tmp_path, body, expectation, needle
):
    """The class, not the two branches: whichever arm answers — the
    top-level ``[commands]`` and ``[paths]`` tables or each ``[[repo]]``
    entry's own — a file whose tables are all empty states nothing. An
    absent-case file's minimum is silent and the close's absent-file hold
    names "states no command and no path"; a whole-case file's minimum
    speaks and the absent hold is silent (break row:
    ``cfp21-repo-arm-emptiness-dropped`` in co_final_product_21_breaks.json)."""
    root = _mounted(tmp_path)
    _write_toolchain(root, body)
    minimum = green_minimum_refusal(root)
    absent_hold = green_minimum_absent_refusal(root)
    if expectation == "absent":
        assert minimum == "", (body, minimum)
        assert "states no command and no path" in absent_hold, absent_hold
    else:
        assert needle in minimum, (body, minimum)
        assert absent_hold == "", (body, absent_hold)

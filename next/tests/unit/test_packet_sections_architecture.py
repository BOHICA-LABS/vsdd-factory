"""The class of :func:`vsdd.state.toolchain._states_command_or_path`: every
arm's answer, over the placements and shapes a toolchain file can take: the
top-level ``[commands]`` and ``[paths]`` arms and each ``[[repo]]`` entry's
own arm, the keys judged, not the tables (co-final-product-21-C1-1, which
carries part (2) of fix-packet-sections-r4-C2-1, ruled way (a), a small
product round in 1.0), through the ``_holds_a_key`` helper: a value that is
not a table, or a sub-table that holds one.

The arms are held by the break rows ``cfp21-repo-arm-emptiness-dropped``
(its anchor re-laid on the helper's line),
``cfp21-repo-arm-judges-tables`` and ``cfp21-helper-plain-truthiness`` in
next/tests/unit/co_final_product_21_breaks.json, and by
``ps-green-silent-tables-no-key`` in next/tests/unit/
packet_sections_breaks.json, re-anchored on the top-level arm's new line.
The grid's two-deep row — a table two deep that holds no key — is held by
``cfp92-helper-counts-non-empty-sub-table`` in the same table (ORCH-918):
with the helper's recursion put to the value's plain truthiness, a
sub-table that holds anything, that row is the red which says the helper
still judges the keys and not the tables.
Its twin — a table two deep that holds a value — is held by
``cfp92-helper-keys-one-level-only`` (co-final-product-92-C1-1): with the
helper's recursion stopped after one level, a key two deep is not
counted, and that row is the red which says the helper must still walk
past one sub-table.

Measured on the base b2e87baa and on the round's tree (2026-12-06): the
eight original cases below answer as pinned, through
``green_minimum_refusal`` and ``green_minimum_absent_refusal``; the
differential grid is red on the base for the three files the finding names
(the worlds 05, 06 and 14 of U/.check/co-final-product-21-report/
worlds-table.txt), and the worlds 22 and 23 gain the absent hold beside
their refusal."""

from __future__ import annotations

import pytest

from .test_packet_sections_units import _mounted, _write_toolchain
from vsdd.state.toolchain import (
    file_refusal,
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
    ("repo_entry_with_empty_commands_env",
     '[[repo]]\nname = "sub"\n[repo.commands.env]\n'),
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
    ("repo_entry_with_commands_env_value",
     '[[repo]]\nname = "sub"\n[repo.commands.env]\nFOO = "1"\n',
     "supplies less than an empty repository needs"),
)

#: The differential grid (co-final-product-21-C1-1): one shape of
#: ``[<table>]`` at a time, judged against the independent oracle — a value
#: that is not a table stands under ``commands`` or ``paths``. The
#: ``[paths.extra]`` templates are refused whole by the shape's own check
#: (an unknown key, D9); the oracle judges them the absent file's case
#: beside that refusal, which is the worlds-22-and-23 movement.
#:
#: The two-deep rows are the shapes that tell the keys apart one level
#: down (ORCH-918, co-final-product-92-C1-1): a sub-table that holds
#: anything must not count as a key, so a table two deep that holds no key
#: still holds none, and a sub-table must not stop the walk either, so a
#: table two deep that holds a value still holds one — at the top and in
#: a ``[[repo]]`` entry alike; break rows
#: ``cfp92-helper-counts-non-empty-sub-table`` and
#: ``cfp92-helper-keys-one-level-only``.
GRID = (
    ("no_table", "", "", False),
    ("empty_table", "[{T}]\n", "[{T}]\n", False),
    ("empty_sub_table", "[{T}.env]\n", "[{T}.extra]\n", False),
    ("sub_table_two_deep_no_key", "[{T}.env.inner]\n",
     "[{T}.extra.inner]\n", False),
    ("sub_table_two_deep_holding_a_value", '[{T}.env.inner]\nFOO = "1"\n',
     '[{T}.extra.inner]\nBAR = "2"\n', True),
    ("sub_table_holding_a_value", '[{T}.env]\nFOO = "1"\n',
     '[{T}.extra]\nBAR = "2"\n', True),
    ("direct_value", '[{T}]\nlint = "echo hi"\n',
     '[{T}]\ntests = ["tests/**"]\n', True),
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
    entry's own — a file whose tables hold no key states nothing. An
    absent-case file's minimum is silent and the close's absent-file hold
    names "states no command and no path"; a whole-case file's minimum
    speaks and the absent hold is silent (break rows:
    ``cfp21-repo-arm-emptiness-dropped``,
    ``cfp21-repo-arm-judges-tables`` and ``cfp21-helper-plain-truthiness``
    in co_final_product_21_breaks.json)."""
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


def _placed(placement: str, table: str, template: str) -> str:
    body = template.format(T=table)
    if placement == "top":
        return body
    return '[[repo]]\nname = "sub"\n' + body.replace(
        f"[{table}", f"[repo.{table}"
    )


@pytest.mark.parametrize("placement", ("top", "repo"))
@pytest.mark.parametrize("table", ("commands", "paths"))
@pytest.mark.parametrize(("shape", "commands_body", "paths_body", "speaks"),
                         GRID, ids=[row[0] for row in GRID])
def test_the_grid_judges_keys_not_tables(
    tmp_path, placement, table, shape, commands_body, paths_body, speaks
):
    """The differential over placement x table x shape, against the oracle
    'a non-table value stands under commands or paths': where the oracle
    says none stands the minimum is silent and the close's absent-file hold
    names the file — even where the shape's own check refuses the file
    whole; where the oracle says one stands, the minimum asks the empty
    repository's need and the absent hold is silent (red on the base
    b2e87baa for the empty sub-tables: the base judged the tables, not the
    keys)."""
    body = _placed(placement, table,
                   commands_body if table == "commands" else paths_body)
    root = _mounted(tmp_path)
    _write_toolchain(root, body)
    minimum = green_minimum_refusal(root)
    absent_hold = green_minimum_absent_refusal(root)
    if not speaks:
        assert minimum == "", (body, minimum)
        assert "states no command and no path" in absent_hold, absent_hold
        return
    if file_refusal(body):
        # a shape refusal beside a stated key: the minimum stays silent —
        # the shape's own sentence already names the fault — and the close's
        # absent hold is silent with it
        assert minimum == "", (body, minimum)
        assert absent_hold == "", (body, absent_hold)
        return
    assert "supplies less than an empty repository needs" in minimum, (
        body, minimum)
    assert absent_hold == "", (body, absent_hold)

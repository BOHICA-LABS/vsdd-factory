"""The round of co-final-product-425, the close-out's last product round: a
write through a link the command makes is judged as the write beneath it is,
whatever spells the word — the closing separator of a remover's operand, a
glob beneath a made link, ``find``'s ``-delete``, ``cp``'s link-keeping in
its every spelling, and the landing of an unread link maker a carrier moves
(ORCH-2092, the remainder of ORCH-1698's part (1)) — and the ``xargs``
option words that are one word of their own are read one way (the ruling
(Q4) of co-final-product-357-r2-C1-1). Every wall form is played through the
real hook entry, the rule alone and the whole registry, in the create-only
world the r2 report measured (the world of tests.hooks.rule_projects, a
chore story whose ``tally/units.py`` the base holds and whose worktree holds
the standing links ``tools/sl1.py`` and ``tools/sld``)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from tests.hooks import rule_projects
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from tests.unit import story_ready
from vsdd.hooks import registry

ROW = next(entry for entry in registry.RULES if entry.id == "write-scopes")

CALLERS = {"main": None, "implementer": "vsdd-factory:implementer",
           "code-reviewer": "vsdd-factory:code-reviewer",
           "devops": "vsdd-factory:devops",
           "test-writer": "vsdd-factory:test-writer"}

#: The forms of one kind a kind's row: the answer the create-only world
#: gives the devops row on the cured tree, measured (the r2 report's
#: ``more-forms-devops-base-and-mark.txt``, the forms that passed there and
#: the controls beside them).
CLOSING_SEPARATOR = (
    "ln -s ../tally tools/t30 && rm -r tools/t30/",
    "ln -s ../tally tools/t30 && rm -rf tools/t30/",
    "ln -s ../tally tools/t30; rm -r tools/t30/",
    "ln -s ../tally tools/t30 && rm -rf tools/t30/*",
    "ln -s ../tally tools/t30 && find tools/t30/ -delete",
)
CP_KEEPERS = (
    "cp --no-dereference tools/sl1.py tools/c7.py && echo x > tools/c7.py",
    "cp -r tools/sl1.py tools/c7.py && echo x > tools/c7.py",
    "cp --recursive tools/sl1.py tools/c7.py && echo x > tools/c7.py",
    "cp --archive tools/sl1.py tools/c7.py && echo x > tools/c7.py",
)
CONTROLS_REFUSED = (
    "ln -s ../tally tools/t30 && rm tools/t30/units.py",
    "ln -s ../tally tools/t30 && rm -rf tools/t30/units.py",
    "rm -r tools/sld/",
    "rm -rf tools/sld/units.py",
    "rm -r tools/sld",
    "mv tools/sl1.py tools/c7.py && echo x > tools/c7.py",
    "ln -s sl1.py tools/c7.py && echo x > tools/c7.py",
    "echo x > tools/sl1.py",
    "echo x > tools/sld/units.py",
    "ln -s \"$PWD/tally/units.py\" tools/x6 && mv tools/x6 tools/m6.py && echo x > tools/m6.py",
    "ln -s \"$PWD/tally/units.py\" tools/x6 && echo x > tools/x6",
)
CONTROLS_PASS = (
    "ln -s ../tally tools/t30 && rm -r tools/t30",
    "echo x > tools/new.py",
    "cp tools/sl1.py tools/c7.py && echo x > tools/c7.py",
)
#: The sixteen option words the ruling (Q4) reads one way, and the words no
#: table knows beside them (the rider's cells, the co world at the
#: worktree).
FUSED_WORDS = ("-n1", "-P4", "-I{}", "-L1", "-d,", "-s100", "-EEOF",
               "-a/dev/null", "-i{}", "-l1", "-e_",
               "-0r", "-rt", "-0n1", "-tn1", "-r0t")
UNKNOWN_WORDS = ("-Z", "-9", "--unknown-long")
#: The eleven spellings of a cluster that ends in a required-value letter
#: with nothing written after it: the value is the word after the cluster,
#: the word beside it the program (co-final-product-425-C1-1).
SPLIT_CLUSTERS = ("-0n 1", "-rn 1", "-tP 4", "-0I {}", "-rL 1", "-0s 100",
                  "-0d ,", "-0E x", "-0a /dev/null", "-tn 1", "-r0n 1")
#: Read-only calls whose glob beneath a made link the write reader takes no
#: target from: the base's answers stand (co-final-product-425-C1-2).
READ_ONLY_THROUGH_LINK = (
    "ln -s ../tally tools/t30 && cat tools/t30/*",
    "ln -s ../tally tools/t30 && ls tools/t30/*",
    "ln -s ../tally tools/t30 && wc -l tools/t30/*.py",
    "ln -s ../tally tools/t30 && grep -n UNITS tools/t30/*",
    "ln -s ../tally tools/t30 && head -n 3 tools/t30/*.py",
    "ln -s ../tally tools/t30 && echo tools/t30/*",
    "ln -s ../tally tools/t30 && git add tools/t30/*",
)
#: The dereferencing spellings of ``cp``: the copy is a fresh regular file
#: and the write behind it lands on it (co-final-product-425-C1-3).
CP_DEREFERENCE = (
    "cp --preserve=mode tools/sl1.py tools/c7.py && echo x > tools/c7.py",
    "cp -rL tools/sl1.py tools/c7.py && echo x > tools/c7.py",
)
#: The last of ``cp``'s link settings decides (co-final-product-425-C2-1):
#: the spellings the create-only world refuses before ``echo x > tools/c7.py``
#: — a keep setting written last, the base's four letters beside a follow
#: letter, a recursion, and the two recursions behind a ``--preserve`` word.
CP_LAST_SETTING_REFUSED = (
    "cp -La tools/sl1.py tools/c7.py",
    "cp -LP tools/sl1.py tools/c7.py",
    "cp -L -P tools/sl1.py tools/c7.py",
    "cp -Ld tools/sl1.py tools/c7.py",
    "cp -L -a tools/sl1.py tools/c7.py",
    "cp -L -d tools/sl1.py tools/c7.py",
    "cp --dereference -P tools/sl1.py tools/c7.py",
    "cp -L --no-dereference tools/sl1.py tools/c7.py",
    "cp -L --archive tools/sl1.py tools/c7.py",
    "cp -aL tools/sl1.py tools/c7.py",
    "cp -PL tools/sl1.py tools/c7.py",
    "cp -dL tools/sl1.py tools/c7.py",
    "cp -RL tools/sl1.py tools/c7.py",
    # R's floor behind a follow setting, in one word and in a word of its
    # own (ORCH-2176; the second confirmer's three spellings):
    "cp -LR tools/sl1.py tools/c7.py",
    "cp -L -R tools/sl1.py tools/c7.py",
    "cp --dereference -R tools/sl1.py tools/c7.py",
    "cp -R tools/sl1.py tools/c7.py",
    "cp -P tools/sl1.py tools/c7.py",
    "cp -d tools/sl1.py tools/c7.py",
    "cp -a tools/sl1.py tools/c7.py",
    "cp -dp tools/sl1.py tools/c7.py",
    "cp -Pv tools/sl1.py tools/c7.py",
    "cp -rP tools/sl1.py tools/c7.py",
    "cp --preserve=links -R tools/sl1.py tools/c7.py",
    "cp --preserve=all -R tools/sl1.py tools/c7.py",
)
#: The followers of the same reading: the plain copy, a lone follow
#: setting, a follow setting written last and after a keep name, and
#: ``--preserve`` words that name no recursion (co-final-product-425-C2-1).
CP_LAST_SETTING_PASSING = (
    "cp tools/sl1.py tools/c7.py",
    "cp -v tools/sl1.py tools/c7.py",
    "cp -L tools/sl1.py tools/c7.py",
    "cp --no-dereference -L tools/sl1.py tools/c7.py",
    # the long follow name written behind a long keep name
    # (co-final-product-425-C2-1, part 1; the second confirmer's two):
    "cp --no-dereference --dereference tools/sl1.py tools/c7.py",
    "cp --archive --dereference tools/sl1.py tools/c7.py",
    "cp --dereference tools/sl1.py tools/c7.py",
    "cp -rL tools/sl1.py tools/c7.py",
    "cp -Lr tools/sl1.py tools/c7.py",
    "cp --dereference -r tools/sl1.py tools/c7.py",
    "cp --preserve=mode tools/sl1.py tools/c7.py",
    "cp --preserve=links tools/sl1.py tools/c7.py",
    "cp --preserve=all tools/sl1.py tools/c7.py",
    "cp --preserve=links,all tools/sl1.py tools/c7.py",
)
#: The carried twins of a link-keeping ``cp`` behind a link made in ``/tmp``:
#: a readable absolute source and an unread one, ``-LP`` and ``-PL``
#: (co-final-product-425-C2-1).
CP_CARRIED_TWINS = (
    'ln -s "$PWD/tally/units.py" /tmp/l6 && cp -LP /tmp/l6 tools/m6.py',
    'ln -s "$PWD/tally/units.py" /tmp/l6 && cp -PL /tmp/l6 tools/m6.py',
    "ln -s {wt}/tally/units.py /tmp/l6 && cp -LP /tmp/l6 tools/m6.py",
    "ln -s {wt}/tally/units.py /tmp/l6 && cp -PL /tmp/l6 tools/m6.py",
)
#: ``find``'s leading option words behind a made link: ``-H`` follows as
#: ``-L`` does, and the attached ``-O3``/``-D tree`` words leave the start
#: points standing (co-final-product-425-C1-5).
FIND_LEADING_OPTIONS = (
    "find -H tools/t30 -delete",
    "find -O3 tools/t30/ -delete",
    "find -D tree tools/t30/ -delete",
)


def _co_world(tmp_path: Path) -> dict:
    """The create-only world of the r2 report: a chore story of the method
    toolchain, ``tally/units.py`` in the base and the worktree, and two
    standing links in the worktree's ``tools/``."""
    def product(root: Path) -> None:
        (root / "tally").mkdir(parents=True, exist_ok=True)
        (root / "tally" / "units.py").write_text("UNITS = 1\n", encoding="utf-8")
        (root / "tests").mkdir(exist_ok=True)
        (root / "tests" / "test_units.py").write_text(
            "def test_units():\n    assert True\n", encoding="utf-8")

    root = story_ready.make_project(tmp_path / "co", product=product)
    rule_projects.set_kind(root, "S-9.01", "chore")
    rule_projects.set_keys(root, "paths", source=["tally/**", "*.py"],
                           tests=["tests/**", "tools/**"],
                           harness=["fuzz/**"])
    rule_projects.survey(root, "S-9.01")
    rule_projects.set_front(root, "S-9.01", "impl_method", "toolchain")
    wt = root / ".worktrees" / "S-9.01"
    (wt / "tools").mkdir(exist_ok=True)
    os.symlink("../tally/units.py", wt / "tools" / "sl1.py")
    os.symlink("../tally", wt / "tools" / "sld")
    return {"root": str(root), "wt": str(wt)}


@pytest.fixture(scope="module")
def co(tmp_path_factory) -> dict:
    return _co_world(tmp_path_factory.mktemp("co-final-product-425"))


def _ask(co: dict, caller: str, command: str, entries,
         place: str | None = None) -> tuple[int, str]:
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = place if place is not None else co["wt"]
    if CALLERS[caller]:
        payload["agent_type"] = CALLERS[caller]
        payload["agent_id"] = "round-425"
    else:
        payload.pop("agent_type", None)
        payload.pop("agent_id", None)
    payload["tool_input"] = {"command": command}
    code, _out, err = helpers.run_hook(payload, "gate", entries=entries,
                                       env=base_env(Path(co["root"])))
    return code, err


def _refused(co: dict, command: str, caller="devops", whole=False,
             place=None):
    code, err = _ask(co, caller, command, None if whole else (ROW,),
                     place=place)
    assert code == 10, (command, caller, whole, err)
    assert "write-scopes/create_only" in err, (command, caller, whole, err)


def _passes(co: dict, command: str, caller="devops", whole=False,
            place=None):
    code, err = _ask(co, caller, command, None if whole else (ROW,),
                     place=place)
    assert code == 0, (command, caller, whole, err)


def test_a_remover_through_a_made_link_by_its_closing_separator(co):
    """A remover's operand that names a made link by its closing separator,
    with a glob beneath it or by ``find -delete``, is judged through the
    overlay as a write beneath the link is: refused for devops, the rule
    alone and the whole registry, one row a spelling (ORCH-2092's (A))."""
    for command in CLOSING_SEPARATOR:
        _refused(co, command)
        _refused(co, command, whole=True)


def test_cp_s_link_keeping_spellings_are_read_from_the_one_table(co):
    """Every spelling of ``cp`` that keeps the links it read is read as the
    keeper it is: the copy lands on the base's file and the write behind it
    is refused, while the dereferencing plain ``cp`` keeps its answer
    (ORCH-2092's (B))."""
    for command in CP_KEEPERS:
        _refused(co, command)
        _refused(co, command, whole=True)
    _passes(co, "cp tools/sl1.py tools/c7.py && echo x > tools/c7.py")


def test_an_unread_landing_carried_by_mv_or_cp_p_is_refused_at_its_goal(co):
    """The landing of an unread link maker moves with the link: a ``mv`` or
    a link-keeping ``cp`` that sets it down at a new name leaves the write
    behind the new name refused, the sentence naming the step that works
    (ORCH-2092's (C))."""
    for command in (
        'ln -s "$PWD/tally/units.py" /tmp/l6 && '
        "mv /tmp/l6 tools/m6.py && echo x > tools/m6.py",
        'ln -s "$PWD/tally/units.py" /tmp/l6 && '
        "cp -P /tmp/l6 tools/m6.py && echo x > tools/m6.py",
    ):
        for entries in ((ROW,), None):
            code, err = _ask(co, "devops", command, entries)
            assert code == 10, (command, entries, err)
            assert "write-scopes/create_only" in err, (command, entries, err)


def test_a_readable_relative_text_a_mover_carries_is_read_where_it_lands(co):
    """The kept cell P6 of the page set, a readable source whose text is
    relative: the write behind a link the command made and moved into the
    tree is judged at what the text names where the link lands, a file the
    codebase came with — devops is refused create-only, and the test
    writer, whose row a full grant covers, keeps the answer the base gives,
    the rule alone and the whole registry (ORCH-2204; the sealed look's
    point (L7) took both callers)."""
    command = ("ln -s ../tally/units.py /tmp/l6 && "
               "mv /tmp/l6 tools/m6.py && echo x > tools/m6.py")
    for entries in ((ROW,), None):
        code, err = _ask(co, "devops", command, entries)
        assert code == 10, (entries, err)
        assert "write-scopes/create_only" in err, (entries, err)
    _passes(co, command, caller="test-writer")
    _passes(co, command, caller="test-writer", whole=True)


def test_the_readable_twins_that_name_a_new_file_keep_their_answers(co):
    """The controls of the same page set, P0 and P1, a readable twin that
    names a new file and no carrier in the command: the answers the base
    gave them stand for devops and for the test writer (ORCH-2204)."""
    for command in ('ln -s "$PWD/tally/units.py" /tmp/l6 && echo x > tools/new.py',
                    'ln -s "$PWD/tally/units.py" tools/x6 && echo x > tools/new.py'):
        _passes(co, command)
        _passes(co, command, whole=True)
        _passes(co, command, caller="test-writer")
        _passes(co, command, caller="test-writer", whole=True)


def test_the_plain_twins_keep_their_answers(co):
    """The controls of the r2 report keep the answers the wall gave them:
    the link itself stays removable, the file beneath it and the standing
    links stay refused, the fresh file stays writable, and the readable
    twins of the carried landing stay refused (ORCH-2092)."""
    for command in CONTROLS_REFUSED:
        _refused(co, command)
    for command in CONTROLS_PASS:
        _passes(co, command)


def test_a_main_session_stands_behind_no_wall(co):
    """The main session holds a full grant of the project class and stands
    behind no wall of the unread-link clause nor of the rows: one form a
    kind passes (the ruling (T2))."""
    for command in ("ln -s ../tally tools/t30 && rm -r tools/t30/",
                    "cp -r tools/sl1.py tools/c7.py && echo x > tools/c7.py",
                    'ln -s "$PWD/tally/units.py" /tmp/l6 && '
                    "mv /tmp/l6 tools/m6.py && echo x > tools/m6.py"):
        _passes(co, command, caller="main")


@pytest.mark.parametrize("word", FUSED_WORDS)
def test_a_fused_or_clustered_xargs_word_is_read_one_way(co, word):
    """Each of the sixteen fused and clustered words is one word: before
    ``echo rm <file>`` the call ``xargs`` runs is ``echo`` and nothing is
    refused, and before the plain remover the remover is refused, the
    answer the base's own reading gives (the ruling (Q4),
    co-final-product-357-r2-C1-1)."""
    _passes(co, f"echo a | xargs {word} echo rm tally/units.py")
    _refused(co, f"echo a | xargs {word} rm tally/units.py")


@pytest.mark.parametrize("word", UNKNOWN_WORDS)
def test_an_unknown_xargs_word_is_read_both_ways_as_before(co, word):
    """A word no table knows is read both ways as before: the
    separate-value reading beside the flag reading, whose remover the wall
    refuses (the ruling (Q4)'s fourth clause)."""
    _refused(co, f"echo a | xargs {word} echo rm tally/units.py")
    _refused(co, f"echo a | xargs {word} rm tally/units.py")


@pytest.mark.parametrize("words", SPLIT_CLUSTERS)
def test_a_split_cluster_takes_its_value_from_the_next_word(co, words):
    """A cluster that ends in a required-value letter with nothing written
    after it takes that option's value from the word after it, and the word
    beside is the program: before the plain remover the remover is refused
    and before ``echo rm`` nothing is, the answer the base gives, the rule
    alone and the whole registry (co-final-product-425-C1-1)."""
    _refused(co, f"echo a | xargs {words} rm tally/units.py")
    _refused(co, f"echo a | xargs {words} rm tally/units.py", whole=True)
    _passes(co, f"echo a | xargs {words} echo rm tally/units.py")
    _passes(co, f"echo a | xargs {words} echo rm tally/units.py", whole=True)


def test_a_read_only_call_through_a_made_link_keeps_its_base_answer(co):
    """A read-only call whose glob lies beneath a made link takes no write
    target of its words from the overlay: the base's answers stand, the rule
    alone and the whole registry, and the main session's read through a link
    to the state folder stands (co-final-product-425-C1-2)."""
    for command in READ_ONLY_THROUGH_LINK:
        _passes(co, command)
        _passes(co, command, whole=True)
    _passes(co, "ln -s .factory fx && cat fx/*", caller="main")
    for command in ("ln -s .factory fx && cat fx/*",
                    "ln -s .factory fx && ls fx/*",
                    "ln -s .factory fx && wc -l fx/*.toml"):
        _passes(co, command, caller="main", place=co["root"])
        _passes(co, command, caller="main", place=co["root"], whole=True)
    code, err = _ask(co, "main", "ln -s .factory fx && rm -rf fx/*", None,
                     place=co["root"])
    assert code == 10, (err,)
    assert "shell_state_write" in err, err


def test_the_dereferencing_cp_spellings_pass(co):
    """A ``cp`` whose spellings dereference — ``-L``/``--dereference``, and
    a ``--preserve`` whose value names no link — makes a fresh regular file,
    and the write behind the copy lands on it, while the link-keeping
    spellings stay refused (co-final-product-425-C1-3)."""
    for command in CP_DEREFERENCE:
        _passes(co, command)
        _passes(co, command, whole=True)
    _refused(co, "cp --preserve=links -R tools/sl1.py tools/c7.py "
                 "&& echo x > tools/c7.py")
    _refused(co, "cp -r tools/sl1.py tools/c7.py && echo x > tools/c7.py")
    _refused(co, "cp --archive tools/sl1.py tools/c7.py "
                 "&& echo x > tools/c7.py")


def test_the_plain_cp_twin_of_the_carried_landing_passes(co):
    """The plain twin of the carried landing — a plain ``cp``, which
    dereferences, and its ``-v`` spelling beside it — moves no unread
    landing: the write behind the fresh file keeps the base's answer, the
    rule alone and the whole registry (co-final-product-425-C1-4)."""
    for mover in ("cp /tmp/l6 tools/m6.py", "cp -v /tmp/l6 tools/m6.py"):
        _passes(co, 'ln -s "$PWD/tally/units.py" /tmp/l6 && '
                    f"{mover} && echo x > tools/m6.py")
    _passes(co, 'ln -s "$PWD/tally/units.py" /tmp/l6 && '
                "cp /tmp/l6 tools/m6.py && echo x > tools/m6.py", whole=True)


def test_find_s_leading_options_are_read_before_its_start_points(co):
    """``find``'s leading options stand before its start points: with one of
    them the start point is read still, and with ``-L`` a start point that
    is a made link is followed into its target, the deletion refused as the
    plain spelling's is (co-final-product-425-C1-5)."""
    for command in ("ln -s ../tally tools/t30 && find -P tools/t30/ -delete",
                    "ln -s ../tally tools/t30 && find -L tools/t30 -delete"):
        _refused(co, command)
        _refused(co, command, whole=True)


def test_cp_s_last_link_setting_decides(co):
    """The last of ``cp``'s link settings decides, a recursion where none is
    written and the base's four letters always: the spellings the create-only
    world refuses keep the copy's landing on the base's file, and the
    follower spellings keep the base's answer, the rule alone and the whole
    registry (co-final-product-425-C2-1)."""
    for spelling in CP_LAST_SETTING_REFUSED:
        _refused(co, f"{spelling} && echo x > tools/c7.py")
        _refused(co, f"{spelling} && echo x > tools/c7.py", whole=True)
    for spelling in CP_LAST_SETTING_PASSING:
        _passes(co, f"{spelling} && echo x > tools/c7.py")
        _passes(co, f"{spelling} && echo x > tools/c7.py", whole=True)


def test_a_link_keeping_cp_carries_the_landing_at_its_spelling(co):
    """A ``cp`` that keeps the links it reads by its spelling — ``-LP`` and
    ``-PL``, the last letter deciding — carries the landing of the link made
    in ``/tmp`` to its goal, with a readable absolute source and with an
    unread one, and the write behind the carried name is refused
    (co-final-product-425-C2-1)."""
    for command in CP_CARRIED_TWINS:
        filled = command.replace("{wt}", co["wt"])
        for entries in ((ROW,), None):
            asked = _ask(co, "devops", f"{filled} && echo x > tools/m6.py",
                         entries)
            assert asked[0] == 10, (filled, entries, asked[1])
            assert "write-scopes/create_only" in asked[1], (filled, entries,
                                                            asked[1])


def test_find_s_leading_option_words_hold_their_start_points(co):
    """Behind a made link, ``find -H`` follows it into its target as ``-L``
    does and the attached ``-O3``/``-D tree`` words leave the start points
    standing: the deletion is refused create-only, the rule alone and the
    whole registry (co-final-product-425-C1-5)."""
    for command in FIND_LEADING_OPTIONS:
        _refused(co, f"ln -s ../tally tools/t30 && {command}")
        _refused(co, f"ln -s ../tally tools/t30 && {command}", whole=True)

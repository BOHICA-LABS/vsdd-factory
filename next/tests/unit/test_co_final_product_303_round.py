"""The close-out round co-final-product-303, the write side of the walls'
reader: the reader's new words (``unlink``, ``shred`` — ORCH-856), the
candidate placements of an unplaced segment (ORCH-879), the link a command
makes and writes through (ORCH-954), and the words of the page and the
docstrings the record left (ORCH-1512, ORCH-1514, r7-C2-3, r7-C2-4).

The wall tests run the real hook runner, the whole registry beside the
write-scopes rule alone, for the create-only builder (devops in its story's
worktree) and for the implementer's plain grant. The runner executes
nothing: no command here is ever run.
"""

from __future__ import annotations

import inspect
import os
import re

import pytest

from tests.design import design_path
from tests.hooks import rule_projects
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from vsdd.hooks import registry
from vsdd.hooks.shell import parse
from vsdd.hooks.writes import thread_names, write_targets

STORY = "S-9.01"
DEVOPS = "vsdd-factory:devops"
IMPLEMENTER = "vsdd-factory:implementer"


# --- the reader alone: the words of the floor (r7-C2-3, r7-C2-4) ---------------

# The words are read with each line's leading blanks dropped: a module's
# docstrings keep their shape when the file stands, and the wording alone is
# what the findings pin.


def _flat(text: str) -> str:
    return "\n".join(line.lstrip() for line in text.split("\n"))


def _source_of(fn) -> str:
    return _flat(inspect.getsource(fn))


def test_the_copy_rule_of_thread_names_says_limit_d():
    """The ``thread_names`` docstring writes the copy rule as the page writes
    limit (d): the assigned name's readings' count, the first literal past it
    (r7-C2-3 (1))."""
    doc = _flat(thread_names.__doc__)
    assert ("a value that names one name once keeps every literal of that\n"
            "name, unless the assigned name already holds the readings' count of\n"
            "made literals: then the copy reads the first literal of its one name") in doc


def test_the_copy_rule_of_values_names_the_assigned_name():
    """The ``_values`` docstring says the assigned name, the receiver, not
    the copied name (r7-C2-3 (3))."""
    from vsdd.hooks import writes

    assert ("until\nthe assigned name already holds the readings' count of made literals,"
            "\nwhere the copy reads the first literal of its one name") in _flat(
        writes._values.__doc__)


def test_the_comment_above_the_cut_says_the_past_the_count_cut():
    """The comment above the cut in ``_values`` says that past the count a
    copy's one name is cut to its first literal as well (r7-C2-3 (2))."""
    from vsdd.hooks import writes

    source = _source_of(writes._values)
    assert ("a copy's one name and the\n# name's own growth, every literal they hold — and past the readings'\n"
            "# count a copy's one name is cut to its first literal as well") in source


def test_the_copy_condition_keeps_its_redundant_conjunct_named():
    """The conjunct stands and says it is redundant with the cut (r7-C2-4,
    the report's recommendation kept)."""
    from vsdd.hooks import writes

    source = _source_of(writes._values)
    assert 'if kind == "m" and copy and not first_only:' in source
    assert "redundant with the cut" in source


# --- the page's words (ORCH-1512, ORCH-1514) ------------------------------------


def _page() -> str:
    return design_path("rules/tests-first.md").read_text(encoding="utf-8")


def test_the_union_sentence_names_both_sides():
    """The union's limits name the made literals of both sides, the older
    copy's and the newer one's alike (ORCH-1512)."""
    page = _flat(_page())
    assert ("a union fits the made literals of\nits two sides, an older copy's and a newer one's alike, "
            "to the first thirty-one and the newest") in page
    assert "a union fits an older copy past" not in page


def test_the_limits_list_leaves_the_background_marker():
    """A ``&`` before a newline has left the reader's limits —
    co-final-product-108's parse keeps it as the joiner — and the clause
    that remains speaks of one loss (ORCH-1514)."""
    page = _flat(_page())
    assert "a `&` before a newline" not in page
    assert "a `case` inside a subshell (lost by the\nparse)" in page
    assert "(both lost by the\nparse)" not in page


# --- the create-only wall and the class wall through the real hook --------------
# (the finding ORCH-954; the ORCH-856 create-only row of `unlink`)


@pytest.fixture(scope="module")
def create_only(tmp_path_factory):
    """A chore story whose base holds files of the source and the tests
    class, and whose builder carries the create-only grants of the
    toolchain method."""
    from tests.unit import story_ready

    def product(root):
        tally = root / "tally"
        tally.mkdir(parents=True, exist_ok=True)
        (tally / "units.py").write_text("UNITS = 1\n", encoding="utf-8")
        tests_dir = root / "tests"
        tests_dir.mkdir(exist_ok=True)
        (tests_dir / "test_units.py").write_text(
            "def test_units():\n    assert True\n", encoding="utf-8")

    root = story_ready.make_project(tmp_path_factory.mktemp("cfp303"), product=product)
    rule_projects.set_kind(root, STORY, "chore")
    rule_projects.set_keys(root, "paths", source=["tally/**", "*.py"],
                           tests=["tests/**", "tools/**"], harness=["fuzz/**"])
    surveyed = rule_projects.survey(root, STORY)
    rule_projects.set_front(root, STORY, "impl_method", "toolchain")
    return rule_projects.StoryProject(
        root=root, story=STORY, worktree=root / ".worktrees" / STORY,
        run=surveyed["run_id"], session=story_ready.SESSION)


def _rule_row():
    return next(entry for entry in registry.RULES if entry.id == "write-scopes")


def _judge(create_only, command, agent=DEVOPS):
    """The rule-alone answer of one judged bash call in the story's
    worktree: (exit, codes)."""
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(create_only.worktree)
    payload["agent_type"] = agent
    payload["tool_input"] = {"command": command}
    code, _out, err = helpers.run_hook(payload, "gate", entries=(_rule_row(),),
                                       env=base_env(create_only.root))
    tags = sorted(set(re.findall(r"\b(write-scopes/[a-z_0-9]+)\b", err or "")))
    return code, tags


BASE_FILE_WRITES = (
    ("link_then_redirect",
     "ln -s ../tally/units.py tools/sc2.py && printf 'CHANGED = 1\\n' > tools/sc2.py"),
    ("link_then_tee",
     "ln -s ../tally/units.py tools/sc2.py; printf 'CHANGED = 1\\n' | tee tools/sc2.py"),
    ("link_then_cp",
     "ln -s ../tally/units.py tools/sc2.py; cp tests/test_units.py tools/sc2.py"),
    ("hard_link_then_redirect",
     "ln tally/units.py tools/hl.py && printf 'CHANGED = 1\\n' > tools/hl.py"),
    ("link_to_base_tests_then_redirect",
     "ln -s ../tests/test_units.py tools/sc4.py && printf 'CHANGED = 1\\n' > tools/sc4.py"),
)


@pytest.mark.parametrize("label,command", BASE_FILE_WRITES, ids=[c[0] for c in BASE_FILE_WRITES])
def test_a_link_made_and_written_through_is_judged_at_its_target(create_only, label, command):
    """A link the command makes at a name, written through in the same call,
    is judged at the link's typed target as well (the finding ORCH-954): a
    file the story's base holds answers create_only, as the write through
    the standing link in two calls does."""
    code, tags = _judge(create_only, command)
    assert code == 10, (label, tags)
    assert "write-scopes/create_only" in tags, (label, tags)


def test_unlink_under_the_create_only_wall_is_create_only(create_only):
    """``unlink`` of a base file is read as rm's delete is (ORCH-856, wall
    2): the create-only grant refuses it, the base's file kept."""
    for command in ("unlink tally/units.py", "shred -u tally/units.py", "rm tally/units.py"):
        code, tags = _judge(create_only, command)
        assert code == 10, (command, tags)
        assert "write-scopes/create_only" in tags, (command, tags)


def test_a_link_to_a_new_name_of_the_storys_own_stays_allowed(create_only):
    """A link whose target is no file of the base writes nothing of the
    base: the command is judged as it was (ORCH-954's bound, allow stays)."""
    (create_only.worktree / "tools").mkdir(exist_ok=True)
    code, tags = _judge(create_only, "ln -s nothere.py tools/sc.py && printf x > tools/sc.py")
    assert code == 0, (tags,)
    assert tags == [], tags


def test_the_two_call_form_holds_as_it_stood(create_only):
    """In two calls the wall held before and holds after: the link alone is
    a new name, and the write through the standing link answers
    create_only (ORCH-954's own control; the runner executes nothing, so
    the link the first call would make is planted for the second)."""
    (create_only.worktree / "tools").mkdir(exist_ok=True)
    code, tags = _judge(create_only, "ln -s ../tally/units.py tools/sc-two-call.py")
    assert code == 0, (tags,)
    assert tags == [], tags
    os.symlink("../tally/units.py", create_only.worktree / "tools" / "sc-two-call.py")
    code, tags = _judge(create_only, "printf 'x\\n' > tools/sc-two-call.py")
    assert code == 10, (tags,)
    assert "write-scopes/create_only" in tags, tags


def test_the_class_wall_takes_the_links_target_too(create_only):
    """For a caller with a plain grant the write through the command's own
    link is refused where the standing link's write is (ORCH-954, the class
    wall): the implementer's never-tests row takes the link's target."""
    (create_only.worktree / "tools").mkdir(exist_ok=True)
    code, tags = _judge(create_only,
                        "ln -s ../tests/test_units.py tally/x.py && printf 'CHANGED = 1\\n' > tally/x.py",
                        agent=IMPLEMENTER)
    assert code == 10, (tags,)
    assert "write-scopes/class_not_granted" in tags, tags
    code, tags = _judge(create_only, "printf 'CHANGED = 1\\n' > tests/test_units.py",
                        agent=IMPLEMENTER)
    assert code == 10, (tags,)
    assert "write-scopes/class_not_granted" in tags, tags


# --- the spellings of a link made and written through (ORCH-954, the class) -----
#
# One resolver, not a matched name: the overlay of the links the command makes
# is read by a landing's longest prefix, so every spelling of one place meets
# one entry — the eight commands of the independent check each rewrite the
# base's tally/units.py when the rule alone answers for the plain spelling.

LINK_SPELLINGS = (
    ("dot_slash_landing",
     "ln -s ../tally/units.py ./tools/sc-dot.py && printf 'CHANGED = 1\\n' > tools/sc-dot.py"),
    ("double_slash_landing",
     "ln -s ../tally/units.py tools/sc-slash.py && printf 'CHANGED = 1\\n' > tools//sc-slash.py"),
    ("relative_flag",
     "ln -sr tally/units.py tools/sc-rel.py && printf 'CHANGED = 1\\n' > tools/sc-rel.py"),
    ("directory_destination",
     "ln -s ../tally/units.py tools/ && printf 'CHANGED = 1\\n' > tools/units.py"),
    ("target_directory_option",
     "ln -s -t tools ../tally/units.py && printf 'CHANGED = 1\\n' > tools/units.py"),
    ("beneath_a_directory_link",
     "ln -s ../tally tools/t && printf 'CHANGED = 1\\n' > tools/t/units.py"),
    ("link_made_unplaced",
     "pushd tools >/dev/null && ln -s ../tally/units.py sc2.py && printf 'CHANGED = 1\\n' > sc2.py"),
    ("named_source",
     "T=../tally/units.py; ln -s \"$T\" tools/sc-named.py && printf 'CHANGED = 1\\n' > tools/sc-named.py"),
)


@pytest.mark.parametrize("label,command", LINK_SPELLINGS, ids=[one[0] for one in LINK_SPELLINGS])
def test_every_spelling_of_a_link_made_and_written_through_is_judged(create_only, label, command):
    """Every spelling of the link the command makes and writes through in one
    call is judged at the link's typed target: create_only, the base's
    tally/units.py kept (ORCH-954's residual, cases 1 to 8)."""
    (create_only.worktree / "tools").mkdir(exist_ok=True)
    code, tags = _judge(create_only, command)
    assert code == 10, (label, tags)
    assert "write-scopes/create_only" in tags, (label, tags)


LINK_PROGRAMS = (
    ("hard_copy", "cp -l tally/units.py tools/cl.py && printf 'CHANGED = 1\\n' > tools/cl.py"),
    ("symbolic_copy", "cp -s ../tally/units.py tools/cs.py && printf 'CHANGED = 1\\n' > tools/cs.py"),
    ("link_program", "link tally/units.py tools/lk.py && printf 'CHANGED = 1\\n' > tools/lk.py"),
)


@pytest.mark.parametrize("label,command", LINK_PROGRAMS, ids=[one[0] for one in LINK_PROGRAMS])
def test_every_link_program_is_judged_at_its_target(create_only, label, command):
    """``cp -l``, ``cp -s`` and the ``link`` program each make the link the
    command writes through: judged at the typed target, create_only
    (ORCH-954's residual, case 9 — the readings are held by tests)."""
    (create_only.worktree / "tools").mkdir(exist_ok=True)
    code, tags = _judge(create_only, command)
    assert code == 10, (label, tags)
    assert "write-scopes/create_only" in tags, (label, tags)


def test_a_call_that_acts_on_the_link_itself_answers_as_it_stood(create_only):
    """``rm`` of the link and ``mv`` of the link to a new name touch nothing
    of the base: the overlay adds the link's target for no call that acts on
    the link itself (the residual C1-2 (1)) — both commands answer exit 0."""
    (create_only.worktree / "tools").mkdir(exist_ok=True)
    for command in ("ln -s ../tally/units.py tools/sc-rm.py && rm tools/sc-rm.py",
                    "ln -s ../tally/units.py tools/sc-mv.py && mv tools/sc-mv.py tools/sc-mv2.py"):
        code, tags = _judge(create_only, command)
        assert code == 0, (command, tags)
        assert tags == [], tags


def test_the_storys_own_file_answers_as_rm_answers(create_only):
    """A file the story itself made in the worktree is deleted by ``unlink``
    and ``shred -u`` and overwritten by ``shred``, each with exit 0 and no
    tag, as ``rm`` answers (ORCH-856's residual, the own-file row)."""
    tools = create_only.worktree / "tools"
    tools.mkdir(exist_ok=True)
    (tools / "mine.py").write_text("MINE = 1\n", encoding="utf-8")
    for command in ("rm tools/mine.py", "unlink tools/mine.py",
                    "shred -u tools/mine.py", "shred tools/mine.py"):
        code, tags = _judge(create_only, command)
        assert code == 0, (command, tags)
        assert tags == [], tags


# --- the page's words the fix made true (C1-1) ----------------------------------


def test_the_writers_list_carries_unlink_and_shred():
    """The list of the writes the reader reads names ``unlink`` and
    ``shred``; the parenthesis that said it does not is gone (C1-1 (1))."""
    page = _flat(_page())
    assert "`cp`, `mv`, `rm`, `unlink`, `shred`, `touch`," in page
    assert "are not among the writes this list reads" not in page


def test_the_limits_name_the_unread_move():
    """The reader's limits say a ``cd`` or ``pushd`` to a word the reader
    cannot read whole before a relative target (C1-1 (2)): the literal
    directory the move names is read whole."""
    page = _flat(_page())
    assert ("a `cd` or `pushd` to a word the reader cannot read whole "
            "before a relative target (ORCH-879)") in page
    assert "a `pushd <dir>` before a relative target" not in page


# --- the reader's own record: the annotation of a placed command stays put ------


def test_a_placed_segment_is_read_at_its_one_place(tmp_path):
    """Nothing of the candidate placements touches a segment the parse
    placed: the targets are the placed reading alone (ORCH-879's bound)."""
    root = tmp_path / "proj"
    root.mkdir()
    (root / ".factory").mkdir()
    command = thread_names(parse("cd .factory && echo x >> holdout/HS-001.md", str(root)))
    placed = command.segments[1]
    assert placed.where == str(root / ".factory")
    assert list(write_targets(placed)) == [str(root / ".factory" / "holdout" / "HS-001.md")]
    assert getattr(placed, "placements", ()) == ()


# --- the overlay's own branches: the rows overlay-* of the round's table -------

OVERLAY_BRANCHES = (
    ("unplaced_link_of_its_own_name",
     "pushd tools >/dev/null && ln -s ../tally/units.py un18.py && printf x > un18.py"),
    ("shred_without_the_remove_letter",
     "ln -s ../tally/units.py tools/sh25.py && shred tools/sh25.py"),
    ("rm_beneath_a_directory_link",
     "ln -s ../tally tools/t26 && rm tools/t26/units.py"),
    ("link_made_in_a_subshell",
     "(ln -s ../tally/units.py tools/sub32.py) && echo x > tools/sub32.py"),
    ("link_made_in_a_command_string",
     "sh -c 'ln -s ../tally/units.py tools/shc32.py'; echo x > tools/shc32.py"),
    ("symbolic_long_spelling",
     "ln --symbolic ../tally/units.py tools/ls35.py && echo x > tools/ls35.py"),
    ("symbolic_link_long_spelling_of_cp",
     "cp --symbolic-link ../tally/units.py tools/cs35.py && echo x > tools/cs35.py"),
    ("longest_landing_beneath_a_directory_link",
     "ln -s ../tally tools/t38 && ln -s ../../tally/units.py tools/t38/y.py && echo x > tools/t38/y.py"),
    # the further branches of the overlay (the independent look at the form):
    # the rows overlay-* the round's table gained with them; {wt} is the
    # story's worktree
    ("bundled_symbolic_letter_sf",
     "ln -sf ../tally/units.py tools/sf6.py && echo x > tools/sf6.py"),
    ("bundled_symbolic_letter_fs",
     "ln -fs ../tally/units.py tools/fs6.py && echo x > tools/fs6.py"),
    ("absolute_landing",
     "ln -s ../tally/units.py {wt}/tools/ab8.py && echo x > tools/ab8.py"),
    ("absolute_source",
     "ln -s {wt}/tally/units.py tools/as9.py && echo x > tools/as9.py"),
    ("link_maker_named_by_a_path",
     "/usr/bin/ln -s ../tally/units.py tools/pl10.py && echo x > tools/pl10.py"),
    ("truncate_through_the_link",
     "ln -s ../tally/units.py tools/tr11.py && truncate -s 0 tools/tr11.py"),
    ("dd_through_the_link",
     "ln -s ../tally/units.py tools/dd11.py && dd if=/dev/zero of=tools/dd11.py count=1"),
    ("touch_through_the_link",
     "ln -s ../tally/units.py tools/to37.py && touch tools/to37.py"),
    ("curl_output_through_the_link",
     "ln -s ../tally/units.py tools/cu37.py && curl -s -o tools/cu37.py file:///dev/null"),
    ("wget_output_through_the_link",
     "ln -s ../tally/units.py tools/wg37.py && wget -q -O tools/wg37.py file:///nothing"),
    ("tar_archive_through_the_link",
     "ln -s ../tally/units.py tools/ar37.py && tar -cf tools/ar37.py tests"),
    ("sed_in_place_following_the_link",
     "ln -s ../tally/units.py tools/se37.py && sed -i --follow-symlinks s/1/2/ tools/se37.py"),
    ("shred_with_a_long_option_through_the_link",
     "ln -s ../tally/units.py tools/rs13.py && shred --random-source=/dev/zero tools/rs13.py"),
    ("shred_through_a_link_whose_name_holds_a_u",
     "ln -s ../tally/units.py tools/su40.py && shred tools/su40.py"),
    ("shred_with_a_bundle_without_the_remove_letter",
     "ln -s ../tally/units.py tools/sb41.py && shred -zv tools/sb41.py"),
    ("hard_copy_long_spelling",
     "cp --link tally/units.py tools/cl16.py && echo x > tools/cl16.py"),
    ("symbolic_copy_long_spelling_cut_short",
     "cp --symbolic {wt}/tally/units.py tools/cs18.py && echo x > tools/cs18.py"),
    ("relative_long_spelling",
     "ln -s --relative tally/units.py tools/lr22.py && echo x > tools/lr22.py"),
    ("unplaced_link_not_at_the_last_candidate",
     "pushd tools >/dev/null && pushd /tmp >/dev/null && popd >/dev/null"
     " && ln -s ../tally/units.py un24.py && printf x > un24.py"),
    ("landing_named_with_two_literals_the_written_one_second",
     'N=tools/a25.py; true && N=tools/b25.py; ln -s ../tally/units.py "$N" && echo x > tools/b25.py'),
    ("target_directory_named",
     'D=tools; ln -s -t "$D" ../tally/units.py && echo x > tools/units.py'),
    ("target_directory_with_an_equals_sign",
     "ln -s --target-directory=tools ../tally/units.py && echo x > tools/units.py"),
    ("target_directory_fused",
     "ln -s -ttools ../tally/units.py && echo x > tools/units.py"),
    ("link_behind_the_separator",
     "ln -s -- ../tally/units.py tools/sep33.py && echo x > tools/sep33.py"),
    ("link_the_middle_target_of_a_call",
     "ln -s ../tally/units.py tools/mid45.py && tee tools/n1.py tools/mid45.py tools/n2.py"),
    # the five cases of the last look (the round co-final-product-357's
    # entries; the rows overlay-* beside them in the round's table);
    # patch's -o stands in all four spellings its output word takes
    ("option_behind_the_operands",
     "ln ../tally/units.py tools/po.py -s && echo x > tools/po.py"),
    ("write_two_parts_beneath_a_directory_link",
     "ln -s .. tools/up && echo x > tools/up/tally/units.py"),
    ("patch_o_through_the_link",
     "ln -s ../tally/units.py tools/po2.py && patch -o tools/po2.py tools/u0.py tools/p.diff"),
    ("patch_output_equals_through_the_link",
     "ln -s ../tally/units.py tools/pod.py && patch --output=tools/pod.py tools/u0.py tools/p.diff"),
    ("patch_o_fused_through_the_link",
     "ln -s ../tally/units.py tools/pof.py && patch -otools/pof.py tools/u0.py tools/p.diff"),
    ("patch_output_separate_through_the_link",
     "ln -s ../tally/units.py tools/pol.py && patch --output tools/pol.py tools/u0.py tools/p.diff"),
)


@pytest.mark.parametrize("label,command", OVERLAY_BRANCHES,
                         ids=[one[0] for one in OVERLAY_BRANCHES])
def test_every_branch_of_the_overlay_keeps_its_refusal(create_only, label, command):
    """A link made in an unplaced segment under a name nothing else plants,
    a ``shred`` without its remove letter through the link, an ``rm``
    beneath a directory link, a link made inside a subshell or a command
    string and written behind it, the long spellings of the symbolic flag,
    and a link made beneath a directory link of the same command (judged at
    the longest landing that fits the write: the link's own typed target as
    the command names it) each answer create_only for the create-only builder (ORCH-954).
    So do the further branches of the reading: the symbolic letter in a
    bundle; an absolute landing and an absolute source; a link maker named
    by a path; a write through the command's own link by ``truncate``,
    ``dd``, ``touch``, ``curl -o``, ``wget -O``, ``tar -cf`` and
    ``sed -i --follow-symlinks``; a ``shred`` through it with a long option,
    under a name that holds a ``u`` and with a bundle of letters that holds
    none; ``cp --link`` and ``cp --symbolic``; ``ln --relative``; a link an
    unplaced segment makes where the command no longer stands in the last
    directory it moved to; a landing the command named with two literals,
    the written one the second; ``-t``'s directory named, fused and with an
    equals sign; a link behind ``--``; and a link that is the middle target
    of one call. PLAYED UNDER bash AND zsh IN A STAND-IN FOLDER (``/tmp``
    spelled as a folder of it), each of these commands changes the base's
    tally/units.py — ``rm`` beneath the directory link removes it, ``touch``
    moves its time alone — BUT TWO, which the reader refuses further than
    the commands go: ``cp --symbolic-link`` of a relative source into
    another folder (GNU cp makes no such link: nothing is written) and the
    link beneath a directory link (the inner link lands in tally/ and points
    outside the worktree: the write fails, units.py stands)."""
    (create_only.worktree / "tools").mkdir(exist_ok=True)
    command = command.replace("{wt}", str(create_only.worktree))
    code, tags = _judge(create_only, command)
    assert code == 10, (label, tags)
    assert "write-scopes/create_only" in tags, (label, tags)


# --- shred's flags that take no value (ORCH-856; the row shred-flag-eats-the-operand) ---

SHRED_FLAGS_WITHOUT_A_VALUE = (
    "-f", "--force", "-v", "--verbose", "-x", "--exact", "-z", "--zero",
    "--remove", "--remove=unlink", "-fz",
)


@pytest.mark.parametrize("flag", SHRED_FLAGS_WITHOUT_A_VALUE)
def test_a_shred_flag_that_takes_no_value_eats_no_operand(create_only, flag):
    """Each flag of ``shred`` that takes no value — ``-f``, ``-v``, ``-x``,
    ``-z``, their long spellings, ``--remove`` with and without its way, a
    bundle of two — leaves the file behind it the call's write target: a
    file of the base is refused create_only for the create-only builder
    (ORCH-856). Played under bash and zsh in a stand-in folder each
    overwrites tally/units.py, and ``--remove`` removes it."""
    code, tags = _judge(create_only, f"shred {flag} tally/units.py")
    assert code == 10, (flag, tags)
    assert "write-scopes/create_only" in tags, (flag, tags)


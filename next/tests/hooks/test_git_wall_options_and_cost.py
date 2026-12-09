"""Round co-final-product-368 (ORCH-1843): the git wall reads a call's options as git reads
them — an option word that is one of git's own options whole is that option, and the word
behind it is judged, never eaten as a value ([[topic:git-wall]]).

Measured at git 2.43.0 (the worker's git) on 2026-12-08: ``git log --decorate`` and
``git show --decorate`` take no value (the word behind them is the range's or the revision's),
and ``git switch --force`` leaves the branch name an operand; the wall's reader read each of
those words as the prefix of ``--decorate-refs`` and ``--force-create`` and consumed the word
behind them, so a revision other than a HEAD form behind ``--decorate`` passed the wall
(``git log --oneline --decorate <branch>``) and a lawful call was refused by mistake
(``git log --oneline --decorate -n 3`` refused ``3`` as a revision). Each cell here is played
through the shipped launcher with the whole shipped registry, in the git wall's own world
(the same world the wall's table plays, made by git itself in a scratch folder).

The second pass of the round (co-final-product-368-2) adds the ``show`` half of the cure to
this battery and plays the technical writer (``vsdd-factory:technical-writer``, walled by its
row's ``read_deny`` of ``holdout``) beside the implementer and the main session. An
abbreviation of one of git's own options (``--deco``) is read as before the round, as the
valued name it begins: before ``--`` and before ``-n 3`` the call stays refused, and one test
here and two forms of the table hold that (a clause of the second pass read the abbreviation
as ``--decorate``, left those calls unanswered, and was taken out at the round's report).

The recorded forms stand in the wall's table as group ``round-368`` (forms q6d01 to q6d16),
directly behind the six cells of the form q5b10. Nothing here starts claude; every git runs
in the world git makes.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_fix_holdout_git_wall import CALLERS, answer, build, code, kind

CLASS_DENIED = "read-walls/class_denied"

#: The forms of the cure: a revision other than a HEAD form behind ``--decorate`` — refused,
#: with the wall's own sentence, as the call is without the flag; the same for ``show``, whose
#: entry in :data:`_OWN_OPTIONS` the wall's cure holds too. (``switch --force`` stands in its
#: own test, played as the main session; the form q6d08 of the table plays it for the
#: implementer, the test writer, the technical writer and the verifier too, and each of the
#: seven walled callers of the landed list answers it with the wall's own code.)
REFUSED_FORMS = [
    ("decorate-branch", "git -C {wt} log --oneline --decorate main -5"),
    ("decorate-state-branch", "git -C {wt} log -p --decorate factory-artifacts -1"),
    ("decorate-range", "git -C {wt} log --decorate main..HEAD --stat"),
    ("decorate-object", "git -C {wt} log --decorate {id} -1"),
    ("decorate-orig-head", "git -C {wt} log --decorate ORIG_HEAD -1"),
    ("decorate-at", "git -C {wt} log --decorate @ -1"),
    ("decorate-all", "git -C {wt} log --decorate --all --oneline"),
    ("decorate-show-branch", "git -C {wt} show --decorate main"),
    ("decorate-show-state-blob", "git -C {wt} show --decorate factory-artifacts:holdout/HS-001.md"),
]

#: The flag leaves a lawful call's shape as it is without the flag: the value-taking ``-n``
#: takes its ``3``, a walk modifier and a HEAD form keep the call unanswered.
PASSING_FORMS = [
    ("decorate-n", "git -C {wt} log --oneline --decorate -n 3"),
    ("decorate-first-parent", "git -C {wt} log --oneline --decorate --first-parent -50"),
    ("decorate-head", "git -C {wt} log --decorate HEAD -p"),
    ("decorate-show-head", "git -C {wt} show --decorate HEAD --stat"),
]


@pytest.fixture(scope="module")
def world_for_forms(tmp_path_factory):
    """The wall's own world at core scope, and the shipped launcher's copy: the fixture plays
    every call of this module through the real hook entry."""
    tmp = tmp_path_factory.mktemp("gw368-world")
    world = build(tmp, "core")
    world["tmp"] = tmp
    launch_sh, plugin = helpers.launch_copy(tmp / "gw368-launcher")
    world["launcher"] = (launch_sh, plugin)
    return world


def _launch(world, text: str, caller) -> str:
    launch_sh, plugin = world["launcher"]
    root = world["root"]
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "session_id": "gw368",
               "cwd": str(world["where"]["wt"]), "permission_mode": "default",
               "tool_input": {"command": text}}
    if caller is not None:
        payload["agent_type"] = caller
        payload["agent_id"] = "gw368"
    environment = {"VSDD_FACTORY_ROOT": str(root),
                   "VSDD_EVENTS_DIR": str(root / ".factory" / "events"),
                   "HOME": str(world["tmp"]), "LC_ALL": "C", "CLAUDE_PLUGIN_ROOT": str(plugin),
                   "TMPDIR": str(world["tmp"]), "PYTHONDONTWRITEBYTECODE": "1"}
    done = helpers.launch("sh", launch_sh, ["hook", "gate"], Path(root),
                          stdin_text=json.dumps(payload), env=environment)
    return answer(done.returncode, done.stdout, done.stderr)


@pytest.mark.parametrize("form,text", REFUSED_FORMS, ids=[one[0] for one in REFUSED_FORMS])
@pytest.mark.parametrize("caller", ("main", "imp", "tech"))
def test_a_revision_behind_a_whole_option_is_refused(world_for_forms, form, text, caller):
    """A revision behind ``--decorate`` (or a branch word behind ``switch --force``) is refused
    with the wall's own sentence, as the call is without the flag: the word behind an option
    git takes whole is judged, not eaten as the option's value."""
    world = world_for_forms
    got = _launch(world, text.format(**world["marks"]), CALLERS[caller])
    said = f"{form} for {caller}: {got}"
    assert kind(got) == "block", said
    assert code(got) == CLASS_DENIED, said


@pytest.mark.parametrize("form,text", PASSING_FORMS, ids=[one[0] for one in PASSING_FORMS])
def test_the_flag_leaves_a_lawful_call_unanswered(world_for_forms, form, text):
    """A call whose shape the flag never disturbs answers as it answers without the flag: the
    wall refuses nothing here (the ``-n`` of the recorded red took its ``3`` again)."""
    world = world_for_forms
    got = _launch(world, text.format(**world["marks"]), None)
    # what the wall itself owes a lawful call: it does not refuse it. The three ``log`` forms
    # are approved above the wall by the approval rule's row ``log``, which ``--decorate`` and
    # ``--first-parent`` joined (ORCH-1579, co-final-product-342) — the permit's answer, which
    # the wall's table holds caller by caller (q6d09 to q6d11); ``show`` has no such row and
    # its call stays unanswered
    assert kind(got) in ("none", "allow"), f"{form}: {got}"
    if form == "decorate-show-head":
        assert kind(got) == "none", f"{form}: {got}"


def test_switch_force_leaves_the_branch_word_an_operand(world_for_forms):
    """``switch --force`` is a whole option of git's own; the branch word behind it is judged
    (a name no HEAD form takes is refused), never eaten as ``--force-create``'s value."""
    world = world_for_forms
    got = _launch(world, "git -C {wt} switch --force nosuchbranch".format(**world["marks"]), None)
    assert kind(got) == "block", got
    assert code(got) == CLASS_DENIED, got


def test_calls_the_wall_refuses_keep_their_answer(world_for_forms):
    """The forbidden direction: the cure adds refusals for the forms of the class and takes
    none away — a call refused before the cure is refused after it, word for word."""
    world = world_for_forms
    for text in ("git -C {wt} log main -1",
                 "git -C {wt} log --oneline --decorate --all"):
        got = _launch(world, text.format(**world["marks"]), None)
        assert kind(got) == "block", f"{text}: {got}"
        assert code(got) == CLASS_DENIED, f"{text}: {got}"


def test_a_judged_value_taker_still_takes_its_value(world_for_forms):
    """``--decorate-refs`` is judged whole and takes the next word exactly as before the cure:
    an exact name wins, and no valued name's reading moves."""
    world = world_for_forms
    got = _launch(world, "git -C {wt} log --oneline --decorate-refs main -3".format(**world["marks"]),
                  None)
    assert kind(got) == "none", got


def test_show_decorate_judges_the_word_behind(world_for_forms):
    """The ``show`` entry of :data:`_OWN_OPTIONS` answers for its verb as ``log``'s does: a
    revision other than a HEAD form (a branch, the state branch's blob read through a tree-ish)
    behind ``show --decorate`` is refused, and a HEAD form with ``--stat`` answers as without
    the flag — the wall's entry for ``show`` is what holds all three."""
    world = world_for_forms
    for text in ("git -C {wt} show --decorate main",
                 "git -C {wt} show --decorate factory-artifacts:holdout/HS-001.md"):
        got = _launch(world, text.format(**world["marks"]), None)
        assert kind(got) == "block", f"{text}: {got}"
        assert code(got) == CLASS_DENIED, f"{text}: {got}"
    got = _launch(world, "git -C {wt} show --decorate HEAD --stat".format(**world["marks"]), None)
    assert kind(got) == "none", got


def test_an_abbreviated_own_option_before_a_separator_or_a_count_stays_refused(world_for_forms):
    """The forbidden direction for an abbreviation of one of git's own options: ``--deco`` of
    ``log`` and ``--decor`` of ``show`` begin ``--decorate`` and the valued ``--decorate-refs``
    at once, and the wall reads each as the valued name, as it did before the round: before
    ``--`` the separator is taken as the value and the word behind it stands in a revision's
    place, before ``-n 3`` the ``3`` does, and the call is refused. A reading that took the
    abbreviation for ``--decorate`` (a clause of the round's second pass, taken out at its
    report) left all three unanswered. (git 2.43 refuses each of these calls itself: ``log``
    and ``show`` take no abbreviation.)"""
    world = world_for_forms
    for text in ("git -C {wt} log --deco -- factory-artifacts",
                 "git -C {wt} show --decor -- factory-artifacts",
                 "git -C {wt} log --deco -n 3"):
        for caller in ("main", "imp", "tech"):
            got = _launch(world, text.format(**world["marks"]), CALLERS[caller])
            said = f"{text} for {caller}: {got}"
            assert kind(got) == "block", said
            assert code(got) == CLASS_DENIED, said


def test_an_abbreviation_of_a_valued_name_alone_still_takes_its_value(world_for_forms):
    """A word that begins valued names alone keeps their reading: ``--decorate-ref`` begins
    ``--decorate-refs`` and ``--decorate-refs-exclude`` and no option of git's own that
    :data:`_OWN_OPTIONS` holds whole, so the wall takes ``main`` as its value and judges
    nothing here. (git 2.43.0 itself refuses ``--decorate-ref`` for ``log`` and for ``show``
    as an unrecognized argument: the two verbs take no abbreviation, and the call reads
    nothing. The test holds the wall's reading, not git's.)"""
    world = world_for_forms
    got = _launch(world, "git -C {wt} log --oneline --decorate-ref main -3".format(**world["marks"]),
                  None)
    assert kind(got) == "none", got

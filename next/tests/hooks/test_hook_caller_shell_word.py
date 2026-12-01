"""The generated acceptance of the widened caller grammar
(widen-prelude-r5-C1-1): the word the prelude's ``shellWord`` makes of a
directory name is one argument of the published pattern, the hook's shell
reader gives the name back whole, and through the real hook entry the
clerk's ``vsdd -C <that word> status --json`` in a project at that path is
allowed and marked under that project — and, one-sided, every text the old
pattern refused that is no such joined-run form is refused still.

The rule of ``shellWord`` (workflow-lib/prelude.js, pinned to three hand rows
of its own test below): a word whose every character is in ``A-Za-z0-9._/-``
stands bare; otherwise it is wrapped in single quotes with each `'` spelled
`'\\''` — single-quoted runs joined by an escaped quote, the one form the
widened grammar gained (a directory holding an apostrophe), and nothing
else of the shell: no double quotes, no backslash elsewhere, no control
character inside quotes.
"""

from __future__ import annotations

import json
import random
import re

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_caller import _checker_joined_ends
from tests.hooks.test_runner import base_env, bash_call
from vsdd.hooks import caller
from vsdd.hooks.shell import parse


def shell_word(name: str) -> str:
    """The prelude's ``shellWord``, computed by the same rule."""
    if re.fullmatch(r"[A-Za-z0-9._/-]*", name):
        return name
    return "'" + name.replace("'", "'\\''") + "'"


HAND_ROWS = (
    # (name, word): three hand rows of the prelude's own test
    # (tests/workflows/universal.test.mjs), plus the finding's own project.
    ("/plain/dir", "/plain/dir"),
    ("/a b/caféproj", "'/a b/caféproj'"),
    ("/it's here", "'/it'\\''s here'"),
    ("Bob's é x", "'Bob'\\''s é x'"),
)


@pytest.mark.parametrize("name,word", HAND_ROWS, ids=["plain", "accented-space", "escaped", "finding"])
def test_shell_word_hand_rows(name, word):
    assert shell_word(name) == word


# --- the drawn triple: pattern, reader, real hook entry ------------------------

_DRAW_ALPHABET = [
    ("abcdefghijlmnopqrstuvwxyz", 3),
    ("ABCDEFGHIJKLMNOPQRSTUVWXYZ", 1),
    ("0123456789", 1),
    ("éàüçßîô", 1),
    (" ", 2),
    ("'", 8),
    ("._-+,@%=", 2),
]

_FIXED_NAMES = (
    "plain dir with space",
    "Bob's é x",  # an apostrophe and an accented letter
    "ab''cd",  # two apostrophes in a row
    "'lead",  # an apostrophe at the start
    "café proj",
    "plain",
)


def _drawn_names(count: int, seed: int):
    rng = random.Random(seed)
    names = []
    # characters, not whole alphabets (widen-prelude-r5-C1-1, second round):
    # a name is a character sequence, so a drawn name can hold one apostrophe
    # without holding the whole alphabet it came from
    population = [ch for alphabet, weight in _DRAW_ALPHABET for ch in alphabet * weight]
    while len(names) < count:
        name = "".join(rng.choice(population) for _ in range(rng.randint(1, 14)))
        if name in (".", ".."):
            continue
        names.append(name)
    return names


@pytest.mark.parametrize("name", _drawn_names(40, 20261130), ids=lambda n: f"n:{n!r}"[:60])
def test_drawn_name_word_reader_and_grammar(name):
    word = shell_word(name)
    # one argument of the published pattern:
    assert re.fullmatch(caller.ARGUMENT_PATTERN, word), (name, word)
    # and of the whole grammar, one vsdd call:
    command = parse(f"vsdd -C {word} status --json", "/base")
    assert caller.is_vsdd_call(command), (name, word)
    segment = command.segments[0]
    # the hook's shell reader gives the name back, whole:
    assert segment.args == ("-C", name, "status", "--json"), (name, word)
    assert not segment.opaque
    assert segment.where == f"/base/{name}" if not name.startswith("/") else segment.where


@pytest.mark.parametrize("name", _drawn_names(10, 4127), ids=lambda n: f"h:{n!r}"[:60])
def test_drawn_name_through_the_hook_entry(name, tmp_path):
    project = helpers.make_project(tmp_path / name)
    word = shell_word(str(project))
    payload = bash_call(project, f"vsdd -C {word} status --json")
    payload["agent_id"] = "agent-w"
    payload["agent_type"] = "vsdd-factory:clerk"
    code, out, err = helpers.run_hook(payload, "gate", env=base_env(project))
    assert code == 0, (name, err)
    markers = helpers.root_markers(project)
    assert len(markers) == 1, (name, err)  # marked under that project
    marker = json.loads(markers[0].read_text())
    assert marker["cwd"] == str(project)


@pytest.mark.parametrize("name", _FIXED_NAMES, ids=lambda n: f"f:{n!r}"[:60])
def test_fixed_edge_names_through_the_hook_entry(name, tmp_path):
    test_drawn_name_through_the_hook_entry(name, tmp_path)


# --- the one-sided differential: the closed surface stays closed ---------------

#: The grammar as it stood before the widening: one single-quoted run.
_OLD_QUOTED = r"'[^'\x00-\x1f\x7f]*'"
_OLD_ARGUMENT = rf"(?:(?:(?!=)[{caller._SAFE}]*=)?{_OLD_QUOTED}|(?!=)[{caller._SAFE}]+)"

#: The differential draws from the safe characters too, and besides them the
#: backslash, the double quote and the joiners — the surface the old grammar
#: kept shut, which the widening must keep shut except for the one form it
#: was ruled to gain.
_DIFFERENTIAL_ALPHABET = [
    ("abcdefghijklmnoprstuvwxyz0123456789", 4),
    ("éàü", 1),
    (" ", 2),
    ("'", 3),
    ("\\", 2),
    ('"', 1),
    ("$;|&`(){}", 2),
    ("\t", 2),
]


def _joined_whole(text: str) -> bool:
    """Whether the checker parses the whole text as one joined-run form: the
    checker's ends are every parse's end, prefixes included, so the whole
    form is theirs whose last end is the text's end."""
    ends = _checker_joined_ends(text, 0)
    return bool(ends) and ends[-1] == len(text)


def _edits(word: str, rng: random.Random, population: list[str]) -> list[str]:
    """One-character edits of one ``shellWord`` word, the delta's near misses
    (widen-prelude-r5-C1-1, second round): the word itself, then one edit of
    each kind. Three edits are drawn at a random index over the differential
    alphabet; three sit at the structure a near miss has to strike — the last
    character (a join left with no run after it, or its run left unclosed),
    the first join's escaped quote (another character escaped there), and, on
    a joined word, a tab inside a later run (a control character the first
    run's class refuses and a later run's must refuse too)."""
    out = [word]
    at = rng.randrange(len(word) + 1)
    out.append(word[:at] + rng.choice(population) + word[at:])  # insert
    at = rng.randrange(len(word))
    out.append(word[:at] + word[at + 1:])  # delete
    at = rng.randrange(len(word))
    out.append(word[:at] + rng.choice(population) + word[at + 1:])  # replace
    if len(word) > 1:
        out.append(word[:-1])  # the last character gone
    join = word.find("\\'")
    if join != -1:
        escaped = rng.choice([ch for ch in population if ch != "'"])
        out.append(word[:join + 1] + escaped + word[join + 2:])
        run = _checker_joined_ends(word, 0)
        if len(run) > 1 and run[-1] - (join + 2) > 0:
            at = rng.randrange(join + 2, run[-1])
            out.append(word[:at] + "\t" + word[at:])  # a control in a later run
    return [text for text in out if text]


def _drawn_texts(count: int, seed: int):
    rng = random.Random(seed)
    population = [ch for alphabet, weight in _DIFFERENTIAL_ALPHABET for ch in alphabet * weight]
    words = [shell_word(name) for name in _drawn_names((count // 6) + 1, seed)]
    texts: list[str] = []
    while len(texts) < count:
        texts.extend(_edits(rng.choice(words), rng, population))
    return texts[:count]


#: The four over-widenings the differential must catch, stated over the
#: runner it guards: each is ``caller._QUOTED`` — tied to the published
#: constant below — with one part of the join loosened, and each must take
#: some drawn text the real pattern refuses.
_RUN = r"[^'\x00-\x1f\x7f]*"
assert rf"'{_RUN}'(?:\\''{_RUN}')*" == caller._QUOTED
_OVER_WIDENINGS = {
    # an escaped character of any kind between two runs, not only the quote:
    "any escaped character between runs": rf"'{_RUN}'(?:\\.'{_RUN}')*",
    # a join with no run after it: the run made optional
    "a join with no run after it": rf"'{_RUN}'(?:\\''(?:{_RUN}')?)*",
    # an optional backslash: two adjacent runs join without one
    "an optional backslash": rf"'{_RUN}'(?:\\?''{_RUN}')*",
    # a control character admitted in a later run
    "a control character in a later run": rf"'{_RUN}'(?:\\''[^']*')*",
}


@pytest.mark.parametrize("text", _drawn_texts(600, 20261130), ids=lambda t: f"d:{t!r}"[:60])
def test_old_refused_that_is_no_joined_form_stays_refused(text):
    old = re.fullmatch(_OLD_ARGUMENT, text) is not None
    new = re.fullmatch(caller.ARGUMENT_PATTERN, text) is not None
    if old:
        assert new, text  # nothing the old pattern accepted got refused
    if new and not old:
        # the whole delta is the one form the ruling gained: single-quoted
        # runs joined by an escaped quote, nothing else of the shell
        assert _joined_whole(text), text
    if not new and not old:
        assert not _joined_whole(text), text


def test_the_draw_measures_the_delta_and_its_near_misses():
    """The generated differential above measures (widen-prelude-r5-C1-1,
    second round): the drawn texts hold at least twenty the new pattern
    accepts and the old refuses — the delta, the joined form itself — at
    least twenty refused texts that hold a backslash — the closed surface
    that stays shut — and, for each of the four over-widenings, a text that
    over-widening takes and the differential's checker does not, so the
    differential goes red under it."""
    texts = _drawn_texts(600, 20261130)
    decisions = [
        (
            re.fullmatch(_OLD_ARGUMENT, text) is not None,
            re.fullmatch(caller.ARGUMENT_PATTERN, text) is not None,
            _joined_whole(text),
            text,
        )
        for text in texts
    ]
    delta = [text for old, new, _, text in decisions if new and not old]
    assert len(delta) >= 20, len(delta)
    refused = [text for _, new, _, text in decisions if "\\" in text and not new]
    assert len(refused) >= 20, len(refused)
    for rule, pattern in _OVER_WIDENINGS.items():
        caught = [
            text
            for old, _, whole, text in decisions
            if re.fullmatch(pattern, text) and not old and not whole
        ]
        assert caught, (rule, [text for old, new, _, text in decisions
                               if re.fullmatch(pattern, text) and not new][:5])


# --- init and survey refuse a project path holding a control character -------


def test_init_refuses_a_control_character_in_the_path(tmp_path):
    """``vsdd init`` refuses a project path holding a control character, with
    a message naming it: no run opens that cannot close
    (widen-prelude-r5-C1-1). The guard is ``_run``'s first statement, so the
    refusal stands before anything else is examined."""
    from vsdd.state import cmd_init
    from vsdd.cli.dispatch import Refuse

    project = tmp_path / "ba\td"  # a tab is U+0009
    project.mkdir()
    inv = type("Inv", (), {"start": project})()
    with pytest.raises(Refuse) as raised:
        cmd_init._run(inv, None)
    message = str(raised.value)
    assert "U+0009" in message, message
    assert ascii("\t") in message


def test_survey_refuses_a_control_character_in_the_path(tmp_path):
    """The survey refuses one too — a run opens at the survey, relayed
    without ``-C``, so the same wall holds at its door
    (widen-prelude-r5-C1-1)."""
    from vsdd.state import survey
    from vsdd.cli.dispatch import Refuse

    base = tmp_path / "a\nb"  # a newline is U+000A
    (base / ".factory").mkdir(parents=True)
    (base / ".factory" / "factory.toml").write_text("schema = 1\n", encoding="utf-8")
    inv = type("Inv", (), {"root": base})()
    with pytest.raises(Refuse) as raised:
        survey.run_survey(inv, None)
    message = str(raised.value)
    assert "U+000A" in message, message
    assert ascii("\n") in message

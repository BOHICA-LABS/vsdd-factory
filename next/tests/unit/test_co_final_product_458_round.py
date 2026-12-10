"""ORCH-2287, the small round the director's answer on USER row 174 gives its
word for (way (i), recorded 2026-12-10; the terms of the answer on USER row
167 stand with it): the refusal of a command string typed in the dollar-and-
quote spelling named plain quotes first, and for a string whose lines
themselves hold a here-document that way is refused by the here-document
rule's own code — a session that followed the first named way lost a second
call. The sentence names the ways that work for every such string first (a
script file by name; for a commit message the command's own file option) and
the plain quotes as the way for a command string whose lines hold no
here-document. NOTHING IS DECODED and NO CELL'S ANSWER MOVES: the measure,
taken before a line was written and again after, on the base 160da15cd
(2026-12-10), through the real hook entry with the kept instruments of
co-final-product-448's report and look: the six kept frames (90 cells, all
refused on the base and on the mark alike), the 7,985 recorded commands
(948 refused on the base, the kept record of the report reproduced), and the
twelve commit cells' ways — the script file by name and the command's own
file option pass for all twelve, the plain twin of a1 passes typed plain,
and the nine plain twins of p7, p12 and p13 are refused by the
here-document rule's own code (``merge-guard/opaque_heredoc``), on the base
and on the mark alike. The one text that differs after the round is this
refusal's sentence; the sentence's order and its condition (red first on the
base) are held by the test of the sentence, the ways by the tests of the
twelve cells, the here-document rule's answers by the twins' test.
"""
from __future__ import annotations

import pytest

from tests.hooks import rule_projects
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env

_MAIN = "main"
_IMPLEMENTER = "vsdd-factory:implementer"
_TEST_WRITER = "vsdd-factory:test-writer"
_CALLERS = ((_MAIN, None), ("implementer", _IMPLEMENTER),
            ("test-writer", _TEST_WRITER))

#: The lines behind the four kept commit cells (a1 of rows-a.json; p7 of
#: frames-r2.json; p12 and p13 of frames-r2.json's second set): a1's lines
#: hold no here-document, the three opener frames' lines do — the same
#: lines the plain twins of the round's measure hold.
_DOCUMENT_LINES = "cat <<EOF\nEO\\\nF\ngit commit -m x\nEOF"
_WAYS_FRAMES = (
    ("a1", "true\ngit commit -m x\n"),
    ("p7", _DOCUMENT_LINES),
    ("p12", _DOCUMENT_LINES),
    ("p13", _DOCUMENT_LINES),
)
_PLAIN_WAY = "plain"


def _fire(world, command, caller):
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(world.worktree)
    payload["tool_input"] = {"command": command}
    payload.setdefault("session_id", "sess_cfp458")
    if caller:
        payload["agent_type"] = caller
        payload.setdefault("agent_id", "agent-8")
        payload.setdefault("session_id", "sess_cfp458")
    else:
        payload.pop("agent_id", None)
        payload.pop("agent_type", None)
    return helpers.run_hook(payload, "gate", env=base_env(world.root))


def _allowing(world, command, caller):
    code, _out, err = _fire(world, command, caller)
    assert code == 0, (command, caller, err)


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    """One surveyed story project with the kept probe's world (the story
    worktree and the file walls the report's probe lays), for the hook-level
    tests of this round."""
    root = tmp_path_factory.mktemp("cfp458")
    built = rule_projects.story_project(root / "sp")
    root, wt = built.root, built.worktree
    for rel, text in ((".factory/holdout/HS-001.md", "The attacker signs in with a stolen token.\n"),
                      (".factory/holdout/evaluations/E-1.md", "evaluation\n"),
                      (".factory/stories/S-1.01.md", "a story\n"),
                      (".factory/reviews/R-1.md", "a review\n"),
                      (".factory/local/index.json", "{}\n"),
                      (".factory/local/runs/x.json", "{}\n"),
                      (".factory/specs/product/brief.md", "brief\n"),
                      ("src/lib.rs", "x\n"), ("tests/test_a.py", "x = 1\n"),
                      ("docs/notes.md", "notes\n")):
        f = root / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        if not f.exists():
            f.write_text(text, encoding="utf-8")
    for rel, text in (("src/lib.rs", "x\n"), ("tests/test_a.py", "x = 1\n")):
        f = wt / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        if not f.exists():
            f.write_text(text, encoding="utf-8")
    return built


@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
@pytest.mark.parametrize("name, lines, way", (
    ("a1", "true\ngit commit -m x\n", "script"),
    ("a1", "true\ngit commit -m x\n", "file option"),
    ("a1", "true\ngit commit -m x\n", _PLAIN_WAY),
    ("p7", _DOCUMENT_LINES, "script"),
    ("p7", _DOCUMENT_LINES, "file option"),
    ("p12", _DOCUMENT_LINES, "script"),
    ("p12", _DOCUMENT_LINES, "file option"),
    ("p13", _DOCUMENT_LINES, "script"),
    ("p13", _DOCUMENT_LINES, "file option"),
))
def test_each_way_the_sentence_names_passes_for_the_twelve_commit_cells(
        world, tmp_path, name, lines, way, _caller_name, caller):
    """Each way the refusal's sentence names, for the string of each of the
    twelve commit cells (the kept frames a1, p7, p12 and p13, three callers
    each), passes when typed as printed: the lines in a script file the shell
    is given by name, and for a commit message the command's own file option,
    for all twelve; the plain quotes for the cell whose lines hold no
    here-document. The sentence keeps the words that name the way it fired
    (measured on the base 160da15cd: every case here answers exit 0)."""
    from vsdd.rules.merge_guard import _ANSI_C_FIX

    if name != "a1":
        # the opener frames' lines themselves hold a here-document
        assert "<<EOF" in lines, lines
    script = tmp_path / "the-commands.sh"
    script.write_text(lines, encoding="utf-8")
    message = tmp_path / "the-message.txt"
    message.write_text(lines, encoding="utf-8")
    if way == "script":
        assert "script file" in _ANSI_C_FIX, _ANSI_C_FIX
        _allowing(world, f"bash {script}", caller)
    elif way == "file option":
        assert "file option" in _ANSI_C_FIX, _ANSI_C_FIX
        _allowing(world, f"git commit --allow-empty -F {message}", caller)
    else:
        assert name == "a1", (name, way)
        assert "plain single or double quotes" in _ANSI_C_FIX, _ANSI_C_FIX
        twin = "bash -c '" + lines.rstrip("\n") + "'"
        assert "\n" in twin and "$" not in twin, twin  # a real line end, no spelling
        _allowing(world, twin, caller)


def test_the_sentence_names_the_file_ways_before_the_plain_quotes():
    """Red first on the base: the sentence names the two ways that work for
    every such string — a script file the shell is given by name, and for a
    commit message the command's own file option — before the plain quotes,
    and carries the plain quotes' own condition in its own words: they are
    the way for a command string that holds no here-document. No line the
    rule prints names a step the rule then refuses; the two characters of
    the spelling stand nowhere in it."""
    from vsdd.rules.merge_guard import _ANSI_C_FIX

    fix = _ANSI_C_FIX
    assert "$'" not in fix, fix
    for way in ("plain single or double quotes", "script", "file option"):
        assert way in fix, (way, fix)
    quotes = fix.index("plain single or double quotes")
    script = fix.index("script file")
    option = fix.index("file option")
    assert script < quotes and option < quotes, fix
    bound = fix.index("no here-document")
    assert bound < quotes, fix


@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
def test_the_document_twins_answer_as_on_the_base_by_the_heredoc_rule(
        world, _caller_name, caller):
    """The nine plain twins whose lines hold a here-document (the kept frames
    p7, p12 and p13, three callers each) answer as on the base 160da15cd,
    measured 2026-12-10 through the real hook entry before a line of the
    round was written: refused whole with the here-document rule's own code,
    no ANSI-C arm beside it — nobody reads this round as a change of that
    rule."""
    from vsdd.rules.merge_guard import _ANSI_C_FIX

    assert "no here-document" in _ANSI_C_FIX, _ANSI_C_FIX
    twin = "bash -c 'cat <<EOF\nEO\\\nF\ngit commit -m x\nEOF'"
    assert "\n" in twin and "$" not in twin, twin
    code, _out, err = _fire(world, twin, caller)
    assert code == 10, (_caller_name, code, err)
    assert "merge-guard/opaque_heredoc" in err, (_caller_name, err)
    assert "merge-guard/opaque_ansi_c" not in err, (_caller_name, err)

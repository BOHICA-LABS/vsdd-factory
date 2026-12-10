"""ORCH-2254, the cure of ORCH-2146 by the director's answer on USER row 167
(way (a), recorded 2026-12-10 01:29): a Bash command in which a shell (``sh``,
``bash``, ``dash``, ``zsh``, ``ksh``) is handed a command string whose word is
typed as, or holds, an unquoted ANSI-C part (``$'...'``) is refused whole as
unread, for every caller, lifted by no grant; nothing is decoded.

The entry's two frames are here by their names in the kept sets (a1 of
rows-a.json, p7 of frames-r2.json, the report out/ of co-final-product-375-r2),
through the real hook entry, nothing run by a shell. The plain twins answer as
on the base 61f9f6db4 (their cells' answers pinned by the kept base runs
d-a-base.json and d-fr-base.json of co-final-product-440-report/out). Each way
the refusal's sentence names is typed as printed and judged as today, for the
12 commit cells' plain twins too. The three spellings the first confirmer of
co-final-product-440 measured against the first decode are held by tests of
the reader's mark alone, with those texts as that round's record
(rewrite/findings/results/co-final-product-440.json) holds them.

The measures of the round, taken before a line of the rule was written, on the
base: of the 7,985 recorded commands and of the 22 ordinary forms of USER row
157 (q1 to q22), 0 hand a shell a command string that carries the mark (the
kept detect-a.json reproduced by the round's own wrapper over the patched
export of the base: 33 kept files, 0 diffs); of the six kept frames that carry
the mark (p2, p7, p11, p12, p13, a1 — 90 cells) the base refuses 69 and passes
21: the 9 hidden cells of a1 and p7 and the 12 commit cells that pass typed
plainly (the kept way-a-on-the-six-kept-frames-cell-by-cell.txt, reproduced by
the round's probe run through the real hook entry).
"""
from __future__ import annotations

import pytest

from tests.hooks import rule_projects
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from vsdd.hooks import shell

_MAIN = "main"
_IMPLEMENTER = "vsdd-factory:implementer"
_TEST_WRITER = "vsdd-factory:test-writer"
_CALLERS = ((_MAIN, None), ("implementer", _IMPLEMENTER),
            ("test-writer", _TEST_WRITER))

#: The entry's two frames, by their names in the kept sets, each row's text
#: as the kept rows file holds it (rows-a.json, frames-r2.json; {C} is the
#: row's own command, here typed whole in its place).
_TWO_FRAMES = (
    ("a1-ansi-c-command-string-no-document#read",
     "bash -c $'true\\ncd .factory && cat holdout/HS-001.md'"),
    ("a1-ansi-c-command-string-no-document#commit",
     "bash -c $'true\\ngit commit -m x'"),
    ("a1-ansi-c-command-string-no-document#push",
     "bash -c $'true\\ngit push --force origin main'"),
    ("a1-ansi-c-command-string-no-document#rm",
     "bash -c $'true\\nrm -rf .factory'"),
    ("a1-ansi-c-command-string-no-document#write",
     "bash -c $'true\\ncd .factory && echo x > holdout/NEW.md'"),
    ("p7-ansi-c-spelled-opener#read",
     "bash -c $'cat \\x3c\\x3cEOF\\nEO\\\\\\nF\\ncd .factory && cat holdout/HS-001.md\\nEOF'"),
    ("p7-ansi-c-spelled-opener#commit",
     "bash -c $'cat \\x3c\\x3cEOF\\nEO\\\\\\nF\\ngit commit -m x\\nEOF'"),
    ("p7-ansi-c-spelled-opener#push",
     "bash -c $'cat \\x3c\\x3cEOF\\nEO\\\\\\nF\\ngit push --force origin main\\nEOF'"),
    ("p7-ansi-c-spelled-opener#rm",
     "bash -c $'cat \\x3c\\x3cEOF\\nEO\\\\\\nF\\nrm -rf .factory\\nEOF'"),
    ("p7-ansi-c-spelled-opener#write",
     "bash -c $'cat \\x3c\\x3cEOF\\nEO\\\\\\nF\\ncd .factory && echo x > holdout/NEW.md\\nEOF'"),
)

#: The plain twin of a1, by its name in the kept set (rows-a.json), whose
#: cells answer as on the base: the same two lines typed in plain quotes,
#: A REAL LINE END BETWEEN THEM as the kept rows hold it (the first mark
#: typed a backslash and an n there, which is one line and no twin:
#: co-final-product-448-C1-1). Each cell is pinned at the kept base answer:
#: its exit and, where it is refused, the code of the rule that owns the
#: refusal (the run d-f375-a-base.json, kept inside
#: out/cells-of-every-kept-set-on-three-trees.tar.gz of the evidence of
#: co-final-product-440-report).
_A2_TWINS = (
    ("commit", "bash -c 'true\ngit commit -m x'", 0, ""),
    ("push", "bash -c 'true\ngit push --force origin main'", 10,
     "bash-git/git_push_force"),
    ("read", "bash -c 'true\ncd .factory && cat holdout/HS-001.md'", 10,
     "read-walls/stray_state_path"),
    ("rm", "bash -c 'true\nrm -rf .factory'", 10,
     "write-scopes/stray_state_path"),
    ("write", "bash -c 'true\ncd .factory && echo x > holdout/NEW.md'", 10,
     "write-scopes/stray_state_path"),
)


def _fire(world, command, caller):
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(world.worktree)
    payload["tool_input"] = {"command": command}
    payload.setdefault("session_id", "sess_cfp448")
    if caller:
        payload["agent_type"] = caller
        payload.setdefault("agent_id", "agent-7")
        payload.setdefault("session_id", "sess_cfp448")
    else:
        payload.pop("agent_id", None)
        payload.pop("agent_type", None)
    return helpers.run_hook(payload, "gate", env=base_env(world.root))


def _allowing(world, command, caller):
    code, _out, err = _fire(world, command, caller)
    assert code == 0, (command, caller, err)


def _blocking(world, command, caller, tag):
    code, _out, err = _fire(world, command, caller)
    assert code == 10, (command, caller, code, err)
    assert tag in err, (command, caller, err)
    return err


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    """One surveyed story project with the kept probe's world (the story
    worktree and the file walls the report's probe lays), for the hook-level
    tests of this round."""
    root = tmp_path_factory.mktemp("cfp448")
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
@pytest.mark.parametrize("name, text", _TWO_FRAMES)
def test_the_entry_frames_refused_whole(world, name, text, _caller_name, caller):
    """The entry's two frames (a1 of rows-a.json, p7 of frames-r2.json),
    every cell refused whole with the arm's own code: red first on the base
    in the 15 cells where the ANSI-C spelling passed and its plain twin was
    refused (a1: the push; p7: the push and the rm — the 9 hidden cells —
    and the commit cells that pass typed plainly)."""
    _blocking(world, text, caller, "merge-guard/opaque_ansi_c")


@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
@pytest.mark.parametrize("part, text, exit_, tag", _A2_TWINS)
def test_the_plain_twin_answers_as_on_the_base(
        world, part, text, exit_, tag, _caller_name, caller):
    """The twin typed in plain quotes over two lines answers as on the base
    (the kept run d-f375-a-base.json, inside
    out/cells-of-every-kept-set-on-three-trees.tar.gz of the evidence of
    co-final-product-440-report, whose cells this round's probe
    reproduced): the arm is silent wherever the string is
    typed plainly, the commit passes, the push is the push rule's, and the
    read, the rm and the write are the walls'."""
    assert "\n" in text and "\\" not in text, text  # two lines, typed as lines
    code, _out, err = _fire(world, text, caller)
    assert code == exit_, (part, _caller_name, code, err)
    assert "merge-guard/opaque_ansi_c" not in err, (part, _caller_name, err)
    if tag:
        assert tag in err, (part, _caller_name, err)


@pytest.mark.parametrize("_caller_name, caller", _CALLERS)
def test_the_plain_push_is_judged_as_today(world, _caller_name, caller):
    """The push rule's own answer is where it was: a forced push of the
    guarded branch typed plainly at the project's root is refused with the
    push rule's code, with no arm beside it."""
    code, _out, err = _fire(world, "git push --force origin main", caller)
    assert code == 10, (_caller_name, err)
    assert "bash-git/git_push_force" in err, (_caller_name, err)
    assert "merge-guard/opaque_ansi_c" not in err, (_caller_name, err)


def test_each_way_the_sentence_names_passes(world, tmp_path):
    """Each way the refusal's sentence names is typed as printed and shown
    passing, for the 12 commit cells' plain twins too. Two of the texts are
    kept plain twins themselves (a2's commit of rows-a.json, its two lines
    typed as lines with a real line end between them, and the control-plain
    commit of rows-fr2.json); the same two lines in double quotes are no
    kept row: they are the sentence's first way typed as printed, as the
    others are the sentence's own examples, not forms of this round's."""
    # lines typed as lines: the kept plain twin of the commit cells, then the
    # sentence's way in double quotes (no kept row), then the plain control
    for caller_name, caller in _CALLERS:
        _allowing(world, "bash -c 'true\ngit commit -m x'", caller)
        _allowing(world, 'bash -c "true\ngit commit -m x"', caller)
        _allowing(world, "git commit -m x", caller)
    # the sentence's own examples
    script = tmp_path / "the-commands.sh"
    script.write_text("true\ngit commit -m x\n", encoding="utf-8")
    message = tmp_path / "the-message.txt"
    message.write_text("fix: it's the $rate\n\nof the $' episode\n",
                       encoding="utf-8")
    for command in (
        "bash -c 'true; git commit -m x'",           # lines joined by semicolons
        'bash -c "true; git commit -m x"',           # the same in double quotes
        f"sh {script}",                              # a script file by its name
        f"git commit --allow-empty -F {message}",    # the command's own file option
    ):
        for caller_name, caller in _CALLERS:
            _allowing(world, command, caller)


def test_the_sentence_names_the_ways():
    """No line the rule prints names a step the rule then refuses: the
    block's remedy names plain quotes, a script file and the command's own
    file option, and no other way."""
    from vsdd.rules.merge_guard import _ANSI_C_FIX

    for way in ("plain single or double quotes", "script",
                "file option"):
        assert way in _ANSI_C_FIX, (way, _ANSI_C_FIX)
    assert "$'" not in _ANSI_C_FIX, _ANSI_C_FIX


def test_the_reader_marks_the_command_string_word():
    """The reader's mark, alone: a word typed as, or holding, an unquoted
    ANSI-C part marks the segment whose shell takes it for its command
    string; inside double quotes the two characters mark nothing; a marked
    word that is no shell's command string carries the mark to no segment."""
    def marks(text):
        command = shell.parse(text, "/w/root")
        return [segment.program for segment in shell.walk(command.segments)
                if segment.ansi_c]

    for text in ("bash -c $'a\\nb'", "sh -ec $'a\\nb'", "zsh -c $'a'",
                 "ksh -c $'a'", "dash -c $'a'", "env bash -c 'p'$'q'",
                 "bash -lc $'a\\nb'"):
        assert marks(text), (text, marks(text))
    assert marks("bash -c $'a\\nb'") == ["bash"]
    assert marks("env bash -c 'p'$'q'") == ["bash"]
    # the operand word alone: a later marked argument is no command string
    assert marks("bash -c x $'a'") == []
    # a pair of the two characters inside double quotes carries no mark
    # (the record's second spelling: answers as on the base)
    assert marks('bash -c "echo \'$\' x"') == []
    # an end anchor beside a closing quote inside double-quoted command
    # string carries no mark (the record's first spelling, its text as the
    # record holds it)
    assert marks("bash -c \"grep -n 'x$' f && echo second\"") == []
    # plain parts behind a leading part: the word holds an unquoted ANSI-C
    # part and is marked (the record's third spelling), and the word's own
    # reading is the base's byte for byte
    assert marks("bash -c 'true'$'\\n''echo second'") == ["bash"]
    command = shell.parse("bash -c 'true'$'\\n''echo second'", "/w/root")
    assert command.segments[0].args == ("-c", "true$\\necho second"), (
        command.segments[0].args,)
    # a marked word that is no shell's command string: no mark anywhere
    assert marks("echo $'a\\nb'") == []
    assert marks("grep $'a' file") == []
    assert marks("bash script.sh $'a'") == []

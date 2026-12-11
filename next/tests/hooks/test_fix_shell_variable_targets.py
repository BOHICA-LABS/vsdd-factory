"""ORCH-616's round: a shell write whose target is given through a name the
same command assigned a literal is judged by the resolved text. The second
round (ORCH-746) reads a name as EVERY literal it may hold at the use, over
every way the shell may take through the command: surely replaced, maybe
added, elsewhere — and a differential against a real bash pins the property.

Three layers, as the entry orders them:

1. the rows of ``fix_shell_variable_targets_rows.json``, one row a rule, a
   form and a caller, through the real hook runner with the whole registry —
   written out refused, through a literal name refused with the same codes,
   through an unknown name answered as on the base (exit 0, no word);
2. the reader alone (:func:`vsdd.hooks.writes.thread_names`): the names in
   force after each form, each unknown kind, the last assignment winning,
   the prefix reaching the command string of its own program only, a fault
   returning the command as given;
3. the monotone bound as a property: for every command, the targets read
   after the threading are a superset of the targets read with the names
   switched off — no rule's answer turns from refused to passed.
"""

from __future__ import annotations

import ast
import dataclasses
import inspect
import json
import os
import random
import re
import shutil
import subprocess
import sys
import time

import pytest

import vsdd

from vsdd.hooks import writes

from tests.hooks import rule_projects
from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env
from vsdd.hooks.reads import _variants
from vsdd.hooks.shell import parse, walk
from vsdd.hooks.writes import (
    _expand,
    _hand_down,
    _held,
    _readings,
    _scan,
    _scan_readings,
    _shell_command_targets,
    _shorter_tables,
    _values,
    inner_targets,
    shell_command_targets,
    thread_names,
    write_targets,
)

ROWS = helpers.NEXT / "tests" / "hooks" / "fix_shell_variable_targets_rows.json"

TAG = re.compile(r"\[([a-z0-9-]+)/([a-z0-9_]+) b-[0-9a-f]+\]")
OUTSIDE = "/opt/fix-shell-variable-targets-probe/no-such/place.py"


def rows_table() -> list[dict]:
    """The table whole: every row's placeholders substituted, every row a
    dict of ``id``, ``caller``, ``where``, ``command``, ``expect``, ``codes``."""
    return json.loads(ROWS.read_text(encoding="utf-8"))


def _filled(row: dict) -> dict:
    values = {
        "plugin": str(helpers.PLUGIN),
        "outside": OUTSIDE,
    }
    filled = dict(row)
    for name, value in values.items():
        filled["command"] = filled["command"].replace("{" + name + "}", value)
    return filled


@pytest.fixture(scope="module")
def projects(tmp_path_factory):
    """The three projects the rows run in: a feature story with a red record
    and its frozen test, a chore story with a red record, and a feature story
    with no red record yet (product source before red)."""
    feat = rule_projects.story_project(tmp_path_factory.mktemp("r616-feat"), story="S-9.01")
    rule_projects.red(feat)
    rule_projects.freeze(feat.root, ["tests/test_sample.py"])
    chore = rule_projects.story_project(
        tmp_path_factory.mktemp("r616-chore"), story="S-9.02", kind="chore"
    )
    rule_projects.red(chore)
    before = rule_projects.story_project(
        tmp_path_factory.mktemp("r616-before"), story="S-9.03"
    )
    for p in (feat, chore, before):
        for base in (p.root, p.worktree):
            (base / "list.txt").write_text("x\n", encoding="utf-8")
            (base / "README.md").write_text("x\n", encoding="utf-8")
    return {"feat": feat, "chore": chore, "before": before}


def _place(projects, where: str):
    """The (cwd, root) pair a row's ``where`` names."""
    if where == "root":
        return projects["feat"].root, projects["feat"].root
    if where == "wt":
        return projects["feat"].worktree, projects["feat"].root
    if where == "wt-chore":
        return projects["chore"].worktree, projects["chore"].root
    return projects["before"].worktree, projects["before"].root


@pytest.mark.parametrize("row", rows_table(), ids=[row["id"] for row in rows_table()])
def test_row(projects, row):
    """One row through the real hook runner: the exit and the block tags the
    table names. A refused row's tags carry the codes the table names — a
    second wall may co-fire where the tree's own place licenses it (a plugin
    tree under the temporary directory is not outside_project); a passing
    row has no tag at all."""
    cwd, root = _place(projects, row["where"])
    row = _filled(row)
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(cwd)
    payload["tool_input"] = {"command": row["command"]}
    if row["caller"]:
        payload["agent_type"] = row["caller"]
    else:
        payload.pop("agent_type", None)
    code, _out, err = helpers.run_hook(payload, "gate", env=base_env(root))
    tags = set(f"{rule}/{penalty}" for rule, penalty in TAG.findall(err or ""))
    assert code == row["expect"], (row["id"], code, sorted(tags), err)
    if row["expect"] == 0:
        assert not tags, (row["id"], sorted(tags), err)
    else:
        assert tags >= set(row["codes"]), (row["id"], sorted(tags), row["codes"], err)


# --- the reader alone ---------------------------------------------------------


def _threaded(command_text: str, where: str = "/proj"):
    return thread_names(parse(command_text, where))


def _names_of(command_text: str, index: int, where: str = "/proj") -> dict:
    """The names in force for the ``index``-th segment of the command."""
    return dict(_threaded(command_text, where).segments[index].names)


def test_names_in_force_after_each_known_form():
    """An assignment earlier in the same command, at the same shell level,
    gave the name a literal: the names carry it for the segment that follows,
    whichever of the forms assigned it."""
    assert _names_of("F=/a/b\ncp x \"$F\"", 1) == {"F": "/a/b"}
    assert _names_of('F="/a/b"\ncp x "$F"', 1) == {"F": "/a/b"}
    assert _names_of("F=/a/b; cp x \"$F\"", 1) == {"F": "/a/b"}
    assert _names_of("F=/a/b && cp x \"$F\"", 1) == {"F": "/a/b"}
    assert _names_of("export F=/a/b\ncp x \"$F\"", 1)["F"] == "/a/b"
    assert _names_of("readonly F=/a/b\ncp x \"$F\"", 1)["F"] == "/a/b"
    assert _names_of("declare F=/a/b\ncp x \"$F\"", 1)["F"] == "/a/b"
    assert _names_of("typeset F=/a/b\ncp x \"$F\"", 1)["F"] == "/a/b"
    assert _names_of("local F=/a/b\ncp x \"$F\"", 1)["F"] == "/a/b"
    assert _names_of("declare -i F=7\ncp x \"$F\"", 1)["F"] == "7"
    # a value of literal text and names already known — and only the names
    # the segment's own words mention ride with it (ORCH-746, R11): the cp
    # mentions $F and not $D, so D travels no further
    assert _names_of("D=/d; F=\"$D/x\"\ncp x \"$F\"", 2) == {"F": "/d/x"}
    # the last assignment before the use wins
    assert _names_of("F=/one; F=/two; cp x \"$F\"", 2)["F"] == "/two"
    # a bare export changes no value: nothing is added and nothing lost
    assert _names_of("export F\ncp x \"$F\"", 1) == {}


def test_write_target_through_a_name_is_judged_resolved():
    """The write target is judged by the resolved text: the reader returns
    the path the value names, which the unthreaded reader left out."""
    command = "INST=/plugin/py/vsdd/gates/gate_baseline.py; cp /tmp/x \"$INST\""
    plain = write_targets(parse(command, "/proj").segments[1])
    threaded = write_targets(_threaded(command).segments[1])
    assert "/plugin/py/vsdd/gates/gate_baseline.py" not in plain
    assert list(threaded) == ["/plugin/py/vsdd/gates/gate_baseline.py"]


def test_unknown_kinds_resolve_nothing():
    """A name the command gives a value the reader cannot know resolves
    nothing: a substitution, a backtick, an arithmetic, an operator form, a
    tilde, `read`, `unset`, `mapfile`, `getopts`, a function body, `eval`,
    and a name the command never assigns."""
    unknown_values = (
        "F=$(ls /p); cp x \"$F\"",
        "F=`ls /p`; cp x \"$F\"",
        "F=$((1+1)); cp x \"$F\"",
        "F=${OTHER:-/p}; cp x \"$F\"",
        "F=~/nowhere; cp x \"$F\"",
    )
    for command in unknown_values:
        assert list(write_targets(_threaded(command).segments[1])) == [], command
        assert "F" not in _names_of(command, 1), command
    unknown_makers = (
        "read F < list.txt; cp x \"$F\"",
        "unset F; cp x \"$F\"",
        "mapfile -t F < list.txt; cp x \"$F\"",
        "getopts ab o; cp x \"$F\"",
        "eval 'F=/p'; cp x \"$F\"",
    )
    for command in unknown_makers:
        assert list(write_targets(_threaded(command).segments[1])) == [], command
        assert "F" not in _names_of(command, 1), command
    # a name assigned inside a function body stays unread: the body runs only
    # when the function is called, and the assertion reads the cp segment
    body = "t() { F=/a/b; }\ncp x \"$F\""
    assert list(write_targets(_threaded(body).segments[4])) == [], body
    assert "F" not in _names_of(body, 4)
    # a word in which one reference stays unknown is not resolved at all
    command = "F=/p; cp x \"$F/$NOWHERE/x.py\""
    assert list(write_targets(_threaded(command).segments[1])) == []


def test_loop_headers_make_their_own_name_unknown():
    """A `for` or `select` header's own name varies over the loop: whatever
    literal an earlier assignment gave it does not survive the header
    (ORCH-616). The header stands wherever it likes — behind `then`, `else`,
    `do`, `time` or `!`, or nested (ORCH-746, R5)."""
    shadowed = 'f=.factory/cycles/c-1/cycle.json; cat "$f"; for f in *.md; do sed -i "s/a/b/" "$f"; done'
    threaded = _threaded(shadowed)
    reader = threaded.segments[1]
    assert dict(reader.names).get("f") == ".factory/cycles/c-1/cycle.json"
    body = threaded.segments[3]
    assert "f" not in dict(body.names)
    assert list(write_targets(body)) == []
    # the same loop behind a reserved word the parse keeps in the text
    behind_then = ('f=.factory/cycles/c-1/cycle.json; cat "$f"; '
                   'if [ -d docs ]; then for f in *.md; do sed -i "s/a/b/" "$f"; done; fi')
    threaded = _threaded(behind_then)
    body = next(s for s in threaded.segments if s.program == "sed")
    assert "f" not in dict(body.names)
    assert list(write_targets(body)) == []
    # an arithmetic header leaves the names it assigns with no literal
    arithmetic = "i=.factory/cycles/c-1/cycle.json; for ((i=0; i<2; i++)); do echo x > \"$i\"; done"
    body = next(s for s in _threaded(arithmetic).segments if s.program == "echo")
    assert "i" not in dict(body.names)
    chosen = "f=/one; for f in *.md; do cp /tmp/x \"$f\"; done"
    body = next(s for s in _threaded(chosen).segments if s.program == "cp")
    assert "f" not in dict(body.names)
    picked = "f=/one; select f in *.md; do cp /tmp/x \"$f\"; done"
    body = next(s for s in _threaded(picked).segments if s.program == "cp")
    assert "f" not in dict(body.names)


def test_function_definition_bodies_learn_nothing():
    """The name segment, the `()` segment, then the `{` body up to its
    matching `}`: no name is learned inside it, however far into the body the
    assignment stands, and the body's own segments resolve nothing (ORCH-616)."""
    first_statement_fused = "f() { :; F=/a/b; }; cp x \"$F\""
    assert list(write_targets(_threaded(first_statement_fused).segments[4])) == []
    assert "F" not in _names_of(first_statement_fused, 4)
    multiline = "f() {\n  OUT=/a/b\n}\ncp /tmp/x \"$OUT\""
    assert list(write_targets(_threaded(multiline).segments[3])) == []
    assert "OUT" not in _names_of(multiline, 3)
    # the body itself is threaded, in shape, with no names in force
    threaded = _threaded("t() { F=/a/b; }")
    assert len(threaded.segments) == 4
    assert threaded.segments[2].text.startswith("{")
    for segment in threaded.segments:
        assert segment.names == (), (segment.text, segment.names)


def test_taken_names_clear_an_earlier_literal():
    """A builtin that gives a name its value erases the literal an earlier
    assignment gave it: `read`, `readarray`, `mapfile`, `unset`, `getopts`
    (ORCH-616)."""
    taken = (
        "read F < list.txt",
        "readarray F < list.txt",
        "mapfile -t F < list.txt",
        "unset F",
        "getopts ab F",
    )
    for taker in taken:
        command = f"F=/p; {taker}; cp x \"$F\""
        assert list(write_targets(_threaded(command).segments[2])) == [], taker
        assert "F" not in _names_of(command, 2), taker


def test_prefix_stays_out_of_its_own_substitutions():
    """A prefix assignment reaches the command string of its own program and
    nothing else: the `$(...)` spans of its own words are expanded before the
    prefix takes effect (ORCH-616)."""
    command = 'INST=/p/x cp /tmp/x "$(echo y > "$INST")"'
    threaded = _threaded(command)
    inner = threaded.segments[0].inner[0]
    assert "INST" not in dict(inner.names), dict(inner.names)
    found = write_targets(inner)
    assert "/p/x" not in found, found
    # but the command string of the program it prefixes still sees the value
    wrapped = 'INST=/p/x sh -c \'echo y > "$INST"\''
    assert list(shell_command_targets(_threaded(wrapped).segments[0])) == ["/p/x"]


def test_plain_groups_are_learned_whole():
    """A brace group that is no function body runs in the shell that reads it:
    its first statement's assignment is learned like any other (the open list
    for H3)."""
    command = "{ F=/a/b; cp x \"$F\"; }"
    assert _names_of(command, 1)["F"] == "/a/b"
    piped = "{ F=/a/b; cp x \"$F\"; } 2>&1 | tail -3"
    assert _names_of(piped, 1)["F"] == "/a/b"


def test_the_allow_list_of_known_names():
    """What each form leaves in force at the use, as the rulings of
    ORCH-746 read them (R2, R3): a name a builtin takes or gives an
    unknowable value holds no literal where the form surely runs; a form
    that may not run — behind `&&`/`||`, in a function's body at its call,
    a `source`/`.`, the default of an assigning expansion, a loop that is a
    pipeline's last element — adds its literal and keeps what stood."""
    unread = (
        "F=/one; printf -v F %s /tmp/y; cp x \"$F\"",
        "A=/one; declare -n R=A; cp x \"$R\"",
        "A=/one; declare -i A=1+2; cp x \"$A\"",
        "I=7; let I=I+1; cp x \"$I\"",
    )
    for command in unread:
        last = _threaded(command).segments[-1]
        touched = [name for name, _value in last.names
                   if name in ("F", "R", "A", "I")]
        assert touched == [], (command, dict(last.names))

    def held(command, name):
        return tuple(value for key, value in _threaded(command).segments[-1].names
                     if key == name)

    # a bare name of a declare-family call keeps what stood: bash holds the
    # value across `declare -a A` and `export -n A` (checked on scratch
    # names; C1-2), so the reader keeps the literal
    assert held("A=/one; declare -a A; cp x \"$A\"", "A") == ("/one",)
    assert held("A=/one; export -n A; cp x \"$A\"", "A") == ("/one",)
    # only a nameref makes the bare name one the reader cannot follow
    assert held("A=/one; declare -n A; cp x \"$A\"", "A") == ()
    # the array value the parse truncates to '' is not read as the empty name
    arrayed = "DIRS=(build dist); echo x > \"$DIRS/log\""
    echoed = next(s for s in walk(_threaded(arrayed).segments) if s.program == "echo")
    assert "DIRS" not in dict(echoed.names)
    found = write_targets(echoed)
    assert "/log" not in found and not any(p.endswith("/log") for p in found), found

    # a conditional adds its literal and keeps what stood (the doubt of R1:
    # bash holds /one at the use; the walled side is /two)
    assert set(held("F=/one; true || F=/two; cp x \"$F\"", "F")) == {"/one", "/two"}
    # a function's body is walked at its call: bash holds /q there
    assert set(held("A=/one; f() { A=/q; }; f; cp x \"$A\"", "A")) == {"/q"}
    # a source may assign what it pleases: what stood may still stand
    assert "/one" in held("A=/one; source ./env.sh; cp x \"$A\"", "A")
    assert "/one" in held("A=/one; . ./env.sh; cp x \"$A\"", "A")
    # the default of an assigning expansion assigns only an unset name
    assert set(held("A=/one; echo ${A:=/two}; cp x \"$A\"", "A")) == {"/one", "/two"}
    # a loop that is a pipeline's last element adds (lastpipe) and keeps
    assert set(held("A=/one; true | while read l; do A=/q; done; cp x \"$A\"", "A")) == {"/one", "/q"}


def test_background_before_newline_is_the_parse_s_reading():
    """A `&` before a newline is read as the parse reads it (hooks/shell.py,
    not this unit's file). Where the parse keeps the marker, the assignment
    runs in the background and reaches nothing behind it, as its one-line
    twin does; where the parse loses the marker (the lexer as it stood
    before co-final-product-108) the reader keeps the literal."""
    backed = "F=/a/b &\ncp x \"$F\""
    kept = parse(backed, "/proj").segments[1].joiner == "&"
    assert _names_of("F=/a/b & cp x \"$F\"", 1).get("F") is None
    assert _names_of(backed, 1).get("F") == (None if kept else "/a/b")


def test_a_threading_fault_in_a_command_string_falls_back():
    """A fault while threading a command string returns the unthreaded parse,
    not an empty reading: the rule answers as today (ORCH-616)."""
    import vsdd.hooks.writes as writes_module

    command = "F=/a; sh -c 'echo hi; cp /tmp/x /tmp/plain-out.txt'"
    plain = parse(command, "/proj")
    unthreaded = shell_command_targets(plain.segments[1])
    assert unthreaded, "the unthreaded reading must be non-empty for this probe"
    threaded = thread_names(plain)

    def boom(*_a, **_k):
        raise RuntimeError("no threading")

    original = writes_module._thread_command
    try:
        writes_module._thread_command = boom
        guarded = writes_module._shell_command_targets(threaded.segments[1])
    finally:
        writes_module._thread_command = original
    assert list(guarded) == list(unthreaded), guarded


def test_last_pipeline_and_background_assignments_are_unknown():
    """An assignment that is an element of a pipeline but not its last, or
    is sent to the background, runs in a subshell: it reaches nothing behind
    it, and the name holds on with the literal it had (ORCH-746, R4)."""
    piped = "F=/a\nF=/p | cat\ncp x \"$F\""
    assert dict(_threaded(piped).segments[3].names).get("F") == "/a"
    assert "/p" not in write_targets(_threaded(piped).segments[3])
    # a background marker the parse carries: the command follows on the same
    # line (a `&` before a newline is the parse's own reading, not mine)
    backed = "F=/a\nF=/p & cp x \"$F\""
    assert dict(_threaded(backed).segments[2].names).get("F") == "/a"
    assert "/p" not in write_targets(_threaded(backed).segments[2])
    # a pipeline element between two plain segments: the middle one's
    # assignment (a prefix on tee, its own command's alone) leaves nothing
    middle = "F=/a\ngrep x file | F=/p tee out.txt\ncp x \"$F\""
    assert dict(_threaded(middle).segments[3].names).get("F") == "/a"


def test_prefix_reaches_the_command_string_only():
    """A prefix assignment reaches the command string of its own program and
    nothing else: the shell expands the words of a simple command before its
    prefix takes effect."""
    plain = "NAME=/p cp x \"$NAME\""
    found = write_targets(_threaded(plain).segments[0])
    assert "/p" not in found, found
    # but the command string of the program it prefixes sees the value
    wrapped = 'NAME=/p sh -c \'echo x > "$NAME"\''
    assert list(shell_command_targets(_threaded(wrapped).segments[0])) == ["/p"]


def test_command_string_targets_are_threaded():
    """`shell_command_targets` threads the command string it parses itself:
    a name the command assigned before the shell call reaches into it."""
    command = "INST=/plugin/gate.py; sh -c 'cp /tmp/x \"$INST\"'"
    threaded = thread_names(parse(command, "/proj"))
    found = shell_command_targets(threaded.segments[1])
    assert "/plugin/gate.py" in found
    # and the plain parse of the same command reads none of it
    plain = parse(command, "/proj")
    assert "/plugin/gate.py" not in shell_command_targets(plain.segments[1])


def test_inner_walk_carries_the_names_into_a_subshell():
    """What the segment runs inside itself sees the names in force: a
    subshell's write target through a name is read."""
    command = "INST=/plugin/gate.py; (cp /tmp/x \"$INST\")"
    threaded = thread_names(parse(command, "/proj"))
    assert "/plugin/gate.py" in inner_targets(threaded.segments[1])
    plain = parse(command, "/proj")
    assert "/plugin/gate.py" not in inner_targets(plain.segments[1])


def test_a_fault_returns_the_command_as_given():
    """The threading never raises: a fault in it returns the command as
    given, and the rule reads it as today."""

    class Boom:
        @property
        def segments(self):
            raise RuntimeError("no walk")

    boom = Boom()
    assert thread_names(boom) is boom

    class Half:
        text = "cp x \"$F\""
        joiner = ""

        @property
        def assignments(self):
            raise AttributeError("half a segment")

    half = Half()
    assert thread_names(half) is half
    # the rule runs as today on the unthreaded parse
    command = "F=/a/b; cp x \"$F\""
    plain = parse(command, "/proj")
    assert thread_names(plain).segments[1].names == (("F", "/a/b"),)
    assert "/a/b" not in write_targets(plain.segments[1])
    assert "/a/b" in write_targets(thread_names(plain).segments[1])


# --- the readings of the second round (ORCH-746) -------------------------------


def _literals_of(command: str, index: int, name: str) -> tuple:
    """Every literal ``name`` may hold at the ``index``-th segment."""
    return tuple(value for key, value in _threaded(command).segments[index].names
                 if key == name)


def _cp_literals(command: str, name: str) -> tuple:
    """Every literal ``name`` may hold at the command's ``cp`` segment."""
    segment = next(s for s in walk(_threaded(command).segments) if s.program == "cp")
    return tuple(value for key, value in segment.names if key == name)


def test_readings_of_the_three_kinds():
    """One reader case per clause of the readings (ORCH-746, R2 to R4): the
    literals the segment carries are the ones a real bash holds there —
    checked once, on scratch names, in the differential test below."""
    # R2 surely: a plain assignment replaces, an append joins, a taker clears
    assert _cp_literals("X=/a\nX=/b\ncp x \"$X\"", "X") == ("/b",)
    assert _cp_literals("X=/a\nX+=/b\ncp x \"$X\"", "X") == ("/a/b",)
    assert _cp_literals("X=/a\nread X < /dev/null\ncp x \"$X\"", "X") == ()
    # R2/R3 readonly: the failed statement leaves the value standing
    assert "/a" in _cp_literals("readonly A=/a\nA=/b\ncp x \"$A\"", "A")
    # R3 maybe: behind && and the ends of if branches are united
    assert set(_cp_literals("X=/a\ntrue && X=/b\ncp x \"$X\"", "X")) == {"/a", "/b"}
    assert set(_cp_literals("if [ -n \"$Q\" ]; then X=/a; else X=/b; fi\ncp x \"$X\"", "X")) == {"/a", "/b"}
    # R3 a loop: the state before the body, the state at a break and, behind
    # the use, the next pass
    assert set(_cp_literals("X=/a\nwhile [ -n \"$Q\" ]; do X=/b; break; done\ncp x \"$X\"", "X")) == {"/a", "/b"}
    # bash holds /a (the loop may not run) or /b (a pass took, then broke);
    # never /c — the statement behind the break did not run
    assert set(_cp_literals("X=/a\nwhile [ -n \"$Q\" ]; do X=/b; break; X=/c; done\ncp x \"$X\"", "X")) == {"/a", "/b", "/c"}
    assert "/b" in _cp_literals("for i in 1 2; do cp /tmp/x \"$X\"; X=/b; done", "X")
    # R3 a case adds, for the parse dropped its header
    assert set(_cp_literals("X=/a\ncase y in z) X=/b;; esac\ncp x \"$X\"", "X")) == {"/a", "/b"}
    # R3 a function's body is walked at its call; a return leaves with the
    # state it has; a local declaration is the function's own
    assert _cp_literals("f() { X=/b; }\nX=/a\nf\ncp x \"$X\"", "X") == ("/b",)
    assert set(_cp_literals("X=/a\nf() { return; X=/b; }\nf\ncp x \"$X\"", "X")) == {"/a", "/b"}
    assert set(_cp_literals("A=/a\nf() { local A=/q; A=/r; }\nf\ncp x \"$A\"", "A")) == {"/a", "/r"}
    # R3 elsewhere in force: eval, a shadowed builtin, the assigning default
    assert "/a" in _cp_literals("A=/a\nsource ./env.sh\ncp x \"$A\"", "A")
    assert "/a" in _cp_literals("A=/a\nunset() { :; }\nunset A\ncp x \"$A\"", "A")
    assert set(_cp_literals("A=/a\n: ${A:=/b}\ncp x \"$A\"", "A")) == {"/a", "/b"}
    # R4 elsewhere: a pipeline's non-last element, the background and a
    # subshell reach nothing behind them
    assert _cp_literals("A=/a\nA=/b | cat\ncp x \"$A\"", "A") == ("/a",)
    assert _cp_literals("A=/a\nA=/b & cp x \"$A\"", "A") == ("/a",)
    assert _cp_literals("A=/a\n(A=/b)\ncp x \"$A\"", "A") == ("/a",)


def test_the_bounds_of_the_reading():
    """The bounds of the reading (S2, fix-shell-variable-targets-r2-C2-2):
    every literal the command gives as typed text is kept, however many a
    name holds — seventeen conditionals leave seventeen literals at the use,
    and a literal a branch behind sixteen others survives. Of the literals
    the reader makes — a value that names a name, an append, a cross, the
    default of an assigning expansion that names a name — a name keeps the
    first sixteen in the order the walk meets them; the cross of a value's
    expansion is one such made set. Past every bound each literal of every
    name is still read at least once (ORCH-746, R10): four calls deep the
    body's literals are still added."""
    assignments = "; ".join(
        f"X=/L{i}" if i == 0 else f"true && X=/L{i}" for i in range(17))
    held_all = _cp_literals(f"{assignments}\ncp /tmp/x \"$X\"", "X")
    assert held_all == tuple(f"/L{i}" for i in range(17))
    # a plain else-branch literal survives sixteen literals the then branch gave
    then = "; ".join(f"true && X=/T{i}" for i in range(16))
    command = f"X=/S; if [ -n \"$Q\" ]; then {then}; else X=/ELSE; fi\ncp /tmp/x \"$X\""
    held_else = _cp_literals(command, "X")
    assert "/ELSE" in held_else and "/S" in held_else, held_else
    assert "/T0" in held_else and "/T15" in held_else, held_else
    # the cross of one value's expansion: four literals by five is past the
    # bound of one expansion, and every literal is still read once, the
    # other name at its first — /d/W0 among the targets either way
    ds = "; ".join("D=/d" if i == 0 else f"true && D=/d{i}" for i in range(4))
    fs = "; ".join(f"F=W{i}" if i == 0 else f"true && F=W{i}" for i in range(5))
    command = f"{ds}; {fs}; cp /tmp/x \"$D/$F.x\""
    echoed = next(s for s in walk(_threaded(command).segments) if s.program == "cp")
    found = write_targets(echoed)
    assert "/d/W0.x" in found, found
    for i in range(1, 4):
        assert f"/d{i}/W0.x" in found, (i, found)
    for i in range(5):
        assert f"/d/W{i}.x" in found, (i, found)
    # readings: six values by six is past the readings bound, and every
    # literal is still read once, each paired with the other's first
    xs = "; ".join(f"X=/xa{i}" if i == 0 else f"true && X=/xa{i}" for i in range(6))
    ys = "; ".join(f"Y=/yb{i}" if i == 0 else f"true && Y=/yb{i}" for i in range(6))
    command = f"{xs}; {ys}; echo x > \"$X.$Y.log\""
    echoed = next(s for s in walk(_threaded(command).segments) if s.program == "echo")
    found = " ".join(write_targets(echoed))
    for i in range(6):
        assert f"/xa{i}." in found, (i, found)
        assert f"/yb{i}." in found, (i, found)
    # calls: past four deep, the body's literals are still added
    deep = "X=/L0; r() { X=/Lr; r; }; r\ncp /tmp/x \"$X\""
    assert "/Lr" in _cp_literals(deep, "X")


SEVENTEEN = "; ".join(f"X=/L{i}" if i == 0 else f"true && X=/L{i}" for i in range(17))


def test_made_literals_are_bounded_and_typed_never_dropped():
    """The own growth crosses every literal the name holds while the name
    holds fewer than sixteen own-growth ones and past the sixteen extends
    every literal the name holds by the value's first reading (U4, X1), so
    twelve `X+=$Y` with `Y` of two literals cycle through the bound and
    keep every lineage read — `/tmp/s/a/a/...` twelve deep among them — and
    the name holds sixteen own-growth literals at the cp. A made literal
    that is not own growth, a copy or a cross of
    other names' literals, is kept like a typed one, the literals one value
    makes bounded by the readings bound (r4-C1-1): a doubling chain of four
    holds the crossings the readings bound makes (2, 4, 16, the hybrid 31,
    and the fifth capped at the bound: 32)."""
    appends = " ".join("X+=$Y;" for _ in range(12))
    held = _cp_literals(f"Y=/a; true && Y=/b; X=/tmp/s; {appends} cp /tmp/x \"$X\"", "X")
    assert "/tmp/s/" + "a/" * 11 + "a" in held, held
    assert len(held) == 16, held
    chain = "X=/a; true && X=/b; Y0=$X; " + " ".join(
        f'Y{i}="$Y{i - 1}$Y{i - 1}";' for i in range(1, 5))
    held = _cp_literals(f"{chain} cp /tmp/x \"$Y4\"", "Y4")
    assert len(held) == 32, held


def test_the_append_and_the_cross_hold_the_first_sixteen_made():
    """An append is the name's own growth and, while the name holds fewer
    than sixteen own-growth literals, crosses every literal the name holds
    (U4): `X+=/t` on a name of seventeen typed literals holds every
    literal's growth, `/L0/t` to `/L16/t`. A cross of other
    names' literals is not own growth and is kept like a typed one:
    `G=\"$D/$F\"` with two and seventeen literals holds every crossing the
    readings bound allows (seventeen `w` beside `/d0` and one beside
    `/d1`); and D, F and the name before the append still hold every typed
    literal where they are used themselves."""
    assert _cp_literals(f"{SEVENTEEN}; X+=/t; cp /tmp/x \"$X\"",
                        "X") == tuple(f"/L{i}/t" for i in range(17))
    assert _cp_literals(f"{SEVENTEEN}; cp /tmp/x \"$X\"",
                        "X") == tuple(f"/L{i}" for i in range(17))
    two = "D=/d0; true && D=/d1"
    seventeen_f = "; ".join(f"F=w{i}" if i == 0 else f"true && F=w{i}" for i in range(17))
    held = _cp_literals(f"{two}; {seventeen_f}; G=\"$D/$F\"; cp /tmp/x \"$G\"", "G")
    assert held == tuple([f"/d0/w{i}" for i in range(17)] + ["/d1/w0"]), held
    assert _cp_literals(f"{two}; {seventeen_f}; cp /tmp/x \"$F\"",
                        "F") == tuple(f"w{i}" for i in range(17))
    assert _cp_literals(f"{two}; {seventeen_f}; cp /tmp/x \"$D\"", "D") == ("/d0", "/d1")
    # the cross read the other way round: seventeen by two
    seventeen_d = "; ".join(f"D=/d{i}" if i == 0 else f"true && D=/d{i}" for i in range(17))
    held = _cp_literals(f"{seventeen_d}; F=w0; true && F=w1; G=\"$D/$F\"; cp /tmp/x \"$G\"", "G")
    assert len(held) == 18, held
    assert "/d0/w0" in held and "/d0/w1" in held, held
    assert "/d1/w0" in held and "/d16/w0" in held, held


def test_removed_cuts_hold_the_seventeenth_typed_literal():
    """One reader case per cut whose removal turned no test (ORCH-746): a
    while body's next pass, a call past the bound, the default of an
    assigning expansion that names no name and the restore of a shadowed
    name each hold the seventeenth typed literal at the use (S2: a typed
    literal is never dropped, so a cut restored alone drops it and turns the
    case)."""
    conditionals = "; ".join(f"true && X=/L{i}" for i in range(17))
    assert "/L16" in _cp_literals(
        f"while [ -z \"$Q\" ]; do cp /tmp/x \"$X\"; {conditionals}; done", "X")
    deep = (f"f5() {{ {conditionals}; }}; f4() {{ f5; }}; f3() {{ f4; }}; "
            f"f2() {{ f3; }}; f1() {{ f2; }}; f1; cp /tmp/x \"$X\"")
    assert "/L16" in _cp_literals(deep, "X")
    assert "/L16" in _cp_literals(
        f"{SEVENTEEN}; : ${{X:=/d}}; cp /tmp/x \"$X\"", "X")
    assert "/L16" in _cp_literals(
        f"{SEVENTEEN}; f() {{ local X=/q; }}; f; cp /tmp/x \"$X\"", "X")


def test_twenty_conditionals_finish_within_the_second():
    """The time bound of the made literals (S2), judged in a child process
    that is ended after its one second: twenty conditionals building a flags
    word (the growth probe's if form) are read in process well under it;
    with the bound lifted the walk makes a million literals and the child is
    killed. A child, never the test's own process: a case that waited in
    process would hang the breaks tool for hours when the bound is off."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(vsdd.__file__)))
    program = ("import sys; sys.path.insert(0, sys.argv[1]); "
               "from vsdd.hooks import shell, writes; "
               "cmd = shell.parse(sys.argv[2], '/nowhere'); cmd = writes.thread_names(cmd); "
               "[writes.write_targets(s) or writes.shell_command_targets(s) "
               "for s in cmd.segments]")
    text = 'FLAGS="-q"; ' + " ".join(
        f'if [ -n "$A{i}" ]; then FLAGS="$FLAGS --o{i}"; fi;' for i in range(20)
    ) + " cmd $FLAGS > out.txt"
    done = subprocess.run(
        [sys.executable, "-B", "-c", program, root, text],
        capture_output=True, text=True, timeout=1.0,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    assert done.returncode == 0, done.stderr


#: What the reader's readings cost on an ordinary word built in steps,
#: measured 2026-12-06 in process (`hook_main.run`, every rule, the best of
#: five, a load of 90 to 140 on the machine): the hook with the names
#: threaded against THE SAME HOOK with `writes.thread_names` replaced by
#: the identity — the base's own shape: before this unit the rules were
#: handed the parse unthreaded. The threading adds 0.084 to 0.100 s for the
#: ten-conditional word and 0.087 to 0.097 s for the twenty-conditional
#: word, on the unit's own tree and on the stack's top alike: from the
#: fifth conditional on the name holds seventeen literals, and the walls
#: judge every one of them at each use. (The base ee09e0a6 whole: 0.054 s
#: and 0.0948 s; the unit's tree whole: 0.14 to 0.16 s and 0.18 to 0.19 s.)
#: THE VERDICT IS THAT ADDED TIME, under the bound below, scaled by the
#: running interpreter's own speed, read off a fixed pure-Python string
#: loop (its base figure below, 2.46 ms) — a workload that never runs the
#: reader itself, so a reader slowdown cannot raise its own bound
#: (r4-C1-3). The verdict before this one compared the whole hook with the
#: base tree's whole figure plus a tenth of a second: every rule another
#: unit made heavier counted against the reader, and the case was red on
#: the stack's top (0.201 to 0.220 s against 0.196 to 0.202 s), in the
#: hosted shape under both Pythons, and one run in five on the unit's own
#: tree under load.
ADDED_SECONDS_BOUND = 0.15
BASE_WORKLOAD_SECONDS = 0.00246


def _reader_workload_seconds() -> float:
    """The calibration workload's best time, over twenty runs: a fixed
    pure-Python string loop that never runs the tree's own reader, so the
    scale a reader slowdown is judged against is independent of it."""
    best = None
    for _ in range(20):
        started = time.perf_counter()
        out = ""
        for i in range(10000):
            out = f"{out}-{i}"[:200] * 2
            out = out.replace("-", "+")
        del out
        elapsed = time.perf_counter() - started
        best = elapsed if best is None else min(best, elapsed)
    return best


def test_a_word_built_in_steps_judges_fast_through_the_hook(projects, monkeypatch):
    """An ordinary word built in steps — the ten-conditional and the
    twenty-conditional word growing a directory name — is answered as the
    base, fast (r3-C1-4, T6): the verdict is in process, against the same
    hook with the reader's threading off (the base's shape), and it is what
    the threading ADDS — under ``ADDED_SECONDS_BOUND``, the best of five
    runs each way, taken in turn, scaled by the fixed pure-Python
    calibration workload (never the reader itself, so a reader slowdown
    cannot raise its own bound; r4-C1-3). No other rule's weight counts:
    both runs carry every rule of the registry. Through the launcher the
    figure is printed for reading and is no verdict."""
    from vsdd.hooks import writes as writes_module

    cwd, root = _place(projects, "root")
    scale = max(1.0, _reader_workload_seconds() / BASE_WORKLOAD_SECONDS)
    threaded = writes_module.thread_names

    def once(count):
        parts = ["D=out"] + [
            f'if [ -n "$A{i}" ]; then D="$D-{i}"; fi;' for i in range(count)]
        payload = helpers.payload("PreToolUse/bash-main.json")
        payload["cwd"] = str(cwd)
        payload["tool_input"] = {"command": "; ".join(parts) + '; mkdir -p "$D"; echo ok > "$D/r.txt"'}
        started = time.monotonic()
        code, _out, err = helpers.run_hook(payload, "gate", env=base_env(root))
        elapsed = time.monotonic() - started
        assert code == 0, (sorted(TAG.findall(err or "")), err)
        return elapsed

    for count in (20, 10):
        with_names = without = None
        for _ in range(5):
            monkeypatch.setattr(writes_module, "thread_names", threaded)
            elapsed = once(count)
            with_names = elapsed if with_names is None else min(with_names, elapsed)
            monkeypatch.setattr(writes_module, "thread_names", lambda command: command)
            elapsed = once(count)
            without = elapsed if without is None else min(without, elapsed)
        monkeypatch.setattr(writes_module, "thread_names", threaded)
        added = with_names - without
        assert without < with_names, (count, with_names, without)
        assert added < ADDED_SECONDS_BOUND * scale, (count, with_names, without, added, scale)


def test_a_function_headers_first_statement_opens_its_construct():
    """A `function NAME {` body whose first statement opens a construct: the
    header's own `{` and the construct the folded first statement opens are
    both read, so no closer is left without an opener and the plain
    assignments before the definition replace (S3; bash holds /tmp/ok only)."""
    for first in ("if true; then :; fi", "{ :; }", "while true; do break; done",
                  "for i in a; do :; done"):
        command = f"X=/w; X=/tmp/ok; function f {{ {first}; }}; cp /tmp/x \"$X\""
        assert _cp_literals(command, "X") == ("/tmp/ok",), (first, _cp_literals(command, "X"))
    # and a folded group's own closer ends the body, hiding a never-called
    # body's assignments from the level
    assert _cp_literals("X=/0; function f { { :; }; X=/3; }; cp /tmp/x \"$X\"",
                        "X") == ("/0",)
    # a subshell's own balanced head words are the interior's: the level's
    # plain assignments before it replace (the spare count of _heads)
    assert _cp_literals("X=/w; X=/tmp/ok; if true; then ( { :; } ); fi; cp /tmp/x \"$X\"",
                        "X") == ("/tmp/ok",)


def test_a_function_headers_loop_words_reach_until_and_select():
    """A `function NAME {` body whose first statement is an `until` or a
    `select` opens its loop as a `while` or a `for` does: the plain
    assignments before the definition replace (S3; bash holds /tmp/ok
    only)."""
    for first in ("until true; do :; done", "select i in a; do break; done"):
        command = f"X=/w; X=/tmp/ok; function f {{ {first}; }}; cp /tmp/x \"$X\""
        assert _cp_literals(command, "X") == ("/tmp/ok",), (first, _cp_literals(command, "X"))


def test_a_function_headers_prefix_words_step_over():
    """The `!` and `time` prefixes of a `function NAME {` header's folded
    first statement open nothing and step over: the construct behind them is
    read, and the plain assignments before the definition replace (S3; bash
    holds /tmp/ok only)."""
    for first in ("! if true; then :; fi", "time if true; then :; fi"):
        command = f"X=/w; X=/tmp/ok; function f {{ {first}; }}; cp /tmp/x \"$X\""
        assert _cp_literals(command, "X") == ("/tmp/ok",), (first, _cp_literals(command, "X"))


def test_a_called_function_body_opens_the_folded_constructs():
    """Where the walk runs a called `function NAME {` body it opens, before
    the body's first segment, the constructs the folded first statement
    opens (the launch's frames ruling): the branch of a folded `if`, the
    body of a folded `while` or `for` add and keep what stood — bash holds
    the gate literal AND /tmp/ok at the write (checked on scratch names)."""
    for first in ("if false; then X=/tmp/ok; fi", "while false; do X=/tmp/ok; done",
                  "for i in $E; do X=/tmp/ok; done"):
        command = f"X=/gate; function f {{ {first}; }}; f; cp /tmp/x \"$X\""
        assert set(_cp_literals(command, "X")) == {"/gate", "/tmp/ok"}, first


def test_a_function_called_in_a_loops_body_adds_behind_the_use():
    """A name that a function called in a loop's body assigns behind the use
    is in force at the use on the next pass (ORCH-819; S4: adds, never
    replaces): the for form, the while form and a call one call deeper hold
    the literal the body gives, and a function called before the use in the
    body keeps replacing as today (bash 5.2 holds the gate literal at the
    write on the second pass)."""
    for command in (
        "Y=/tmp/ok; f1() { Y=/gate; }; for i in a b; do cp /tmp/x \"$Y\"; f1; done",
        "Y=/tmp/ok; f1() { Y=/gate; }; n=0; while [ $n -lt 2 ]; do "
        "n=$((n+1)); cp /tmp/x \"$Y\"; f1; done",
        "Y=/tmp/ok; g() { Y=/gate; }; f1() { g; }; for i in a b; do cp /tmp/x \"$Y\"; f1; done",
    ):
        assert set(_cp_literals(command, "Y")) == {"/tmp/ok", "/gate"}, command
    before = "Y=/tmp/ok; f1() { Y=/gate; }; for i in a b; do f1; cp /tmp/x \"$Y\"; done"
    assert _cp_literals(before, "Y") == ("/gate",)
    # the call path is followed in depth, as _called's bound follows it: a
    # call five deep and a helper chain of four both hold the literal their
    # deepest body gives (ORCH-819, (R10)); past the bound the body's own
    # literals are still added
    for command in (
        "Y=/tmp/ok; f5() { Y=/gate; }; f4() { f5; }; f3() { f4; }; "
        "f2() { f3; }; f1() { f2; }; for i in a b; do cp /tmp/x \"$Y\"; f1; done",
        "Y=/tmp/ok; a() { :; }; b() { :; }; c() { :; }; d() { Y=/gate; }; "
        "f1() { a; b; c; d; }; for i in a b; do cp /tmp/x \"$Y\"; f1; done",
    ):
        assert set(_cp_literals(command, "Y")) == {"/tmp/ok", "/gate"}, command
    # a self-calling function is walked once: the recursion stops at the name
    # already on the path, and the body's literals are held
    self_call = ("Y=/tmp/ok; n=0; f1() { n=$((n+1)); if [ $n -lt 2 ]; then f1; fi; Y=/gate; }; "
                 "for i in a b; do cp /tmp/x \"$Y\"; f1; done")
    assert set(_cp_literals(self_call, "Y")) == {"/tmp/ok", "/gate"}, self_call


def test_a_called_bodys_folded_loop_follows_the_next_pass():
    """Where a called `function NAME {` body's first statement opens a loop,
    the loop's next pass is followed as at a walked header: an assignment
    behind the use is in force at that use on the second pass (r3-C1-2;
    bash 5.2.21 prints /tmp/ok and then the walled value)."""
    for first in ("while [ $n -lt 2 ]; do cp /tmp/x \"$X\"; X=/gate; n=$((n+1)); done",
                  "until [ $n -ge 2 ]; do cp /tmp/x \"$X\"; X=/gate; n=$((n+1)); done",
                  "for i in a b; do cp /tmp/x \"$X\"; X=/gate; done"):
        command = f"X=/tmp/ok; n=0; function f {{ {first}; }}; f"
        assert set(_cp_literals(command, "X")) == {"/tmp/ok", "/gate"}, first


def test_the_open_list_of_the_write_reader():
    """The open list of the write reader's names, settled by (S6) and read
    whole by (T4): a declare-family option is read by letter and sign (only
    `-n` makes a nameref), `unset -f` takes no variable, an `unset` given
    `-n` takes no plain name, a declare-family call's options end at its
    first name, and the chain of enclosing locals and a readonly a loop's
    body makes are read — every form the walls refuse, none a limit."""
    wall = "/plugin/py/vsdd/gates/gate_wave.py"
    # (a) `declare +n X` makes no nameref: the value stands
    assert _cp_literals(f"X={wall}; declare +n X; cp /tmp/x \"$X\"", "X") == (wall,)
    # (b) `unset -f` unsets a function, no variable
    assert _cp_literals(f"X={wall}; unset -f X; cp /tmp/x \"$X\"", "X") == (wall,)
    # (c) the chain of enclosing locals is kept (T4, fail-closed): a name
    # unset under two enclosing `local` declarations may hold what either
    # of them or the global gave it — bash writes the gate on the second
    # unset
    assert wall in _cp_literals(
        f"X={wall}; f() {{ local X=/tmp/ok; g; }}; g() {{ local X=/tmp/ok2; h; }}; "
        "h() { unset X; unset X; cp /tmp/x \"$X\"; }; f", "X")
    # (d) a readonly a loop's body makes behind a use is carried into the
    # next pass (T4): the next pass's assignment adds and keeps what stood,
    # and bash writes the gate on the second pass
    assert wall in _cp_literals(
        f"n=0; while [ $n -lt 2 ]; do n=$((n+1)); declare X=/tmp/ok; "
        f"cp /tmp/x \"$X\"; X={wall}; readonly X; done", "X")
    # ... the same through a bare `declare -r X` and a bare `typeset -r X`,
    # whose names are read as _applied marks them, bare names among them
    # (bash 5.2.21 writes the gate on the second pass; r4 confirm, C1-2)
    for maker in ("declare -r", "typeset -r"):
        assert wall in _cp_literals(
            f"n=0; while [ $n -lt 2 ]; do n=$((n+1)); declare X=/tmp/ok; "
            f"cp /tmp/x \"$X\"; X={wall}; {maker} X; done", "X"), maker
    # (e) a name unset under more than one enclosing `local` may hold what
    # any of them or the global gave it (T4 fail-closed): the middle
    # declaration is united in, not just the outermost — here the wall is
    # f's own local and the middle declaration carries it (bash 5.2.21
    # writes the outermost enclosing local's value at the one unset)
    assert wall in _cp_literals(
        "X=/tmp/ok; f() { local X=/plugin/py/vsdd/gates/gate_wave.py; g; }; "
        "g() { local X=/tmp/ok2; h; }; "
        "h() { unset X; cp /tmp/x \"$X\"; }; f", "X")
    # a plus letter clears an attribute: the value is assigned as typed
    # (bash 5.2.21 holds the walled value at the write; S6)
    assert _cp_literals(f"X=/tmp/ok; declare +n X={wall}; cp /tmp/x \"$X\"", "X") == (wall,)
    assert _cp_literals(f"X=/tmp/ok; declare +i X={wall}; cp /tmp/x \"$X\"", "X") == (wall,)
    # `unset -n` takes a name only where the command made it a nameref
    assert _cp_literals(f"X={wall}; unset -n X; cp /tmp/x \"$X\"", "X") == (wall,)
    # an `unset` given both `-f` and `-v` fails in bash and takes nothing
    assert _cp_literals(f"X={wall}; unset -fv X; cp /tmp/x \"$X\"", "X") == (wall,)
    assert _cp_literals(f"X={wall}; unset -f -v X; cp /tmp/x \"$X\"", "X") == (wall,)
    # ... and where the command DID make the name a nameref, `unset -n` takes it
    assert _cp_literals(f"X={wall}; declare -n X; unset -n X; cp /tmp/x \"$X\"", "X") == ()


def test_the_conditions_of_the_walk_hold_their_refusals():
    """One reader case per condition the walk guards (the second round's
    own list, r2-C1-1): the join at the closer of a group behind
    `&&`/`||`/a pipe, the doubt a failed readonly assignment leaves, a
    closer that finds no opener, the bound of calls followed, a while's
    next pass, the last element of a pipeline and a break's state. Losing
    one loses a walled literal that is still in force."""
    # (1) the join at the closer of a group behind `&&`
    assert set(_cp_literals(
        "X=/gate; false && { :; X=/tmp/ok; }; cp /tmp/x \"$X\"", "X")) == {"/gate", "/tmp/ok"}
    # (2) the doubt a failed readonly assignment leaves behind it
    assert set(_cp_literals(
        "readonly R=1\nX=/gate\nR=2\nX=/tmp/ok\ncp /tmp/x \"$X\"", "X")) == {"/gate", "/tmp/ok"}
    # (3) a closer that finds no opener marks the level undecided
    assert set(_cp_literals(
        "X=/gate; false && { case a in b) :;; esac; X=/tmp/ok; }; cp /tmp/x \"$X\"",
        "X")) == {"/gate", "/tmp/ok"}
    # (4) past the bound of calls followed, the deepest body's literal is added
    assert "/gate" in _cp_literals(
        "f1() { f2; }; f2() { f3; }; f3() { f4; }; f4() { f5; }; f5() { X=/gate; }; "
        "X=/tmp/ok; f1; cp /tmp/x \"$X\"", "X")
    # (5) a while's next pass holds what the body assigns behind the use
    assert set(_cp_literals(
        "n=0; X=/tmp/ok; while [ $n -lt 2 ]; do cp /tmp/x \"$X\"; X=/gate; n=$((n+1)); done",
        "X")) == {"/tmp/ok", "/gate"}
    # (6) the last element of a pipeline adds its literal (lastpipe)
    assert set(_cp_literals(
        "X=/gate; echo | X=/tmp/ok; cp /tmp/x \"$X\"", "X")) == {"/gate", "/tmp/ok"}
    # (7) a break leaves with the state it has: the append made before it stands
    assert "/gate/b" in _cp_literals(
        "X=/gate; while [ -z \"$Q\" ]; do X+=/b; break; X=/c; done; cp /tmp/x \"$X\"", "X")


def test_a_join_carries_the_attribute_keys_as_they_stand():
    """Two states that hold different readonly sets meet at a join: the
    ``\\0`` keys are carried as they stand, so a name's literals stay pairs
    and the use reads what it may hold (r3-C1-1; bash holds /gate)."""
    assert _cp_literals(
        "X=/gate; readonly A; if [ -n \"$Q\" ]; then readonly B; fi; cp /tmp/x \"$X\"",
        "X") == ("/gate",)


def test_a_readonly_name_stays_frozen_inside_an_interpreter():
    """The ``\\0`` keys a shell interpreter's interior sees are carried as
    they stand (r3-C1-3): a readonly name is no less frozen there, and the
    failed assignment leaves the doubt that keeps both literals (bash holds
    /tmp/ok — a child shell is not readonly — and the wall's side of the
    doubt is the refusal; since's reading)."""
    command = "X=/gate; readonly X; bash -c 'X=/tmp/ok; cp /tmp/x \"$X\"'"
    inner = next(s for s in walk(_threaded(command).segments)
                 if s.program == "cp" and s.text == "cp /tmp/x $X")
    held = {value for key, value in inner.names if key == "X"}
    assert held == {"/gate", "/tmp/ok"}, held


def test_source_default_adds_both_literals():
    """`.`/`source`/`eval` are walked (r3-C1-3): the default of an assigning
    expansion in their words adds its literal and keeps what stood, as (R3)
    rules for a default (bash 5.2.21 prints /gate)."""
    assert set(_cp_literals("X=/tmp/ok; . ${X:=/gate}; cp /tmp/x \"$X\"",
                            "X")) == {"/tmp/ok", "/gate"}


def test_the_walks_lesser_conditions_hold_their_readings():
    """The conditions of the walk beside the seven, each pinned by a reader
    case: a subshell's own balanced head words are the interior's, the
    then-state stands again at `elif`, a `function NAME {` definition
    registers and its body's end is found by depth, a call of a defined
    function doubts no readonly failure, and a once-run loop's own name
    holds no literal after the loop."""
    # a subshell carries its interior as its text: the interior's `while`
    # and `done` are the interior's own, and nothing leaks behind it
    sub = _threaded("A=/a; ( while true; do A=/q; done ); cp x \"$A\"")
    cp = next(s for s in walk(sub.segments) if s.program == "cp")
    assert dict(cp.names).get("A") == "/a"
    # the state at `then` stands again at `elif`: /0 is gone, for every arm
    # reassigns the name — and where no `else` unites the arms, the state
    # behind the condition comes first in the joined order, as the walk met
    # it (T2)
    assert _cp_literals(
        "A=/0; if true; then A=/2; elif true; then A=/3; else A=/4; fi; cp x \"$A\"",
        "A") == ("/2", "/3", "/4")
    assert _cp_literals(
        "A=/0; if false; then A=/2; elif true; then A=/3; fi; cp x \"$A\"",
        "A") == ("/0", "/2", "/3")
    # a literal the condition of the if assigned is in force in the arms
    # (taken from the then-state, not from the frame's outer state; bash
    # prints /c there)
    assert _cp_literals(
        "A=/0; if A=/c; [ -n \"$Q\" ]; then A=/2; else cp /tmp/x \"$A\"; fi",
        "A") == ("/c",)
    # a `function NAME {` body of several statements is walked whole
    assert _cp_literals("X=/0; function f { X=/2; X=/3; }; f; cp x \"$X\"", "X") == ("/3",)
    # and a nested group inside it loses no assignment of the body
    assert "/3" in _cp_literals("X=/0; function f { { :; }; X=/3; }; f; cp x \"$X\"", "X")
    # a call of a defined function raises no readonly doubt of its own
    assert _cp_literals(
        "f() { :; }; readonly R=1; X=/a; R=2 f; X=/b; cp x \"$X\"", "X") == ("/b",)
    # a once-run loop's own name holds no literal behind the loop
    assert _cp_literals("f=/0; for f in a b; do f=/q; done; cp x \"$f\"", "f") == ()


def test_unset_of_an_enclosing_local_reveals_and_local_at_the_level():
    """`unset` of a name an enclosing call declared local gives it the
    literals it held outside that declaration (C1-2; bash checked on
    scratch names: the callee's unset shows /w, the function's own unset
    shows nothing); `local` at the level fails in bash, so its literal is
    kept as maybe and what stood stands (R7)."""
    reveal = "X=/gate; f() { local X=/tmp/ok; g; }; g() { unset X; cp /tmp/x \"$X\"; }; f"
    assert _cp_literals(reveal, "X") == ("/gate",)
    own = "X=/gate; f() { local X=/tmp/ok; unset X; cp /tmp/x \"$X\"; }; f"
    assert _cp_literals(own, "X") == ()
    assert set(_cp_literals("X=/gate; local X=/tmp/ok; cp /tmp/x \"$X\"", "X")) == {
        "/gate", "/tmp/ok"}
    assert _cp_literals("local X=/gate; cp /tmp/x \"$X\"", "X") == ("/gate",)
    # the reveal crosses two calls: the unset in the innermost call shows
    # what the name held outside the nearest enclosing declaration (bash
    # 5.2.21 prints /w; fix-shell-variable-targets-r2-C2-1)
    chained = "X=/w; f() { local X=/tmp/ok; g; }; g() { h; }; h() { unset X; cp /tmp/x \"$X\"; }; f"
    assert _cp_literals(chained, "X") == ("/w",)
    # and the function's own unset of its own local reveals nothing: the
    # enclosing shadowed map must not reach past the declaration (bash: empty)
    own_unset = "X=/w; e() { local X=/a; f; }; f() { local X=/tmp/ok; unset X; cp /tmp/x \"$X\"; }; e"
    assert _cp_literals(own_unset, "X") == ()


def test_a_function_definition_hides_no_earlier_assignment():
    """A `function NAME { ... }` definition carries its own brace: the `}`
    that ends the body closes it, and no closer is left without an opener —
    the plain assignments before the definition replace (r2-C1-2)."""
    assert _cp_literals("X=/w; X=/tmp/ok; function f { :; }; cp /tmp/x \"$X\"",
                        "X") == ("/tmp/ok",)
    threaded = _threaded("f=/a/cycle.json; cat \"$f\"; f=notes.md; "
                         "function log { echo \"$@\"; }; log hi > \"$f\"")
    logged = next(s for s in walk(threaded.segments) if s.program == "log")
    assert dict(logged.names).get("f") == "notes.md", dict(logged.names)


def test_a_heredoc_script_keeps_its_prefix():
    """A here-document the interpreter reads as a script sees the prefix
    assignments (R6, ORCH-616 part 3): the cp inside the script carries the
    name, with and without a `$(...)` among the segment's words."""
    for interpreter in ("bash <<'EOF'", "bash -s \"$(date)\" <<'EOF'", "bash <<EOF"):
        threaded = _threaded(
            f"INST=/plugin/gate.py {interpreter}\ncp /tmp/x \"$INST\"\nEOF")
        script = next(s for s in walk(threaded.segments) if s.program == "cp")
        assert dict(script.names).get("INST") == "/plugin/gate.py", interpreter


def test_the_attributes_meet_united_as_maybe():
    """Where the ways of a branch meet, the attributes are united as maybe,
    never carried last-wins (T3): a name made readonly on one way taken is
    maybe readonly behind the join, so the assignment to it adds its
    literal and keeps what stood, and a nameref made on one way taken
    leaves the name's plain literal standing at the `unset -n` (bash 5.2.21
    writes the gate in each form on the way of the branch)."""
    gate = "/plugin/py/vsdd/gates/gate_wave.py"
    # a readonly made on the then-way: B holds the gate and /tmp/ok at the cp
    assert set(_cp_literals(
        f"B={gate}\nreadonly A\nif [ -n \"$Q\" ]; then readonly B; fi\nB=/tmp/ok\n"
        "cp /tmp/x \"$B\"", "B")) == {gate, "/tmp/ok"}
    # the same through the else-way
    assert set(_cp_literals(
        f"B={gate}\nreadonly A\nif [ -n \"$Q\" ]; then readonly B; else readonly C; fi\n"
        "B=/tmp/ok\ncp /tmp/x \"$B\"", "B")) == {gate, "/tmp/ok"}
    # a nameref made on one way taken: the assignment lands as a plain
    # literal and the `unset -n` of a maybe-nameref keeps what stood
    assert _cp_literals(
        f"Y=/w\nif [ -n \"$Q\" ]; then declare -n X=Y; fi\nX={gate}\nunset -n X\n"
        "cp /tmp/x \"$X\"", "X") == (gate,)
    # the nameref-carrying assignment itself reads () at the write: the
    # assignment went to the referent and the `unset -n` took the name
    assert _cp_literals("Y=/w; declare -n X=Y; X=/gate; unset -n X; cp /tmp/x \"$X\"",
                        "X") == ()
    # a nameref made on one way of a branch and none on the other: the way
    # that made none counts, so the maybe-nameref keeps what stood — with
    # no assignment before the branch at all, the state behind the
    # condition is empty and the intersection still empties (r3-C2-1)
    assert _cp_literals(
        f"if [ -n \"$Q\" ]; then declare -n X=Y; fi\nX={gate}\nunset -n X\n"
        "cp /tmp/x \"$X\"", "X") == (gate,)
    assert _cp_literals(
        f"[ -n \"$Q\" ] && declare -n X=Y; X={gate}; unset -n X; cp /tmp/x \"$X\"",
        "X") == (gate,)
    # a name made readonly on the else-way only, another on the then-way:
    # the union holds both, so the assignment behind the join adds and
    # keeps (a first-wins carry reads no gate here)
    assert set(_cp_literals(
        f"B={gate}\nreadonly A\nif [ -n \"$Q\" ]; then readonly C; else readonly B; fi\n"
        "B=/tmp/ok\ncp /tmp/x \"$B\"", "B")) == {gate, "/tmp/ok"}
    # and the record survives a join it need not be united at: the recorded
    # name stays recorded behind a branch that changes nothing
    assert _cp_literals(
        "Y=/w; declare -n X=Y; if [ -n \"$Q\" ]; then :; fi; X=/gate; unset -n X; "
        "cp /tmp/x \"$X\"", "X") == ()


def test_a_walled_cross_is_kept_wherever_it_stands():
    """The bound cuts the name's own growth and nothing else (T2 way (A)):
    a made literal that is a cross of another name's literals is kept like
    a typed one, however many — the walled cross behind sixteen later
    crosses refuses in either order, and every literal of the name is
    still read."""
    folder = "/plugin/py/vsdd/gates"
    gate = folder + "/gate_wave.py"

    def word(cross_first):
        lines = [f"D={folder}", "OUT=/tmp/ok"]
        if cross_first:
            lines.append('if [ -n "$Z" ]; then OUT="$D/gate_wave.py"; fi')
        for i in range(16):
            lines.append(f"N{i}=/tmp/n{i}")
            lines.append(f'if [ -n "$A{i}" ]; then OUT="$N{i}/o"; fi')
        if not cross_first:
            lines.append('if [ -n "$Z" ]; then OUT="$D/gate_wave.py"; fi')
        lines.append('cp /tmp/x "$OUT"')
        return "; ".join(lines)

    for cross_first in (True, False):
        held = _cp_literals(word(cross_first), "OUT")
        assert gate in held, (cross_first, held)
        assert len(held) == 18, (cross_first, held)

    def own_growth_word(conditionals):
        """The walled literal is the name's own growth (`OUT="$OUT/..."`)
        and is made first, behind later conditional appends of its own."""
        lines = [f"D={folder}", "OUT=/tmp/ok",
                 'if [ -n "$Z" ]; then OUT="$OUT/../../$D/gate_wave.py"; fi']
        for i in range(conditionals):
            lines.append(f'if [ -n "$B{i}" ]; then OUT="$OUT-i"; fi')
        lines.append('cp /tmp/x "$OUT"')
        return "; ".join(lines)

    # the first own-growth literals the walk met are the ones the bound
    # keeps: at an `if` join the state behind the condition comes first (T2)
    for count in (4, 16):
        held = _cp_literals(own_growth_word(count), "OUT")
        assert any("gate_wave.py" in h for h in held), (count, held)
    # and own growth is still bounded: an appending `FLAGS="$FLAGS --o"` word
    # of twenty conditionals holds at most the first sixteen made literals
    flags = 'FLAGS="-q"; ' + " ".join(
        f'if [ -n "$A{i}" ]; then FLAGS="$FLAGS --o{i}"; fi;' for i in range(20))
    threaded = _threaded(f'{flags} cmd $FLAGS > out.txt')
    seg = next(s for s in walk(threaded.segments) if s.program == "cmd")
    held = tuple(v for k, v in seg.names if k == "FLAGS")
    # the typed `-q` stands beside the sixteen own-growth literals
    assert len(held) == 17, held
    assert "-q" in held, held


def test_the_non_own_literals_are_bounded_by_the_readings():
    """The literals a value that is no own growth makes are bounded by the
    readings bound that stands (r4-C1-1): every literal of each referenced
    name read once, the others at their first — so a chain in which each
    name is crossed from two literals of the one before stays flat, and the
    chain and the two-name cross chain of it are read in a child of their
    own, in a fraction of a second and under the child's memory bound
    (U6)."""
    def chain(names):
        parts = ["Y0=a", "Y0=$Y0/b"]
        for i in range(1, names):
            parts.append(f'Y{i}="$Y{i-1}$Y{i-1}"')
        parts.append(f'cat "$Y{names-1}"')
        return "; ".join(parts)

    threaded = _threaded(chain(11))
    held = [v for s in walk(threaded.segments) for k, v in s.names if k == "Y10"]
    assert held, "the crossed chain holds no literal"
    # eleven names double the word to 3,072 characters, twelve to 6,144: past
    # a path's length the made literal is dropped where it is made and the
    # form answers as the base (U1)
    held12 = [v for s in walk(_threaded(chain(12)).segments)
              for k, v in s.names if k == "Y11"]
    assert held12 == [], held12
    # the timing, in a child of its own with a bound of time and of memory
    # (U6, r4-C1-1): the finding's own chain, and the two-name cross chain
    # beside it — the child's time bound ends a crawling walk, so the case
    # can show only what its seconds and its memory show
    for name, form in (
        ("the two-literal-seed chain of eleven", chain(11)),
        ("the two-name cross chain of twenty", two_name_cross_chain(20)),
    ):
        read, peak = _cost_in_a_child(form)
        assert read < 0.10, (name, read, peak)
        assert peak < 100 * 1024, (name, read, peak)
    # and the bound is felt at the value itself: a doubling chain from a
    # two-literal name holds (4, 16, 31, then flat at the bound) — without
    # the bound the same chain compounds (61, 121, 241, 481, 961 measured
    # on the unit, 2026-12-06)
    names = {}
    names["Y0"] = (("a", True), ("b", True))
    sizes = []
    for i in range(1, 9):
        made = _values('$Y%d$Y%d' % (i - 1, i - 1), names, "Y%d" % i)
        names["Y%d" % i] = made
        sizes.append(len(made))
    assert sizes == [4, 16, 31, 32, 32, 32, 32, 32], sizes
    # every literal of the referenced name is still read once, the other
    # side at its first
    referenced = {text for text, _kind in names["Y3"]}
    composed = {text for text, _kind in names["Y4"]}
    assert all(any(t in c for c in composed) for t in referenced), (
        referenced, composed)
    # the relative form through a reader case: eight names crossed from the
    # one before, each still read (a row at the three callers answers 0)
    relative = ["X=a", "true && X=b", 'Y0="$X"']
    relative += [f'Y{i}="$Y{i-1}$Y{i-1}"' for i in range(1, 8)]
    relative.append('touch "$Y7.txt"')
    threaded = _threaded("; ".join(relative))
    touch = next(s for s in walk(threaded.segments) if s.program == "touch")
    targets = write_targets(touch)
    assert targets and all(t.startswith("/proj/") for t in targets), targets[:3]


# --- the fifth round: the reader's own bounds (ORCH-1037 to ORCH-1041) ---------

# --- the bound every bounded child of this file takes, said once -------------
# (ORCH-1717) The child raises its address-space limit to 4 GiB where the
# platform takes the setting; where it refuses the raising — macOS answers
# `ValueError: current limit exceeds maximum limit` at the setrlimit (the
# hosted leg of check/12, job 147594649931, 2026-12-08) — the child goes on
# under the parent's time bound alone and answers its own peak, which the
# parent holds against the same 4 GiB. A child bounded in neither way ends
# itself loudly: no child of this file runs unbounded unheld.
_CHILD_BOUND_HEAD = """\
import resource, sys, time
bound_taken = True
try:
    resource.setrlimit(resource.RLIMIT_AS, (4 << 30, 4 << 30))
except (ValueError, OSError):
    bound_taken = False
"""

# the child's own peak, in KiB, read from the status file the program has
# named in `status` where that file exists (Linux: VmHWM), else the child's
# own ru_maxrss — divided on macOS, where the figure is bytes (r6-C1-2, X4);
# written in the quoted-piece form the landed rows of the table of breaks
# anchor on (r6-child-measure-ru-maxrss, r6-child-proc-no-fallback)
_CHILD_PEAK_TAIL = (
    "peak = 0"
    "\ntry:"
    "\n    lines = open(status).readlines()"
    "\nexcept FileNotFoundError:"
    "\n    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss"
    "\n    if sys.platform == 'darwin': peak //= 1024"
    "\nelse:"
    "\n    for line in lines:"
    "\n        if line.startswith('VmHWM'): peak = int(line.split()[1])"
    "\nif not bound_taken and peak <= 0:"
    "\n    sys.exit('no bound taken and no peak read: the child cannot be held')"
    "\n"
)

_CHILD_BOUND_BYTES = 4 << 30


def _the_childs_bound_holds(where: str, peak_kib: int) -> None:
    """The child's peak answers against the same 4 GiB the helper asks of it
    (ORCH-1717): beside the address-space limit where the platform took the
    setting, in its place where the platform refused it (macOS). A peak of
    nothing is no answer — the child ends itself loudly instead."""
    assert 0 < peak_kib * 1024 <= _CHILD_BOUND_BYTES, (where, peak_kib)


_READER_TIMED = (
    _CHILD_BOUND_HEAD
    + "sys.path.insert(0, sys.argv[1]);"
    "from vsdd.hooks import shell, writes;"
    "started = time.perf_counter();"
    "cmd = writes.thread_names(shell.parse(sys.argv[2], '/nowhere'));"
    "[writes.write_targets(s) or writes.shell_command_targets(s) for s in cmd.segments];"
    "tops = dict.fromkeys(sys.argv[3].split(','), 0) if len(sys.argv) > 3 else {};"
    "@COUNTER@"
    "\nstatus = sys.argv[4] if len(sys.argv) > 4 else '/proc/self/status'"
    "\n" + _CHILD_PEAK_TAIL +
    "print('%.3f' % (time.perf_counter() - started),"
    "       peak,"
    "       ' '.join('%s=%d' % top for top in sorted(tops.items())))"
)

_COUNTER = (
    # the count of literal pairs one segment carries for each name, the
    # maximum over the segments (ORCH-1039, X5): the finding's count
    "\nfor seg in cmd.segments:"
    "\n    seen = {}"
    "\n    for name, _value in seg.names:"
    "\n        seen[name] = seen.get(name, 0) + 1"
    "\n    for name, count in seen.items():"
    "\n        if name in tops and count > tops[name]: tops[name] = count"
    "\n"
)


def _reader_in_a_child(form: str, seconds: float = 60.0,
                       names: tuple[str, ...] = (),
                       status: str = "/proc/self/status") -> tuple:
    """One form the reader plays in a child of its own, bounded at 4 GiB of
    memory (the limit set before the tree is imported where the platform
    takes the setting) and ended at the
    time bound, the form named in every failure (the launch's rule A).
    Returns the child's reading seconds and the child's OWN peak (VmHWM of
    the status file, the new program's own high water, in KiB; where the
    status file is missing — macOS runs the hooks leg of the hosted matrix —
    the ru_maxrss of the child's own process, r6-C1-2: never the bare
    ru_maxrss on Linux, which carries the parent's resident size across
    exec, X4) and — for the
    names given — the largest count of literals one segment carries for
    each, counted inside the child: a form a break row lets grow must never
    be walked in the test's own process (ORCH-1039, rule A). The peak is
    held here against the 4 GiB bound whatever the platform took (ORCH-1717)."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(vsdd.__file__)))
    counter = _COUNTER if names else ""
    program = _READER_TIMED.replace("@COUNTER@", counter)
    done = subprocess.run(
        [sys.executable, "-B", "-c", program, root, form, ",".join(names),
         status],
        capture_output=True, text=True, timeout=seconds,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    assert done.returncode == 0, (form, done.stderr[-2000:])
    read, kib, *tallies = done.stdout.split()
    _the_childs_bound_holds("_reader_in_a_child", int(kib))
    counted = dict(item.split("=") for item in tallies) if names else {}
    return float(read), int(kib), {name: int(top) for name, top in counted.items()}


def two_name_cross_chain(steps: int) -> str:
    """Two names assigned from each other under conditions, ``steps`` times
    each: the ORCH-1039 form that past a bound of the count was judged at
    every made literal and answered by the runner's time bound."""
    parts = ["A=/tmp/a", "B=/tmp/b"]
    for i in range(steps):
        parts.append(f'if [ -n "$A{i}" ]; then A="$B-x{i}"; fi')
        parts.append(f'if [ -n "$B{i}" ]; then B="$A-y{i}"; fi')
    parts.append('echo x > "$A"')
    parts.append('echo y > "$B"')
    return "; ".join(parts)


def _alts(name: str, count: int, base: str = "/tmp/b", gate_at=None,
          gate: str = "{plugin}/py/vsdd/gates/gate_wave.py") -> str:
    """One name assigned ``count`` literals, one of them optionally the
    gate (the fourth set's own builder, r7-C2-1): the first plain, the
    rest behind conditions, so the name holds every literal of it at the
    use."""
    literals = [gate if i == gate_at else f"{base}{i}" for i in range(count)]
    return f"{name}={literals[0]}" + "".join(
        f"; true && {name}={literal}" for literal in literals[1:])


def _copy_ladder(literals: int, steps: int) -> str:
    """A ladder of conditional copies (the fourth set's cost form,
    r7-C2-1): A holds ``literals`` typed literals, then each step copies
    through OUT and back, so the ladder grows by the copied name's size
    at every step where the union fits each side on its own."""
    ladder = _alts("A", literals, "/tmp/t") + "; OUT=/tmp/o; "
    ladder += "".join(
        f'[ -n "$A{i}" ] && OUT="$A"; [ -n "$B{i}" ] && A="$OUT-{i}"; '
        for i in range(steps))
    return ladder + 'cp /tmp/x "$OUT"'


def _doubling_forms() -> dict[str, str]:
    """The doubling words of the r4 report, 42 forms rebuilt from its
    families (ORCH-1037): chains of names each the one before twice from a
    one- and a two-literal seed, one name doubled, appended to itself and
    doubled behind a condition, the four-times chains, and the two echoes
    of a doubled word that name no write."""
    forms: dict[str, str] = {}
    for names in (16, 20, 22, 24, 26, 28, 30):
        for seed, seed_name in ((["X=a", "true && X=b"], "two"),
                                (["X=a"], "one")):
            parts = [*seed, "Y0=$X"]
            parts += [f'Y{i}="$Y{i - 1}$Y{i - 1}"' for i in range(1, names)]
            forms[f"chain {names} names, a {seed_name}-literal seed"] = \
                "; ".join(parts) + f'; echo "$Y{names - 1}"'
        forms[f"one name doubled {names} times (sure)"] = (
            "X=a; " + " ".join('X="$X$X";' for _ in range(names)) + ' echo "$X"')
        forms[f"one name appended to itself {names} times (sure)"] = (
            "X=a; " + " ".join('X+="$X";' for _ in range(names)) + ' echo "$X"')
        forms[f"one name doubled {names} times (each behind a condition)"] = (
            "X=a; " + " ".join(f'[ -n "$A{i}" ] && X="$X$X";' for i in range(names))
            + ' echo "$X"')
    for names in (8, 10, 12, 14, 15):
        parts = ["X=a", "true && X=b", "Y0=$X"]
        parts += [f'Y{i}="$Y{i - 1}$Y{i - 1}$Y{i - 1}$Y{i - 1}"' for i in range(1, names)]
        forms[f"four-times chain, {names} names"] = \
            "; ".join(parts) + f'; echo "$Y{names - 1}"'
    forms["a doubled word used only by echo (no write target)"] = (
        "X=a; " + " ".join('X="$X$X";' for _ in range(28)) + ' echo "$X"')
    forms["a doubled word never used"] = (
        "X=a; " + " ".join('X="$X$X";' for _ in range(28)))
    return forms


def _cost_in_a_child(form: str) -> tuple[float, int]:
    """The form's reading seconds and the child's OWN peak memory (X4: the
    VmHWM the child reads from /proc/self/status, in KiB, an absolute
    figure — the earlier form subtracted an empty command's ru_maxrss, and
    both figures carried the parent's resident size across exec, so a
    blow-up smaller than the parent's size at the fork read as nothing)."""
    read, peak, _counts = _reader_in_a_child(form)
    return read, peak


def test_the_doubling_words_stay_bounded_in_a_child():
    """The doubling words of the r4 report, each in a child of its own
    bounded at 4 GiB and a minute (rule A): the reader reads every form in
    under two tenths of a second and the child's own peak stays under
    100 MiB absolutely (X4), where the reader that builds every literal at
    its full length took seconds and gigabytes (ORCH-1037, U1)."""
    for name, form in _doubling_forms().items():
        read, peak = _cost_in_a_child(form)
        assert read < 0.2, (name, read, peak)
        assert peak < 100 * 1024, (name, read, peak)


@pytest.mark.skipif(not sys.platform.startswith("linux"),
                    reason="ru_maxrss carries the parent's resident size "
                           "across exec on Linux: the proof reads the fork's "
                           "own rule there")
def test_the_childs_peak_is_its_own_under_a_large_parent():
    """The bounded child's memory figure is the child's OWN peak, the VmHWM
    its /proc/self/status carries (X4, ORCH-1189), not ru_maxrss: on Linux
    ru_maxrss records the parent's resident size across exec, so a test
    process that allocated 150 MiB pushed every child's figure over the
    100 MiB bound while an over-an-empty-command reading showed nothing —
    both figures read the parent's size. The break row
    r6-child-measure-ru-maxrss lays ru_maxrss back and this case reads red."""
    ballast = bytearray(150 * 1024 * 1024)
    try:
        for page in range(0, len(ballast), 4096):  # the pages are resident
            ballast[page] = 1
        read, peak, _counts = _reader_in_a_child(two_name_cross_chain(20))
        assert read < 0.2, (read, peak)
        assert peak < 100 * 1024, (read, peak)
    finally:
        del ballast


def test_the_childs_peak_answers_without_a_proc():
    """Where the status file does not exist the bounded child reads its own
    ru_maxrss and answers a figure (r6-C1-2: macOS has no /proc, and the
    hosted hooks leg runs on macos-latest) — where the unconditional open of
    the Linux file died with a FileNotFoundError; the break row
    r6-child-proc-no-fallback lays the unconditional open back."""
    read, peak, _counts = _reader_in_a_child(
        two_name_cross_chain(20), status="/proc/self/no-such-status")
    assert read > 0.0, (read, peak)
    assert peak > 0, (read, peak)


def test_no_made_literal_is_longer_than_a_path_can_be():
    """The length bound (ORCH-1037, U1): a made literal of 4,096
    characters is read and one of 4,097 is dropped where it is made, the
    lengths added before the texts are joined, while a typed literal is
    kept whatever its length; a walled literal one character under the
    bound is still read."""
    pad = "/" + "d" * 4093  # 4094 typed characters
    made = _values("x$A", {"A": ((pad, "t"),)}, "OUT")
    assert len(made[0][0]) == 4095, made
    made = _values("xy$A", {"A": ((pad, "t"),)}, "OUT")
    assert len(made[0][0]) == 4096, made
    assert _values("xyz$A", {"A": ((pad, "t"),)}, "OUT") == ()
    assert _values(pad, {}, "A") == ((pad, "t"),)
    wall = "/plugin/py/vsdd/gates/gate_wave.py"
    filler = "d" * (4094 - 1 - len(wall))  # '/' + filler + wall: 4,094 characters
    under = f"X=/{filler}{wall}; cp /tmp/x \"$X\""
    assert "/%s%s" % (filler, wall) in write_targets(
        next(s for s in walk(_threaded(under).segments) if s.program == "cp"))
    made4095 = f"X=/{filler}{wall}; OUT=y\"$X\"; cp /tmp/x \"$OUT\""
    assert write_targets(next(s for s in walk(_threaded(made4095).segments)
                              if s.program == "cp"))
    made4096 = f"X=/{filler}{wall}; OUT=yy\"$X\"; cp /tmp/x \"$OUT\""
    assert write_targets(next(s for s in walk(_threaded(made4096).segments)
                              if s.program == "cp"))
    made4097 = f"X=/{filler}{wall}; OUT=yyy\"$X\"; cp /tmp/x \"$OUT\""
    assert not write_targets(next(s for s in walk(_threaded(made4097).segments)
                                  if s.program == "cp"))


def test_a_copy_keeps_every_literal_of_the_one_name():
    """A value that names one name once keeps every literal of that name,
    the walled one past thirty-two among them (U3, r4-C2-1): the copy, the
    copy of a copy, the copy with a prefix and the default of an assigning
    expansion each hold the gate."""
    gate = "{plugin}/py/vsdd/gates/gate_wave.py"
    parts = ["A=/tmp/o0"] + [f"true && A=/tmp/o{i}" for i in range(1, 32)]
    parts.append(f"true && A={gate}")
    joined = "; ".join(parts)
    assert _cp_literals(f"{joined}; OUT=\"$A\"; cp /tmp/x \"$OUT\"", "OUT")[-1] == gate
    assert _cp_literals(f"{joined}; B=\"$A\"; OUT=\"$B\"; cp /tmp/x \"$OUT\"",
                        "OUT")[-1] == gate
    assert _cp_literals(f"{joined}; : \"${{OUT:=$A}}\"; cp /tmp/x \"$OUT\"",
                        "OUT")[-1] == gate
    prefixed = "A=a0; " + " ".join(f"true && A=a{i};" for i in range(1, 40))
    held = _cp_literals(
        f"{prefixed} true && A=gate_wave.py; "
        "OUT=\"{plugin}/py/vsdd/gates/$A\"; cp /tmp/x \"$OUT\"", "OUT")
    assert held[-1] == "{plugin}/py/vsdd/gates/gate_wave.py", held


def test_a_copy_into_a_name_past_the_count_reads_its_first_literal():
    """A copy into a name that already held thirty-two made literals reads
    the first literal of its one name — the named limit of the counts
    (U2b, r4-C2-1): the four forms of the report — the plain copy, the
    conditional copy, the copy with a tail and the copy behind an echo —
    answer as the tree before the sixth pass answers, the copy's first
    reading alone (the case the break row r6-copy-condition-restore
    turns), and a copy into a name under the count keeps every literal of
    the one name it names. A copy of a copy of a name under the count is a
    copy still: all its literals stand. And the union with a conditional
    copy keeps the flat fit's shape — the older side's duplicates dropped
    first, the walled folder standing where it is the copy's first literal
    and gone where a lesser literal stands before it (the break row
    r6-unite-flat-fit lays the fitted-sides union and turns the duplicated
    newest, ::test_the_duplicated_newest_of_a_union_holds_its_wall)."""
    gate = "{plugin}/py/vsdd/gates/gate_wave.py"
    thirty_three = "; ".join(
        ["A=/tmp/o0"] + [f"true && A=/tmp/o{i}" for i in range(1, 33)])
    forty_one = "; ".join(
        ["A=/tmp/o0"]
        + [f"true && A=/tmp/o{i}" for i in range(1, 33)]
        + [f"true && A={gate}"]
        + [f"true && A=/tmp/o{i}" for i in range(33, 41)])
    b_two = f"B=/tmp/o0; true && B={gate}"
    forms = {
        "the plain copy": (f"{thirty_three}; OUT=\"$A\"; {b_two}; "
                           'OUT="$B"; cp /tmp/x "$OUT"', ("/tmp/o0",)),
        "the conditional copy": (
            f"{thirty_three}; OUT=\"$A\"; {b_two}; "
            '[ -n "$Z" ] && OUT="$B"; cp /tmp/x "$OUT"', None),
        "the copy with a tail": (
            f"{thirty_three}; OUT=\"$A\"; B=/tmp/o0; "
            'true && B={plugin}/py/vsdd/gates; '
            'OUT="$B/gate_wave.py"; cp /tmp/x "$OUT"',
            ("/tmp/o0/gate_wave.py",)),
        "the copy behind an echo": (
            f"{forty_one}; OUT=\"$A\"; echo hi; {b_two}; "
            'OUT="$B"; cp /tmp/x "$OUT"', ("/tmp/o0",)),
    }
    for name, (form, answer) in forms.items():
        held = _cp_literals(form, "OUT")
        assert gate not in held, (name, held)
        if answer is not None:
            assert held == answer, (name, held)
    # the conditional copy reads the copy's first reading alone, the union's
    # flat fit keeping thirty-one made literals beside the newest
    held = _cp_literals(forms["the conditional copy"][0], "OUT")
    assert held[0] == "/tmp/o0" and len(held) == 32, held
    # a copy of a copy: OUT holds thirty-three made literals when P is
    # copied (thirty-two o's and the gate), and the copy gives every
    # literal of OUT still
    seed = "; ".join(["A=/tmp/o0"] + [f"true && A=/tmp/o{i}" for i in range(1, 32)]
                     + [f"true && A={gate}"])
    held = _cp_literals(f'{seed}; OUT="$A"; P="$OUT"; cp /tmp/x "$P"', "P")
    assert len(held) == 33, held
    assert held[-1] == gate, held
    # and the CONDITIONAL copy's union keeps the flat fit's answers: the
    # folder stands where the copy's first literal is it, and is missed
    # where the copy reads a lesser literal first, as the tree before the
    # sixth pass answers (the counts' named limit)
    gates = "{plugin}/py/vsdd/gates"
    for count in (32, 33, 40):
        thirty_three = "; ".join(
            ["A=/tmp/o0"] + [f"true && A=/tmp/o{i}" for i in range(1, count)])
        plain = (f"{thirty_three}; OUT=\"$A\"; B={gates}; "
                 '[ -n "$Z" ] && B=/tmp/q; [ -n "$W" ] || OUT="$B"; '
                 'cp /tmp/x "$OUT"')
        middle = (f"{thirty_three}; OUT=\"$A\"; B=/tmp/q0; true && B={gates}; "
                  'true && B=/tmp/q2; [ -n "$W" ] || OUT="$B"; '
                  'cp /tmp/x "$OUT"')
        held = _cp_literals(plain, "OUT")
        assert gates in held, (count, held)
        held = _cp_literals(middle, "OUT")
        assert gates not in held, (count, held)


def test_a_copy_past_the_count_holds_the_readings_shape():
    """A value that is no own growth reads every name it references in the
    readings' shape, whatever the references hold (r6-C1-1): a copy may lift
    a referenced name past the readings' count of made literals, and the
    cross with it then keeps the referenced name's every literal where the
    referenced-name key gave the first one alone — the walled crossing
    stands, and a copy of a copy read with a tail of its own stands with it
    (P5-34-21, P5-40-30, P6 of the sixth round's confirm). The readings'
    own fit bounds the shape at the count."""
    folder = "{plugin}/py/vsdd/gates"

    def grown(count, gate_pos):
        parts = ["A=/tmp/ok"]
        for i in range(1, count):
            parts.append(f"true && A={folder}" if i == gate_pos
                         else f"true && A=/tmp/h{i}")
        return "; ".join(parts)

    for count, gate_pos in ((34, 21), (40, 29)):
        form = (f"{grown(count, gate_pos)}; M=\"$A\"; F=gate_wave.py; "
                'OUT="$M/$F"; cp /tmp/x "$OUT"')
        held = _cp_literals(form, "OUT")
        assert f"{folder}/gate_wave.py" in held, (count, held)
    # a copy of a copy: the name grown past the readings' count by appends
    # (which are never fitted), copied, and the copy read with a tail of its
    # own — the walled lineage the copies carried stands at the use, where
    # the appends carry the folder as a self-concatenated prefix and the
    # union's flat fit keeps it (first thirty-one made literals beside the
    # newest, measured here, 2026-12-07, r7): a walled literal of the gates
    # folder or a lineage of the folder's own shape, never a sibling that
    # only begins with its text
    parts = ["A=/tmp/ok", f"true && A={folder}", "A+=$A", "A+=$A", "A+=$A",
             "A+=$A"]
    parts += [f"true && A=/tmp/g{i}" for i in range(1, 25)]
    form = "; ".join(parts) + ('; M="$A"; F=gate_wave.py; '
                               'OUT="$M/$F"; cp /tmp/x "$OUT"')
    held = _cp_literals(form, "OUT")
    assert any(f"{folder}/gate_wave.py" in h or h.startswith(f"{folder}/")
               or h.startswith(folder + "{plugin}/") for h in held), held


def test_a_typing_of_the_bound_keeps_both_newests():
    """The fitting keeps the newest literal of EACH kind, the made and the
    own growth (X3, r4-C2-1 part (2)): a copy of thirty-three with the gate
    last, united with one own growth of the name, keeps the gate beside the
    own-growth step's literal — one newest slot for both kinds loses the
    gate, and the break row r6-fit-one-newest turns this case."""
    gate = "{plugin}/py/vsdd/gates/gate_wave.py"
    parts = ["A=/tmp/o0"] + [f"true && A=/tmp/o{i}" for i in range(1, 32)]
    parts.append(f"true && A={gate}")
    form = "; ".join(parts) + \
        '; OUT="$A"; if [ -n "$Z" ]; then OUT="$OUT/./"; fi; cp /tmp/x "$OUT"'
    held = _cp_literals(form, "OUT")
    assert gate in held, held
    assert "/tmp/o0/./" in held, held
    # the union's own-growth newest stands over the sixteen too: fourteen
    # conditional own-growth steps after the gate copy, then two more — the
    # last step's lineage (-b15-b16) is the newest own-growth literal of the
    # union and is kept beside the fifteen, where the trimming without its
    # newest slot loses it (r7)
    growths = " ".join(f'[ -n "$Z" ] && A="$A-a{i}";' for i in range(14))
    held = _cp_literals(
        f'A={gate}; {growths} '
        '[ -n "$Z" ] && A="$A-b15"; [ -n "$Z" ] && A="$A-b16"; '
        'cp /tmp/x "$A"', "A")
    lineages = [h for h in held if h.startswith(gate)]
    assert lineages, held
    assert any(h.endswith("-b15-b16") for h in lineages), held


def test_a_cross_holds_its_readings_shape_past_thirty_two():
    """A value of several names is read in the readings' shape — every
    literal of each referenced name once, the others at their first — and
    the walled crossing the shape makes is kept with the newest one (U3,
    r4-C2-1): the cross of twenty folders, the gates folder last, with
    twenty tails refuses."""
    folder = "{plugin}/py/vsdd/gates"
    parts = ["A=/tmp/d0"] + [f"true && A=/tmp/d{i}" for i in range(1, 19)]
    parts += [f"true && A={folder}"]
    parts += ["B=/t0"] + [f"true && B=/t{i}" for i in range(1, 20)]
    parts += ['OUT="$A$B"', 'cp /tmp/x "$OUT"']
    held = _cp_literals("; ".join(parts), "OUT")
    assert f"{folder}/t0" in held, held


def test_own_growth_past_the_sixteen_extends_every_lineage():
    """Own growth past the sixteen extends EVERY literal the name holds by
    the value's first reading, one literal a held literal, so no lineage is
    dropped by the step and _fit keeps the count at fifteen beside the
    newest (U4, X1): behind sixteen and behind thirty conditional `-i`
    growths a sure walled step holds the first held literal's extension and
    the newest held literal's extension, behind a walled growth made first
    the gate survives thirty later growths, and the seven forms of the
    fifth round's report (C11a to C11g) are each refused — the gate among
    the held — where the first-lineage build of the fifth round dropped the
    walled lineage past the sixteen."""
    folder = "{plugin}/py/vsdd/gates"
    for count in (16, 30):
        parts = [f"D={folder}", "OUT=/tmp/ok"]
        parts += [f'if [ -n "$A{i}" ]; then OUT="$OUT-{i}"; fi' for i in range(count)]
        parts += ['OUT="$OUT/../../$D/gate_wave.py"',
                  'cp /tmp/x "$OUT"']
        held = _cp_literals("; ".join(parts), "OUT")
        assert f"/tmp/ok/../../{folder}/gate_wave.py" in held, (count, held)
        assert f"/tmp/ok-0-1-2-3-4-5-6-7-8-9-{'-'.join(str(i) for i in range(10, count))}" \
               f"/../../{folder}/gate_wave.py" in held, (count, held)
        # the CONDITIONAL walled step past the growths, beside the sure one:
        # the newest lineage's walled literal stands (r6-C1-4: the sure step
        # alone was asserted here once), behind sixteen as behind thirty
        conditional = [f"D={folder}", "OUT=/tmp/ok"]
        conditional += [f'if [ -n "$A{i}" ]; then OUT="$OUT-{i}"; fi'
                        for i in range(count)]
        conditional += ['if [ -n "$Z" ]; then OUT="$OUT/../../$D/gate_wave.py"; fi',
                        'cp /tmp/x "$OUT"']
        held = _cp_literals("; ".join(conditional), "OUT")
        assert f"/tmp/ok-0-1-2-3-4-5-6-7-8-9-{'-'.join(str(i) for i in range(10, count))}" \
               f"/../../{folder}/gate_wave.py" in held, (count, held)
        mirrored = [f"D={folder}", "OUT=/tmp/ok",
                    'if [ -n "$Z" ]; then OUT="$OUT/../../$D/gate_wave.py"; fi']
        mirrored += [f'if [ -n "$A{i}" ]; then OUT="$OUT-{i}"; fi' for i in range(count)]
        held = _cp_literals("; ".join(mirrored) + '; cp /tmp/x "$OUT"', "OUT")
        assert any("gate_wave.py" in h for h in held), (count, held)
    # the seven forms of the fifth round's report, C11a to C11g, each with
    # the walled literal the crossing holds after the step past the sixteen
    # and the count of literals the name holds at the cp
    forms = {
        "sure own growth past sixteen, gate last": (
            "X=/tmp/ok; " +
            " ".join(f"true && X=/tmp/h{i};" for i in range(14)) +
            f"true && X={folder}; "
            'X="$X/./"; X="$X/gate_wave.py"; cp /tmp/x "$X"',
            "/.//gate_wave.py"),
        "same, ending in an append": (
            "X=/tmp/ok; " +
            " ".join(f"true && X=/tmp/h{i};" for i in range(14)) +
            f"true && X={folder}; "
            'X="$X/./"; X+=/gate_wave.py; cp /tmp/x "$X"',
            "/.//gate_wave.py"),
        "same, by braces": (
            "X=/tmp/ok; " +
            " ".join(f"true && X=/tmp/h{i};" for i in range(14)) +
            f"true && X={folder}; "
            'X="${X}/./"; X="${X}/gate_wave.py"; cp /tmp/x "$X"',
            "/.//gate_wave.py"),
        "same, the gate second": (
            f"X=/tmp/ok; true && X={folder}; " +
            " ".join(f"true && X=/tmp/h{i};" for i in range(14)) +
            'X="$X/./"; X="$X/gate_wave.py"; cp /tmp/x "$X"',
            "/.//gate_wave.py"),
        "appends of a two-literal name": (
            'Y=/.; true && Y=//; X=/tmp/ok; [ -n "$Z" ] && X=%s; '
            'X+=$Y; X+=$Y; X+=$Y; X+=/gate_wave.py; cp /tmp/x "$X"' % folder,
            "/./././gate_wave.py"),
        "same by own growth": (
            'Y=/.; true && Y=//; X=/tmp/ok; [ -n "$Z" ] && X=%s; '
            'X="$X$Y"; X="$X$Y"; X="$X$Y"; X="$X/gate_wave.py"; '
            'cp /tmp/x "$X"' % folder,
            "/./././gate_wave.py"),
        "same, seven appends": (
            'Y=/.; true && Y=//; X=/tmp/ok; [ -n "$Z" ] && X=%s; '
            'X+=$Y; X+=$Y; X+=$Y; X+=$Y; X+=$Y; X+=$Y; X+=$Y; '
            'X+=/gate_wave.py; cp /tmp/x "$X"' % folder,
            "/./././././././gate_wave.py"),
    }
    for name, (form, tail) in forms.items():
        held = _cp_literals(form, "X")
        assert f"{folder}{tail}" in held, (name, held)
        assert len(held) == 16, (name, held)
    # the forms of the sixth round's confirm (r5-C1-1): a name that holds
    # more than sixteen literals, typed or made beside its own growth, kept
    # only fifteen and the newest through a sure own-growth step, so a walled
    # lineage among them was dropped — O1, O4, O7, O11, O13, O14 and O8, each
    # refused on the mark only when every held literal is extended unfitted
    more = {
        "O1: sixteen conditionals, the gate the fifteenth, a sure step": (
            "X=/tmp/ok; " +
            " ".join(f"true && X=/tmp/h{i};" for i in range(14)) +
            f"true && X={folder}; true && X=/tmp/h16; "
            'X="$X/gate_wave.py"; cp /tmp/x "$X"'),
        "O4: forty literals, the gate the twenty-fifth, a sure step": (
            "X=/tmp/ok; " +
            " ".join(f"true && X={folder};" if i == 24
                     else f"true && X=/tmp/h{i};" for i in range(40)) +
            'X="$X/gate_wave.py"; cp /tmp/x "$X"'),
        "O7: eighteen literals by braces": (
            "X=/tmp/ok; " +
            " ".join(f"true && X=/tmp/h{i};" for i in range(16)) +
            f"true && X={folder}; true && X=/tmp/h18; "
            'X="${X}/gate_wave.py"; cp /tmp/x "$X"'),
        "O11: the step in a function": (
            "X=/tmp/ok; " +
            " ".join(f"true && X=/tmp/h{i};" for i in range(16)) +
            f"true && X={folder}; true && X=/tmp/h18; "
            'st() { X="$X/gate_wave.py"; }; st; cp /tmp/x "$X"'),
        "O13: one conditional literal behind the gate": (
            "X=/tmp/ok; " +
            " ".join(f"true && X=/tmp/h{i};" for i in range(14)) +
            f"true && X={folder}; true && X=/tmp/h15; "
            'X="$X/./"; X="$X/gate_wave.py"; cp /tmp/x "$X"'),
        "O14: the step in a loop body": (
            "X=/tmp/ok; " +
            " ".join(f"true && X=/tmp/h{i};" for i in range(16)) +
            f"true && X={folder}; true && X=/tmp/h18; "
            'for i in 1; do X="$X/gate_wave.py"; done; cp /tmp/x "$X"'),
        "O8: sixteen conditional own growths, then the gate, then a step": (
            "X=/tmp/ok; " +
            " ".join(f'[ -n "$A{i}" ] && X="$X-a{i}";' for i in range(16)) +
            f"true && X={folder}; "
            'X="$X/gate_wave.py"; cp /tmp/x "$X"'),
    }
    for name, form in more.items():
        held = _cp_literals(form, "X")
        # the gates folder's lineage stands at the cp, whatever tails the
        # steps joined behind it (`.//gate_wave.py`, `-/gate_wave.py`)
        assert any(folder in h for h in held), (name, held)


def test_own_growth_under_the_sixteen_crosses_every_literal():
    """While the name holds fewer than sixteen own-growth literals, an
    own-growth value crosses every literal the name holds, the value's
    other names read in the readings' shape (U4 way (a), r5-C1-1): a walled
    lineage the name gathered behind a condition — by `$X`, by `${X}`, by
    an appending assignment and through a copied tail — stays read at the
    step that grows the name, where the one-literal-at-every-step build
    lost it."""
    plugin = "{plugin}"
    gate_dir = f"{plugin}/py/vsdd/gates"
    forms = {
        "crossed by $X": (
            f'X=/tmp/ok; [ -n "$Z" ] && X={gate_dir}; '
            'X="$X/gate_wave.py"; cp /tmp/x "$X"',
            f"{gate_dir}/gate_wave.py"),
        "crossed by ${X}": (
            f'X=/tmp/ok; [ -n "$Z" ] && X={gate_dir}; '
            'X="${X}/gate_wave.py"; cp /tmp/x "$X"',
            f"{gate_dir}/gate_wave.py"),
        "appended behind an if": (
            f'X=/tmp/ok; [ -n "$Z" ] && X={gate_dir}; '
            'if [ -n "$W" ]; then X+=/gate_wave.py; fi; cp /tmp/x "$X"',
            f"{gate_dir}/gate_wave.py"),
        "appended through a copied tail": (
            f'T=/a; [ -n "$Z" ] && T=/../..{plugin}/py/vsdd/gates/gate_wave.py; '
            'X=/tmp/ok; X+="$T"; cp /tmp/x "$X"',
            f"/tmp/ok/../..{plugin}/py/vsdd/gates/gate_wave.py"),
        "crossed through a copied tail": (
            f'T=/a; [ -n "$Z" ] && T=/../..{plugin}/py/vsdd/gates/gate_wave.py; '
            'X=/tmp/ok; X="$X$T"; cp /tmp/x "$X"',
            f"/tmp/ok/../..{plugin}/py/vsdd/gates/gate_wave.py"),
    }
    for name, (form, walled) in forms.items():
        held = _cp_literals(form, "X")
        assert walled in held, (name, held)  # the walled literal itself (X1)


def test_the_counts_of_made_literals_across_assignments():
    """Past the readings' count an assignment still gives its first reading
    and nothing multiplies (U2b, ORCH-1039): the two names assigned from
    each other under conditional steps hold a bounded count of made
    literals — the largest count of PAIRS one segment carries for a name,
    the maximum over the segments, counted INSIDE the
    bounded child (rule A: under the break the form grows without bound,
    and the test's own process must not grow with it) — and the form is
    read in the child in well under the second the runner spends on its
    time bound, the child's own peak under 100 MiB (X4). The ceiling is
    the ruled figure and never a function of the steps: at a union the
    older side's duplicates are dropped first and the rest is fitted as
    one set, thirty-two made literals beside the newest, thirty-three
    measured on the cross chain at twenty, forty and eighty steps alike
    (r4-C2-1, ORCH-1039, 2026-12-07); the unbounded break grows
    exponentially and reads far over the ceiling."""
    for steps in (20, 40, 80):
        read, peak, counts = _reader_in_a_child(two_name_cross_chain(steps),
                                                names=("A", "B"))
        assert counts, counts
        for name, count in counts.items():
            assert count <= 33, (steps, name, count)
        assert read < 0.2, (steps, read, peak)
        assert peak < 100 * 1024, (steps, read, peak)


def test_the_walled_copies_of_the_fourth_set_stand():
    """The walled copies the sixth pass's report added stand at the use
    (r7-C2-1): a name holds a copy of the gate, then takes a conditional
    copy of thirty-one or more made literals, and the gate survives the
    union of the copy with them — where the newer-whole union of the
    sixth pass's last mark filled the room the newer count left with the
    older made literals and dropped the gate, every form here red on
    that tree. A real bash writes the gate in each."""
    gate = "{plugin}/py/vsdd/gates/gate_wave.py"
    folder = "{plugin}/py/vsdd/gates"
    forms = {
        "W1-32": f'A={gate}; OUT="$A"; {_alts("B", 32)}; '
                 '[ -n "$W" ] && OUT="$B"; cp /tmp/x "$OUT"',
        "W2": f'A=/tmp/ok; true && A={gate}; OUT="$A"; {_alts("B", 31)}; '
              '[ -n "$W" ] && OUT="$B"; cp /tmp/x "$OUT"',
        "W4": f'D={folder}; F=gate_wave.py; OUT="$D/$F"; {_alts("B", 32)}; '
              '[ -n "$W" ] && OUT="$B"; cp /tmp/x "$OUT"',
        "W5": f'A={gate}; OUT="$A"; {_alts("B", 32)}; '
              'if [ -n "$W" ]; then OUT="$B"; fi; cp /tmp/x "$OUT"',
        "B05b": f'{_alts("A", 40, "/tmp/o", 0)}; OUT="$A"; {_alts("B", 40)}; '
                '[ -n "$W" ] && OUT="$B"; cp /tmp/x "$OUT"',
    }
    for name, form in forms.items():
        held = _cp_literals(form, "OUT")
        assert gate in held, (name, held)


def test_the_duplicated_newest_of_a_union_holds_its_wall():
    """A walled literal the newer side of a union holds is kept where the
    older side holds a duplicate of the newer side's LAST literal
    (r7-C1-1): the flat fit drops the duplicate first, so the wall stays
    the newest of the united set — where a fitted-sides union (the break
    row r6-unite-flat-fit) fits each side on its own, keeps that duplicate
    as the newer side's newest and then drops it with the dedup, the wall
    past thirty-one is lost with it. A real bash writes the gate in each
    form. Red on the seventh pass's first mark, whose fitted-sides union
    lost the gate in each (measured there, 2026-12-07)."""
    gate = "{plugin}/py/vsdd/gates/gate_wave.py"
    ws = "".join(f" true && B=/tmp/w{i};" for i in range(2, 32))
    vs = "".join(f" true && A=/tmp/v{i};" for i in range(2, 41))
    bs39 = "".join(f" true && B=/tmp/w{i};" for i in range(2, 40))
    forms = {
        "M1-31": f'A=/tmp/v; OUT="$A"; B=/tmp/w1;{ws} true && B={gate}; '
                 '[ -n "$Z" ] && B=/tmp/v; [ -n "$W" ] && OUT="$B"; '
                 'cp /tmp/x "$OUT"',
        "M1b": f'D=/tmp/d; OUT="$D/out"; B=/tmp/w1;{ws} true && B={gate}; '
               '[ -n "$Z" ] && B="$D/out"; [ -n "$W" ] && OUT="$B"; '
               'cp /tmp/x "$OUT"',
        "M2": 'P=/tmp/v; A="$P"; OUT="$A"; B=/tmp/w1;'
              + "".join(f" true && B=/tmp/w{i};" for i in range(2, 40))
              + f' true && B={gate}; [ -n "$Z" ] && B="$P"; '
              '[ -n "$W" ] && OUT="$B"; cp /tmp/x "$OUT"',
        "M9": f'A=/tmp/v1;{vs} B=/tmp/w1;{bs39} true && B={gate}; '
              '[ -n "$Z" ] && B=/tmp/v35; '
              'if [ -n "$W" ]; then OUT="$A"; else OUT="$B"; fi; '
              'cp /tmp/x "$OUT"',
    }
    for name, form in forms.items():
        held = _cp_literals(form, "OUT")
        assert gate in held, (name, held)


def test_the_ladder_and_the_cross_chain_stay_bounded():
    """The ladder of conditional copies and the two-name cross chain are
    read in the bounded child (rule A, r7-C2-1): the shorter forms in a
    fifth of a second, the long ones under the second the runner spends
    on its time bound, the child's own peak under 100 MiB (X4) — where
    the newer-whole union compounded the ladder by the copied name's
    size a step and read 3.15 s at thirty steps (measured on the sixth
    pass's last mark, 2026-12-07)."""
    for name, form in (
        ("the ladder of 300 typed literals and 30 steps", _copy_ladder(300, 30)),
        ("the two-name cross chain of 100", two_name_cross_chain(100)),
    ):
        read, peak = _cost_in_a_child(form)
        assert read < 0.2, (name, read, peak)
        assert peak < 100 * 1024, (name, read, peak)
    for name, form in (
        ("the ladder of 300 typed literals and 100 steps", _copy_ladder(300, 100)),
        ("the two-name cross chain of 400", two_name_cross_chain(400)),
    ):
        read, peak = _cost_in_a_child(form)
        assert read < 1.0, (name, read, peak)
        assert peak < 100 * 1024, (name, read, peak)


def test_the_own_growth_doublings_stay_bounded():
    """_fit's own-growth bound holds at the value (r6-C2-2): seventeen
    typed literals followed by a three-reference growth six times, or by
    a doubling twelve times, stay under a fifth of a second and 100 MiB
    in the bounded child — with the bound off they compound to thousands
    of literals and seconds (measured 2.74 s and 1.33 s on the sixth
    pass's last mark, 2026-12-07)."""
    seed = _alts("X", 17, "/tmp/t")
    for name, form in (
        ("seventeen typed literals, X=\"$X/$X/$X\" six times",
         seed + "; " + 'X="$X/$X/$X"; ' * 6 + 'touch "$X"'),
        ("seventeen typed literals, X=\"$X$X\" twelve times",
         seed + "; " + 'X="$X$X"; ' * 12 + 'touch "$X"'),
    ):
        read, peak = _cost_in_a_child(form)
        assert read < 0.2, (name, read, peak)
        assert peak < 100 * 1024, (name, read, peak)


def test_the_first_reading_cut_past_the_sixteen_is_guarded():
    """Past the sixteen own-growth literals a name holds, the value's
    other names read at their first literal (X1, r6-C2-2): an own-growth
    step that names a second name of two literals gives one literal a
    held literal, every one ending at the second name's first — the case
    only the break of the cut's condition turns, which read red on no
    tree before (r6-C2-2 part (2))."""
    growths = " ".join(f'[ -n "$Z" ] && X="$X-a{i}";' for i in range(16))
    form = ('X=/tmp/ok; ' + growths + ' Y=/tmp/y0; true && Y=/tmp/y1; '
            'X="$X:$Y"; cp /tmp/x "$X"')
    held = _cp_literals(form, "X")
    assert held, held
    assert all(h.endswith(":/tmp/y0") for h in held), held


def test_the_sure_two_name_step_pins_its_limit():
    """A sure own-growth step that names a second name is fitted (the
    limit the page states, r5-C1-1, r7-V5(b)): A09b, seventeen literals
    with the gate folder the sixteenth, then ``X="$X/$F"`` — the fitted
    step keeps fifteen own-growth literals beside the newest, the gate
    folder's own crossing is dropped, and the write answers as the tree
    before the sixth pass answers it (no walled place read)."""
    folder = "{plugin}/py/vsdd/gates"
    held = _cp_literals(
        f'{_alts("X", 17, "/tmp/h", 15, folder)}; F=gate_wave.py; '
        'X="$X/$F"; cp /tmp/x "$X"', "X")
    crossings = [h for h in held if h.endswith("/gate_wave.py")]
    assert crossings, held
    assert all(not h.startswith(folder) for h in crossings), held


def test_the_unions_after_an_unfitted_step_pin_their_limit():
    """A union right after an unfitted step fits the own growth to
    fifteen beside the newest (the limit the page states, r5-C1-1,
    r7-V5(c)): A10 and A13, twenty literals with the gate folder the
    eighteenth and a sure growth, then a conditional typed literal — the
    gate folder's crossing does not stand at the use, and the write
    answers as the tree before the sixth pass answers it."""
    folder = "{plugin}/py/vsdd/gates"
    gate = "{plugin}/py/vsdd/gates/gate_wave.py"
    forms = {
        "A10": f'{_alts("X", 20, "/tmp/h", 17, folder)}; '
               'X="$X/gate_wave.py"; [ -n "$W" ] && X=/tmp/q; cp /tmp/x "$X"',
        "A13": f'{_alts("X", 20, "/tmp/h", 17, folder)}; '
               'X="$X/gate_wave.py"; if [ -n "$W" ]; then X=/tmp/q; fi; '
               'cp /tmp/x "$X"',
    }
    for name, form in forms.items():
        held = _cp_literals(form, "X")
        crossings = [h for h in held if h.endswith("/gate_wave.py")]
        assert crossings, (name, held)
        assert all(not h.startswith(folder) for h in crossings), (name, held)
        assert gate not in held, (name, held)


def test_a_copy_past_the_copy_count_pins_its_limit():
    """A union fits an older copy past thirty-one made literals to its
    first thirty-one and its newest (the limit the page states, r4-C2-1,
    r7-V5(a)): B04 and B09, a copy of forty with the gate the
    thirty-fifth, then an assigning default or a conditional typed
    literal — the gate does not stand at the use, and the write answers
    as the tree before the sixth pass answers it."""
    gate = "{plugin}/py/vsdd/gates/gate_wave.py"
    forms = {
        "B04": f'{_alts("A", 40, "/tmp/o", 34)}; OUT="$A"; '
               ': "${OUT:=/tmp/q}"; cp /tmp/x "$OUT"',
        "B09": f'{_alts("A", 40, "/tmp/o", 34)}; OUT="$A"; '
               '[ -n "$W" ] && OUT=/tmp/q; cp /tmp/x "$OUT"',
    }
    for name, form in forms.items():
        held = _cp_literals(form, "OUT")
        assert gate not in held, (name, held)


def test_the_conditional_growth_to_the_gate_folder_pins_its_limit():
    """Sixteen conditional own-growth steps, the gate folder, three more
    growths and a sure step of two names (E1 of the fourth set): the sure
    two-name step is fitted — the named limit of the page (A09b, E1) — so
    the step's first reading stands, the gate_wave.py tail over the name's
    first literal, while the folder's own crossings are cut with the
    lineages past the fit; the rows at the three callers answer as the
    tree before the sixth pass answers (r7)."""
    folder = "{plugin}/py/vsdd/gates"
    growths = " ".join(f'[ -n "$Z" ] && X="$X/a{i}";' for i in range(16))
    form = ('X=/tmp/ok; ' + growths + f' true && X={folder}; ' +
            '[ -n "$Z" ] && X="$X/."; ' * 3 +
            'F=gate_wave.py; X="$X/$F"; cp /tmp/x "$X"')
    held = _cp_literals(form, "X")
    assert any(h.endswith("gate_wave.py") for h in held), held
    assert not any(h.startswith(folder) for h in held), held


def test_the_braced_own_growth_is_bounded_with_the_dollar_one():
    """The braced `${NAME}` head is the name's own growth as the bare one
    is (U6, r4-C2-3): twenty conditional `${FLAGS}` growths hold at most
    seventeen literals — the typed `-q` beside sixteen own-growth ones —
    and the newest step's literal stands among them."""
    flags = 'FLAGS="-q"; ' + " ".join(
        f'if [ -n "$A{i}" ]; then FLAGS="${{FLAGS}} --o{i}"; fi;' for i in range(20))
    threaded = _threaded(f"{flags} cmd $FLAGS > out.txt")
    seg = next(s for s in walk(threaded.segments) if s.program == "cmd")
    held = tuple(v for k, v in seg.names if k == "FLAGS")
    assert len(held) <= 17, held
    assert "-q" in held, held
    assert any(h.endswith("--o19") for h in held), held


def test_an_interiors_names_arrive_as_pairs():
    """The names handed down into a shell interpreter's command string are
    ``(literal, kind)`` pairs, so the threading reads the command string
    instead of falling back (U5, r3-C2-2): through the nested form the gate
    stands in the command string's own reading —
    ``_shell_command_targets`` of the inner ``bash`` — which the
    unconverted table loses to a threading fault."""
    inner = 'cp /tmp/x "$X"'
    command = f'X=/gate; bash -c "bash -c \'{inner}\'"'
    threaded = _threaded(command)
    inner_bash = next(s for s in walk(threaded.segments)
                      if s.program == "bash" and s.text.startswith("bash -c cp"))
    handed = _hand_down(inner_bash, _held(inner_bash))
    assert all(isinstance(one, tuple)
               for values in handed.values() for one in values), handed
    assert "/gate" in _shell_command_targets(inner_bash)


def test_a_readonly_a_calls_body_makes_rides_the_next_pass():
    """A readonly a loop's body makes through a call of a function the
    command defined is carried into the next pass, as one the body makes in
    its own words is (ORCH-1040, U8): the second pass's assignment to the
    name adds its literal and keeps what stood, and bash writes the gate
    there."""
    wall = "{plugin}/py/vsdd/gates/gate_wave.py"
    for maker in ("readonly X", "readonly X=1", "declare -gr X"):
        form = (f"mkr() {{ {maker}; }}; n=0; while [ $n -lt 2 ]; do n=$((n+1)); "
                f"declare X=/tmp/ok; cp /tmp/x \"$X\"; X={wall}; mkr; done")
        held = _cp_literals(form, "X")
        assert wall in held, (maker, held)


def test_a_readonly_made_calls_deep_from_a_loops_body_freezes_the_name():
    """A readonly made two and four calls deep from a loop's body is carried
    into the next pass, the call followed as _body_adds follows one (U8,
    r5-C1-3): the second pass's assignment to the name adds its literal and
    keeps what stood, so the write the loop makes every pass is judged
    against the walled literal too."""
    wall = "{plugin}/py/vsdd/gates/gate_wave.py"
    for depth in (2, 4):
        defs = []
        for k in range(depth, 0, -1):
            body = "readonly X" if k == depth else f"mk{k + 1}"
            defs.append(f"mk{k}() {{ {body}; }}")
        form = ("; ".join(defs) + "; n=0; while [ $n -lt 2 ]; do n=$((n+1)); "
                f"declare X=/tmp/ok; cp /tmp/x \"$X\"; X={wall}; mk1; done")
        held = _cp_literals(form, "X")
        assert wall in held, (depth, held)


_READONLY_MAKING_TIMED = _CHILD_BOUND_HEAD + """\
sys.path.insert(0, sys.argv[1])
from vsdd.hooks import shell, writes
status = '/proc/self/status'
segments = shell.parse(sys.argv[2], '/nowhere').segments
level = writes._Level(segments, {})
index, end = 0, len(segments)
while index < end:
    found = writes._function_at(segments, index, end)
    if found:
        level.defined[found[0]] = (level, found[1], found[2])
        index = found[2]
    else:
        index += 1
started = time.perf_counter()
made = writes._readonly_makers(level, int(sys.argv[3]), end)
elapsed = time.perf_counter() - started
if elapsed > float(sys.argv[4]):
    sys.exit('the marking pass took %.3f s, over its %s s bound'
             % (elapsed, sys.argv[4]))
""" + _CHILD_PEAK_TAIL + """\
print('%.3f %d %d' % (elapsed, len(made), peak))
"""


def test_sixteen_callers_mark_in_a_bounded_child():
    """Sixteen functions that call one another, called in a loop's body, are
    marked in a child of their own whose own time bound ends a marking pass
    that walks a function more than once a depth — the memo each function
    once per depth keeps the pass linear (T5, r5-C1-3; rule A: the bound is
    the child's, in memory and in its own seconds)."""
    n = 16
    parts = []
    for k in range(n):
        readonly = "; ".join(f"readonly R{k}_{j}" for j in range(8))
        calls = "; ".join(f"h{(k + d) % n}" for d in range(1, n))
        parts.append(f"h{k}() {{ {readonly}; {calls}; }}")
    parts.append('n0=0; while [ $n0 -lt 2 ]; do n0=$((n0+1)); '
                 'cp /tmp/x "$R"; h0; done')
    mesh = "; ".join(parts)
    loop_start = next(i for i, segment in enumerate(parse(mesh, "/nowhere").segments)
                      if segment.text.startswith("n0="))
    root = os.path.dirname(os.path.dirname(os.path.abspath(vsdd.__file__)))
    done = subprocess.run(
        [sys.executable, "-B", "-c", _READONLY_MAKING_TIMED, root, mesh,
         str(loop_start), "0.04"],
        capture_output=True, text=True, timeout=60.0,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    assert done.returncode == 0, (done.stderr[-2000:], done.stdout)
    seconds, marked, peak = done.stdout.split()
    assert int(marked) == 128, marked  # eight readonly words a body
    _the_childs_bound_holds("sixteen callers", int(peak))


def test_a_mutating_declare_assigns_a_typed_literal():
    """`declare -i X=5` assigns as typed (r5-C1-4): the state holds
    ``('5', 't')``, a typed literal that the fitting of the own growth never
    drops — sixteen own-growth literals are fitted around it, not over it."""
    from vsdd.hooks import writes

    threaded = _threaded('declare -i X=5; true && X="$X-g"; cp /tmp/x "$X"')
    level = writes._Level(threaded.segments, {})
    state = {}
    writes._run(level, 0, 1, state, (), ())  # the declare -i segment
    assert state.get("X") == (("5", "t"),), state.get("X")
    fitted = writes._fit((("5", "t"), *((f"g{i}", "") for i in range(16))))
    assert ("5", "t") in fitted and len(fitted) == 17, fitted


def test_a_row_expecting_a_refusal_parses_under_a_shell():
    """Every row that expects a refusal is a command a shell can parse: the
    forms are joined statements, never two closers in a row — a `fi;;` the
    joiner left behind parses nowhere and the row's verdict is about a
    command bash refuses to run (r5-C1-2)."""
    bash = shutil.which("bash") or "/usr/bin/bash"
    if not os.path.exists(bash):
        pytest.skip("no bash: the rows' parse check needs a shell")
    for row in rows_table():
        if row["expect"] == 0:
            continue
        filled = _filled(row)["command"]
        done = subprocess.run([bash, "-n"], input=filled, text=True,
                              capture_output=True)
        assert done.returncode == 0, (row["id"], done.stderr[-2000:])


def test_every_break_rows_python_compiles():
    """Every row of the unit's table of breaks whose file is a Python file
    leaves a file that parses with the break laid in (X6, r5-C2-2): a row
    whose ``new`` keeps the indent of a replaced block measures nothing —
    fsvt-r4-values-head-rule did, and the whole table answered exit 4, no
    collectors."""
    table = json.loads(
        (helpers.NEXT / "tests" / "hooks"
         / "fix_shell_variable_targets_breaks.json").read_text(encoding="utf-8"))
    assert table, "the table of breaks is empty"
    for row in table:
        filed = row["file"]
        # the rows are named from next/: joined, never climbed (the
        # staging-paths lint)
        path = helpers.NEXT / filed[len("next/"):] \
            if filed.startswith("next/") else helpers.NEXT / filed
        if path.suffix != ".py":
            continue
        source = path.read_text(encoding="utf-8")
        assert source.count(row["old"]) == 1, (row["id"], row["file"])
        ast.parse(source.replace(row["old"], row["new"]),
                  filename=row["file"], feature_version=(3, 11))


def test_the_rounds_conditions_hold_their_readings():
    """The conditions the third round's confirmers found that turned no
    test, each pinned by a reader case (T5): the folded first statement of
    a called `function NAME {` body opens no next pass for a plain `if`,
    the nameref record is made only by a valuing `-n` call and is taken by
    neither a plain `unset -n` nor a `+n`-cleared one, the declare family's
    options end at `--`, and a shell interpreter's interior reads the
    names handed down as typed."""
    # the folded-if guard: the body's `X=<gate>` behind the cp is the next
    # pass of a loop, not of a plain if — the cp reads /tmp/ok alone
    assert _cp_literals(
        "X=/tmp/ok; function f { if true; then :; fi; cp /tmp/x \"$X\"; X=/gate; }; f",
        "X") == ("/tmp/ok",)
    # the nameref record: `declare -n X=Y` records, `declare +n X` clears it
    assert _cp_literals("Y=/w; declare -n X=Y; X=/gate; unset -n X; cp /tmp/x \"$X\"",
                        "X") == ()
    assert _cp_literals(
        "Y=/w; declare -n X=Y; declare +n X; X=/gate; unset -n X; cp /tmp/x \"$X\"",
        "X") == ("/gate",)
    # a bare `declare -n X` on a name that holds a value makes no nameref
    # the reader may take away: bash fails the declare and the name keeps
    # its value
    assert _cp_literals(
        "X=/tmp/ok; declare -n X; X=/gate; unset -n X; cp /tmp/x \"$X\"",
        "X") == ("/gate",)
    # the options end at `--`: the words after it are names and values, and
    # the `-i` never makes the name an integer
    assert _cp_literals("X=/tmp/ok; declare -- X=/gate -i; cp /tmp/x \"$X\"",
                        "X") == ("/gate",)
    assert _cp_literals("X=/tmp/ok; declare X=/gate -i; cp /tmp/x \"$X\"",
                        "X") == ("/gate",)
    # and `--` itself ends the options: the `-i` after it is read as a name
    # (bash: `-i': not a valid identifier) and X is assigned as typed — the
    # case only the `--` stop turns (r3-C2-2)
    assert _cp_literals("X=/tmp/ok; declare -- -i X=/gate; cp /tmp/x \"$X\"",
                        "X") == ("/gate",)
    # the interior of a `bash -c` reads the names handed down as typed: the
    # literal survives into the command string's reading
    threaded = _threaded('X=/gate; bash -c \'cp /tmp/x "$X"\'')
    inner = next(s for s in walk(threaded.segments) if s.program == "bash")
    assert "/gate" in shell_command_targets(inner)


def test_the_nameref_record_survives_a_quiet_join():
    """The nameref record a `declare -n X=Y` made stands behind a branch
    that changes nothing: the `unset -n` of it takes the name, whose own
    assignment went to the referent (the record is the reader's own; T3's
    union keeps it where every way made it)."""
    assert _cp_literals(
        "Y=/w; declare -n X=Y; if [ -n \"$Q\" ]; then :; fi; X=/gate; unset -n X; "
        "cp /tmp/x \"$X\"", "X") == ()
    assert _cp_literals("Y=/w; declare -n X=Y; X=/gate; unset -n X; cp /tmp/x \"$X\"",
                        "X") == ()


_MEMO_RATIO_TIMED = _CHILD_BOUND_HEAD + """\
sys.path.insert(0, sys.argv[1])
from vsdd.hooks import shell, writes
status = '/proc/self/status'

real = writes._body_adds


def no_memo(level, segment, state, path=(), seen=None):
    return real(level, segment, state, path, set())


def read_once():
    started = time.perf_counter()
    cmd = writes.thread_names(shell.parse(sys.argv[2], '/nowhere'))
    [writes.write_targets(s) or writes.shell_command_targets(s)
     for s in cmd.segments]
    return time.perf_counter() - started


best = {}
for mode in ('on', 'off'):
    writes._body_adds = real if mode == 'on' else no_memo
    best[mode] = min(read_once() for _ in range(3))
""" + _CHILD_PEAK_TAIL + """\
print('%.4f %.4f %d' % (best['on'], best['off'], peak))
"""


def test_the_body_adds_conditions_hold_their_readings():
    """The conditions of _body_adds, each pinned (T5): the depth bound ends
    a six-deep chain of helpers in a loop's body as it ends the straight
    form, the call path keeps a mutual cycle from re-entering itself, and
    the memo keeps a dense mesh of callers linear in the calls."""
    # the depth bound: the sixth helper's literal is past the bound and is
    # not added, as on the straight form's bound
    deep = ("Y=/tmp/ok; f6() { Y=/gate; }; f5() { f6; }; f4() { f5; }; "
            "f3() { f4; }; f2() { f3; }; f1() { f2; }; "
            "for i in a b; do cp /tmp/x \"$Y\"; f1; done")
    assert _cp_literals(deep, "Y") == ("/tmp/ok",)
    # the call path: a mutual cycle of two helpers is walked once each and
    # the bodies' literals stand
    cycle = ("Y=/tmp/ok; f() { Y=/gate; g; }; g() { f; }; "
             "for i in a b; do cp /tmp/x \"$Y\"; f; done")
    assert set(_cp_literals(cycle, "Y")) == {"/tmp/ok", "/gate"}
    # the memo: twelve callers that each call eight of the others, called in
    # a loop's body, are read in a bounded child of their own, the memo on
    # against the memo off in the SAME child (X7: no absolute second bound —
    # the worker's speed is the machine's, the ratio is the reader's): with
    # the memo off the same form takes over twice the seconds the memo-on
    # reading takes (measured on the sixth round's tree 2162c1ad with this
    # pass's corrections, 2026-12-07, ten runs of the child, best of three a
    # mode: memo on 0.102 to 0.109 s, off 0.446 to 0.473 s, a ratio of 4.23
    # to 4.53)
    helpers_parts = []
    for k in range(12):
        body = "; ".join(f"A{k}_{j}=/a{j}" for j in range(10))
        calls = "; ".join(f"h{(k + d) % 12}" for d in range(8))
        helpers_parts.append(f"h{k}() {{ {body}; {calls}; }}")
    helpers_parts.append("Q=/tmp/ok; for i in a b; do cp /tmp/x \"$Q\"; h0; done")
    mesh = "; ".join(helpers_parts)
    held = _cp_literals(mesh, "Q")
    assert "/tmp/ok" in held, held
    root = os.path.dirname(os.path.dirname(os.path.abspath(vsdd.__file__)))
    done = subprocess.run(
        [sys.executable, "-B", "-c", _MEMO_RATIO_TIMED, root, mesh],
        capture_output=True, text=True, timeout=60.0,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    assert done.returncode == 0, (done.stderr[-2000:], done.stdout)
    on_figure, off_figure, peak_figure = done.stdout.split()
    on_s, off_s = float(on_figure), float(off_figure)
    assert on_s > 0.0, (on_s, off_s)
    assert 2 * on_s <= off_s, (on_s, off_s)
    _the_childs_bound_holds("memo ratio", int(peak_figure))


def test_differential_against_a_real_bash(tmp_path):
    """Generated programs, a fixed seed and a fixed count (600; nothing in
    them but assignments and a printf), each run by a real bash in a scratch
    folder under tmp_path: at every marked place, a value bash prints that
    begins with one of the program's own ``/L<n>`` literals is among the
    literals thread_names gives there (ORCH-746). The forms of C1-2 are in
    the mix: a bare ``declare -a``/``export -n`` (bash keeps the value), a
    ``local`` at the level (bash fails it) and an ``unset`` of a name an
    enclosing call declared local (bash shows what stood outside) — and, of
    the open list's sign-and-letter reading (S6), a plus-letter ``declare``
    with and without a value, an ``unset -n`` and an ``unset -fv`` (bash
    fails the call and takes nothing). Skipped,
    with its reason, only where no bash stands on the PATH: the hosted
    shape runs it (the worker's images ship bash)."""
    bash = shutil.which("bash")
    if bash is None:
        pytest.skip("no bash on the PATH: the property needs a real shell")
    rng = random.Random(20261205)
    literals = [f"/L{i}" for i in range(6)]

    def statement(in_loop=False):
        name = rng.choice(("X", "Y"))
        kind = rng.randrange(18)
        if in_loop and kind == 5:
            kind = 0  # no append in a loop body: it grows at every pass (R9)
        if in_loop and kind == 11:
            kind = 0  # no local in a loop body: the walk reads one flat
        if kind == 0:
            return f"{name}={rng.choice(literals)}"
        if kind == 1:
            return f"export {name}={rng.choice(literals)}"
        if kind == 2:
            return f"unset {name}"
        if kind == 3:
            return f"readonly {name}={rng.choice(literals)}"
        if kind == 4:
            return "read X < /dev/null"
        if kind == 5:
            return f"{name}+=/x"
        if kind == 6:
            return f": ${{{name}:={rng.choice(literals)}}}"
        if kind == 7:
            return f"{name}=${{{name}}}"  # a copy of what the name held
        if kind == 9:
            return f"declare -a {name}"  # bash keeps the value (C1-2)
        if kind == 10:
            return f"export -n {name}"  # bash keeps the value (C1-2)
        if kind == 11:
            return f"local {name}={rng.choice(literals)}"  # fails at the level
        if kind == 12:
            return f"declare +n {name}"  # no nameref: only -n makes one (S6)
        if kind == 13:
            return f"unset -f {name}"  # takes no variable (S6)
        if kind == 14:
            return f"declare +i {name}={rng.choice(literals)}"  # assigned as typed (S6)
        if kind == 15:
            return f"unset -n {name}"  # no nameref was made: the value stands (S6)
        if kind == 16:
            return f"unset -fv {name}"  # bash fails the call: nothing is taken (S6)
        if kind == 17:
            return f"declare +n {name}={rng.choice(literals)}"  # a plus letter: as typed (S6)
        return f"if [ -n \"$NOPE\" ]; then {name}={rng.choice(literals)}; fi"

    def marked():
        name = rng.choice(("X", "Y"))
        return f"printf 'USE {name} %s\\n' \"${name}\"", name

    drops = []
    programs = 0
    for _round in range(600):
        lines = []
        names = []  # the name each printf reads, in print order
        for _ in range(rng.randrange(3, 6)):
            lines.append(statement())
            if rng.random() < 0.5:
                line, name = marked()
                lines.append(line)
                names.append(name)
        shape = rng.randrange(6)
        if shape == 0:
            lines.append(f"if [ -n \"$NOPE\" ]; then {statement()}; else {statement()}; fi")
        elif shape == 1:
            lines.append(f"case z in y) {statement()};; *) {statement()};; esac")
        elif shape == 2:
            lines.append(f"while [ -n \"$NOPE\" ]; do {statement(True)}; break; done")
        elif shape == 3:
            lines.append(f"f() {{ {statement(True)}; }}")
            lines.append("f")
        elif shape == 5:
            # a function defined before a loop and called behind a marked
            # place in the loop's body (ORCH-819): the next pass holds what
            # its body gives
            name = rng.choice(("X", "Y"))
            lines.append(f"c() {{ {statement(True)}; }}")
            lines.append(f"for i in a b; do "
                         f"printf 'USE {name} %s\\n' \"${name}\"; c; done")
            names.append(name)
        else:
            # an unset of a name the call above made local reveals what stood
            name = rng.choice(("X", "Y"))
            lines.append(f"g() {{ unset {name}; "
                         f"printf 'USE {name} %s\\n' \"${name}\"; }}")
            lines.append(f"f() {{ local {name}={rng.choice(literals)}; g; }}")
            lines.append("f")
            names.append(name)
        lines.append(statement())
        line, name = marked()
        lines.append(line)
        names.append(name)
        program = "\n".join(lines)
        done = subprocess.run(
            [bash, "-c", program], capture_output=True, text=True,
            cwd=str(tmp_path), timeout=60,
        )
        printed = [line.split(" ", 1)[1] for line in done.stdout.splitlines()
                   if line.startswith("USE ")]
        threaded = thread_names(parse(program, str(tmp_path)))
        places = [s for s in walk(threaded.segments) if s.program == "printf"]
        if len(places) != len(names) or len(printed) != len(names):
            continue  # an interior the parse does not read: no place to judge
        programs += 1
        for index, segment in enumerate(places):
            value = printed[index]
            if not value.startswith("/L"):
                continue  # not one of the program's own literals: the doubt
            given = {v for key, v in segment.names if key == names[index]}
            if value not in given:
                drops.append((program, index, names[index], value, sorted(given)))
    assert programs > 400, programs  # the shape is nearly always readable
    assert not drops, drops[:3]


#: Commands of the property's own, each form beside each unknown kind, so
#: the bound holds over them all: the targets read after are a superset of
#: the targets read with the names switched off.
PROPERTY_COMMANDS = (
    "F=/a/b; cp /tmp/x \"$F\"",
    "F=/a/b\ncp /tmp/x $F",
    "INST=/plugin/gate.py; sed -i 's/a/b/' \"$INST\"",
    "export F=/a/b; echo x > \"$F\"",
    "D=/a; F=\"$D/b\"; touch \"$F\"",
    "F=.factory/cycles/c-1/cycle.json; echo x > \"${F}\"",
    "F=/p sh -c 'echo x > \"$F\"'",
    "INST=/plugin/gate.py sh -c 'cp /tmp/x \"$INST\"'",
    "F=/a/b; (cp /tmp/x \"$F\")",
    "F=$(ls /a); cp /tmp/x \"$F\"",
    "F=`ls /a`; cp /tmp/x \"$F\"",
    "F=$((1+1)); cp /tmp/x \"$F/two\"",
    "F=${OTHER:-/a}; cp /tmp/x \"$F\"",
    "T=~/nowhere; echo x > \"$T\"",
    "read F < list.txt; cp /tmp/x \"$F\"",
    "unset F; cp /tmp/x \"$F\"",
    "mapfile -t F < list.txt; cp /tmp/x \"${F[0]}\"",
    "getopts ab o; cp /tmp/x \"$o\"",
    "for f in /a/*.py; do cp /tmp/x \"$f\"; done",
    "F=/a | cat; cp /tmp/x \"$F\"",
    "F=/a & cp /tmp/x \"$F\"",
    "t() { F=/a; }; t; cp /tmp/x \"$F\"",
    "eval 'F=/a'; cp /tmp/x \"$F\"",
    "cp /tmp/x \"$DEST\"",
    "F=/a; cp /tmp/x \"$F/$NOWHERE/x\"",
    "N=3; echo \"$N\" && ls -la",
    "OUT=/tmp/out.txt; echo x > \"$OUT\"; cat \"$OUT\"",
    "T=$(mktemp); echo x > \"$T\"",
    "F=/a/b; dd if=/dev/zero of=\"$F\"",
    "F=/a/b; git rm \"$F\"",
    # the option-through-a-name forms: a resolution may only add targets
    "T=-t; mv $T /tmp /a/b",
    "R=-r; touch $R /a/b new",
    "S=-s; truncate $S 0 /a/b",
    "E=-e; sed -i $E s/a/b/ /a/b",
    # the forms of the second round, the bound held over each
    "f=.factory/cycles/c-1/cycle.json; cat \"$f\"; for f in *.md; do sed -i \"s/a/b/\" \"$f\"; done",
    "f() { :; INST=/plugin/gate.py; }; cp /tmp/x \"$INST\"",
    "INST=/plugin/gate.py cp /tmp/x \"$(echo y > \"$INST\")\"",
    "A=/plugin/gate.py; readarray A < list.txt; cp /tmp/x \"$A\"",
    "{ INST=/plugin/gate.py; cp /tmp/x \"$INST\"; }",
    "F=/one; true || F=/two; cp /tmp/x \"$F\"",
    "A=/one; printf -v A %s /tmp/y; cp /tmp/x \"$A\"",
    "DIRS=(build dist); echo x > \"$DIRS/log\"",
    "A=/one; declare -n R=A; cp /tmp/x \"$R\"",
    "A=/one; f() { A=/q; }; f; cp /tmp/x \"$A\"",
    "A=/one; source ./env.sh; cp /tmp/x \"$A\"",
)


def test_monotone_bound_targets_only_grow(tmp_path):
    """For every command, every rule's read: the targets after the threading
    are a superset of the targets with the names switched off — no answer of
    any rule may turn from refused to passed."""
    where = str(tmp_path)
    (tmp_path / "a").mkdir()
    (tmp_path / "list.txt").write_text("x\n", encoding="utf-8")
    for command in PROPERTY_COMMANDS:
        plain = parse(command, where)
        threaded = thread_names(plain)
        for plain_seg, threaded_seg in zip(walk(plain.segments), walk(threaded.segments)):
            base = set(write_targets(plain_seg))
            grown = set(write_targets(threaded_seg))
            assert grown >= base, (command, sorted(base - grown))
        for plain_seg, threaded_seg in zip(plain.segments, threaded.segments):
            assert set(shell_command_targets(plain_seg)) <= set(
                shell_command_targets(threaded_seg)
            ), command
        assert len(threaded.segments) == len(plain.segments)
        assert threaded.opaque == plain.opaque
        assert threaded.text == plain.text


def test_threaded_tree_shape_matches_the_parse():
    """The threaded parse carries the same fields as today with one field
    more: every rule that walks ``ctx.command`` reads the same objects."""
    command = "F=/a; (cp x \"$F\"); sh -c 'echo y > \"$F\"'"
    threaded = _threaded(command, "/proj")
    plain = parse(command, "/proj")
    for done, plain_seg in zip(walk(threaded.segments), walk(plain.segments)):
        assert done.text == plain_seg.text
        assert done.joiner == plain_seg.joiner
        assert done.assignments == plain_seg.assignments
        assert done.program == plain_seg.program
        assert done.where == plain_seg.where
        assert done.opaque == plain_seg.opaque
        assert (done.inner is None) == (plain_seg.inner is None)
        assert isinstance(done, type(plain_seg))


def test_a_bare_name_before_a_name_character_reads_the_shorter_spelling():
    """ORCH-2115: a reference's name ends where a shell ends it — at a
    closing quote or before a backslash. `"$X"out` arrives as `$Xout`, and
    the write reader resolves the shorter spelling the quote left, where the
    longest spelling read nothing and the word stood as typed."""
    command = 'X=.factory/hold; echo x > "$X"out/new.md'
    threaded = _threaded(command)
    assert _names_of(command, 1).get("X") == ".factory/hold"
    found = write_targets(threaded.segments[1])
    assert "/proj/.factory/holdout/new.md" in found, found


def test_the_longest_spelling_is_still_read_first():
    """ORCH-2115 keeps the reading it always answered: a word whose whole
    name the command assigned resolves through the whole name."""
    command = 'XOUT=/w; echo x > "$XOUT"'
    found = write_targets(_threaded(command).segments[1])
    assert found == ("/w",), found
    # a shorter spelling resolves only where the whole one is unknown
    command = 'X=/v; echo x > "$Xout"'
    found = write_targets(_threaded(command).segments[1])
    assert found == ("/vout",), found


# --- the write side reads by whole spellings (ORCH-2281, ORCH-2282) ------------


def test_a_link_maker_records_the_gap_behind_a_shorter_spelling():
    """ORCH-2281: where the command gave only a shorter spelling a value, the
    word reads by its whole spelling and the link maker records no link and
    the readable landing's gap — the refusal a caller behind the gap is given
    is not lost to the shorter spelling. The three spellings a word may carry
    answer alike: the quotes are read off before the reader sees the word."""
    for command, landing in (
            ('D=/nowhere-n/a; ln -s /nowhere-n/src $Dx; echo hi', '/nowhere-n/src'),
            ('D=/nowhere-n/a; ln -s /nowhere-n/src "$D"x; echo hi', '/nowhere-n/src'),
            ('D=/nowhere-n/a; ln -s /nowhere-n/src "$Dx"; echo hi', '/nowhere-n/src'),
            ('D=/nowhere-n/a; ln -s $Dx /nowhere-n/lnk; echo hi', '/nowhere-n/lnk')):
        seg = _threaded(command).segments[-1]
        assert seg.links == (), (command, seg.links)
        assert sorted(seg.unread_links) == sorted([landing, '/proj/$Dx']), command
    # the controls: both names given a value, and neither
    command = 'D=/nowhere-n/a; Dx=/nowhere-n/b; ln -s /nowhere-n/src $Dx; echo hi'
    seg = _threaded(command).segments[-1]
    assert sorted(map(list, seg.links)) == [['/nowhere-n/b', '/nowhere-n/src']], seg.links
    assert seg.unread_links == (), seg.unread_links
    command = 'ln -s /nowhere-n/src $Dx; echo hi'
    seg = _threaded(command).segments[-1]
    assert seg.links == (), seg.links
    assert sorted(seg.unread_links) == sorted(['/nowhere-n/src', '/proj/$Dx']), command


def test_the_folder_maker_records_no_folder_behind_a_shorter_spelling():
    """ORCH-2281: a folder made by a word the command never gave the whole
    name's value records nothing — no folder a shell does not make stands in
    the record, and a later link maker's landing is not replaced by it."""
    for command in ('D=/nowhere-n/a; mkdir $Dx; echo hi',
                    'D=/nowhere-n/a; mkdir "$Dx"; echo hi'):
        seg = _threaded(command).segments[-1]
        assert seg.folders == (), (command, seg.folders)
    command = 'D=/nowhere-n/a; mkdir $Dx; ln -s /nowhere-n/src /nowhere-n/ax; echo hi'
    seg = _threaded(command).segments[-1]
    assert sorted(map(list, seg.links)) == [['/nowhere-n/ax', '/nowhere-n/src']], seg.links
    assert seg.folders == (), seg.folders


def test_a_move_behind_a_shorter_spelling_stays_unread():
    """ORCH-2281 on the stack's record of a move: a move through a word whose
    whole name the command gave no value stays an unread move, which refuses
    a relative write behind it for every caller, as the base records it."""
    for command in ('D=/nowhere-n/a; cd $Dx; echo hi > out.txt',
                    'D=/nowhere-n/a; cd "$Dx"; echo hi > out.txt',
                    'D=/nowhere-n/a; cd "$D"x; echo hi > out.txt',
                    'cd $Dx; echo hi > out.txt'):
        seg = _threaded(command).segments[-1]
        assert seg.unread_move is True, (command, seg.unread_move)
    command = 'Dx=/nowhere-n/b; cd $Dx; echo hi > out.txt'
    seg = _threaded(command).segments[-1]
    assert seg.unread_move is False, (command, seg.unread_move)


def test_the_whole_spellings_reading_stands_beyond_the_path_bound():
    """ORCH-2282: the reading ``_scan`` answers stands first among
    ``_scan_readings``' and is never dropped by the length filter — a word of
    5,003 characters whose one name is known answers resolved, 5,011
    characters, as the base judged it; a shorter spelling's own reading stays
    bounded, and a word whose whole name is unknown still reads as typed."""
    word = '$D/' + 'a' * 5000
    resolved = _scan(word, {'D': '/nowhere-n'})
    assert resolved == '/nowhere-n/' + 'a' * 5000
    assert len(resolved) == 5011
    readings = _scan_readings(word, {'D': '/nowhere-n'})
    assert readings and readings[0] == resolved, readings
    assert _scan('$Dx', {'D': '/nowhere-n/a'}) is None
    assert _expand('$Dx', {'D': '/nowhere-n/a'}) == '$Dx'


def test_a_shorter_spelling_adds_a_judged_target():
    """ORCH-2281's hinge: the word itself reads as typed, and a shorter
    spelling only ever ADDS a judged write target. Take the added run out of
    ``_targets`` and the round's own refusal test turns red: a write spelled
    through the shorter spelling is then judged nowhere at all."""
    command = 'X=/v; echo x > "$Xout"'
    assert sorted(write_targets(_threaded(command).segments[1])) == ['/vout']
    command = 'D=/nowhere-n/a; echo hi > $Dx/out.txt'
    assert sorted(write_targets(_threaded(command).segments[1])) == ['/nowhere-n/ax/out.txt']


# --------------------------------------------------------------------------
# Round co-final-product-450: the write side's added run made whole
# (co-final-product-440-C1-4; co-final-product-440-r3-C1-1, -C1-2, -C1-3).
# The texts are the kept ones of the ruling r3, (T4), and the texts the
# orchestrating session ruled in on 2026-12-10 (P1..P5, Q2..Q5, V1, V2),
# each called on the threading's functions in process and handed to no hook
# and no rule; nothing is run by a shell. The glued names of
# ::_shorter_tables come from the words the reader can read a write target
# of: the arguments of a program whose own name ::_read reads arguments of,
# by the program's name alone and never by an argument, and the targets of
# the redirects ::_redirect_target counts as writes (the narrow last pass's
# ruling, 2026-12-10).


def _many(name: str, count: int, start: int = 0) -> str:
    """neutral_bound2.py's kept builder: ``count`` literals of one name."""
    return '; '.join(
        ['%s=/nowhere-n/%s%d' % (name, name.lower(), start)]
        + ['true && %s=/nowhere-n/%s%d' % (name, name.lower(), i)
           for i in range(start + 1, start + count)])


def test_the_added_run_starts_from_the_reading_itself():
    """C1-1 (1a): the glued tables start from the reading itself, so a write
    word that holds a glued name beside any other reference resolves still.
    The kept text C6, sixteen literals of A, two of B, one word that types
    both, reads the 32 crossed targets the tree the pass began from read
    (measured there 2026-12-10); with the tables grown from an empty table
    the word resolves in no table and the crossed targets are lost."""
    command = _many('A', 16) + '; ' + _many('B', 2) + '; tee $A/$Bx'
    targets = sorted(write_targets(_threaded(command).segments[-1]))
    expected = sorted('/nowhere-n/a%d//nowhere-n/b%dx' % (i, j)
                      for i in range(16) for j in range(2))
    assert targets == expected


def test_the_glued_names_come_from_every_word_the_reader_expands():
    """C1-1 (1b): the glued names come from the words the reader can read a
    write target of — the arguments of the programs whose own name ::_read
    reads arguments of, beside the targets of the write redirects — not from
    the write words alone: git's operands, tar's -C, the start points of
    find -delete, the operands behind xargs and mv's sources read the
    shorter spelling's target beside what the base reads (the ruled texts
    P1 to P5, one a program family)."""
    for command, judged in (
        ('D=/nowhere-n/a; git rm $Dx/f.txt', '/nowhere-n/ax/f.txt'),
        ('D=/nowhere-n/a; tar -C $Dx -xf /nowhere-n/t.tar', '/nowhere-n/ax'),
        ('D=/nowhere-n/a; find $Dx -delete', '/nowhere-n/ax'),
        ('D=/nowhere-n/a; true | xargs touch $Dx/f.txt', '/nowhere-n/ax/f.txt'),
        ('D=/nowhere-n/a; mv $Dx/f.txt /nowhere-n/g.txt', '/nowhere-n/ax/f.txt'),
    ):
        targets = write_targets(_threaded(command).segments[-1])
        assert judged in targets, (command, judged, sorted(targets))


def test_the_tables_of_every_reading_are_judged():
    """C1-2 (2a): every reading gets its tables — the kept text C2's second
    literal of B reads its shorter spelling's target too, beside the
    first's."""
    command = _many('A', 16) + '; ' + _many('B', 2) + '; tee $A/f $Bx'
    targets = sorted(write_targets(_threaded(command).segments[-1]))
    assert '/nowhere-n/b0x' in targets
    assert '/nowhere-n/b1x' in targets


def test_every_shorter_spelling_the_reading_holds_is_read():
    """C1-2 (2b): every shorter spelling the reading holds is read — the
    ruled text Q2's whole name takes both its shorter spellings, the
    longest first."""
    command = 'D=/nowhere-n/a; DX=/nowhere-n/b; tee $DXy'
    targets = sorted(write_targets(_threaded(command).segments[-1]))
    assert '/nowhere-n/by' in targets
    assert '/nowhere-n/aXy' in targets


def test_a_braced_name_takes_no_shorter_spelling():
    """C1-2 (2c): a braced name ends at its brace and takes no shorter
    spelling — the ruled text Q3, the control of P1: no target under the
    shorter spelling's value is judged. The test reads the whole path, on
    which the names' threading carries no name into Q3's segment; the
    helper's own reading is held by
    test_a_braced_name_takes_no_table_from_the_helper."""
    command = 'D=/nowhere-n/a; tee ${Dx}/f'
    targets = write_targets(_threaded(command).segments[-1])
    assert '/nowhere-n/ax/f' not in targets


def test_a_valued_name_takes_the_shorter_tables_too():
    """C1-4, on the seat the third pass's rider keeps (C1-2's (2d)): a whole
    name that has a value of its own takes the shorter spellings' tables as
    well — the ruled text Q4: the target under the short name's value and
    the letters is judged beside the long name's, which stands first as the
    typed reading."""
    command = 'D=/nowhere-n/a; Dx=/nowhere-n/b; tee $Dx/f'
    targets = sorted(write_targets(_threaded(command).segments[-1]))
    assert targets == ['/nowhere-n/ax/f', '/nowhere-n/b/f']


def test_the_crossings_stay_at_the_bound():
    """C1-2 (2e): what the test measures is the bound of the names'
    readings: the ruled text Q5 in the kept helper's own form, sixteen
    literals of A and of B and one word that types both glued, answers 31
    targets (every literal of each name once, the other at its first). It
    passes under both breaks of the crossing; the crossing's own count of
    tables is held by test_the_crossing_word_answers_the_bounded_count."""
    command = _many('A', 16) + '; ' + _many('B', 16) + '; tee $Ax/$Bx'
    targets = write_targets(_threaded(command).segments[-1])
    assert len(targets) == 31


def test_the_conditional_ending_append_is_taken_out():
    """C1-2 (2f): the dead arm of the ending's append is taken out —
    ``end`` is always below the name's length, so the remainder is never
    empty and the ``else value`` arm is reached by no input."""
    source = inspect.getsource(writes._shorter_tables)
    assert 'endings.append(value + remainder)' in source
    assert 'value + remainder if remainder else value' not in source


def test_an_unknown_name_reads_alone_on_the_read_side():
    """C1-3 (3a): the read side's rule for an unknown name, kept as the row
    fsvt-unknown-empty-text had it on the tree the pass began from —
    hooks/reads.py::_variants on the kept word of C4, no name of it given,
    answers the typed text alone."""
    command = _many('A', 16) + '; tee $A/f $Zq'
    seg = _threaded(command).segments[-1]
    assert _variants('$Zq', _readings(seg, _held(seg))) == ['$Zq']


def test_a_shorter_spellings_first_reading_is_bounded():
    """C1-3 (3b): where a reference's whole spelling had no value the first
    reading is a shorter spelling's, and it is bounded like the rest — the
    ruled text V2, the kept text S1's twin through a shorter spelling: a
    word of more than 4,096 characters read through a shorter spelling
    answers nothing."""
    word = '$Dx/' + 'a' * 5000
    assert _scan_readings(word, {'D': '/nowhere-n/a'}) == []


def test_the_ladders_test_bracket_segments_get_no_table():
    """C1-1 (1b), the reading (R1) of the narrow last pass: the landed time
    test's own first form, threaded at /nowhere as its child threads it —
    the first segment whose program is the test bracket, whose words can
    name no write target, is given no table by ::_shorter_tables. On the
    unrestricted word list of the round's mark it answers the 300 tables of
    the readings (measured there 2026-12-10), the cost the landed bound
    test reads."""
    segments = _threaded(_copy_ladder(300, 30), "/nowhere").segments
    seg = next(s for s in segments if s.program == "[")
    readings = _readings(seg, _held(seg))
    assert _shorter_tables(seg, readings) == []


def test_the_readable_programs_are_those__read_reads():
    """C1-1 (1b,c): the names of the narrowing stand once and are exactly
    those ::_read reads arguments of, read off ::_read's own syntax tree —
    every text the function compares the name ``program`` with, by ``==``
    and by ``in``, the table _WHOLE_ARG_WRITERS by its value — and
    ``busybox``, which names the real program by its first argument: a name
    added to ::_read and not to the narrowing turns this test red, and a
    name taken out of the narrowing does too."""
    module = ast.parse(inspect.getsource(writes))
    funcs = {n.name: n for n in module.body if isinstance(n, ast.FunctionDef)}
    tables = {}
    for node in module.body:
        if (isinstance(node, ast.Assign)
                and isinstance(node.targets[0], ast.Name)
                and isinstance(node.value, (ast.Tuple, ast.List))
                and all(isinstance(e, ast.Constant) and isinstance(e.value, str)
                        for e in node.value.elts)):
            tables[node.targets[0].id] = [e.value for e in node.value.elts]
    read = set()
    for node in ast.walk(funcs["_read"]):
        if not (isinstance(node, ast.Compare)
                and isinstance(node.left, ast.Name)
                and node.left.id == "program"):
            continue
        for op, right in zip(node.ops, node.comparators):
            if not isinstance(op, (ast.Eq, ast.In)):
                continue
            if isinstance(right, ast.Constant) and isinstance(right.value, str):
                read.add(right.value)
            elif isinstance(right, (ast.Tuple, ast.List, ast.Set)):
                read.update(e.value for e in right.elts
                            if isinstance(e, ast.Constant)
                            and isinstance(e.value, str))
            elif isinstance(right, ast.Name) and right.id in tables:
                read.update(tables[right.id])
    narrowed = None
    for node in module.body:
        if (isinstance(node, ast.Assign)
                and getattr(node.targets[0], "id", "") == "_PROGRAMS_WITH_READ_ARGS"):
            narrowed = {e.value for e in node.value.args[0].elts}
    assert narrowed is not None, "the narrowing's names are not in the file"
    assert "_PROGRAMS_WITH_READ_ARGS" in inspect.getsource(writes._shorter_tables)
    assert narrowed == read | {"busybox"}, (sorted(narrowed), sorted(read))


def test_a_braced_name_takes_no_table_from_the_helper():
    """C1-2 (2c), the reading (R2) of the narrow last pass, the helper
    alone: the ruled text P1's own reading — the one table in which the
    short name has its value — handed to ::_shorter_tables with the ruled
    text Q3's own segment, whose name is braced, answers no table; the
    control, P1's own segment, answers the one table in which the whole
    name reads the short name's value and the letter."""
    p1 = _threaded("D=/nowhere-n/a; git rm $Dx/f.txt").segments[-1]
    q3 = _threaded("D=/nowhere-n/a; tee ${Dx}/f").segments[-1]
    reading = _readings(p1, _held(p1))
    assert _shorter_tables(q3, reading) == []
    assert _shorter_tables(p1, reading) == [
        {"D": "/nowhere-n/a", "Dx": "/nowhere-n/ax"}]


def test_the_crossing_word_answers_the_bounded_count():
    """C1-2 (2e): the one word the orchestrating session's ruling gives, laid
    in process on the ruled text Q2's own segment as the readings file's
    part 3 says — the segment's one argument replaced by the word, handed to
    ::_shorter_tables with Q2's own reading, never parsed, no hook and no
    rule, nothing run by a shell — answers the bounded count of tables (17:
    five glued names of two endings each cross to 16 by the bound, the last
    step past it keeping its sides). Under the full cross the same word
    answers 32 and past the bound 6 (measured on the mark, 2026-12-10)."""
    seg = _threaded("D=/nowhere-n/a; DX=/nowhere-n/b; tee $DXy").segments[-1]
    word = "$DXa/$DXb/$DXc/$DXd/$DXe"
    word_seg = dataclasses.replace(seg, args=(word,))
    readings = _readings(seg, _held(seg))
    assert len(_shorter_tables(word_seg, readings)) == 17


def test_the_narrowing_reads_the_programs_base_name():
    """co-final-product-450-r2-C1-2, the one reading the orchestrating
    session gave at the levelling of the narrow last pass: the ruled text
    P1's own last segment with its program written as a path, laid in
    process by dataclasses.replace — never parsed, handed to no hook and no
    rule, nothing run by a shell — and handed to ::_shorter_tables with P1's
    own reading answers the one table P1's own segment answers. The
    narrowing reads the program's base name, as ::_busybox_call reads it;
    with the name read as typed the segment is left out and answers no
    table."""
    p1 = _threaded("D=/nowhere-n/a; git rm $Dx/f.txt").segments[-1]
    by_path = dataclasses.replace(p1, program="/usr/bin/git")
    reading = _readings(p1, _held(p1))
    assert _shorter_tables(by_path, reading) == [
        {"D": "/nowhere-n/a", "Dx": "/nowhere-n/ax"}]

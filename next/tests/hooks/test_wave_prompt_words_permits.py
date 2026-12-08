"""Each way the wave-prompt words name is permitted today, each form they
forbid is not, through the real hook (ORCH-655 part (B)).

The three bullets of ``tests/lint/test_wave_prompt_words.py`` teach no permit
of their own — the words change no rule — so every cell here is green on the
round's base (34a3afae) and after it; this test ties them to the rule as it
stands. The callers are the three builders that typed the thirty refused
calls of the real wave, at the scopes ``core`` and ``extended``, in the world
``tests/hooks/test_builder_sentence_permits.py`` builds (its ``world``
fixture and makers are imported; nothing there is edited).

The runner is the hook runner in process, over the whole registry (every
rule of an install judges, ``AA_JUDGING`` naming them all): the cells must
hold with every rule judging, and in process the queued line stays one
process — the shipped launcher's own answers to the same cells are pinned
separately by the fork's probe on the same commit (measures of the round,
2026-12-05: 276 answers, each equal on c1f311cc and 34a3afae), which the
confirmer replays. As an install has, the call carries
``CLAUDE_PLUGIN_ROOT`` at the world's stand-in plugin, and the stand-in
``gate_guard`` module is given the shipped module's pure helpers
(``longest_entry`` beside them), which the read-walls row reads from a
``vsdd`` segment and the stand-in alone does not carry; the stand-in's own
PLUGIN_ROOT, tool_call and decide_tool_call stand untouched.

THE CELLS. Reading: Read, Glob and Grep of the caller's story worktree get
no decision (no rule blocks and none answers; the platform's own permission
decides — in the real leg 639 Read calls with one refused, outside the
project, and 29 Glob and 6 Grep calls, none refused by our rules); a Read
under the plugin's methods folder is ``allow`` (``plugin-read``), Grep and
Glob under that folder are ``allow`` too (``plugin-search``, the round
fix-wave-read-permits), while a Read of a plugin file outside its four
folders gets no decision. One command: the plugin's tool alone is ``allow``
and with a pipe to ``head`` is ``allow`` at the scope extended for the
three builders (``vsdd-read``, the same round) and no decision at core; one
git verb a call is ``allow`` (``git``), two joined by ``;`` get none; the
configured line after its ``cd`` is ``allow``
(``command``, with `` 2>&1 | tail -n 30`` also ``filter``), and a narrowed
or a bare test line gets none; `ls` with a redirect and `ls` joined to a git
verb get none. A move: plain ``mv``, ``cp`` and ``rm`` of a file of the
worktree are never ``allow`` (the test-writer: no decision; the implementer
and the devops: blocked by the world's write rows); the Write of a new test
file inside the test-writer's own globs is ``allow`` (``edit``); git's own
``mv`` and ``rm`` get no decision while they are no key of
``auto_allow.GIT``, and the git sentence is held at its boundaries: while
the verb is no key the clause that names it ends in `meets the ordinary
prompt`, where it is a key the verb is named among those the rule reads.

THE WORLD'S LIMITS (the probe's head, held here): the story worktree is
file-backed (no index), the world holds no red evidence, and its ``[paths]``
grant the devops no write class — so the Write cell is held for the
test-writer alone: the implementer's write of a test file answers the
world's tests-first block and the devops's the world's write-scopes block,
both the world's and not the words' (the six real moves were all typed by
test-writers). Whether a builder that reads the bullets types fewer refused
calls no test shows: only a real leg counts prompts.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_builder_sentence_permits import world  # noqa: F401
from tests.hooks.test_method_command_spelling_permits import SCOPES
from tests.lint.test_method_command_spelling import GIT_SENTENCE
from vsdd.hooks import registry
from vsdd.rules import auto_allow

#: The builders that typed the thirty refused calls of the real wave
#: (test-writer 17, implementer 9, devops 4); none a reviewer, none the main
#: session.
MY_CALLERS = (
    "vsdd-factory:test-writer",
    "vsdd-factory:implementer",
    "vsdd-factory:devops",
)

_NEXT = Path(__file__).resolve().parents[2]


def _bridge_gate_guard_helpers() -> None:
    """Give the stand-in ``gate_guard`` the pure helpers of the shipped
    module, whose absence the read-walls row meets as a rule_error on a
    ``vsdd`` segment (the shipped launcher runs the real module, the stand-in
    of the world carries only its promise). The stand-in's own PLUGIN_ROOT,
    tool_call and decide_tool_call stay: the plugin the world's cells read
    under is the stand-in's."""
    standin = sys.modules["vsdd.rules.gate_guard"]
    source = _NEXT / "plugins" / "vsdd-factory" / "py" / "vsdd" / "rules" / "gate_guard.py"
    spec = importlib.util.spec_from_file_location(
        "vsdd.rules._wpw_shipped_gate_guard", source)
    shipped = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = shipped
    spec.loader.exec_module(shipped)
    keep = {"PLUGIN_ROOT", "PLUGIN_NAME", "tool_call", "decide_tool_call", "check"}
    for name in dir(shipped):
        if name.startswith("__") or name in keep:
            continue
        if not hasattr(standin, name):
            setattr(standin, name, getattr(shipped, name))


@pytest.fixture(scope="module")
def primed(world):  # noqa: F811 - the imported fixture of the builders' world
    """The world with the files the move and read cells name in place."""
    _tmp, built = world
    for _scope, (root, worktree, _printed) in built.items():
        (worktree / "tests").mkdir(exist_ok=True)
        (worktree / "tests" / "ac1_a.py").write_text(
            "def test_ac1_a():\n    assert True\n", encoding="utf-8")
        (worktree / "tally").mkdir(exist_ok=True)
        (worktree / "tally" / "a.py").write_text("x = 1\n", encoding="utf-8")
    _bridge_gate_guard_helpers()
    return world


def _call(world_ctx, scope, caller, tool, tool_input):
    """One PreToolUse call through the real hook runner, every rule of the
    registry judging: ``("allow"|"no decision"|"blocked", detail)``."""
    tmp, built = world_ctx
    root, _worktree, _printed = built[scope]
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": tool,
        "session_id": "wpw-permits",
        "cwd": str(root),
        "permission_mode": "default",
        "agent_type": caller,
        "agent_id": "wpw-permits",
        "tool_input": tool_input,
    }
    env = {
        "VSDD_FACTORY_ROOT": str(root),
        "VSDD_EVENTS_DIR": str(Path(root) / ".factory" / "events"),
        "HOME": str(tmp),
        "CLAUDE_PLUGIN_ROOT": str(tmp / "standin-plugin"),
        "AA_JUDGING": json.dumps([entry.id for entry in registry.RULES]),
        "AA_JUDGE": "{}",
    }
    code, out, err = helpers.run_hook(
        payload, "gate", entries=list(registry.RULES), env=env)
    assert code in (0, 10), (out, err)
    if code == 10:
        return "blocked", err.strip()
    if not out.strip():
        return "no decision", None
    parsed = json.loads(out)
    specific = parsed.get("hookSpecificOutput", {})
    decision = specific.get("permissionDecision")
    if not decision:
        return "no decision", out.strip()
    return decision, specific.get("permissionDecisionReason", "")


# --- the look -----------------------------------------------------------------


@pytest.mark.parametrize("caller", MY_CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
def test_the_look_tools_of_the_worktree_get_no_decision(primed, scope, caller):
    """Read, Glob and Grep of the caller's story worktree: no rule blocks and
    none answers — the platform's own permission decides, which no test of
    this tree can hold."""
    _tmp, built = primed
    root, worktree, _printed = built[scope]
    cells = (
        ("Read", {"file_path": str(worktree / "src" / "stats.py")}),
        ("Glob", {"pattern": "**/*.py", "path": str(worktree)}),
        ("Grep", {"pattern": "x", "path": str(worktree)}),
    )
    for tool, tool_input in cells:
        mode, detail = _call(primed, scope, caller, tool, tool_input)
        assert mode == "no decision", (scope, caller, tool, mode, detail)


@pytest.mark.parametrize("caller", MY_CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
def test_a_read_of_the_plugins_methods_is_permitted(primed, scope, caller):
    """Read of a file under the plugin's methods folder: `allow`,
    `plugin-read`."""
    tmp, built = primed
    root, _worktree, _printed = built[scope]
    plugin = tmp / "standin-plugin"
    mode, detail = _call(primed, scope, caller, "Read",
                         {"file_path": str(plugin / "methods" / "tdd.md")})
    assert mode == "allow", (scope, caller, mode, detail)
    assert "plugin-read" in detail, (scope, caller, detail)


@pytest.mark.parametrize("caller", MY_CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
def test_the_search_of_the_methods_is_permitted(primed, scope, caller):
    """Grep and Glob under the plugin's methods folder: `allow`,
    `plugin-search`, at every scope — the round fix-wave-read-permits joined
    the search tools to the row (a finding of the confirm measured the tie
    again; the first bullet's `where you have them` stays the safe
    spelling)."""
    tmp, built = primed
    plugin = tmp / "standin-plugin"
    cells = (
        ("Grep", {"pattern": "green_by_design", "path": str(plugin / "methods")}),
        ("Glob", {"pattern": "*.md", "path": str(plugin / "methods")}),
    )
    for tool, tool_input in cells:
        mode, detail = _call(primed, scope, caller, tool, tool_input)
        assert mode == "allow", (scope, caller, tool, mode, detail)
        assert "plugin-search" in detail, (scope, caller, tool, detail)


@pytest.mark.parametrize("caller", MY_CALLERS)
@pytest.mark.parametrize("scope", SCOPES)
def test_a_read_outside_the_four_folders_gets_no_decision(primed, scope, caller):
    """A Read of a plugin file outside its four folders: no decision — the
    first bullet's second sentence is true, and a rule that later reads it
    turns this red and the words are read again."""
    tmp, built = primed
    root, _worktree, _printed = built[scope]
    plugin = tmp / "standin-plugin"
    mode, detail = _call(primed, scope, caller, "Read",
                         {"file_path": str(plugin / "py" / "launch.sh")})
    assert mode == "no decision", (scope, caller, mode, detail)


# --- one command ---------------------------------------------------------------


@pytest.mark.parametrize("scope", SCOPES)
def test_the_plugin_tool_alone_is_permitted(primed, scope):
    """`vsdd -C <root> config --json` alone: `allow`; with a pipe to `head`:
    `allow` at the scope extended for the three builders (`vsdd-read`, the
    round fix-wave-read-permits' tool-read text) and no decision at core —
    the words name the bare form, as the command sentence does (measured on
    34a3afae, 2026-12-05, and re-measured on the round's mark, 2026-12-06)."""
    _tmp, built = primed
    root, _worktree, _printed = built[scope]
    plain = f"vsdd -C {root} config --json"
    piped = f"vsdd -C {root} config --json | head -n 60"
    for caller in MY_CALLERS:
        mode, detail = _call(primed, scope, caller, "Bash", {"command": plain})
        assert mode == "allow", (scope, caller, mode, detail)
        mode, detail = _call(primed, scope, caller, "Bash", {"command": piped})
        if scope == "extended":
            assert mode == "allow", (scope, caller, mode, detail)
            assert "vsdd-read" in detail, (scope, caller, detail)
        else:
            assert mode == "no decision", (scope, caller, mode, detail)


@pytest.mark.parametrize("scope", SCOPES)
def test_one_git_verb_a_call_is_permitted(primed, scope):
    """`git -C <worktree> <verb>` alone: `allow`, the rule's git row; two git
    calls joined by `;`: no decision — the words' one verb a call, as the git
    sentence spells it."""
    _tmp, built = primed
    root, worktree, _printed = built[scope]
    verbs = (
        f"git -C '{worktree}' status --short",
        f"git -C '{worktree}' log -1 --format=%H",
        f"git -C '{worktree}' diff --stat",
    )
    for caller in MY_CALLERS:
        for verb in verbs:
            mode, detail = _call(primed, scope, caller, "Bash",
                                 {"command": verb})
            assert mode == "allow", (scope, caller, verb, mode, detail)
            assert detail.rstrip().endswith(": git"), (scope, caller, detail)
        joined = f"git -C '{worktree}' status --short; git -C '{worktree}' log -1 --format=%H"
        mode, detail = _call(primed, scope, caller, "Bash", {"command": joined})
        assert mode == "no decision", (scope, caller, mode, detail)


@pytest.mark.parametrize("scope", SCOPES)
def test_the_configured_line_is_permitted_and_no_lesser_form(primed, scope):
    """The configured line after `cd '<worktree>' &&`: `allow`, `command`;
    with ` 2>&1 | tail -n 30`: `allow` with the filter; a bare `pytest -q`
    and `python -m pytest -q` after the same `cd`: no decision."""
    _tmp, built = primed
    root, worktree, printed = built[scope]
    for caller in MY_CALLERS:
        whole = f"cd '{worktree}' && {printed}"
        mode, detail = _call(primed, scope, caller, "Bash", {"command": whole})
        assert mode == "allow" and ": command" in detail, (scope, caller, detail)
        filtered = f"cd '{worktree}' && {printed} 2>&1 | tail -n 30"
        mode, detail = _call(primed, scope, caller, "Bash", {"command": filtered})
        assert mode == "allow" and ": command, filter" in detail, (
            scope, caller, detail)
        for lesser in (f"cd '{worktree}' && pytest -q",
                       f"cd '{worktree}' && python -m pytest -q"):
            mode, detail = _call(primed, scope, caller, "Bash",
                                 {"command": lesser})
            assert mode == "no decision", (scope, caller, lesser, mode, detail)


@pytest.mark.parametrize("scope", SCOPES)
def test_redirects_and_compounds_of_the_look_get_no_decision(primed, scope):
    """`ls <worktree> 2>/dev/null` and `ls <worktree> && git -C <worktree>
    status --short`: no decision — the words say redirect and join nothing,
    and the rule indeed reads neither."""
    _tmp, built = primed
    root, worktree, _printed = built[scope]
    for caller in MY_CALLERS:
        for command in (f"ls '{worktree}' 2>/dev/null",
                        f"ls '{worktree}' && git -C '{worktree}' status --short"):
            mode, detail = _call(primed, scope, caller, "Bash",
                                 {"command": command})
            assert mode == "no decision", (scope, caller, command, mode, detail)


# --- a move ---------------------------------------------------------------------


@pytest.mark.parametrize("scope", SCOPES)
def test_a_plain_move_gets_never_an_allow(primed, scope):
    """Plain `mv`, `cp` and `rm` of a file of the worktree, from the root
    with absolute paths and after the worktree's own `cd`: never `allow` —
    the test-writer gets no decision, the implementer and the devops a block
    by the world's write rows (say which). A rule that later reads a plain
    `mv` turns this red and the third bullet is read again."""
    _tmp, built = primed
    root, worktree, _printed = built[scope]
    absolute = {
        "mv": f"mv {worktree}/tests/ac1_a.py {worktree}/tests/test_ac1_a.py",
        "cp": f"cp {worktree}/tests/ac1_a.py {worktree}/tests/test_ac1_a.py",
        "rm": f"rm {worktree}/tests/ac1_a.py",
    }
    own_cd = {
        "mv": "mv tests/ac1_a.py test_ac1_a.py",
        "cp": "cp tests/ac1_a.py test_ac1_a.py",
        "rm": "rm tests/ac1_a.py",
    }
    seen = {}
    for caller in MY_CALLERS:
        for program, command in absolute.items():
            mode, detail = _call(primed, scope, caller, "Bash",
                                 {"command": command})
            seen[(caller, program, "root")] = mode
            assert mode != "allow", (scope, caller, command, detail)
        for program, command in own_cd.items():
            cd_form = f"cd '{worktree}' && {command}"
            mode, detail = _call(primed, scope, caller, "Bash",
                                 {"command": cd_form})
            seen[(caller, program, "cd")] = mode
            assert mode != "allow", (scope, caller, cd_form, detail)
    for (caller, program, standpoint), mode in seen.items():
        if caller.endswith("test-writer"):
            assert mode == "no decision", (scope, caller, program, standpoint, mode)


@pytest.mark.parametrize("scope", SCOPES)
def test_the_write_of_a_new_test_file_is_permitted(primed, scope):
    """The way the third bullet names: the Write of a new test file inside
    the test-writer's own globs: `allow`, `edit`. Held for the test-writer
    alone: the world's `[paths]` grant no write class to the devops and hand
    the implementer's source writes to the world's tests-first row, so a
    write by either answers a block that is the world's and not the words'
    (the six real moves were all typed by test-writers)."""
    _tmp, built = primed
    root, worktree, _printed = built[scope]
    caller = "vsdd-factory:test-writer"
    target = worktree / "tests" / "test_ac1_new.py"
    mode, detail = _call(primed, scope, caller, "Write",
                         {"file_path": str(target), "content": "x = 1\n"})
    assert mode == "allow", (scope, mode, detail)
    assert detail.rstrip().endswith(": edit"), (scope, detail)


@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("verb,form", (
    ("mv", "git -C '{wt}' mv tests/ac1_a.py tests/test_ac1_a.py"),
    ("rm", "git -C '{wt}' rm -f tests/ac1_a.py"),
))
def _sentence_pieces(verb: str) -> list[str]:
    """The comma-separated pieces of the ``GIT_SENTENCE`` clause that holds
    the backticked verb: the sentence is read at its ``;`` and ``,``
    boundaries, never compared byte for byte."""
    for clause in GIT_SENTENCE.split(";"):
        if f"`{verb}`" in clause:
            return [piece.strip() for piece in clause.split(",")]
    raise AssertionError(f"`{verb}` stands in no clause of: {GIT_SENTENCE}")


@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("verb,form", (
    ("mv", "git -C '{wt}' mv tests/ac1_a.py tests/test_ac1_a.py"),
    ("rm", "git -C '{wt}' rm -f tests/ac1_a.py"),
))
def test_git_own_way_names_a_true_sentence(primed, scope, verb, form):
    """Git's own verbs, read from the rule's table so the cell is true on
    this base and on a tree that holds fix-git-write-rows: while the verb is
    no key of ``auto_allow.GIT`` the test-writer's call gets no decision and
    the clause of the git sentence that holds the verb ends in `meets the
    ordinary prompt`; where it is a key, the row's permit is that unit's own
    test's, and this cell holds that the sentence names the verb among the
    verbs the approval rule reads, before any `and another verb`. Either way
    the third bullet points at a true sentence."""
    _tmp, built = primed
    root, worktree, _printed = built[scope]
    caller = "vsdd-factory:test-writer"
    command = form.replace("{wt}", str(worktree))
    mode, detail = _call(primed, scope, caller, "Bash", {"command": command})
    pieces = _sentence_pieces(verb)
    at = next(i for i, piece in enumerate(pieces) if f"`{verb}`" in piece)
    if verb in auto_allow.GIT:
        # the verb's permit is fix-git-write-rows' own test's business; the
        # sentence must name the verb among those the rule reads
        reads = next(i for i, piece in enumerate(pieces)
                     if piece.startswith("the approval rule reads"))
        another = next((i for i, piece in enumerate(pieces)
                        if piece.startswith("and another verb")), len(pieces))
        assert reads < at < another, (scope, verb, pieces)
    else:
        assert mode == "no decision", (scope, verb, mode, detail)
        tail = ", ".join(pieces[at:])
        assert tail.rstrip(".").endswith("meets the ordinary prompt"), (
            scope, verb, tail)

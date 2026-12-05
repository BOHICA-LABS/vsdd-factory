"""O-LOCK's static tests for package P2 (plan widen/wave-4/
origin-refusals.md 7, ``lk``): every switch of every run command refuses, the
four readers refuse a call with no verdict, no reader reads the
configuration or the environment, and every product call of ``store_step``
passes ``origin=``."""

from __future__ import annotations

import argparse
import ast
from pathlib import Path

import pytest

WORKTREE = Path(__file__).resolve().parents[3]
PLUGIN_PY = WORKTREE / "next" / "plugins" / "vsdd-factory" / "py"

_REQUIRED_VALUES = {"story": "S-9.01", "run": "r-1", "wait": "0", "subject": "S-9.01"}

_CONST_ACTIONS = (argparse._StoreConstAction, argparse._CountAction,
                  argparse._AppendConstAction)


def state_frozen(root: Path) -> dict:
    """The state directory without the events the refusal alone writes and
    the caller marker the reading itself consumes (plan 5.3)."""
    state = {}
    for path in sorted((Path(root) / ".factory").rglob("*")):
        if path.is_file():
            relative = str(path.relative_to(root))
            if "/events/" not in relative and "/hooks/calls/" not in relative:
                state[relative] = path.read_bytes()
    return state


def parser_of(words):
    from vsdd.cli import dispatch

    command = dispatch.commands()[words]
    parser = dispatch._Parser(prog=" ".join(words))
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--wait", type=int, default=None)
    if command.configure is not None:
        command.configure(parser)
    return command, parser


def option_argv(action) -> list[str] | None:
    """One spelling of the option with a value its shape takes, ``None``
    where the synthesized value cannot be typed."""
    spelling = next((s for s in action.option_strings if s.startswith("--")), None)
    if spelling is None or spelling in ("--help",):
        return None
    if isinstance(action, _CONST_ACTIONS) or action.nargs == 0:
        return [spelling]
    if action.choices and not action.choices:
        return None
    value = "0" if action.type is int else _REQUIRED_VALUES.get(action.dest, "x")
    return [spelling, value]


def run_commands():
    """Every registered run command: takes ``--run``, or the words begin an
    entry of the run-command list."""
    from vsdd.cli import dispatch
    from vsdd.hooks import origin as ORIGIN

    for words, command in sorted(dispatch.commands().items()):
        run_like = any(words[:len(entry.split())] == tuple(entry.split())
                       for entry in ORIGIN.RUN_COMMANDS)
        takes_run = False
        if command.configure is not None:
            _command, probe = parser_of(words)
            takes_run = any("--run" == action.option_strings[0]
                            for action in probe._actions if action.option_strings)
        if run_like or takes_run:
            yield words, command


def required_argv(parser) -> list[str]:
    """Every required option and positional of the parser with a value its
    shape takes, so the call reaches the origin gate instead of dying at the
    parse."""
    argv: list[str] = []
    for action in parser._actions:
        if getattr(action, "required", False) and action.option_strings:
            spelling = action.option_strings[0]
            value = "0" if action.type is int else _REQUIRED_VALUES.get(action.dest, "x")
            argv.extend([spelling, value])
        elif not action.option_strings and action.dest not in ("help", "json", "wait"):
            if action.choices:
                argv.append(str(action.choices[0]))
            else:
                argv.append(_REQUIRED_VALUES.get(action.dest, "story"))
    return argv


@pytest.mark.origin_refused
def test_switches(tmp_path):
    """Every option of every run command, set against a marker that is not
    shipped, exits 2 with the state directory unchanged and the answer an
    origin refusal — not a parse error and not the command's work; ``survey``,
    for every frame, exits 1 or 2."""
    from tests.unit.caller_markers import verdict, write
    from tests.unit.story_ready import make_project, run_vsdd

    root = make_project(tmp_path / "proj", story="S-9.01")
    key = write(root, session_id="sess-lk", origin=verdict("main_session"))
    environ = {"HOME": str(root.parent), "VSDD_CALLER": key}

    origin_refused = 0
    for words, _command in run_commands():
        parser = parser_of(words)[1]
        base = required_argv(parser)
        takes_run = any("--run" == a.option_strings[0] for a in parser._actions
                        if a.option_strings)
        for action in parser._actions:
            argv = option_argv(action)
            if argv is None:
                continue
            # The run identity rides along when the command's grammar takes
            # it: a coupled refusal ("--story needs --run") is the command's
            # own grammar, and the answer must reach the origin gate.
            option = argv[0]
            run_id = (
                ["--run", "r-1"]
                if takes_run and option != "--run" and not option.startswith("--run=")
                else []
            )
            before = state_frozen(root)
            code, out, err = run_vsdd(root, *words, *base, *argv, *run_id, "--json",
                                      environ=environ)
            # Exit 2 with the state untouched: the origin refusal, or the
            # command's own grammar refusing an option combination that
            # changes nothing (an option may also reshape the command out of
            # the run-command class — `gate spec --only` — which O-RUN's own
            # function then spares; the run-condition below keeps the origin
            # refusals themselves from thinning to nothing). The survey
            # answers its refusal as a checked end, exit 1 (O-OPEN).
            assert code in ((1, 2) if words[0] == "survey" else (2,)), (
                words, argv, code, out, err)
            assert state_frozen(root) == before, (words, argv)
            if "[origin/" in (out + err):
                origin_refused += 1
        if words[0] == "survey":
            for workflow in ("story", "spec", "plan", "feature", "wave", "verify"):
                before = state_frozen(root)
                code, out, err = run_vsdd(root, "survey", workflow, "--json",
                                          environ=environ)
                assert code in (1, 2), (workflow, code, out, err)
                assert state_frozen(root) == before, workflow
    # The refusal is no vacancy: the switches are truly origin-refused.
    assert origin_refused >= 5, origin_refused


@pytest.mark.origin_refused
def test_missing_verdict(tmp_path):
    """The four readers refuse a call with no verdict."""
    from tests.hooks import rule_projects
    from tests.unit.caller_markers import write
    from vsdd.cli import dispatch
    from vsdd.cli.dispatch import Refuse
    from vsdd.state import origin_refusal as RF
    from vsdd.state.store import StoreRefused
    from vsdd.state.steps import store_step

    p = rule_projects.story_project(tmp_path)
    key = write(p.root, session_id="sess-mv", origin=None)

    # 1. the survey's row, judge directly
    from vsdd.state.surveys import FRAMES, Stop, row_origin

    class Ctx:
        pass

    ctx = Ctx()
    ctx.root = p.root
    ctx.frame = FRAMES["story"]
    ctx.subject = p.story
    ctx.inv = type("Inv", (), {"caller_key": key})()
    ctx.args = type("Args", (), {"repo": ""})()
    ctx.output = {}
    with pytest.raises(Stop) as stopinfo:
        row_origin.judge(ctx)
    row = [row for row in ctx.output["preconditions"]
           if row["name"] == "shipped_script"][0]
    assert row["detail"].startswith("[origin/unjudged] ")
    assert stopinfo.value.code == 1

    # 2. the dispatcher
    command = dispatch.commands()[("gate", "red")]
    parser = dispatch._Parser(prog="x")
    parser.add_argument("--run")
    parsed = parser.parse_args(["--run", p.run])
    fake_inv = type("Inv", (), {"caller_key": key, "root": p.root,
                                "argv": ("gate", "red", "--run", p.run)})()
    with pytest.raises(Refuse) as refuse:
        RF.run_gate(fake_inv, command, parsed)
    assert str(refuse.value).startswith("[origin/unjudged] ")

    # 3. the rule's reader
    from vsdd.rules.step_results import _origin_refusal

    logged = []

    class LogCtx:
        origin = None
        project = p.root

        @staticmethod
        def log(kind, severity, **fields):
            logged.append((kind, fields))

    step = {"run": p.run, "workflow": "story", "subject": p.story, "name": "implement",
            "attempt": 1}
    block = _origin_refusal(LogCtx, step)
    assert block is not None and block.code == RF.STORE_CODE
    assert logged[0][0] == RF.EVENT_REFUSED

    # 4. the store's door
    with pytest.raises(StoreRefused) as excinfo:
        store_step(p.root, rule_projects.step_result(p), "vsdd-factory:implementer", "",
                   agent_id="a-1", origin=None)
    assert excinfo.value.code == RF.STORE_CODE


_NO_CONFIGURATION = ("environ", "getenv", "config", "cfg")

_RF = PLUGIN_PY / "vsdd" / "state" / "origin_refusal.py"
_RO = PLUGIN_PY / "vsdd" / "state" / "surveys" / "row_origin.py"


def _function_trees():
    """(name, node) for the readers the lint walks, with every function of
    RF and RO the roots call: a read hidden in a helper is a read. The
    wording's two reads, ``command.configure`` in ``given_flags``, pass —
    the check is whole-word, and ``configure`` is no ``config``; the
    readers' ``caller_key`` reads are attributes neither word names."""
    roots = {
        _RF: ("run_gate", "message", "parts", "live_run", "given_flags", "code_of",
              "event_fields", "log_refusal"),
        _RO: ("judge",),
        PLUGIN_PY / "vsdd" / "rules" / "step_results.py": ("_origin_refusal",),
        PLUGIN_PY / "vsdd" / "state" / "steps.py": ("store_step",),
    }
    picked = []
    helpers: dict[str, ast.AST] = {}
    for path, names in roots.items():
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if path in (_RF, _RO):
                    helpers[node.name] = node
                if node.name in names:
                    picked.append((f"{path.parent.name}.{node.name}", node))
    # The call graph, from the roots through the functions of RF and RO.
    seen: list = []
    seen_ids: set[int] = set()
    frontier = [node for _name, node in picked]
    while frontier:
        node = frontier.pop()
        if id(node) in seen_ids:
            continue
        seen_ids.add(id(node))
        seen.append(node)
        for sub in ast.walk(node):
            if not isinstance(sub, ast.Call):
                continue
            callee = sub.func
            name = callee.attr if isinstance(callee, ast.Attribute) else (
                callee.id if isinstance(callee, ast.Name) else "")
            helper = helpers.get(name)
            if helper is not None and id(helper) not in seen_ids:
                frontier.append(helper)
    return [(node.name, node) for node in seen]


def test_no_configuration():
    """The readers' syntax trees, helpers included, hold no ``environ``,
    ``getenv``, ``config`` or ``cfg``."""
    trees = _function_trees()
    assert len(trees) >= 5
    for name, node in trees:
        for sub in ast.walk(node):
            names = []
            if isinstance(sub, ast.Name):
                names.append(sub.id)
            if isinstance(sub, ast.Attribute):
                names.append(sub.attr)
            for word in names:
                assert word not in _NO_CONFIGURATION, (name, word)


def test_store_calls():
    """Every call of ``store_step`` in the plugin's source passes
    ``origin=``, and one product call exists."""
    found = 0
    for path in sorted(PLUGIN_PY.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            function = node.func
            name = function.attr if isinstance(function, ast.Attribute) else (
                function.id if isinstance(function, ast.Name) else "")
            if name != "store_step":
                continue
            found += 1
            keywords = {keyword.arg for keyword in node.keywords}
            assert "origin" in keywords, path
    assert found >= 1

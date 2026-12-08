"""The round fix-gate-guard-blocks: the gate guard's ``not_alone`` block for
the joined driver and approval lines of the main session (ORCH-530 part (h),
ORCH-531), and the uv runners judged behind their own options (ORCH-1029).
ORCH-1030 is words of the rule's page alone and holds no test here.

Every form is text handed to the real hook runner (``hooks.main.run``, mode
``gate``, the whole registry); nothing is executed and no session is started.
"""

from __future__ import annotations

import json
import re
import shlex

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env

_TAG = "gate-guard"
_TAG_RE = re.compile(rf"{_TAG}/[a-z_]+")


def answer(root, cwd, command, agent="", agent_id="agent-1", permission_mode=None):
    """One whole-registry gate call: (exit code, tags, decision, reason)."""
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(cwd)
    payload["tool_input"] = {"command": command}
    if permission_mode is not None:
        payload["permission_mode"] = permission_mode
    if agent:
        payload["agent_type"] = agent
        payload["agent_id"] = agent_id
    else:
        payload.pop("agent_type", None)
        payload.pop("agent_id", None)
    code, out, err = helpers.run_hook(payload, "gate", env=base_env(root))
    tags = sorted(set(_TAG_RE.findall(err + out)))
    decision = ""
    reason = ""
    if out.strip():
        try:
            spec = json.loads(out).get("hookSpecificOutput") or {}
            decision = spec.get("permissionDecision") or ""
            reason = spec.get("permissionDecisionReason") or ""
            rewritten = json.dumps(spec.get("updatedInput") or {})
            if "VSDD_CALLER" in rewritten:
                tags = tags + ["marker"]
        except ValueError:
            pass
    if not reason:
        # a block's message rides the stderr report ("Why: ..."), not stdout
        for line in err.splitlines():
            if line.startswith("Why: "):
                reason = line[len("Why: "):]
                break
    for line in err.splitlines():
        if line.startswith("Instead: "):
            reason = f"{reason} {line[len('Instead: '):]}" if reason \
                else line[len("Instead: "):]
            break
    return code, tags, decision, reason


@pytest.fixture(scope="module")
def bare(tmp_path_factory):
    return helpers.make_project(tmp_path_factory.mktemp("blocks-bare"))


@pytest.fixture(scope="module")
def story(tmp_path_factory):
    from tests.hooks import rule_projects

    return rule_projects.story_project(tmp_path_factory.mktemp("blocks-story"))


MAIN = ("", "main")
IMPLEMENTER = ("vsdd-factory:implementer", "implementer")
SCENARIO = ("vsdd-factory:scenario-reviewer", "scenario")
HOLDOUT = ("vsdd-factory:holdout-evaluator", "holdout")
CLERK = ("vsdd-factory:clerk", "clerk")


# --- ORCH-530 (h) + ORCH-531 (i): the joined lines are refused not_alone --------

DRIVER_SPELLINGS = [
    "vsdd driver on && vsdd status --json",
    "vsdd driver on; vsdd status --json",
    "vsdd driver on 2>&1",
    "vsdd driver on | tail -5",
    "vsdd driver on; echo $?",
    "cd /tmp && vsdd driver on",
    "vsdd status --json && vsdd driver on",
    "vsdd driver pause D-1 && vsdd status --json",
    "vsdd driver pause D-1; vsdd status --json",
    "vsdd driver pause D-1 | tail -5",
]

APPROVAL_SPELLINGS = [
    "vsdd validate '<brief>' --json && vsdd checkpoint brief --json",
    "vsdd checkpoint brief --json; vsdd status --json",
    "vsdd checkpoint brief --json || true",
    "vsdd new brief x && vsdd status",
    "vsdd review prepare --story S-1 && vsdd status",
]

WALKED_SPELLINGS = [
    "(vsdd driver on && vsdd status --json)",
    "bash -c 'vsdd driver on && vsdd status --json'",
    "(vsdd driver pause D-1; vsdd status --json)",
    "(vsdd checkpoint brief --json || true)",
    "bash -c \"vsdd validate 'x' --json && vsdd checkpoint brief --json\"",
]

LINE_OF = {
    "vsdd driver on && vsdd status --json": "vsdd driver on",
    "vsdd driver on; vsdd status --json": "vsdd driver on",
    "vsdd driver on 2>&1": "vsdd driver on",
    "vsdd driver on | tail -5": "vsdd driver on",
    "vsdd driver on; echo $?": "vsdd driver on",
    "cd /tmp && vsdd driver on": "vsdd driver on",
    "vsdd status --json && vsdd driver on": "vsdd driver on",
    "vsdd driver pause D-1 && vsdd status --json": "vsdd driver pause D-1",
    "vsdd driver pause D-1; vsdd status --json": "vsdd driver pause D-1",
    "vsdd driver pause D-1 | tail -5": "vsdd driver pause D-1",
    "vsdd validate '<brief>' --json && vsdd checkpoint brief --json":
        "vsdd checkpoint brief --json",
    "vsdd checkpoint brief --json; vsdd status --json":
        "vsdd checkpoint brief --json",
    "vsdd checkpoint brief --json || true": "vsdd checkpoint brief --json",
    "vsdd new brief x && vsdd status": "vsdd new brief x",
    "vsdd review prepare --story S-1 && vsdd status": "vsdd review prepare --story S-1",
    "(vsdd driver on && vsdd status --json)": "vsdd driver on",
    "bash -c 'vsdd driver on && vsdd status --json'": "vsdd driver on",
    "(vsdd driver pause D-1; vsdd status --json)": "vsdd driver pause D-1",
    "(vsdd checkpoint brief --json || true)": "vsdd checkpoint brief --json",
    "bash -c \"vsdd validate 'x' --json && vsdd checkpoint brief --json\"":
        "vsdd checkpoint brief --json",
}


@pytest.mark.parametrize("command", DRIVER_SPELLINGS + APPROVAL_SPELLINGS + WALKED_SPELLINGS)
def test_joined_line_refused_not_alone(bare, command):
    """Each joined spelling is refused, code not_alone, the Instead line
    naming the judged segment's line as typed (ORCH-530 (h), ORCH-531)."""
    code, tags, _decision, reason = answer(bare, bare, command)
    assert code == 10, (command, tags)
    assert f"{_TAG}/not_alone" in tags, (command, tags, reason)
    assert LINE_OF[command] in reason, (command, reason)


@pytest.mark.parametrize("command", DRIVER_SPELLINGS + APPROVAL_SPELLINGS)
def test_implementer_and_clerk_answer_as_on_the_base(bare, command):
    """The implementer's and the clerk's answers are the base's for every
    joined spelling, tag for tag: the implementer's calls outside its groups
    are `not_granted` alone (ORCH-530 (c): a driver line is blocked only
    where the row grants it, so no not_alone rides beside the refusal), and
    the clerk's joined command is `tool_only` alone."""
    code, tags, _decision, _reason = answer(bare, bare, command, agent=IMPLEMENTER[0])
    assert tags == [f"{_TAG}/not_granted"], (command, tags)
    assert code == 10, (command, tags)
    code, tags, _decision, _reason = answer(bare, bare, command, agent=CLERK[0])
    assert tags == [f"{_TAG}/tool_only"], (command, tags)
    assert code == 10, (command, tags)


# --- the lines that are not blocked -------------------------------------------------

def test_plain_driver_line_keeps_marker_and_ask(bare):
    code, tags, decision, _reason = answer(bare, bare, "vsdd driver on")
    assert code == 0, tags
    assert "marker" in tags, tags
    assert decision == "ask", tags


def test_plain_approval_line_keeps_marker_and_ask(bare):
    code, tags, decision, _reason = answer(bare, bare, "vsdd checkpoint brief --json")
    assert code == 0, tags
    assert "marker" in tags, tags
    assert decision == "ask", tags


@pytest.mark.parametrize("command", [
    "vsdd driver off && vsdd status",
    "vsdd status --json | head -40",
    "vsdd validate x --json && vsdd status",
    "vsdd driver on --help",
    "vsdd status -h && vsdd status",
    "echo 'run vsdd driver on now'",
])
def test_joined_forms_that_pass(bare, command):
    code, tags, _decision, _reason = answer(bare, bare, command)
    assert code == 0, (command, tags)
    assert not [t for t in tags if t.startswith(f"{_TAG}/")], (command, tags)


def test_a_substituted_driver_line_runs_so_it_is_refused(bare):
    """The substitution's interior the reader reads is a judged segment that
    runs: the ruling's refused class, unlike a quoted mention."""
    code, tags, _decision, _reason = answer(bare, bare, 'echo "$(vsdd driver on)"')
    assert code == 10, tags
    assert f"{_TAG}/not_alone" in tags, tags


# --- ORCH-530 (1): a help spelling is spared -----------------------------------------

HELP_SPELLINGS = [
    "vsdd driver on -h | head",
    "vsdd checkpoint brief -h | head -20",
    "vsdd driver pause D-1 --help && vsdd status",
]


@pytest.mark.parametrize("command", HELP_SPELLINGS)
def test_a_help_spelling_is_not_blocked(bare, command):
    """A segment with ``-h`` or ``--help`` runs nothing the marker or the
    ask is owed to (the tool's parser prints help and exits): the joined
    form is not blocked."""
    code, tags, _decision, _reason = answer(bare, bare, command)
    assert code == 0, (command, tags)
    assert not [t for t in tags if t.startswith(f"{_TAG}/")], (command, tags)


# --- ORCH-530 (2): the Instead line names the line as typed --------------------------

AS_TYPED = [
    ("vsdd defer add --title 'Fix the bug' --json && vsdd status",
     "vsdd defer add --title 'Fix the bug' --json"),
    ("vsdd new brief 'my brief' && vsdd status", "vsdd new brief 'my brief'"),
    ("{ vsdd driver on; vsdd status --json; }", "vsdd driver on"),
    ("time vsdd driver on", "vsdd driver on"),
    ("nohup vsdd driver on", "vsdd driver on"),
    ("env X=1 vsdd checkpoint brief --json", "vsdd checkpoint brief --json"),
]

_INSTEAD_RE = re.compile(r"Run `([^`]*)` as one Bash call")


@pytest.mark.parametrize("command,expected", AS_TYPED)
def test_the_instead_line_names_the_line_as_typed(bare, command, expected):
    """The remedy names the line as typed — the segment's own words, joined,
    quoting restored, wrappers dropped — and the line it names, played back
    through the hook as the main session, is one plain call: exit 0, the
    ask, the marker."""
    code, tags, _decision, reason = answer(bare, bare, command)
    assert code == 10, (command, tags)
    assert f"{_TAG}/not_alone" in tags, (command, tags, reason)
    found = _INSTEAD_RE.search(reason)
    assert found is not None, reason
    assert found.group(1) == expected, (command, found.group(1), expected)
    back_code, back_tags, back_decision, _r = answer(bare, bare, found.group(1))
    assert back_code == 0, (found.group(1), back_tags)
    assert back_decision == "ask", (found.group(1), back_decision)
    assert "marker" in back_tags, (found.group(1), back_tags)


# --- the agent bound -----------------------------------------------------------------

def test_an_agents_joined_granted_call_answers_as_on_the_base(bare):
    """The ask is the main session's alone: an agent's joined call that its
    row grants runs as on the base, no not_alone beside the grant."""
    code, tags, _decision, _reason = answer(
        bare, bare, "vsdd gate green --story S-1 && vsdd status",
        agent=IMPLEMENTER[0])
    assert code == 0, tags
    assert not [t for t in tags if t.startswith(f"{_TAG}/")], tags


ASKED_SAMPLES = [
    # the asked class is read from the table the gate decides by (ORCH-531,
    # way (A)): no second list — granted to the main row, no `read` group.
    # `checkpoint brief` and `new brief` are `author`; `doctor` and
    # `events` are `operator`; `sync`, `note` and `status --fix` are
    # `author`; the six-line list of the first round held four of these six.
    "checkpoint brief",
    "new brief",
    "doctor",
    "events",
    "sync",
    "status --fix",
]


def test_the_asked_class_is_read_from_the_callers_table():
    """Every sampled asked line is granted to the main row by the
    ``[callers]`` table the gate decides by, with no ``read`` group — the
    property ``_asked_alone`` decides by, the table's own reading, no second
    list."""
    from vsdd.hooks import policy
    from vsdd.rules.gate_guard import ToolCall, decide_tool_call

    row = policy.tables().row("")
    walls = policy.tables().walls
    for line in ASKED_SAMPLES:
        tokens = line.split()
        at = next((i for i, tok in enumerate(tokens) if tok.startswith("--")),
                  len(tokens))
        call = ToolCall(words=tuple(tokens[:at]), flags=tuple(tokens[at:]),
                        option="", cut=False)
        decision = decide_tool_call(call, row, walls)
        assert decision.verdict == "granted", (line, decision)
        assert "read" not in decision.groups, (line, decision)


# --- ORCH-1029: the uv runners -------------------------------------------------------

UV_RUNNERS = [
    lambda call: f"uv run {call}",
    lambda call: f"uv run --no-sync {call}",
    lambda call: f"uv run --quiet --project . {call}",
    lambda call: f"env uv run {call}",
    lambda call: f"(uv run {call})",
    lambda call: f"uvx {call}",
    lambda call: f"uv tool run {call}",
]

JUDGED_CALLS = [
    "vsdd decide D-1 yes",
    "vsdd config set paths.source src",
    "vsdd gate release --run r-1",
    "vsdd status --fix",
    "vsdd status",
    "claude plugin disable vsdd-factory",
]


def _cell(project, cwd, command, agent):
    code, tags, decision, _reason = answer(project, cwd, command, agent=agent)
    blocks_only = [t for t in tags if t != "marker"]
    return f"{code}:{','.join(blocks_only)}"


@pytest.mark.parametrize("agent", [MAIN, IMPLEMENTER, SCENARIO, HOLDOUT],
                         ids=["main", "impl", "scen", "hold"])
@pytest.mark.parametrize("call", JUDGED_CALLS)
@pytest.mark.parametrize("wrap", UV_RUNNERS, ids=[
    "run", "run-no-sync", "run-quiet", "env", "subshell", "uvx", "tool-run"])
def test_judged_call_behind_its_runner_equals_the_plain_twin(bare, story, wrap, call, agent):
    """Behind `uv run`, `uvx` and `uv tool run` the words from the program
    word on are judged as a segment whose program is that word: the runner
    form's exit code equals the plain twin's, asked in the same test, and its
    block tags hold the twin's every block, in the bare project and in the
    story project. A behind tag the twin lacks can only be `not_alone`."""
    for name, root in (("bare", bare), ("story", story.root)):
        behind_code, behind_tags, _decision, _reason = answer(
            root, root, wrap(call), agent=agent[0])
        plain_code, plain_tags, _decision, _reason = answer(
            root, root, call, agent=agent[0])
        behind = [t for t in behind_tags if t != "marker"]
        plain = [t for t in plain_tags if t != "marker"]
        for tag in plain:
            assert tag in behind, (name, agent[1], call, wrap(call), plain, behind)
        extras = [t for t in behind if t not in plain]
        assert extras in ([], [f"{_TAG}/not_alone"]), (
            name, agent[1], call, wrap(call), plain, behind)
        if extras:
            # the asked call behind the runner is refused not_alone where the
            # plain twin — one plain call — keeps the marker's ask: the same
            # judgment, the form alone deciding it
            assert behind_code == 10 and plain_code == 0, (
                name, agent[1], call, wrap(call), plain_code, behind_code)
        else:
            assert behind_code == plain_code, (name, agent[1], call, wrap(call))


def test_the_refused_plain_twins_of_the_u_v_forms_are_refused(bare):
    """The spine of the equality above, named: behind the runner the main
    session's refused calls keep the code their plain twins carry."""
    wanted = {
        "vsdd decide D-1 yes": f"{_TAG}/person_only",
        "vsdd config set paths.source src": f"{_TAG}/person_only",
        "vsdd gate release --run r-1": f"{_TAG}/not_granted",
        "claude plugin disable vsdd-factory": f"{_TAG}/claude_cli",
    }
    for call, code in wanted.items():
        _code, tags, _decision, _reason = answer(bare, bare, f"uv run {call}")
        assert code in tags, (call, tags)


WRITE_FORMS = [
    ("uv run rm -rf .claude", "rm -rf .claude"),
    ("uv run bash -c 'rm -rf .claude'", "bash -c 'rm -rf .claude'"),
    ("(uv run bash -c 'rm -rf .claude')", "(rm -rf .claude)"),
]


def test_write_side_judged_behind_the_runner(bare):
    """The write check reads the runner's program word and its shell string:
    `uv run rm -rf .claude` answers what `rm -rf .claude` answers."""
    for behind_text, plain_text in WRITE_FORMS:
        behind = _cell(bare, bare, behind_text, "")
        plain = _cell(bare, bare, plain_text, "")
        assert behind == plain, (behind_text,)
        assert "gate-guard/settings_unmeasured" in behind, (behind_text, behind)


NEVER_WIDER = [
    ("uv run pytest -q", "pytest -q"),
    ("uv run --no-sync python tools/check.py", "python tools/check.py"),
    ("uvx ruff check", "ruff check"),
    ("uv tool run ruff check", "ruff check"),
]


def test_lines_that_start_no_judged_call_answer_as_without_the_runner(bare):
    """A uv line whose program word starts no judged call answers as on the
    base, cell for cell: what it answers with the runner's words taken out,
    and that answer passes."""
    for behind_text, plain_text in NEVER_WIDER:
        behind = _cell(bare, bare, behind_text, "")
        plain = _cell(bare, bare, plain_text, "")
        assert behind == plain, (behind_text,)
        assert behind.startswith("0:"), (behind_text, behind)


REFUSED_BEHIND_THE_RUNNER_KEEP_THEIR = [
    ("uv run bash -c 'vsdd decide D-1 yes'", "gate-guard/person_only"),
    ("uv run python -m vsdd status", "gate-guard/tool_bypass"),
]


def test_forms_the_rule_refuses_today_keep_their_codes(bare):
    for text, code in REFUSED_BEHIND_THE_RUNNER_KEEP_THEIR:
        _code, tags, _decision, _reason = answer(bare, bare, text)
        assert code in tags, (text, tags)


def test_other_runners_stay_on_the_open_list(bare):
    """`pipx run` and `npx` are other programs' runners: they answer as on
    the base (no gate-guard tag, nothing runs)."""
    for text in ("pipx run vsdd decide D-1 yes", "npx claude plugin disable vsdd-factory"):
        code, tags, _decision, _reason = answer(bare, bare, text)
        assert code == 0, (text, tags)
        assert not [t for t in tags if t.startswith(f"{_TAG}/")], (text, tags)


# --- the asked ladder, the mode and the strength (fix-gate-guard-blocks-C1-2) --------

JOINED_APPROVAL = "vsdd validate x --json && vsdd checkpoint brief --json"


@pytest.fixture()
def tuned(tmp_path_factory):
    """A fresh project per test: the auto-allow table each test writes is
    its own, not the module's shared project's."""
    return helpers.make_project(tmp_path_factory.mktemp("blocks-tuned"))


def _write_auto_allow(root, body):
    (root / ".factory" / "factory.toml").write_text(
        "schema = 1\n\n[hooks.rules.auto-allow]\n" + body, encoding="utf-8")


def test_at_scope_core_the_joined_approval_passes(tuned):
    """At the auto-allow scope `core` the plain call is permitted, so
    nothing is lost to joining: the joined approval passes."""
    _write_auto_allow(tuned, 'scope = "core"\n')
    code, tags, _decision, _reason = answer(tuned, tuned, JOINED_APPROVAL)
    assert code == 0, tags
    assert not [t for t in tags if t.startswith(f"{_TAG}/")], tags


@pytest.mark.parametrize("mode", ["auto", "bypassPermissions"])
def test_in_a_prompting_off_mode_the_joined_approval_passes(tuned, mode):
    """With the permission mode `auto` or `bypassPermissions` the plain
    call is permitted and not asked, so the joined form passes."""
    _write_auto_allow(tuned, 'scope = "off"\n')
    code, tags, _decision, _reason = answer(
        tuned, tuned, JOINED_APPROVAL, permission_mode=mode)
    assert code == 0, tags
    assert not [t for t in tags if t.startswith(f"{_TAG}/")], tags


# --- the uv runners joined (fix-gate-guard-blocks-C1-2, fix-gate-guard-blocks-C1-3) --

UV_NOT_ALONE = [
    # the runner's program word is the judged segment
    ("uv run vsdd driver on", "vsdd driver on"),
    ("uv run vsdd checkpoint brief --json", "vsdd checkpoint brief --json"),
]

UV_INNER_NOT_ALONE = [
    # the shell string the runner starts is judged for not_alone too
    ("uv run bash -c 'vsdd driver on'", "vsdd driver on"),
    ("uv run bash -c 'vsdd driver on && vsdd status'", "vsdd driver on"),
    ("(uv run bash -c 'vsdd driver on')", "vsdd driver on"),
    ("uvx bash -c 'vsdd driver pause D-1'", "vsdd driver pause D-1"),
    ("uv run sh -c 'vsdd checkpoint brief --json; vsdd status'",
     "vsdd checkpoint brief --json"),
]


@pytest.mark.parametrize("command,expected", UV_NOT_ALONE)
def test_a_u_v_segment_joined_line_refused_not_alone(bare, command, expected):
    """Whatever the guard judges for a program it judges behind the runner
    (ORCH-1029): the judged call behind `uv run` is refused not_alone, and
    the Instead line names the plain line."""
    code, tags, _decision, reason = answer(bare, bare, command)
    assert code == 10, (command, tags)
    assert f"{_TAG}/not_alone" in tags, (command, tags, reason)
    found = _INSTEAD_RE.search(reason)
    assert found is not None, reason
    assert found.group(1) == expected, (command, found.group(1), expected)


@pytest.mark.parametrize("command,expected", UV_INNER_NOT_ALONE)
def test_the_runners_shell_string_walked_for_not_alone(bare, command, expected):
    """The runner's own twin of a refused `bash -c` form: the inner line the
    plain walk judges is collected for not_alone behind the runner too, and
    the Instead line names the inner line."""
    code, tags, _decision, reason = answer(bare, bare, command)
    assert code == 10, (command, tags)
    assert f"{_TAG}/not_alone" in tags, (command, tags, reason)
    found = _INSTEAD_RE.search(reason)
    assert found is not None, reason
    assert found.group(1) == expected, (command, found.group(1), expected)


# --- ORCH-1324: a runner inside a runner is followed for not_alone ---------------------

DOUBLED_RUNNER_ASKED = [
    "uv run uv run vsdd checkpoint brief --json",
    "uv run uv run vsdd driver on",
    "uv run uv run vsdd note keepthis",
    "uvx uv run vsdd note keepthis",
    "uv run uvx vsdd checkpoint brief --json",
]


@pytest.mark.parametrize("command", DOUBLED_RUNNER_ASKED)
def test_an_asked_call_behind_two_runners_is_refused(bare, command):
    """An asked call behind two runners is refused not_alone, as its
    single-runner form is (ORCH-1029 at one depth, ORCH-1324 at the next):
    the guard follows a runner whose program word is itself a runner."""
    code, tags, _decision, reason = answer(bare, bare, command)
    assert code == 10, (command, tags)
    assert f"{_TAG}/not_alone" in tags, (command, tags, reason)


@pytest.mark.parametrize("command", [
    "uv run uv run vsdd checkpoint brief --json",
    "uv run uv run vsdd note keepthis",
])
def test_the_doubled_runner_form_passes_at_scope_core(tuned, command):
    """Where the plain call is permitted the doubled runner form passes, as
    its single-runner form does there (ORCH-1324)."""
    _write_auto_allow(tuned, 'scope = "core"\n')
    code, tags, _decision, _reason = answer(tuned, tuned, command)
    assert code == 0, (command, tags)
    assert not [t for t in tags if t.startswith(f"{_TAG}/")], (command, tags)


def test_the_doubled_runner_driver_line_is_refused_at_scope_core(tuned):
    """The driver's marker half is owed at scope core: the doubled runner
    form is refused there as its single-runner form is (ORCH-1324)."""
    _write_auto_allow(tuned, 'scope = "core"\n')
    code, tags, _decision, _reason = answer(
        tuned, tuned, "uv run uv run vsdd driver on")
    assert code == 10, tags
    assert f"{_TAG}/not_alone" in tags, tags


@pytest.mark.parametrize("command", [
    "uv run uv run vsdd status --json",
    "uv run uv run echo hi",
])
def test_a_doubled_runner_before_a_call_that_is_not_asked_passes(bare, command):
    """Never wider (ORCH-1324): a doubled runner before a call that is not
    asked answers as before, no block."""
    code, tags, _decision, _reason = answer(bare, bare, command)
    assert code == 0, (command, tags)
    assert not [t for t in tags if t.startswith(f"{_TAG}/")], (command, tags)


def test_the_doubled_runner_call_side_judgments_hold(bare):
    """The call-side judgments followed the second runner already (ORCH-512):
    `uv run uv run vsdd decide D-1 yes` is refused person_only, on every
    tree (the kept instrument's one doubled runner)."""
    code, tags, _decision, _reason = answer(
        bare, bare, "uv run uv run vsdd decide D-1 yes")
    assert code == 10, tags
    assert f"{_TAG}/person_only" in tags, tags


@pytest.mark.parametrize("agent", [IMPLEMENTER, HOLDOUT],
                         ids=["impl", "hold"])
def test_no_agent_meets_not_alone_behind_two_runners(bare, agent):
    """The ask is the main session's alone at every runner depth: an agent's
    doubled runner form answers what its single-runner form answers, and no
    not_alone rides it."""
    doubled = answer(bare, bare, "uv run uv run vsdd note keepthis",
                     agent=agent[0])
    single = answer(bare, bare, "uv run vsdd note keepthis", agent=agent[0])
    assert doubled[0] == single[0], (agent[1], doubled, single)
    assert [t for t in doubled[1] if t != "marker"] == \
        [t for t in single[1] if t != "marker"], (agent[1], doubled, single)
    assert f"{_TAG}/not_alone" not in doubled[1], (agent[1], doubled)


# --- fix-gate-guard-blocks-r3: a runner inside the runner's shell string -------------

#: The measured forms of the confirmation (fix-gate-guard-blocks-r3-C1-1, the
#: class of ORCH-1029, ORCH-1196 and ORCH-1324): the shell string another uv
#: runner starts holds a runner of its own, behind an asked call. The call
#: side follows them (`uv run sh -c 'uv run vsdd decide D-1 yes'` is refused
#: person_only); not_alone must follow them the same way.
RUNNER_IN_RUNNERS_SHELL_ASKED = [
    "uv run sh -c 'uv run vsdd note keepthis'",
    "uv run bash -c 'uv run vsdd checkpoint brief --json'",
    "uv run sh -c 'uv run vsdd driver on'",
    "uvx bash -lc 'uv run vsdd note keepthis'",
    # the runner behind another segment of the shell string (ORCH-1544, B6)
    "uv run sh -c 'echo hi; uv run vsdd note keepthis'",
    "uv run sh -c 'cd /tmp && uv run vsdd driver on'",
]


@pytest.mark.parametrize("command", RUNNER_IN_RUNNERS_SHELL_ASKED)
def test_an_asked_call_behind_a_runner_in_the_runners_shell_is_refused(
        bare, command):
    """An asked call behind the runner the first runner's shell string starts
    is refused not_alone, as its single-runner form is: the segments the
    call-side walk judges are the segments not_alone judges too."""
    code, tags, _decision, reason = answer(bare, bare, command)
    assert code == 10, (command, tags)
    assert f"{_TAG}/not_alone" in tags, (command, tags, reason)


@pytest.mark.parametrize("command", [
    "uv run sh -c 'uv run vsdd note keepthis'",
    "uv run bash -c 'uv run vsdd checkpoint brief --json'",
])
def test_the_runners_shell_runner_form_passes_at_scope_core(tuned, command):
    """Where the plain call is permitted the form behind the runner in the
    runner's shell passes, as its single-runner form does there."""
    _write_auto_allow(tuned, 'scope = "core"\n')
    code, tags, _decision, _reason = answer(tuned, tuned, command)
    assert code == 0, (command, tags)
    assert not [t for t in tags if t.startswith(f"{_TAG}/")], (command, tags)


def test_the_runners_shell_runner_driver_line_is_refused_at_scope_core(tuned):
    """The driver's marker half is owed at scope core behind the runner in
    the runner's shell, as its single-runner form's is."""
    _write_auto_allow(tuned, 'scope = "core"\n')
    code, tags, _decision, _reason = answer(
        tuned, tuned, "uv run sh -c 'uv run vsdd driver on'")
    assert code == 10, tags
    assert f"{_TAG}/not_alone" in tags, tags


@pytest.mark.parametrize("agent", [IMPLEMENTER, HOLDOUT],
                         ids=["impl", "hold"])
def test_no_agent_meets_not_alone_in_the_runners_shell(bare, agent):
    """The ask is the main session's alone at every runner depth: the agent's
    answer behind the runner in the runner's shell is its single-runner
    answer, and no not_alone rides it."""
    behind = answer(bare, bare, "uv run sh -c 'uv run vsdd note keepthis'",
                    agent=agent[0])
    single = answer(bare, bare, "uv run vsdd note keepthis", agent=agent[0])
    assert behind[0] == single[0], (agent[1], behind, single)
    assert [t for t in behind[1] if t != "marker"] == \
        [t for t in single[1] if t != "marker"], (agent[1], behind, single)
    assert f"{_TAG}/not_alone" not in behind[1], (agent[1], behind)


def test_the_clerks_runner_shell_form_is_tool_only_alone(bare):
    """A tool_only caller meets no not_alone behind the runner in the
    runner's shell either: the clerk's joined command is `tool_only` alone."""
    code, tags, _decision, _reason = answer(
        bare, bare, "uv run sh -c 'uv run vsdd note keepthis'",
        agent=CLERK[0])
    assert tags == [f"{_TAG}/tool_only"], tags
    assert code == 10, tags


def test_several_segments_in_a_shell_nested_three_deep_refused(bare):
    """An asked call behind a runner in a shell nested three deep, another
    segment beside it in the innermost shell string, is refused not_alone
    (ORCH-1544, B5): the walk of the runner's shell string collects the
    runner at every depth and every segment of the innermost shell."""
    code, tags, _decision, reason = answer(
        bare, bare,
        "uv run sh -c \"uv run sh -c 'uv run vsdd note keepthis; "
        "uv run vsdd status'\"")
    assert code == 10, tags
    assert f"{_TAG}/not_alone" in tags, (tags, reason)


def test_two_asked_calls_in_one_shell_string_the_first_is_named(bare):
    """Where two asked calls stand in one shell string the remedy names the
    first of them in the walk's order (ORCH-1544, B9): for the joined form
    below the unbroken tree names `vsdd note keepthis`, not the driver line
    that stands behind it."""
    code, tags, _decision, reason = answer(
        bare, bare,
        "uv run sh -c 'uv run vsdd note keepthis; uv run vsdd driver on'")
    assert code == 10, tags
    assert f"{_TAG}/not_alone" in tags, (tags, reason)
    found = _INSTEAD_RE.search(reason)
    assert found is not None, reason
    assert found.group(1) == "vsdd note keepthis", (found.group(1), reason)


#: The differential the standing row
#: uv-runners-shell-runner-not-collected-for-not-alone names (ORCH-1544):
#: each shape of the runner's shell string, composed behind the runner, with
#: the asked call at the place the shape puts it. Not_alone must follow the
#: call-side walk shape for shape: the subshell cell is what catches a walk
#: without shell.walk (the asked call inside a group of the runner's shell
#: string, co-final-product-309-C1-1), and the three-deep cell what catches
#: a result cut to its first item and a walk of one level — defects the
#: pinned spellings above cannot separate from them.
RUNNERS_SHELL_DIFFERENTIAL = [
    "uv run sh -c 'X'",
    "uv run sh -c 'echo hi; X'",
    "uv run sh -c 'cd /tmp && X'",
    "uv run sh -c \"uv run sh -c 'X; vsdd status'\"",
    "uv run sh -c '(X)'",
]


@pytest.mark.parametrize("shape", RUNNERS_SHELL_DIFFERENTIAL,
                         ids=["one", "behind-segment", "behind-cd",
                              "three-deep", "subshell"])
def test_the_runners_shell_walk_differential_matches_the_call_side(
        bare, shape):
    """The asked call behind the runner in the runner's shell string is
    refused not_alone exactly where the same shape's `vsdd decide D-1 yes`
    form is refused person_only (ORCH-1544): the segments not_alone judges
    are the segments the call-side walk judges."""
    note = answer(bare, bare, shape.replace("X", "uv run vsdd note keepthis"))
    decide = answer(bare, bare, shape.replace("X", "uv run vsdd decide D-1 yes"))
    not_alone = f"{_TAG}/not_alone" in note[1]
    person_only = f"{_TAG}/person_only" in decide[1]
    assert not_alone == person_only, (shape, note[:2], decide[:2])
    assert person_only, (shape, decide[:2])


#: The wrappers of the report's play (r2_play.py, the list WRAP), each
#: composed as runner, shell, runner: the wrapper's form stands inside the
#: shell string the outer runner starts. Forms with no X and forms with a
#: line feed of their own have no composition here.
SANDWICH_WRAPPERS = [
    ("run", "uv run X"),
    ("with", "uv run --with rich X"),
    ("python", "uv run --python 3.12 X"),
    ("project", "uv run --project . X"),
    ("directory", "uv run --directory . X"),
    ("env-file", "uv run --env-file .env X"),
    ("dd", "uv run -- X"),
    ("uv-uv", "uv run uv run X"),
    ("uvx", "uvx X"),
    ("tool-run", "uv tool run X"),
    ("env-var", "uv run env VAR=x X"),
    ("sh-c", "uv run sh -c 'X'"),
    ("bash-lc", 'uv run bash -lc "X"'),
    ("here-string", "uv run sh <<< 'X'"),
    ("subshell", "(uv run X)"),
    ("time", "uv run time X"),
    ("nice", "uv run nice X"),
    ("command", "uv run command X"),
    ("exec", "uv run exec X"),
    ("nohup", "uv run nohup X"),
    ("opts-env", "uv run --no-sync --quiet -- env A=1 X"),
    ("many-opts", "uv run --with rich --python 3.12 --directory . -- X"),
    ("q", "uv run -q X"),
    ("eq-opts", "uv run --with=rich --python=3.12 X"),
    ("global-opt", "uv --quiet run X"),
    ("isolated", "uv run --isolated --no-project X"),
    ("uvx-from", "uvx --from pkg X"),
    ("sh-cd", "uv run sh -c 'cd . && X'"),
    ("timeout", "uv run timeout 5 X"),
    ("sudo", "uv run sudo X"),
    ("env-i", "uv run env -i X"),
    ("dd-sh", 'uv run -- sh -c "X"'),
    ("assign-uv", "A=1 uv run X"),
    ("and-echo", "uv run X && echo done"),
    ("subst", 'echo "$(uv run X)"'),
    ("env-uv-env", "env B=2 uv run env A=1 X"),
    ("xargs", "echo x | uv run xargs X"),
    ("uvx-sh", "uvx sh -c 'X && vsdd status'"),
]


@pytest.mark.parametrize("_wid,form", SANDWICH_WRAPPERS,
                         ids=[w[0] for w in SANDWICH_WRAPPERS])
def test_the_wrapped_shell_runner_refusal_matches_the_decide_twin(
        bare, _wid, form):
    """Differential over the play's wrappers, composed runner, shell, runner
    (fix-gate-guard-blocks-r3-C1-1): the asked call behind the runner in the
    runner's shell string is refused not_alone exactly where its
    `vsdd decide D-1 yes` twin is refused person_only — not_alone follows the
    call-side walk."""
    inside_note = form.replace("X", "vsdd note keepthis")
    inside_decide = form.replace("X", "vsdd decide D-1 yes")
    note = answer(bare, bare, f"uv run sh -c {shlex.quote(inside_note)}")
    decide = answer(bare, bare, f"uv run sh -c {shlex.quote(inside_decide)}")
    assert (f"{_TAG}/not_alone" in note[1]) == \
        (f"{_TAG}/person_only" in decide[1]), (_wid, note[:2], decide[:2])


# --- through the shipped launcher ----------------------------------------------------

def test_plain_lines_through_the_launcher(tmp_path):
    """Through the shipped launcher the plain driver line and the plain
    approval line keep the decision `ask` and the rewrite carrying the
    caller's marker (the runner's own additions, unbroken)."""
    project = helpers.make_project(tmp_path / "proj")
    launch_sh = helpers.PLUGIN / "py" / "launch.sh"
    for command in ("vsdd driver on", "vsdd checkpoint brief --json"):
        stdin_text = json.dumps({
            "hook_event_name": "PreToolUse",
            "tool_name": "Bash",
            "tool_input": {"command": command},
            "session_id": "s-blocks",
            "cwd": str(project),
        })
        result = helpers.launch(
            "sh", launch_sh, ["hook", "gate"], project,
            stdin_text=stdin_text,
            env={"VSDD_EVENTS_DIR": str(project / "events")},
        )
        assert result.returncode == 0, (command, result.stderr)
        spec = json.loads(result.stdout)["hookSpecificOutput"]
        assert spec["permissionDecision"] == "ask", (command, result.stdout)
        assert "VSDD_CALLER=" in json.dumps(spec.get("updatedInput") or {}), (
            command, result.stdout)


# --- ORCH-1196: a wrapper behind the runner is unwrapped ------------------------------

#: The measured forms of the round's report, each with its twin — the same
#: wrapper line without the runner — and the twin's main-session code. The
#: words behind the runner's own options are read as a command by the rule's
#: one reader, so the runner form answers the twin's cell (ORCH-1196, X2).
WRAPPED_BEHIND_RUNNER = [
    ("uv run env vsdd decide D-1 yes", "env vsdd decide D-1 yes",
     "person_only"),
    ("uv run nice vsdd decide D-1 yes", "nice vsdd decide D-1 yes",
     "person_only"),
    ("uv run timeout 5 vsdd decide D-1 yes", "timeout 5 vsdd decide D-1 yes",
     "person_only"),
    ("uv run sudo vsdd decide D-1 yes", "sudo vsdd decide D-1 yes",
     "person_only"),
    ("uv run command vsdd decide D-1 yes", "command vsdd decide D-1 yes",
     "person_only"),
    ("uv run -- env vsdd decide D-1 yes", "env vsdd decide D-1 yes",
     "person_only"),
    ("uvx --with rich env vsdd decide D-1 yes", "env vsdd decide D-1 yes",
     "person_only"),
    ("uv tool run nice vsdd decide D-1 yes", "nice vsdd decide D-1 yes",
     "person_only"),
    ("uv run env rm -rf .claude", "env rm -rf .claude",
     "settings_unmeasured"),
    ("uv run env claude plugin disable vsdd-factory",
     "env claude plugin disable vsdd-factory", "claude_cli"),
    ("uv run env VSDD_DEBUG=1 true", "env VSDD_DEBUG=1 true",
     "vsdd_variable"),
    ("uv run nice env VSDD_DEBUG=1 true", "nice env VSDD_DEBUG=1 true",
     "vsdd_variable"),
    ("uv run nice vsdd driver on", "nice vsdd driver on", "not_alone"),
    ("uv run env vsdd driver on", "env vsdd driver on", "not_alone"),
]


@pytest.mark.parametrize("agent", [MAIN, IMPLEMENTER, HOLDOUT],
                         ids=["main", "impl", "hold"])
@pytest.mark.parametrize("behind,twin,_tag", WRAPPED_BEHIND_RUNNER,
                         ids=[row[0] for row in WRAPPED_BEHIND_RUNNER])
def test_a_wrapper_behind_the_runner_answers_its_twin(bare, behind, twin, _tag,
                                                      agent):
    """Behind `uv run`, `uvx` and `uv tool run` a wrapper the guard unwraps
    for a plain segment is unwrapped too (ORCH-1196): the runner form's cell
    equals the wrapper twin's, for the main session and for the agents."""
    assert _cell(bare, bare, behind, agent[0]) == _cell(bare, bare, twin,
                                                        agent[0]), (
        agent[1], behind, twin)


@pytest.mark.parametrize("behind,twin,tag", WRAPPED_BEHIND_RUNNER,
                         ids=[row[0] for row in WRAPPED_BEHIND_RUNNER])
def test_the_wrapped_forms_refusal_is_the_twins_code(bare, behind, twin, tag):
    """The main session's answer for each measured form is the twin's code:
    refused where the twin is refused, with the twin's block."""
    code, tags, _decision, _reason = answer(bare, bare, behind)
    assert code == 10, (behind, tags)
    assert f"{_TAG}/{tag}" in tags, (behind, tag, tags)
    code, tags, _decision, _reason = answer(bare, bare, twin)
    assert code == 10, (twin, tags)
    assert f"{_TAG}/{tag}" in tags, (twin, tag, tags)


def test_a_runner_line_that_starts_no_judged_call_still_passes(bare):
    """Never wider (ORCH-1196): a runner line whose words start no judged
    call answers as today."""
    for text in ("uv run env A=1 pytest -q", "uv run -- env A=1 pytest -q",
                 "uvx --with rich pytest -q"):
        cell = _cell(bare, bare, text, "")
        assert cell.startswith("0:"), (text, cell)


WORDS_THE_READER_DROPS = [
    "uv run A=1 vsdd decide D-1 yes",
    "uv run '!' vsdd decide D-1 yes",
    "uv run then vsdd decide D-1 yes",
    "uv run VSDD_DEBUG=1 true",
    "uv run A=1 rm -rf .claude",
    "uv run A=1 vsdd driver on",
]


@pytest.mark.parametrize("command", WORDS_THE_READER_DROPS)
def test_the_raw_words_judged_when_the_reader_drops_one(bare, command):
    """A program word the reader takes for an assignment or strips as a
    reserved word is executed by the runner as it stands, so the raw words
    are judged: the line starts no judged call and answers 0 as on `since`
    (fix-gate-guard-blocks-r2-C1-3)."""
    cell = _cell(bare, bare, command, "")
    assert cell.startswith("0:"), (command, cell)


# --- the driver's other lines (ORCH-1199, way (a)) ------------------------------------

DRIVER_ASKED_JOINED = [
    ("vsdd driver resume D-1 && vsdd status", "vsdd driver resume D-1"),
    ("vsdd driver status | head -20", "vsdd driver status"),
    ("vsdd driver && vsdd status", "vsdd driver"),
]


@pytest.mark.parametrize("command,expected", DRIVER_ASKED_JOINED)
def test_a_driver_line_whose_plain_form_is_asked_is_refused(bare, command,
                                                            expected):
    """Way (a) of the driver's other lines (ORCH-1199): a driver line whose
    plain form the runner would decide `ask` is refused not_alone when
    joined, the Instead line naming the plain line; `driver off` alone is
    spared, as the ruling names it (held by the passing joined forms)."""
    code, tags, _decision, reason = answer(bare, bare, command)
    assert code == 10, (command, tags)
    assert f"{_TAG}/not_alone" in tags, (command, tags, reason)
    found = _INSTEAD_RE.search(reason)
    assert found is not None, reason
    assert found.group(1) == expected, (command, found.group(1), expected)


WHERE_THE_PLAIN_CALL_PASSES = [
    (None, "core"),
    ("auto", "off"),
    ("bypassPermissions", "off"),
]


@pytest.mark.parametrize("mode,scope", WHERE_THE_PLAIN_CALL_PASSES,
                         ids=["scope-core", "auto", "bypass"])
@pytest.mark.parametrize("command,expected", [
    ("vsdd driver on && vsdd status", "vsdd driver on"),
    ("vsdd driver pause D-1 | tail -3", "vsdd driver pause D-1"),
])
def test_the_driver_marker_half_is_owed_where_the_ask_is_not(
        tuned, command, expected, mode, scope):
    """The marker half of the driver condition
    (fix-gate-guard-blocks-r2-C1-1): where the plain call is permitted — the
    auto-allow scope `core`, or the mode `auto` or `bypassPermissions` — the
    joined driver line the caller's marker is owed to is still refused
    not_alone, the Instead line naming the plain line; the marker is not
    dropped because the ask is not owed."""
    _write_auto_allow(tuned, f'scope = "{scope}"\n')
    code, tags, _decision, reason = answer(tuned, tuned, command,
                                           permission_mode=mode)
    assert code == 10, (command, mode, scope, tags)
    assert f"{_TAG}/not_alone" in tags, (command, mode, scope, tags, reason)
    found = _INSTEAD_RE.search(reason)
    assert found is not None, reason
    assert found.group(1) == expected, (command, found.group(1), expected)


@pytest.mark.parametrize("mode,scope", WHERE_THE_PLAIN_CALL_PASSES,
                         ids=["scope-core", "auto", "bypass"])
def test_a_driver_line_that_owes_neither_passes_there(tuned, mode, scope):
    """Where the plain call is permitted, a joined driver line that owes
    neither the marker nor the ask passes there
    (fix-gate-guard-blocks-r2-C1-1)."""
    _write_auto_allow(tuned, f'scope = "{scope}"\n')
    code, tags, _decision, _reason = answer(
        tuned, tuned, "vsdd driver resume D-1 && vsdd status",
        permission_mode=mode)
    assert code == 0, (mode, scope, tags)
    assert not [t for t in tags if t.startswith(f"{_TAG}/")], (mode, scope,
                                                               tags)


# --- the Instead line quotes no word it cannot read (fix-gate-guard-blocks-C2-1) ------

UNREADABLE_AS_TYPED = [
    'vsdd new brief "$NAME" && vsdd status',
    'vsdd defer add --title "$TITLE" --json && vsdd status',
    'vsdd driver pause "$ID" && vsdd status',
    "vsdd events $(cat /tmp/arg)",
    "vsdd status --fix=$X",
    "vsdd note ~/x && vsdd status",
    "~/bin/vsdd new brief x && vsdd status",
]

# the named words of each spelling, played back with one argument of their
# own written out as a literal: the remedy's advice, which is then one plain
# call of the tool (fix-gate-guard-blocks-r2-C1-4)
LITERAL_PLAYBACK = {
    'vsdd new brief "$NAME" && vsdd status': "vsdd new brief my-brief",
    'vsdd defer add --title "$TITLE" --json && vsdd status':
        "vsdd defer add --title a-title --json",
    'vsdd driver pause "$ID" && vsdd status': "vsdd driver pause D-1",
    "vsdd events $(cat /tmp/arg)": "vsdd events /tmp/arg",
    "vsdd status --fix=$X": "vsdd status --fix=yes",
    "vsdd note ~/x && vsdd status": "vsdd note keep-this",
    "~/bin/vsdd new brief x && vsdd status": "vsdd new brief my-brief",
}


@pytest.mark.parametrize("command", UNREADABLE_AS_TYPED)
def test_the_instead_line_names_no_word_it_cannot_read(bare, command):
    """Where a word of the segment is not read (an expansion, a
    substitution, a leading tilde), the remedy names the tool's subcommand
    words and says to run them with each argument written out as plain text;
    it quotes no unreadable word, and the words it names played back with a
    literal value are one plain call of the tool (ORCH-530 (2),
    fix-gate-guard-blocks-C2-1, fix-gate-guard-blocks-r2-C1-4,
    fix-gate-guard-blocks-r2-C1-2)."""
    code, tags, _decision, reason = answer(bare, bare, command)
    assert code == 10, (command, tags)
    assert f"{_TAG}/not_alone" in tags, (command, tags, reason)
    assert "written out" in reason, (command, reason)
    found = re.search(r"Run `([^`]+)`", reason)
    assert found is not None, reason
    named = found.group(1)
    assert "'$" not in named, (command, named)
    assert "'~" not in named, (command, named)
    assert "`" not in named, (command, named)
    back_code, back_tags, back_decision, _r = answer(bare, bare, named)
    assert back_code == 0, (named, back_tags)
    # the named line is one plain call of the tool: answered by the runner
    # (asked where the call is owed an ask, allowed where it is a read) and
    # carrying the marker
    assert back_decision in ("ask", "allow"), (named, back_decision)
    assert "marker" in back_tags, (named, back_tags)
    assert not [t for t in back_tags if t.startswith(f"{_TAG}/")], (
        named, back_tags)
    # the remedy's advice followed: the words it names with one argument
    # written out as a literal are one plain call too
    literal = LITERAL_PLAYBACK[command]
    lit_code, lit_tags, lit_decision, _r = answer(bare, bare, literal)
    assert lit_code == 0, (literal, lit_tags)
    assert lit_decision in ("ask", "allow"), (literal, lit_decision)
    assert "marker" in lit_tags, (literal, lit_tags)
    assert not [t for t in lit_tags if t.startswith(f"{_TAG}/")], (
        literal, lit_tags)


# --- ORCH-1323: the named line joins the call's words as a shell needs them -----------

#: The words a named line must survive: a readable word holding each of the
#: marks a shell reads beside an unreadable word's branch. A single quote and
#: a line feed are pinned as measured (the further pass's cure play: 13 of 15
#: of the lines the cure would name are asked with the marker; these two are
#: refused not_alone again and name themselves — a refusal, nothing runs).
QUOTE_AND_FEED = ("it's", "line\nfeed")

JOINED_AS_A_SHELL_NEEDS = [
    ("vsdd note", "x;y"),
    ("vsdd note", "x&y"),
    ("vsdd note", "x|y"),
    ("vsdd note", "x>y"),
    ("vsdd note", "(x)"),
    ("vsdd note", "{ x; }"),
    ("vsdd note", "#x"),
    ("vsdd note", "a b"),
    ("vsdd note", "it's"),
    ("vsdd note", "line\nfeed"),
    ("vsdd new brief", "x;y"),
    ("vsdd new brief", "a b"),
    ("vsdd new brief", "#x"),
    ("vsdd driver pause", "D-1;t"),
    ("vsdd driver pause", "a b"),
    ("vsdd defer add", "t>x"),
    ("vsdd defer add", "a b"),
]


def _named_line(root, cwd, command):
    """One whole-registry gate call: (exit code, tags, decision, and the line
    the remedy names, read from the whole stderr report so a named line that
    holds a line feed is read whole)."""
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(cwd)
    payload["tool_input"] = {"command": command}
    code, out, err = helpers.run_hook(payload, "gate", env=base_env(root))
    tags = sorted(set(_TAG_RE.findall(err + out)))
    decision = ""
    if out.strip():
        try:
            spec = json.loads(out).get("hookSpecificOutput") or {}
            decision = spec.get("permissionDecision") or ""
            if "VSDD_CALLER" in json.dumps(spec.get("updatedInput") or {}):
                tags = tags + ["marker"]
        except ValueError:
            pass
    found = re.search(
        r"Instead: Run `(.*?)` (?:with each argument|as one Bash call)",
        err, re.S)
    return code, tags, decision, (found.group(1) if found else None)


@pytest.mark.parametrize("prefix,word", JOINED_AS_A_SHELL_NEEDS)
def test_the_named_line_is_joined_as_a_shell_needs(bare, prefix, word):
    """Where a word of the segment cannot be read, the named line is
    :func:`shlex.join` of the tool's name and the call's words (ORCH-1323):
    split by shlex it is exactly the tool's name and those words, and played
    back through the hook it is one plain call of the tool — asked or
    allowed, the marker, no block of the rule — for every such word but a
    single quote and a line feed, where the played-back line is refused
    not_alone again and names itself (pinned as measured, ORCH-1323)."""
    command = f"{prefix} {shlex.quote(word)} ~/d && vsdd status"
    code, tags, _decision, named = _named_line(bare, bare, command)
    assert code == 10, (command, tags)
    assert f"{_TAG}/not_alone" in tags, (command, tags)
    assert named is not None, (command, tags)
    assert shlex.split(named) == ["vsdd", *prefix.split()[1:], word], (
        command, named)
    back_code, back_tags, back_decision, named_again = _named_line(bare, bare,
                                                                   named)
    if word in QUOTE_AND_FEED:
        assert back_code == 10, (named, back_tags)
        assert f"{_TAG}/not_alone" in back_tags, (named, back_tags)
        assert named_again == named, (named, named_again)
    else:
        assert back_code == 0, (named, back_tags)
        assert back_decision in ("ask", "allow"), (named, back_decision)
        assert "marker" in back_tags, (named, back_tags)
        assert not [t for t in back_tags if t.startswith(f"{_TAG}/")], (
            named, back_tags)


# --- fix-gate-guard-blocks-r2-C2-2: one readability predicate --------------------------

def test_tool_call_ends_the_words_at_an_unreadable_word():
    """The readability predicate is one, asked by ``tool_call``'s loop and by
    the segment reading alike (fix-gate-guard-blocks-r2-C2-2): tool_call of
    the parsed ``vsdd note ~/x`` reads the words before the unreadable word
    and cuts there."""
    from vsdd.hooks import shell
    from vsdd.rules.gate_guard import tool_call

    (segment,) = shell.parse("vsdd note ~/x", "/nowhere").segments
    call = tool_call(segment)
    assert call.words == ("note",)
    assert call.cut is True


# --- the width the unit's own tests hold (fix-gate-guard-blocks-C2-3) -----------------

WIDTH_JOINED = [
    "vsdd doctor 2>&1 | head -40",
    "vsdd sync 2>&1 | tail -5; git -C . log --oneline -2",
    "vsdd note 'keep this' && vsdd status",
    "vsdd status --fix | tail -3",
    "vsdd events | head -20",
    'vsdd note "hold the door" && vsdd status',
    "vsdd doctor 2>&1 | head -40\n",
]

WIDTH_LINE_OF = {
    "vsdd doctor 2>&1 | head -40": "vsdd doctor",
    "vsdd sync 2>&1 | tail -5; git -C . log --oneline -2": "vsdd sync",
    "vsdd note 'keep this' && vsdd status": "vsdd note 'keep this'",
    "vsdd status --fix | tail -3": "vsdd status --fix",
    "vsdd events | head -20": "vsdd events",
    'vsdd note "hold the door" && vsdd status': "vsdd note 'hold the door'",
    "vsdd doctor 2>&1 | head -40\n": "vsdd doctor",
}


@pytest.mark.parametrize("mode", [None, "plan", "dontAsk"],
                         ids=["default", "plan", "dontAsk"])
@pytest.mark.parametrize("command", WIDTH_JOINED,
                         ids=[c.strip()[:20] for c in WIDTH_JOINED])
def test_the_width_joined_refused_at_scope_off(tuned, command, mode):
    """The asked width read from the table, held by the unit's own tests
    (fix-gate-guard-blocks-C2-3, way (A)): doctor, sync, note, status --fix
    and events joined — a pipe, a redirect, `&&`, a double-quoted argument,
    a trailing newline — are refused not_alone at scope off, in the
    prompting modes alike, the Instead line naming the plain line."""
    code, tags, _decision, reason = answer(tuned, tuned, command,
                                           permission_mode=mode)
    assert code == 10, (command, mode, tags)
    assert f"{_TAG}/not_alone" in tags, (command, mode, tags, reason)
    found = _INSTEAD_RE.search(reason)
    assert found is not None, reason
    assert found.group(1) == WIDTH_LINE_OF[command], (
        command, found.group(1), WIDTH_LINE_OF[command])


@pytest.mark.parametrize("mode", [None, "plan", "dontAsk"],
                         ids=["default", "plan", "dontAsk"])
@pytest.mark.parametrize("command", WIDTH_JOINED,
                         ids=[c.strip()[:20] for c in WIDTH_JOINED])
def test_the_width_joined_passes_at_scope_core(tuned, command, mode):
    """At the auto-allow scope `core` the plain call is permitted and the
    joined width passes, in the prompting modes alike
    (fix-gate-guard-blocks-C2-3)."""
    _write_auto_allow(tuned, 'scope = "core"\n')
    code, tags, _decision, _reason = answer(tuned, tuned, command,
                                            permission_mode=mode)
    assert code == 0, (command, mode, tags)
    assert not [t for t in tags if t.startswith(f"{_TAG}/")], (command, tags)


@pytest.mark.parametrize("mode", ["auto", "bypassPermissions"])
@pytest.mark.parametrize("command", WIDTH_JOINED,
                         ids=[c.strip()[:20] for c in WIDTH_JOINED])
def test_the_width_joined_passes_in_a_prompting_off_mode(tuned, command, mode):
    """In a prompting-off mode the plain call is permitted and the joined
    width passes (fix-gate-guard-blocks-C2-3)."""
    _write_auto_allow(tuned, 'scope = "off"\n')
    code, tags, _decision, _reason = answer(tuned, tuned, command,
                                            permission_mode=mode)
    assert code == 0, (command, mode, tags)
    assert not [t for t in tags if t.startswith(f"{_TAG}/")], (command, tags)

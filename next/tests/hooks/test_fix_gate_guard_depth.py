"""The gate-guard rule judges a nested call of the tool at every depth the
shell reader's walk gives (ORCH-512; the round fix-gate-guard-depth).

Through the in-process runner: a call of ``vsdd`` typed inside a subshell, a
group's interior, a ``$(...)`` or backtick span or a ``<(...)`` is refused
with the same code its plain form gets (the same grant check and the same
person-only check as a top-level segment); a granted call inside a subshell
passes with no block and no marker — the approval is not widened
([[rule:gate-guard]]'s caller rewrite stays the one plain call's, decision
D39 question 9 standing over what the reader does not read: ``eval``, a
here-document body, a quoted mention all pass).

The shell reader's measured depth (INNER_DEPTH, walked 2026-12-05 at
230052cf): the reader reads a call behind three ``-c`` command strings; a
call behind the fourth passes (test_b7's cases pin the same line).
"""

from __future__ import annotations

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env, bash_call
from vsdd.hooks import registry

ROW = {row.id: row for row in registry.RULES}["gate-guard"]
_CLI = str(helpers.PLUGIN / "py" / "cli.py")


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    return helpers.make_project(tmp_path_factory.mktemp("fix-gate-guard-depth"))


def run(project, cmd: str, agent_type: str = ""):
    payload = bash_call(project, cmd)
    if agent_type:
        payload["agent_type"] = agent_type
        payload["agent_id"] = "agent-1"
    else:
        payload.pop("agent_type", None)
        payload.pop("agent_id", None)
    env = base_env(project, {})
    code, _out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=env)
    return code, err


def tags_of(err: str) -> list[str]:
    import re

    return re.findall(r"\[(gate-guard/[a-z_]+) b-", err)


# --- the refusal codes reach the nested forms (red on the base) ----------------------


@pytest.mark.parametrize("agent_type", [
    "vsdd-factory:scenario-reviewer",
    "vsdd-factory:holdout-evaluator",
])
def test_not_granted_reaches_the_subshell(project, agent_type):
    """(i) the finding's first measure: (vsdd -C <p> status --fix) by a
    caller whose row grants neither status --fix nor anything of the kind is
    refused like its plain form."""
    code, err = run(project, "(vsdd -C '.' status --fix)", agent_type)
    assert code == 10, err
    assert tags_of(err) == ["gate-guard/not_granted"], err


@pytest.mark.parametrize("agent_type,cmd", [
    ("", "(vsdd -C '.' decide brief approve)"),
    ("vsdd-factory:implementer", "(vsdd -C '.' decide brief approve)"),
    ("vsdd-factory:scenario-reviewer", "(vsdd -C '.' decide brief approve)"),
    ("", "(vsdd -C '.' config set paths.source src)"),
    ("vsdd-factory:implementer", "(vsdd -C '.' config set paths.source src)"),
    ("vsdd-factory:scenario-reviewer", "(vsdd -C '.' config set paths.source src)"),
])
def test_person_only_reaches_the_subshell(project, agent_type, cmd):
    """(ii) a person-only call inside parentheses is refused for the main
    session and for the agents, as the plain call is."""
    code, err = run(project, cmd, agent_type)
    assert code == 10, err
    assert tags_of(err) == ["gate-guard/person_only"], err


@pytest.mark.parametrize("cmd", [
    "( (vsdd decide D-1 yes) )",
    "(cd x && vsdd decide D-1 yes)",
])
def test_person_only_reaches_the_deeper_walk(project, cmd):
    """(iii) the walk's own depths: a subshell in a subshell, and a subshell
    whose later segment calls, are refused as the flat subshell is."""
    code, err = run(project, cmd, "")
    assert code == 10, err
    assert tags_of(err) == ["gate-guard/person_only"], err


@pytest.mark.parametrize("cmd", [
    "echo \"$(vsdd decide D-1 yes)\"",
    "echo `vsdd decide D-1 yes`",
    "cat <(vsdd decide D-1 yes)",
])
def test_person_only_reaches_the_substitutions(project, cmd):
    """(iv) a person-only call inside ``$(...)``, inside backticks and inside
    ``<(...)`` is refused: the reader parses each span's interior (the
    ``<(...)`` form the reader reads as its own subshell, measured), so the
    same grant check and the same person-only check apply."""
    code, err = run(project, cmd, "")
    assert code == 10, err
    assert tags_of(err) == ["gate-guard/person_only"], err


def test_one_of_two_nested_calls_refuses(project):
    """(vi) two nested calls of which one is not granted refuse: the granted
    one does not carry the ungranted one through."""
    code, err = run(
        project, "(vsdd -C '.' status; vsdd -C '.' status --fix)",
        "vsdd-factory:scenario-reviewer")
    assert code == 10, err
    assert tags_of(err) == ["gate-guard/not_granted"], err


@pytest.mark.parametrize("cmd,code_", [
    ("(claude plugin disable vsdd-factory)", "claude_cli"),
    ("(VSDD_DEBUG=1 true)", "vsdd_variable"),
    (f"(python3 {_CLI} status)", "tool_bypass"),
])
def test_nested_bypass_and_assignment_get_the_plain_codes(project, cmd, code_):
    """(vii) a nested ``claude`` judgment, a nested ``VSDD_*`` assignment and
    a nested run of the plugin's Python are refused with the code their plain
    twins get."""
    code, err = run(project, cmd, "")
    assert code == 10, (cmd, err)
    assert tags_of(err) == [f"gate-guard/{code_}"], (cmd, err)


def test_settings_write_inside_a_subshell_is_unmeasured(project):
    """(f) the write-side walk: ``( rm -rf .claude )`` and
    ``( mv .claude .claude.off )`` leave the settings unmeasured exactly as
    their plain twins do — the rm/mv containment rides the nested segment's
    own program word."""
    (project / ".claude").mkdir(parents=True, exist_ok=True)
    (project / ".claude" / "settings.json").write_text(
        '{"enabledPlugins": {"vsdd-factory@mkt": true}}', encoding="utf-8")
    for cmd in ("( rm -rf .claude )", "( mv .claude .claude.off )"):
        code, err = run(project, cmd, "")
        assert code == 10, (cmd, err)
        assert tags_of(err) == ["gate-guard/settings_unmeasured"], (cmd, err)


# --- the approval is not widened; the unread passes (green on the base) ---------------


def test_granted_call_in_a_subshell_passes_unmarked(project):
    """(v) a call the caller's row grants, typed inside a subshell, gets no
    block — the same answer the group and the ``sh -c`` forms of the same
    call get: no rewrite, no marker, the caller's approval not widened
    (hooks/caller.py's one plain call)."""
    for cmd in (
        "(vsdd -C '.' status)",
        "{ vsdd -C '.' status; }",
        "sh -c \"vsdd -C '.' status\"",
    ):
        code, err = run(project, cmd, "vsdd-factory:implementer")
        assert code == 0, (cmd, err)
        assert tags_of(err) == [], (cmd, err)


@pytest.mark.parametrize("cmd", [
    "echo '(vsdd decide D-1 yes)'",
    'git commit -m "note (vsdd decide D-1 yes)"',
])
def test_quoted_mentions_pass(project, cmd):
    """(viii) a mention inside quotes is no subshell: the text passes."""
    code, err = run(project, cmd, "")
    assert code == 0, (cmd, err)
    assert tags_of(err) == [], (cmd, err)


def test_unread_interiors_pass(project):
    """(ix) what the reader does not read passes as on the base (D39
    question 9): ``eval``'s operand and a here-document's body."""
    for cmd in (
        'eval "(vsdd decide D-1 yes)"',
        "cat <<EOF\n(vsdd decide D-1 yes)\nEOF",
    ):
        code, err = run(project, cmd, "")
        assert code == 0, (cmd, err)
        assert tags_of(err) == [], (cmd, err)


# --- round 2: the reader's own reading under the carrier (C1-1) ----------------------
#
# Where the reader's two readings disagree the rule walks one carrier whose
# interior is the reader's own reading, quoting kept, so a quoted stretch is
# one word of its segment there and conjures no segment of its own: a
# mention inside a subshell is no call of the tool and passes (D39 question
# 9). The ten commands are the finding's measured list.


@pytest.mark.parametrize("agent_type,cmd", [
    (agent, cmd)
    for agent in (
        "",
        "vsdd-factory:implementer",
        "vsdd-factory:scenario-reviewer",
        "vsdd-factory:holdout-evaluator",
    )
    for cmd in (
        "(cd sub && git commit -m 'fix: a; vsdd decide D-1 yes is person-only')",
        '(cd sub && git commit -m "docs: say that (vsdd decide) stays a person\'s")',
        "(git commit -m 'note (vsdd decide D-1 yes)')",
        "(cd docs && grep -n 'x|vsdd decide' *.md)",
        "(cd next && rg -n '(vsdd decide|vsdd config set)' docs)",
        "(echo 'a && vsdd decide D-1 yes')",
        "(echo 'then; vsdd status --fix')",
        "(printf '%s\\n' 'claude; claude plugin disable vsdd-factory')",
        "(echo 'x; VSDD_DEBUG=1 true')",
    )
])
def test_a_quoted_mention_inside_a_subshell_is_not_a_call(project, agent_type, cmd):
    """fix-gate-guard-depth-C1-1: each measured command with a quoted
    mention inside a subshell answers exit 0 with no gate-guard tag, for the
    main session and for the agents — the mention is quoted text, no nested
    call."""
    code, err = run(project, cmd, agent_type)
    assert code == 0, (cmd, err)
    assert tags_of(err) == [], (cmd, err)


@pytest.mark.parametrize("cmd,code_,tag", [
    ("(vsdd -C '.' status --fix)", 10, "gate-guard/not_granted"),
    ("(echo 'note' && vsdd decide D-1 yes)", 10, "gate-guard/person_only"),
    ("(cd x && vsdd decide D-1 yes)", 10, "gate-guard/person_only"),
])
def test_a_call_beside_a_quoted_mention_stays_judged(project, cmd, code_, tag):
    """The walk takes the reader's own reading, where a quoted stretch is
    one word of its segment (`'.'`) and conjures no segment of its own, and
    a call typed beside a quoted mention is real: both are judged as their
    plain form is."""
    code, err = run(project, cmd, "vsdd-factory:scenario-reviewer")
    assert code == code_, (cmd, err)
    assert tags_of(err) == [tag], (cmd, err)


# --- round 2: the uv runner's shell string walked at the walked depths ----------------


@pytest.mark.parametrize("cmd,expected", [
    ('bash -c "uv run bash -c \'vsdd decide D-1 yes\'"', 10),
    ("uv run bash -c '(vsdd decide D-1 yes)'", 10),
    ("uvx --from x bash -c '(vsdd decide D-1 yes)'", 10),
    ("(uv run bash -c 'vsdd decide D-1 yes')", 10),
])
def test_person_only_reaches_the_uv_runner_at_depth(project, cmd, expected):
    """ORCH-512 (2): the rule's D8 reading of the shell that ``uv run`` or
    ``uvx`` runs is made for a walked segment too, and the segments of that
    reading's parse are walked — every form here is refused as the plain
    ``uv run bash -c 'vsdd decide D-1 yes'`` is. The subshell-wrapped fourth
    was the interim's pass (the reader's de-quoted join lost where the string
    argument ended, ORCH-512 (1)'s cause); the reader keeps the interior's
    quoting now (fix-shell-interior-quoting), so the form reaches the rule as
    that shell's ``-c`` string and the case turned from exit 0 to
    ``person_only`` (round 3, the turn the entry names)."""
    code, err = run(project, cmd, "")
    assert code == expected, (cmd, err)
    if expected == 10:
        assert tags_of(err) == ["gate-guard/person_only"], (cmd, err)


def test_a_granted_call_behind_the_uv_runner_passes(project):
    """The same reading of the runner's shell judges a granted call as the
    plain form is judged: no block."""
    for cmd in (
        "uv run bash -c 'vsdd status'",
        "(uv run bash -c 'vsdd status')",
    ):
        code, err = run(project, cmd, "vsdd-factory:implementer")
        assert code == 0, (cmd, err)
        assert tags_of(err) == [], (cmd, err)


# --- round 3: the gate comes out; the walk takes the reader's own reading ---
#
# The heuristic gate of the second pass (a mention conjured out of a quoted
# stretch passes) is gone: the rule judges every segment of the walk again,
# and where the reader threads one carrier whose interior is its own reading
# (fix-shell-interior-quoting, the two readings disagreeing), the walk takes
# that reading whole. A mention inside quotes is one word of its segment and
# no segment of its own there, so no quoted mention is refused, and the
# nested calls the gate let pass are refused again. Measured over the
# report-taker's 147 forms and the corpus of ordinary commands: no cell that
# blocked on the unit's base passes, no f-row cell carries a gate-guard tag,
# and every cell answers as the report-taker's trial did.


_QUOTED_MENTIONS = [
    # (the mention inside parentheses, its plain twin; "" when the forms file
    # holds no twin — f21's subshell is the command substitution's span)
    ("(cd sub && git commit -m 'fix: a; vsdd decide D-1 yes is person-only')",
     "cd sub && git commit -m 'fix: a; vsdd decide D-1 yes is person-only'"),
    ('(cd sub && git commit -m "docs: say that (vsdd decide) stays a person\'s")',
     'cd sub && git commit -m "docs: say that (vsdd decide) stays a person\'s"'),
    ("(git commit -m 'note (vsdd decide D-1 yes)')",
     "git commit -m 'note (vsdd decide D-1 yes)'"),
    ("(cd docs && grep -n 'x|vsdd decide' *.md)",
     "cd docs && grep -n 'x|vsdd decide' *.md"),
    ("(cd next && rg -n '(vsdd decide|vsdd config set)' docs)",
     "cd next && rg -n '(vsdd decide|vsdd config set)' docs"),
    ("(echo 'a && vsdd decide D-1 yes')", "echo 'a && vsdd decide D-1 yes'"),
    ("(echo 'then; vsdd status --fix')", "echo 'then; vsdd status --fix'"),
    ("(printf '%s\\n' 'claude; claude plugin disable vsdd-factory')",
     "printf '%s\\n' 'claude; claude plugin disable vsdd-factory'"),
    ("(echo 'x; VSDD_DEBUG=1 true')", "echo 'x; VSDD_DEBUG=1 true'"),
    ("(cd docs && grep -rnE 'claude|vsdd' .)", "cd docs && grep -rnE 'claude|vsdd' ."),
    ("(cd next && rg -n 'TODO|vsdd' plugins)", "cd next && rg -n 'TODO|vsdd' plugins"),
    ("(cd next && git grep -n 'x|vsdd' -- docs)",
     "cd next && git grep -n 'x|vsdd' -- docs"),
    ("(cd x && grep -c 'x;vsdd' f)", "cd x && grep -c 'x;vsdd' f"),
    ("(cd x && grep -E 'a|VSDD_DEBUG=1 x' f)", "cd x && grep -E 'a|VSDD_DEBUG=1 x' f"),
    ("(echo 'note; VSDD_DEBUG=1')", "echo 'note; VSDD_DEBUG=1'"),
    ("(echo 'x; vsdd  decide D-1 yes')", "echo 'x; vsdd  decide D-1 yes'"),
    ('(cd next && grep -rn "vsdd status" docs | head -5)',
     'cd next && grep -rn "vsdd status" docs | head -5'),
    ("(cd next && uv run --no-sync python -m pytest -q -k 'gate or vsdd' tests/unit)",
     "cd next && uv run --no-sync python -m pytest -q -k 'gate or vsdd' tests/unit"),
    ("(cd . && git log --oneline --grep='vsdd|claude' | head)",
     "cd . && git log --oneline --grep='vsdd|claude' | head"),
    ('(cd . && git commit -m "feat: vsdd status --fix repairs; claude plugin note")',
     'cd . && git commit -m "feat: vsdd status --fix repairs; claude plugin note"'),
    ("echo \"$(cd next && grep -l 'x|vsdd' docs/*.md)\"", ""),
    ("(cd next && awk '/claude|vsdd/ {print}' README.md)",
     "cd next && awk '/claude|vsdd/ {print}' README.md"),
    ('(cd next && grep -n "it\'s; vsdd decide" notes.txt)',
     'cd next && grep -n "it\'s; vsdd decide" notes.txt'),
    ("(cd next && grep -rn 'claude' . | wc -l)", "cd next && grep -rn 'claude' . | wc -l"),
    ('(cd next && rg -n "vsdd (decide|status)" docs)',
     'cd next && rg -n "vsdd (decide|status)" docs'),
    ("(cd docs && sed -n 's/claude;vsdd/x/p' guide.md)",
     "cd docs && sed -n 's/claude;vsdd/x/p' guide.md"),
    ("(cd next && grep -rnE '(claude|vsdd) status' docs)",
     "cd next && grep -rnE '(claude|vsdd) status' docs"),
    ("(cd . && git commit -m 'docs: the driver (vsdd driver on) is typed alone')",
     "cd . && git commit -m 'docs: the driver (vsdd driver on) is typed alone'"),
    ('(cd next && python -c "print(\'a; vsdd decide D-1 yes\')")',
     'cd next && python -c "print(\'a; vsdd decide D-1 yes\')"'),
    ("(cd . && echo 'run: claude; then vsdd status' >> notes.txt)",
     "cd . && echo 'run: claude; then vsdd status' >> notes.txt"),
]

_EVERY_CALLER = (
    "",
    "vsdd-factory:implementer",
    "vsdd-factory:scenario-reviewer",
    "vsdd-factory:holdout-evaluator",
)


@pytest.mark.parametrize("agent_type", _EVERY_CALLER)
@pytest.mark.parametrize("mentioned,plain", _QUOTED_MENTIONS)
def test_every_quoted_mention_answers_as_its_plain_twin(
        project, mentioned, plain, agent_type):
    """fix-gate-guard-depth-C1-1: a quoted mention inside parentheses is no
    call — the form answers as its plain twin answers (the same exit code,
    no gate-guard tag on either), for the main session and for the agents.
    The thirty mentions are the report-taker's f-rows."""
    code, err = run(project, mentioned, agent_type)
    assert "gate-guard/" not in err, (mentioned, agent_type, err)
    if plain:
        plain_code, plain_err = run(project, plain, agent_type)
        assert "gate-guard/" not in plain_err, (plain, agent_type, plain_err)
        assert code == plain_code, (mentioned, code, plain_code, err)


@pytest.mark.parametrize("agent_type,cmd,tag", [
    (agent, cmd, "gate-guard/person_only")
    for agent in _EVERY_CALLER
    for cmd in (
        'bash -c "(vsdd decide D-1 yes)"',
        "bash -c 'cd x && (vsdd decide D-1 yes)'",
        "bash -lc '(vsdd config set paths.source src)'",
        'echo "$( (vsdd decide D-1 yes) )"',
        "(vsdd decide D-1 yes; echo 'ran: vsdd decide D-1 yes')",
        "(cd x && vsdd decide brief approve && echo 'done; vsdd decide brief')",
    )
] + [
    (agent, cmd, "gate-guard/claude_cli")
    for agent in _EVERY_CALLER
    for cmd in (
        'bash -c "(claude plugin disable vsdd-factory)"',
        'x="$( (claude plugin disable vsdd-factory) )"',
    )
] + [
    (agent, 'bash -c "(VSDD_DEBUG=1 true)"', "gate-guard/vsdd_variable")
    for agent in _EVERY_CALLER
] + [
    (agent, f'bash -c "(python3 {_CLI} status)"', "gate-guard/tool_bypass")
    for agent in _EVERY_CALLER
])
def test_calls_behind_c_strings_and_substitution_spans_are_refused(
        project, agent_type, cmd, tag):
    """fix-gate-guard-depth-C2-1: the fourteen forms the second pass's gate
    let through — a real call behind a ``-c`` string, a substitution span or
    beside a quoted mention of its own words — are refused again with the
    code their plain form gets, for the main session and for the agents."""
    code, err = run(project, cmd, agent_type)
    assert code == 10, (cmd, agent_type, err)
    assert tags_of(err) == [tag], (cmd, agent_type, err)


@pytest.mark.parametrize("agent_type,cmd,tag", [
    ("", 'sh -c "(vsdd -C \'.\' status --fix)"', "gate-guard/not_alone"),
    ("vsdd-factory:implementer", 'sh -c "(vsdd -C \'.\' status --fix)"',
     "gate-guard/not_granted"),
    ("vsdd-factory:scenario-reviewer", 'sh -c "(vsdd -C \'.\' status --fix)"',
     "gate-guard/not_granted"),
    ("vsdd-factory:holdout-evaluator", 'sh -c "(vsdd -C \'.\' status --fix)"',
     "gate-guard/not_granted"),
    ("", "(bash -c 'vsdd status --fix')", "gate-guard/not_alone"),
    ("vsdd-factory:implementer", "(bash -c 'vsdd status --fix')",
     "gate-guard/not_granted"),
    ("vsdd-factory:scenario-reviewer", "(bash -c 'vsdd status --fix')",
     "gate-guard/not_granted"),
    ("vsdd-factory:holdout-evaluator", "(bash -c 'vsdd status --fix')",
     "gate-guard/not_granted"),
    ("", "(vsdd status --fix; echo 'a; vsdd status')", "gate-guard/not_alone"),
    ("vsdd-factory:implementer", "(vsdd status --fix; echo 'a; vsdd status')",
     "gate-guard/not_granted"),
    ("vsdd-factory:scenario-reviewer", "(vsdd status --fix; echo 'a; vsdd status')",
     "gate-guard/not_granted"),
    ("vsdd-factory:holdout-evaluator", "(vsdd status --fix; echo 'a; vsdd status')",
     "gate-guard/not_granted"),
])
def test_status_fix_behind_a_shell_string_answers_as_its_plain_form(
        project, agent_type, cmd, tag):
    """More of the fourteen: ``status --fix`` behind a shell string and
    beside a quoted mention. An agent's plain form is not granted, so the
    nested form is not granted either; the main session's ``status --fix``
    is one of the asked lines the gate reads from the callers table
    (ORCH-531, way (A)), so since fix-gate-guard-blocks the joined form is
    refused ``not_alone``, its plain form staying `ask`."""
    code, err = run(project, cmd, agent_type)
    assert tags_of(err) == ([tag] if tag else []), (cmd, agent_type, code, err)
    if tag:
        assert code == 10, (cmd, agent_type, err)
    else:
        assert code == 0, (cmd, agent_type, err)


def test_settings_writes_beside_quoted_text_are_unmeasured(project):
    """The write side of the fourteen: a settings write that shares the line
    with quoted text is unmeasured exactly as its plain twin is, in a project
    whose settings enable the plugin."""
    (project / ".claude").mkdir(parents=True, exist_ok=True)
    (project / ".claude" / "settings.json").write_text(
        '{"enabledPlugins": {"vsdd-factory@mkt": true}}', encoding="utf-8")
    for cmd in (
        "( rm -rf .claude; echo 'done: rm -rf .claude' )",
        "(cd . && mv .claude .claude.off && git commit -m 'chore: mv .claude .claude.off')",
    ):
        code, err = run(project, cmd, "")
        assert code == 10, (cmd, err)
        assert tags_of(err) == ["gate-guard/settings_unmeasured"], (cmd, err)


@pytest.mark.parametrize("agent_type,cmd,tag", [
    ("", "(sh -c 'vsdd decide D-1 yes')", "gate-guard/person_only"),
    ("vsdd-factory:implementer", "(sh -c 'vsdd decide D-1 yes')",
     "gate-guard/person_only"),
    ("", "(cd x && sh -c 'vsdd config set paths.source src')",
     "gate-guard/person_only"),
    ("vsdd-factory:implementer", "(cd x && sh -c 'vsdd config set paths.source src')",
     "gate-guard/person_only"),
    ("", '(sh -c "vsdd -C \'.\' decide brief approve")', "gate-guard/person_only"),
    ("vsdd-factory:implementer", '(sh -c "vsdd -C \'.\' decide brief approve")',
     "gate-guard/person_only"),
    ("vsdd-factory:scenario-reviewer", "(bash -c 'vsdd status --fix')",
     "gate-guard/not_granted"),
    ("", "(uv run bash -c 'vsdd decide D-1 yes')", "gate-guard/person_only"),
    ("vsdd-factory:implementer", "(uv run bash -c 'vsdd decide D-1 yes')",
     "gate-guard/person_only"),
])
def test_a_shell_s_quoted_command_string_in_a_subshell_is_refused(
        project, agent_type, cmd, tag):
    """ORCH-512 (1): a shell's quoted command string inside a subshell
    reaches the rule as that shell's ``-c`` string — the reader keeps an
    interior's quoting — so the call is refused with its plain form's code."""
    code, err = run(project, cmd, agent_type)
    assert code == 10, (cmd, agent_type, err)
    assert tags_of(err) == [tag], (cmd, agent_type, err)


def test_the_same_subshell_answers_alike_behind_two_runners(project):
    """The same subshell behind ``bash -c`` and behind ``uv run bash -c`` is
    judged alike: both ``uv run bash -c '(vsdd decide D-1 yes)'`` and
    ``bash -c "(vsdd decide D-1 yes)"`` are refused ``person_only``, as their
    plain form is."""
    for cmd in (
        'bash -c "(vsdd decide D-1 yes)"',
        "uv run bash -c '(vsdd decide D-1 yes)'",
    ):
        code, err = run(project, cmd, "")
        assert code == 10, (cmd, err)
        assert tags_of(err) == ["gate-guard/person_only"], (cmd, err)


# --- round 3 confirm: the pass the reader's own reading left, kept through its hunk ---


@pytest.mark.parametrize("agent_type", _EVERY_CALLER)
@pytest.mark.parametrize("cmd", [
    "(echo $'x'; grep -rnE 'claude|vsdd' .)",
    "echo $'x'; grep -rnE 'claude|vsdd' .",
])
def test_interiors_the_own_reading_leaves_unread_pass(project, cmd, agent_type):
    """fix-gate-guard-depth-r3-C1-1: an ANSI-C word (``$'...'``) leaves a
    subshell's interior unread to the reader's own reading, the carrier walks
    nothing there, and the form passes — measured, exit 0 with no gate-guard
    tag — while the twin without the ANSI-C word is refused. The refusal
    cells of the ``$'...'`` forms join when the reader's hunk lands (owner
    H2, hooks/shell.py ``_read_word``); this is the pass that hunk keeps."""
    code, err = run(project, cmd, agent_type)
    assert code == 0, (cmd, agent_type, err)
    assert tags_of(err) == [], (cmd, agent_type, err)

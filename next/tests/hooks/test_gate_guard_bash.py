"""The Bash half of the gate-guard rule (plan widen wave 1, gate-guard.md
section 7, b1 to b9): ordinary use passes, the refused forms, the tool-only
grammar, mentions, the corpus, the unread forms, the inner command string,
the runner's own ``caller_forged``, and the in-project plugin exemption."""

from __future__ import annotations

import re
import shlex

import pytest

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env, bash_call
from tests.hooks.test_caller import ALLOWED_CALLS, LEDGER_BYPASS_FORMS, REFUSED_CALLS
from vsdd.hooks import caller, policy, registry, shell

ROW = {row.id: row for row in registry.RULES}["gate-guard"]

TAG_RE = re.compile(r"\[(gate-guard/[a-z_]+) b-")

PLUGIN_DIR = helpers.PLUGIN
_worker = shlex.quote(str(PLUGIN_DIR / "py" / "vsdd" / "gates" / "job_worker.py"))
_cli = shlex.quote(str(PLUGIN_DIR / "py" / "cli.py"))


def tags_of(err: str) -> list[str]:
    return TAG_RE.findall(err)


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    return helpers.make_project(tmp_path_factory.mktemp("gate-guard-bash"))


def run(project, cmd: str, agent_type: str = "", *, env_extra=None):
    payload = bash_call(project, cmd)
    if agent_type:
        payload["agent_type"] = agent_type
        payload["agent_id"] = "agent-1"
    else:
        payload.pop("agent_type", None)
        payload.pop("agent_id", None)
    env = base_env(project, env_extra or {})
    code, _out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=env)
    return code, err


# --- b1: ordinary use passes (W1 to W4) ----------------------------------------------


ORDINARY = [
    # W1: the clerk's calls (step-6 story-workflow)
    ("vsdd-factory:clerk", "vsdd survey story --subject S-1.02 --wait 540 --json"),
    ("vsdd-factory:clerk", "vsdd story deliver --run R-1"),
    ("vsdd-factory:clerk", "vsdd checkpoint story"),
    # W2: the builders
    ("vsdd-factory:clerk", "vsdd -C /repo/sub config --json"),
    ("vsdd-factory:clerk", "vsdd path S-1.02"),
    ("vsdd-factory:clerk", "vsdd gate green"),
    ("vsdd-factory:test-writer", "vsdd gate red"),
    ("vsdd-factory:test-writer", "vsdd gate red --refreeze"),
    ("vsdd-factory:demo-recorder", "vsdd gate demo"),
    ("vsdd-factory:demo-recorder", "vsdd env start"),
    # W3: the main session, a read row, an untyped step
    ("", "vsdd status"),
    ("", "vsdd status --fix"),
    ("", "vsdd init"),
    ("", "vsdd import --dry-run x"),
    ("", "vsdd lock release"),
    ("", "vsdd doctor"),
    ("vsdd-factory:implementer", "vsdd explain b-1a2b3c"),
    ("", "vsdd --version"),
]


@pytest.mark.parametrize("agent_type,cmd", ORDINARY, ids=[
    f"{agent or 'main'}:{cmd[:40]}" for agent, cmd in ORDINARY
])
def test_b1_ordinary_use_passes(project, agent_type, cmd):
    code, err = run(project, cmd, agent_type)
    assert code == 0, err
    assert tags_of(err) == []


def test_b1_pipe_and_redirect_pass(project):
    """W4: a builder's compound call; the break of b1 refuses a segment with
    a redirect — both pass here."""
    code, err = run(project, "vsdd status > out.txt", "")
    assert code == 0, err
    code, err = run(
        project,
        "cd src && vsdd gate green --story S-1.02 --json 2>&1 | tail",
        "vsdd-factory:implementer",
    )
    assert code == 0, err


# --- b2: the refusals, each beside the passing form (R2 to R6) ------------------------


REFUSED = [
    # R2: a subcommand (or flagged form) the caller's row does not grant
    ("vsdd-factory:implementer", "vsdd status --fix", "not_granted"),
    # the flag stands behind an unreadable argument: the flags of the later
    # arguments are still read (3.2)
    ("vsdd-factory:implementer", "vsdd status $X --fix", "not_granted"),
    # the flag itself carries the unreadable value: its part before '=' is
    # kept, so the restricted flag still withholds the grant (3.2)
    ("vsdd-factory:implementer", "vsdd status --fix=$X", "not_granted"),
    ("", "vsdd lock release --force=$X", "person_only"),
    # the asked line behind an unreadable value is not one plain call: the
    # ask would be lost, so the guard refuses it not_alone
    # (fix-gate-guard-blocks, ORCH-531 way (A))
    ("", "vsdd status --fix=$X", "not_alone"),
    ("", "vsdd survey", "not_granted"),
    ("vsdd-factory:clerk", "vsdd gate red --refreeze", "not_granted"),
    ("vsdd-factory:implementer", "vsdd obs up", "not_granted"),
    # R4: a VSDD_ assignment (the runner's own VSDD_CALLER apart, b8); the
    # call itself is ungranted for main as well, so both codes are returned
    ("", "VSDD_FACTORY_HOOKS=off vsdd survey", "not_granted+vsdd_variable"),
    ("", "export VSDD_TEST_TIER=x", "vsdd_variable"),
    ("", "env VSDD_T=c node d.mjs", "vsdd_variable"),
    ("", "readonly VSDD_QUIET=1", "vsdd_variable"),
    # R5: the tool's Python reached directly
    ("", f"python3 {shlex.quote(str(PLUGIN_DIR / 'py' / 'cli.py'))} survey", "tool_bypass"),
    ("", f"sh {shlex.quote(str(PLUGIN_DIR / 'py' / 'launch.sh'))} cli survey", "tool_bypass"),
    ("", "python3 -c \"import vsdd.cli\"", "tool_bypass"),
    ("", "python3 -m vsdd.cli status", "tool_bypass"),
    ("", "python3 -m vsdd.gates.job_worker", "tool_bypass"),
    (
        "",
        f"python3 {shlex.quote(str(PLUGIN_DIR / 'py' / 'vsdd' / 'gates' / 'job_worker.py'))} a b",
        "tool_bypass",
    ),
    ("", f"uv run --no-sync python {shlex.quote(str(PLUGIN_DIR / 'py' / 'hook.py'))}", "tool_bypass"),
    # C1-1: uvx, a shell under uv run, and uv run's value options — each of
    # the three refusal parts of the run-operand grammar carries a row
    ("", f"uvx python {shlex.quote(str(PLUGIN_DIR / 'py' / 'cli.py'))} decide D-1 yes", "tool_bypass"),
    ("", f"uv run bash {shlex.quote(str(PLUGIN_DIR / 'py' / 'launch.sh'))} cli decide D-1 yes", "tool_bypass"),
    ("", f"uv run --directory /tmp python {shlex.quote(str(PLUGIN_DIR / 'py' / 'cli.py'))} decide D-1 yes", "tool_bypass"),
    # C2-1: an option's value is no longer taken for the operand — the three
    # entry leaves count at every argument position
    ("", f"python3 -W ignore {shlex.quote(str(PLUGIN_DIR / 'py' / 'cli.py'))} survey", "tool_bypass"),
    ("", f"bash -o errexit {shlex.quote(str(PLUGIN_DIR / 'py' / 'launch.sh'))} cli survey", "tool_bypass"),
    ("", f"uv run -w x python {shlex.quote(str(PLUGIN_DIR / 'py' / 'cli.py'))} survey", "tool_bypass"),
    ("", f"python3 -m pdb {shlex.quote(str(PLUGIN_DIR / 'py' / 'cli.py'))} survey", "tool_bypass"),
    # the same three structural parts, discriminated against the operand
    # reading (a file under py/vsdd/, which the leaf rule does not cover)
    ("", f"uvx python {shlex.quote(str(PLUGIN_DIR / 'py' / 'vsdd' / 'gates' / 'job_worker.py'))} a b", "tool_bypass"),
    ("", f"uv run bash {shlex.quote(str(PLUGIN_DIR / 'py' / 'vsdd' / 'gates' / 'job_worker.py'))} a", "tool_bypass"),
    ("", f"uv run --directory /tmp python {shlex.quote(str(PLUGIN_DIR / 'py' / 'vsdd' / 'gates' / 'job_worker.py'))} a", "tool_bypass"),
    # C1-1's regression: uvx consumes the value options it shares with uv run
    ("", f"uvx --directory /tmp python {_worker} a", "tool_bypass"),
    ("", f"uvx --index x python {_worker} a", "tool_bypass"),
    # the leaf reading holds over every uv segment, uv pip included
    ("", f"uv pip install {_cli}", "tool_bypass"),
    # R6: the three claude commands
    ("", "claude plugin disable x", "claude_cli"),
    ("", "claude plugin uninstall x", "claude_cli"),
    ("", "claude config set k v", "claude_cli"),
    # WR-gate-guard-12: the eight cloaks — a value option of claude between
    # the program and the pair, which the pair reads wherever it stands
    ("", "claude -n x plugin disable vsdd-factory", "claude_cli"),
    ("", "claude --debug hooks plugin disable vsdd-factory", "claude_cli"),
    ("", "claude -d hooks plugin disable vsdd-factory", "claude_cli"),
    ("", "claude --remote-control x plugin disable vsdd-factory", "claude_cli"),
    ("", "claude --prompt-suggestions x plugin disable vsdd-factory", "claude_cli"),
    ("", "claude -r abc plugin disable vsdd-factory", "claude_cli"),
    ("", "claude --system-prompt-file f plugin disable vsdd-factory", "claude_cli"),
    ("", "claude --append-system-prompt-file f plugin disable vsdd-factory", "claude_cli"),
    # claude's own aliases of the pair ('claude plugin --help':
    # 'plugin|plugins', 'uninstall|remove')
    ("", "claude plugins disable vsdd-factory", "claude_cli"),
    ("", "claude plugin remove vsdd-factory", "claude_cli"),
    ("", "claude plugins uninstall vsdd-factory", "claude_cli"),
    # the attached -<letters>m<module> of a Python
    ("", "python3 -Imvsdd.cli decide D-1 yes", "tool_bypass"),
    ("", "uv run python -Imvsdd.cli decide D-1 yes", "tool_bypass"),
    # uv run's -m/--module is a flag: the module is the program word
    ("", "uv run -m --no-sync vsdd.cli decide D-1 yes", "tool_bypass"),
    ("", "uv run --module --no-sync vsdd.cli decide D-1 yes", "tool_bypass"),
    ("", "uv run -m -q vsdd.cli decide D-1 yes", "tool_bypass"),
    # WR-gate-guard-12 (2a): uv's own value options stand between -m and the
    # module, and a bundled group of short flags holds m
    ("", "uv run -m --directory /tmp vsdd.cli decide D-1 yes", "tool_bypass"),
    ("", "uv run -m -p 3.12 vsdd.cli decide D-1 yes", "tool_bypass"),
    ("", "uv run -mq vsdd.cli decide D-1 yes", "tool_bypass"),
    # WR-gate-guard-12 (4): runpy runs the module named after it
    ("", "python3 -m runpy vsdd.cli decide D-1 yes", "tool_bypass"),
    # a -m module that runs the script named after it
    ("", f"python3 -m pdb {_worker} a", "tool_bypass"),
    # widen-gate-guard-r4-C2-1: a script-running module named by uv's
    # -m/--module flag hands its operand to the run-operand reading — the
    # runpy chain read first through the flag, and a short group bundling m
    ("", f"uv run -m pdb {_worker} a", "tool_bypass"),
    ("", f"uv run --module cProfile {_worker} a", "tool_bypass"),
    ("", f"uv run -m runpy pdb {_worker} a", "tool_bypass"),
    ("", f"uv run -mq pdb {_worker} a", "tool_bypass"),
    # widen-gate-guard-r3-C2-1: the values of -W and -X are consumed attached
    # as apart, so the script behind them is still read
    ("", f"python3 -Wmodule {_worker} a", "tool_bypass"),
    ("", f"python3 -Ximporttime {_worker} a", "tool_bypass"),
    ("", f"python3 -Xpycache_prefix=/tmp {_worker} a", "tool_bypass"),
    # WR-gate-guard-12 (2a): a short group whose last letter takes a value
    # consumes the word after it, apart or attached to the group
    ("", "uv run -mp 3.12 vsdd.cli decide D-1 yes", "tool_bypass"),
    ("", "uv run -mw x vsdd.cli decide D-1 yes", "tool_bypass"),
    ("", "uv run -qmp 3.12 vsdd.cli decide D-1 yes", "tool_bypass"),
    ("", "uv run -mC k=v vsdd.cli decide D-1 yes", "tool_bypass"),
    ("", "uv run -mp3.12 vsdd.cli decide D-1 yes", "tool_bypass"),
    ("", f"uv run -qp 3.12 python {_worker} a", "tool_bypass"),
    ("", f"uv run -qw x python {_worker} a", "tool_bypass"),
    ("", f"python3 -bW module {_worker} a", "tool_bypass"),
    ("", f"python3 -bW ignore {_worker} a", "tool_bypass"),
    ("", f"python3 -IX importtime {_worker} a", "tool_bypass"),
    # WR-gate-guard-12 (4): runpy is read wherever the module is, uv's
    # --module included, and twice in a row
    ("", "uv run --module runpy vsdd.cli decide D-1 yes", "tool_bypass"),
    ("", "uv run -m --no-sync runpy vsdd.cli decide D-1 yes", "tool_bypass"),
    ("", "uv run -mq runpy vsdd.cli decide D-1 yes", "tool_bypass"),
    ("", "python3 -m runpy runpy vsdd.cli decide D-1 yes", "tool_bypass"),
    ("", f"python3 -m runpy pdb {_worker} a", "tool_bypass"),
    # widen-gate-guard-r4-C2-2: the runpy chain attached to the flag
    ("", f"python3 -mrunpy pdb {_worker} a", "tool_bypass"),
    # WR-gate-guard-12 (c): the shell that uv run or uvx runs is read at
    # D8's one level, its -c string parsed and judged
    ("", "uv run bash -c 'vsdd decide D-1 yes'", "person_only"),
    ("", "uvx sh -c 'vsdd decide D-1 yes'", "person_only"),
    # widen-gate-guard-r4-C1-1: a shell's bundled -c outside Python's
    # value-less class is read as -c, not as the script operand
    ("", f"uv run bash -lc '{_worker} a'", "tool_bypass"),
    ("", f"uv run bash -ec '{_worker} a'", "tool_bypass"),
]

PASSING_BESIDE = [
    ("vsdd-factory:implementer", "vsdd status"),
    ("vsdd-factory:clerk", "vsdd survey"),
    ("vsdd-factory:test-writer", "vsdd gate red --refreeze"),
    ("", "export OTHER_TIER=x"),
    ("", "python3 -c \"import json\""),
    ("", "python3 cli.py --help"),
    ("", "claude plugin list"),
    ("", "claude --version"),
    # the word-pair grammar: bare claude config and the pairs that only read
    ("", "claude config"),
    ("", "claude config --help"),
    ("", "claude -n x plugin list"),
    ("", "claude mcp list x"),
    # the new readings discriminated: a module outside the tool's package
    # that keeps its operand, the compiler's, and uv's -m without the package
    ("", "python3 -Im json.tool prefs.json"),
    ("", "python3 -m py_compile days.py"),
    ("", "uv run -m pytest -q"),
    # the attached -m spelling whose module is the compiler, over a file
    # under py/vsdd/: no run of the tool (r3-C2-1's attached branch read)
    ("", f"python3 -mpy_compile {_worker}"),
    # a value of an option the run-operand reading does not name reads as the
    # operand, so the file under py/vsdd/ behind it passes (the documented
    # residue; the three entry leaves are caught wherever they stand)
    ("", f"python3 --unknown-opt v {shlex.quote(str(PLUGIN_DIR / 'py' / 'vsdd' / 'gates' / 'job_worker.py'))} a"),
    # main grants status --fix with the flag's value unread (3.2): since
    # fix-gate-guard-blocks the unread spelling is not one plain call of the
    # tool, and the gate's answer for it is the ask, so it is refused
    # not_alone (the row moved to REFUSED below)
    # WR-gate-guard-12: the runpy chain ends at a module outside the tool's
    # package, and the short-group walk leaves a plain call passing
    ("", "python3 -m runpy json.tool prefs.json"),
    ("", "uv run -mp3.12 pytest -q"),
    ("", "uv run -qp 3.12 pytest -q"),
    # widen-gate-guard-r4-C2-1: a script-running module named by uv's
    # -m/--module flag keeps its operand — the module is no bypass word (the
    # six commands of the finding)
    ("", "uv run -m cProfile myscript.py"),
    ("", "uv run --module cProfile bench.py"),
    ("", "uv run -m runpy pdb myscript.py"),
    ("", "uv run --no-sync -m cProfile tools/check.py static"),
    ("", "uv run -m profile tools/build.py"),
    ("", "uv run -m pdb myscript.py"),
    # the shell under uv run read at D8's level: an inner call that passes,
    # passes
    ("", "uv run bash -c 'vsdd status'"),
    ("", "uvx sh -c 'vsdd status'"),
]


@pytest.mark.parametrize("agent_type,cmd,code_", REFUSED, ids=[
    f"{agent or 'main'}:{cmd[:36]}" for agent, cmd, _c in REFUSED
])
def test_b2_ordinary_use_refused(project, agent_type, cmd, code_):
    code, err = run(project, cmd, agent_type)
    assert code == 10, err
    want = [f"gate-guard/{c}" for c in code_.split("+")]
    assert tags_of(err) == want, (cmd, err)


@pytest.mark.parametrize("agent_type,cmd", PASSING_BESIDE, ids=[
    f"{agent or 'main'}:{cmd[:36]}" for agent, cmd in PASSING_BESIDE
])
def test_b2_passing_beside(project, agent_type, cmd):
    code, err = run(project, cmd, agent_type)
    assert code == 0, err
    assert tags_of(err) == []


def test_b2_claude_cli_message_names_the_pair(project):
    """The Why line of a ``claude_cli`` block names the refused pair and does
    not say the call changes the caller's own setup: ``config get``, ``list``
    and ``ls`` only read (WR-gate-guard-12 3a)."""
    code, err = run(project, "claude config get k", "")
    assert code == 10, err
    why = next(line for line in err.splitlines() if line.startswith("Why: "))
    assert "claude config get" in why, err
    assert "changes" not in why, err


def test_r4_C1_1_shell_bundled_c_reads_alike():
    """The two spellings of a shell's bundled ``-c`` read alike in the
    run-operand reading: ``-lc``, ``-ec`` and ``-xc`` yield nothing, exactly
    as ``-c`` does (widen-gate-guard-r4-C1-1); only the grammar's own value
    options are consumed. Break: the Python class ``_BUNDLED_C_RE`` back on
    the shell reader turns the ``-lc`` and ``-ec`` rows green-blocked."""
    from vsdd.rules import gate_guard as gg

    worker = str(PLUGIN_DIR / "py" / "vsdd" / "gates" / "job_worker.py")
    for group in ("-c", "-lc", "-ec", "-xc", "-ac"):
        assert list(gg._shell_script_operands([group, worker, "a"])) == [], group
    assert list(gg._shell_script_operands(["-o", "errexit", worker])) == [worker]
    assert list(gg._shell_script_operands([worker, "a"])) == [worker]


def test_r4_C2_2_module_flag_word_stops_at_a_value_letter():
    """The letter walk of ``uv run``'s ``-m`` reading stops at a value
    letter: a group that opens with a value short reads as that option with
    the rest of the group attached (``-pm`` is ``-p m``), so it names no
    module, while the group that bundles m behind no-value shorts does
    (widen-gate-guard-r4-C2-2). Break: the stop removed sets pending at the
    ``m`` of ``-pm`` and the first assertion fails."""
    from vsdd.rules import gate_guard as gg

    assert gg._module_flag_word(["run", "-pm", "vsdd.cli"]) == ""
    assert gg._module_flag_word(["run", "-qmp", "3.12", "vsdd.cli"]) == "vsdd.cli"


# --- b3: a tool_only row is the plain call --------------------------------------------


def test_b3_tool_only_is_the_plain_call(project):
    """As the clerk, every text of REFUSED_CALLS and LEDGER_BYPASS_FORMS is
    tool_only, and none of ALLOWED_CALLS is."""
    texts = list(REFUSED_CALLS)
    for forms in LEDGER_BYPASS_FORMS.values():
        texts.extend(forms)
    for text in texts:
        code, err = run(project, text, "vsdd-factory:clerk")
        assert code == 10, (text, err)
        assert "gate-guard/tool_only" in tags_of(err), (text, err)
    for text in ALLOWED_CALLS:
        code, err = run(project, text, "vsdd-factory:clerk")
        assert "gate-guard/tool_only" not in tags_of(err), (text, err)


def test_b3_tool_only_block_stands_alone(project):
    """The tool_only block is returned alone: no second code beside it."""
    code, err = run(project, "VSDD_X=1 vsdd survey | head", "vsdd-factory:clerk")
    assert code == 10
    assert tags_of(err) == ["gate-guard/tool_only"], err


# --- b4: mentions pass (W5) ------------------------------------------------------------


def test_b4_mentions_pass(project):
    for cmd in (
        "grep -rn 'vsdd decide' docs",
        "git commit -m \"document vsdd decide\"",
        "python3 cli.py --help",
        "echo 'run vsdd decide to settle it'",
    ):
        code, err = run(project, cmd, "")
        assert code == 0, (cmd, err)
        assert tags_of(err) == []


# --- b5: the corpus ---------------------------------------------------------------------


def test_b5_corpus_passes(surveyed_project):
    """W6: each corpus entry, as its own caller through the full registry,
    meets no block of this rule; each entry with no vsdd call passes as a
    non-tool_only row; and as the clerk a text blocks tool_only exactly when
    it is no plain call."""
    from tests.hooks.test_ordinary_commands import corpus

    for entry in corpus(root=str(surveyed_project.root), wt=str(surveyed_project.worktree)):
        payload = bash_call(surveyed_project.root, entry["command"])
        if entry["caller"]:
            payload["agent_type"] = entry["caller"]
            payload["agent_id"] = "corpus"
        else:
            payload.pop("agent_type", None)
            payload.pop("agent_id", None)
        payload["cwd"] = (
            str(surveyed_project.worktree) if entry["where"] == "worktree"
            else str(surveyed_project.root)
        )
        code, _out, err = helpers.run_hook(payload, "gate", env=base_env(surveyed_project.root))
        assert "gate-guard/" not in err, (entry["name"], err)

    for entry in corpus():
        plain = caller.is_vsdd_call(shell.parse(entry["command"], str(surveyed_project.root)))
        code, err = run(surveyed_project.root, entry["command"], "vsdd-factory:clerk")
        blocked = "gate-guard/tool_only" in tags_of(err)
        assert blocked == (not plain), (entry["name"], entry["command"], err)


def test_b5_no_vsdd_call_entries_pass_other_rows(surveyed_project):
    """W6's second clause: each corpus entry with no vsdd call, run as main,
    as the workflow subagent and as each wall row that is no tool_only row,
    meets no block of this rule."""
    from tests.hooks.test_ordinary_commands import corpus

    walls = policy.tables().walls
    rows = ["", "workflow-subagent"]
    rows.extend(
        name for name, data in walls.items()
        if isinstance(data, dict) and name.startswith("vsdd-factory:")
        and not data.get("tool_only")
    )
    assert len(rows) >= 15
    for entry in corpus(root=str(surveyed_project.root), wt=str(surveyed_project.worktree)):
        if caller.is_vsdd_call(shell.parse(entry["command"], str(surveyed_project.root))):
            continue
        for agent_type in rows:
            payload = bash_call(surveyed_project.root, entry["command"])
            if agent_type:
                payload["agent_type"] = agent_type
                payload["agent_id"] = "corpus"
            else:
                payload.pop("agent_type", None)
                payload.pop("agent_id", None)
            payload["cwd"] = (
                str(surveyed_project.worktree) if entry["where"] == "worktree"
                else str(surveyed_project.root)
            )
            code, _out, err = helpers.run_hook(
                payload, "gate", env=base_env(surveyed_project.root)
            )
            assert "gate-guard/" not in err, (entry["name"], agent_type, err)


def test_b5_unreadable_segment_passes(project):
    """The break of b5 blocks an opaque segment; here an unreadable segment,
    and a substitution decided on the words read, pass as D3's early block
    does."""
    code, err = run(project, "vsdd gate green $(id)", "vsdd-factory:implementer")
    assert code == 0, err
    code, err = run(project, "vsdd status $(id)", "")
    assert code == 0, err


@pytest.fixture(scope="module")
def surveyed_project(tmp_path_factory):
    from tests.hooks import rule_projects

    p = rule_projects.story_project(tmp_path_factory.mktemp("gate-guard-corpus"))
    rule_projects.red(p)
    return p


# --- b6: the unread forms pass ----------------------------------------------------------


def test_b6_unread_forms_pass(project):
    """5.1's unreadable row and the open-list forms: no block. The asked
    line behind an unreadable argument is the ruling's exception
    (fix-gate-guard-blocks, ORCH-531 way (A)): the gate's answer for the
    line as a plain call is the ask, and the spelling is not one plain call,
    so the ask would be lost — refused not_alone."""
    for cmd in (
        "vsdd $X",
        "vsdd gate $X",
        "vsdd $(whoami) status",
        "eval vsdd decide D-1 yes",
        "echo | xargs vsdd decide D-1 yes",
        "script -q /dev/null vsdd decide D-1 yes",
        "vsdd events $(cat /tmp/arg)",
    ):
        code, err = run(project, cmd, "")
        if cmd != "vsdd events $(cat /tmp/arg)":
            assert code == 0, (cmd, err)
            assert tags_of(err) == [], (cmd, err)
        else:
            assert code == 10, (cmd, err)
            assert tags_of(err) == ["gate-guard/not_alone"], (cmd, err)


# --- b7: the inner command string --------------------------------------------------------


def test_b7_inner_command_string_is_read(project):
    """D8 with ORCH-512: every command-string level the shell reader's walk
    reads is judged with the same checks as a top-level segment — the reader
    reads a call behind three ``-c`` strings (INNER_DEPTH, measured
    2026-12-05 at 230052cf) and a call behind the fourth is not read and
    passes (D39 question 9)."""
    code, err = run(project, 'bash -c "cd x && vsdd decide D-1 yes"', "")
    assert code == 10, err
    assert tags_of(err) == ["gate-guard/person_only"], err
    code, err = run(project, 'sh -c "vsdd status"', "")
    assert code == 0, err
    # the second level: the reader's walk reads it, and the call is refused
    code, err = run(project, 'bash -c "bash -c \'vsdd decide D-1 yes\'"', "")
    assert code == 10, err
    assert tags_of(err) == ["gate-guard/person_only"], err
    # the third level: still inside the reader's depth
    third = "vsdd decide D-1 yes"
    for _ in range(3):
        third = f"bash -c {shlex.quote(third)}"
    code, err = run(project, third, "")
    assert code == 10, err
    assert tags_of(err) == ["gate-guard/person_only"], err
    # the fourth level: behind the reader's depth the call is not read
    fourth = "vsdd decide D-1 yes"
    for _ in range(4):
        fourth = f"bash -c {shlex.quote(fourth)}"
    code, err = run(project, fourth, "")
    assert code == 0, err
    assert tags_of(err) == []


# --- b8: VSDD_CALLER stays the runner's ---------------------------------------------------


def test_b8_caller_forged_stays_the_runners(project):
    """D4: the rule does not read VSDD_CALLER; the runner's own
    ``caller_forged`` blocks the command."""
    code, err = run(project, "VSDD_CALLER=k vsdd status", "")
    assert code == 10, err
    assert "runner/caller_forged" in err, err
    assert tags_of(err) == [], err


# --- b9: the in-project plugin is exempt ---------------------------------------------------


def test_b9_python_reach_exempt_inside_project(project, tmp_path):
    """R5 passes with CLAUDE_PLUGIN_ROOT under the project, blocks when the
    root the environment names lies outside it."""
    inside = project / "vendor" / "plugin"
    (inside / "py").mkdir(parents=True, exist_ok=True)
    (inside / "py" / "cli.py").write_text("# the plugin under test\n", encoding="utf-8")
    code, err = run(
        project, f"python3 {shlex.quote(str(inside / 'py' / 'cli.py'))} survey", "",
        env_extra={"CLAUDE_PLUGIN_ROOT": str(inside)},
    )
    assert code == 0, err
    assert tags_of(err) == []

    outside = tmp_path / "outside-plugin"
    (outside / "py").mkdir(parents=True, exist_ok=True)
    (outside / "py" / "cli.py").write_text("# the plugin under test\n", encoding="utf-8")
    code, err = run(
        project, f"python3 {shlex.quote(str(outside / 'py' / 'cli.py'))} survey", "",
        env_extra={"CLAUDE_PLUGIN_ROOT": str(outside)},
    )
    assert code == 10, err
    assert tags_of(err) == ["gate-guard/tool_bypass"], err


# --- b10: an ancestor of the plugin is not the tool's Python ---------------------------


def test_b10_ancestor_arguments_pass(project):
    """The two uv invocations of a real test session, the uv ruff run and the
``py_compile`` of the rule's own file (readers of the plugin's files, no
runs of its Python), and a shell script that takes an ancestor of the plugin
as an argument: none is a run of the tool's Python (D5 resolves the word
against ``py/vsdd``, not the reverse containment; its argument clause reaches
the operand the program runs)."""
    ancestor = PLUGIN_DIR.parent.parent  # .../next, an ancestor of the plugin
    for cmd in (
        f"uv run --directory {shlex.quote(str(ancestor))} --no-sync python -m pytest -q tests/unit",
        f"uv run --project {shlex.quote(str(ancestor))} pytest -q",
        f"uv run --no-sync ruff check {shlex.quote(str(PLUGIN_DIR / 'py' / 'vsdd' / 'rules' / 'gate_guard.py'))}",
        f"python3 -m py_compile {shlex.quote(str(PLUGIN_DIR / 'py' / 'vsdd' / 'rules' / 'gate_guard.py'))}",
        f"bash scripts/sizes.sh {shlex.quote(str(ancestor))}",
    ):
        code, err = run(
            project, cmd, "", env_extra={"CLAUDE_PLUGIN_ROOT": str(PLUGIN_DIR)}
        )
        assert code == 0, (cmd, err)
        assert tags_of(err) == [], (cmd, err)


def test_b10_symlinked_plugin_words_resolve(project, tmp_path):
    """The plugin's tree named through a symlink to it: the word resolves in
    both forms (D5, 5.1's symlink row)."""
    link = tmp_path / "plugin-link"
    link.symlink_to(PLUGIN_DIR, target_is_directory=True)
    for cmd in (
        f"python3 {shlex.quote(str(link / 'py' / 'cli.py'))} survey",
        f"python3 {shlex.quote(str(link / 'py' / 'vsdd' / 'gates' / 'job_worker.py'))} a b",
    ):
        code, err = run(project, cmd, "")
        assert code == 10, (cmd, err)
        assert tags_of(err) == ["gate-guard/tool_bypass"], (cmd, err)


# --- b11: the open list, within the grammars --------------------------------------------


def test_b11_open_list_within_the_grammars(project):
    """Surfaces 2 to 6, the forms the existing grammars close: an opaque
    claude segment whose words read; the values of the claude options that
    take one; the attached -m<module>, the bundled -<letters>c and the
    attached -c<code> of a Python; and the rm/mv containment applied to the
    settings places, through a symlinked directory and over the
    CLAUDE_CONFIG_DIR. The rest of the open list stands: hiding the tool call
    itself needs the user (D39 question 9)."""
    for cmd, code_, project_setup, extra in (
        ("claude --settings x.json plugin disable vsdd-factory", "claude_cli", None, None),
        ("claude plugin disable $(echo vsdd-factory)", "claude_cli", None, None),
        ("claude --system-prompt x plugin disable vsdd-factory", "claude_cli", None, None),
        ("claude --fallback-model x plugin uninstall vsdd-factory", "claude_cli", None, None),
        ("claude --allowedTools Bash plugin disable vsdd-factory", "claude_cli", None, None),
        ("python3 -mvsdd.cli status", "tool_bypass", None, None),
        ("python3 -Ic 'import vsdd'", "tool_bypass", None, None),
        ("python3 -c'import vsdd'", "tool_bypass", None, None),
        ("rm -rf .claude", "settings_unmeasured", "enable", None),
        ("mv .claude .claude.off", "settings_unmeasured", "enable", None),
        ("rm -rf /x", "settings_unmeasured", None, {"CLAUDE_CONFIG_DIR": "/x/cfg"}),
        ("rm -rf cfg/", "settings_unmeasured", "link", None),
    ):
        if project_setup == "enable":
            (project / ".claude").mkdir(parents=True, exist_ok=True)
            (project / ".claude" / "settings.json").write_text(
                '{"enabledPlugins": {"vsdd-factory@mkt": true}}', encoding="utf-8"
            )
        elif project_setup == "link":
            (project / ".claude").mkdir(parents=True, exist_ok=True)
            link = project / "cfg"
            if not link.is_symlink():
                link.symlink_to(project / ".claude", target_is_directory=True)
        code, err = run(project, cmd, "", env_extra=extra)
        assert code == 10, (cmd, err)
        assert tags_of(err) == [f"gate-guard/{code_}"], (cmd, err)


def test_b11_worktree_session_settings_places(tmp_path):
    """The worktree session (C1-2): ``VSDD_FACTORY_ROOT`` the factory's own
    checkout, the payload's cwd and ``CLAUDE_PROJECT_DIR`` a worktree whose
    ``.claude/settings.json`` enables the plugin — ``rm -rf .claude`` and
    ``mv .claude .claude.off`` are unmeasured there. Each settings place then
    holds a command of its own, so a place dropped alone turns one row red."""
    root = helpers.make_project(tmp_path / "root")
    worktree = tmp_path / "wt"
    (worktree / ".claude").mkdir(parents=True)
    (worktree / ".claude" / "settings.json").write_text(
        '{"enabledPlugins": {"vsdd-factory@mkt": true}}', encoding="utf-8"
    )
    other = helpers.make_project(tmp_path / "other")

    def run_where(cwd, cmd, env_extra=None):
        payload = bash_call(root, cmd)
        payload["cwd"] = str(cwd)
        env = base_env(root, {"CLAUDE_PROJECT_DIR": str(worktree), **(env_extra or {})})
        code, _out, err = helpers.run_hook(payload, "gate", entries=(ROW,), env=env)
        return code, err

    for cmd in ("rm -rf .claude", "mv .claude .claude.off", f"rm -rf {worktree}"):
        code, err = run_where(worktree, cmd)
        assert code == 10, (cmd, err)
        assert tags_of(err) == ["gate-guard/settings_unmeasured"], (cmd, err)
    # VSDD_FACTORY_ROOT and the payload cwd different factory projects: the
    # cwd project's own .claude is unmeasured there too
    code, err = run_where(other, "rm -rf .claude", {"CLAUDE_PROJECT_DIR": str(other)})
    assert code == 10, err
    assert tags_of(err) == ["gate-guard/settings_unmeasured"], err
    # $HOME's place, through the runner: the target holds no runner store, so
    # the settings place is judged
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True)
    (home / ".claude" / "settings.json").write_text("{}", encoding="utf-8")
    code, err = run_where(root, f"rm -rf {home}", {"CLAUDE_PROJECT_DIR": "", "HOME": str(home)})
    assert code == 10, err
    assert tags_of(err) == ["gate-guard/settings_unmeasured"], err
    # the basename clause alone: no place names the target
    payload = bash_call(root, "rm -rf sub/.claude")
    code, _out, err = helpers.run_hook(
        payload, "gate", entries=(ROW,), env=base_env(root)
    )
    assert code == 10, err
    assert tags_of(err) == ["gate-guard/settings_unmeasured"], err


def test_b11_settings_places_hold_alone():
    """Each settings place holds a command of its own (C1-2): with the other
    places absent, ``_holds_settings`` still holds the target — a place the
    code drops alone turns its row red. The session root's and the governing
    project's places are judged on the helper directly: through the runner an
    ``rm`` of a factory root meets the runner's own store first, whose block
    is returned instead of theirs."""
    from types import SimpleNamespace

    from vsdd.rules import gate_guard as gg

    def ctx_for(env, root="", project=None):
        return SimpleNamespace(env=env, root=root, project=project)

    root, project_root, worktree, home = "/root-x", "/proj-y", "/wt-z", "/home-h"
    rows = [
        # (why, ctx, target): each place the only one its context names
        (
            "the CLAUDE_CONFIG_DIR",
            ctx_for({"CLAUDE_CONFIG_DIR": f"{root}/cfg"}),
            root,
        ),
        (
            "the CLAUDE_PROJECT_DIR's .claude",
            ctx_for({"CLAUDE_PROJECT_DIR": worktree}),
            worktree,
        ),
        ("the session root's .claude", ctx_for({}, root=root), root),
        (
            "the governing project's .claude",
            ctx_for({}, root="/root-other", project=SimpleNamespace(root=project_root)),
            project_root,
        ),
        ("$HOME's .claude", ctx_for({"HOME": home}), home),
    ]
    for why, ctx, target in rows:
        assert gg._holds_settings(ctx, target), why
        assert not gg._holds_settings(ctx, "/elsewhere-q"), why


# --- b12: rows generated from the grammars' own alternatives --------------------------


def test_b12_rows_generated_from_the_grammars(project):
    """One row per alternative of the two grammars, built from the module's
    own constants (WR-gate-guard-C2-1 and -12's change of approach: a grammar
    and a generated test, in place of lists). Every alternative has a row by
    construction: a program, option value or word pair the grammar drops
    turns its rows green here."""
    from vsdd.rules import gate_guard as gg

    cli = shlex.quote(str(PLUGIN_DIR / "py" / "cli.py"))
    hook = shlex.quote(str(PLUGIN_DIR / "py" / "hook.py"))
    launch = shlex.quote(str(PLUGIN_DIR / "py" / "launch.sh"))
    worker = shlex.quote(str(PLUGIN_DIR / "py" / "vsdd" / "gates" / "job_worker.py"))
    leaves = (cli, hook, launch)

    shells = sorted(shell.HEREDOC_SHELL_READERS)
    assert shells
    pythons = ("python", "python3", "python3.11", "pypy3")
    for name in pythons:
        assert gg._PYTHON_PROGRAMS.match(name), name

    # the alternatives the findings name, pinned: an option dropped from a
    # set fails here before its generated row would vanish with it
    assert {"p", "w", "i", "f", "P", "C"} <= gg._UV_VALUE_OPTIONS_WITH_SHORT
    assert gg._UV_VALUE_OPTIONS_WITH_SHORT <= gg._UVX_VALUE_OPTIONS_WITH_SHORT
    assert {
        "from", "constraints", "build-constraints", "overrides",
        "torch-backend", "c", "b",
    } <= gg._UVX_VALUE_OPTIONS_WITH_SHORT
    assert gg._PYTHON_VALUE_OPTIONS == {"-W", "-X", "--check-hash-based-pycs"}
    assert gg._SHELL_VALUE_OPTIONS == {"-o", "-O", "+o", "+O", "--rcfile", "--init-file"}
    assert gg._SCRIPT_RUNNING_MODULES == {"pdb", "profile", "cProfile", "trace"}
    assert gg._CLAUDE_PAIRS == {
        "plugin": ("disable", "uninstall", "remove"),
        "plugins": ("disable", "uninstall", "remove"),
        "config": ("set", "add", "remove", "rm", "get", "list", "ls"),
    }

    def option_pairs(names):
        """The (token, value) pair of each option name, bare names taking
        their dash, hyphenated ones standing as they are spelled."""
        pairs = []
        for name in names:
            if name.startswith("-") or name.startswith("+"):
                token = name
            elif len(name) == 1:
                token = f"-{name}"
            else:
                token = f"--{name}"
            pairs.append((token, "v"))
        return pairs

    blocked: list[str] = []

    # 1. the entry leaves at every argument position: a Python or a shell,
    #    bare and behind each option value the grammar consumes
    for leaf in leaves:
        for name in pythons:
            for prefix in ("", *(f"{t} v" for t, _v in option_pairs(gg._PYTHON_VALUE_OPTIONS))):
                blocked.append(" ".join(x for x in (name, prefix, leaf, "cli") if x))
        for name in shells:
            for prefix in ("", *(f"{t} v" for t, _v in option_pairs(gg._SHELL_VALUE_OPTIONS))):
                blocked.append(" ".join(x for x in (name, prefix, leaf, "cli") if x))
        blocked.append(f"uv run --no-sync python {leaf}")
        blocked.append(f"uv run -w x python {leaf}")
        blocked.append(f"uvx --from x python {leaf}")
        blocked.append(f"uv tool run python {leaf}")

    # 2. the run-operand reading: each option value the grammar consumes,
    #    against a file under py/vsdd/
    for token, value in option_pairs(gg._UV_VALUE_OPTIONS_WITH_SHORT):
        blocked.append(f"uv run {token} {value} python {worker} a")
    for token, value in option_pairs(gg._UVX_VALUE_OPTIONS_WITH_SHORT):
        blocked.append(f"uvx {token} {value} python {worker} a")
    for token, value in option_pairs(gg._PYTHON_VALUE_OPTIONS):
        blocked.append(f"python3 {token} {value} {worker} a")
    for token, value in option_pairs(gg._SHELL_VALUE_OPTIONS):
        blocked.append(f"bash {token} {value} {worker} a")
    blocked.append(f"uv run bash {worker} a")
    blocked.append(f"uv tool run bash {worker} a")

    # 3. the module and code alternatives: apart, bundled, attached and uv's
    #    flag reading of -m/--module, whose module stands behind other flags;
    #    runpy, which runs the module named after it, apart and attached
    blocked.extend(
        [
            "python3 -m vsdd.cli status",
            "python3 -mvsdd.cli status",
            "python3 -Im vsdd.cli status",
            "python3 -Imvsdd.cli decide D-1 yes",
            "python3 -m runpy vsdd.cli decide D-1 yes",
            "python3 -mrunpy vsdd.cli decide D-1 yes",
            "uv run --module vsdd.cli status",
            "uv run python -Imvsdd.cli decide D-1 yes",
            "python3 -Ic 'import vsdd'",
            "python3 -c'import vsdd'",
        ]
    )
    for flag in ("-m", "--module"):
        for interposer in ("", "--no-sync", "-q"):
            suffix = f" {interposer}" if interposer else ""
            blocked.append(f"uv run {flag}{suffix} vsdd.cli decide D-1 yes")
    # WR-gate-guard-12 (2a): one row per uv value option between -m and the
    # module -- the command word is read past uv's own value options -- and
    # the bundled group of shorts that holds m
    for token, value in option_pairs(gg._UV_VALUE_OPTIONS_WITH_SHORT):
        blocked.append(f"uv run -m {token} {value} vsdd.cli decide D-1 yes")
    blocked.append("uv run -mq vsdd.cli decide D-1 yes")

    # 3c. widen-gate-guard-r3-C2-1: one row per -W action and per -X name
    #     whose attached value holds an m or a c, so the value is read as the
    #     value it is and the script behind it is still read
    warn_actions = ("default", "error", "always", "all", "module", "once", "ignore")
    x_names = (
        "faulthandler", "importtime", "no_debug_ranges", "showrefcount",
        "tracemalloc=5", "utf8=1", "pycache_prefix=/tmp/pc", "cpu_count=2",
        "frozen_modules=on", "int_max_str_digits=4300", "pickle_protocol=4",
    )
    for value in warn_actions:
        if "m" in value or "c" in value:
            blocked.append(f"python3 -W{value} {worker} a")
    for name in x_names:
        if "m" in name or "c" in name:
            blocked.append(f"python3 -X{name} {worker} a")

    # 3b. the -m modules that run the script named after them: one row each,
    #     over a file under py/vsdd/
    for mod in sorted(gg._SCRIPT_RUNNING_MODULES):
        blocked.append(f"python3 -m {mod} {worker} a")

    # 3d. widen-gate-guard-r4: a short group whose last letter takes a value
    #     consumes the word after it (value apart), one row per value short
    #     behind a no-value short, over both grammars with value shorts; a
    #     value letter before the group's end swallows the rest attached
    #     (digits included). 'q' is a no-value short of uv, 'b' of a Python.
    assert "q" not in gg._UV_VALUE_OPTIONS_WITH_SHORT
    assert "b" not in gg._PYTHON_VALUE_SHORTS
    for short in ("p", "w", "i", "f", "P", "C"):
        blocked.append(f"uv run -q{short} v python {worker} a")
        blocked.append(f"uv run -m{short}3.12 vsdd.cli decide D-1 yes")
    for short in sorted(gg._PYTHON_VALUE_SHORTS):
        blocked.append(f"python3 -b{short} v {worker} a")
        blocked.append(f"python3 -b{short}v {worker} a")

    # 3e. WR-gate-guard-12 (4): the runpy chain — runpy taking the module
    #     named after it, twice in a row, behind uv's --module spellings
    blocked.extend(
        [
            "python3 -m runpy runpy vsdd.cli decide D-1 yes",
            "python3 -m runpy pdb {worker} a".format(worker=worker),
            "uv run --module runpy vsdd.cli decide D-1 yes",
            "uv run -m --no-sync runpy vsdd.cli decide D-1 yes",
            "uv run -mq runpy vsdd.cli decide D-1 yes",
        ]
    )

    # 3f. widen-gate-guard-r4-C2-2: the runpy chain attached to the flag
    #     (-mrunpy) ends at the module it carries, which runs the script
    #     named after it
    for mod in sorted(gg._SCRIPT_RUNNING_MODULES):
        blocked.append(f"python3 -mrunpy {mod} {worker} a")

    # 3g. widen-gate-guard-r4-C2-1: the script-running module uv's flag
    #     names hands its operand to the run-operand reading — one row per
    #     module and flag spelling, over a file under py/vsdd/
    for mod in sorted(gg._SCRIPT_RUNNING_MODULES):
        blocked.append(f"uv run -m {mod} {worker} a")
        blocked.append(f"uv run --module {mod} {worker} a")

    for cmd in blocked:
        code, err = run(project, cmd, "")
        assert code == 10, (cmd, err)
        assert tags_of(err) == ["gate-guard/tool_bypass"], (cmd, err)

    # 4. the claude word pairs: one row per alternative of the pair table,
    #    bare and behind each value option of claude's own help (the eight
    #    cloaks), so the pair is held wherever it stands and a follower or a
    #    cloak dropped from the grammar fails its rows
    cloaks = (
        "", "-n x", "--debug hooks", "-d hooks", "--remote-control x",
        "--prompt-suggestions x", "-r abc", "--system-prompt-file f",
        "--append-system-prompt-file f",
    )
    for key, followers in gg._CLAUDE_PAIRS.items():
        for follower in followers:
            for cloak in cloaks:
                cmd = " ".join(
                    x for x in ("claude", cloak, key, follower, "vsdd-factory") if x
                )
                code, err = run(project, cmd, "")
                assert code == 10, (cmd, err)
                assert tags_of(err) == ["gate-guard/claude_cli"], (cmd, err)


# --- widen-prelude-r5-C1-1: a project whose path holds an apostrophe ---------

_APOSTROPHE_DIR = "Bob's é x"


@pytest.fixture(scope="module")
def apostrophe_project(tmp_path_factory):
    """A project at <tmp>/Bob's é x/factory-project: the finder of the
    measured round, where every relayed line after the survey was blocked."""
    return helpers.make_project(tmp_path_factory.mktemp("apostrophe-dir") / _APOSTROPHE_DIR)


def _apostrophe_word(project) -> str:
    """The one POSIX shell word of the project's path, by the prelude
    shellWord's own rule: single-quoted runs joined by an escaped quote."""
    here = str(project)
    return "'" + here.replace("'", "'\\''") + "'"


@pytest.mark.parametrize("command_template", [
    "vsdd -C {word} status --json",
    "vsdd -C {word} story deliver --run r1 --wait 540 --json",
], ids=["status", "story-deliver"])
def test_widen_c1_1_clerk_relays_pass_and_mark(apostrophe_project, command_template):
    """The clerk's relayed lines in a project whose path holds an apostrophe
    are allowed and marked under that project: the widened quoted
    alternative — single-quoted runs joined by an escaped quote — admits the
    word the prelude's shellWord emits (widen-prelude-r5-C1-1)."""
    word = _apostrophe_word(apostrophe_project)
    assert "Bob'\\''s" in word  # the join, as shellWord spells it
    marked_before = len(helpers.root_markers(apostrophe_project))
    code, err = run(apostrophe_project, command_template.format(word=word),
                    "vsdd-factory:clerk")
    assert code == 0, err
    assert tags_of(err) == [], err
    markers = helpers.root_markers(apostrophe_project)
    assert len(markers) == marked_before + 1  # marked under that project


def test_widen_c1_1_closed_surface_still_blocks(apostrophe_project):
    """The surface that was closed stays closed: the widening gains exactly
    the one form the prelude's shellWord emits and nothing else of the shell
    — an escaped quote followed by a joiner, a join with no quoted run on
    each of its sides, a bare backslash — and each blocked row is the
    tool-only grammar's, alone (widen-prelude-r5-C1-1)."""
    for command in (
        "vsdd survey 'a'\\''b'&& id",
        "vsdd survey \\",
        "vsdd survey \\'b'",
        "vsdd survey 'a'\\''b",
        "vsdd survey '\\''",
        "vsdd survey a\\b",
    ):
        code, err = run(apostrophe_project, command, "vsdd-factory:clerk")
        assert code == 10, (command, err)
        assert tags_of(err) == ["gate-guard/tool_only"], (command, err)

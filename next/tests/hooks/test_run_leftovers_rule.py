"""The step-results refusal of an artifact of an earlier attempt
(ORCH-182), and the create-only wall it stands beside, through the real
rule rows: a caller whose row may only create the file is refused a result
whose ``artifacts`` names a file the state repository held before the run
began; a caller whose row may edit is not asked."""

from __future__ import annotations

import json
import os
import subprocess
import time

import pytest

from tests.hooks import rule_projects
from tests.hooks import runner_helpers as helpers
from tests.hooks.origin_steps import SHIPPED_ROW
from tests.hooks.test_runner import base_env
from tests.unit.caller_markers import shipped as shipped_marker
from vsdd.hooks import registry
from vsdd.state.steps import step_read

STEP_RESULTS = next(entry for entry in registry.RULES if entry.id == "step-results")
WRITE_SCOPES = next(entry for entry in registry.RULES if entry.id == "write-scopes")

REL = ".factory/analysis/codebase/security.md"


@pytest.fixture
def p(tmp_path_factory):
    """The surveyed story: a live run, a worktree, the plain [paths]."""
    return rule_projects.story_project(tmp_path_factory.mktemp("run-leftovers"))


def plant_tracked(root, *, dated: str = "2020-01-01T00:00:00Z") -> None:
    """The earlier attempt's file, committed into the state repository long
    before the run began — the state the continuation's opening survey
    leaves behind. With ``dated=""`` the commit is stamped now, after the
    run began."""
    path = root / REL
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# audit\n\nCWE-209.\n", encoding="utf-8")
    env = dict(os.environ)
    if dated:
        env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = dated
    env.update({"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
                "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"})
    for args in (["add", "analysis/codebase/security.md"],
                 ["commit", "-qm", "the audit of an earlier attempt"]):
        run = subprocess.run(["git", "-C", str(root / ".factory"), *args],
                             capture_output=True, text=True, env=env)
        assert run.returncode == 0, run.stderr


def a_result(p, **changes):
    result = rule_projects.step_result(p)
    result["artifacts"] = [REL]
    result.update(changes)
    return result


def call_step_results(p, result, *, agent_type="vsdd-factory:security-reviewer"):
    payload = helpers.payload("PreToolUse/structured-step.json")
    payload["agent_type"] = agent_type
    payload["cwd"] = str(p.root)
    payload["tool_input"] = result
    code, out, err = helpers.run_hook(payload, "gate", entries=(SHIPPED_ROW, STEP_RESULTS),
                                      env=base_env(p.root))
    rendered = json.loads(out) if out.strip() else None
    return code, err, rendered


def rule_ctx(p, result):
    """The rule's context with the shipped verdict the tree's helpers give
    (tests/unit/caller_markers.py, the stand-in row's own source): the
    step-results rule answers past the verdict, so every direct call
    carries one."""
    from vsdd.hooks.model import Ctx

    payload = helpers.payload("PreToolUse/structured-step.json")
    payload["agent_type"] = "vsdd-factory:security-reviewer"
    payload["cwd"] = str(p.root)
    payload["tool_input"] = result
    ctx = Ctx(payload, base_env(p.root), "gate", str(p.root))
    ctx.origin = shipped_marker()
    return ctx


def test_tracked_pre_run_artifact_refused(p):
    """A create-only caller naming the tracked pre-run file is refused, and
    nothing is stored."""
    plant_tracked(p.root)
    result = a_result(p)

    code, err, rendered = call_step_results(p, result)

    assert code == 10, err
    assert "step-results/artifact_not_written" in err, err
    assert rendered is None  # blocked: nothing said, nothing stored
    assert step_read(p.root, p.run, "story/S-9.01/implement.1") is None


def test_the_refusal_names_the_file_and_the_remedy(p):
    """The block names the file, its case — here, no done record names it:
    a person committed it by hand — and its fix tells the agent to write
    its own file and name it."""
    from vsdd.hooks.model import RuleConfig

    plant_tracked(p.root)
    ctx = rule_ctx(p, a_result(p))

    blocks = STEP_RESULTS.load()(ctx, RuleConfig())

    assert blocks, "the rule refused nothing"
    block = blocks[0]
    assert block.code == "artifact_not_written"
    assert REL in block.reason, block.reason
    # the case named in the reason (ORCH-182): the rule walked the done
    # records and found none naming the file, so the refusal says who left it.
    assert "a person committed by hand" in block.reason, block.reason
    # the remedy replaced (fix-run-leftovers-r3): the old text — "the next
    # survey sets it aside" — said what the row never does with a tracked
    # file; the new one says what the agent does with it.
    assert "a tracked file is never set aside" in block.fix, block.fix
    assert block.fix.startswith("Write your own file at the task path")


def test_a_done_record_names_the_run_in_the_refusal(p):
    """The done-record case of the refusal (ORCH-182, the ruled split): the
    rule — not the agent, whose row reads no file under
    ``.factory/local/runs`` — works the case out from the stored records
    and names the run whose done record holds the file. The fix does not
    send the agent reading: the file stands from that run, and the agent
    gives the result without it."""
    from vsdd.hooks.model import RuleConfig
    from vsdd.state import runs as runs_store
    from vsdd.state import steps as step_store

    plant_tracked(p.root)
    earlier = runs_store.run_open(
        p.root, workflow="story", cycle="", session="sess-earlier",
    )
    record = a_result(p)
    record["step"] = {**record["step"], "run": earlier["id"]}
    step_store.store_step(p.root, record, "clerk", "")

    ctx = rule_ctx(p, a_result(p))

    blocks = STEP_RESULTS.load()(ctx, RuleConfig())

    assert blocks, "the rule refused nothing"
    block = blocks[0]
    assert block.code == "artifact_not_written"
    assert f"a done record of run {earlier['id']} names it" in block.reason, block.reason
    assert block.fix.startswith("The step was done before"), block.fix
    assert f"the file stands from run {earlier['id']}" in block.fix, block.fix
    assert "Do not write or name it" in block.fix, block.fix
    assert "give the result without the file" in block.fix, block.fix
    assert "say in the summary" in block.fix, block.fix
    assert "Write your own file" not in block.fix, block.fix


def test_editor_caller_not_asked(p):
    """A caller whose row may edit the file is not asked: the result stores."""
    plant_tracked(p.root)

    code, err, _rendered = call_step_results(p, a_result(p),
                                             agent_type="vsdd-factory:implementer")

    assert code == 0, err
    stored = step_read(p.root, p.run, "story/S-9.01/implement.1")
    assert stored is not None
    assert stored["artifacts"] == [REL]


def test_untracked_named_file_stores(p):
    """An untracked file at the path is not refused: the tracked check."""
    path = p.root / REL
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# fresh\n", encoding="utf-8")

    code, err, _rendered = call_step_results(p, a_result(p))

    assert code == 0, err
    assert step_read(p.root, p.run, "story/S-9.01/implement.1") is not None


def test_committed_during_the_run_stores(p):
    """A file committed after the run began is this run's work, not an
    earlier attempt's: no refusal."""
    time.sleep(2.0)  # the run's start has whole-second resolution: pass it
    plant_tracked(p.root, dated="")
    code, err, _rendered = call_step_results(p, a_result(p))
    assert code == 0, err


def test_a_create_only_write_passes_a_fresh_path(p):
    """The wall half of the measured case: with the file set aside, the
    create-only caller's write of its own file passes; with an earlier
    attempt's file in place the wall refuses it."""
    payload = helpers.payload("PreToolUse/walls-write-write.json")
    payload["agent_type"] = "vsdd-factory:security-reviewer"
    payload["cwd"] = str(p.root)
    payload["tool_input"] = {
        "file_path": str(p.root / REL),
        "content": "# audit written by this attempt\n",
    }
    code, _out, err = helpers.run_hook(payload, "gate", entries=(WRITE_SCOPES,),
                                       env=base_env(p.root))
    assert code == 0, err

    plant_tracked(p.root, dated="1999-01-01T00:00:00Z")
    code, _out, err = helpers.run_hook(payload, "gate", entries=(WRITE_SCOPES,),
                                       env=base_env(p.root))
    assert code == 10, err
    assert "write-scopes/create_only" in err, err


def test_tracked_but_changed_stores(p):
    """A tracked pre-run file changed in the working tree is not what the
    state repository held unchanged: the result is not refused."""
    plant_tracked(p.root)
    (p.root / REL).write_text("# changed after the commit\n", encoding="utf-8")

    code, err, _rendered = call_step_results(p, a_result(p))

    assert code == 0, err
    assert step_read(p.root, p.run, "story/S-9.01/implement.1") is not None


def test_wall_fault_refuses_nothing(p, monkeypatch):
    """Planted: a walls table that does not load makes the caller's row
    unreadable. The fall-back is silence here — the wall rule names the
    fault its own way — so no block rises from the pre-run check."""
    from vsdd.hooks import policy
    from vsdd.hooks.model import RuleConfig

    def planted():
        raise policy.PolicyInvalid("the walls table does not parse (planted)")

    monkeypatch.setattr(policy, "tables", planted)
    ctx = rule_ctx(p, a_result(p))

    blocks = STEP_RESULTS.load()(ctx, RuleConfig())

    assert not blocks  # no block and no refusal: the fall-back is silence


def test_git_fault_refuses_nothing(p, monkeypatch):
    """Planted: every state git read fails. The tracking question answers
    no and the rule refuses nothing rather than crash on a git fault."""
    from vsdd.hooks.model import RuleConfig
    from vsdd.state import gitrun

    def planted(*args, **kwargs):
        raise gitrun.GitError("planted git fault", 128, "planted")

    monkeypatch.setattr(gitrun, "git", planted)
    plant_tracked(p.root)
    ctx = rule_ctx(p, a_result(p))

    blocks = STEP_RESULTS.load()(ctx, RuleConfig())

    assert not blocks  # no block and no refusal: the fall-back is silence


def test_after_a_failed_checkpoint_the_next_attempt_writes_and_stores(p):
    """The whole refusal-twice loop of ORCH-182 through the real commands:
    an attempt writes its file and stores no result, the run closes failed,
    the closing checkpoint leaves the file untracked, the next survey sets
    it aside, and the next attempt's write passes the wall and its result
    stores its own file."""
    from tests.unit import story_ready
    from tests.unit.story_ready import run_vsdd

    def status() -> str:
        import subprocess

        return subprocess.run(
            ["git", "-C", str(p.root / ".factory"),
             "status", "--porcelain=v1", "-uall"],
            capture_output=True, text=True, check=True,
        ).stdout

    # the attempt writes its file through the wall, and stores no result
    payload = helpers.payload("PreToolUse/walls-write-write.json")
    payload["agent_type"] = "vsdd-factory:security-reviewer"
    payload["cwd"] = str(p.root)
    payload["tool_input"] = {"file_path": str(p.root / REL), "content": "# one\n"}
    code, _out, err = helpers.run_hook(payload, "gate", entries=(WRITE_SCOPES,),
                                       env=base_env(p.root))
    assert code == 0, err
    # the write itself is the tool's: the file lands, no result is stored
    (p.root / REL).parent.mkdir(parents=True, exist_ok=True)
    (p.root / REL).write_text("# one\n", encoding="utf-8")

    # the run closes failed: the checkpoint's commit leaves the file out
    key = story_ready.write_caller(p.root)
    code, out, err = run_vsdd(
        p.root, "checkpoint", "story", "--run", p.run, "--outcome", "failed",
        "--json", environ={"HOME": str(p.root.parent), "VSDD_CALLER": key},
    )
    assert f"?? {REL.removeprefix('.factory/')}" in status(), status()
    import subprocess

    head = subprocess.run(
        ["git", "-C", str(p.root / ".factory"), "ls-tree", "-r", "HEAD", "--name-only"],
        capture_output=True, text=True, check=True,
    ).stdout
    assert "analysis/codebase/security.md" not in head

    # the next survey sets the file aside and opens a fresh run
    surveyed = rule_projects.survey(p.root, p.story)
    assert surveyed["run_id"] != p.run
    assert not (p.root / REL).exists()

    # the next attempt's write passes the wall on its own file
    payload["tool_input"] = {"file_path": str(p.root / REL),
                             "content": "# this attempt's own audit\n"}
    code, _out, err = helpers.run_hook(payload, "gate", entries=(WRITE_SCOPES,),
                                       env=base_env(p.root))
    assert code == 0, err

    # its result names its own file, and stores
    result = a_result(p)
    result["step"] = {**result["step"], "run": surveyed["run_id"]}
    code, err, _rendered = call_step_results(p, result)

    assert code == 0, err
    stored = step_read(p.root, surveyed["run_id"], "story/S-9.01/implement.1")
    assert stored is not None
    assert stored["artifacts"] == [REL]


def test_after_the_compaction_flush_the_next_attempt_writes_and_stores(p):
    """The measured PreCompact case of ORCH-182's class, through the real
    launcher: the attempt's file with no stored result is not committed by
    the flush the compaction rule runs (``sh py/launch.sh hook notify``) —
    the whole flush leaves the row's candidates out — so the next survey
    sets it aside, the next attempt's write passes the wall, and its result
    stores its own file."""
    def status() -> str:
        import subprocess

        return subprocess.run(
            ["git", "-C", str(p.root / ".factory"),
             "status", "--porcelain=v1", "-uall"],
            capture_output=True, text=True, check=True,
        ).stdout

    # the attempt writes its file through the wall, and stores no result
    payload = helpers.payload("PreToolUse/walls-write-write.json")
    payload["agent_type"] = "vsdd-factory:security-reviewer"
    payload["cwd"] = str(p.root)
    payload["tool_input"] = {"file_path": str(p.root / REL), "content": "# one\n"}
    code, _out, err = helpers.run_hook(payload, "gate", entries=(WRITE_SCOPES,),
                                       env=base_env(p.root))
    assert code == 0, err
    (p.root / REL).parent.mkdir(parents=True, exist_ok=True)
    (p.root / REL).write_text("# one\n", encoding="utf-8")

    # the compaction fires through the real launcher: `hook notify`
    launch_sh = helpers.PLUGIN / "py" / "launch.sh"
    precompact = helpers.payload("PreCompact/session-rules-automatic.json")
    precompact["cwd"] = str(p.root)
    fired = helpers.launch("sh", launch_sh, ["hook", "notify"], p.root,
                           stdin_text=json.dumps(precompact))
    assert fired.returncode == 0, fired.stderr

    assert f"?? {REL.removeprefix('.factory/')}" in status(), status()
    import subprocess

    head = subprocess.run(
        ["git", "-C", str(p.root / ".factory"), "ls-tree", "-r", "HEAD", "--name-only"],
        capture_output=True, text=True, check=True,
    ).stdout
    assert "analysis/codebase/security.md" not in head

    # the run closes failed, as the measured case's checkpoint did
    from tests.unit import story_ready
    key = story_ready.write_caller(p.root)
    code, out, err = story_ready.run_vsdd(
        p.root, "checkpoint", "story", "--run", p.run, "--outcome", "failed",
        "--json", environ={"HOME": str(p.root.parent), "VSDD_CALLER": key},
    )
    assert f"?? {REL.removeprefix('.factory/')}" in status(), status()

    # the next survey sets the file aside and opens a fresh run
    surveyed = rule_projects.survey(p.root, p.story)
    assert surveyed["run_id"] != p.run
    assert not (p.root / REL).exists()

    # the next attempt's write passes the wall on its own file, and stores
    payload["tool_input"] = {"file_path": str(p.root / REL),
                             "content": "# this attempt's own audit\n"}
    code, _out, err = helpers.run_hook(payload, "gate", entries=(WRITE_SCOPES,),
                                       env=base_env(p.root))
    assert code == 0, err

    result = a_result(p)
    result["step"] = {**result["step"], "run": surveyed["run_id"]}
    code, err, _rendered = call_step_results(p, result)

    assert code == 0, err
    stored = step_read(p.root, surveyed["run_id"], "story/S-9.01/implement.1")
    assert stored is not None
    assert stored["artifacts"] == [REL]


def test_an_ended_run_is_told_to_stop(p):
    """The rider ORCH-68, the step-result half, through the real hook: the
    refusal an agent of an ended run meets says the run has ended, that
    nothing this agent returns can be stored, and to stop — it never asks
    for another answer. The sentence is the rendered block's alone: the
    reason carries the store's message with the sentence taken out, so the
    block says it exactly once (ORCH-363, the ruled level)."""
    from vsdd.hooks.model import RuleConfig
    from vsdd.state.runs import RUN_ENDED_AGENT_SENTENCE, run_end

    run_end(p.root, p.run)

    code, err, _rendered = call_step_results(p, a_result(p))

    assert code == 10, err
    assert "step-results/run_not_live" in err, err
    assert "ended" in err, err
    assert step_read(p.root, p.run, "story/S-9.01/implement.1") is None

    # the block, read where the rule builds it
    ctx = rule_ctx(p, a_result(p))
    answered = STEP_RESULTS.load()(ctx, RuleConfig())
    blocks = answered if isinstance(answered, list) else [answered]

    assert blocks, "the rule refused nothing"
    block = blocks[0]
    assert block.code == "run_not_live", block.code
    assert "the run has ended" in block.reason, block.reason
    assert "Answer again" not in block.fix, block.fix
    # the sentence's one home is the runs store's constant
    # (fix-run-leftovers-r3-C1-3): the remedy carries it whole, with the
    # workflow's way back after it, and the rendered block holds it exactly
    # once.
    remedy = (
        RUN_ENDED_AGENT_SENTENCE.strip()
        + " The workflow is started again by its name, and the survey "
        "continues the run from its records."
    )
    assert block.fix == remedy, block.fix
    assert (block.reason + block.fix).count(RUN_ENDED_AGENT_SENTENCE.strip()) == 1, (
        block.reason + block.fix
    )
    # the strip takes the message's trailing period with it: no ".;" where
    # the stripped message meets the clause after it (ORCH-363, the nit)
    assert ".;" not in block.reason, block.reason


def test_the_cleared_sessions_block_keeps_the_way_back(p):
    """The cleared session's end through the real rule (ORCH-363, the ruled
    level): the reason keeps the person's way back — ``Run vsdd status`` —
    that the store's message carried, and the remedy holds the agent
    sentence once, with the workflow's way back beside it."""
    from vsdd.hooks.model import RuleConfig
    from vsdd.state.runs import RUN_ENDED_AGENT_SENTENCE, run_end

    run_end(p.root, p.run, reason="clear")

    ctx = rule_ctx(p, a_result(p))
    answered = STEP_RESULTS.load()(ctx, RuleConfig())
    blocks = answered if isinstance(answered, list) else [answered]

    assert blocks, "the rule refused nothing"
    block = blocks[0]
    assert block.code == "run_not_live", block.code
    assert "the session was cleared" in block.reason, block.reason
    assert "Run vsdd status" in block.reason, block.reason
    assert block.fix.startswith(RUN_ENDED_AGENT_SENTENCE.strip()), block.fix
    assert "The workflow is started again by its name" in block.fix, block.fix
    assert (block.reason + block.fix).count(RUN_ENDED_AGENT_SENTENCE.strip()) == 1, (
        block.reason + block.fix
    )
    assert ".;" not in block.reason, block.reason


def test_a_run_ended_between_the_checks_is_told_to_stop(p, monkeypatch):
    """The race the liveness block cannot cover (ORCH-363): the run ends
    between the liveness answer and the store, so the store's own
    ``run_not_live`` refuses the result. The agent is told the ended
    remedy — the same words the liveness block says, from the same home —
    the sentence stands once over reason and fix, the answer-again text is
    never shown to an agent of an ended run (the rider ORCH-68), and no
    ".;" mars the stripped reason."""
    import vsdd.rules.step_results as step_results_module
    from vsdd.hooks.model import RuleConfig
    from vsdd.state.runs import RUN_ENDED_AGENT_SENTENCE, run_end

    # the liveness check answers nothing here: the store's own refusal is
    # what the race leaves the agent with
    monkeypatch.setattr(step_results_module, "_liveness_block", lambda ctx, step: None)
    run_end(p.root, p.run)

    ctx = rule_ctx(p, a_result(p))
    answered = STEP_RESULTS.load()(ctx, RuleConfig())
    blocks = answered if isinstance(answered, list) else [answered]

    assert blocks, "the rule refused nothing"
    block = blocks[0]
    assert block.code == "run_not_live", block.code
    assert (block.reason + block.fix).count(RUN_ENDED_AGENT_SENTENCE.strip()) == 1, (
        block.reason + block.fix
    )
    assert "Answer again" not in block.fix, block.fix
    assert ".;" not in block.reason, block.reason


def test_every_other_refusal_keeps_the_answer_again_text(p, monkeypatch):
    """The unknown run keeps its own remedy (r3-C2-3, brought level through
    the real rule, ORCH-363): the liveness block answers before the store,
    and the run it knows nothing of is told to return under the live run
    the prompt named — the ended sentence is the ended run's alone."""
    from vsdd.hooks.model import RuleConfig

    ctx = rule_ctx(p, a_result(p))
    ctx.tool_input["step"] = {**ctx.tool_input["step"], "run": "r-unknown-00"}
    answered = STEP_RESULTS.load()(ctx, RuleConfig())
    blocks = answered if isinstance(answered, list) else [answered]

    assert blocks, "the rule refused nothing"
    block = blocks[0]
    assert block.code == "run_not_live", block.code
    assert "no live run" in block.reason, block.reason
    assert block.fix.startswith("Return again only as a step of the live run"), block.fix


def test_the_gate_of_an_ended_run_carries_the_sentence(tmp_path):
    """The rider ORCH-68, the gate half, through the real gate command: the
    ``admission refused: run <id> ended <time>`` line carries the same
    sentence — the run has ended, stop — and asks for no other answer."""
    from tests.unit import gate_project

    root, run = gate_project.make_project(tmp_path)
    gate_project.red_commit(root)
    from vsdd.state.runs import run_end

    run_end(root, run)
    env = gate_project.env_with(root, gate_project.IMPLEMENTER)
    code, result, _err = gate_project.run_gate(
        root, "gate", "red", "--story", gate_project.STORY, "--run", run, env=env
    )

    assert code == 1 and result["ok"] is False and result["passed"] is False
    refused = [one for one in result["failures"] if "admission refused" in one]
    assert refused, result["failures"]
    line = refused[0]
    assert f"run {run!r} ended" in line or f"run '{run}' ended" in line, line
    assert "The run has ended" in line, line
    assert "stop and say so in your last message" in line, line
    assert "Answer again" not in line, line


def test_the_cleared_sessions_end_carries_both_sentences(tmp_path):
    """The cleared session's arm of the ended message (ORCH-68, the ruled
    tests): the person's way back — ``Run vsdd status`` — and the agent
    sentence ride in the same admission refusal, and neither asks the agent
    for another answer."""
    from tests.unit import gate_project

    root, run = gate_project.make_project(tmp_path)
    gate_project.red_commit(root)
    from vsdd.state.runs import run_end

    run_end(root, run, reason="clear")
    env = gate_project.env_with(root, gate_project.IMPLEMENTER)
    code, result, _err = gate_project.run_gate(
        root, "gate", "red", "--story", gate_project.STORY, "--run", run, env=env
    )

    assert code == 1 and result["ok"] is False and result["passed"] is False
    refused = [one for one in result["failures"] if "admission refused" in one]
    assert refused, result["failures"]
    line = refused[0]
    assert "the session was cleared" in line, line
    assert "Run vsdd status" in line, line
    assert "The run has ended" in line, line
    assert "stop and say so in your last message" in line, line
    assert "Answer again" not in line, line


def test_a_refusal_of_another_code_keeps_the_answer_again(p, monkeypatch):
    """A store refusal of another code — here ``bad_identity``, a malformed
    step identity — keeps the answer-again text: the ended-run sentence is
    the liveness block's alone (ORCH-363), so a store refusal the rule
    reaches past a live run's liveness check asks for another answer."""
    from vsdd.hooks.model import RuleConfig
    from vsdd.state import steps as step_store
    from vsdd.state.store import StoreRefused

    def planted(*_args, **_kwargs):
        raise StoreRefused("bad_identity", "malformed step identity (planted)")

    monkeypatch.setattr(step_store, "store_step", planted)
    ctx = rule_ctx(p, a_result(p))
    answered = STEP_RESULTS.load()(ctx, RuleConfig())
    blocks = answered if isinstance(answered, list) else [answered]

    assert blocks, "the rule refused nothing"
    block = blocks[0]
    assert block.code == "bad_identity", block.code
    assert block.fix.startswith("Answer again"), block.fix
    assert "The run has ended" not in block.fix, block.fix


def test_a_failed_record_naming_the_file_answers_the_hand_case(p):
    """A stored FAILED record that names the tracked file is no done
    record: the walk's status filter drops it, and the refusal answers the
    hand case (fix-run-leftovers-r3-C2-1)."""
    from vsdd.hooks.model import RuleConfig
    from vsdd.state import runs as runs_store
    from vsdd.state import steps as step_store

    plant_tracked(p.root)
    earlier = runs_store.run_open(
        p.root, workflow="story", cycle="", session="sess-failed",
    )
    record = a_result(p)
    record["step"] = {**record["step"], "run": earlier["id"]}
    record["status"] = "failed"
    step_store.store_step(p.root, record, "clerk", "")

    ctx = rule_ctx(p, a_result(p))
    answered = STEP_RESULTS.load()(ctx, RuleConfig())
    blocks = answered if isinstance(answered, list) else [answered]

    assert blocks, "the rule refused nothing"
    block = blocks[0]
    assert block.code == "artifact_not_written", block.code
    assert "a person committed by hand" in block.reason, block.reason
    assert "stands from run" not in block.fix, block.fix
    assert "a tracked file is never set aside" in block.fix, block.fix


def test_an_unreadable_runs_tree_names_the_records_fault(p):
    """A run record that does not parse makes the done-record
    walk unreadable: the refusal says the step records could not be read —
    it claims no person's hand without having measured the case — and keeps
    the hand-case fix (fix-run-leftovers-r3-C2-1)."""
    plant_tracked(p.root)
    corrupt = p.root / ".factory" / "local" / "runs" / "r-20261206-0000-zz" / "run.json"
    corrupt.parent.mkdir(parents=True, exist_ok=True)
    corrupt.write_text("{not json", encoding="utf-8")

    from vsdd.hooks.model import RuleConfig

    ctx = rule_ctx(p, a_result(p))
    answered = STEP_RESULTS.load()(ctx, RuleConfig())
    blocks = answered if isinstance(answered, list) else [answered]

    assert blocks, "the rule refused nothing"
    block = blocks[0]
    assert block.code == "artifact_not_written", block.code
    assert "the step records could not be read" in block.reason, block.reason
    assert "a person committed by hand" not in block.reason, block.reason
    assert "a tracked file is never set aside" in block.fix, block.fix


def test_a_stray_file_among_the_runs_leaves_the_measured_case_named(p):
    """A plain file under ``.factory/local/runs`` — Finder's ``.DS_Store``
    — is no store fault (fix-run-leftovers-r3-C2-3): the done-record walk
    passes it over, and the refusal names the case it measured, a person's
    hand, not records it could not read."""
    plant_tracked(p.root)
    stray = p.root / ".factory" / "local" / "runs" / ".DS_Store"
    stray.parent.mkdir(parents=True, exist_ok=True)
    stray.write_bytes(b"junk")

    from vsdd.hooks.model import RuleConfig

    ctx = rule_ctx(p, a_result(p))
    answered = STEP_RESULTS.load()(ctx, RuleConfig())
    blocks = answered if isinstance(answered, list) else [answered]

    assert blocks, "the rule refused nothing"
    block = blocks[0]
    assert block.code == "artifact_not_written", block.code
    assert "a person committed by hand" in block.reason, block.reason
    assert "the step records could not be read" not in block.reason, block.reason
    assert "a tracked file is never set aside" in block.fix, block.fix

"""The round's words, held where their readers meet them (ORCH-592 with
ORCH-617, the round fix-session-hand): the main row's remedy and the builder's,
a fix_override note, the drive skill's step against the shared failure
paragraph, the briefing's standing line, the dispatcher's crash sentence and
the three remedies of ORCH-617 — each through the real hook runner in process
(the rule cases' harness). Every case the round rules red on the round's base
is red there: the texts pinned here did not stand when the round was cut."""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

from tests.hooks import rule_projects
from tests.hooks import runner_helpers as helpers
from tests.hooks.runner_helpers import payload, run_hook
from tests.hooks.test_runner import base_env
from tests.lint.test_fix_session_hand_remedies import (
    EXPECTED_MAIN_FIX,
    EXPECTED_PLAIN_HEAD,
    EXPECTED_PLAIN_TAIL,
    EXPECTED_PLUGIN_WRITE,
    EXPECTED_SAVED_FIX,
)
from vsdd.hooks import registry
from vsdd.hooks.model import Ctx, RuleConfig

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"

MERGE_ROW = next(entry for entry in registry.RULES if entry.id == "merge-guard")
GATE_ROW = next(entry for entry in registry.RULES if entry.id == "gate-guard")
WRITE_ROW = next(entry for entry in registry.RULES if entry.id == "write-scopes")

IMPLEMENTER = "vsdd-factory:implementer"

#: The builder's sentence, byte for byte as the base's ``_block`` gives it to
#: every row but main (the round's ruling leaves it standing there).
THE_BUILDERS_SENTENCE = (
    "Run the git command by itself, plainly, from the story worktree; or run "
    "the tool instead: vsdd story deliver or vsdd release."
)

#: The main row's ``Why:`` line, byte for byte as the base's answer reads it.
THE_MAIN_WHY = (
    "git commit on develop, a guarded branch (guarded: develop, develop), "
    "changes it outside the tool."
)

#: The briefing's standing line (ORCH-592): first of the runner lines, at
#: every SessionStart of a main session, never the line the ceiling cuts.
STANDING_LINE = (
    "This session does no step's work by hand, changes nothing of the plugin "
    "and commits nothing for a story under way: it tells the person."
)

#: The drive skill's step 8 (ORCH-592), after step 7 and alone: the shared
#: failure paragraph below it is the one text every skill holds.
THE_DRIVE_STEP = (
    "8. A run that ends `failed` or `blocked`, or on a tool's own fault, is "
    "not repaired by you: tell the person what it returned. Do no step's work "
    "by hand, change nothing of the plugin and commit nothing for a story."
)

#: The dispatcher's sentence after a crash's own text (ORCH-617), under 170
#: characters: a fault of the factory's own code, reported and stopped.
CRASH_SENTENCE = (
    "This is a fault of the factory's own code: report it as it stands and "
    "stop; change nothing of the plugin, its installed copy or its repository."
)

#: The drive skill's failure section, byte for byte as the base holds it.
THE_FAILURE_SECTION = """## If something fails

A command that exits 127, exits with a code this page does not name, or prints no JSON object where `--json` was given, could not run: show what it printed and stop. Do not call `vsdd` another way, search for it, or do its work by hand. If a hook blocks a call, do what its `Instead:` line says. A `vsdd driver` line that exits 2 and says its call carried no caller marker was not run alone: run that one line again as its own Bash call, once; if it says so a second time, show what it printed and stop. When a failure this section names stops the loop after step 1 succeeded, run `vsdd driver off`; the pause of step 3 is no failure and leaves the flag paused.
"""


def _instead_of(err: str) -> str:
    found = re.findall(r"^Instead: (.*)$", err, re.M)
    assert len(found) == 1, err
    return found[0]


def _merge_block(root, command, agent_type=None):
    data = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "session_id": "sess-fix-session-hand",
        "cwd": str(root),
        "tool_input": {"command": command},
    }
    if agent_type:
        data["agent_type"] = agent_type
        data["agent_id"] = "agent-1"
    code, _out, err = run_hook(data, "gate", entries=(MERGE_ROW,), env=base_env(root))
    return code, err


def _gate_edit_block(root, file_path):
    data = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Edit",
        "session_id": "sess-fix-session-hand",
        "cwd": str(root),
        "tool_input": {
            "file_path": str(file_path),
            "old_string": "a",
            "new_string": "b",
        },
    }
    code, _out, err = run_hook(data, "gate", entries=(GATE_ROW,), env=base_env(root))
    return code, err


def _write_ctx(root, file_path):
    data = helpers.payload("PreToolUse/walls-write-write.json")
    data["tool_name"] = "Write"
    data["cwd"] = str(root)
    data.pop("agent_type", None)
    data.pop("agent_id", None)
    data["tool_input"] = {"file_path": str(file_path), "content": "x\n"}
    return Ctx(data, base_env(root), "gate", str(root))


def _brief_ctx(project, extra=None):
    data = payload("SessionStart/startup.json")
    data.update(extra or {})
    return Ctx(data, base_env(project), "brief", str(project))


# --- ORCH-592: the merge guard's row main ------------------------------------


def test_the_main_rows_commit_remedy_is_the_sessions_own(tmp_path):
    """A commit on a guarded branch by the main session: the remedy is the
    session's own — no builder's sentence, the person at the end."""
    p = rule_projects.story_project(tmp_path)
    code, err = _merge_block(p.root, 'git commit -am "Remove the unused import"')
    assert code == 10, err
    assert "merge-guard/commit_on_guarded" in err, err
    assert f"Why: {THE_MAIN_WHY}" in err, err
    instead = _instead_of(err)
    assert "Run the git command" not in instead, instead
    assert "story worktree" not in instead, instead
    assert "/vsdd-factory:feature" in instead, instead
    assert instead.endswith("tell the person what you wanted to commit."), instead
    assert len(instead) < 300, instead


def test_a_builders_row_keeps_the_base_sentence(tmp_path):
    """The same commit by a builder: the remedy reads byte for byte as on the
    base — the round moved nothing of it."""
    p = rule_projects.story_project(tmp_path)
    code, err = _merge_block(
        p.root, 'git commit -am "Remove the unused import"', agent_type=IMPLEMENTER
    )
    assert code == 10, err
    assert _instead_of(err) == THE_BUILDERS_SENTENCE, err


def test_a_fix_override_note_stands_for_the_main_row(tmp_path):
    """A verdict's own note (a HEAD or a .git pointer written by hand: a
    person's work) is the remedy for every row, the main row included; and the
    main row without a note reads the session's own line."""
    import vsdd.rules.merge_guard as merge_guard

    p = rule_projects.story_project(tmp_path)
    ctx = Ctx(
        helpers.payload("PreToolUse/bash-main.json"),
        base_env(p.root),
        "gate",
        str(p.root),
    )
    overridden = merge_guard._block(ctx, "commit_on_guarded", "reason", "a person's note")
    assert overridden.fix == "a person's note"
    plain = merge_guard._block(ctx, "commit_on_guarded", "reason")
    assert plain.fix == EXPECTED_MAIN_FIX, plain.fix


# --- ORCH-592: the drive skill's step ----------------------------------------


def test_the_drive_skill_holds_its_step_and_keeps_its_failure_section():
    skill = (PLUGIN / "skills" / "drive" / "SKILL.md").read_text(encoding="utf-8")
    assert skill.count(THE_DRIVE_STEP) == 1, skill
    after_seven = skill.index("7. After a compaction")
    assert skill.index(THE_DRIVE_STEP) > after_seven
    section = skill[skill.index("## If something fails") :]
    assert section == THE_FAILURE_SECTION


# --- ORCH-592: the standing line of the briefing ------------------------------


def test_the_standing_line_stands_first_for_a_main_session(tmp_path):
    """The standing line, once, first of the runner lines, at most 140
    characters — measured against a second runner line (the auto-allow scope
    of the project's configuration), and the whole text through the real hook
    carries it."""
    import vsdd.rules.session_briefing as rule

    project = helpers.make_project(tmp_path)
    (project / ".factory" / "factory.toml").write_text(
        'schema = 1\n[hooks.rules.auto-allow]\nscope = "core"\n', encoding="utf-8"
    )
    ctx = _brief_ctx(project)
    assert len(STANDING_LINE) <= 140, STANDING_LINE
    runner = rule._runner_lines(ctx, "startup")
    assert runner[0] == STANDING_LINE, runner
    assert runner[1] == "The auto-allow scope is core.", runner
    assert runner.count(STANDING_LINE) == 1, runner
    code, out, err = run_hook(
        payload("SessionStart/startup.json"), "brief", env=base_env(project)
    )
    assert code == 0, err
    text = json.loads(out)["hookSpecificOutput"]["additionalContext"]
    assert text.count(STANDING_LINE) == 1, text


def test_a_subagent_gets_no_standing_line(tmp_path):
    import vsdd.rules.session_briefing as rule

    project = helpers.make_project(tmp_path)
    ctx = _brief_ctx(project, {"agent_id": "agent_1"})
    assert rule.check(ctx, RuleConfig()) is None
    sub = payload("SessionStart/startup.json") | {"agent_id": "agent_1"}
    code, out, err = run_hook(sub, "brief", env=base_env(project))
    assert code == 0, err
    rendered = json.loads(out) if out.strip() else {}
    assert STANDING_LINE not in json.dumps(rendered), rendered


def test_the_standing_line_survives_the_ceiling_cut(tmp_path, monkeypatch):
    """The ceiling cuts the joined text from the bottom; the standing line,
    first of the runner lines, is never the line it cuts. The fixture makes
    the cut really happen: a failed flush whose session's compaction started
    first stands as a 3,000-character runner line, and the patched ceiling
    removes it — its head is gone from the text the rule answers."""
    import vsdd.rules.session_briefing as rule

    project = helpers.make_project(tmp_path)
    events = project / "events"
    events.mkdir(parents=True, exist_ok=True)
    now = time.time()
    day = time.strftime("%Y-%m-%d", time.gmtime(now))
    start = json.dumps(
        {"v": 1, "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now)),
         "type": "compaction.start", "severity": "info",
         "session_id": "sess_9f83ab", "trigger": "manual"}
    )
    failed = json.dumps(
        {"v": 1, "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now + 1)),
         "type": "compaction.flush_failed", "severity": "error",
         "session_id": "sess_9f83ab", "error": "e" * 3_000}
    )
    (events / f"{day}.jsonl").write_text(start + "\n" + failed + "\n", encoding="utf-8")
    monkeypatch.setattr(rule, "RULE_CEILING", 800)
    flushed = "The state flush before the last compaction failed"
    runner = rule._runner_lines(_brief_ctx(project), "startup")
    assert runner[0] == STANDING_LINE, runner
    assert runner[-1].startswith(flushed) and len(runner[-1]) > 3_000, runner
    code, out, err = run_hook(
        payload("SessionStart/startup.json"), "brief", env=base_env(project)
    )
    assert code == 0, err
    text = json.loads(out)["hookSpecificOutput"]["additionalContext"]
    assert len(text) <= 800, len(text)
    assert STANDING_LINE in text, text
    assert "e" * 100 not in text, text
    assert flushed not in text, text


# --- ORCH-617: the installed plugin, the outside file, the saved script -------


def test_the_installed_plugins_remedy_names_who_acts(tmp_path):
    """An Edit of the installed plugin: the gate guard's remedy says who
    changes the factory and what the caller does; the Why line and the code
    are the base's."""
    p = rule_projects.story_project(tmp_path)
    target = PLUGIN / "py" / "vsdd" / "gates" / "gate_wave.py"
    code, err = _gate_edit_block(p.root, target)
    assert code == 10, err
    assert "gate-guard/plugin_write" in err, err
    assert (
        f"Why: {target} is in the installed plugin ({PLUGIN}); the agent cannot "
        "change the gates' own code and tables."
    ) in err, err
    assert _instead_of(err) == EXPECTED_PLUGIN_WRITE, err


def test_the_plain_outside_remedy_says_who_acts(tmp_path):
    """A file outside the project: the remedy no longer offers another place
    for the same write; it names the person and keeps the scratch sentence."""
    p = rule_projects.story_project(tmp_path)
    block = WRITE_ROW.load()(
        _write_ctx(p.root, Path.home() / "no-such-checkout" / "x"), RuleConfig()
    )
    assert block is not None and block.code == "outside_project", block
    assert block.reason.endswith("is outside the project and the temporary directory.")
    assert block.fix.startswith(EXPECTED_PLAIN_HEAD), block.fix
    assert block.fix.endswith(EXPECTED_PLAIN_TAIL), block.fix
    assert "Write inside the project" not in block.fix, block.fix


def test_the_saved_script_remedy_keeps_its_first_clause(tmp_path):
    """A saved workflow script: the first clause stands word for word; the
    second says who changes a factory workflow and what the caller does. The
    script sits under the home, not under the temporary directory, whose
    region passes."""
    p = rule_projects.story_project(tmp_path)
    saved = (
        Path.home() / ".claude" / "projects" / "-s-proj" / "workflows" / "scripts" / "wave.js"
    )
    block = WRITE_ROW.load()(_write_ctx(p.root, saved), RuleConfig())
    assert block is not None and block.code == "outside_project", block
    assert block.fix == EXPECTED_SAVED_FIX, block.fix


# --- ORCH-617: the dispatcher's crash sentence --------------------------------


def test_a_crash_carries_the_error_first_and_the_sentence_after(
    monkeypatch, tmp_path
):
    """A command's crash: exit 2, the error's own text whole and first, the
    sentence after it, and with --json one JSON object."""
    from tests.unit import test_dispatch as td

    crashing = (
        "from vsdd.cli.dispatch import Command, Reply\n"
        "def run(inv, args):\n    raise RuntimeError('exploded')\n"
        "COMMANDS = (Command(words=('boom',), summary='', run=run, needs='none'),)\n"
    )
    pkg = td.make_pkg(monkeypatch, tmp_path, "fsh_boom", {"cmd_boom.py": crashing})
    code, out, err = td.run(["boom", "--json"], packages=(pkg,))
    assert code == 2
    assert "internal error: RuntimeError" in err
    error = json.loads(out)["error"]
    assert error == f"internal error: RuntimeError: exploded. {CRASH_SENTENCE}", error
    assert len(CRASH_SENTENCE) < 170, CRASH_SENTENCE


def test_a_config_error_carries_no_sentence(monkeypatch, tmp_path):
    """A ConfigError's message is no crash: it stands as it is."""
    from tests.unit import test_dispatch as td

    misconfigured = (
        "from vsdd.cli.dispatch import Command, Reply\n"
        "from vsdd.config import ConfigError\n"
        "def run(inv, args):\n    raise ConfigError('the key is wrong')\n"
        "COMMANDS = (Command(words=('boomcfg',), summary='', run=run, needs='none'),)\n"
    )
    pkg = td.make_pkg(
        monkeypatch, tmp_path, "fsh_cfg", {"cmd_boomcfg.py": misconfigured}
    )
    code, out, err = td.run(["boomcfg", "--json"], packages=(pkg,))
    assert code == 2
    assert "the key is wrong" in err
    assert CRASH_SENTENCE not in err, err
    assert CRASH_SENTENCE not in out, out

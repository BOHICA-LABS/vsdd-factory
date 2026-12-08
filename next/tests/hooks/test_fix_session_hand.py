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

#: The briefing's second standing line (ORCH-670): second of the runner lines,
#: at every SessionStart of a main session, never the line the ceiling cuts.
STANDING_RESULT_LINE = (
    "When a run ends, tell the person what its result says and its next "
    "command; add no count or claim about other stories or the wave."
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
    characters — measured against a later runner line (the auto-allow scope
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
    assert runner[2] == "The auto-allow scope is core.", runner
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
    first logs a 3,000-character error; the rule bounds it to its first 200
    characters (co-final-product-198-C1-1), so the runner line is bounded and
    the patched ceiling — which leaves both standing lines standing — removes
    it whole: its head is gone from the text the rule answers."""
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
    assert runner[-1].startswith(flushed) and "… (cut; whole in the event log)" in runner[-1], runner
    code, out, err = run_hook(
        payload("SessionStart/startup.json"), "brief", env=base_env(project)
    )
    assert code == 0, err
    text = json.loads(out)["hookSpecificOutput"]["additionalContext"]
    assert len(text) <= 800, len(text)
    assert STANDING_LINE in text, text
    assert "e" * 100 not in text, text
    assert flushed not in text, text


# --- ORCH-670: the second standing line of the briefing -----------------------


def test_the_result_standing_line_stands_second_for_a_main_session(tmp_path):
    """The second standing line (ORCH-670), once, second of the runner lines,
    at most 140 characters — measured against a third runner line (the
    auto-allow scope of the project's configuration), and the whole text
    through the real hook carries each standing line once."""
    import vsdd.rules.session_briefing as rule

    project = helpers.make_project(tmp_path)
    (project / ".factory" / "factory.toml").write_text(
        'schema = 1\n[hooks.rules.auto-allow]\nscope = "core"\n', encoding="utf-8"
    )
    ctx = _brief_ctx(project)
    assert len(STANDING_RESULT_LINE) <= 140, STANDING_RESULT_LINE
    runner = rule._runner_lines(ctx, "startup")
    assert runner[0] == STANDING_LINE, runner
    assert runner[1] == STANDING_RESULT_LINE, runner
    assert runner[2] == "The auto-allow scope is core.", runner
    assert runner.count(STANDING_RESULT_LINE) == 1, runner
    code, out, err = run_hook(
        payload("SessionStart/startup.json"), "brief", env=base_env(project)
    )
    assert code == 0, err
    text = json.loads(out)["hookSpecificOutput"]["additionalContext"]
    assert text.count(STANDING_RESULT_LINE) == 1, text
    assert text.count(STANDING_LINE) == 1, text


def test_a_subagent_gets_neither_standing_line(tmp_path):
    """Neither standing line reaches a subagent (ORCH-592, ORCH-670): the rule
    answers None, and the real hook renders neither line."""
    import vsdd.rules.session_briefing as rule

    project = helpers.make_project(tmp_path)
    ctx = _brief_ctx(project, {"agent_id": "agent_1"})
    assert rule.check(ctx, RuleConfig()) is None
    sub = payload("SessionStart/startup.json") | {"agent_id": "agent_1"}
    code, out, err = run_hook(sub, "brief", env=base_env(project))
    assert code == 0, err
    rendered = json.loads(out) if out.strip() else {}
    dumped = json.dumps(rendered)
    assert STANDING_LINE not in dumped, dumped
    assert STANDING_RESULT_LINE not in dumped, dumped


def test_both_standing_lines_survive_the_ceiling_cut(tmp_path, monkeypatch):
    """The ceiling cuts the joined text from the bottom; neither standing line
    is ever the line it cuts (ORCH-670). The fixture is the landed ceiling
    test's: a failed flush whose session's compaction started first logs a
    3,000-character error; the rule bounds it to its first 200 characters
    (co-final-product-198-C1-1), so the runner line is bounded and the patched
    ceiling removes it whole — its head is gone from the text the rule
    answers, both standing lines remain."""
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
    assert runner[1] == STANDING_RESULT_LINE, runner
    assert runner[-1].startswith(flushed) and "… (cut; whole in the event log)" in runner[-1], runner
    code, out, err = run_hook(
        payload("SessionStart/startup.json"), "brief", env=base_env(project)
    )
    assert code == 0, err
    text = json.loads(out)["hookSpecificOutput"]["additionalContext"]
    assert len(text) <= 800, len(text)
    assert STANDING_LINE in text, text
    assert STANDING_RESULT_LINE in text, text
    assert "e" * 100 not in text, text
    assert flushed not in text, text


# --- co-final-product-198-C1-1, co-final-product-198-C2-1, ORCH-1234, ORCH-1241:
# --- the failed-flush line's error is bounded, the longest world binds no file
# --- mode, the another-session line's id is bounded ---------------------------


def _longest_world(tmp_path, monkeypatch, rule, other_id, error_len):
    """The longest world the rule joins, the shared builder of the two
    longest-world tests: the briefing at its cap — twelve 99-character
    lines —, the auto-allow scope extended, another session's start with the
    id ``other_id``, a failed flush whose error is ``error_len`` characters
    and the event log unwritable. The log is made unwritable through the
    context (its ``log`` answers False): a file mode does not bind root, and
    the suite can run as uid 0 (finding co-final-product-198-C2-1)."""
    project = helpers.make_project(tmp_path)
    (project / ".factory" / "factory.toml").write_text(
        'schema = 1\n[hooks.rules.auto-allow]\nscope = "extended"\n', encoding="utf-8"
    )
    events = project / "events"
    events.mkdir(parents=True, exist_ok=True)
    now = time.time()
    day = time.strftime("%Y-%m-%d", time.gmtime(now))

    def event(kind, session, **fields):
        row = {
            "v": 1,
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now)),
            "type": kind,
            "severity": "info",
            "session_id": session,
        }
        row.update(fields)
        return json.dumps(row)

    (events / f"{day}.jsonl").write_text(
        "\n".join(
            [
                event("session.start", other_id),
                event("compaction.start", "sess_9f83ab", trigger="manual"),
                event(
                    "compaction.flush_failed",
                    "sess_9f83ab",
                    severity="error",
                    error="e" * error_len,
                ),
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    # The events just written stay readable for the D6 lines; only the log's
    # answer changes.
    ctx = _brief_ctx(project)
    monkeypatch.setattr(ctx, "log", lambda *a, **k: False)
    monkeypatch.setattr(
        rule, "_briefing_text", lambda _ctx, source: "\n".join("x" * 99 for _ in range(12))
    )
    return ctx


def test_the_longest_briefing_world_holds_every_d6_line(tmp_path, monkeypatch):
    """The longest world the rule can join (finding co-final-product-198-C1-1):
    the briefing at its cap — twelve 99-character lines —, the auto-allow
    scope, another session's start, a failed flush whose error is 400
    characters (``<type>: <message>`` and the flush's own text can carry git's
    stderr) and the event log unwritable. The error stands bounded to its
    first 200 characters, with a word that it was cut and one that says where
    the error is whole (ORCH-1241): the answer is at most the ceiling's 2,000
    characters and the ceiling's cut takes no line — the two standing lines,
    the head of the failed-flush line and the not-writable line are all in the
    text the rule answers. The other session's id of 36 characters — the only
    length Claude Code gives — stands whole in its line: that is the id
    bound's edge (finding co-final-product-215-C1-1). Break: narrow the
    bound's edge to 30, and the id of 36 is cut and its line is no longer the
    id whole; drop the error's bound and the failed-flush line and the
    not-writable line fall below the cut."""
    import vsdd.rules.session_briefing as rule

    ctx = _longest_world(tmp_path, monkeypatch, rule, "z" * 36, 400)
    text = rule.check(ctx, RuleConfig()).text
    assert len(text) <= rule.RULE_CEILING, len(text)
    assert STANDING_LINE in text, text
    assert STANDING_RESULT_LINE in text, text
    assert "The event log is not writable." in text, text
    assert (
        "Another session started in this project under 30 minutes ago and has "
        f"not ended (session {'z' * 36})."
    ) in text, text
    flushed = "The state flush before the last compaction failed ("
    assert f"{flushed}{'e' * 200}" in text, text
    assert "… (cut; whole in the event log)" in text, text
    assert "e" * 201 not in text, text


def test_the_longest_briefing_world_holds_a_300_character_other_session_id(
    tmp_path, monkeypatch
):
    """The longest world with the other session's id of 300 characters (finding
    ORCH-1234): the id the another-session line shows is bound to its first 40
    characters, with a word that it was cut, while the comparison that finds
    the session reads the id whole. Both standing lines, the head of the
    another-session line, the failed-flush line and the not-writable line
    stand and the answer is at most the ceiling. With an id of 36 characters,
    the length Claude Code gives, the line answers as before the bound.
    Break: drop the bound; the failed-flush line and the not-writable line
    fall below the cut."""
    import vsdd.rules.session_briefing as rule

    ctx = _longest_world(tmp_path, monkeypatch, rule, "z" * 300, 400)
    text = rule.check(ctx, RuleConfig()).text
    assert len(text) <= rule.RULE_CEILING, len(text)
    assert STANDING_LINE in text, text
    assert STANDING_RESULT_LINE in text, text
    assert (
        "Another session started in this project under 30 minutes ago and has "
        f"not ended (session {'z' * 40}… (cut))."
    ) in text, text
    assert "z" * 41 not in text, text
    flushed = "The state flush before the last compaction failed ("
    assert f"{flushed}{'e' * 200}" in text, text
    assert "… (cut; whole in the event log)" in text, text
    assert "The event log is not writable." in text, text


def test_a_cut_flush_error_names_where_it_is_whole(tmp_path, monkeypatch):
    """Finding ORCH-1241: where the failed-flush line cuts its error, the
    cut's words say where the error is whole — the event log's file, which
    holds it whole (no command of the product prints the error). Its bound:
    an error of 200 characters or fewer is shown whole, with no cut word, as
    before the cut carried the words."""
    import vsdd.rules.session_briefing as rule

    def world(error_len, name):
        project = helpers.make_project(tmp_path / name)
        events = project / "events"
        events.mkdir(parents=True, exist_ok=True)
        now = time.time()
        day = time.strftime("%Y-%m-%d", time.gmtime(now))
        stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now))
        (events / f"{day}.jsonl").write_text(
            "\n".join(
                [
                    json.dumps(
                        {
                            "v": 1,
                            "ts": stamp,
                            "type": "compaction.start",
                            "severity": "info",
                            "session_id": "sess_9f83ab",
                        }
                    ),
                    json.dumps(
                        {
                            "v": 1,
                            "ts": stamp,
                            "type": "compaction.flush_failed",
                            "severity": "error",
                            "session_id": "sess_9f83ab",
                            "error": "e" * error_len,
                        }
                    ),
                ]
            )
            + "\n",
            encoding="utf-8",
        )
        ctx = _brief_ctx(project)
        monkeypatch.setattr(ctx, "log", lambda *a, **k: True)
        monkeypatch.setattr(rule, "_briefing_text", lambda _ctx, source: "")
        return rule.check(ctx, RuleConfig()).text

    flushed = "The state flush before the last compaction failed ("
    text = world(400, "error-past-the-bound")
    assert f"{flushed}{'e' * 200}… (cut; whole in the event log)); tell the person." in text, text
    assert "e" * 201 not in text, text
    whole = world(200, "error-at-the-bound")
    assert f"{flushed}{'e' * 200}); tell the person." in whole, whole
    assert "…" not in whole, whole


def test_the_other_sessions_id_stands_whole_up_to_the_bound(tmp_path, monkeypatch):
    """The id bound's exact edge (finding co-final-product-215-C1-1): an id of
    exactly 40 characters — the bound itself — is shown whole, with no cut
    word, and one of 41 is shown as its first 40 plus '… (cut)'. The briefing
    is empty and the log answers, so the another-session line is the one
    runner line of its own. Break: narrow the bound's edge to 30; the id of 40
    is then cut and no longer stands whole."""
    import vsdd.rules.session_briefing as rule

    def world(other_len, name):
        project = helpers.make_project(tmp_path / name)
        events = project / "events"
        events.mkdir(parents=True, exist_ok=True)
        now = time.time()
        day = time.strftime("%Y-%m-%d", time.gmtime(now))
        (events / f"{day}.jsonl").write_text(
            json.dumps(
                {
                    "v": 1,
                    "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now)),
                    "type": "session.start",
                    "severity": "info",
                    "session_id": "y" * other_len,
                }
            )
            + "\n",
            encoding="utf-8",
        )
        ctx = _brief_ctx(project)
        monkeypatch.setattr(ctx, "log", lambda *a, **k: True)
        monkeypatch.setattr(rule, "_briefing_text", lambda _ctx, source: "")
        return rule.check(ctx, RuleConfig()).text

    at_the_bound = world(40, "id-at-the-bound")
    assert f"not ended (session {'y' * 40})." in at_the_bound, at_the_bound
    assert "…" not in at_the_bound, at_the_bound
    past_the_bound = world(41, "id-past-the-bound")
    assert f"not ended (session {'y' * 40}… (cut))." in past_the_bound, past_the_bound
    assert "y" * 41 not in past_the_bound, past_the_bound


def test_the_comparison_that_finds_the_other_session_reads_the_id_whole(
    tmp_path, monkeypatch
):
    """The id bound is on the line alone (ORCH-1234, finding
    co-final-product-215-C1-1): the comparison that finds the other session
    reads the id whole. The own session id in the payload is 300 characters,
    and the event log holds this session's own ``session.start`` and another
    session's start whose id shares the own id's first 40 characters: the
    another-session line stands, the other session's first 40 characters and
    the cut word, and neither id of 300 characters is echoed. With the own
    start alone, no another-session line stands. Break: find the other session
    by the shown id — its first 40 characters; the other session then reads as
    our own and its line is gone."""
    import vsdd.rules.session_briefing as rule

    own_id = "a" * 300
    other_id = "a" * 40 + "b" * 260

    def world(others, name):
        project = helpers.make_project(tmp_path / name)
        events = project / "events"
        events.mkdir(parents=True, exist_ok=True)
        now = time.time()
        day = time.strftime("%Y-%m-%d", time.gmtime(now))
        stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now))
        (events / f"{day}.jsonl").write_text(
            "".join(
                json.dumps(
                    {
                        "v": 1,
                        "ts": stamp,
                        "type": "session.start",
                        "severity": "info",
                        "session_id": session,
                    }
                )
                + "\n"
                for session in [own_id, *others]
            ),
            encoding="utf-8",
        )
        ctx = _brief_ctx(project, {"session_id": own_id})
        monkeypatch.setattr(ctx, "log", lambda *a, **k: True)
        monkeypatch.setattr(rule, "_briefing_text", lambda _ctx, source: "")
        return rule.check(ctx, RuleConfig()).text

    text = world([other_id], "another-with-a-shared-head")
    assert f"not ended (session {'a' * 40}… (cut))." in text, text
    assert "b" * 260 not in text, text
    assert own_id not in text, text
    alone = world([], "own-start-alone")
    assert "Another session started" not in alone, alone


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

"""The launch by name alone (ORCH-114): the payload of ``Workflow`` with no
``args`` carries no ``script`` text, and Claude Code puts the launch's text
nowhere but the saved copy its response names. O-LAUNCH digests that copy --
only when ``tool_response.scriptPath`` lies inside the session's own
``workflows/scripts/`` and is the copy of that run -- and writes the entry
exactly as for a script in the payload; every other launch by name alone
stays the unread line of reason ``script``. The judge's ends are held beside
the recorder: an acceptance call of a run whose saved copy is the shipped
script is ``shipped``, and with no usable copy it is
``platform_unrecognised``, the state origin-refusals refuses on."""

from __future__ import annotations

import builtins
import json
import os

from tests.hooks import runner_helpers as helpers
from tests.unit import origin_sessions as OSession
from vsdd.hooks import launches as LN
from vsdd.hooks import origin as OR
from vsdd.hooks import workflow_manifest as WM
from vsdd.hooks.registry import RULES

ROW = next(row for row in RULES if row.id == "script-origin")

SESSION_ID = "00000000-0000-4000-8000-000000000001"
RUN = "wf_probe-01"
AGENT = "afc0f68ae0c912b1a"

LEG_A_RUN = "wf_a2c47ea1-daa"
LEG_A_SCRIPT = f"named-{LEG_A_RUN}.js"


def _entries():
    return (ROW,)


def _env(project):
    return {
        "VSDD_FACTORY_ROOT": str(project),
        "VSDD_EVENTS_DIR": str(project / ".factory" / "local" / "events"),
        "PATH": os.environ["PATH"],
        "HOME": os.environ["HOME"],
    }


def _event_lines(project):
    directory = project / ".factory" / "local" / "events"
    if not directory.is_dir():
        return []
    lines = []
    for path in sorted(directory.glob("*.jsonl")):
        for raw in path.read_text(encoding="utf-8").splitlines():
            if raw:
                lines.append(json.loads(raw))
    return lines


def _layout(tmp_path):
    """One session folder and one project: the tie of one agent, the saved
    copy's folder, and nothing else. The session folder is
    ``transcript_path`` without ``.jsonl``, as the platform spells it and the
    judge's reader takes it."""
    project = helpers.make_project(tmp_path)
    folder = tmp_path / "sessions" / SESSION_ID
    (folder / "subagents" / "workflows" / RUN).mkdir(parents=True)
    (folder / "subagents" / "workflows" / RUN / f"agent-{AGENT}.jsonl").write_text("")
    (folder / "workflows" / "scripts").mkdir(parents=True)
    return project, folder


def _launch_payload(folder, project, copy, tool_input=None, response=None):
    """The payload of a launch by name alone, its shape as a real session of
    Claude Code gave it to the hook: the response's keys, made-up ids, and a
    copy of the test's own."""
    if response is None:
        response = {
            "status": "async_launched",
            "taskId": "wc5etmbrn",
            "taskType": "local_workflow",
            "workflowName": "story",
            "runId": RUN,
            "summary": "one probe launch by name alone",
            "transcriptDir": str(folder / "subagents" / "workflows" / RUN),
            "scriptPath": str(copy),
        }
    return {
        "cwd": str(project),
        "duration_ms": 2,
        "effort": {"level": "medium"},
        "hook_event_name": "PostToolUse",
        "permission_mode": "default",
        "prompt_id": "e1299486-b482-487f-95d2-d88e9abd8e3b",
        "session_id": SESSION_ID,
        "tool_input": tool_input if tool_input is not None else {"name": "vsdd-factory:story"},
        "tool_name": "Workflow",
        "tool_response": response,
        "tool_use_id": "chatcmpl-tool-81e435b9a0d441d5",
        "transcript_path": str(folder) + ".jsonl",
    }


def _watch_opens(monkeypatch):
    """Every path a builtin open is given while the hook runs in process."""
    opened = []
    real_open = builtins.open

    def recording(file, *args, **kwargs):
        try:
            opened.append(os.fspath(file))
        except TypeError:
            opened.append(repr(file))
        return real_open(file, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", recording)
    return opened


def test_name_alone_records_the_saved_copy(tmp_path):
    """(a) Through the real launcher in sh, bash and dash: a launch by name
    alone whose saved copy is the shipped story.js writes one entry with the
    manifest's name for its digest -- the event workflow.launched, and
    nothing printed."""
    text = (helpers.PLUGIN / "workflows" / "story.js").read_text(encoding="utf-8")
    digest, size = WM.text_digest(text)
    project, folder = _layout(tmp_path)
    copy = folder / "workflows" / "scripts" / f"story-{RUN}.js"
    copy.write_text(text, encoding="utf-8")
    payload = _launch_payload(folder, project, copy)
    launch_sh = helpers.PLUGIN / "py" / "launch.sh"
    for interpreter in ("sh", "bash", "dash"):
        # Each interpreter starts the record afresh: every run's one line is
        # judged alone.
        LN.path(project, SESSION_ID).unlink(missing_ok=True)
        result = helpers.launch(
            interpreter, launch_sh, ["hook", "notify"], project,
            stdin_text=json.dumps(payload),
            env={"VSDD_EVENTS_DIR": str(project / ".factory" / "local" / "events")},
        )
        assert result.returncode == 0, (interpreter, result.stderr)
        assert result.stdout == "" and result.stderr == "", (interpreter, result)
        lines = LN.read(project, SESSION_ID)
        assert len(lines) == 1, (interpreter, lines)
        line = lines[0]
        assert line["run"] == RUN
        assert line["digest"] == digest and line["bytes"] == size
        assert line["manifest"] == "read" and line["workflow"] == "story"
        assert line["keys"] == ["name"] and line["name"] == "vsdd-factory:story"
        assert line["resume"] is False
        launched = [
            event
            for event in _event_lines(project)
            if event.get("type") == "workflow.launched"
        ]
        assert launched and launched[-1]["run"] == RUN, _event_lines(project)


def test_copy_of_another_text_has_no_name(tmp_path):
    """(b) A copy no shipped script's bytes match: the entry is written as for
    an inline script -- every field but the manifest's name."""
    project, folder = _layout(tmp_path)
    other = "console.log('not shipped')\n"
    copy = folder / "workflows" / "scripts" / f"story-{RUN}.js"
    copy.write_text(other, encoding="utf-8")
    payload = _launch_payload(folder, project, copy)
    code, out, err = helpers.run_hook(
        payload, "notify", entries=_entries(), env=_env(project)
    )
    assert code == 0, err
    assert out == "" and err == ""
    lines = LN.read(project, SESSION_ID)
    assert len(lines) == 1, lines
    line = lines[0]
    digest, size = WM.text_digest(other)
    assert line["run"] == RUN and line["digest"] == digest and line["bytes"] == size
    assert line["manifest"] == "read" and line["workflow"] == ""
    assert line["keys"] == ["name"] and line["name"] == "vsdd-factory:story"
    assert line["resume"] is False
    logged = _event_lines(project)
    assert any(event.get("type") == "workflow.launched" for event in logged), logged


def test_copy_outside_the_folder_is_not_read(tmp_path, monkeypatch):
    """(c) A scriptPath in a sibling folder, a ``..`` path and a link that
    leaves the folder each leave the unread line of reason ``script``, and no
    file is read at the foreign path: the path is judged from the payload and
    never read on faith."""
    text = "console.log('outside')\n"
    project, folder = _layout(tmp_path)
    scripts = folder / "workflows" / "scripts"
    # A sibling folder of the session's own, a ``..`` path, and a link.
    sibling = tmp_path / "sessions-other" / SESSION_ID / "workflows" / "scripts" / f"s-{RUN}.js"
    sibling.parent.mkdir(parents=True)
    sibling.write_text(text, encoding="utf-8")
    # The ``..`` path's target is written: a read through ``..`` would be
    # recorded, so the case holds on the folder check and not on the
    # target's absence (fix-launch-by-name-C1-2).
    (folder / "workflows" / f"story-{RUN}.js").write_text(text, encoding="utf-8")
    dotdot = scripts / ".." / f"story-{RUN}.js"
    outside = tmp_path / "elsewhere" / f"story-{RUN}.js"
    outside.parent.mkdir(parents=True)
    outside.write_text(text, encoding="utf-8")
    link = scripts / f"story-{RUN}.js"
    link.symlink_to(outside)
    for name, path in (("sibling", sibling), ("dotdot", dotdot), ("link", link)):
        LN.path(project, SESSION_ID).unlink(missing_ok=True)
        payload = _launch_payload(folder, project, path)
        opened = _watch_opens(monkeypatch)
        try:
            code, out, err = helpers.run_hook(
                payload, "notify", entries=_entries(), env=_env(project)
            )
        finally:
            monkeypatch.undo()
        assert code == 0, (name, err)
        lines = LN.read(project, SESSION_ID)
        assert len(lines) == 1 and lines[0].get("unread") == "script", (name, lines)
        assert not [seen for seen in opened if seen == str(path)], (name, opened)
        assert any(
            event.get("type") == "workflow.launch_unread" and event.get("reason") == "script"
            for event in _event_lines(project)
        ), (name, _event_lines(project))


def test_unusable_copies_stay_unread(tmp_path):
    """(d) No copy on disk, a directory in its place, the copy of another run
    of the same session, and a copy over the bound of ``OR.COPY_TEXT_MAX`` --
    the platform's own limit on a script's text -- each stay the unread line
    of reason ``script``."""
    project, folder = _layout(tmp_path)
    scripts = folder / "workflows" / "scripts"
    copy = scripts / f"story-{RUN}.js"
    payload = _launch_payload(folder, project, copy)
    # No copy at all.
    code, _, err = helpers.run_hook(payload, "notify", entries=_entries(), env=_env(project))
    assert code == 0, err
    assert LN.read(project, SESSION_ID)[0].get("unread") == "script"
    # A directory in its place.
    LN.path(project, SESSION_ID).unlink(missing_ok=True)
    copy.mkdir()
    code, _, err = helpers.run_hook(payload, "notify", entries=_entries(), env=_env(project))
    assert code == 0, err
    assert LN.read(project, SESSION_ID)[0].get("unread") == "script"
    copy.rmdir()
    # The copy of another run of the same session: the path is inside the
    # folder, but it is not this run's copy.
    LN.path(project, SESSION_ID).unlink(missing_ok=True)
    other_run = scripts / "story-wf_other-9.js"
    other_run.write_text("console.log('another run')\n", encoding="utf-8")
    code, _, err = helpers.run_hook(
        _launch_payload(folder, project, other_run),
        "notify", entries=_entries(), env=_env(project),
    )
    assert code == 0, err
    assert LN.read(project, SESSION_ID)[0].get("unread") == "script"
    # A copy over the bound: larger than the platform's own limit on a
    # script's text, which no payload's script could exceed either.
    LN.path(project, SESSION_ID).unlink(missing_ok=True)
    copy.write_text("a" * (OR.COPY_TEXT_MAX + 1), encoding="utf-8")
    code, _, err = helpers.run_hook(payload, "notify", entries=_entries(), env=_env(project))
    assert code == 0, err
    lines = LN.read(project, SESSION_ID)
    assert len(lines) == 1 and lines[0].get("unread") == "script", lines


def test_no_or_odd_scriptpath_stays_unread(tmp_path):
    """(e) As today: a response whose ``scriptPath`` is missing, empty or no
    string leaves the unread line of reason ``script``."""
    project, folder = _layout(tmp_path)
    for response in (
        {"runId": RUN},
        {"runId": RUN, "scriptPath": 3},
        {"runId": RUN, "scriptPath": ""},
        {"runId": RUN, "scriptPath": None},
    ):
        LN.path(project, SESSION_ID).unlink(missing_ok=True)
        payload = _launch_payload(folder, project, None, response=response)
        code, _, err = helpers.run_hook(
            payload, "notify", entries=_entries(), env=_env(project)
        )
        assert code == 0, (response, err)
        lines = LN.read(project, SESSION_ID)
        assert len(lines) == 1 and lines[0].get("unread") == "script", (response, lines)


def test_payload_script_wins_over_the_copy(tmp_path, monkeypatch):
    """(f) A launch by name with ``args`` carries its text: the entry is made
    from the payload even when the response names a copy whose text differs,
    and the copy is not read."""
    story = (helpers.PLUGIN / "workflows" / "story.js").read_text(encoding="utf-8")
    digest, size = WM.text_digest(story)
    project, folder = _layout(tmp_path)
    copy = folder / "workflows" / "scripts" / f"story-{RUN}.js"
    copy.write_text("console.log('another text')\n", encoding="utf-8")
    payload = _launch_payload(
        folder,
        project,
        copy,
        tool_input={"name": "vsdd-factory:story", "args": "--subject S-1", "script": story},
    )
    opened = _watch_opens(monkeypatch)
    try:
        code, _, err = helpers.run_hook(payload, "notify", entries=_entries(), env=_env(project))
    finally:
        monkeypatch.undo()
    assert code == 0, err
    lines = LN.read(project, SESSION_ID)
    assert len(lines) == 1, lines
    line = lines[0]
    assert line["digest"] == digest and line["bytes"] == size
    assert line["workflow"] == "story" and line["keys"] == ["args", "name"]
    assert not [seen for seen in opened if seen == str(copy)], opened


def test_copy_that_is_not_utf8_stays_unread(tmp_path):
    """(j) A saved copy that is no UTF-8 text stays the unread line of
    reason ``script``: a copy digested with replacement characters would be
    recorded as an entry with no name, and the ruling gives a copy that
    cannot be read the unread line (fix-launch-by-name-C1-2)."""
    project, folder = _layout(tmp_path)
    copy = folder / "workflows" / "scripts" / f"story-{RUN}.js"
    copy.write_bytes(b"\xff\xfe" + "console.log('not utf-8')\n".encode("utf-8"))
    payload = _launch_payload(folder, project, copy)
    code, _, err = helpers.run_hook(
        payload, "notify", entries=_entries(), env=_env(project)
    )
    assert code == 0, err
    lines = LN.read(project, SESSION_ID)
    assert len(lines) == 1 and lines[0].get("unread") == "script", lines


def test_a_copy_grown_past_the_cap_between_stat_and_read(tmp_path, monkeypatch):
    """(k) The second bound after the read: a copy the stat reports within
    ``OR.COPY_TEXT_MAX`` but that holds a byte over it stays the unread
    line -- the growth between the stat and the read is caught after the
    read, not by the stat alone (fix-launch-by-name-C1-2)."""
    import stat as stat_module

    project, folder = _layout(tmp_path)
    copy = folder / "workflows" / "scripts" / f"story-{RUN}.js"
    copy.write_text("b" * (OR.COPY_TEXT_MAX + 1), encoding="utf-8")
    real = os.stat

    def lying_stat(path, *args, **kwargs):
        status = real(path, *args, **kwargs)
        if os.fspath(path) == str(copy):
            fields = list(status)
            fields[stat_module.ST_SIZE] = 16  # within the cap: the lie
            status = os.stat_result(fields)
        return status

    monkeypatch.setattr(OR.os, "stat", lying_stat)
    payload = _launch_payload(folder, project, copy)
    try:
        code, _, err = helpers.run_hook(
            payload, "notify", entries=_entries(), env=_env(project)
        )
    finally:
        monkeypatch.undo()
    assert code == 0, err
    lines = LN.read(project, SESSION_ID)
    assert len(lines) == 1 and lines[0].get("unread") == "script", lines


def test_resume_by_script_path_as_today(tmp_path):
    """(g) A resume by ``scriptPath`` with ``resumeFromRunId`` carries its own
    text in the payload, as today: the entry is made from it and marked a
    resume, whatever the response names."""
    story = (helpers.PLUGIN / "workflows" / "story.js").read_text(encoding="utf-8")
    digest, size = WM.text_digest(story)
    project, folder = _layout(tmp_path)
    copy = folder / "workflows" / "scripts" / f"story-{RUN}.js"
    copy.write_text("console.log('not read')\n", encoding="utf-8")
    payload = _launch_payload(folder, project, copy)
    payload["tool_input"] = {
        "scriptPath": str(copy),
        "args": "--resume",
        "script": story,
        "resumeFromRunId": RUN,
    }
    code, _, err = helpers.run_hook(payload, "notify", entries=_entries(), env=_env(project))
    assert code == 0, err
    lines = LN.read(project, SESSION_ID)
    assert len(lines) == 1, lines
    line = lines[0]
    assert line["digest"] == digest and line["bytes"] == size
    assert line["resume"] is True
    assert line["keys"] == ["args", "resumeFromRunId", "scriptPath"] and line["name"] == ""


def test_entry_shape_matches_a_payload_entry(tmp_path):
    """The reader's guarantee: an entry made from the saved copy is the same
    shape as one made from the script in the payload, key for key -- with one
    text and the same call's keys, the two lines weigh a timestamp apart."""
    story = (helpers.PLUGIN / "workflows" / "story.js").read_text(encoding="utf-8")
    project, folder = _layout(tmp_path)
    copy = folder / "workflows" / "scripts" / f"story-{RUN}.js"
    copy.write_text(story, encoding="utf-8")
    # One entry from the script in the payload ...
    with_script = _launch_payload(
        folder,
        project,
        copy,
        tool_input={"name": "vsdd-factory:story", "args": "--subject S-1", "script": story},
    )
    code, _, err = helpers.run_hook(with_script, "notify", entries=_entries(), env=_env(project))
    assert code == 0, err
    # ... then one from the copy, the same launch by name alone.
    by_copy = _launch_payload(folder, project, copy)
    by_copy["tool_input"]["args"] = "--subject S-1"
    code, _, err = helpers.run_hook(by_copy, "notify", entries=_entries(), env=_env(project))
    assert code == 0, err
    lines = LN.read(project, SESSION_ID)
    assert len(lines) == 2, lines
    first, second = lines
    assert sorted(first) == sorted(second), (first, second)
    assert {key: value for key, value in first.items() if key != "ts"} == {
        key: value for key, value in second.items() if key != "ts"
    }, (first, second)


def test_judge_two_ends(tmp_path):
    """(h) The ends the origin-refusals unit refuses on: a run launched by
    name alone whose saved copy is the shipped story.js is judged ``shipped``
    for its acceptance call; with no usable copy the only record line is the
    unread one and the same call is judged ``platform_unrecognised``."""
    story = (helpers.PLUGIN / "workflows" / "story.js").read_text(encoding="utf-8")

    def name_only(fx):
        payload = fx.launch_payload(0)
        payload["tool_input"] = {"name": "vsdd-factory:named"}
        return payload

    # The shipped end: the fixture's copy holds the shipped script's text,
    # the recorder digests it at the launch, and the judge admits the run.
    fx = OSession.build(tmp_path / "shipped", "A")
    (fx.folder / "workflows" / "scripts" / LEG_A_SCRIPT).write_text(story, encoding="utf-8")
    code, _, err = helpers.run_hook(
        name_only(fx), "notify", entries=_entries(), env=_env(fx.project)
    )
    assert code == 0, err
    lines = LN.read(fx.project, fx.session_id)
    digest, size = WM.text_digest(story)
    assert len(lines) == 1 and lines[0]["workflow"] == "story", lines
    assert lines[0]["digest"] == digest and lines[0]["bytes"] == size
    verdict = OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)
    assert verdict["state"] == "shipped", verdict
    assert verdict["run"] == LEG_A_RUN and verdict["workflow"] == "story"

    # The refusal end: the response names the copy, the copy is not there, the
    # record holds only the unread line -- and the step is refused.
    fx2 = OSession.build(tmp_path / "refused", "A")
    (fx2.folder / "workflows" / "scripts" / LEG_A_SCRIPT).unlink()
    code, _, err = helpers.run_hook(
        name_only(fx2), "notify", entries=_entries(), env=_env(fx2.project)
    )
    assert code == 0, err
    lines = LN.read(fx2.project, fx2.session_id)
    assert len(lines) == 1 and lines[0].get("unread") == "script", lines
    verdict = OR.judge(fx2.step_payload(0), str(fx2.project), wait=0.05)
    assert verdict["state"] == "platform_unrecognised", verdict
    assert verdict["run"] == LEG_A_RUN and verdict["workflow"] == ""


def test_driver_launch_with_args_object_reads_the_saved_copy(tmp_path):
    """(i) The driver's own launch shape (ORCH-127): the drive skill's
    payload carries ``name`` and ``args`` — the object, empty when the
    workflow takes no argument — and no ``script``; the saved copy, a
    shipped script, is read as for a launch by name alone: one entry with
    the manifest's name for its workflow and the payload's keys
    ``[args, name]``, the event workflow.launched and no unread line. Both
    launches of rehearsal G-R2 carried ``args`` as an object (one empty);
    the round's own test payloads did not."""
    text = (helpers.PLUGIN / "workflows" / "spec.js").read_text(encoding="utf-8")
    digest, size = WM.text_digest(text)
    project, folder = _layout(tmp_path)
    copy = folder / "workflows" / "scripts" / f"spec-{RUN}.js"
    copy.write_text(text, encoding="utf-8")
    for args in ({}, {"subject": "S-1"}):
        LN.path(project, SESSION_ID).unlink(missing_ok=True)
        payload = _launch_payload(
            folder,
            project,
            copy,
            tool_input={"name": "vsdd-factory:spec", "args": args},
        )
        payload["tool_response"]["workflowName"] = "spec"
        code, out, err = helpers.run_hook(
            payload, "notify", entries=_entries(), env=_env(project)
        )
        assert code == 0, (args, err)
        assert out == "" and err == "", (args, out, err)
        lines = LN.read(project, SESSION_ID)
        assert len(lines) == 1, (args, lines)
        line = lines[0]
        assert line["run"] == RUN and line["resume"] is False, (args, line)
        assert line["digest"] == digest and line["bytes"] == size, (args, line)
        assert line["manifest"] == "read" and line["workflow"] == "spec", (args, line)
        assert line["keys"] == ["args", "name"], (args, line)
        assert line["name"] == "vsdd-factory:spec", (args, line)
        events = _event_lines(project)
        assert any(
            event.get("type") == "workflow.launched" and event.get("run") == RUN
            for event in events
        ), (args, events)
        assert not any(
            event.get("type") == "workflow.launch_unread" for event in events
        ), (args, events)

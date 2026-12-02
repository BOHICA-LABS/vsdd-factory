"""The recorder half of `script-origin` (O-LAUNCH): the launch line from each
leg's real payload, through the hook runner and through the real launcher."""

from __future__ import annotations

import json
import os


from tests.hooks import runner_helpers as helpers
from vsdd.hooks import launches as LN
from vsdd.hooks import workflow_manifest as WM
from vsdd.hooks.registry import RULES

ROW = next(row for row in RULES if row.id == "script-origin")


def _entries():
    return (ROW,)


def _env(project):
    return {
        "VSDD_FACTORY_ROOT": str(project),
        "VSDD_EVENTS_DIR": str(project / ".factory" / "local" / "events"),
        "PATH": os.environ["PATH"],
        "HOME": os.environ["HOME"],
    }


def _project(tmp_path):
    return helpers.make_project(tmp_path)


def test_fixture_lines(tmp_path):
    """Each leg's PostToolUse payload gives its line through the real runner:
    a launch line for a launch, the unread line where the payload lacks its
    run id or its script text — with the manifest of the shipped plugin
    holding the leg's script text, and (second part) not holding it."""
    from tests.unit import origin_sessions as OSession

    for leg in ("A", "B", "C", "E2"):
        fx = OSession.build(tmp_path, leg)
        payload = fx.launch_payload(0)
        # The leg's script text is not the shipped plugin's: the manifest
        # holds no such digest, so the line's workflow is "" and manifest
        # reads.
        code, out, err = helpers.run_hook(payload, "notify", entries=_entries(), env=_env(fx.project))
        assert code == 0, err
        lines = LN.read(fx.project, fx.session_id)
        assert len(lines) == 1, (leg, lines)
        line = lines[0]
        assert line["run"] == payload["tool_response"]["runId"]
        assert line["manifest"] == "read"
        assert line["workflow"] == ""  # the shipped manifest holds no probe script
        assert line["keys"] == sorted(set(payload["tool_input"]) - {"script"})
        assert line["resume"] is False
        digest, size = WM.text_digest(payload["tool_input"]["script"])
        assert line["digest"] == digest and line["bytes"] == size

    # E2's second launch (WR-origin-verdict-14): a launch of the same leg
    # with no name key, its own line beside the first.
    fx = OSession.build(tmp_path, "E2")
    payload = fx.launch_payload(1)
    code, out, err = helpers.run_hook(payload, "notify", entries=_entries(), env=_env(fx.project))
    assert code == 0, err
    lines = LN.read(fx.project, fx.session_id)
    assert len(lines) == 2, lines
    assert lines[1]["run"] == payload["tool_response"]["runId"]
    assert lines[1]["keys"] == ["args"] and lines[1]["name"] == ""

    # E3b's own line: the leg's launch by file (scriptPath among the keys),
    # unmodified.
    fx = OSession.build(tmp_path, "E3b")
    payload = fx.launch_payload(0)
    code, out, err = helpers.run_hook(payload, "notify", entries=_entries(), env=_env(fx.project))
    assert code == 0, err
    lines = LN.read(fx.project, fx.session_id)
    assert len(lines) == 1, lines
    assert lines[0]["run"] == payload["tool_response"]["runId"]
    assert lines[0]["keys"] == ["args", "description", "name", "scriptPath"]

    # A manifest that holds the text: the workflow named (WM.render's round
    # trip — the same judgement the shipped recorder makes for its own).
    from vsdd.hooks import origin as OR
    from vsdd.hooks.workflow_manifest import Entry, Manifest

    text = payload["tool_input"]["script"]
    digest, size = WM.text_digest(text)
    manifest = Manifest(scripts={"vsdd-factory:legE3": Entry(sha256=digest, size=size)})
    line, unread = OR.launch_line(payload, manifest, ts="t")
    assert unread == ""
    assert line["manifest"] == "read" and line["workflow"] == "vsdd-factory:legE3"
    # And the manifest that reads but holds nothing, and the unreadable one.
    line, unread = OR.launch_line(payload, Manifest(scripts={}), ts="t")
    assert line["workflow"] == ""
    line, unread = OR.launch_line(payload, None, ts="t")
    assert line["manifest"] == "unreadable" and line["workflow"] == ""

    # A leg with no runId in its response: the unread line, run.
    payload["tool_response"].pop("runId")
    LN.path(fx.project, fx.session_id).unlink()
    code, out, err = helpers.run_hook(payload, "notify", entries=_entries(), env=_env(fx.project))
    assert code == 0, err
    lines = LN.read(fx.project, fx.session_id)
    assert lines == [{"v": 1, "ts": lines[0]["ts"], "session_id": fx.session_id, "unread": "run"}]

    # Neither runId nor script: both.
    payload["tool_input"].pop("script")
    LN.path(fx.project, fx.session_id).unlink()
    code, out, err = helpers.run_hook(payload, "notify", entries=_entries(), env=_env(fx.project))
    assert code == 0, err
    lines = LN.read(fx.project, fx.session_id)
    assert lines[0]["unread"] == "both"


def test_unread_rows(tmp_path):
    """5.1 and 3.3's table, through ``run_hook``: a payload without its script
    text gets the unread line and the warn event; a launch gets the info
    event with the line's fields."""
    from tests.unit import origin_sessions as OSession

    fx = OSession.build(tmp_path, "A")

    payload = fx.launch_payload(0)
    script = payload["tool_input"]["script"]
    del payload["tool_input"]["script"]
    # The payload with no script text and no saved copy named: the unread
    # line (ORCH-114 — a copy named in the response is digested instead).
    saved_copy = payload["tool_response"].pop("scriptPath")
    code, out, err = helpers.run_hook(payload, "notify", entries=_entries(), env=_env(fx.project))
    assert code == 0, err
    assert LN.read(fx.project, fx.session_id)[0]["unread"] == "script"
    # The warn event is on the runner's own output stream in send-event form
    # (the emit), and always in the event log of the runner's project.
    logged = _event_lines(fx.project)
    assert any(
        line.get("type") == "workflow.launch_unread" and line.get("reason") == "script"
        for line in logged
    ), logged

    # The saved copy the response names is digested instead (ORCH-114): one
    # entry, the copy's own text, which the shipped manifest does not hold.
    LN.path(fx.project, fx.session_id).unlink()
    payload["tool_response"]["scriptPath"] = saved_copy
    code, out, err = helpers.run_hook(payload, "notify", entries=_entries(), env=_env(fx.project))
    assert code == 0, err
    line = LN.read(fx.project, fx.session_id)[0]
    digest, size = WM.text_digest(fx.script_text("named-wf_a2c47ea1-daa.js"))
    assert line["run"] == payload["tool_response"]["runId"]
    assert line["digest"] == digest and line["bytes"] == size
    assert line["manifest"] == "read" and line["workflow"] == ""

    # The launch itself logs workflow.launched with run, workflow, resume, keys.
    LN.path(fx.project, fx.session_id).unlink()
    payload["tool_input"]["script"] = script
    code, out, err = helpers.run_hook(payload, "notify", entries=_entries(), env=_env(fx.project))
    assert code == 0, err
    logged = _event_lines(fx.project)
    launched = [line for line in logged if line.get("type") == "workflow.launched"]
    assert launched, logged
    assert launched[-1]["run"] == payload["tool_response"]["runId"]
    assert "resume" in launched[-1] and "keys" in launched[-1] and "workflow" in launched[-1]


def test_launch_line_rows():
    """5.1's rows of ``launch_line`` (WR-origin-verdict-5): the unread kinds
    for a response that is no object and for a runId or script empty or no
    string; a lone surrogate still digests; the caps hold — a name of 5,000
    characters cut to 200, 200 keys cut to 32 of 64, a key of 100 characters
    cut to 64, an empty key name gone."""
    from vsdd.hooks import origin as OR
    from vsdd.hooks.workflow_manifest import text_digest

    def payload_of(**changes) -> dict:
        base = {
            "session_id": "00000000-0000-4000-8000-000000000001",
            "tool_input": {"script": "console.log('x')\n", "name": "n"},
            "tool_response": {"runId": "wf_r-1"},
        }
        for key, value in changes.items():
            base[key] = value
        return base

    # A response that is no object, a runId or script empty or no string.
    for changes, kind in (
        ({"tool_response": []}, "run"),
        ({"tool_response": {"runId": ""}}, "run"),
        ({"tool_response": {"runId": 3}}, "run"),
        ({"tool_input": {"script": ""}}, "script"),
        ({"tool_input": {"script": None}}, "script"),
        ({"tool_response": {}, "tool_input": {}}, "both"),
    ):
        line, unread = OR.launch_line(payload_of(**changes), None, ts="t")
        assert unread == kind, (changes, line)
        assert line["unread"] == kind and "run" not in line

    # A lone surrogate in the script: digested with the manifest's own
    # spelling, never a raise and never a lost launch.
    surrogate = "console.log('\udcff')\n"
    line, unread = OR.launch_line(payload_of(tool_input={"script": surrogate}), None, ts="t")
    assert unread == ""
    digest, size = text_digest(surrogate)
    assert line["digest"] == digest and line["bytes"] == size

    # The caps: a name of 5,000 characters cut to 200; 200 keys cut to 32 of
    # 64, the key of 100 characters cut to its first 64 (WR-origin-verdict-5);
    # an empty key name dropped; the line still a launch line.
    wide = payload_of(
        tool_input={
            "script": "console.log('x')\n",
            "name": "n" * 5000,
            "": "empty",
            "a" * 100: "long",
            **{f"k{index:03d}": index for index in range(200)},
        }
    )
    line, unread = OR.launch_line(wide, None, ts="t")
    assert unread == ""
    assert len(line["name"]) == 200
    assert len(line["keys"]) == 32
    assert "a" * 64 in line["keys"] and "a" * 100 not in line["keys"]
    assert all(len(key) <= 64 and key for key in line["keys"])

    # The byte cap (WR-origin-verdict-11): 200 non-ASCII characters of name
    # and 32 keys of 64 non-ASCII characters are thousands of bytes — the
    # line is cut by bytes, so the writer takes it whole.
    fat = payload_of(
        tool_input={
            "script": "console.log('x')\n",
            "name": "é" * 200,
            **{f"ключ{index:03d}".center(64, "ё"): index for index in range(32)},
        }
    )
    line, unread = OR.launch_line(fat, None, ts="t")
    assert unread == ""
    import json

    serialized = (json.dumps(line, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
    assert len(serialized) < LN.LINE_CAP, len(serialized)


def test_generated_lines_are_writable(tmp_path):
    """The property of WR-origin-verdict-11: whatever the payload held, the
    line ``launch_line`` returns is one the writer accepts — no raise, and
    the record reads one line back. Names and keys are drawn from code
    points of every kind, lone surrogates included; run ids run to 5,000
    characters, so the cap refuses the line even cut and the unread line of
    reason ``line`` takes it; a run id that itself carries a lone surrogate
    has no bytes on any line, and the unread line takes it too. A sound
    payload of a short run id is a launch line — the surrogates in its names
    and keys replaced, not paid for with the launch. Break: drop the
    surrogate handling, and the sound payloads' lines come back unread or
    the call raises."""
    import random

    from tests.unit import origin_sessions as OSession
    from vsdd.hooks import origin as OR_

    fx = OSession.build(tmp_path, "A")
    rng = random.Random(511)
    points = ("a", "Z", "0", "é", "ё", "中", "🙂", "-", "\udcff", "\udfff")
    run_points = points[:-2]  # the run id itself: no lone surrogates

    def drawn(source, limit: int) -> str:
        # At least one character: the drawn names and keys are names, and
        # the empty ones the row tests already hold.
        return "".join(rng.choice(source) for _ in range(rng.randrange(1, limit)))

    for index in range(300):
        tool_input = {"script": "console.log('x')\n", "name": drawn(points, 300)}
        while len(tool_input) < 5:  # three drawn key names besides script and name
            tool_input[drawn(points, 80)] = len(tool_input)
        # Mostly a short run id; every seventh one beyond the cap's reach
        # whatever the rest of the line weighs; every fiftieth carrying the
        # surrogate no line can encode.
        surrogate_run = index % 50 == 49
        if surrogate_run:
            run = "wf_\udcff"
        elif index % 7 == 0:
            run = "wf_" + drawn(run_points, 200) + "r" * 4500
        else:
            run = "wf_" + drawn(run_points, 200)
        payload = {
            "session_id": fx.session_id,
            "tool_input": tool_input,
            "tool_response": {"runId": run},
        }
        LN.path(fx.project, fx.session_id).unlink(missing_ok=True)
        line, unread = OR_.launch_line(payload, None, ts="t")
        # The writer takes every line, whatever it says, and reads it back.
        LN.append(fx.project, fx.session_id, line)
        lines = LN.read(fx.project, fx.session_id)
        assert len(lines) == 1, (index, lines)
        if surrogate_run or len(run.encode("utf-8", "replace")) >= LN.LINE_CAP:
            assert unread == "line" and lines[0]["unread"] == "line", (index, line)
        else:
            assert unread == "", (index, line)
            assert lines[0]["run"] == run
            # Every name on the record is strict UTF-8, non-empty, under cap.
            assert line["name"].encode("utf-8") and len(line["name"]) <= 200
            for key in line["keys"]:
                assert key and len(key) <= 64
                key.encode("utf-8")


def test_unread_line_when_refused(tmp_path):
    """WR-origin-verdict-11: a line the writer refuses even cut leaves the
    unread line with a reason of its own, so the run's steps meet
    platform_unrecognised and not no_launch_record."""
    from tests.unit import origin_sessions as OSession

    fx = OSession.build(tmp_path, "A")
    payload = fx.launch_payload(0)
    payload["tool_response"]["runId"] = "wf_" + "r" * 5000
    code, out, err = helpers.run_hook(payload, "notify", entries=_entries(), env=_env(fx.project))
    assert code == 0, err
    lines = LN.read(fx.project, fx.session_id)
    assert len(lines) == 1 and lines[0]["unread"] == "line", lines
    logged = _event_lines(fx.project)
    assert any(
        line.get("type") == "workflow.launch_unread" and line.get("reason") == "line"
        for line in logged
    ), logged


def _event_lines(project):
    """The runner's event log lines for the fixture session."""
    directory = project / ".factory" / "local" / "events"
    if not directory.is_dir():
        return []
    lines = []
    for path in sorted(directory.glob("*.jsonl")):
        for raw in path.read_text(encoding="utf-8").splitlines():
            if raw:
                lines.append(json.loads(raw))
    return lines


def test_write_fault(tmp_path):
    """3.3's row: an unsafe session id or an unwritable directory writes no
    line and logs launch_unread with reason write; the runner still answers 0
    — the rule fails open. The event is asserted for both faults, and a step
    of the run is judged beside each (O-LAUNCH): the unsafe id's step carries
    the same id, so O-VERDICT's second row answers platform_unrecognised; a
    write that failed left no record, so the step meets no_launch_record. A
    silent skip would leave the run's steps waiting for a line that never
    comes."""
    from tests.unit import origin_sessions as OSession
    from vsdd.hooks import origin as OR

    fx = OSession.build(tmp_path, "A")
    payload = fx.launch_payload(0)
    payload["session_id"] = "no/slashes"
    code, out, err = helpers.run_hook(payload, "notify", entries=_entries(), env=_env(fx.project))
    assert code == 0, err
    # No record anywhere under the project: the unsafe id wrote nothing.
    launches_dir = fx.project / ".factory" / "local" / "hooks" / "launches"
    assert not launches_dir.exists() or not list(launches_dir.glob("*.jsonl"))
    logged = _event_lines(fx.project)
    assert any(
        line.get("type") == "workflow.launch_unread" and line.get("reason") == "write"
        for line in logged
    ), logged
    # The run's steps read the fault from the step payload's own id, not from
    # anything the recorder wrote: the same unsafe id, O-VERDICT's row 2.
    step = dict(fx.step_payload(0))
    step["session_id"] = "no/slashes"
    assert OR.judge(step, str(fx.project), wait=0.0)["state"] == "platform_unrecognised"

    # An unwritable launches directory: the same event, exit 0. The leg runs
    # only when the uid is not root's: a root process writes into a directory
    # at mode 0o500, so the write fault never happens there and the leg's
    # assertions fail (widen-origin-verdict-r3-C2-1). The unsafe-id leg above
    # stays measured on every run.
    if os.geteuid() != 0:
        fx2 = OSession.build(tmp_path, "B")
        launches_dir = fx2.project / ".factory" / "local" / "hooks" / "launches"
        launches_dir.mkdir(parents=True)
        os.chmod(launches_dir, 0o500)
        try:
            code, out, err = helpers.run_hook(
                fx2.launch_payload(0), "notify", entries=_entries(), env=_env(fx2.project)
            )
            assert code == 0, err
            assert not LN.read(fx2.project, fx2.session_id)
            logged = _event_lines(fx2.project)
            assert any(
                line.get("type") == "workflow.launch_unread" and line.get("reason") == "write"
                for line in logged
            ), logged
            # And the run's steps meet no_launch_record: no line was written, as
            # O-LAUNCH says of a write that fails.
            assert (
                OR.judge(fx2.step_payload(0), str(fx2.project), wait=0.0)["state"]
                == "no_launch_record"
            )
        finally:
            os.chmod(launches_dir, 0o755)


def test_launcher_named(tmp_path):
    """U1 through the real launcher: a shipped workflow started by name — one
    line with its name's digest, the manifest of the shipped plugin, nothing
    printed. The payload's script text is the plugin's own story.js, so the
    manifest holds the digest and names the workflow."""

    plugin_root = helpers.PLUGIN
    launch_sh = plugin_root / "py" / "launch.sh"
    project = _project(tmp_path)
    text = (plugin_root / "workflows" / "story.js").read_text(encoding="utf-8")
    payload = {
        "hook_event_name": "PostToolUse",
        "tool_name": "Workflow",
        "session_id": "00000000-0000-4000-8000-000000000001",
        "cwd": str(project),
        "tool_input": {"name": "vsdd-factory:story", "args": "--subject S-1", "script": text},
        "tool_response": {"status": "async_launched", "runId": "wf_launcher-01"},
    }
    for interpreter in ("sh", "bash", "dash"):
        # Each interpreter starts the record afresh: every run's one line is
        # judged alone.
        LN.path(project, "00000000-0000-4000-8000-000000000001").unlink(missing_ok=True)
        result = helpers.launch(
            interpreter, launch_sh, ["hook", "notify"], project,
            stdin_text=json.dumps(payload),
            env={"VSDD_EVENTS_DIR": str(project / ".factory" / "local" / "events")},
        )
        assert result.returncode == 0, (interpreter, result.stderr)
        assert result.stdout == "" and result.stderr == ""
        lines = LN.read(project, "00000000-0000-4000-8000-000000000001")
        assert len(lines) == 1, (interpreter, lines)
        line = lines[0]
        assert line["run"] == "wf_launcher-01"
        assert line["workflow"] == "story"  # the shipped manifest holds the text
        assert line["name"] == "vsdd-factory:story"
        assert line["keys"] == ["args", "name"]
        # One line per interpreter run: each run appends, and the file holds
        # every honest launch.

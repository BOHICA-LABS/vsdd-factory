"""The round's own tests (co-final-product-466; ORCH-2334 with
ORCH-2296): the facts' hook reads the session's own folder by place and
name, the judges answer by the record's file name and the session's own
saved copies, a failed fact's message is one string holding the checks
and cause whole, and the reload play is refused -- its sentence kept --
while the tmux socket's path would pass the system's bound. Measured on
the base a3f89bf5 through the kept reproduction tool before the cure:
the fact child_run answered exit 1 on both tries in a --dir whose eight
characters hold ``wf_`` (the judge naming the world's own
``session-process.json``), and the fact reload answered ``not
measurable`` twice under a temp root of 94 and of 110 characters with
the multiplexer's ``File name too long`` dropped. The pass
co-final-product-466-r2 adds the layouts a hook can see while a run
goes on (items 56, 57 and 59): the judge of child_run reads the
session's own run directories and saved copies beside the records, and
answers not measurable where nothing of the parent's own run is on
disk. The levelling co-final-product-466-r2-levelling (tests and the
table alone) holds each part of that evidence by a test of its own --
the run directories by the moved layout with the step's transcript
alone, the saved copies by a case fed to the judge -- and stands the
play's next act in by a sentinel in every test of the socket's
refusal, so that a play that is not refused fails an assertion and
never a raise from deeper in the play."""

import json
import os
import subprocess
import sys
import types
from pathlib import Path

import pytest

from tests.conformance.test_origin_proof_facts import _fact_message, WORLD
from tests.e2e.origin import facts as facts_mod
from tests.e2e.origin import sessions as sess_mod

LOG_PY = facts_mod.plugin_root() / "hooks" / "log.py"

#: The two runs of the layouts (the round's confirmer's names): the
#: parent's own run, and the run a child was given of its own.
PARENT_RUN, CHILD_RUN = "wf_aaaaaaaa-aaa", "wf_bbbbbbbb-bbb"
OUTER_JS = "export const meta = {name: 'outer'}\n"
INNER_JS = "export const meta = {name: 'inner'}\n"


def _logged_once(tmp_path: Path, home: Path, payload: dict) -> list[dict]:
    """One payload through the real ``log.py``, as the fixtures run it."""
    log = tmp_path / "round-ofacts.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    env = {"OFACTS_LOG": str(log), "PATH": "/usr/bin:/bin", "HOME": str(home),
           "PYTHONDONTWRITEBYTECODE": "1"}
    done = subprocess.run([sys.executable, "-B", str(LOG_PY)],
                          input=json.dumps(payload), capture_output=True,
                          text=True, env=env)
    assert done.returncode == 0, done.stderr
    return [json.loads(one) for one in
            log.read_text(encoding="utf-8").splitlines() if one.strip()]


def _launch_payload(home: Path, run_id: str = "wf_p") -> dict:
    """The launch payload the facts judge: the transcript in the home's
    project folder, as the platform lays it out."""
    return {"hook_event_name": "PostToolUse", "tool_name": "Workflow",
            "session_id": "ofix-round", "agent_id": "rd1",
            "transcript_path": str(home / "projects" / "proj-slug"
                                   / "ofix-main.jsonl"),
            "tool_input": {"name": "ofacts:named"},
            "tool_response": {"runId": run_id}}


def _log_payload(log: Path, home: Path, payload: dict) -> None:
    """One payload through the real ``log.py``, in a process of its own."""
    env = {"OFACTS_LOG": str(log), "PATH": "/usr/bin:/bin", "HOME": str(home),
           "PYTHONDONTWRITEBYTECODE": "1"}
    done = subprocess.run([sys.executable, "-B", str(LOG_PY)],
                          input=json.dumps(payload), capture_output=True,
                          text=True, env=env)
    assert done.returncode == 0, done.stderr


def _played_layout(tmp_path: Path, home: Path, planted: list[str], *,
                   count: int = 3, make_session: bool = True,
                   stranger: bool = False) -> tuple[list[dict], dict]:
    """The events of the launched run through the real hook, on one of
    the proven layouts (items 56, 57 and 59): the launch's PostToolUse
    of Workflow with the parent's run id, then the child step's
    PreToolUse and PostToolUse of Bash (agent c1). What the step's
    first call writes is planted between the launch's hook and the
    step's own: ``planted`` names the places relative to the session's
    own folder, and the scripted world's own ``session-process.json``
    stands beside the session when ``stranger``. The entries are the
    log, and the judge's world stands beside them."""
    transcript = home / "projects" / "proj-slug" / "ofix-main.jsonl"
    session = transcript.with_suffix("")
    transcript.parent.mkdir(parents=True, exist_ok=True)
    if make_session:
        session.mkdir()
    if stranger:
        (transcript.parent / "session-process.json").write_text("{}",
                                                                encoding="utf-8")
    launch = {"hook_event_name": "PostToolUse", "tool_name": "Workflow",
              "session_id": "ofix-lay", "agent_id": "",
              "transcript_path": str(transcript),
              "tool_input": {"name": "ofacts:outer", "script": OUTER_JS},
              "tool_response": {"runId": PARENT_RUN}}
    step = {"hook_event_name": "PreToolUse", "tool_name": "Bash",
            "session_id": "ofix-lay", "agent_id": "c1",
            "agent_type": "ofacts:worker",
            "transcript_path": str(transcript),
            "tool_input": {"command": "echo inner-child", "description": ""},
            "tool_use_id": "tool-c1"}
    events = [launch, step, dict(step, hook_event_name="PostToolUse")][:count]
    log = home.parent / "layout-ofacts.log"
    _log_payload(log, home, events[0])
    for name in planted:
        path = session / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(OUTER_JS if "outer-" in name
                        else INNER_JS if "inner-" in name else "",
                        encoding="utf-8")
    for one in events[1:]:
        _log_payload(log, home, one)
    entries = [json.loads(line) for line in
               log.read_text(encoding="utf-8").splitlines() if line.strip()]
    world = {"fact": "fixture", "log": str(log),
             "folder": str(transcript.parent), "found": "", "sessions": 1}
    return entries, world


def test_log_py_names_records_and_copies_by_place_and_name(tmp_path):
    """The hook's lists are named relative to the session's own folder
    (``<transcript_path less .jsonl>/``): the records are the files
    ``workflows/wf_*.json`` of that folder, the copies the files under its
    ``workflows/scripts/`` -- the project folder's own ``session-
    process.json``, which the scripted world writes beside the session,
    is neither, though its whole absolute path holds ``wf_`` and
    ``scripts`` under the homes this test builds (ORCH-2334)."""
    home = tmp_path / "home-wf_scripts"
    slug_folder = home / "projects" / "proj-slug"
    slug_folder.mkdir(parents=True)
    (slug_folder / "session-process.json").write_text("{}", encoding="utf-8")
    session = Path(_launch_payload(home)["transcript_path"]).with_suffix("")
    (session / "workflows" / "scripts").mkdir(parents=True)
    (session / "workflows" / "wf_p.json").write_text("{}", encoding="utf-8")
    (session / "workflows" / "scripts" / "named-wf_p.js").write_text(
        "x\n", encoding="utf-8")
    entries = _logged_once(tmp_path, home, _launch_payload(home))
    computed = entries[0]["computed"]
    assert computed["records"] == ["workflows/wf_p.json"], computed
    assert computed["copies"] == ["workflows/scripts/named-wf_p.js"], computed


def test_log_py_lists_nothing_while_the_session_folder_stands_empty(tmp_path):
    """A home whose own path holds ``wf_`` and ``scripts`` adds no record
    and no copy: the place is matched, never a part of the absolute path
    (ORCH-2334 -- the substring match read the world's own
    ``session-process.json`` as a record of the child's run, and every
    session file as a copy, by the letters of the home)."""
    home = tmp_path / "scr-wf_xq"
    slug_folder = home / "projects" / "proj-slug"
    slug_folder.mkdir(parents=True)
    (slug_folder / "session-process.json").write_text("{}", encoding="utf-8")
    entries = _logged_once(tmp_path, home, _launch_payload(home))
    computed = entries[0]["computed"]
    assert computed["records"] == [] and computed["copies"] == [], computed


def test_log_py_names_the_session_s_own_run_directories(tmp_path):
    """The hook's list of run directories names the directories under
    ``subagents/workflows/`` of the session's own folder, each relative
    to that folder, and nothing else: the parent's run directory stands
    there from a step's first call (items 56, 57), and a home whose own
    path holds ``wf_`` and ``scripts`` adds no directory."""
    home = tmp_path / "home-wf_scripts"
    session = Path(_launch_payload(home)["transcript_path"]).with_suffix("")
    (session / "subagents" / "workflows" / PARENT_RUN).mkdir(parents=True)
    (session / "subagents" / "workflows" / CHILD_RUN).mkdir(parents=True)
    entries = _logged_once(tmp_path, home, _launch_payload(home))
    computed = entries[0]["computed"]
    assert computed["run_dirs"] == ["subagents/workflows/" + PARENT_RUN,
                                    "subagents/workflows/" + CHILD_RUN], computed


def test_judge_child_run_reads_the_records_name():
    """The child_run judge compares the record's FILE NAME with the
    parent's run id (ORCH-2334): a surviving record whose name is no run
    of the parent's fails the row even where a folder on the way to it
    spells the parent's id, which the whole-path substring forgave."""
    payload = {"hook_event_name": "PostToolUse", "tool_name": "Workflow",
               "tool_response": {"runId": "wf_p"}}
    archived = [{"payload": payload,
                 "computed": {"records":
                              ["workflows/old/wf_p/archives/wf_q.json"]}}]
    result = facts_mod._judge_child_run(archived, "", {})
    assert result["ok"] is False and "on disk" in result["text"], result
    own = [{"payload": payload,
            "computed": {"records": ["workflows/wf_p.json"]}}]
    result = facts_mod._judge_child_run(own, "", {})
    assert result["ok"] is True, result


def test_judge_child_run_reads_the_saved_copy_s_name():
    """The child_run judge reads the session's own saved copies beside
    the records and the run directories, each by the run id in its file
    name (items 56 and 57): with no record and no run directory logged,
    a copy that names a run that is not the parent's fails the fact
    naming it, and the parent's own copy alone is the parent's own run
    measured. With the copies taken out of the judge's evidence both
    answers read not measurable, and the second is red here
    (co-final-product-466-C1-1: no test held the copies)."""
    payload = {"hook_event_name": "PostToolUse", "tool_name": "Workflow",
               "tool_response": {"runId": "wf_p"}}
    childs = [{"payload": payload,
               "computed": {"records": [], "run_dirs": [],
                            "copies": ["workflows/scripts/inner-wf_q.js"]}}]
    result = facts_mod._judge_child_run(childs, "", {})
    assert result["ok"] is False, result
    assert "inner-wf_q.js" in result["text"], result
    own = [{"payload": payload,
            "computed": {"records": [], "run_dirs": [],
                         "copies": ["workflows/scripts/outer-wf_p.js"]}}]
    result = facts_mod._judge_child_run(own, "", {})
    assert result["ok"] is True, result
    assert result["text"] == "the child left no run of its own", result


def test_judge_child_run_fails_when_the_child_has_a_run_of_its_own(tmp_path):
    """The moved layout (a child given a run of its own, items 56 and
    57): the step's transcript stands in the CHILD's run directory, the
    child's saved copy beside the parent's, and the judge fails the fact
    naming the child's run -- red on ``since``, whose judge passed this
    layout having read nothing (the round's stop)."""
    entries, world = _played_layout(
        tmp_path, tmp_path / "home" / "home",
        ["workflows/scripts/outer-" + PARENT_RUN + ".js",
         "subagents/workflows/" + PARENT_RUN + "/journal.jsonl",
         "workflows/scripts/inner-" + CHILD_RUN + ".js",
         "subagents/workflows/" + CHILD_RUN + "/agent-c1.jsonl",
         "subagents/workflows/" + CHILD_RUN + "/agent-c1.meta.json",
         "subagents/workflows/" + CHILD_RUN + "/journal.jsonl"])
    last = entries[-1]["computed"]
    assert last["records"] == [], last
    assert last["run_dirs"] == ["subagents/workflows/" + PARENT_RUN,
                                "subagents/workflows/" + CHILD_RUN], last
    result = facts_mod._judge_child_run(entries, "", world)
    assert result["ok"] is False, result
    assert "on disk" in result["text"], result
    assert CHILD_RUN in result["text"], result


def test_judge_child_run_fails_on_the_child_s_run_directory_alone(tmp_path):
    """The moved layout with the step's transcript alone (the kept
    play's cell Mm): no record and no saved copy stands, the child's
    run directory is the only evidence, and the judge fails the fact
    naming the child's run. With the run directories taken out of the
    judge's evidence nothing is read there and the answer is not
    measurable, which names no run and is red here
    (co-final-product-466-C1-1: the moved layout's other tests plant
    the child's saved copy beside its run directory, and the copy
    alone failed the judge)."""
    entries, world = _played_layout(
        tmp_path, tmp_path / "home" / "home",
        ["subagents/workflows/" + CHILD_RUN + "/agent-c1.jsonl"])
    last = entries[-1]["computed"]
    assert last["records"] == [] and last["copies"] == [], last
    assert last["run_dirs"] == ["subagents/workflows/" + CHILD_RUN], last
    result = facts_mod._judge_child_run(entries, "", world)
    assert result["ok"] is False, result
    assert not result["text"].startswith("not measurable"), result
    assert "on disk" in result["text"], result
    assert CHILD_RUN in result["text"], result


def test_judge_child_run_passes_on_the_parent_s_run_directory(tmp_path):
    """The kept layout (item 59): a nested child's step transcript sits
    in the PARENT's run directory, the parent's saved copy beside it,
    and the hook's own list of run directories names that directory --
    measured, where the mark's hook computed no run directory at
    all."""
    entries, world = _played_layout(
        tmp_path, tmp_path / "home" / "home",
        ["workflows/scripts/outer-" + PARENT_RUN + ".js",
         "subagents/workflows/" + PARENT_RUN + "/agent-c1.jsonl",
         "subagents/workflows/" + PARENT_RUN + "/agent-c1.meta.json",
         "subagents/workflows/" + PARENT_RUN + "/journal.jsonl"])
    last = entries[-1]["computed"]
    assert last["records"] == [], last
    assert last["copies"] == ["workflows/scripts/outer-"
                              + PARENT_RUN + ".js"], last
    assert last["run_dirs"] == ["subagents/workflows/" + PARENT_RUN], last
    result = facts_mod._judge_child_run(entries, "", world)
    assert result["ok"] is True, result
    assert result["text"] == "the child left no run of its own", result


def test_judge_child_run_answers_not_measurable_where_nothing_stands(tmp_path):
    """The empty layout: no record, no run directory and no saved copy
    at any logged event is nothing measured, and the judge answers not
    measurable, never ok -- red on ``since``, whose judge answered ok
    having read nothing (the round's stop)."""
    for count, made in ((3, True), (1, True), (3, False)):
        entries, world = _played_layout(
            tmp_path, tmp_path / f"empty-{count}-{made}" / "home", [],
            count=count, make_session=made)
        for one in entries:
            computed = one["computed"]
            assert computed["records"] == [], computed
            assert computed["copies"] == [] and computed["run_dirs"] == [], computed
        result = facts_mod._judge_child_run(entries, "", world)
        assert result["ok"] is False, (count, made, result)
        assert result["text"].startswith("not measurable: "), result


def test_judge_child_run_under_a_home_named_for_the_mechanism(tmp_path):
    """The kept and the moved layout under a home whose own path holds
    ``wf_`` and ``scripts``, the scripted world's ``session-
    process.json`` beside the session: each answers as its layout
    answers, and no computed list names the stranger -- the letters of
    the home decide nothing (ORCH-2334)."""
    for planted, pass_expected in (
            (["workflows/scripts/outer-" + PARENT_RUN + ".js",
              "subagents/workflows/" + PARENT_RUN + "/agent-c1.jsonl"], True),
            (["workflows/scripts/inner-" + CHILD_RUN + ".js",
              "subagents/workflows/" + CHILD_RUN + "/agent-c1.jsonl"], False)):
        entries, world = _played_layout(
            tmp_path, tmp_path / "homes" / "home-wf_scripts"
            / f"n{pass_expected}" / "home",
            planted, stranger=True)
        for one in entries:
            computed = one["computed"]
            names = (computed["records"] + computed["copies"]
                     + computed["run_dirs"])
            assert all("session-process.json" not in name for name in names), names
        result = facts_mod._judge_child_run(entries, "", world)
        assert result["ok"] is pass_expected, (pass_expected, result)
        if not pass_expected:
            assert CHILD_RUN in result["text"], result


def test_judge_saved_copy_counts_the_sessions_own_scripts_alone():
    """The saved_copy judge counts the files under the session's own
    ``workflows/scripts/`` -- the names the hook computes are relative to
    the session's folder -- and nothing whose name lies outside that
    place (ORCH-2334: a home whose path held ``scripts`` made a pass of
    anything at all)."""
    real = [{"computed": {"copies": ["workflows/scripts/named-wf_p.js"]}}]
    result = facts_mod._judge_saved_copy(real, "", {})
    assert result["ok"] is True, result
    assert result["text"] == "the platform saved 1 copy under workflows/scripts/"
    stray = [{"computed": {"copies": ["elsewhere/named-wf_p.js"]}}]
    result = facts_mod._judge_saved_copy(stray, "", {})
    assert result["ok"] is False, result
    assert "no saved copy on disk" in result["text"], result


def test_the_command_log_of_child_run_holds_the_launched_run_s_step(
        tmp_path, plain_dir):
    """Through the command the fact child_run is MEASURED: its acts
    launch the run and then take its one Bash step, and the log holds
    three entries, the step's payload carrying the launched run's
    directory and saved copy in the hook's lists -- a pass of this fact
    through the command without the step's evidence is red."""
    from tests.e2e.origin import run as cli

    directory = plain_dir / "child_run"
    code = cli.main([
        "facts", "child_run", "--dir", str(directory),
        "--claude", str(WORLD),
        "--claude-home", str(tmp_path / "home-child_run"),
        "--within", "10",
    ])
    report = json.loads((directory / "report.json").read_text(encoding="utf-8"))
    assert code == 0 and report["ok"] is True, _fact_message("child_run", report)
    logs = sorted(directory.rglob("ofacts.log"))
    assert logs, sorted(one.name for one in directory.rglob("*"))
    entries = [json.loads(one) for one in
               logs[0].read_text(encoding="utf-8").splitlines() if one.strip()]
    assert len(entries) == 3, entries
    run_id = str((entries[0]["payload"].get("tool_response")
                  or {}).get("runId") or "")
    assert run_id, entries[0]["payload"]
    steps = [one for one in entries
             if (one.get("payload") or {}).get("tool_name") == "Bash"]
    assert len(steps) == 2, entries
    for one in steps:
        computed = one["computed"]
        assert computed["run_dirs"] == ["subagents/workflows/" + run_id], computed
        assert ("workflows/scripts/outer-" + run_id + ".js"
                in computed["copies"]), computed


def test_the_failed_facts_message_holds_the_checks_whole():
    """A failed fact's message is one string holding the failed try's
    checks and cause whole (ORCH-2296): the runner cuts a message that is
    no string at 240 characters, and the cut hid the judge's sentence."""
    checks = [{"name": "child_run", "ok": False,
               "text": "records of the child's own run on disk: "
                       "['workflows/wf_x.json'] " + "w" * 300}]
    report = {"items": [{"name": "child_run", "ok": False,
                         "tries": [{"dir": "/tmp/try", "cause": "",
                                    "checks": checks}]}]}
    message = _fact_message("child_run", report)
    assert isinstance(message, str), message
    assert len(message) > 240, len(message)
    assert "records of the child's own run on disk" in message, message


class _NextAct(Exception):
    """What the play's next act (the plugin copy) raises in the tests of
    the refusal: a play that was not refused reaches it."""


def _refusal_of(monkeypatch, probe, run_dir: Path) -> tuple[bool, str]:
    """::run_interactive with its next act stood in by a sentinel:
    ``(True, the refusal's sentence)`` where the play was refused,
    ``(False, "")`` where its next act ran. A test asserts on the first,
    so a play that is not refused is an assertion's failure and never a
    raise from deeper in the play (co-final-product-466-C1-2: three rows
    of the table were red by a TypeError of the plugin copy alone). No
    multiplexer starts and no real program is touched."""
    def next_act(*arguments, **keywords):
        raise _NextAct()

    monkeypatch.setattr(sess_mod, "_plugin_copy", next_act)
    try:
        sess_mod.run_interactive(probe, run_dir, {})
    except sess_mod.SessionError as error:
        return True, str(error)
    except _NextAct:
        return False, ""
    raise AssertionError("the play ran past its next act")


def test_the_reload_play_is_refused_while_the_socket_would_be_too_long(
        tmp_path, monkeypatch):
    """The play is refused before it starts while the tmux socket's path
    (``<temp root>/otm<8>/s``, 14 bytes more than the temp root) would
    pass the system's bound (107 bytes on Linux, ORCH-2296): the
    refusal's sentence names the session it refuses, the bound and the
    temp root's length in bytes, and no socket folder is made -- no
    ``otm*`` entry stands in the temp root (the round asserted the
    absence of the one name ``otm``, a name ``tempfile.mkdtemp`` never
    makes: it appends eight characters to its prefix). The long temp
    root is made before the play, so a socket folder made ahead of the
    refusal would stand in it and the last assertion can fail."""
    long_base = tmp_path / ("L" * 120)
    long_base.mkdir(parents=True)
    monkeypatch.setattr(sess_mod.tempfile, "gettempdir",
                        lambda: str(long_base))
    assert sess_mod._socket_room("abcdefg") == len(os.fsencode("abcdefg")) + 14
    refused, text = _refusal_of(monkeypatch, None, tmp_path)
    assert refused, "the play was not refused: its next act ran"
    assert "the interactive session" in text, text
    assert str(sess_mod._socket_path_bound()) in text, text
    assert str(len(os.fsencode(long_base))) in text, text
    assert list(long_base.glob("otm*")) == [], list(long_base.glob("otm*"))


def test_the_reload_play_runs_under_a_short_temp_root(tmp_path, monkeypatch):
    """A temp root AT the bound is not refused: the test computes its
    root from the bound the code reads (a root of 93 characters, which a
    macOS bound of 103 bytes would refuse at 107), and the refusal fires
    on the room past the bound, never on the temp root alone."""
    short_base = "/tmp/" + ("S" * (sess_mod._socket_path_bound() - 14
                                   - len("/tmp/")))
    assert len(short_base) == sess_mod._socket_path_bound() - 14
    monkeypatch.setattr(sess_mod.tempfile, "gettempdir",
                        lambda: short_base)
    # The refusal is silent here: the very next step of the play (the
    # plugin copy) is cut by the sentinel, so the test never starts a
    # multiplexer and never touches a real program.
    refused, text = _refusal_of(monkeypatch, None, tmp_path)
    assert not refused, text


def test_the_refusal_names_the_session_it_refuses(tmp_path, monkeypatch):
    """The refusal's sentence names the session by the name its tmux
    session would bear (``origin-`` and the probe's name): the reload
    fact's probe ``fact-reload`` under a long temp root is refused as
    ``origin-fact-reload``, and the sentence says ``the reload play`` of
    no session. That is the branch the reload fact and the origin
    proof's interactive leg take; every other test of the refusal hands
    it a probe that bears no name (co-final-product-466-C1-2)."""
    long_base = tmp_path / ("L" * 120)
    long_base.mkdir(parents=True)
    monkeypatch.setattr(sess_mod.tempfile, "gettempdir",
                        lambda: str(long_base))
    probe = types.SimpleNamespace(name="fact-reload")
    refused, text = _refusal_of(monkeypatch, probe, tmp_path)
    assert refused, "the play was not refused: its next act ran"
    assert "origin-fact-reload is refused" in text, text
    assert "the reload play" not in text, text
    assert list(long_base.glob("otm*")) == [], list(long_base.glob("otm*"))


def test_the_socket_bound_is_read_by_the_system(tmp_path, monkeypatch):
    """The bound is read by the system at the call: with the system read
    as macOS (``sun_path`` 104 bytes, 103 with its end, by that system's
    own definition and measured by nobody) a temp root of 91 bytes is
    refused, 105 past 103, and read as Linux the same root is not. No
    multiplexer starts: the refused play raises before any folder is
    made, and the other play's next act is cut. The root is measured
    where it stands, and no folder of it exists: the refusal reads the
    string the system names as the temp root and measures it."""
    base = "/" + "D" * 90
    assert len(os.fsencode(base)) == 91
    monkeypatch.setattr(sess_mod.tempfile, "gettempdir", lambda: base)
    monkeypatch.setattr(sys, "platform", "darwin")
    refused, text = _refusal_of(monkeypatch, None, tmp_path)
    assert refused, "the play was not refused: its next act ran"
    assert "103" in text and "macOS" in text, text
    monkeypatch.setattr(sys, "platform", "linux")
    refused, text = _refusal_of(monkeypatch, None, tmp_path)
    assert not refused, text


@pytest.fixture
def plain_dir():
    """A plain ``--dir`` under /tmp (WR-origin-proof-14), as the
    conformance file's own fixture: the command runs on a directory of
    its own, removed by its path."""
    import shutil
    import tempfile
    path = Path(tempfile.mkdtemp(prefix="opf-facts-", dir="/tmp"))
    yield path
    shutil.rmtree(path, ignore_errors=True)


def test_the_socket_room_is_counted_in_bytes(tmp_path, monkeypatch):
    """The room is the temp root as the file system encodes it: a root
    of 93 characters that holds one letter above 127 is 94 bytes, 108
    with the socket's own, and the play is refused where counting
    characters would let it pass (93 characters make exactly the Linux
    bound of 107 with the socket's 14)."""
    base = "/tmp/" + "S" * 87 + "·"
    assert len(base) == 93 and len(os.fsencode(base)) == 94
    monkeypatch.setattr(sess_mod.tempfile, "gettempdir", lambda: base)
    refused, text = _refusal_of(monkeypatch, None, tmp_path)
    assert refused, "the play was not refused: its next act ran"
    assert "108 bytes" in text and "94 bytes" in text, text


def test_the_reload_judge_keeps_the_multiplexers_sentence():
    """A session that never came up answers not measurable WITH the error
    the measure caught (ORCH-2296): the multiplexer's own sentence stands
    in the try's report, whole, where the base dropped it."""
    result = facts_mod._judge_reload(
        [], "", {"error": "SessionError: tmux refused the session "
                          "origin-fact-reload: error connecting to /s "
                          "(File name too long)"})
    assert result["ok"] is False, result
    assert "not measurable" in result["text"], result
    assert "File name too long" in result["text"], result

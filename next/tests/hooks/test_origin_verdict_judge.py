"""The verdict (O-VERDICT in tables/script-origin-checks.toml): every state
row, by hand from the codes table's ``when``, the caps of decision D6, the
wait, the refresh, the clear of decision D5 and the tamper limits."""

from __future__ import annotations

import hashlib
import json
import os
import statistics
import time

import pytest

from tests.unit import origin_sessions as OSession
from vsdd.hooks import launches as LN
from vsdd.hooks import origin as OR

FIRST = "afc0f68ae0c912b1a"  # leg A's first step agent
RUN = "wf_a2c47ea1-daa"


def session(tmp_path, leg="A"):
    return OSession.build(tmp_path, leg)


def digests_of(fx, name):
    data = fx.script_text(name).encode("utf-8")
    return hashlib.sha256(data).hexdigest(), len(data)


def launch(fx, run=RUN, **changes) -> dict:
    digest, size = digests_of(fx, f"named-{run}.js")
    line = {
        "v": 1, "ts": "2026-12-02T09:14:03.118Z", "run": run, "digest": digest,
        "bytes": size, "manifest": "read", "workflow": "named",
        "keys": ["args", "name"], "name": "vsdd-factory:named", "resume": False,
    }
    line.update(changes)
    return line


def clear(fx) -> None:
    LN.path(fx.project, fx.session_id).unlink(missing_ok=True)


def test_path_table(tmp_path):
    """The state, the six keys and their types, for the rows the codes table
    states first and last: a shipped run and two refusals."""
    fx = session(tmp_path)
    OSession.record(fx, [launch(fx)])
    v = OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)
    assert v["state"] == "shipped"
    assert set(v) == {"state", "run", "workflow", "digest", "keys", "name"}
    assert isinstance(v["run"], str) and v["run"] == RUN
    assert isinstance(v["workflow"], str) and v["workflow"] == "named"
    assert isinstance(v["digest"], str) and len(v["digest"]) == 64
    assert isinstance(v["keys"], list) and v["keys"] == ["args", "name"]
    assert isinstance(v["name"], str)

    # A payload with no agent_id: main_session, every run field empty.
    v = OR.judge({"session_id": "x", "transcript_path": "/tmp/x.jsonl"}, str(fx.project), wait=0.01)
    assert v["state"] == "main_session"
    assert v["run"] == "" and v["keys"] == [] and v["workflow"] == ""

    # A session id that is no safe segment: platform_unrecognised.
    payload = dict(fx.step_payload(0))
    payload["session_id"] = "../elsewhere"
    assert OR.judge(payload, str(fx.project), wait=0.01)["state"] == "platform_unrecognised"

    # The no-entry rows 7 to 9 (WR-origin-verdict-1): the tie is found, so the
    # run is the tie, and the four entry fields stay empty — plan 3.2 promises
    # run "" only until one tie is found, and these rows run after exactly one.
    for lines, want in (
        ([{"v": 1, "ts": "t", "session_id": fx.session_id, "unread": "both"}],
         "platform_unrecognised"),
        ([{"v": 1, "ts": "t", "session_id": fx.session_id, "began": "clear"}],
         "session_cleared"),
        ([], "no_launch_record"),
    ):
        clear(fx)
        OSession.record(fx, lines)
        v = OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)
        assert v["state"] == want, (want, v)
        assert v["run"] == RUN, (want, v)  # the tie, never ""
        assert v["workflow"] == "" and v["digest"] == "" and v["keys"] == [] and v["name"] == ""


def test_no_rows_is_unreadable(tmp_path, monkeypatch):
    """Fall through the whole loop is the refusal ``unreadable``, never a
    ``shipped`` with empty fields (WR-origin-verdict-9): with the rows gone
    nothing is proved, and nothing is admitted — an entry on the record is
    still no admission while no row tied the run."""
    fx = session(tmp_path)
    clear(fx)
    monkeypatch.setattr(OR, "CHECKS", ())
    v = OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)
    assert v["state"] == "unreadable"
    assert v["run"] == "" and v["keys"] == [] and v["workflow"] == ""

    # An entry present, the rows gone: the run was never tied, so the fall
    # through the loop stays the refusal — the old answer shipped here with
    # every field empty.
    OSession.record(fx, [launch(fx)])
    v = OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)
    assert v["state"] == "unreadable"
    assert v["run"] == "" and v["keys"] == [] and v["workflow"] == ""


def test_worked_examples(tmp_path):
    """The codes table's when, row by row: one, two and three entries; a
    resume first; a later line none; two digests; zero, one and two saved
    copies; a copy of equal size with other bytes."""
    fx = session(tmp_path)

    # Entries 0: no entry after the wait -> no_launch_record.
    clear(fx)
    assert OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)["state"] == "no_launch_record"

    # Entry 1, no resume, one digest, one copy -> shipped.
    OSession.record(fx, [launch(fx)])
    assert OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)["state"] == "shipped"

    # Entries 2, every later one a resume, one digest -> shipped.
    clear(fx)
    OSession.record(fx, [launch(fx), launch(fx, resume=True)])
    assert OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)["state"] == "shipped"

    # The first entry a resume -> resumed_elsewhere.
    clear(fx)
    OSession.record(fx, [launch(fx, resume=True)])
    assert OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)["state"] == "resumed_elsewhere"

    # A later entry none -> launch_conflict.
    clear(fx)
    OSession.record(fx, [launch(fx), launch(fx, resume=False)])
    assert OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)["state"] == "launch_conflict"

    # Two digests -> launch_conflict.
    clear(fx)
    OSession.record(fx, [launch(fx), launch(fx, resume=True, digest="cd" * 32)])
    assert OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)["state"] == "launch_conflict"

    # The first entry's manifest unreadable -> no_reference.
    clear(fx)
    OSession.record(fx, [launch(fx, manifest="unreadable")])
    assert OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)["state"] == "no_reference"

    # The first entry names no workflow -> not_shipped.
    clear(fx)
    OSession.record(fx, [launch(fx, workflow="")])
    assert OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)["state"] == "not_shipped"

    # Copies 0, 1, 2. The leg's folder starts with one copy; take it away for
    # 0, duplicate it for 2.
    clear(fx)
    OSession.record(fx, [launch(fx)])
    copy = fx.folder / "workflows" / "scripts" / f"named-{RUN}.js"
    text = copy.read_text(encoding="utf-8")
    copy.unlink()
    assert OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)["state"] == "no_saved_copy"
    copy.write_text(text, encoding="utf-8")
    (fx.folder / "workflows" / "scripts" / f"twin-{RUN}.js").write_text(text, encoding="utf-8")
    assert OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)["state"] == "no_saved_copy"
    (fx.folder / "workflows" / "scripts" / f"twin-{RUN}.js").unlink()

    # A copy of equal size with other bytes -> sources_differ.
    other = ("//" + text[2:]) if text.startswith("//") else "x" + text[1:]
    assert len(other.encode("utf-8")) == len(text.encode("utf-8"))
    copy.write_text(other, encoding="utf-8")
    assert OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)["state"] == "sources_differ"
    copy.write_text(text, encoding="utf-8")
    assert OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)["state"] == "shipped"


def test_payload_rows(tmp_path):
    """5.1, the payload rows: a transcript in neither place, an id with a
    space, a non-absolute path, a path of another suffix."""
    fx = session(tmp_path)

    # A plain Agent dispatch: subagents/agent-<id>.jsonl listed -> direct
    # dispatch (item 56); an agent in neither place ties nothing and is not
    # recognised (row 5, the codes table's "in neither place" case).
    stranger = dict(fx.step_payload(0))
    stranger["agent_id"] = "ghost"
    assert OR.judge(stranger, str(fx.project), wait=0.05)["state"] == "platform_unrecognised"
    (fx.folder / "subagents" / "agent-ghost.jsonl").write_text("", encoding="utf-8")
    assert OR.judge(stranger, str(fx.project), wait=0.05)["state"] == "direct_dispatch"

    # A session id with a space, an accent, a star: platform_unrecognised.
    for bad in ("has space", "e-clair*", "a+b", "un- идентификатор", "é-clair"):
        payload = dict(fx.step_payload(0))
        payload["session_id"] = bad
        assert OR.judge(payload, str(fx.project), wait=0.01)["state"] == "platform_unrecognised"

    # A relative transcript path, a path of another suffix: refused the same.
    for path in ("relative/session.jsonl", "/tmp/session.txt"):
        payload = dict(fx.step_payload(0))
        payload["transcript_path"] = path
        assert OR.judge(payload, str(fx.project), wait=0.01)["state"] == "platform_unrecognised"

    # A payload that is not even a mapping: judged, never a raise.
    assert OR.judge(None, str(fx.project), wait=0.01)["state"] in (
        "unreadable",
        "main_session",
        "platform_unrecognised",
    )


def test_unreadable(tmp_path, monkeypatch):
    """5.1: a record over its cap or with a foreign line, and any fault of
    the reading, is the state unreadable, the other keys empty."""
    fx = session(tmp_path)
    OSession.record(fx, [launch(fx)])

    file = LN.path(fx.project, fx.session_id)
    with open(file, "wb") as handle:
        handle.seek(LN.MAX_BYTES + 1)
        handle.write(b"\n")
    v = OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)
    assert v["state"] == "unreadable"
    assert v["run"] == "" and v["keys"] == [] and v["workflow"] == ""

    # A foreign line: malformed on read, unreadable on judge.
    file.write_text(json.dumps(launch(fx)) + "\nnot json at all\n", encoding="utf-8")
    assert OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)["state"] == "unreadable"

    # os.listdir raising while the tie scan runs: no tie, never a raise.
    clear(fx)
    sound = launch(fx)
    sound["session_id"] = fx.session_id
    file.write_text(json.dumps(sound) + "\n", encoding="utf-8")
    real_listdir = os.listdir

    def boom(path):
        if "subagents" in str(path):
            raise OSError("disk went away")
        return real_listdir(path)

    monkeypatch.setattr(os, "listdir", boom)
    v = OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)
    monkeypatch.undo()
    assert v["state"] == "platform_unrecognised"  # a folder that cannot be listed ties nothing
    assert set(v) == {"state", "run", "workflow", "digest", "keys", "name"}


def test_names(tmp_path):
    """Fact F2: the tie is a listed name, never an exists(). A run directory
    spelled in capitals answers ``exists`` on this volume, but the listing of
    ``subagents/workflows/`` holds no such name and the step ties nothing;
    spelled as listed, it ties."""
    fx = session(tmp_path)
    directory = fx.folder / "subagents" / "workflows" / RUN
    OSession.record(fx, [launch(fx)])
    shifted_dir = fx.folder / "subagents" / "workflows" / RUN.upper()
    directory.rename(shifted_dir)
    try:
        shifted_agent = shifted_dir / f"agent-{FIRST}.jsonl"
        # exists() would answer True for the case-shifted spelling on a
        # case-insensitive volume — the judge reads the listing instead.
        if os.path.exists(shifted_agent):
            assert OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)["state"] in (
                "no_launch_record",
                "session_cleared",
                "platform_unrecognised",
            )
    finally:
        shifted_dir.rename(directory)
    # Spelled as the listing holds it, the run ties and is judged.
    assert OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)["state"] == "shipped"

    # The agent file in another case: the listing of ``subagents/`` holds no
    # ``agent-<id>.jsonl``, so the step is no direct dispatch and, with no run
    # directory either, it is in neither place (WR-origin-verdict-5, fact F2)
    # — on a case-insensitive volume ``exists`` would answer True where the
    # listing answers no.
    shifted = fx.folder / "subagents" / "Agent-ghost.jsonl"
    shifted.write_text("", encoding="utf-8")
    try:
        if not os.path.exists(f"{fx.folder}/subagents/AGENT-ghost.jsonl"):
            return  # a case-sensitive volume: the case spelling proves nothing
        stranger = dict(fx.step_payload(0))
        stranger["agent_id"] = "ghost"
        assert OR.judge(stranger, str(fx.project), wait=0.05)["state"] == "platform_unrecognised"
    finally:
        shifted.unlink(missing_ok=True)


def test_wait(tmp_path):
    """The wait of O-VERDICT: an entry appended at the sixth sleep is found;
    none at all answers no_launch_record within the budget; the rows before
    the entry scan never sleep."""
    fx = session(tmp_path)
    sleeps = []

    def count_sleep(seconds):
        sleeps.append(seconds)
        if len(sleeps) == 6:
            OSession.record(fx, [launch(fx)])

    v = OR.judge(fx.step_payload(0), str(fx.project), wait=1.0, sleep=count_sleep)
    assert v["state"] == "shipped"
    assert len(sleeps) == 6

    # No entry at all: the wait runs its budget, then no_launch_record.
    fx2 = session(tmp_path, leg="B")
    sleeps.clear()
    started = time.monotonic()
    v2 = OR.judge(fx2.step_payload(0), str(fx2.project), wait=0.2, sleep=lambda s: sleeps.append(s))
    took = time.monotonic() - started
    assert v2["state"] == "no_launch_record"
    assert 0.15 <= took <= 3.0
    assert len(sleeps) >= 2

    # The shipped wait through the default (WR-origin-verdict-5): no ``wait=``
    # given, the budget is WAIT_SECONDS — 0.95 to 3 s of sleeping before the
    # refusal, as the plan's row says, not a shrunken budget.
    sleeps.clear()
    started = time.monotonic()
    v3 = OR.judge(fx2.step_payload(0), str(fx2.project), sleep=lambda s: sleeps.append(s))
    took = time.monotonic() - started
    assert v3["state"] == "no_launch_record"
    assert sum(sleeps) >= OR.WAIT_SECONDS - 0.05
    assert 0.95 <= took <= 3.0, took

    # Rows 1 to 6 never sleep: a main-session payload and an unsound payload
    # answer with no sleep call at all.
    sleeps.clear()
    assert OR.judge({"cwd": "/x"}, str(fx.project), wait=0.5, sleep=lambda s: sleeps.append(s))[
        "state"
    ] == "main_session"
    ghost = dict(fx.step_payload(0))
    ghost["session_id"] = "../x"
    assert OR.judge(ghost, str(fx.project), wait=0.5, sleep=lambda s: sleeps.append(s))[
        "state"
    ] == "platform_unrecognised"
    assert sleeps == []


def test_refresh(tmp_path):
    """The refresh of O-VERDICT: a record more than an hour old has its time
    set at the judge's first read; a fresh one does not; a failing utime
    changes no state."""
    fx = session(tmp_path)
    OSession.record(fx, [launch(fx)])
    file = LN.path(fx.project, fx.session_id)
    old = time.time() - 7200
    os.utime(file, (old, old))
    assert OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)["state"] == "shipped"
    assert file.stat().st_mtime > old  # refreshed at the read

    fresh = time.time() - 60
    os.utime(file, (fresh, fresh))
    assert OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)["state"] == "shipped"
    assert abs(file.stat().st_mtime - fresh) < 30  # untouched

    # A failing utime changes no state: the verdict is the same.
    def boom(*args, **kwargs):
        raise OSError("read-only volume")

    patch = pytest.MonkeyPatch()
    patch.setattr(os, "utime", boom)
    try:
        v = OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)
    finally:
        patch.undo()
    assert v["state"] == "shipped"


def test_cost(tmp_path, monkeypatch):
    """Twenty runs in the session folder, the judgement twenty times: the
    median under 20 ms, with the wait spent (the record is there). The
    judgement reads one script from disk, the run's own copy (WR-origin-
    verdict-5): hashing every saved copy in the folder — twenty strangers of
    the shipped copy's size — would open those too, and the count below
    holds it to the one. Where the mode faults a read, the strangers stand at
    mode 0o000 while the judgement runs (the mode put back afterwards), so
    the guard holds however a read is spelled: any read of a stranger faults,
    the judgement answers ``unreadable``, and the ``shipped`` assertion fails
    — the state catches the break, not the recorded spell of the read. As
    root the mode faults nothing, so the strangers are left alone there and
    the count, the ``shipped`` state and the median stand unsealed."""
    import builtins

    fx = session(tmp_path, leg="E2")
    scripts = fx.folder / "workflows" / "scripts"
    bulky = fx.script_text("named-wf_32d23b5b-596.js")
    strangers = []
    for index in range(20):
        run = f"wf_other-{index:02d}"
        stranger = scripts / f"busy-{run}.js"
        stranger.write_text(bulky, encoding="utf-8")
        (fx.folder / "subagents" / "workflows" / run).mkdir(parents=True, exist_ok=True)
        strangers.append(stranger)
    sealed = not (hasattr(os, "geteuid") and os.geteuid() == 0)
    if sealed:
        for stranger in strangers:
            os.chmod(stranger, 0o000)
    try:
        digest, size = digests_of(fx, "named-wf_32d23b5b-596.js")
        OSession.record(fx, [{
            "v": 1, "ts": "t", "run": "wf_32d23b5b-596", "digest": digest, "bytes": size,
            "manifest": "read", "workflow": "named", "keys": [], "name": "", "resume": False,
        }])

        opened = []
        real_open = builtins.open

        def recording(file, *args, **kwargs):
            opened.append(os.fspath(file))
            return real_open(file, *args, **kwargs)

        monkeypatch.setattr(builtins, "open", recording)

        step = fx.steps[0]
        own_copy = str(fx.folder / "workflows" / "scripts" / "named-wf_32d23b5b-596.js")
        took = []
        for _ in range(20):
            opened.clear()
            started = time.monotonic()
            v = OR.judge(step, str(fx.project), wait=0.0)
            took.append(time.monotonic() - started)
            assert v["state"] == "shipped"
            read_scripts = [path for path in opened if path.endswith(".js")]
            assert read_scripts == [own_copy], read_scripts
        median_ms = statistics.median(took) * 1000
        assert median_ms < 20, f"median {median_ms:.2f} ms over twenty judgements"
    finally:
        if sealed:
            for stranger in strangers:
                os.chmod(stranger, 0o644)


def test_cleared(tmp_path):
    """D5: the began line answers session_cleared on the no-tie rows and on
    the no-entry rows; without the line those rows answer as the codes table
    says; a run launched after the clear is shipped."""
    fx = session(tmp_path)

    # No tie, record holds a began line: session_cleared.
    OSession.record(fx, [{"v": 1, "ts": "t", "session_id": fx.session_id, "began": "clear"}])
    stranger = dict(fx.step_payload(0))
    stranger["agent_id"] = "ghost"
    assert OR.judge(stranger, str(fx.project), wait=0.05)["state"] == "session_cleared"

    # No tie without the began line: platform_unrecognised.
    clear(fx)
    assert OR.judge(stranger, str(fx.project), wait=0.05)["state"] == "platform_unrecognised"

    # A tie, no entry, a began line: session_cleared (row 8).
    OSession.record(fx, [{"v": 1, "ts": "t", "session_id": fx.session_id, "began": "clear"}])
    assert OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)["state"] == "session_cleared"

    # A tie, no entry, an unread line: platform_unrecognised (row 7); with
    # neither line: no_launch_record (row 9).
    clear(fx)
    OSession.record(fx, [{"v": 1, "ts": "t", "session_id": fx.session_id, "unread": "both"}])
    assert OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)["state"] == "platform_unrecognised"
    clear(fx)
    assert OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)["state"] == "no_launch_record"

    # A run launched after the clear: its own entries, and shipped.
    OSession.record(fx, [launch(fx)])
    assert OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)["state"] == "shipped"


def test_tamper(tmp_path):
    """5.4: a copy overwritten, a forged later entry — each refused; the
    record rewritten whole, to the stated limit, is shipped. The verdict never
    takes the newest line."""
    fx = session(tmp_path)
    digest, size = digests_of(fx, f"named-{RUN}.js")
    copy = fx.folder / "workflows" / "scripts" / f"named-{RUN}.js"
    text = copy.read_text(encoding="utf-8")

    first = launch(fx)
    OSession.record(fx, [first])

    # A forged later entry that carries another digest: launch_conflict —
    # even when the saved copy matches the FORGED digest, the verdict never
    # takes the newest line (the break "take the last entry").
    copy_probe = fx.folder / "workflows" / "scripts" / f"named-{RUN}.js"
    hold = copy_probe.read_text(encoding="utf-8")
    copy_probe.write_text(hold + "x" * (len(hold) - 1), encoding="utf-8")
    import hashlib as _h
    forged_digest = _h.sha256((hold + "x" * (len(hold) - 1)).encode()).hexdigest()
    OSession.record(fx, [launch(fx, resume=True, digest=forged_digest,
                                bytes=len(hold) + (len(hold) - 1))])
    v = OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)
    assert v["state"] == "launch_conflict", (v,)
    copy_probe.write_text(hold, encoding="utf-8")

    # The record rewritten whole — one entry, the copy's own digest: shipped.
    clear(fx)
    OSession.record(fx, [first])
    assert OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)["state"] == "shipped"
    assert OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)["digest"] == digest

    # The copy overwritten: sources_differ, however many lines are there.
    copy.write_text(text + "\n// appended after the launch\n", encoding="utf-8")
    assert OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)["state"] == "sources_differ"
    copy.write_text(text, encoding="utf-8")
    assert OR.judge(fx.step_payload(0), str(fx.project), wait=0.05)["state"] == "shipped"

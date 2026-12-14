"""The round co-final-product-511: ORCH-1486 — the note a person types at a
wave's stuck decision reaches the story step the decision's packet names
(topics/human-stops.md; the ruling of 23:25 on 2026-12-07, way (i)).

Measured on the base b29288008 through the real ``vsdd survey``,
``vsdd checkpoint`` and ``vsdd decide`` (2026-12-13): in a wave world whose
stuck decision ``blocked.W-01`` names a story's step (its packet prints
``- the blocked step is tests (method failing-tests)``), a settled
``retry``'s note stood as the wave run's ``config.guidance`` and a settled
``direct``'s as ``config.revise.note`` — and the ``guidance`` of every unit
row answered ``''``: the wave script reads ``config.guidance`` nowhere and
types ``config.revise.note`` into the wave's review tasks alone, so the
person's note reached no task of the step the packet names. The fix hands
the note, once, to that story's unit ``guidance`` in
``state/story_unit.py::unit_decisions`` — beside the story's own where both
stand, the newer first, never beside a ``finding`` block of the story, and
never to a story the packet did not name — by the packet's own reader
(:func:`vsdd.state.surveys.packet._blocked_step`, called, never copied) and
the one ending rule :func:`vsdd.state.surveys.done.retry_guidance` holds.
No line of a workflow script moves.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

from tests.unit import story_progress, story_ready
from tests.unit import survey_build_project as sbp
from tests.unit.story_progress import CYCLE, STORY

SECOND = "S-9.02"
NOTE = "THE NOTE OF THE WAVE RETRY"
NOTE_OWN = "THE STORY'S OWN NEWER NOTE"
DIRECT = "THE PERSON'S WAVE DIRECT"
_LATER = "2040-01-01T00:00:00Z"

# The two effect lines of the wave's stuck packet, on the base and, where
# the packet names no story's step, of the second pass (ORCH-1486 (o3)) —
# held as words, each replacement no longer in bytes than its base line.
BASE_RETRY_LINE = ("runs the frame's next step once more with your note as "
                   "guidance and keeps every stage that is done")
BASE_DIRECT_LINE = ("runs the unit once more with your note in every task of "
                    "the run that follows")
STEP_RETRY_LINE = ("runs the frame's next step once more and keeps every "
                   "stage that is done; no task hears the note")
STEP_DIRECT_LINE = ("runs the unit once more; the note stands in the wave's "
                    "review tasks alone")

NO_RED = ["fewer than half of the non-exempt new tests are red (0 of 7)", "no red test"]

NEXT = Path(__file__).resolve().parents[2]
WAVE_SCENARIO_MJS = NEXT / "tests" / "workflows" / "wave_scenario.mjs"

# The one-driver script the sentence test runs: it hands the wave scenario
# harness's ``runWave`` the unit rows the real survey answered and counts,
# per call, how often the shipped script wrote the person's sentence into
# the prompt. Nothing of wave.js or of its test files is changed by it.
_DRIVER_MJS = """\
import fs from 'node:fs'
import { pathToFileURL } from 'node:url'

const [scenarioPath, unitsPath] = process.argv.slice(2)
const { runWave } = await import(pathToFileURL(scenarioPath).href)
const loaded = JSON.parse(fs.readFileSync(unitsPath, 'utf8'))
const scenario = { units: loaded.units }
if (loaded.config) scenario.config = loaded.config
const run = await runWave(scenario)
const calls = (run.calls || []).map((c) => ({
  label: c.label,
  agent_type: c.agentType,
  prompt: c.prompt || '',
}))
process.stdout.write(JSON.stringify({
  error: run.error ? String(run.error.message || run.error) : null,
  calls,
}) + '\\n')
"""


# --------------------------------------------------------------- the worlds ---


def _caller(root) -> dict:
    key = story_ready.write_caller(root)
    return {"HOME": str(Path(root).parent), "VSDD_CALLER": key}


def _survey(root) -> tuple[int, dict, str]:
    code, out, err = story_ready.run_vsdd(
        root, "survey", "wave", "--json", environ=_caller(root))
    data = json.loads(out) if out.strip() else {}
    return code, data, err


def _checkpoint(root, run: str) -> tuple[int, dict, str]:
    code, out, err = story_ready.run_vsdd(
        root, "checkpoint", "wave", "--run", run, "--json",
        # A run command: a fresh shipped marker per call (ORDER 1.2, rule 2).
        environ={"HOME": str(Path(root).parent),
                 "VSDD_CALLER": story_ready.write_caller(root)})
    data = json.loads(out) if out.strip() else {}
    return code, data, err


def _decide_person(root, *args: str) -> tuple[int, dict, str]:
    """The person's own terminal shape: no caller marker."""
    from tests.unit.test_fix_feature_dead_end import _person_cli

    return _person_cli(root, *args)


def _blocked_tests_step(root, run: str, story: str,
                        reason: str = "the story is already delivered") -> None:
    """The story's tests step stored blocked, kind conflict, behind a failed
    red entry — the cell the finding measured."""
    story_progress.step(
        root, run, "tests", status="blocked", method="failing-tests",
        story=story,
        gates=[story_progress.gate_entry("red", sbp.head_of(root),
                                         passed=False, failures=NO_RED)],
        blocked={"kind": "conflict", "reason": reason,
                 "question": "Close the story as already delivered?"},
        summary="tests blocked", agent_type="vsdd-factory:test-writer",
        head_sha=sbp.head_of(root))


def _wire_remote(root) -> None:
    """A bare origin beside the project and ``state.push`` on, laid as
    ``test_records_locks_push.py`` lays its own, with the round's
    pre-receive hook: it returns only when the clock's second is another
    than the one it began in — a bounded loop of /bin/date and /bin/sleep,
    exiting 0 — so every push ends in a later second than it began in and
    the opener's end stands behind its decision's opening, with no fixed
    wait and nothing that rests on the load."""
    from tests.unit._repo import set_keys

    bare = Path(root).parent / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "develop", str(bare)],
                   check=True, capture_output=True)
    subprocess.run(["git", "-C", str(root), "remote", "add", "origin", str(bare)],
                   check=True, capture_output=True)
    subprocess.run(["git", "-C", str(root), "push", "-q", "-u", "origin", "develop"],
                   check=True, capture_output=True)
    hook = bare / "hooks" / "pre-receive"
    hook.write_text(
        "#!/bin/sh\n"
        "# return only once the second has changed (bounded, no fixed wait)\n"
        "second=$(/bin/date +%S)\n"
        "n=0\n"
        "while [ \"$(/bin/date +%S)\" = \"$second\" ] && [ \"$n\" -lt 10 ]; do\n"
        "  /bin/sleep 1\n"
        "  n=$((n+1))\n"
        "done\n"
        "exit 0\n",
        encoding="utf-8")
    hook.chmod(0o755)
    set_keys(root, "state", push=True)


# The two tests of the flush held at the release lay their world by one
# helper (ORCH-2769): the holder leaves the hook before it takes the lock --
# it closes every descriptor it inherited above its three standard streams,
# puts its three standard streams on the null device and starts a session of
# its own -- so the push returns when the hook does, on every git. A holder
# that keeps what it inherits keeps a descriptor of the push itself: git's
# hook interface (2.56.1) leaves a duplicate of receive-pack's own standard
# error above the hook's three streams, and the product reads the push's
# standard error to its end, so the push waited for the holder's minute and
# the lock was free at the release. The hook therefore hands the holder one
# more descriptor of its own standard error (`9>&2`), so that the closing is
# the one thing between the push and the holder's minute on this worker's
# git as on the hosted legs. PUSH_RETURNS_WITHIN bounds the checkpoint's
# call in both tests: a push that waited for the holder returns at about the
# holder's minute and reads red by the sentence that says so, before the
# assertion on the exit. The proof of the helper is the hosted run of the
# next check branch: this worker's git cannot play what the hosted legs' does.
HOLDER_SECONDS = 60
PUSH_RETURNS_WITHIN = 30.0


def _a_holder_of_the_flush_lock_behind_the_remotes_hook(bare: Path,
                                                        lock_file: Path) -> Path:
    """The remote's pre-receive hook written again, for both tests of the
    flush held at the release: the hook starts one holder of the project's
    flush.lock (fcntl.flock) that leaves the hook first -- every inherited
    descriptor above its three standard streams closed, its three standard
    streams on the null device, a session of its own (os.setsid) -- and only
    then opens the lock file, takes the lock, writes `held` and keeps the
    lock until the file `let-go` stands (at most a minute), ending by
    itself; the hook returns when `held` stands and exits 0. Answers the
    marker both tests read behind the call."""
    held_marker = bare / "hooks" / "held"
    holder = bare / "hooks" / "holder.py"
    holder.write_text(
        "import fcntl, os, time\n"
        "for name in os.listdir('/dev/fd'):\n"
        "    fd = int(name)\n"
        "    if fd > 2:\n"
        "        try:\n"
        "            os.close(fd)\n"
        "        except OSError:\n"
        "            pass\n"
        "null = os.open('/dev/null', os.O_RDWR)\n"
        "os.dup2(null, 0)\n"
        "os.dup2(null, 1)\n"
        "os.dup2(null, 2)\n"
        "if null > 2:\n"
        "    os.close(null)\n"
        "os.setsid()\n"
        f"fd = os.open({str(lock_file)!r}, os.O_RDWR | os.O_CREAT)\n"
        "fcntl.flock(fd, fcntl.LOCK_EX)\n"
        f"open({str(held_marker)!r}, 'w').close()\n"
        "n = 0\n"
        f"while not os.path.exists({str(bare / 'hooks' / 'let-go')!r}) "
        f"and n < {HOLDER_SECONDS * 20}:\n"
        "    time.sleep(0.05)\n"
        "    n += 1\n", encoding="utf-8")
    hook = bare / "hooks" / "pre-receive"
    hook.write_text(
        "#!/bin/sh\n"
        f"'{sys.executable}' -I '{holder}' 9>&2 > /dev/null 2>&1 &\n"
        "n=0\n"
        f"while [ ! -f '{held_marker}' ] && [ \"$n\" -lt 100 ]; do\n"
        "  /bin/sleep 0.1\n"
        "  n=$((n+1))\n"
        "done\n"
        "exit 0\n", encoding="utf-8")
    hook.chmod(0o755)
    return held_marker


def _wave_base(tmp_path, name: str = "wave-world") -> Path:
    """The wave of two stories, planned and admitted, no run begun — the
    shell the two-run worlds run their real commands in."""
    root = sbp.make(tmp_path / name)
    from vsdd.state.commits import flush

    sbp.plan_waves(root, {"W-01": [STORY, SECOND]})
    story_ready._story_file(root, SECOND, cycle=CYCLE)
    flush(root, "a second story")
    for story in (STORY, SECOND):
        sbp.admit(root, story=story)
    return root


def _wave_runs_world(tmp_path, runs: tuple[str, str],
                     *, remote: bool = False,
                     name: str = "wave-runs-world") -> tuple[Path, str]:
    """Like :func:`_wave_world`, with each of the wave's two runs carrying
    the blocked tests step of the story ``runs[i]`` names — an empty name
    blocks no step, the ordinary stuck shape — each reason its own, so the
    decision's packet names the second run's step and prints its reason.
    Answers ``(root, second_run_id)``. With ``remote``, the bare origin and
    the hook of the round's remote world stand behind every command."""
    root = _wave_base(tmp_path, name)
    if remote:
        _wire_remote(root)
    run_ids = []
    for blocked_by in runs:
        code, data, err = _survey(root)
        assert code == 0, (code, data, err)
        if blocked_by:
            _blocked_tests_step(root, data["run_id"], blocked_by,
                                reason=f"the tests of {blocked_by} cannot run now")
        code, _closed, err = _checkpoint(root, data["run_id"])
        assert code == 0, (code, _closed, err)
        run_ids.append(data["run_id"])
    assert _wave_decision(root), _wave_decision(root)
    return root, run_ids[1]


def _held_clock(monkeypatch, moved_at: Path | None = None) -> list:
    """The stand-in of the store's clock ((N2)(C)): whole-second stamps the
    test holds and steps itself — every ``now`` answers the second the test
    last stepped to, at the store's one source (its ``datetime`` global,
    which ``store.now`` reads at every call) and at every module-level copy
    a loaded module keeps, found by the landed finder. The real commands
    lay every record and every stamp under it; the test types none.

    With ``moved_at``, the stand-in moves one second on from the moment
    that file stands: given the record of the wave's decision, which the
    checkpoint writes at its step decide behind the ``opened`` stamp, the
    opening falls in the held second and the run's release, behind closure,
    notify, flush and push, in the next — the order a push that crosses
    the second lays, here for certain. The stand-in reads whether the file
    stands and writes nothing."""
    import vsdd.state.store as store_module
    from datetime import datetime, timedelta, timezone
    from tests.unit.test_fix_stuck_packet_wall import _clock_copies

    held = [datetime.now(timezone.utc).replace(microsecond=0)]

    class HeldDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            second = held[0]
            if moved_at is not None and moved_at.exists():
                second = second + timedelta(seconds=1)
            if tz is None:
                return second.replace(tzinfo=None)
            return second.astimezone(tz)

    monkeypatch.setattr(store_module, "datetime", HeldDatetime)
    for (name, attribute), value in _clock_copies().items():
        if value is not store_module.now:
            monkeypatch.setattr(sys.modules[name], attribute, store_module.now)
    return held


def _wave_world(tmp_path, stories=(STORY, SECOND), *, second_step: bool = True) -> Path:
    """A wave of two stories whose second run stops at the wave's own stuck
    decision ``blocked.W-01``, its packet naming the first story's blocked
    step (the record sits in the run the wave's checkpoint closes)."""
    root = sbp.make(tmp_path / "wave-world")
    from vsdd.state.commits import flush

    sbp.plan_waves(root, {"W-01": list(stories)})
    for story in stories[1:]:
        story_ready._story_file(root, story, cycle=CYCLE)
        flush(root, "a second story")
    for story in stories:
        sbp.admit(root, story=story)
    code, data, err = _survey(root)
    assert code == 0, (code, data, err)
    _blocked_tests_step(root, data["run_id"], stories[0])
    code, _closed, err = _checkpoint(root, data["run_id"])
    assert code == 0, (code, _closed, err)
    code, data, err = _survey(root)
    assert code == 0, (code, data, err)
    if second_step:
        # The run the wave's checkpoint closes meets the same step again.
        _blocked_tests_step(root, data["run_id"], stories[0])
    code, _closed, err = _checkpoint(root, data["run_id"])
    assert code == 0, (code, _closed, err)
    # The wave's own stuck decision stands open here: the person decides,
    # and the next survey builds the unit rows.
    assert _wave_decision(root), _wave_decision(root)
    return root


def _wave_decision(root) -> str:
    from vsdd.state.decisions import decision_read

    try:
        decision_read(root, f"blocked.W-01@{CYCLE}")
    except Exception:
        return ""
    return "blocked.W-01"


def _unit_of(data: dict, story: str) -> dict:
    units = [u for u in (data.get("units") or []) if u.get("id") == story]
    assert units, data
    return units[0]


def _later_stage_entry(record: dict) -> None:
    stages = record.get("stages") or {}
    entry = stages.get("tests") or {}
    entry["at"] = _LATER  # the entry a later stage's close writes
    stages["tests"] = entry
    record["stages"] = stages


def _run_wave_scenario(tmp_path, units: list[dict], config: dict | None = None) -> dict:
    """The shipped wave script driven once by the scenario harness
    (tests/workflows/wave_scenario.mjs, read only) on the unit rows and the
    config the real survey answered. Answers the parsed run: ``error`` and
    the calls."""
    driver = tmp_path / "wave_sentence_driver.mjs"
    driver.write_text(_DRIVER_MJS, encoding="utf-8")
    units_file = tmp_path / "surveyed_units.json"
    units_file.write_text(json.dumps(
        {"units": units, "config": config or {}}), encoding="utf-8")
    done = subprocess.run(
        ["node", str(driver), str(WAVE_SCENARIO_MJS), str(units_file)],
        capture_output=True, text=True, timeout=120)
    assert done.returncode == 0, (done.returncode, done.stdout, done.stderr)
    return json.loads(done.stdout)


# ---------------------------------------------------------------- the tests ---


def test_the_note_of_a_wave_retry_reaches_the_named_story(tmp_path):
    """After the person's real `vsdd decide blocked.W-01 retry -- <note>`,
    the wave survey's row of the story whose step the packet names carries
    the note as the unit's guidance, and the row of the wave's other story
    carries none (the packet's reader named one story, not the wave)."""
    root = _wave_world(tmp_path)
    code, said, err = _decide_person(root, "decide", "blocked.W-01",
                                     "retry", "--", NOTE)
    assert code == 0, (code, said, err)
    code, data, err = _survey(root)
    assert code == 0, (code, data, err)
    assert _unit_of(data, STORY)["guidance"] == NOTE, data
    assert _unit_of(data, SECOND)["guidance"] == "", data


def test_the_note_of_a_wave_direct_reaches_the_named_story(tmp_path):
    """The same hand-over for the person's `direct`: the note rides as the
    unit's guidance of the story the packet names, and of no other row."""
    root = _wave_world(tmp_path)
    code, said, err = _decide_person(root, "decide", "blocked.W-01",
                                     "direct", "--", DIRECT)
    assert code == 0, (code, said, err)
    code, data, err = _survey(root)
    assert code == 0, (code, data, err)
    assert _unit_of(data, STORY)["guidance"] == DIRECT, data
    assert _unit_of(data, SECOND)["guidance"] == "", data


def test_a_second_survey_after_the_story_next_stage_drops_the_note(tmp_path):
    """Once per settled decision: a stage entry of the story's closure
    stamped after the settlement ends the wave's note (the reader's own
    rule), so the second survey carries it no more."""
    root = _wave_world(tmp_path)
    code, said, err = _decide_person(root, "decide", "blocked.W-01",
                                     "retry", "--", NOTE)
    assert code == 0, (code, said, err)
    code, data, err = _survey(root)
    assert code == 0, (code, data, err)
    assert _unit_of(data, STORY)["guidance"] == NOTE, data
    from vsdd.state.cycles import closure_update

    closure_update(root, CYCLE, "story", STORY, _later_stage_entry)
    code, data, err = _survey(root)
    assert code == 0, (code, data, err)
    assert _unit_of(data, STORY)["guidance"] == "", data


def test_the_wave_note_stands_beside_the_story_own_newer_first(tmp_path):
    """Beside the story's own note where both stand, the newer first: the
    story's own settled retry is the newer word, the wave's note rides
    under it."""
    root = _wave_world(tmp_path)
    code, said, err = _decide_person(root, "decide", "blocked.W-01",
                                     "retry", "--", NOTE)
    assert code == 0, (code, said, err)
    from vsdd.state.decisions import settle_decision

    settled = settle_decision(root, f"blocked.{STORY}", "retry", [], NOTE_OWN,
                              story_ready.SESSION, now=_LATER)
    assert settled.get("status") == "approved", settled
    code, data, err = _survey(root)
    assert code == 0, (code, data, err)
    assert _unit_of(data, STORY)["guidance"] == f"{NOTE_OWN}\n{NOTE}", data
    assert _unit_of(data, SECOND)["guidance"] == "", data


def test_a_wave_note_stands_beside_no_finding_block(tmp_path):
    """Never beside a `finding` block of the story: the script reads the
    pair (guidance, blocked.kind 'finding') as a person's direct, so the
    wave's note is silent while a finding decision blocks the story."""
    root = _wave_world(tmp_path)
    code, said, err = _decide_person(root, "decide", "blocked.W-01",
                                     "retry", "--", NOTE)
    assert code == 0, (code, said, err)
    from vsdd.state.cycles import closure_update
    from vsdd.state.decisions import decision_open

    decision_open(root, cycle=CYCLE, kind="finding", packet="# finding\n",
                  subject=STORY, reason="the review names one")
    closure_update(root, CYCLE, "story", STORY,
                   lambda record: record.update({"decision": f"finding.{STORY}"}))
    code, data, err = _survey(root)
    assert code == 0, (code, data, err)
    unit = _unit_of(data, STORY)
    assert unit["blocked"]["kind"] == "finding", unit
    assert unit["guidance"] == "", unit
    assert _unit_of(data, SECOND)["guidance"] == "", data


def test_the_stuck_packet_names_the_step_its_note_reaches(tmp_path):
    """The wave's stuck packet stands as the base had it — its retry line's
    measured sentence whole — and names the story's step that the fix now
    hears: the packet's own reader names it in the body, and the survey's
    unit row of that story carries the note (ORCH-1486)."""
    root = _wave_world(tmp_path)
    packet = (Path(root) / ".factory" / "cycles" / CYCLE / "decisions"
              / "blocked.W-01.md").read_text(encoding="utf-8")
    assert "- the blocked step is tests (method failing-tests)" in packet, packet
    assert ("  - runs the frame's next step once more with your note as "
            "guidance and keeps every stage that is done") in packet, packet
    code, said, err = _decide_person(root, "decide", "blocked.W-01",
                                     "retry", "--", NOTE)
    assert code == 0, (code, said, err)
    code, data, err = _survey(root)
    assert code == 0, (code, data, err)
    assert _unit_of(data, STORY)["guidance"] == NOTE, data
    assert _unit_of(data, SECOND)["guidance"] == "", data


def test_the_wave_task_of_the_named_story_holds_the_sentence(tmp_path):
    """The shipped wave script, driven by the scenario harness on the unit
    rows the real survey answered, holds 'Direction from the person: <note>.'
    in the named story's tasks and in no task of the wave's other story."""
    root = _wave_world(tmp_path)
    code, said, err = _decide_person(root, "decide", "blocked.W-01",
                                     "retry", "--", NOTE)
    assert code == 0, (code, said, err)
    code, data, err = _survey(root)
    assert code == 0, (code, data, err)
    assert _unit_of(data, STORY)["guidance"] == NOTE, data
    units = [{"id": u["id"], "guidance": u["guidance"]}
             for u in (data.get("units") or [])]
    answer = _run_wave_scenario(tmp_path, units)
    assert answer["error"] is None, answer
    needle = f"Direction from the person: {NOTE}."
    holders = [c for c in answer["calls"] if needle in c["prompt"]]
    assert holders, answer  # the named story's tasks hear the note
    for call in answer["calls"]:
        subject = ""
        if "Return step = " in call["prompt"]:
            head = call["prompt"].split("Return step = ", 1)[1]
            head = head.split(" unchanged.", 1)[0]
            try:
                subject = str(json.loads(head).get("subject", "") or "")
            except json.JSONDecodeError:
                subject = ""
        if subject and subject != STORY:
            assert needle not in call["prompt"], (subject, call["label"])


# ------------------------------------------- the second pass's own tests ---


def _packet_of(root) -> str:
    return (Path(root) / ".factory" / "cycles" / CYCLE / "decisions"
            / "blocked.W-01.md").read_text(encoding="utf-8")


def test_behind_the_remote_the_retry_note_reaches_the_story_whose_step_the_packet_names(tmp_path):
    """(T1) The confirmer's world behind the remote: run 1 blocks S-9.02's
    tests step, run 2 S-9.01's, the packet names run 2's step and prints
    S-9.01's reason. Behind a push whose pre-receive hook returns only when
    the second has changed, the opener's end stands behind the opening —
    read by its start, the note reaches S-9.01 and no other story; read by
    its end, an older run is read and the note reaches S-9.02, a story the
    packet did not name."""
    root, _run_two = _wave_runs_world(tmp_path, (SECOND, STORY), remote=True)
    packet = _packet_of(root)
    assert "- the blocked step is tests (method failing-tests)" in packet, packet
    assert "- the step's whole reason: the tests of S-9.01 cannot run now" \
        in packet, packet
    code, said, err = _decide_person(root, "decide", "blocked.W-01",
                                     "retry", "--", NOTE)
    assert code == 0, (code, said, err)
    code, data, err = _survey(root)
    assert code == 0, (code, data, err)
    assert _unit_of(data, STORY)["guidance"] == NOTE, data
    assert _unit_of(data, SECOND)["guidance"] == "", data


def test_behind_the_remote_the_direct_note_reaches_the_story_whose_step_the_packet_names(tmp_path):
    """(T2) The same world behind the remote for the person's `direct`."""
    root, _run_two = _wave_runs_world(tmp_path, (SECOND, STORY), remote=True)
    code, said, err = _decide_person(root, "decide", "blocked.W-01",
                                     "direct", "--", DIRECT)
    assert code == 0, (code, said, err)
    code, data, err = _survey(root)
    assert code == 0, (code, data, err)
    assert _unit_of(data, STORY)["guidance"] == DIRECT, data
    assert _unit_of(data, SECOND)["guidance"] == "", data


def test_behind_the_remote_a_packet_that_names_no_step_hands_no_row_the_note(tmp_path):
    """(T3) The ordinary stuck shape behind the remote: run 1 blocks
    S-9.01's tests step and run 2 none, so the packet names no step. Read
    by its start, the opener holds no blocked step and nobody is handed the
    note; read by its end, run 1 is read and S-9.01 carries a note for a
    step the packet did not name."""
    root, _run_two = _wave_runs_world(tmp_path, (STORY, ""), remote=True)
    packet = _packet_of(root)
    assert "the blocked step is" not in packet, packet
    code, said, err = _decide_person(root, "decide", "blocked.W-01",
                                     "retry", "--", NOTE)
    assert code == 0, (code, said, err)
    code, data, err = _survey(root)
    assert code == 0, (code, data, err)
    assert _unit_of(data, STORY)["guidance"] == "", data
    assert _unit_of(data, SECOND)["guidance"] == "", data


def test_the_wave_packet_that_names_no_step_promises_no_unheard_task(tmp_path):
    """(T4) Where the wave's stuck packet names no story's step, its two
    effect lines say what the code does: the frame's next step runs once
    more and no task hears the note; the note stands in the wave's review
    tasks alone. Each replacement is no longer in bytes than the base line
    it replaces, and no line promises guidance or every task any more."""
    root, _run_two = _wave_runs_world(tmp_path, (STORY, ""))
    assert len(STEP_RETRY_LINE.encode()) <= len(BASE_RETRY_LINE.encode())
    assert len(STEP_DIRECT_LINE.encode()) <= len(BASE_DIRECT_LINE.encode())
    packet = _packet_of(root)
    assert f"  - {STEP_RETRY_LINE}" in packet, packet
    assert f"  - {STEP_DIRECT_LINE}" in packet, packet
    assert "as guidance" not in packet, packet
    assert "in every task" not in packet, packet


def test_the_tasks_that_hear_the_note_where_no_step_is_named(tmp_path):
    """(T5) In the world that names no step the packet's promise holds: the
    wave script reads config.guidance nowhere and config.revise.note into
    the wave's review tasks alone — after `retry` no call of the shipped
    script holds the note, after `direct` the wave's review tasks do and no
    task of a story."""
    root, _run_two = _wave_runs_world(tmp_path, (STORY, ""),
                                      name="wave-retry-world")
    code, said, err = _decide_person(root, "decide", "blocked.W-01",
                                     "retry", "--", NOTE)
    assert code == 0, (code, said, err)
    code, data, err = _survey(root)
    assert code == 0, (code, data, err)
    units = [{"id": u["id"], "guidance": u["guidance"]}
             for u in (data.get("units") or [])]
    answer = _run_wave_scenario(tmp_path, units, data.get("config"))
    assert answer["error"] is None, answer
    assert answer["calls"], answer
    for call in answer["calls"]:  # no call holds the note, under any words
        assert NOTE not in call["prompt"], (call["label"], answer)

    root, _run_two = _wave_runs_world(tmp_path, (STORY, ""),
                                      name="wave-direct-world")
    code, said, err = _decide_person(root, "decide", "blocked.W-01",
                                     "direct", "--", DIRECT)
    assert code == 0, (code, said, err)
    code, data, err = _survey(root)
    assert code == 0, (code, data, err)
    units = [{"id": u["id"], "guidance": u["guidance"]}
             for u in (data.get("units") or [])]
    answer = _run_wave_scenario(tmp_path, units, data.get("config"))
    assert answer["error"] is None, answer
    # The wave script types the note into the wave's review tasks (the
    # adversary's context line), never with the story tasks' full stop.
    needle = f"Direction from the person: {DIRECT}"
    holders = [c for c in answer["calls"] if needle in c["prompt"]]
    assert holders, answer  # the wave's review tasks hear the note
    for call in holders:
        assert "review" in call["label"], call
    for call in answer["calls"]:
        subject = ""
        if "Return step = " in call["prompt"]:
            head = call["prompt"].split("Return step = ", 1)[1]
            head = head.split(" unchanged.", 1)[0]
            try:
                subject = str(json.loads(head).get("subject", "") or "")
            except json.JSONDecodeError:
                subject = ""
        if subject.startswith("S-"):
            assert needle not in call["prompt"], (subject, call["label"])


def test_the_packet_that_names_a_step_keeps_its_effect_lines(tmp_path):
    """(T6) Every byte kept where the decision names a story's step: the
    wave's stuck packet of the first pass's world holds the base's two
    lines whole. (That a decision of no wave is handed no keyword is held
    by the landed
    tests/unit/test_packet_sections_units.py::test_the_stuck_packet_cuts_the_ids_and_names_the_retry,
    on a frame's own stuck packet.)"""
    root, _run_two = _wave_runs_world(tmp_path, (STORY, STORY))
    packet = _packet_of(root)
    assert f"  - {BASE_RETRY_LINE}" in packet, packet
    assert f"  - {BASE_DIRECT_LINE}" in packet, packet


def test_equal_seconds_the_retry_run_in_the_second_of_the_opening(tmp_path, monkeypatch):
    """(T7, the guard of the equal seconds) The retry run begins and ends in
    the second of the opening. At the retry run's own survey only the opener
    can be the opener — the retry run is live — so S-9.01's row carries the
    note; at a later survey both runs can be and they name two stories, so
    nobody is handed the note, and never the story whose step the retry run
    blocked."""
    from datetime import timedelta

    root = _wave_base(tmp_path)
    code, data, err = _survey(root)  # run 1: S-9.02's step blocked
    assert code == 0, (code, data, err)
    _blocked_tests_step(root, data["run_id"], SECOND,
                        reason="the tests of S-9.02 cannot run now")
    code, _closed, err = _checkpoint(root, data["run_id"])
    assert code == 0, (code, _closed, err)
    code, data, err = _survey(root)  # run 2, begun a second of its own
    assert code == 0, (code, data, err)
    held = _held_clock(monkeypatch)  # everything from the opening on: one second
    held[0] += timedelta(seconds=2)  # clear of every stamp the real clock laid
    _blocked_tests_step(root, data["run_id"], STORY,
                        reason="the tests of S-9.01 cannot run now")
    code, _closed, err = _checkpoint(root, data["run_id"])
    assert code == 0, (code, _closed, err)
    code, said, err = _decide_person(root, "decide", "blocked.W-01",
                                     "retry", "--", NOTE)
    assert code == 0, (code, said, err)
    code, data, err = _survey(root)  # the retry run's own survey
    assert code == 0, (code, data, err)
    assert _unit_of(data, STORY)["guidance"] == NOTE, data
    assert _unit_of(data, SECOND)["guidance"] == "", data
    # The retry run's blocked step and its checkpoint in the held second of
    # the opening: the retry run begins and ends in it.
    _blocked_tests_step(root, data["run_id"], SECOND,
                        reason="the tests of S-9.02 cannot run now")
    code, _closed, err = _checkpoint(root, data["run_id"])
    assert code == 0, (code, _closed, err)
    code, data, err = _survey(root)  # a later survey: two runs can be the opener
    assert code == 0, (code, data, err)
    assert _unit_of(data, STORY)["guidance"] == "", data
    assert _unit_of(data, SECOND)["guidance"] == "", data


def test_equal_seconds_the_run_before_and_the_opener_begin_in_one_second(tmp_path, monkeypatch):
    """(T7) The run before and the opener begin in one second. The stamps
    order them by the frames' binds (the run before ends at or before the
    opener's start), the guard holds the opener alone, and the retry run's
    own survey hands S-9.01 the note and S-9.02 nothing — where the newest
    start alone decided, the runs' id suffix would."""
    from datetime import timedelta

    root = _wave_base(tmp_path)
    held = _held_clock(monkeypatch)
    code, data, err = _survey(root)  # the run before: begun in the held second
    assert code == 0, (code, data, err)
    _blocked_tests_step(root, data["run_id"], SECOND,
                        reason="the tests of S-9.02 cannot run now")
    code, _closed, err = _checkpoint(root, data["run_id"])
    assert code == 0, (code, _closed, err)
    code, data, err = _survey(root)  # the opener: begun in the same second
    assert code == 0, (code, data, err)
    held[0] += timedelta(seconds=1)
    _blocked_tests_step(root, data["run_id"], STORY,
                        reason="the tests of S-9.01 cannot run now")
    code, _closed, err = _checkpoint(root, data["run_id"])
    assert code == 0, (code, _closed, err)
    held[0] += timedelta(seconds=1)
    code, said, err = _decide_person(root, "decide", "blocked.W-01",
                                     "retry", "--", NOTE)
    assert code == 0, (code, said, err)
    held[0] += timedelta(seconds=1)
    code, data, err = _survey(root)  # the retry run's own survey
    assert code == 0, (code, data, err)
    assert _unit_of(data, STORY)["guidance"] == NOTE, data
    assert _unit_of(data, SECOND)["guidance"] == "", data
    held[0] += timedelta(seconds=1)
    _blocked_tests_step(root, data["run_id"], SECOND,
                        reason="the tests of S-9.02 cannot run now")
    code, _closed, err = _checkpoint(root, data["run_id"])
    assert code == 0, (code, _closed, err)
    held[0] += timedelta(seconds=1)
    code, data, err = _survey(root)  # a later survey: the opener still alone
    assert code == 0, (code, data, err)
    assert _unit_of(data, STORY)["guidance"] == NOTE, data
    assert _unit_of(data, SECOND)["guidance"] == "", data


def test_equal_seconds_every_command_in_its_own_second(tmp_path, monkeypatch):
    """(T7) Every command in its own second: the stamps tell the opener, the
    note reaches S-9.01 at the retry run's own survey and again at a later
    one, and S-9.02's row carries nothing throughout."""
    from datetime import timedelta

    root = _wave_base(tmp_path)
    held = _held_clock(monkeypatch)
    code, data, err = _survey(root)
    assert code == 0, (code, data, err)
    for _n in range(8):
        held[0] += timedelta(seconds=1)
        if _n == 0:
            _blocked_tests_step(root, data["run_id"], SECOND,
                                reason="the tests of S-9.02 cannot run now")
        elif _n == 1:
            code, _closed, err = _checkpoint(root, data["run_id"])
            assert code == 0, (code, _closed, err)
        elif _n == 2:
            code, data, err = _survey(root)
            assert code == 0, (code, data, err)
        elif _n == 3:
            _blocked_tests_step(root, data["run_id"], STORY,
                                reason="the tests of S-9.01 cannot run now")
        elif _n == 4:
            code, _closed, err = _checkpoint(root, data["run_id"])
            assert code == 0, (code, _closed, err)
        elif _n == 5:
            code, said, err = _decide_person(root, "decide", "blocked.W-01",
                                             "retry", "--", NOTE)
            assert code == 0, (code, said, err)
        elif _n == 6:
            code, data, err = _survey(root)  # the retry run's own survey
            assert code == 0, (code, data, err)
            assert _unit_of(data, STORY)["guidance"] == NOTE, data
            assert _unit_of(data, SECOND)["guidance"] == "", data
            _blocked_tests_step(root, data["run_id"], SECOND,
                                reason="the tests of S-9.02 cannot run now")
        else:
            code, _closed, err = _checkpoint(root, data["run_id"])
            assert code == 0, (code, _closed, err)
    held[0] += timedelta(seconds=1)
    code, data, err = _survey(root)  # a later survey
    assert code == 0, (code, data, err)
    assert _unit_of(data, STORY)["guidance"] == NOTE, data
    assert _unit_of(data, SECOND)["guidance"] == "", data


def test_equal_seconds_the_run_before_ends_in_the_second_of_the_opening(tmp_path, monkeypatch):
    """(T7, the guard's settled clause; co-final-product-511-r2-C1-1) The
    order a push lays behind the opening, for certain: the run before ends,
    the opener begins and the decision opens in one second, and the opener
    ends in a later second. The run before was live at the opening too, but
    the opener began before the settlement, so by the guard's settled
    clause the run before is no candidate and the opener alone is: the
    retry run's own survey hands S-9.01 the note and S-9.02 nothing.
    Without that clause both runs can be the opener, they name two
    stories, and S-9.01 is handed nothing where the stamps tell the
    opener."""
    from datetime import timedelta
    from vsdd.state.decisions import decision_read
    from vsdd.state.runs import runs_list

    root = _wave_base(tmp_path)
    decision = (Path(root) / ".factory" / "cycles" / CYCLE / "decisions"
                / "blocked.W-01.json")
    held = _held_clock(monkeypatch, moved_at=decision)
    code, data, err = _survey(root)  # the run before begins, a second of its own
    assert code == 0, (code, data, err)
    run_one = data["run_id"]
    held[0] += timedelta(seconds=1)  # its end, the opener's start, the opening
    _blocked_tests_step(root, run_one, SECOND,
                        reason="the tests of S-9.02 cannot run now")
    code, _closed, err = _checkpoint(root, run_one)
    assert code == 0, (code, _closed, err)
    code, data, err = _survey(root)  # the opener
    assert code == 0, (code, data, err)
    run_two = data["run_id"]
    _blocked_tests_step(root, run_two, STORY,
                        reason="the tests of S-9.01 cannot run now")
    assert not decision.exists(), decision
    code, _closed, err = _checkpoint(root, run_two)  # opens, then ends a second on
    assert code == 0, (code, _closed, err)
    assert _wave_decision(root), _wave_decision(root)
    stamps = {str(record.get("id", "")): (str(record.get("start", "") or ""),
                                          str(record.get("ended", "") or ""))
              for record in runs_list(root, workflow="wave")}
    opened = str(decision_read(root, f"blocked.W-01@{CYCLE}").get("opened", "") or "")
    assert stamps[run_one][0] < stamps[run_one][1] == opened, (stamps, opened)
    assert stamps[run_two][0] == opened < stamps[run_two][1], (stamps, opened)
    held[0] += timedelta(seconds=1)
    code, said, err = _decide_person(root, "decide", "blocked.W-01",
                                     "retry", "--", NOTE)
    assert code == 0, (code, said, err)
    held[0] += timedelta(seconds=1)
    code, data, err = _survey(root)  # the retry run's own survey
    assert code == 0, (code, data, err)
    assert _unit_of(data, STORY)["guidance"] == NOTE, data
    assert _unit_of(data, SECOND)["guidance"] == "", data


def test_behind_a_flush_held_at_the_release_no_row_carries_the_note(tmp_path, monkeypatch):
    """(ORCH-2665, the look's world) The opener's lock release fails behind
    a flush held on the store: the checkpoint answers LOUD, the decision
    stands open on a packet that names no step, and the opener stays live
    with no end stamp and its lock entry, while the run before it ended in
    that very second. Behind the person's retry and the same session's wave
    survey, which stands in the opener's run again, no row carries the
    note: the live opener holds no blocked step, so it names no story, and
    the run before it must not be read as the opener. On `since` the row of
    S-9.01 carries the note of a decision whose packet names no step, and
    this test is red by its assertion on that row."""
    from datetime import timedelta
    from vsdd.state.decisions import decision_read, decision_status
    from vsdd.state.locks import lock_entries
    from vsdd.state.runs import run_read, runs_list
    from vsdd.state.steps import run_has_steps

    root = _wave_base(tmp_path)
    _wire_remote(root)
    held = _held_clock(monkeypatch)
    code, data, err = _survey(root)  # the first run, a second of its own
    assert code == 0, (code, data, err)
    run_one = data["run_id"]
    held[0] += timedelta(seconds=1)  # run one's end, the opener's start, the opening
    _blocked_tests_step(root, run_one, STORY,
                        reason="the tests of S-9.01 cannot run now")
    code, _closed, err = _checkpoint(root, run_one)
    assert code == 0, (code, _closed, err)
    code, data, err = _survey(root)  # the opener, begun in that same second
    assert code == 0, (code, data, err)
    run_two = data["run_id"]
    # The remote's pre-receive hook written again, by the one helper both
    # tests of the flush held at the release use: the holder leaves the hook
    # before it takes the lock (ORCH-2769).
    bare = Path(root).parent / "remote.git"
    held_marker = _a_holder_of_the_flush_lock_behind_the_remotes_hook(
        bare, Path(root) / ".factory" / "local" / "flush.lock")
    try:
        began = time.monotonic()
        code, answer, err = _checkpoint(root, run_two)  # opens, then misses the release
        took = time.monotonic() - began
        assert took < PUSH_RETURNS_WITHIN, (
            f"the push waited for the holder: the checkpoint's call took "
            f"{took:.1f}s, over the {PUSH_RETURNS_WITHIN:.0f}s bound, while "
            f"the holder holds the lock at most {HOLDER_SECONDS}s")
        assert code == 1, (code, answer, err)
        assert answer.get("status") == "blocked", (answer, err)
        assert "LOUD: the lock release could not end the run" \
            in str(answer.get("error", "") or ""), (answer, err)
    finally:
        (bare / "hooks" / "let-go").write_text("", encoding="utf-8")
    assert held_marker.is_file(), "the holder never held the project's flush.lock"
    opened = str(decision_read(root, f"blocked.W-01@{CYCLE}").get("opened", "") or "")
    assert opened, "the wave's decision carries no opened stamp"
    assert decision_status(root, f"blocked.W-01@{CYCLE}") == "open"
    packet = _packet_of(root)
    assert "- the W-01 unit is at 2 runs without progress" in packet, packet
    assert not [line for line in packet.splitlines()
                if line.startswith("- the blocked step is")], packet
    opener = run_read(root, run_two)
    assert opener is not None and str(opener.get("ended", "") or "") == "", opener
    assert not run_has_steps(root, run_two)
    entries = lock_entries(root)
    assert [entry["run"] for entry in entries] == [run_two], entries
    assert str(run_read(root, run_one).get("ended", "") or "") == opened, (run_one, opened)
    from vsdd.state.store import locked

    with locked(root, "flush.lock", wait=20.0):  # the holder has let go
        pass
    held[0] += timedelta(seconds=1)  # the settlement, in the next second
    code, said, err = _decide_person(root, "decide", "blocked.W-01", "retry", "--", NOTE)
    assert code == 0, (code, said, err)
    held[0] += timedelta(seconds=1)  # the survey, in the one after
    code, data, err = _survey(root)
    assert code == 0, (code, data, err)
    assert data.get("run_id", "") == run_two, data  # the opener's run again
    wave_runs = runs_list(root, workflow="wave")
    assert len(wave_runs) == 2, wave_runs
    assert str(run_read(root, run_two).get("ended", "") or "") == "", run_two
    assert _unit_of(data, STORY)["guidance"] == "", data
    assert _unit_of(data, SECOND)["guidance"] == "", data


# ------------------------------------------ the fourth pass's own tests ---
# ORCH-2731: the hand-over's reader reads the decision's own page — the file
# the opening wrote beside the decision's record — and no file's time. The
# cells are the measure's, laid by the product's own commands: every world
# held first (the page's two lines, or that it prints none; which record
# file was written again), then the answer.

_R1 = "REASON-OF-S-9.01"
_R2 = "REASON-OF-S-9.02"
_RUN_ONE_REASON = "REASON-OF-S-9.01-IN-RUN-1"


def _record_file(root, run: str, story: str, name: str = "tests") -> Path:
    """The opener's step record file of one story, as the store lays it."""
    from vsdd.state.steps import steps_dir

    return steps_dir(root, run) / "story" / story / f"{name}.1.json"


def _written_again(path: Path) -> None:
    """Act (A) of the fourth pass's ruling: the record file written again
    with its own unchanged bytes — the one act on a stored record that
    stands for whatever moves a file's time."""
    import time

    time.sleep(0.05)
    path.write_bytes(path.read_bytes())


def _r4_opener_world(tmp_path, monkeypatch, name: str, lay):
    """The measure's two-run wave world: run 1 blocks S-9.01's tests step
    and is closed by its real checkpoint; the opener's step records are
    laid by ``lay`` (root, run) -> its record files by story; the opener's
    real checkpoint opens the wave's decision. Answers ``(root, held,
    run_two, files)``. Every command stands in a second of its own under
    the held clock; no record, lock, decision, page or stamp is typed."""
    from datetime import timedelta

    root = _wave_base(tmp_path, name)
    held = _held_clock(monkeypatch)
    code, data, err = _survey(root)
    assert code == 0, (code, data, err)
    run_one = data["run_id"]
    _blocked_tests_step(root, run_one, STORY, reason=_RUN_ONE_REASON)
    held[0] += timedelta(seconds=1)
    code, _closed, err = _checkpoint(root, run_one)
    assert code == 0, (code, _closed, err)
    held[0] += timedelta(seconds=1)
    code, data, err = _survey(root)
    assert code == 0, (code, data, err)
    run_two = data["run_id"]
    files = lay(root, run_two)
    held[0] += timedelta(seconds=1)
    code, _closed, err = _checkpoint(root, run_two)
    assert code == 0, (code, _closed, err)
    assert _wave_decision(root), _wave_decision(root)
    return root, held, run_two, files


def test_a_two_stories_one_step_name_the_other_storys_file_written_again(tmp_path, monkeypatch):
    """(P3)(a), the played cell: two stories blocked at one step's name, the
    page names S-9.02's step — ``- the blocked step is tests (method
    failing-tests)`` with S-9.02's reason — and after the opening S-9.01's
    record file of the opener is written again with its own unchanged
    bytes. S-9.02's tasks hear the note and S-9.01's row stays empty; on
    `since` the hand-over picked the newest record by its file's time, so
    S-9.01 held the note the page did not name and this test is red on
    `since` by its assertion on S-9.01's row."""
    import time
    from datetime import timedelta

    def lay(root, run_two):
        _blocked_tests_step(root, run_two, STORY, reason=_R1)
        time.sleep(0.05)
        _blocked_tests_step(root, run_two, SECOND, reason=_R2)
        return {STORY: _record_file(root, run_two, STORY),
                SECOND: _record_file(root, run_two, SECOND)}

    root, held, run_two, files = _r4_opener_world(tmp_path, monkeypatch, "wave-r4-a", lay)
    page = _packet_of(root)
    assert "- the blocked step is tests (method failing-tests)" in page, page
    assert f"- the step's whole reason: {_R2}" in page, page
    _written_again(files[STORY])  # S-9.01's file, its bytes unchanged
    held[0] += timedelta(seconds=1)
    code, said, err = _decide_person(root, "decide", "blocked.W-01", "retry", "--", NOTE)
    assert code == 0, (code, said, err)
    held[0] += timedelta(seconds=1)
    code, data, err = _survey(root)
    assert code == 0, (code, data, err)
    assert _unit_of(data, STORY)["guidance"] == "", data  # red on `since`
    assert _unit_of(data, SECOND)["guidance"] == NOTE, data


def test_b_two_step_names_the_named_storys_own_file_written_again(tmp_path, monkeypatch):
    """(P3)(b), the played cell: two step names, the page names S-9.01's
    tests step and S-9.01's own record file is written again after the
    opening with its own unchanged bytes. S-9.01's tasks hear the note and
    S-9.02's row stays empty; on `since` the newest file moved the pick to
    S-9.02's implement step, so this test is red on `since` by its
    assertions on both rows."""
    import time
    from datetime import timedelta

    def lay(root, run_two):
        _blocked_tests_step(root, run_two, STORY, reason=_R1)
        time.sleep(0.05)
        story_progress.step(
            root, run_two, "implement", status="blocked", method="implement",
            story=SECOND,
            blocked={"kind": "conflict", "reason": _R2,
                     "question": "Close the story as already delivered?"},
            summary="implement blocked", agent_type="vsdd-factory:implementer",
            head_sha=sbp.head_of(root))
        return {STORY: _record_file(root, run_two, STORY),
                SECOND: _record_file(root, run_two, SECOND, "implement")}

    root, held, run_two, files = _r4_opener_world(tmp_path, monkeypatch, "wave-r4-b", lay)
    page = _packet_of(root)
    assert "- the blocked step is tests (method failing-tests)" in page, page
    assert f"- the step's whole reason: {_R1}" in page, page
    _written_again(files[STORY])  # the named story's own file, bytes unchanged
    held[0] += timedelta(seconds=1)
    code, said, err = _decide_person(root, "decide", "blocked.W-01", "retry", "--", NOTE)
    assert code == 0, (code, said, err)
    held[0] += timedelta(seconds=1)
    code, data, err = _survey(root)
    assert code == 0, (code, data, err)
    assert _unit_of(data, SECOND)["guidance"] == "", data    # red on `since`
    assert _unit_of(data, STORY)["guidance"] == NOTE, data   # red on `since`


def test_c_page_names_no_step_beside_a_failed_record_the_blocked_file_written_again(tmp_path, monkeypatch):
    """(P3)(c), the played cell: one blocked story beside another story's
    failed record of the step's name, so the page names no step and says
    that no task hears the note, and the blocked story's record file is
    written again after the opening. No row carries the note; on `since`
    the newest file moved the pick to the blocked record and S-9.01 held
    the note the page did not name, so this test is red on `since` by its
    assertion on S-9.01's row."""
    import time
    from datetime import timedelta

    def lay(root, run_two):
        _blocked_tests_step(root, run_two, STORY, reason=_R1)
        time.sleep(0.05)
        story_progress.step(
            root, run_two, "tests", status="failed", method="failing-tests",
            story=SECOND,
            gates=[story_progress.gate_entry("red", sbp.head_of(root),
                                             passed=False, failures=NO_RED)],
            summary="tests failed", agent_type="vsdd-factory:test-writer",
            head_sha=sbp.head_of(root))
        return {STORY: _record_file(root, run_two, STORY),
                SECOND: _record_file(root, run_two, SECOND)}

    root, held, run_two, files = _r4_opener_world(tmp_path, monkeypatch, "wave-r4-c", lay)
    page = _packet_of(root)
    assert "the blocked step is" not in page, page
    assert "no task hears the note" in page, page
    _written_again(files[STORY])  # the blocked story's file, bytes unchanged
    held[0] += timedelta(seconds=1)
    code, said, err = _decide_person(root, "decide", "blocked.W-01", "retry", "--", NOTE)
    assert code == 0, (code, said, err)
    held[0] += timedelta(seconds=1)
    code, data, err = _survey(root)
    assert code == 0, (code, data, err)
    assert _unit_of(data, STORY)["guidance"] == "", data   # red on `since`
    assert _unit_of(data, SECOND)["guidance"] == "", data


def test_d_page_names_the_waves_own_step_a_failed_record_written_again(tmp_path, monkeypatch):
    """(P3)(d), the played cell: no blocked story, the wave's own review
    step blocked and named by the page — ``- the blocked step is review
    (method fix-findings)`` with the wave's own reason — and after the
    opening S-9.01's failed review record of the same name is written again
    with its own unchanged bytes. No story's task hears the note; on
    `since` the newest file moved the pick to S-9.01's failed record, so
    this test is red on `since` by its assertion on S-9.01's row."""
    import time
    from datetime import timedelta

    def lay(root, run_two):
        from vsdd.state.steps import store_step

        story_progress.step(
            root, run_two, "review", status="failed", method="fix-findings",
            story=STORY, summary="review failed",
            agent_type="vsdd-factory:adversary", head_sha=sbp.head_of(root))
        time.sleep(0.05)
        store_step(root, {
            "step": {"run": run_two, "workflow": "wave", "name": "review",
                     "subject": "W-01", "attempt": 1, "method": "fix-findings"},
            "status": "blocked", "summary": "the wave's review blocked",
            "head": sbp.head_of(root), "data": {},
            "blocked": {"kind": "environment",
                        "reason": "REASON-OF-THE-WAVES-OWN-STEP",
                        "question": "Is the tool installed?"},
        }, "vsdd-factory:adversary", sbp.head_of(root))
        return {STORY: _record_file(root, run_two, STORY, "review")}

    root, held, run_two, files = _r4_opener_world(tmp_path, monkeypatch, "wave-r4-d", lay)
    page = _packet_of(root)
    assert "- the blocked step is review (method fix-findings)" in page, page
    assert "- the step's whole reason: REASON-OF-THE-WAVES-OWN-STEP" in page, page
    _written_again(files[STORY])  # the failed record's file, bytes unchanged
    held[0] += timedelta(seconds=1)
    code, said, err = _decide_person(root, "decide", "blocked.W-01", "retry", "--", NOTE)
    assert code == 0, (code, said, err)
    held[0] += timedelta(seconds=1)
    code, data, err = _survey(root)
    assert code == 0, (code, data, err)
    assert _unit_of(data, STORY)["guidance"] == "", data   # red on `since`
    assert _unit_of(data, SECOND)["guidance"] == "", data


def test_e_behind_a_held_flush_in_the_openers_own_second_nobody_holds_the_note(tmp_path, monkeypatch):
    """(P3)(e), the order of ORCH-2684 in the world (L): the opener's lock
    release fails behind a flush held on the store, and the held clock is
    NOT stepped behind the opener's checkpoint — the opener's begin, the
    opening and the settlement stand in ONE second, and the run before,
    whose records name S-9.01, is the only ended run the whole-second
    stamps allow. The page names no step, so no record of any run fits it
    and no row carries the note; on `since` the hand-over asked the
    packet's picker again and S-9.01 held the note of a decision whose page
    names no story's step, so this test is red on `since` by its assertion
    on S-9.01's row."""
    from datetime import timedelta
    from vsdd.state.decisions import decision_read
    from vsdd.state.locks import lock_entries
    from vsdd.state.runs import run_read, runs_list
    from vsdd.state.steps import run_has_steps

    root = _wave_base(tmp_path, "wave-r4-tie")
    _wire_remote(root)
    held = _held_clock(monkeypatch)
    code, data, err = _survey(root)  # the run before, a second of its own
    assert code == 0, (code, data, err)
    run_one = data["run_id"]
    held[0] += timedelta(seconds=1)  # its end, the opener's start, the opening
    _blocked_tests_step(root, run_one, STORY, reason=_RUN_ONE_REASON)
    code, _closed, err = _checkpoint(root, run_one)
    assert code == 0, (code, _closed, err)
    code, data, err = _survey(root)  # the opener, begun in that same second
    assert code == 0, (code, data, err)
    run_two = data["run_id"]
    # The remote's pre-receive hook written again, by the one helper both
    # tests of the flush held at the release use: the holder leaves the hook
    # before it takes the lock (ORCH-2769).
    bare = Path(root).parent / "remote.git"
    held_marker = _a_holder_of_the_flush_lock_behind_the_remotes_hook(
        bare, Path(root) / ".factory" / "local" / "flush.lock")
    try:
        began = time.monotonic()
        code, answer, err = _checkpoint(root, run_two)  # opens, misses release
        took = time.monotonic() - began
        assert took < PUSH_RETURNS_WITHIN, (
            f"the push waited for the holder: the checkpoint's call took "
            f"{took:.1f}s, over the {PUSH_RETURNS_WITHIN:.0f}s bound, while "
            f"the holder holds the lock at most {HOLDER_SECONDS}s")
        assert code == 1, (code, answer, err)
        assert answer.get("status") == "blocked", (answer, err)
        assert "LOUD: the lock release could not end the run" \
            in str(answer.get("error", "") or ""), (answer, err)
    finally:
        (bare / "hooks" / "let-go").write_text("", encoding="utf-8")
    assert held_marker.is_file(), "the holder never held the project's flush.lock"
    opened = str(decision_read(root, f"blocked.W-01@{CYCLE}").get("opened", "") or "")
    assert opened, "the wave's decision carries no opened stamp"
    packet = _packet_of(root)
    assert "- the W-01 unit is at 2 runs without progress" in packet, packet
    assert not [line for line in packet.splitlines()
                if line.startswith("- the blocked step is")], packet
    opener = run_read(root, run_two)
    assert opener is not None and str(opener.get("ended", "") or "") == "", opener
    assert not run_has_steps(root, run_two)
    assert [entry["run"] for entry in lock_entries(root)] == [run_two], lock_entries(root)
    assert str(run_read(root, run_one).get("ended", "") or "") == opened, (run_one, opened)
    from vsdd.state.store import locked

    with locked(root, "flush.lock", wait=20.0):  # the holder has let go
        pass
    # the settlement and the survey in the opener's own second: no stepping
    code, said, err = _decide_person(root, "decide", "blocked.W-01", "retry", "--", NOTE)
    assert code == 0, (code, said, err)
    code, data, err = _survey(root)
    assert code == 0, (code, data, err)
    assert len(runs_list(root, workflow="wave")) == 2, runs_list(root, workflow="wave")
    assert str(run_read(root, run_two).get("ended", "") or "") == "", run_two
    assert _unit_of(data, STORY)["guidance"] == "", data   # red on `since`
    assert _unit_of(data, SECOND)["guidance"] == "", data


def test_f_two_alike_records_hand_nobody(tmp_path, monkeypatch):
    """(P3)(f), the newly withheld case: two blocked stories alike in step,
    method and reason — one step's name, the page names S-9.02's record,
    both reasons the same words — and S-9.01's record file written again
    after the opening. Both records fit the page, so records of more than
    one subject fit it and NOBODY is handed the note; on `since` the newest
    file's story held it, so this test is red on `since` by its assertion
    on S-9.01's row."""
    import time
    from datetime import timedelta

    def lay(root, run_two):
        _blocked_tests_step(root, run_two, STORY, reason="THE-SAME-WORDS")
        time.sleep(0.05)
        _blocked_tests_step(root, run_two, SECOND, reason="THE-SAME-WORDS")
        return {STORY: _record_file(root, run_two, STORY),
                SECOND: _record_file(root, run_two, SECOND)}

    root, held, run_two, files = _r4_opener_world(tmp_path, monkeypatch, "wave-r4-alike", lay)
    page = _packet_of(root)
    assert "- the blocked step is tests (method failing-tests)" in page, page
    assert "- the step's whole reason: THE-SAME-WORDS" in page, page
    _written_again(files[STORY])  # S-9.01's file, its bytes unchanged
    held[0] += timedelta(seconds=1)
    code, said, err = _decide_person(root, "decide", "blocked.W-01", "retry", "--", NOTE)
    assert code == 0, (code, said, err)
    held[0] += timedelta(seconds=1)
    code, data, err = _survey(root)
    assert code == 0, (code, data, err)
    assert _unit_of(data, STORY)["guidance"] == "", data   # red on `since`
    assert _unit_of(data, SECOND)["guidance"] == "", data


def test_f_the_pages_writer_under_a_lowered_budget_hands_nobody(tmp_path, monkeypatch):
    """(P3)(f), the newly withheld case the page's own writer lays: for the
    opener's checkpoint alone the page budget of
    state/surveys/packet.py::_BUDGET stands at 0, the writer cuts the step
    line and the reason line out for length and names the cut — a world no
    command lays, for the store refuses a reason over 600 characters and
    the page cuts at 600. The page prints neither line and still says that
    a retry runs with the note as guidance, and NOBODY is handed the note;
    on `since` S-9.02 held it, so this test is red on `since` by its
    assertion on S-9.02's row."""
    import sys
    import vsdd.state.surveys.packet as packet_module
    from datetime import timedelta

    def lay(root, run_two):
        _blocked_tests_step(root, run_two, STORY, reason=_R1)
        import time

        time.sleep(0.05)
        _blocked_tests_step(root, run_two, SECOND, reason=_R2)
        return {STORY: _record_file(root, run_two, STORY),
                SECOND: _record_file(root, run_two, SECOND)}

    # the page's own writer under a lowered budget, for the opener's
    # checkpoint alone: the second checkpoint call this test's world makes
    real_checkpoint, calls, kept = _checkpoint, [], packet_module._BUDGET

    def checkpoint(root_, run):
        calls.append(run)
        if len(calls) == 2:  # the opener's checkpoint alone
            monkeypatch.setattr(packet_module, "_BUDGET", 0)
        try:
            return real_checkpoint(root_, run)
        finally:
            monkeypatch.setattr(packet_module, "_BUDGET", kept)

    monkeypatch.setattr(sys.modules[__name__], "_checkpoint", checkpoint)
    root, held, run_two, files = _r4_opener_world(
        tmp_path, monkeypatch, "wave-r4-budget", lay)
    page = _packet_of(root)
    assert "- the blocked step is" not in page, page
    assert "- the step's whole reason:" not in page, page
    assert "(and " in page, page  # the cut named
    assert ("  - runs the frame's next step once more with your note as "
            "guidance and keeps every stage that is done") in page, page
    held[0] += timedelta(seconds=1)
    code, said, err = _decide_person(root, "decide", "blocked.W-01", "retry", "--", NOTE)
    assert code == 0, (code, said, err)
    held[0] += timedelta(seconds=1)
    code, data, err = _survey(root)
    assert code == 0, (code, data, err)
    assert _unit_of(data, STORY)["guidance"] == "", data
    assert _unit_of(data, SECOND)["guidance"] == "", data  # red on `since`


def test_g_the_reader_holds_the_pages_own_wording(tmp_path, monkeypatch):
    """(P3)(g), the test that ties the reader to the page's wording: in four
    worlds the commands lay, the named story holds the note where its
    reason fills the store's 600 characters, where its reason has two
    lines, where the other story's reason is the first line of its own, and
    where its record carries no reason and the page prints the stuck rule's
    sentence. The rows of this test break the PAGE and not the reader — the
    words of the step line and of the reason line in
    state/surveys/packet.py::_blocked_lines and the stuck rule's sentence
    in state/surveys/outcome.py::assess."""
    import time
    from datetime import timedelta

    long_reason = " ".join(f"word{n:03d}" for n in range(139))[:600]
    two_lines = "THE FIRST LINE OF THE REASON\nTHE SECOND LINE OF THE REASON"
    first_line = "THE FIRST LINE OF THE REASON"

    def world(name, lay):
        return _r4_opener_world(tmp_path, monkeypatch, name, lay)

    def settle(root, held, named):
        held[0] += timedelta(seconds=1)
        code, said, err = _decide_person(root, "decide", "blocked.W-01",
                                         "retry", "--", NOTE)
        assert code == 0, (code, said, err)
        held[0] += timedelta(seconds=1)
        code, data, err = _survey(root)
        assert code == 0, (code, data, err)
        assert _unit_of(data, named)["guidance"] == NOTE, data
        other = SECOND if named == STORY else STORY
        assert _unit_of(data, other)["guidance"] == "", data

    def both(root, run_two, story_first, reason_first, story_second, reason_second):
        _blocked_tests_step(root, run_two, story_first, reason=reason_first)
        time.sleep(0.05)
        _blocked_tests_step(root, run_two, story_second, reason=reason_second)
        return {STORY: _record_file(root, run_two, STORY),
                SECOND: _record_file(root, run_two, SECOND)}

    # (1) the reason fills the store's 600 characters: the page prints it
    # whole and the named story holds the note
    def lay_long(root, run_two):
        return both(root, run_two, STORY, _R1, SECOND, long_reason)

    root, held, _run_two, _files = world("wave-r4-long", lay_long)
    page = _packet_of(root)
    assert "- the blocked step is tests (method failing-tests)" in page, page
    assert f"- the step's whole reason: {long_reason}" in page, page
    assert len(f"- the step's whole reason: {long_reason}") == 627, page
    settle(root, held, SECOND)

    # (2) a reason of two lines: the page's reason line spans them whole
    def lay_lines(root, run_two):
        return both(root, run_two, STORY, _R1, SECOND, two_lines)

    root, held, _run_two, _files = world("wave-r4-lines", lay_lines)
    page = _packet_of(root)
    assert f"- the step's whole reason: {two_lines}\n- the kind is stuck" in page, page
    settle(root, held, SECOND)

    # (3) the other story's reason is the first line of the named story's:
    # the page names S-9.02's record and only its record fits
    def lay_prefix(root, run_two):
        return both(root, run_two, STORY, first_line, SECOND, two_lines)

    root, held, _run_two, _files = world("wave-r4-prefix", lay_prefix)
    page = _packet_of(root)
    assert f"- the step's whole reason: {two_lines}\n- the kind is stuck" in page, page
    settle(root, held, SECOND)

    # (4) the named record carries no reason: the page prints the stuck
    # rule's own sentence in the reason's place
    def lay_bare(root, run_two):
        _blocked_tests_step(root, run_two, STORY, reason=_R1)
        time.sleep(0.05)
        story_progress.step(
            root, run_two, "tests", status="blocked", method="failing-tests",
            story=SECOND,
            gates=[story_progress.gate_entry("red", sbp.head_of(root),
                                             passed=False, failures=NO_RED)],
            summary="tests blocked, no reason given",
            agent_type="vsdd-factory:test-writer", head_sha=sbp.head_of(root))
        return {STORY: _record_file(root, run_two, STORY),
                SECOND: _record_file(root, run_two, SECOND)}

    root, held, _run_two, _files = world("wave-r4-bare", lay_bare)
    page = _packet_of(root)
    assert "- the blocked step is tests (method failing-tests)" in page, page
    assert ("- the step's whole reason: the W-01 unit is at 2 runs without "
            "progress\n- the kind is stuck") in page, page
    settle(root, held, SECOND)


# ---------------------------------------- the fourth pass's levelling ---
# co-final-product-511-r4-C1-1 and -C1-2: the guards of ::_decision_names_story
# that the page reader left with no test, each held again in a world the
# round's own helpers and the real commands lay — every world held first
# (the page's two lines), then the answer.

_SAME_WORDS = "THE-SAME-WORDS-IN-BOTH-RUNS"


def test_h_equal_seconds_the_retry_runs_record_in_the_pages_own_words(tmp_path, monkeypatch):
    """(co-final-product-511-r4-C1-1 (a), the guard of the equal seconds) As
    :func:`test_equal_seconds_the_retry_run_in_the_second_of_the_opening`,
    but the retry run's blocked S-9.02 tests record carries the very words
    the page printed for S-9.01's record, so a record of each run fits the
    page. At the retry run's own survey the retry run is live and only the
    opener can be the opener: S-9.01's row carries the note. At a later
    survey both runs can be — the retry run began and ended in the second of
    the opening — and their fitting records name two stories, so nobody is
    handed the note, and never S-9.02, whose step the page did not name.
    Where the guard is dropped, the newest start alone is read and S-9.02
    holds the note: this test is red then by its assertion on S-9.02's
    row."""
    from datetime import timedelta

    said = "the tests of S-9.01 cannot run now"
    root = _wave_base(tmp_path, "wave-r4-equal-seconds")
    code, data, err = _survey(root)  # run 1: S-9.02's step blocked
    assert code == 0, (code, data, err)
    _blocked_tests_step(root, data["run_id"], SECOND,
                        reason="the tests of S-9.02 cannot run now")
    code, _closed, err = _checkpoint(root, data["run_id"])
    assert code == 0, (code, _closed, err)
    code, data, err = _survey(root)  # run 2, the opener, begun a second of its own
    assert code == 0, (code, data, err)
    held = _held_clock(monkeypatch)  # everything from the opening on: one second
    held[0] += timedelta(seconds=2)  # clear of every stamp the real clock laid
    _blocked_tests_step(root, data["run_id"], STORY, reason=said)
    code, _closed, err = _checkpoint(root, data["run_id"])
    assert code == 0, (code, _closed, err)
    page = _packet_of(root)
    assert "\n- the blocked step is tests (method failing-tests)\n" in page, page
    assert f"\n- the step's whole reason: {said}\n- the kind is " in page, page
    code, answer, err = _decide_person(root, "decide", "blocked.W-01",
                                       "retry", "--", NOTE)
    assert code == 0, (code, answer, err)
    code, data, err = _survey(root)  # the retry run's own survey
    assert code == 0, (code, data, err)
    assert _unit_of(data, STORY)["guidance"] == NOTE, data
    assert _unit_of(data, SECOND)["guidance"] == "", data
    # The retry run's S-9.02 record in the words the page printed for
    # S-9.01, and its checkpoint, in the held second of the opening.
    _blocked_tests_step(root, data["run_id"], SECOND, reason=said)
    code, _closed, err = _checkpoint(root, data["run_id"])
    assert code == 0, (code, _closed, err)
    page = _packet_of(root)  # the page as it stands at the later survey
    assert "\n- the blocked step is tests (method failing-tests)\n" in page, page
    assert f"\n- the step's whole reason: {said}\n- the kind is " in page, page
    code, data, err = _survey(root)  # a later survey: two runs can be the opener
    assert code == 0, (code, data, err)
    assert _unit_of(data, SECOND)["guidance"] == "", data  # red with the guard dropped
    assert _unit_of(data, STORY)["guidance"] == "", data



def _settled_survey(root, held) -> dict:
    """The person's retry with the note, then the next wave survey, each in
    a second of its own under the held clock: the survey's answer."""
    from datetime import timedelta

    held[0] += timedelta(seconds=1)
    code, said, err = _decide_person(root, "decide", "blocked.W-01", "retry", "--", NOTE)
    assert code == 0, (code, said, err)
    held[0] += timedelta(seconds=1)
    code, data, err = _survey(root)
    assert code == 0, (code, data, err)
    return data


def _bare_tests_step(root, run: str, story: str, *, status: str = "blocked") -> None:
    """The story's tests step stored with NO blocked object, behind a failed
    red entry, through the landed builder — blocked, or failed."""
    story_progress.step(
        root, run, "tests", status=status, method="failing-tests", story=story,
        gates=[story_progress.gate_entry("red", sbp.head_of(root),
                                         passed=False, failures=NO_RED)],
        summary=f"tests {status}, no reason given",
        agent_type="vsdd-factory:test-writer", head_sha=sbp.head_of(root))


_STUCK_LINE = ("\n- the step's whole reason: the W-01 unit is at 2 runs without "
               "progress\n- the kind is stuck")


def test_h_a_failed_record_of_the_pages_step_fits_nothing(tmp_path, monkeypatch):
    """(co-final-product-511-r4-C1-2, w2, the status filter) S-9.02's tests
    step FAILED and then S-9.01's tests step blocked with no blocked object:
    the page names S-9.01's step and prints the stuck rule's sentence in the
    reason's place. A record of another status than blocked fits nothing,
    so S-9.01's record alone fits and S-9.01's tasks hear the note. Where
    the status filter is dropped, S-9.02's failed record — no reason, the
    same step and method — fits the sentence too, nobody is handed the note,
    and this test is red by its assertion on S-9.01's row."""
    import time

    def lay(root, run_two):
        _bare_tests_step(root, run_two, SECOND, status="failed")
        time.sleep(0.05)
        _bare_tests_step(root, run_two, STORY)
        return {}

    root, held, _run_two, _files = _r4_opener_world(tmp_path, monkeypatch, "wave-r4-w2", lay)
    page = _packet_of(root)
    assert "\n- the blocked step is tests (method failing-tests)\n" in page, page
    assert _STUCK_LINE in page, page
    data = _settled_survey(root, held)
    assert _unit_of(data, STORY)["guidance"] == NOTE, data  # red with the filter dropped
    assert _unit_of(data, SECOND)["guidance"] == "", data


def test_h_a_record_with_no_reason_fits_the_stuck_sentence_alone(tmp_path, monkeypatch):
    """(co-final-product-511-r4-C1-2, w1, the check of a record with no
    reason) S-9.01's tests step blocked with no blocked object and then
    S-9.02's blocked with its own reason: the page names S-9.02's step and
    prints S-9.02's reason. S-9.01's record carries no reason and fits only a
    page that prints the stuck rule's sentence, so S-9.02's record alone
    fits and S-9.02's tasks hear the note. Where that check is made to fit
    every page, S-9.01's record fits too, nobody is handed the note, and
    this test is red by its assertion on S-9.02's row."""
    import time

    def lay(root, run_two):
        _bare_tests_step(root, run_two, STORY)
        time.sleep(0.05)
        _blocked_tests_step(root, run_two, SECOND, reason=_R2)
        return {}

    root, held, _run_two, _files = _r4_opener_world(tmp_path, monkeypatch, "wave-r4-w1", lay)
    page = _packet_of(root)
    assert "\n- the blocked step is tests (method failing-tests)\n" in page, page
    assert f"\n- the step's whole reason: {_R2}\n- the kind is stuck" in page, page
    data = _settled_survey(root, held)
    assert _unit_of(data, SECOND)["guidance"] == NOTE, data  # red with the check made True
    assert _unit_of(data, STORY)["guidance"] == "", data


def test_h_a_reason_in_the_stuck_sentences_words_with_no_count_is_no_count(tmp_path, monkeypatch):
    """(co-final-product-511-r4-C1-2, the count's digit check) S-9.01's tests
    step blocked with no blocked object and then S-9.02's blocked with a
    reason in the stuck rule's words whose count is a word, not a number:
    the page names S-9.02's step and prints that reason. The page's stuck
    sentence carries a count of digits, so S-9.01's record, which carries no
    reason, fits nothing here and S-9.02's tasks hear the note. Where the
    digit check is dropped, S-9.01's record fits too, nobody is handed the
    note, and this test is red by its assertion on S-9.02's row."""
    import time

    wordy = "the W-01 unit is at many runs without progress"

    def lay(root, run_two):
        _bare_tests_step(root, run_two, STORY)
        time.sleep(0.05)
        _blocked_tests_step(root, run_two, SECOND, reason=wordy)
        return {}

    root, held, _run_two, _files = _r4_opener_world(tmp_path, monkeypatch, "wave-r4-digits", lay)
    page = _packet_of(root)
    assert "\n- the blocked step is tests (method failing-tests)\n" in page, page
    assert f"\n- the step's whole reason: {wordy}\n- the kind is stuck" in page, page
    data = _settled_survey(root, held)
    assert _unit_of(data, SECOND)["guidance"] == NOTE, data  # red with the digit check dropped
    assert _unit_of(data, STORY)["guidance"] == "", data


def test_h_two_alike_records_with_no_reason_hand_nobody(tmp_path, monkeypatch):
    """(co-final-product-511-r4-C1-2, w3; the third newly withheld case of
    the ruling's (H3)(W3)) Both stories' tests step blocked with no blocked
    object, S-9.02's the later: the page names the tests step and prints the
    stuck rule's sentence in the reason's place. Both records fit the page
    alike, records of more than one subject fit it and NOBODY is handed the
    note; on `since` the later file's story, S-9.02, held it, so this test is
    red on `since` by its assertion on S-9.02's row, and red where the last
    record that fits is read alone."""
    import time

    def lay(root, run_two):
        _bare_tests_step(root, run_two, STORY)
        time.sleep(0.05)
        _bare_tests_step(root, run_two, SECOND)
        return {}

    root, held, _run_two, _files = _r4_opener_world(tmp_path, monkeypatch, "wave-r4-w3", lay)
    page = _packet_of(root)
    assert "\n- the blocked step is tests (method failing-tests)\n" in page, page
    assert _STUCK_LINE in page, page
    data = _settled_survey(root, held)
    assert _unit_of(data, SECOND)["guidance"] == "", data  # red on `since`
    assert _unit_of(data, STORY)["guidance"] == "", data


def test_h_the_waves_own_record_beside_a_storys_alike_record_hands_nobody(tmp_path, monkeypatch):
    """(co-final-product-511-r4-C1-2, the wave's own record counts, the
    ruling's (H3)(W3)) S-9.01's review step blocked with a reason, and then
    the wave's own review step blocked with the same method and the very
    same reason: the page names the wave's own step and prints that reason.
    S-9.01's record and the wave's own both fit the page, records of more
    than one subject fit it — the wave's own among them — and NOBODY is
    handed the note. Where the run's records are read for the story workflow
    alone, the wave's own record counts for nothing, S-9.01 holds the note
    the page printed for the wave's own step, and this test is red by its
    assertion on S-9.01's row."""
    import time

    said = "THE-SAME-WORDS-OF-THE-WAVE-AND-THE-STORY"

    def lay(root, run_two):
        from vsdd.state.steps import store_step

        story_progress.step(
            root, run_two, "review", status="blocked", method="fix-findings",
            story=STORY,
            blocked={"kind": "environment", "reason": said,
                     "question": "Is the tool installed?"},
            summary="review blocked", agent_type="vsdd-factory:adversary",
            head_sha=sbp.head_of(root))
        time.sleep(0.05)
        store_step(root, {
            "step": {"run": run_two, "workflow": "wave", "name": "review",
                     "subject": "W-01", "attempt": 1, "method": "fix-findings"},
            "status": "blocked", "summary": "the wave's review blocked",
            "head": sbp.head_of(root), "data": {},
            "blocked": {"kind": "environment", "reason": said,
                        "question": "Is the tool installed?"},
        }, "vsdd-factory:adversary", sbp.head_of(root))
        return {}

    root, held, _run_two, _files = _r4_opener_world(tmp_path, monkeypatch, "wave-r4-own", lay)
    page = _packet_of(root)
    assert "\n- the blocked step is review (method fix-findings)\n" in page, page
    assert f"\n- the step's whole reason: {said}\n- the kind is " in page, page
    data = _settled_survey(root, held)
    assert _unit_of(data, STORY)["guidance"] == "", data  # red, the story records alone
    assert _unit_of(data, SECOND)["guidance"] == "", data


def test_h_a_reason_in_the_stuck_sentences_very_words_beside_no_reason_hands_nobody(tmp_path, monkeypatch):
    """(the lead's ruling on the levelling's stop, (S2)(i), a newly withheld
    case) S-9.01's tests step blocked with no blocked object and then
    S-9.02's blocked with a reason that is the stuck rule's sentence word for
    word: the page names S-9.02's step and prints, in the reason's place, the
    very line it prints for a record with no reason. The page cannot tell the
    two records apart: both fit it alike, records of more than one subject
    fit and NOBODY is handed the note. On `since` S-9.02, whose record the
    page printed, held it, so this test is red on `since` by its assertion on
    S-9.02's row, and red there too where the last record that fits is read
    alone."""
    import time

    def lay(root, run_two):
        _bare_tests_step(root, run_two, STORY)
        time.sleep(0.05)
        _blocked_tests_step(root, run_two, SECOND,
                            reason="the W-01 unit is at 2 runs without progress")
        return {}

    root, held, _run_two, _files = _r4_opener_world(tmp_path, monkeypatch, "wave-r4-stuck-words", lay)
    page = _packet_of(root)
    assert "\n- the blocked step is tests (method failing-tests)\n" in page, page
    assert _STUCK_LINE in page, page
    data = _settled_survey(root, held)
    assert _unit_of(data, SECOND)["guidance"] == "", data  # red on `since`
    assert _unit_of(data, STORY)["guidance"] == "", data


def test_h_a_reason_that_spells_another_records_lines_hands_nobody(tmp_path, monkeypatch):
    """(the lead's ruling on the levelling's stop, (S2)(ii), a newly withheld
    case; the reader's second search for the step line) S-9.01's tests step
    blocked with its own reason and then S-9.02's blocked with a reason of
    three lines whose last two spell the page's step line and reason line for
    S-9.01's record: the page names S-9.02's step and prints S-9.02's whole
    reason, so it holds the step line twice, the second time with S-9.01's
    reason behind it. The reader searches the page for the step line again
    behind the first, so S-9.01's record fits the page too, records of two
    stories fit and NOBODY is handed the note. On `since` S-9.02 held it, so
    this test is red on `since`, and red by its assertion on S-9.02's row
    where the reader stops at the page's first step line."""
    import time

    spelled = ("THE FIRST LINE OF S-9.02\n"
               "- the blocked step is tests (method failing-tests)\n"
               f"- the step's whole reason: {_R1}")

    def lay(root, run_two):
        _blocked_tests_step(root, run_two, STORY, reason=_R1)
        time.sleep(0.05)
        _blocked_tests_step(root, run_two, SECOND, reason=spelled)
        return {}

    root, held, _run_two, _files = _r4_opener_world(tmp_path, monkeypatch, "wave-r4-spelled", lay)
    page = _packet_of(root)
    assert f"\n- the step's whole reason: {spelled}\n- the kind is stuck" in page, page
    assert page.count("\n- the blocked step is tests (method failing-tests)\n") == 2, page
    data = _settled_survey(root, held)
    assert _unit_of(data, SECOND)["guidance"] == "", data  # red on `since`, and with the second search dropped
    assert _unit_of(data, STORY)["guidance"] == "", data

"""The spike and discover workflows' replay tests (plan
widen/wave-3/wf-spike-discover.md 7, the ``rp::`` rows): the commands the
shipped scripts dictate go through the real ``bin/vsdd``, the hook runner and
the launcher of the spike-bounds row, in scratch projects under pytest's
temporary tree — never this worktree (order.md 6.4's environment; E5).
Standard library only, plus the shipped package and fixtures."""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import uuid
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
SCENARIO = NEXT / "tests" / "workflows" / "spike_scenario.mjs"
DISCOVER_SCENARIO = NEXT / "tests" / "workflows" / "discover_scenario.mjs"
NODE = NEXT / "plugins" / "vsdd-factory" / "bin"

from tests.unit import test_registers_ideas_support as ideas  # noqa: E402
from tests.unit.caller_markers import shipped  # noqa: E402
import pytest  # noqa: E402


def _commit_all(root: Path) -> None:
    """Commit the fixture's leftover files (the holdout sample the spike
    bounds' builder writes), so the survey's clean-tree precondition holds."""
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True, capture_output=True, timeout=60)
    subprocess.run(
        ["git", "-C", str(root), "commit", "-q", "-m", "rp: the sample files"],
        capture_output=True, timeout=60,  # nothing to commit is fine
        env={**os.environ, "GIT_AUTHOR_NAME": "rp", "GIT_AUTHOR_EMAIL": "rp@example.invalid",
             "GIT_COMMITTER_NAME": "rp", "GIT_COMMITTER_EMAIL": "rp@example.invalid"},
    )


def _caller(root: Path, session: str = "sess-rp", agent_id: str = "", agent_type: str = "",
            origin=shipped()) -> str:
    """One caller marker through the fence's one writer (ORCH-215, ORCH-172:
    the runner's agent of a shipped run, the verdict in the marker's
    ``origin``); ``origin=None`` writes a marker with no verdict at all. A
    marker is read once, and the spike commands need the runner's agent id."""
    from tests.unit.caller_markers import write

    return write(root, session_id=session, agent_id=agent_id, agent_type=agent_type,
                 cwd=root, origin=origin)


def _runner_vsdd(root: Path, *words: str) -> tuple[int, dict]:
    """One ``bin/vsdd`` call whose caller is the runner the hook runner drove:
    the entry's own agent (rp_quick's openings run through open_as)."""
    key = _caller(root, agent_id="a-runner", agent_type="vsdd-factory:spike-runner")
    return _vsdd(root, *words, key=key)


def _shipped_session(root: Path, run: str, agent_id: str = "a-runner",
                     session: str = "sess-support") -> dict:
    """The payload keys of a step of the shipped run (the fence's form F4),
    the launch through the real recorder once per run: a test's repeated
    opening of the run hands the same keys back, for a second fresh line in
    the launch record reads ``launch_conflict``. Another agent opens its own
    session, whose record holds the launch alone."""
    from tests.hooks import origin_steps

    return origin_steps.session(root.parent, root, session_id=session,
                                agent_id=agent_id, run=run)


def _env(root: Path, key: str) -> dict:
    """The template's environment with the runner's triple of order.md 6.4."""
    env = ideas.environ_for(root)
    env["VSDD_CALLER"] = key
    env["VSDD_FACTORY_ROOT"] = str(NEXT / "plugins" / "vsdd-factory")
    env["VSDD_EVENTS_DIR"] = str(root / ".factory" / "local" / "events")
    env["PATH"] = f"{NODE}:{env['PATH']}"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def _vsdd(root: Path, *words: str, key: str | None = None) -> tuple[int, dict]:
    """One real ``bin/vsdd`` call; (code, payload). A caller marker is read
    once, so every call takes a fresh one unless the test pins it."""
    env = _env(root, key if key is not None else _caller(root))
    proc = subprocess.run(
        [str(ideas.BIN_VSDD), "-C", str(root), *[str(w) for w in words]],
        capture_output=True, text=True, env=env, timeout=120,
    )
    payload = json.loads(proc.stdout) if proc.stdout.strip() else {}
    return proc.returncode, payload


def _dump(name: str, answers: list[dict] | None = None, args: dict | None = None,
          scenario: Path | None = None, tmp: Path = Path(".")) -> dict:
    """One replay of a shipped script with the given relay answers (the
    scenario module's replay form). ``name`` only names the payload file,
    written under the test's ``tmp_path``."""
    payload = tmp / f"replay-{name}.json"
    body: dict = {"answers": answers or []}
    if args is not None:
        body["args"] = args
    payload.write_text(json.dumps(body), encoding="utf-8")
    proc = subprocess.run(
        ["node", str(scenario or SCENARIO), "replay", str(payload)],
        cwd=NEXT, capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 0, f"replay failed:\n{proc.stdout}\n{proc.stderr}"
    return json.loads(proc.stdout)


def _dumped_commands(name: str, scenario: Path | None = None) -> list[dict]:
    """One dump of a scenario (the scenario module's dump form): the calls with
    the vsdd commands each prompt dictates, in order."""
    proc = subprocess.run(
        ["node", str(scenario or SCENARIO), "dump", name],
        cwd=NEXT, capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 0, f"dump failed:\n{proc.stdout}\n{proc.stderr}"
    return json.loads(proc.stdout)["calls"]


def _survey_spike(root: Path, key: str, *, question: str, subject: str | None = None) -> tuple[int, dict]:
    argv = ["survey", "spike", "--question-uri", ideas.enc(question)]
    if subject:
        argv += ["--subject", subject]
    return _vsdd(root, *argv, key=key)


def _finding_file(root: Path, tmp: Path, **fields) -> Path:
    from tests.unit.test_registers_spikes_support import finding as make_finding

    path = tmp / "finding.json"
    path.write_text(json.dumps(make_finding(**fields)), encoding="utf-8")
    return path


# ---------------------------------------------------------------- rp::quick, rp::no_project


def _materialise(command: str, subs: list[tuple[str, str]]) -> str:
    """The dumped command with the stub's placeholders swapped for the real
    ids and directories of the run under test."""
    for old, new in subs:
        command = command.replace(old, new)
    return command


def _words_of(command: str) -> list[str]:
    """The dumped command line as words for ``_vsdd``: the program's name goes,
    and a leading ``-C`` pair with it — ``_vsdd`` roots every call at the
    test's project, whose directory is the directory the survey answers with."""
    words = shlex.split(command)[1:]
    if words[:1] == ["-C"]:
        words = words[2:]
    return words


@pytest.mark.origin_refused
def test_rp_quick(tmp_path: Path) -> None:
    """A1, A2: the commands the shipped script dictates (the dump of its quick
    scenario) run through ``bin/vsdd`` and the hook runner with the real ids:
    the survey opens the run, the close command the dump carries ends it, the
    runner's opening goes through the hook runner and the launcher; a run
    killed after the survey is re-entered by the next survey; beside a held
    lock the open is refused ``busy`` and then passes."""
    root = ideas.project(tmp_path)

    # The dumped quick run: row Q's survey, one runner, one close. The survey
    # command carries the question alone -- no --subject (the plan's 3.1).
    calls = _dumped_commands("quick")
    survey_dump = [c for c in calls if c["label"].endswith("· survey")][0]["commands"][0]
    runner_dump = [c for c in calls if c["agent_type"].endswith("spike-runner")][0]
    close_dump = [c for c in calls if "· close" in c["label"]][0]["commands"][0]
    assert survey_dump == "vsdd survey spike --question-uri q --json", survey_dump
    first_run_line = [line for line in runner_dump["commands"] if "spike open" in line][0]
    assert " --step " not in first_run_line and " --ref integration" in first_run_line, first_run_line

    # The blocked twin first: an opening for a run that does not exist is refused by the runner.
    code, bogus = _vsdd(root, "spike", "open", "--run", "r-bogus", "--json")
    assert code == 1 and bogus["state"] == "refused", bogus

    # One caller keeps no verdict (ORCH-172): a run command of a caller the
    # rule never judged is refused with exit 2 before the command's own
    # answer is read.
    key = _caller(root, agent_id="a-runner", agent_type="vsdd-factory:spike-runner",
                  origin=None)
    code, unjudged = _vsdd(root, "spike", "open", "--run", "r-bogus", "--json", key=key)
    assert code == 2, (code, unjudged)
    assert unjudged.get("error", "").startswith("[origin/unjudged]"), unjudged

    # The real survey, the dump's command with the real question: the survey relay
    # dictates no -C (the run id and directories come from its own answer).
    subs = [("--question-uri q ", f"--question-uri {ideas.enc('cold start?')} ")]
    survey_argv = shlex.split(_materialise(survey_dump, subs))
    assert survey_argv[0] == "vsdd"
    if survey_argv[1:3] == ["-C", str(root)]:
        survey_argv = survey_argv[:1] + survey_argv[3:]
    code, survey = _vsdd(root, *survey_argv[1:])
    assert code == 0 and survey["ok"] is True and survey["run_id"], survey
    run_id, project_dir = survey["run_id"], survey["project_dir"]

    # The close command of the dump, with the real run id and directory, through bin/vsdd:
    # the checkpoint of the recordless run answers ok and ends the run (A2, D2).
    close_argv = shlex.split(_materialise(close_dump, [
        ("r1", run_id),
        ("-C /proj", "-C " + shlex.quote(str(project_dir))),
    ]))
    if close_argv[1:3] == ["-C", str(project_dir)]:
        close_argv = close_argv[:1] + close_argv[3:]
    code, closed = _vsdd(root, *close_argv[1:])
    assert code == 0 and closed.get("ok") is True, closed

    # Twice (5.2): a second survey re-enters the lock-free run with a fresh id.
    code, second = _vsdd(root, "survey", "spike", "--question-uri", ideas.enc("cold start?"))
    assert code == 0 and second["ok"] is True and second["run_id"] != run_id, second
    run_id = second["run_id"]

    # The runner's opening through the hook runner and the launcher, as the ordinary use does:
    # the First run command the dump dictates, with the real run id.
    from tests.hooks import test_spike_bounds_support as bounds

    worktree = root / ".factory" / "local" / "wt-check"
    command = _materialise(first_run_line, [
        ("r1", run_id),
        ("-C /proj", "-C " + shlex.quote(str(project_dir))),
    ])
    if not worktree.exists():
        worktree.mkdir(parents=True)
    code, reply = bounds.open_as(root, command, cwd=worktree, run=run_id)
    assert code == 0 and reply.get("state") in ("opened", "cached"), reply
    ledger_id = reply["ledger_id"]
    assert ledger_id, reply

    # Beside a held lock the same opening is refused busy and says to run it again (1.4, row 4).
    from tests.unit.test_registers_ideas_support import held_flush_lock

    with held_flush_lock(root):
        code, busy = _runner_vsdd(root, "spike", "open", "--run", run_id, "--json")
    assert code == 1 and busy["state"] == "refused" and busy["reason"] == "busy", busy

    # The runner records: the finding file written, the record through bin/vsdd completes.
    finding_path = _finding_file(root, tmp_path, ledger_id=ledger_id, question="cold start?")
    code, recorded = _runner_vsdd(root, "spike", "record", "--id", ledger_id,
                                  "--json-file", str(finding_path), "--json")
    assert code == 0 and recorded["state"] == "recorded", recorded


def test_rp_no_project(tmp_path: Path) -> None:
    """R2: a bare repository gets the setup line from the survey."""
    bare = tmp_path / "bare"
    subprocess.run(["git", "init", "-q", str(bare)], check=True, capture_output=True, timeout=60)
    env = _env(bare, _caller(bare))
    proc = subprocess.run(
        [str(ideas.BIN_VSDD), "-C", str(bare), "survey", "spike",
         "--question-uri", ideas.enc("anything"), "--json"],
        capture_output=True, text=True, env=env, timeout=120,
    )
    text = proc.stdout + proc.stderr
    assert proc.returncode != 0 or "setup" in text.lower(), (proc.returncode, text[:400])
    assert "setup" in text.lower(), text[:400]


# ---------------------------------------------------------------- the named spike's rp rows


def _finding(root: Path, tmp: Path, **fields) -> Path:
    value = {
        "ledger_id": fields.pop("ledger_id", ""),
        "question": fields.pop("question", "the parser question"),
        "verdict": fields.pop("verdict", "answered"),
        "answer": fields.pop("answer", "the state of the ledger"),
        "method": "read the source",
        "evidence": ["one line"],
        "confidence": 0.9,
        "cached": False,
        **fields,
    }
    path = tmp / f"finding-{uuid.uuid4().hex}.json"
    path.write_text(json.dumps(value), encoding="utf-8")
    return path


def test_rp_named_and_second_session(tmp_path: Path) -> None:
    """A5, A8: the row O commands the shipped script dictates (the dump of its
    open scenario) run through ``bin/vsdd`` and the hook runner with the real
    ids: ``spike open --name`` answers the worktree remedy while ``create_spike``
    is unbuilt, the remedy's command makes the worktree, the dump's record line
    records the increment, and a second agent's open attaches to the same
    entry — no second entry is created."""
    from tests.hooks import test_spike_bounds_support as bounds

    root = ideas.project(tmp_path)
    _commit_all(root)

    # Row O's commands, dictated by the shipped script: the survey carries --subject and
    # the encoded question, the First run opens by name with no --step, the record and
    # the close carry the file placeholders.
    calls = _dumped_commands("open")
    survey_dump = [c for c in calls if c["label"].endswith("· survey")][0]["commands"][0]
    runner_dump = [c for c in calls if c["agent_type"].endswith("spike-runner")][0]
    assert survey_dump == "vsdd survey spike --subject bench --question-uri how%20fast%20is%20the%20bench --json", survey_dump
    first_run_line = [line for line in runner_dump["commands"] if "spike open --name" in line][0]
    assert first_run_line == "vsdd -C /proj spike open --name bench --run r1 --json", first_run_line
    record_line = [line for line in runner_dump["commands"] if "spike record" in line][0]
    assert "--increment" in record_line and "<ledger_id>" in record_line and "<that file>" in record_line, record_line

    # The row O survey through bin/vsdd: the dump's command with the real subject and question.
    survey_words = _words_of(_materialise(survey_dump, [
        ("bench", "parser"),
        ("how%20fast%20is%20the%20bench", ideas.enc("how the parser dies")),
    ]))
    code, survey = _vsdd(root, *survey_words)
    assert code == 0 and survey["ok"] is True, survey
    run_id, project_dir = survey["run_id"], survey["project_dir"]

    # The first runner opens the named spike: the dump's First run line with the real ids.
    # The entry opens, the worktree is refused with its remedy while no maker exists (A8)...
    first_env_command = _materialise(first_run_line, [
        ("r1", run_id),
        ("-C /proj", "-C " + shlex.quote(str(project_dir))),
        ("bench", "parser"),
    ])
    keys = _shipped_session(root, run_id)
    code, reply = bounds.open_as(root, first_env_command, keys=keys)
    if code == 0:
        # create_spike landed with survey-upkeep: the entry opens and the worktree is built.
        assert reply["state"] in ("opened", "attached"), reply
    else:
        assert reply["state"] == "refused", reply
        assert reply["reason"] == "worktree_not_built", reply
        # ...the remedy is relayed to the person, and its command run.
        remedy = reply["error"]
        match = re.search(r"git worktree add[^;]*", remedy)
        assert match, reply
        command = match.group(0).replace(" in the project root", "").strip()
        subprocess.run(["/bin/sh", "-c", command], cwd=root, check=True, capture_output=True, timeout=60)
        code, reply = bounds.open_as(root, first_env_command, keys=keys)
        assert code == 0 and reply["state"] in ("opened", "attached"), reply
    ledger_id = reply["ledger_id"]
    entry_first = reply["entry"]
    worktree_path = Path(entry_first.get("worktree") or entry_first.get("path") or "")

    # One bounded increment, recorded by the attached runner: the dump's record line,
    # materialised, with --json appended for the parsed reply.
    increment = _finding(root, tmp_path, ledger_id=ledger_id, answer="the increment's state",
                         follow_up="measure the tail")
    record_command = _materialise(record_line, [
        ("<ledger_id>", ledger_id),
        ("<that file>", shlex.quote(str(increment))),
        ("-C /proj", "-C " + shlex.quote(str(project_dir))),
    ]) + " --json"
    key = _caller(root, agent_id="a-runner", agent_type="vsdd-factory:spike-runner")
    code, rec = _vsdd(root, *_words_of(record_command), key=key)
    assert code == 0 and rec.get("state") == "incremented", rec

    # A second session: another agent's open attaches to the same entry, with no second worktree.
    second_command = first_env_command
    second_keys = _shipped_session(root, run_id, agent_id="a-second",
                                   session="sess-support-second")
    code, attached = bounds.open_as(root, second_command, agent_id="a-second",
                                    keys=second_keys)
    assert code == 0 and attached["state"] in ("attached", "opened"), attached
    assert attached["ledger_id"] == ledger_id, attached
    entry_second = attached["entry"]
    assert entry_second.get("id") == ledger_id
    assert (entry_second.get("worktree") or entry_second.get("path") or "") == str(worktree_path)

    # The attached agent's work, through the hook runner, the blocked twins first (6.4):
    # a runner with no entry may not record, and may not write outside tmp (A5).
    from tests.hooks import test_spike_bounds_support as sup

    increment = _finding(root, tmp_path, ledger_id=ledger_id, answer="the second session's increment",
                         follow_up="measure the tail")
    record_command = _materialise(record_line, [
        ("<ledger_id>", ledger_id),
        ("<that file>", shlex.quote(str(increment))),
        ("-C /proj", "-C " + shlex.quote(str(project_dir))),
    ]) + " --json"

    code, _out, err = sup.fire(
        root, sup.payload(root, "Bash", {"command": record_command}, agent_id="a-stranger"),
        entries=(sup.ROW,),
    )
    assert code == 10, err
    assert "no_open_entry" in err, err
    code, _out, err = sup.fire(
        root, sup.payload(root, "Write", {"file_path": str(root / "outside-the-spike.md"), "content": "x"},
                          agent_id="a-stranger"),
        entries=(sup.ROW,),
    )
    assert code == 10, err

    # The second agent's write in the named worktree passes, and its record --increment
    # with the blocked twins answered: the entry names the attaching agent now.
    assert str(worktree_path), "the entry names its worktree"
    second_write = sup.payload(root, "Write", {"file_path": str(worktree_path / "NOTES.md"), "content": "the increment's note"},
                               agent_id="a-second", agent_type="vsdd-factory:spike-runner")
    second_write["cwd"] = str(worktree_path)
    code, _out, err = sup.fire(root, second_write, entries=(sup.ROW,))
    assert code == 0, err
    second_record = sup.payload(root, "Bash", {"command": record_command}, agent_id="a-second",
                                agent_type="vsdd-factory:spike-runner")
    second_record["cwd"] = str(worktree_path)
    code, _out, err = sup.fire(root, second_record, entries=(sup.ROW,))
    assert code == 0, err
    # The record itself, by the attached agent: the dump's record line, materialised, run
    # through bin/vsdd — the ledger answers incremented.
    key = _caller(root, agent_id="a-second", agent_type="vsdd-factory:spike-runner")
    code, rec = _vsdd(root, *_words_of(record_command), key=key)
    assert code == 0 and rec["state"] == "incremented", rec

    # The close of the named spike records the final finding (A5), through the dumped
    # close line with the file placeholder filled and --json appended.
    final = _finding(root, tmp_path, ledger_id=ledger_id, verdict="answered", answer="the final finding")
    close_command = _materialise(
        [line for c in _dumped_commands("close") if c["agent_type"].endswith("spike-runner")
         for line in c["commands"] if "spike close" in line][0],
        [("bench", "parser"), ("<that file>", shlex.quote(str(final)))],
    ) + " --json"
    code, closed = _vsdd(root, *_words_of(close_command))
    assert code == 0 and closed["state"] == "closed", closed


def test_rp_close(tmp_path: Path) -> None:
    """Row C of the script, through the commands its close scenario dictates: the
    blocked twin (a close of a name that is not open) is refused
    ``no_open_named`` first (6.4), the dumped survey opens the run, the dumped
    opening makes the entry and the dumped close line ends it."""
    from tests.hooks import test_spike_bounds_support as bounds

    root = ideas.project(tmp_path)
    _commit_all(root)

    # Blocked twin: a name nobody opened (R3, M6).
    ghost = _finding(root, tmp_path, ledger_id="")
    code, refused = _vsdd(root, "spike", "close", "--name", "ghost", "--json-file", str(ghost), "--json")
    assert code == 1 and refused["state"] == "refused" and refused["reason"] == "no_open_named", refused

    # The commands of row C, dictated by the shipped script.
    calls = _dumped_commands("close")
    survey_dump = [c for c in calls if c["label"].endswith("· survey")][0]["commands"][0]
    runner_dump = [c for c in calls if c["agent_type"].endswith("spike-runner")][0]
    assert survey_dump == "vsdd survey spike --subject bench --question-uri close%20bench --json", survey_dump
    open_line = [line for line in runner_dump["commands"] if "spike open --name" in line][0]
    close_line = [line for line in runner_dump["commands"] if "spike close" in line][0]

    # The accepted form: the dumped survey opens, the dumped opening runs, the dumped close ends.
    survey_words = _words_of(_materialise(survey_dump, [("bench", "closer"), ("close%20bench", ideas.enc("close the loop"))]))
    code, survey = _vsdd(root, *survey_words)
    assert code == 0 and survey["ok"] is True, survey
    command = _materialise(open_line, [
        ("r1", survey["run_id"]),
        ("-C /proj", "-C " + shlex.quote(str(survey["project_dir"]))),
        ("bench", "closer"),
    ])
    code, opened = _open_with_remedy(bounds, root, command,
                                     keys=_shipped_session(root, survey["run_id"]))
    assert opened["state"] in ("opened", "attached"), opened
    final = _finding(root, tmp_path, ledger_id=opened["ledger_id"], verdict="answered", answer="done with it")
    close_command = _materialise(close_line, [("bench", "closer"), ("<that file>", shlex.quote(str(final)))]) + " --json"
    code, closed = _vsdd(root, *_words_of(close_command))
    assert code == 0 and closed["state"] == "closed", closed


def _open_with_remedy(bounds, root: Path, command: str, *, keys: dict) -> tuple[int, dict]:
    """One named opening, its worktree remedy relayed and run when the tool
    answers ``worktree_not_built`` (A8: no ``create_spike`` at this base)."""
    code, opened = bounds.open_as(root, command, keys=keys)
    if code != 0:
        assert opened["reason"] == "worktree_not_built", opened
        match = re.search(r"git worktree add[^;]*", opened["error"])
        assert match, opened
        command_line = match.group(0).replace(" in the project root", "").strip()
        subprocess.run(["/bin/sh", "-c", command_line], cwd=root, check=True, capture_output=True, timeout=60)
        code, opened = bounds.open_as(root, command, keys=keys)
    assert code == 0, opened
    return code, opened


def test_rp_close_unopened(tmp_path: Path) -> None:
    """R3: the four commands the shipped script dictates for the close row over
    an unopened name (the dump of its closeUnopened scenario) run through
    ``bin/vsdd`` and the hook runner with the real ids: the survey carries
    ``--subject ghost`` and the close question, the dumped opening makes the
    empty entry, the dumped close takes it down with the refused finding, and
    the dumped checkpoint ends the run; the refused twin (a close with no open
    at all) answers ``no_open_named`` first (6.4)."""
    root = ideas.project(tmp_path)
    _commit_all(root)
    from tests.hooks import test_spike_bounds_support as bounds

    # The twin first: a close of a name nobody opened, with no opening before it.
    ghost = _finding(root, tmp_path, ledger_id="")
    code, refused = _vsdd(root, "spike", "close", "--name", "ghost", "--json-file", str(ghost), "--json")
    assert code == 1 and refused["state"] == "refused" and refused["reason"] == "no_open_named", refused

    # The R3 path's four commands, dictated by the shipped script (D3), each asserted exactly.
    calls = _dumped_commands("closeUnopened")
    survey_dump = [c for c in calls if c["label"].endswith("· survey")][0]["commands"][0]
    runner_dump = [c for c in calls if c["agent_type"].endswith("spike-runner")][0]
    open_line = [line for line in runner_dump["commands"] if "spike open --name" in line][0]
    close_line = [line for line in runner_dump["commands"] if "spike close --name" in line][0]
    checkpoint_dump = [c for c in calls if "· close" in c["label"]][0]["commands"][0]
    assert survey_dump == "vsdd survey spike --subject ghost --question-uri close%20ghost --json", survey_dump
    assert open_line == "vsdd -C /proj spike open --name ghost --run r1 --json", open_line
    assert close_line == "vsdd -C /proj spike close --name ghost --json-file <that file>", close_line
    assert checkpoint_dump == "vsdd -C /proj checkpoint spike --run r1 --json", checkpoint_dump

    # The dictated survey opens the run.
    code, survey = _vsdd(root, *_words_of(survey_dump))
    assert code == 0 and survey["ok"] is True, survey
    run_id, project_dir = survey["run_id"], survey["project_dir"]

    # The dictated opening makes the empty entry, the worktree remedy relayed while unbuilt.
    command = _materialise(open_line, [
        ("r1", run_id),
        ("-C /proj", "-C " + shlex.quote(str(project_dir))),
    ])
    code, opened = _open_with_remedy(bounds, root, command,
                                     keys=_shipped_session(root, run_id))
    assert opened["state"] in ("opened", "attached"), opened
    ledger_id = opened["ledger_id"]
    assert ledger_id, opened

    # The dictated close records the M6 refusal and takes the empty entry down.
    m6 = _finding(root, tmp_path, ledger_id=ledger_id, verdict="refused",
                  answer="no named spike ghost was open; this call's empty one is closed")
    close_command = _materialise(close_line, [("<that file>", shlex.quote(str(m6)))]) + " --json"
    code, closed = _vsdd(root, *_words_of(close_command))
    assert code == 0 and closed["state"] == "closed", closed

    # The dictated checkpoint, with the real run id, ends the run.
    code, ended = _vsdd(root, *_words_of(_materialise(checkpoint_dump, [("r1", run_id)])))
    assert code == 0 and ended.get("ok") is True, ended


# ---------------------------------------------------------------- the discover rows


def test_rp_scan_and_scan_again(tmp_path: Path) -> None:
    """A3, A4: every relay line the shipped script dictates (the dump of its
    scan scenario) runs through ``bin/vsdd``, and the replayed scan dictates
    the same lines with the real ids: the survey, the collect, the register
    with the payload the script sends, and the checkpoint that closes the scan
    on decision ``ideas`` with ``synthesize`` done while ``register`` leaves no
    step record; no idea registers twice."""
    root = ideas.project(tmp_path)

    # The relay lines of the scan, dictated by the shipped script.
    calls = _dumped_commands("scan", scenario=DISCOVER_SCENARIO)
    survey_dump = [c for c in calls if c["label"].endswith("· survey")][0]["commands"][0]
    collect_dump = [c for c in calls if c["label"].endswith("· collect")][0]["commands"][0]
    register_dump = [c for c in calls if c["label"].endswith("· register")][0]["commands"][0]
    close_dump = [c for c in calls if c["label"].endswith("· close")][0]["commands"][0]
    assert survey_dump == "vsdd survey discover --json", survey_dump
    assert "discover collect" in collect_dump and "idea register" in register_dump, (collect_dump, register_dump)
    assert "checkpoint discover --run r1" in close_dump, close_dump

    # The real survey, the dump's command with the real directories: the run opens.
    code, survey = _vsdd(root, *_words_of(survey_dump))
    assert code == 0 and survey["ok"] is True and survey["run_id"], survey
    run_id, project_dir = survey["run_id"], survey["project_dir"]
    assert survey["config"]["frame"]["mode"] == "scan", survey["config"]["frame"]

    # The collect relay through bin/vsdd, the dictated line with the real directory:
    # nothing configured on this project.
    collect_command = _materialise(collect_dump, [("-C /proj", "-C " + shlex.quote(str(project_dir)))])
    code, collected = _vsdd(root, *_words_of(collect_command))
    assert code == 0 and collected["state"] in ("nothing_configured", "collected"), collected

    # The register relay through bin/vsdd, the dictated payload run as the script sends it.
    register_command = _materialise(register_dump, [("-C /proj", "-C " + shlex.quote(str(project_dir)))])
    code, registered = _vsdd(root, *_words_of(register_command))
    assert code == 0 and registered["ok"] is True and registered["registered"] == 1, registered

    # One step record of the replayed lane work, stored the way the hook stores it: before the
    # close, whose rule reads it (A4). The two relays leave no record of their own.
    from vsdd.state import steps as steps_store

    steps_store.store_step(
        root,
        {"step": {"run": run_id, "workflow": "discover", "name": "synthesize", "subject": "",
                  "method": "discovery", "attempt": 1},
         "status": "done", "summary": "", "head": "", "artifacts": [], "gates": [],
         "data": {"candidates": [{"title": "Idea one", "summary": "s"}]}},
        "vsdd-factory:researcher", "",
        origin=shipped(run=run_id),  # the fence's form F1: a step of a shipped run
    )

    # The real checkpoint of the scan: the close rule reads no register record
    # (A4), so the word is never done — and the checkpoint itself ends the run.
    close_command = _materialise(close_dump, [
        ("r1", run_id),
        ("-C /proj", "-C " + shlex.quote(str(project_dir))),
    ])
    code, closed = _vsdd(root, *_words_of(close_command))
    assert code == 0, closed
    assert closed["status"] != "done", closed

    # The replayed scan answers its steps with the real run id and runs its whole
    # stage list: the lanes, the synthesis, the three scorers, the brief, the close.
    def step_reply(name: str, method: str, data: dict | None = None) -> dict:
        return {"step": {"run": run_id, "workflow": "discover", "name": name, "subject": "",
                         "method": method, "attempt": 1},
                "status": "done", "summary": "Sources: 2. Tools: none.", "head": "",
                "gates": [], "artifacts": [], "data": data or {}}

    scores = [{"idea": "C1", "dimension": dim, "evidence": "e", "value": 7}
              for dim in ("value", "alignment", "urgency", "feasibility", "effort", "novelty", "challenge")]
    dumped = _dump("scan", answers=[
        {"command": "survey discover", "result": survey},
        {"command": "discover collect", "result": collected},
        {"step": "research-market", "result": step_reply("research-market", "market-intel")},
        {"step": "research-competitors", "result": step_reply("research-competitors", "market-intel")},
        {"step": "synthesize", "result": step_reply("synthesize", "discovery",
                                                    {"candidates": [{"title": "Idea one", "summary": "s"}]})},
        {"step": "score-product-owner", "result": step_reply("score-product-owner", "score-ideas", {"scores": scores})},
        {"step": "score-architect", "result": step_reply("score-architect", "score-ideas", {"scores": scores})},
        {"step": "score-adversary", "result": step_reply("score-adversary", "score-ideas", {"scores": scores})},
        {"command": "idea register", "result": registered},
        {"step": "brief-ID-001", "result": step_reply("brief-ID-001", "discovery")},
        {"command": "checkpoint discover", "result": closed},
    ], args={}, scenario=DISCOVER_SCENARIO, tmp=tmp_path)
    assert dumped["error"] is None, str(dumped["error"])

    # Each relay line the replay dictated is the line the test ran: the survey bare, the
    # other three with the real directory and the real run id from the survey's answer.
    relayed = {c["label"]: (c["commands"] or [""])[0] for c in dumped["calls"]
               if c["agent_type"].endswith(":clerk")}
    assert relayed[next(k for k in relayed if k.endswith("· survey"))] == survey_dump
    for label, want in (("· collect", collect_command), ("· register", register_command), ("· close", close_command)):
        line = relayed[next(k for k in relayed if k.endswith(label))]
        assert shlex.split(line) == shlex.split(want), (label, line, want)

    labels = [c["label"] for c in dumped["calls"]]
    register_at = next(i for i, name in enumerate(labels) if name.endswith("· register"))
    score_last = max(i for i, name in enumerate(labels) if "· score-" in name)
    assert score_last < register_at, labels
    assert any("· brief-ID-001" in name for name in labels), labels
    assert dumped["result"]["ideas"][0]["title"] == "Idea one", dumped["result"]
    # The replayed scan's result is the checkpoint's word, whatever it was.
    assert dumped["result"]["status"] == closed["status"], dumped["result"]

    # Again (5.2, D8): the dictated payload registers once, and a second register is a duplicate.
    code, again = _vsdd(root, *_words_of(register_command))
    assert code == 0 and again["duplicates"] == 1 and again["registered"] == 0, again




def test_rp_assess_fixture_and_idea(tmp_path: Path) -> None:
    """A3: the spec's fixture — assess the brief, approve it, and the spec
    survey sees an open cycle; an idea assessed by replay dictates its survey
    line as the dump gives it and returns the checkpoint's answer as it was
    given."""
    from tests.unit import survey_plan_project

    # The assess survey line, dictated by the shipped script for an idea id.
    survey_dump = [c for c in _dumped_commands("assessIdea", scenario=DISCOVER_SCENARIO)
                   if c["label"].endswith("· survey")][0]["commands"][0]
    assert survey_dump == "vsdd survey discover --subject ID-007 --json", survey_dump

    root = survey_plan_project.make(tmp_path)
    key = survey_plan_project.caller_key(root, session="sess-rp-assess")

    code, out, err = survey_plan_project.vsdd(root, "survey", "discover", "--subject", "ID-007", "--json",
                                              key=key, tmp=tmp_path)
    assert code == 0, f"{out}\n{err}"
    survey = json.loads(out)
    assert survey["ok"] is True and survey["config"]["frame"]["mode"] == "assess", survey
    run_id = survey["run_id"]

    # The assess close opens the brief through the same code as checkpoint brief (D8).
    code, out, err = survey_plan_project.vsdd(root, "checkpoint", "discover", "--run", run_id, "--json",
                                              key=key, tmp=tmp_path)
    assert code == 0, f"{out}\n{err}"
    closed = json.loads(out)
    assert closed["status"] in ("needs_human", "done", "partial", "blocked"), closed

    # Approve the brief; the spec survey then sees an open cycle.
    survey_plan_project.approve_brief(root)
    code, out, err = survey_plan_project.vsdd(root, "survey", "spec", "--json", key=key, tmp=tmp_path)
    spec = json.loads(out)
    assert code == 0 and spec["ok"] is True, f"{out}\n{err}"

    # An idea assessed by replay: the replayed assessment answers its two steps with the
    # real run id, returns the synthesis summary, and the checkpoint's word as given.
    def step_reply(name: str, data: dict | None = None) -> dict:
        return {"step": {"run": run_id, "workflow": "discover", "name": name, "subject": "ID-007",
                         "method": "market-intel", "attempt": 1},
                "status": "done", "summary": "Go: the demand holds.", "head": "",
                "gates": [], "artifacts": [], "data": data or {}}

    dumped = _dump("assess", answers=[
        {"command": "survey discover", "result": survey},
        {"step": "research", "result": step_reply("research")},
        {"step": "synthesize", "result": step_reply("synthesize", {"recommendation": "go"})},
        {"command": "checkpoint discover", "result": {"ok": True, "error": "", "status": "needs_human",
                                                      "progress": True, "decisions": [], "next": {"kind": "human"}}},
    ], args={"mode": "assess", "subject": "ID-007"}, scenario=DISCOVER_SCENARIO, tmp=tmp_path)
    assert dumped["error"] is None, str(dumped["error"])
    assert dumped["result"]["status"] == "needs_human", dumped["result"]
    assert dumped["result"]["summary"] == "Go: the demand holds.", dumped["result"]
    # The replayed assessment dictates the dumped survey line, and its close carries the
    # real run id and directory the survey's answer gave the script.
    relayed = {c["label"]: (c["commands"] or [""])[0] for c in dumped["calls"]
               if c["agent_type"].endswith(":clerk")}
    survey_label = next(k for k in relayed if k.endswith("· survey"))
    close_label = next(k for k in relayed if k.endswith("· close"))
    assert relayed[survey_label] == "vsdd survey discover --subject ID-007 --json", relayed[survey_label]
    assert shlex.split(relayed[close_label]) == shlex.split(
        f"vsdd -C {shlex.quote(str(survey['project_dir']))} checkpoint discover --run {run_id} --json"), relayed[close_label]


def test_rp_assess_brief(tmp_path: Path) -> None:
    """5.4, A3: the brief assessment's survey line is exactly ``--subject brief``
    — the real survey takes that line and refuses the brief's path as a
    ``--subject`` (measured, exit 2) — and the replayed brief assessment
    dictates the same line while the brief's path rides the research prompt
    alone."""
    from tests.unit import survey_plan_project

    # The dictated survey line of the script's brief row.
    survey_dump = [c for c in _dumped_commands("assessBrief", scenario=DISCOVER_SCENARIO)
                   if c["label"].endswith("· survey")][0]["commands"][0]
    assert survey_dump == "vsdd survey discover --subject brief --json", survey_dump

    root = survey_plan_project.make(tmp_path)
    key = survey_plan_project.caller_key(root, session="sess-rp-brief")

    # The real survey takes the dictated line word for word.
    code, out, err = survey_plan_project.vsdd(root, "survey", "discover", "--subject", "brief", "--json",
                                              key=key, tmp=tmp_path)
    assert code == 0, f"{out}\n{err}"
    survey = json.loads(out)
    assert survey["ok"] is True and survey["config"]["frame"]["mode"] == "assess", survey
    run_id, project_dir = survey["run_id"], survey["project_dir"]

    # The raw path on the survey line is refused by the real tool: a break that
    # puts docs/brief.md there fails this test (WR-wf-spike-discover-7).
    code, out, err = survey_plan_project.vsdd(root, "survey", "discover", "--subject", "docs/brief.md", "--json",
                                              key=key, tmp=tmp_path)
    assert code != 0, f"the raw path rode --subject: {out}\n{err}"

    # The replayed brief assessment: steps answered, the brief's path on the prompt alone.
    def step_reply(name: str, data: dict | None = None) -> dict:
        return {"step": {"run": run_id, "workflow": "discover", "name": name, "subject": "docs/brief.md",
                         "method": "market-intel", "attempt": 1},
                "status": "done", "summary": "Go: the brief holds.", "head": "",
                "gates": [], "artifacts": [], "data": data or {}}

    dumped = _dump("assessBrief", answers=[
        {"command": "survey discover", "result": survey},
        {"step": "research", "result": step_reply("research")},
        {"step": "synthesize", "result": step_reply("synthesize", {"recommendation": "go"})},
        {"command": "checkpoint discover", "result": {"ok": True, "error": "", "status": "needs_human",
                                                      "progress": True, "decisions": [], "next": {"kind": "human"}}},
    ], args={"subject": "docs/brief.md"}, scenario=DISCOVER_SCENARIO, tmp=tmp_path)
    assert dumped["error"] is None, str(dumped["error"])
    assert dumped["result"]["status"] == "needs_human", dumped["result"]
    relayed = {c["label"]: (c["commands"] or [""])[0] for c in dumped["calls"]
               if c["agent_type"].endswith(":clerk")}
    survey_label = next(k for k in relayed if k.endswith("· survey"))
    close_label = next(k for k in relayed if k.endswith("· close"))
    assert relayed[survey_label] == "vsdd survey discover --subject brief --json", relayed[survey_label]
    assert shlex.split(relayed[close_label]) == shlex.split(
        f"vsdd -C {shlex.quote(str(project_dir))} checkpoint discover --run {run_id} --json"), relayed[close_label]
    research_prompt = next(c["prompt"] for c in dumped["calls"] if "· research #" in c["label"])
    assert "The brief to read: docs/brief.md." in research_prompt, research_prompt

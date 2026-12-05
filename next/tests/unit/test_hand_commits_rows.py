"""The survey, checkpoint and packet rows: the notice the survey writes,
the status section, the change log and the packet, and the blocked decision
a gate's noted refusal opens (plan widen/wave-6/hand-commits-1.md 3.3, 3.5;
1.4's rows 1, 5, 6 and No; T-NOTICE, T-GAP).

The survey and checkpoint answers are the real commands' — the story-ready
project of ``survey_build_project``, run through S1's dispatcher with the
template's environment (HOME in the project, a caller marker); the
no-network row runs through the real launcher, a child process, with a git
wrapper on its PATH (D6, RT P4).
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from tests.unit import hand_commits_project as hp
from tests.unit import survey_build_project as sbp
from tests.unit import story_progress
from tests.unit.survey_plan_project import caller_key
from tests.unit.state_fixtures import CYCLE

from vsdd.state import gitrun
from vsdd.state import handcommits as HC
from vsdd.state.surveys import row_hand_commits as RH

STORY = story_progress.STORY
WAVE = "w1"

LAUNCHER = (Path(__file__).resolve().parents[2]
            / "plugins" / "vsdd-factory" / "bin" / "vsdd")


def _survey(root, workflow, *extra, key=None):
    code, out, err = sbp.vsdd(root, "survey", workflow, *extra, "--json",
                              key=key or caller_key(root))
    return code, (json.loads(out) if out.strip() else {}), err


def _checkpoint(root, workflow, run_id, *extra, key=None):
    code, out, err = sbp.vsdd(root, "checkpoint", workflow, "--run", run_id,
                              *extra, "--json", key=key or caller_key(root))
    return code, (json.loads(out) if out.strip() else {}), err


def _child_survey(root, *args, environ):
    """The real launcher, a child process with the environment the test
    names — the only route that puts a PATH wrapper under the whole
    command (the in-process dispatcher's git children read the process's
    own environment, never the argument's)."""
    done = subprocess.run([str(LAUNCHER), "-C", str(root), *args],
                          capture_output=True, text=True, env=environ)
    return done.returncode, done.stdout, done.stderr


def _wrapper(tmp_path, real_git: str):
    """A git wrapper that logs every call and the network subcommands."""
    bin_dir = tmp_path / "git bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    log, net = tmp_path / "git-calls.log", tmp_path / "git-net.log"
    (bin_dir / "git").write_text(
        "#!/bin/sh\n"
        "for word in \"$@\"; do\n"
        "  case \"$word\" in ls-remote|fetch|push) printf '%s\\n' \"$word\""
        f" >> '{net}' ;; esac\n"
        "done\n"
        f"printf 'call\\n' >> '{log}'\n"
        f'exec "{real_git}" "$@"\n',
        encoding="utf-8",
    )
    (bin_dir / "git").chmod(0o755)
    return bin_dir, log, net


def _wave_world(tmp_path, *, commits: int = 1):
    """The story-ready project with a closed wave ``w0`` at the base and a
    teammate's commit (or several) on the target above it; ``w1`` stays
    open, the wave the surveys run in."""
    h = hp.make(tmp_path)
    sbp.plan_waves(h.root, {"w0": [STORY], WAVE: [STORY]}, cycle=h.cycle)
    hp.close_wave(h, "w0")
    hands = [hp.commit(h, {f"hand{n}.txt": f"{n}\n"},
                       f"teammate's commit {n}") for n in range(commits)]
    return h, hands


def _row_calls(monkeypatch, run_once):
    """Run ``run_once`` with the row's own git calls recorded (D6,
    WR-hand-commits-1-C1-2): the recorder stands on the gitrun seam every
    git call of the product takes (``_run``,
    :data:`gitrun.NETWORK_COMMANDS`) and is armed only while the hand-commit
    notice runs — the survey's row dispatch (``rows_after``) is wrapped so
    the row's own function is dressed in the armer — so it counts the row's
    own calls and nothing beside them: not the answer step's fetches, not
    another unit's remote read. Answers ``(seen, result)``: the argv words
    of every call it saw, and ``run_once``'s own answer."""
    from vsdd.state import surveys as surveys_pkg

    seen: list[list[str]] = []
    real_run = gitrun._run
    real_fn = RH._notice
    armed = [False]

    def _recording_run(cwd, args, **kwargs):
        if armed[0]:
            seen.append(["git", *(str(a) for a in args)])
        return real_run(cwd, args, **kwargs)

    def _armed_notice(ctx):
        armed[0] = True
        try:
            return real_fn(ctx)
        finally:
            armed[0] = False

    real_rows_after = surveys_pkg.rows_after

    def _rows_after(table, step):
        return [(name, _armed_notice if fn in (real_fn, _armed_notice)
                 else fn) for name, fn in real_rows_after(table, step)]

    monkeypatch.setattr(gitrun, "_run", _recording_run)
    monkeypatch.setattr(surveys_pkg, "rows_after", _rows_after)
    result = run_once()
    monkeypatch.undo()  # a second call in the same test patches afresh
    return seen, result


def _no_network_of_the_row(seen, where: str) -> None:
    """The row's own calls, alone (D6, RT P4): the recorder saw at least
    one git call — a recorder that sees nothing proves nothing — and none
    of the argv holds a network subcommand."""
    assert seen, f"{where}: the recorder saw no git call of the row's"
    reach = [one for one in seen
             if any(word in gitrun.NETWORK_COMMANDS for word in one)]
    assert not reach, f"{where}: the row called the network: {reach}"


# ----------------------------------------------------------- row 1: survey --


def test_survey(tmp_path, monkeypatch):
    """Row 1: ``vsdd survey <w>`` with a teammate's commit on the target:
    exit 0, ``hand_commits`` in the answer with the whole ids, the record
    with the count and the authors — no push from the whole command, and
    the row's own calls, counted in process at the gitrun seam, free of
    ls-remote, fetch and push (D6, RT P4,
    widen-hand-commits-1-r2-C1-3). Row 3: no remote, the record says
    ``off``; no hand commit, ``listed`` with nothing."""
    h, hands = _wave_world(tmp_path)
    base = hp._git(h.root, "rev-parse", "HEAD~1")
    hp.delivery(h, "S-9.01", merged_sha="", base=base)
    real_git = shutil_which()
    bin_dir, log, net = _wrapper(tmp_path / "wrapped", real_git)
    home = tmp_path / "home at survey"
    home.mkdir()
    environ = {
        "HOME": str(home),
        "VSDD_CALLER": caller_key(h.root),
        "PATH": f"{bin_dir}:{os.environ.get('PATH', '/usr/bin:/bin')}",
    }
    code, out, err = _child_survey(h.root, "survey", "wave", "--json",
                                   environ=environ)
    assert code == 0, err
    data = json.loads(out)
    listed = data.get("hand_commits")
    assert listed is not None
    assert [one["commit"] for one in listed] == hands
    assert listed[0]["author"] == "Bob Field"
    record = HC.noticed(h.root)
    assert record["state"] == "listed"
    assert record["count"] == len(hands)
    assert record["authors"] == {"Bob Field": len(hands)}
    assert record["branch"] == "develop"
    assert record["error"] == ""
    # The wrapper stood under the whole command: it saw git at work, and
    # no push. A whole child process cannot be judged word by word any
    # more (ORCH-69, widen-hand-commits-1-r2-C1-3): the survey makes
    # network calls of its own beside the row's, so the row's own calls
    # are counted in process, right below.
    assert log.exists() and log.read_text().count("call") >= 1, (
        "the git wrapper never ran: the test cannot hold")
    net_words = net.read_text().split() if net.exists() else []
    assert "push" not in net_words, net_words

    # The same world measured in process: the row's own calls, and only
    # them, hold no network subcommand in local mode either (D6, RT P4,
    # widen-hand-commits-1-r2-C1-3).
    seen_l, (code_l, _data_l, err_l) = _row_calls(
        monkeypatch, lambda: _survey(h.root, "wave"))
    assert code_l == 0, err_l
    record_l = HC.noticed(h.root)
    assert record_l["state"] == "listed"
    assert record_l["count"] == len(hands)
    _no_network_of_the_row(seen_l, "local mode, listed")

    # Row 3, no remote: the record is `off`, the key absent or the
    # base's empty seed.
    h2 = hp.make(tmp_path / "remoteless")
    sbp.plan_waves(h2.root, {"w0": [STORY], WAVE: [STORY]}, cycle=h2.cycle)
    hp.close_wave(h2, "w0")
    hp._git(h2.root, "remote", "remove", "origin")
    hp._git(h2.root, "config", "branch.develop.remote", "gone-remote")
    code, data, err = _survey(h2.root, "wave")
    assert code == 0, err
    assert not data.get("hand_commits")
    record = HC.noticed(h2.root)
    assert record["state"] == "off" and record["count"] == 0

    # Row 3, no hand commit on the target: `listed` with nothing — and the
    # row's own calls, recorded in process, hold no network subcommand in
    # local mode either (D6, WR-hand-commits-1-C1-2).
    h3 = hp.make(tmp_path / "quiet", cycle=CYCLE)
    sbp.plan_waves(h3.root, {"w0": [STORY], WAVE: [STORY]}, cycle=h3.cycle)
    base = hp.close_wave(h3, "w0")
    hp.delivery(h3, "S-9.01", merged_sha="", base=base)
    seen, (code, _data, _err) = _row_calls(
        monkeypatch, lambda: _survey(h3.root, "wave"))
    assert code == 0
    record = HC.noticed(h3.root)
    assert record["state"] == "listed" and record["count"] == 0
    assert record["commits"] == []
    _no_network_of_the_row(seen, "local mode")


def test_survey_pr_mode(tmp_path, monkeypatch):
    """In ``pr`` mode the head is the tracking ref's: a survey that fetched
    nothing lists nothing — the record is ``unreachable``, count 0, no
    authors or commits (RT P4), and the briefing stays silent; a survey
    whose answer's fetch moved the tracking ref to the head lists, the
    row's own calls counted in process and free of the network (D6,
    WR-hand-commits-1-C1-2: the test counts the row's own calls and
    nothing else)."""
    h, _hands = _wave_world(tmp_path)
    sbp.plan_waves(h.root, {"w0": [STORY], WAVE: [STORY]}, cycle=h.cycle)
    hp.close_wave(h, "w0")
    hp.commit(h, {"hand.txt": "x\n"}, "a teammate's commit")
    hp._git(h.root, "push", "-q", "origin", "develop")
    stale = tmp_path / "stale.git"
    hp._git(tmp_path, "init", "-q", "--bare", str(stale))
    hp._git(h.root, "remote", "set-url", "origin", str(stale))
    hp._git(h.root, "update-ref", "-d", "refs/remotes/origin/develop")
    from tests.unit._repo import set_keys

    set_keys(h.root, "delivery", mode="pr")
    seen, (code, data, err) = _row_calls(monkeypatch,
                                         lambda: _survey(h.root, "wave"))
    assert code == 0, err
    assert not data.get("hand_commits")
    record = HC.noticed(h.root)
    assert record["state"] == "unreachable"
    assert record["count"] == 0 and record["authors"] == {}
    assert record["commits"] == []
    _no_network_of_the_row(seen, "pr mode, the survey that fetched nothing")

    # The briefing prints nothing beside the unreachable problem.
    from vsdd.state import status_report

    obj = status_report.status(h.root)
    briefing = status_report.render(obj, "s", "startup")
    assert "Hand commits:" not in briefing
    problems = [p for p in obj["problems"]
                if p["code"] == "hand_unmeasured"]
    assert problems and "run a survey" in problems[0]["fix"]

    # The reviewer's case: a stale tracking ref this survey did not fetch,
    # holding a hand commit, with the answer's own fetch failing (the
    # origin an empty bare). The record zeroes: unreachable, no count, no
    # authors, no commits — a measurement this survey has is none (RT P4),
    # and the briefing stays silent.
    h4 = hp.make(tmp_path / "stale ref")
    sbp.plan_waves(h4.root, {"w0": [STORY], WAVE: [STORY]}, cycle=h4.cycle)
    base4 = hp.close_wave(h4, "w0")
    hp.delivery(h4, "S-9.01", merged_sha="", base=base4)
    hp.commit(h4, {"hand.txt": "x\n"}, "the pushed hand commit")
    hp._git(h4.root, "push", "-q", "origin", "develop")
    empty = tmp_path / "empty bare.git"
    hp._git(tmp_path, "init", "-q", "--bare", str(empty))
    hp._git(h4.root, "remote", "set-url", "origin", str(empty))
    set_keys(h4.root, "delivery", mode="pr")
    seen4, (code, data, err) = _row_calls(monkeypatch,
                                          lambda: _survey(h4.root, "wave"))
    assert code == 0, err
    assert not data.get("hand_commits"), data
    record = HC.noticed(h4.root)
    assert record["state"] == "unreachable", record
    assert record["count"] == 0 and record["authors"] == {}
    assert record["commits"] == []
    _no_network_of_the_row(seen4, "pr mode, the stale ref")
    obj = status_report.status(h4.root)
    briefing = status_report.render(obj, "s", "startup")
    assert "Hand commits:" not in briefing

    # A pr survey over the real origin: the answer's fetch moves the
    # tracking ref to the head in hand, and the row lists — the wrapper
    # seeing that one fetch, and no ls-remote and no push of the row's.
    real_git = shutil_which()
    bin_dir, log, net = _wrapper(tmp_path / "wrapped pr", real_git)
    home = tmp_path / "home at pr"
    home.mkdir()
    hp._git(h.root, "remote", "set-url", "origin", str(h.bare))
    hp._git(h.root, "fetch", "origin", "develop")
    environ = {
        "HOME": str(home),
        "VSDD_CALLER": caller_key(h.root),
        "PATH": f"{bin_dir}:{os.environ.get('PATH', '/usr/bin:/bin')}",
    }
    code, out, err = _child_survey(h.root, "survey", "wave", "--json",
                                   environ=environ)
    assert code == 0, err
    data = json.loads(out)
    assert "hand_commits" in data, data
    assert log.exists() and log.read_text().count("call") >= 1
    assert net.exists(), "the answer's fetch never ran: the test cannot hold"
    # A whole child process cannot be judged word by word any more: the
    # survey makes network calls of its own beside the row's since
    # survey-upkeep landed (the adoption's ls-remote of a pull request
    # merged outside the factory), and the answer steps' fetches are
    # another package's to change. The wrapper keeps what a whole process
    # can say — git ran at all, and no push; the row's own calls are
    # counted in process, at the two surveys above (D6,
    # WR-hand-commits-1-C1-2, ORCH-326).
    assert "push" not in net.read_text().split(), net.read_text()
    record = HC.noticed(h.root)
    assert record["state"] == "listed"


def shutil_which() -> str:
    import shutil

    found = shutil.which("git")
    assert found, "git is not on PATH"
    return found


def test_faults(tmp_path):
    """5.1 row 5, both ends: whatever rises in the notice, the survey's
    answer is the base's — exit 0, ``ok``, the ``hand_commits`` key absent
    or the base's empty seed — and the record says why. The fault
    record's own write is guarded: even with the record's folder a file
    the survey answers."""
    h, _hands = _wave_world(tmp_path)
    sbp.plan_waves(h.root, {"w0": [STORY], WAVE: [STORY]}, cycle=h.cycle)
    hp.close_wave(h, "w0")
    # The record's path is a file: the notice cannot be written, and the
    # fault record cannot either — the row answers all the same.
    hand_dir = h.root / ".factory" / "local" / "evidence" / "_hand"
    hand_dir.parent.mkdir(parents=True, exist_ok=True)
    hand_dir.write_text("not a directory", encoding="utf-8")
    code, data, err = _survey(h.root, "wave")
    assert code == 0, (data, err)
    assert data.get("ok") is True, data
    assert not data.get("hand_commits"), data
    hand_dir.unlink()

    # Anything the row meets on its way (here: a probe fault inside the
    # library call, monkeypatched in process): the record says why, the
    # answer stays the base's.
    def _probe(*a, **k):
        raise RuntimeError("a probe of the fault row")

    original_listing = HC.listing
    try:
        HC.listing = _probe
        code, data, err = _survey(h.root, "wave")
    finally:
        HC.listing = original_listing
    assert code == 0, (data, err)
    assert not data.get("hand_commits"), data
    record = HC.noticed(h.root)
    assert record["state"] == "unmeasured"
    assert "a probe of the fault row" in record["error"]


def test_notice_keeps_the_base_s_answer(tmp_path, monkeypatch):
    """The row keeps the base's answer for the key (5.1 row 5; ORCH-392):
    a fault inside the notice leaves a seeded ``hand_commits`` the base's
    own list, and leaves the key absent where the base had none; the
    fault record is written either way. Holds on every tree — the quiet
    legs of the survey cannot pin it, for on the unit's own tree the key
    is never seeded (team-claims seeds it, D33-5)."""
    from types import SimpleNamespace

    h = hp.make(tmp_path)

    def _probe(ctx):
        raise RuntimeError("the seeded key's probe")

    monkeypatch.setattr(RH, "_notice_measured", _probe)
    seeded = [{"commit": "a" * 40, "author": "Of The Base", "subject": "s"}]
    ctx = SimpleNamespace(root=h.root, cycle=h.cycle,
                          output={"head": "x", "hand_commits": seeded})
    RH._notice(ctx)
    assert ctx.output["hand_commits"] is seeded
    record = HC.noticed(h.root)
    assert record["state"] == "unmeasured"
    assert "the seeded key's probe" in record["error"]

    # A base that never carried the key: the fault leaves it absent.
    ctx = SimpleNamespace(root=h.root, cycle=h.cycle, output={"head": "x"})
    RH._notice(ctx)
    assert "hand_commits" not in ctx.output
    record = HC.noticed(h.root)
    assert record["state"] == "unmeasured"
    assert "the seeded key's probe" in record["error"]


# ------------------------------------------------------ row no: checkpoint --


def test_history(tmp_path):
    """Row no: a gate's noted refusal at the wave run's checkpoint opens
    ``blocked.<unit>`` with the reason ``environment``, and the checkpoint
    answers ``blocked``; the record of another run opens nothing; a
    decision the assessment already holds stands (the row never
    overwrites it)."""
    h, _hands = _wave_world(tmp_path)
    sbp.plan_waves(h.root, {"w0": [STORY], WAVE: [STORY]}, cycle=h.cycle)
    code, data, err = _survey(h.root, "wave")
    assert code == 0, err
    run_id = data["run_id"]
    assert run_id

    HC.refuse(h.root, run_id, "wave", WAVE,
              "history_rewritten: develop at abc no longer holds def: run "
              "git merge def on develop, then the command again")
    code, data, err = _checkpoint(h.root, "wave", run_id)
    assert data["status"] == "blocked", data
    assert data["decisions"], data
    assert data["decisions"][0]["id"] == f"blocked.{WAVE}"
    assert "history_rewritten" in HC.refused(h.root, run_id)

    # Another run: its checkpoint is quiet — a noted refusal is read by its
    # own run's checkpoint alone (5.2).
    code, data2, _err = _survey(h.root, "wave")
    run2 = data2["run_id"]
    code, data2, _err = _checkpoint(h.root, "wave", run2)
    assert data2["status"] != "blocked", data2

    # A decision the assessment holds is never overwritten (5.1): the row
    # answers only when the assessment's own decision is None. The refusal
    # noted here is this run's own, so it is the guard that spares the
    # standing decision — with a refusal of another run the row leaves
    # before the guard is read.
    HC.refuse(h.root, run2, "wave", WAVE, "the second run's own refusal")
    from types import SimpleNamespace

    from vsdd.state.surveys import row_hand_commits as RH

    standing = {"kind": "blocked", "unit": "w1"}
    assessed = {"decision": standing}
    ctx = SimpleNamespace(frame=SimpleNamespace(workflow="wave"),
                          assessed=assessed, subject=WAVE, run_id=run2,
                          root=h.root)
    RH._history(ctx)
    assert assessed["decision"] is standing


def test_another_run_s_refusal_opens_nothing(tmp_path):
    """``refused.json`` absent, not JSON, bytes that are not utf-8, or
    another run's: no decision (5.1; widen-hand-commits-1-r2-C1-1). Each
    case runs in a fresh world, so a prior decision of an earlier run
    cannot stand in for the row's answer."""
    from tests.unit._repo import set_keys

    for name in ("another run", "unreadable", "not utf-8"):
        h, _hands = _wave_world(tmp_path / name)
        set_keys(h.root, "delivery", mode="local")
        sbp.plan_waves(h.root, {"w0": [STORY], WAVE: [STORY]},
                       cycle=h.cycle)
        hp.close_wave(h, "w0")
        code, data, err = _survey(h.root, "wave")
        assert code == 0, err
        run_id = data["run_id"]
        path = (h.root / ".factory" / "local" / "evidence" / "_hand"
                / "refused.json")
        if name == "another run":
            HC.refuse(h.root, "r-other", "wave", WAVE,
                      "someone else's fault")
        elif name == "not utf-8":
            path.write_bytes(b'{"run": "\xff\xfe"}')
        else:
            path.write_text("{not json", encoding="utf-8")
        code, data, err = _checkpoint(h.root, "wave", run_id)
        # Every case asserts that the checkpoint finished with no decision
        # (widen-hand-commits-1-r2-C2-1): a case where the row dies on the
        # record is not the answer '' the row promises (5.1 row 7).
        assert code == 0, (name, err)
        assert data["ok"] is True, (name, data)
        assert data["status"] != "blocked", (name, data)


# -------------------------------------------------------------- the status --


def test_status(tmp_path, monkeypatch):
    """``SH``: the status key is ``null`` with no record; the record less
    ``commits`` with five authors at most, six authors cut with their
    ``authors_more``; the briefing's line for a listed count over 0; a
    record that does not read is the problem ``hand_unmeasured``; and the
    section never starts a process (D6)."""
    from vsdd.state import status_hand as SH
    from vsdd.state import status_report

    h = hp.make(tmp_path)
    obj = status_report.status(h.root)
    assert obj["hand_commits"] is None

    sbp.plan_waves(h.root, {"w0": [STORY], WAVE: [STORY]}, cycle=h.cycle)
    hp.close_wave(h, "w0")
    base = hp._git(h.root, "rev-parse", "HEAD")
    hp.delivery(h, "S-9.01", merged_sha="", base=base)
    hp.commit(h, {"hand.txt": "x\n"}, "teammate's commit")
    for n in range(3):
        hp.commit(h, {f"many{n}.txt": "x\n"}, f"teammate {n}",
                  author=(f"T{n}", f"t{n}@example.test"))
    _survey(h.root, "wave")
    obj = status_report.status(h.root)
    key = obj["hand_commits"]
    assert key["state"] == "listed" and key["count"] == 4
    assert "commits" not in key
    assert len(key["authors"]) <= 5
    briefing = status_report.render(obj, "sess", "startup")
    assert "Hand commits: 4 on develop" in briefing

    # The record gone: null again, no problem.
    (h.root / ".factory" / "local" / "evidence" / "_hand" / "noticed.json"
     ).unlink()
    obj = status_report.status(h.root)
    assert obj["hand_commits"] is None
    assert not [p for p in obj["problems"] if p["code"] == "hand_unmeasured"]

    # Six authors: the section keeps five, the count of the rest beside.
    h2 = hp.make(tmp_path / "six authors")
    sbp.plan_waves(h2.root, {"w0": [STORY], WAVE: [STORY]}, cycle=h2.cycle)
    base = hp.close_wave(h2, "w0")
    hp.delivery(h2, "S-9.01", merged_sha="", base=base)
    for n in range(6):
        hp.commit(h2, {f"a{n}.txt": "x\n"}, f"author {n}",
                  author=(f"A{n}", f"a{n}@example.test"))
    _survey(h2.root, "wave")
    obj = status_report.status(h2.root)
    key = obj["hand_commits"]
    assert key["count"] == 6
    assert len(key["authors"]) == 5 and key["authors_more"] == 1

    # A record present that cannot be read: null, and the problem names it
    # (5.1 row 6) — the remedy is the survey that writes it anew.
    notice = h2.root / ".factory" / "local" / "evidence" / "_hand" / "noticed.json"
    notice.write_text("{not json", encoding="utf-8")
    obj = status_report.status(h2.root)
    assert obj["hand_commits"] is None
    problems = [p for p in obj["problems"] if p["code"] == "hand_unmeasured"]
    assert problems and "run a survey" in problems[0]["fix"]
    assert status_report.render(obj, "s", "startup") .count("Hand commits:") == 0

    # The section never starts a process: no subprocess of any kind while
    # it reads its record (D6).
    def _no_processes(*a, **k):
        raise AssertionError("the status section started a process")

    monkeypatch.setattr(subprocess, "Popen", _no_processes)
    monkeypatch.setattr(subprocess, "run", _no_processes)
    monkeypatch.setattr(os, "system", _no_processes)
    key = SH.collect(h2.root, {})
    assert key["hand_commits"] is None
    assert SH.problems(h2.root, key) != []
    assert SH.brief({}, "sess") == []
    monkeypatch.undo()


def test_status_names_the_problem_when_unmeasured(tmp_path):
    """Any state but ``listed`` and ``off`` is the problem
    ``hand_unmeasured``, with the record's error and the survey as remedy;
    the briefing carries no hand line while the count is not over 0."""
    from vsdd.state import status_report

    h = hp.make(tmp_path)
    sbp.plan_waves(h.root, {"w0": [STORY], WAVE: [STORY]}, cycle=h.cycle)
    hp.close_wave(h, "w0")
    hp.commit(h, {"hand.txt": "x\n"}, "teammate's commit")
    hp._git(h.root, "push", "-q", "origin", "develop")
    stale = tmp_path / "stale.git"
    hp._git(tmp_path, "init", "-q", "--bare", str(stale))
    hp._git(h.root, "remote", "set-url", "origin", str(stale))
    hp._git(h.root, "update-ref", "-d", "refs/remotes/origin/develop")
    from tests.unit._repo import set_keys

    set_keys(h.root, "delivery", mode="pr")
    _survey(h.root, "wave")
    obj = status_report.status(h.root)
    problems = [p for p in obj["problems"] if p["code"] == "hand_unmeasured"]
    assert problems and "run a survey" in problems[0]["fix"]
    briefing = status_report.render(obj, "s", "startup")
    assert "Hand commits:" not in briefing


# ---------------------------------------------------------- packet, log -----


def test_packet(tmp_path):
    """Row 6: the release packet lists every hand commit of the cycle —
    the wave's own and the ones after it, the wave named where its
    perimeter covered one, the release's `spec-gap` beside it; with none,
    ``no hand commit``; with the listing impossible, the error."""
    h = hp.make(tmp_path)
    sbp.plan_waves(h.root, {"w0": [STORY], WAVE: [STORY]}, cycle=h.cycle)
    hp.close_wave(h, "w0")
    base = hp._git(h.root, "rev-parse", "HEAD")
    hp.delivery(h, "S-9.01", merged_sha="", base=base)
    assert HC.packet(h.root, h.cycle, {"_kind": "release"}) == \
        ["- no hand commit"]
    first = hp.commit(h, {"hand1.txt": "x\n"}, "the first teammate's commit")
    hp.close_wave(h, WAVE)  # w1's round covers `first`
    second = hp.commit(h, {"hand2.txt": "x\n"}, "the second teammate's commit")
    lines = HC.packet(h.root, h.cycle, {"_kind": "release"})
    assert lines == [
        f"- {first[:12]} Bob Field: the first teammate's commit ({WAVE})",
        f"- {second[:12]} Bob Field: the second teammate's commit (release)",
    ]

    # A wave packet: the wave's own range alone.
    wave_lines = HC.packet(h.root, h.cycle, {"_kind": "wave", "_unit": WAVE})
    assert wave_lines == [
        f"- {first[:12]} Bob Field: the first teammate's commit ({WAVE})",
    ]

    # A detail of another kind names no packet lines: quiet — a hub too,
    # whose one line is asked only of releases and waves.
    assert HC.packet(h.root, h.cycle, {"_kind": "story"}) == []
    assert HC.packet(h.root, h.cycle, {}) == []

    # The release perimeter's own spec-gap stands beside the release's
    # commit, keyed by the verify unit (D8, T-GAP); the wave's own beside
    # its covered commit. The id prints as the decisions hold it — one
    # `spec-gap.`.
    from tests.unit._repo import set_keys
    from vsdd.state import decisions as DC

    DC.decision_open(h.root, cycle=h.cycle, kind="spec-gap", subject="verify",
                     packet="the release packet's hand commit gap")
    lines = HC.packet(h.root, h.cycle, {"_kind": "release"})
    assert lines == [
        f"- {first[:12]} Bob Field: the first teammate's commit ({WAVE})",
        f"- {second[:12]} Bob Field: the second teammate's commit "
        f"(release; spec-gap.verify: open)",
    ], lines
    DC.decision_open(h.root, cycle=h.cycle, kind="spec-gap", subject=WAVE,
                     packet="the wave packet's hand commit gap")
    wave_lines = HC.packet(h.root, h.cycle, {"_kind": "wave", "_unit": WAVE})
    assert wave_lines == [
        f"- {first[:12]} Bob Field: the first teammate's commit "
        f"({WAVE}; spec-gap.{WAVE}: open)",
    ], wave_lines

    # In pr mode the head is the tracking ref's (D6): with the local branch
    # one commit ahead of it, the packet lists only the pushed commits.
    set_keys(h.root, "delivery", mode="pr")
    hp._git(h.root, "push", "-q", "origin", "develop")
    third = hp.commit(h, {"hand3.txt": "x\n"}, "the third teammate's commit")
    lines = HC.packet(h.root, h.cycle, {"_kind": "release"})
    assert len(lines) == 2, lines
    text = "\n".join(lines)
    assert first[:12] in text and second[:12] in text
    assert third[:12] not in text, lines
    set_keys(h.root, "delivery", mode="local")

    # A decision record the store cannot read is the mark `spec-gap: not
    # readable: <why>` on the line it would have marked (5.1 row 6), and
    # the packet faults no more than the mark.
    gap_record = (h.root / ".factory" / "cycles" / h.cycle / "decisions"
                  / "spec-gap.verify.json")
    gap_record.write_text("{not json", encoding="utf-8")
    lines = HC.packet(h.root, h.cycle, {"_kind": "release"})
    assert lines and all(one.startswith("- ") for one in lines), lines
    assert any("; spec-gap: not readable:" in one for one in lines), lines

    # The wave's own gap record unreadable as well: the walk's fault marks
    # every line that has no mark of its own — the wave's line in the wave
    # packet, and the wave's line in the release packet (5.1 row 6,
    # WR-hand-commits-1-6 part 4a: a wave's line loses its mark with
    # nothing said no more).
    wave_record = (h.root / ".factory" / "cycles" / h.cycle / "decisions"
                   / f"spec-gap.{WAVE}.json")
    wave_record.write_text("{not json", encoding="utf-8")
    waved = HC.packet(h.root, h.cycle, {"_kind": "wave", "_unit": WAVE})
    assert len(waved) == 1, waved
    assert waved[0].startswith(
        f"- {first[:12]} Bob Field: the first teammate's commit "
        f"({WAVE}; spec-gap: not readable: "), waved
    assert waved[0].endswith(")"), waved
    lines = HC.packet(h.root, h.cycle, {"_kind": "release"})
    wave_line = [one for one in lines if one.startswith(f"- {first[:12]}")]
    assert len(wave_line) == 1, lines
    assert f"({WAVE}; spec-gap: not readable:" in wave_line[0], lines


def test_the_packet_names_the_unreadable_round(tmp_path):
    """A wave closure whose rounds cannot be read is the packet's one
    fault line, naming the closure file and the key (5.1) — the wave's own
    commits are never quietly labelled by the release."""
    h = hp.make(tmp_path)
    sbp.plan_waves(h.root, {"w0": [STORY], WAVE: [STORY]}, cycle=h.cycle)
    hp.close_wave(h, "w0")
    base = hp._git(h.root, "rev-parse", "HEAD")
    hp.delivery(h, "S-9.01", merged_sha="", base=base)
    hp.commit(h, {"hand1.txt": "x\n"}, "the first teammate's commit")
    from vsdd.state.cycles import closure_update

    closure_update(h.root, h.cycle, "wave", WAVE,
                   lambda record: record.update({
                       "stages": {"gate-rX": {"state": "done",
                                              "sha": "5" * 40}},
                       "state": "closed",
                       "closed": "2026-12-02T08:00:00Z"}))
    lines = HC.packet(h.root, h.cycle, {"_kind": "release"})
    assert len(lines) == 1 and lines[0].startswith("- "), lines
    assert "wave.w1.json" in lines[0] and "gate-rX" in lines[0], lines
    waved = HC.packet(h.root, h.cycle, {"_kind": "wave", "_unit": WAVE})
    assert len(waved) == 1 and waved[0] == lines[0], waved


HUB_LINE = ("- hand commits of the members are listed by each member's gate "
            "and reviewed at no perimeter")


def test_the_packet_asks_the_promise(tmp_path, monkeypatch):
    """HC-6, the promise's own name on every tree: the packet asks
    ``vsdd.hub.is_hub`` — hub-state's module beside ``vsdd.state``, not
    inside it (hub-state 3.1, ORCH-393) — and gives it the project's
    configuration, not its root. A stand-in module answers here, so the
    leg runs on a tree with or without hub-state."""
    import sys
    import types

    h = hp.make(tmp_path)
    seen: list = []
    answer = [True]

    def is_hub(config):
        seen.append(config)
        return answer[0]

    stand_in = types.ModuleType("vsdd.hub")
    stand_in.is_hub = is_hub
    monkeypatch.setitem(sys.modules, "vsdd.hub", stand_in)
    assert HC.packet(h.root, h.cycle, {"_kind": "release"}) == [HUB_LINE]
    assert seen, "the packet did not ask vsdd.hub.is_hub"
    data = getattr(seen[0], "data", seen[0])
    assert isinstance(data, dict) and "project" in data, seen[0]
    # A detail of another kind stays quiet at a hub as anywhere.
    assert HC.packet(h.root, h.cycle, {"_kind": "story"}) == []
    # Where the promise answers no, the packet is the single project's.
    answer[0] = False
    assert HC.packet(h.root, h.cycle, {"_kind": "release"}) != [HUB_LINE]


def test_the_packet_at_a_hub(tmp_path):
    """HC-6, at the default, at a real hub of hub-state's own helper: one
    line says that no perimeter reviews the members' hand commits. Skips,
    naming hub-state, until its helper ``tests.unit.hub_project``
    imports."""
    hubp = pytest.importorskip("tests.unit.hub_project",
                               reason="hub-state: the hub's helper is a "
                                      "later unit's; the real hub waits "
                                      "for it")
    hub = hubp.make_hub(tmp_path)
    assert HC.packet(hub, CYCLE, {"_kind": "release"}) == [HUB_LINE]


def test_changelog(tmp_path):
    """HC-5: a line a hand commit of the whole cycle — the ones the last
    wave's round would cut, too — up to ``release.approved``; unmeasured,
    one line saying so; with ``repo``, ``[]``."""
    h = hp.make(tmp_path)
    sbp.plan_waves(h.root, {"w0": [STORY], WAVE: [STORY]}, cycle=h.cycle)
    hp.close_wave(h, "w0")
    base = hp._git(h.root, "rev-parse", "HEAD")
    hp.delivery(h, "S-9.01", merged_sha="", base=base)
    first = hp.commit(h, {"hand1.txt": "x\n"}, "the first teammate's commit")
    hp.close_wave(h, "w1")  # a closed wave after `first`: its round would
    # be the start of a last-wave range, cutting `first` out — it stands.
    second = hp.commit(h, {"hand2.txt": "x\n"}, "the second teammate's commit")
    lines = HC.changelog(h.root, h.cycle)
    assert lines == [
        f"- the first teammate's commit ({first[:12]}, by hand)",
        f"- the second teammate's commit ({second[:12]}, by hand)",
    ]

    # In pr mode the change log measures the tracking ref (D6): with the
    # local branch one push ahead of it, the log lists only the pushed
    # commits — the one after the push stays out.
    from tests.unit._repo import set_keys

    set_keys(h.root, "delivery", mode="pr")
    hp._git(h.root, "push", "-q", "origin", "develop")
    late = hp.commit(h, {"late.txt": "x\n"}, "the pushed-over commit")
    lines = HC.changelog(h.root, h.cycle)
    assert len(lines) == 2, lines
    assert all(late[:12] not in one for one in lines), lines
    set_keys(h.root, "delivery", mode="local")

    # A hand commit beyond the approval is not the change log's. The
    # pushed-over one stands before it, so it stays.
    approved = hp.commit(h, {"rel.txt": "x\n"}, "the approved commit")
    hp._git(h.root, "tag", "v1.0.0", approved)
    hp.release(h, commit=approved, approved=approved)
    lines = HC.changelog(h.root, h.cycle)
    assert lines == [
        f"- the first teammate's commit ({first[:12]}, by hand)",
        f"- the second teammate's commit ({second[:12]}, by hand)",
        f"- the pushed-over commit ({late[:12]}, by hand)",
    ]
    hp.commit(h, {"beyond.txt": "x\n"}, "after the approval")
    lines = HC.changelog(h.root, h.cycle)
    assert len(lines) == 3 and "after the approval" not in lines[0]
    # A hub: the members' change logs are their own.
    assert HC.changelog(h.root, h.cycle, repo="the hub") == []


def test_changelog_when_it_cannot_measure(tmp_path):
    """5.1: ``packet`` and ``changelog`` cannot list: the error as their
    one line."""
    h = hp.make(tmp_path)
    sbp.plan_waves(h.root, {"w0": [STORY], WAVE: [STORY]}, cycle=h.cycle)
    hp.close_wave(h, "w0")
    hp.commit(h, {"hand.txt": "x\n"}, "a teammate's commit")
    (h.root / ".factory" / "cycles" / h.cycle / "units" / "story.broken.json"
     ).write_text("{not json", encoding="utf-8")
    lines = HC.changelog(h.root, h.cycle)
    assert len(lines) == 1 and "story.broken.json" in lines[0]
    packet = HC.packet(h.root, h.cycle, {"_kind": "release"})
    assert len(packet) == 1 and "story.broken.json" in packet[0]


# --------------------------------------------- row 5: readable and spec_gap --


def test_readable(tmp_path):
    """Row 5: the adversary Reads ``hand.<12>.patch`` beside the evidence;
    the real hook runner allows it (the read-walls' judged call)."""
    from tests.hooks.runner_helpers import run_hook

    h, _hands = _wave_world(tmp_path)
    record = HC.entry(h.root, h.head, evidence="S-9.01")
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Read",
        "session_id": "sess-hand-commits",
        "cwd": str(h.root),
        "permission_mode": "default",
        "agent_type": "vsdd-factory:adversary",
        "agent_id": "adv-1",
        "tool_input": {"file_path": record["patch"]},
    }
    code, out, _err = run_hook(payload, "PreToolUse")
    assert code == 0, out
    assert "read-walls" not in out


def test_gap(tmp_path):
    """Row 5: a reviewer result of kind ``spec_gap`` opens
    ``spec-gap.<unit>`` through the real checkpoint (T-GAP; the existing
    mapping, exercised with the records in place)."""
    from vsdd.state import steps as steps_mod
    from vsdd.state.gate_evidence import evidence_dir

    h, _hands = _wave_world(tmp_path)
    sbp.plan_waves(h.root, {"w0": [STORY], WAVE: [STORY]}, cycle=h.cycle)
    code, data, err = _survey(h.root, "wave")
    assert code == 0, err
    run_id = data["run_id"]
    head = hp._git(h.root, "rev-parse", "HEAD")
    result = {
        "step": {"run": run_id, "name": "review-code-l1-p1",
                 "workflow": "wave", "subject": WAVE, "attempt": 1,
                 "method": "fix-findings"},
        "status": "blocked",
        "summary": "a specification gap",
        "head": head,
        "artifacts": [],
        "gates": [],
        "data": {},
        "blocked": {"kind": "spec_gap", "reason": "no contract"},
    }
    steps_mod.store_step(h.root, result, "adversary", head)
    _ = evidence_dir  # imported for the reader's ease, not used here

    code, data, err = _checkpoint(h.root, "wave", run_id)
    ids = [one["id"] for one in data.get("decisions", [])]
    assert f"spec-gap.{WAVE}" in ids, data

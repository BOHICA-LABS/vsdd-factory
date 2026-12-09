"""Round co-final-product-395: the close-out's last round on the proofs'
instrument, three entries in the same functions of tests/e2e/probe.py.

- ORCH-1973 (a major, the class of ORCH-1860 at the trunk's own seat):
  where the claude home's projects folder, or the project's folder that
  holds the session's folder, can be listed and NOT searched (mode r--),
  pathlib's ``is_dir`` answered `no folder` under Python 3.14 and 3.15
  where Python 3.11 raised -- the collection's answer turned on the
  interpreter, and a judge answered ok for a run it could not read. The
  two folder questions are asked by ``os.stat`` now, and raise under every
  supported interpreter alike (measured on the base: 3.14.10 and
  3.15.0rc3 answered 0 folders with no raise, 3.11.17 raised).
- ORCH-1859 (ruled (D1) and (D2)): the driver's own read of the attempt it
  has just run answers quietly, by one keyword ::collect leaves at its
  loud default, and the driver's command ends with one named sentence and
  a report where a file of the attempt cannot be read -- never by a
  traceback. The bases' shapes are the kept measures of the reports of
  rounds co-final-product-343 and co-final-product-377 (the driver plays:
  one fault a run, laid after the stand-in has written its world).
- co-final-product-377-C1-2: the same keyword's quiet at the capture
  walk's listing and at ::_session_folders' listings, the two seats
  ORCH-1860's landing made loud for the driver's own read too.

The collection is loud throughout: no judge passes a run it refused or
could not read, and no entry reads as a clean attempt where a file of it
could not be read. No proof leg is started here; a mode is laid only on a
folder the test's own world made and is given back in the test's finally."""

from __future__ import annotations

import io
import json
import os
import re
import shutil
import signal
import sys
from pathlib import Path

import pytest

from tests.e2e.proofs import brown_checks as BC
from tests.e2e.proofs import green_checks as GC
from tests.unit import test_proof_brown_checks as PB
from tests.unit import test_proof_green_checks as PG
from tests.unit.test_e2e_probe import Run, _good_plan, _no_caller_home  # noqa: F401

#: The guard's one sentence over the whole read, on the greenfield judge.
GUARD = "the run's attempts do not read"

#: The named sentence of (D2), the driver's end where a file of the attempt
#: it has just run stands and cannot be read.
UNREADABLE = "the attempt's records cannot be read: "


def _row(report: dict, name: str) -> dict:
    found = [one for one in report["checks"] if one["name"] == name]
    assert found, f"no row {name}: {report['checks']}"
    return found[0]


@pytest.fixture(scope="module")
def story_template(tmp_path_factory):
    """The loaded fixture, once; every driver play takes a copy (the shape
    of test_e2e_probe's ``template``)."""
    from tests.e2e.fixtures.load import load

    summary = load("story-ready", tmp_path_factory.mktemp("template") / "proj",
                   local=True)
    return Path(summary["directory"])


# --------------------------------------------------------------------------
# ORCH-1973: through the greenfield judge, the landed refused world with
# attempt 7's platform moved into a home whose projects folder, or whose
# project's folder, can be listed and not searched.


def _refused_world(tmp: Path) -> Path:
    return PG.world(tmp, refused={"attempts": [7]})


def _session_id_of(attempt: Path) -> str:
    """The attempt's session id, from its result.json (the play of the
    report of round co-final-product-377)."""
    result = json.loads((attempt / "result.json").read_text(encoding="utf-8"))
    return str(result.get("session_id", ""))


def _to_home(run: Path, tmp: Path):
    """Attempt 7's platform moved into a claude home's session folder; the
    home, the session's folder and the home's projects folder come back
    (the play of the report of round co-final-product-377)."""
    attempt = run / "attempt-7"
    home = tmp / "claude-home"
    folder = home / "projects" / "p1" / _session_id_of(attempt)
    folder.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(attempt / "platform"), str(folder))
    (attempt / "command.json").write_text(
        json.dumps({"claude_home": str(home)}), encoding="utf-8")
    return home, folder, home / "projects"


@pytest.mark.parametrize("place", ["project", "projects"])
def test_green_judge_raises_for_a_home_it_cannot_search(tmp_path, place):
    """The refused world read from a home whose project's folder, or whose
    projects folder, can be listed and not searched: the one guard answers,
    never ok -- on the base the answer turned on the interpreter (3.14 and
    3.15 answered ok and read the refusal in the session's transcript by
    nobody; 3.11 answered the guard)."""
    run = _refused_world(tmp_path / "w")
    _home, folder, projects = _to_home(run, tmp_path)
    victim = folder.parent if place == "project" else projects
    victim.chmod(0o400)
    try:
        report = GC.judge(run)
    finally:
        victim.chmod(0o755)
    assert not report["ok"], report["checks"]
    assert report["failed"] == ["record"]
    reason = _row(report, "record")["text"]
    assert reason.startswith(f"{GUARD}: "), reason
    assert "PermissionError" in reason, reason


# --------------------------------------------------------------------------
# ORCH-1973: the function itself, loud under every supported interpreter.


def _session_home(tmp: Path) -> tuple:
    home = tmp / "home"
    session = home / "projects" / "p1" / "sess-1"
    session.mkdir(parents=True)
    (session / "workflows").mkdir()
    (session / "workflows" / "wf.json").write_text("{}", encoding="utf-8")
    return home, session, home / "projects" / "p1", home / "projects"


def test_session_folders_raises_where_it_cannot_search(tmp_path):
    """A projects folder, or a project's folder, that can be listed and not
    searched leaves the question unanswerable: the question raises, under
    every supported interpreter alike (ORCH-1973) -- pathlib's ``is_dir``
    read it as `no folder` under 3.14 and 3.15."""
    from tests.e2e.probe import _session_folders

    home, session, project, projects = _session_home(tmp_path)
    projects.chmod(0o400)
    try:
        with pytest.raises(OSError):
            _session_folders(home, "sess-1")
    finally:
        projects.chmod(0o755)
    project.chmod(0o400)
    try:
        with pytest.raises(OSError):
            _session_folders(home, "sess-1")
    finally:
        project.chmod(0o755)
    assert _session_folders(home, "sess-1") == [session]


def test_session_folders_answers_the_no_folder_trio_quietly(tmp_path):
    """Absence, a dangling link and a file stay `no folder`, quiet under
    every supported interpreter (ORCH-1973: only a question that cannot be
    answered is a fault of the collection) -- and so does a link that
    leads back into itself, under projects and in a project's folder,
    where every file can be read (co-final-product-395-C1-2: the loud
    default raises nothing there either)."""
    from tests.e2e.probe import _session_folders

    home = tmp_path / "home"
    project = home / "projects" / "p1"
    project.mkdir(parents=True)
    (project / "a-file").write_text("x", encoding="utf-8")
    (project / "a-dangling").symlink_to(project / "nowhere")
    projects = home / "projects"
    (projects / "self-link").symlink_to(projects / "self-link")
    (project / "self-link").symlink_to(project / "self-link")
    assert _session_folders(home, "gone") == []
    assert _session_folders(home, "a-file") == []
    assert _session_folders(home, "a-dangling") == []
    assert _session_folders(home, "sess-1") == []
    assert _session_folders(home, "self-link") == []


def test_session_folders_quiet_reads_the_unsearchable_as_no_folder(tmp_path):
    """The driver's own read answers ``quiet``: a folder that cannot be
    searched is passed over there, as the base read it (ORCH-1859, D1;
    co-final-product-377-C1-2) -- while the loud default raises."""
    from tests.e2e.probe import _session_folders

    home, session, project, projects = _session_home(tmp_path)
    projects.chmod(0o400)
    try:
        assert _session_folders(home, "sess-1", quiet=True) == []
        with pytest.raises(OSError):
            _session_folders(home, "sess-1")
    finally:
        projects.chmod(0o755)
    project.chmod(0o400)
    try:
        assert _session_folders(home, "sess-1", quiet=True) == []
        with pytest.raises(OSError):
            _session_folders(home, "sess-1")
    finally:
        project.chmod(0o755)


# --------------------------------------------------------------------------
# ORCH-1859 (D2): the driver's command through tests/e2e/run.py::main with
# the tree's stand-in session, one fault a run. The worlds of the kept
# measures of the reports of rounds co-final-product-343 (payload000,
# events000, stderr000) and co-final-product-377 (home-other-project000,
# hooks-event000).


class _Play:
    """One whole run of the story driver's command; the stand-in's wrapper
    lays the fault after the stand-in has written its world and before the
    driver reads it."""

    def __init__(self, tmp_path, template, fault: str):
        self.fault = fault
        self.run = Run(tmp_path, template)
        self.A = self.run.dir / "attempt-1"
        self.home = self.run.claude_home
        self.done = self.run.dir / "laid.txt"
        lay = {
            "none": "",
            "payload000": f'/usr/bin/find "{self.A}/hooks" -name "*.json" '
                          "! -name '_meta.json' | /usr/bin/sort | /usr/bin/head -n 1",
            "events000": f'/usr/bin/find "{self.run.dir}/project/.factory/local/events" '
                         " -name '*.jsonl' | /usr/bin/sort | /usr/bin/head -n 1",
            "stderr000": f'/usr/bin/find "{self.A}" -maxdepth 1 -name stderr.txt '
                         "| /usr/bin/sort | /usr/bin/head -n 1",
            "home-other-project000": "",
            "hooks-event000": f'/usr/bin/find "{self.A}/hooks" -mindepth 1 -maxdepth 1 -type d '
                              "| /usr/bin/sort | /usr/bin/head -n 1",
        }[fault]
        if fault == "home-other-project000":
            other = self.home / "projects" / "aa-other"
            lay = (f'/bin/mkdir -p "{other}"\n'
                   f'/bin/chmod 000 "{other}"\n'
                   f'echo "{other}" >> "{self.done}"\n')
        elif lay:
            lay = (f'{lay} 2>/dev/null | while IFS= read -r p; do '
                   f'/bin/chmod 000 "$p" && echo "$p" >> "{self.done}"; done\n')
        self.run.bin.write_text(
            "#!/bin/sh\n"
            f'"{sys.executable}" -B '
            f'"{Path(__file__).resolve().parents[1] / "unit" / "fixtures" / "e2e" / "fake_claude.py"}" "$@"\n'
            "rc=$?\n" + lay + "exit $rc\n",
            encoding="utf-8")
        self.run.bin.chmod(0o755)
        self.plan = _good_plan("sess-driver-1", "wf_cfp343")
        self.plan.setdefault("event", {"type": "rule.ok", "rule": "lifecycle-log"})

    def run_main(self):
        from contextlib import redirect_stderr, redirect_stdout

        from tests.e2e.run import main

        argv = ["story", "--dir", str(self.run.dir),
                "--claude", str(self.run.bin),
                "--claude-home", str(self.home)]
        out_io, err_io = io.StringIO(), io.StringIO()
        plan_path = self.run.write_plan(self.plan, "attempt-plan.json")
        saved = os.environ.get("FAKE_CLAUDE_PLAN")
        os.environ["FAKE_CLAUDE_PLAN"] = str(plan_path)
        try:
            with redirect_stdout(out_io), redirect_stderr(err_io):
                code = main(argv)
        finally:
            if saved is None:
                os.environ.pop("FAKE_CLAUDE_PLAN", None)
            else:
                os.environ["FAKE_CLAUDE_PLAN"] = saved
        return code, out_io.getvalue() + err_io.getvalue()

    def give_back(self) -> None:
        if not self.done.is_file():
            return
        for line in self.done.read_text(encoding="utf-8").splitlines():
            path = Path(line)
            try:
                path.chmod(0o755 if path.is_dir() else 0o644)
            except OSError:
                pass

    def entry(self) -> dict:
        record = json.loads((self.run.dir / "run.json").read_text(encoding="utf-8"))
        return next(one for one in record["attempts"] if one["n"] == 1)

    def fault_report(self) -> dict:
        """The report of the attempt the play ran: attempt-1's own, where
        the driver writes it -- never the run directory's (or the run
        directory's own on a resume), which the stale evidence of
        co-final-product-395-C1-1 had it land at."""
        path = self.A / "report.json"
        if not path.is_file():
            raise AssertionError(f"no report.json stands at {path}")
        return json.loads(path.read_text(encoding="utf-8"))


def _alarm(_signum, _frame):
    raise TimeoutError("the play ran past 120 s")


@pytest.mark.parametrize("fault", ["none", "payload000", "events000", "stderr000",
                                   "home-other-project000", "hooks-event000"])
def test_the_drivers_command_ends_whatever_the_read_answers(tmp_path, story_template, fault):
    """The driver's command returns in every laid world, and the attempt's
    entry in run.json holds its origin verdict and its agent count as on
    the base (ORCH-1859 D1; co-final-product-377-C1-2). Where every file
    can be read, and where the driver's own read has already copied the
    platform (the other project's folder: the base's shape, its report the
    report of the checks), no fault sentence stands; where a file of the
    attempt cannot be read, a report that names the fault stands and the
    named sentence is printed (D2)."""
    play = _Play(tmp_path, story_template, fault)
    signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(120)
    try:
        code, out = play.run_main()
    finally:
        signal.alarm(0)
        play.give_back()
    entry = play.entry()
    assert "origin" in entry, (fault, entry)
    assert "agent_count" in entry, (fault, entry)
    assert code == 1, (fault, code, out[-300:])
    report = play.fault_report()
    if fault in ("none", "home-other-project000"):
        assert "fault" not in report, report
        assert UNREADABLE not in out, out[-300:]
    else:
        assert report["ok"] is False, report
        assert report["failed"] == ["records_unreadable"], report
        assert UNREADABLE in out, out[-300:]


@pytest.mark.parametrize("fault", ["payload000", "events000", "stderr000",
                                   "hooks-event000"])
def test_the_fault_report_names_the_file(tmp_path, story_template, fault):
    """The report says which file: the laid path stands in the report's
    fault sentence (the ruling's (D2): the report names the file)."""
    play = _Play(tmp_path, story_template, fault)
    signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(120)
    try:
        code, out = play.run_main()
    finally:
        signal.alarm(0)
        play.give_back()
    laid = sorted(line for line in
                  (play.done.read_text(encoding="utf-8").splitlines()
                   if play.done.is_file() else []) if line.strip())
    assert code == 1
    report = play.fault_report()
    assert any(name in report["fault"] for name in laid), (report, laid)


def _payload_lay(run_dir: Path, n: int) -> str:
    """The sh fragment that lays mode 000 on the first captured payload of
    attempt ``n``, recording the path in laid.txt for the finally."""
    target = run_dir / f"attempt-{n}" / "hooks"
    return (f'/usr/bin/find "{target}" -name "*.json" '
            f'! -name "_meta.json" | /usr/bin/sort | /usr/bin/head -n 1 '
            f'2>/dev/null | while IFS= read -r p; do '
            f'/bin/chmod 000 "$p" && echo "$p" >> "{run_dir}/laid.txt"; done\n')


def test_the_fault_report_lands_in_the_attempt_just_run(tmp_path, story_template):
    """A resume (co-final-product-395-C1-1): attempt 1 runs clean and its
    report stands; attempt 2's first captured payload then stands
    unreadable. The fault report is written to attempt-2 -- the attempt
    just run, the newest one on disk -- and attempt-1's own report is left
    byte for byte, where the evidence gathered before that attempt had the
    fault land in attempt-1 and overwrite it."""
    play = _Play(tmp_path, story_template, "none")
    signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(180)
    try:
        code_first, _out = play.run_main()
        first = play.A / "report.json"
        assert first.is_file(), "the clean first attempt keeps no report"
        before = first.read_bytes()
        # The second call's stand-in lays the fault on attempt-2's own
        # capture after the session has written it.
        play.run.bin.write_text(
            "#!/bin/sh\n"
            f'"{sys.executable}" -B '
            f'"{Path(__file__).resolve().parents[1] / "unit" / "fixtures" / "e2e" / "fake_claude.py"}" "$@"\n'
            "rc=$?\n" + _payload_lay(play.run.dir, 2) + "exit $rc\n",
            encoding="utf-8")
        play.run.bin.chmod(0o755)
        code_second, out = play.run_main()
    finally:
        signal.alarm(0)
        play.give_back()
    assert code_first == 1
    assert code_second == 1, out[-300:]
    assert first.read_bytes() == before, "attempt-1's report was overwritten"
    second = json.loads((play.run.dir / "attempt-2" / "report.json")
                        .read_text(encoding="utf-8"))
    assert second["failed"] == ["records_unreadable"], second
    assert UNREADABLE in out, out[-300:]


def test_the_tier_reads_the_fresh_fault_run(tmp_path, story_template):
    """The tier's measures over the fresh payload000 run: the fault report
    stands in attempt-1 -- the attempt just run -- so the tier reads
    failed ['records_unreadable'] (co-final-product-395-C1-1), where a
    report under the run directory left the try recorded as failed [] with
    no cause."""
    play = _Play(tmp_path, story_template, "payload000")
    signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(180)
    try:
        code, _out = play.run_main()
    finally:
        signal.alarm(0)
        play.give_back()
    assert code == 1
    from tests.e2e.tier import _measures

    measured = _measures(play.run.dir, 0.0)
    assert measured["failed"] == ["records_unreadable"], measured


# --------------------------------------------------------------------------
# The bound: no judge passes a run it refused or could not read. The
# brownfield judge's guard on the payload's seat, and the collection's loud
# capture walk -- both as round co-final-product-377's report measured them,
# unmoved by this round's keyword.


def test_brown_judge_names_a_collection_fault(tmp_path):
    """The brownfield judge's landed world with one captured payload of mode
    000: the judge answers its guard, never ok -- the collection's payload
    loop stays loud under the driver's keyword."""
    world, _mark = PB.world1(tmp_path / "b")
    run = world.run_dir
    payload = next(path for path in sorted((run / "attempt-2" / "hooks").rglob("*.json"))
                   if path.name != "_meta.json")
    payload.chmod(0o000)
    try:
        report = BC.judge(run)
    finally:
        payload.chmod(0o644)
    assert not report["ok"], report["checks"]
    text = _row(report, "record")["text"]
    assert "cannot be read" in text, text
    assert "[Errno 13] Permission denied" in text, text


#: Where a tool that an sh fragment names by its path stands on BOTH systems
#: the suite runs on (ORCH-2156). The source: macOS keeps these under its
#: bin folder at the root (its own listing of that folder), and Linux's
#: folder of that name is a link to the one under usr, so it holds them too;
#: both systems hold the second set under usr. chmod and mkdir are of the
#: first set: named under usr they stand on Linux alone, and on a macOS leg
#: the fragment failed at that word and the fault was never laid.
TOOLS_ON_BOTH = {
    "bin": frozenset("bash cat chmod cp date dd df echo expr hostname kill link ln ls mkdir mv "
                     "ps pwd realpath rm rmdir sh sleep stty sync test unlink".split()),
    "usr/bin": frozenset("awk basename cut dirname env find grep head id sed sort stat tail "
                         "tee touch tr uniq wc xargs".split()),
}
_TOOL_PATH = re.compile(r"(?<![\w./$}-])/(usr/bin|bin)/([A-Za-z0-9_.-]+)")


def test_a_tool_named_by_its_path_stands_there_on_both_systems():
    """Every tool this file and test_e2e_probe.py name by a path under one
    of the two tool folders is named where Linux and macOS both hold it, and
    stands there on the machine that runs the test (ORCH-2156: a fault laid
    by a tool macOS keeps elsewhere is never laid, and ten tests of this
    file read red on a macOS leg while every Linux leg read green)."""
    here = Path(__file__).resolve().parent
    named = []
    for name in ("test_co_final_product_395_round.py", "test_e2e_probe.py"):
        lines = (here / name).read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines, 1):
            named += [(name, number, folder, tool) for folder, tool in _TOOL_PATH.findall(line)]
    assert {tool for _n, _l, _f, tool in named} >= {"chmod", "mkdir", "find", "sh"}, named
    wrong = [one for one in named if one[3] not in TOOLS_ON_BOTH[one[2]]]
    assert not wrong, wrong
    gone = [one for one in named if not Path(f"/{one[2]}/{one[3]}").exists()]
    assert not gone, gone

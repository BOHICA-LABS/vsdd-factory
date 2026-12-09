"""ORCH-1860, round co-final-product-377-1: where a folder of the claude
home or of the hook capture cannot be listed, or an event's folder of the
capture is a link, the collection read nothing there and raised nothing,
and a judge could pass a run that holds a refusal -- the class of
ORCH-1716 at two seats beside the platform's view, graded major by the
orchestrating session's word on the report of co-final-product-343: a
judge that answers ok for a run it could not read.

The red-first worlds, the report's play laid on the landed worlds and
played through both judges:

- the greenfield judge's refused world with attempt 7's platform moved
  into a claude home whose project's folder -- or whose projects folder --
  is of mode 000: the one guard answers ``the run's attempts do not read``
  (the base answers ok, "0 prompts in the wave session", and a refusal in
  the session's transcript is read by nobody);
- the brownfield judge's landed world with the event's folder of attempt 2
  of mode 000: the guard's sentence names the fault -- on the base the
  payload loop reads the folder as if it held nothing and the judge
  answers ``verify_delta`` instead;
- the same event's folder a link to a folder beside it: the payload is
  read through the link and the judge keeps its answer -- on the base
  ``rglob`` entered no link.

Nothing here starts a session: the worlds are the landed builders', played
in the process. A fault of mode 000 is laid on a folder the test made
itself, under the test's own temporary directory, and is undone before the
test ends."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from tests.e2e.proofs import brown_checks as BC
from tests.e2e.proofs import green_checks as GC
from tests.unit import test_proof_brown_checks as PB
from tests.unit import test_proof_green_checks as PG

#: The guard's one sentence over the whole read, on the greenfield judge.
GUARD = "the run's attempts do not read"


def _row(report: dict, name: str) -> dict:
    found = [one for one in report["checks"] if one["name"] == name]
    assert found, f"no row {name}: {report['checks']}"
    return found[0]


def _session_id_of(attempt: Path) -> str:
    """The attempt's session id, from its result.json; an attempt the
    platform left no readable id for is given one in place, as the report's
    play gave it."""
    path = attempt / "result.json"
    result = json.loads(path.read_text(encoding="utf-8"))
    given = str(result.get("session_id", ""))
    if given:
        return given
    result["session_id"] = "sid-co-final-product-377"
    path.write_text(json.dumps(result), encoding="utf-8")
    return str(result["session_id"])


def _refused_world(tmp: Path) -> Path:
    """The landed greenfield world with the refusal in attempt 7."""
    return PG.world(tmp, refused={"attempts": [7]})


def _to_home(run: Path, tmp: Path) -> tuple[Path, Path, Path]:
    """Attempt 7's platform folder moved into a claude home's session folder
    (the report's ``to_home``): the home, the session folder and the home's
    ``projects`` folder come back. The two faults are laid on two different
    folders: the project's folder, ``folder.parent``
    (``<home>/projects/p1``), and the projects folder itself
    (``<home>/projects``), the third value -- it used to be
    ``folder.parent``, so the case [projects] laid the fault on the
    project's folder again (co-final-product-377-C1-1)."""
    attempt = run / "attempt-7"
    home = tmp / "claude-home"
    folder = home / "projects" / "p1" / _session_id_of(attempt)
    folder.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(attempt / "platform"), str(folder))
    (attempt / "command.json").write_text(
        json.dumps({"claude_home": str(home)}), encoding="utf-8")
    return home, folder, home / "projects"


@pytest.mark.parametrize("place", ["project", "projects"])
def test_green_judge_raises_for_an_unlistable_home(tmp_path, place):
    """refused7 with the platform read from a claude home whose project's
    folder, or whose projects folder, cannot be listed: the one guard
    answers, never ok -- the base answered ok and read the refusal in the
    wave's transcript by nobody."""
    run = _refused_world(tmp_path / "w")
    _home, folder, projects = _to_home(run, tmp_path)
    victim = folder.parent if place == "project" else projects
    victim.chmod(0o000)
    try:
        report = GC.judge(run)
    finally:
        victim.chmod(0o755)
    assert not report["ok"], report["checks"]
    assert report["failed"] == ["record"]
    reason = _row(report, "record")["text"]
    assert reason.startswith(f"{GUARD}: "), reason
    assert "PermissionError" in reason, reason


def test_brown_judge_names_an_unlistable_event_folder(tmp_path):
    """The brownfield judge's landed world with the event's folder of
    attempt 2 of mode 000: the judge's one guard names the fault, never ok
    by what is left -- the base read the folder as if it held nothing and
    answered ``verify_delta``."""
    world, _mark = PB.world1(tmp_path / "b")
    run = world.run_dir
    event = run / "attempt-2" / "hooks" / "PreToolUse"
    event.chmod(0o000)
    try:
        report = BC.judge(run)
    finally:
        event.chmod(0o755)
    assert not report["ok"], report["checks"]
    text = _row(report, "record")["text"]
    assert "cannot be read" in text, text
    assert "[Errno 13] Permission denied" in text, text


def test_brown_judge_reads_the_linked_event_folder(tmp_path):
    """The event's folder of attempt 2 a link to a folder beside it: the
    collection reads the payload through the link, as the copy copies it,
    and the judge keeps its own answer -- the base's ``rglob`` entered no
    link (the report's fn-capture measure: payloads 0 where the reference
    reads 1), so no payload stands at the link's path."""
    from tests.e2e.probe import collect

    world, _mark = PB.world1(tmp_path / "b")
    run = world.run_dir
    event = run / "attempt-2" / "hooks" / "PreToolUse"
    beside = run / "attempt-2" / "hooks" / "PreToolUse-beside"
    shutil.move(str(event), str(beside))
    event.symlink_to(beside, target_is_directory=True)
    evidence = collect(run, copy=False)
    payloads = next(one for one in evidence.attempts
                    if one.n == 2).payloads
    # the payload at the link's path AND at its own path, as the copy's
    # copytree writes it (co-final-product-343-C1-1)
    assert len(payloads) == 2, payloads
    report = BC.judge(run)
    assert report["ok"], report["checks"]
    assert _row(report, "record")["text"] == "the record is a brownfield run's"

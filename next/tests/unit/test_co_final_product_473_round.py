"""The close-out round co-final-product-473: the two places where ``vsdd
status`` names a step that does not do what it says, measured red first on
the base f19edc82 through the real launcher (2026-12-11), and the cells that
hold the cure.

ORCH-2393 (part 2 of co-final-product-451-C2-1): while a claim loss stands,
the status's ``uncommitted_state`` line named the lost run's own record with
the fix ``run /vsdd-factory:status --fix`` — but the flush's repair holds
that very path back (``vsdd/state/commits.py::`` ``_lost_claim_paths``), so
typed as printed it answered exit 0, left the record untracked and both
lines standing (measured: the kept s09 world, m1 of the round); and the
``claim_lost`` line's fix named a take that answers ``no claim stands`` for
a scope no clone holds. The cure: the held-back paths are left to the
``claim_lost`` line, and the free scope's fix names the workflow's start.

ORCH-2328 with co-final-product-451-r2-C1-3 (the ruled way, no signal): the
status's ``jobs_running`` line named ``vsdd env stop ends them`` for every
running record, and ``env stop`` ends records of kind ``product`` only —
a release's detached kind-``job`` worker stayed alive behind it (measured:
the m2 play, a kind-``job`` record of ``run_sleep``, ``vsdd env stop``
answers ``no product was stopped`` and the record stays running). The cure
names what the code does: the command typed again joins the same job; the
worker ends when its work ends or its limit passes; ``vsdd status --fix``
prunes the records. ``env stop`` itself is not changed.

The narrow build pass co-final-product-491-r2 adds the cells behind those:
the status's uncommitted_state check lays the records of its second git
listing (``git status --porcelain=v1 -z``) to the printed lines by their
paths, never by their place (ORCH-2453), and where the two listings cannot
be laid the call reads the closed answer for every caller that carries a
key, the row that admits the holdout included (ORCH-2480).

The narrow third pass co-final-product-491-r3 adds the last cells: the
laying takes a record of its own paths for every printed line, counted
(two lines of one path each take a record of their own, ORCH-2497), and
a path field is read by the ASCII blank alone, nothing of a name taken
away but what git itself wrote round the field (ORCH-2498, ORCH-2491).
Cells T6 to T9 below play the four admitted worlds on the landed
builders, the second listing never stubbed, and hold the base's answer
word for word for the keyed callers and the call with no key and no
terminal; the cell of the second ruling's (W2) holds, in the stubbed
world of the staged deletion, that a record taken is never taken again.
"""

from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path

from tests.unit._repo import make_project, set_keys

__all__: list[str] = []


_OBJ = {"locks": [], "next": {}}

#: The base fix of the jobs_running line, kept for the records of kind
#: ``product`` byte for byte (the bound of the ruling).
_PRODUCT_FIX = "vsdd env stop ends them; vsdd status --fix prunes the records"


def _job_record(root: Path, key: str, *, kind: str) -> None:
    store = root / ".factory" / "local" / "jobs"
    store.mkdir(parents=True, exist_ok=True)
    record = {
        "v": 1,
        "kind": kind,
        "key": key,
        "state": "running",
        "command": "env",
        "subject": "S-9.01",
        "commit": "",
        "session_id": "cell-session",
    }
    (store / f"{key}.json").write_text(json.dumps(record), encoding="utf-8")


def _problems(root: Path) -> list[dict]:
    from vsdd.state.status_checks import checks

    return checks(root, dict(_OBJ), None)


def _claim_problems(root: Path) -> list[dict]:
    """The claims section's problems (the ``claim_lost`` lines are this
    section's, beside the core checks the object carries)."""
    from vsdd.state.status_claims import problems

    return problems(root, {})


def _one(problems: list[dict], code: str) -> list[dict]:
    return [p for p in problems if p.get("code") == code]


def _team_project(tmp_path: Path, *, units_placeholder: bool = True,
                  team: bool = True, lost: bool = True):
    """The in-process world of the loss cells: a real project, team use on,
    one never-committed unit record under the covers of a claim the flush
    row reports lost with no holder, the way the kept s09 world has it
    (the landed cell test_a_lost_claim_leaves_the_units_record_off_the_remote
    plays the same world through the real launcher). With
    ``units_placeholder`` left false the tracked placeholder of
    ``cycles/c-1/units`` is left out, so the record's own folder is
    untracked and git prints ``?? cycles/c-1/units/`` alone. The bound's
    cells are the same world with no loss standing: ``lost`` left false
    writes no lost entry (team use on), and ``team`` left false leaves team
    use off (the lost entry is written all the same)."""
    from vsdd.state.claims_sync import write_flush_row
    from vsdd.state.store import write_record

    root = make_project(tmp_path)
    if team:
        set_keys(root, "team", enabled=True)
    # the state worktree's own factory.toml change is committed, and the
    # record's folders are held by tracked placeholder files, so git spells
    # every untracked path in full and no untracked directory collapses the
    # listing (the s09 world's porcelain names the record whole)
    folders = ["cycles/c-1/decisions"]
    if units_placeholder:
        folders.insert(0, "cycles/c-1/units")
    keeps = [folder + "/.keep" for folder in folders]
    for folder in folders:
        (root / ".factory" / folder).mkdir(parents=True, exist_ok=True)
        (root / ".factory" / folder / ".keep").write_text("", encoding="utf-8")
    subprocess.run(
        ["git", "-C", str(root / ".factory"), "add", "-f", "factory.toml",
         *keeps],
        capture_output=True, text=True, timeout=60, check=True)
    subprocess.run(
        ["git", "-C", str(root / ".factory"), "-c", "user.name=vsdd-factory",
         "-c", "user.email=vsdd-factory@example.invalid", "commit", "-qm",
         "cell: team on"],
        capture_output=True, text=True, timeout=60, check=True)
    unit = root / ".factory" / "cycles" / "c-1" / "units" / "story.S-1.01.json"
    record = {"schema": 1, "workflow": "story", "subject": "S-1.01",
              "cycle": "c-1", "state": "open", "stages": {}}
    write_record(unit, record, cap=4000, schema="closure-record")
    if lost:
        write_flush_row(root, lambda row: row.update(
            {"lost": [{"scope": "story.S-1.01", "cycle": "c-1",
                       "commit": "0" * 40, "by": "Hand", "holder": "",
                       "at": ""}]}))
    return root, unit


# ------------------------------------------- the jobs_running line (ORCH-2328) ---


def test_the_jobs_line_names_what_ends_a_kind_job_record(tmp_path: Path):
    """The jobs_running fix names what the code does for a record of kind
    ``job`` — the command typed again joins the same job, the worker ends
    when its work ends or its limit passes, ``vsdd status --fix`` prunes the
    records — and no longer names ``vsdd env stop`` for it, which ends
    records of kind ``product`` only (measured on the base through the real
    launcher: ``vsdd env stop`` answers ``no product was stopped`` and the
    kind-``job`` record stays running)."""
    root = make_project(tmp_path)
    _job_record(root, "0123456789abcdef", kind="job")
    named = _one(_problems(root), "jobs_running")
    assert named, "the running kind-job record is not named"
    fix = named[0]["fix"]
    assert "env stop" not in fix, fix
    assert "joins the same job" in fix, fix
    assert "work ends" in fix and "limit passes" in fix, fix
    assert "vsdd status --fix prunes the records" in fix, fix


def test_the_products_line_keeps_the_base_fix(tmp_path: Path):
    """A record of kind ``product`` is told the base line byte for byte: a
    product a session started is stopped exactly as today."""
    root = make_project(tmp_path)
    _job_record(root, "0123456789abcde1", kind="product")
    named = _one(_problems(root), "jobs_running")
    assert named and named[0]["fix"] == _PRODUCT_FIX, named


def test_a_mixed_store_names_one_line_a_kind(tmp_path: Path):
    """A kind-``product`` record and a kind-``job`` record running beside
    each other are named one line a kind: the product's line keeps the base
    fix, the job's line names what ends a job."""
    root = make_project(tmp_path)
    _job_record(root, "0123456789abcde2", kind="product")
    _job_record(root, "0123456789abcde3", kind="job")
    named = _one(_problems(root), "jobs_running")
    assert len(named) == 2, named
    fixes = {p["fix"] for p in named}
    assert fixes == {
        _PRODUCT_FIX,
        "the command typed again joins the same job; the worker ends when "
        "its work ends or its limit passes; vsdd status --fix prunes the "
        "records",
    }, named


def test_the_played_jobs_line_names_no_env_stop(tmp_path: Path):
    """The played cell of the jobs line (ORCH-2328): a real kind-``job``
    worker of ``run_sleep`` started through ``gates.jobs.attach``, the
    status through the real launcher while it runs — the fix the status
    prints names what the code does and no ``env stop``; then the worker
    ends when its work ends, read from the records and from ``/bin/ps``,
    never by a signal."""
    root = make_project(tmp_path)
    from vsdd.gates.jobs import JobSpec, attach, list_jobs

    spec = JobSpec(command="env", subject="S-9.01", commit="",
                   work="vsdd.gates.jobs:run_sleep", args={"seconds": 8},
                   error_shape={}, session_id=f"cell-{tmp_path.name}",
                   limit_seconds=600)
    attach(root, spec, wait=2, retry="cell-473")
    deadline = time.monotonic() + 30.0
    running = []
    while time.monotonic() < deadline:
        running = [j for j in list_jobs(root)
                   if j.get("kind") == "job" and j.get("state") == "running"]
        if running:
            break
        time.sleep(0.5)
    assert running, "the worker did not start: the line is not played"
    pids = sorted({int(j["pid"]) for j in running if j.get("pid")})
    bin_dir = tmp_path / "uvbin"
    bin_dir.mkdir(exist_ok=True)
    import shutil

    uv = shutil.which("uv")
    assert uv, "uv is not on the PATH: the launcher cell cannot be played"
    os.symlink(Path(uv).resolve(), bin_dir / "uv")
    launcher = Path(__file__).resolve().parents[2] / "plugins" \
        / "vsdd-factory" / "bin" / "vsdd"
    from tests.unit.caller_markers import write as marker_write

    env = dict(os.environ)
    env["PATH"] = os.pathsep.join([str(bin_dir), "/usr/bin", "/bin"])
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env.pop("VSDD_CALLER", None)
    child_env = dict(env)
    child_env["VSDD_CALLER"] = marker_write(root, session_id="cell-status")
    seen = subprocess.run(
        [str(launcher), "-C", str(root), "status", "--json"],
        capture_output=True, text=True, timeout=300, env=child_env)
    assert seen.returncode == 0, (seen.stdout or "")[-400:] + (seen.stderr or "")[-200:]
    data = json.loads(seen.stdout or "{}")
    named = [p for p in (data.get("problems") or [])
             if p.get("code") == "jobs_running"]
    assert named, data
    assert all("env stop" not in p.get("fix", "") for p in named), named
    # the worker ends when its work ends (the run_sleep of 8 seconds)
    deadline = time.monotonic() + 90.0
    states = ["running"]
    while time.monotonic() < deadline:
        states = [str(j.get("state", "")) for j in list_jobs(root)
                  if j.get("kind") == "job"]
        if states and all(state != "running" for state in states):
            break
        time.sleep(2.0)
    assert states and all(state != "running" for state in states), states
    for pid in pids:
        ps = subprocess.run(["/bin/ps", "-p", str(pid), "-o", "args="],
                            capture_output=True, text=True, timeout=30)
        assert str(tmp_path) not in (ps.stdout or ""), (pid, ps.stdout)


# ------------------------- the lines while a loss stands (ORCH-2393, part 2) ---


def test_a_lost_claims_record_is_left_to_the_claim_lost_line(tmp_path: Path):
    """Behind a loss, the record the flush's own selection holds back
    (``commits._lost_claim_paths``, read, not changed) is the claim_lost
    line's: the uncommitted_state line does not name it and names no repair
    that leaves the record. Measured on the base (m1, the kept s09 world
    through the real launcher): ``vsdd status --fix`` typed as printed
    answered exit 0 and left the record untracked, both lines standing
    again."""
    root, unit = _team_project(tmp_path)
    uncommitted = _one(_problems(root), "uncommitted_state")
    for problem in uncommitted:
        assert unit.relative_to(root / ".factory").as_posix() \
            not in problem.get("text", ""), problem
    lost = _one(_claim_problems(root), "claim_lost")
    assert lost, "the loss itself is not named"


def test_the_line_still_names_the_paths_the_selection_does_not_hold(
        tmp_path: Path):
    """Paths the lost-claim selection does not hold back stay the
    uncommitted_state line's, beside the held-back record's leave: the
    unheld change is named, and where every named change is a decision
    record the remedy is the repair alone, as the base spells it."""
    root, unit = _team_project(tmp_path)
    decision = root / ".factory" / "cycles" / "c-1" / "decisions" / "note.json"
    decision.parent.mkdir(parents=True, exist_ok=True)
    decision.write_text("{}", encoding="utf-8")
    problems = _problems(root)
    uncommitted = _one(problems, "uncommitted_state")
    assert len(uncommitted) == 1, problems
    text = uncommitted[0].get("text", "")
    assert decision.relative_to(root / ".factory").as_posix() in text, text
    assert unit.relative_to(root / ".factory").as_posix() not in text, text
    assert uncommitted[0].get("fix", "") == "run /vsdd-factory:status --fix", \
        uncommitted[0]


def test_the_free_scopes_claim_lost_fix_names_the_workflow(tmp_path: Path):
    """A lost scope no clone holds is free: the fix names the workflow's
    start, the way back that works (the workflow started again takes the
    claim, and its closing checkpoint publishes the record), in place of the
    take that answers ``no claim stands`` — measured on the base (m1):
    ``vsdd claim take story.S-1.01`` typed as the line names it answers
    exit 1, ``no claim stands``, ``state: free``."""
    root, _unit = _team_project(tmp_path)
    lost = _one(_claim_problems(root), "claim_lost")
    assert lost, "the loss is not named"
    fix = lost[0].get("fix", "")
    assert "start the workflow" in fix, fix
    assert "claim take" not in fix, fix


# --------------------------------------- the folder cells (ORCH-2393, r2) ---

_FOLDER_TEXT = "the state directory holds uncommitted changes:"

#: The uncommitted_state line's fix where a change is no decision record
#: (the base's, byte for byte), and the claim_lost line's fix for a scope no
#: clone holds (the round's).
_MIDWAY_FIX = ("run /vsdd-factory:status --fix, or finish the command that "
               "stopped midway")
_FREE_FIX = "start the workflow that takes the scope; vsdd status"


def _read_lines(root: Path) -> list[dict]:
    from vsdd.state.status_checks import _check_uncommitted

    return _check_uncommitted(root, dict(_OBJ), None)


def _uncommitted(problems: list[dict]) -> dict:
    named = _one(problems, "uncommitted_state")
    assert len(named) <= 1, problems
    return named[0] if named else {}


def test_a_held_record_in_a_new_folder_is_left_to_the_claim_lost_line(
        tmp_path: Path):
    """The red cell (K1): a red record ``cycles/c-1/red/S-1.01.json`` in a
    folder no commit of the state branch holds yet — git prints the folder
    alone, ``?? cycles/c-1/red/`` — is the claim_lost line's, not the
    uncommitted_state line's: the repair the line names is the flush, and
    the flush holds the record back, so the folder's line stood again
    behind it (measured on the round's mark through the real launcher,
    2026-12-11)."""
    root, unit = _team_project(tmp_path)
    red = root / ".factory" / "cycles" / "c-1" / "red" / "S-1.01.json"
    red.parent.mkdir(parents=True, exist_ok=True)
    red.write_text("{}\n", encoding="utf-8")
    problem = _uncommitted(_read_lines(root))
    assert problem == {}, problem  # no uncommitted_state line stands at all
    assert unit.relative_to(root / ".factory").as_posix() \
        not in problem.get("text", ""), problem
    assert not problem.get("text", "").startswith(_FOLDER_TEXT + " ?? cycles/c-1/red/"), \
        problem
    lost = _one(_claim_problems(root), "claim_lost")
    assert lost, "the loss itself is not named"
    assert lost[0].get("fix", "") == _FREE_FIX, lost


def test_a_demo_page_in_its_new_folder_is_left_to_the_claim_lost_line(
        tmp_path: Path):
    """The demo cell (K2): one file of the story's demo folder,
    ``demo/c-1/S-1.01/report.md`` — a name the demo-evidence kind of
    ``policy/artifacts.toml`` claims — stands in a folder no commit holds,
    git prints ``?? demo/`` alone, and the folder is the claim_lost line's
    (measured on the round's mark through the real launcher, 2026-12-11:
    the line stood again behind the repair)."""
    root, unit = _team_project(tmp_path)
    page = root / ".factory" / "demo" / "c-1" / "S-1.01" / "report.md"
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text("# report\n", encoding="utf-8")
    problem = _uncommitted(_read_lines(root))
    assert problem == {}, problem  # no uncommitted_state line stands at all
    assert unit.relative_to(root / ".factory").as_posix() \
        not in problem.get("text", ""), problem
    assert not problem.get("text", "").startswith(_FOLDER_TEXT + " ?? demo/"), \
        problem
    lost = _one(_claim_problems(root), "claim_lost")
    assert lost, "the loss itself is not named"
    assert lost[0].get("fix", "") == _FREE_FIX, lost


def test_the_units_record_folder_left_untracked_is_left_to_the_claim_lost_line(
        tmp_path: Path):
    """The units cell (K3): the placeholder of ``cycles/c-1/units`` left
    out, so the record's own folder is untracked and git prints
    ``?? cycles/c-1/units/`` alone — the folder, record included, is the
    claim_lost line's (measured on the round's mark through the real
    launcher, 2026-12-11)."""
    root, unit = _team_project(tmp_path, units_placeholder=False)
    problem = _uncommitted(_read_lines(root))
    assert problem == {}, problem  # no uncommitted_state line stands at all
    assert unit.relative_to(root / ".factory").as_posix() \
        not in problem.get("text", ""), problem
    assert not problem.get("text", "").startswith(_FOLDER_TEXT + " ?? cycles/c-1/units/"), \
        problem
    lost = _one(_claim_problems(root), "claim_lost")
    assert lost, "the loss itself is not named"
    assert lost[0].get("fix", "") == _FREE_FIX, lost


def test_a_folder_with_one_unheld_file_keeps_its_line(tmp_path: Path):
    """The mixed folder (K4): beside the held red record a red record of
    another story whose scope is not lost, ``cycles/c-1/red/S-2.01.json`` —
    the folder keeps its uncommitted_state line whole, as git prints it,
    and names no file of it (green before and behind the folder's
    judgement)."""
    root, unit = _team_project(tmp_path)
    for name in ("S-1.01.json", "S-2.01.json"):
        red = root / ".factory" / "cycles" / "c-1" / "red" / name
        red.parent.mkdir(parents=True, exist_ok=True)
        red.write_text("{}\n", encoding="utf-8")
    problems = _read_lines(root)
    problem = _uncommitted(problems)
    assert problem.get("text", "") == _FOLDER_TEXT + " ?? cycles/c-1/red/", \
        problems
    assert unit.relative_to(root / ".factory").as_posix() \
        not in problem.get("text", ""), problem
    lost = _one(_claim_problems(root), "claim_lost")
    assert lost, "the loss itself is not named"


def test_a_keyed_implementer_reads_the_unheld_entry_not_the_held_record(
        tmp_path: Path):
    """The keyed caller's cell (K5): asked of the check as a keyed
    ``vsdd-factory:implementer`` (the invocation as the landed round 275
    builds it), the unheld change ``cycles/c-1/decisions/note.json`` is
    shown by name, the held record ``cycles/c-1/units/story.S-1.01.json``
    is absent, and no word of the holdout wall stands in the line (the
    records cut for a call that carries a caller key are the round's cut:
    one record answers one line still)."""
    from types import SimpleNamespace

    from tests.unit.caller_markers import write as marker_write

    from vsdd.state.status_checks import _check_uncommitted

    root, unit = _team_project(tmp_path)
    decision = root / ".factory" / "cycles" / "c-1" / "decisions" / "note.json"
    decision.parent.mkdir(parents=True, exist_ok=True)
    decision.write_text("{}", encoding="utf-8")
    stray = root / ".factory" / "zz-note.md"
    stray.write_text("a note\n", encoding="utf-8")
    inv = SimpleNamespace(
        root=root,
        caller_key=marker_write(root, session_id="cfp473-impl",
                                agent_type="vsdd-factory:implementer"),
        stdin_tty=False)
    problem = _uncommitted(_check_uncommitted(root, dict(_OBJ), inv))
    text = problem.get("text", "")
    assert "cycles/c-1/decisions/note.json" in text, problem
    assert "zz-note.md" in text, problem
    assert unit.relative_to(root / ".factory").as_posix() not in text, problem
    assert "holdout" not in text, problem


# ------- the folder cells through the real launcher (ORCH-2393, levelling) ---


def _launched(root: Path, tmp_path: Path, key: str, *args: str) -> dict:
    """One command through the real launcher (``bin/vsdd``), started as the
    round's own played cell starts it — uv linked alone into a folder of
    ``tmp_path``, the PATH that folder with ``/usr/bin`` and ``/bin``, the
    caller's marker by the landed helper — and the JSON object it printed.
    The exit status is not judged here."""
    import shutil

    bin_dir = tmp_path / "uvbin"
    if not os.path.lexists(bin_dir / "uv"):
        bin_dir.mkdir(exist_ok=True)
        uv = shutil.which("uv")
        assert uv, "uv is not on the PATH: the launcher cell cannot be played"
        os.symlink(Path(uv).resolve(), bin_dir / "uv")
    launcher = Path(__file__).resolve().parents[2] / "plugins" \
        / "vsdd-factory" / "bin" / "vsdd"
    env = dict(os.environ)
    env["PATH"] = os.pathsep.join([str(bin_dir), "/usr/bin", "/bin"])
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["VSDD_CALLER"] = key
    done = subprocess.run(
        [str(launcher), "-C", str(root), *args],
        capture_output=True, text=True, timeout=300, env=env)
    try:
        data = json.loads(done.stdout or "")
    except ValueError:
        data = None
    assert isinstance(data, dict), (
        done.returncode, (done.stdout or "")[-400:], (done.stderr or "")[-200:])
    return data


def _state_commits(root: Path) -> int:
    done = subprocess.run(
        ["git", "-C", str(root / ".factory"), "rev-list", "--count", "HEAD"],
        capture_output=True, text=True, timeout=60, check=True)
    return int(done.stdout.strip())


def _red_record(root: Path) -> None:
    """The red record of the lost story in a folder no commit holds: git
    prints ``?? cycles/c-1/red/`` alone (the red cell, K1)."""
    red = root / ".factory" / "cycles" / "c-1" / "red" / "S-1.01.json"
    red.parent.mkdir(parents=True, exist_ok=True)
    red.write_text("{}\n", encoding="utf-8")


def _played_folder_cell(root: Path, tmp_path: Path) -> None:
    """What each launcher cell of the folder's judgement types, three
    commands under ONE main-session marker, and what each reads (measured
    on the pass's mark, 2026-12-11). (1) ``vsdd status --json`` names no
    uncommitted_state problem and names claim_lost with the free scope's
    fix. (2) ``vsdd status --fix --json`` — the repair the folder's line
    named before the cure, typed as it was printed — answers its flush
    repair ``done``, names no uncommitted_state problem and adds no commit
    under ``.factory``. (3) ``vsdd status --json`` behind it names no
    uncommitted_state problem, the loss still named. The repair's exit is
    the world's and is not asserted: the round's loss world has no remote,
    its team sync repair answers refused, and the command exits 1 on the
    base, on the round's mark and on the pass's mark alike."""
    from tests.unit.caller_markers import write as marker_write

    key = marker_write(root, session_id="cfp473-folder-cell")
    before = _state_commits(root)
    problems = _launched(root, tmp_path, key, "status", "--json").get(
        "problems") or []
    assert _one(problems, "uncommitted_state") == [], problems
    lost = _one(problems, "claim_lost")
    assert lost, problems
    assert lost[0].get("fix", "") == _FREE_FIX, lost
    repair = _launched(root, tmp_path, key, "status", "--fix", "--json")
    flush = [step.get("state") for step in repair.get("repairs") or []
             if step.get("id") == "flush"]
    assert flush == ["done"], repair.get("repairs")
    problems = repair.get("problems") or []
    assert _one(problems, "uncommitted_state") == [], problems
    assert _state_commits(root) == before, \
        "the repair added a commit under .factory"
    problems = _launched(root, tmp_path, key, "status", "--json").get(
        "problems") or []
    assert _one(problems, "uncommitted_state") == [], problems
    assert _one(problems, "claim_lost"), problems


def test_the_played_red_cell_names_no_uncommitted_line(tmp_path: Path):
    """The red cell (K1) through the real launcher: the status, the repair
    typed as printed and the status behind it name no uncommitted_state
    problem; the loss is named with the free scope's fix; the repair's
    flush answers done and commits nothing (on the round's mark the
    folder's line stood again behind the repair, as a count of the control
    class)."""
    root, _unit = _team_project(tmp_path)
    _red_record(root)
    _played_folder_cell(root, tmp_path)


def test_the_played_demo_cell_names_no_uncommitted_line(tmp_path: Path):
    """The demo cell (K2) through the real launcher, with the report the
    demo-evidence kind names (``demo/c-1/S-1.01/report.md``): as the red
    cell (on the round's mark ``?? demo/`` stood again behind the
    repair)."""
    root, _unit = _team_project(tmp_path)
    page = root / ".factory" / "demo" / "c-1" / "S-1.01" / "report.md"
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text("# report\n", encoding="utf-8")
    _played_folder_cell(root, tmp_path)


def test_the_played_units_cell_names_no_uncommitted_line(tmp_path: Path):
    """The units cell (K3) through the real launcher, the placeholder of
    ``cycles/c-1/units`` left out: as the red cell (on the round's mark
    the folder's line stood again behind the repair, as a count of the
    control class)."""
    root, _unit = _team_project(tmp_path, units_placeholder=False)
    _played_folder_cell(root, tmp_path)


# ------ the arm that keeps every line (co-final-product-473-C1-1, part 2) ---


def test_a_keyed_implementer_reads_a_folder_with_an_unheld_record_whole(
        tmp_path: Path):
    """The one world admitted for the arm ``else: keep = None`` of
    ``_check_uncommitted``: the units cell (K3) with one more unit record
    in the same untracked folder, ``cycles/c-1/units/story.S-2.01.json``,
    whose scope is not lost. Git prints ``?? cycles/c-1/units/`` alone; the
    selection holds the lost story's record, which the reader names under
    the folder, so the held set is not empty, and no printed line is in
    it: nothing is cut and the arm is reached. The keyed
    ``vsdd-factory:implementer`` of the round's keyed cell reads the
    folder entry whole with the base's fix — the line the base prints
    (measured on both, 2026-12-11) — no name of the wider reading and no
    word of the holdout wall. With the arm cutting the records to none the
    listings disagree and the caller reads the holdout wall's count."""
    from types import SimpleNamespace

    from tests.unit.caller_markers import write as marker_write

    from vsdd.state.status_checks import _check_uncommitted
    from vsdd.state.store import write_record

    root, unit = _team_project(tmp_path, units_placeholder=False)
    other = unit.with_name("story.S-2.01.json")
    record = {"schema": 1, "workflow": "story", "subject": "S-2.01",
              "cycle": "c-1", "state": "open", "stages": {}}
    write_record(other, record, cap=4000, schema="closure-record")
    inv = SimpleNamespace(
        root=root,
        caller_key=marker_write(root, session_id="cfp473-impl",
                                agent_type="vsdd-factory:implementer"),
        stdin_tty=False)
    problem = _uncommitted(_check_uncommitted(root, dict(_OBJ), inv))
    text = problem.get("text", "")
    assert text == _FOLDER_TEXT + " ?? cycles/c-1/units/", problem
    assert problem.get("fix", "") == _MIDWAY_FIX, problem
    assert "story.S-" not in text, problem
    assert "holdout" not in text, problem


# ---- the conditions of the folder's judgement (co-final-product-473-r2-C1-1) ---

#: The uncommitted_state line of the red cell (K1) on the base: both
#: entries by name.
_BASE_RED_LINE = (_FOLDER_TEXT + " ?? cycles/c-1/red/, "
                  "?? cycles/c-1/units/story.S-1.01.json")


def _reader_spy(monkeypatch) -> list[str]:
    """A spy on the flush's own reader
    (``vsdd.state.artifacts.changed_paths``, which ``_lost_claim_held``
    imports at each call): every call is recorded and answered by the
    reader itself."""
    from vsdd.state import artifacts

    real = artifacts.changed_paths
    calls: list[str] = []

    def spy(where, **kwargs):
        calls.append(str(where))
        return real(where, **kwargs)

    monkeypatch.setattr(artifacts, "changed_paths", spy)
    return calls


def test_a_folder_the_reader_names_no_file_under_is_never_held(
        tmp_path: Path, monkeypatch):
    """Clause (a): the red cell (K1) with the reader stubbed to name no
    file under ``cycles/c-1/red/`` (as under a folder whose name git prints
    quoted): the folder keeps its line whole with the base's fix, while
    the record spelled in full is held back as before — ``every such file
    is held`` of an empty list would hold the folder back."""
    from vsdd.state import artifacts

    root, _unit = _team_project(tmp_path)
    _red_record(root)
    real = artifacts.changed_paths

    def nothing_under_the_folder(where, **kwargs):
        return [rel for rel in real(where, **kwargs)
                if not rel.startswith(".factory/cycles/c-1/red/")]

    monkeypatch.setattr(artifacts, "changed_paths", nothing_under_the_folder)
    problem = _uncommitted(_read_lines(root))
    assert problem.get("text", "") == _FOLDER_TEXT + " ?? cycles/c-1/red/", \
        problem
    assert problem.get("fix", "") == _MIDWAY_FIX, problem


def test_the_reader_is_not_asked_with_no_loss_standing(
        tmp_path: Path, monkeypatch):
    """Clause (c), the lost list: the red cell (K1) with no loss standing
    (team use on, no lost entry written) reads the base's line byte for
    byte, and the reader is not asked."""
    root, _unit = _team_project(tmp_path, lost=False)
    _red_record(root)
    calls = _reader_spy(monkeypatch)
    problem = _uncommitted(_read_lines(root))
    assert problem.get("text", "") == _BASE_RED_LINE, problem
    assert problem.get("fix", "") == _MIDWAY_FIX, problem
    assert calls == [], calls


def test_the_reader_is_not_asked_with_team_use_off(
        tmp_path: Path, monkeypatch):
    """Clause (c), team use: the red cell (K1) with team use off (the lost
    entry written all the same) reads the base's line byte for byte, and
    the reader is asked nothing."""
    root, _unit = _team_project(tmp_path, team=False)
    _red_record(root)
    calls = _reader_spy(monkeypatch)
    problem = _uncommitted(_read_lines(root))
    assert problem.get("text", "") == _BASE_RED_LINE, problem
    assert problem.get("fix", "") == _MIDWAY_FIX, problem
    assert calls == [], calls


def test_the_reader_is_not_asked_where_no_folder_entry_stands(
        tmp_path: Path, monkeypatch):
    """The early path: the round's loss world (K0), where git spells the
    held record in full and no folder entry stands, names no
    uncommitted_state line (the round's cure, as its own cell holds it),
    and the reader is asked nothing: the selection alone answers, as on
    the round's mark."""
    root, _unit = _team_project(tmp_path)
    calls = _reader_spy(monkeypatch)
    assert _uncommitted(_read_lines(root)) == {}
    assert calls == [], calls


def test_a_reader_that_cannot_answer_raises_nothing(
        tmp_path: Path, monkeypatch):
    """A reader that cannot answer: the red cell (K1) with the reader
    raising git's error. On the reader's fault nothing is held back and
    the check answers as the base answers: the line whole, both entries by
    name with the base's fix (measured on the base and on the levelled
    mark, 2026-12-11), and nothing is raised. The flush starts from the
    same reader, so in that world the repair cannot run either; to hold
    nothing back names more, never less. Without the handler the fault
    would leave the check as ``check_failed``."""
    from vsdd.state import artifacts
    from vsdd.state.gitrun import GitError

    root, _unit = _team_project(tmp_path)
    _red_record(root)

    def cannot_answer(where, **kwargs):
        raise GitError("git status could not run (the cell's stub)", 128,
                       "fatal: the cell's stub")

    monkeypatch.setattr(artifacts, "changed_paths", cannot_answer)
    raised: GitError | None = None
    problems: list[dict] = []
    try:
        problems = _read_lines(root)
    except GitError as exc:  # judged by the assertion below, not by a raise
        raised = exc
    assert raised is None, f"the reader's fault left the check: {raised!r}"
    problem = _uncommitted(problems)
    assert problem.get("text", "") == _BASE_RED_LINE, problem
    assert problem.get("fix", "") == _MIDWAY_FIX, problem


def test_the_kept_keyed_callers_read_the_bases_line_on_the_readers_fault(
        tmp_path: Path, monkeypatch):
    """The same stubbed fault world, asked as the two keyed callers the
    kept cells use, a ``vsdd-factory:implementer`` and a
    ``vsdd-factory:product-owner``: each reads for that call exactly what
    it reads on the base — the line whole, both entries by name with the
    base's fix, no count and no word of a wall (measured on the base and
    on the levelled mark, 2026-12-11). Neither caller's row denies the
    class of the unit's record (on the base both read it by name), so no
    folded count stands in this cell: a caller whose row denies that class
    is none of the kept cells'."""
    from types import SimpleNamespace

    from tests.unit.caller_markers import write as marker_write

    from vsdd.state import artifacts
    from vsdd.state.gitrun import GitError
    from vsdd.state.status_checks import _check_uncommitted

    root, _unit = _team_project(tmp_path)
    _red_record(root)

    def cannot_answer(where, **kwargs):
        raise GitError("git status could not run (the cell's stub)", 128,
                       "fatal: the cell's stub")

    monkeypatch.setattr(artifacts, "changed_paths", cannot_answer)
    for who in ("implementer", "product-owner"):
        inv = SimpleNamespace(
            root=root,
            caller_key=marker_write(root, session_id=f"cfp473-fault-{who}",
                                    agent_type=f"vsdd-factory:{who}"),
            stdin_tty=False)
        problem = _uncommitted(_check_uncommitted(root, dict(_OBJ), inv))
        assert problem.get("text", "") == _BASE_RED_LINE, (who, problem)
        assert problem.get("fix", "") == _MIDWAY_FIX, (who, problem)


# ---- the second listing laid to the printed lines by paths (ORCH-2453) ---
#
# The cells of the narrow build pass co-final-product-491-r2, each in a
# landed or kept world of the pass, the second listing stubbed as the
# landed round 275 stubs it: a monkeypatch of
# ``status_checks._porcelain_records``, its answer made of the unstubbed
# records of the same world, never typed by hand. On the base every
# printed line is judged by the record at its place; with the laying each
# line is judged by the record of its own paths, and a listing the check
# cannot lay reads the closed answer for the call, for every caller that
# carries a key. RED first on the base's tree.
_HOLDOFF_WORD = ("2 path(s) inside the holdout wall hold uncommitted "
                 "changes; the product-owner runs: vsdd status")
_CLASSLESS_WORD = ("1 path(s) hold uncommitted changes; a call with no "
                   "caller key runs: vsdd status")


def _invocation(root: Path, session: str, who: str = ""):
    """A keyed invocation under a marker of its own: a keyed
    ``vsdd-factory:implementer`` where no other agent type is named, a keyed
    main-session marker where none is."""
    from types import SimpleNamespace

    from tests.unit.caller_markers import write as marker_write

    key = (marker_write(root, session_id=session, agent_type=who) if who
           else marker_write(root, session_id=session))
    return SimpleNamespace(root=root, caller_key=key, stdin_tty=False)


def _stubbed(monkeypatch, listing: list) -> None:
    from vsdd.state import status_checks

    monkeypatch.setattr(status_checks, "_porcelain_records",
                        lambda _root: [list(paths) for paths in listing])


def _keyed_line(root: Path, inv) -> dict:
    """The uncommitted_state line the check answers one keyed invocation,
    as the standing keyed cells read it."""
    from vsdd.state.status_checks import _check_uncommitted

    return _uncommitted(_check_uncommitted(root, dict(_OBJ), inv))


def _loss_world(tmp_path: Path):
    """The kept keyed loss world (K-L): the landed ``_team_project`` with
    the keyed cell's two unheld changes, ``cycles/c-1/decisions/note.json``
    and ``zz-note.md``; team use on, a loss standing, the held record
    ``cycles/c-1/units/story.S-1.01.json``. Git prints three lines and the
    check holds one back."""
    root, _unit = _team_project(tmp_path)
    decision = root / ".factory" / "cycles" / "c-1" / "decisions" / "note.json"
    decision.parent.mkdir(parents=True, exist_ok=True)
    decision.write_text("{}", encoding="utf-8")
    stray = root / ".factory" / "zz-note.md"
    stray.write_text("a note\n", encoding="utf-8")
    return root


def test_the_second_listing_laid_short_reads_closed(tmp_path: Path,
                                                    monkeypatch):
    """The race cells (T1): in the kept keyed loss world (K-L) the second
    listing is one record short — the held entry's record standing and
    ``note.json``'s gone, and with the held entry's own gone. On the base
    the keyed implementer and the keyed main session read both entries by
    name, each line judged by the record at its place; with the laying the
    two listings cannot be paired and the call reads the closed answer, the
    count and no name of an entry (ORCH-2453). RED first on the base. A
    call with no caller key and the terminal's call read the base's line
    under the stub."""
    from vsdd.state import status_checks

    root = _loss_world(tmp_path)
    true = status_checks._porcelain_records(root)
    note = ".factory/cycles/c-1/decisions/note.json"
    unit = ".factory/cycles/c-1/units/story.S-1.01.json"
    stubs = (
        ("the-held-standing-note-gone",
         [r for r in true if r != [note]]),
        ("the-held-gone",
         [r for r in true if r != [unit]]),
    )
    for name, listing in stubs:
        for who, mark in (("vsdd-factory:implementer", "impl"),
                          ("", "person")):
            _stubbed(monkeypatch, listing)
            problem = _keyed_line(
                root, _invocation(root, f"cfp491r2-t1-{name}-{mark}", who))
            assert problem.get("text", "") == _HOLDOFF_WORD, (name, problem)
            assert problem.get("fix", "") == _MIDWAY_FIX, (name, problem)
    _stubbed(monkeypatch, [r for r in true if r != [note]])
    base_line = (_FOLDER_TEXT + " ?? cycles/c-1/decisions/note.json, "
                 "?? zz-note.md")
    assert _uncommitted(_read_lines(root)).get("text", "") == base_line
    from types import SimpleNamespace

    terminal = SimpleNamespace(root=root, caller_key="", stdin_tty=True)
    problem = _keyed_line(root, terminal)
    assert problem.get("text", "") == base_line, problem


def test_a_record_of_another_path_in_place_reads_closed(tmp_path: Path,
                                                        monkeypatch):
    """The race cell (T2): in the kept keyed loss world (K-L) the second
    listing holds a record of another path — ``cycles/c-1/red/S-1.01.json``
    of the kept cells — in ``note.json``'s place, the numbers agreeing. On
    the base the keyed implementer and the keyed main session read both
    entries by name; with the laying no record holds ``note.json``'s paths
    and the call reads the closed answer (ORCH-2453). RED first on the
    base."""
    from vsdd.state import status_checks

    root = _loss_world(tmp_path)
    true = status_checks._porcelain_records(root)
    note = ".factory/cycles/c-1/decisions/note.json"
    other = ".factory/cycles/c-1/red/S-1.01.json"
    listing = [[other] if r == [note] else r for r in true]
    for session, who in (("cfp491r2-t2-impl", "vsdd-factory:implementer"),
                         ("cfp491r2-t2-person", "")):
        _stubbed(monkeypatch, listing)
        problem = _keyed_line(
            root, _invocation(root, session, who))
        assert problem.get("text", "") == _HOLDOFF_WORD, (session, problem)
        assert problem.get("fix", "") == _MIDWAY_FIX, (session, problem)


def test_a_second_listing_one_record_longer_still_reads_closed(
        tmp_path: Path, monkeypatch):
    """The race cell (T3): in the kept keyed loss world (K-L) the second
    listing holds one record more than the printed listing's lines. The
    closed answer stands on the base (green there: the cell holds the
    number's half of the laying) and stands with the laying, which gives
    the records up when the numbers differ (ORCH-2453)."""
    from vsdd.state import status_checks

    root = _loss_world(tmp_path)
    true = status_checks._porcelain_records(root)
    other = ".factory/cycles/c-1/red/S-1.01.json"
    listing = true + [[other]]
    for session, who in (("cfp491r2-t3-impl", "vsdd-factory:implementer"),
                         ("cfp491r2-t3-person", "")):
        _stubbed(monkeypatch, listing)
        problem = _keyed_line(
            root, _invocation(root, session, who))
        assert problem.get("text", "") == _HOLDOFF_WORD, (session, problem)
        assert problem.get("fix", "") == _MIDWAY_FIX, (session, problem)


def test_the_quoted_root_entries_are_laid_by_their_own_records(
        tmp_path: Path, monkeypatch):
    """The world admitted for the laying (K-Q), the landed quoted world of
    the round 275 with its own four names written once more at the state
    directory's root. Unstubbed, the keyed implementer and the keyed main
    session read the four quoted entries of the root by name beside the
    count of seven, the base's sentence word for word (green on the base:
    it holds that a quoted name is read, ORCH-2453). With the same records
    in another order the answer is still the unstubbed one, each line
    judged by its own record, and no name of the holdout stands in it —
    RED first on the base, which shows ``holdout/HS - a -> b.md`` and
    counts an admitted entry behind the wall."""
    from tests.unit.test_co_final_product_275_round import (
        HOLDOUT, _skip_if_root, _world)
    from tests.unit.state_fixtures import git as state_git
    from vsdd.state import status_checks

    _skip_if_root()
    root, _home, _run_id = _world(tmp_path)
    who = ("-c", "user.name=Factory Test",
           "-c", "user.email=factory@example.test")
    state_git(root / ".factory", "add", "-A", "--", "holdout")
    state_git(root / ".factory", *who, "commit", "-qm",
              "factory: the holdout scenario")
    notes = root / ".factory" / "notes"
    notes.mkdir(exist_ok=True)
    (notes / "draft.md").write_text("draft\n", encoding="utf-8")
    state_git(root / ".factory", "add", "notes/draft.md")
    state_git(root / ".factory", *who, "commit", "-qm",
              "factory: the draft")
    names = ["HS-79é.md", "HS-80 copy.md", "HS - a -> b.md", 'HS-"q".md']
    for name in names:
        (root / HOLDOUT / name).write_text(
            "---\nid: HS-77\ntitle: t\n---\n# t\n", encoding="utf-8")
    (root / HOLDOUT / "HS-86.md").write_text(
        "---\nid: HS-77\ntitle: t\n---\n# t\n", encoding="utf-8")
    state_git(root / ".factory", "add", "holdout/HS-86.md")
    state_git(root / ".factory", "mv", "notes/draft.md", "holdout/HS-81.md")
    state_git(root / ".factory", "mv", "holdout/HS-77.md", "fromhold.md")
    for name in names:
        (root / ".factory" / name).write_text("a note\n", encoding="utf-8")
    true = status_checks._porcelain_records(root)
    assert len(true) == 11, true
    laid = (_FOLDER_TEXT + ' ?? "HS - a -> b.md", ?? "HS-\\"q\\".md", '
            '?? "HS-79\\303\\251.md", ?? "HS-80 copy.md". '
            + _HOLDOFF_WORD.replace("2 path(s)", "7 path(s)"))
    for mark, listing in (("unstubbed", None), ("reordered", list(reversed(true)))):
        for caller, suffix in (("vsdd-factory:implementer", "impl"),
                               ("", "person")):
            session = f"cfp491r2-t4-{mark}-{suffix}"
            if listing is None:
                monkeypatch.undo()
            else:
                _stubbed(monkeypatch, listing)
            problem = _keyed_line(
                root, _invocation(root, session, caller))
            assert problem.get("text", "") == laid, (mark, problem)
            assert "holdout/" not in problem.get("text", ""), (mark, problem)


def test_a_reviewer_the_holdout_admits_reads_a_count_when_not_laid(
        tmp_path: Path, monkeypatch):
    """The cell of the closed arm (T5, ORCH-2480): in the landed world of
    the round 459 (the keyed ``vsdd-factory:scenario-reviewer``, whose row
    admits the holdout and denies the analysis class) the second listing is
    the landed stub, the empty list, and one record short. On the base the
    reviewer reads the changed analysis file by name where the listings
    cannot be laid; with the arm closed the reviewer reads the walls' word
    that names no class, the count of the entries left and no name
    (ORCH-2453). RED first on the base. A call with no caller key reads the
    base's line under the stub."""
    from tests.unit.test_co_final_product_459_round import (
        ANALYSIS, _broken, _mounted, _tracked_then_changed)
    from vsdd.state import status_checks

    root = _mounted(tmp_path)
    _broken(root, ANALYSIS, "analysis")
    _tracked_then_changed(root)
    true = status_checks._porcelain_records(root)
    base_line = _FOLDER_TEXT + " M analysis/codebase/auth.md"
    for mark, listing in (("landed-empty-stub", []),
                          ("one-record-short", true[1:])):
        _stubbed(monkeypatch, listing)
        inv = _invocation(root, f"cfp491r2-t5-{mark}",
                          "vsdd-factory:scenario-reviewer")
        problem = _keyed_line(root, inv)
        assert problem.get("text", "") == _CLASSLESS_WORD, (mark, problem)
        assert problem.get("fix", "") == _MIDWAY_FIX, (mark, problem)
    # a call with no caller key reads the base's line under the stub
    _stubbed(monkeypatch, [])
    assert _uncommitted(_read_lines(root)).get("text", "") == base_line
    # the control: unstubbed, the reviewer reads the analysis class's word
    monkeypatch.undo()
    problem = _keyed_line(
        root, _invocation(root, "cfp491r2-t5-control",
                          "vsdd-factory:scenario-reviewer"))
    assert problem.get("text", "") == (
        "1 path(s) of the analysis class hold uncommitted changes; "
        "a caller whose row admits the class runs: vsdd status"), problem


# ---- the levelling mark of the pass (co-final-product-491-r2-C1-1) -------
#
# Two conditions of the cure that a break of the confirmer's left green
# over every landed test, each held here by one cell in the kept keyed loss
# world (K-L), the second listing stubbed as above and never typed by hand:
# every printed line is laid, the held ones among them; and the count of
# the closed arm (ORCH-2480) is of the lines left behind the hold-back.
def test_a_held_lines_record_of_another_path_reads_closed(tmp_path: Path,
                                                          monkeypatch):
    """Every printed line is laid, the held ones among them (C1-1, the
    first condition): in the kept keyed loss world (K-L) the HELD entry's
    record is replaced in the second listing by a record of another path —
    ``cycles/c-1/red/S-1.01.json`` of the kept cells — so that the listing
    still holds as many records as git printed lines. The held line finds
    no record of its own paths, the laying is given up, and the keyed
    implementer and the keyed main session read the closed answer and
    neither of the two names (ORCH-2453). A laying of the kept lines alone
    finds a record for each of the two and names both."""
    from vsdd.state import status_checks

    root = _loss_world(tmp_path)
    true = status_checks._porcelain_records(root)
    unit = ".factory/cycles/c-1/units/story.S-1.01.json"
    other = ".factory/cycles/c-1/red/S-1.01.json"
    assert [unit] in true and [other] not in true, true
    listing = [[other] if r == [unit] else r for r in true]
    assert len(listing) == len(true) == 3, listing
    for session, who in (("cfp491r2-c11a-impl", "vsdd-factory:implementer"),
                         ("cfp491r2-c11a-person", "")):
        _stubbed(monkeypatch, listing)
        problem = _keyed_line(root, _invocation(root, session, who))
        assert problem.get("text", "") == _HOLDOFF_WORD, (session, problem)
        assert problem.get("fix", "") == _MIDWAY_FIX, (session, problem)
        assert "note.json" not in problem.get("text", ""), (session, problem)
        assert "zz-note.md" not in problem.get("text", ""), (session, problem)


def test_the_owners_count_is_of_the_lines_left_behind_the_hold_back(
        tmp_path: Path, monkeypatch):
    """The count of the closed arm is of the entries left behind the
    hold-back (C1-1, the second condition; ORCH-2480): in the kept keyed
    loss world (K-L) git prints three lines and the check holds one back;
    under the race cell's stub (``note.json``'s record gone) the laying is
    given up, and the keyed product-owner, whose row admits the holdout,
    reads the walls' word that names no class with the count of the two
    entries left, and no name. A count over the printed total reads
    three."""
    from vsdd.state import status_checks

    root = _loss_world(tmp_path)
    true = status_checks._porcelain_records(root)
    note = ".factory/cycles/c-1/decisions/note.json"
    assert len(true) == 3 and [note] in true, true
    _stubbed(monkeypatch, [r for r in true if r != [note]])
    problem = _keyed_line(
        root, _invocation(root, "cfp491r2-c11b-owner",
                          "vsdd-factory:product-owner"))
    assert problem.get("text", "") == _CLASSLESS_WORD.replace(
        "1 path(s)", "2 path(s)"), problem
    assert problem.get("fix", "") == _MIDWAY_FIX, problem
    assert "note.json" not in problem.get("text", ""), problem
    assert "zz-note.md" not in problem.get("text", ""), problem


# ---- the third pass (co-final-product-491-r3): the four admitted worlds ---
#
# Cells (T6) to (T9): each world is made by git's own commands in the
# landed builder's project (``tests/unit/test_co_final_product_275_round.py
# ::_mounted``), the second listing never stubbed, and each call runs under
# a marker of its own. Every cell asserts the base's own answer word for
# word, text and fix, measured on an export of the base 62c72fb5.
NBSP = " "

_NO_KEY_NO_TERMINAL = "the call with no caller key and no terminal"


def _notty_inv(root: Path):
    """The call with no caller key and no terminal, the invocation the
    landed rounds build (gates/planlib.py::reads_holdout answers by the
    terminal for a call with no key)."""
    from types import SimpleNamespace

    return SimpleNamespace(root=root, caller_key="", stdin_tty=False)


def _raw_names_config(root: Path, tmp_path: Path) -> str:
    """core.quotePath false in the world's own repository, by
    ``git config --file`` on that repository's own config file and never
    anywhere else: the file's path is asked of git in that repository and
    is held to lie under the test's own temporary folder before a byte is
    written."""
    from tests.unit.state_fixtures import git_out as state_git

    config = Path(state_git(
        root / ".factory", "rev-parse", "--path-format=absolute",
        "--git-path", "config").strip()).resolve()
    assert str(config).startswith(str(tmp_path.resolve()) + os.sep), config
    assert config.is_file(), config
    state_git(root / ".factory", "config", "--file", str(config),
              "core.quotePath", "false")
    return str(config)


def test_a_staged_deletion_whose_file_is_kept_names_both_entries(
        tmp_path: Path):
    """The world (K-A), the cell (T6): a staged deletion whose file is
    kept — ``git rm --cached factory.toml``, typed as a person types it.
    Git prints ``D  factory.toml`` beside ``?? factory.toml`` and the
    second listing holds two records of the one path. Every caller reads
    the base's line with both entries, each line judged by a record of
    its own (ORCH-2497). RED on the levelled mark: the keyed callers read
    a count there."""
    from tests.unit.state_fixtures import git_out as state_git
    from tests.unit.test_co_final_product_275_round import _mounted

    root = _mounted(tmp_path, "r3-ka")
    tracked = state_git(root / ".factory", "ls-files").split("\n")
    assert "factory.toml" in tracked, tracked
    state_git(root / ".factory", "rm", "--cached", "factory.toml")
    assert (root / ".factory" / "factory.toml").is_file()
    base_line = _FOLDER_TEXT + " D  factory.toml, ?? factory.toml"
    for session, who, inv in (
            ("cfp491r3-t6-impl", "vsdd-factory:implementer", None),
            ("cfp491r3-t6-person", "", None),
            ("cfp491r3-t6-owner", "vsdd-factory:product-owner", None),
            ("cfp491r3-t6-notty", None, _notty_inv(root))):
        problem = _keyed_line(
            root, (inv if inv is not None
                   else _invocation(root, session, who)))
        assert problem.get("text", "") == base_line, (session, problem)
        assert problem.get("fix", "") == _MIDWAY_FIX, (session, problem)


def test_a_raw_name_with_a_no_break_space_inside_is_named(tmp_path: Path):
    """The world (K-B), the cell (T7): core.quotePath false and one
    uncommitted entry whose name holds a no-break space (U+00A0) inside.
    Every caller reads the one entry by its name as git prints it raw,
    the base's answer word for word (ORCH-2491). RED on the levelled
    mark: the keyed callers read a count there."""
    from tests.unit.test_co_final_product_275_round import _mounted

    root = _mounted(tmp_path, "r3-kb")
    _raw_names_config(root, tmp_path)
    name = f"note{NBSP}one.md"
    (root / ".factory" / name).write_text("a note\n", encoding="utf-8")
    base_line = _FOLDER_TEXT + " ?? " + name
    for session, who, inv in (
            ("cfp491r3-t7-impl", "vsdd-factory:implementer", None),
            ("cfp491r3-t7-person", "", None),
            ("cfp491r3-t7-owner", "vsdd-factory:product-owner", None),
            ("cfp491r3-t7-notty", None, _notty_inv(root))):
        problem = _keyed_line(
            root, (inv if inv is not None
                   else _invocation(root, session, who)))
        assert problem.get("text", "") == base_line, (session, problem)
        assert problem.get("fix", "") == _MIDWAY_FIX, (session, problem)


def test_the_links_line_stands_behind_the_wall_and_the_twin_by_name(
        tmp_path: Path):
    """The world (K-C), the cell (T8), in both orders: under
    core.quotePath false, an entry whose name ends (the first order) or
    begins (the second) with a no-break space and is a link whose target
    stands under the holdout, beside a plain entry of the same name
    without the blank. The walled callers read the link's line as a count
    behind the wall and the plain entry by name, the base's answer word
    for word — the link's own name stands nowhere in the text (ORCH-2498).
    RED on the levelled mark: the walled callers read all three entries
    by name there. The keyed product-owner, whose row admits the holdout,
    reads the three entries by name on both trees."""
    from tests.unit.test_co_final_product_275_round import (
        HOLDOUT, _mounted)
    from tests.unit.state_fixtures import git_out as state_git

    for order, link_name in (("end", "pair.md" + NBSP),
                             ("front", NBSP + "pair.md")):
        root = _mounted(tmp_path, "r3-kc-" + order)
        _raw_names_config(root, tmp_path)
        hold = root / HOLDOUT
        hold.mkdir(exist_ok=True)
        (hold / "HS-9.md").write_text("---\nid: HS-9\n---\n# HS-9\n",
                                      encoding="utf-8")
        (root / ".factory" / "pair.md").write_text("a note\n",
                                                   encoding="utf-8")
        os.symlink(os.path.join("holdout", "HS-9.md"),
                   root / ".factory" / link_name)
        printed = state_git(root / ".factory", "status", "--porcelain")
        assert printed == "?? holdout/\n?? pair.md\n?? " + link_name + "\n", \
            printed
        walled_line = (_FOLDER_TEXT + " ?? holdout/, ?? pair.md. "
                       + _HOLDOFF_WORD.replace("2 path(s)", "1 path(s)"))
        for session, who in (("cfp491r3-t8-impl-" + order,
                              "vsdd-factory:implementer"),
                             ("cfp491r3-t8-person-" + order, ""),
                             ("cfp491r3-t8-notty-" + order, None)):
            inv = (_notty_inv(root) if who is None
                   else _invocation(root, session, who))
            problem = _keyed_line(root, inv)
            assert problem.get("text", "") == walled_line, (order, problem)
            assert problem.get("fix", "") == _MIDWAY_FIX, (order, problem)
            if order == "front":
                assert link_name not in problem.get("text", ""), problem
        owner = _keyed_line(
            root, _invocation(root, "cfp491r3-t8-owner-" + order,
                              "vsdd-factory:product-owner"))
        assert owner.get("text", "") == (_FOLDER_TEXT + " ?? holdout/, "
                                         "?? pair.md, ?? "
                                         + link_name.rstrip())
        assert link_name.rstrip() in owner.get("text", ""), (order, owner)
        assert owner.get("fix", "") == _MIDWAY_FIX, (order, owner)


def test_a_quoted_folder_is_laid_with_its_trailing_slash_stripped(
        tmp_path: Path):
    """The world (K-D), the cell (T9): an untracked folder whose name git
    quotes (a blank in it), under git's default quoting. Every caller
    reads the base's line with the quoted name (green on the levelled
    mark: it holds that a quoted folder is laid with its trailing slash
    stripped)."""
    from tests.unit.test_co_final_product_275_round import _mounted

    root = _mounted(tmp_path, "r3-kd")
    folder = root / ".factory" / "new dir"
    folder.mkdir()
    (folder / "a.md").write_text("a note\n", encoding="utf-8")
    base_line = _FOLDER_TEXT + ' ?? "new dir/"'
    for session, who, inv in (
            ("cfp491r3-t9-impl", "vsdd-factory:implementer", None),
            ("cfp491r3-t9-person", "", None),
            ("cfp491r3-t9-owner", "vsdd-factory:product-owner", None),
            ("cfp491r3-t9-notty", None, _notty_inv(root))):
        problem = _keyed_line(
            root, (inv if inv is not None
                   else _invocation(root, session, who)))
        assert problem.get("text", "") == base_line, (session, problem)
        assert problem.get("fix", "") == _MIDWAY_FIX, (session, problem)


def test_a_taken_record_is_never_taken_twice(tmp_path: Path,
                                             monkeypatch):
    """The cell of the second ruling's (W2), the stubbed world of the
    staged deletion whose file is kept with one further untracked entry
    at the state directory's root: three printed lines, and the second
    listing stubbed as the landed test of the round 275 stubs it, one of
    the two records of the one path replaced by a copy of the other
    entry's record, made of the world's own unstubbed records and none
    typed by hand. The second line of the one path finds no record left,
    the laying is given up, and every caller that carries a key reads the
    closed answer and no name (ORCH-2453 (b))."""
    from tests.unit.state_fixtures import git_out as state_git
    from tests.unit.test_co_final_product_275_round import _mounted
    from vsdd.state import status_checks

    root = _mounted(tmp_path, "r3-w2")
    tracked = state_git(root / ".factory", "ls-files").split("\n")
    assert "factory.toml" in tracked, tracked
    state_git(root / ".factory", "rm", "--cached", "factory.toml")
    assert (root / ".factory" / "factory.toml").is_file()
    (root / ".factory" / "extra.md").write_text("extra\n", encoding="utf-8")
    printed = state_git(root / ".factory", "status", "--porcelain")
    assert printed == "D  factory.toml\n?? extra.md\n?? factory.toml\n", \
        printed
    true = status_checks._porcelain_records(root)
    x = ".factory/factory.toml"
    y = ".factory/extra.md"
    assert true.count([x]) == 2 and true.count([y]) == 1, true
    listing = [list(r) for r in true]
    x_lines = [i for i, r in enumerate(listing) if r == [x]]
    listing[x_lines[-1]] = [y]
    assert listing == [[x], [y], [y]], listing
    closed = {"vsdd-factory:implementer":
              "3 path(s) inside the holdout wall hold uncommitted "
              "changes; the product-owner runs: vsdd status",
              "": "3 path(s) inside the holdout wall hold uncommitted "
                  "changes; the product-owner runs: vsdd status",
              "vsdd-factory:product-owner":
              "3 path(s) hold uncommitted changes; a call with no "
              "caller key runs: vsdd status"}
    for who, text in closed.items():
        _stubbed(monkeypatch, listing)
        session = "cfp491r3-w2-" + (who or "person").replace(
            "vsdd-factory:", "")
        problem = _keyed_line(root, _invocation(root, session, who))
        assert problem.get("text", "") == text, (who, problem)
        assert problem.get("fix", "") == _MIDWAY_FIX, (who, problem)
        assert "factory.toml" not in problem.get("text", ""), (who, problem)


# ---- the close-out round co-final-product-498: the split and the strips ---
#
# ORCH-2499 with ORCH-2515: the printed listing of `git status --porcelain`
# is split at the line feed alone (str.splitlines cuts a line at a raw
# U+0085, U+2028 or U+2029 too), and the hold-back of ORCH-2393 reads the
# path field with no strip — the keep list here and the `changed` list of
# ``_lost_claim_held``, which move together. The three states were measured
# on an export of the base 91dd23d5 (states (S1), (S2), (S3) of the
# round's notes): base and cure, caller by caller. RED first on the base.
_R498_CHARS = (("0085", "\x85"), ("2028", " "), ("2029", " "))


def _r498_named(base_line: str, sessions: str, root: Path):
    """The one line every caller of the round's cells reads behind the
    cure, the base's text and fix word for word."""
    for session, who, inv in (
            (sessions + "-impl", "vsdd-factory:implementer", None),
            (sessions + "-person", "", None),
            (sessions + "-owner", "vsdd-factory:product-owner", None),
            (sessions + "-notty", None, _notty_inv(root))):
        problem = _keyed_line(
            root, (inv if inv is not None
                   else _invocation(root, session, who)))
        assert problem.get("text", "") == base_line, (session, problem)
        assert problem.get("fix", "") == _MIDWAY_FIX, (session, problem)


def test_a_raw_character_inside_a_name_is_one_entry(tmp_path: Path):
    """The state (S1) of ORCH-2499: under core.quotePath false one
    untracked entry whose name holds a raw U+0085, U+2028 or U+2029 INSIDE
    is one entry for every caller, laid to the record of its own paths and
    named. On the base the printed listing is split by str.splitlines,
    which cuts the line at the character: the keyed implementer, the keyed
    main session and the call with no key and no terminal read `2 path(s)
    inside the holdout wall ...`, the keyed product-owner `2 path(s) hold
    uncommitted changes; ...` (measured on the export, world s1). RED
    first on the base."""
    from tests.unit.test_co_final_product_275_round import _mounted

    for mark, char in _R498_CHARS:
        root = _mounted(tmp_path, "r498-s1-" + mark)
        _raw_names_config(root, tmp_path)
        name = f"line{char}{mark}.md"
        (root / ".factory" / name).write_text("a note\n", encoding="utf-8")
        _r498_named(_FOLDER_TEXT + " ?? " + name, "cfp498-s1-" + mark, root)


def test_a_raw_character_at_a_name_s_end_is_laid_to_its_record(
        tmp_path: Path):
    """The state (S2): under core.quotePath false one untracked entry
    whose name ENDS with a raw U+0085, U+2028 or U+2029 is laid to the
    record of its own paths and named — the shown name with the character
    cut by the shown-entry strip, which this round does not move. On the
    base the line loses the character in the split, no record holds the
    cut name, and every caller reads the closed count of one (measured on
    the export, world s2). RED first on the base."""
    from tests.unit.test_co_final_product_275_round import _mounted

    for mark, char in _R498_CHARS:
        root = _mounted(tmp_path, "r498-s2-" + mark)
        _raw_names_config(root, tmp_path)
        name = f"end{char}"
        (root / ".factory" / name).write_text("a note\n", encoding="utf-8")
        _r498_named(_FOLDER_TEXT + " ?? end", "cfp498-s2-" + mark, root)


def test_the_team_s_nbsp_record_beside_a_loss_is_asked_under_its_own_name(
        tmp_path: Path):
    """The state (S3) of ORCH-2515: team use on, a lost claim standing,
    core.quotePath false, and one untracked entry named as the covered
    record with a no-break space behind it. The hold-back asks the
    lost-claim selection under the name as git wrote it, with no strip —
    the entry's own name — and the entry stands in the uncommitted_state
    line (its shown name cut by the shown-entry strip), while the covered
    record itself stays held for the ``claim_lost`` line. On the base the
    selection is asked under the name without the blank, the covered name
    is never committed, and the entry is held: no uncommitted_state line
    stands at all (measured on the export, world s3-nbsp). RED first on
    the base."""
    root, _unit = _team_project(tmp_path)
    _raw_names_config(root, tmp_path)
    name = "cycles/c-1/units/story.S-1.01.json\xa0"
    (root / ".factory" / name).write_text("{\"schema\": 1}\n", encoding="utf-8")
    _r498_named(_FOLDER_TEXT + " ?? " + name.rstrip(),
                "cfp498-s3", root)


def test_a_quoted_byte_above_the_ascii_keeps_the_base_s_line(tmp_path: Path):
    """The state the cure must not move: under git's default quoting a
    name whose bytes lie above 0x7f is printed quoted, no printed line
    holds a raw character the split could cut, and every caller reads the
    base's line word for word (green on the base)."""
    from tests.unit.test_co_final_product_275_round import _mounted
    from tests.unit.state_fixtures import git_out as state_git

    root = _mounted(tmp_path, "r498-quoted")
    (root / ".factory" / "résumé.md").write_text("a note\n",
                                                           encoding="utf-8")
    printed = state_git(root / ".factory", "status", "--porcelain")
    assert printed == '?? "r\\303\\251sum\\303\\251.md"\n', printed
    _r498_named(_FOLDER_TEXT + ' ?? "r\\303\\251sum\\303\\251.md"',
                "cfp498-quoted", root)

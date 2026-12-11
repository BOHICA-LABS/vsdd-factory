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

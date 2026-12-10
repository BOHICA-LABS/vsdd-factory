"""The gates at a hub (plan widen/wave-4/hub-gates.md section 7; ``g``).

Each test proves one row of the plan's ordinary use through the real gates
over ``U/hub_project.py``'s hub; the refusals name their remedy.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from tests.unit.hub_project import SESSION, caller, make_hub, vsdd
from vsdd.gates import gatelib, hubgate
from vsdd.gates import gate_wave
from vsdd.state import worktrees as WT


def _git(root, *args: str) -> str:
    done = subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True, text=True, check=False,
    )
    return done.stdout


def _config_set(hub, key, value) -> None:
    code, out, err = vsdd(hub, "config", "set", key, value, tmp=_home())
    assert code == 0, (out, err)


def _home() -> Path:
    import tempfile

    return Path(tempfile.mkdtemp())


API = "repos/api"


def _member_commit(root, message: str) -> None:
    """One member commit with the fixture's identity, loud (the widening's
    WR-hub-gates-11: an unnamed commit fails silently under
    ``GIT_CONFIG_GLOBAL=/dev/null``, and the old head is measured)."""
    import subprocess

    identity = ["-c", "user.email=factory@example.test",
                "-c", "user.name=Factory Test"]
    subprocess.run(["git", *identity, "add", "-A"], cwd=root,
                   capture_output=True, text=True, check=True)
    subprocess.run(["git", *identity, "commit", "-qm", message], cwd=root,
                   capture_output=True, text=True, check=True)


def _member_head(hub, member: str) -> str:
    # web's directory carries the accented name the fixture gives it
    return _git(hub / API if member == "api" else hub / "repos/web é",
                "rev-parse", "HEAD").strip()


def _member_commands(hub, xml_body: str) -> None:
    """api's [repo.commands] view (D2): it replaces the commands section
    whole, so the story gate's test and lint runs are the member's own (the
    widening's WR-hub-gates-10). The top level's own test command is inert
    under it: only the member's command writes the report the gate reads."""
    lint_cmd = ("echo '{\"runs\":[{\"tool\":{\"driver\":{\"name\":\"Lint\"}},"
                "\"results\":[{\"ruleId\":\"R1\"}]}]}' > lint.sarif")

    def toml(value: str) -> str:
        return value.replace("\\", "\\\\").replace("\"", "\\\"")

    body = "".join(
        f'{key} = "{toml(value)}"\n'
        for key, value in (
            ("test", f"echo '{xml_body}' > report.xml"),
            ("test_report", "junit:report.xml"),
            ("lint", lint_cmd),
            ("lint_report", "sarif:lint.sarif"),
        ))
    factory = hub / ".factory" / "factory.toml"
    text = factory.read_text()
    at = text.index('[[repo]]\nname = "web')
    head = text[:at]
    marker = "[repo.commands]\n"
    start = head.find(marker)
    if start != -1:
        head = head[:start]
    factory.write_text(head + marker + body + "\n" + text[at:], encoding="utf-8")


# -- g::scope ----------------------------------------------------------------

def test_scope():
    """``TJ.Scope`` gains ``repo`` last, ``""`` in a single project and at
    the hub level, the member's name in a per-member run; ``root`` stays the
    hub's root."""
    from vsdd.gates.treejob import Scope

    fields = Scope.__dataclass_fields__
    assert list(fields)[-1] == "repo"
    scope = Scope(
        root="/hub", gate="wave", subject="c-1", cycle="c-1", base="a", head="b",
        tree="/tree", config=object(),
    )
    assert scope.repo == ""
    member = Scope(
        root="/hub", gate="wave", subject="W-01.api", cycle="c-1", base="a",
        head="b", tree="/tree", config=object(), key="k", repo="api",
    )
    assert member.repo == "api" and member.root == "/hub"


# -- g::joined ---------------------------------------------------------------

def test_joined():
    """3.1's joined result by hand: all passed; one failed; one raising; the
    members' rows under ``metrics.repos``; none of WV-7's keys."""
    good = {"ok": True, "passed": True, "sha": "a", "failures": [], "repo": "api"}
    bad = {"ok": True, "passed": False, "sha": "b",
           "failures": ["suite failed"], "repo": "web"}
    one = hubgate.joined([good, dict(bad)], "head-1")
    assert one["passed"] is False and one["ok"] is True
    assert one["sha"] == "head-1"
    assert one["failures"] == ["web: suite failed"]
    assert [row["repo"] for row in one["metrics"]["repos"]] == ["api", "web"]
    for key in ("required", "needs", "holdout", "holdout_batches", "base",
                "diff_patch"):
        assert key not in one, key
    all_good = hubgate.joined([good, dict(good, repo="web")], "head-2")
    assert all_good["passed"] is True
    # a member that raised: its not-attempted answer, `ok` false, the member named
    raised = {"ok": False, "error": "boom", "repo": "web"}
    broken = hubgate.joined([good, raised], "head-3")
    assert broken["ok"] is False and broken["passed"] is False
    assert "web: boom" in broken["failures"]
    # one raising, no member with a story: never a pass either way
    assert hubgate.joined([], "h")["passed"] is False
    # the join's error is the first failure line, stated once (the
    # widening's WR-hub-gates-20)
    assert broken["error"] == broken["failures"][0] == "web: boom"
    # a member whose job still runs: its answer whole, retry included, is
    # the join — never a folded, finished-looking answer (the widening's
    # WR-hub-gates-C1-3)
    waiting = hubgate.joined([
        {"ok": True, "state": "pending",
         "retry": "vsdd gate release --run r", "repo": "api"},
        dict(good, repo="web"),
    ], "head-4")
    assert waiting.get("state") == "pending"
    assert waiting.get("retry") == "vsdd gate release --run r"
    # a member's error its failures already carry is not repeated (the
    # widening's WR-hub-gates-4)
    doubled = hubgate.joined(
        [{"ok": False, "error": "x", "failures": ["x"], "repo": "web"}], "head-5")
    assert doubled["failures"] == ["web: x"], doubled


def test_joined_release(tmp_path):
    """g::joined's release case (WV-7, ``hub-deliver`` 3.4): the joined
    answer carries WV-7's keys and no ``metrics.repos``; a finding's
    ``location.path`` and its key's path field gain ``<name>/``."""
    from types import SimpleNamespace

    home = SimpleNamespace(git=tmp_path)  # the diff cannot run: "" is fine
    good = {"ok": True, "passed": True, "sha": "a", "failures": [], "repo": "api",
            "base": "base-a",
            "metrics": {"required": ["unit"], "needs": {"unit": True},
                        "repos": ["api"]},
            "findings": [{"key": "H:src/x.py:0.5:1", "category": "H",
                          "location": {"path": "src/x.py"}}]}
    other = {"ok": True, "passed": True, "sha": "b", "failures": [], "repo": "web",
             "base": "base-b",
             "metrics": {"required": ["unit", "lint"],
                         "needs": {"lint": True}, "repos": ["web"]},
             "findings": []}
    one = hubgate.joined_release([home, home], [good, other], "head-1")
    assert one["sha"] == "head-1" and one["passed"] is True
    metrics = one["metrics"]
    assert "repos" not in metrics, metrics
    assert metrics["required"] == ["unit", "lint"]
    assert metrics["needs"] == {"unit": True, "lint": True}
    made = one["findings"][0]
    assert made["location"]["path"] == "api/src/x.py"
    assert made["key"] == "H:api/src/x.py:0.5:1"


# -- g::story ----------------------------------------------------------------

def test_story(tmp_path):
    """Row 1: gate red and gate green for a story of ``api``, through the
    dispatcher — the member's commands run in the story's worktree under the
    hub, and the member's baseline ``ingest.api`` is the record the gate
    reads: the failing case of the member's suite is judged inherited out of
    it, nothing frozen (the widening's WR-hub-gates-10, WR-hub-gates-3)."""
    hub = make_hub(tmp_path)
    _config_set(hub, "branches.integration", "main")
    failing = ("echo '<testsuite><testcase name=\"the-one\" classname=\"c\">"
               "<failure message=\"x\"/></testcase></testsuite>' > report.xml")
    _config_set(hub, "commands.test", failing)
    _config_set(hub, "commands.test_report", "junit:report.xml")
    # the member's baseline first: the ingest gate measures an existing
    # codebase before the story's specification settles
    from vsdd.gates import baseline as BL
    from vsdd.gates import gate_ingest
    from vsdd.state import hub as SH
    from vsdd.state import locks
    from vsdd.state import runs as runs_mod

    site = SH.site(hub, "")
    ingest_run = locks.run_begin(
        hub, scope=SH.scopes(hub, site)[0], workflow="ingest", subject="",
        session=SESSION, cycle="c-1", repository="api", stories=[],
    )["run"]["id"]
    baseline = gate_ingest.measure(hub, "", ingest_run, repo="api", wait=180)
    assert baseline.get("state") != "pending", baseline
    record = BL.read(hub, "ingest", repo="api")
    assert record is not None, baseline
    assert record.parts["tests"].count == 1  # the failing case is in
    assert BL.read(hub, "ingest") is None  # no top-level record
    runs_mod.run_end(hub, ingest_run)
    # the story admitted the tool's way; the cycle names the standing
    # baseline, so the story gates' BL.load serves the member's record
    from tests.unit.hub_project import admitted_story

    run = admitted_story(hub, tmp_path, story="S-1.01", repo="api")
    _config_set(hub, "commands.test", failing)
    _config_set(hub, "commands.test_report", "junit:report.xml")
    from vsdd.state.cycles import cycle_read, cycle_write

    cycle_record = cycle_read(hub, "c-1")
    cycle_record["baseline"] = "ingest"
    cycle_write(hub, cycle_record)
    # gate red through the dispatcher: the story's own new case fails (the
    # member's commands run in the story's worktree), the case the baseline
    # holds is not the red gate's to freeze
    red_xml = ("<testsuite><testcase name=\"the-one\" classname=\"c\">"
               "<failure message=\"x\"/></testcase><testcase name=\"new-one\" "
               "classname=\"c\"><failure message=\"y\"/></testcase></testsuite>")
    # the member's own commands (the widening's WR-hub-gates-10): api's
    # [repo.commands] replaces the commands section whole — the gate's test
    # run is the member's, marked; the top level's own command, inert here,
    # would write no report at all (the break hg-9)
    _member_commands(hub, red_xml)
    _config_set(hub, "commands.test", "exit 0")
    code, out, err = vsdd(hub, "gate", "red", "--story", "S-1.01", "--run", run,
                          "--json", key=caller(hub), tmp=_home())
    assert code == 0, (out, err)
    result = json.loads(out)
    assert result["passed"] is True, result
    # the member's command ran: the report is its own, the top level's inert
    # command wrote none (the widening's WR-hub-gates-10)
    assert (hub / ".worktrees" / "S-1.01" / "report.xml").is_file()
    # the member's record is what the story's gate served: BL.load's
    # ``repo=`` read (the widening's WR-hub-gates-3)
    loaded = BL.load(hub, "c-1", repo="api")
    assert loaded is not None and loaded.parts["tests"].count == 1
    # gate green through the dispatcher: the frozen new case now passing,
    # the baseline's own case still failing — judged inherited out of
    # ``ingest.api``, the gate passes naming it inherited
    green_xml = ("<testsuite><testcase name=\"the-one\" classname=\"c\">"
                 "<failure message=\"x\"/></testcase>"
                 "<testcase name=\"new-one\" classname=\"c\"/></testsuite>")
    _member_commands(hub, green_xml)
    code, out, err = vsdd(hub, "gate", "green", "--story", "S-1.01", "--run", run,
                          "--json", key=caller(hub), tmp=_home())
    assert code == 0, (out, err)
    green = json.loads(out)
    assert green["passed"] is True, green
    assert green["metrics"]["inherited"] == 1, green
    assert (hub / ".worktrees" / "S-1.01" / "report.xml").is_file()
    # the gate measured green with the member's baseline applied: the lint
    # part rose at the story's base into ingest.api — the take and the
    # reload read the member's record (the widening's WR-hub-gates-C2-2)
    assert green["metrics"]["baseline"] == "ingest", green
    member_after = BL.read(hub, "ingest", repo="api")
    assert member_after.parts["lint"].count == 1, member_after.parts["lint"]
    assert BL.read(hub, "ingest") is None  # no top-level record was touched
    # a story that names no member is refused, the members named
    story_file = next((hub / ".factory" / "stories").glob("*/S-1.01.md"))
    story_file.write_text(story_file.read_text().replace("repo: api", "x: api"))
    with pytest.raises(gatelib.Refused) as excinfo:
        gatelib.resolve_story(hub, "S-1.01", run)
    assert "names no member" in str(excinfo.value)


# -- g::refused --------------------------------------------------------------

def test_refused(tmp_path):
    """Row 8: ``--repo`` of no entry and in a single project; no ``--repo``
    and no repository in the run — each refused, naming the command and the
    members or the entry."""
    hub = make_hub(tmp_path)
    from vsdd.state import locks
    from vsdd.state import hub as SH

    site = SH.site(hub, "")
    begun = locks.run_begin(
        hub, scope=SH.scopes(hub, site)[0], workflow="wave", subject="",
        session=SESSION, cycle="c-1", repository="", stories=[],
    )
    run = begun["run"]["id"]
    # no --repo, a run with no repository: the command and the members
    result = gate_wave.measure(hub, "W-01", run)
    assert result["ok"] is False
    assert result["error"].startswith("gate wave at a hub needs --repo <name>")
    assert "api, web" in result["error"]
    # repo_needed through the dispatcher is exit 2, and the remedy runs as
    # typed (the widening's WR-hub-gates-12); each call carries the caller
    # marker the suite's one writer makes
    code, out, err = vsdd(hub, "gate", "wave", "--wave", "W-01", "--run", run,
                          "--json", key=caller(hub), tmp=_home())
    assert code == 2, (out, err)
    assert "gate wave at a hub needs --repo <name>" in json.loads(out)["error"]
    code, out, err = vsdd(hub, "gate", "wave", "--wave", "W-01", "--run", run,
                          "--repo", "api", "--json", key=caller(hub), tmp=_home())
    assert code != 2, (out, err)  # the typed remedy passes the refusal
    # --repo of no entry: M6, the remedy is an entry's name
    result = gate_wave.measure(hub, "W-01", run, repo="nope")
    assert result["error"] == "--repo nope is no [[repo]] entry: name one of api, web"
    # --repo in a single project: M1
    from tests.unit._repo import make_project

    single = make_project(tmp_path)
    from vsdd.state import hub as SH_single
    from vsdd.state import locks as locks_single

    one = SH_single.site(single, "")
    single_run = locks_single.run_begin(
        single, scope=SH_single.scopes(single, one)[0], workflow="wave", subject="",
        session=SESSION, cycle="c-1", repository="", stories=[],
    )["run"]["id"]
    result = gate_wave.measure(single, "W-01", single_run, repo="api")
    assert result["error"] == "--repo api: this project is not a hub"
    # the sweep's own words
    from vsdd.gates import gate_sweep

    result = gate_sweep.measure(hub, "", run)
    assert result["error"].startswith("gate sweep at a hub needs --repo <name>")
    # the release gate's own words on the hub with members
    # (co-final-product-119-C2-1): held by name, as the wave's and the
    # sweep's are — the measure's answer and the dispatcher's exit
    from vsdd.gates import gate_release

    result = gate_release.measure(hub, "", run)
    refusal = "gate release at a hub needs --repo <name> (members: api, web)"
    assert result["error"] == refusal, result
    code, out, err = vsdd(hub, "gate", "release", "--run", run, "--json",
                          key=caller(hub), tmp=_home())
    assert code == 2, (out, err)
    assert json.loads(out)["error"] == refusal
    # gate ingest outside the mapping once (the widening's WR-hub-gates-12):
    # --repo of no entry through the dispatcher is exit 2, the M6 text
    from vsdd.state import hub as SH_member

    ingest_run = locks.run_begin(
        hub, scope=SH.scopes(hub, SH_member.site(hub, "api"))[0],
        workflow="ingest", subject="", session=SESSION, cycle="c-1",
        repository="", stories=[],
    )["run"]["id"]
    code, out, err = vsdd(hub, "gate", "ingest", "--run", ingest_run,
                          "--repo", "nope", "--json", key=caller(hub),
                          tmp=_home())
    assert code == 2, (out, err)
    # the exact error, no 'internal error' wrapper: the catch held by hg-17
    # carried the HubError for the mapping (the widening's WR-hub-gates-12)
    assert json.loads(out)["error"] == "--repo nope is no [[repo]] entry: name one of api, web"
    # the resolution's own refusal text: the code a gate answers or carries
    from vsdd.hub import HubError

    with pytest.raises(HubError) as hub_exc:
        hubgate.sites(hub, run, config=None)
    assert hub_exc.value.code == "repo_needed"
    assert hub_exc.value.message.startswith("the gate at a hub needs --repo <name>")
    # the one exit mapping holds every code the site resolution can reach,
    # and gate release answers the same code's exit on the same input (the
    # widening's widen-hub-gates-r1-C2-1). repo_needed: a hub with no
    # [[repo]] entry and a run with no repository — gate ingest through the
    # dispatcher, gate release on the same input, both exit 2
    empty = make_hub(tmp_path / "hub-empty", members=())
    empty_run = locks.run_begin(
        empty, scope=SH.scopes(empty, SH.site(empty, ""))[0],
        workflow="ingest", subject="", session=SESSION, cycle="c-1",
        repository="", stories=[],
    )["run"]["id"]
    code, out, err = vsdd(empty, "gate", "ingest", "--run", empty_run,
                          "--json", key=caller(empty), tmp=_home())
    assert code == 2, (out, err)
    assert json.loads(out)["error"].startswith(
        "gate ingest at a hub needs --repo <name>"), out
    assert hubgate.exit_code({"_hub": "repo_needed"}) == 2
    # the ingest run holds the hub scope until it is released; the wave run
    # of the release leg waits on it
    code, out, err = vsdd(empty, "lock", "release", "--json",
                          key=caller(empty), tmp=_home())
    assert code in (0, 1), out
    empty_wave = locks.run_begin(
        empty, scope=SH.scopes(empty, SH.site(empty, ""))[0],
        workflow="wave", subject="", session=SESSION, cycle="c-1",
        repository="", stories=[],
    )["run"]["id"]
    code, out, err = vsdd(empty, "gate", "release", "--run", empty_wave,
                          "--json", key=caller(empty), tmp=_home())
    assert code == 2, (out, err)
    assert "needs --repo <name>" in json.loads(out)["error"], out
    # unknown_repo: the same exits both commands answer (the ingest leg
    # above pinned exit 2 and the exact text)
    wave_run = locks.run_begin(
        hub, scope=SH.scopes(hub, SH.site(hub, ""))[0], workflow="wave",
        subject="", session=SESSION, cycle="c-1", repository="", stories=[],
    )["run"]["id"]
    code, out, err = vsdd(hub, "gate", "release", "--run", wave_run,
                          "--repo", "nope", "--json", key=caller(hub),
                          tmp=_home())
    assert code == 2, (out, err)
    # member_missing: the entry's checkout not standing is a member's own
    # state — exit 1 through the same mapping, in both commands
    import shutil

    gone = make_hub(tmp_path / "hub-gone")
    shutil.move(str(gone / "repos" / "api"), str(tmp_path / "api-away"))
    gone_run = locks.run_begin(
        gone, scope=SH.scopes(gone, SH.site(gone, ""))[0],
        workflow="ingest", subject="", session=SESSION, cycle="c-1",
        repository="", stories=[],
    )["run"]["id"]
    code, out, err = vsdd(gone, "gate", "ingest", "--run", gone_run,
                          "--repo", "api", "--json", key=caller(gone),
                          tmp=_home())
    assert code == 1, (out, err)
    assert hubgate.exit_code({"_hub": "member_missing"}) == 1
    code, out, err = vsdd(gone, "lock", "release", "--json",
                          key=caller(gone), tmp=_home())
    assert code in (0, 1), out
    gone_wave = locks.run_begin(
        gone, scope=SH.scopes(gone, SH.site(gone, ""))[0],
        workflow="wave", subject="", session=SESSION, cycle="c-1",
        repository="", stories=[],
    )["run"]["id"]
    code, out, err = vsdd(gone, "gate", "release", "--run", gone_wave,
                          "--repo", "api", "--json", key=caller(gone),
                          tmp=_home())
    assert code == 1, (out, err)
    # gate release in a single project with --repo: M1, and through the
    # dispatcher exit 2 (the widening's WR-hub-gates-C1-4)
    from vsdd.gates import gate_release

    released = gate_release.measure(single, "", single_run, repo="api")
    assert released["error"] == "--repo api: this project is not a hub"
    code, out, err = vsdd(single, "gate", "release", "--run", single_run,
                          "--repo", "api", "--json", key=caller(single),
                          tmp=_home())
    assert code == 2, (out, err)
    assert "--repo api: this project is not a hub" in json.loads(out)["error"]
    # gate ingest in a single project with --repo is inside the one mapping
    # too: exit 2, the exact M1 text (the widening's WR-hub-gates-12)
    single_ingest = locks_single.run_begin(
        single, scope=SH_single.scopes(single, one)[0], workflow="ingest",
        subject="", session=SESSION, cycle="c-1", repository="", stories=[],
        parent=single_run,
    )["run"]["id"]
    code, out, err = vsdd(single, "gate", "ingest", "--run", single_ingest,
                          "--repo", "api", "--json", key=caller(single),
                          tmp=_home())
    assert code == 2, (out, err)
    assert json.loads(out)["error"] == "--repo api: this project is not a hub"
    # --only of no check of the release gate is the base's usage error again,
    # exit 2 at the head of the measure, before the hub branch: nothing is
    # measured and nothing is written under <cycle>.nosuch (the widening's
    # WR-hub-gates-C2-1), in the single project and at the hub
    code, out, err = vsdd(single, "gate", "release", "--only", "nosuch",
                          "--run", single_run, "--json", key=caller(single),
                          tmp=_home())
    assert code == 2, (out, err)
    assert json.loads(out)["error"] == (
        "--only 'nosuch' is not a check of the release gate")
    code, out, err = vsdd(hub, "gate", "release", "--only", "nosuch",
                          "--run", run, "--json", key=caller(hub), tmp=_home())
    assert code == 2, (out, err)
    assert json.loads(out)["error"] == (
        "--only 'nosuch' is not a check of the release gate")
    for measured in (hub, single):
        evidence = measured / ".factory" / "local" / "evidence"
        found = list(evidence.rglob("*")) if evidence.exists() else []
        assert not any("nosuch" in str(one) for one in found), found
    # the wave gate's own configuration refusal on a project whose
    # configuration does not load, read before any site (the widening's
    # WR-hub-gates-7): a direct call answers it for both gates
    (single / ".factory" / "factory.toml").write_text("no = [toml", encoding="utf-8")
    from vsdd.gates import gate_wave as gate_wave_mod

    broken = gate_wave_mod.measure(single, "W-01", single_run)
    assert broken["ok"] is False
    assert broken["error"].startswith("the configuration could not be loaded:")
    from vsdd.gates import gate_sweep as gate_sweep_mod

    broken = gate_sweep_mod.measure(single, "", single_run)
    assert broken["ok"] is False
    assert broken["error"].startswith("the configuration could not be loaded:")


# -- g::ingest ---------------------------------------------------------------

def test_ingest(tmp_path):
    """Row 3: one run over every member, a baseline a member
    (``ingest.<repo>``); a later member by ``--repo`` alone; a kill between
    two members leaves the earlier members' records (5.2)."""
    hub = make_hub(tmp_path)
    from vsdd.state import hub as SH
    from vsdd.state import locks
    from vsdd.gates import gate_ingest

    _config_set(hub, "commands.test", "echo '<testsuite/>' > report.xml")
    _config_set(hub, "commands.test_report", "junit:report.xml")
    site = SH.site(hub, "")
    from vsdd.state.cycles import STANDING as _standing

    run = locks.run_begin(
        hub, scope=SH.scopes(hub, site)[0], workflow="ingest", subject="",
        session=SESSION, cycle=_standing, repository="", stories=[],
    )["run"]["id"]
    analysis = hub / ".factory" / "analysis" / "codebase"
    analysis.mkdir(parents=True)
    # each member's source files, cited in the member-path form (3.3): the
    # member's directory under the project root, then the file's path
    (analysis / "map.md").write_text(
        "The blade: `repos/api/app.py` and `repos/api/readme.md`.\n"
        "The other: `repos/web \u00e9/app.py` and `repos/web \u00e9/readme.md`.\n")
    # a member whose baseline job is still queued: its answer is returned at
    # once, never swallowed into the join (the widening's WR-hub-gates-4)
    pending = gate_ingest.measure(hub, "", run, wait=0)
    assert pending.get("state") == "pending", pending
    result = gate_ingest.measure(hub, "", run, wait=180)
    assert result["ok"] is True and result["passed"] is True, result
    assert "repos" in result["metrics"]
    # the joined answer carries the coverage keys beside metrics.repos, the
    # relay record stands at the hub head, and the evidence path is named
    # (the widening's WR-hub-gates-4)
    for key in ("share", "threshold", "uncited", "uncited_total"):
        assert key in result["metrics"], key
    head = hubgate.hub_head(hub)  # the joined answer's sha, not the hub's HEAD
    from vsdd.gates.gate_ingest import _RELAY
    from vsdd.state.gate_evidence import evidence_read

    relay = evidence_read(hub, _RELAY["subject"], "ingest", head)
    assert relay is not None and relay.get("passed") is True
    assert result["evidence"], "the joined answer names its evidence"
    # the joined run is answered through the dispatcher while it stands
    # (the widening's WR-hub-gates-4) — before the checkpoint ends it
    code, out, err = vsdd(hub, "gate", "ingest", "--run", run, "--json",
                          key=caller(hub), tmp=_home())
    assert code == 0, (out, err)
    assert json.loads(out)["state"] == "joined"
    # the member's record stands under D4's name, ingest.<repo>; the
    # checkpoint closes it and SH.baselined reads the member then. The
    # world is the real survey's and checkpoint's alone — no hand closes a
    # member here (ORCH-1454): the review step's record stands in (the
    # suite's device, as the seam tests replay their steps) and the close
    # reads the verdict the suite's converged device gives it.
    from vsdd.state.cycles import STANDING, closure_read

    for name in ("api", "web"):
        record = closure_read(hub, STANDING, "ingest", name)
        assert record is not None and record.get("baseline"), name
        assert record["subject"] == name
    from tests.unit.caller_markers import shipped
    from vsdd.state import steps as steps_store

    steps_store.store_step(
        hub,
        {"step": {"run": run, "workflow": "ingest", "name": "review",
                  "subject": "", "method": "port-analysis", "attempt": 1},
         "status": "done", "summary": "", "head": head,
         "artifacts": [], "gates": [], "data": {}},
        "vsdd-factory:codebase-analyzer", head, origin=shipped(),
    )
    import vsdd.state as state_pkg
    from vsdd.state import verdicts as _verdicts

    real_verdict = _verdicts.verdict

    def _converged(project, subject, workflow="story", **_waivers):
        if workflow in ("plan", "spec", "ingest", "feature"):
            return {"outcome": "converged", "reason": "clean", "head": "h0",
                    "blocking": [], "advisory": [], "deferred": [],
                    "dismissed": [], "coverage_missing": [],
                    "subject": subject}
        return real_verdict(project, subject, workflow=workflow)

    _verdicts.verdict = _converged
    try:
        code, out, err = vsdd(hub, "checkpoint", "ingest", "--run", run,
                              "--json", key=caller(hub), tmp=_home())
    finally:
        _verdicts.verdict = real_verdict
        state_pkg.__dict__.pop("verdict", None)
    assert code == 0, (out, err)
    assert SH.baselined(hub, "api") is True
    assert SH.baselined(hub, "web") is True
    # the member's baseline reads whole \u2014 its pages are the member's, its
    # facts set \u2014 and the top level holds no record (the widening's
    # WR-hub-gates-3)
    from vsdd.gates import baseline as BL

    member = BL.read(hub, "ingest", repo="api")
    assert member is not None and member.facts.get("junit") is True
    assert BL.read(hub, "ingest") is None  # no top-level record
    # paged lists, too: the contracts pages are written and read under the
    # member's subject, so a rewrite and a read meet (the widening's
    # WR-hub-gates-3, hg-15); a head the record does not name forces the
    # rewrite
    BL.create(hub, "ingest", head="b" * 40,
              contracts=["BC-1", "BC-2", "BC-3"], replace=True, repo="api")
    reread = BL.read(hub, "ingest", repo="api")
    assert reread is not None
    assert reread.contracts == frozenset({"BC-1", "BC-2", "BC-3"})
    # the later member alone: the run's own repository, no --repo given —
    # the run begun with repository=web measures web alone (the widening's
    # WR-hub-gates-4); the joined run ended at its checkpoint, and the
    # end is set once
    from vsdd.state import runs as runs_mod

    runs_mod.run_end(hub, run)
    run_web = locks.run_begin(
        hub, scope=SH.scopes(hub, site)[0], workflow="ingest", subject="",
        session=SESSION, cycle="c-1", repository="web", stories=[],
    )["run"]["id"]
    result = gate_ingest.measure(hub, "", run_web)
    assert result["ok"] is True and result["passed"] is True
    assert result["repo"] == "web"
    # through the dispatcher: the run's own member answers with exit 0, its
    # name under the answer (the widening's WR-hub-gates-4)
    code, out, err = vsdd(hub, "gate", "ingest", "--run", run_web,
                          "--json", key=caller(hub), tmp=_home())
    assert code == 0, (out, err)
    assert json.loads(out)["repo"] == "web"
    # the same member asked by --repo: the dispatcher measures it too —
    # exit 0, the member's name, one member, so nothing is joined under
    # metrics.repos (the widening's widen-hub-gates-r1-C1-2)
    code, out, err = vsdd(hub, "gate", "ingest", "--run", run_web, "--repo",
                          "web", "--json", key=caller(hub), tmp=_home())
    assert code == 0, (out, err)
    by_repo = json.loads(out)
    assert by_repo["repo"] == "web", by_repo
    assert "repos" not in by_repo.get("metrics", {}), by_repo
    # a tag named like the member's integration branch shadows nothing: the
    # measured head is the branch tip, read verified (the widening's
    # WR-hub-gates-C2-3). The member commits first, so the tag hangs at an
    # older commit that exists — the fixture's seed alone is one commit, and
    # a tag at its `~1` would not resolve (the widening's
    # widen-hub-gates-r1-C1-1)
    (hub / "repos" / "api" / "tag-note.txt").write_text("tag\n", encoding="utf-8")
    _member_commit(hub / "repos" / "api", "the tagged past")
    api_tip = _member_head(hub, "api")
    subprocess.run(["git", "-C", str(hub / API), "tag", "main", f"{api_tip}~1"],
                   capture_output=True, text=True, check=True)
    tagged_sha = _git(hub / API, "rev-parse", "refs/tags/main").strip()
    assert tagged_sha != api_tip, (tagged_sha, api_tip)
    runs_mod.run_end(hub, run_web)
    # a run with no repository asked by --repo alone: the member measured
    # alone on a run whose scope is the hub's (the widening's
    # widen-hub-gates-r1-C1-2 — the leg above began its run with
    # repository=web, so there --repo added nothing the leg measures)
    run_plain = locks.run_begin(
        hub, scope=SH.scopes(hub, site)[0], workflow="ingest", subject="",
        session=SESSION, cycle="c-1", repository="", stories=[],
    )["run"]["id"]
    result = gate_ingest.measure(hub, "", run_plain, repo="web", wait=180)
    assert result["ok"] is True and result["passed"] is True, result
    assert result["repo"] == "web", result
    assert "repos" not in result.get("metrics", {}), result
    code, out, err = vsdd(hub, "gate", "ingest", "--run", run_plain, "--repo",
                          "web", "--wait", "180", "--json", key=caller(hub),
                          tmp=_home())
    assert code == 0, (out, err)
    plain = json.loads(out)
    assert plain["repo"] == "web", plain
    assert "repos" not in plain.get("metrics", {}), plain
    runs_mod.run_end(hub, run_plain)
    tagged_run = locks.run_begin(
        hub, scope=SH.scopes(hub, site)[0], workflow="ingest", subject="",
        session=SESSION, cycle="c-1", repository="api", stories=[],
    )["run"]["id"]
    tagged = gate_ingest.measure(hub, "", tagged_run, repo="api", wait=180)
    assert tagged["ok"] is True, tagged
    assert tagged["sha"] == api_tip, tagged
    # a member whose measurement raises: named, never a pass
    run_bad = locks.run_begin(
        hub, scope=SH.scopes(hub, site)[0], workflow="ingest", subject="",
        session=SESSION, cycle="c-1", repository="api", stories=[],
    )["run"]["id"]
    (hub / "repos" / "api" / "tag-note.txt").unlink()  # the tag leg's litter
    (hub / "repos" / "api" / "app.py").unlink()
    (hub / "repos" / "api" / "readme.md").unlink()
    _member_commit(hub / "repos" / "api", "drop the source")
    result = gate_ingest.measure(hub, "", run_bad, repo="api")
    assert result["passed"] is False
    assert "no source file" in " ".join(result.get("failures") or [])


# -- g::missing --------------------------------------------------------------

def test_missing(tmp_path):
    """5.1: a member not cloned is ``member_missing``; ``--repo`` of no
    entry names the entry."""
    hub = make_hub(tmp_path)
    from vsdd.gates import gate_wave
    from vsdd.state import locks
    from vsdd.state import hub as SH

    site = SH.site(hub, "")
    run = locks.run_begin(
        hub, scope=SH.scopes(hub, site)[0], workflow="wave", subject="",
        session=SESSION, cycle="c-1", repository="web", stories=[],
    )["run"]["id"]
    # the ingest loop's per-member catch (the widening's WR-hub-gates-12):
    # a member's own HubError inside the loop is carried for the exit
    # mapping, the joined answer naming it — never a raw raise (hg-45)
    from vsdd.gates import gate_ingest
    from vsdd.hub import HubError as _HubError

    joined_run = locks.run_begin(
        hub, scope=SH.scopes(hub, SH.site(hub, "api"))[0], workflow="ingest",
        subject="", session=SESSION, cycle="c-1", repository="", stories=[],
    )["run"]["id"]
    real_measure_one = gate_ingest._measure_one

    def _raising(root_, run_, site, **k):
        raise _HubError("member_missing", "member web is not cloned at .factory")

    gate_ingest._measure_one = _raising
    try:
        carried = gate_ingest.measure(hub, "", joined_run)
    finally:
        gate_ingest._measure_one = real_measure_one
    assert "member web is not cloned at .factory" in carried["error"], carried
    # web is cloned; the refusal rows of a member that is not
    import shutil

    (hub / "repos" / "web \u00e9").rename(hub / "repos" / "web-gone")
    shutil.rmtree(hub / "repos" / "web-gone", ignore_errors=True)
    assert not (hub / "repos" / "web \u00e9").exists()
    result = gate_wave.measure(hub, "W-01", run)
    assert result["ok"] is False
    assert result["error"].startswith("member web is not cloned at")
    assert "--fix" in result["error"]
    # through the dispatcher the member's own state is exit 1 (the carried
    # code, one mapping: the widening's WR-hub-gates-12)
    code, out, err = vsdd(hub, "gate", "wave", "--wave", "W-01", "--run", run,
                          "--json", key=caller(hub), tmp=_home())
    assert code == 1, (out, err)
    assert "member web is not cloned at" in json.loads(out)["error"]
    # gate ingest through the dispatcher, web removed, --repo web: the
    # member's own state is exit 1, the exact M4 text (the widening's
    # WR-hub-gates-12)
    ingest_run = locks.run_begin(
        hub, scope=SH.scopes(hub, SH.site(hub, "api"))[0], workflow="ingest",
        subject="", session=SESSION, cycle="c-1", repository="", stories=[],
        parent=joined_run,
    )["run"]["id"]
    code, out, err = vsdd(hub, "gate", "ingest", "--run", ingest_run,
                          "--repo", "web", "--json", key=caller(hub),
                          tmp=_home())
    assert code == 1, (out, err)
    assert json.loads(out)["error"].startswith("member web is not cloned at")


def test_missing_member_flag_checks_name_it(tmp_path):
    """5.1 row 1 through the flag checks (widen-hub-gates-r2-C2-1): with a
    member not cloned, the plan gate and the spec gate's flag answer name
    the member with the M4 sentence, exit 1, and no answer says
    ``internal error``; a story of the cloned member is measured at its own
    gate; and the checks themselves turn the member's site fault into the
    unmeasured finding — the head's translation — never a raise."""
    import shutil

    hub = make_hub(tmp_path)
    from tests.unit.flags_plan_project import (
        approve,
        decision_record,
        proposal,
    )
    from tests.unit.hub_project import admitted_story
    from vsdd.flags import plan_checks as PC

    run_id = admitted_story(hub, tmp_path, story="S-1.01", repo="api")
    proposal(hub, detected=True, interface=["interface/i.py"])
    decision_record(hub)
    approve(hub, flags="named")
    from vsdd.flags.fill import fill

    fill(hub)
    key = caller(hub)
    home = _home()
    shutil.rmtree(hub / "repos" / "web é")

    # the plan gate over the cycle: exit 1, web named with the M4 sentence
    code, out, err = vsdd(hub, "gate", "plan", "--cycle", "c-1", "--json",
                          key=key, tmp=home)
    assert code == 1, (out, err)
    answer = json.loads(out)
    lines = " | ".join(answer.get("failures") or [])
    assert "web: member web is not cloned at" in lines, lines
    assert "internal error" not in lines and "internal error" not in err

    # the spec gate --only flags: the same answer
    code, out, err = vsdd(hub, "gate", "spec", "--only", "flags", "--json",
                          key=key, tmp=home)
    assert code == 1, (out, err)
    answer = json.loads(out)
    lines = " | ".join(answer.get("failures") or [])
    assert "web: member web is not cloned at" in lines, lines
    assert "internal error" not in lines and "internal error" not in err

    # a story of the cloned member is measured at its own gate: api's own
    # flags answer is unmeasured nowhere, and nothing crashed
    code, out, err = vsdd(hub, "gate", "plan", "--story", "S-1.01",
                          "--run", run_id, "--json", key=key, tmp=home)
    assert code != 2, (out, err)
    assert "internal error" not in (out + err)
    flags = (json.loads(out).get("metrics") or {}).get("flags") or {}
    assert flags.get("unmeasured") == [], flags

    # the head's translation at the checks themselves: the member's site
    # fault is the unmeasured finding naming the member, never a raise
    out_plan = PC.plan(hub, "c-1", repo="web")
    assert any("member web is not cloned at" in one
               for one in out_plan.metrics["unmeasured"]), out_plan.metrics
    out_choice = PC.choice(hub, repo="web")
    assert any("member web is not cloned at" in one
               for one in out_choice.metrics["unmeasured"]), out_choice.metrics
    assert any("member web is not cloned at" in str(one.get("title", ""))
               for one in out_choice.findings), out_choice.findings


# -- g::env ------------------------------------------------------------------

def test_env(tmp_path):
    """Row 6: ``env start --subject <story>`` runs the member's
    ``commands.run`` in its tree — the member's own override, not the hub's;
    ``--subject x --repo api --head`` runs in the member's integration
    worktree; at a hub with no ``--repo`` the refusal names the command and
    the members."""
    hub = make_hub(tmp_path)
    _config_set(hub, "branches.integration", "main")
    _config_set(hub, "commands.run", "echo {port} > started.txt; sleep 30")
    # the api member's view replaces the commands section whole (D2): its
    # own run command, so the hub's is provably not the one used
    factory = hub / ".factory" / "factory.toml"
    text = factory.read_text()
    at = text.index('[[repo]]\nname = "web')
    factory.write_text(text[:at] +
                       '[repo.commands]\n'
                       'run = "echo {port} > member-marker.txt; sleep 30"\n\n' +
                       text[at:], encoding="utf-8")
    from tests.unit.hub_project import admitted_story
    from vsdd.gates import env

    admitted_story(hub, tmp_path, story="S-1.01", repo="api")
    who = {"session_id": SESSION, "agent_id": "a1"}
    # a story of the member: the product runs in the story's worktree under
    # the hub, with the member's view governing
    output, code = env.start(hub, "S-1.01", who)
    assert code == 0, output
    started = hub / ".worktrees" / "S-1.01" / "member-marker.txt"
    assert started.is_file(), output
    assert (hub / ".worktrees" / "S-1.01" / "started.txt").exists() is False
    env.stop(hub, who, terminal=False)
    # a non-story subject at the member's integration tree, at its head
    head = _member_head(hub, "api")
    output, code = env.start(hub, "cycle-x", who, head=head, repo="api")
    assert code == 0, output
    member_tree = hub / ".worktrees" / "_integration" / "api"
    assert (member_tree / "member-marker.txt").is_file()
    assert output["head"] == head
    env.stop(hub, who, terminal=False)
    # at a hub with no --repo and no story: the repo_needed refusal, a usage
    # error since the widening's WR-hub-gates-12 — exit 2 through the
    # command, the members named
    with pytest.raises(ValueError) as excinfo:
        env.start(hub, "cycle-x", who, head=head)
    assert "env start at a hub needs --repo <name>" in str(excinfo.value)
    code, out, err = vsdd(hub, "env", "start", "--subject", "cycle-x",
                          "--head", head, "--json", key=caller(hub), tmp=_home())
    assert code == 2, (out, err)
    assert "env start at a hub needs --repo <name>" in err
    # --repo of no entry: M6, a usage error, exit 2, through the command
    code, out, err = vsdd(hub, "env", "start", "--subject", "cycle-x",
                          "--head", head, "--repo", "nope", tmp=_home())
    assert code == 2, (out, err)
    assert "--repo nope is no [[repo]] entry" in err


# -- g::route ----------------------------------------------------------------

def test_route(tmp_path):
    """Row 5 at the seam: the route's ``cross_repo`` names members, and the
    plan gate's H-REPO row holds a story naming no entry and, on a fast
    route, one outside the delta's."""
    from vsdd.gates import gate_plan

    hub = make_hub(tmp_path)
    _config_set(hub, "commands.test", "echo '<testsuite/>' > report.xml")
    # H-REPO by hand: a story naming no entry, and a fast-route story
    # outside the delta's members
    story = {
        "id": "S-1.01", "rel": ".factory/stories/E-1/S-1.01.md",
        "meta": {"repo": "nope"},
    }
    ctx = {
        "root": hub, "config": None, "route": "bugfix",
        "cycle_stories": [story], "stories": [story], "cross_repo": ["web"],
    }
    findings = gate_plan._h_repo(ctx)
    assert any("no [[repo]] entry" in one["title"] for one in findings)
    story_in = dict(story, meta={"repo": "api"})
    ctx2 = dict(ctx, cycle_stories=[story_in], stories=[story_in],
                cross_repo=["api"])
    assert gate_plan._h_repo(ctx2) == []  # inside the delta's members: held
    # a story of no member at all
    story_bare = dict(story, meta={})
    ctx3 = dict(ctx, cycle_stories=[story_bare], stories=[story_bare])
    findings = gate_plan._h_repo(ctx3)
    assert any("names no member" in one["title"] for one in findings)
    # in a single project the row is silent
    from tests.unit._repo import make_project

    single = make_project(tmp_path)
    ctx4 = dict(ctx2, root=single, cross_repo=["web"])
    assert gate_plan._h_repo(ctx4) == []
    # a --story gate judges the named story alone: the sibling naming no
    # entry stays unjudged (the widening's WR-hub-gates-20)
    from vsdd.gates import hubgate

    story_ok = dict(story, meta={"repo": "api"})
    sibling = dict(story, id="S-9.01",
                   rel=".factory/stories/E-9/S-9.01.md", meta={})
    ctx5 = dict(ctx2, story=story_ok,
                cycle_stories=[story_ok, sibling])
    assert hubgate.plan_rows(ctx5) == []


# -- g::proofs ---------------------------------------------------------------

def test_proofs(tmp_path):
    """5.3: a stranger repository's worktree at the member's integration
    path is ``occupied``, untouched, through the home with ``repo``."""
    hub = make_hub(tmp_path)
    head = _member_head(hub, "api")
    stranger = hub / ".worktrees" / "_integration" / "api"
    stranger.mkdir(parents=True)
    _git(stranger, "init", "-q", "-b", "main")
    (stranger / "keep.txt").write_text("keep", encoding="utf-8")
    _git(stranger, "add", "-A")
    _git(stranger, "commit", "-qm", "stranger")
    with gatelib.integration_under_lock(hub, head, wait=1.0, repo="api") as (
        _tree, refused
    ):
        assert refused
        assert "not the tool's worktree" in refused or "occupied" in refused
        # the tree named relative to the root, the member's own at a hub
        # (the widening's WR-hub-gates-C1-1)
        assert refused.startswith(".worktrees/_integration/api "), refused
    assert (stranger / "keep.txt").read_text(encoding="utf-8") == "keep"
    # the member's own integration worktree is set and forced to the head
    import shutil

    shutil.rmtree(stranger)
    with gatelib.integration_under_lock(hub, head, wait=1.0, repo="api") as (
        tree, refused
    ):
        assert refused == ""
        assert Path(tree) == hub / ".worktrees" / "_integration" / "api"
        assert WT.head(tree) == head


# -- g::wave ------------------------------------------------------------------

def _admitted_pair(hub, tmp_path):
    """Two admitted stories, one a member: ``S-1.01`` of ``api`` and
    ``S-2.01`` of ``web``, one run at the hub level, and the plan closure
    that places both into ``W-01``."""
    from tests.unit.hub_project import admitted_story
    from vsdd.state import hub as SH
    from vsdd.state import locks
    from vsdd.state.cycles import closure_update

    _config_set(hub, "commands.test", "echo '<testsuite/>' > report.xml")
    _config_set(hub, "commands.test_report", "junit:report.xml")
    run_api = admitted_story(hub, tmp_path, story="S-1.01", repo="api")
    admitted_story(hub, tmp_path, story="S-2.01", repo="web")
    closure_update(hub, "c-1", "plan", "",
                   lambda r: r.setdefault("waves", {}).update(
                       {"W-01": ["S-1.01", "S-2.01"]}))
    site = SH.site(hub, "")
    run = locks.run_begin(
        hub, scope=SH.scopes(hub, site)[0], workflow="wave", subject="",
        session=SESSION, cycle="c-1", repository="", stories=[],
    )["run"]["id"]
    _ = run_api
    return run


def _deliver(hub, story: str, member: str) -> str:
    """The story's closure delivered at its member's own head."""
    from vsdd.state.cycles import closure_update

    head = _member_head(hub, member)
    closure_update(hub, "c-1", "story", story,
                   lambda r: r.setdefault("delivery", {}).update(merged_sha=head))
    return head


def test_wave(tmp_path):
    """Row 2: the run's member's part, measured in the member's integration
    tree and recorded under ``W-01.<repo>``; the other member's stories are
    not this part's to judge (the widening's WR-hub-gates-5)."""
    from vsdd.gates import gate_wave
    from vsdd.state.gate_evidence import evidence_read

    hub = make_hub(tmp_path)
    # the wave run first, at the hub level: the ingest run below is its child
    failing = ("echo '<testsuite><testcase name=\"the-one\" classname=\"c\">"
               "<failure message=\"x\"/></testcase></testsuite>' > report.xml")
    _config_set(hub, "commands.test", failing)
    from tests.unit.hub_project import admitted_story
    from vsdd.gates import gate_ingest
    from vsdd.state import hub as SH
    from vsdd.state import locks
    from vsdd.state.cycles import closure_update, cycle_read, cycle_write

    hub_site = SH.site(hub, "")
    run = locks.run_begin(
        hub, scope=SH.scopes(hub, hub_site)[0], workflow="wave", subject="",
        session=SESSION, cycle="c-1", repository="", stories=[],
    )["run"]["id"]
    # a member baseline before the cycle's specification settles (admission
    # approves it): the child ingest run measures the existing codebase
    ingest_run = locks.run_begin(
        hub, scope=SH.scopes(hub, hub_site)[0], workflow="ingest", subject="",
        session=SESSION, cycle="c-1", repository="api", stories=[], parent=run,
    )["run"]["id"]
    # the report command is set before the member's ingest reads it: the
    # record's tests part holds the failing case, not "none" (the widening's
    # WR-hub-gates-5)
    _config_set(hub, "commands.test_report", "junit:report.xml")
    started = gate_ingest.measure(hub, "", ingest_run, repo="api", wait=180)
    assert started.get("state") != "pending", started
    # the stories admitted, the plan closure placing both into W-01: the
    # cycle names the standing baseline, so the part's BL.load serves the
    # member's record and the failing case is inherited, not a finding —
    # what ``scope.repo`` is for (the widening's WR-hub-gates-5)
    _config_set(hub, "commands.test",
                "echo '<testsuite/>' > report.xml")
    _config_set(hub, "commands.test_report", "junit:report.xml")
    admitted_story(hub, tmp_path, story="S-1.01", repo="api")
    admitted_story(hub, tmp_path, story="S-2.01", repo="web")
    closure_update(hub, "c-1", "plan", "",
                   lambda r: r.setdefault("waves", {}).update(
                       {"W-01": ["S-1.01", "S-2.01"]}))
    _config_set(hub, "commands.test", failing)
    cycle_record = cycle_read(hub, "c-1")
    cycle_record["baseline"] = "ingest"
    cycle_write(hub, cycle_record)
    # neither story delivered: the api part waits on api's story alone —
    # web's undelivered story is not named (the member filter)
    result = gate_wave.measure(hub, "W-01", run, repo="api")
    assert result["passed"] is False
    assert "S-1.01" in result["error"]
    assert "S-2.01" not in result["error"]
    # delivered: the part measures in the member's own integration tree
    head = _deliver(hub, "S-1.01", "api")
    result = gate_wave.measure(hub, "W-01", run, repo="api", wait=180)
    assert result["ok"] is True, result
    assert result["subject"] == "W-01.api"
    assert result["worktree"].endswith("_integration/api")
    assert [one["id"] for one in result["stories"]] == ["S-1.01"]
    # the part's record stands under the member's subject, the bare wave's
    # does not exist
    assert evidence_read(hub, "W-01.api", "wave", head) is not None
    assert evidence_read(hub, "W-01", "wave", head) is None
    # the part judges the member's failing case inherited out of
    # ``ingest.api`` (the widening's WR-hub-gates-5)
    result = gate_wave.measure(hub, "W-01", run, repo="api", wait=180)
    assert result["ok"] is True, result
    # the wave's metrics nest per check: the suite check names the inherited
    # case (the story gates lift theirs to the top level, gatelib's
    # metrics["inherited"])
    assert result["metrics"]["checks"]["suite"]["inherited"] == 1, result
    # a FAILING part: the fix story is served and carries its member —
    # ``kind: fix`` and ``repo: api`` in its frontmatter, hub-run's ``repo``
    # on the ``fixstories.fix_units`` call — never a refusal line of no
    # member (the wave-5 launch notes' correction 2, resolved by hub-run)
    _config_set(hub, "commands.test",
                "echo '<testsuite><testcase name=\"fresh-one\" classname=\"c\">"
                "<failure message=\"z\"/></testcase></testsuite>' > report.xml")
    # the head moves, so the passing record at the old head is not served:
    # the part measures anew (path F serves a pass at the same head)
    (hub / "repos" / "api" / "note.txt").write_text("more\n", encoding="utf-8")
    _member_commit(hub / "repos" / "api", "another change")
    result = gate_wave.measure(hub, "W-01", run, repo="api", wait=180)
    assert result["passed"] is False, result
    served = result.get("fix_units") or []
    assert served, result
    for one in served:
        story = (hub / ".factory" / "stories"
                 / f"E-{one['id'][2:].split('.')[0]}" / f"{one['id']}.md")
        frontmatter = story.read_text(encoding="utf-8")
        assert "kind: fix\nrepo: api" in frontmatter, frontmatter
    assert not any("names no member" in one for one in result["failures"]), result
    # a tag named like the member's integration branch shadows nothing: the
    # member's head is the branch tip, read verified (the widening's
    # WR-hub-gates-C2-3)
    (hub / "repos" / "api" / "tag-note.txt").write_text("tag\n", encoding="utf-8")
    _member_commit(hub / "repos" / "api", "the tagged past")
    tip = _member_head(hub, "api")
    _git(hub / API, "tag", "main", f"{tip}~1")
    result = gate_wave.measure(hub, "W-01", run, repo="api", wait=180)
    assert result["sha"] == tip, result
    assert result["metrics"]["baseline"] == "applied", result
    # the member's base-case reference is the member's own: the spec the
    # reference builder makes carries the repo key (the widening's
    # WR-hub-gates-C2-5), read here through the one home of the base cases
    from types import SimpleNamespace as _NS

    from vsdd.config import load as _load_config

    ref_scope = _NS(base="0" * 40, subject="W-01.api", tree=str(hub),
                    config=_load_config(hub / ".factory" / "factory.toml"),
                    repo="api")
    captured: list = []
    real_base_cases = gatelib.base_cases

    def _recording(ctx_, spec_, relative, outputs):
        captured.append(dict(spec_))
        return {}

    gatelib.base_cases = _recording
    try:
        gate_wave._reference_of(_NS(root=hub, key="probe"), ref_scope)
    finally:
        gatelib.base_cases = real_base_cases
    assert captured and captured[0].get("repo") == "api", captured


def test_sweep(tmp_path):
    """Row 4: the sweep over the run's member in its own tree (the
    widening's WR-hub-gates-5); a missing member names it."""
    from vsdd.gates import gate_sweep
    from vsdd.state import hub as SH
    from vsdd.state import locks

    hub = make_hub(tmp_path)
    site = SH.site(hub, "")
    run = locks.run_begin(
        hub, scope=SH.scopes(hub, site)[0], workflow="maintain", subject="",
        session=SESSION, cycle="c-1", repository="", stories=[],
    )["run"]["id"]
    result = gate_sweep.measure(hub, "", run, repo="api", wait=180)
    assert result["ok"] is True, result
    assert result["subject"], result
    # the member's head is the measured commit, read in the member (F2)
    assert result["sha"] == _member_head(hub, "api")
    # the sweep's scope carries the member's name: the rows key off it (the
    # widening's WR-hub-gates-10) — the construction read directly
    class _SweepCtx:
        root = hub
        config = None
        key = "cross"
        args = {"repo": "api"}

    scope = gate_sweep._scope_of(_SweepCtx(), WT, result["sha"])
    assert scope.repo == "api", scope
    # a member not cloned is named, with its remedy
    import shutil

    shutil.rmtree(hub / "repos" / "web é")
    result = gate_sweep.measure(hub, "", run, repo="web")
    assert result["ok"] is False
    assert "member web is not cloned at" in result["failures"][0]


def test_release(tmp_path):
    """Row 4 joined: one call over every member with a story, the joined
    answer's sha the hub head over EVERY member — on a hub where ``web``
    holds no story too (wave-5 ORDER.md 9.5, P1); each member measured under
    ``VH.unit_subject``'s name (the widening's WR-hub-gates-2)."""
    from vsdd.gates import gate_release
    from vsdd.state.gate_evidence import evidence_read

    hub = make_hub(tmp_path)
    run = _admitted_pair(hub, tmp_path)
    _deliver(hub, "S-1.01", "api")
    _deliver(hub, "S-2.01", "web")
    result = gate_release.measure(hub, "", run, wait=180)
    assert result["state"] == "joined", result
    assert result["ok"] is True, result
    # the sha is the hub head over every member, not one member's head
    every = hubgate.hub_head(hub)
    assert result["sha"] == every
    assert result["sha"] != _member_head(hub, "api")
    # P5: the joined release answer keeps no per-member rows; both members
    # are measured, each under unit_subject's name (the reads below)
    assert result["metrics"]["required"], result["metrics"]
    assert result["metrics"]["base"], result["metrics"]
    assert result["evidence"], "the joined answer names its evidence"
    # the members' records stand under unit_subject's names, the hub's own
    # does not
    assert evidence_read(hub, "c-1.api", "release", _member_head(hub, "api")) is not None
    assert evidence_read(hub, "c-1.web", "release", _member_head(hub, "web")) is not None
    assert evidence_read(hub, "c-1", "release", every) is None
    # no member's failure line appears twice (the widening's WR-hub-gates-4)
    assert len(result["failures"]) == len(set(result["failures"]))
    # the joined evidence names a record that stands — the first member's,
    # until hub-deliver writes the joined record at the hub head (the
    # widening's WR-hub-gates-C1-5)
    named = json.loads(Path(result["evidence"]).read_text(encoding="utf-8"))
    assert named["gate"] == "release"
    # a named member alone is that member's own answer, at the member's head
    result = gate_release.measure(hub, "", run, repo="api", wait=180)
    assert result.get("state", "served") != "joined"
    assert result["sha"] == _member_head(hub, "api")
    # a repeat call is served from the record under c-1.api: the same
    # evidence, no new job (the widening's WR-hub-gates-2) — nothing is
    # written under the bare cycle's name at the member's head
    again = gate_release.measure(hub, "", run, repo="api", wait=180)
    assert again["sha"] == result["sha"]
    assert again["evidence"] == result["evidence"]
    assert again.get("state", "served") != "joined"
    # the repeat is SERVED from the record under <cycle>.<repo>: the served
    # answer is the cached one, a re-measurement is not (the widening's
    # WR-hub-gates-2)
    assert again["metrics"]["cached"] is True, again
    assert evidence_read(hub, "c-1", "release", _member_head(hub, "api")) is None
    # the api part's measured scope holds only api's story (the worker's
    # unit filter, the widening's WR-hub-gates-2)
    from vsdd.gates import gate_release as gr

    seen_scopes: list = []
    seen_repos: list = []
    real_scope = gr._scope

    def _spy(root_, config_, cycle_, base_, head_, stories, **k):
        seen_scopes.append([one["id"] for one in stories])
        built = real_scope(root_, config_, cycle_, base_, head_, stories, **k)
        seen_repos.append(built.repo)
        return built

    gr._scope = _spy
    try:
        gate_release.measure(hub, "", run, repo="api", wait=180)
    finally:
        gr._scope = real_scope
    # the first build is the measure's own scope; a later one may serve
    assert seen_scopes and seen_scopes[0] == ["S-1.01"], seen_scopes
    # the release scope carries the member's name: the rows and the unit
    # filter key off it (the widening's WR-hub-gates-10)
    assert seen_repos and all(one == "api" for one in seen_repos), seen_repos
    # standing at the hub head after the joined release: ok true, complete
    # true, sha the hub head (the widening's WR-hub-gates-6); with one
    # member removed, ok false and the member named
    from vsdd.gates import gate_release as GR

    standing = GR.standing(hub, "c-1", head=hubgate.hub_head(hub))
    assert standing["ok"] is True, standing
    assert standing["complete"] is True, standing
    assert standing["sha"] == every
    # a member whose release record is corrupt reads ok false INSIDE the
    # join: the aggregate runs and names the member (the widening's
    # WR-hub-gates-6) — the member stays cloned, so the join reaches its row
    for bad in (hub / ".factory" / "local" / "evidence" / "c-1.web").glob(
            "*.json"):
        bad.write_text("{", encoding="utf-8")
    broken = GR.standing(hub, "c-1", head=every)
    assert broken["ok"] is False, broken
    assert "web" in broken["error"], broken
    assert broken["complete"] is False, broken
    # the release gate at --wait 0 answers the pending member's answer
    # whole, exit 0, with its retry (the widening's WR-hub-gates-C1-3):
    # a fresh hub, so the release job has never run
    (tmp_path / "waiting").mkdir()
    waiting_hub = make_hub(tmp_path / "waiting")
    waiting_run = _admitted_pair(waiting_hub, tmp_path)
    _deliver(waiting_hub, "S-1.01", "api")
    _deliver(waiting_hub, "S-2.01", "web")
    code, out, err = vsdd(waiting_hub, "gate", "release", "--run", waiting_run,
                          "--wait", "0", "--json", key=caller(waiting_hub),
                          tmp=_home())
    assert code == 0, (out, err)
    pending = json.loads(out)
    assert pending["state"] == "pending", pending
    assert pending.get("retry"), pending


def test_release_q4_sub_record_under_the_member(tmp_path):
    """The Q4 sub-record of a member's ``--only`` call stands under the
    member's own subject (widen-hand-commits-r3-C1-2, tests alone:
    ``_measure_one``'s ``part=cycle_for_subject``, the widening's
    WR-hub-gates-2): after the joined measure, the named member's baseline
    call writes it under ``c-1.api.baseline`` — and nothing stands under the
    bare cycle's name. Without the ``part=`` argument the command's
    ``_ensure_q4`` reads the record under the bare cycle, finds none, and
    writes no sub-record (the break row wr-hub-gates-2-part-dropped)."""
    from vsdd.gates import gate_release
    from vsdd.state.gate_evidence import evidence_read

    hub = make_hub(tmp_path)
    run = _admitted_pair(hub, tmp_path)
    _deliver(hub, "S-1.01", "api")
    _deliver(hub, "S-2.01", "web")
    joined = gate_release.measure(hub, "", run, wait=180)
    assert joined["state"] == "joined", joined
    head = _member_head(hub, "api")
    # the joined call wrote no Q4 sub-record (the worker's sub-record write
    # is an --only call's)
    assert evidence_read(hub, "c-1.api.baseline", "release", head) is None
    part = gate_release.measure(hub, "", run, repo="api", only="baseline",
                                wait=180)
    assert part["passed"] is True, part.get("failures")
    assert evidence_read(hub, "c-1.api.baseline", "release", head) is not None
    assert evidence_read(hub, "c-1.baseline", "release", head) is None
    assert evidence_read(hub, "c-1", "release", head) is None


def test_cross_hold(tmp_path):
    """Row 5 through the real commands (the widening's WR-hub-gates-10):
    ``gate plan --story`` judges the named story — no finding names the
    member with no story, and a story naming no member is found; the feature
    run that opens the cycle stores the delta with ``cross_repo [web]``, the
    ``checkpoint feature`` holds 'the cross-repo story of web is not
    admitted' while web has no admitted story, and the hold is gone once one
    is admitted. The plan rows the checkpoint reads are these."""
    from tests.unit.gate_plan_project import delta_file
    from tests.unit.hub_project import admitted_story
    from vsdd.state import hub as SH
    from vsdd.state import locks
    from vsdd.state.cycles import closure_read, cycle_read, cycle_write

    hub = make_hub(tmp_path)
    _config_set(hub, "commands.test", "echo '<testsuite/>' > report.xml")
    _config_set(hub, "commands.test_report", "junit:report.xml")
    # the contract the story's criterion cites, a valid artifact (the shapes
    # of tests/unit/gate_plan_project.py, ids adjusted)
    subsystem = hub / ".factory" / "specs" / "architecture"
    subsystem.mkdir(parents=True, exist_ok=True)
    (subsystem / "SS-01.md").write_text(
        "---\nid: SS-01\ntitle: The one subsystem\nstatus: active\n---\n"
        "\n## Boundary\nEverything is here.\n")
    domain = hub / ".factory" / "specs" / "product" / "domain"
    domain.mkdir(parents=True, exist_ok=True)
    (domain / "core.md").write_text(
        "---\ntitle: The domain\n---\n"
        "\n## CAP-001: The capability\nThe capability the contract specifies.\n")
    contracts = hub / ".factory" / "specs" / "product" / "contracts" / "1.00"
    contracts.mkdir(parents=True, exist_ok=True)
    (contracts / "BC-1.00.001.md").write_text(
        "---\nid: BC-1.00.001\ntitle: The hub contract\nstatus: draft\n"
        "subsystem: SS-01\ncapability: CAP-001\norigin: new\n---\n"
        "\n## Behavior\nThe behaviour is specified.\n"
        "\n## Preconditions\nNone.\n"
        "\n## Postconditions\nThe behaviour holds.\n"
        "\n## Invariants\nIt stays true.\n"
        "\n## Edge cases\nThe empty case.\n"
        "\n## Test vectors\nOne vector.\n")
    story_run = admitted_story(hub, tmp_path, story="S-1.01", repo="api")
    story_file = next((hub / ".factory" / "stories").glob("*/S-1.01.md"))
    story_file.write_text(story_file.read_text().replace(
        "priority: P1", "priority: P1\npoints: 3"))
    # gate plan --story: the api story judged, no finding names web — the
    # hold is kept while the named member has no story
    code, out, err = vsdd(hub, "gate", "plan", "--story", "S-1.01",
                          "--run", story_run, "--json", key=caller(hub),
                          tmp=_home())
    assert code == 0, (out, err)
    planned = json.loads(out)
    assert "H-REPO" not in json.dumps(planned), planned
    # a story naming no member is found (H-REPO), through the same row
    from vsdd.gates import gate_plan

    bare = {"id": "S-9.01", "rel": ".factory/stories/E-9/S-9.01.md", "meta": {}}
    ctx = {
        "root": hub, "config": None, "route": "bugfix",
        "cycle_stories": [bare], "stories": [bare],
    }
    findings = gate_plan._h_repo(ctx)
    assert any("names no member" in one["title"] for one in findings)
    # the feature run that opens the cycle (CL-R1: no amendment, the cycle's
    # own request, the kind a feature's): `feature route --delta-file` then
    # stores the delta, web named while web holds no story
    record = cycle_read(hub, "c-1")
    record["kind"] = "feature"
    cycle_write(hub, record)
    feature_site = SH.site(hub, "")
    feature_run = locks.run_begin(
        hub, scope=SH.scopes(hub, feature_site)[0], workflow="feature",
        subject="", session=SESSION, cycle="c-1", repository="",
        stories=[], request=str(record.get("request", "")),
    )["run"]["id"]
    delta = delta_file(tmp_path, cross_repo=["web"], files_estimate=4,
                       contracts_changed=[], contracts_added=[])
    code, out, err = vsdd(hub, "feature", "route", "--delta-file", str(delta),
                          "--run", feature_run, "--json", key=caller(hub),
                          tmp=_home())
    assert code == 0, (out, err)
    # the delta stored, the named member read from the feature closure
    closure = closure_read(hub, "c-1", "feature", "")
    assert closure["delta"]["cross_repo"] == ["web"], closure
    # the feature workflow's checkpoint holds while web has no admitted story
    code, out, err = vsdd(hub, "checkpoint", "feature", "--run", feature_run,
                          "--json", key=caller(hub), tmp=_home())
    assert "the cross-repo story of web is not admitted" in out, (code, out, err)
    # the web story admitted: the hold is gone from the close
    admitted_story(hub, tmp_path, story="S-2.01", repo="web")
    code, out, err = vsdd(hub, "checkpoint", "feature", "--run", feature_run,
                          "--json", key=caller(hub), tmp=_home())
    assert "the cross-repo story of web is not admitted" not in out, \
        (code, out, err)
    # that first checkpoint's exit 1 ended its run, so the answer above came
    # from the closures without reaching assess: the release of the hold is
    # measured on a fresh feature run of the cycle (the widening's
    # WR-hub-gates-10), whose close runs assess and answers its verdict
    fresh_run = locks.run_begin(
        hub, scope=SH.scopes(hub, feature_site)[0], workflow="feature",
        subject="", session=SESSION, cycle="c-1", repository="",
        stories=[], amendment=True,
    )["run"]["id"]
    code, out, err = vsdd(hub, "checkpoint", "feature", "--run", fresh_run,
                          "--json", key=caller(hub), tmp=_home())
    assert "the review verdict is failed" in out, (code, out, err)
    assert "the cross-repo story of web is not admitted" not in out, \
        (code, out, err)
    # the delta still stands under the feature closure, web named
    assert closure_read(hub, "c-1", "feature", "")["delta"]["cross_repo"] == \
        ["web"]


def test_member_loop_names_the_member(tmp_path):
    """The flag checks of the plan and the spec measure once a member at a
    hub, each finding named for it (the widening's WR-hub-gates-13): the
    member-only fault is titled ``web: ...`` and api passes — through the
    real gate plan evaluation and the real spec gate."""
    hub = make_hub(tmp_path)
    _config_set(hub, "branches.integration", "main")
    factory = hub / ".factory" / "factory.toml"
    factory.write_text(
        factory.read_text()
        + "\n[flags]\nenabled = true\ninterface = ['interface/i.py']\n"
        + "\n[flags.approved]\ndecision = \"ADR-010\"\n"
        + "\n[flags.approved.contracts]\nstartup = \"BC-1.00.001\"\n"
        # the web member's own flags view: enabled, with the same values,
        # but the approved proposal lacking — the member-only fault
        + "\n[repo.flags]\ninterface = ['interface/i.py']\n")
    # api's integration head holds the interface file, web's does not
    (hub / "repos" / "api" / "interface").mkdir()
    (hub / "repos" / "api" / "interface" / "i.py").write_text("x = 1\n",
                                                              encoding="utf-8")
    _member_commit(hub / "repos" / "api", "the interface")
    # both stories sit behind a flag and cite the contract: F-READY's
    # interface clause judges each against ITS member's own head — api's
    # holds the interface file, web's does not — so the finding is web's
    # alone; both declare security: true, the clause's own spelling, so
    # the contract-security clause is silent
    _admitted_pair(hub, tmp_path)
    for story in ("S-1.01", "S-2.01"):
        path = next((hub / ".factory" / "stories").glob(f"*/{story}.md"))
        path.write_text(path.read_text().replace(
            "criticality: medium",
            'criticality: medium\nsecurity: true\nflag: rollout'))
    # web's story is not delivered here: F-READY judges the flagged,
    # admitted stories once a member, and a fuller delivery drags the whole
    # plan evaluation's coverage rows in, which this fixture does not carry
    _deliver(hub, "S-1.01", "api")
    # through the plan's evaluation: the finding is web's alone — api's own
    # head holds the interface file, so its flagged story passes (the
    # widening's WR-hub-gates-13)
    from vsdd.gates import gate_plan

    _passed, findings, _lines, _metrics = gate_plan.evaluate(hub, "c-1")
    # the member fault is the interface clause: the lacking interface is
    # web's finding alone, titled for the member (the widening's
    # WR-hub-gates-13); the contract-security clause answers at the hub
    # level too, where no member is named
    ready = [one for one in findings
             if "interface_lacking" in str(one.get("key", ""))]
    assert ready, findings
    assert all(one["title"].startswith("web: ") for one in ready), ready
    assert all("S-2.01" in one["key"] for one in ready), ready
    # the spec's F-CHOICE judges once a member too: one choice call a
    # member, each named (the widening's WR-hub-gates-13) — spied here, the
    # member-only fault itself held on the plan side above
    from vsdd.config import load as _load
    from vsdd.flags import plan_checks as PCmod
    from vsdd.gates import gate_spec

    choices: list = []
    real_choice = PCmod.choice

    def _spy_choice(project, repo: str = ""):
        choices.append(repo)
        return real_choice(project, repo=repo)

    PCmod.choice = _spy_choice
    try:
        spec_findings = gate_spec._f_choice({
            "root": hub, "config": _load(hub / ".factory" / "factory.toml"),
            "run_flags": True,
        })
    finally:
        PCmod.choice = real_choice
    # one call a member, the finding titled for it: a single hub-level call
    # names no member and is the break of this row
    assert sorted(choices) == ["api", "web"], choices
    assert all(one["title"].startswith(("web: ", "api: "))
               for one in spec_findings), spec_findings


def test_wave_fixed_holds_a_partially_closed_wave(tmp_path):
    """The widening's WR-hub-gates-14: at a hub a wave is fixed once a
    member's part of it holds a closure — a part that is still OPEN holds
    one, and an in-progress wave is laid out afresh when no part does."""
    from tests.unit.hub_project import admitted_story
    from vsdd.gates import schedule
    from vsdd.state.cycles import closure_update

    hub = make_hub(tmp_path)
    admitted_story(hub, tmp_path, story="S-1.01", repo="api")
    closure_update(hub, "c-1", "plan", "",
                   lambda r: r.setdefault("waves", {}).update({"W-01": ["S-1.01"]}))
    # an OPEN part closure, not a closed one: the closure exists, the part
    # is not closed
    closure_update(hub, "c-1", "wave", "W-01.api",
                   lambda r: r.update(state="open"))
    layout = schedule.layer_now(hub, "c-1")
    assert layout.get("W-01") == ["S-1.01"], layout
    # a wave no part of holds a closure is laid out afresh: the stored place
    # is not fixed
    (tmp_path / "second").mkdir()
    hub2 = make_hub(tmp_path / "second")
    admitted_story(hub2, tmp_path / "second", story="S-1.01", repo="api")
    closure_update(hub2, "c-1", "plan", "",
                   lambda r: r.setdefault("waves", {}).update({"W-01": ["S-1.01"]}))
    fresh = schedule.layer_now(hub2, "c-1")
    assert "W-01" not in fresh


def test_ancestor_git_fault_rises(tmp_path):
    """The ancestry read a member's part needs (the widening's
    WR-hub-gates-18): at a member a git fault rises as ``GitError`` — the
    caller answers it as a refusal, never a ``False`` — and in a single
    project the base's read answers the fault with ``False``."""
    hub = make_hub(tmp_path)
    head = _member_head(hub, "api")
    from vsdd.state import worktrees as WT
    from vsdd.state.gitrun import GitError

    with pytest.raises(GitError):
        hubgate.is_ancestor(hub / API, "0" * 40, head)
    with pytest.raises(GitError):
        gate_wave._ancestor(hub / API, "0" * 40, head, True)
    assert gate_wave._ancestor(hub, "0" * 40, head, False) is False
    assert WT.is_ancestor(hub, "0" * 40, head) is False
    # the release gate's own read: the same two facts (the widening's
    # WR-hub-gates-C1-1) — in a single project the fault is a False, the
    # member's read raises
    from tests.unit._repo import make_project
    from vsdd.gates import gate_release

    single = make_project(tmp_path)
    assert gate_release._ancestor(single, "0" * 40, head, False) is False
    with pytest.raises(GitError):
        gate_release._ancestor(hub / API, "0" * 40, head, True)


# -- g::flag_choice_threading ------------------------------------------------

def test_flag_choice_member_threading(tmp_path, monkeypatch):
    """The flag checks' ``repo`` threading at a hub (the widening's
    widen-hub-gates-r2-C1-4): the proposal is judged over each member's own
    head and its own view, and the scan readers are asked per member. web's
    view narrows ``source`` to ``src/**``, so the interface glob — a source
    path at api — classes none there and only web holds the ``glob_class``
    finding; a threading lost to the hub's own files answers unmeasured
    instead, which the assertions refuse."""
    import tomllib

    from tests.unit._repo import _dump
    from tests.unit.flags_plan_project import (
        decision_record as flags_decision_record,
        proposal as flags_proposal,
    )
    from vsdd.flags import plan_checks as PC
    from vsdd.flags import story_checks as SCK

    hub = make_hub(tmp_path)
    flags_proposal(hub, detected=True, interface=["interface/i.py"],
                   contracts=None, runbook="CLAUDE.md")
    flags_decision_record(hub)
    factory = hub / ".factory" / "factory.toml"
    data = tomllib.loads(factory.read_text(encoding="utf-8"))
    for entry in data["repo"]:
        if entry["name"] == "web":
            entry["paths"] = {"source": ["src/**"], "tests": [],
                              "docs": ["CLAUDE.md"], "harness": [],
                              "ci": [], "manifests": [], "repo_config": []}
    factory.write_text("\n".join(_dump(data)) + "\n", encoding="utf-8")
    api = hub / API
    web = hub / "repos/web é"
    identity = ["-c", "user.email=factory@example.test",
                "-c", "user.name=Factory Test"]

    def member_commit(member, rel: str, text: str) -> None:
        path = member / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        subprocess.run(["git", *identity, "add", "-A"], cwd=member,
                       check=True, capture_output=True)
        subprocess.run(["git", *identity, "commit", "-qm", f"probe: {rel}"],
                       cwd=member, check=True, capture_output=True)
        subprocess.run(["git", "push", "-q", "origin", "HEAD:main"],
                       cwd=member, check=True, capture_output=True)

    member_commit(api, "interface/i.py", 'VALUE = FLAG("api-key")\n')
    # The runbook is not named README.md: the fixture seeds readme.md, and a
    # case-folding file system keeps that file and its spelling.
    member_commit(api, "CLAUDE.md", "# api\nTurn the flag off in the source.\n")
    member_commit(web, "CLAUDE.md", "# web\nTurn the flag off in the source.\n")

    recorded: list[tuple[str, str]] = []
    real_reads, real_bypasses = SCK.reads, SCK.bypasses

    def reads_rec(tree, config, **kwargs):
        recorded.append(("reads", str(kwargs.get("repo", ""))))
        return real_reads(tree, config, **kwargs)

    def bypasses_rec(tree, config, **kwargs):
        recorded.append(("bypasses", str(kwargs.get("repo", ""))))
        return real_bypasses(tree, config, **kwargs)

    monkeypatch.setattr(SCK, "reads", reads_rec)
    monkeypatch.setattr(SCK, "bypasses", bypasses_rec)

    out_api = PC.choice(hub, repo="api")
    assert out_api.metrics["head"] == _git(api, "rev-parse", "HEAD").strip(), \
        out_api.metrics
    assert not [one for one in out_api.findings
                if one["key"].startswith("F-CHOICE:glob_class")], out_api.findings
    assert not any("head's files cannot be read" in one
                   for one in out_api.metrics["unmeasured"]), out_api.metrics
    assert recorded == [("reads", "api"), ("bypasses", "api")], recorded
    # ORCH-631: the scan MEASURED api's head in api's own repository: no
    # unmeasured line at all, and counts that are numbers. This world's line
    # `FLAG("api-key")` is no read by the proposal's patterns: zeros.
    assert out_api.metrics["unmeasured"] == [], out_api.metrics
    assert out_api.metrics["counts"] == {"keyed": 0, "unkeyed": 0,
                                         "bypasses": 0}, out_api.metrics

    out_web = PC.choice(hub, repo="web")
    assert out_web.metrics["head"] == _git(web, "rev-parse", "HEAD").strip(), \
        out_web.metrics
    globbed = [one for one in out_web.findings
               if one["key"].startswith("F-CHOICE:glob_class")]
    assert any("interface/i.py" in one["title"] for one in globbed), \
        out_web.findings
    assert not any("head's files cannot be read" in one
                   for one in out_web.metrics["unmeasured"]), out_web.metrics

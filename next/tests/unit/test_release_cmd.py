"""The ``vsdd release`` command (plan widen/wave-4/release.md 3.1, 3.3;
the rc tests of section 7): the launcher through the real survey and
checkpoint, the pending answer, the refusals, and the result's paths
against the schema."""

from __future__ import annotations

import json
import subprocess

from . import release_cmd_project as rcp
from . import survey_build_project as sb
from .delivery_fixtures import CYCLE  # noqa: F401 - re-exported


def _git(root, *args: str, check: bool = True) -> str:
    done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    if check and done.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {done.stderr}")
    return done.stdout.strip()


def _vsdd(root, *args: str, key=None):
    return sb.vsdd(root, *args, key=key)


def _finished(root, run, *, tries: int = 8) -> tuple[int, dict, str]:
    """The release called until it answers past ``pending``, a bounded
    number of times (WR-release-17: this machine's load can stretch one
    wait past its end, and the job answers ``pending`` again)."""
    code, out, err = _vsdd(root, "release", "--run", run, "--wait", "0", "--json")
    answer = json.loads(out)
    for _round in range(tries):
        if not answer.get("state") == "pending" or not answer.get("ok"):
            break
        code, out, err = _vsdd(root, "release", "--run", run, "--wait", "60",
                               "--json")
        answer = json.loads(out)
    return code, answer, err


def test_launcher(tmp_path):
    """Row 1: ``vsdd release --run <id> --json`` through the dispatcher's
    job, then the real survey and checkpoint close the cycle."""
    ns = rcp.make(tmp_path)
    code, answer, err = _finished(ns.root, ns.run)
    assert code == 0, (answer, err)
    assert answer["ok"] and answer["state"] == "published", answer
    assert answer["version"] == "1.3.0" and answer["tag"] == "v1.3.0"
    # the decision went stale when the target moved: renewed (D2), then the
    # real survey and the checkpoint close the cycle
    from vsdd.state.decisions import decision_open, settle_decision

    decision_open(ns.root, cycle=ns.cycle, kind="release",
                  packet=f"# release@{ns.cycle}\n\nrenewed\n",
                  digest=_git(ns.root, "rev-parse", "develop"),
                  ref="refs/heads/develop")
    settle_decision(ns.root, f"release@{ns.cycle}", "approve", [], "",
                    session_id="")
    code, out, err = _vsdd(ns.root, "survey", "release", "--json")
    assert code == 0, (out, err)
    survey_run = json.loads(out).get("run_id", "")
    code, out, err = _vsdd(ns.root, "checkpoint", "release", "--run",
                           survey_run, "--json")
    assert code == 0, (out, err)
    from vsdd.state.cycles import cycle_read

    record = cycle_read(ns.root, ns.cycle)
    assert record.get("closed") and record.get("version") == "1.3.0"


def test_pending_then_done(tmp_path):
    """Row 2: ``--wait 0`` answers the pending object, the job goes on, and
    the same call with a wait answers the result."""
    ns = rcp.make(tmp_path)
    code, out, err = _vsdd(ns.root, "release", "--run", ns.run,
                           "--wait", "0", "--json")
    assert code == 0, (out, err)
    pending = json.loads(out)
    assert pending == {"ok": True, "state": "pending",
                       "retry": pending.get("retry", "")} or \
        pending.get("state") == "pending", pending
    assert "release" in pending.get("retry", "") and "--run" in pending.get("retry", "")
    code, answer, err = _finished(ns.root, ns.run)
    assert code == 0, (answer, err)
    assert answer["state"] == "published", answer


def test_refusals(tmp_path):
    """5.1's first row and 1.3: a run unknown, ended, of another workflow;
    a cycle without a record; a hub; ``--repo``; no ``--run``."""
    ns = rcp.make(tmp_path)
    # no --run: a usage error, exit 2
    code, out, err = _vsdd(ns.root, "release", "--json")
    assert code == 2 and "run" in err, (out, err)
    # an unambiguous prefix is no option (ORCH-59): whole names only
    code, out, err = _vsdd(ns.root, "release", "--ru", ns.run, "--json")
    assert code == 2, (out, err)
    # --repo is another unit's option (a hub and --repo are hub-run's)
    code, out, err = _vsdd(ns.root, "release", "--run", ns.run, "--repo",
                           "somewhere", "--json")
    assert code == 2, (out, err)
    # a run unknown: exit 1, the object names it
    code, out, err = _vsdd(ns.root, "release", "--run", "r-nosuch", "--json")
    assert code == 1, (out, err)
    answer = json.loads(out)
    assert not answer["ok"] and answer["state"] == ""
    assert "run" in answer["error"]
    # a run of another workflow
    from vsdd.state.runs import run_open

    other = run_open(ns.root, workflow="verify", cycle=ns.cycle,
                     session="sess-other")["id"]
    code, out, err = _vsdd(ns.root, "release", "--run", other, "--json")
    assert code == 1 and "verify" in json.loads(out)["error"], (out, err)
    # an ended run of the release workflow
    ended = run_open(ns.root, workflow="release", cycle=ns.cycle,
                     session="sess-ended")["id"]
    from vsdd.state.runs import run_end

    run_end(ns.root, ended)
    code, out, err = _vsdd(ns.root, "release", "--run", ended, "--json")
    assert code == 1, (out, err)
    assert "ended" in json.loads(out)["error"], out
    # a run whose cycle has no record
    ghost = run_open(ns.root, workflow="release", cycle="ghost-cycle",
                     session="sess-ghost")["id"]
    code, out, err = _vsdd(ns.root, "release", "--run", ghost, "--json")
    assert code == 1, (out, err)
    answer = json.loads(out)
    assert "ghost-cycle" in answer["error"], out
    # the refusal is the no-cycle-record one, and no job was attached for
    # the run that has no cycle (WR-release-11)
    assert "has no cycle record" in answer["error"], out
    from vsdd.gates.jobs import list_jobs

    assert list_jobs(ns.root) == [], list_jobs(ns.root)
    # a hub layout is no longer refused (HS-6, built here): a cycle whose
    # members hold no delivered story answers the remedy of M11's finding:
    # the story delivered at a member, then the release again
    from ._repo import set_keys

    set_keys(ns.root, "project", layout="hub")
    code, out, err = _vsdd(ns.root, "release", "--run", ns.run, "--json")
    assert code == 1, (out, err)
    answer = json.loads(out)
    assert not answer["ok"] and "member" in answer["error"], answer
    # ``--repo`` is no option of release (a member cycle is not built in
    # this release): a usage error, exit 2, the whole word alone
    code, out, err = _vsdd(ns.root, "release", "--run", ns.run,
                           "--repo", "api", "--json")
    assert code == 2 and "repo" in err, (out, err)


def test_paths(tmp_path):
    """3.3: the result's keys, types and exit on the pending, published and
    refused paths, against the release-result schema."""
    ns = rcp.make(tmp_path)
    code, out, err = _vsdd(ns.root, "release", "--run", ns.run,
                           "--wait", "0", "--json")
    pending = json.loads(out)
    assert code == 0
    assert set(pending) == {"ok", "state", "retry"}
    assert isinstance(pending["ok"], bool) and pending["state"] == "pending"

    code, out, err = _vsdd(ns.root, "release", "--run", ns.run,
                           "--wait", "0", "--json")
    assert code == 0, (out, err)
    code, answer, err = _finished(ns.root, ns.run)
    assert code == 0, (answer, err)
    assert set(answer) == {"ok", "error", "state", "version", "tag"}
    assert answer["state"] == "published" and answer["error"] == ""
    assert answer["version"] == "1.3.0" and answer["tag"] == "v1.3.0"

    # the refused path: the five keys, the empty state, exit 1
    from vsdd.state.runs import run_open

    other = run_open(ns.root, workflow="verify", cycle=ns.cycle,
                     session="sess-other")["id"]
    code, out, err = _vsdd(ns.root, "release", "--run", other, "--json")
    refused = json.loads(out)
    assert code == 1
    assert set(refused) == {"ok", "error", "state", "version", "tag"}
    assert refused["state"] == "" and refused["version"] == ""


def test_attach_again_when_the_result_is_of_another_run(tmp_path, monkeypatch):
    """3.1 (WR-release-11): the command serves none but its run's result —
    a first answer that carries another run's id is not served; the command
    attaches again and answers this run's result."""
    from vsdd.gates import jobs

    ns = rcp.make(tmp_path)
    seen = []

    def two_step(root, spec, *, wait=None, retry=""):
        seen.append(spec)
        if len(seen) == 1:
            return jobs.Outcome(pending=False, output={
                "ok": True, "error": "", "state": "published",
                "version": "1.2.0", "tag": "v1.2.0", "run": "another-run"})
        return jobs.Outcome(pending=False, output={
            "ok": True, "error": "", "state": "published",
            "version": "1.3.0", "tag": "v1.3.0", "run": ns.run})

    monkeypatch.setattr(jobs, "attach", two_step)
    code, out, err = _vsdd(ns.root, "release", "--run", ns.run,
                           "--wait", "0", "--json")
    assert code == 0, (out, err)
    answer = json.loads(out)
    # the second answer is served, never the other run's (1.2.0)
    assert answer["state"] == "published" and answer["version"] == "1.3.0", answer
    assert len(seen) == 2, seen
    assert all(spec.subject == ns.cycle for spec in seen), seen


def test_result_of_another_run_is_not_served(tmp_path):
    """3.1: a result made for another run is not served; attach again. Two
    runs over one cycle: the second answers its own published result."""
    ns = rcp.make(tmp_path)
    code, out, err = _vsdd(ns.root, "release", "--run", ns.run,
                           "--wait", "120", "--json")
    assert code == 0, (out, err)
    run2 = rcp.open_run(ns.root, ns.cycle)
    code, out, err = _vsdd(ns.root, "release", "--run", run2,
                           "--wait", "120", "--json")
    assert code == 0, (out, err)
    answer = json.loads(out)
    assert answer["state"] == "published", answer
    # the job record keys on the cycle, never on the run: one job stands
    # for both runs (WR-release-11, attach-again)
    from vsdd.gates.jobs import job_key, list_jobs

    key = job_key("release", ns.cycle, "")
    records = [one for one in list_jobs(ns.root) if one.get("key") == key]
    assert records, records
    assert len(records) == 1, records
    assert records[0]["subject"] == ns.cycle


def test_limit(tmp_path):
    """``rc::limit`` (WR-release-10): the limit is counted from the run's
    cycle, never the first open cycle's kind — a hotfix beside an
    earlier-opened product cycle lands three times."""
    from ._repo import set_keys
    from vsdd.config import load
    from vsdd.gates.cmd_release import _limit_of

    hotfix = rcp.hotfix_opened(tmp_path)
    root = hotfix.root
    set_keys(root, "delivery", mode="pr")  # the limit's pr landings count
    config = load(root / ".factory" / "factory.toml")
    # the sample's product cycle stands open beside the hotfix: the first
    # open cycle is no hotfix, and the hotfix still counts three landings
    assert _limit_of(root, config, hotfix.cycle) == (60 + 3 * 30) * 60
    assert _limit_of(root, config, rcp.CYCLE) == (60 + 2 * 30) * 60


def test_after_a_release_the_ordinary_hotfix_opens(tmp_path):
    """Row 1 then the real hotfix opening (WR-release-2), the reviewer's
    sequence: release; renewed approval; survey release; checkpoint release;
    an ordinary request; the critical request. The release made version
    1.3.0 and tag v1.3.0; the critical request opens ``hotfix-1.3.1`` with
    the baseline ``v1.3.0``, the cycle's target is ``hotfix/1.3.1``, and
    ``BL.load`` serves the standing record to it."""
    ns = rcp.make(tmp_path)
    root = ns.root
    code, answer, err = _finished(root, ns.run)
    assert code == 0 and answer["state"] == "published", (answer, err)
    assert answer["version"] == "1.3.0" and answer["tag"] == "v1.3.0", answer
    # the renewed approval, then the real survey and checkpoint close the
    # cycle with the version (row 1's tail)
    from vsdd.state.decisions import decision_open, settle_decision

    decision_open(root, cycle=ns.cycle, kind="release",
                  packet=f"# release@{ns.cycle}\n\nrenewed\n",
                  digest=_git(root, "rev-parse", "develop"),
                  ref="refs/heads/develop")
    settle_decision(root, f"release@{ns.cycle}", "approve", [], "",
                    session_id="")
    code, out, err = sb.vsdd(root, "survey", "release", "--json")
    assert code == 0, (out, err)
    survey_run = json.loads(out).get("run_id", "")
    code, out, err = sb.vsdd(root, "checkpoint", "release", "--run",
                             survey_run, "--json")
    assert code == 0, (out, err)
    from vsdd.state.cycles import cycle_read

    record = cycle_read(root, ns.cycle)
    assert record.get("closed") and record.get("version") == "1.3.0"
    # an ordinary request opens the next product cycle; the critical request
    # beside it opens the hotfix on the released line
    key = _caller_key(root)
    from . import survey_plan_project as spp

    code, out, err = sb.vsdd(
        root, "survey", "feature",
        "--request-uri", spp.encode("the banner loses an accent"),
        "--json", key=key,
    )
    assert code == 0, (out, err)
    code, out, err = sb.vsdd(
        root, "survey", "feature", "--severity", "critical",
        "--request-uri", spp.encode("the sign endpoint leaks memory"),
        "--json", key=key,
    )
    assert code == 0, (out, err)
    from vsdd.state.cycles import cycles_open

    opened = [one for one in cycles_open(root)
              if str(one.get("kind", "")) == "hotfix"]
    assert opened, out
    hotfix = cycle_read(root, opened[0]["id"])
    assert hotfix["id"] == "hotfix-1.3.1"
    assert hotfix.get("baseline") == "v1.3.0"
    from vsdd.config import load

    branch, head = rcp.wt_target_of(root, load(root / ".factory" / "factory.toml"),
                                    hotfix)
    assert branch == "hotfix/1.3.1", (branch, head)
    from vsdd.gates.baseline import load as bl_load

    loaded = bl_load(root, hotfix["id"])
    assert loaded is not None and loaded.name == "release"


def _caller_key(root):
    from .story_ready import write_caller

    return write_caller(root)

"""ORCH-1362, the close-out's last pass (part (1) of ORCH-660, the
status): a ``release`` decision that reads stale is a problem line of
``vsdd status`` and ``vsdd status --json``, with its remedy — the record's
``ref``, :func:`vsdd.state.digests.release_digest` of it (the commit the
ref names now), the record's ``digest`` (the commit the cycle was verified
at), and the step the route names: ``run /vsdd-factory:verify``.

Second pass (the round's C1 and the confirmer's stop): the line names only
a release decision of an open cycle. Measured on the first pass's mark
(played through the real dispatcher, 2026-12-09): a released and closed
cycle's decision stays ``approved`` in its cycle's directory, the next
commit on the integration branch made it read ``stale``, the status printed
the line beside ``No cycle is open.`` with the route ``done``, and the
remedy ``vsdd survey verify`` exited 1 with ``picked_cycle_open`` — a line
that names a step the product refuses, one for each released cycle, for
ever. The ruling: verify takes an open cycle (preconditions
``picked_cycle_open``), so only an open cycle's decision is the status's to
name (test_a_closed_cycles_release_decision_prints_no_stale_line). The
listing is taken through the landed kind door
(``decisions_list(kind="release")``, WR-team-records-1), so a record of
another kind that does not read cannot take the check down
(test_the_release_check_reads_release_records_only); the check names only
records whose body says ``release``
(test_only_a_release_record_is_named); and at a hub the decision is
measured by the hub head (RESOLUTIONS-hub.md P2), so the line and its fix
name the hub head, never the ref
(test_a_hub_names_the_hub_head).

Second ruled pass (r2, 2026-12-09): the line is named only where the step
it names is the status's own next step — the object the checks are handed
holds a ``next`` whose kind is ``workflow`` and whose command is ``verify``
(the ruling's (N2)) — and at a hub whose head cannot be measured the check
prints nothing (the ruling's (N3)); the remedy closes of the played worlds
are made past the whole second of the close before them (the ruling's
(H4)); and the check reads only what it judges — no record of another
cycle is parsed (the ruling's (T3)).

Measured on the base ee39fea8 before the first pass (2026-12-09, played
through the real dispatcher in the pr world and the local world these
tests build): ``vsdd status --json`` printed the decision nowhere and no
problem — ``problems`` carried no line about the release at all, ``next``
named the ``verify`` workflow (the landed test
test_the_remote_moving_on_reads_stale pins that route), and the rendered
text printed no ``Problem:`` line either. The staleness itself was read
by three readers: ``decisions.decision_status`` (the one read, the hub
head at a hub, ``release_digest`` otherwise), the verify survey's
precondition row ``verify_ready`` (a stale decision passes the row, so the
survey runs), and the release gate's ``approval`` (its M-APPROVE error
says ``run /vsdd-factory:verify``). The verify close's own opening
(``surveys.verify._binding_slip``) refuses to open a decision that would
read stale at its opening, so the close's answer never lists a decision
the status does not show.

Every world here runs the real ``vsdd survey verify`` and ``vsdd
checkpoint verify`` of the dispatcher over the real store, through the
landed builders of the round fix-release-decision-ref
(test_fix_release_decision_ref.py). No test here starts a session of any
kind.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import time

from tests.unit import survey_build_project as sbp
from tests.unit import verdicts_rest_fixtures as support
from tests.unit._fresh_repo import tenv  # noqa: F401 - tenv: stand-ins
from tests.unit.hub_project import make_hub
from tests.unit.test_fix_release_decision_ref import (
    CYCLE,
    _close_pr_cycle,
    _integration,
    _prepare,
    _pr_world,
    _status,
)

#: The problem's code, coined by this round (the checks' naming family:
#: <noun>_<state>, as lock_stale and unpushed_state).
CODE = "release_decision_stale"

#: The remedy's full sentence, the fix field's, single project: the close
#: opens the decision anew at what the ref names.
FIX = ("run /vsdd-factory:verify: it verifies the cycle again and opens the "
       "release decision anew at what the ref names")

#: The fix field at a hub: the close opens the decision anew at the hub
#: head (RESOLUTIONS-hub.md P2), and the text says so.
FIX_HUB = ("run /vsdd-factory:verify: it verifies the cycle again and opens "
           "the release decision anew at the hub head")


def stale_line(ref: str, named: str, verified: str) -> str:
    """The line the rider words, with the three values in the close's own
    twelve-character display form (surveys.verify._binding_slip)."""
    return (f"the release decision is stale: {ref} names {named[:12]}, "
            f"the cycle was verified at {verified[:12]}: "
            "run /vsdd-factory:verify")


def hub_stale_line(head: str, verified: str) -> str:
    """The line at a hub: the head the decision is measured by
    (RESOLUTIONS-hub.md P2), read as decision_status reads it."""
    return (f"the release decision is stale: the hub head is {head[:12]}, "
            f"the cycle was verified at {verified[:12]}: "
            "run /vsdd-factory:verify")


def _git(where, *args: str) -> str:
    done = subprocess.run(["git", "-C", str(where), *args], check=True,
                          capture_output=True, text=True)
    return done.stdout.strip()


def _stale_lines(status) -> list:
    return [p["text"] for p in status["problems"] if p["code"] == CODE]


# --------------------------------------------------------------------------
# The played stale decision in pr delivery: the close binds the
# remote-tracking ref, the person approves, the remote moves on, and the
# gate's own fetch reads it.


def test_a_played_stale_decision_in_pr_delivery_is_a_problem_line(
        tmp_path, monkeypatch):
    root = _prepare(tmp_path, monkeypatch)
    branch, _local, remote = _pr_world(root)
    _close_pr_cycle(root, monkeypatch, remote=remote, standing=remote)
    from vsdd.config import load
    from vsdd.state import worktrees
    from vsdd.state.decisions import decision_read, decision_status, \
        settle_decision

    settle_decision(root, f"release@{CYCLE}", "approve", [], "",
                    "sess-co-final-product-434")
    assert decision_status(root, f"release@{CYCLE}") == "approved"
    # before the move the check is silent, and the command answers ok
    before = _status(root)
    assert _stale_lines(before) == [], before["problems"]
    assert before["next"] == {"kind": "workflow", "command": "release",
                              "args": {}}, before

    other = root.parent / "other"
    (other / "moved.txt").write_text("the target moved\n", encoding="utf-8")
    _git(other, "add", "moved.txt")
    _git(other, "commit", "-q", "-m", "the target moved")
    moved = _git(other, "rev-parse", "HEAD")
    _git(other, "push", "-q", "origin", branch)
    # the fetch the release gate's own read makes: the tracking ref moves
    worktrees.target_head(root, load(root / ".factory" / "factory.toml"))
    assert decision_status(root, f"release@{CYCLE}") == "stale"

    ref = f"refs/remotes/origin/{branch}"
    st = _status(root)
    assert _stale_lines(st) == [stale_line(ref, moved, remote)], st["problems"]
    found = [p for p in st["problems"] if p["code"] == CODE][0]
    assert found["fix"] == FIX, found
    # the route names verify, and the object stays ok: a problem line is no
    # refusal (the exit status moves in no world here)
    assert st["next"] == {"kind": "workflow", "command": "verify",
                          "args": {}}, st
    code, out, err = sbp.vsdd(root, "status")
    assert code == 0, (err, out)
    assert f"Problem: {stale_line(ref, moved, remote)}" in out, out
    assert f"Fix: {FIX}" in out, out
    # run starts are whole seconds; runs of one start are ordered by their
    # random ids: state/runs.py::runs_list; the tie itself is ORCH-2184,
    # ruled after 1.0 — each verify run of this world keeps its own second
    time.sleep(1.1)
    # the step the line names, typed as printed — its own first command,
    # the survey — runs while the decision reads stale (the ruling's
    # (T1) (d): a stale decision passes the survey's verify_ready row)
    rcode, rout, rerr = sbp.vsdd(root, "survey", "verify", "--json")
    assert rcode == 0, (rout, rerr)

    # run starts are whole seconds; runs of one start are ordered by their
    # random ids: state/runs.py::runs_list; the tie itself is ORCH-2184,
    # ruled after 1.0
    time.sleep(1.1)
    # the remedy played: the verify close again — the decision is opened
    # anew at what the ref names, and the problem is gone
    _close_pr_cycle(root, monkeypatch, remote=moved, standing=moved)
    record = decision_read(root, f"release@{CYCLE}")
    assert record["status"] == "open" and record["digest"] == moved, record
    assert decision_status(root, f"release@{CYCLE}") == "open"
    after = _status(root)
    assert _stale_lines(after) == [], after["problems"]


# --------------------------------------------------------------------------
# The played stale decision in local delivery: the close binds the
# integration branch, the branch moves on after the verification.


def test_a_played_stale_decision_in_local_delivery_is_a_problem_line(
        tmp_path, monkeypatch):
    root = _prepare(tmp_path, monkeypatch)
    head = sbp.head_of(root)
    branch = _integration(root)
    _close_pr_cycle(root, monkeypatch, remote=head, standing=head)
    from vsdd.state.decisions import decision_read, decision_status

    record = decision_read(root, f"release@{CYCLE}")
    assert record["ref"] == f"refs/heads/{branch}", record
    assert decision_status(root, f"release@{CYCLE}") == "open"

    _git(root, "-c", "user.email=t@example.invalid", "-c", "user.name=T",
         "commit", "-q", "--allow-empty", "-m", "one more on the branch")
    newer = _git(root, "rev-parse", f"refs/heads/{branch}")
    assert newer != head
    assert decision_status(root, f"release@{CYCLE}") == "stale"

    st = _status(root)
    assert _stale_lines(st) == [stale_line(f"refs/heads/{branch}", newer,
                                           head)], st["problems"]
    assert st["next"] == {"kind": "workflow", "command": "verify",
                          "args": {}}, st
    # run starts are whole seconds; runs of one start are ordered by their
    # random ids: state/runs.py::runs_list; the tie itself is ORCH-2184,
    # ruled after 1.0 — each verify run of this world keeps its own second
    time.sleep(1.1)
    # the step the line names, typed as printed — its own first command,
    # the survey — runs while the decision reads stale (the ruling's
    # (T1) (d): a stale decision passes the survey's verify_ready row)
    rcode, rout, rerr = sbp.vsdd(root, "survey", "verify", "--json")
    assert rcode == 0, (rout, rerr)

    # run starts are whole seconds; runs of one start are ordered by their
    # random ids: state/runs.py::runs_list; the tie itself is ORCH-2184,
    # ruled after 1.0
    time.sleep(1.1)
    # the remedy played: the close again, at what the branch names now
    _close_pr_cycle(root, monkeypatch, remote=newer, standing=newer)
    record = decision_read(root, f"release@{CYCLE}")
    assert record["status"] == "open" and record["digest"] == newer, record
    assert _stale_lines(_status(root)) == []


# --------------------------------------------------------------------------
# The stop the confirmer measured: after the cycle's release and close the
# decision stays in the closed cycle, the next commit on the integration
# branch reads it stale, and the status named it beside ``No cycle is
# open.`` with the route done — a line whose remedy the product refuses
# (``picked_cycle_open``). The status names a release decision of an open
# cycle only.


def test_a_closed_cycles_release_decision_prints_no_stale_line(
        tmp_path, monkeypatch):
    root = _prepare(tmp_path, monkeypatch)
    head = sbp.head_of(root)
    _close_pr_cycle(root, monkeypatch, remote=head, standing=head)
    from vsdd.state.cycles import cycle_close, cycle_open
    from vsdd.state.decisions import decision_status, settle_decision

    settle_decision(root, f"release@{CYCLE}", "approve", [], "",
                    "sess-co-final-product-434")
    assert decision_status(root, f"release@{CYCLE}") == "approved"
    cycle_close(root, CYCLE, version="1.0.0")
    _git(root, "-c", "user.email=t@example.invalid", "-c", "user.name=T",
         "commit", "-q", "--allow-empty", "-m", "the next work lands")
    # the staleness is real and read by the one reader every reader shares
    assert decision_status(root, f"release@{CYCLE}") == "stale"

    st = _status(root)
    assert _stale_lines(st) == [], st["problems"]
    assert st["next"]["kind"] == "done", st
    # the remedy the line used to name is refused here: verify takes an
    # open cycle (measured on the first pass's mark, the confirmer's play)
    code, out, err = sbp.vsdd(root, "survey", "verify", "--json")
    assert code != 0 and "picked_cycle_open" in out, (code, out, err)

    # with a later cycle open the closed decision stays unnamed: verify of
    # the open cycle opens its own release decision, never the closed one's
    cycle_open(root, kind="product", title="the next cycle",
               request="brief", id="c-2")
    assert decision_status(root, f"release@{CYCLE}") == "stale"
    assert _stale_lines(_status(root)) == []


# --------------------------------------------------------------------------
# The line through the checks' own helper, at unit weight: the exact
# wording, the values, and the degraded form of a ref git cannot resolve.


def _obj(step=None):
    """The object the checks are handed at unit weight. The world these
    tests stand in is the verify-ready one — the status's own next step
    names the verify workflow, the world the played tests build (the
    ruling's (N2), read at unit weight); a test of another world hands
    that world's step."""
    if step is None:
        step = {"kind": "workflow", "command": "verify", "args": {}}
    return {"condition": "ready", "problems": [], "locks": [], "cycle": {},
            "next": dict(step)}


def test_the_checks_helper_words_the_line(tmp_path):
    from vsdd.state.decisions import decision_open, decision_status
    from vsdd.state.status_checks import checks

    root = sbp.make(tmp_path)
    head = _git(root, "rev-parse", "HEAD")
    _git(root, "branch", "release-line", head)
    # the decision stands in the open cycle's decisions, the listing the
    # check takes through the kind door (decisions_list kind="release");
    # a closed cycle's decision is named never (the played test above)
    decision_open(root, cycle=CYCLE, kind="release", digest=head,
                  ref="refs/heads/release-line", packet="# release\n")
    assert decision_status(root, f"release@{CYCLE}") == "open"
    # nothing moved: the release check is silent beside the others
    assert [p for p in checks(root, _obj(), None) if p["code"] == CODE] == []

    _git(root, "-c", "user.email=t@example.invalid", "-c", "user.name=T",
         "commit", "-q", "--allow-empty", "-m", "one more")
    newer = _git(root, "rev-parse", "HEAD")
    _git(root, "branch", "-f", "release-line", newer)
    assert decision_status(root, f"release@{CYCLE}") == "stale"
    found = [p for p in checks(root, _obj(), None) if p["code"] == CODE]
    assert [p["text"] for p in found] == [
        stale_line("refs/heads/release-line", newer, head)], found
    assert [p["fix"] for p in found] == [FIX], found


def test_a_ref_git_cannot_resolve_reads_the_degraded_line(tmp_path):
    from vsdd.state import status_checks
    from vsdd.state.decisions import decision_open, decision_status

    root = sbp.make(tmp_path)
    head = _git(root, "rev-parse", "HEAD")
    # the grammar holds and the ref names nothing: the decision reads stale
    # at once, and the line says so in the close's own degraded form
    decision_open(root, cycle=CYCLE, kind="release", digest=head,
                  ref="refs/heads/ghost", packet="# release\n")
    assert decision_status(root, f"release@{CYCLE}") == "stale"
    found = [p for p in status_checks.checks(root, _obj(), None)
             if p["code"] == CODE]
    assert [p["text"] for p in found] == [
        "the release decision is stale: refs/heads/ghost names no commit "
        "(digest_missing_ref), the cycle was verified at "
        f"{head[:12]}: run /vsdd-factory:verify"], found
    assert [p["fix"] for p in found] == [FIX], found


# --------------------------------------------------------------------------
# The check reads release records only: the kind door decides on the file's
# name before the read (WR-team-records-1), so a record of another kind
# that does not parse cannot take the check down, and the check names no
# decision whose body says another kind.


def test_the_release_check_reads_release_records_only(tmp_path):
    from vsdd.state.decisions import decision_open, decision_status
    from vsdd.state.status_checks import checks

    # a corrupt record of another kind: the release check runs past it and
    # the runner's check_failed names it never
    root = sbp.make(tmp_path / "corrupt")
    standing = (root / ".factory" / "cycles" / "_standing" / "decisions")
    standing.mkdir(parents=True)
    (standing / "spec.json").write_text("{not json", encoding="utf-8")
    problems = checks(root, _obj(), None)
    assert [p["text"] for p in problems if p["code"] == "check_failed"
            and "the release check could not run" in p["text"]] == []

    # a spec decision that reads stale (its covered file changed since the
    # approval): no release_decision_stale line names it
    root = sbp.make(tmp_path / "stale-spec")
    decision_open(root, cycle="_standing", kind="spec", digest="0" * 40,
                  packet="# spec\n")
    assert decision_status(root, "spec@_standing") == "stale"
    problems = checks(root, _obj(), None)
    assert [p for p in problems if p["code"] == CODE] == []


def test_only_a_release_record_is_named(tmp_path, monkeypatch):
    from vsdd.state import decisions as decisions_mod
    from vsdd.state import digests as digests_mod
    from vsdd.state.decisions import decision_open
    from vsdd.state.status_checks import checks

    root = sbp.make(tmp_path)
    head = _git(root, "rev-parse", "HEAD")
    # the stub world's release record stands in the open cycle's decisions,
    # as the kind door's naming rule holds; decisions_list itself is stood
    # in for, so the record that comes back is the tester's
    decision_open(root, cycle=CYCLE, kind="release", digest=head,
                  ref="refs/heads/main", packet="# release\n")
    record = {"kind": "spec", "id": "release", "status": "approved",
              "ref": "refs/heads/main", "digest": "0" * 40}
    monkeypatch.setattr(
        decisions_mod, "decisions_list",
        lambda *a, **k: [(f"{record['id']}@{CYCLE}", record)])
    monkeypatch.setattr(decisions_mod, "decision_status",
                        lambda *a, **k: "stale")
    monkeypatch.setattr(digests_mod, "release_digest",
                        lambda *a, **k: "f" * 40)
    # a record whose body says another kind is named never, whoever let it
    # through the door: the check's own guard holds
    assert [p for p in checks(root, _obj(), None) if p["code"] == CODE] == []

    named = dict(record, kind="release")
    monkeypatch.setattr(
        decisions_mod, "decisions_list",
        lambda *a, **k: [(f"{record['id']}@{CYCLE}", named)])
    found = [p for p in checks(root, _obj(), None) if p["code"] == CODE]
    assert [p["text"] for p in found] == [
        stale_line("refs/heads/main", "f" * 40, "0" * 40)], found


# --------------------------------------------------------------------------
# At a hub the decision is measured by the hub head (RESOLUTIONS-hub.md P2,
# decisions._release_hub_head): the line and its fix name the hub head, and
# the fix field says nothing of what a ref names.


def test_a_hub_names_the_hub_head(tmp_path):
    from vsdd.config import load
    from vsdd.hub import is_hub
    from vsdd.state import hub as SH
    from vsdd.state.cycles import cycle_open
    from vsdd.state.decisions import decision_open, decision_status
    from vsdd.state.status_checks import checks

    root = make_hub(tmp_path)
    config = load(root / ".factory" / "factory.toml")
    assert is_hub(config)
    verified = SH.head_of(SH.hub_heads(root, config))
    cycle_open(root, kind="product", title="the hub cycle",
               request="brief", id=CYCLE)
    decision_open(root, cycle=CYCLE, kind="release", digest=verified,
                  ref="refs/heads/develop", packet="# release\n")
    assert decision_status(root, f"release@{CYCLE}") == "open"

    # one member moves: the hub head moves with it, develop does not
    member = root / "repos/api"
    (member / "moved.txt").write_text("moved\n", encoding="utf-8")
    _git(member, "add", "-A")
    _git(member, "-c", "user.email=t@example.invalid", "-c", "user.name=T",
         "commit", "-qm", "the member moved")
    moved = SH.head_of(SH.hub_heads(root, config))
    assert moved != verified
    assert decision_status(root, f"release@{CYCLE}") == "stale"

    found = [p for p in checks(root, _obj(), None) if p["code"] == CODE]
    assert [p["text"] for p in found] == [hub_stale_line(moved, verified)], \
        found
    assert [p["fix"] for p in found] == [FIX_HUB], found


# --------------------------------------------------------------------------
# The ruling's (N2), at unit weight: the check answers only where the step
# it names is the status's own next step — a `next` whose kind is workflow
# and whose command is verify — and nowhere else.


def test_the_check_answers_only_where_verify_is_the_next_step(tmp_path):
    from vsdd.state.decisions import decision_open, decision_status
    from vsdd.state.status_checks import checks

    root = sbp.make(tmp_path)
    head = _git(root, "rev-parse", "HEAD")
    _git(root, "branch", "release-line", head)
    decision_open(root, cycle=CYCLE, kind="release", digest=head,
                  ref="refs/heads/release-line", packet="# release\n")
    _git(root, "-c", "user.email=t@example.invalid", "-c", "user.name=T",
         "commit", "-q", "--allow-empty", "-m", "one more")
    newer = _git(root, "rev-parse", "HEAD")
    _git(root, "branch", "-f", "release-line", newer)
    assert decision_status(root, f"release@{CYCLE}") == "stale"

    found = [p for p in checks(root, _obj(), None) if p["code"] == CODE]
    assert [p["text"] for p in found] == [
        stale_line("refs/heads/release-line", newer, head)], found
    # another step, or none: the check answers nothing for the decision
    for other in ({"kind": "workflow", "command": "plan", "args": {}},
                  {"kind": "human", "command": "",
                   "args": {"reason": "the decisions: release"}},
                  None):
        obj = (_obj(other) if other is not None else
               {"condition": "ready", "problems": [], "locks": [],
                "cycle": {}})
        assert [p for p in checks(root, obj, None)
                if p["code"] == CODE] == [], other


# --------------------------------------------------------------------------
# The ruling's (N3), played: at a hub whose head cannot be measured the
# check prints nothing — the member's own line names the step that works,
# and the survey typed as printed is refused with the member's sentence.


def _hub_release_world(tmp_path):
    """The played hub world: an open cycle whose release decision is bound
    to the hub head (RESOLUTIONS-hub.md P2, as test_a_hub_names_the_hub_head
    lays it)."""
    from vsdd.config import load
    from vsdd.hub import is_hub
    from vsdd.state import hub as SH
    from vsdd.state.cycles import cycle_open
    from vsdd.state.decisions import decision_open

    root = make_hub(tmp_path)
    config = load(root / ".factory" / "factory.toml")
    assert is_hub(config)
    verified = SH.head_of(SH.hub_heads(root, config))
    cycle_open(root, kind="product", title="the hub cycle",
               request="brief", id=CYCLE)
    decision_open(root, cycle=CYCLE, kind="release", digest=verified,
                  ref="refs/heads/develop", packet="# release\n")
    return root, verified


def test_a_hub_whose_head_cannot_be_measured_prints_no_release_line(
        tmp_path):
    from vsdd.state.decisions import decision_status

    root, _verified = _hub_release_world(tmp_path)
    # a member whose checkout is broken: the hub head cannot be measured,
    # and the decision reads stale at the empty head every reader shares
    shutil.rmtree(root / "repos" / "api" / ".git")
    assert decision_status(root, f"release@{CYCLE}") == "stale"
    st = _status(root)
    assert [p["code"] for p in st["problems"] if p["code"] == "hub_member"] \
        == ["hub_member"], st["problems"]
    assert _stale_lines(st) == [], st["problems"]
    # the member's own line names the step that works: the survey typed as
    # printed is refused with the member's sentence
    code, out, err = sbp.vsdd(root, "survey", "verify", "--json")
    assert code != 0 and "is not a git checkout" in out, (code, out, err)


def test_a_hub_with_a_member_not_cloned_prints_no_release_line(tmp_path):
    from vsdd.state.decisions import decision_status

    root, _verified = _hub_release_world(tmp_path)
    shutil.rmtree(root / "repos" / "api")
    assert decision_status(root, f"release@{CYCLE}") == "stale"
    st = _status(root)
    assert [p["code"] for p in st["problems"] if p["code"] == "hub_member"] \
        == ["hub_member"], st["problems"]
    assert _stale_lines(st) == [], st["problems"]
    code, out, err = sbp.vsdd(root, "survey", "verify", "--json")
    assert code != 0 and "is not cloned at" in out, (code, out, err)


def test_the_unmeasured_hub_is_silent_where_verify_is_the_next_step(tmp_path):
    """(N3) at unit weight, beside the played worlds above: the checks are
    handed the verify world (the status's own next step there), and the hub
    whose head cannot be measured still names no release decision."""
    from vsdd.state import status_checks
    from vsdd.state.decisions import _release_hub_head, decision_status
    from vsdd.state.status_checks import checks

    root, _verified = _hub_release_world(tmp_path)
    shutil.rmtree(root / "repos" / "api" / ".git")
    assert decision_status(root, f"release@{CYCLE}") == "stale"
    problems = checks(root, _obj(), None)
    assert [p for p in problems if p["code"] == CODE] == []
    # the unmeasured head raises in no reading: the release check still
    # measures, and its own refusal names the world never
    assert [p["text"] for p in problems if p["code"] == "check_failed"
            and p["text"].startswith("the release check could not run")] == []

    # (T1)'s mirror: ::_hub_release_head is a private second reading of the
    # hub head, and it agrees with decisions.decision_status's own reading
    # (:func:`decisions._release_hub_head`) in every state the check meets
    # it, so a drift of either reader is seen (state/decisions.py is on no
    # line of the unit: a public reader there is a later round's).
    assert status_checks._hub_release_head(root) == _release_hub_head(root)


def test_the_hub_release_head_mirrors_the_decisions_reading(tmp_path):
    """The mirror's own test, in the four states the release check meets the
    hub head in: measured, after a member moves, a member whose .git is gone
    (both readings the empty head), and a single project (both None)."""
    from vsdd.state import status_checks
    from vsdd.state.decisions import _release_hub_head

    root, _verified = _hub_release_world(tmp_path)
    # measured: the two readings answer the same hub head
    assert status_checks._hub_release_head(root) == _release_hub_head(root)
    # one member moves: the hub head moves with it, and the readings agree
    member = root / "repos" / "api"
    (member / "moved.txt").write_text("moved\n", encoding="utf-8")
    _git(member, "add", "-A")
    _git(member, "-c", "user.email=t@example.invalid", "-c", "user.name=T",
         "commit", "-qm", "the member moved")
    assert status_checks._hub_release_head(root) == _release_hub_head(root)
    # a member whose checkout is broken: both readings answer the empty
    # head, the reader's other for a head it cannot measure
    shutil.rmtree(member / ".git")
    ours = status_checks._hub_release_head(root)
    assert ours == "" and ours == _release_hub_head(root)
    # a single project: neither reader answers a hub head
    single = sbp.make(tmp_path / "single")
    ours = status_checks._hub_release_head(single)
    assert ours is None and ours == _release_hub_head(single)


# --------------------------------------------------------------------------
# The ruling's (T1) (c), played: the verify close played, one commit on the
# branch, the plan unit open again — the status's own next step names the
# plan workflow, so the check prints nothing, and the survey typed as
# printed is refused with its precondition.


def test_the_plan_workflow_is_the_next_step_prints_no_release_line(
        tmp_path, monkeypatch):
    root = _prepare(tmp_path, monkeypatch)
    head = sbp.head_of(root)
    _close_pr_cycle(root, monkeypatch, remote=head, standing=head)
    from vsdd.state.cycles import closure_update
    from vsdd.state.decisions import decision_status

    _git(root, "-c", "user.email=t@example.invalid", "-c", "user.name=T",
         "commit", "-q", "--allow-empty", "-m", "one more on the branch")
    assert decision_status(root, f"release@{CYCLE}") == "stale"
    closure_update(root, CYCLE, "plan", "",
                   lambda record: record.update({"state": "open",
                                                 "closed": ""}))
    st = _status(root)
    assert _stale_lines(st) == [], st["problems"]
    assert st["next"] == {"kind": "workflow", "command": "plan",
                          "args": {}}, st
    code, out, err = sbp.vsdd(root, "survey", "verify", "--json")
    assert code != 0 and "verify_ready" in out, (code, out, err)


# --------------------------------------------------------------------------
# The ruling's (T1) (d), played: a ref git cannot resolve in a verify-ready
# cycle — the line stands as built, and the survey typed as printed exits 0.


def test_a_verify_ready_cycle_types_the_line_and_the_survey_runs(
        tmp_path, monkeypatch):
    root = _prepare(tmp_path, monkeypatch)
    head = sbp.head_of(root)
    from vsdd.state.decisions import decision_open, decision_status

    decision_open(root, cycle=CYCLE, kind="release", digest=head,
                  ref="refs/heads/ghost", packet="# release\n")
    assert decision_status(root, f"release@{CYCLE}") == "stale"
    st = _status(root)
    assert _stale_lines(st) == [
        "the release decision is stale: refs/heads/ghost names no commit "
        "(digest_missing_ref), the cycle was verified at "
        f"{head[:12]}: run /vsdd-factory:verify"], st["problems"]
    assert st["next"] == {"kind": "workflow", "command": "verify",
                          "args": {}}, st
    code, out, err = sbp.vsdd(root, "survey", "verify", "--json")
    assert code == 0, (out, err)


# --------------------------------------------------------------------------
# The ruling's (T3): the check reads only what it judges. A cycle record
# that does not parse takes the release check down in no world, and neither
# does a closed cycle's release record — the records check names them.


def test_the_release_check_skips_records_of_other_cycles(tmp_path):
    from vsdd.state.status_checks import checks

    # an open cycle c-1 with no release decision beside another cycle whose
    # own record does not parse: no record of another cycle is parsed
    root = sbp.make(tmp_path / "other-cycle")
    bad = root / ".factory" / "cycles" / "c-9"
    bad.mkdir(parents=True)
    (bad / "cycle.json").write_text("{not json", encoding="utf-8")
    problems = checks(root, _obj(), None)
    assert [p["text"] for p in problems if p["code"] == "check_failed"
            and "the release check could not run" in p["text"]] == []
    assert [p for p in problems if p["code"] == CODE] == []


def test_a_closed_cycles_corrupt_release_record_is_not_read(tmp_path):
    from vsdd.state.cycles import cycle_close
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.status_checks import checks

    root = sbp.make(tmp_path / "closed-cycle")
    head = _git(root, "rev-parse", "HEAD")
    decision_open(root, cycle=CYCLE, kind="release", digest=head,
                  ref="refs/heads/develop", packet="# release\n")
    settle_decision(root, f"release@{CYCLE}", "approve", [], "",
                    "sess-co-final-product-434")
    cycle_close(root, CYCLE, version="1.0.0")
    record = root / ".factory" / "cycles" / CYCLE / "decisions" / "release.json"
    record.write_text("{not json", encoding="utf-8")
    problems = checks(root, _obj(), None)
    assert [p["text"] for p in problems if p["code"] == "check_failed"
            and "the release check could not run" in p["text"]] == []
    assert [p for p in problems if p["code"] == CODE] == []


# --------------------------------------------------------------------------
# The rebuilt (T3) listing's three conditions, each guarded alone at unit
# weight (the round's r2, co-final-product-434-r2-C1-1): the per-cycle kind
# door (``kind="release"`` on the listing call), the candidate filter (a
# cycle whose decisions hold no release record is never tried) and the skip
# of a cycle the store holds no cycle record of — ``_standing`` among them.


def test_a_corrupt_record_of_another_kind_beside_the_release_is_not_parsed(
        tmp_path):
    from vsdd.state.decisions import decision_open, decision_status
    from vsdd.state.status_checks import checks

    # the open cycle's decisions hold a stale release record and, beside it,
    # a record of another kind that does not parse: the kind door reads the
    # release records only, so the line stands and nothing is taken down
    root = sbp.make(tmp_path / "kind-door")
    head = _git(root, "rev-parse", "HEAD")
    _git(root, "branch", "release-line", head)
    decision_open(root, cycle=CYCLE, kind="release", digest=head,
                  ref="refs/heads/release-line", packet="# release\n")
    standing = root / ".factory" / "cycles" / CYCLE / "decisions"
    (standing / "spec.json").write_text("{not json", encoding="utf-8")
    _git(root, "-c", "user.email=t@example.invalid", "-c", "user.name=T",
         "commit", "-q", "--allow-empty", "-m", "one more")
    newer = _git(root, "rev-parse", "HEAD")
    _git(root, "branch", "-f", "release-line", newer)
    assert decision_status(root, f"release@{CYCLE}") == "stale"
    problems = checks(root, _obj(), None)
    assert [p["text"] for p in problems if p["code"] == CODE] == [
        stale_line("refs/heads/release-line", newer, head)], problems
    assert [p["text"] for p in problems if p["code"] == "check_failed"
            and p["text"].startswith("the release check could not run")] == []


def test_a_cycle_without_a_release_record_is_never_tried(tmp_path):
    from vsdd.state.decisions import decision_open
    from vsdd.state.status_checks import checks

    # another cycle whose decisions hold a valid record of another kind and
    # whose own cycle record does not parse: the candidate filter's naming
    # rule ends the cycle before its own record is read
    root = sbp.make(tmp_path / "candidate-filter")
    decision_open(root, cycle="c-9", kind="spec", digest="0" * 40,
                  packet="# spec\n")
    (root / ".factory" / "cycles" / "c-9" / "cycle.json").write_text(
        "{not json", encoding="utf-8")
    problems = checks(root, _obj(), None)
    assert [p["text"] for p in problems if p["code"] == "check_failed"
            and p["text"].startswith("the release check could not run")] == []
    assert [p for p in problems if p["code"] == CODE] == []


def test_a_standing_release_decision_is_named_never(tmp_path):
    from vsdd.state.decisions import decision_open, decision_status
    from vsdd.state.status_checks import checks

    # a stale release decision of _standing — the store holds no cycle
    # record for _standing — is the check's to name never: the candidate is
    # skipped at its own cycle record
    root = sbp.make(tmp_path / "standing")
    head = _git(root, "rev-parse", "HEAD")
    _git(root, "branch", "release-line", head)
    decision_open(root, cycle="_standing", kind="release", digest=head,
                  ref="refs/heads/release-line", packet="# release\n")
    _git(root, "-c", "user.email=t@example.invalid", "-c", "user.name=T",
         "commit", "-q", "--allow-empty", "-m", "one more")
    newer = _git(root, "rev-parse", "HEAD")
    _git(root, "branch", "-f", "release-line", newer)
    assert decision_status(root, "release@_standing") == "stale"
    assert [p for p in checks(root, _obj(), None) if p["code"] == CODE] == []


# --------------------------------------------------------------------------
# ORCH-2260: two cycles open. The walk serves the hotfix first and the
# verify step carries its id in args.cycle; the line the check prints is
# that cycle's alone and its step names it, for the bare command typed as
# the line used to print it takes the open cycle that is no hotfix. The
# world is built through the real doors: the hotfix opened by the critical
# survey (the M5 route) beside the verify-ready product cycle, both cycles
# closed by the real dispatcher's verify, and the refs moved after.


def _close_a_cycle(root, monkeypatch, cycle, sha):
    """One verify close of ``cycle`` through the real dispatcher at the head
    ``sha``, the shape of _close_pr_cycle with the cycle named."""
    sbp.gr_stand_in(monkeypatch, standing={
        "ok": True, "error": "", "cycle": cycle, "sha": sha,
        "base": "", "route": "standard", "required": (), "checks": {},
        "out_of_date": [], "complete": True, "proven": ["prop-1"],
        "flaky": [],
    })
    code, out, err = sbp.vsdd(root, "survey", "verify", "--cycle", cycle,
                              "--json")
    assert code == 0, (out, err)
    run = json.loads(out)["run_id"]
    support.store_pass(root, run, sha, "", workflow="verify",
                       method="review-system",
                       agent_type="vsdd-factory:adversary", pass_=1,
                       name="review-adversary-l1-p1", findings=[])
    support.use_rounds(monkeypatch, [{
        "run": run, "round": 1, "sha": sha, "passed": True,
        "findings": [], "needs": {"security": False, "ui": False},
        "batches": 0, "holdout": {"seed": "", "contracts": {}},
    }], workflow="release")
    code, data, err = sbp.vsdd(root, "checkpoint", "verify", "--run", run,
                               "--json")
    assert code == 0, (data, err)
    return data


def test_two_open_cycles_the_line_names_the_cycle_the_step_takes(
        tmp_path, monkeypatch):
    from tests.unit import survey_upkeep_project as sup
    from tests.unit.story_progress import STORY
    from vsdd.config import load
    from vsdd.state import worktrees
    from vsdd.state.cycles import cycle_read
    from vsdd.state.decisions import decision_status
    from vsdd.state.locks import lock_release

    hotfix = "hotfix-1.2.1"
    # the product cycle verify-ready; the release the hotfix is cut from
    root = _prepare(tmp_path, monkeypatch)
    sup.released(root)
    # the hotfix opens through the real survey by a critical request
    code, out, err = sbp.vsdd(
        root, "survey", "feature", "--severity", "critical",
        "--request-uri", sbp.encode("the sign endpoint leaks memory"),
        "--json", key=sbp.caller_key(root))
    assert code == 0, (out, err)
    assert json.loads(out)["cycle"] == hotfix, out
    # its stopped run holds the lock; freed by the hand, as the product's
    # own line tells the person to (vsdd lock release --force)
    lock_release(root, force=True)
    sbp.admit(root, hotfix, STORY)
    sbp.deliver(root, hotfix, STORY)
    _branch, head = worktrees.target_of(
        root, load(root / ".factory" / "factory.toml"),
        cycle_read(root, hotfix))
    # the hotfix verified through the real dispatcher: the close binds its
    # own branch; the product cycle stays ready for verify, no decision of
    # its own yet
    _close_a_cycle(root, monkeypatch, hotfix, head)
    time.sleep(1.1)
    # the integration branch moves on and the hotfix branch is advanced with
    # the merge: the hotfix's release decision reads stale
    _git(root, "-c", "user.email=t@example.invalid", "-c", "user.name=T",
         "commit", "-q", "--allow-empty", "-m", "the next work lands")
    newer = _git(root, "rev-parse", "HEAD")
    _git(root, "branch", "-f", "hotfix/1.2.1", newer)
    assert decision_status(root, f"release@{hotfix}") == "stale"

    st = _status(root)
    # the step the status names takes the hotfix: the walk serves it first
    assert st["next"] == {"kind": "workflow", "command": "verify",
                          "args": {"cycle": hotfix}}, st
    # the line is the hotfix's and names its cycle in the step
    lines = _stale_lines(st)
    assert lines == [
        f"the release decision is stale: refs/heads/{_branch} names "
        f"{newer[:12]}, the cycle was verified at {head[:12]}: "
        f"run /vsdd-factory:verify cycle={hotfix}"], st["problems"]
    found = [p for p in st["problems"] if p["code"] == CODE][0]
    assert found["fix"] == (
        f"run /vsdd-factory:verify cycle={hotfix}: it verifies the cycle "
        "again and opens the release decision anew at what the ref names")
    # the step typed as the line prints it runs while the decision reads
    # stale (the ruling's (T1) (d)): no line names a step the product
    # refuses when typed. What is typed here is the clerk's door, whose
    # own argument is the flag form; the slash step the line names takes
    # the verifier's key=value word and is typed through the shipped
    # verifier at
    # test_co_final_product_454_round
    # ::test_the_line_typed_runs_through_the_shipped_verifier.
    sbp.gr_stand_in(monkeypatch, standing={
        "ok": True, "error": "", "cycle": hotfix, "sha": newer,
        "base": "", "route": "standard", "required": (), "checks": {},
        "out_of_date": [], "complete": True, "proven": ["prop-1"],
        "flaky": [],
    })
    time.sleep(1.1)
    rcode, rout, rerr = sbp.vsdd(root, "survey", "verify", "--cycle", hotfix,
                                 "--json")
    assert rcode == 0, (rout, rerr)
    # and the bare command the line used to name takes the cycle that is no
    # hotfix: the reason the line names the cycle now
    time.sleep(1.1)
    bcode, bout, berr = sbp.vsdd(root, "survey", "verify", "--json")
    assert bcode == 0, (bout, berr)
    assert json.loads(bout)["cycle"] == CYCLE, bout

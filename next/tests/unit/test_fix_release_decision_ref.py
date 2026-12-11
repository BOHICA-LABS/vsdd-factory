"""ORCH-659 and the close's own part of ORCH-660 (the round
fix-release-decision-ref): the verify close binds the release decision to
the ref its digest was measured on — the remote-tracking ref in pr
delivery, the integration branch in local delivery, a hotfix cycle's own
branch, at a hub the branch named — and opens no ``release`` decision
whose ref does not name the digest at that moment: it holds with one line
instead.

The round's second pass (fix-release-decision-ref-r2): the release
decision's summary follows the verdict and its packet lists what blocks —
each blocking finding with its severity, title and owner, a specification
gap's cited pages, a walled finding masked behind the holdout wall
(ORCH-744 parts (1) and (2), ORCH-758) — and the verify survey makes no
fetch of its own before its preconditions (ORCH-780).

Every world here runs the real ``vsdd survey verify`` and ``vsdd
checkpoint verify`` of the dispatcher over the real store, as
test_fix_verify_close_subject.py does; the pr-mode world adds a bare
remote, the upstream set, and a second clone that pushes one merge, so the
person's local integration branch stands one merge behind the remote head.
No test here starts a session of any kind.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from tests.unit import story_progress
from tests.unit import survey_build_project as sbp
from tests.unit import verdicts_rest_fixtures as support

STORY, CYCLE, WAVE = story_progress.STORY, story_progress.CYCLE, "w1"

#: The one verification property the standing gate proves (unknown to the
#: registry of a fresh project: the closure's ``proven`` is the empty list).
PROP = "prop-1"


def _git(where, *args: str) -> str:
    done = subprocess.run(["git", "-C", str(where), *args], check=True,
                          capture_output=True, text=True)
    return done.stdout.strip()


def _round(run: str, head: str) -> dict:
    """One passed measured round at ``head`` (the release row's shape)."""
    return {"run": run, "round": 1, "sha": head, "passed": True,
            "findings": [], "needs": {"security": False, "ui": False},
            "batches": 0, "holdout": {"seed": "", "contracts": {}}}


def _prepare(tmp_path, monkeypatch, *, standing: str | None = None,
             wave_closed: bool = True) -> Path:
    """The verify-ready project of the landed frames tests: the plan closed,
    the wave closed, the story admitted, the release gate standing at the
    head given (the project's own head when none is given). With
    ``wave_closed`` false the wave stays open: the survey's ``verify_ready``
    refuses it."""
    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [STORY]})
    sbp.admit(root, CYCLE, STORY)
    if wave_closed:
        sbp.wave_closed(root, WAVE)
    sbp.gr_stand_in(monkeypatch, standing={
        "ok": True, "error": "", "cycle": CYCLE,
        "sha": standing if standing is not None else sbp.head_of(root),
        "base": "", "route": "standard", "required": (), "checks": {},
        "out_of_date": [], "complete": True, "proven": [PROP], "flaky": [],
    })
    return root


def _bare_remote(root, branch: str, name: str = "origin") -> Path:
    """A bare remote under the project's own temp folder, with the branch
    pushed: no network, no host, no gh."""
    bare = root.parent / f"{name}.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True)
    _git(root, "remote", "add", name, str(bare))
    _git(root, "push", "-q", name, f"refs/heads/{branch}:refs/heads/{branch}")
    return bare


def _config(root):
    import tomllib

    return tomllib.loads((root / ".factory" / "factory.toml")
                         .read_text(encoding="utf-8"))


def _integration(root) -> str:
    """The integration branch the project's configuration names."""
    return _config(root).get("branches", {}).get("integration", "develop")


def _pr_world(root, *, strip_delivery: bool = False, upstream: bool = True,
              upstream_name: str = "origin") -> tuple[str, str, str]:
    """A bare remote that holds the integration branch ONE MERGE ahead of
    the local branch and ``delivery.mode = "pr"``; the upstream set, as a
    person's clone carries it. Returns the branch, the local head and the
    remote head. With ``strip_delivery`` the ``[delivery]`` table is taken
    out of the configuration altogether (the key absent, which the
    configuration answers with pr); with ``upstream`` false no tracking
    configuration is set; the upstream remote's name is
    ``upstream_name``."""
    from tests.unit._repo import set_keys

    branch = _integration(root)
    bare = _bare_remote(root, branch, name=upstream_name)
    _git(root, "fetch", "-q", upstream_name)
    if upstream:
        _git(root, "branch", f"--set-upstream-to={upstream_name}/{branch}",
             branch)
    other = root.parent / "other"
    subprocess.run(["git", "clone", "-q", "--branch", branch, str(bare),
                    str(other)], check=True)
    _git(other, "config", "user.email", "t@example.invalid")
    _git(other, "config", "user.name", "T")
    (other / "merged.txt").write_text("a story merged at the remote\n",
                                      encoding="utf-8")
    _git(other, "add", "merged.txt")
    _git(other, "commit", "-q", "-m", "a merge at the remote")
    _git(other, "push", "-q", "origin", branch)
    if strip_delivery:
        _drop_delivery_table(root)
    else:
        set_keys(root, "delivery", mode="pr")
    local = _git(root, "rev-parse", f"refs/heads/{branch}")
    remote = _git(other, "rev-parse", "HEAD")
    assert local != remote
    return branch, local, remote


def _drop_delivery_table(root) -> None:
    """Take the whole ``[delivery]`` table out of the factory configuration:
    the project of the key-absent world."""
    path = root / ".factory" / "factory.toml"
    kept, dropping = [], False
    for line in path.read_text(encoding="utf-8").splitlines(keepends=True):
        if line.startswith("["):
            dropping = line.strip() == "[delivery]"
        if not dropping:
            kept.append(line)
    path.write_text("".join(kept), encoding="utf-8")
    assert "[delivery]" not in path.read_text(encoding="utf-8")


def _survey(root):
    code, out, err = sbp.vsdd(root, "survey", "verify", "--json")
    return code, (json.loads(out) if out.strip() else {}), err


def _checkpoint(root, run: str):
    code, out, err = sbp.vsdd(root, "checkpoint", "verify", "--run", run,
                              "--json")
    return code, (json.loads(out) if out.strip() else {}), err


def _status(root):
    code, out, err = sbp.vsdd(root, "status", "--json")
    assert code == 0, (err, out)
    return json.loads(out)


def _person_vsdd(root, *args: str):
    """One ``vsdd`` call of the person's own: no caller recorded, HOME
    outside the project, as test_survey_plan_close.py's decide at a
    terminal is played."""
    from tests.unit.story_ready import run_vsdd

    return run_vsdd(root, *args, environ={"HOME": str(Path(root).parent)})


def _close_pr_cycle(root, monkeypatch, *, remote: str, standing: str
                    ) -> dict:
    """One verify close through the real dispatcher at the head ``standing``:
    a counted review record stored through the real store. The checkpoint's
    answer, parsed. The pass is stored at the loop the survey named
    (ORCH-1364, in ``config.frame``; 1 where it names none), under that
    loop's step name — a second verification's close is judged at its own
    loop, whose verdict reads its own passes."""
    sbp.gr_stand_in(monkeypatch, standing={
        "ok": True, "error": "", "cycle": CYCLE, "sha": standing,
        "base": "", "route": "standard", "required": (), "checks": {},
        "out_of_date": [], "complete": True, "proven": [PROP], "flaky": [],
    })
    code, survey, err = _survey(root)
    assert code == 0, (err, survey)
    run = survey["run_id"]
    frame = (survey.get("config") or {}).get("frame") or {}
    loop = frame.get("loop") if isinstance(frame, dict) else None
    if not isinstance(loop, int) or isinstance(loop, bool) or loop < 1:
        loop = 1
    support.store_pass(root, run, remote, "", workflow="verify",
                       method="review-system",
                       agent_type="vsdd-factory:adversary", pass_=1,
                       loop_=loop, name=f"review-adversary-l{loop}-p1",
                       findings=[])
    support.use_rounds(monkeypatch, [_round(run, remote)], workflow="release")
    code, data, err = _checkpoint(root, run)
    assert code == 0, (err, data)
    return data


def test_the_pr_close_binds_the_remote_tracking_ref(tmp_path, monkeypatch):
    """ORCH-659 (e)(1): pr delivery, the local branch one merge behind.
    The close binds the remote-tracking ref and the remote head it was
    measured at, the decision reads open, and the answer asks the person for
    the one decision a status lists: no `next` names verify (ORCH-660 d).
    A person's approval is taken, the release gate's approval agrees, and
    the status names the release workflow."""
    root = _prepare(tmp_path, monkeypatch)
    branch, local, remote = _pr_world(root)
    data = _close_pr_cycle(root, monkeypatch, remote=remote, standing=remote)

    from vsdd.state.decisions import decision_read, decision_status
    from vsdd.state.preconditions import ROWS

    # the answer of (d): status, decisions and next asserted together
    assert data["status"] == "needs_human", data
    assert [row["id"] for row in data["decisions"]] == ["release"], data
    assert data["next"]["kind"] == "human", data
    assert data["next"]["args"]["reason"] == "the decisions: release", data
    assert data["next"]["args"]["decisions"] == ["release"], data

    record = decision_read(root, f"release@{CYCLE}")
    assert record is not None and record["status"] == "open", data
    assert record["ref"] == f"refs/remotes/origin/{branch}", record
    assert record["digest"] == remote, record
    assert local != remote
    assert decision_status(root, f"release@{CYCLE}") == "open"
    assert ROWS["verify_ready"](root, CYCLE, "")[0] is False
    st = _status(root)
    assert st["next"]["kind"] == "human", st
    assert st["next"]["args"]["reason"] == "the decisions: release", st
    assert [row["id"] for row in st["decisions"]] == ["release"], st

    # the person approves, at the terminal, as test_survey_plan_close.py
    # types `decide blocked.spec retry`
    code, out, err = _person_vsdd(root, "decide", "release", "approve",
                                  "--json")
    assert code == 0, (err, out)
    record = decision_read(root, f"release@{CYCLE}")
    assert record["status"] == "approved", record
    assert ROWS["release_approved"](root, CYCLE, "") == (True, "")

    from vsdd.gates.release import approval

    answer = approval(root, CYCLE)
    assert answer.ok and answer.commit == remote, answer
    st = _status(root)
    assert st["next"] == {"kind": "workflow", "command": "release",
                          "args": {}}, st


def test_the_remote_moving_on_reads_stale(tmp_path, monkeypatch):
    """ORCH-659 (e)(2): the remote moves on after the approval; at the next
    fetch the decision reads stale, the gate's approval refuses with the
    page's remedy and the route names verify again."""
    root = _prepare(tmp_path, monkeypatch)
    branch, _local, remote = _pr_world(root)
    _close_pr_cycle(root, monkeypatch, remote=remote, standing=remote)
    from vsdd.state.decisions import decision_status, settle_decision

    settle_decision(root, f"release@{CYCLE}", "approve", [], "", "sess-frdr")
    assert decision_status(root, f"release@{CYCLE}") == "approved"

    other = root.parent / "other"
    (other / "again.txt").write_text("the target moved\n", encoding="utf-8")
    _git(other, "add", "again.txt")
    _git(other, "commit", "-q", "-m", "the target moved")
    _git(other, "push", "-q", "origin", branch)
    from vsdd.config import load
    from vsdd.state import worktrees

    worktrees.target_head(root, load(root / ".factory" / "factory.toml"))
    assert decision_status(root, f"release@{CYCLE}") == "stale"

    from vsdd.gates.release import approval

    answer = approval(root, CYCLE)
    assert not answer.ok, answer
    assert "run /vsdd-factory:verify" in answer.error, answer
    st = _status(root)
    assert st["next"] == {"kind": "workflow", "command": "verify",
                          "args": {}}, st


def test_the_upstreams_remote_is_bound(tmp_path, monkeypatch):
    """ORCH-659 (e)(3): the remote the upstream names is bound — a second
    remote of another name that holds an older head does not change the
    ref, and no literal remote name is read in the choice's place."""
    root = _prepare(tmp_path, monkeypatch)
    branch, _local, remote = _pr_world(root, upstream_name="splinter")
    # a second bare remote, named as a person names them, that holds the
    # OLDER head the local branch names; no fetch reads it
    _bare_remote(root, branch, name="origin")
    data = _close_pr_cycle(root, monkeypatch, remote=remote, standing=remote)

    from vsdd.state.decisions import decision_read, decision_status

    record = decision_read(root, f"release@{CYCLE}")
    assert record["ref"] == f"refs/remotes/splinter/{branch}", record
    assert record["ref"] != f"refs/remotes/origin/{branch}", record
    assert record["digest"] == remote, record
    assert decision_status(root, f"release@{CYCLE}") == "open"
    assert [row["id"] for row in data["decisions"]] == ["release"], data
    assert data["next"]["kind"] == "human", data


def test_a_single_remote_binds_without_the_delivery_key(tmp_path, monkeypatch):
    """ORCH-659 (e)(3), the ``single`` world: one remote, no upstream, and
    the ``[delivery]`` table taken out of the configuration — the mode's
    key absent means ``pr``, the one remote is bound."""
    root = _prepare(tmp_path, monkeypatch)
    branch, _local, remote = _pr_world(root, strip_delivery=True,
                                       upstream=False)
    data = _close_pr_cycle(root, monkeypatch, remote=remote, standing=remote)

    from vsdd.state.decisions import decision_read, decision_status

    record = decision_read(root, f"release@{CYCLE}")
    assert record["ref"] == f"refs/remotes/origin/{branch}", record
    assert record["digest"] == remote, record
    assert decision_status(root, f"release@{CYCLE}") == "open"
    assert [row["id"] for row in data["decisions"]] == ["release"], data
    assert data["next"]["kind"] == "human", data


def test_the_local_delivery_close_is_unchanged(tmp_path, monkeypatch):
    """ORCH-659 (e)(4): local delivery binds the integration branch, as the
    landed close test measures it on the base (b5447b49 and the stack's top):
    ref ``refs/heads/<branch>``, the decision open, the answer of the
    person's line."""
    root = _prepare(tmp_path, monkeypatch)
    head = sbp.head_of(root)
    branch = _integration(root)
    data = _close_pr_cycle(root, monkeypatch, remote=head, standing=head)

    from vsdd.state.decisions import decision_read, decision_status

    assert data["status"] == "needs_human", data
    assert [row["id"] for row in data["decisions"]] == ["release"], data
    assert data["next"]["kind"] == "human", data
    assert data["next"]["args"]["reason"] == "the decisions: release", data
    record = decision_read(root, f"release@{CYCLE}")
    assert record["ref"] == f"refs/heads/{branch}", record
    assert record["digest"] == head, record
    assert decision_status(root, f"release@{CYCLE}") == "open"


def test_a_hotfix_cycle_binds_its_own_branch(tmp_path, monkeypatch):
    """ORCH-659 (e)(5): a hotfix cycle's commit is read from the local
    hotfix branch by ``worktrees.target_of``, so that is the ref the close
    binds in local delivery; in pr delivery the close binds the
    remote-tracking ref its target was read at (ORCH-672)."""
    from tests.unit._repo import set_keys
    from vsdd.config import load
    from vsdd.state import worktrees
    from vsdd.state.cycles import cycle_read

    root = sbp.make(tmp_path)
    sbp.close_cycle(root)
    hotfix = sbp.open_hotfix(root)
    sbp.admit(root, hotfix, STORY)
    sbp.deliver(root, hotfix, STORY)
    branch, head = worktrees.target_of(root, load(root / ".factory"
                                                 / "factory.toml"),
                                       cycle_read(root, hotfix))

    sbp.gr_stand_in(monkeypatch, standing={
        "ok": True, "error": "", "cycle": hotfix, "sha": head,
        "base": "", "route": "standard", "required": (), "checks": {},
        "out_of_date": [], "complete": True, "proven": [PROP], "flaky": [],
    })

    from vsdd.state.decisions import decision_read, decision_status

    code, survey, err = _survey(root)
    assert code == 0, (err, survey)
    run = survey["run_id"]
    support.store_pass(root, run, head, "", workflow="verify",
                       method="review-system",
                       agent_type="vsdd-factory:adversary", pass_=1,
                       name="review-adversary-l1-p1", findings=[])
    support.use_rounds(monkeypatch, [_round(run, head)], workflow="release")
    code, data, err = _checkpoint(root, run)
    assert code == 0, (err, data)
    record = decision_read(root, f"release@{hotfix}")
    assert record["ref"] == f"refs/heads/{branch}", record
    assert record["digest"] == head, record
    assert decision_status(root, f"release@{hotfix}") == "open"

    # the same world in pr delivery: the hotfix branch pushed, no merge
    root2 = sbp.make(tmp_path / "pr")
    sbp.close_cycle(root2)
    hotfix2 = sbp.open_hotfix(root2)
    sbp.admit(root2, hotfix2, STORY)
    sbp.deliver(root2, hotfix2, STORY)
    branch2, head2 = worktrees.target_of(root2,
                                         load(root2 / ".factory"
                                              / "factory.toml"),
                                         cycle_read(root2, hotfix2))
    _bare_remote(root2, branch2)
    _git(root2, "fetch", "-q", "origin")
    _git(root2, "branch", f"--set-upstream-to=origin/{branch2}", branch2)
    set_keys(root2, "delivery", mode="pr")

    sbp.gr_stand_in(monkeypatch, standing={
        "ok": True, "error": "", "cycle": hotfix2, "sha": head2,
        "base": "", "route": "standard", "required": (), "checks": {},
        "out_of_date": [], "complete": True, "proven": [PROP], "flaky": [],
    })
    code, survey, err = _survey(root2)
    assert code == 0, (err, survey)
    run = survey["run_id"]
    support.store_pass(root2, run, head2, "", workflow="verify",
                       method="review-system",
                       agent_type="vsdd-factory:adversary", pass_=1,
                       name="review-adversary-l1-p1", findings=[])
    support.use_rounds(monkeypatch, [_round(run, head2)], workflow="release")
    code, data, err = _checkpoint(root2, run)
    assert code == 0, (err, data)
    record = decision_read(root2, f"release@{hotfix2}")
    assert record["ref"] == f"refs/remotes/origin/{branch2}", record
    assert record["digest"] == head2, record
    assert decision_status(root2, f"release@{hotfix2}") == "open"


def test_a_hub_binds_the_named_branch_and_makes_no_check(tmp_path,
                                                         monkeypatch):
    """ORCH-659 (e)(6): at a hub the ref is the branch named unchanged and
    the close answers as on the base, with the project's own delivery read
    as ``pr`` too; the opening's check is not made — the branch never names
    the hub head (RESOLUTIONS-hub.md P2)."""
    from tests.unit._repo import set_keys
    from tests.unit.hub_project import SESSION, make_hub
    from tests.unit.story_ready import write_caller
    from tests.unit.test_fix_hub_head import _close_ctx, _verify_arrangement
    from tests.unit.test_hub_state_frames import _wave_closed_for_verify
    from vsdd.state.surveys import verify as verify_frame

    hub = make_hub(tmp_path)
    write_caller(hub, session_id=SESSION)
    _wave_closed_for_verify(hub, tmp_path)
    set_keys(hub, "delivery", mode="pr")
    expected = _members_string(hub)
    _verify_arrangement(monkeypatch, hub, expected)
    ctx = _close_ctx(hub)
    assert verify_frame.close_rule(ctx) is True, ctx.hold
    assert ctx.texts["commit"] == expected
    assert ctx.texts["ref"] == "refs/heads/develop"
    assert verify_frame.close_detail(ctx)["digest"] == expected
    # the branch does not name the hub head, and no check holds (the helper
    # is this round's: on the base the close's answer above is the bound)
    binding_slip = getattr(verify_frame, "_binding_slip", None)
    if binding_slip is not None:
        assert binding_slip(hub, "refs/heads/develop", expected) == ""
    assert _git(hub, "rev-parse", "refs/heads/develop") != expected


def _members_string(hub) -> str:
    """P1's string by hand: the SHA-1 of the sorted ``<name> <head>`` lines
    of the fixture's members (the landed test's own computation)."""
    import hashlib

    lines = []
    for name, rel, branch in (("api", "repos/api", "main"),
                              ("web", "repos/web é", "main")):
        lines.append(f"{name} {_git(hub / rel, 'rev-parse', branch)}")
    return hashlib.sha1("\n".join(sorted(lines)).encode("utf-8")).hexdigest()


def test_the_close_holds_when_the_ref_does_not_name_the_commit(
        tmp_path, monkeypatch, capsys):
    """ORCH-659 (e)(7), the close's own part of ORCH-660: local delivery
    with a tag named as the integration branch at an older commit — the
    target's commit is the tag's, the branch names another. The close opens
    no decision: it holds with one line that names the ref, the commit it
    names and the commit that was verified; no record, no packet, the
    closure open; a second run answers the same line."""
    root = _prepare(tmp_path, monkeypatch)
    older = _git(root, "rev-parse", "refs/heads/develop")
    _git(root, "-c", "user.email=t@example.invalid", "-c", "user.name=T",
         "commit", "-q", "--allow-empty", "-m", "one more on the branch")
    newer = _git(root, "rev-parse", "refs/heads/develop")
    _git(root, "tag", "develop", older)
    head = _target_head(root)
    assert head == older and head != newer

    sbp.gr_stand_in(monkeypatch, standing={
        "ok": True, "error": "", "cycle": CYCLE, "sha": head,
        "base": "", "route": "standard", "required": (), "checks": {},
        "out_of_date": [], "complete": True, "proven": [PROP], "flaky": [],
    })
    line = (f"the release decision is not opened: refs/heads/develop names "
            f"{newer[:12]}, the cycle was verified at {head[:12]}")
    for attempt in (1, 2):
        code, survey, err = _survey(root)
        assert code == 0, (err, survey)
        run = survey["run_id"]
        support.store_pass(root, run, head, "", workflow="verify",
                           method="review-system",
                           agent_type="vsdd-factory:adversary", pass_=1,
                           name="review-adversary-l1-p1", findings=[])
        support.use_rounds(monkeypatch, [_round(run, head)],
                           workflow="release")
        code, data, err = _checkpoint(root, run)
        assert code == 1, (attempt, err, data)
        assert data["ok"] is False, data
        assert data["status"] == "partial", data
        assert data["error"] == line, data
        assert [row["id"] for row in data["decisions"]] == [], data
        from vsdd.state.cycles import closure_read
        from vsdd.state.decisions import decision_status
        from vsdd.state.store import StoreRefused

        closure = closure_read(root, CYCLE, "verify", "") or {}
        assert closure.get("state") != "closed", closure
        with pytest.raises(StoreRefused):
            decision_status(root, f"release@{CYCLE}")
        packet = (root / ".factory" / "cycles" / CYCLE / "decisions"
                  / "release.md")
        assert not packet.exists(), packet

    # what the frame's stuck rule does after two such runs: observed, not
    # asserted — the packet is the stuck rider's, not this round's
    code, survey, err = _survey(root)
    print("STUCK-OBSERVATION third survey:", code,
          {k: survey.get(k) for k in ("ok", "status", "error")},
          err[-200:] if err else "")
    st = _status(root)
    print("STUCK-OBSERVATION status:", json.dumps(st.get("next")),
          [row.get("id") for row in st.get("decisions") or []])


def _target_head(root) -> str:
    from vsdd.config import load
    from vsdd.state import worktrees

    _branch, head = worktrees.target_head(root,
                                          load(root / ".factory"
                                               / "factory.toml"))
    return head


def test_an_old_form_decision_is_opened_anew_by_the_next_close(
        tmp_path, monkeypatch):
    """ORCH-659 (e)(8): a decision bound to the local ref by a close of the
    old form in a pr-mode project reads stale and is opened again with the
    new ref by the next verify close — no migration. The old form's record
    is written through ``decision_open`` as that close wrote it."""
    from vsdd.state.decisions import decision_open, decision_read, \
        decision_status

    root = _prepare(tmp_path, monkeypatch)
    branch, _local, remote = _pr_world(root)
    decision_open(root, cycle=CYCLE, kind="release", digest=remote,
                  ref=f"refs/heads/{branch}", packet="# the old form\n")
    assert decision_status(root, f"release@{CYCLE}") == "stale"

    data = _close_pr_cycle(root, monkeypatch, remote=remote, standing=remote)
    assert [row["id"] for row in data["decisions"]] == ["release"], data
    record = decision_read(root, f"release@{CYCLE}")
    assert record["ref"] == f"refs/remotes/origin/{branch}", record
    assert record["digest"] == remote, record
    assert decision_status(root, f"release@{CYCLE}") == "open"


def test_a_ref_the_digest_reader_refuses_holds_the_close(
        tmp_path, monkeypatch):
    """The round's C1-1, the 'names no commit' form of the opening's hold:
    a remote whose name the digest reader's ref grammar refuses (``+`` is
    no ``refs/`` name character, digests.py's RELEASE_REF_RE) — pr delivery
    with the upstream remote named ``fork+1``. The close holds with the
    line that names the ref, that it names no commit and why, and the
    commit verified; no decision record, no packet, the closure open; a
    second run answers the same line."""
    root = _prepare(tmp_path, monkeypatch)
    branch, _local, remote = _pr_world(root, upstream_name="fork+1")
    ref = f"refs/remotes/fork+1/{branch}"

    sbp.gr_stand_in(monkeypatch, standing={
        "ok": True, "error": "", "cycle": CYCLE, "sha": remote,
        "base": "", "route": "standard", "required": (), "checks": {},
        "out_of_date": [], "complete": True, "proven": [PROP], "flaky": [],
    })
    line = (f"the release decision is not opened: {ref} names no commit "
            f"(bad_ref), the cycle was verified at {remote[:12]}")
    from vsdd.state.store import StoreRefused

    for attempt in (1, 2):
        code, survey, err = _survey(root)
        assert code == 0, (err, survey)
        run = survey["run_id"]
        support.store_pass(root, run, remote, "", workflow="verify",
                           method="review-system",
                           agent_type="vsdd-factory:adversary", pass_=1,
                           name="review-adversary-l1-p1", findings=[])
        support.use_rounds(monkeypatch, [_round(run, remote)],
                           workflow="release")
        code, data, err = _checkpoint(root, run)
        assert code == 1, (attempt, err, data)
        assert data["ok"] is False, data
        assert data["status"] == "partial", data
        assert data["error"] == line, data
        assert [row["id"] for row in data["decisions"]] == [], data
        from vsdd.state.cycles import closure_read
        from vsdd.state.decisions import decision_status

        closure = closure_read(root, CYCLE, "verify", "") or {}
        assert closure.get("state") != "closed", closure
        with pytest.raises(StoreRefused):
            decision_status(root, f"release@{CYCLE}")
        packet = (root / ".factory" / "cycles" / CYCLE / "decisions"
                  / "release.md")
        assert not packet.exists(), packet


def _ambiguous_world(root) -> str:
    """Two bare remotes, no upstream, delivery pr: the remote's choice is
    the person's and is not made."""
    from tests.unit._repo import set_keys

    branch = _integration(root)
    _bare_remote(root, branch, name="origin")
    _bare_remote(root, branch, name="fork")
    set_keys(root, "delivery", mode="pr")
    return branch


def test_bound_ref_answers_the_remote_choices_fault(tmp_path, monkeypatch):
    """The round's C1-2 (a): where the remote's choice fails (two remotes,
    no upstream) ``_bound_ref`` itself raises ``WorktreeError`` carrying the
    choice's message, with its remedy — the one wording the branch's own
    configuration asks for."""
    from vsdd.state.surveys import verify as verify_frame
    from vsdd.state.worktrees import WorktreeError

    root = _prepare(tmp_path, monkeypatch)
    branch = _ambiguous_world(root)
    message = (f"branch {branch} has no upstream and 2 remotes (fork, "
               f"origin; the git config runs in your own terminal): "
               f"run git config branch.{branch}.remote <name>")
    with pytest.raises(WorktreeError) as raised:
        verify_frame._bound_ref(root, CYCLE, branch)
    assert str(raised.value) == message, raised


def test_close_rule_holds_when_the_remote_choice_fails(tmp_path, monkeypatch):
    """The round's C1-2 (b): with the target already in hand — the fault of
    the remote's choice in ``_target`` itself is the ruling's leftover, not
    this round's — a close whose binding cannot read the remote stands down
    with the hold line, and nothing of the close is written."""
    from types import SimpleNamespace

    from vsdd.state.surveys import verify as verify_frame

    root = _prepare(tmp_path, monkeypatch)
    branch = _ambiguous_world(root)
    head = sbp.head_of(root)
    monkeypatch.setattr(verify_frame, "_target",
                        lambda root_, cycle_: (branch, head))
    ctx = SimpleNamespace(root=root, cycle=CYCLE, subject="",
                          texts={}, measured={}, hold=[], errors=[])
    assert verify_frame.close_rule(ctx) is False, ctx.hold
    assert ctx.hold == [f"the target commit cannot be read: branch {branch} "
                        "has no upstream and 2 remotes (fork, origin; the "
                        "git config runs in your own terminal): run "
                        f"git config branch.{branch}.remote <name>"], ctx.hold
    assert ctx.texts.get("ref") is None, ctx.texts
    assert ctx.texts.get("commit") is None, ctx.texts


def _tracking(root, branch: str, remote: str = "origin") -> str:
    """The commit ``refs/remotes/<remote>/<branch>`` names."""
    return _git(root, "rev-parse", f"refs/remotes/{remote}/{branch}")


def test_a_remote_move_after_the_approval_is_read_at_the_releases_fetch(
        tmp_path, monkeypatch):
    """ORCH-780, the ruling's own sentence (ORCH-659 ruling (b): 'a move of
    the remote branch is seen at the next fetch and reads stale, as
    designed'; records/decision.md): pr delivery, the close, the person's
    approval at a terminal, one more commit pushed to the remote and no
    hand fetch. ``vsdd survey verify`` makes no fetch of its own: it answers
    exit 1, ``ok`` false, no run, ``verify_ready: the release decision is
    approved``, and the tracking ref names the commit it named before. The
    release gate's approval, which fetches, refuses and names verify; the
    decision then reads stale and the status names the workflow verify."""
    root = _prepare(tmp_path, monkeypatch)
    branch, _local, remote = _pr_world(root)
    _close_pr_cycle(root, monkeypatch, remote=remote, standing=remote)
    from vsdd.state.decisions import decision_status

    code, out, err = _person_vsdd(root, "decide", "release", "approve",
                                  "--json")
    assert code == 0, (err, out)
    assert decision_status(root, f"release@{CYCLE}") == "approved"

    other = root.parent / "other"
    (other / "later.txt").write_text("the target moved on\n", encoding="utf-8")
    _git(other, "add", "later.txt")
    _git(other, "commit", "-q", "-m", "the target moved after the approval")
    _git(other, "push", "-q", "origin", branch)
    moved = _git(other, "rev-parse", "HEAD")
    assert moved != remote

    before = _tracking(root, branch)
    assert before == remote
    code, survey, err = _survey(root)
    assert code == 1, (err, survey)
    assert survey["ok"] is False, survey
    assert not survey.get("run_id"), survey
    assert survey["error"] == "verify_ready: the release decision is approved", \
        survey
    assert _tracking(root, branch) == before  # the survey made no fetch
    assert decision_status(root, f"release@{CYCLE}") == "approved"

    from vsdd.gates.release import approval

    answer = approval(root, CYCLE)
    assert not answer.ok, answer
    assert "run /vsdd-factory:verify" in answer.error, answer
    assert decision_status(root, f"release@{CYCLE}") == "stale"
    st = _status(root)
    assert st["next"] == {"kind": "workflow", "command": "verify",
                          "args": {}}, st


def test_a_refused_survey_leaves_the_tracking_ref_where_it_stood(
        tmp_path, monkeypatch):
    """ORCH-780 (2) and (3): pr delivery with the wave open and the remote
    one merge ahead of the tracking ref. The survey answers the unmet
    precondition — ``verify_ready: wave w1 is open``, exit 1, no run — and
    ``refs/remotes/origin/<branch>`` names the commit it named before: a
    refused survey moves nothing."""
    root = _prepare(tmp_path, monkeypatch, wave_closed=False)
    branch, local, remote = _pr_world(root)
    before = _tracking(root, branch)
    assert before == local and before != remote

    code, survey, err = _survey(root)
    assert code == 1, (err, survey)
    assert survey["ok"] is False and not survey.get("run_id"), survey
    assert survey["error"] == f"verify_ready: wave {WAVE} is open", survey
    assert _tracking(root, branch) == before


def test_a_configuration_that_does_not_load_is_the_named_refusal(
        tmp_path, monkeypatch):
    """ORCH-780 (4): a factory.toml that does not load (the ``[delivery]``
    table declared twice), in local delivery and in pr delivery: the
    survey's error is the base's named refusal, ``factory.toml does not
    load; the files refused: .factory/factory.toml`` — exit 1, no run —
    never the request step's unguarded load."""
    for name, pr in (("local", False), ("pr", True)):
        root = _prepare(tmp_path / name, monkeypatch)
        if pr:
            _pr_world(root)
        path = root / ".factory" / "factory.toml"
        path.write_text(path.read_text(encoding="utf-8")
                        + '\n[delivery]\nmode = "local"\n', encoding="utf-8")
        code, survey, err = _survey(root)
        assert code == 1, (name, err, survey)
        assert survey["ok"] is False and not survey.get("run_id"), \
            (name, survey)
        assert survey["error"] == ("factory.toml does not load; the files "
                                   "refused: .factory/factory.toml"), \
            (name, survey)


# ----------------------------------------------------------------------------
# The release decision's words by the verdict (ORCH-744 parts (1) and (2),
# ORCH-758; the round's rulings (T1) to (T8)).

#: The anchored high finding of scope spec of the brownfield leg's second
#: verification (two approved pages contradict a third).
GAP_KEY = "spec-fidelity:tally/spread.py:spread-single-pass-and-own-error"
#: A second gap: the specification's own page.
GAP_KEY_2 = "spec:.factory/specs/architecture/conventions.md:spread-single-pass"
#: A finding of the code, raised again in every round to the loop's cap.
CAP_KEY = "code:tally/spread.py:still-raises-the-builtin-message"
#: A finding located under .factory/holdout/: walled. Its key, the words of
#: its title, its owner, its location and its cited page are what no packet
#: may hold.
WALLED_KEY = "holdout:HS-005:quokka-of-a-generator"
WALLED_WORDS = (WALLED_KEY, "HS-005", "quokka", "narwhal", "zebrafish",
                "implementer", "BC-7.77.777", "holdout/HS")
WALL = "details are inside the holdout wall"
GAP_LINE = "no builder can fix a finding of scope spec"


def _finding(key: str, *, scope: str = "spec",
             category: str = "spec-fidelity", owner: str = "architect",
             severity: str = "high", path: str = "tally/spread.py",
             spec_ref: str = "SS-01.md (line 10); conventions.md (line 13)",
             title: str | None = None) -> dict:
    """One finding of finding.schema.json, anchored (a location and a
    spec_ref): a high one of a reached scope blocks, a high one of scope
    spec is a specification gap, a medium one is advisory."""
    return {
        "key": key,
        "title": title if title is not None
        else f"the page and the code disagree ({key})",
        "severity": severity, "category": category, "scope": scope,
        "owner": owner,
        "location": {"path": path, "line_start": 1, "line_end": 2},
        "spec_ref": spec_ref, "repro": "",
        "observed": "the code materialises its input once",
        "expected": "the page says a multi-pass sequence is required",
    }


def _close_with(root, monkeypatch, findings, *, head: str, cap: bool = False):
    """One verify close through the real dispatcher at ``head``: the survey,
    the review record stored through the real store with the findings
    named, the rounds stood in to match, the checkpoint. With ``cap`` a
    pass is stored for every round the loop may use and one more, each with
    the same findings, so the tool's own verdict reads the cap (the landed
    model: test_measured_verdicts_cut.py::
    test_claim_raised_again_stays_open_to_the_cap). The checkpoint's exit
    code, parsed answer and stderr."""
    sbp.gr_stand_in(monkeypatch, standing={
        "ok": True, "error": "", "cycle": CYCLE, "sha": head,
        "base": "", "route": "standard", "required": (), "checks": {},
        "out_of_date": [], "complete": True, "proven": [PROP], "flaky": [],
    })
    code, survey, err = _survey(root)
    assert code == 0, (err, survey)
    run = survey["run_id"]
    passes = 1
    if cap:
        from vsdd.state import verdicts

        passes = int(verdicts.cap_of(root, "verify") or 3) + 1
    rounds = []
    for one in range(1, passes + 1):
        support.store_pass(root, run, head, "", workflow="verify",
                           method="review-system",
                           agent_type="vsdd-factory:adversary", pass_=one,
                           name=f"review-adversary-l1-p{one}",
                           findings=[dict(finding) for finding in findings])
        rounds.append(dict(_round(run, head), round=one))
    support.use_rounds(monkeypatch, rounds, workflow="release")
    return _checkpoint(root, run)


def _packet(root) -> str:
    return (root / ".factory" / "cycles" / CYCLE / "decisions"
            / "release.md").read_text(encoding="utf-8")


def _summaries(data) -> list:
    return [(row["id"], row.get("summary"))
            for row in data.get("decisions") or []]


def _questions(status) -> list:
    return [(row["id"], row.get("question"))
            for row in status.get("decisions") or []]


def _choices(packet: str) -> str:
    """The packet's choice section, from its heading to the end."""
    return packet[packet.index("## How to decide"):]


def _routes(root, data) -> dict:
    """Every cell of a close that routes, no commit in it (ruling T5): the
    checkpoint's word, the decision's record and its packet's choices, the
    closure, the status's route and the two rows."""
    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_read, decision_status
    from vsdd.state.preconditions import ROWS

    record = decision_read(root, f"release@{CYCLE}") or {}
    closure = closure_read(root, CYCLE, "verify", "") or {}
    status = _status(root)
    return {
        "checkpoint": (data.get("ok"), data.get("status"), data.get("error"),
                       data.get("next"),
                       [(row["id"], row.get("kind"))
                        for row in data.get("decisions") or []]),
        "record": {key: record.get(key)
                   for key in ("id", "kind", "status", "choice", "ref",
                               "reason")},
        "decision_status": decision_status(root, f"release@{CYCLE}"),
        "choices": _choices(_packet(root)),
        "closure": (closure.get("state"), closure.get("decision")),
        "status": (status.get("next"),
                   [row["id"] for row in status.get("decisions") or []]),
        "rows": (tuple(ROWS["verify_ready"](root, CYCLE, "")),
                 tuple(ROWS["release_approved"](root, CYCLE, ""))),
    }


def test_a_specification_gap_is_not_verified_and_lists_what_blocks(
        tmp_path, monkeypatch):
    """ORCH-744 (a), rulings (T1), (T2), (T4) and (T5): one anchored high
    finding of scope spec, owner architect, a spec_ref that names two pages
    (one by the project's absolute path) and a title whose whitespace is
    broken. The checkpoint exits 0, ``ok`` true, ``needs_human``; the
    decision's summary and the status's question are the sentence of (T1);
    the packet's first line after the title is that sentence; after the
    landed line of keys, ONE line for the finding — its severity, title,
    owner and the pages it cites, scrubbed — and the line that no builder
    can fix it. Every cell that routes is a converged close's, played in a
    twin project in the same test."""
    root = _prepare(tmp_path, monkeypatch)
    head = sbp.head_of(root)
    finding = _finding(
        GAP_KEY,
        title="the delivered spread  materialises its input\nand raises its "
              "own message",
        spec_ref=f"{root}/.factory/specs/SS-01.md (line 10);\n  "
                 "conventions.md (line 13)")
    code, data, err = _close_with(root, monkeypatch, [finding], head=head)
    assert code == 0, (err, data)
    assert data["ok"] is True and data["status"] == "needs_human", data
    sentence = (f"the cycle is NOT verified at {head[:12]}: the review loop "
                "ended blocked (spec_gap), 1 finding(s) block")
    assert _summaries(data) == [("release", sentence)], data
    assert _questions(_status(root)) == [("release", sentence)]
    packet = _packet(root)
    lines = packet.splitlines()
    assert lines[:3] == ["# release", "", sentence], lines[:4]
    landed = f"- the review loop did not converge: {GAP_KEY}"
    line = (f"- blocking: {GAP_KEY} (high): the delivered spread materialises "
            "its input and raises its own message [owner: architect; cites: "
            ".factory/specs/SS-01.md (line 10); conventions.md (line 13)]")
    at = lines.index(landed)
    assert lines[at:at + 3] == [landed, line, f"- {GAP_LINE}"], lines
    assert [one for one in lines if one.startswith("- blocking: ")] == [line]
    assert str(root) not in packet
    routes = _routes(root, data)

    from vsdd.state.decisions import decision_read

    assert decision_read(root, f"release@{CYCLE}")["digest"] == head
    twin = _prepare(tmp_path / "converged", monkeypatch)
    twin_head = sbp.head_of(twin)
    code, twin_data, err = _close_with(twin, monkeypatch, [], head=twin_head)
    assert code == 0, (err, twin_data)
    assert routes == _routes(twin, twin_data)
    assert decision_read(twin, f"release@{CYCLE}")["digest"] == twin_head


def test_two_gaps_are_listed_in_the_verdicts_order(tmp_path, monkeypatch):
    """ORCH-744 (b): two gaps and a medium finding of scope spec (advisory:
    it does not block). The summary counts the two that block — not every
    finding of the pass — and the packet holds their two lines in the
    verdict's order after the landed line that names both keys, then the
    gap's line once; the advisory finding is named nowhere."""
    root = _prepare(tmp_path, monkeypatch)
    head = sbp.head_of(root)
    advisory = "spec:.factory/specs/SS-01.md:a-wording-nit"
    findings = [
        _finding(GAP_KEY),
        _finding(GAP_KEY_2, category="spec", path="docs/conventions.md",
                 spec_ref="conventions.md (line 13)"),
        _finding(advisory, severity="medium"),
    ]
    code, data, err = _close_with(root, monkeypatch, findings, head=head)
    assert code == 0, (err, data)
    from vsdd.state import verdicts

    tool = verdicts.verdict(root, "", workflow="verify")
    assert [one["key"] for one in tool["blocking"]] == [GAP_KEY, GAP_KEY_2], \
        tool
    assert [one["key"] for one in tool["advisory"]] == [advisory], tool
    sentence = (f"the cycle is NOT verified at {head[:12]}: the review loop "
                "ended blocked (spec_gap), 2 finding(s) block")
    assert _summaries(data) == [("release", sentence)], data
    packet = _packet(root)
    lines = packet.splitlines()
    landed = f"- the review loop did not converge: {GAP_KEY}; {GAP_KEY_2}"
    first = (f"- blocking: {GAP_KEY} (high): the page and the code disagree "
             f"({GAP_KEY}) [owner: architect; cites: SS-01.md (line 10); "
             "conventions.md (line 13)]")
    second = (f"- blocking: {GAP_KEY_2} (high): the page and the code "
              f"disagree ({GAP_KEY_2}) [owner: architect; cites: "
              "conventions.md (line 13)]")
    at = lines.index(landed)
    assert lines[at:at + 4] == [landed, first, second, f"- {GAP_LINE}"], lines
    assert lines.count(f"- {GAP_LINE}") == 1
    assert advisory not in packet


def test_the_cap_names_the_owner_and_no_page(tmp_path, monkeypatch):
    """ORCH-744 (c): a finding of the code raised again in every round to
    the loop's cap. The summary reads ``blocked (cap)``; the finding's line
    names its owner and NO cited page (its spec_ref is a contract's id,
    printed only for a specification gap), and no line says that no builder
    can fix it."""
    root = _prepare(tmp_path, monkeypatch)
    head = sbp.head_of(root)
    finding = _finding(CAP_KEY, scope="system", category="code",
                       owner="implementer", spec_ref="BC-1.01.003",
                       title="spread still raises the builtin message")
    code, data, err = _close_with(root, monkeypatch, [finding], head=head,
                                  cap=True)
    assert code == 0, (err, data)
    from vsdd.state import verdicts

    tool = verdicts.verdict(root, "", workflow="verify")
    assert (tool["outcome"], tool["reason"]) == ("blocked", "cap"), tool
    sentence = (f"the cycle is NOT verified at {head[:12]}: the review loop "
                "ended blocked (cap), 1 finding(s) block")
    assert _summaries(data) == [("release", sentence)], data
    assert _questions(_status(root)) == [("release", sentence)]
    packet = _packet(root)
    lines = packet.splitlines()
    landed = f"- the review loop did not converge: {CAP_KEY}"
    line = (f"- blocking: {CAP_KEY} (high): spread still raises the builtin "
            "message [owner: implementer]")
    at = lines.index(landed)
    assert lines[at:at + 2] == [landed, line], lines
    assert "cites:" not in packet and "BC-1.01.003" not in packet
    assert GAP_LINE not in packet


def test_a_gap_that_cites_no_page_names_its_owner_alone(tmp_path,
                                                        monkeypatch):
    """fix-release-decision-ref-r2-C1-1 (1), through the real close: a high
    finding of scope spec with a repro and an empty spec_ref is a
    specification gap (convergence.py::judge: anchored by its repro). The
    summary reads ``blocked (spec_gap)``; the finding's line names its
    owner and no ``cites:`` note, since it cites no page; the gap's line
    closes the verdict's lines as for any gap."""
    root = _prepare(tmp_path, monkeypatch)
    head = sbp.head_of(root)
    finding = dict(_finding(GAP_KEY, spec_ref="",
                            title="the two pages disagree on spread"),
                   repro="python3 -c 'import tally; tally.spread(iter([1]))'")
    code, data, err = _close_with(root, monkeypatch, [finding], head=head)
    assert code == 0, (err, data)
    from vsdd.state import verdicts

    tool = verdicts.verdict(root, "", workflow="verify")
    assert (tool["outcome"], tool["reason"]) == ("blocked", "spec_gap"), tool
    sentence = (f"the cycle is NOT verified at {head[:12]}: the review loop "
                "ended blocked (spec_gap), 1 finding(s) block")
    assert _summaries(data) == [("release", sentence)], data
    lines = _packet(root).splitlines()
    landed = f"- the review loop did not converge: {GAP_KEY}"
    line = (f"- blocking: {GAP_KEY} (high): the two pages disagree on spread "
            "[owner: architect]")
    at = lines.index(landed)
    assert lines[at:at + 3] == [landed, line, f"- {GAP_LINE}"], lines
    assert not [one for one in lines if "cites:" in one], lines


def test_a_walled_finding_at_the_cap_is_masked_in_every_line(
        tmp_path, monkeypatch):
    """ORCH-758 and ORCH-744 (d), ruling (T3): a blocking finding located
    under .factory/holdout/ stood open to the cap. The packet holds neither
    its key nor a word of its title, its owner, its location or its cited
    page anywhere; the landed line names its walled key and its line is the
    walled line — the walled key, the severity and the wall's words. The
    checkpoint's answer and the status hold none of it either."""
    root = _prepare(tmp_path, monkeypatch)
    head = sbp.head_of(root)
    finding = _finding(WALLED_KEY, scope="system", category="holdout",
                       owner="implementer", path=".factory/holdout/HS-005.md",
                       spec_ref="BC-7.77.777",
                       title="the narwhal fails on a zebrafish generator")
    code, data, err = _close_with(root, monkeypatch, [finding], head=head,
                                  cap=True)
    assert code == 0, (err, data)
    from vsdd.state import verdicts

    assert WALLED_KEY in verdicts.rebuilt(root, "", workflow="verify")["walled"]
    walled = verdicts.walled_key(WALLED_KEY)
    sentence = (f"the cycle is NOT verified at {head[:12]}: the review loop "
                "ended blocked (cap), 1 finding(s) block")
    assert _summaries(data) == [("release", sentence)], data
    packet = _packet(root)
    for word in WALLED_WORDS:
        assert word not in packet, word
    lines = packet.splitlines()
    landed = f"- the review loop did not converge: {walled}"
    at = lines.index(landed)
    assert lines[at:at + 2] == [landed, f"- blocking: {walled} (high): {WALL}"], \
        lines
    said = json.dumps([data, _status(root)])
    for word in WALLED_WORDS:
        assert word not in said, word


def test_the_wall_fails_closed_when_the_walled_set_cannot_be_read(
        tmp_path, monkeypatch):
    """ORCH-758, ruling (T3)'s last sentence: where the walled set cannot be
    read — ``verdicts.rebuilt`` faults with the store's corrupt error —
    every blocking finding is printed walled: a finding of the code at the
    cap stands in the packet as its walled key with the wall's words, in the
    landed line and in its own line, and its key, title and owner stand
    nowhere."""
    from vsdd.state import verdicts
    from vsdd.state.store import StoreCorrupt

    root = _prepare(tmp_path, monkeypatch)
    head = sbp.head_of(root)
    real = verdicts.rebuilt

    def faulted(project, subject, *, workflow="story", cycle=""):
        if workflow == "verify":
            raise StoreCorrupt("corrupt", "a step record does not parse")
        return real(project, subject, workflow=workflow, cycle=cycle)

    monkeypatch.setattr(verdicts, "rebuilt", faulted)
    finding = _finding(CAP_KEY, scope="system", category="code",
                       owner="implementer", spec_ref="BC-1.01.003",
                       title="spread still raises the builtin message")
    code, data, err = _close_with(root, monkeypatch, [finding], head=head,
                                  cap=True)
    assert code == 0, (err, data)
    walled = verdicts.walled_key(CAP_KEY)
    packet = _packet(root)
    for word in (CAP_KEY, "builtin", "implementer"):
        assert word not in packet, word
    lines = packet.splitlines()
    landed = f"- the review loop did not converge: {walled}"
    at = lines.index(landed)
    assert lines[at:at + 2] == [landed, f"- blocking: {walled} (high): {WALL}"], \
        lines


def test_a_fault_that_is_not_the_stores_is_not_taken_for_the_wall(
        tmp_path, monkeypatch):
    """fix-release-decision-ref-r2-C1-2: only a fault of the store (ruling
    T3) is the unread wall that fails closed. A programming error in the
    read of the walled set — here a TypeError raised when ``close_detail``
    calls ``verdicts.rebuilt``, as a change of its shape would — is not
    swallowed into a packet whose every finding stands behind the wall with
    nothing saying why: it reaches the checkpoint's path H. The checkpoint
    exits 1, ``ok`` false, the error names the fault, and no release
    decision and no packet are written, so nothing leaks either."""
    from vsdd.state import verdicts
    from vsdd.state.decisions import decision_read
    from vsdd.state.store import StoreRefused

    root = _prepare(tmp_path, monkeypatch)
    head = sbp.head_of(root)
    real = verdicts.rebuilt
    fault = "the walled set's shape is not a list"

    def faulted(project, subject, *, workflow="story", cycle=""):
        if workflow == "verify" and sys._getframe(1).f_code.co_name == \
                "close_detail":
            raise TypeError(fault)
        return real(project, subject, workflow=workflow, cycle=cycle)

    monkeypatch.setattr(verdicts, "rebuilt", faulted)
    code, data, err = _close_with(root, monkeypatch, [_finding(GAP_KEY)],
                                  head=head)
    assert code == 1, (err, data)
    assert data["ok"] is False, data
    assert data["error"].startswith(
        "the verify checkpoint could not finish: "), data
    assert fault in data["error"], data
    assert not (root / ".factory" / "cycles" / CYCLE / "decisions"
                / "release.md").exists()
    with pytest.raises(StoreRefused, match="no decision"):
        decision_read(root, f"release@{CYCLE}")


def test_a_converged_close_keeps_the_bases_words(tmp_path, monkeypatch):
    """ORCH-744 (e), ruling (T1): a converged verdict, in local delivery and
    in pull-request delivery (the local branch one merge behind): the
    summary and the status's question are the base's sentence, byte for
    byte, the packet's first line after the title is that sentence, and the
    packet holds no line ``blocking:``, no ``NOT`` and no landed line of a
    loop that did not converge."""
    local = _prepare(tmp_path, monkeypatch)
    head = sbp.head_of(local)
    _code, data, _err = _close_with(local, monkeypatch, [], head=head)
    worlds = [(local, data, head, _status(local))]
    pr = _prepare(tmp_path / "pr", monkeypatch)
    _branch, _local, remote = _pr_world(pr)
    pr_data = _close_pr_cycle(pr, monkeypatch, remote=remote, standing=remote)
    worlds.append((pr, pr_data, remote, _status(pr)))
    for project, answer, commit, status in worlds:
        sentence = f"the cycle is verified at {commit[:12]}"
        assert _summaries(answer) == [("release", sentence)], answer
        assert _questions(status) == [("release", sentence)], status
        packet = _packet(project)
        lines = packet.splitlines()
        assert lines[:3] == ["# release", "", sentence], lines[:4]
        assert not [one for one in lines if one.startswith("- blocking:")]
        assert "NOT" not in packet and "did not converge" not in packet


def _act(tmp_path, monkeypatch, name: str, findings, words) -> dict:
    """A close in a project of its own, then the person's act typed at a
    terminal: every cell that routes after it, no commit in it."""
    from vsdd.gates.release import approval
    from vsdd.state.decisions import decision_read, decision_status
    from vsdd.state.preconditions import ROWS

    root = _prepare(tmp_path / name, monkeypatch)
    head = sbp.head_of(root)
    code, data, err = _close_with(root, monkeypatch, findings, head=head)
    assert code == 0, (name, err, data)
    person, out, perr = _person_vsdd(root, *words)
    record = decision_read(root, f"release@{CYCLE}") or {}
    status = _status(root)
    gate = approval(root, CYCLE)
    return {
        "exit": person,
        "record": (record.get("status"), record.get("choice"),
                   record.get("note")),
        "decision_status": decision_status(root, f"release@{CYCLE}"),
        "next": status.get("next"),
        "decisions": [row["id"] for row in status.get("decisions") or []],
        "approval": (gate.ok, gate.commit == head, gate.begun, gate.error),
        "rows": (tuple(ROWS["verify_ready"](root, CYCLE, "")),
                 tuple(ROWS["release_approved"](root, CYCLE, ""))),
    }


def test_a_persons_acts_route_as_after_a_converged_close(tmp_path,
                                                         monkeypatch):
    """ORCH-744 (f), ruling (T5): after a verdict that did not converge the
    person's acts are taken and route as after a converged close. ``vsdd
    decide release approve`` at a terminal is taken, the status names the
    release workflow and the release gate's approval answers ok at the
    digest; ``hold -- <note>`` is taken (revise) and the status names
    verify. Each is asserted equal to what the same act answers after a
    converged close in a project of its own."""
    gap = [_finding(GAP_KEY)]
    approve = ("decide", "release", "approve", "--json")
    hold = ("decide", "release", "hold", "--", "The verdict is read first.")
    approved = _act(tmp_path, monkeypatch, "gap-approve", gap, approve)
    assert approved == _act(tmp_path, monkeypatch, "converged-approve", [],
                            approve)
    assert approved["exit"] == 0, approved
    assert approved["record"][0] == "approved", approved
    assert approved["next"] == {"kind": "workflow", "command": "release",
                                "args": {}}, approved
    assert approved["approval"][:2] == (True, True), approved
    held = _act(tmp_path, monkeypatch, "gap-hold", gap, hold)
    assert held == _act(tmp_path, monkeypatch, "converged-hold", [], hold)
    assert held["exit"] == 0, held
    assert held["record"][0] == "revise", held
    assert held["next"] == {"kind": "workflow", "command": "verify",
                            "args": {}}, held


def test_the_blocking_line_is_the_packets_open_line(tmp_path):
    """ORCH-744 ruling (T8): ONE definition with fix-spec-close-packet's
    ``state/surveys/packet.py::_open_line``. Where that name stands on the
    tree (``getattr`` answers a function), this module's line for a finding
    equals its answer for the position ``blocking`` — plus the note in
    brackets for a finding that is not walled — and the wall's words equal
    ``packet.WALL_LINE``. On this unit's tree (cut from 71a383bc, before
    fix-spec-close-packet is stacked) the name is absent: the test then
    asserts this module's own form alone, and it is not skipped — the tie
    turns real at the join, where fix-spec-close-packet stands first. The
    own form: the title's whitespace joined and scrubbed of the project's
    root, no colon after the severity for a finding with no title, ``-``
    for an empty severity, the line cut by the packet's length rule.

    Two conditions of the note in brackets, each pinned by its own case
    (fix-release-decision-ref-r2-C1-1): a specification gap that cites no
    page — a high finding of scope spec with a repro and an empty spec_ref,
    which convergence.py::judge counts as a gap — prints the owner alone
    and no ``cites:``; a finding with no owner prints ``owner: -``, as an
    empty severity prints ``-``."""
    from vsdd.state import verdicts
    from vsdd.state.surveys import packet as packet_module
    from vsdd.state.surveys import verify as verify_frame

    root = tmp_path / "proj"
    pages = "SS-01.md (line 10); conventions.md (line 13)"
    plain = _finding(GAP_KEY, title=f"a page under {root}/docs  says\tso")
    bare = dict(_finding(CAP_KEY, owner="implementer"), title="",
                severity="")
    hidden = _finding(WALLED_KEY, path=".factory/holdout/HS-005.md")
    pageless = dict(_finding(GAP_KEY_2, spec_ref="",
                             title="the two pages disagree"),
                    repro="python3 -c 'import tally'")
    unowned = dict(_finding(CAP_KEY, title="spread still raises"), owner="")
    walled = {WALLED_KEY}
    line = verify_frame._blocking_line
    said = "a page under docs says so"
    own = {
        "plain": (line(plain, walled, root, False),
                  f"blocking: {GAP_KEY} (high): {said} [owner: architect]",
                  " [owner: architect]"),
        "gap": (line(plain, walled, root, True),
                f"blocking: {GAP_KEY} (high): {said} [owner: architect; "
                f"cites: {pages}]",
                f" [owner: architect; cites: {pages}]"),
        "bare": (line(bare, walled, root, False),
                 f"blocking: {CAP_KEY} (-) [owner: implementer]",
                 " [owner: implementer]"),
        "walled": (line(hidden, walled, root, True),
                   f"blocking: {verdicts.walled_key(WALLED_KEY)} (high): "
                   f"{WALL}", ""),
        "gap-citing-no-page": (line(pageless, walled, root, True),
                               f"blocking: {GAP_KEY_2} (high): the two pages "
                               "disagree [owner: architect]",
                               " [owner: architect]"),
        "no-owner": (line(unowned, walled, root, False),
                     f"blocking: {CAP_KEY} (high): spread still raises "
                     "[owner: -]",
                     " [owner: -]"),
    }
    for name, (got, want, _note) in own.items():
        assert got == want, name
    assert "cites:" not in own["gap-citing-no-page"][0]
    assert verify_frame._WALL_LINE == WALL
    long_one = line(_finding(CAP_KEY, title="word " * 400), set(), root, False)
    assert long_one.endswith(" …") and len(long_one.encode("utf-8")) <= 1204
    open_line = getattr(packet_module, "_open_line", None)
    if callable(open_line):
        findings = {"plain": plain, "gap": plain, "bare": bare,
                    "walled": hidden, "gap-citing-no-page": pageless,
                    "no-owner": unowned}
        for name, (got, _want, note) in own.items():
            assert got == open_line("blocking", findings[name], walled,
                                    root) + note, name
        assert verify_frame._WALL_LINE == packet_module.WALL_LINE


def _flat(text: str) -> str:
    return " ".join(text.split())


def test_the_pages_say_what_the_close_prints():
    """ORCH-744 part (2), ruling (T7): workflows/verify.md's section Ends
    says in its own plain words what the release decision's summary and
    packet hold for a loop that did not converge, and records/decision.md
    holds the round's two sentences — the summary's (T7) and ORCH-780 (e)'s
    on a move of the remote read at the next fetch — each read through
    ``design_path``, whitespace flattened (fix-release-decision-ref-r2-C1-3:
    tests/design/MANIFEST.toml lists ``records``, added by the manifest's
    additive rule, wave-5 paths.txt note 30)."""
    from tests.design import design_path

    record = _flat(design_path("records/decision.md").read_text(
        encoding="utf-8"))
    for sentence in (
        "A `release` decision's summary says whether the cycle is verified "
        "at the digest: for a review loop that did not converge it says NOT "
        "verified, with the outcome, the reason and the count of the "
        "findings that block.",
        "Under pull-request delivery a move of the remote branch after the "
        "close is read at the next fetch, which the release's own survey "
        "makes: the decision then reads stale and verify is named.",
    ):
        assert sentence in record, sentence

    page = design_path("workflows/verify.md").read_text(encoding="utf-8")
    ends = _flat(page.split("\n## Ends\n", 1)[1].split("\n## ", 1)[0])
    for sentence in (
        "If the loop did not converge, the decision's summary says that the "
        "cycle is NOT verified at the commit, with the loop's outcome, its "
        "reason and the count of the findings that block.",
        "The packet lists what is open: one line for each blocking finding, "
        "with its key, severity, title and owner; for a specification gap "
        "also the pages it cites, and the sentence that no builder can fix "
        "it.",
        "A walled finding shows its walled key and its severity alone",
        "The choices stay approve and hold: the person can hold, or accept "
        "the risk.",
    ):
        assert sentence in ends, sentence

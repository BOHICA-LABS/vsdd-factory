"""The delivery on a team (plan team-delivery-a 3.1, 3.2, 3.5; ``dl``):
who merged and what landed, the host's queued merge, a merge made outside
the tool, the refusals of T-DELIVERY, and the reader of the closed texts
(``dl:spec_reader``).

The world is ``delivery_pr_fixtures.deliverable_pr``: a project whose story
is admitted, a bare repository as the remote ``up``, the ``gh`` double first
on ``PATH``. The team refusals are exercised through the real
``vsdd.delivery.team``; who merged, through the real ``vsdd.delivery.adopt``
on a full delivery and on a pull request the host merged at another head.
"""

from __future__ import annotations

import json
import shlex
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.unit import delivery_fixtures as fx
from tests.unit import delivery_pr_fixtures as fp
from tests.unit import _repo
from tests.unit.test_delivery_pr_update import _git, _work
from tests.unit.test_hub_deliver_story import _rev
from vsdd.delivery import adopt, branch, checks, deliver, governed, team
from vsdd.state.cycles import closure_update

STORY = fp.STORY


@pytest.fixture()
def world(tmp_path, monkeypatch):
    built = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    return built


def _seed_state_branch(world):
    """The state branch on the fixture's remote, so the delivery's opening
    sync and the claim's steps have something to take (the pair's move)."""
    from tests.unit._fresh_repo import F

    # team use stands only where the state is pushed: the switch row refuses
    # it first while state.push is false (T-SWITCH; ORCH-713)
    _repo.set_keys(world.root, "state", push=True)
    _git(world, "-C", str(Path(world.root) / ".factory"), "push", "up", F)


def _pull(**kw):
    base = SimpleNamespace(number=1, url=fp.pull_link(1), state="merged",
                           head="", merged="", body="", mergeable="yes",
                           branch="story/" + STORY)
    for key, value in kw.items():
        setattr(base, key, value)
    return base


def _delivery(world) -> dict:
    return fx.closure_of(world.root, world.story).get("delivery") or {}


# ---------------------------------------------------------------- dl:own ---


def test_own(world):
    """1.4 row 1 (``dl:own``, ``dl:landed``): the tool's own merge records
    ``merged_by`` — the person from the identity line (the tool merged, so
    the delivery's clone is named), no clone with team use off — and
    ``landed``, the commit on the target's first-parent line."""
    _push_checks_and_merge(world)
    delivery = _delivery(world)
    assert delivery["state"] == "merged"
    assert delivery["merged_by"]["how"] == "gates"
    # the merger is this clone: the identity line is named (WR-team-delivery-a-5)
    assert "@" in delivery["merged_by"]["person"], delivery["merged_by"]
    # team use is off: no clone record is named
    assert delivery["merged_by"]["clone"] == "", delivery["merged_by"]
    assert delivery["landed"] == [delivery["merged_sha"]]
    # the ids are commits of the target's first-parent line
    line = _git(world, "rev-list", "--first-parent", "refs/remotes/up/develop")
    assert delivery["merged_sha"] in line.splitlines()


def test_team_clone_id(world, monkeypatch):
    """1.4 row 1 (``dl:team``): the tool's own merge names the clone record's
    id beside the person when team use is on, and no clone with it off."""
    from vsdd.state import claims
    from vsdd.state.gate_evidence import patch_id as patch_of

    tree = fx.story_tree(world.root, world.story)
    base = fx.base_of(world.root, world.story)
    mark = patch_of(tree, base, world.head)
    monkeypatch.setattr(claims, "clone_id", lambda root: "0123456789abcdef")
    # team off: no clone record is named, the person is
    extra = adopt.by_tool(world.root, world.story, world.cycle, mark, "a" * 40)
    assert extra["merged_by"]["how"] == "gates"
    assert "@" in extra["merged_by"]["person"], extra["merged_by"]
    assert extra["merged_by"]["clone"] == "", extra["merged_by"]
    # team on: the clone record's id beside the person
    _repo.set_keys(world.root, "team", enabled=True)
    extra = adopt.by_tool(world.root, world.story, world.cycle, mark, "a" * 40)
    assert extra["merged_by"]["clone"] == "0123456789abcdef", extra["merged_by"]
    assert extra["landed"] == ["a" * 40]


def _push_checks_and_merge(world):
    _git(world, "push", "-q", "up", f"story/{STORY}")
    control_set_pass(world)
    out = _work(world)
    assert out["state"] == "merged", out
    return out


def control_set_pass(world):
    from tests.doubles.gh import control

    control.set_checks(world.state_dir, {"1": [fp.one_check("pass")]})


# ------------------------------------------------------------- dl:approved ---


def test_approved(world, tmp_path):
    """1.4 row 1, the approved decision (``dl:approved``): an approved
    ``merge.<story>`` for this patch is the ``how`` of ``merged_by``."""
    from vsdd.state.gate_evidence import patch_id as patch_of
    from tests.unit import delivery_governed_fixtures as gf

    _git(world, "push", "-q", "up", f"story/{STORY}")
    control_set_pass(world)
    tree = fx.story_tree(world.root, world.story)
    base = fx.base_of(world.root, world.story)
    mark = patch_of(tree, base, world.head)
    gf.decide_merge(world.root, world.story, digest=mark)
    out = _work(world)
    assert out["state"] == "merged", out
    delivery = _delivery(world)
    assert delivery["merged_by"]["how"] == f"merge.{world.story}"
    assert governed.approved_by(world.root, world.story, world.cycle, mark) \
        == f"merge.{world.story}"


# ---------------------------------------------------------------- dl:team ---


def test_team(world, monkeypatch):
    """1.4 row 1 (``dl:team``): team off, no clone, the delivery runs; team
    on, the claim held here passes the row, and a claim another clone holds
    refuses (M-CLAIM)."""
    _repo.set_keys(world.root, "delivery", mode="pr", ci="required")
    assert team.refusal(None, world.root, world.story, world.run, _config(world)) is None

    _repo.set_keys(world.root, "team", enabled=True)
    _seed_state_branch(world)
    # The opening sync of a delivery takes the free story's claim for this
    # clone (the claims pass of the sync: the clone's record reads
    # `switched`, the delivery is begun here), so with no claim record the
    # row cannot be reached: the refusal is measured with the claim another
    # clone holds. The take is real; the second clone is spelled as
    # dl:refused spells it -- this clone's id is not the holder's.
    from vsdd.state import claims

    taken = _take(world, monkeypatch)
    assert taken["ok"] is True, taken
    monkeypatch.setattr(claims, "clone_id", lambda root: "another-clone")
    answer = team.refusal(None, world.root, world.story, world.run, _config(world))
    assert answer is not None and answer["state"] == "refused"
    assert "not held by this clone" in answer["error"]


def _config(world):
    from vsdd.config import load

    return load(Path(world.root) / ".factory" / "factory.toml")


def test_refused(world, monkeypatch):
    """Row 13 (``dl:refused``): on a team, `local` mode and
    `ci = "none"` refuse with M-MODE's remedy; a claim held elsewhere
    refuses with the holder; a sync that did not end `synced` refuses with
    M-SYNC; unreadable claims and an unreadable configuration are refused
    with their cause (5.1). Each cause first absent."""
    _repo.set_keys(world.root, "team", enabled=True)
    _seed_state_branch(world)
    # make the claim: the real take, team on (the budget is renewed: 5.1)
    from vsdd.state import claims

    taken = _take(world, monkeypatch)
    assert taken["ok"] is True, taken

    # 1. local mode
    _repo.set_keys(world.root, "delivery", mode="local")
    answer = team.refusal(None, world.root, world.story, world.run, _config(world))
    assert answer["state"] == "refused"
    assert "delivery.mode is local" in answer["error"]
    assert "vsdd config set delivery.mode" in answer["error"]
    # 2. ci none
    _repo.set_keys(world.root, "delivery", mode="pr", ci="none")
    answer = team.refusal(None, world.root, world.story, world.run, _config(world))
    assert "delivery.ci" in answer["error"] and '"none"' in answer["error"]
    _repo.set_keys(world.root, "delivery", mode="pr", ci="required")
    # 3. the claim held elsewhere: this clone's id is not the holder's
    monkeypatch.setattr(claims, "clone_id", lambda root: "another-clone")
    answer = team.refusal(None, world.root, world.story, world.run, _config(world))
    assert "not held by this clone" in answer["error"]
    monkeypatch.undo()

    # 3b. the claim file itself does not parse: the real read answers a
    # claim held by nobody and M-CLAIM says there is no clone — no stand-in
    # on `team_on` teaches it (WR-team-delivery-a-12)
    from vsdd.state.claims import claim_path

    claim_file = claim_path(world.root, world.cycle, f"story.{world.story}")
    claim_bytes = claim_file.read_bytes()
    claim_file.write_bytes(b"{ not a claim")
    try:
        answer = team.refusal(None, world.root, world.story, world.run, _config(world))
        assert answer["state"] == "refused", answer
        assert "no clone" in answer["error"], answer
    finally:
        claim_file.write_bytes(claim_bytes)
    answer = team.refusal(None, world.root, world.story, world.run, _config(world))
    assert answer is None, answer

    # 4. the sync did not end synced (M-SYNC)
    from vsdd.state import sync as sync_module

    def failed_sync(root, reason="sync", paths=(), **kw):
        return {"state": "conflicted", "error": "the state branch conflicts"}

    monkeypatch.setattr(sync_module, "sync", failed_sync)
    answer = team.refusal(None, world.root, world.story, world.run, _config(world))
    assert "opening sync ended conflicted" in answer["error"]
    # the answer carries sync.remedy's line in the remedy slot (T2): the
    # stand-in result carries no remote, so the remedy is empty and the
    # frame alone stands
    assert answer["error"].endswith("the state branch conflicts"), answer
    monkeypatch.undo()

    # 5. unreadable claims: the store's corruption is a refusal, never a crash
    from vsdd.state.store import StoreCorrupt

    def unreadable(root):
        raise StoreCorrupt("corrupt", "the claims record does not parse")

    monkeypatch.setattr(claims, "team_on", unreadable)
    answer = team.refusal(None, world.root, world.story, world.run, _config(world))
    assert answer["state"] == "refused", answer
    assert "team use cannot be read" in answer["error"], answer
    assert "does not parse" in answer["error"], answer
    monkeypatch.undo()

    # 6. a configuration that cannot be read at the team's row: refused with
    # its cause, never silently passed (the opening sync is held at synced)
    monkeypatch.setattr(sync_module, "sync",
                        lambda root, reason="sync", paths=(), **kw:
                        {"state": "synced"})
    malformed = SimpleNamespace(data={"delivery": [("mode", "local")]})
    answer = team.refusal(None, world.root, world.story, world.run, malformed)
    assert answer["state"] == "refused", answer
    assert "the configuration cannot be read" in answer["error"], answer
    monkeypatch.undo()


def _take(world, monkeypatch):
    from vsdd.state import claims

    monkeypatch.setattr(claims, "_budget_until", 0.0)
    taken = claims.take(world.root, [(f"story.{world.story}", world.cycle)],
                        run=world.run, workflow="story", subject=world.story)
    return taken


def test_claims_taken_here_pass(world, monkeypatch):
    """With the story's claim taken by this clone, the team row passes and
    the delivery runs (1.4 row 1, team on)."""
    _repo.set_keys(world.root, "team", enabled=True)
    _repo.set_keys(world.root, "delivery", mode="pr", ci="required")
    _seed_state_branch(world)
    taken = _take(world, monkeypatch)
    assert taken["ok"] is True, taken
    answer = team.refusal(None, world.root, world.story, world.run, _config(world))
    assert answer is None, answer


# ------------------------------------------------------------- dl:outside ---


def _host_merge(world, *, extra: bool = False) -> str:
    """The host's merge of the story branch into ``develop``, made in a
    throwaway clone of the bare repository and pushed there, as a host-side
    merge does. ``extra`` lands one more commit on the target first, so the
    merge's diff is more than the story's."""
    clone = world.root.parent / "host-clone"
    _git(world, "clone", "-q", str(world.bare), str(clone))
    _git(world, "-C", str(clone), "config", "user.name", "host")
    _git(world, "-C", str(clone), "config", "user.email", "host@example.com")
    _git(world, "-C", str(clone), "checkout", "-q", "develop")
    if extra:
        # one line more on the story branch: the pull request carries two
        # commits, so the merged diff is more than the verdict covers
        _git(world, "-C", str(clone), "checkout", "-q", f"story/{STORY}")
        marker = Path(clone) / "docs" / "extra.md"
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text("an extra commit on the story branch\n", encoding="utf-8")
        _git(world, "-C", str(clone), "add", "-A")
        _git(world, "-C", str(clone), "commit", "-qm", "an extra commit")
        _git(world, "-C", str(clone), "push", "-q", "origin", f"story/{STORY}")
        _git(world, "-C", str(clone), "checkout", "-q", "develop")
    _git(world, "-C", str(clone), "merge", "--no-ff", "-m",
         f"Merge pull request #{1} from acme/story", f"origin/story/{STORY}")
    _git(world, "-C", str(clone), "push", "-q", "origin", "develop")
    return _git(world, "-C", str(clone), "rev-parse", "HEAD").strip()


def test_outside(world):
    """1.4 row 3 (``dl:outside``, D5): a pull request merged at another head
    with no covered verdict is adopted `unreviewed`: `landed` empty, the
    closure marked, the detail loud, and nobody named as the merger."""
    _git(world, "push", "-q", "up", f"story/{STORY}")
    # one line more on the story branch: the pull request carries the
    # story's change and a teammate's, so the merged diff is more than the
    # verdict covers
    merged = _host_merge(world, extra=True)
    from vsdd.delivery import remote as remote_mod

    remote_mod.fetch(_ctx(world), "up", "develop")
    moved = _remote_side_commit(world)
    pull = _pull(head=moved, merged=merged)
    answer = _adopt(world, pull)
    assert answer["state"] == "merged", answer
    delivery = _delivery(world)
    assert delivery["merged_by"]["how"] == "unreviewed"
    # an adoption was performed by nobody's delivery: the person and the
    # clone stay empty (WR-team-delivery-a-5)
    assert delivery["merged_by"]["person"] == ""
    assert delivery["merged_by"]["clone"] == ""
    assert delivery["landed"] == []
    assert "outside the tool" in answer["detail"]


def _remote_side_commit(world) -> str:
    """A commit built in the bare repository alone: a head neither this
    clone nor the story's review has seen."""
    return _git(world, "-C", str(world.bare), "-c", "user.name=t",
                "-c", "user.email=t@example.com", "commit-tree",
                f"{world.head}^{{tree}}", "-p", world.head).strip()


def test_outside_reviewed_head(world):
    """D5's first door (``dl:outside``, WR-team-delivery-a-6): a pull request
    the host merged at the reviewed head is adopted whatever its patch —
    `outside`, the merge commit in `landed`."""
    _git(world, "push", "-q", "up", f"story/{STORY}")
    merged = _host_merge(world, extra=True)
    from vsdd.delivery import remote as remote_mod

    remote_mod.fetch(_ctx(world), "up", "develop")
    pull = _pull(head=world.head, merged=merged)
    answer = _adopt(world, pull)
    assert answer["state"] == "merged", answer
    delivery = _delivery(world)
    assert delivery["merged_by"]["how"] == "outside", delivery
    assert delivery["landed"] == [merged]


def test_outside_covered_patch(world):
    """D5's other door: a merge whose patch the verdict covers is adopted
    `outside`, with the merge commit in `landed` (F1: the host's merge
    carries the story's patch)."""
    _git(world, "push", "-q", "up", f"story/{STORY}")
    from vsdd.state.gate_evidence import patch_id as patch_of

    tree = fx.story_tree(world.root, world.story)
    base = fx.base_of(world.root, world.story)
    mark = patch_of(tree, base, world.head)
    verdict_record(world, mark, world.head)
    merged = _host_merge(world, extra=False)
    from vsdd.delivery import remote as remote_mod

    remote_mod.fetch(_ctx(world), "up", "develop")
    moved = _remote_side_commit(world)
    pull = _pull(head=moved, merged=merged)
    answer = _adopt(world, pull)
    assert answer["state"] == "merged", answer
    delivery = _delivery(world)
    assert delivery["merged_by"]["how"] == "outside", delivery
    assert delivery["landed"] == [merged]


def test_outside_gone_worktree(world, monkeypatch):
    """D5's other door, unmeasurable (WR-team-delivery-a-16): a covered
    verdict, the pull request merged at another head, and the patch id the
    store cannot measure — ``gate_evidence.patch_id`` runs through the
    store's git, which raises ``StoreRefused`` ('git_failed') instead of
    answering git's error. The adoption answers `unreviewed`, loudly,
    instead of letting the refusal escape ``landed()``."""
    _git(world, "push", "-q", "up", f"story/{STORY}")
    from vsdd.state.gate_evidence import patch_id as patch_of

    tree = fx.story_tree(world.root, world.story)
    base = fx.base_of(world.root, world.story)
    mark = patch_of(tree, base, world.head)
    verdict_record(world, mark, world.head)
    merged = _host_merge(world, extra=False)
    from vsdd.delivery import remote as remote_mod

    remote_mod.fetch(_ctx(world), "up", "develop")
    # the unmeasurable patch: the store's git refuses (StoreRefused,
    # 'git_failed'), it does not answer git's error
    from vsdd.state import gitrun

    real = gitrun.git

    def refusing_git(cwd, *args, **kw):
        if args and args[0] == "diff":
            raise gitrun.GitError("diff exploded", 1, "exploded")
        return real(cwd, *args, **kw)

    monkeypatch.setattr(gitrun, "git", refusing_git)
    # the id's home reads its diff through the runner's byte reader since
    # ORCH-1868 (gates/diffpatch.py::read_patch): the same refusal there
    real_bytes = gitrun.git_bytes

    def refusing_bytes(cwd, *args, **kw):
        if "diff" in args:
            raise gitrun.GitError("diff exploded", 1, "exploded")
        return real_bytes(cwd, *args, **kw)

    monkeypatch.setattr(gitrun, "git_bytes", refusing_bytes)
    moved = _remote_side_commit(world)
    answer = _adopt(world, _pull(head=moved, merged=merged))
    assert answer["state"] == "merged", answer
    delivery = _delivery(world)
    assert delivery["merged_by"]["how"] == "unreviewed", delivery
    assert delivery["landed"] == []
    assert "closed unreviewed" in answer["detail"], answer


def test_queued(world):
    """D5 before the queued state (``dl:queued``, WR-team-delivery-a-7): a
    stored state of `queued` does not adopt by itself — a pull request
    merged at a head the review never saw, whose patch no verdict covers,
    closes `unreviewed` even when the state was `queued`."""
    _git(world, "push", "-q", "up", f"story/{STORY}")
    closure_update(world.root, world.cycle, "story", world.story,
                   lambda record: record.setdefault("delivery", {})
                   .update({"state": checks.QUEUED}))
    merged = _host_merge(world, extra=True)
    from vsdd.delivery import remote as remote_mod

    remote_mod.fetch(_ctx(world), "up", "develop")
    moved = _remote_side_commit(world)
    pull = _pull(head=moved, merged=merged)
    answer = _adopt(world, pull)
    assert answer["state"] == "merged", answer
    delivery = _delivery(world)
    assert delivery["merged_by"]["how"] == "unreviewed", delivery
    assert delivery["landed"] == []


def verdict_record(world, mark, head):
    """A converged verdict of the story, at ``head`` with the patch id."""
    from vsdd.state.cycles import closure_update

    def mutate(recorded):
        recorded["verdict"] = {
            "perimeter": "**", "head": head, "patch_id": mark,
            "passes": 1, "rounds_used": 1, "outcome": "converged",
            "advisory": 0, "dismissed": 0, "waived": 0,
        }

    closure_update(world.root, world.cycle, "story", world.story, mutate)


def _adopt(world, pull):
    ctx = fx.job_context(world.root, world.story, world.run)
    tree = fx.story_tree(world.root, world.story)
    return adopt.landed(ctx, world.root, world.story, world.run, world.cycle,
                        "develop", tree, world.head, pull)


# ---------------------------------------------------------- dl:path_table ---


def test_path_table(world):
    """3.1 by key, type and exit on the table's paths: queued, conflict,
    refused and merged driven through the real delivery (``fp.work``), each
    answer against ``delivery-data``; the exit rule of `ok` checked through
    the plugin's own launcher for one ok path and one refused path."""
    from vsdd.schema import validate
    from vsdd.state.store import _registry, schema_of

    schema = schema_of("delivery-data")

    def shape(result, **kw):
        whole = {**deliver.EMPTY, **result}
        problems = validate(whole, schema, _registry())
        assert not problems, "; ".join(str(one) for one in problems)
        return whole

    def driven(result, ok: bool):
        whole = shape(result, ok=ok)
        assert whole["ok"] is ok, whole
        return whole

    # the refused path through the real delivery: on a team with `local`
    # mode, M-MODE refuses, ok false, and the launcher exits 1 — read while
    # the story still waits, before any row that answers ok
    _repo.set_keys(world.root, "team", enabled=True)
    _seed_state_branch(world)
    _repo.set_keys(world.root, "delivery", mode="local")
    out = driven(fp.work(world.root, run=_open_run(world)), False)
    assert out["state"] == "refused", out
    # the flush of the local configuration rides the state branch, so the
    # delivery's own sync refuses the switch first (T-SWITCH); either row
    # names the delivery.mode key and its remedy
    assert "delivery.mode" in out["error"], out
    assert _deliver_through_launcher(world) == 1
    _repo.set_keys(world.root, "delivery", mode="pr")
    _repo.set_keys(world.root, "team", enabled=False)

    # a teammate's commit arrives on the shared branch while this clone's
    # branch moved too: the delivery's push is judged by a fetch, the
    # bring-in merges, and the answer is conflict, ok true
    _git(world, "push", "-q", "up", f"story/{STORY}")
    closure_update(world.root, world.cycle, "story", world.story,
                   lambda record: record.setdefault("delivery", {})
                   .update({"pushed": world.head}))
    _git(world, "-C", str(fx.story_tree(world.root, world.story)), "commit",
         "--allow-empty", "-qm", "ours")
    teammate = _git(world, "-C", str(world.bare), "-c", "user.name=t",
                    "-c", "user.email=t@t", "commit-tree",
                    f"{world.head}^{{tree}}", "-p", world.head).strip()
    _git(world, "-C", str(world.bare), "update-ref", f"refs/heads/story/{STORY}",
         teammate)
    control_set_pass(world)
    out = driven(fp.work(world.root, run=_open_run(world)), True)
    assert out["state"] == "conflict", out

    # the queued path through the real delivery: the host accepted the merge
    # and has not made it (the double fails the host's own merge)
    from tests.doubles.gh import control

    control.fail(world.state_dir, ["pr", "merge", "--match-head-commit"], 0, "")
    out = driven(fp.work(world.root, run=_open_run(world)), True)
    assert out["state"] == "queued", out
    control.clear_fails(world.state_dir)

    # the ok exit through the launcher: the story runs again and adopts the
    # host's merge, `merged`, exit 0
    control_set_pass(world)
    assert _deliver_through_launcher(world) == 0
    assert _delivery(world)["state"] == "merged", _delivery(world)

    # the shapes of the remaining answers, against the schema
    queued = shape(checks.queued(fp.pull_link(1), "abc"))
    assert queued["ok"] is True and queued["state"] == "queued"
    arrival = branch.Arrival("brought_in", [("a" * 40, "T <t@example.com>")],
                             "brought in by a fast-forward: " + branch.NEVER_REVERT,
                             "b" * 40)
    conflicted = shape({"ok": True, "state": checks.CONFLICT,
                        "detail": arrival.detail, "reviewed_sha": "abc",
                        "changed_files": ["src/x.py"]})
    assert conflicted["state"] == "conflict"
    refused = shape(checks.refused("no"))
    assert refused["ok"] is False
    refused_block = shape(checks.refused(
        "story/S-9.01: diverged: nothing. Nothing was merged or pushed. run, "
        "then run the story again"))
    assert refused_block["state"] == "refused"
    # the empty shape itself validates
    shape({})
    # and the team refusals ride in it
    shaped = shape(team.refusal(_FakeCtx(), world.root, world.story, world.run,
                                _config(world)) or {"ok": True, "state": "merged"})
    assert "state" in shaped


def _open_run(world) -> str:
    """A fresh, properly opened run id of the story workflow (the record the
    delivery's run check reads), for one in-process or launcher call."""
    from tests.unit.delivery_fixtures import story_ready as _sr
    from vsdd.state.runs import run_open

    opened = run_open(world.root, workflow="story", cycle=world.cycle,
                      session=_sr.SESSION, subject=world.story,
                      stories=[world.story])
    return opened["id"]


def _deliver_through_launcher(world) -> int:
    """One `vsdd story deliver` through the plugin's own launcher, with a
    fresh caller marker and a fresh run id; the exit alone."""
    import os

    from tests.unit import story_ready
    from tests.unit._fresh_repo import LAUNCHER

    from tests.unit import story_ready as sr

    sr.run_vsdd(world.root, "lock", "release",
                environ={"HOME": str(Path(world.root).parent),
                         "VSDD_CALLER": story_ready.write_caller(world.root)})
    key = story_ready.write_caller(world.root)
    done = subprocess.run(
        [str(LAUNCHER), "-C", str(world.root), "story", "deliver",
         "--story", world.story, "--run", _open_run(world)],
        capture_output=True, text=True, timeout=300,
        env={**os.environ, "HOME": str(Path(world.root).parent),
             "VSDD_CALLER": key, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    if done.returncode not in (0, 1):
        raise AssertionError((done.returncode, done.stdout, done.stderr))
    return done.returncode


class _FakeCtx:
    log = None
    args = {}


# --------------------------------------------------------------- dl:landed ---


def test_landed(world):
    """3.2 (``dl:landed``): ``delivery.landed`` holds the commit ids the
    delivery put on the target's first-parent line — the host's merge
    commit — and nothing else."""
    _push_checks_and_merge(world)
    delivery = _delivery(world)
    assert delivery["landed"] == [delivery["merged_sha"]]
    line = _git(world, "rev-list", "--first-parent", "refs/remotes/up/develop")
    assert delivery["merged_sha"] in line.splitlines()


# -------------------------------------------------------------- dl:arrived ---


def test_arrived(world):
    """1.4 row 4 (``dl:arrived``): a push that reported failure while the
    remote took a teammate's commit is met at the delivery's push: the
    arrival is brought in under its id, on the branch, and the delivery
    answers conflict."""
    _git(world, "push", "-q", "up", f"story/{STORY}")
    closure_update(world.root, world.cycle, "story", world.story,
                   lambda record: record.setdefault("delivery", {})
                   .update({"pushed": world.head}))
    tree = fx.story_tree(world.root, world.story)
    _git(world, "-C", str(tree), "commit", "--allow-empty", "-qm", "ours")
    theirs = _git(world, "-C", str(world.bare), "-c", "user.name=t",
                  "-c", "user.email=t@t", "commit-tree",
                  f"{world.head}^{{tree}}", "-p", world.head).strip()
    _git(world, "-C", str(world.bare), "update-ref", f"refs/heads/story/{STORY}",
         theirs)
    control_set_pass(world)
    out = fp.work(world.root, run=world.run)
    assert out["state"] == "conflict", out
    # the hand commit is recorded under its id and stays on the branch
    ids = [one["commit"] for one in _delivery(world).get("hand_commits", [])]
    assert theirs in ids, _delivery(world)
    line = _git(world, "-C", str(tree), "rev-list", "--topo-order", "HEAD")
    assert theirs in line.splitlines(), line


# ----------------------------------------------------- the queued run's wake ---


def test_queued_leaves_no_decision(world):
    """3.6 (the other half of ``tw:queued``, the promise to proof-drivers):
    after a delivery that answers `queued`, ``vsdd status --json`` holds no
    open decision of the story and a ``next`` of kind ``workflow``."""
    from tests.doubles.gh import control
    from tests.unit import story_ready

    control_set_pass(world)
    control.fail(world.state_dir, ["pr", "merge", "--match-head-commit"], 0, "")
    out = fp.work(world.root, run=world.run)
    assert out["state"] == "queued", out
    key = story_ready.write_caller(world.root)
    # the in-process run holds the run's lock; a person releases it as the
    # refusal's remedy says, then reads the status
    story_ready.run_vsdd(world.root, "lock", "release",
                         environ={"HOME": str(Path(world.root).parent),
                                  "VSDD_CALLER": key})
    code, text, err = story_ready.run_vsdd(
        world.root, "status", "--json",
        environ={"HOME": str(Path(world.root).parent), "VSDD_CALLER": key})
    assert code == 0, err
    report = json.loads(text)
    assert report["next"]["kind"] == "workflow", report["next"]
    opens = [one for one in report.get("decisions", []) if world.story in one["id"]]
    assert not opens, opens


# -------------------------------------------------------------- dl:first_push


def test_first_push(world, monkeypatch):
    """1.4 row 6 (``dl:first_push``, 44): a first push with its answer and
    its fetch lost goes through the real push row, records nothing
    meanwhile, and is judged at the next push."""
    _git(world, "push", "-q", "up", f"story/{STORY}")
    from vsdd.delivery import pr, remote

    def lost(ctx, remote_name, one, **kw):
        raise remote.RemoteError("the fetch of story/x from up failed: net down")

    def hook_refused(ctx, tree, remote_name, branch, head, *, pushed="", lease="",
                     home=None):
        return remote.UNKNOWN, "a hook refused the push"

    # the real push path: the first push reports failure and the fetch that
    # judges it is lost as well (44) — refused P13c, nothing recorded
    monkeypatch.setattr(remote, "fetch", lost)
    monkeypatch.setattr(remote, "push", hook_refused)
    spec = {"head": world.head, "target": "develop", "cycle": world.cycle}
    out = pr._pushed(_ctx(world), world.root, world.story, world.run, spec,
                     "up", f"story/{STORY}", Path(world.tree))
    assert out["state"] == "refused", out
    assert "unknown" in out["error"], out
    # strictly nothing is recorded between the pushes
    assert _delivery(world).get("pushed", "") == "", _delivery(world)
    assert _delivery(world).get("hand_commits", []) == []
    monkeypatch.undo()
    # the next push measures at its own push: the belief row confirms and
    # the pushed head is recorded then
    got = branch.unmoved(_ctx(world), world.root, world.story, world.run,
                         f"story/{STORY}", "up", world.head, "",
                         cycle=world.cycle, target="develop")
    assert got == (remote.ACCEPTED, world.head), got
    assert _delivery(world)["pushed"] == world.head
    # the next push measures: the remote is fetched and the belief confirmed
    got = branch.unmoved(_ctx(world), world.root, world.story, world.run,
                         f"story/{STORY}", "up", world.head, "",
                         cycle=world.cycle, target="develop")
    assert got == (remote.ACCEPTED, world.head), got
    assert _delivery(world)["pushed"] == world.head


def _ctx(world):
    return fx.job_context(world.root, world.story, world.run)


# ------------------------------------------------------------------ dl:hub ---


def test_hub(world):
    """3.5 (``dl:hub``, WR-team-delivery-a-1): ``BR`` takes ``home`` — the
    git calls read through the member's checkout while the story worktree
    stands under the hub's ``.worktrees`` (fact F1), as a linked worktree of
    the member's repository. The member's own checkout keeps its HEAD, its
    branch and its index."""
    _git(world, "push", "-q", "up", f"story/{STORY}")
    # the project's own story worktree stands aside: the hub's .worktrees
    # gains the member's story worktree in its place
    _git(world, "-C", str(world.root), "worktree", "remove", "--force",
         str(world.tree))
    _git(world, "-C", str(world.root), "worktree", "prune")
    # the member's checkout, and the story worktree under the hub's root
    member = world.root.parent / "member"
    _git(world, "clone", "-o", "up", str(world.bare), str(member))
    tree = world.root / ".worktrees" / world.story
    _git(world, "-C", str(member), "worktree", "add", str(tree),
         f"story/{STORY}")
    base = world.head
    # the member's own checkout is on the clone's default branch, not on the
    # story branch: whatever a bring-in did there was hidden by the old
    # arrangement, which checked the member out on the story branch
    before_head = _git(world, "-C", str(member), "rev-parse", "HEAD").strip()
    before_symbolic = _git(world, "-C", str(member), "symbolic-ref", "HEAD").strip()
    before_status = _git(world, "-C", str(member), "status", "--porcelain")
    # the teammate's change lands on the shared branch through another
    # clone, and carries a file change: the worktree's files must move with
    # its head, or the worktree stands against a head it never measured
    mate = world.root.parent / "mate"
    _git(world, "clone", "-q", str(world.bare), str(mate))
    _git(world, "-C", str(mate), "checkout", "-q", f"story/{STORY}")
    (Path(mate) / "teammate.txt").write_text("the teammate's change\n",
                                             encoding="utf-8")
    _git(world, "-C", str(mate), "add", "teammate.txt")
    _git(world, "-C", str(mate), "-c", "user.name=t", "-c", "user.email=t@t",
         "commit", "-qm", "a teammate's change")
    _git(world, "-C", str(mate), "push", "-q", "origin", f"story/{STORY}")
    teammate = _git(world, "-C", str(mate), "rev-parse", "HEAD").strip()
    closure_update(world.root, world.cycle, "story", world.story,
                   lambda record: record.setdefault("delivery", {})
                   .update({"pushed": base}))
    _git(world, "-C", str(member), "fetch", "-q", "up")
    arrival = branch.bring_in(world.root, world.cycle, world.story, remote="up",
                              fetched=teammate, target="develop", home=member)
    assert arrival.state == "brought_in", arrival.detail
    # the story worktree moved, through the member's own branch
    got = _git(world, "-C", str(member), "rev-parse",
               f"refs/heads/story/{STORY}").strip()
    assert got == teammate, got
    tree_head = _git(world, "-C", str(tree), "rev-parse", "HEAD").strip()
    assert tree_head == teammate, tree_head
    # and the worktree moved with its files: clean, and holding the
    # teammate's change (a break that looks the worktree up under home
    # takes the no-worktree row and leaves the files behind)
    status = _git(world, "-C", str(tree), "status", "--porcelain")
    assert status == "", status
    assert (Path(tree) / "teammate.txt").read_text(encoding="utf-8") \
        == "the teammate's change\n"
    # the member's own checkout is exactly as it was
    assert _git(world, "-C", str(member), "rev-parse", "HEAD").strip() == before_head
    assert _git(world, "-C", str(member), "symbolic-ref", "HEAD").strip() \
        == before_symbolic
    assert _git(world, "-C", str(member), "status", "--porcelain") == before_status
    ids = [one["commit"] for one in _delivery(world).get("hand_commits", [])]
    assert teammate in ids


def _ref_in(repo, ref: str) -> str:
    done = subprocess.run(["git", "-C", str(repo), "rev-parse", "--verify", "-q", ref],
                          capture_output=True, text=True)
    return done.stdout.strip() if done.returncode == 0 else ""


def _mate_commit(world, mate, branch_name: str, name: str) -> str:
    """A teammate's commit with a file change, pushed from another clone."""
    (Path(mate) / name).write_text(f"the teammate's {name}\n", encoding="utf-8")
    _git(world, "-C", str(mate), "add", name)
    _git(world, "-C", str(mate), "-c", "user.name=t", "-c", "user.email=t@t",
         "commit", "-qm", f"a teammate's {name}")
    _git(world, "-C", str(mate), "push", "-q", "origin", branch_name)
    return _git(world, "-C", str(mate), "rev-parse", "HEAD").strip()


def test_hub_branch_named_by_the_story_site(world):
    """3.5 (``dl:hub``, WR-team-delivery-a-1 part b): the story branch is
    named by the configuration the story's site runs under
    (:func:`vsdd.state.hub.unit_site`), never by ``home``'s own
    ``factory.toml``. The site sets ``[branches].story = "feature/{id}"``;
    ``home``, the member's checkout, holds no ``.factory/factory.toml``. The
    bring-in answers ``brought_in`` on ``feature/<id>`` through the story
    worktree, and again by the branch's ref alone once the worktree is gone;
    no ``story/<id>`` is made in the member."""
    feature = f"feature/{STORY}"
    _repo.set_keys(world.root, "branches", story="feature/{id}")
    base = world.head
    # the story branch on the remote under the site's name
    _git(world, "push", "-q", "up", f"refs/heads/story/{STORY}:refs/heads/{feature}")
    _git(world, "-C", str(world.root), "worktree", "remove", "--force",
         str(world.tree))
    _git(world, "-C", str(world.root), "worktree", "prune")
    # the member's checkout, with no configuration of its own, and the story
    # worktree under the hub's root on the member's feature/<id>
    member = world.root.parent / "member"
    _git(world, "clone", "-q", "-o", "up", str(world.bare), str(member))
    assert not (member / ".factory" / "factory.toml").exists()
    tree = world.root / ".worktrees" / world.story
    _git(world, "-C", str(member), "worktree", "add", "-q", str(tree), feature)
    mate = world.root.parent / "mate"
    _git(world, "clone", "-q", str(world.bare), str(mate))
    _git(world, "-C", str(mate), "checkout", "-q", feature)
    teammate = _mate_commit(world, mate, feature, "first.txt")
    closure_update(world.root, world.cycle, "story", world.story,
                   lambda record: record.setdefault("delivery", {})
                   .update({"pushed": base}))
    _git(world, "-C", str(member), "fetch", "-q", "up")
    arrival = branch.bring_in(world.root, world.cycle, world.story, remote="up",
                              fetched=teammate, target="develop", home=member)
    assert arrival.state == "brought_in", arrival.detail
    assert f"brought in on {feature} " in arrival.detail, arrival.detail
    assert _ref_in(member, f"refs/heads/{feature}") == teammate
    assert _git(world, "-C", str(tree), "rev-parse", "HEAD").strip() == teammate
    assert _ref_in(member, f"refs/heads/story/{STORY}") == ""
    # the story worktree gone: row 7 moves feature/<id> by its ref alone
    _git(world, "-C", str(member), "worktree", "remove", "--force", str(tree))
    _git(world, "-C", str(member), "worktree", "prune")
    second = _mate_commit(world, mate, feature, "second.txt")
    _git(world, "-C", str(member), "fetch", "-q", "up")
    arrival = branch.bring_in(world.root, world.cycle, world.story, remote="up",
                              fetched=second, target="develop", home=member)
    assert arrival.state == "brought_in", arrival.detail
    assert f"brought in on {feature} " in arrival.detail, arrival.detail
    assert _ref_in(member, f"refs/heads/{feature}") == second
    assert _ref_in(member, f"refs/heads/story/{STORY}") == ""
    ids = [one["commit"] for one in _delivery(world).get("hand_commits", [])]
    assert ids[-2:] == [teammate, second], ids


# ------------------------------------------------------- dl:hub, the pr rows ---


#: The story the hub legs admit at the api member (the join's probe).
HUB_STORY = "S-5.01"


def _ref_of(git_at, ref: str) -> str:
    """The ref's id, ``""`` when it does not resolve."""
    done = subprocess.run(["git", "-C", str(git_at), "rev-parse", "--verify", "-q", ref],
                          capture_output=True, text=True)
    return done.stdout.strip() if done.returncode == 0 else ""


def _pr_hub(tmp_path, monkeypatch, *, pushed=True):
    """The hub's api member delivering by ``pr`` (dl:hub, ORCH-533 part 2):
    a really admitted story of the member, the member's remote ``up`` on a
    bare repository with the target and the story branch pushed, the ``gh``
    double seeded for the bare, and the gates' records in place. Answers the
    pieces the legs read. With ``pushed``, the story's head is already on
    the record, so the push table reads the ``none`` row."""
    import os

    from tests.doubles.gh import control
    from tests.unit.hub_run_project import _git as hub_git, release_hub
    from tests.unit.test_hub_deliver_story import (_admitted, _evidenced,
                                                   _member_view_override,
                                                   _work_ns)

    hub, cycle = release_hub(tmp_path)
    # the member's view delivers by pr — written before the admission, whose
    # configuration rewrites the tables whole
    _member_view_override(hub, "api", "delivery",
                          'delivery = { mode = "pr", ci = "none" }')
    spec, run_id = _admitted(hub, tmp_path, story=HUB_STORY, member="api")
    from vsdd.state.hub import site

    member = site(hub, "api")
    # the member's own remote: a bare repository addressed through
    # url.<bare>.insteadOf (the delivery-pr fixture's form), the target and
    # story branches pushed
    bare = tmp_path / "api-remote.git"
    address = "https://github.com/acme/api.git"
    hub_git(hub, "init", "--bare", "-b", spec["target"], str(bare))
    hub_git(member.git, "config", f"url.{bare}.insteadOf", address)
    hub_git(member.git, "remote", "add", "up", address)
    hub_git(member.git, "push", "-u", "up", spec["target"])
    hub_git(member.git, "push", "up", spec["branch"])
    # the gh double first on PATH, seeded for the bare under its own name
    state_dir = tmp_path / "gh-double"
    control.seed(state_dir, bare, name="acme/api")
    monkeypatch.setenv("PATH",
                       f"{Path(__file__).resolve().parents[1] / 'doubles' / 'gh'}"
                       f"{os.pathsep}{os.environ.get('PATH', '')}")
    monkeypatch.setenv("GH_DOUBLE_STATE", str(state_dir))
    if pushed:
        closure_update(hub, cycle, "story", HUB_STORY,
                       lambda record: record.setdefault("delivery", {})
                       .update({"pushed": spec["head"]}))
    _evidenced(hub, spec)
    _work_ns(monkeypatch, hub)
    return hub, cycle, spec, run_id, member, bare, state_dir


def test_hub_pr_push_on_record_answers_merged(tmp_path, monkeypatch):
    """dl:hub (ORCH-533 part 2): a member's pr delivery whose ``pushed`` is
    already on the record takes the push table's ``none`` row, measured at
    the member's remote — the wrapper reads the member's checkout's git, the
    converted home (ORCH-533: with the raw site the row dies in ``Path``) —
    and the tool's own merge answers ``merged``, its cleanup deleting the
    member's story branch, never the hub's branch of the same name."""
    hub, cycle, spec, run_id, member, _bare, _state = _pr_hub(tmp_path, monkeypatch)
    del cycle
    # the hub's own repository holds a branch of the same name: whatever the
    # merged answer's cleanup deletes, it deletes in the member's repository
    _rev(hub, "branch", spec["branch"], _rev(hub, "rev-parse", "HEAD"))
    from tests.unit import delivery_fixtures as fx

    out = deliver.work(fx.job_context(hub, HUB_STORY, run_id))
    assert out["ok"] is True, out
    assert out["state"] == "merged", out
    # the member's story branch is gone (it stood at the delivered head);
    # the hub's own branch of the same name stands, and the worktree too
    assert _ref_of(member.git, f"refs/heads/{spec['branch']}") == ""
    assert _ref_of(hub, f"refs/heads/{spec['branch']}") != ""
    assert not Path(spec["worktree"]).exists()


def test_hub_pr_teammate_commit_brought_in(tmp_path, monkeypatch):
    """dl:hub (ORCH-533 part 2): a teammate's commit pushed to the member's
    remote story branch is brought in while the delivery runs — the ``none``
    row's measure at the member's remote, ``conflict`` the answer, the id in
    ``delivery.hand_commits``, and the member's story branch and worktree
    moved onto the teammate's commit."""
    hub, cycle, spec, run_id, member, bare, _state = _pr_hub(tmp_path, monkeypatch)
    del cycle
    mate = tmp_path / "mate"
    _rev(tmp_path, "clone", "-q", str(bare), str(mate))
    _rev(mate, "checkout", "-q", spec["branch"])
    (Path(mate) / "teammate.txt").write_text("the teammate's change\n",
                                             encoding="utf-8")
    _rev(mate, "add", "teammate.txt")
    _rev(mate, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm",
         "a teammate's change")
    _rev(mate, "push", "-q", "origin", spec["branch"])
    teammate = _rev(mate, "rev-parse", "HEAD")
    from tests.unit import delivery_fixtures as fx

    out = deliver.work(fx.job_context(hub, HUB_STORY, run_id))
    assert out["ok"] is True, out
    assert out["state"] == "conflict", out
    assert "brought in" in out["detail"], out
    delivery = fx.closure_of(hub, HUB_STORY).get("delivery") or {}
    ids = [one["commit"] for one in delivery.get("hand_commits", [])]
    assert teammate in ids, delivery
    # the member's own story branch moved, read in the member's repository
    assert _ref_of(member.git, f"refs/heads/{spec['branch']}") == teammate
    assert (Path(spec["worktree"]) / "teammate.txt").read_text(
        encoding="utf-8") == "the teammate's change\n"


def test_hub_pr_arrived_at_the_member(tmp_path, monkeypatch):
    """dl:hub (ORCH-533 part 2): the push table's ``arrived`` row (P13b) at
    a hub — a push whose answer was lost while the remote moved — brings the
    teammate's commits in from the member's remote and answers ``conflict``
    (A2). The row's table reads the git of the member's checkout, the
    converted home (ORCH-533: with the raw site the row dies in ``Path``)."""
    hub, cycle, spec, run_id, member, bare, _state = _pr_hub(tmp_path, monkeypatch,
                                                             pushed=False)
    del cycle
    mate = tmp_path / "mate"
    _rev(tmp_path, "clone", "-q", str(bare), str(mate))
    _rev(mate, "checkout", "-q", spec["branch"])
    (Path(mate) / "arrived.txt").write_text("the teammate's change\n",
                                            encoding="utf-8")
    _rev(mate, "add", "arrived.txt")
    _rev(mate, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm",
         "a teammate's change")
    _rev(mate, "push", "-q", "origin", spec["branch"])
    teammate = _rev(mate, "rev-parse", "HEAD")
    from vsdd.delivery import remote

    def lost(ctx, tree, remote_name, branch, head, *, pushed="", lease="",
             home=None):
        return remote.ARRIVED, "the push's answer was lost: the remote moved"

    monkeypatch.setattr(remote, "push", lost)
    from tests.unit import delivery_fixtures as fx

    out = deliver.work(fx.job_context(hub, HUB_STORY, run_id))
    assert out["ok"] is True, out
    assert out["state"] == "conflict", out
    assert "brought in" in out["detail"], out
    delivery = fx.closure_of(hub, HUB_STORY).get("delivery") or {}
    ids = [one["commit"] for one in delivery.get("hand_commits", [])]
    assert teammate in ids, delivery
    assert _ref_of(member.git, f"refs/heads/{spec['branch']}") == teammate


def test_hub_pr_merged_elsewhere_adopted(tmp_path, monkeypatch):
    """dl:hub (ORCH-533 part 2): a pull request merged elsewhere is adopted
    at the member (A4) — the merged answer carries the host's merge in
    ``landed``, the adoption's cleanup deletes the member's story branch,
    and the hub's branch of the same name stands."""
    import os

    hub, cycle, spec, run_id, member, bare, state_dir = _pr_hub(tmp_path, monkeypatch)
    del cycle
    # the hub's own repository holds a branch of the same name: whatever the
    # adoption's cleanup deletes, it deletes in the member's repository
    _rev(hub, "branch", spec["branch"], _rev(hub, "rev-parse", "HEAD"))
    # the pull request, opened through the double and merged on the host's
    # side: the merge commit stands on the bare's target branch before the
    # delivery runs
    body = tmp_path / "pr-body.md"
    body.write_text("the host's own pull request\n", encoding="utf-8")
    env = dict(os.environ)
    env["PATH"] = (str(Path(__file__).resolve().parents[1] / "doubles" / "gh")
                   + os.pathsep + env.get("PATH", ""))
    env["GH_DOUBLE_STATE"] = str(state_dir)
    done = subprocess.run(
        ["gh", "pr", "create", "--head", spec["branch"], "--base", spec["target"],
         "--title", f"{HUB_STORY}: elsewhere", "--body-file", str(body)],
        capture_output=True, text=True, env=env, cwd=str(tmp_path))
    assert done.returncode == 0, (done.stdout, done.stderr)
    host_clone = tmp_path / "host-merge"
    _rev(tmp_path, "clone", "-q", str(bare), str(host_clone))
    _rev(host_clone, "config", "user.name", "host")
    _rev(host_clone, "config", "user.email", "host@example.test")
    _rev(host_clone, "checkout", "-q", spec["target"])
    _rev(host_clone, "merge", "--no-ff", "-m",
         f"Merge pull request #1 from acme/{spec['branch']}",
         f"origin/{spec['branch']}")
    _rev(host_clone, "push", "-q", "origin", spec["target"])
    merged = _rev(host_clone, "rev-parse", "HEAD")
    from tests.doubles.gh import control

    control.force(state_dir, number=1, state="MERGED", merged=merged)
    from tests.unit import delivery_fixtures as fx

    out = deliver.work(fx.job_context(hub, HUB_STORY, run_id))
    assert out["ok"] is True, out
    assert out["state"] == "merged", out
    assert out["merged_sha"] == merged, out
    delivery = fx.closure_of(hub, HUB_STORY).get("delivery") or {}
    assert delivery.get("landed") == [merged], delivery
    assert delivery.get("merged_by", {}).get("how") == "outside", delivery
    # the member's story branch is deleted; the hub's same-named branch stands
    assert _ref_of(member.git, f"refs/heads/{spec['branch']}") == ""
    assert _ref_of(hub, f"refs/heads/{spec['branch']}") != ""


# ---------------------------------------------------------- dl:spec_reader ---


def test_spec_reader(monkeypatch, tmp_path):
    """T-DELIVERY's sentences, read back (5.4): the messages carry their
    remedies, and the adoption decision a reader takes from the sentences
    alone is :func:`vsdd.delivery.adopt._how` over generated cases."""
    # M-MODE names both keys and the remedy runs as typed
    mode = checks.team_mode_refused("mode", "local")
    assert "In your own terminal: vsdd config set delivery.mode" in mode["error"]
    ci = checks.team_mode_refused("ci", '"none"')
    assert "vsdd config set delivery.ci" in ci["error"]
    # M-CLAIM names the holder or says there is no clone
    claimed = checks.claim_refusal("S-1", {"name": "A", "email": "a@x", "label": "l"})
    assert "not held by this clone" in claimed["error"] and "A <a@x>" in claimed["error"]
    empty = checks.claim_refusal("S-1", {})
    assert "no clone" in empty["error"]
    # M-LANDED names the url, the sha, the target and the remote
    landed = checks.merged_not_landed_refusal("https://x/9", "a" * 40, "develop", "up")
    assert "https://x/9" in landed["error"] and "develop" in landed["error"] and "up" in landed["error"]
    # M-BLOCKED names each cause's remedy, and nothing was merged or pushed
    for cause, fragment in (("diverged", "git -C .worktrees/"),
                            ("replaced", "--force-with-lease"),
                            ("unmeasured", "--unshallow"),
                            ("unheld", "git push")):
        remedy = checks.bringin_remedy(cause, "S-1", "up", "story/S-1", "b" * 40,
                                       "c" * 40)
        assert fragment in remedy, (cause, remedy)
        blocked = checks.bringin_blocked_refusal("story/S-1", cause, [("a" * 40, "T")],
                                                 remedy)
        assert blocked["state"] == "refused"
        assert "Nothing was merged or pushed" in blocked["error"]
    # the queued answer says the story runs again
    queued = checks.queued("https://x/9", "a" * 40)
    assert queued["ok"] is True and queued["state"] == "queued"
    assert "run the story again" in queued["detail"]

    # the decision a reader of T-DELIVERY's sentences takes, over generated
    # cases: adopted when the head is the reviewed head or the patch id of
    # the host's merge is the covered one; `host` when the stored state was
    # queued, `outside` when not; else `unreviewed`. The landed patch and
    # the covered mark are generated independently — equal, different,
    # none — never one stubbed constant read twice (WR-team-delivery-a-6).
    def reader(delivery_state, pulled, reviewed, mark, merged_mark):
        how = "host" if delivery_state == "queued" else "outside"
        if reviewed and pulled and pulled == reviewed:
            return how, ""
        if mark and mark == merged_mark:
            return how, ""
        return "unreviewed", "detail"

    from vsdd.state import verdicts as verdicts_mod
    import vsdd.state.cycles as cycles_mod

    holder = {"state": "", "mark": ""}
    monkeypatch.setattr(verdicts_mod, "covering",
                        lambda root, story, head: {"patch_id": holder["mark"]}
                        if holder["mark"] else None)
    monkeypatch.setattr(cycles_mod, "closure_find",
                        lambda root, workflow, subject: {"delivery": {"state": holder["state"]}})
    import vsdd.state.gate_evidence as gate_evidence_mod

    monkeypatch.setattr(gate_evidence_mod, "patch_id",
                        lambda tree, one, two: LANDED_PATCH)

    for state in ("queued", "merged", ""):
        holder["state"] = state
        for reviewed in ("p" * 40, "r" * 40):
            for pulled in ("p" * 40, "q" * 40):
                for mark in ("", LANDED_PATCH, "9" * 40):
                    holder["mark"] = mark
                    want = reader(state, pulled, reviewed, mark, LANDED_PATCH)
                    pull = _pull(head=pulled, merged=MERGED)
                    got = adopt._how(tmp_path, "S-1", "c-1", MERGED, tmp_path,
                                     reviewed, pull)
                    assert got[0] == want[0], (state, reviewed[:8], pulled[:8],
                                               mark, got, want)
                    assert (got[1] != "") == (want[0] == "unreviewed"), got


MERGED = "m" * 40
LANDED_PATCH = "l" * 40


# ------------------------------------------------------------- dl:remedies ---


def test_remedies(world):
    """3.7 (``dl:remedies``): the remedies M-MODE and M-CLAIM name run as the
    refused caller would type them, through ``bin/vsdd`` on a pty (the
    person's terminal), and the delivery's configuration takes them."""
    remedy = checks.team_mode_refused("mode", "local")["error"]
    assert "vsdd config set delivery.mode <pr, or required>" in remedy
    ci = checks.team_mode_refused("ci", '"none"')["error"]
    assert "vsdd config set delivery.ci" in ci
    claim = checks.claim_refusal(world.story, {})["error"]
    assert claim.endswith("vsdd status")
    # the refused caller runs each: through the plugin's own launcher, with
    # a caller marker in the environment (the wave's rule), on a pty
    from tests.unit._team_claims import person

    def run(*words):
        code, out = person(world.root, *words)
        assert code == 0, out
        return out

    run("config", "set", "delivery.mode", "pr")
    text = (Path(world.root) / ".factory" / "factory.toml").read_text(encoding="utf-8")
    assert "mode = \"pr\"" in text or "mode='pr'" in text or "= \"pr\"" in text, text
    run("config", "set", "delivery.ci", "required")
    text = (Path(world.root) / ".factory" / "factory.toml").read_text(encoding="utf-8")
    assert "required" in text, text
    run("status")

    # a real sync refusal (M-SYNC, WR-team-delivery-a-8): the state branch is
    # missing on the remote. The refusal carries sync.remedy's line, and the
    # remedy runs as the refused caller would type it, repairing the refusal
    _repo.set_keys(world.root, "team", enabled=True)
    _seed_state_branch(world)
    from vsdd.state import sync as sync_module

    result = sync_module.sync(world.root, "deliver", run=world.run)
    _git(world, "-C", str(world.bare), "update-ref", "-d",
         "refs/heads/factory-artifacts")
    result = sync_module.sync(world.root, "deliver", run=world.run)
    assert result["state"] == "missing", result
    remedy_line = sync_module.remedy(result)
    assert remedy_line.startswith("git -C .factory"), remedy_line
    answer = team.refusal(None, world.root, world.story, world.run, _config(world))
    assert answer["state"] == "refused", answer
    assert "the delivery's opening sync ended missing" in answer["error"], answer
    assert remedy_line in answer["error"], answer
    out = subprocess.run(shlex.split(remedy_line), cwd=str(world.root),
                         capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, (remedy_line, out.stderr)
    after = team.refusal(None, world.root, world.story, world.run, _config(world))
    # the sync refusal is repaired: what refuses now (the claim, on a team
    # whose story no clone holds) is not the sync's row
    assert after is None or "opening sync" not in after["error"], after



# ---------------------------------------------------- dl:seam, the member's home ---


def test_landed_cleanup_runs_in_the_members_home(tmp_path):
    """The seam behind the join's stops (ORCH-533 (2)): an adoption played
    in a member's home at a scratch hub runs the merged answer's cleanup
    where the member's history lives — the story branch is deleted in the
    member's repository, and the hub's own repository, which holds a branch
    of the same name, is not written."""
    from tests.unit.hub_run_project import make
    from vsdd.state.hub import site

    def hg(root, *args: str) -> str:
        done = subprocess.run(["git", *args], cwd=str(root), capture_output=True,
                              text=True)
        if done.returncode != 0:
            raise AssertionError(f"git {' '.join(args)}: {done.stderr}")
        return done.stdout

    hub = make(tmp_path)
    member = site(hub, "api")
    story = "S-9.01"
    # the hub's own repository holds a branch of the story's name: a
    # cleanup that runs at the hub instead of the member would delete it
    hg(hub, "branch", f"story/{story}", "HEAD")
    # the delivered work: a commit on the member's integration branch, the
    # story branch at it, and the remote-tracking ref the adoption reads
    base = hg(member.git, "rev-parse", "HEAD").strip()
    hg(member.git, "config", "user.email", "factory@example.test")
    hg(member.git, "config", "user.name", "Factory Test")
    (member.git / "delivered.txt").write_text("the delivered work\n",
                                              encoding="utf-8")
    hg(member.git, "add", "delivered.txt")
    hg(member.git, "commit", "-qm", f"{story}: the delivered work")
    delivered = hg(member.git, "rev-parse", "HEAD").strip()
    hg(member.git, "branch", f"story/{story}", delivered)
    hg(hub, "remote", "add", "origin", str(member.git))
    from vsdd.delivery import pr as pr_mod

    remote_name = pr_mod.chosen_remote_name(hub, "develop", home=member)
    assert remote_name, "the member's remote row names no remote"
    hg(member.git, "update-ref", f"refs/remotes/{remote_name}/develop", delivered)
    # the closure: a delivery begun here, its claim adopted by the opening
    # sync — the adoption's own rows read it
    from vsdd.state.cycles import closure_update

    closure_update(hub, "c-1", "story", story,
                   lambda record: record.setdefault("delivery", {}).update(
                       {"base": base,
                        "branch": f"story/{story}",
                        "pushed": delivered}))

    class Pull:
        number = 1
        url = "https://hub.example.test/api/pull/1"
        state = "merged"
        head = delivered
        merged = delivered
        body = ""
        mergeable = "yes"
        branch = f"story/{story}"

    ctx = fx.job_context(hub, story, "r-1")
    answer = adopt.landed(ctx, hub, story, "r-1", "c-1", "develop", member.git,
                          delivered, Pull(), home=member)
    assert answer["state"] == "merged", answer
    # the cleanup ran in the member's home: the story branch is gone there
    gone = subprocess.run(["git", "-C", str(member.git), "rev-parse", "--verify",
                           f"refs/heads/story/{story}"], capture_output=True,
                          text=True)
    assert gone.returncode != 0, gone.stdout
    # and the hub's own branch of the same name stands
    kept = subprocess.run(["git", "-C", str(hub), "rev-parse", "--verify",
                           f"refs/heads/story/{story}"], capture_output=True,
                          text=True)
    assert kept.returncode == 0, kept.stderr


# -------------------------------------------------------------- dl:items (B) ---


def test_items_the_conflict_answer_names_the_hand_items(world):
    """Row 14 (P2, dl:items): a delivery whose answer is `conflict` names the
    story's hand items, each patch written beside the story's diff patch;
    every other path of the answer carries the empty list."""
    _git(world, "push", "-q", "up", f"story/{STORY}")

    # a teammate's commit is planted on the remote branch: the push table's
    # arrived row answers conflict and records what arrived
    _git(world, "update-ref", f"refs/heads/story/{STORY}", world.head)
    closure_update(world.root, world.cycle, "story", STORY,
                   lambda record: record.setdefault("delivery", {})
                   .update({"pushed": world.head}))
    tree = _git(world, "-C", str(world.bare), "rev-parse", "develop^{tree}").strip()
    assert tree, "the bare repository has no develop tree"
    mate = _git(world, "-C", str(world.bare),
                "-c", "user.name=Mate", "-c", "user.email=m@example.com",
                "commit-tree", "-m", "a teammate's commit", "-p", world.head,
                tree).strip()
    _git(world, "-C", str(world.bare), "update-ref",
         f"refs/heads/story/{STORY}", mate)

    # the real command answers the conflict (not a hand-driven call of the
    # push table, 1.4 row 14)
    from tests.unit import story_ready

    code, out, err = story_ready.run_vsdd(
        world.root, "story", "deliver", "--story", STORY, "--run", world.run,
        "--json", environ={"HOME": str(Path(world.root).parent),
                           "VSDD_CALLER": story_ready.write_caller(world.root)})
    answer = json.loads(out) if out.strip() else {}
    assert answer.get("state") == checks.CONFLICT, (code, answer, err)
    assert answer["hand_items"] == ["hand:" + mate[:12]], answer
    # each patch written beside the story's diff patch, in the story's
    # evidence folder - not wherever a search lands on one
    folder = (Path(world.root) / ".factory" / "local" / "evidence" / STORY)
    assert list(folder.glob("hand." + mate[:12] + ".patch")), list(folder.glob("*"))
    # An answer after another state carries the empty key (the relay rule).
    quiet = deliver.record(world.root, STORY, world.run, {"ok": True,
                                                          "state": checks.MERGED})
    assert quiet["hand_items"] == []


def test_k1t_a_later_outcome_is_not_written_over_a_teams_merged_record(world):
    """ORCH-2434 (shape A): one ``_remembered`` call with the team row's
    claim refusal, under another run, over the tool's own merge by pull
    request, answers its refusal and leaves the delivery record key for
    key as the merge wrote it (``pr``, ``merged_by`` and ``landed`` among
    its keys)."""
    first = _push_checks_and_merge(world)
    before = _delivery(world)
    assert before["state"] == "merged", before
    assert before["merged_sha"] == first["merged_sha"], before
    assert before.get("pr") and before.get("merged_by") and before.get("landed"), before
    from vsdd.state import runs
    from vsdd.state.store import now

    other = runs._new_id(now(), "c10nexxx")
    refusal = checks.claim_refusal(STORY, {"name": "Other", "email": "o@example.com",
                                           "label": "clone-x"})
    # the call returns the mapping it was given: the answer is held against
    # a copy taken before the call
    given = dict(refusal)
    answer = deliver._remembered(world.root, STORY, other, refusal)
    assert answer == dict(given, hand_items=[]), answer
    behind = _delivery(world)
    assert behind == before, (before, behind)

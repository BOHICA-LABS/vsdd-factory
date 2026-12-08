"""T-BRANCH's survey rows (plan widen/wave-6/team-delivery.md 3.4, section 7,
``sv``; RESOLUTIONS-team.md P4, P5; T-BRANCH in [[table:team-delivery-checks]],
T-WAVE and T-NEVER in [[table:team-delivery-more-checks]]).

Every test runs the real ``vsdd survey`` through the dispatcher, on the
story-ready project with a bare repository as the remote ``up`` — the triple
of 1.4, the way ``_team_sync.pair`` builds it. A git wrapper that can sleep
stands for a slow remote (``sv:budget``): it appends every remote call to a
log file and delays the listing and the fetches of story branches and of the
target, never the sync's fetch of the state branch.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.unit import story_ready
from tests.unit._repo import set_keys
from tests.unit._fresh_repo import F
from vsdd.delivery import branch as BR
from vsdd.state import claims
from vsdd.state.cycles import closure_find, closure_update

STORY = "S-9.01"
CYCLE = "c-1"
WAVE = "w1"
# A hub world's wave, in the id form the design gives waves (W-NN): at a
# member the run's subject is the part W-NN.<repo> (hub_wave_subject), and
# the part is read back as its wave only when the head matches W-NN — so a
# wave that a member surveys is seeded and asked in that form.
HUB_WAVE = "W-1"
TEAMMATE = "Teammate <t@example.com>"

GITSRC = "#!/bin/sh"

#: The real git of this machine, resolved once at import, before any test
#: puts the wrapper on the PATH (a second engagement must never resolve the
#: wrapper as the real git and make it exec itself).
_REAL_GIT = shutil.which("git") or "/usr/bin/git"


def _git(root: Path, *args: str, check: bool = True) -> str:
    done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    if check and done.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {done.stderr}")
    return done.stdout


@pytest.fixture(autouse=True)
def _fresh_take_budget(monkeypatch):
    """D6's budget is one per process (ORCH-159): every test takes from a
    fresh one, as a fresh process would."""
    monkeypatch.setattr(claims, "_budget_until", 0.0)


def _world(tmp_path: Path, *, team: bool = True, mode: str = "pr", remote: bool = True):
    """The story-ready project with a bare repository as the remote ``up``;
    ``develop`` pushed with its upstream, the state branch pushed."""
    root = story_ready.make_project(tmp_path / "origin")
    bare = tmp_path / "remote.git"
    if remote:
        _git(root, "init", "--bare", "-q", str(bare))
        _git(root, "remote", "add", "up", str(bare))
        _git(root, "push", "-q", "up", "develop")
        _git(root, "push", "-q", "up", F)
        _git(root, "fetch", "-q", "up")
        _git(root, "branch", "--set-upstream-to", "up/develop", "develop")
    if team:
        set_keys(root, "team", enabled=True)
        # The claim's take and flush read this clone's record; a clone that
        # joined writes it at its init.
        from vsdd.state.clone import clone_new, default_label

        developed = _git(root, "rev-parse", F).strip()
        clone_new(root, how="switched", label=default_label(), remote_head=developed)
    if mode:
        set_keys(root, "delivery", mode=mode, ci="required" if mode == "pr" else "none")
    return SimpleWorld(root=root, bare=bare if remote else None, team=team)


class SimpleWorld:
    def __init__(self, root: Path, bare, team: bool):
        self.root = Path(root)
        self.bare = bare
        self.team = team

    @property
    def tree(self) -> Path:
        return self.root / ".worktrees" / STORY


def _run(root, *args: str, environ=None, monkeypatch=None, budget=None):
    """One real run of ``vsdd``, through the dispatcher, with the wrapper's
    environment when a log file is given."""
    key = story_ready.write_caller(root)
    environ = {"HOME": str(root.parent), "VSDD_CALLER": key, **(environ or {})}
    if budget is not None:
        monkeypatch.setattr(BR, "REMOTE_BUDGET", budget)
    code, out, err = story_ready.run_vsdd(root, *args, environ=environ)
    return code, (json.loads(out) if out.strip() else {}), err


def _survey(root, workflow: str, subject: str, **kw):
    return _run(root, "survey", workflow, "--subject", subject, "--json", **kw)


def _claim(root, story: str = STORY, run: str = "r-claims") -> dict:
    answer = claims.take(root, [(f"story.{story}", CYCLE)], run=run, workflow="story")
    assert answer.get("ok") is True, answer
    return answer


def _pushed_of(root, story: str = STORY) -> str:
    delivery = (closure_find(root, "story", story) or {}).get("delivery") or {}
    return str(delivery.get("pushed", "") or "")


def _hand_of(root, story: str = STORY) -> list:
    delivery = (closure_find(root, "story", story) or {}).get("delivery") or {}
    return list(delivery.get("hand_commits") or [])


def _worktree_head(root, story: str = STORY) -> str:
    """The story worktree's head when it stands; else the branch's; else
    the target's — the head the story's branch would be made at."""
    tree = Path(root) / ".worktrees" / story
    if (tree / ".git").exists():
        out = _git(tree, "rev-parse", "--verify", "HEAD", check=False)
        if out.strip():
            return out.strip()
    out = _git(root, "rev-parse", "--verify", f"refs/heads/story/{story}",
               check=False)
    if out.strip():
        return out.strip()
    return _git(root, "rev-parse", "develop").strip()


def _mate_commit(world, parents, message="a teammate's commit", story=STORY) -> str:
    """A commit built in the bare repository and pushed there, as a push
    from another clone would make it exist there and nowhere else."""
    tree = _git(world.root, "rev-parse", "HEAD^{tree}").strip()
    argv = ["-c", "user.name=Teammate", "-c", "user.email=t@example.com",
            "commit-tree", tree]
    for parent in parents:
        argv += ["-p", parent]
    made = _git(world.bare, *argv).strip()
    _git(world.bare, "update-ref", f"refs/heads/story/{story}", made)
    return made


# ------------------------------------------------------------------ sv:arrived --


def test_sv_arrived_the_teammates_push_is_brought_in(tmp_path):
    """Row 4: C's push to A's story branch is brought in by ``survey story``
    under its id, with team use on and off; the run answers green."""
    world = _world(tmp_path)
    # The first survey admits the story; the holder's push is on record.
    code, data, err = _survey(world.root, "story", STORY)
    assert code == 0, err
    head = _worktree_head(world.root)
    _update_pushed(world.root, head)
    arrived = _mate_commit(world, [head])

    code, data, err = _survey(world.root, "story", STORY)
    assert code == 0, err
    hand = _hand_of(world.root)
    assert [one["commit"] for one in hand] == [arrived]
    assert hand[0]["author"] == "Teammate <t@example.com>"
    # The commits are part of the story's head now, recorded and held.
    assert _worktree_head(world.root) == arrived
    assert _pushed_of(world.root) == arrived
    # The story's unit is not blocked: the bring-in acted, the run goes on.
    unit = data["units"][0]
    assert not (unit.get("blocked") or {}).get("open"), unit


def test_sv_arrived_team_off_bring_in(tmp_path):
    """Row 4, team use off: the one clone is the holder, and the bring-in
    still runs, with no claim read at all."""
    world = _world(tmp_path, team=False)
    code, data, err = _survey(world.root, "story", STORY)
    assert code == 0, err
    head = _worktree_head(world.root)
    _update_pushed(world.root, head)
    arrived = _mate_commit(world, [head])

    code, data, err = _survey(world.root, "story", STORY)
    assert code == 0, err
    assert [one["commit"] for one in _hand_of(world.root)] == [arrived]


def _update_pushed(root, head: str, story: str = STORY) -> None:
    def mutate(record: dict) -> None:
        record.setdefault("delivery", {})["pushed"] = head

    closure_update(root, CYCLE, "story", story, mutate)


# ------------------------------------------------------------------ sv:taken --


def test_sv_taken_the_next_holder_starts_at_the_pushed_head(tmp_path):
    """Row 7 (29, D33-26 part 3): B takes S after A's ``vsdd claim release
    story.S``; B's survey makes the branch at ``P``, with no upstream."""
    world = _world(tmp_path)
    code, data, err = _survey(world.root, "story", STORY)
    assert code == 0, err
    head = _worktree_head(world.root)
    # A's delivery hands the work over: HO.hand_off answers with the branch
    # and the head it holds (team-handoff's 3.1). The branch holds nothing
    # beyond its base, so nothing is pushed and the closure keeps none —
    # the recorded pushed head of this story is the branch's head.
    from vsdd.state.handoff import hand_off as HO

    answer = HO(world.root, CYCLE, STORY)
    assert answer.get("ok") is True and not answer.get("error"), answer
    assert answer.get("pushed", "") == head, answer
    _update_pushed(world.root, head)
    # A's run is closed at its checkpoint; the checkpoint's release row
    # frees the claim (T-RELEASE), and the real command answers the free
    # state — nothing is held, so nothing can be released.
    code, out, err = story_ready.run_vsdd(
        world.root, "checkpoint", "story", "--run", data["run_id"], "--json",
        environ={"HOME": str(world.root.parent),
                 "VSDD_CALLER": story_ready.write_caller(world.root)})
    assert code == 0, err
    assert claims.state_of(world.root, CYCLE, STORY) != "here"
    code, out, err = story_ready.run_vsdd(
        world.root, "claim", "release", f"story.{STORY}", "--cycle", CYCLE,
        environ={"HOME": str(world.root.parent),
                 "VSDD_CALLER": story_ready.write_caller(world.root)})
    assert code == 1, out or err
    assert "free" in (out or ""), out

    clone = tmp_path / "clone-b"
    _git(tmp_path, "clone", "-q", "-o", "up", str(world.bare), str(clone))
    _git(clone, "config", "user.name", "Clone B")
    _git(clone, "config", "user.email", "b@example.com")
    # B joins by the real vsdd init: its .factory is born from the state
    # branch, the story closure with it.
    from vsdd.cli import dispatch
    import io

    out, errbuf = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(clone), "init"], stdout=out, stderr=errbuf,
                         stdin_tty=True, environ={"HOME": str(clone)})
    assert code == 0, errbuf.getvalue()
    set_keys(clone, "team", enabled=True)
    set_keys(clone, "delivery", mode="pr", ci="required")
    code, data, err = _survey(clone, "story", STORY)
    assert code == 0, err
    branch_ref = _git(clone, "rev-parse", f"refs/heads/story/{STORY}").strip()
    assert branch_ref == head, "the branch is made at P"
    upstream = _git(clone, "config", "--get", "branch.story/S-9.01.remote", check=False)
    assert not upstream.strip(), "the branch has no upstream until its first push"


# ------------------------------------------------------------------ sv:quiet --


def _wrapper(tmp_path: Path, real: str = "") -> str:
    """A directory whose ``git`` logs every listing and every fetch but the
    state branch's (WR-team-delivery-C2-1: a listing of any branch is on the
    log), and delays the listing of story branches and every logged fetch
    when ``TD_SLEEP`` is set; the sync's calls of the state branch are
    neither logged nor delayed. ``real`` is the absolute path of the git the
    shim execs — the real one on this machine's PATH, found before the shim
    is put on it."""
    bin_dir = tmp_path / "gitwrap"
    bin_dir.mkdir(exist_ok=True)
    real = real or shutil.which("git") or "/usr/bin/git"
    body = f"""#!/bin/sh
real={real}
case "$*" in
  *ls-remote*factory-artifacts*) ;;
  *ls-remote*refs/heads/story*)
    printf '%s\\n' "$*" >> "$TD_GIT_LOG"
    [ -n "$TD_SLEEP" ] && sleep "$TD_SLEEP" ;;
  *ls-remote*)
    printf '%s\\n' "$*" >> "$TD_GIT_LOG" ;;
esac
case "$*" in
  *fetch*)
    case "$*" in
      *factory-artifacts*) ;;
      *) printf '%s\\n' "$*" >> "$TD_GIT_LOG"
         [ -n "$TD_SLEEP" ] && sleep "$TD_SLEEP" ;;
    esac ;;
esac
exec "$real" "$@"
"""
    shim = bin_dir / "git"
    shim.write_text(body, encoding="utf-8")
    shim.chmod(0o755)
    return str(bin_dir)


def _engage_wrapper(tmp_path: Path, monkeypatch, log: Path, sleep: int = 0) -> None:
    """Put the git wrapper on this process's PATH and name the log: the
    survey's git children read the environment of the test process. The
    real git is resolved before the shim is prefixed, so a second
    engagement never makes the shim exec itself."""
    real = _REAL_GIT
    monkeypatch.setenv("TD_GIT_LOG", str(log))
    monkeypatch.setenv("TD_SLEEP", str(sleep) if sleep else "")
    monkeypatch.setenv("PATH", _wrapper(tmp_path, real) + os.pathsep + os.environ["PATH"])


def test_sv_quiet_local_mode_makes_no_remote_call(tmp_path, monkeypatch):
    """Row 8 (23, T-NEVER's ``runs``; d33-fix-2-C2-1): ``local`` mode, an
    unpushed branch a local rebase has filled, the git wrapper engaged —
    ``survey story`` and the local delivery make no listing and no fetch at
    all, and the delivery reaches its merge (WR-team-delivery-4: proof-team
    23's local delivery that rebases, run by a test)."""
    world = _world(tmp_path, team=False, mode="local", remote=True)
    log = tmp_path / "git.log"
    _engage_wrapper(tmp_path, monkeypatch, log)
    # A branch of the story's own exists, with local work a rebase put on
    # it and no remote could hold: still no listing and no fetch, for the
    # branch has neither an upstream nor a pushed record.
    head = _worktree_head(world.root)
    _git(world.root, "branch", f"story/{STORY}", head)
    # Local work a rebase put on the branch: a commit the remote never saw,
    # descended from the head the story was admitted at, with a change of
    # its own (a file the target does not hold, so row 13 has a diff).
    tree_old = _git(world.root, "rev-parse", "develop^{tree}").strip()
    blob = subprocess.run(
        ["git", "-C", str(world.root), "hash-object", "-w", "--stdin"],
        input="rebased work\n", capture_output=True, text=True, check=True,
    ).stdout.strip()
    entries = [one for one in
               _git(world.root, "cat-file", "-p", tree_old).splitlines()
               if not one.endswith("\trebased.md")]
    entries.append(f"100644 blob {blob}\trebased.md")
    tree_new = subprocess.run(
        ["git", "-C", str(world.root), "mktree"],
        input="\n".join(entries) + "\n", capture_output=True, text=True,
        check=True).stdout.strip()
    rebased = _git(world.root, "commit-tree", "-m", "rebased work",
                   "-p", head, tree_new).strip()
    _git(world.root, "update-ref", f"refs/heads/story/{STORY}", rebased)
    code, data, err = _survey(world.root, "story", STORY)
    assert code == 0, err
    # The world the local delivery needs: a passing red record (row 7) and
    # green evidence (row 8) on the branch's head, and the converged verdict
    # (row 9) — the records a delivery answers from (WR-team-delivery-4).
    from vsdd.state.gate_evidence import evidence_write

    for gate in ("red", "green", "demo"):
        record = {"gate": gate, "subject": STORY, "sha": rebased, "passed": True}
        if gate == "red":
            record["frozen"] = [{"file": "tests/test_x.py", "sha": "f" * 64}]
            record["tests"] = ["tests/test_x.py::test_x"]
            record["criteria"] = {"AC-1": ["tests/test_x.py::test_x"]}
        evidence_write(world.root, record, log=f"the {gate} run\n")
    closure_update(world.root, CYCLE, "story", STORY,
                   lambda record: record.update(
                       {"verdict": {"outcome": "converged", "head": rebased}}))
    run_id = data["run_id"]
    code, out, err = story_ready.run_vsdd(
        world.root, "story", "deliver", "--story", STORY, "--run", run_id,
        "--json", environ={"HOME": str(world.root.parent),
                           "VSDD_CALLER": story_ready.write_caller(world.root)})
    assert code == 0, out or err
    answer = json.loads(out)
    assert answer.get("hand_items") == [], out
    # The delivery reached its merge: the target holds the rebased work (a
    # squash merge is the shipped strategy — the content landed, however the
    # branch's history reads).
    assert answer.get("state") == "merged", out
    assert "rebased.md" in _git(world.root, "ls-tree", "develop"), out
    calls = log.read_text().splitlines() if log.exists() else []
    assert calls == [], f"the remote was asked in local mode: {calls}"


# ------------------------------------------------------------------ sv:budget --


def _five_pushed_stories(tmp_path):
    """The sv:budget world: five stories of the wave, each held here with a
    pushed branch the remote holds."""

    world = _world(tmp_path)
    _claim(world.root)
    stories = [STORY]
    head = _worktree_head(world.root)
    _git(world.bare, "update-ref", f"refs/heads/story/{STORY}", head)
    _update_pushed(world.root, head)
    return world, stories


def _five_held_stories(world) -> list:
    """Five stories of the wave, each claimed here with a pushed branch the
    remote holds: the sv:budget world (P4)."""
    from tests.e2e.fixtures.load import make_ready

    stories = [STORY] + [f"S-9.0{index}" for index in range(2, 6)]
    make_ready(world.root, cycle=CYCLE, title="sample", waves={WAVE: stories},
               session=story_ready.SESSION, flush=False)
    from tests.unit._team_claims import wave_story

    for story in stories[1:]:
        wave_story(world.root, story, wave=WAVE, cycle=CYCLE)
    from vsdd.state.commits import flush as _flush

    settled = _flush(world.root, "the wave's stories")
    assert settled["state"] in ("committed", "clean"), settled
    from vsdd.state.cycles import closure_update as _cu

    head = _worktree_head(world.root)
    for story in stories:
        claims.take(world.root, [(f"story.{story}", CYCLE)], run="r-budget",
                    workflow="wave")
        _cu(world.root, CYCLE, "story", story,
            lambda record, _story=story: record.setdefault(
                "delivery", {}).update({"pushed": head}))
        _git(world.bare, "update-ref", f"refs/heads/story/{story}", head)
    # One survey with the shipped budget, so every story of the wave is
    # admitted before the budgeted one runs: the admission's own reads of
    # the remote are outside the survey's remote budget (TD-2).
    code, data, err = _survey(world.root, "wave", WAVE)
    assert code == 0, err
    return stories


def test_sv_budget_one_remote_budget_for_every_call(tmp_path, monkeypatch):
    """D33-34 (P4): five pushed stories, ``pr`` mode, team on, a remote that
    delays every call. The listing is cut at the budget, no fetch follows,
    every held story is ``unread``, the survey's ``head`` is ``''`` — the
    target's fetch had no time — and no fetch of the target runs once the
    budget is spent (the adoption's per-story fetches stand outside it,
    WB-team-delivery-1). With no delay: exactly one listing, at most one
    fetch of the story branches and one of the target."""
    world = _world(tmp_path)
    stories = _five_held_stories(world)
    shipped = BR.REMOTE_BUDGET
    # A budget of one second: the listing spends it whole (gitrun gives a
    # network call at least one whole second, and the remote answers after
    # ten), so the budget is spent when the answer step reads the target,
    # whatever the machine's speed. With two seconds the listing used one
    # (heads() passes whole seconds) and the survey's own fetch of the
    # target ran with the second left — measured on b07d25c2, 2026-12-05.
    monkeypatch.setattr(BR, "REMOTE_BUDGET", 1.0)
    log = tmp_path / "git.log"
    _engage_wrapper(tmp_path, monkeypatch, log, sleep=10)
    code, data, err = _survey(world.root, "wave", WAVE)
    assert code == 0, err
    blocks = {one["id"]: (one.get("blocked") or {})
              for one in data["units"] if one["id"] in stories}
    assert len(blocks) == 5, data["units"]
    # every held story is `unread`, never "nothing arrived"
    assert all(one.get("kind") == "environment" and one.get("open") is True
               for one in blocks.values()), blocks
    # the target's fetch had no time: the answer's head is the base's ''
    # (had the answer's own fetch run, the head would name the target);
    # the adoption's per-story fetches (surveys/units.py, _adopt) stand
    # outside the budget and fetch no target
    assert data.get("head", "") == "", data.get("head")
    # the row made its one listing for every held story, and no fetch of
    # the target runs: B7's guard refuses the spent fetch before any git call
    spent_calls = (log.read_text().splitlines() if log.exists() else [])
    assert sum(("ls-remote" in one and "S-9.02" in one and "S-9.05" in one)
               for one in spent_calls) == 1, spent_calls
    # No fetch of develop at all, exactly (WR-team-delivery-C2-2): the two
    # calls that could make one are both absent. Admission's read of the
    # target (state/admission.py, target_of -> target_head, TD-2's, outside
    # the budget) does not run, for the first survey of _five_held_stories
    # admitted every story with its base; the survey's own read of the
    # target (steps.survey_answer -> target_head with timeout=left(ctx)) is
    # refused by B7's guard before any git call, the budget being spent.
    assert sum("fetch" in one and "develop" in one for one in spent_calls) == 0, \
        spent_calls

    # With no delay and the shipped budget: a listing, one fetch of the
    # story branches and the target's fetch — three calls, however many
    # stories are held.
    # The take budget is one deadline a process (ORCH-824): the second
    # survey is another call of the tool, a fresh process, so the deadline
    # starts again here.
    monkeypatch.setattr(claims, "_budget_until", 0.0)
    monkeypatch.setattr(BR, "REMOTE_BUDGET", shipped)
    log2 = tmp_path / "git2.log"
    _engage_wrapper(tmp_path, monkeypatch, log2)
    code, data, err = _survey(world.root, "wave", WAVE)
    assert code == 0, (err, {k: data.get(k) for k in ("error", "state", "ok", "details")})
    calls = (log2.read_text().splitlines() if log2.exists() else [])
    # The survey's own listing is one call naming every held branch; the
    # adoption's per-story listing sits outside the budget (TD-2,
    # WB-team-delivery-1) and is not summed here.
    assert sum(("ls-remote" in one and "S-9.02" in one and "S-9.05" in one)
               for one in calls) == 1, calls
    story_fetches = sum("fetch" in one and "refs/heads/story/" in one
                        for one in calls)
    target_fetches = sum("fetch" in one and "refs/heads/develop" in one
                         for one in calls)
    assert story_fetches <= 1, calls
    assert target_fetches <= 1, calls
    # the answer's head names the remote target this time
    assert data.get("head", ""), data


def test_sv_budget_story_run_stops_unread(tmp_path, monkeypatch):
    """D33-34, ``survey story``: the held story the listing could not read
    stops the run with the budget's line, never "nothing arrived"."""
    world = _world(tmp_path)
    _claim(world.root)
    head = _worktree_head(world.root)
    _git(world.bare, "update-ref", f"refs/heads/story/{STORY}", head)
    _update_pushed(world.root, head)
    monkeypatch.setattr(BR, "REMOTE_BUDGET", 2.0)
    log = tmp_path / "git.log"
    _engage_wrapper(tmp_path, monkeypatch, log, sleep=10)
    code, data, err = _survey(world.root, "story", STORY)
    assert code != 0 or data.get("ok") is not True
    assert "budget" in str(data.get("error", "")), data


# ------------------------------------------------------------------ sv:units --


def test_sv_units_the_two_blocks(tmp_path):
    """P5's shape at the story run: a replaced branch blocks its story
    ``conflict`` with the adoption key on the closure, and the story's run
    stops with the detail. (The environment half — a story the budget
    missed blocks ``environment`` with no closure key, both ``open`` — is
    test_sv_units_conflict_writes_the_adoption_key's last act.)"""
    world = _world(tmp_path)
    _claim(world.root)
    head = _worktree_head(world.root)
    _git(world.bare, "update-ref", f"refs/heads/story/{STORY}", head)
    _update_pushed(world.root, head)
    # Somebody replaced the branch on the remote — a head that shares no
    # history with the holder's: the bring-in answers `replaced`, blocked,
    # and the story's run stops (P5, the story run).
    _mate_commit(world, [], "a replacing commit")
    code, data, err = _survey(world.root, "story", STORY)
    assert data.get("ok") is not True, data
    detail = str(data.get("error", "") or "")
    assert detail, data
    closure = closure_find(world.root, "story", STORY) or {}
    adoption = closure.get("adoption") or {}
    assert adoption.get("kind") == "conflict", closure
    assert adoption.get("detail", ""), adoption
    assert adoption.get("at", ""), adoption


def test_sv_units_conflict_writes_the_adoption_key(tmp_path, monkeypatch):
    """P5: the closure's ``adoption`` holds the conflict the bring-in
    answered, and the unit's ``blocked`` names it; the story the budget
    could not read blocks ``environment`` with no closure key."""
    world = _world(tmp_path)
    # Both stories of the wave, so one admitting survey stands them up.
    second = "S-9.02"
    from tests.e2e.fixtures.load import make_ready

    make_ready(world.root, cycle=CYCLE, title="sample",
               waves={WAVE: [STORY, second]}, session=story_ready.SESSION,
               flush=False)
    from tests.unit._team_claims import wave_story

    wave_story(world.root, second, wave=WAVE, cycle=CYCLE)
    from vsdd.state.commits import flush as _flush

    settled = _flush(world.root, "the wave's stories")
    assert settled["state"] in ("committed", "clean"), settled
    _claim(world.root)
    code, data, err = _survey(world.root, "wave", WAVE)
    assert code == 0, err
    head = _worktree_head(world.root)
    _git(world.bare, "update-ref", f"refs/heads/story/{STORY}", head)
    _update_pushed(world.root, head)
    _git(world.bare, "update-ref", f"refs/heads/story/{second}", head)
    _update_pushed(world.root, head, second)
    # Somebody replaced the first story's branch on the remote: a head that
    # neither delivery.pushed nor this clone's holds. The bring-in answers
    # `replaced`, blocked.
    decoy = _mate_commit(world, [], "a decoy root")
    _git(world.bare, "update-ref", f"refs/heads/story/{STORY}", decoy)

    code, data, err = _survey(world.root, "wave", WAVE)
    assert code == 0, err
    units = {one["id"]: one for one in data["units"]}
    unit = units[STORY]
    assert (unit.get("blocked") or {}).get("open") is True
    assert unit["blocked"]["kind"] == "conflict"
    closure = closure_find(world.root, "story", STORY) or {}
    adoption = closure.get("adoption") or {}
    assert adoption.get("kind") == "conflict", adoption
    assert adoption.get("detail", "")
    assert adoption.get("at", "")

    # A later survey whose listing the budget cannot read: the held stories
    # are `unread` (the row made the one call and was cut), the second
    # story's closure holds no adoption key.
    monkeypatch.setattr(BR, "REMOTE_BUDGET", 2.0)
    _engage_wrapper(tmp_path, monkeypatch, tmp_path / "u.log", sleep=30)
    code, data, err = _survey(world.root, "wave", WAVE)
    assert code == 0, err
    units = {one["id"]: one for one in data["units"]}
    assert units[STORY]["blocked"]["kind"] == "environment"
    other = units[second]
    assert other["blocked"]["kind"] == "environment"
    assert other["blocked"]["open"] is True
    other_closure = closure_find(world.root, "story", second) or {}
    assert "adoption" not in other_closure or not other_closure.get("adoption")
    # P5: batch counting comes after this row: TC's answer row sees the
    # blocked units and keeps them out of the run's stories.
    assert str(data.get("limits", {}).get("stories_per_run", "")) != ""


# ------------------------------------------------------------------ sv:batch --


def test_sv_batch_the_blocked_story_is_not_claimed(tmp_path):
    """Row 16 (P5): a wave of three, the first blocked by T-BRANCH, room
    for two — the claim the run takes names the two stories that start, not
    the blocked one: the count the claim row takes is the count taken after
    the blocks were written."""
    world = _world(tmp_path)
    _claim(world.root)
    stories = [STORY, "S-9.02", "S-9.03"]
    from tests.e2e.fixtures.load import make_ready

    make_ready(world.root, cycle=CYCLE, title="sample", waves={WAVE: stories},
               session=story_ready.SESSION, flush=False)
    from tests.unit._team_claims import wave_story

    for story in stories[1:]:
        wave_story(world.root, story, wave=WAVE, cycle=CYCLE)
    from vsdd.state.commits import flush as _flush

    settled = _flush(world.root, "the wave's stories")
    assert settled["state"] in ("committed", "clean"), settled
    head = _worktree_head(world.root)
    # the first story is held here; the other two are free for the batch
    # the run's claim row takes after the blocks were written
    claims.take(world.root, [(f"story.{STORY}", CYCLE)], run="r-batch",
                workflow="wave")
    for story in stories:
        _update_pushed(world.root, head, story)
        _git(world.bare, "update-ref", f"refs/heads/story/{story}", head)
    # Somebody replaced the first story's branch on the remote: the bring-in
    # answers `replaced`, and the story is blocked.
    decoy = _mate_commit(world, [], "a decoy root")
    _git(world.bare, "update-ref", f"refs/heads/story/{STORY}", decoy)

    code, data, err = _survey(world.root, "wave", WAVE)
    assert code == 0, err
    units = {one["id"]: one for one in data["units"]}
    assert units[STORY]["blocked"]["kind"] == "conflict", units
    started = [one for one in stories
               if not (units[one].get("blocked") or {}).get("open")]
    assert len(started) == 2, units
    # The claim the run holds names the stories that start, not the blocked
    # one: the survey's claim row counted after the blocks were written.
    held = [entry for entry in claims.claims_all(world.root) if entry.get("mine")]
    run_id = data["run_id"]
    batched = {str(entry.get("scope", "")) for entry in held
               if str(entry.get("run", "")) == run_id and
               str(entry.get("scope", "")).startswith("story.")}
    assert batched == {f"story.{one}" for one in started}, (batched, held)
    # room for two: the blocked story is not started, and two fit
    limit = data.get("limits", {}).get("stories_per_run")
    assert isinstance(limit, int), data.get("limits")
    assert limit == len(started), data["limits"]


# ------------------------------------------------------------------ sv:hub --


def _hub_world(tmp_path):
    """The hub of sv:hub: a real ``vsdd init --hub`` with the members api
    and web (each a clone of its own bare seed), the cycle's wave of two
    stories, S-1.01 naming api and S-1.02 naming web, both admitted with
    their deliveries' ``pushed`` and ``base`` on record, and each member's
    story branch pushed with an upstream. Answers the hub root."""
    from tests.e2e.fixtures.load import make_ready
    from tests.unit import hub_project

    hub = hub_project.make_hub(tmp_path)
    code, out, err = hub_project.vsdd(
        hub, "config", "set", "commands.test",
        "echo '<testsuite/>' > report.xml", tmp=tmp_path / "cfg")
    assert code == 0, (out, err)
    code, out, err = hub_project.vsdd(
        hub, "config", "set", "commands.test_report", "junit:report.xml",
        tmp=tmp_path / "cfg")
    assert code == 0, (out, err)
    make_ready(hub, cycle=CYCLE, title="Hub cycle",
               waves={HUB_WAVE: [STORY, "S-1.02"]},
               session=story_ready.SESSION, flush=False)
    for story, member_name in ((STORY, "api"), ("S-1.02", "web")):
        story_file = hub / ".factory" / "stories" / \
            f"E-{story[2:].split('.')[0]}" / f"{story}.md"
        story_file.parent.mkdir(parents=True, exist_ok=True)
        story_file.write_text(
            "\n".join([
                "---",
                f"id: {story}",
                "title: Member story",
                "status: draft",
                f"cycle: {CYCLE}",
                "kind: fix",
                "priority: P1",
                "criticality: medium",
                "contracts: [BC-1.00.001]",
                "demo: false",
                f"repo: {member_name}",
                "---",
                "",
                "## Acceptance criteria",
                "",
                "### AC-1 (BC-1.00.001)",
                "",
                "The member story holds.",
                "",
            ]),
            encoding="utf-8")
    from vsdd.state.commits import flush as _flush

    settled = _flush(hub, "the hub's story files")
    assert settled["state"] in ("committed", "clean"), settled
    for story, rel in ((STORY, "repos/api"), ("S-1.02", "repos/web é")):
        member = hub / rel
        _git(member, "push", "-q", "origin", "HEAD:develop")
        _git(member, "fetch", "-q", "origin")
        _git(member, "branch", "develop", "origin/develop")
        _git(member, "branch", "--set-upstream-to=origin/develop", "develop")
        base = _git(member, "rev-parse", "HEAD").strip()
        _git(member, "branch", f"story/{story}", base)
        _git(member, "push", "-q", "-u", "origin", f"story/{story}")
        _git(member, "worktree", "add", "-q",
             str(member / ".worktrees" / story), f"story/{story}")
        closure_update(hub, CYCLE, "story", story,
                       lambda record, _base=base: record.update(
                           {"admitted_by": "plan"}))
        closure_update(hub, CYCLE, "story", story,
                       lambda record, _base=base: record.setdefault(
                           "delivery", {}).update({"pushed": _base,
                                                   "base": _base}))
    return hub


def test_sv_hub_the_members_branch_is_read_at_the_members_checkout(tmp_path, monkeypatch):
    """3.4 at a hub: the real ``vsdd survey wave --subject <wave> --repo
    api`` reads the story branches at the member's own checkout, and lists
    the member's stories only — the wave's other story, the member web's,
    is not listed, not fetched, not brought in at the api member's
    checkout, and no adoption key is written for it (WR-team-delivery-20)."""
    from tests.unit import story_ready as _ready

    # The hub: one plan, two stories of one wave, each naming a member —
    # S-1.01 the member api, S-1.02 the member web (a real ``vsdd init
    # --hub``, two member clones of their own seeds).
    hub = _hub_world(tmp_path)
    member_api = hub / "repos" / "api"
    member_web = hub / "repos" / "web é"
    # each member's story branch at its own head before the run
    web_base = _git(member_web, "rev-parse", "refs/heads/story/S-1.02").strip()

    # A teammate's commit arrives on the api member's story branch: built
    # in the member's seed, the way a push from another clone makes it
    # exist there and nowhere else. The member's branch does not move until
    # the bring-in moves it.
    seed_api = tmp_path / "seed-api.git"
    base = _git(member_api, "rev-parse", "HEAD").strip()
    tree = _git(member_api, "rev-parse", "HEAD^{tree}").strip()
    # the teammate's identity on the call: a bare seed has none, and a
    # machine with no global one (the hosted legs) refuses the commit
    arrived = _git(seed_api, "-c", "user.name=Teammate", "-c", "user.email=t@example.com",
                   "commit-tree", "-m", "a teammate's commit", "-p", base, tree).strip()
    _git(seed_api, "update-ref", f"refs/heads/story/{STORY}", arrived)

    # The git wrapper engaged: no remote call of the run names the other
    # member's story — the wave's other story is not listed, not fetched
    # (the row's repo filter is what keeps it out; its break row drops the
    # filter and the listing then names S-1.02).
    log = tmp_path / "git.log"
    _engage_wrapper(tmp_path, monkeypatch, log)
    code, data, err = _ready.run_vsdd(
        hub, "survey", "wave", "--subject", HUB_WAVE, "--repo", "api", "--json",
        environ={"HOME": str(tmp_path),
                 "VSDD_CALLER": _ready.write_caller(hub)})
    assert code == 0, err or data
    calls = (log.read_text().splitlines() if log.exists() else [])
    assert sum("S-1.02" in one for one in calls) == 0, calls
    # The story branch is checked out at the member's worktree, and the
    # bring-in does not move a ref under a checkout
    # (WR-team-delivery-a-C1-1): the run records the fault, the branch
    # stays, and the remedy is the checkout's own switch --detach.
    assert _git(member_api, "rev-parse",
                f"refs/heads/story/{STORY}").strip() != arrived
    _git(member_api / ".worktrees" / STORY, "switch", "--detach")
    # With the checkout off the branch, the run that follows moves
    # story/S-9.01 to its head on origin.
    code, data, err = _ready.run_vsdd(
        hub, "survey", "wave", "--subject", HUB_WAVE, "--repo", "api", "--json",
        environ={"HOME": str(tmp_path),
                 "VSDD_CALLER": _ready.write_caller(hub)})
    assert code == 0, err or data
    calls = (log.read_text().splitlines() if log.exists() else [])
    assert sum("S-1.02" in one for one in calls) == 0, calls
    # The api member's own branch moved to the teammate's commit; the web
    # member's story branch stayed where it was, and its closure gains no
    # adoption key.
    assert _git(member_api, "rev-parse",
                f"refs/heads/story/{STORY}").strip() == arrived, data
    assert _git(member_web, "rev-parse",
                "refs/heads/story/S-1.02").strip() == web_base
    other = closure_find(hub, "story", "S-1.02") or {}
    assert not other.get("adoption"), other.get("adoption")


# ------------------------------------------------------ sv: two remotes --


def test_sv_two_remotes_each_group_within_the_budget(tmp_path, monkeypatch):
    """WR-team-delivery-19: two remotes, one held story's branch on each.
    With time left both stories are brought in, one per remote; a budget
    spent at the first remote marks the second remote's stories `unread`
    and no call reaches the second remote at all."""
    world = _world(tmp_path)
    second = "S-9.02"
    second_bare = tmp_path / "remote2.git"
    _git(world.root, "init", "--bare", "-q", str(second_bare))
    _git(world.root, "remote", "add", "two", str(second_bare))
    # the state branch's remote is named: with two remotes the sync refuses
    # to guess
    _git(world.root / ".factory", "config", "branch.factory-artifacts.remote", "up")
    _git(world.root / ".factory", "config", "branch.factory-artifacts.merge",
         "refs/heads/factory-artifacts")
    from tests.e2e.fixtures.load import make_ready

    make_ready(world.root, cycle=CYCLE, title="sample",
               waves={WAVE: [STORY, second]}, session=story_ready.SESSION,
               flush=False)
    from tests.unit._team_claims import wave_story

    wave_story(world.root, second, wave=WAVE, cycle=CYCLE)
    from vsdd.state.commits import flush as _flush

    settled = _flush(world.root, "the wave's stories")
    assert settled["state"] in ("committed", "clean"), settled
    head = _worktree_head(world.root)
    for story, bare, remote in ((STORY, world.bare, "up"),
                                (second, second_bare, "two")):
        claims.take(world.root, [(f"story.{story}", CYCLE)], run="r-two",
                    workflow="wave")
        _update_pushed(world.root, head, story)
        _git(world.root, "branch", f"story/{story}", head, check=False)
        _git(world.root, "push", "-q", "-u", remote,
             f"refs/heads/story/{story}:refs/heads/story/{story}")
        _git(bare, "update-ref", f"refs/heads/story/{story}", head)

    # With time left: both groups are read, each on its own remote.
    code, data, err = _survey(world.root, "wave", WAVE)
    assert code == 0, (err, data.get("error"))
    units = {one["id"]: one for one in data["units"]}
    for story in (STORY, second):
        assert (units[story].get("blocked") or {}).get("kind") != "environment", \
            units[story]

    # The budget spent between the two remotes: a second remote's groups
    # are marked `unread` with no call of the remote at all. Driven with a
    # sequenced `left` (the deadline after the first remote), the real
    # heads recorded, so the guard is measured exactly.
    from vsdd.delivery import remote as remote_module
    from vsdd.state.surveys import Ctx, Frame
    from vsdd.state.surveys.row_team_delivery import survey_branch

    listings: list = []

    heads_by_story = {f"story/{STORY}": head, f"story/{second}": head}

    def _recorded_heads(project, remote_name, branches, *, timeout, home=None):
        for one in branches:
            listings.append((remote_name, one, timeout))
        return {one: heads_by_story[one] for one in branches}

    monkeypatch.setattr(remote_module, "heads", _recorded_heads)
    lefts = iter([5.0, 5.0, 5.0, 0.0, 0.0, 0.0])
    monkeypatch.setattr(BR, "left", lambda ctx: next(lefts, 0.0))
    frame = Frame(workflow="wave", lock=True, options=(), preconditions=(),
                  gates=(), decision="merge")
    ctx = Ctx(root=world.root, frame=frame, cycle=CYCLE, subject=WAVE,
              run_id="r-two")
    ctx.team_arrivals = {}
    survey_branch(ctx)
    # the first remote's branches were listed with time left; the second
    # remote's group was marked `unread` with no call of it
    remotes_listed = {one[0] for one in listings}
    assert remotes_listed == {"up"}, listings
    from vsdd.state.surveys.row_team_delivery import UNREAD as _UNREAD

    arrivals = ctx.team_arrivals
    assert arrivals[STORY].state != _UNREAD, arrivals
    assert arrivals[second].state == _UNREAD, arrivals


# ------------------------------------------------------------------ sv:here --


def test_sv_here_the_one_rule_answers_none_at_the_survey(tmp_path, monkeypatch):
    """B3 (D33-26 part 3) at the survey: a story this clone holds whose
    branch the remote has ahead, with no pull request of the tool, is a
    unit of the run — the adoption table decides nothing for a story this
    clone holds, so no conflict is written and the unit is not blocked."""
    world = _world(tmp_path)
    second = "S-9.02"
    from tests.e2e.fixtures.load import make_ready

    make_ready(world.root, cycle=CYCLE, title="sample",
               waves={WAVE: [STORY, second]}, session=story_ready.SESSION,
               flush=False)
    from tests.unit._team_claims import wave_story

    wave_story(world.root, second, wave=WAVE, cycle=CYCLE)
    from vsdd.state.commits import flush as _flush

    settled = _flush(world.root, "the wave's stories")
    assert settled["state"] in ("committed", "clean"), settled
    for story in (STORY, second):
        claims.take(world.root, [(f"story.{story}", CYCLE)], run="r-here",
                    workflow="wave")
        _update_pushed(world.root, _worktree_head(world.root), story)
        _git(world.bare, "update-ref", f"refs/heads/story/{story}",
             _worktree_head(world.root))
    # The claim `here`, the remote ahead, no pull request: the facts the
    # old table answered conflict. The one rule answers `none`.
    _mate_commit(world, [_worktree_head(world.root)])

    code, data, err = _survey(world.root, "wave", WAVE)
    assert code == 0, err
    units = {one["id"]: one for one in data["units"]}
    for story in (STORY, second):
        assert (units[story].get("blocked") or {}).get("kind") != "conflict", \
            units[story]
        closure = closure_find(world.root, "story", story) or {}
        assert (closure.get("adoption") or {}).get("kind") != "conflict", closure


# ------------------------------------------------------------ B7's own test --


def test_b7_remote_head_refuses_a_spent_budget(tmp_path, monkeypatch):
    """B7 (RT P4) direct: ``WT._remote_head`` with no time left raises
    before any git call is made (WR-team-delivery-6)."""
    from vsdd.state import gitrun
    from vsdd.state.worktrees import WorktreeError, _remote_head

    world = _world(tmp_path, remote=True)
    seen: list = []
    real = gitrun.git

    def recording(*args, **kwargs):
        seen.append(args)
        return real(*args, **kwargs)

    monkeypatch.setattr(gitrun, "git", recording)
    with pytest.raises(WorktreeError) as excinfo:
        _remote_head(world.root, "develop", timeout=0)
    assert "no time left" in str(excinfo.value.message), excinfo.value.message
    assert seen == [], seen


# ----------------------------------------------- WR-19: one reading of the target --


def test_row_reads_the_target_like_target_head(tmp_path):
    """WR-team-delivery-19: the row's network-free reading of the target
    branch (``_integration_branch``) ties with ``WT.target_head``'s reading,
    over the three configuration shapes: ``[branches]`` with no
    ``integration``, a custom one, and a configuration that does not load
    (a non-dict)."""
    from types import SimpleNamespace

    from vsdd.state.worktrees import target_head

    world = _world(tmp_path, team=False, mode="pr", remote=True)
    _git(world.root, "branch", "trunk", "develop")

    absent = SimpleNamespace(data={})
    custom = SimpleNamespace(data={"branches": {"integration": "trunk"},
                                   "delivery": {"mode": "local"}})
    unloadable = SimpleNamespace(data=None)
    from vsdd.state.surveys.row_team_delivery import _integration_branch

    for config, want in ((absent, "develop"), (custom, "trunk"),
                         (unloadable, "develop")):
        assert _integration_branch(config) == want, config
        branch, _head = target_head(world.root, config)
        assert branch == want, (branch, want)


# ------------------------------------------------------- sv:budget at a member --


def test_sv_budget_at_a_member_answers_unread_head(tmp_path, monkeypatch):
    """D33-34 at a member (WR-team-delivery-F1-1, WR-team-delivery-13): a
    member's survey whose one remote budget the listing spent answers
    ``head`` ``''`` and fetches nothing further — ``hub_answer``'s read of
    the member's target (``main``, the member's own integration branch)
    runs inside that budget, and with no time left it makes no remote call.
    Two acts on one world: ``survey story`` (the held story unread stops the
    story's run with the budget's line) and ``survey wave --repo api`` (the
    held story blocked ``environment``, the survey answers). Each runs under
    the session that holds the story's lock (``hub_project.admitted_story``
    begins the run under ``hub_project.SESSION``; WR-team-delivery-C1-1).
    Measured on the unit's tree before the fix (b07d25c2 on 270dd6d6,
    2026-12-05): both acts answered the member's ``main`` head and logged
    ``fetch origin +refs/heads/main:refs/remotes/origin/main``."""
    from tests.unit import hub_project
    from vsdd.state import locks

    hub = hub_project.make_hub(tmp_path)
    tmp = tmp_path / "work"
    tmp.mkdir()
    hub_project.admitted_story(hub, tmp, story="S-1.01", repo="api")
    # The shared fixture seeds the wave as 'w1'; a member's part subject is
    # read back as its wave only in the design's W-NN form, so the plan
    # closure's wave is re-keyed here and the survey asks for it by that id.
    closure_update(hub, CYCLE, "plan", "",
                   lambda record: record.update(
                       {"waves": {(HUB_WAVE if key == WAVE else key): stories
                                  for key, stories
                                  in (record.get("waves") or {}).items()}}))
    member = hub / "repos" / "api"
    claims.take(hub, [("story.S-1.01", "c-1")], run="r-member", workflow="story")
    pushed = _git(member, "rev-parse", "HEAD").strip()
    closure_update(hub, "c-1", "story", "S-1.01",
                   lambda record: record.setdefault("delivery", {}).update(
                       {"pushed": pushed}))
    # the member's target has an upstream the fetch would read: a fetch
    # that ran would be logged and would name the head
    assert _git(member, "rev-parse", "--abbrev-ref", "main@{upstream}").strip() \
        == "origin/main"

    # The wrapper engaged with a delay: the listing spends the member run's
    # remote budget of one second whole (gitrun gives a network call at
    # least one whole second, and the remote answers after five), so the
    # budget is spent when the answer step runs, whatever the machine's
    # speed; any fetch after it is logged.
    shipped = BR.REMOTE_BUDGET
    monkeypatch.setattr(BR, "REMOTE_BUDGET", 1.0)
    from tests.unit import story_ready as _ready

    def survey(log: Path, *args: str, sleep: int = 5):
        _engage_wrapper(tmp, monkeypatch, log, sleep=sleep)
        code, out, err = _ready.run_vsdd(
            hub, "survey", *args, "--repo", "api", "--json",
            environ={"HOME": str(tmp), "VSDD_CALLER": hub_project.caller(hub)})
        data = json.loads(out) if out.strip() else {}
        calls = log.read_text().splitlines() if log.exists() else []
        # the setup: the member's answer, and the listing that spent the
        # budget is on the log
        assert data.get("project_dir") == str(member), (code, out, err)
        assert sum("ls-remote" in one and "refs/heads/story/S-1.01" in one
                   for one in calls) == 1, calls
        return code, data, calls

    # Act 1: the story's own survey stops with the budget's line.
    code, data, calls = survey(tmp / "story.log", "story", "--subject", "S-1.01")
    assert code == 1 and "remote budget" in str(data.get("error", "")), data
    # the measured: no fetch after the spent listing, and the head is ''
    assert [one for one in calls if "fetch" in one] == [], calls
    assert data.get("head", "") == "", data.get("head")

    # Act 2: the member's wave survey (the story's run lock freed) answers,
    # the held story blocked `environment`.
    locks.lock_release(hub, session=hub_project.SESSION)
    code, data, calls = survey(tmp / "wave.log", "wave", "--subject", HUB_WAVE)
    assert code == 0, data
    blocked = {one["id"]: one.get("blocked") for one in data["units"]}
    assert (blocked.get("S-1.01") or {}).get("kind") == "environment", blocked
    assert [one for one in calls if "fetch" in one] == [], calls
    assert data.get("head", "") == "", data.get("head")

    # Act 3: no delay, the shipped budget — the member's target is read
    # inside it, once, and the head names the member's `main` (never the
    # hub's).
    monkeypatch.setattr(BR, "REMOTE_BUDGET", shipped)
    code, data, calls = survey(tmp / "quick.log", "wave", "--subject", HUB_WAVE,
                               sleep=0)
    assert code == 0, data
    assert sum("fetch" in one and "refs/heads/main" in one for one in calls) == 1, \
        calls
    assert data.get("head") == _git(member, "rev-parse", "origin/main").strip(), data


# ------------------------------------------------------ sv:hotfix beside ours --


def test_sv_hotfix_beside_the_product_cycle_brings_in_at_the_runs_cycle(tmp_path, monkeypatch):
    """widen-team-delivery-r2-C2-1: the bring-in's second closure read takes
    the run's cycle's record (ORCH-901), never a find across the cycles: a
    hotfix cycle open beside the open product cycle, the story admitted,
    pushed and asked in the run's cycle — the row reads the run's cycle's
    record at its second read too and brings the teammate's push in — the
    find across the cycles would read two records and refuse the ambiguity
    (`has closure records in`), failing a bring-in whose record is not
    broken."""
    from tests.e2e.fixtures.load import make_ready
    from tests.unit import survey_build_project as sbp
    from tests.unit._team_claims import wave_story
    from vsdd.state.cycles import closure_read
    from vsdd.state.surveys import Ctx, Frame
    from vsdd.state.surveys.row_team_delivery import UNREAD, survey_branch

    hotfix = "hotfix-1.2.1"
    world = _world(tmp_path)
    # The hotfix cycle opens beside the product one (its own command path:
    # request, tag, cycle_open).
    sbp.open_hotfix(world.root)
    # The story of the wave in the run's cycle: admitted by the plan, held
    # here, pushed — and the wave survey answers beside the hotfix.
    make_ready(world.root, cycle=CYCLE, title="sample", waves={WAVE: [STORY]},
               session=story_ready.SESSION, flush=False)
    wave_story(world.root, STORY, wave=WAVE, cycle=CYCLE)
    _claim(world.root)
    head = _worktree_head(world.root)
    _update_pushed(world.root, head)
    code, data, err = _survey(world.root, "wave", WAVE)
    assert code == 0, f"{err}\n{json.dumps(data)[:1500]}"
    # The story is admitted in the hotfix cycle too: its closure record
    # lives in both cycles, the world where a find across the cycles reads
    # two records and refuses the ambiguity.
    claims.take(world.root, [(f"story.{STORY}", hotfix)], run="r-hotfix",
                workflow="story")
    closure_update(world.root, hotfix, "story", STORY,
                   lambda record: record.setdefault("delivery", {}).update({}))

    arrived = _mate_commit(world, [head])
    # The branch row of the run's cycle: both of its closure reads take the
    # record of the cycle the caller names, the story is brought in under
    # its id, and the arrival is recorded in the run's cycle's record.
    frame = Frame(workflow="wave", lock=True, options=(), preconditions=(),
                  gates=(), decision="merge")
    ctx = Ctx(root=world.root, frame=frame, cycle=CYCLE, subject=WAVE,
              run_id="r-hotfix-row")
    ctx.team_arrivals = {}
    survey_branch(ctx)
    arrival = ctx.team_arrivals[STORY]
    assert arrival.state != UNREAD, (arrival, arrival.detail)
    delivered = ((closure_read(world.root, CYCLE, "story", STORY) or {})
                 .get("delivery") or {})
    assert [one["commit"] for one in delivered.get("hand_commits") or []] == [arrived], \
        delivered
    assert str(delivered.get("pushed", "") or "") == arrived


# ------------------------------------------------------- orch-1322, the reading ---


def test_sv_no_step_writes_a_story_record_into_a_hotfix_cycle(tmp_path):
    """ORCH-1322, the reading the round was held to, pinned as measured (the
    answers are what the real commands answer, not a ruling that they are
    right): a hotfix cycle opened beside the open product cycle, the story
    admitted in the product cycle and not delivered — through the real
    commands no step writes the story's record in the hotfix cycle. The
    story survey runs in the product cycle and writes there; asked for the
    hotfix cycle it refuses (exit 2, its stories are cut from
    hotfix/<version>, not from the integration head); the wave survey and
    `status --fix` write nothing there either. The two-cycle world of
    ORCH-1164 therefore exists by a hand-written record alone."""
    from tests.unit import survey_build_project as sbp

    world = _world(tmp_path)
    sbp.open_hotfix(world.root)
    # the world of make_project stands: the cycle, the plan closure closed
    # with the wave, the story file; the claim is taken and the story survey
    # (the real command) admits the story
    _claim(world.root)
    hotfix_units = Path(world.root) / ".factory" / "cycles" / "hotfix-1.2.1" / "units"
    product_units = Path(world.root) / ".factory" / "cycles" / CYCLE / "units"
    assert not hotfix_units.exists() or not any(hotfix_units.iterdir())

    code, data, err = _survey(world.root, "story", STORY)
    assert code == 0, f"{err}\n{json.dumps(data)[:800]}"
    assert (product_units / f"story.{STORY}.json").exists()
    assert not hotfix_units.exists() or not any(hotfix_units.iterdir())

    code, data, err = _run(world.root, "survey", "story", "--subject", STORY,
                           "--cycle", "hotfix-1.2.1", "--json")
    assert code == 2, f"{code}: {err}\n{json.dumps(data)[:800]}"
    assert "its stories are cut from hotfix/<version>, not from the integration head" \
        in str(data.get("error", "")), data
    assert not hotfix_units.exists() or not any(hotfix_units.iterdir())

    # the wave survey's exit varies with the wave's own state (0 measured in
    # the local-mode play of 2026-12-08, 1 when its rows answer blocked in
    # this pr-mode world); what the reading pins is the empty hotfix units
    code, data, err = _survey(world.root, "wave", WAVE)
    assert code in (0, 1), f"{err}\n{json.dumps(data)[:800]}"
    assert not hotfix_units.exists() or not any(hotfix_units.iterdir())

    code, data, err = _run(world.root, "status", "--fix", "--json")
    assert code == 0, f"{err}\n{json.dumps(data)[:800]}"
    assert not hotfix_units.exists() or not any(hotfix_units.iterdir())

"""The cross test of promise 4 (RS P3's consumer side; delivery-governed
provides, survey-build consumes): the closure's delivery keys the stories
carry, the ``merge.<story>`` the real story checkpoint opens from them, the
survey's wait line, and the descope whose ``close_pull`` runs first.

Runs through both units' real entry points: ``run_open``/``run_admit``, the
frame machine's ``checkpoint story`` and ``survey story`` through dispatch,
and ``surveys.units.descope`` — no hand-written decision or wait.
"""

from __future__ import annotations

from tests.unit import story_progress
from tests.unit import survey_build_project as sbp
from tests.unit.survey_plan_project import caller_key

STORY = story_progress.STORY
CYCLE = story_progress.CYCLE


def test_wait_opens_merge_decision_and_descope_closes_the_pull(tmp_path):
    """A delivery that awaits a merge: the real checkpoint opens
    ``merge.<story>`` with the delivery's patch id as its digest and answers
    ``needs_human``; the survey refuses with M1's wait line; the rejected
    decision's descope runs ``close_pull`` first and closes the story."""
    from vsdd.state.cycles import closure_read
    from vsdd.state.decisions import decision_read, settle_decision
    from vsdd.state.runs import run_admit, run_open

    root = sbp.make(tmp_path)
    sbp.await_merge(root, CYCLE, STORY, detail="the merge waits",
                    dependencies=("dep-1",), patch_id="p1")

    def new_run():
        run = run_open(root, workflow="story", cycle=CYCLE, session="sess-x",
                       subject=STORY, request="")
        run_admit(root, run.get("id", ""), STORY)
        return run.get("id", "")

    first = new_run()
    code, data, err = sbp.vsdd(root, "checkpoint", "story", "--run", first,
                               "--json", key=caller_key(root))
    data = _json(data)
    assert code == 0, err
    assert data["status"] == "needs_human", data
    record = decision_read(root, f"merge.{STORY}@{CYCLE}")
    assert record is not None and record["status"] == "open"
    assert record.get("digest") == "p1"  # RS P3: the patch id is the digest

    code, data, err = sbp.vsdd(root, "survey", "story", "--subject", STORY,
                               "--json", key=caller_key(root))
    data = _json(data)
    assert code == 1, data
    assert f"story {STORY} waits on decision merge.{STORY}" in data["error"]

    settle_decision(root, f"merge.{STORY}@{CYCLE}", "reject", [], "", "sess-x")
    second = new_run()  # the run a checkpoint ended is not live; a new one
    code, data, err = sbp.vsdd(root, "checkpoint", "story", "--run", second,
                               "--json", key=caller_key(root))
    data = _json(data)
    assert code == 0, err
    closure = closure_read(root, CYCLE, "story", STORY) or {}
    assert closure.get("state") == "closed"
    assert closure.get("descoped") == f"merge.{STORY}@{CYCLE}"


def _json(out):
    import json

    return json.loads(out) if out.strip() else {}


def test_close_pull_runs_before_the_closure_write(tmp_path, monkeypatch):
    """Q8's consumer side (WR-survey-build-23): a delivery that waits with a
    pull request — the descope closes the pull request first, then writes
    the closure; a pull request that does not close keeps the story and
    writes nothing."""
    import subprocess

    from vsdd.delivery import host as host_mod
    from vsdd.delivery.local import TRAILER
    from vsdd.state.cycles import closure_read, closure_update
    from vsdd.state.decisions import settle_decision

    def project(name):
        return sbp.make(tmp_path / name)

    # a bare remote with develop, the delivery's base
    root = project("a")
    bare = tmp_path / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True)
    subprocess.run(["git", "remote", "add", "origin", str(bare)], cwd=root,
                   check=True)
    subprocess.run(["git", "push", "-q", "origin", "develop"], cwd=root,
                   check=True)
    from tests.unit._repo import set_keys

    set_keys(root, "delivery", mode="pr")
    sbp.await_merge(root, CYCLE, STORY, detail="waits",
                    pr="https://host/pr/7")
    closure_update(
        root, CYCLE, "story", STORY,
        lambda record: (record.get("delivery") or {}).update({"branch": "develop"}))

    pull = host_mod.Pull(number=7, url="https://host/pr/7", state="open",
                         head="story-branch", branch="story-branch",
                         base="develop", merged="", mergeable="",
                         body=f"a line\n{TRAILER}: {STORY}\n")
    closes: list[int] = []

    class _Closed:
        state = "closed"

    class _Open:
        state = "open"

    monkeypatch.setattr(host_mod, "serves", lambda address: object(),
                        raising=False)
    monkeypatch.setattr(host_mod, "plain_run",
                        lambda cwd, **kw: (lambda argv: (0, "", "")),
                        raising=False)
    monkeypatch.setattr(host_mod, "find", lambda run, repo, branch, base: [pull],
                        raising=False)
    monkeypatch.setattr(host_mod, "close",
                        lambda run, repo, number: (closes.append(number),
                                                   _Closed())[1],
                        raising=False)
    from vsdd.state.runs import run_admit, run_open

    # the first checkpoint opens the waiting child's merge decision
    run = run_open(root, workflow="story", cycle=CYCLE, session="sess-d",
                   subject=STORY, request="")
    run_admit(root, run.get("id", ""), STORY)
    code, out, err = sbp.vsdd(root, "checkpoint", "story", "--run",
                              run.get("id", ""), "--json",
                              key=caller_key(root))
    settle_decision(root, f"merge.{STORY}@{CYCLE}", "reject", [], "", "sess-d")
    # the second checkpoint descopes: close_pull runs, then the closure write
    run = run_open(root, workflow="story", cycle=CYCLE, session="sess-d2",
                   subject=STORY, request="")
    run_admit(root, run.get("id", ""), STORY)
    code, out, err = sbp.vsdd(root, "checkpoint", "story", "--run",
                              run.get("id", ""), "--json",
                              key=caller_key(root))
    data = _json(out)
    assert closes == [7], data  # the pull request closed, once
    closure = closure_read(root, CYCLE, "story", STORY) or {}
    assert closure.get("state") == "closed", closure
    assert closure.get("descoped") == f"merge.{STORY}@{CYCLE}", closure

    # the pull request that does not close keeps the story: the closure
    # write stands down until the close lands
    root2 = sbp.make(tmp_path / "b-keeps")
    subprocess.run(["git", "remote", "add", "origin", str(bare)], cwd=root2,
                   check=True)
    subprocess.run(["git", "push", "-q", "--force", "origin", "develop"],
                   cwd=root2, check=True)
    set_keys(root2, "delivery", mode="pr")
    sbp.await_merge(root2, CYCLE, STORY, detail="waits")
    closure_update(
        root2, CYCLE, "story", STORY,
        lambda record: (record.get("delivery") or {}).update({"branch": "develop"}))
    monkeypatch.setattr(host_mod, "close",
                        lambda run, repo, number: _Open(), raising=False)
    run = run_open(root2, workflow="story", cycle=CYCLE, session="sess-e",
                   subject=STORY, request="")
    run_admit(root2, run.get("id", ""), STORY)
    code, out, err = sbp.vsdd(root2, "checkpoint", "story", "--run",
                              run.get("id", ""), "--json",
                              key=caller_key(root2))
    settle_decision(root2, f"merge.{STORY}@{CYCLE}", "reject", [], "", "sess-e")
    run = run_open(root2, workflow="story", cycle=CYCLE, session="sess-e2",
                   subject=STORY, request="")
    run_admit(root2, run.get("id", ""), STORY)
    code, out, err = sbp.vsdd(root2, "checkpoint", "story", "--run",
                              run.get("id", ""), "--json",
                              key=caller_key(root2))
    data = _json(out)
    closure = closure_read(root2, CYCLE, "story", STORY) or {}
    assert closure.get("state") != "closed", closure  # the write stood down
    assert "did not close" in str(data.get("error", "")), data

"""The hotfix's branch reaches the remote at the delivery (wave-3
ORDER.md 6.1 promise 17; D41 answer 3; D7 of ``delivery-governed``).

The consumer's cross test: from the real hotfix opening (``survey-upkeep``
3.1) through the real ``story deliver`` in ``pr`` mode, which puts
``hotfix/<v>`` on the remote — one plain push, never forced, made only
while the remote has no branch of that name — by D7 of delivery-governed.
The opening pushed nothing and noted nothing about the remote; what the
push reads is what the opening left: a cycle record of kind ``hotfix``
whose ``baseline`` is the release tag's name, and the local
``refs/heads/hotfix/<v>`` at that tag's commit.

Run on a tree that holds ``delivery-governed``: first run 2026-12-02, by
survey-upkeep's fixer round (WR-survey-upkeep-8), green. The remote's
``update`` hook logs one change, ``refs/heads/hotfix/<v>``
from forty zeros to the tag's commit (wave-3 ORDER.md 9.7, fact F5).
"""

from __future__ import annotations

import json

from tests.unit import delivery_pr_fixtures as fp
from tests.unit.delivery_fixtures import CYCLE, STORY

from vsdd.state.cycles import cycle_read
from vsdd.state.gitrun import git

HOOK_LOG = "hooks.log"


def _seed_update_hook(ns) -> None:
    """The bare remote's ``update`` hook appends the ref, the old and the
    new value to a log (9.7 F5)."""
    hooks = ns.bare / "hooks"
    hooks.mkdir(exist_ok=True)
    hook = hooks / "update"
    hook.write_text(
        "#!/bin/sh\n"
        f'echo "$1 $2 $3" >> "{ns.bare}/{HOOK_LOG}"\n'
        "exit 0\n",
        encoding="utf-8",
    )
    hook.chmod(0o755)


def _open_hotfix(ns) -> str:
    """The real opening in ``pr`` mode: the critical request beside the open
    cycle opens ``hotfix-<v>``; the branch is local at the tag. The release
    is seeded the way the tool's own release stores one — version ``1.2.0``
    in the closed record, tag ``v1.2.0`` in the release closure
    (WR-survey-upkeep-8)."""
    from tests.unit.survey_upkeep_project import released
    from tests.unit.survey_plan_project import caller_key

    released(ns.root)
    key = caller_key(ns.root)
    done = sup_vsdd(ns, key, "survey", "feature", "--severity", "critical",
                    "--request-uri", encode("the endpoint leaks"),
                    "--json")
    code, out, err = done
    assert code == 0, out or err
    data = json.loads(out)
    cycle_id = str(data["cycle"])
    assert cycle_id == "hotfix-1.2.1"
    record = cycle_read(ns.root, cycle_id)
    assert record["kind"] == "hotfix" and record["baseline"] == "v1.2.0"
    # the remote has no hotfix branch after the opening, and no note said one
    heads = git(ns.root, "ls-remote", "--heads", "up").strip()
    assert "hotfix/" not in heads
    return cycle_id


def encode(text: str) -> str:
    """The prelude's ``enc()``: percent-encoded UTF-8."""
    from tests.unit.survey_plan_project import encode as percent

    return percent(text)


def sup_vsdd(ns, key, *args):
    from tests.unit.story_ready import run_vsdd

    environ = {"HOME": str(ns.root.parent), "VSDD_CALLER": key}
    return run_vsdd(ns.root, *args, environ=environ)


def gf_set_merge(ns) -> None:
    """The delivery waits for the person's merge decision (D6)."""
    from tests.unit import delivery_governed_fixtures as gf

    gf.set_merge(ns.root, "human")


def gf_pass_checks(ns, number: int) -> None:
    """The pull request's checks pass at the host's double."""
    from tests.doubles.gh import control

    control.set_checks(ns.state_dir, {str(number): [fp.one_check("pass")]})


def test_hotfix_delivery_puts_the_branch_on_the_remote(tmp_path, monkeypatch):
    """Promise 17: the delivery makes the one plain push of ``hotfix/<v>`` at
    the tag's commit; a second story of the cycle pushes nothing."""
    ns = fp.deliverable_pr(tmp_path, monkeypatch, story=STORY)
    fp.remote_choice(monkeypatch)
    gf_set_merge(ns)
    _seed_update_hook(ns)
    cycle_id = _open_hotfix(ns)

    # the hotfix's story, deliverable on DP's deliverable_pr: the story is
    # arranged in the hotfix cycle — its closure moves there from the
    # product cycle it was built in, one closure for one story
    # (WR-survey-upkeep-8) — and the delivery is staged as built.
    record = cycle_read(ns.root, cycle_id)
    assert record.get("baseline") == "v1.2.0"
    tag_commit = git(ns.root, "rev-parse", "refs/tags/v1.2.0^{commit}").strip()
    from vsdd.state.cycles import closure_path as _closure_path
    from vsdd.state.cycles import closure_read as _closure_read
    from vsdd.state.cycles import closure_update as _closure_update

    staged = dict(_closure_read(ns.root, CYCLE, "story", STORY) or {})
    staged["cycle"] = cycle_id
    # the target branch a hotfix admission records is the hotfix's own
    staged.setdefault("delivery", {})["branch"] = "hotfix/1.2.1"
    _closure_path(ns.root, CYCLE, "story", STORY).unlink()

    def _carry_over(shot: dict) -> None:
        shot.clear()
        shot.update(staged)

    _closure_update(ns.root, cycle_id, "story", STORY, _carry_over)

    # the run the delivery works in is the hotfix's: a live story run of the
    # hotfix cycle that names the story (row 2's `story_in_run`)
    from vsdd.state.runs import run_open, run_path
    from vsdd.state.store import read_record, write_record

    hot_run = run_open(ns.root, workflow="story", cycle=cycle_id,
                       session="sess-hotfix", subject=STORY, request="")
    hot_id = str(hot_run["id"])
    hot_record = read_record(run_path(ns.root, hot_id), "run-record") or {}
    hot_record["stories"] = [STORY]
    hot_record["cycle"] = cycle_id
    write_record(run_path(ns.root, hot_id), hot_record, cap=2000,
                 schema="run-record")

    # the pull request's checks pass at the host's double (the delivery
    # opens the pull request, number 1, on this push)
    gf_pass_checks(ns, 1)

    code, out, err = fp_gp_deliver(ns, cycle_id, hot_id)
    data = json.loads(out) if out.startswith("{") else {}
    assert code == 0, out or err
    assert data.get("ok") is True, data

    # the hook logged one change: refs/heads/hotfix/<v> from forty zeros to
    # the tag's commit
    log = (ns.bare / HOOK_LOG).read_text(encoding="utf-8").strip().splitlines()
    creations = [line for line in log if line.startswith("refs/heads/hotfix/1.2.1")]
    assert len(creations) == 1, log
    _ref, old, new = creations[0].split()
    assert old == "0" * 40
    assert new == tag_commit

    # the delivery of the story is merged: the person's approval settles
    # `merge.<story>` with the patch id; a delivery that waits on the gates'
    # own measurements answers pending with the retry line, and a later one
    # merges when they are done (D6's lock, h2)
    from tests.unit import delivery_governed_fixtures as gf

    patch_id = str(((_closure_read(ns.root, cycle_id, "story", STORY) or {})
                    .get("delivery") or {}).get("patch_id", ""))
    gf.decide_merge(ns.root, STORY, digest=patch_id, cycle=cycle_id)
    merged = False
    data: dict = {}
    for _attempt in range(4):
        code, out, err = fp_gp_deliver(ns, cycle_id, hot_id)
        data = json.loads(out) if out.startswith("{") else {}
        assert code == 0, out or err
        assert data.get("ok") is True, data
        if deliver_state(ns, cycle_id, STORY) == "merged":
            merged = True
            break
        assert data.get("state") == "pending", data
    assert merged, data
    # a second delivery of the cycle makes no second push (the branch is
    # there, at whatever commit)
    before = (ns.bare / HOOK_LOG).read_text(encoding="utf-8")
    code, out, err = fp_gp_deliver(ns, cycle_id, hot_id)
    after = (ns.bare / HOOK_LOG).read_text(encoding="utf-8")
    assert before == after, "the second delivery pushed again"


def fp_gp_deliver(ns, cycle_id: str, run_id: str):
    """The real ``story deliver`` of the hotfix's story (delivery-governed's
    entry point, on delivery-pr's ``deliverable_pr``): the argv is the
    command's, `--story` and `--run`; the run is the hotfix's own."""
    del cycle_id
    from tests.unit.story_ready import run_vsdd
    from tests.unit.survey_plan_project import caller_key

    key = caller_key(ns.root)
    return run_vsdd(ns.root, "story", "deliver",
                    "--story", STORY, "--run", run_id, "--json",
                    environ={"HOME": str(ns.root.parent), "VSDD_CALLER": key})


def deliver_state(ns, cycle_id: str, story: str) -> str:
    from vsdd.state.cycles import closure_read

    closure = closure_read(ns.root, cycle_id, "story", story) or {}
    return str((closure.get("delivery") or {}).get("state", ""))

"""The refusal list of ``vsdd story deliver`` (plan delivery.md 3.3, section 7).

Every text here is built once, in ``vsdd.delivery.checks``; the tests name
the first failing row and hold the closure and git untouched when it fires.
"""

from __future__ import annotations

import io
import json
import shutil
import subprocess

from tests.unit import delivery_fixtures as fx
from tests.unit import story_ready

STORY = fx.STORY


def _work(ns, **kwargs):
    return fx.work(ns.root, run=ns.run, **kwargs)


def _state(ns):
    return fx.closure_of(ns.root, STORY).get("delivery") or {}


def _forget_green(ns) -> None:
    evidence = ns.root / ".factory" / "local" / "evidence" / STORY
    for path in evidence.glob("green.*.json"):
        path.unlink()


# ------------------------------------------------------------ rows 1 and 2 ---


def test_first_row_is_the_open_cycle(tmp_path):
    ns = fx.deliverable(tmp_path)
    out = fx.work(ns.root, run=ns.run, story="S-4.04")
    assert out["state"] == "refused"
    assert out["error"] == "story S-4.04 is not admitted: no closure record in an open cycle"
    # row 1 passes nothing: no delivery state was written
    assert _state(ns).get("state", "") in ("", None)
    assert not (ns.root / ".worktrees" / "_integration").exists()


def test_refuses_unknown_run_ended_run_and_foreign_story(tmp_path):
    ns = fx.deliverable(tmp_path)

    # an unknown run
    out = fx.work(ns.root, run="r-nowhere")
    assert out["ok"] is False and out["state"] == "refused"
    assert out["error"] == "run r-nowhere: run_unknown"

    # an ended run
    from vsdd.state.runs import run_end

    run_end(ns.root, ns.run)
    out = fx.work(ns.root, run=ns.run)
    assert out["error"] == f"run {ns.run}: run_ended"

    # a live run the story does not belong to
    from vsdd.state.runs import run_open

    stranger = run_open(ns.root, workflow="story", cycle=fx.CYCLE, session="sess", subject=STORY)
    out = fx.work(ns.root, run=stranger["id"])
    assert out["error"] == f"run {stranger['id']}: story_not_in_run"

    # nothing was written: the closure has no delivery state, and the story
    # worktree still stands
    assert _state(ns).get("state", "") in ("", None)
    assert (ns.root / ".worktrees" / STORY / ".git").exists()


# ------------------------------------------------------------- rows 3 to 5 ---


def test_refuses_missing_worktree(tmp_path):
    ns = fx.deliverable(tmp_path)

    # the worktree is gone
    subprocess.run(["git", "worktree", "remove", "--force", str(ns.tree)],
                   cwd=ns.root, check=True)
    out = _work(ns)
    assert out["state"] == "refused"
    assert f"story {STORY}: .worktrees/{STORY} is gone" in out["error"]


def test_refuses_history_rewritten_under_the_base(tmp_path):
    ns = fx.deliverable(tmp_path)
    # the branch is pointed at a commit the recorded base is no ancestor of
    tree_hash = subprocess.run(
        ["git", "rev-parse", "HEAD^{tree}"], cwd=ns.tree, capture_output=True, text=True,
        check=True,
    ).stdout.strip()
    stray = subprocess.run(
        ["git", "commit-tree", tree_hash, "-m", "a rewritten root"],
        cwd=ns.tree, capture_output=True, text=True, check=True,
    ).stdout.strip()
    subprocess.run(
        ["git", "update-ref", f"refs/heads/story/{STORY}", stray], cwd=ns.root, check=True
    )
    out = _work(ns)
    assert out["state"] == "refused"
    assert f"story {STORY}: " in out["error"]
    assert "does not descend" in out["error"]


def test_refuses_detached_story_worktree(tmp_path):
    ns = fx.deliverable(tmp_path)
    subprocess.run(["git", "checkout", "--detach", "-q"], cwd=ns.tree, check=True)
    out = _work(ns)
    assert out["state"] == "refused"
    assert "detached head" in out["error"]


def test_refuses_pr_mode_and_rebase_strategy(tmp_path, monkeypatch):
    from tests.unit._repo import set_keys

    # pr mode is built now: without a remote the real ``branch_remote``
    # answers ``none`` and the row refuses with P4a (STACK-delivery-pr-2)
    ns = fx.deliverable(tmp_path)
    set_keys(ns.root, "delivery", mode="pr")
    out = _work(ns)
    assert out["error"] == (
        'delivery.mode = "pr" needs a remote: add one, '
        'or a person sets delivery.mode = "local"'
    )

    # local mode keeps the rebase refusal of the slice, word for word
    ns2 = fx.deliverable(tmp_path / "rebase", strategy="rebase")
    out = fx.work(ns2.root, run=ns2.run)
    assert out["error"] == (
        'delivery.merge_strategy = "rebase" is not built for local delivery: '
        'use "squash" or "merge"'
    )


def test_refuses_dirty_story_worktree_but_not_the_test_report(tmp_path):
    ns = fx.deliverable(tmp_path)
    (ns.tree / "note.txt").write_text("half-done\n", encoding="utf-8")
    out = _work(ns)
    assert out["state"] == "refused"
    assert out["error"].startswith(f"uncommitted changes in .worktrees/{STORY}: ")
    assert "note.txt" in out["error"]

    # the configured report path alone is not dirt
    (ns.tree / "report.xml").write_text("<report/>\n", encoding="utf-8")
    (ns.tree / "note.txt").unlink()
    out = _work(ns)
    assert out["state"] == "merged"


# ------------------------------------------------------------- rows 7 and 8 ---


def test_red_required_only_for_kinds_with_a_red_gate(tmp_path):
    # a chore has no red gate and passes without one
    ns = fx.deliverable(tmp_path, kind="chore", red=False)
    assert _work(ns)["state"] == "merged"

    # a feature without red evidence is refused with the row's text
    ns2 = fx.deliverable(tmp_path / "red", red=False)
    out = fx.work(ns2.root, run=ns2.run)
    assert out["state"] == "refused"
    assert out["error"] == (
        f"no passing red or re-freeze record between "
        f"{ns2.base[:12]} and {ns2.head[:12]}"
    )


def test_refuses_when_green_does_not_cover_head(tmp_path):
    ns = fx.deliverable(tmp_path)
    _forget_green(ns)
    out = _work(ns)
    assert out["state"] == "refused"
    assert out["error"] == f"green evidence does not cover the head {ns.head[:12]}"


# ----------------------------------------------------------------- row 9 ---


def test_refuses_without_converged_verdict(tmp_path):
    ns = fx.deliverable(tmp_path)
    fx.set_verdict_outcome(ns.root, STORY, "failed", "no_result")
    out = _work(ns)
    assert out["state"] == "refused"
    assert out["error"] == f"no converged review verdict for {STORY}: failed, no_result"


def test_refuses_verdict_not_in_history(tmp_path):
    ns = fx.deliverable(tmp_path)
    old_head = ns.head
    (ns.tree / "src" / "module.py").write_text("value = 2\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=ns.tree, check=True)
    subprocess.run(
        ["git", "commit", "--amend", "-qm", "the story's change, rewritten"],
        cwd=ns.tree, check=True,
    )
    fx.refresh(ns.root, STORY)
    fx.verdict_head(ns.root, STORY, commit=old_head)  # the verdict stayed behind
    out = _work(ns)
    assert out["state"] == "refused"
    assert out["error"] == f"the reviewed commit {old_head[:12]} is not in the story's history"


def test_uncounted_results_are_named(tmp_path):
    ns = fx.deliverable(tmp_path)
    earlier = ns.head
    fx.commit_story_change(ns.root, STORY)
    fx.refresh(ns.root, STORY)
    fx.set_verdict_outcome(ns.root, STORY, "failed", "no_result")
    # a record that does not count (wrong agent_type) and one that counts
    fx.store_pass(ns.root, STORY, ns.run, earlier, agent_type="vsdd-factory:nobody",
                  name="review-x-l1-p1")
    fx.store_pass(ns.root, STORY, ns.run, earlier, findings=[dict(fx.FINDING)],
                  name="review-a-l1-p1")
    out = _work(ns)
    assert out["state"] == "refused"
    assert out["error"].startswith(f"no converged review verdict for {STORY}: failed, no_result")
    assert "1 results not counted: agent_type" in out["error"]


def test_review_stale_gives_scoped_fields(tmp_path):
    ns = fx.deliverable(tmp_path)
    reviewed = ns.head
    fx.commit_story_change(ns.root, STORY)
    head = fx.refresh(ns.root, STORY)
    fx.verdict_head(ns.root, STORY, commit=reviewed)

    out = _work(ns)
    assert out["ok"] is True
    assert out["state"] == "review_stale"
    assert out["reviewed_sha"] == reviewed
    assert out["changed_files"] == ["src/module.py"]
    # the range patch is written; the whole patch is never touched (PL4-6)
    assert out["diff_patch"].endswith(f"diff.{reviewed[:12]}-{head[:12]}.patch")
    whole = ns.root / ".factory" / "local" / "evidence" / STORY / f"diff.{head[:12]}.patch"
    assert not whole.exists()


def test_rename_lists_both_names(tmp_path):
    ns = fx.deliverable(tmp_path)
    reviewed = ns.head
    fx.commit_story_change(ns.root, STORY, rename_from="src/extra.py")
    fx.refresh(ns.root, STORY)
    fx.verdict_head(ns.root, STORY, commit=reviewed)

    out = _work(ns)
    assert out["state"] == "review_stale"
    assert "src/extra.py" in out["changed_files"]
    assert "src/renamed_module.py" in out["changed_files"]


def test_stale_on_a_clone_uses_the_closure_verdict(tmp_path):
    ns = fx.deliverable(tmp_path)
    reviewed = ns.head
    fx.commit_story_change(ns.root, STORY)
    fx.refresh(ns.root, STORY)
    fx.verdict_head(ns.root, STORY, commit=reviewed)
    # one counted pass, then the records vanish the way a clone's do
    fx.store_pass(ns.root, STORY, ns.run, reviewed)
    shutil.rmtree(ns.root / ".factory" / "local" / "steps", ignore_errors=True)

    out = _work(ns)
    assert out["state"] == "review_stale"
    assert out["reviewed_sha"] == reviewed


def test_verdict_and_green_cover_by_patch_id(tmp_path):
    # a chore: no red record, whose lookup is by commit only
    ns = fx.deliverable(tmp_path, kind="chore")
    subprocess.run(["git", "commit", "--amend", "-qm", "an amended message"],
                   cwd=ns.tree, check=True)
    amended = fx.refresh(ns.root, STORY, kind="chore")
    fx.verdict_head(ns.root, STORY)  # converged at the amended head

    out = _work(ns)
    assert out["state"] == "merged"
    assert out["merged_sha"] and out["reviewed_sha"] == amended


def test_computed_verdict_at_head_overrules_closure(tmp_path):
    ns = fx.deliverable(tmp_path)
    fx.commit_story_change(ns.root, STORY)
    head = fx.refresh(ns.root, STORY)
    # The stored pass, with an open finding, sits at the head itself, and the
    # closure verdict is converged at the same head. The computed verdict
    # wins: row 9, not review_stale and not a merge (G3's D8).
    fx.store_pass(ns.root, STORY, ns.run, head, findings=[dict(fx.FINDING)])
    fx.verdict_head(ns.root, STORY)

    out = _work(ns)
    assert out["state"] == "refused"
    assert out["error"].startswith(f"no converged review verdict for {STORY}: ")
    assert "not in the story's history" not in out["error"]


def test_closure_covers_when_computed_is_older(tmp_path):
    ns = fx.deliverable(tmp_path)
    older = ns.head
    fx.store_pass(ns.root, STORY, ns.run, older)  # a clean pass: converged there
    fx.commit_story_change(ns.root, STORY)
    fx.refresh(ns.root, STORY)  # the closure verdict stands at the head

    out = _work(ns)
    assert out["state"] == "merged"


# ----------------------------------------------------------------- row 10 ---


def test_demo_true_without_evidence_refuses(tmp_path):
    ns = fx.deliverable(tmp_path, demo=True)
    out = _work(ns)
    assert out["state"] == "refused"
    assert out["error"].startswith(f"the demo gate did not pass at {ns.head[:12]}: ")


def test_demo_table_built_through_registry(tmp_path):
    ns = fx.deliverable(tmp_path, demo=False)
    # no demo record is stored at the head: the registered demo gate measures
    # — the table mode — and writes the passing record during the delivery
    evidence = ns.root / ".factory" / "local" / "evidence" / STORY
    for path in evidence.glob("demo.*.json"):
        path.unlink()
    from vsdd.state.gate_evidence import evidence_read

    assert evidence_read(ns.root, STORY, "demo", ns.head) is None
    out = _work(ns)
    assert out["state"] == "merged"
    fresh = evidence_read(ns.root, STORY, "demo", ns.head)
    assert fresh is not None and fresh.get("passed") is True


def test_demo_failure_and_unregistered_gate_refuse(tmp_path, monkeypatch):
    ns = fx.deliverable(tmp_path, demo=True)
    directory = ns.root / ".factory" / "demo" / fx.CYCLE / STORY
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "report.md").write_text("", encoding="utf-8")
    out = _work(ns)
    assert out["state"] == "refused"
    # ORCH-422: the gate writes report.md itself before it judges; the empty report is replaced
    assert out["error"] == (
        f"the demo gate did not pass at {ns.head[:12]}:"
        " no criterion has one script and a transcript"
    ), out["error"]
    gate_report = (directory / "report.md").read_text(encoding="utf-8")
    assert gate_report == "AC-1: no evidence recorded\n", gate_report

    from vsdd.state import gate_evidence

    monkeypatch.setattr(gate_evidence, "registered_gate", lambda name: None)
    out = _work(ns)
    assert out["error"] == "the demo gate is not registered"


# ----------------------------------------------------------------- row 11 ---


def test_needs_person_three_kinds_wait(tmp_path):
    """Row 11 as the governed delivery answers it: a wait, `ok` true, the
    same three kinds (plan widen/wave-3/delivery-governed.md 3.1)."""
    from tests.unit._repo import set_keys

    # configured
    ns = fx.deliverable(tmp_path)
    set_keys(ns.root, "delivery", merge="human")
    out = _work(ns)
    assert out["state"] == "awaiting_merge" and out["ok"]
    assert out["needs_person"] == "configured"
    assert 'delivery.merge = "human"' in out["detail"]

    # protected path: the shipped default protects CHANGELOG.md
    ns2 = fx.deliverable(tmp_path / "protected")
    tree = fx.story_tree(ns2.root, STORY)
    (tree / "CHANGELOG.md").write_text("# changed by the story\n", encoding="utf-8")
    fx._git(tree, "add", "-A")
    fx._git(tree, "commit", "-qm", "the story edits the changelog")
    fx.refresh(ns2.root, STORY)
    out = fx.work(ns2.root, run=ns2.run)
    assert out["state"] == "awaiting_merge" and out["ok"]
    assert out["needs_person"] == "protected_path"
    assert "CHANGELOG.md" in out["detail"]

    # dependency: a manifest of the project's [paths]
    ns3 = fx.deliverable(tmp_path / "dependency")
    set_keys(ns3.root, "paths", manifests=["manifest.lock"])
    (ns3.tree / "manifest.lock").write_text("pin = 1\n", encoding="utf-8")
    fx._git(ns3.tree, "add", "-A")
    fx._git(ns3.tree, "commit", "-qm", "the manifest moves")
    fx.refresh(ns3.root, STORY)
    out = fx.work(ns3.root, run=ns3.run)
    assert out["state"] == "awaiting_merge" and out["ok"]
    assert out["needs_person"] == "dependency"
    assert "manifest.lock" in out["detail"]


def test_refusal_order_names_the_first(tmp_path, monkeypatch):
    from tests.unit._repo import set_keys

    # pr mode (the remote row) and a dirty worktree (row 6): the remote is named
    ns = fx.deliverable(tmp_path)
    set_keys(ns.root, "delivery", mode="pr")
    (ns.tree / "junk.txt").write_text("dirty\n", encoding="utf-8")
    out = _work(ns)
    assert "delivery.mode" in out["error"]
    assert "uncommitted changes" not in out["error"]

    # no closure (row 1) and an unknown run (row 2): the closure is named
    out = fx.work(ns.root, run="r-nowhere", story="S-7.07")
    assert out["error"].endswith("no closure record in an open cycle")


def test_refusal_order_dirty_before_verdict(tmp_path):
    """Rows 6 before 9: a dirty worktree with no converged verdict answers
    the dirty row (S4R-delivery-3)."""
    ns = fx.deliverable(tmp_path)
    fx.set_verdict_outcome(ns.root, STORY, "failed", "no_result")
    (ns.tree / "note.txt").write_text("half-done\n", encoding="utf-8")
    out = _work(ns)
    assert out["state"] == "refused"
    assert out["error"].startswith(f"uncommitted changes in .worktrees/{STORY}: ")
    assert "no converged review verdict" not in out["error"]


def test_refusal_order_red_before_verdict(tmp_path):
    """Rows 7 before 9: a missing red record with no converged verdict
    answers the red row (S4R-delivery-3)."""
    ns = fx.deliverable(tmp_path, red=False)
    fx.set_verdict_outcome(ns.root, STORY, "failed", "no_result")
    out = _work(ns)
    assert out["state"] == "refused"
    assert out["error"].startswith("no passing red or re-freeze record between ")
    assert "no converged review verdict" not in out["error"]


def test_refusal_order_admission_before_mode(tmp_path):
    """Rows 3 before 4: a gone worktree with pr mode answers admission
    (S4R-delivery-3)."""
    from tests.unit._repo import set_keys

    ns = fx.deliverable(tmp_path)
    set_keys(ns.root, "delivery", mode="pr")
    subprocess.run(["git", "worktree", "remove", "--force", str(ns.tree)],
                   cwd=ns.root, check=True)
    out = _work(ns)
    assert out["state"] == "refused"
    assert out["error"].startswith(f"story {STORY}: .worktrees/{STORY} is gone")
    assert "delivery.mode" not in out["error"]


def test_verdict_without_head_names_no_reviewed_commit(tmp_path):
    """Row 9's second text presumes a reviewed commit outside the story's
    history; a converged verdict whose head is empty would make it false
    (S4R-delivery-14)."""
    from vsdd.state.cycles import closure_update

    ns = fx.deliverable(tmp_path)

    def set_verdict(record: dict) -> None:
        record["verdict"] = {"perimeter": "story", "head": "", "patch_id": "",
                             "passes": 1, "rounds_used": 1, "outcome": "converged"}

    closure_update(ns.root, fx.CYCLE, "story", STORY, set_verdict)
    out = _work(ns)
    assert out["state"] == "refused"
    assert out["error"] == (
        f"no converged review verdict for {STORY}: the record names no reviewed commit"
    )


# --------------------------------------------------- the stored detail (D33-21) ---


def test_stored_detail_holds_no_absolute_path(tmp_path):
    """D33-21, delivery's half: a refused delivery's stored detail carries no
    absolute path of this machine."""
    ns = fx.deliverable(tmp_path)
    (ns.tree / "note.txt").write_text("half-done\n", encoding="utf-8")
    out = _work(ns)
    assert out["state"] == "refused"
    delivery = _state(ns)
    assert delivery["state"] == "refused"
    assert str(ns.root) not in (delivery.get("detail") or "")
    assert f".worktrees/{STORY}" in (delivery.get("detail") or "")


def test_checkout_outside_the_project_is_stored_without_its_path(tmp_path):
    """D33-21's last case (S4R-delivery-11): the target checked out in a
    worktree outside the project, dirty over the story's file. The output
    names the checkout as it pleases; the tracked detail carries no absolute
    path of this machine — the checkout is named by a fixed phrase."""
    ns = fx.deliverable(tmp_path)
    outside = tmp_path / "outside-co"
    subprocess.run(["git", "checkout", "-q", "-B", "elsewhere"], cwd=ns.root, check=True)
    subprocess.run(["git", "worktree", "add", str(outside), "develop"],
                   cwd=ns.root, check=True, capture_output=True)
    (outside / "src" / "module.py").write_text("value = 999\n", encoding="utf-8")

    out = _work(ns)
    assert out["state"] == "checkout_dirty"
    assert "outside-co" in out["error"]  # the output may name the path
    delivery = _state(ns)
    assert delivery["state"] == "checkout_dirty"
    detail = delivery.get("detail") or ""
    assert str(outside) not in detail
    assert str(tmp_path) not in detail
    assert "a checkout outside the project (outside-co)" in detail


# ------------------------------------------------------ the match's texts (D3) ---


def test_converged_at_head_not_covering_names_the_head(tmp_path, monkeypatch):
    """Row 9's third text: a converged review that sits at the head and still
    does not cover it is refused as such — the reviewed commit IS in the
    story's history, so 'not in the story's history' would be false
    (S4R-delivery-14)."""
    from vsdd.delivery import checks
    from vsdd.state import verdicts

    ns = fx.deliverable(tmp_path)
    monkeypatch.setattr(verdicts, "covering", lambda *a, **k: None)
    monkeypatch.setattr(verdicts, "summary", lambda *a, **k: None)

    state = checks.review_state(ns.root, STORY, {"head": ns.head})
    assert state["kind"] == "none"
    assert state["refusal"]["error"] == (
        f"the converged review is at the head {ns.head[:12]} and does not cover it: "
        "run the review again"
    )


# ---------------------------------------------------------- the usage door ---


def test_wrong_story_shape_refuses_at_usage(tmp_path):
    """A story id outside the grammar never reaches the job (exit 2). The
    call's judged caller (finding C1-2) lets the usage refusal answer in
    person, not the origin refusal a call with no verdict earns."""
    ns = fx.deliverable(tmp_path)
    out, err = io.StringIO(), io.StringIO()
    code = _main(
        ["-C", str(ns.root), "story", "deliver", "--story", "nope", "--run", ns.run,
         "--json"],
        out, err, tmp_path, caller=story_ready.write_caller(ns.root),
    )
    assert code == 2
    payload = json.loads(out.getvalue())
    assert payload["state"] == "" and payload["ok"] is False
    assert payload["changed_files"] == []
    assert "'nope' is not a story id" in err.getvalue(), err.getvalue()
    assert "[origin/" not in err.getvalue(), err.getvalue()


def _main(argv, out, err, tmp_path, caller=None):
    from vsdd.cli import dispatch

    environ = {"HOME": str(tmp_path)}
    if caller is not None:
        environ["VSDD_CALLER"] = caller
    return dispatch.main(
        argv, stdout=out, stderr=err, stdin_tty=True, environ=environ
    )

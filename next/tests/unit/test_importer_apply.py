"""The applier: the state machine, the records, the destructive actions
(plan 7, tests A1 to A8). Every run works in a scratch repository of its
own; the import deletes and rewrites state, so nothing here points at the
worktree or at any person's project."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

import vsdd.state.imports.apply as apply_mod
from tests.unit.importer_layouts import legacy_project
from vsdd.gates.baseline import read as bl_read
from vsdd.state.cycles import STANDING, closure_read
from vsdd.state.decisions import (
    accepted_records,
    proven_properties,
    spec_approved,
    story_done,
)
from vsdd.state.gitrun import git
from vsdd.state.imports.apply import IMPORT_SUBJECT, TAG, run
from vsdd.state.imports.report import path_digest
from vsdd.state.requests import requests_queued
from vsdd.state.imports.apply import ImportRefused



def _import(root, *args, now="2026-11-29T10:00:00"):
    return run(root, dry_run="--dry-run" in args, auto_allow="off", now=now)


def _tags_and_heads(root: Path):
    tag = git(root, "rev-parse", "--verify", "--quiet", f"refs/tags/{TAG}", check=False).strip()
    branch = git(root, "rev-parse", "refs/heads/factory-artifacts")
    return tag, branch


# --------------------------------------------------------------------- A1 ---


def test_a1_the_records_of_an_import(tmp_path):
    root = legacy_project(tmp_path)
    result = _import(root)
    assert result["state"] == "imported"
    closure = closure_read(root, STANDING, "import", "")
    assert closure["state"] == "closed" and closure["proven"] == ["VP-001"]
    baseline = bl_read(root, "import")
    assert baseline is not None
    assert "BC-1.02.003" in baseline.contracts
    assert baseline.head == git(root, "rev-parse", "HEAD")
    assert baseline.release_tag == "" or baseline.release_tag.startswith("v")
    assert spec_approved(root)[0]
    assert "ADR-001" in accepted_records(root)
    assert "VP-001" in proven_properties(root)
    assert story_done(root, "S-2.01") is False  # skeleton has no merged story
    queued = requests_queued(root)
    assert [request["id"] for request in queued] == [
        row["id"] for row in result["requests"]
    ]
    stored = json.loads((root / ".factory" / "local" / "import-report.json").read_text())
    assert stored["counts"]["converted"] == result["counts"]["converted"]


def test_a1_a_dangling_contract_reference_is_reported(tmp_path, monkeypatch):
    """ORCH-455 part b: a converted story that names a contract laid at a
    path no rule reads is named in the report, with the identifier and the
    passed-over file; the command's next step names ``vsdd validate``. A
    tree whose stories name only converted contracts gains no line."""
    from tests.unit import importer_layouts as il

    layout = dict(il.LAYOUTS["skeleton"])
    layout["stories/E-2/S-2.02.md"] = il._story(
        "S-2.02", "dark mode", contracts=["BC-9.99.001"])
    layout["specs/product/contracts/BC-9.99.001.md"] = il._old_contract(
        "BC-9.99.001", "Dark mode")
    monkeypatch.setitem(il._LAYOUTS, "skeleton-dangling", layout)
    root = il.legacy_project(tmp_path, "skeleton-dangling")
    result = _import(root)
    assert result["state"] == "imported"
    row = next(
        one for one in result["dangling"] if one["identifier"] == "BC-9.99.001")
    assert row["record"].endswith("S-2.02.md"), row
    assert row["file"] == "specs/product/contracts/BC-9.99.001.md", row
    assert "vsdd validate" in result["next"], result["next"]
    stored = json.loads((root / ".factory" / "local" / "import-report.json").read_text())
    # co-final-product-2-C1-1: the stored rows carry the digests of the
    # record's path and of the passed-over file, never the paths themselves
    # -- the record is local-class, and an old name, and a new path that
    # keeps the old basename, can carry words of a walled class
    assert stored["dangling"] == [
        {"record_digest": path_digest(row["record"]),
         "identifier": row["identifier"],
         "file_digest": path_digest(row["file"]) if row["file"] else ""}
        for row in result["dangling"]
    ], stored["dangling"]
    bc_row = next(one for one in stored["dangling"] if one["identifier"] == "BC-9.99.001")
    assert bc_row["file_digest"] == path_digest(
        "specs/product/contracts/BC-9.99.001.md"), bc_row
    stored_text = (root / ".factory" / "local" / "import-report.json").read_text()
    assert ".factory/stories/E-2/S-2.02.md" not in stored_text, stored_text
    assert "specs/product/contracts/BC-9.99.001.md" not in stored_text, stored_text

    plain = il.legacy_project(tmp_path / "plain")
    plain_result = _import(plain)
    assert plain_result["state"] == "imported"
    # no converted story of the plain layout names a passed-over file: the
    # only dangle is the capability id the skeleton contract carries, and
    # the closing line counts it
    assert not any(
        "/stories/" in one["record"] for one in plain_result["dangling"])
    assert plain_result["next"].startswith(
        "1 converted records name what the import neither converted nor "
        "found; `vsdd validate` reads them all; "), plain_result["next"]


def test_a1_a_tree_whose_capability_is_defined_gains_no_line(tmp_path, monkeypatch):
    """ORCH-455: a tree that names nothing the import neither converted nor
    found gains no dangling line at all -- the skeleton with the contract's
    capability defined in a converted domain spec. The counts carry none
    and ``next`` is the plain step, not the ``vsdd validate`` one."""
    from tests.unit import importer_layouts as il

    layout = dict(il.LAYOUTS["skeleton"])
    layout["specs/domain-spec/entities.md"] = (
        "---\ntitle: Entities\n---\n# Entities\n\n## CAP-001: Ingestion\n\nThe system ingests.\n"
    )
    monkeypatch.setitem(il._LAYOUTS, "skeleton-defined", layout)
    root = il.legacy_project(tmp_path, "skeleton-defined")
    result = _import(root)
    assert result["state"] == "imported", result
    assert result["dangling"] == [], result["dangling"]
    assert result["counts"]["dangling"] == 0, result["counts"]
    assert result["next"] == "the state is on the 1.0 layout; run vsdd status", result["next"]


def test_a1_a_faulty_reference_reader_ends_imported(tmp_path, monkeypatch):
    """ORCH-455: a fault of the write-time reader is no refusal -- the
    import still ends ``imported``, with no dangling line and the plain
    next step (the list is a line of courtesy, never a verdict)."""
    import vsdd.state.artifacts as artifacts
    from tests.unit import importer_layouts as il

    def broken(root, rels, *, config, references):
        raise RuntimeError("the reader broke")

    monkeypatch.setattr(artifacts, "check_paths", broken)
    root = il.legacy_project(tmp_path)
    result = _import(root)
    assert result["state"] == "imported", result
    assert result["dangling"] == [], result["dangling"]
    assert result["counts"]["dangling"] == 0, result["counts"]
    assert result["next"] == "the state is on the 1.0 layout; run vsdd status", result["next"]


def test_a1_merged_story_gets_a_delivery_closure_with_its_sha(tmp_path):
    """A1's story closures: a merged old story is closed with a delivery
    whose ``merged_sha`` is the import's head (WR-importer-11: an empty
    ``merged_sha`` and a missing closure both fail here)."""
    root = legacy_project(tmp_path, layout="in-flight")
    result = _import(root)
    assert result["state"] == "imported"
    closure = closure_read(root, STANDING, "story", "S-3.01")
    assert closure["state"] == "closed"
    assert closure["admitted_by"] == "import"
    delivery = closure["delivery"]
    assert delivery["state"] == "merged"
    # 3.4: merged_sha is the integration branch's commit the baseline carries
    assert delivery["merged_sha"] == git(root, "rev-parse", "develop")
    assert len(delivery["merged_sha"]) == 40
    assert story_done(root, "S-3.01") is True
    assert story_done(root, "S-3.02") is False  # in flight: no closure


# --------------------------------------------------------------------- A2 ---


def test_a2_ties_to_a_real_init_and_a_real_flush(tmp_path):
    """The import's two files are byte for byte a real ``init``'s, and its
    commit message is a real flush's form (WR-importer-13: A2 ties, its
    homes being private elsewhere)."""
    import io
    import re as re_module
    import subprocess

    from vsdd.cli import dispatch
    from vsdd.state.commits import flush

    fresh = tmp_path / "fresh"
    fresh.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "develop", str(fresh)], check=True,
                   capture_output=True)
    subprocess.run(["git", "config", "user.email", "factory@example.test"], cwd=fresh,
                   check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "Factory Test"], cwd=fresh, check=True,
                   capture_output=True)
    (fresh / "README.md").write_text("# fresh\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=fresh, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-qm", "initial"], cwd=fresh, check=True,
                   capture_output=True)
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(fresh), "init", "--fresh"], stdout=out, stderr=err,
                         stdin_tty=True, environ={"HOME": str(tmp_path)})
    assert code == 0, err.getvalue()
    real_gitignore = (fresh / ".factory" / ".gitignore").read_text()
    real_notes = (fresh / ".factory" / "notes.json").read_text()
    # a real flush: one file, one state commit, its message the form's home
    (fresh / ".factory" / "probe.txt").write_text("tie\n", encoding="utf-8")
    outcome = flush(fresh, "the A2 tie probe")
    assert outcome["state"] in ("committed", "clean")
    real_message = git(fresh, "log", "-1", "--format=%B", "factory-artifacts")
    real_head = next(line for line in real_message.splitlines()
                     if line.startswith("Code-Head:"))

    root = legacy_project(tmp_path / "imported")
    _import(root)
    assert (root / ".factory" / ".gitignore").read_text() == real_gitignore
    assert (root / ".factory" / "notes.json").read_text() == real_notes
    subject = git(root, "log", "-1", "--format=%s", "factory-artifacts")
    assert subject == IMPORT_SUBJECT
    # the tie is byte for byte: the import's message is commits' own form
    # for the same words (WR-importer-13: the form stays flush's, held here)
    from vsdd.state.commits import _message as real_flush_message

    short = git(root, "rev-parse", "--short=12", "develop").strip()
    whole = git(root, "log", "-1", "--format=%B", "factory-artifacts").rstrip("\n")
    assert whole == real_flush_message(
        IMPORT_SUBJECT.removeprefix("factory: "), "-", short or "-"
    ), whole
    body = git(root, "log", "-1", "--format=%b", "factory-artifacts")
    assert "Run: -" in body and "Code-Head:" in body
    import_head = next(line for line in body.splitlines() if line.startswith("Code-Head:"))
    # the trailer's shape is flush's: twelve hex, or "-" with no head
    assert re_module.fullmatch(r"Code-Head: (?:[0-9a-f]{12}|-)", real_head), real_head
    assert re_module.fullmatch(r"Code-Head: (?:[0-9a-f]{12}|-)", import_head), import_head


# --------------------------------------------------------------------- A3 ---


def test_a3_one_commit_the_parent_the_tag_no_old_paths(tmp_path):
    root = legacy_project(tmp_path)
    _import(root)
    tag, branch = _tags_and_heads(root)
    assert tag == git(root, "rev-parse", f"{branch}^")
    tree = git(root, "ls-tree", "-r", "--name-only", branch)
    assert "STATE.md" not in tree
    assert "factory.toml" in tree and "cycles/_standing/units/import.json" in tree
    # a flush of the imported project is clean
    from vsdd.state.commits import flush

    assert flush(root, "the import check")["state"] in ("clean", "committed")
    # an edit and a flush commit
    (root / ".factory" / "local").mkdir(exist_ok=True)
    assert flush(root, "after import")["state"] == "clean"


# --------------------------------------------------------------------- A4 ---


@pytest.mark.parametrize("gap", ["at-the-prepare", "after-the-tag", "in-the-build",
                                 "after-the-commit", "after-the-switch",
                                 "between-two-worktrees", "after-the-reset"])
def test_a4_every_kill_gap_finishes(tmp_path, gap, monkeypatch):
    root = legacy_project(tmp_path, worktrees=("w-left", "w-right"))
    unkilled_root = legacy_project(tmp_path / "unkilled")
    unkilled_first = _import(unkilled_root, now="2026-11-29T10:00:00")

    def kill(*args, **kwargs):
        monkeypatch.undo()  # the patch is spent: the resumed run runs clean
        raise KeyboardInterrupt("killed by the test")

    if gap == "at-the-prepare":
        monkeypatch.setattr(apply_mod, "_prepare", kill)
    elif gap == "after-the-tag":
        monkeypatch.setattr(apply_mod, "_build", kill)
    elif gap == "in-the-build":
        monkeypatch.setattr(apply_mod, "_commit_work_dir", kill)
    elif gap == "after-the-commit":
        original_git = apply_mod.run_git

        def after_commit(*args, **kwargs):
            result = original_git(*args, **kwargs)
            if len(args) > 1 and args[1] == "commit-tree":
                monkeypatch.undo()  # the commit exists; the branch not yet moved
                raise KeyboardInterrupt("killed after the commit")
            return result

        monkeypatch.setattr(apply_mod, "run_git", after_commit)
    elif gap == "after-the-switch":
        monkeypatch.setattr(apply_mod, "_reset_mount", kill)
    elif gap == "between-two-worktrees":
        original_git = apply_mod.run_git
        removed = {"n": 0}

        def counted(*args, **kwargs):
            result = original_git(*args, **kwargs)
            if len(args) > 2 and args[1] == "worktree" and args[2] == "remove":
                removed["n"] += 1
                if removed["n"] == 1:  # one worktree gone, one still to do
                    monkeypatch.undo()
                    raise KeyboardInterrupt("killed between two worktrees")
            return result

        monkeypatch.setattr(apply_mod, "run_git", counted)
    elif gap == "after-the-reset":
        monkeypatch.setattr(apply_mod, "_finish", kill)
    with pytest.raises((KeyboardInterrupt, ImportRefused)):
        run(root, dry_run=False, auto_allow="off", now="2026-11-29T10:00:00")
    from vsdd.state.mount import detect

    if gap == "at-the-prepare":
        assert detect(root) == "legacy"  # the tag changed nothing (C2)
    result = run(root, dry_run=False, auto_allow="off", now="2026-11-29T10:00:00")
    # the killed run began at legacy and moved nothing: the resumed run is
    # the first full import (finished once the tag stands, WR-importer-4)
    assert result["state"] == ("imported" if gap == "at-the-prepare" else "finished")
    assert detect(root) == "ready"
    assert result["counts"]["converted"] == unkilled_first["counts"]["converted"]
    tree_paths = git(root, "ls-tree", "-r", "--name-only",
                     f"{result['commit']}^{{tree}}").splitlines()
    other_paths = git(unkilled_root, "ls-tree", "-r", "--name-only",
                      f"{unkilled_first['commit']}^{{tree}}").splitlines()
    assert tree_paths == other_paths
    if gap == "between-two-worktrees":
        # the worktree the kill spared is removed by the resumed run
        assert not (root / ".worktrees" / "w-left").exists()
        assert not (root / ".worktrees" / "w-right").exists()


def test_a4_stray_rerun_refuses_until_the_stray_moves(tmp_path, monkeypatch):
    """The refused mount is re-read from disk (WR-importer-4): with the
    stray still there the next run refuses again with the remedy, and the
    import never answers ``finished`` while the mount holds another tree."""
    root = legacy_project(tmp_path)

    def kill(*args, **kwargs):
        (root / ".factory" / "stray.md").write_text("stray\n", encoding="utf-8")
        monkeypatch.undo()
        raise KeyboardInterrupt("killed at the reset")

    monkeypatch.setattr(apply_mod, "_reset_mount", kill)
    with pytest.raises(KeyboardInterrupt):
        run(root, dry_run=False, auto_allow="off", now="2026-11-29T10:00:00")
    # the state moved on: tip the import commit, the mount still the tag
    with pytest.raises(ImportRefused) as refused:
        run(root, dry_run=False, auto_allow="off", now="2026-11-29T10:00:00")
    assert "untracked" in str(refused.value)
    assert (root / ".factory" / "stray.md").exists()
    (root / ".factory" / "stray.md").unlink()
    result = run(root, dry_run=False, auto_allow="off", now="2026-11-29T10:00:00")
    assert result["state"] == "finished"


def test_a4_before_the_switch_the_mount_is_untouched(tmp_path):
    root = legacy_project(tmp_path)
    tip = git(root, "rev-parse", "refs/heads/factory-artifacts")
    git(root, "update-ref", f"refs/tags/{TAG}", tip, "")
    from vsdd.state.mount import detect

    assert detect(root) == "legacy"


# --------------------------------------------------------------------- A5 ---


def test_a5_the_state_rows(tmp_path):
    from vsdd.state.imports.apply import _state_of
    from vsdd.state.imports.apply import _tag_sha as tag_of

    root = legacy_project(tmp_path)
    tip = git(root, "rev-parse", "refs/heads/factory-artifacts")
    assert _state_of(root, tip, "", "") == "legacy"
    git(root, "update-ref", f"refs/tags/{TAG}", tip, "")
    assert _state_of(root, tip, tag_of(root), "") == "tagged"
    commit = git(
        root, "commit-tree", git(root, "rev-parse", f"{tip}^{{tree}}"),
        "-p", tip, "--no-gpg-sign", "-m", IMPORT_SUBJECT,
    )
    git(root, "update-ref", "refs/heads/factory-artifacts", commit, tip)
    assert _state_of(root, commit, tag_of(root), commit) == "switched"
    # moved-on: a later state commit makes the import an ancestor
    later = git(root, "commit-tree", git(root, "rev-parse", f"{commit}^{{tree}}"),
                "-p", commit, "--no-gpg-sign", "-m", "factory: later work")
    git(root, "update-ref", "refs/heads/factory-artifacts", later, commit)
    assert _state_of(root, later, tag_of(root), commit) == "moved-on"


# --------------------------------------------------------------------- A6 ---


def test_a6_destructive_actions_carry_their_proofs(tmp_path):
    root = legacy_project(tmp_path)
    _import(root)
    tag, branch = _tags_and_heads(root)
    assert tag == git(root, "rev-parse", f"{branch}^")
    assert not (root / ".git" / "vsdd-import").exists()
    # a foreign work directory is refused, not removed
    stranger = root / ".git" / "vsdd-import"
    stranger.mkdir(exist_ok=True)
    (stranger / "owner.json").write_text('{"owner": "someone else"}')
    with pytest.raises(Exception) as exc:
        run(root, dry_run=False, auto_allow="off", now="2026-11-29T10:00:00")
    assert "move it aside" in str(exc.value)
    import shutil

    shutil.rmtree(stranger)


def test_a6_late_refusals_move_nothing(tmp_path, monkeypatch):
    """5.1's late refusals land before the switch: a configuration text
    that does not load is caught at the plan (WR-importer-15), and nothing
    moved -- no tag, no branch, no work directory."""
    from types import SimpleNamespace

    root = legacy_project(tmp_path)
    before_branch = git(root, "rev-parse", "refs/heads/factory-artifacts")

    def bad_detection(the_root, auto_allow=None):
        return SimpleNamespace(text="[caps\n", detected={}, undetected=[])

    monkeypatch.setattr(apply_mod.detection, "detect_and_render", bad_detection)
    with pytest.raises(ImportRefused) as refused:
        run(root, dry_run=False, auto_allow="off", now="2026-11-29T10:00:00")
    assert "configuration" in str(refused.value)
    assert git(root, "rev-parse", "refs/heads/factory-artifacts") == before_branch
    assert not git(root, "rev-parse", "--verify", "--quiet",
                   f"refs/tags/{TAG}", check=False).strip()
    assert not (root / ".git" / "vsdd-import").exists()


def test_a_ruleserror_is_an_internal_error_not_a_refusal(tmp_path, monkeypatch):
    """Plan 3.1 (WR-importer-C2-2): a crash of the planner is an internal
    error, not a refusal -- the applier relabels a failure to measure
    alone, so a broken conversion table keeps its class and the dispatcher
    prints the internal-error label."""
    import io

    from vsdd.cli import dispatch
    from vsdd.state.imports import plan as plan_mod
    from vsdd.state.imports import rules as rules_mod

    root = legacy_project(tmp_path)

    def broken(*args, **kwargs):
        raise rules_mod.RulesError("the table is broken")

    monkeypatch.setattr(plan_mod.rules, "classify", broken)
    with pytest.raises(rules_mod.RulesError):
        run(root, dry_run=True, auto_allow="off", now="2026-11-29T10:00:00")
    # through the dispatcher the label is the crash's own, never a refusal
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(root), "import", "--dry-run"], stdout=out, stderr=err,
        stdin_tty=True, environ={"HOME": str(tmp_path)},
    )
    assert code == 2
    assert "internal error: RulesError" in err.getvalue(), err.getvalue()
    assert "could not plan the conversion" not in err.getvalue(), err.getvalue()


def test_a6_the_reset_refusal_holds_the_state_for_the_resume(tmp_path, monkeypatch):
    """A refusal at the reset (5.3 b's proof) leaves the switched state
    standing: the tag, the stray file and the work directory all wait for
    the person, and the next run re-reads the mount (A4's stray leg)."""
    root = legacy_project(tmp_path)
    before_branch = git(root, "rev-parse", "refs/heads/factory-artifacts")
    original_reset = apply_mod._reset_mount

    def planting_reset(root_, tag_sha):
        (root_ / ".factory" / "stray.txt").write_text("stray\n")
        return original_reset(root_, tag_sha)

    monkeypatch.setattr(apply_mod, "_reset_mount", planting_reset)
    with pytest.raises(ImportRefused) as refused:
        run(root, dry_run=False, auto_allow="off", now="2026-11-29T10:00:00")
    assert "untracked" in str(refused.value)
    # the switch happened, the reset did not: the branch holds the import
    # commit, the tag the old tip, the stray and the work directory wait
    assert git(root, "rev-parse", "refs/heads/factory-artifacts") != before_branch
    tag = git(root, "rev-parse", "--verify", "--quiet", f"refs/tags/{TAG}", check=False)
    assert tag == before_branch
    assert (root / ".factory" / "stray.txt").exists()
    assert (root / ".git" / "vsdd-import" / "owner.json").exists()


def test_a6_a_branch_moved_between_the_read_and_the_switch_is_kept(tmp_path, monkeypatch):
    """5.3 a (WR-importer-11): the branch's update-ref carries the old
    value it read, so a branch another writer moved between the state read
    and the switch is never clobbered -- the run refuses and the other
    commit keeps the branch."""
    root = legacy_project(tmp_path)
    original_build = apply_mod._build
    moved = {}

    def moving_build(root_, prepared, tip, now):
        other = git(root_, "commit-tree", git(root_, "rev-parse", f"{tip}^{{tree}}"),
                    "--no-gpg-sign", "-m", "someone else's work")
        git(root_, "update-ref", "refs/heads/factory-artifacts", other, tip)
        moved["commit"] = other
        return original_build(root_, prepared, tip, now)

    monkeypatch.setattr(apply_mod, "_build", moving_build)
    with pytest.raises(ImportRefused) as refused:
        run(root, dry_run=False, auto_allow="off", now="2026-11-29T10:00:00")
    assert "git failed" in str(refused.value)
    assert moved["commit"]
    assert git(root, "rev-parse", "refs/heads/factory-artifacts") == moved["commit"]


def test_a6_an_edit_between_the_build_and_the_reset_is_kept(tmp_path, monkeypatch):
    """5.3 b's two diffs (WR-importer-11): a tracked mount file edited
    while the import runs makes the reset refuse, and the edit is kept."""
    root = legacy_project(tmp_path)
    original_reset = apply_mod._reset_mount

    def editing_reset(root_, tag_sha):
        tracked = root_ / ".factory" / "STATE.md"
        tracked.write_text(tracked.read_text() + "an edit worth keeping\n",
                           encoding="utf-8")
        return original_reset(root_, tag_sha)

    monkeypatch.setattr(apply_mod, "_reset_mount", editing_reset)
    with pytest.raises(ImportRefused) as refused:
        run(root, dry_run=False, auto_allow="off", now="2026-11-29T10:00:00")
    assert "git failed" in str(refused.value)
    kept = (root / ".factory" / "STATE.md").read_text()
    assert "an edit worth keeping" in kept


def test_a6_a_staged_edit_at_switched_refuses_without_a_reset_remedy(tmp_path, monkeypatch):
    """WR-importer-C1-1: a mount whose staged state is neither the archived
    tree nor the import's is refused with the staged paths named and a
    remedy that moves nothing -- never a reset to the tag."""
    root = legacy_project(tmp_path)
    original_reset = apply_mod._reset_mount

    def staging_reset(root_, tag_sha):
        tracked = root_ / ".factory" / "STATE.md"
        tracked.write_text(tracked.read_text() + "staged work\n", encoding="utf-8")
        git(root_ / ".factory", "add", "STATE.md")
        return original_reset(root_, tag_sha)

    monkeypatch.setattr(apply_mod, "_reset_mount", staging_reset)
    with pytest.raises(ImportRefused):
        run(root, dry_run=False, auto_allow="off", now="2026-11-29T10:00:00")
    # the staged work survives the refused run, and the next run refuses
    # naming it, pointing at git status, suggesting no reset
    assert "staged work" in (root / ".factory" / "STATE.md").read_text()
    with pytest.raises(ImportRefused) as refused:
        run(root, dry_run=False, auto_allow="off", now="2026-11-29T10:00:00")
    message = str(refused.value)
    assert "STATE.md" in message and "git -C .factory status" in message
    assert "reset --hard" not in message
    assert "staged work" in (root / ".factory" / "STATE.md").read_text()


def test_a6_store_refusals_name_their_record_before_the_switch(tmp_path, monkeypatch):
    """5.1's late refusals (WR-importer-11, WR-importer-15): a refusing
    store names its record, an unforeseen failure to measure refuses
    rather than crashing or half-moving, and git's own failure is named --
    in every case before the switch, nothing moved."""
    from vsdd.state.store import StoreRefused

    def prepared_root(name):
        root = legacy_project(tmp_path / name)
        return root, git(root, "rev-parse", "refs/heads/factory-artifacts")

    def nothing_moved(root, before_branch, *, tag=False, expect_no_work_dir=True):
        # the switch is the state branch's move: refused before it, the
        # branch keeps the commit it had; the archive tag stands only where
        # the refusal came after the tagging step, where it names the old tip
        tag_now = git(root, "rev-parse", "--verify", "--quiet",
                      f"refs/tags/{TAG}", check=False).strip()
        if tag:
            assert tag_now == before_branch
        else:
            assert not tag_now
        assert git(root, "rev-parse", "refs/heads/factory-artifacts") == before_branch
        if expect_no_work_dir:
            assert not (root / ".git" / "vsdd-import").exists()

    # a record over its cap: the baseline record refuses, naming itself
    root, before = prepared_root("leg-baseline")

    def refusing_create(*args, **kwargs):
        raise StoreRefused("over_cap", "the record is over its cap")

    monkeypatch.setattr(apply_mod.BL, "create", refusing_create)
    with pytest.raises(ImportRefused) as refused:
        run(root, dry_run=False, auto_allow="off", now="2026-11-29T10:00:00")
    assert "the baseline record" in str(refused.value)
    nothing_moved(root, before, tag=True, expect_no_work_dir=False)
    monkeypatch.undo()

    # request_new refuses: the change request is named
    root, before = prepared_root("leg-request")

    def refusing_request(*args, **kwargs):
        raise StoreRefused("over_cap", "too many stories")

    monkeypatch.setattr(apply_mod, "request_new", refusing_request)
    with pytest.raises(ImportRefused) as refused:
        run(root, dry_run=False, auto_allow="off", now="2026-11-29T10:00:00")
    assert "the change request" in str(refused.value)
    nothing_moved(root, before, tag=True, expect_no_work_dir=False)
    monkeypatch.undo()

    # detect_and_render raises: a refusal before the switch, naming it
    root, before = prepared_root("leg-detect")

    def raising_detection(the_root, auto_allow=None):
        raise RuntimeError("the detector exploded")

    monkeypatch.setattr(apply_mod.detection, "detect_and_render", raising_detection)
    with pytest.raises(ImportRefused) as refused:
        run(root, dry_run=False, auto_allow="off", now="2026-11-29T10:00:00")
    assert "the detector exploded" in str(refused.value)
    nothing_moved(root, before)
    monkeypatch.undo()

    # git fails: the failure is named, nothing moved
    root, before = prepared_root("leg-git")

    def failing_git(*args, **kwargs):
        raise apply_mod.GitError("git blew up", 128, "git blew up")

    monkeypatch.setattr(apply_mod, "run_git", failing_git)
    with pytest.raises(ImportRefused) as refused:
        run(root, dry_run=False, auto_allow="off", now="2026-11-29T10:00:00")
    assert "git blew up" in str(refused.value)
    nothing_moved(root, before)


def test_a_raw_and_binary_files_ride_whole(tmp_path):
    """WR-importer-1: the old state's bytes reach the new tree whole -- a
    PNG, a Latin-1 text and a CRLF file under design-system/ -- and a
    tracked symlink is named ``not_imported`` (5.1), not read as a file."""
    import os

    from vsdd.state.gitrun import git_bytes

    root = legacy_project(tmp_path)
    png = bytes(range(256)) * 4
    latin = "café naïve".encode("latin-1")
    crlf = b"buttons\r\ncolours: blue #00f\r\n"
    design = root / ".factory" / "design-system"
    design.mkdir()
    (design / "logo.png").write_bytes(png)
    (design / "notes.latin1").write_bytes(latin)
    (design / "style.css").write_bytes(crlf)
    os.symlink("colors.json", design / "linked")
    # check-in without the machine's newline conversion, so the state
    # branch holds the file as this test wrote it
    git(root / ".factory", "-c", "core.autocrlf=false", "add", "-A")
    git(root / ".factory", "commit", "-qm", "vsdd test: raw files")

    result = _import(root)
    assert result["state"] == "imported", result
    converted = {entry["to"] for entry in result["converted"]}
    for name in ("logo.png", "notes.latin1", "style.css"):
        assert f".factory/specs/ux/design-system/{name}" in converted
    assert "design-system/linked" in result["not_imported"]
    new_design = "specs/ux/design-system"  # the state branch's tree root
    assert git_bytes(root, "cat-file", "blob",
                     f"factory-artifacts:{new_design}/logo.png") == png
    assert git_bytes(root, "cat-file", "blob",
                     f"factory-artifacts:{new_design}/notes.latin1") == latin
    assert git_bytes(root, "cat-file", "blob",
                     f"factory-artifacts:{new_design}/style.css") == crlf


def test_a_the_planned_files_survive_global_ignores(tmp_path):
    """WR-importer-15: the add runs with the person's core.excludesFile
    silenced; an ignored planned file still reaches the commit."""
    ignore = tmp_path / "global-ignore"
    ignore.write_text("vault.md\n", encoding="utf-8")
    root = legacy_project(tmp_path)
    design = root / ".factory" / "design-system"
    design.mkdir()
    (design / "vault.md").write_text("hidden treasure\n", encoding="utf-8")
    git(root / ".factory", "add", "-A")
    git(root / ".factory", "commit", "-qm", "vsdd test: ignored file")
    # the person's excludesFile stands from here on: a later add of the
    # mount would skip the file the plan has already committed
    git(root, "config", "core.excludesFile", str(ignore))

    result = _import(root)
    assert result["state"] == "imported", result
    tree = git(root, "ls-tree", "-r", "--name-only", "refs/heads/factory-artifacts")
    assert "specs/ux/design-system/vault.md" in tree.splitlines()


def test_a_the_commit_carries_the_planned_bytes_whatever_git_reads(tmp_path):
    """WR-importer-15 part 4's class, closed: the commit's tree is built
    from the planned bytes with ``hash-object --no-filters``, so neither the
    receiving repository's ``info/exclude`` and ``info/attributes`` nor an
    ignore or attributes file among the planned files swallows a planned
    file or rewrites its bytes (a CRLF design-system file stays CRLF)."""
    root = legacy_project(tmp_path)
    design = root / ".factory" / "design-system"
    design.mkdir()
    crlf = b"buttons\r\ncolours: blue #00f\r\n"
    (design / "style.css").write_bytes(crlf)
    (design / "swept.css").write_text("body { }\n", encoding="utf-8")
    # check-in without the machine's newline conversion, so the state
    # branch holds the file as this test wrote it
    git(root / ".factory", "-c", "core.autocrlf=false", "add", "-A")
    git(root / ".factory", "commit", "-qm", "vsdd test: css files")
    # the .gitignore rides among the planned files, ignoring the css names
    # from its own directory on
    (design / ".gitignore").write_text("*.css\n", encoding="utf-8")
    (design / "hit.log").write_text("planned log\n", encoding="utf-8")
    git(root / ".factory", "-c", "core.autocrlf=false", "add", "-A")
    git(root / ".factory", "commit", "-qm", "vsdd test: planned bytes")
    # the receiving repository's exclude and attributes stand from here: the
    # person's rules for the commit the import makes
    exclude = root / ".git" / "info" / "exclude"
    exclude.parent.mkdir(parents=True, exist_ok=True)
    exclude.write_text("*.log\n", encoding="utf-8")
    (root / ".git" / "info" / "attributes").write_text("* text=auto\n", encoding="utf-8")

    result = _import(root)
    assert result["state"] == "imported", result
    tree = git(root, "ls-tree", "-r", "--name-only", "refs/heads/factory-artifacts")
    for planned in ("specs/ux/design-system/style.css",
                    "specs/ux/design-system/hit.log",
                    "specs/ux/design-system/swept.css",
                    "specs/ux/design-system/.gitignore"):
        assert planned in tree.splitlines(), (planned, tree)
    from vsdd.state.gitrun import git_bytes

    assert git_bytes(root, "cat-file", "blob",
                     "factory-artifacts:specs/ux/design-system/style.css") == crlf


# --------------------------------------------------------------------- A7 ---


def test_a7_clean_worktrees_removed_dirty_kept(tmp_path, monkeypatch):
    root = legacy_project(
        tmp_path, worktrees=("w-clean", "w-dirty", "with space é")
    )
    # the blocked check ran while every worktree was clean; the dirt appears
    # while the import runs, and its removal is kept (plan A7)
    (root / ".worktrees" / "w-dirty" / "late.md").write_text("uncommitted\n")
    # the locked worktree itself is clean: the lock alone keeps it
    # (WR-importer-11: with an untracked file it was kept as dirty, which
    # is vacuous)
    monkeypatch.setattr(
        apply_mod, "_uncommitted_of", lambda root: ([], False, False, [])
    )
    git(root, "worktree", "lock", str(root / ".worktrees" / "with space é"))
    removals = {"args": []}
    original_git = apply_mod.run_git

    def spying_git(*args, **kwargs):
        if len(args) > 2 and args[1] == "worktree" and args[2] == "remove":
            removals["args"].append(tuple(args))
        return original_git(*args, **kwargs)

    monkeypatch.setattr(apply_mod, "run_git", spying_git)
    result = run(root, dry_run=False, auto_allow="off", now="2026-11-29T10:00:00")
    actions = {Path(entry["path"]).name: entry for entry in result["worktrees"]}
    assert actions["w-clean"]["action"] == "removed"
    assert actions["w-dirty"]["action"] == "kept"
    assert "uncommitted" in actions["w-dirty"]["reason"]
    kept = actions["with space é"]
    assert kept["action"] == "kept" and "git worktree remove" in kept["reason"]
    # part 1: each row's branch value is the worktree's own branch
    # (WR-importer-5)
    assert actions["w-clean"]["branch"] == "story/w-clean"
    assert actions["w-dirty"]["branch"] == "story/w-dirty"
    assert kept["branch"] == "story/with-space-é"
    # 5.3 d: the removal is never forced (WR-importer-11)
    assert removals["args"]
    assert all("--force" not in call for call in removals["args"])
    # the branches stay
    assert git(root, "rev-parse", "--verify", "--quiet", "refs/heads/story/w-clean",
               check=False).strip()


def test_a7_a_nested_worktree_is_neither_listed_nor_removed(tmp_path):
    """5.3 d's part 4 (WR-importer-5): candidates are the direct children of
    ``<root>/.worktrees`` -- a worktree deeper down is no candidate, so it
    is neither listed nor removed."""
    root = legacy_project(tmp_path, worktrees=("w-direct",))
    deep = root / ".worktrees" / "a" / "b"
    deep.parent.mkdir(parents=True, exist_ok=True)
    git(root, "worktree", "add", "-b", "story/deep", str(deep), "develop")
    result = run(root, dry_run=False, auto_allow="off", now="2026-11-29T10:00:00")
    assert result["state"] == "imported", result
    listed = {entry["path"] for entry in result["worktrees"]}
    assert str(deep) not in listed
    assert deep.exists() and (deep / ".git").exists()
    assert git(root, "rev-parse", "--verify", "--quiet", "refs/heads/story/deep",
               check=False).strip()


def test_a7_dry_run_would_remove(tmp_path):
    root = legacy_project(tmp_path, worktrees=("w-one",))
    result = run(root, dry_run=True, auto_allow="off", now="2026-11-29T10:00:00")
    assert result["worktrees"][0]["action"] == "would_remove"


def test_a7_a_hand_deleted_worktree_is_prunable_kept(tmp_path):
    """WR-importer-5: a story worktree whose directory someone deleted by
    hand is listed `kept` with the prune remedy; neither the dry run nor
    the import stops, and the import never enters the dead tree."""
    import shutil as shutil_mod

    root = legacy_project(tmp_path, worktrees=("w-doomed",))
    shutil_mod.rmtree(root / ".worktrees" / "w-doomed")
    dry = run(root, dry_run=True, auto_allow="off", now="2026-11-29T10:00:00")
    row = dry["worktrees"][0]
    assert row["action"] == "kept" and "git worktree prune" in row["reason"]
    result = run(root, dry_run=False, auto_allow="off", now="2026-11-29T10:00:00")
    assert result["state"] == "imported"
    kept = result["worktrees"][0]
    assert kept["action"] == "kept" and "git worktree prune" in kept["reason"]


# --------------------------------------------------------------------- A8 ---


def test_a8_a_held_flush_lock_refuses_and_nothing_changes(tmp_path):
    import threading
    import time

    from vsdd.state.store import locked

    root = legacy_project(tmp_path)
    before = git(root, "rev-parse", "refs/heads/factory-artifacts")
    released = threading.Event()

    def hold():
        with locked(root, "flush.lock"):
            released.set()
            time.sleep(5.0)

    worker = threading.Thread(target=hold)
    worker.start()
    released.wait(2.0)
    with pytest.raises(ImportRefused) as held:
        run(root, dry_run=True, auto_allow="off", now="2026-11-29T10:00:00")
    assert "busy" in str(held.value)
    worker.join(10.0)
    assert git(root, "rev-parse", "refs/heads/factory-artifacts") == before
    result = run(root, dry_run=True, auto_allow="off", now="2026-11-29T10:00:00")
    assert result["state"] == "planned"


# ---------------------------------------------------- the guards of the mount --


def _never_running_git(monkeypatch):
    """A run_git that records every call and runs nothing: the mount guards
    must refuse before any git of their own, for git in a plain .factory
    reads the parent repository (WR-importer-C1-3). The remotes' read joins
    the stub with its empty answer, so no git of the refusal runs at all
    (widen-importer-r4-C2-1)."""
    calls = []

    def spy(*args, **kwargs):
        calls.append(args)
        return ""

    monkeypatch.setattr(apply_mod, "run_git", spy)
    monkeypatch.setattr(apply_mod, "state_remotes", lambda root: [])
    return calls


def _guard_refusal(at_phrase):
    """The general refusal the guards raise when git answers nothing
    (WR-importer-C1-3, the ruling of round 5): the facts it read, no command."""
    return (
        "the old state is not mounted at .factory "
        f"({at_phrase}; git lists no worktree on the state branch)"
    )


_MOUNT_GUARDS = (
    # (name, call, the message the guard raises)
    (
        "mount-index-at",
        lambda root: apply_mod._mount_index_at(root, "0" * 40),
        lambda root: (
            _guard_refusal("a directory without a .git entry stands at .factory") if (
                os.path.lexists(root / ".factory"))
            else _guard_refusal("nothing stands at .factory")
        ),
    ),
    (
        "staged-paths",
        lambda root: apply_mod._staged_paths(root / ".factory"),
        lambda root: (
            _guard_refusal("a directory without a .git entry stands at .factory") if (
                os.path.lexists(root / ".factory"))
            else _guard_refusal("nothing stands at .factory")
        ),
    ),
    (
        "reset-mount",
        lambda root: apply_mod._reset_mount(root, "0" * 40),
        lambda root: (
            _guard_refusal("a directory without a .git entry stands at .factory") if (
                os.path.lexists(root / ".factory"))
            else _guard_refusal("nothing stands at .factory")
        ),
    ),
)


@pytest.mark.parametrize("plain", [False, True], ids=["absent", "plain"])
@pytest.mark.parametrize("row", _MOUNT_GUARDS, ids=lambda row: row[0])
def test_a9_a_mount_guard_refuses_without_a_worktree_and_runs_no_git(
    tmp_path, monkeypatch, row, plain
):
    """Each guard of the applier -- _mount_index_at, _staged_paths and
    _reset_mount -- refuses on a root whose .factory is absent or a plain
    directory, with the general refusal (git's lists answer nothing here),
    and never runs git in the mount: dropped, the guard would run git in the
    parent repository or in a foreign branch's worktree (WR-importer-C1-3)."""
    root = tmp_path / "proj"
    root.mkdir()
    if plain:
        (root / ".factory").mkdir()
    calls = _never_running_git(monkeypatch)
    with pytest.raises(ImportRefused) as exc:
        row[1](root)
    assert row[2](root) in str(exc.value)
    # the reads the refusal makes run in the root, never in the mount
    assert all(args[0] == root for args in calls), [
        (args[0],) for args in calls
    ]


# --------------------------------- the registration-shaped mounts (a) and (c) --

def _shape_foreign_worktree(root):
    """Part (a) of the check: ``.factory`` registered to a worktree of
    another branch, its work sitting there."""
    import shutil as shutil_mod

    shutil_mod.rmtree(root / ".factory")
    git(root, "worktree", "prune")
    git(root, "branch", "other", "develop")
    git(root, "worktree", "add", "-q", str(root / ".factory"), "other")


def _shape_stale_pointer(root):
    """Part (c) of the check: the registration pruned by hand, the
    ``.git`` pointer left in place; every git read of the mount dies
    there."""
    import shutil as shutil_mod

    registrations = root / ".git" / "worktrees"
    names = sorted(entry.name for entry in registrations.iterdir())
    shutil_mod.rmtree(registrations / names[0])


_SHAPES_AC = (
    # the ruling's fifth check: a foreign worktree at the path takes the one
    # general refusal -- no command names its branch any more
    ("foreign-worktree", _shape_foreign_worktree, "a directory with a .git entry"),
    # the ruling of round 5: a stale pointer takes the general refusal, which
    # never moves a directory whose .git entry git's list does not name
    ("stale-pointer", _shape_stale_pointer, "a directory with a .git entry"),
)

_MOUNT_SITES = (
    ("prove-before-the-lock",
     lambda root: apply_mod._prove_before_the_lock(root, dry_run=True),
     "refusal"),
    ("mount-index-at",
     lambda root: apply_mod._mount_index_at(root, "0" * 40),
     "refusal"),
    ("staged-paths",
     lambda root: apply_mod._staged_paths(root / ".factory"),
     "refusal"),
    ("uncommitted-of",
     lambda root: apply_mod._uncommitted_of(root),
     "result"),
    ("reset-mount",
     lambda root: apply_mod._reset_mount(root, "0" * 40),
     "refusal"),
)


@pytest.mark.parametrize("shape, make_shape, word", _SHAPES_AC)
@pytest.mark.parametrize("site, call, kind", _MOUNT_SITES)
def test_a9_each_site_judges_the_mount_by_its_registration(
    tmp_path, monkeypatch, site, call, kind, shape, make_shape, word
):
    """Each of the five mount sites of the applier judges the mount by the
    registration git records, never by a file under .factory
    (WR-importer-C1-3): on a foreign or stale mount every site refuses (the
    uncommitted check reads nothing of the mount), with the mount's message,
    and no site runs git in the mount -- there a foreign branch's tree or a
    dead pointer would be read as the state's."""
    root = legacy_project(tmp_path)
    make_shape(root)
    seen = []
    real_git = apply_mod.run_git

    def recording_git(*args, **kwargs):
        seen.append(args)
        return real_git(*args, **kwargs)

    monkeypatch.setattr(apply_mod, "run_git", recording_git)
    if kind == "result":
        assert call(root) == ([], False, False, []), (site, shape)
    else:
        with pytest.raises(ImportRefused) as exc:
            call(root)
        assert word in str(exc.value), (site, shape, str(exc.value))
    assert all(
        Path(args[0]) != root / ".factory" for args in seen
    ), [(args[0],) for args in seen]

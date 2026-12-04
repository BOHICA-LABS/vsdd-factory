"""The lock check of ``vsdd validate`` (plan artifacts-rule 3.2, ``v::``):
the nine hand cases of D5's table, the clean tree of a8, ``vsdd new`` under
the lock (b8's new half), and the unmeasurable cases of D6 and 5.1."""

from __future__ import annotations

import json


import tests.hooks.artifacts_rule_support as support
import tests.unit.state_fixtures as fx
from tests.unit.test_catalogue_validate import BIN

PRD = ".factory/specs/product/prd.md"
CONVENTIONS = ".factory/specs/architecture/conventions.md"
ADR_OK = ".factory/specs/architecture/decisions/ADR-001.md"
STORY = ".factory/stories/E-7/S-7.01.md"


def vsdd(root, *args):
    import subprocess

    done = subprocess.run(
        [str(BIN), "-C", str(root), *args, "--json"], capture_output=True, text=True
    )
    payload = json.loads(done.stdout) if done.stdout.strip() else {}
    return done.returncode, payload


def problems(payload, code=None, path=None):
    found = payload.get("data", payload).get("problems", [])
    if code is not None:
        found = [p for p in found if p["code"] == code]
    if path is not None:
        found = [p for p in found if p["path"] == path]
    return found


def locked_project(tmp_path, *, name="locked"):
    """A project whose specification is approved over committed files: the
    committed base ``validate``'s git reads measure against."""
    root = fx.make_project(tmp_path / name)
    support.frozen_states(root)
    support.deliver(root)
    support.prove(root)
    fx.approve_spec(root, accepted=("ADR-001",))
    fx.git(root / ".factory", "add", "-A")
    fx.git(
        root / ".factory",
        "-c", "user.name=Factory Test",
        "-c", "user.email=factory@example.test",
        "commit", "-qm", "factory: the approval",
    )
    return root


def test_v_clean(tmp_path):
    """a8: a locked tree nobody changed is clean in every mode."""
    root = locked_project(tmp_path)
    code, payload = vsdd(root, "validate")
    assert code == 0, payload
    code, payload = vsdd(root, "validate", "--changed")
    assert code == 0, payload
    code, payload = vsdd(root, "validate", PRD)
    assert code == 0, payload


def test_v_new_under_amendment(tmp_path):
    """a8: under a live amendment ``vsdd new`` stamps; with no cycle open the
    guidance file is stampable too (b8's refusal is the open cycle)."""
    root = locked_project(tmp_path)
    support.amending(root)
    code, payload = vsdd(root, "new", "adr", "title=x")
    assert code == 0, payload
    # no cycle open: the guidance file stamps once its old copy is gone
    support.close_cycle(root)
    (root / ".factory/specs/architecture/review-rules.md").unlink()
    code, payload = vsdd(root, "new", "review-rules")
    assert code == 0, payload


def test_v_new_refused(tmp_path):
    """b8: ``vsdd new`` of a guidance file with a cycle open is refused,
    exit 2."""
    root = locked_project(tmp_path)
    import subprocess

    (root / ".factory/specs/architecture/conventions.md").unlink()
    done = subprocess.run(
        [str(BIN), "-C", str(root), "new", "project-conventions"],
        capture_output=True,
        text=True,
    )
    assert done.returncode == 2, done.stdout + done.stderr
    assert "guidance is locked" in done.stdout + done.stderr


def test_v_tree(tmp_path):
    """D5, by hand, locked unless said."""
    # (1) nothing changed: none.
    root = locked_project(tmp_path, name="t1")
    code, payload = vsdd(root, "validate")
    assert code == 0, payload
    assert problems(payload, "artifact_frozen") == []

    # (2) prd.md edited: one, on it.
    (root / PRD).write_text("---\ntitle: Requirements\nstatus: draft\n---\n\nEdited.\n", encoding="utf-8")
    code, payload = vsdd(root, "validate")
    hits = problems(payload, "artifact_frozen", PRD)
    assert code == 1 and len(hits) == 1, payload
    assert "differs from the last state commit" in hits[0]["message"]

    # (3) a new contract, untracked: one.
    root = locked_project(tmp_path, name="t3")
    contract = ".factory/specs/product/contracts/2.03/BC-2.03.002.md"
    (root / contract).write_text("# BC\n", encoding="utf-8")
    code, payload = vsdd(root, "validate")
    assert code == 1 and problems(payload, "artifact_frozen", contract), payload

    # (4) written, approved, never flushed: none — the set is as approved.
    root = locked_project(tmp_path, name="t4")
    (root / PRD).write_text("---\ntitle: Requirements\nstatus: draft\n---\n\nEdited.\n", encoding="utf-8")
    fx.approve_spec(root, accepted=("ADR-001",))
    code, payload = vsdd(root, "validate")
    assert code == 0, payload

    # (5) edited, flushed, whole tree: one at .factory/specs; with
    # --changed: none.
    root = locked_project(tmp_path, name="t5")
    (root / PRD).write_text("---\ntitle: Requirements\nstatus: draft\n---\n\nEdited.\n", encoding="utf-8")
    fx.git(root / ".factory", "add", "-A")
    fx.git(
        root / ".factory",
        "-c", "user.name=Factory Test",
        "-c", "user.email=factory@example.test",
        "commit", "-qm", "factory: the edit",
    )
    code, payload = vsdd(root, "validate")
    assert code == 1, payload
    stale = problems(payload, "artifact_frozen", ".factory/specs")
    assert len(stale) == 1, payload
    assert "changed after" in stale[0]["message"]
    code, payload = vsdd(root, "validate", "--changed")
    assert code == 0, payload

    # (6) a done story edited: one.
    root = locked_project(tmp_path, name="t6")
    (root / STORY).write_text("---\nid: x\n---\n\nEdited story.\n", encoding="utf-8")
    code, payload = vsdd(root, "validate")
    assert code == 1 and problems(payload, "artifact_frozen", STORY), payload

    # (7) conventions.md edited: one while a cycle is open, none closed.
    root = locked_project(tmp_path, name="t7")
    (root / CONVENTIONS).write_text("---\ntitle: C\n---\n\nEdited.\n", encoding="utf-8")
    code, payload = vsdd(root, "validate")
    assert code == 1 and problems(payload, "artifact_frozen", CONVENTIONS), payload
    support.close_cycle(root)
    code, payload = vsdd(root, "validate")
    assert code == 0, payload

    # (8) amendment live: prd.md edited: none; an accepted ADR: one.
    root = locked_project(tmp_path, name="t8")
    support.amending(root)
    (root / PRD).write_text("---\ntitle: Requirements\nstatus: draft\n---\n\nEdited.\n", encoding="utf-8")
    (root / ADR_OK).write_text("---\nid: \"ADR-001\"\ntitle: Edited\n---\n\nEdited.\n", encoding="utf-8")
    code, payload = vsdd(root, "validate")
    assert code == 1, payload
    assert problems(payload, "artifact_frozen", PRD) == []
    assert problems(payload, "artifact_frozen", ADR_OK), payload

    # (9) PATH of an unchanged frozen file while another changed: none.
    root = locked_project(tmp_path, name="t9")
    (root / PRD).write_text("---\ntitle: Requirements\nstatus: draft\n---\n\nEdited.\n", encoding="utf-8")
    code, payload = vsdd(root, "validate", ADR_OK)
    assert code == 0, payload


def test_v_unplaced_stem_keeps_the_other_rows(tmp_path):
    """WR-artifacts-rule-C2-2: a path whose stem no record can carry is no
    whole-tree refusal — its id_mismatch stands, the other changed paths are
    weighed still, and no lock_unreadable is answered. The unplaced stem's
    guidance and set locks are weighed too: the tilted ADR sits in a locked
    specification set, whose row the path takes."""
    root = locked_project(tmp_path)
    tilted = ".factory/specs/architecture/decisions/ADR-0~2.md"
    (root / tilted).write_text("---\nid: x\n---\n\nx\n", encoding="utf-8")
    (root / PRD).write_text("---\ntitle: Requirements\nstatus: draft\n---\n\nEdited.\n", encoding="utf-8")
    code, payload = vsdd(root, "validate")
    assert code == 1, payload
    assert problems(payload, "id_mismatch", tilted), payload
    assert problems(payload, "artifact_frozen", PRD), payload
    hits = problems(payload, "artifact_frozen", tilted)
    assert len(hits) == 1, payload
    assert "the specification is approved and locked" in hits[0]["message"], payload
    assert problems(payload, "lock_unreadable") == [], payload


def test_v_unanswered_cell_keeps_the_one_lock_unreadable(tmp_path):
    """WR-artifacts-rule-C2-2: a lock cell nothing answers for keeps the
    whole-tree refusal — one lock_unreadable, naming the path whose lock
    was being measured and the cell (WR-flags-core-F1-1) — where weighing
    the path as unlocked would silence it. The stand-in is a fixture row of
    its own, itself removed in the end: the real [flag] row ships its own
    answered cell now (the widening's flags-core), so a row named flag
    would answer and silence the refusal, and no real row is ever deleted
    from the cached registry (widen-flags-core-r3-C1-1)."""
    from vsdd.globs import glob_regex
    from vsdd.state import artifact_lock
    from vsdd.state import artifacts as A

    root = locked_project(tmp_path)
    registry_ = A.registry()
    registry_.kinds["probe-unanswered"] = A.Kind(
        name="probe-unanswered",
        raw={},
        patterns=(glob_regex(".factory/probes/**"),),
        raw_glob=".factory/probes/**",
        lock="retired",
    )
    try:
        (root / ".factory/probes").mkdir()
        (root / ".factory/probes/P-1.md").write_text("x\n", encoding="utf-8")
        found = artifact_lock.tree_problems(root, None, condition="ready")
    finally:
        del registry_.kinds["probe-unanswered"]
    assert len(found) == 1, found
    assert found[0].code == "lock_unreadable", found
    assert found[0].rel == ".factory/probes/P-1.md", found
    assert "the lock of .factory/probes/P-1.md cannot be read" in found[0].message, found
    assert "retired" in found[0].message, found


def test_v_deleted_done_story_is_weighed(tmp_path):
    """WB-artifacts-rule-4: a done story deleted behind the hook is weighed
    by the tree check, its deletion a D record of git status — in the
    whole-tree run and under ``--changed`` alike."""
    root = locked_project(tmp_path)
    (root / STORY).unlink()
    code, payload = vsdd(root, "validate")
    assert code == 1, payload
    hits = problems(payload, "artifact_frozen", STORY)
    assert len(hits) == 1, payload
    assert "differs from the last state commit" in hits[0]["message"]
    code, payload = vsdd(root, "validate", "--changed")
    assert code == 1, payload
    hits = problems(payload, "artifact_frozen", STORY)
    assert len(hits) == 1, payload
    assert "differs from the last state commit" in hits[0]["message"], payload


def test_v_changed_paths_answer_deletions_when_asked(tmp_path):
    """The D records of git status answer ``changed_paths`` only when the
    keyword asks for them (WB-artifacts-rule-4): the content checks keep the
    default, and the lock check of ``validate`` asks."""
    from vsdd.state import artifacts

    root = locked_project(tmp_path)
    (root / STORY).unlink()
    assert not any(p.endswith("S-7.01.md") for p in artifacts.changed_paths(root))
    assert any(p.endswith("S-7.01.md") for p in artifacts.changed_paths(root, deletions=True))


def test_v_deleted_set_file_is_no_committed_change(tmp_path):
    """fix-artifacts-rule-C1-1: a set file deleted and not flushed stands
    among the changed paths, so the whole-tree row at .factory/specs — whose
    sentence says the change is committed — is not added."""
    root = locked_project(tmp_path)
    (root / PRD).unlink()
    code, payload = vsdd(root, "validate")
    assert code == 1, payload
    hits = problems(payload, "artifact_frozen", PRD)
    assert len(hits) == 1, payload
    assert problems(payload, "artifact_frozen", ".factory/specs") == [], payload


def test_v_unmounted(tmp_path):
    """D6: no mount, no measure — one lock_unreadable error, exit 1."""
    root = locked_project(tmp_path)
    gitfile = root / ".factory" / ".git"
    saved = tmp_path / "gitfile.bak"
    gitfile.rename(saved)
    code, payload = vsdd(root, "validate")
    saved.rename(gitfile)
    hits = problems(payload, "lock_unreadable")
    assert code == 1, payload
    assert len(hits) == 1, payload


def test_v_corrupt(tmp_path):
    """5.1: a corrupt decision record and a corrupt lock file are
    lock_unreadable, exit 1."""
    root = locked_project(tmp_path)
    (root / PRD).write_text("---\ntitle: Requirements\nstatus: draft\n---\n\nEdited.\n", encoding="utf-8")
    decision = root / ".factory/cycles/product-1/decisions/spec.json"
    saved = decision.read_bytes()
    decision.write_text("{ not json", encoding="utf-8")
    code, payload = vsdd(root, "validate")
    decision.write_bytes(saved)
    assert code == 1, payload
    assert problems(payload, "lock_unreadable"), payload
    lock = root / ".factory/local/lock.json"
    support.amending(root)  # a live run, so the lock file is on the read path
    lock.write_text("{ not json", encoding="utf-8")
    code, payload = vsdd(root, "validate")
    assert code == 1, payload
    assert problems(payload, "lock_unreadable"), payload


def test_v_store_busy(tmp_path, monkeypatch):
    """5.1: a predicate's StoreError of any kind — StoreBusy among them —
    is one lock_unreadable, never a crash of the command (plan 5.1's row
    and 3.2's contract; WR-artifacts-rule-10)."""
    from vsdd.state import artifact_lock, decisions
    from vsdd.state.store import StoreBusy

    root = locked_project(tmp_path)
    (root / STORY).write_text("---\nid: x\n---\n\nEdited story.\n", encoding="utf-8")

    def held(*args, **kwargs):
        raise StoreBusy("busy", "the record store is held by another process")

    monkeypatch.setattr(decisions, "artifact_locked", held)
    found = artifact_lock.tree_problems(root, None, condition="ready")
    assert len(found) == 1, found
    assert found[0].code == "lock_unreadable"
    assert "held by another process" in found[0].message
    # the whole-tree stale row reads the decision too: same answer
    monkeypatch.setattr(decisions, "artifact_locked", lambda *a, **k: False)
    monkeypatch.setattr(decisions, "spec_locked", held)
    found = artifact_lock.tree_problems(root, None, condition="ready")
    assert len(found) == 1 and found[0].code == "lock_unreadable", found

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

"""The registry ties and the views (plan widen/wave-3/spike-walled 7, ``p``):
the kind at its second place, the classes, and what ``list``, ``refs``,
``path`` and ``validate`` answer with a walled entry on disk."""

from __future__ import annotations

import json

from tests.unit import _repo
from tests.unit import test_registers_spikes_support as sup

from tests.unit.test_spike_walled_support import WALLED_REL
WAL_REL = WALLED_REL
PUB_REL = ".factory/spikes"

PO = "vsdd-factory:product-owner"


def test_second_place(tmp_path):
    """Fact 2 and the tie of 4: the kind reads a walled file, its classes are
    holdout-evaluations and holdout, and ``_spikes`` is no cycle id while
    ``spikes`` is one."""
    from vsdd.state import artifacts
    from vsdd.state import cycles
    from vsdd.hooks import paths as paths_mod

    root = _repo.make_project(tmp_path)
    from vsdd.hooks.model import _HookProject

    project = _HookProject.build(str(root), {"HOME": str(tmp_path)})
    assert project is not None
    kind = artifacts.kind_of(f"{WAL_REL}/SP-001.md")
    assert kind == "spike-ledger-entry"
    classes = paths_mod.classes_of(
        str(root / WAL_REL / "SP-001.md"), project, where=str(root))
    assert "holdout-evaluations" in classes and "holdout" in classes
    assert not cycles.CYCLE_ID_RE.fullmatch("_spikes")
    assert cycles.CYCLE_ID_RE.fullmatch("spikes")


def test_identity(tmp_path):
    """A walled file whose id matches is valid by the real ``check_text``; a
    walled file carrying another id is ``id_mismatch``; every other kind with
    an ``id`` cell — the flag kind among them — derives no second place."""
    from vsdd.config import load
    from vsdd.state import artifacts
    from tests.unit.test_registers_spikes_ledger import entry_of
    from tests.unit.test_registers_spikes_support import write_entry
    from vsdd.state import spikes as spikes_lib

    root = _repo.make_project(tmp_path)
    config = load(root / ".factory" / "factory.toml")
    entry = entry_of(root, id="SP-001", asker_type=PO,
                     read_deny=["holdout", "reviews", "runs", "outside"],
                     path=f"{WAL_REL}/SP-001.md")
    text = spikes_lib.render_entry(entry)
    write_entry(root, dict(entry))
    assert artifacts.check_text(f"{WAL_REL}/SP-001.md", text, config=config) == []
    # the second place, the wrong id: SP-002's frontmatter in SP-001's file
    wrong = dict(entry, id="SP-002")
    problems = artifacts.check_text(
        f"{WAL_REL}/SP-001.md", spikes_lib.render_entry(wrong), config=config)
    assert any(p.code == "id_mismatch" for p in problems), problems
    # no other kind has two alternatives: the flag kind among them
    registry = artifacts.registry()
    kinds = registry.kinds
    alternates = [name for name, kind in kinds.items()
                  if kind.alternate_rels(_sample_id(name, kind)) ]
    assert alternates == ["spike-ledger-entry"]
    assert kinds["flag"].alternate_rels("x") == ()


def _sample_id(name, kind):
    """One identifier that matches the kind's id cell, for the kinds that
    have one."""
    if kind.id_re is None:
        return "x"
    for sample in ("SP-001", f"{name}-001", "X-001", "S-9.01", "E-7", "HS-001",
                   "flag:x", "x"):
        if kind.id_re.fullmatch(sample):
            return sample
    return sample


def test_walled_dir_is_the_registry_cell():
    """The tie of 4: ``WALLED_DIR`` is the second place the kind's glob cell
    derives for an identifier, read from the registry — the constant and the
    cell are one spelling, neither typed beside the other."""
    from vsdd.state import artifacts
    from vsdd.state import spikes as spikes_lib

    kind = artifacts.registry().kinds["spike-ledger-entry"]
    alternates = kind.alternate_rels("SP-001")
    assert len(alternates) == 1, alternates
    derived = alternates[0][: -len("/SP-001.md")]
    assert derived == spikes_lib.WALLED_DIR == WALLED_REL


def test_views(tmp_path):
    """O5, D6: ``list spike-ledger-entry --json`` holds both ids and no
    question text; ``refs`` hides the walled target without the flag and
    names it with it; ``path`` answers the first place only; ``validate`` is
    clean."""
    root = _repo.make_project(tmp_path)
    code, walled, _ = sup.open_step(root, key="story/S-9.01/implement.1",
                                    agent_type=PO)
    assert code == 0, walled
    question = "Does the fold hold?"
    code2, public, _ = sup.open_step(root, question="A public question",
                                     key="story/S-9.01/implement.2")
    assert code2 == 0, public
    walled_id = walled["entry"]["id"]
    public_id = public["entry"]["id"]
    # list --json holds both ids and no question of the walled entry
    code3, listed = sup.spike(root, "list", "spike-ledger-entry", "--json")
    assert code3 == 0, listed
    text = json.dumps(listed)
    assert walled_id in text and public_id in text
    assert question not in text and "MARK-less question" not in text
    # refs hides the walled entry: without the flag the id reads as unknown,
    # with it the walled file is the target
    code4, refs = sup.spike(root, "refs", walled_id, "--json")
    assert refs.get("targets") == [] and refs.get("links") == [], refs
    code5, refs_walled = sup.spike(root, "refs", walled_id, "--include-walled", "--json")
    assert code5 == 0, refs_walled
    assert any(f"{WAL_REL}/{walled_id}.md" == row.get("path")
               for row in refs_walled.get("targets", [])), refs_walled
    # path answers the first place only: a walled id is no path of its own
    code6, path_reply = sup.spike(root, "path", walled_id, "--json")
    assert code6 == 1, path_reply
    code7, path_public = sup.spike(root, "path", public_id, "--json")
    assert code7 == 0, path_public
    assert path_public.get("path", "").startswith(PUB_REL)
    # the project validates with the walled file on disk
    code8, validated = sup.spike(root, "validate", "--json")
    assert code8 == 0, validated


def test_carrier(tmp_path):
    """p::carrier: with a walled entry standing, for every row but the spike
    row, the wall on and off, the project's carrier of walled worktrees is
    ``()`` exactly where the relaxed row does not deny ``holdout``, and the
    spike row's caller keeps the worktree of the entry that names its agent
    id; the state code's ``classes_of`` answers no ``holdout``. Breaks: the
    raw row judged instead of the relaxed one; ``_classify`` reading the
    ledger."""
    import subprocess

    from tests.unit.test_registers_spikes_ledger import entry_of
    from vsdd.hooks import paths as paths_mod
    from vsdd.hooks import policy
    from vsdd.hooks.model import _HookProject, _relaxed_row, _wall_stands
    from vsdd.project import Project
    from vsdd.state import spikes as spikes_lib
    from vsdd.state.store import write_via_tmp

    root = _repo.make_project(tmp_path)
    head = subprocess.run(["git", "-C", str(root), "rev-parse", "develop"],
                          capture_output=True, text=True).stdout.strip()
    worktree = root / ".claude" / "worktrees" / "kept-carrier"
    subprocess.run(["git", "-C", str(root), "worktree", "add", "-q", "-b",
                    "kept/carrier", str(worktree), head], capture_output=True)
    (root / WAL_REL).mkdir(parents=True, exist_ok=True)
    entry = entry_of(root, id="SP-001", asker_type=PO,
                     read_deny=["holdout", "reviews", "runs", "outside"],
                     agent="a-own-runner",
                     worktree=".claude/worktrees/kept-carrier",
                     path=f"{WAL_REL}/SP-001.md")
    write_via_tmp(root / entry["path"],
                  spikes_lib.render_entry(entry).encode("utf-8"))

    def build(agent_type, agent_id=""):
        return _HookProject.build(str(root), {"HOME": str(root.parent)},
                                  agent_type=agent_type, agent_id=agent_id,
                                  cwd=str(root))

    for agent_type in ("main", "vsdd-factory:implementer",
                       "vsdd-factory:scenario-reviewer",
                       "vsdd-factory:product-owner"):
        project = build(agent_type)
        relaxed = _relaxed_row(policy.tables().row(agent_type),
                               lambda: _wall_stands(project))
        denies = "holdout" in (relaxed.get("read_deny") or ())
        if denies:
            assert project.walled_worktrees, agent_type
            assert project.walled_worktrees[0][1] == "SP-001", agent_type
        else:
            assert project.walled_worktrees == (), agent_type
    # the wall off relaxes the main row's: the carrier is () with it off,
    # non-empty with it on — the relaxed row is the one judged
    _repo.set_keys(root, "hooks", main_session_wall=False)
    off = build("main")
    assert off.walled_worktrees == (), off.walled_worktrees
    _repo.set_keys(root, "hooks", main_session_wall=True)
    assert build("main").walled_worktrees, "wall on: main denies holdout"
    # the spike row's own runner keeps the worktree the entry names
    assert build("vsdd-factory:spike-runner", "a-own-runner").walled_worktrees == ()
    other = build("vsdd-factory:spike-runner", "a-other-runner").walled_worktrees
    assert other and other[0][1] == "SP-001", other
    # the state code's reading answers no holdout: a project that carries no
    # walled worktrees holds no root, so no path classifies as holdout —
    # although the ledger's walled entry stands on disk. The reader's own
    # project is the product-owner's, whose row reads holdout, so its
    # carrier is empty
    plain = Project(root=root, state_dir=root / ".factory", worktree=None,
                    branch=None)
    assert paths_mod.walled_roots(plain) == ()
    assert paths_mod.walled_at(worktree / "secret.md", plain) is None
    classes = paths_mod.classes_of(
        str(worktree / "secret.md"), build("vsdd-factory:product-owner"),
        where=str(root))
    assert "holdout" not in classes, classes


def test_carrier_row_fault(tmp_path, monkeypatch):
    """A fault of the wall row reads as the empty carrier: the property
    answers ``()`` and keeps the answer. Break: the fault raised to the
    rule."""
    from vsdd.hooks import policy as policy_lib
    from vsdd.hooks.model import _HookProject

    root = _repo.make_project(tmp_path)
    project = _HookProject.build(str(root), {"HOME": str(tmp_path)},
                                 agent_type="vsdd-factory:implementer")

    def boom():
        raise RuntimeError("the row cannot be read")

    monkeypatch.setattr(policy_lib, "tables", boom)
    assert project.walled_worktrees == ()
    assert "walled_worktrees" in project._cache


def test_walled_roots_carrier_shapes(tmp_path):
    """``walled_roots`` answers the carrier only when it is a tuple: a
    carrier of any other shape is no carrier and answers ``()`` — not the
    fail-closed enumeration — and so does a project that carries no
    attribute at all. Break: the shape test removed."""
    from types import SimpleNamespace

    from vsdd.hooks import paths as paths_mod

    root = _repo.make_project(tmp_path)
    (root / ".claude" / "worktrees" / "kept-shape").mkdir(parents=True)
    odd = SimpleNamespace(root=str(root), walled_worktrees=["kept", "shapes"])
    assert paths_mod.walled_roots(odd) == ()
    assert paths_mod.walled_roots(SimpleNamespace(root=str(root))) == ()


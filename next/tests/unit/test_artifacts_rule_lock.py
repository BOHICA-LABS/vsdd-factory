"""``vsdd.state.artifact_lock`` (plan artifacts-rule 3.2, tests ``l::``):
``governs`` against the shipped classes table and the digest's file set, the
lock of eight paths through five spec-lock states read by hand from
[[topic:spec-lock]], the two refusals of D4 with a fixture registry row, and
the block sentences of 3.2."""

from __future__ import annotations

import ast
import inspect

import pytest

import tests.hooks.artifacts_rule_support as support
import tests.unit.state_fixtures as fx
from tests.unit._repo import make_project as make_repo_project
from vsdd.state import artifact_lock as AL
from vsdd.state import decisions, digests
from vsdd.state.artifact_lock import Lock, LockUnmeasured

PRD = ".factory/specs/product/prd.md"
BRIEF = ".factory/specs/product/brief.md"
CONVENTIONS = ".factory/specs/architecture/conventions.md"
REVIEW_RULES = ".factory/specs/architecture/review-rules.md"
CONTRACT = ".factory/specs/product/contracts/2.03/BC-2.03.001.md"
ASSET = ".factory/specs/product/assets/diagram.png"
ADR_OK = ".factory/specs/architecture/decisions/ADR-001.md"
ADR_NO = ".factory/specs/architecture/decisions/ADR-002.md"
STORY_DONE = ".factory/stories/E-7/S-7.01.md"
STORY_OPEN = ".factory/stories/E-9/S-9.02.md"
PROPERTY = ".factory/specs/architecture/properties/VP-001.md"


def test_l_governs(tmp_path):
    """prd.md, a contract, an asset: set; the brief and a story: none; the
    two guidance files: guidance."""
    fx.make_project(tmp_path)
    assert AL.governs(PRD) == "set"
    assert AL.governs(CONTRACT) == "set"
    assert AL.governs(ASSET) == "set"
    assert AL.governs(BRIEF) == ""
    assert AL.governs(STORY_OPEN) == ""
    assert AL.governs(CONVENTIONS) == "guidance"
    assert AL.governs(REVIEW_RULES) == "guidance"
    assert AL.governs("src/module.py") == ""
    assert AL.governs(".factory/local/runs/r-1/run.json") == ""


def test_l_tie(tmp_path):
    """One file a class: ``governs`` answers ``set`` exactly for the files
    the digest's ``spec_file_set`` holds, and ``guidance`` for the guidance
    class the set leaves out (F5); the five class names are digests' one
    definition, read by ``artifact_lock`` and not spelled a second time
    there (WB-artifacts-rule-5)."""
    root = make_repo_project(tmp_path)
    planted = [
        PRD,
        BRIEF,
        CONVENTIONS,
        REVIEW_RULES,
        CONTRACT,
        ASSET,
        STORY_OPEN,
        ".factory/local/runs/r-1/run.json",
        "src/module.py",
    ]
    for rel in planted:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x\n", encoding="utf-8")
    in_set = set(digests.spec_file_set(root))
    for rel in planted:
        assert (AL.governs(rel) == "set") == (rel in in_set), rel
    assert AL.governs(PRD) == "set"
    assert AL.governs(BRIEF) == ""
    assert AL.governs(CONVENTIONS) == "guidance"
    # the tie of the names themselves: identity with digests' constants, and
    # no literal spelling of the specification classes in the module
    assert AL.SPEC_CLASSES is digests.SPEC_CLASSES
    assert AL.BRIEF_CLASS is digests.BRIEF_CLASS
    assert AL.GUIDANCE_CLASS is digests.GUIDANCE_CLASS
    source = inspect.getsource(AL)
    for name in ("spec-product", "spec-arch", "spec-ux"):
        assert f'"{name}"' not in source, name
    # the names have one definition: the module reads all three from digests
    # and no module-level assignment binds any a second time — an identity
    # with an equally spelled literal holds without the tie
    # (WB-artifacts-rule-5)
    tree = ast.parse(source)
    imported = {
        alias.name
        for node in tree.body
        if isinstance(node, ast.ImportFrom) and node.module == "digests"
        for alias in node.names
    }
    assert {"BRIEF_CLASS", "GUIDANCE_CLASS", "SPEC_CLASSES"} <= imported, imported
    bound = {
        target.id
        for node in tree.body
        if isinstance(node, ast.Assign)
        for target in node.targets
        if isinstance(target, ast.Name)
    } | {
        node.target.id
        for node in tree.body
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name)
    }
    assert not ({"BRIEF_CLASS", "GUIDANCE_CLASS", "SPEC_CLASSES"} & bound), bound


def _state(tmp_path, *, name: str, prepared: bool):
    """One of the five spec-lock states, each on its own project with the
    eight paths planted and the frozen facts in place."""
    root = fx.make_project(tmp_path / name)
    support.frozen_states(root)
    if prepared:
        support.deliver(root)
        support.prove(root)
        fx.approve_spec(root, accepted=("ADR-001",))
    return root


def test_l_locks(tmp_path):
    """The five states of [[topic:spec-lock]] by eight paths, by hand: no
    decision; approved, cycle open; amendment live; approved, no cycle; an
    open decision over an approved one."""
    # (1) no decision: only the record stores' frozen kinds answer — the
    # delivery and the proof, which closures carry; an ADR is frozen only
    # when an approved specification accepted it, so here it is not.
    root = _state(tmp_path, name="no-decision", prepared=False)
    support.deliver(root)
    support.prove(root)
    for rel in (PRD, BRIEF, CONVENTIONS, ADR_NO, ADR_OK, STORY_OPEN):
        assert AL.write_lock(root, rel) is None, rel
    assert AL.write_lock(root, STORY_DONE) == Lock("frozen", STORY_DONE, "story")
    assert AL.write_lock(root, PROPERTY) == Lock("frozen", PROPERTY, "verification-property")

    # (2) approved, cycle open: the set and the guidance are locked.
    root = _state(tmp_path, name="approved-open", prepared=True)
    assert AL.write_lock(root, PRD) == Lock("set", PRD, "prd")
    assert AL.write_lock(root, CONTRACT) == Lock("set", CONTRACT, "contract")
    assert AL.write_lock(root, BRIEF) is None
    assert AL.write_lock(root, CONVENTIONS) == Lock(
        "guidance", CONVENTIONS, "project-conventions"
    )
    assert AL.write_lock(root, ADR_OK) == Lock("frozen", ADR_OK, "adr")
    assert AL.write_lock(root, ADR_NO) == Lock("set", ADR_NO, "adr")
    assert AL.write_lock(root, STORY_DONE) == Lock("frozen", STORY_DONE, "story")
    assert AL.write_lock(root, STORY_OPEN) is None
    assert AL.write_lock(root, PROPERTY) == Lock("frozen", PROPERTY, "verification-property")

    # (3) amendment live: the set and the guidance unlock; frozen stands.
    root = _state(tmp_path, name="amended", prepared=True)
    support.amending(root)
    for rel in (PRD, BRIEF, CONVENTIONS, ADR_NO, STORY_OPEN):
        assert AL.write_lock(root, rel) is None, rel
    assert AL.write_lock(root, ADR_OK) == Lock("frozen", ADR_OK, "adr")
    assert AL.write_lock(root, STORY_DONE) == Lock("frozen", STORY_DONE, "story")
    assert AL.write_lock(root, PROPERTY) == Lock("frozen", PROPERTY, "verification-property")

    # (4) approved, no cycle open: the set is locked, the guidance is not.
    root = _state(tmp_path, name="approved-closed", prepared=True)
    support.close_cycle(root)
    assert AL.write_lock(root, PRD) == Lock("set", PRD, "prd")
    assert AL.write_lock(root, CONVENTIONS) is None
    assert AL.write_lock(root, REVIEW_RULES) is None
    assert AL.write_lock(root, ADR_NO) == Lock("set", ADR_NO, "adr")
    assert AL.write_lock(root, ADR_OK) == Lock("frozen", ADR_OK, "adr")

    # (5) an open decision over an approved one: the lock follows the
    # latest, so only the frozen kinds answer.
    root = _state(tmp_path, name="reopen", prepared=True)
    fx.open_cycle(root, "reopen-cycle")
    decisions.decision_open(root, cycle="reopen-cycle", kind="spec", packet="# new\n")
    for rel in (PRD, BRIEF, CONVENTIONS, ADR_NO, STORY_OPEN):
        assert AL.write_lock(root, rel) is None, rel
    assert AL.write_lock(root, ADR_OK) == Lock("frozen", ADR_OK, "adr")
    assert AL.write_lock(root, STORY_DONE) == Lock("frozen", STORY_DONE, "story")


def test_l_unplaced(tmp_path):
    """D4's two refusals: a ``lock`` cell no record store answers for (the
    flag kind of P13 before flags-core lands), and a stem no record can
    carry; a fixture kind placed by its ``id_of`` when the stem cell is
    there."""
    from vsdd.state import artifacts as A

    root = fx.make_project(tmp_path)
    support.frozen_states(root)
    fx.approve_spec(root, accepted=("ADR-001",))
    registry_ = A.registry()

    # A fixture registry row whose lock cell nothing answers for.
    registry_.kinds["flag"] = A.Kind(
        name="flag",
        raw={},
        patterns=(glob_flag(),),
        raw_glob=".factory/flags/**",
        lock="removed",
    )
    try:
        with pytest.raises(LockUnmeasured) as exc_info:
            AL.write_lock(root, ".factory/flags/F-1.md")
        assert exc_info.value.cause == "unanswered_cell"

        # A kind with a stem cell is placed by the registry's own id reader:
        # the story is placed and answered, not refused.
        story_row = registry_.kinds["story"]
        story_row.stem = "percent"
        try:
            assert AL.write_lock(root, STORY_OPEN) is None
        finally:
            del story_row.stem
    finally:
        del registry_.kinds["flag"]

    # A stem no record can carry, of a locked kind: refused, never taken as
    # unlocked.
    tilted = ".factory/specs/architecture/decisions/ADR-0~2.md"
    (root / tilted).parent.mkdir(parents=True, exist_ok=True)
    (root / tilted).write_text("---\nid: x\n---\n\nx\n", encoding="utf-8")
    with pytest.raises(LockUnmeasured) as exc_info:
        AL.write_lock(root, tilted)
    assert exc_info.value.cause == "unplaced_stem"


def glob_flag():
    from vsdd.globs import glob_regex

    return glob_regex(".factory/flags/**")


def test_l_reasons(tmp_path):
    """3.2's sentences, one spelling each."""
    root = fx.make_project(tmp_path)
    support.frozen_states(root)
    support.deliver(root)
    support.prove(root)
    fx.approve_spec(root, accepted=("ADR-001",))
    lock = AL.write_lock(root, PRD)
    assert lock is not None and lock.kind == "set"
    assert AL.reason(lock) == (
        f"{PRD}: the specification is approved and locked; it changes in an amendment run"
    )
    support.close_cycle(root)
    fx.open_cycle(root, "guidance-cycle")
    lock = AL.write_lock(root, CONVENTIONS)
    assert lock is not None and lock.kind == "guidance"
    assert AL.reason(lock) == (
        f"{CONVENTIONS}: guidance is locked while a cycle is open; it is edited between cycles"
    )
    frozen = AL.write_lock(root, ADR_OK)
    assert frozen is not None and frozen.kind == "frozen"
    assert AL.reason(frozen) == (
        f"{ADR_OK} is frozen: an approved specification accepted this decision record"
    )
    assert AL.reason(_frozen(root, PROPERTY)) == (
        f"{PROPERTY} is frozen: this property is proven"
    )
    assert AL.reason(_frozen(root, STORY_DONE)) == (
        f"{STORY_DONE} is frozen: this story is delivered"
    )
    assert AL.reason(Lock("frozen", ".factory/x.md", "contract")) == (
        ".factory/x.md is frozen: this contract is final"
    )


def _frozen(root, rel):
    lock = AL.write_lock(root, rel)
    assert lock is not None and lock.kind == "frozen", rel
    return lock

"""T4, T5, T6 of the ``spec`` gate (plan widen/wave-2/gate-plan.md 7): the
ordinary clerk rows through the dispatcher, the delta scope by hand (D3),
and the holdout wall (D4)."""

import json
from pathlib import Path

from tests.unit import gate_plan_project as gp
from tests.unit import story_ready
from vsdd.cli import dispatch
from vsdd.gates import gate_spec
from vsdd.gates import planlib as PL
from vsdd.schema import validate
from vsdd.state.store import _registry, schema_of


def _home(root) -> dict:
    """The caller environment: the walk for the project root stops below the
    home, so the home sits beside the project, as the launcher arranges."""
    return {"HOME": str(Path(root).parent)}


def _run(root, *args, env=None, tty=True):
    # A run command carries a fresh marker per call (the fence's form F2).
    import io

    environ = dict(env or {"HOME": str(root)})
    environ.setdefault("VSDD_CALLER", story_ready.write_caller(root))
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(root), *args, "--json"],
        stdout=out, stderr=err, stdin_tty=tty, environ=environ,
    )
    return code, (json.loads(out.getvalue()) if out.getvalue() else {}), err.getvalue()


def assert_shape(result: dict) -> None:
    problems = validate(result, schema_of("gate-result"), _registry())
    assert not problems, "; ".join(str(one) for one in problems[:5])


def test_t4_clerk_row(tmp_path):
    """1.4 row 1: a valid set is exit 0, ``passed``, a record; the result
    meets the schema, and the record the gate wrote is the one evidence reads
    back with the same ``sha`` (T4's step-results half)."""
    root = gp.project(tmp_path)
    code, result, err = _run(root, "gate", "spec", env=_home(root))
    assert code == 0, err
    assert_shape(result)
    assert result["ok"] and result["passed"]
    assert result["error"] == ""
    record = json.loads((Path(root) / result["evidence"]).read_text(encoding="utf-8"))
    assert record["sha"] == result["sha"]
    assert record["passed"] is True
    # the relayed sha is what the step-results rule would look up: a changed
    # sha is blocked, because no record sits at that commit
    from vsdd.state.gate_evidence import evidence_read

    assert evidence_read(root, "spec", "spec", result["sha"]) is not None
    assert evidence_read(root, "spec", "spec", "0" * 16) is None


def test_t4_dangling_reference_and_double_item(tmp_path):
    """1.4 row 8: a dangling reference and an item defined twice are exit 1
    with a finding whose owner is the file's class owner."""
    from tests.unit.state_fixtures import spec_file

    root = gp.project(tmp_path)
    spec_file(root, ".factory/specs/architecture/SS-02.md",
              "---\nid: SS-02\nstatus: active\ndepends_on: [SS-99]\n---\n\n## X\n")
    code, result, err = _run(root, "gate", "spec", env=_home(root))
    assert code == 1, err
    assert_shape(result)
    keys = " ".join(one["key"] for one in result["findings"])
    assert "P-VALID" in keys or "S-VALID" in keys
    owners = {one["owner"] for one in result["findings"]}
    assert owners == {"architect"}, owners
    # the record was written last: it carries the measured verdict
    record = json.loads((Path(root) / result["evidence"]).read_text(encoding="utf-8"))
    assert record["passed"] is False
    assert record["sha"] == result["sha"]


def test_s_valid_two_unknown_keys_two_keys(tmp_path):
    """The ``spec`` gate holds to the plan gate's rule (WR-gate-plan-26):
    two unknown frontmatter keys of one file are two S-VALID findings with
    two distinct keys, each naming its key. The break drops the subject in
    ``gate_spec.measure`` and fails the distinct-keys assertion."""
    from tests.unit.state_fixtures import spec_file

    root = gp.project(tmp_path)
    spec_file(root, ".factory/specs/architecture/SS-02.md",
              "---\nid: SS-02\nstatus: active\nfoo: 1\nbar: 2\n---\n\n## X\n")
    code, result, err = _run(root, "gate", "spec", env=_home(root))
    assert code == 1, err
    assert_shape(result)
    rows = [one for one in result["findings"] if one["key"].startswith("S-VALID")]
    assert len(rows) == 2, rows
    keys = {one["key"] for one in rows}
    assert len(keys) == 2, rows
    assert any("foo" in one for one in keys), keys
    assert any("bar" in one for one in keys), keys


def test_t4_nothing_to_check(tmp_path):
    """3.2: no file in scope answers 'nothing to check' — ``ok: true``,
    ``passed: false``, exit 1, and no record (the break answers
    ``passed: true``)."""
    from tests.unit._repo import make_project
    from tests.unit.state_fixtures import open_cycle

    root = make_project(tmp_path)
    open_cycle(root, "c-1")
    code, result, err = _run(root, "gate", "spec", env=_home(root))
    assert code == 1, err
    assert_shape(result)
    assert result["ok"] is True and result["passed"] is False
    assert any("nothing to check" in one for one in result["failures"])
    assert result["evidence"] == ""


def test_t5_scope_by_hand(tmp_path, monkeypatch):
    """D3 by hand: no baseline means full; one changed file narrows; nothing
    changed is full; ``--full`` is full; ``--only`` narrows to the part; an
    untracked file is in the delta. The base is the commit that added the
    cycle's ``cycle.json``, never ``HEAD`` (the break): a committed change
    after that commit is in the delta too."""
    from tests.unit.state_fixtures import git as state_git
    from tests.unit.state_fixtures import spec_file

    root = gp.project(tmp_path)
    with gp.surveys_installed("delta"):
        whole, scope = gate_spec.files_of(root, _config(root), full=False, cycle="c-1")
        assert scope == "full"  # nothing changed since the cycle opened
        changed, scope = gate_spec.files_of(root, _config(root), full=True, cycle="c-1")
        assert scope == "full" and changed == whole
        # one uncommitted change after the base: the delta names it alone
        target = root / ".factory/specs/architecture/SS-03.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("---\nid: SS-03\nstatus: active\n---\n\n## X\n", encoding="utf-8")
        narrowed, scope = gate_spec.files_of(root, _config(root), full=False, cycle="c-1")
        assert scope == "delta"
        assert narrowed == [".factory/specs/architecture/SS-03.md"]
        # a part is one class's files
        arch = gate_spec.part_of(narrowed, _config(root))
        assert set(arch["architecture"]) == {".factory/specs/architecture/SS-03.md"}
    # commit the cycle record alone: it is the base (fact 1). A change
    # committed after it is in the delta as much as an uncommitted one —
    # the break (HEAD as the base) never sees it
    state_git(root / ".factory", "add", "--", "cycles/c-1/cycle.json")
    state_git(root / ".factory", "-c", "user.name=Factory Test",
              "-c", "user.email=factory@example.test", "commit", "-qm",
              "factory: the cycle record")
    spec_file(root, ".factory/specs/architecture/SS-09.md",
              "---\nid: SS-09\nstatus: active\n---\n\n## X\n")
    with gp.surveys_installed("delta"):
        narrowed, scope = gate_spec.files_of(root, _config(root), full=False, cycle="c-1")
        assert scope == "delta"
        assert narrowed == [".factory/specs/architecture/SS-03.md",
                            ".factory/specs/architecture/SS-09.md"], narrowed


def _config(root):
    from vsdd.config import load

    return load(Path(root) / ".factory" / "factory.toml")


def test_t4_warning_counted(tmp_path):
    """3.2's ``metrics.warnings`` (WR-gate-plan-21): a warning-level problem
    is counted and fails nothing; the break filters the checks back to
    errors, and the count stays 0."""
    from tests.unit.state_fixtures import spec_file

    root = gp.project(tmp_path)
    for n in range(1, 42):
        spec_file(root, f".factory/analysis/codebase/an-{n:02d}.md",
                  "---\ntitle: The analysis\n---\n\n## Found\nIt holds.\n")
    code, result, err = _run(root, "gate", "spec", env=_home(root))
    assert code == 0, err
    assert_shape(result)
    assert result["passed"] is True
    assert result["metrics"]["warnings"] == 1, result["metrics"]
    assert result["findings"] == [], result["findings"]


def test_t5_only_part(tmp_path):
    """1.4 row 2: ``--only architecture`` measures that part; ``--full`` the
    whole set; an unknown part is exit 2."""
    from tests.unit.state_fixtures import spec_file

    root = gp.project(tmp_path)
    spec_file(root, ".factory/specs/architecture/SS-05.md",
              "---\nid: SS-05\nstatus: ancient\n---\n\n## X\n")
    code, result, err = _run(root, "gate", "spec", "--only", "architecture",
                             env=_home(root))
    assert code == 1, err
    assert result["metrics"]["part"] == "architecture"
    assert any("SS-05" in one["location"]["path"] for one in result["findings"])
    import pytest
    from vsdd.cli.dispatch import Refuse

    with pytest.raises(Refuse):
        gate_spec.measure(root, "", "", full=False, only="nope")
    code, result, err = _run(root, "gate", "spec", "--only", "wat",
                             env=_home(root))
    assert code == 2, err


def test_t6_holdout_wall(tmp_path):
    """D4: the clerk and the main session see a walled finding only counted;
    a caller outside the wall is told who may read it; the product-owner, a
    terminal, sees the finding. The break decides by the agent's name."""
    from tests.unit.state_fixtures import spec_file

    root = gp.project(tmp_path)
    spec_file(root, ".factory/holdout/HS-001.md",
              "---\nid: HS-001\ntitle: The scenario\nstatus: antique\n"
              "contracts: [BC-1.01.001]\ncategory: \nmust_pass: true\n---\n\n"
              "## The scenario\nIt holds.\n")
    class Inv:
        pass

    def inv(caller_key, tty=True):
        invitation = Inv()
        invitation.caller_key = caller_key
        invitation.root = root
        invitation.stdin_tty = tty
        return invitation

    # no marker, a terminal: the wall is open (rule R1)
    assert PL.reads_holdout(inv(None, True)) is True
    # no marker, no terminal (a tool call): denied
    assert PL.reads_holdout(inv(None, False)) is False
    # the clerk denies holdout; the product-owner does not
    from tests.unit import state_fixtures as sf

    clerk = sf.caller_marker(root, "session-clerk", agent_type="vsdd-factory:clerk")
    owner = sf.caller_marker(root, "session-owner", agent_type="vsdd-factory:product-owner")
    assert PL.reads_holdout(inv(clerk)) is False
    assert PL.reads_holdout(inv(owner)) is True
    # the two reader agents are admitted by their rows, not by their names
    # (the break decides by the agent's name; WR-gate-plan-17)
    evaluator = sf.caller_marker(root, "session-evaluator",
                                 agent_type="vsdd-factory:holdout-evaluator")
    reviewer = sf.caller_marker(root, "session-reviewer",
                                agent_type="vsdd-factory:scenario-reviewer")
    assert PL.reads_holdout(inv(evaluator)) is True
    assert PL.reads_holdout(inv(reviewer)) is True
    # a spike row is denied however the agent is named
    spike = sf.caller_marker(root, "session-spike",
                             agent_type="vsdd-factory:spike-runner")
    assert PL.reads_holdout(inv(spike)) is False

    code, result, err = _run(root, "gate", "spec", "--only", "scenarios",
                             env={**_home(root), "VSDD_CALLER": clerk})
    assert code == 1
    assert result["metrics"]["walled"] >= 1
    assert result["findings"] == []
    assert any("inside the holdout wall" in one for one in result["failures"])

    code, result, err = _run(root, "gate", "spec", "--only", "scenarios",
                             env={**_home(root), "VSDD_CALLER": owner})
    assert result["metrics"]["walled"] == 0
    assert any("holdout" in one["location"]["path"] for one in result["findings"])

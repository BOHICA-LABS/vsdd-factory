"""The traceability check (plan gate-release.md D9): an uncovered contract
of the cycle's stories fails the row; a retired one is not counted; the
baseline's contracts pass and a new one beside them fails; a baseline that
cannot be read is strict."""


from tests.unit import release_project as rp
from tests.unit import wave_checks_project
from vsdd.gates import treejob

CONTRACT = "BC-1.01.001"
NEXT = "BC-1.01.002"


def _run(ns, tmp_path, name="run"):
    from tests.unit.wave_project import job_context
    from vsdd.config import load
    from vsdd.state import worktrees

    scope = treejob.Scope(root=ns.root, gate="release", subject=ns.cycle,
                          cycle=ns.cycle, base=ns.base, head=ns.head,
                          tree=worktrees.integration_path(ns.root),
                          config=load(ns.root / ".factory" / "factory.toml"),
                          stories=[{"id": "S-9.01"}], key=f"trc00000{name}0000")
    built = treejob.load([("traceability", "vsdd.gates.checks.traceability:CHECK")])
    ctx = job_context(ns.root, key=scope.key)
    return treejob.run_checks(ctx, scope, built)


def _ready(tmp_path, name="proj", cite=(CONTRACT,)):
    ns = rp.make(tmp_path / name if name != "proj" else tmp_path, stories=None)
    rp.write_contract(ns, CONTRACT)
    listed = ", ".join(f'"{one}"' for one in cite)
    wave_checks_project.edit_story(ns, "S-9.01", contracts=f"[{listed}]")
    return ns


def test_uncovered_fails(tmp_path):
    """D9: the story lists a contract no criterion reaches: missing, at the
    contract's file."""
    ns = _ready(tmp_path)
    answer = _run(ns, tmp_path, "uncovered")
    assert answer.failures, "an uncovered contract fails"
    assert CONTRACT in answer.failures[0]
    made = answer.findings[0]
    assert "BC-1.01.001" in made["location"]["path"]


def test_covered_passes(tmp_path):
    """D9: the story's criterion cites the contract it lists: the row
    passes."""
    ns = rp.make(tmp_path, stories=None)
    rp.write_contract(ns, CONTRACT)
    story_file = next((ns.root / ".factory" / "stories").glob("*/S-9.01.md"))
    text = story_file.read_text(encoding="utf-8")
    story_file.write_text(text.replace("### AC-1", f"### AC-1 ({CONTRACT})"))
    answer = _run(ns, tmp_path, "covered")
    assert not answer.failures, answer.failures


def test_retired_not_counted(tmp_path):
    """D9: a retired contract is not counted."""
    ns = _ready(tmp_path)
    contract = (ns.root / ".factory/specs/product/contracts/1.01").glob("*.md")
    for path in contract:
        path.write_text(path.read_text(encoding="utf-8").replace(
            "status: draft", "status: retired"), encoding="utf-8")
    answer = _run(ns, tmp_path, "retired")
    assert not answer.failures, answer.failures


def test_baseline_filter(tmp_path, tmp_path_factory):
    """D9: with a baseline, a listed contract passes and a new one beside it
    fails; without one both fail."""
    from vsdd.gates import baseline as bl

    ns = _ready(tmp_path, cite=(CONTRACT, NEXT))
    rp.write_contract(ns, NEXT)
    answer = _run(ns, tmp_path, "nofilter")
    assert any(CONTRACT in one for one in answer.failures)
    assert any(NEXT in one for one in answer.failures)
    del answer

    other = tmp_path_factory.mktemp("second")
    ns2 = _ready(other, name="second", cite=(CONTRACT, NEXT))
    rp.write_contract(ns2, NEXT)
    bl.create(ns2.root, "ingest", head=ns2.base, release_tag="",
              contracts=(CONTRACT,))
    rp.set_cycle_baseline(ns2, "ingest")
    answer = _run(ns2, other, "filtered")
    assert any(NEXT in one for one in answer.failures), answer.failures
    assert not any(CONTRACT in one for one in answer.failures), answer.failures

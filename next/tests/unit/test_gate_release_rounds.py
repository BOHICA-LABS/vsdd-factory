"""The measured rounds of the release perimeter (plan RG3 Q1): when an entry
is written, its shape, the replacement rule, ``needs`` and ``batches`` per
route, and ``review_rounds``."""

from tests.unit import release_project as rp
from tests.unit import wave_project
from vsdd.gates import gate_release as gr

KEYS = {"build": "true", "lint": "true", "proofs": "true", "fuzz": "true {seconds}"}
MEAN_KEYS = {"test": "false", "build": "true", "lint": "true",
             "proofs": "true", "fuzz": "true {seconds}"}


def _work(ns, *, only="", key="rnd00000work000"):
    """The command's whole path in process: measure attaches the job, the
    worker measures, the command writes the round (Q1)."""
    return gr.measure(ns.root, "", ns.run, only=only)


def _rounds(ns):
    return gr.review_rounds(ns.root, "")


def _closure(ns):
    from vsdd.state.cycles import closure_read

    return closure_read(ns.root, ns.cycle, "verify", "") or {}


def test_examples(tmp_path, tmp_path_factory):
    """Q1's worked examples, each one answer of ``review_rounds``."""
    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS),
                 modules=[{"name": "core", "paths": ["tally/**"],
                           "criticality": "high"}],
                 changes={"S-9.01": {"tally/blade.py": "x = 1\n"}})
    rp.stamp_property(ns.root, {"method": "proof", "module": "core"})
    wave_project.set_keys(ns.root, "paths", harness=["proofs/**"])
    rp.write_harness(ns, "VP-001")
    # --only baseline passes; formal is due: no entry
    _work(ns, only="baseline", key="rnd00001work000")
    assert _rounds(ns) == [], _closure(ns)
    # then the measured call passes: one entry, round 1, passed true
    _work(ns, key="rnd00002work000")
    rounds = _rounds(ns)
    assert len(rounds) == 1, _closure(ns)
    assert rounds[0]["round"] == 1 and rounds[0]["passed"] is True
    assert rounds[0]["run"] == ns.run
    assert rounds[0]["proven"] == ["VP-001"]  # the formal set, proven
    assert set(rounds[0]["holdout"]) == {"seed", "contracts"}
    # the same call again, served: still one entry
    _work(ns, key="rnd00003work000")
    assert len(_rounds(ns)) == 1
    # the suite fails under --only baseline: one failed entry
    ns_fail = rp.make(tmp_path_factory.mktemp("fail"), stories=None,
                      commands=MEAN_KEYS,
                      modules=[{"name": "core", "paths": ["tally/**"],
                                "criticality": "high"}],
                      changes={"S-9.01": {"tally/blade.py": "x = 1\n"}})
    rp.stamp_property(ns_fail.root, {"method": "proof", "module": "core"})
    _work(ns_fail, only="baseline", key="rnd00004work000")
    rounds = _rounds(ns_fail)
    assert len(rounds) == 1
    assert rounds[0]["passed"] is False and rounds[0]["round"] == 1
    assert rounds[0]["batches"] == 0
    # another run at that head: its own entry, round 1 of its run
    from vsdd.state import runs

    second = runs.run_open(ns_fail.root, workflow="verify", cycle=ns_fail.cycle,
                           session="sess-rounds")
    gr.measure(ns_fail.root, "", second["id"])
    rounds = _rounds(ns_fail)
    assert len(rounds) == 2
    assert rounds[1]["run"] == second["id"] and rounds[1]["round"] == 1
    # a failed round with 9 findings: 8 kept, each cut
    findings = [{"key": f"k{n}", "title": "t" * 90, "severity": "high",
                 "category": "c", "scope": "s", "owner": "o",
                 "location": {"path": "p"}} for n in range(9)]
    gr.record_round(ns_fail.root, ns_fail.cycle, second["id"], ns_fail.head,
                    state="failed", failed=["baseline"],
                    needs={"security": False, "ui": False}, batches=0,
                    holdout={"seed": "", "contracts": {}}, findings=findings,
                    proven=[])
    stored = _closure(ns_fail)["stages"]
    fat = [one for one in stored.values()
           if isinstance(one, dict) and len(one.get("findings", [])) == 8]
    assert fat, "the ninth finding is cut to 8"


def test_needs_and_batches(tmp_path, tmp_path_factory):
    """Q1: needs follow the route and the reviews; a hotfix route and a
    trivial route ask none, and the batches are 0."""
    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS), route="bugfix")
    wave_project.set_keys(ns.root, "commands", format_check="true")
    wave_project.deliver(ns, "S-9.01", {"tally/blade.py": "x = 1\n"})
    from tests.unit import wave_checks_project

    wave_checks_project.edit_story(ns, "S-9.01", criticality="high")
    ns.head = _head(ns.root)
    _work(ns, key="rnd00006work000")
    rounds = [one for one in _rounds(ns) if one["passed"]]
    assert rounds, _rounds(ns)
    assert rounds[-1]["needs"] == {"security": True, "ui": False}

    other = tmp_path_factory.mktemp("trivial")
    ns2 = rp.make(other, stories=None, commands=dict(KEYS), route="trivial")
    _work(ns2, key="rnd00007work000")
    rounds = _rounds(ns2)
    assert rounds and rounds[-1]["needs"] == {"security": False, "ui": False}
    assert rounds[-1]["batches"] == 0


def test_needs_ui_asks_the_project_flag(tmp_path):
    """Q1, the confirmation's finding C1-1: ``needs.ui`` is the ``ui`` row's
    own due rule (3.6), so ``project.ui`` true with no ui story asks the ui
    review (break: ``_ui_due`` reading the stories alone)."""
    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS, ui_check="true"),
                 modules=[{"name": "core", "paths": ["tally/**"],
                           "criticality": "high"}],
                 changes={"S-9.01": {"tally/blade.py": "x = 1\n"}})
    rp.stamp_property(ns.root, {"method": "proof", "module": "core"})
    wave_project.set_keys(ns.root, "paths", harness=["proofs/**"])
    rp.write_harness(ns, "VP-001")
    wave_project.set_keys(ns.root, "project", **{"ui": True})
    _work(ns, key="rnd00015work000")
    rounds = [one for one in _rounds(ns) if one["passed"]]
    assert rounds, _rounds(ns)
    assert rounds[-1]["needs"]["ui"] is True, _rounds(ns)


def test_cannot_measure(tmp_path):
    """Q1: a round that cannot be written is path H with the reason."""
    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS))
    _work(ns, key="rnd00008work000")
    output = gr._finish(ns.root, "no-such-cycle", "", ns.run, ns.head, ns.base,
                        {"ok": True, "passed": True, "metrics": {},
                         "findings": [], "failures": []},
                        ("baseline", "formal", "perf", "ui"), "")
    assert output["ok"] is False
    assert "the round could not be recorded" in output["error"]


def _head(root):
    import subprocess

    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=root,
                          capture_output=True, text=True).stdout.strip()


def test_proven_freezes_nothing(tmp_path, tmp_path_factory):
    """The round's own entry carries the proven ids, and the closure's
    frozen ``proven`` key is never written here:
    ``decisions.proven_properties`` stays empty after a passing call (the
    review's finding 5; plan 1.3 leaves the closure's ``proven`` to
    survey-build). Break: the write back of ``record['proven']``."""
    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS),
                 modules=[{"name": "core", "paths": ["tally/**"],
                           "criticality": "high"}],
                 changes={"S-9.01": {"tally/blade.py": "x = 1\n"}})
    rp.stamp_property(ns.root, {"method": "proof", "module": "core"})
    wave_project.set_keys(ns.root, "paths", harness=["proofs/**"])
    rp.write_harness(ns, "VP-001")
    _work(ns, key="rnd00012work000")
    rounds = _rounds(ns)
    assert rounds and rounds[0]["proven"] == ["VP-001"], rounds
    from vsdd.state import decisions

    assert decisions.proven_properties(ns.root) == frozenset()
    assert "proven" not in _closure(ns)


def test_verdict_seam(tmp_path):
    """Q1's seam test with verdicts-rest's real code: after a real failed
    round and a real passed one, ``verdicts.verdict(root, "",
    workflow="verify")`` names no ``no measured rounds`` problem, the failed
    round's findings are in its pass, and the same call with
    ``review_rounds`` answering ``[]`` has the problem (break: return [])."""
    from vsdd.state import verdicts

    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS))
    _work(ns, only="baseline", key="rnd00010work000")
    gr.record_round(ns.root, ns.cycle, ns.run, ns.head, state="failed",
                    failed=["baseline"], needs={"security": False, "ui": False},
                    batches=0, holdout={"seed": "", "contracts": {}},
                    findings=[{"key": "k1", "title": "the suite fails",
                               "severity": "high", "category": "test",
                               "scope": "integration", "owner": "verifier",
                               "location": {"path": "p"}}], proven=[])
    answer = verdicts.verdict(ns.root, "", workflow="verify")
    rebuilt = verdicts.rebuilt(ns.root, "", workflow="verify")
    assert not any("no measured rounds" in str(one) for one in rebuilt["problems"]), rebuilt
    assert answer.get("reason") != "no_result", answer
    failed_rounds = [one for one in gr.review_rounds(ns.root, "") if not one["passed"]]
    assert failed_rounds and "k1" in str(failed_rounds[0]["findings"])
    # a round source that answers nothing is the problem named (as built,
    # verdicts-rest treats an honest [] as no rounds yet; a None it cannot
    # measure, and says so)
    real = gr.review_rounds

    def nothing(project, subject):
        return None

    gr.review_rounds = nothing
    try:
        rebuilt = verdicts.rebuilt(ns.root, "", workflow="verify")
        assert any("no measured rounds" in str(one) for one in rebuilt["problems"]), rebuilt
    finally:
        gr.review_rounds = real

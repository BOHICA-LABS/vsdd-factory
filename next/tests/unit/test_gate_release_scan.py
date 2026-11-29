"""The scan check's levels and baseline comparison (plan gate-release.md
D11, 5.4): which SARIF result is severe, what a baseline inherits, the
documented configuration through ``run_checks``, the tracked report of 3.9,
and the tie of ``scan.severe`` to ``baseline.read_sarif`` over the baseline
tests' fixtures."""

import json
from pathlib import Path

from tests.unit import release_project as rp
from tests.unit import wave_project
from vsdd.gates import treejob
from vsdd.gates.checks import scan

KEYS = {"build": "true", "lint": "true"}


def _scope(ns, key="scan0000tests000"):
    from vsdd.config import load
    from vsdd.state import worktrees

    return treejob.Scope(root=ns.root, gate="release", subject=ns.cycle,
                         cycle=ns.cycle, base=ns.base, head=ns.head,
                         tree=worktrees.integration_path(ns.root),
                         config=load(ns.root / ".factory" / "factory.toml"),
                         stories=[], key=key)


def _run_checks(ns, scope, key):
    """The documented configuration (scan + ``scan_report sarif:scan.json``)
    through ``run_checks``: the command writes the report inside the tree."""
    from tests.unit.wave_project import job_context

    built = treejob.load([("scan", "vsdd.gates.checks.scan:CHECK")])
    return treejob.run_checks(job_context(ns.root, key=key), scope, built)


def _place(ns, scope, source):
    """The report placed in the tree the way a previous run left it."""
    made = scope.tree / "scan.json"
    made.parent.mkdir(parents=True, exist_ok=True)
    made.write_text(Path(source).read_text(encoding="utf-8"), encoding="utf-8")
    return made


def test_level_examples(tmp_path):
    """D11, through ``run_checks`` and the documented configuration:
    ``error`` counts; ``warning`` and ``note`` do not; an absent level takes
    the rule's default by ``ruleId`` or by ``ruleIndex``, else warning; a
    report that cannot be read at all leaves the exit deciding."""
    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS))
    report = rp.write_sarif_report(ns, [
        rp.sarif_run("semgrep", [
            {"ruleId": "R1", "level": "error"},
            {"ruleId": "R2", "level": "warning"},
            {"ruleId": "R3", "level": "note"},
            {"ruleId": "R4"},
            {"ruleId": "R5", "level": "CRITICAL"},
            {"ruleId": "R7", "ruleIndex": 1},
        ], rules=[("R4", "error"), ("R6", "warning")])
    ])
    wave_project.set_keys(ns.root, "commands",
                          scan=f"cp {report} scan.json",
                          scan_report="sarif:scan.json")
    answer = _run_checks(ns, _scope(ns, "scan0001tests000"), "scan0001tests000")
    # no baseline: each severe result fails (D11), the others never named
    assert answer.metrics["checks"]["scan"]["severe"] == 2, answer.metrics
    assert any("R1" in one for one in answer.failures), answer.failures
    assert any("R4" in one for one in answer.failures), answer.failures
    assert not any("R2" in one for one in answer.failures), answer.failures
    assert not any("R3" in one for one in answer.failures), answer.failures
    assert not any("R5" in one for one in answer.failures), answer.failures
    assert not any("R7" in one for one in answer.failures), answer.failures

    # the rule's default resolves by ruleIndex too (5.4, the review's
    # finding 20): a result naming the index of an error-level rule is severe
    indexed = rp.write_sarif_report(ns, [
        rp.sarif_run("semgrep", [
            {"ruleId": "R9", "ruleIndex": 1},
        ], rules=[("R8", "warning"), ("R9", "error")])
    ], name="scan-report-index.json")
    wave_project.set_keys(ns.root, "commands",
                          scan=f"cp {indexed} scan.json",
                          scan_report="sarif:scan.json")
    answer = _run_checks(ns, _scope(ns, "scan0002tests000"), "scan0002tests000")
    assert any("R9" in one for one in answer.failures), answer.failures

    # the index decides also when the driver does not list the result's
    # ruleId (the review's finding 20): no level, an unknown ruleId, a
    # ruleIndex naming the error rule — the result is severe
    mapped = rp.write_sarif_report(ns, [
        rp.sarif_run("semgrep", [
            {"ruleId": "MISSING", "ruleIndex": 1},
        ], rules=[("R8", "warning"), ("RW", "error")])
    ], name="scan-report-unknown-id.json")
    wave_project.set_keys(ns.root, "commands",
                          scan=f"cp {mapped} scan.json",
                          scan_report="sarif:scan.json")
    answer = _run_checks(ns, _scope(ns, "scan0025tests000"), "scan0025tests000")
    assert answer.metrics["checks"]["scan"]["severe"] == 1, answer.metrics
    assert any("MISSING" in one for one in answer.failures), answer.failures

    # a report that cannot be read at all: the exit decides (D11)
    blank = ns.root / ".factory" / "local" / "tmp" / "blank.json"
    blank.parent.mkdir(parents=True, exist_ok=True)
    blank.write_text(json.dumps({"no": "runs here"}), encoding="utf-8")
    wave_project.set_keys(ns.root, "commands",
                          scan=f"cp {blank} scan.json",
                          scan_report="sarif:scan.json")
    answer = _run_checks(ns, _scope(ns, "scan0003tests000"), "scan0003tests000")
    assert not answer.failures, answer.failures  # exit 0: the exit decides
    wave_project.set_keys(ns.root, "commands",
                          scan="exit 3",
                          scan_report="sarif:scan.json")
    answer = _run_checks(ns, _scope(ns, "scan0004tests000"), "scan0004tests000")
    assert any("exit 3" in one for one in answer.failures), answer.failures


def test_baseline_new_only(tmp_path):
    """D11: an inherited severe result passes, a new one fails; the
    identities carry the line hash read in the measured tree, so a located
    result is told from its line."""
    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS))
    source = rp.write_sarif_report(ns, [
        rp.sarif_run("semgrep", [
            {"ruleId": "OLD", "level": "error",
             "locations": [{"physicalLocation": {
                 "artifactLocation": {"uri": "src/module.py"},
                 "region": {"startLine": 1}}}]},
            {"ruleId": "NEW", "level": "error",
             "locations": [{"physicalLocation": {
                 "artifactLocation": {"uri": "src/module.py"},
                 "region": {"startLine": 2}}}]},
        ]),
    ])
    wave_project.set_keys(ns.root, "commands",
                          scan=f"cp {source} scan.json",
                          scan_report="sarif:scan.json")
    scope = _scope(ns)  # the config with the keys set
    tree = scope.tree
    (tree / "src").mkdir(parents=True, exist_ok=True)
    (tree / "src" / "module.py").write_text("old line stays\nnew line came\n",
                                            encoding="utf-8")
    _place(ns, scope, source)
    # a baseline whose scan part holds the OLD identity, read the way the
    # take stored it: the identity of one located result of the report
    from vsdd.gates import baseline as bl

    rows = bl.read_sarif(tree / "scan.json", tree)
    old = [one.identity for one in rows if one.rule == "OLD"]
    assert old, rows
    rp.baseline_with(ns, "ingest", parts={"scan": {"mode": "ids", "items": old}})
    rp.set_cycle_baseline(ns, "ingest")
    answer = scan._judge(scope, {"scan": treejob.Ran(0, 0.1, "", str(tree))})
    assert any("NEW" in one for one in answer.failures), answer.failures
    assert not any("OLD" in one for one in answer.failures), answer.failures
    # the finding's path is the result's file (3.6), not the configuration
    assert answer.findings[0]["location"]["path"] == "src/module.py"

    # the part holds no identities to compare: the exit decides (D11)
    rp.baseline_with(ns, "import", parts={"scan": {"mode": "none", "items": []}})
    rp.set_cycle_baseline(ns, "import")
    answer = scan._judge(scope, {"scan": treejob.Ran(3, 0.1, "", str(tree))})
    assert any("exit 3" in one for one in answer.failures), answer.failures

    # with a baseline in ids and no readable report, the baseline fails it
    other = _worktrees_path(tmp_path)
    ns2 = rp.make(other, stories=None, commands=dict(KEYS))
    scope2 = _scope(ns2, "scan0020tests000")
    tree2 = scope2.tree
    (tree2 / "src").mkdir(parents=True, exist_ok=True)
    (tree2 / "src" / "module.py").write_text("old line stays\nnew line came\n",
                                             encoding="utf-8")
    _place(ns2, scope2, source)
    report2 = tree2 / "scan.json"
    rows2 = bl.read_sarif(report2, tree2)
    rp.baseline_with(ns2, "ingest",
                     parts={"scan": {"mode": "ids",
                                     "items": [one.identity for one in rows2]}})
    rp.set_cycle_baseline(ns2, "ingest")
    report2.unlink()
    answer = scan._judge(scope2, {"scan": treejob.Ran(0, 0.1, "", str(tree2))})
    assert any("no readable report" in one for one in answer.failures), \
        answer.failures


def test_tracked_report(tmp_path):
    """3.9, through ``run_checks``: a tracked report is the tracked line,
    with its remedy; an untracked stale report is dropped, never read."""
    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS))
    report = rp.write_sarif_report(ns, [
        rp.sarif_run("semgrep", [{"ruleId": "R1", "level": "error"}]),
    ])
    wave_project.set_keys(ns.root, "commands",
                          scan=f"cp {report} scan.json",
                          scan_report="sarif:scan.json")
    scope = _scope(ns)
    _place(ns, scope, report)
    import subprocess

    done = subprocess.run(["git", "add", "scan.json"], cwd=scope.tree,
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    answer = _run_checks(ns, scope, "scan0005tests000")
    assert answer.failures, "a tracked report fails the row"
    assert "is tracked" in answer.failures[0], answer.failures
    assert "git rm --cached" in answer.failures[0]
    assert answer.findings[0]["spec_ref"] == "tracked"


def test_tie(tmp_path):
    """``severe``'s pairs are held to ``read_sarif``'s identities over the
    baseline tests' fixtures: every identity whose result is severe carries
    the pair severe answers."""
    here = Path(__file__).resolve().parent.parent / "fixtures" / "sarif"
    from vsdd.gates import baseline as bl

    for path in sorted(here.glob("*.json")):
        try:
            rows = bl.read_sarif(path, here)
        except bl.ReportError:
            continue
        pairs = scan.severe(path)
        for one in rows:
            level = _level_of(path, one)
            if level == "error":
                assert (one.tool, one.rule) in pairs, (path.name, one.identity)
            else:
                assert (one.tool, one.rule) not in pairs or any(
                    other.tool == one.tool and other.rule == one.rule
                    for other in rows
                    if _level_of(path, other) == "error")


def _level_of(path, finding):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    for run in data.get("runs", []):
        driver = (run.get("tool") or {}).get("driver") or {}
        defaults = {rule.get("id"): (rule.get("defaultConfiguration") or {}).get("level", "")
                    for rule in driver.get("rules") or []}
        for result in run.get("results") or []:
            if result.get("ruleId") != finding.rule:
                continue
            level = result.get("level")
            if not isinstance(level, str) or level not in ("error", "warning", "note", "none"):
                level = defaults.get(finding.rule, "warning")
            if (result.get("locations") or [{}])[0].get("physicalLocation", {})\
                    .get("artifactLocation", {}).get("uri", "") == finding.path:
                return level
    return "warning"


def test_level_differential(tmp_path):
    """5.4 (2), the review's finding 7: over 300 generated reports,
    ``scan.severe`` answers the pairs an independent level resolver calls
    severe — level, the rule's default by ``ruleId`` or ``ruleIndex``, else
    ``warning``."""
    import json
    import random

    def independent(report):
        out = set()
        for run in report["runs"]:
            tool = run["tool"]["driver"]["name"]
            rules = (run["tool"]["driver"].get("rules") or [])
            by_id = {r["id"]: (r.get("defaultConfiguration") or {}).get("level", "")
                     for r in rules if isinstance(r, dict) and r.get("id")}
            by_index = [(r.get("defaultConfiguration") or {}).get("level", "")
                        if isinstance(r, dict) else "" for r in rules]
            for result in run["results"]:
                level = result.get("level")
                if level not in ("error", "warning", "note", "none"):
                    level = by_id.get(result.get("ruleId"))
                if level not in ("error", "warning", "note", "none"):
                    index = result.get("ruleIndex")
                    level = by_index[index] if isinstance(index, int) \
                        and 0 <= index < len(by_index) else None
                if level not in ("error", "warning", "note", "none"):
                    level = "warning"
                if level == "error":
                    out.add((tool, result["ruleId"]))
        return out

    rng = random.Random(20261129)
    levels = ["error", "warning", "note", "none", "CRITICAL", None]
    for round_number in range(300):
        rules = []
        if rng.random() < 0.6:
            for index in range(rng.randrange(1, 3)):
                rules.append({"id": f"RULE{index}",
                              "defaultConfiguration": {"level": rng.choice(
                                  ["error", "warning"])}})
        results = []
        for index in range(rng.randrange(1, 4)):
            result = {"ruleId": f"RULE{rng.randrange(0, 3)}"}
            level = rng.choice(levels)
            if level is not None:
                result["level"] = level
            if rng.random() < 0.3 and rules:
                result["ruleIndex"] = rng.randrange(0, 3)
            results.append(result)
        run = {"tool": {"driver": {"name": rng.choice(["semgrep", "bandit"]),
                                   "rules": rules}},
               "results": results}
        if rng.random() < 0.2 and rules:
            run["tool"]["driver"] = {"name": run["tool"]["driver"]["name"]}
        report = {"version": "2.1.0", "runs": [run]}
        path = tmp_path / "diff-scan.json"
        path.write_text(json.dumps(report), encoding="utf-8")
        expected = independent(report)
        assert scan.severe(path) == expected, (round_number, report)

def _worktrees_path(tmp_path):
    """A second sample root for a fresh cycle, under pytest's own root."""
    return tmp_path / "second"

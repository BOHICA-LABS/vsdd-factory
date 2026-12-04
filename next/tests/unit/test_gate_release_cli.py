"""The ``vsdd gate release`` command (plan gate-release.md 1.4, 3.1, 3.2,
O1 to O4, R2, Q4): registration, shapes on every path, the routes, the
served record, and the relay through the real ``step-results`` rule."""

import json
import subprocess
from pathlib import Path

import pytest

from tests.unit import release_project as rp
from tests.unit import story_ready
from tests.unit import wave_project
from tests.unit.gate_project import STORY
from vsdd.cli import dispatch
from vsdd.gates import gate_release as gr

KEYS = {"build": "true", "lint": "true"}


def _run(ns, *args, wait=None):
    # A run command carries a fresh marker per call (the fence's form F2).
    home = Path(ns.root).parents[1]
    o, e = io(), io()
    code = dispatch.main(
        ["-C", str(ns.root), "gate", "release", *args,
         *(["--wait", str(wait)] if wait is not None else []), "--json"],
        stdout=o, stderr=e, stdin_tty=True,
        environ={"HOME": str(home), "VSDD_CALLER": story_ready.write_caller(ns.root)})
    out = o.getvalue()
    return code, (json.loads(out) if out else {}), e.getvalue()


def io():
    import io

    return io.StringIO()


def _head(root):
    root = root.root if hasattr(root, "root") and not hasattr(root, "exists") else root
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=root,
                          capture_output=True, text=True).stdout.strip()


def test_registered():
    """3.1: the command is registered with its shape, and the registry finds
    ``measure`` alone."""
    commands = dispatch.commands()
    assert ("gate", "release") in commands
    command = commands[("gate", "release")]
    assert command.needs == "mounted"
    assert command.output == "gate-result"
    assert dict(command.failure) == {"gate": "release"}
    py = str(py_experiment_path())
    done = subprocess.run(
        [subprocess_fn(), "-B", "-c",
         "import sys; sys.path.insert(0, %r);" % py +
         "from vsdd.state.gate_evidence import registered_gate;"
         "print('registered' if registered_gate('release') is not None else 'missing')"],
        capture_output=True, text=True, timeout=120)
    assert "registered" in done.stdout, done.stderr


def py_experiment_path():
    from vsdd.gates import gate_release

    return Path_of(gate_release)


def Path_of(module):
    from pathlib import Path

    return Path(module.__file__).resolve().parents[2]


def subprocess_fn():
    import sys

    return sys.executable


def test_paths(tmp_path):
    """3.2 on A to H against the ``gate-result`` schema; every path carries
    the common keys."""
    from vsdd.schema import validate
    from vsdd.state.store import _registry, schema_of

    registry = _registry()
    schema = schema_of("gate-result")
    for fields in (
        {"ok": False, "passed": False, "error": "e", "failures": ["e"]},  # B
        {"ok": True, "passed": False, "error": "e", "failures": ["e"],
         "state": "pending", "retry": "again"},  # D
        {"ok": True, "passed": True, "sha": "a" * 40,
         "metrics": {"measured": []}},  # E and F
        {"ok": True, "passed": False, "sha": "a" * 40, "findings": [],
         "error": "e", "failures": ["e"]},  # G
        {"ok": False, "passed": False, "sha": "a" * 40, "error": "e",
         "failures": ["e"]},  # H
    ):
        built = gr.result("c-1", **fields)
        problems = validate(built, schema, registry)
        assert not problems, (fields, problems)
        assert built["gate"] == "release"
        for key in ("subject", "evidence", "test_output", "flaky", "findings",
                    "metrics", "failures"):
            assert key in built, key


def test_bad_config(tmp_path):
    """5.1 a: a configuration that does not load is a refusal, exit 2; a
    missing ``commands.test`` on a mounted project is path B naming the key —
    never the dispatcher's ``not mounted`` (the review's finding 7)."""
    ns = rp.make(tmp_path, stories=None, commands={})
    toml = ns.root / ".factory" / "factory.toml"
    valid = toml.read_text(encoding="utf-8")
    toml.write_text("not a toml file [[[", encoding="utf-8")
    o, e = io(), io()
    code = dispatch.main(["-C", str(ns.root), "gate", "release", "--run", "r-1",
                          "--json"], stdout=o, stderr=e, stdin_tty=True,
                         environ={"HOME": str(Path(ns.root).parents[1]),
                                  "VSDD_CALLER": story_ready.write_caller(ns.root)})
    assert code == 2
    assert "the configuration could not be loaded" in e.getvalue(), e.getvalue()
    assert "not mounted" not in e.getvalue()

    toml.write_text(valid, encoding="utf-8")
    wave_project.set_keys(ns.root, "commands", test="")
    code, result, err = _run(ns, "--run", ns.run)
    assert code == 1, (code, err)
    assert result["ok"] is False
    assert "commands.test is not configured" in result["error"], result
    assert "not mounted" not in err


def test_usage(tmp_path):
    """R2: ``--only nosuch`` and ``--repo`` are caller faults, exit 2; no
    ``--run`` is refused by the grammar. ``--only flags`` measures (flags
    off: skipped with its reason, and passed)."""
    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS))
    code, result, err = _run(ns, "--only", "nosuch", "--run", ns.run)
    assert code == 2, (code, err)
    del result
    code, result, err = _run(ns, "--only", "flags", "--run", ns.run, wait=120)
    assert code == 0, (code, err)
    assert result["passed"] is True, result
    from vsdd.flags import tree_checks as TC

    assert result["metrics"]["skipped"]["flags"] == TC.NOT_ON["off"]
    del result
    o, e = io(), io()
    code = dispatch.main(["-C", str(ns.root), "gate", "release", "--run", ns.run,
                          "--repo", "hub", "--json"], stdout=o, stderr=e,
                         stdin_tty=True,
                         environ={"HOME": str(Path(tmp_path).parents[0] if (Path(tmp_path) / "proj").exists() else tmp_path),
                                  "VSDD_CALLER": story_ready.write_caller(ns.root)})
    assert code == 2
    assert "not built" in e.getvalue()
    o, e = io(), io()
    code = dispatch.main(["-C", str(ns.root), "gate", "release", "--json"],
                         stdout=o, stderr=e, stdin_tty=True,
                         environ={"HOME": str(Path(tmp_path).parents[0] if (Path(tmp_path) / "proj").exists() else tmp_path),
                                  "VSDD_CALLER": story_ready.write_caller(ns.root)})
    assert code == 2


def test_run_refusals(tmp_path):
    """R2: a run unknown or ended is exit 1, ``ok`` false."""
    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS))
    code, result, err = _run(ns, "--run", "no-such-run")
    assert code == 1, (code, err)
    assert result["ok"] is False
    assert "the run cannot be used" in result["error"]


def test_pass_only_baseline(tmp_path):
    """O1: ``gate release --only baseline --run R`` passes; the record is
    under the cycle and the sub-record under ``<cycle>.baseline``."""
    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS))
    code, result, err = _run(ns, "--only", "baseline", "--run", ns.run,
                             wait=540)
    assert code == 0, (result, err)
    assert result["passed"] is True, result["failures"]
    assert result["subject"] == f"{ns.cycle}.baseline"
    from vsdd.state.gate_evidence import evidence_read

    merged = evidence_read(ns.root, ns.cycle, "release", ns.head)
    assert merged["checks"]["baseline"]["passed"] is True
    assert merged["passed"] is False  # not every required check stands yet
    sub = evidence_read(ns.root, f"{ns.cycle}.baseline", "release", ns.head)
    assert sub["passed"] is True


def test_pending_then_result(tmp_path):
    """O1: ``--wait 0`` twice: pending, then the result (the job runs)."""
    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS))
    code, first, err = _run(ns, "--only", "baseline", "--run", ns.run, wait=0)
    if code == 2:
        pytest.fail(err)
    assert first.get("state") == "pending" and first["ok"] is True, (first, err)
    assert "gate release" in first["retry"]
    deadline = __import__("time").monotonic() + 120
    final = {}
    while __import__("time").monotonic() < deadline:
        code, final, err = _run(ns, "--only", "baseline", "--run", ns.run,
                                wait=20)
        if final.get("state") != "pending":
            break
    assert final.get("state") != "pending"
    assert final["passed"] is True, final.get("failures")


def test_measured_after_baseline(tmp_path):
    """O2: after the baseline, the measured call runs the others; either
    again at that head is served; after a fix round moved the head, every due
    check is measured again."""
    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS))
    _run(ns, "--only", "baseline", "--run", ns.run)
    code, result, err = _run(ns, "--run", ns.run)
    assert code == 0, (result, err)
    assert result["passed"] is True, result["failures"]
    assert result["metrics"]["measured"] == ["formal", "perf", "ui", "flags"]
    code, served, err = _run(ns, "--run", ns.run)
    assert served["metrics"]["cached"] is True
    # a fix round moves the head: everything due again, no pass carried
    wave_project.deliver(ns, STORY, {"tally/again.py": "y = 2\n"})
    ns.head = _head(ns.root)
    code, again, err = _run(ns, "--run", ns.run)
    assert again["passed"] is True, again.get("failures")
    assert again["metrics"]["measured"] == ["baseline", "formal", "perf", "ui", "flags"]
    assert again["metrics"]["cached"] is False


def test_nothing_due(tmp_path):
    """O4: ``--only perf`` with no ``commands.bench``: exit 0, the reason in
    ``metrics.skipped``, a record."""
    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS))
    code, result, err = _run(ns, "--only", "perf", "--run", ns.run)
    assert code == 0, (result, err)
    assert result["passed"] is True
    assert result["metrics"]["skipped"]["perf"] == "commands.bench is not configured"
    from vsdd.state.gate_evidence import evidence_read

    sub = evidence_read(ns.root, f"{ns.cycle}.perf", "release", ns.head)
    assert sub["passed"] is True


def test_trivial_route(tmp_path):
    """O3: route ``trivial``: the suite and traceability only."""
    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS), route="trivial")
    code, result, err = _run(ns, "--run", ns.run)
    assert code == 0, (result, err)
    assert result["metrics"]["measured"] == ["baseline"]
    assert result["metrics"]["required"] == ["baseline"]


def test_hotfix_target(tmp_path, monkeypatch):
    """O3, Q2: the head of a hotfix cycle is ``target_of``'s; with the module
    absent and a hotfix cycle, path B."""
    from vsdd.state import worktrees

    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS), route="hotfix")
    from vsdd.state.cycles import cycle_read, cycle_write

    record = cycle_read(ns.root, ns.cycle) or {}
    record["kind"] = "hotfix"
    cycle_write(ns.root, record)

    def fake_target(root, config, cycle):
        return "hotfix/1.0.1", _head(ns.root)

    monkeypatch.setattr(worktrees, "target_of", fake_target, raising=False)
    code, result, err = _run(ns, "--run", ns.run)
    assert code == 0, (result, err)
    assert result["sha"] == _head(ns.root)

    real = getattr(worktrees, "target_of", None)
    try:
        del worktrees.target_of
        code, result, err = _run(ns, "--run", ns.run)
        assert code == 1
        assert result["ok"] is False
        assert "worktrees.target_of is not built" in result["error"]
    finally:
        if real is not None:
            worktrees.target_of = real


def test_relayed(tmp_path):
    """Q4: through the real ``step-results``: after ``--only baseline`` a
    relayed pass of the whole gate is blocked and the same entry with the
    subject ``<C>.baseline`` passes; after the measured call both pass."""
    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS))
    code, result, err = _run(ns, "--only", "baseline", "--run", ns.run)
    assert code == 0, (result, err)
    sha = result["sha"]
    blocked = {"gate": "release", "subject": ns.cycle, "sha": sha,
               "passed": True}
    assert _blocks(ns, [blocked]), "a relayed whole-gate pass is blocked"
    keep = {"gate": "release", "subject": f"{ns.cycle}.baseline", "sha": sha,
            "passed": True}
    assert not _blocks(ns, [keep]), keep
    _run(ns, "--run", ns.run)
    assert not _blocks(ns, [blocked]), "after the measured call both pass"


def _blocks(ns, entries) -> list:
    """What the real step-results rule answers for relayed gate entries."""
    from vsdd.rules.step_results import _gate_blocks

    return _gate_blocks(ns.root, {"gates": entries})


def test_served_only(tmp_path):
    """Q4 (2), the review's finding 4: a served ``--only`` call answers
    under ``<C>.<check>`` with that record's evidence and passed, and the
    relay of the served pass is accepted."""
    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS))
    code, first, err = _run(ns, "--only", "perf", "--run", ns.run)
    assert code == 0, (first, err)
    assert first["subject"] == f"{ns.cycle}.perf"
    code, served, err = _run(ns, "--only", "perf", "--run", ns.run)
    assert code == 0, (served, err)
    assert served["metrics"]["cached"] is True, served["metrics"]
    assert served["subject"] == f"{ns.cycle}.perf"
    assert served["metrics"]["only"] == "perf"
    from vsdd.state.gate_evidence import evidence_read

    sub = evidence_read(ns.root, f"{ns.cycle}.perf", "release", served["sha"])
    assert sub is not None and sub["passed"] is True
    keep = {"gate": "release", "subject": f"{ns.cycle}.perf",
            "sha": served["sha"], "passed": True}
    assert not _blocks(ns, [keep]), "the relay of the served pass is accepted"


def test_route_skip_reason(tmp_path):
    """D8, the review's finding 9 part 2: ``--only`` on a check the route
    keeps no row of is skipped naming the route, the record's entry holds
    the reason in its ``rows``, and the served repeat answers it — the
    entry is no pass without a reason (break: ``rows`` back to ``{}``),
    answered once on the served repeat though the reason stands in every
    row of the entry (the confirmation's finding C2-1; break: the join
    without de-duplication)."""
    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS), route="trivial")
    code, result, err = _run(ns, "--only", "perf", "--run", ns.run)
    assert code == 0, (result, err)
    assert "keeps no row of it" in result["metrics"]["skipped"].get("perf", ""), \
        result["metrics"]["skipped"]
    from vsdd.state.gate_evidence import evidence_read

    sub = evidence_read(ns.root, f"{ns.cycle}.perf", "release", result["sha"])
    assert sub is not None and sub["passed"] is True
    # the merged record's entry carries the reason in its rows
    record = evidence_read(ns.root, ns.cycle, "release", result["sha"])
    entry = record["checks"]["perf"]
    assert entry["passed"] is True
    assert any("keeps no row of it" in one
               for one in (entry.get("rows") or {}).values()), entry
    # and the served repeat answers it in metrics.skipped
    code, served, err = _run(ns, "--only", "perf", "--run", ns.run)
    assert code == 0, (served, err)
    assert served["metrics"]["cached"] is True, served["metrics"]
    assert "keeps no row of it" in served["metrics"]["skipped"].get("perf", ""), \
        served["metrics"]["skipped"]
    # the confirmation's finding C2-1: a check with three rows carries the
    # reason in each, and the served repeat answers it once — the first
    # call's text, not the text joined once per row
    code, first_formal, err = _run(ns, "--only", "formal", "--run", ns.run)
    assert code == 0, (first_formal, err)
    assert first_formal["metrics"]["skipped"]["formal"] == \
        "the route trivial keeps no row of it", first_formal["metrics"]
    record = evidence_read(ns.root, ns.cycle, "release", first_formal["sha"])
    assert len((record["checks"]["formal"].get("rows") or {})) == 3, \
        record["checks"]["formal"]
    code, served_formal, err = _run(ns, "--only", "formal", "--run", ns.run)
    assert code == 0, (served_formal, err)
    assert served_formal["metrics"]["cached"] is True, served_formal["metrics"]
    assert served_formal["metrics"]["skipped"]["formal"] == \
        first_formal["metrics"]["skipped"]["formal"], served_formal["metrics"]


def test_drives_the_paths(tmp_path):
    """3.2 driven through measure (the review's finding 10): B refused, E
    measured, F served, G a failed check, H a fault — each answer validated
    against the ``gate-result`` schema, E and F carrying ``proven`` and
    ``findings_total``."""
    from vsdd.schema import validate
    from vsdd.state.store import _registry, schema_of

    def validated(result, where):
        problems = validate(result, schema_of("gate-result"), _registry())
        assert not problems, (where, problems)

    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS))
    refused = gr.measure(ns.root, "", "no-such-run")           # B
    assert refused["ok"] is False
    validated(refused, "B")
    measured = gr.measure(ns.root, "", ns.run, only="baseline")  # E, one check
    assert measured["passed"] is True, measured["failures"]
    assert isinstance(measured["metrics"]["proven"], int)
    assert isinstance(measured["metrics"]["findings_total"], int)
    validated(measured, "E")
    served = gr.measure(ns.root, "", ns.run, only="baseline")    # F
    assert served["metrics"]["cached"] is True
    assert served["metrics"]["findings_total"] == 0
    assert isinstance(served["metrics"]["proven"], int)
    validated(served, "F")

    # G: a check failed at the head — a due answer moves the stamp, the
    # docs row runs and fails (the suite's text is no part of a stamp)
    wave_project.set_keys(ns.root, "commands", docs_check="exit 3")
    failed = gr.measure(ns.root, "", ns.run, only="baseline")    # G
    assert failed["passed"] is False and failed["failures"], failed
    validated(failed, "G")

    # H from a real worker: the integration worktree not the tool's. The
    # ok-false answer comes back unchanged — metrics stays empty and no
    # round is recorded for a call the gate could not measure (finding 10)
    # the rounds the failed G call recorded, read with the verify closure's
    # own subject '' (the confirmation's finding C2-2: the closure lives at
    # units/verify.json, so the cycle id as subject reads a file that is
    # never written and always answers [])
    rounds = gr.review_rounds(ns.root, "")
    assert rounds, "the failed G call recorded a round"
    import shutil as _shutil

    _shutil.rmtree(ns.root / ".worktrees" / "_integration")
    stranger = ns.root / ".worktrees" / "_integration"
    stranger.mkdir()
    (stranger / "stray.txt").write_text("a person's file\n", encoding="utf-8")
    broken = gr.measure(ns.root, "", ns.run)                     # H, worker's
    assert broken["ok"] is False
    assert "not the tool's worktree" in broken["error"], broken["error"]
    assert broken["metrics"] == {}, broken["metrics"]
    assert "needs" not in broken["metrics"]
    assert gr.review_rounds(ns.root, "") == rounds
    validated(broken, "H")

    # H: the record at the head is corrupt
    path = (ns.root / ".factory" / "local" / "evidence" / ns.cycle
            / f"release.{ns.head[:12]}.json")
    path.write_text("{not json", encoding="utf-8")
    fault = gr.measure(ns.root, "", ns.run, only="baseline")     # H
    assert fault["ok"] is False
    assert fault["sha"] == ns.head
    validated(fault, "H")


def test_log_and_report_kept(tmp_path):
    """3.4, the review's finding 10, settled with the confirmation's findings
    C1-2 and C2-3: the merged record's log holds each phase's lines once —
    the baseline phase's, then the second phase's, one footer a phase — and
    the suite's JUnit report is kept beside the record as its ``.xml``.
    Breaks: ``_kept_log`` answering '' (one footer), ``report=None`` at the
    merge (no ``.xml``), and the append in every merge — the second phase's
    lines and the footer once per check of the phase."""
    ns = rp.make(tmp_path, stories=None,
                 commands=dict(KEYS, proofs="true", fuzz="true {seconds}"),
                 modules=[{"name": "core", "paths": ["tally/**"],
                           "criticality": "high"}],
                 changes={"S-9.01": {"tally/blade.py": "x = 1\n"}})
    rp.stamp_property(ns.root, {"method": "proof", "module": "core"})
    wave_project.set_keys(ns.root, "paths", harness=["proofs/**"])
    rp.write_harness(ns, "VP-001")
    first = gr.measure(ns.root, "", ns.run, only="baseline")     # E
    assert first["passed"] is True, first["failures"]
    measured = gr.measure(ns.root, "", ns.run)                   # the rest
    assert measured["passed"] is True, measured["failures"]
    from vsdd.state.gate_evidence import evidence_dir

    directory = evidence_dir(ns.root, ns.cycle)
    text = (directory / f"release.{ns.head[:12]}.log").read_text(encoding="utf-8")
    # one footer a phase: the baseline phase's merge, then the second
    # phase's first merge — not one per check of the phase
    assert text.count("# outputs in .factory/local/tmp/") == 2, text
    # and each row line of each phase once (the second phase's proofs row
    # runs, and its line is not repeated per check merged)
    body = [one for one in text.splitlines()
            if one and one != "# outputs in .factory/local/tmp/"]
    assert body and len(body) == len(set(body)), text
    assert (directory / f"release.{ns.head[:12]}.xml").is_file(), \
        sorted(one.name for one in directory.iterdir())


def test_closure_faults(tmp_path):
    """5.1 b, the review's finding 16: a closure file that does not load is
    path B naming the file the store names — the story's closure naming
    ``story.S-9.01.json``, the cycle's verify closure naming ``verify.json``
    — never a raw StoreCorrupt out of ``measure``."""
    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS))
    units = ns.root / ".factory" / "cycles" / ns.cycle / "units"
    story_closure = units / f"story.{STORY}.json"
    verify_closure = units / "verify.json"
    good_story = story_closure.read_text(encoding="utf-8")
    # the story's closure does not load: the file is named
    story_closure.write_text("{not json", encoding="utf-8")
    result = gr.measure(ns.root, "", ns.run)
    assert result["ok"] is False, result
    assert result["failures"] == [result["error"]], result
    assert "does not load" in result["error"], result["error"]
    assert f"story.{STORY}.json" in result["error"], result["error"]
    # a store fault is worded after the file the store names
    assert "story closure" not in result["error"], result["error"]
    # the cycle's verify closure does not load: verify.json is named, the
    # story is not blamed for it
    story_closure.write_text(good_story, encoding="utf-8")
    verify_closure.write_text("{not json", encoding="utf-8")
    result = gr.measure(ns.root, "", ns.run)
    assert result["ok"] is False, result
    assert "verify.json" in result["error"], result["error"]
    assert f"story.{STORY}.json" not in result["error"], result["error"]
    # the cycle's verify closure is no story closure (the review's
    # finding 16, the second half)
    assert "story closure" not in result["error"], result["error"]


def test_ui_row_is_the_release_one(tmp_path):
    """3.6, the review's finding 1: the release's ``ui`` row is due when
    ``project.ui`` — a failing ``ui_check`` fails the gate through dispatch,
    exit 1 with a finding (break: the wave-checks row back)."""
    ns = rp.make(tmp_path, stories=None, commands=dict(KEYS, ui_check="exit 3"))
    wave_project.set_keys(ns.root, "project", **{"ui": True})
    code, result, err = _run(ns, "--only", "ui", "--run", ns.run)
    assert code == 1, (result, err)
    assert result["ok"] is True
    assert result["passed"] is False, result
    assert any("ui" in one for one in result["failures"]), result["failures"]

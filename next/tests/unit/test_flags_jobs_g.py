"""The four row lines through the real gates (plan 1.4 W1 to W3, tests
g::*): the wave gate's work in process, the release gate's work and its
routes, the sweep's own worker with its fixable, and `--only flags` on both
gates that take it."""

from tests.unit import flags_jobs_project as F
from tests.unit import gate_project
from tests.unit import wave_project
from tests.unit.test_gate_wave_job import _base, _head, delivered, _work
from vsdd.flags import tree_checks as TC
from vsdd.gates import gate_release as gr
from vsdd.gates import gate_wave as gw
from vsdd.gates import treejob

# the unit's one fixture module, registered as a plugin, never imported by hand
# (WR-flags-jobs-15)
pytest_plugins = ["tests.unit.flags_jobs_project"]


def test_wave_off(tmp_path):
    """g::wave_off — W1 with flags off: the result as at the base; the flags
    row skipped with its reason; no fixable in the wave metrics (D8 is the
    sweep's, WR-flags-jobs-12)."""
    ns = delivered(tmp_path)
    output, _ctx = _work(ns)
    assert output["passed"] is True, output["failures"]
    assert output["metrics"]["skipped"]["flags"] == TC.NOT_ON["off"]
    assert "flags" not in output["metrics"]["checks"]
    assert "fixable" not in output["metrics"]


def test_wave_on(tmp_path, pc_standin):
    """g::wave_on — W1 with flags on and a clean tree: the flags check runs,
    passes, and its evidence rides `metrics.checks.flags`."""
    ns = delivered(tmp_path)
    F.write_tables(ns.root)
    F.write_record(ns.root, "checkout_v2", story=gate_project.STORY)
    F.commit_files(ns.root, {"src/flagwire.py": F.WIRE_BODY})
    output, _ctx = _work(ns)
    assert output["passed"] is True, output["failures"]
    row = output["metrics"]["checks"]["flags"]
    assert row["passed"] is True
    assert "evidence" in row and row["evidence"]["rows"]
    # `fixable` is the sweep's key list, never the wave's (D8)
    assert "fixable" not in output["metrics"]
    assert "fixable" not in row
    # an earlier wave record is measured once more: the table moved
    assert "flags" in [name for name, _row in gw.CHECKS]


def test_wave_fix_unit(tmp_path, pc_standin):
    """g::wave_fix_unit — a refusing tree fails the gate, and the finding
    the fix unit would carry is in the job's answer."""
    ns = delivered(tmp_path)
    F.write_tables(ns.root)
    files = {
        "src/flagwire.py": F.WIRE_BODY,
        "src/stray.py": 'from flagwire import enabled\n\nvalue = enabled("no_record")\n',
    }
    F.commit_files(ns.root, files)
    output, _ctx = _work(ns)
    assert output["passed"] is False, output["failures"]
    assert any(f.startswith("flags: F-REGISTERED") for f in output["failures"])
    made = [f for f in output["findings"]
            if f["spec_ref"] == "F-REGISTERED:no_record"]
    assert made, output["findings"]
    assert "flags" in output["metrics"]["checks"]
    assert output["metrics"]["checks"]["flags"]["passed"] is False


def test_release(tmp_path, pc_standin):
    """g::release — W2 through the release gate's own worker
    (`gate_release.work`, WR-flags-jobs-12): `--only baseline` with the
    runbook gone refuses with the coded finding whose key rides the
    `runbook` check (WR-flags-jobs-4); the runbook restored, the full run
    passes and the served repeat answers from the record; the `flags` row
    of the release carries no F-RUNBOOK finding, which FORMS keeps the
    sweep's alone."""
    ns = delivered(tmp_path)
    F.write_tables(ns.root)
    F.write_record(ns.root, "checkout_v2", story=gate_project.STORY)
    F.commit_files(ns.root, {"src/flagwire.py": F.WIRE_BODY,
                             "docs/runbook.md": F.RUNBOOK_BODY,
                             "defs/flags.toml": F.DEFS_BODY,
                             "lib/bypass.py": "# none\n"})
    output, _ctx = _work_release(ns)
    assert output["passed"] is True, output["failures"]
    assert "runbook" in [row for _check, row, _target in gr.ROWS]
    # the runbook gone: `--only baseline` refuses through the worker, and
    # the refusal's key spells the check it rode — `runbook`, not `flags`
    ns.root.joinpath("docs/runbook.md").unlink()
    head_miss = F.commit_files(ns.root, {})
    refused, _ctx = _work_release(ns, only="baseline")
    assert refused["passed"] is False, refused
    made = [f for f in refused["findings"]
            if f["spec_ref"].startswith("F-RUNBOOK.")]
    assert made, refused
    assert all(":c-1/runbook.F-RUNBOOK.missing:" in f["key"]
               for f in made), [f["key"] for f in made]
    # the same scope's `flags` row refuses nothing of F-RUNBOOK — the form
    # is the sweep's alone, never twice under one key (WR-flags-jobs-4)
    judged = TC._judged(F.make_scope(ns.root, gate="release", head=head_miss),
                        {}, "flags")
    assert not [f for f in judged.findings
                if f["spec_ref"].startswith("F-RUNBOOK.")], judged.findings
    assert not [f for f in judged.failures if "F-RUNBOOK" in f], judged.failures
    # the runbook back: the full run passes, and every F-RUNBOOK finding it
    # holds still rides the `runbook` check, never the release's `flags` row
    F.commit_files(ns.root, {"docs/runbook.md": F.RUNBOOK_BODY})
    full, _ctx = _work_release(ns)
    assert full["passed"] is True, full["failures"]
    rows = full["metrics"]["rows"]
    assert rows.get("flags") == "passed" and rows.get("runbook") == "passed", rows
    ridden = [f for f in full["findings"]
              if f["spec_ref"].startswith("F-RUNBOOK.")]
    assert all("/runbook." in f["key"] for f in ridden), [f["key"] for f in ridden]
    # the served answer (path F): the standing record at the head is
    # served, every selected check standing
    served = gr.measure(ns.root, "", ns.run, wait=30.0)
    assert served["passed"] is True, served.get("failures")
    assert served["metrics"].get("cached") is True, served["metrics"]
    assert served["metrics"]["checks"].get("flags") == "passed"


def test_routes(tmp_path):
    """g::routes — D9: `hotfix` keeps `runbook`, not `flags`; `trivial`
    neither; `standard` both."""
    trivial = treejob.load([(n, t) for _c, n, t in gr.ROWS
                            if n in gr._route_rows("trivial")])
    hotfix = treejob.load([(n, t) for _c, n, t in gr.ROWS
                           if n in gr._route_rows("hotfix")])
    standard = treejob.load([(n, t) for _c, n, t in gr.ROWS])
    assert "flags" not in [c.name for c in trivial]
    assert "runbook" not in [c.name for c in trivial]
    assert "runbook" in [c.name for c in hotfix]
    assert "flags" not in [c.name for c in hotfix]
    assert {"runbook", "flags"} <= {c.name for c in standard}
    assert gr.required("standard") == ("baseline", "formal", "perf", "ui", "flags")
    assert "flags" not in gr.required("hotfix")
    assert "flags" not in gr.required("trivial")


def test_sweep(tmp_path, pc_standin):
    """g::sweep — W3 through the sweep's own worker `GS.work`: the fixable
    keys are the bypass, default and runbook ones, and a due flag is not
    fixable until the lifecycle module says so (WR-flags-jobs-3)."""
    from tests.unit import sweep_project as sp

    ns = sp.project(tmp_path, commands={"audit": "true"})
    F.write_tables(ns.root)
    _commit_integration(ns, {
        "src/flagwire.py": F.WIRE_BODY,
        "src/due.py": 'value = enabled("due_flag")\n',
        "defs/flags.toml": F.DEFS_BODY,
        "lib/byp.py": 'OVERRIDES["sweep_bypass"] = True\n',
        "docs/runbook.md": F.RUNBOOK_BODY,
    })
    F.write_record(ns.root, "checkout_v2", story=gate_project.STORY)
    F.write_record(ns.root, "due_flag", story=gate_project.STORY,
                   **{"remove_when": "date:2026-01-01"})
    from tests.unit.test_flags_jobs_m import _enable

    _enable(ns.root, "due_flag")
    # the removal row reads live records: the record's story delivered
    F.deliver(ns.root, gate_project.STORY)
    output = sp.in_process(ns, only="flags")
    # the sweep's own rows refuse nothing: a finding with no failure line
    # leaves the row passing (3.2)
    assert output["passed"] is True, output["failures"]
    row = output["metrics"]["checks"]["flags"]
    assert row["passed"] is True
    fixable = output["metrics"]["fixable"]
    assert isinstance(fixable, list)
    findings = output["findings"]
    bypass = [f for f in findings if f["spec_ref"].startswith("F-INTERFACE")]
    assert bypass and bypass[0]["key"] in fixable
    due = [f for f in findings if f["spec_ref"] == "remove-due"]
    assert due and due[0]["key"] not in fixable
    # no unmeasured finding is fixable, whoever's row raised it (WR-3)
    unmeasured = [f for f in findings if f["spec_ref"].endswith(":unmeasured")]
    for made in unmeasured:
        assert made["key"] not in fixable


def test_unmeasured_never_fixable(tmp_path, pc_standin):
    """g::unmeasured_never_fixable — WR-flags-jobs-3: a sweep whose
    `runbook` key is empty measures F-RUNBOOK as cannot-measure, and no
    `<row>:unmeasured` key rides `fixable`."""
    from tests.unit import sweep_project as sp

    ns = sp.project(tmp_path, commands={"audit": "true"})
    F.write_tables(ns.root, extra={"runbook": ""})
    _commit_integration(ns, {
        "src/flagwire.py": F.WIRE_BODY,
        "defs/flags.toml": F.DEFS_BODY,
        "lib/byp.py": 'OVERRIDES["sweep_bypass"] = True\n',
    })
    F.write_record(ns.root, "checkout_v2", story=gate_project.STORY)
    output = sp.in_process(ns, only="flags")
    findings = output["findings"]
    unmeasured = [f for f in findings if f["spec_ref"].endswith(":unmeasured")]
    assert unmeasured, (output["failures"], findings)
    assert any(f["spec_ref"] == "F-RUNBOOK:unmeasured" for f in unmeasured)
    fixable = output["metrics"].get("fixable")
    assert isinstance(fixable, list)
    for made in unmeasured:
        assert made["key"] not in fixable, (made["key"], fixable)


def _commit_integration(ns, files: dict) -> None:
    """Plant ``files`` at the sample root, commit, and move the sample's
    head: the worker materialises the integration worktree at the head
    itself, `.worktrees` is gitignored, and a plain directory there is
    refused — so the files ride the commit, not the worktree."""
    import subprocess

    for name, body in files.items():
        path = ns.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")

    def git(*args):
        done = subprocess.run(["git", *args], cwd=ns.root, capture_output=True,
                              text=True)
        if done.returncode != 0:
            raise AssertionError(f"git {args} failed: {done.stdout} {done.stderr}")
        return done.stdout

    git("add", "-A")
    git("-c", "user.email=t@x", "-c", "user.name=t", "commit", "-qm", "planted")
    ns.head = git("rev-parse", "HEAD").strip()


def _work_release(ns, *, only="", key="job00000rel000"):
    """`gate_release.work` in process over the sample: the release worker
    W2 names (the wave worker would measure another gate)."""
    args = dict(cycle=ns.cycle, run=ns.run, head=_head(ns.root),
                base=_base(ns), only=only)
    ctx = wave_project.job_context(ns.root, key=key, **args)
    return gr.work(ctx), ctx


def test_only(tmp_path, pc_standin):
    """g::only — `--only flags` is a real row of both gates that take it:
    the release measures the flags row alone, the sweep answers with its
    fixable, and neither refuses the option (GS-4)."""
    ns = delivered(tmp_path)
    F.write_tables(ns.root)
    F.write_record(ns.root, "checkout_v2", story=gate_project.STORY)
    F.commit_files(ns.root, {"src/flagwire.py": F.WIRE_BODY,
                             "docs/runbook.md": F.RUNBOOK_BODY,
                             "defs/flags.toml": F.DEFS_BODY,
                             "lib/bypass.py": "# none\n"})
    output, _ctx = _work_release(ns, only="flags")
    # the release result names the row state per check: `flags` ran and
    # passed, and no baseline row ran beside it
    assert output["passed"] is True, output["failures"]
    assert output["metrics"]["rows"].get("flags") == "passed"
    assert "baseline" not in output["metrics"]["rows"]

    from tests.unit import sweep_project as sp

    ns2 = sp.project(tmp_path / "sweep", commands={"audit": "true"})
    F.write_tables(ns2.root)
    _commit_integration(ns2, {
        "src/flagwire.py": F.WIRE_BODY,
        "defs/flags.toml": F.DEFS_BODY,
        "docs/runbook.md": F.RUNBOOK_BODY,
    })
    F.write_record(ns2.root, "checkout_v2", story=gate_project.STORY)
    output = sp.in_process(ns2, only="flags")
    assert "flags" in output["metrics"]["checks"], output["failures"]
    assert output["metrics"]["checks"]["flags"]["passed"] is True


def test_choice_in_spec(tmp_path, pc_standin, monkeypatch):
    """g::choice_in_spec — 1.3's second row through the real worker: the
    spec row relays a refusing spec gate (the flag-choice finding
    F-CHOICE, whose maker is flags-plan's), and no finding of the spec
    check rides `fixable` (WC3-15, WR-flags-jobs-12)."""
    from vsdd.gates import gate_spec, treejob as tj
    from tests.unit import sweep_project as sp

    ns = sp.project(tmp_path, commands={"audit": "true"})
    F.write_tables(ns.root)
    _commit_integration(ns, {
        "src/flagwire.py": F.WIRE_BODY,
        "defs/flags.toml": F.DEFS_BODY,
        "docs/runbook.md": F.RUNBOOK_BODY,
    })
    F.write_record(ns.root, "checkout_v2", story=gate_project.STORY)
    scope = F.make_scope(ns.root, gate="sweep", head=ns.head)
    made = tj.finding(
        scope, "spec",
        title="the flag choice of checkout_v2 is undecided",
        observed="the flag's approved proposal names no decision",
        repro="the flag checkout_v2 has no decided choice: record it in the "
              "specification and approve it",
        path=".factory/factory.toml",
        clause="F-CHOICE:checkout_v2",
        category="spec",
        owner="architect",
    )

    def refusing(root, run="", sweep_run="", *, full=False, holdout=False):
        return {"ok": True, "passed": False,
                "failures": ["the flag choice of checkout_v2 is undecided"],
                "findings": [made],
                "metrics": {"files": 3, "warnings": 0, "walled": 0}}

    monkeypatch.setattr(gate_spec, "measure", refusing)
    output = sp.in_process(ns)
    fixable = output["metrics"].get("fixable") or []
    # the spec refusal is relayed, its key riding the spec check
    spec_findings = [f for f in output["findings"]
                     if "/spec." in str(f.get("key", ""))]
    assert any(f["spec_ref"] == "F-CHOICE:checkout_v2"
               for f in spec_findings), output["findings"]
    # a finding's key spells the subject and the check it rode: the flags
    # row's keys are the only ones `fixable` may hold
    flags_keys = {f["key"] for f in output["findings"]
                  if "/flags." in str(f.get("key", ""))}
    assert set(fixable) <= flags_keys, (fixable, flags_keys)
    for made in spec_findings:
        assert made["key"] not in fixable


def test_rows_measure_never_crash(tmp_path, pc_standin):
    """g::rows_measure_never_crash (ORCH-233) — with flags on through the
    plan stand-in, the `flags` row of all three gates is measured, never
    crashed: no run's answer holds a line that begins
    `check flags crashed`."""
    from tests.unit import sweep_project as sp

    ns = delivered(tmp_path)
    F.write_tables(ns.root)
    F.write_record(ns.root, "checkout_v2", story=gate_project.STORY)
    F.commit_files(ns.root, {"src/flagwire.py": F.WIRE_BODY,
                             "docs/runbook.md": F.RUNBOOK_BODY,
                             "defs/flags.toml": F.DEFS_BODY,
                             "lib/bypass.py": "# none\n"})
    wave, _ctx = _work(ns)
    release, _ctx = _work_release(ns)
    sweep_ns = sp.project(tmp_path / "sweep", commands={"audit": "true"})
    F.write_tables(sweep_ns.root)
    _commit_integration(sweep_ns, {
        "src/flagwire.py": F.WIRE_BODY,
        "defs/flags.toml": F.DEFS_BODY,
        "docs/runbook.md": F.RUNBOOK_BODY,
    })
    F.write_record(sweep_ns.root, "checkout_v2", story=gate_project.STORY)
    sweep = sp.in_process(sweep_ns, only="flags")
    for name, output in (("wave", wave), ("release", release),
                         ("sweep", sweep)):
        crashed = [f for f in output["failures"]
                   if f.startswith("check flags crashed")]
        assert not crashed, (name, output["failures"])
    # the flags row itself: measured and passed in all three gates, the
    # release carrying no sweep-only refusal (WR-flags-jobs-4)
    assert wave["metrics"]["checks"]["flags"]["passed"] is True, wave["failures"]
    assert release["metrics"]["rows"]["flags"] == "passed", release["failures"]
    assert sweep["metrics"]["checks"]["flags"]["passed"] is True, sweep["failures"]

"""FJ-7's seam (wave-4 ORDER.md 6.1 row 5), as ``hub-deliver`` built it: at
a hub the flags row measures the member ``scope.repo`` names — its own
failures, never ``in a hub`` — and the hub-level row (no ``repo``) still
refuses. The row tests ``scope.repo`` and never decides from
``scope.config``."""

from __future__ import annotations

from tests.unit.hub_project import SESSION, make_hub
from vsdd.flags import tree_checks
from vsdd.gates import treejob
from vsdd.state import hub as SH
from vsdd.state import locks
from vsdd.state import worktrees as WT


def _scope(hub, gate: str, site) -> treejob.Scope:
    repo = site.name
    return treejob.Scope(
        root=hub, gate=gate, subject="c-1", cycle="c-1", base="", head="",
        tree=WT.integration_path(hub, repo) if repo else hub,
        config=site.config, key="cross", repo=repo,
    )


def test_the_three_gates_flags_row_fails_in_a_hub(tmp_path):
    hub = make_hub(tmp_path)
    factory = hub / ".factory" / "factory.toml"
    factory.write_text(
        factory.read_text()
        + '\n[flags]\nenabled = true\n\n[flags.approved]\ndecision = "ADR-010"\n')
    # the sites the gates resolve themselves: one run over the hub, the
    # member's site out of GH.sites (the widening's WR-hub-gates-10)
    site = SH.site(hub, "")
    run = locks.run_begin(
        hub, scope=SH.scopes(hub, site)[0], workflow="wave", subject="",
        session=SESSION, cycle="c-1", repository="", stories=[],
    )["run"]["id"]
    from vsdd.gates import hubgate

    sites = hubgate.sites(hub, run, repo="api")
    assert [one.name for one in sites] == ["api"]
    for gate in ("wave", "release", "sweep"):
        outcome = tree_checks.measure(_scope(hub, gate, sites[0]))
        joined = " ".join(outcome.failures)
        # the member is measured: its own findings, never the hub refusal
        assert "in a hub" not in joined, (gate, outcome.failures)
        assert joined, (gate, outcome.failures)  # the runbook is missing
    # a hub-level site, no repo: the root's own configuration says hub
    hub_level = SH.site(hub, "")
    assert hub_level.name == ""
    outcome = tree_checks.measure(_scope(hub, "wave", hub_level))
    assert "in a hub" in " ".join(outcome.failures)
    # the real gates at a hub with --repo api and [flags] on: the member is
    # measured (FJ-7), the hub refusal names no failure of theirs
    import subprocess

    from tests.unit.hub_project import admitted_story
    from vsdd.gates import gate_release, gate_sweep, gate_wave
    from vsdd.state.cycles import closure_update

    (tmp_path / "gates").mkdir()
    hub2 = make_hub(tmp_path / "gates")
    factory2 = hub2 / ".factory" / "factory.toml"
    factory2.write_text(
        factory2.read_text()
        + '\n[flags]\nenabled = true\nrunbook = "runbook.md"\n\n'
        + '[flags.approved]\ndecision = "ADR-010"\n')
    # the runbook the F-RUNBOOK clause reads, on both members' tips so the
    # members' integration worktrees hold it
    for rel in ("repos/api", "repos/web é"):
        (hub2 / rel / "runbook.md").write_text(
            "## Kill switch\nFlip it here.\n\n## Verify a rollback\nDo this.\n",
            encoding="utf-8")
        subprocess.run(["git", "-C", str(hub2 / rel), "add", "-A"],
                       check=True, capture_output=True, text=True)
        subprocess.run(
            ["git", "-C", str(hub2 / rel), "-c", "user.email=factory@example.test",
             "-c", "user.name=Factory Test", "commit", "-qm", "the runbook"],
            check=True, capture_output=True, text=True)

    from tests.unit.hub_project import vsdd as hub_vsdd

    code, out, err = hub_vsdd(hub2, "config", "set", "commands.test",
                              "echo '<testsuite/>' > report.xml",
                              tmp=tmp_path / "gates")
    assert code == 0, (out, err)
    code, out, err = hub_vsdd(hub2, "config", "set", "commands.test_report",
                              "junit:report.xml", tmp=tmp_path / "gates")
    assert code == 0, (out, err)
    hub2_site = SH.site(hub2, "")
    gates_run = locks.run_begin(
        hub2, scope=SH.scopes(hub2, hub2_site)[0], workflow="wave", subject="",
        session=SESSION, cycle="c-1", repository="", stories=[],
    )["run"]["id"]
    admitted_story(hub2, tmp_path / "gates", story="S-1.01", repo="api")
    admitted_story(hub2, tmp_path / "gates", story="S-2.01", repo="web")
    closure_update(hub2, "c-1", "plan", "",
                   lambda r: r.setdefault("waves", {}).update(
                       {"W-01": ["S-1.01", "S-2.01"]}))

    def _head_at(rel: str) -> str:
        return subprocess.run(["git", "-C", str(hub2 / rel),
                               "rev-parse", "HEAD"],
                              capture_output=True, text=True, check=True).stdout.strip()

    for story, rel in (("S-1.01", "repos/api"), ("S-2.01", "repos/web é")):
        member_head = _head_at(rel)
        closure_update(hub2, "c-1", "story", story,
                       lambda r, h=member_head: r.setdefault("delivery", {}).update(
                           merged_sha=h))
    wave_out = gate_wave.measure(hub2, "W-01", gates_run, repo="api", wait=180)
    # FJ-7: with repo= the member is measured, not refused for the hub
    assert "cannot measure: in a hub" not in " ".join(wave_out.get("failures") or []), wave_out
    release_out = gate_release.measure(hub2, "", gates_run, repo="api", wait=180)
    assert "cannot measure: in a hub" not in " ".join(release_out.get("failures") or []), release_out
    sweep_run = locks.run_begin(
        hub2, scope=SH.scopes(hub2, hub2_site)[0], workflow="maintain", subject="",
        session=SESSION, cycle="c-1", repository="", stories=[],
        parent=gates_run,
    )["run"]["id"]
    sweep_out = gate_sweep.measure(hub2, "", sweep_run, repo="api", wait=180)
    assert "cannot measure: in a hub" not in " ".join(sweep_out.get("failures") or []), sweep_out

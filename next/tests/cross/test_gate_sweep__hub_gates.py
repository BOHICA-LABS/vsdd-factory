"""The sweep at a hub measures the run's member (the plan's 3.1): the run's
``repository`` selects the site; with none, the refusal names the members."""

from __future__ import annotations

from tests.unit.hub_project import SESSION, make_hub
from vsdd.gates import hubgate
from vsdd.state import hub as SH
from vsdd.state import locks


def test_sweep_sites_follow_the_run(tmp_path):
    hub = make_hub(tmp_path)
    site = SH.site(hub, "")
    run = locks.run_begin(
        hub, scope=SH.scopes(hub, site)[0], workflow="maintain", subject="",
        session=SESSION, cycle="c-1", repository="", stories=[],
    )["run"]["id"]
    # the run's repository empty and no --repo: the sweep answers the
    # refusal naming the command and the members
    from vsdd.gates import gate_sweep

    answer = gate_sweep.measure(hub, "", run)
    assert answer["ok"] is False
    assert answer["error"].startswith("gate sweep at a hub needs --repo <name>")
    # the member's run: the repository selects the site, whose view governs
    # and whose tree is the member's own
    run_api = locks.run_begin(
        hub, scope=SH.scopes(hub, SH.site(hub, "api"))[0], workflow="wave",
        subject="", session=SESSION, cycle="c-1", repository="api", stories=[],
    )["run"]["id"]
    sites = hubgate.sites(hub, run_api, repo="", every=False)
    assert [one.name for one in sites] == ["api"]
    from vsdd.state import worktrees as WT

    assert WT.integration_path(hub, "api") == (
        sites[0].root / ".worktrees" / "_integration" / "api")
    # the member's sweep measured through the real gate: the member's own
    # head, read in the member (the widening's WR-hub-gates-10)
    from vsdd.gates import gate_sweep

    answer = gate_sweep.measure(hub, "", run_api, repo="api", wait=180)
    assert answer["ok"] is True, answer
    assert answer["sha"] == _member_head(hub)


def _member_head(hub) -> str:
    import subprocess

    done = subprocess.run(["git", "rev-parse", "HEAD"],
                          cwd=hub / "repos" / "api", capture_output=True,
                          text=True, check=True)
    return done.stdout.strip()

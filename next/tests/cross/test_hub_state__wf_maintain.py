"""The cross test of `hub-state` (S1, S2a, S3) and `wf-maintain` (W11):
`survey maintain` takes `--repo` at a hub and refuses it in a single
project, and the frame row reads the member's site (wave-4/ORDER.md 6.1
rows 6 and 7; 9.2, 9.7).

The test skips, naming `hub-state` and the promise, until
`U/hub_project.py` (a hub with the members `api` and `web`) is on the tree.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import unicodedata
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
PROMISE = (
    "hub-state (S1, S2a, S3) is not on this tree yet: the promise is "
    "ORDER.md 9.2 and 9.7 (survey maintain --repo at a hub answers the "
    "member's tree and the sweeps due by the member's view; refused in a "
    "single project)")


def test_maintain_at_a_hub() -> None:
    import pytest

    hub_builder = NEXT / "tests" / "unit" / "hub_project.py"
    if not hub_builder.exists():
        pytest.skip(PROMISE)
    pytest.importorskip("tests.unit.hub_project")

    from tests.unit import wf_maintain_project as wfmp
    from tests.unit.hub_project import make as make_hub

    with make_hub() as root:
        # In a single project --repo is refused (M1), exit 2, ok false.
        code, data, err = wfmp.survey(root.single, "--repo", "api")
        assert code == 2, (code, err)
        assert data["ok"] is False
        assert "not a hub" in data["error"], data["error"]

        # The script relays the refusal: the run's answer is blocked, only
        # the clerk ran and it asked the survey once more (ORDER.md 9.7).
        scenario = NEXT / "tests" / "workflows" / "maintain_scenario.mjs"
        answer = Path(root.single) / "refusal.json"
        answer.write_text(json.dumps(data), encoding="utf-8")
        node = shutil.which("node")
        assert node, "node is not on PATH"
        done = subprocess.run(
            ["node", str(scenario), "replay", "clean", str(answer)],
            cwd=NEXT, capture_output=True, text=True, timeout=120)
        assert done.returncode == 0, done.stdout + done.stderr
        replayed = json.loads(done.stdout)
        assert replayed["status"] == "blocked"
        assert "not a hub" in replayed["summary"]
        # Two clerk steps, no step of any other tier: the relayed usage
        # refusal carries the relay's empty shape, `workflow` among it, and
        # the script asks once more when the answer names no workflow
        # (wf-maintain.md row B; the wave seam pins the same ask).
        assert replayed["clerkCalls"] == 2, replayed
        assert replayed["steps"] == 0, replayed
        # The answer's next is the survey's own (3.2 B).
        assert replayed["next"] == data.get("next"), replayed["next"]

        # At a hub: no --repo is refused (M3); --repo names the member,
        # whose view and integration worktree the frame row reads (9.2).
        code, data, err = wfmp.survey(root.hub)
        assert code == 2, (code, err)
        assert "needs --repo" in data["error"], data["error"]
        names = {
            "measured-sweeps", "dependency-triage", "docs-drift",
            "pattern-consistency", "scenario-freshness", "accessibility",
            "design-drift", "risks-and-assumptions", "post-release-signals",
        }
        views = {}
        for member in ("api", "web"):
            code, data, err = wfmp.survey(root.hub, "--repo", member)
            assert code == 0, (member, err)
            # The answer runs in the member's project: project_dir is the
            # member's own directory at the hub, one of the repositories
            # under repos/, never the hub's own (WR-wf-maintain-12).
            assert data.get("project_dir"), member
            member_dir = Path(data["project_dir"])
            assert member_dir != Path(root.hub), (member, member_dir)
            assert member_dir.parent == (Path(root.hub) / "repos").resolve(), (
                member, member_dir)
            # And it is that member's own directory, not the other member's:
            # the plan gives 'api at repos/api and web at repos/web é', the
            # last component compared in NFC. The break this assertion holds:
            # the survey answers the two members swapped — flip the mapping's
            # values and it fails.
            expected = {"api": "api", "web": "web é"}[member]
            assert unicodedata.normalize("NFC", member_dir.name) \
                == unicodedata.normalize("NFC", expected), (member, member_dir)
            frame = data["config"]["frame"]
            from vsdd.state import worktrees

            assert frame["tree"] == str(
                worktrees.integration_path(root.hub, repo=member))
            # At a member the tree is the member's own worktree leaf
            # `_integration/<repo>`: the integration directory is its parent.
            assert Path(frame["tree"]).parent.name == "_integration"
            # The due list is the member's view's: every sweep name is due
            # here or named with its reason, and no other name appears.
            due = [one["name"] for one in frame["sweeps"]]
            assert due, (member, frame)
            for one in due:
                assert one in names, one
            for skipped in frame["skipped"]:
                assert skipped in names, skipped
            assert set(due) | set(frame["skipped"]) == names, member
            # The member's governing configuration is its view of the hub's
            # own (D2; the hub as built writes no member-side factory.toml):
            # whether the product has a UI is read from the view
            # (WR-wf-maintain-12).
            from vsdd import hub as vh
            from vsdd.config import load

            hub_cfg = load(Path(root.hub) / ".factory" / "factory.toml")
            views[member] = {
                "ui": bool(vh.view(hub_cfg, member).get("project", "ui")),
                "due": due,
                "skipped": frame["skipped"],
            }
        # The sweep state follows the member's view: a member whose product
        # has no UI names accessibility in skipped with its reason (the hub
        # as built sets ui false, so both members skip it; a hub arranged
        # with ui true would run it, by the same view).
        for member, view in views.items():
            if view["ui"]:
                assert "accessibility" in view["due"], member
            else:
                assert "accessibility" not in view["due"], member
                assert view["skipped"]["accessibility"] == "no UI product", \
                    (member, view["skipped"])


def test_maintain_at_a_hub_with_a_ui_product_runs_the_sweep(tmp_path) -> None:
    """A hub arranged with ``project.ui = true``: every member's view
    answers ui true and the accessibility sweep is due for each member --
    the branch the hub as built (ui false for both members) is reached by
    no member (ORCH-447)."""
    from tests.unit import wf_maintain_project as wfmp
    from tests.unit.hub_project import make_hub
    from vsdd import hub as vh
    from vsdd.config import load

    hub = make_hub(tmp_path, ui=True)
    hub_cfg = load(Path(hub) / ".factory" / "factory.toml")
    views = {}
    for member in ("api", "web"):
        code, data, err = wfmp.survey(hub, "--repo", member)
        assert code == 0, (member, err)
        frame = data["config"]["frame"]
        member_ui = bool(vh.view(hub_cfg, member).get("project", "ui"))
        views[member] = {
            "ui": member_ui,
            "due": [one["name"] for one in frame["sweeps"]],
            "skipped": frame["skipped"],
        }
    # the members' views answer ui true on the arranged hub, and each runs
    # the accessibility sweep the ui-false hub names in skipped as 'no UI
    # product' (WR-wf-maintain-12, the landed assertion's branch)
    assert sum(one["ui"] for one in views.values()) == len(views), views
    for member, view in views.items():
        assert "accessibility" in view["due"], (member, view)
        assert "accessibility" not in view["skipped"], (member, view)

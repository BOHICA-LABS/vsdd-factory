"""The command in ``pr`` mode: the limit, the launcher, the pending answer
(plan delivery-pr.md 3.1; ``tc``)."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

from tests.doubles.gh import control
from tests.tool_path import with_uv
from tests.unit import delivery_fixtures as fx
from tests.unit import delivery_pr_fixtures as fp
from tests.unit import story_ready

LAUNCH = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "py" / "launch.sh"
STORY = fp.STORY

ENV_BASE = {"HOME": "", "PATH": ""}
_PATH_FLOOR = with_uv("/usr/bin:/bin:/usr/local:/usr/local/bin:/opt/homebrew/bin")

def plugin_copy(tmp_path: Path) -> Path:
    """A scratch copy of the plugin's ``py`` tree (the launcher's child
    interpreter reads the copy, never the shipped tree). It carries the real
    ``vsdd.state.remotes`` module now that team-core has landed it
    (STACK-delivery-pr-2): the stand-in of the years without it is gone."""
    import shutil

    source = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory"
    copy = tmp_path / "plugin"
    shutil.copytree(source, copy, ignore=shutil.ignore_patterns("__pycache__"))
    return copy / "py"


def _env(tmp_path: Path) -> dict:
    return {
        "HOME": str(tmp_path),
        "PATH": f"{fp.DOUBLE_DIR}{os.pathsep}{_PATH_FLOOR}",
        "GH_DOUBLE_STATE": str(tmp_path / "gh-double"),
    }


def test_limit(tmp_path, monkeypatch):
    """3.1: ``JobSpec.limit_seconds`` is
    ``(limits.gate_minutes + delivery.ci_wait_minutes) * 60``, and the spec
    the command attaches carries it."""
    from types import SimpleNamespace

    from tests.unit import _repo
    from vsdd.delivery import cmd_story_deliver
    from vsdd.delivery.cmd_story_deliver import _limit_seconds
    from vsdd.delivery.deliver import EMPTY
    from vsdd.gates import jobs

    ns = fp.deliverable_pr(tmp_path, monkeypatch)
    assert _limit_seconds(ns.root) == (60 + 30) * 60
    _repo.set_keys(ns.root, "limits", gate_minutes=1)
    _repo.set_keys(ns.root, "delivery", ci_wait_minutes=2)
    assert _limit_seconds(ns.root) == (1 + 2) * 60

    # the spec that reaches the job layer carries the limit (3.1)
    seen = {}

    def attach(root, spec, **kw):
        seen["limit"] = spec.limit_seconds
        return SimpleNamespace(
            output=dict(EMPTY, ok=False, state="refused", error="stopped at the spy"),
            pending=False,
        )

    monkeypatch.setattr(jobs, "attach", attach)
    monkeypatch.setattr(cmd_story_deliver, "_marker_of", lambda inv: None)
    inv = SimpleNamespace(root=ns.root, caller_key="x", wait=0,
                          retry_command=lambda: "")
    cmd_story_deliver.run(inv, SimpleNamespace(story=STORY, run=ns.run))
    assert seen["limit"] == (1 + 2) * 60

    # local mode waits for no CI: its limit is the gates' minutes alone
    # (WR-delivery-pr-21)
    _repo.set_keys(ns.root, "delivery", mode="local")
    assert _limit_seconds(ns.root) == 60


def test_launcher(tmp_path, monkeypatch):
    """1.4 row 1 through ``py/launch.sh cli``: exit 0, one JSON line,
    ``merged`` — pushed, pull request opened, merged at the head."""

    ns = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    control.set_checks(ns.state_dir, {"1": [fp.one_check("pass")]})
    launch = plugin_copy(tmp_path) / "launch.sh"
    done = subprocess.run(
        ["sh", str(launch), "cli", "-C", str(ns.root), "story", "deliver",
         "--story", STORY, "--run", ns.run, "--json"],
        cwd=ns.root, capture_output=True, text=True,
        env={**_env(tmp_path), "HOME": str(tmp_path),
             "VSDD_CALLER": story_ready.write_caller(ns.root)},
    )
    assert done.returncode == 0, done.stderr
    payload = json.loads(done.stdout.strip().splitlines()[-1])
    assert payload["state"] == "merged"
    assert payload["pr"] == "https://github.com/acme/tally/pull/1"
    assert fx.closure_of(ns.root, STORY)["delivery"]["state"] == "merged"
    # the merge landed on the remote's target branch (WR-delivery-pr-18)
    merged_remote = subprocess.run(
        ["git", "-C", str(ns.bare), "rev-parse", "develop"],
        capture_output=True, text=True, check=True).stdout.strip()
    assert payload["merged_sha"] == merged_remote
    # the host was asked to merge at the delivered head, with the trailer
    merges = [one for one in control.calls(ns.state_dir)
              if one["argv"][:2] == ["pr", "merge"]]
    assert merges, "the double logged no merge call"
    argv = merges[0]["argv"]
    assert argv[argv.index("--match-head-commit") + 1] == ns.head
    assert argv[argv.index("--body") + 1] == f"Factory-Story: {STORY}"
    # the story worktree is gone once the delivery merged
    assert not (ns.root / ".worktrees" / STORY).exists()


def test_pending(tmp_path, monkeypatch):
    """1.4 row 2: the checks still running at ``--wait 0`` answer ``pending``
    with exit 0; the call again answers ``merged``."""
    ns = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    control.set_checks(ns.state_dir, {"1": [fp.one_check("pending")]})
    launch = plugin_copy(tmp_path) / "launch.sh"
    first = subprocess.run(
        ["sh", str(launch), "cli", "-C", str(ns.root), "story", "deliver",
         "--story", STORY, "--run", ns.run, "--wait", "0", "--json"],
        cwd=ns.root, capture_output=True, text=True,
        env={**_env(tmp_path), "HOME": str(tmp_path),
             "VSDD_CALLER": story_ready.write_caller(ns.root)},
    )
    assert first.returncode == 0, first.stderr
    payload = json.loads(first.stdout.strip().splitlines()[-1])
    assert payload["state"] == "pending", payload

    # the checks pass while the job runs; the clerk runs the command again
    control.set_checks(ns.state_dir, {"1": [fp.one_check("pass")]})
    second = subprocess.run(
        ["sh", str(launch), "cli", "-C", str(ns.root), "story", "deliver",
         "--story", STORY, "--run", ns.run, "--json"],
        cwd=ns.root, capture_output=True, text=True,
        env={**_env(tmp_path), "HOME": str(tmp_path),
             "VSDD_CALLER": story_ready.write_caller(ns.root)},
    )
    assert second.returncode == 0, second.stderr
    done = json.loads(second.stdout.strip().splitlines()[-1])
    assert done["state"] == "merged", done

    # the job waited on CI: the checks were polled through the wait, which is
    # what the pending answer waited for (WR-delivery-pr-10)
    checks_calls = [one for one in control.calls(ns.state_dir)
                    if one["argv"][:2] == ["pr", "checks"]]
    assert checks_calls, "the CI wait never polled the checks"


def test_usage_exit_two(tmp_path, monkeypatch):
    """Exit 2 on a story id that is not one (3.1's usage). The call's judged
    caller (finding C1-2) lets the usage refusal answer in person, not the
    origin refusal a call with no verdict earns."""
    ns = fp.deliverable_pr(tmp_path, monkeypatch)
    fp.remote_choice(monkeypatch)
    done = subprocess.run(
        ["sh", str(LAUNCH), "cli", "-C", str(ns.root), "story", "deliver",
         "--story", "not-a-story", "--run", "r-1"],
        cwd=ns.root, capture_output=True, text=True,
        env={**_env(tmp_path), "HOME": str(tmp_path),
             "VSDD_CALLER": story_ready.write_caller(ns.root)},
    )
    assert done.returncode == 2, done.stderr
    assert "not a story id" in done.stderr, done.stderr
    assert "[origin/" not in done.stderr, done.stderr

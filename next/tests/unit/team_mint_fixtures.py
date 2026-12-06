"""The team-mint unit's shared fixtures (WR-team-mint-10).

A support module, never a test module: the unit's test files declare it
with ``pytest_plugins = ["tests.unit.team_mint_fixtures"]`` and its
fixtures resolve by name. It is the unit's own file, not a growth of the
suite's one shared ``tests/conftest.py``.
"""

from __future__ import annotations

import pytest

__all__: list[str] = ["mint_pair"]


def _tm_git(root, *args: str, check: bool = True) -> str:
    import subprocess as _subprocess

    done = _subprocess.run(["git", "-C", str(root), *args], check=check,
                           capture_output=True, text=True)
    return done.stdout.strip()


def _tm_mounted(clone):
    """Clone B joins by the real ``vsdd init``; its own file carries the
    team's delivery keys (``_team_claims``' helper, spelled out here so the
    fixture holds one switch dance)."""
    from tests.unit.test_team_claims_take import _mounted as mount

    mount(clone)


@pytest.fixture()
def mint_pair(tmp_path):
    """The switched pair: team use committed on the state branch of both
    clones, each with a record of its own; A's remote is the shared bare
    repository. The pair ends aligned — each mount at the remote's tip,
    nothing local unpushed — so a race test's first sync spends its rounds
    on the race, not on a phantom difference a half-drained clone carries."""
    from tests.unit._team_claims import catch_up
    from tests.unit._team_sync import pair
    from vsdd.state.sync import sync as run_sync

    ns = pair(tmp_path)
    _tm_mounted(ns.clone)
    switched = run_sync(ns.origin, "claim")
    assert switched["ok"] is True, switched["error"]
    _tm_git(ns.origin / ".factory", "add", "factory.toml")
    _tm_git(ns.origin / ".factory", "-c", "user.name=A",
            "-c", "user.email=a@example.invalid", "commit", "-qm", "team on")
    catch_up(ns.clone)
    assert run_sync(ns.origin, "claim")["state"] == "synced"
    catch_up(ns.clone)
    for _round in range(2):
        assert run_sync(ns.origin, "sync")["state"] == "synced"
        catch_up(ns.clone)
        assert run_sync(ns.clone, "sync")["state"] == "synced"
    return ns

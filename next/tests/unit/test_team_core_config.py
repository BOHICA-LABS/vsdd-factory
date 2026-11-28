"""The ``[team]`` loader row (plan 3.1, D33-1 part 1) and the push's early
answer for a team (hunk H, promise P5)."""

from __future__ import annotations

import io
import json
import tomllib

import pytest

from tests.unit._repo import make_project, set_keys
from tests.unit._team_repo import (
    no_person_environment,  # noqa: F401 - autouse, finding WR-team-core-6
    team as team_repo,
)
from vsdd.cli import dispatch
from vsdd.config import ConfigError, loads
from vsdd.state import commits, gitrun

EMPTY = "schema = 1\n"


def _cli(root, *args):
    out, err = io.StringIO(), io.StringIO()
    home = str(root.parent)  # the root walk stops below home: keep it outside
    code = dispatch.main(
        ["-C", str(root), *args],
        stdout=out,
        stderr=err,
        stdin_tty=True,
        environ={"HOME": home},
    )
    return code, (json.loads(out.getvalue()) if out.getvalue().strip() else {}), err.getvalue()


class TestRows:
    def test_team_keys_load(self):
        cfg = loads(EMPTY + "[team]\nenabled = true\nmin_plugin = '1.0.0'\n")
        assert cfg.data["team"]["enabled"] is True
        assert cfg.get("team", "min_plugin") == "1.0.0"

    def test_defaults_on_every_load(self):
        cfg = loads(EMPTY)
        assert cfg.data["team"] == {"enabled": False, "min_plugin": ""}

    def test_created_file_holds_both_defaults(self, tmp_path):
        # Read with tomllib, not with loads: the loader fills the defaults
        # itself, so it cannot see a missing section (finding WR-team-core-15).
        root = make_project(tmp_path)
        data = tomllib.loads((root / ".factory" / "factory.toml").read_text(encoding="utf-8"))
        assert data["team"] == {"enabled": False, "min_plugin": ""}

    def test_config_json_prints_the_section(self, tmp_path):
        root = make_project(tmp_path)
        code, data, err = _cli(root, "config", "--json")
        assert (code, err) == (0, "")
        assert data["config"]["team"] == {"enabled": False, "min_plugin": ""}

    def test_n1_edit_in_a_file_init_wrote_loads_enabled_true(self, tmp_path):
        root = make_project(tmp_path)
        set_keys(root, "team", enabled=True)
        cfg = loads((root / ".factory" / "factory.toml").read_text(encoding="utf-8"))
        assert cfg.data["team"]["enabled"] is True

    def test_team_json_through_the_dispatcher(self, tmp_path):
        built = team_repo(tmp_path, enabled=True)
        code, data, err = _cli(built.origin, "config", "--json")
        assert (code, err) == (0, "")
        assert data["config"]["team"]["enabled"] is True
        assert data["config"]["team"]["min_plugin"] == ""


class TestClosed:
    def test_no_table(self):
        with pytest.raises(ConfigError):
            loads(EMPTY + "team = 3\n")

    def test_unknown_key(self):
        with pytest.raises(ConfigError, match="team"):
            loads(EMPTY + "[team]\nwho = 1\n")

    def test_wrong_type(self):
        with pytest.raises(ConfigError):
            loads(EMPTY + "[team]\nenabled = 'yes'\n")


class TestPushTeam:
    def test_team_enabled_pushes_nothing_and_answers_team(self, tmp_path):
        built = team_repo(tmp_path, enabled=False)
        clone = built.clone
        code, data, err = _cli(clone, "init", "--auto-allow", "off")
        assert (code, data["state"]) == (0, "ready"), err
        set_keys(clone, "team", enabled=True)
        before = gitrun.git(built.origin, "rev-parse", "refs/heads/factory-artifacts")
        result = commits.push(clone)
        assert result["ok"] is True
        assert result["state"] == "team"
        assert result["pushed"] is False
        assert result["error"] == ""
        after = gitrun.git(built.origin, "rev-parse", "refs/heads/factory-artifacts")
        assert before == after  # the remote is unmoved

    def test_team_beats_state_push_off(self, tmp_path):
        """With team use on, the push is the sync's even when state.push is
        false: team is asked first (P7; finding WR-team-core-9)."""
        built = team_repo(tmp_path, enabled=False)
        clone = built.clone
        code, data, err = _cli(clone, "init", "--auto-allow", "off")
        assert (code, data["state"]) == (0, "ready"), err
        set_keys(clone, "team", enabled=True)
        set_keys(clone, "state", push=False)
        before = gitrun.git(built.origin, "rev-parse", "refs/heads/factory-artifacts")
        result = commits.push(clone)
        assert result["state"] == "team"
        assert result["ok"] is True
        assert result["pushed"] is False
        after = gitrun.git(built.origin, "rev-parse", "refs/heads/factory-artifacts")
        assert before == after  # the remote is unmoved

    def test_off_pushes_normally_and_is_synced_first(self, tmp_path):
        built = team_repo(tmp_path, enabled=False)
        code, data, err = _cli(built.clone, "init", "--auto-allow", "off")
        assert (code, data["state"]) == (0, "ready"), err
        set_keys(built.clone, "state", push=True)
        result = commits.push(built.clone)
        assert result["state"] == "synced"
        assert result["ok"] is True

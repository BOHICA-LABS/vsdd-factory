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
from vsdd.state.clone import clone_read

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


_SYNC_STATES = frozenset({
    "synced", "unpushed", "unreachable", "missing", "rewritten", "diverged",
    "blocked", "refused", "busy", "failed", "partial",
})


class TestPushTeam:
    def _team_posture(self, clone, origin_url: str) -> None:
        """The team formation the switch rows ask for before any push
        (finding WR-team-claims-C1-2: with team use on, delivery is
        mode pr with CI required, and the integration branch's remote
        named the way a team's host serves it — git's insteadOf rewrite
        puts the local origin under that address, so no test reaches a
        network host and the push itself is still the origin's
        checked-out branch refusal this fixture measures)."""
        import subprocess

        set_keys(clone, "delivery", mode="pr", ci="required")
        served = "git@github.com:vsdd-factory/pushed.git"
        subprocess.run(
            ["git", "-C", str(clone), "remote", "set-url", "shared", served],
            check=True, capture_output=True,
        )
        subprocess.run(
            ["git", "-C", str(clone), "config", f"url.{origin_url}.insteadOf", served],
            check=True, capture_output=True,
        )

    def test_team_enabled_pushes_nothing_and_answers_team(self, tmp_path):
        built = team_repo(tmp_path, enabled=False)
        clone = built.clone
        code, data, err = _cli(clone, "init", "--auto-allow", "off")
        assert (code, data["state"]) == (0, "ready"), err
        set_keys(clone, "team", enabled=True)
        self._team_posture(clone, str(built.url))
        before = gitrun.git(built.origin, "rev-parse", "refs/heads/factory-artifacts")
        result = commits.push(clone)
        # team-sync's resolution of hunk H: the team answer became the sync's
        # outcome in _push_result's keys, `ok` for `synced` only — never a
        # bare `team` state, and the sync really ran: the clone record
        # carries its outcome (finding WR-team-sync-12: `state in
        # _SYNC_STATES` accepted failed). The state this fixture reaches is
        # `refused` — the push is not taken by a remote that is not bare
        # ('refusing to update checked out branch:
        # refs/heads/factory-artifacts'), and `ok` is false.
        assert result["state"] == "refused", result
        assert result["ok"] is False, result
        # the sync really ran: the clone record carries its outcome (the
        # state push of the break writes no record at all)
        record = clone_read(clone)
        assert record is not None, (result, "the sync really ran: the record exists")
        assert record["sync"]["state"] == result["state"], record["sync"]
        after = gitrun.git(built.origin, "rev-parse", "refs/heads/factory-artifacts")
        if not result["pushed"]:
            assert before == after  # the remote is unmoved

    def test_team_beats_state_push_off(self, tmp_path):
        """With team use on, the push is the sync's even when state.push is
        false: team is asked first (P7; finding WR-team-core-9)."""
        built = team_repo(tmp_path, enabled=False)
        clone = built.clone
        code, data, err = _cli(clone, "init", "--auto-allow", "off")
        assert (code, data["state"]) == (0, "ready"), err
        set_keys(clone, "team", enabled=True)
        self._team_posture(clone, str(built.url))
        # The clone is on the team first: its switch's push writes the
        # record. T-SWITCH refuses the switch itself while state.push is
        # false (ORCH-713); P7 is the push of a clone already on the team.
        commits.push(clone)
        on_team = clone_read(clone)
        assert on_team is not None and on_team["how"] in ("switched", "joined"), on_team
        set_keys(clone, "state", push=False)
        before = gitrun.git(built.origin, "rev-parse", "refs/heads/factory-artifacts")
        result = commits.push(clone)
        # team on beats state.push off: the sync's outcome, never the off
        # push, and the sync really ran: the record carries its outcome.
        # The state this fixture reaches is `refused`, `ok` false.
        assert result["state"] == "refused", result
        assert result["ok"] is False, result
        # the sync's own outcome, not the switch's refusal
        assert "state.push" not in result["error"], result
        record = clone_read(clone)
        assert record is not None, (result, "the sync really ran: the record exists")
        assert record["sync"]["state"] == result["state"], record["sync"]
        after = gitrun.git(built.origin, "rev-parse", "refs/heads/factory-artifacts")
        if not result["pushed"]:
            assert before == after  # the remote is unmoved

    def test_a_diverged_team_answer_answers_ok_false(self, tmp_path):
        """WR-12 — the team answer carries `ok` for `synced` only: a
        diverged sync through the push answers with `ok` false (the break
        widens `_push_result`'s `ok` to the unpushed-family states)."""
        from tests.unit._team_sync import pair
        from vsdd.state.sync import sync as run_sync

        ns = pair(tmp_path)
        assert run_sync(ns.origin, "sync")["state"] == "synced"
        # B joins by the real init, then both sides change plain.txt's line
        import io

        from vsdd.cli import dispatch

        out, err = io.StringIO(), io.StringIO()
        code = dispatch.main(
            ["-C", str(ns.clone), "init"], stdout=out, stderr=err,
            stdin_tty=True, environ={"HOME": str(ns.clone)},
        )
        assert code == 0, err.getvalue()
        assert run_sync(ns.clone, "sync")["state"] == "synced"
        plain_a = ns.origin / ".factory" / "plain.txt"
        plain_a.write_text("changed by A alone\n", encoding="utf-8")
        assert run_sync(ns.origin, "sync")["state"] == "synced"
        plain_b = ns.clone / ".factory" / "plain.txt"
        plain_b.write_text("changed by B alone\n", encoding="utf-8")
        assert run_sync(ns.clone, "sync")["state"] == "diverged"
        answer = commits.push(ns.clone)
        assert answer["state"] == "diverged", answer
        assert answer["ok"] is False, answer
        assert answer["error"], answer

    def test_off_pushes_normally_and_is_synced_first(self, tmp_path):
        built = team_repo(tmp_path, enabled=False)
        code, data, err = _cli(built.clone, "init", "--auto-allow", "off")
        assert (code, data["state"]) == (0, "ready"), err
        set_keys(built.clone, "state", push=True)
        result = commits.push(built.clone)
        assert result["state"] == "synced"
        assert result["ok"] is True

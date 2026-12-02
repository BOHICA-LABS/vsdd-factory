"""The notice of ``vsdd init`` on a clone that joins a project with team use
off (round fix-team-notice, finding ORCH-94; decision D33, check T-JOIN): it
says what stands, in the sentence the planning close of wave 7 ruled, and it
names none of ``[team]``, ``enabled`` or ``config set`` — the way on is told
only after the team proof has passed. The break table beside it
(``fix_team_notice_breaks.json``) holds the line; every break's ``old`` is
expected to stand in its file exactly once."""

from __future__ import annotations

import json
from pathlib import Path

from tests.unit._fresh_repo import cli
from tests.unit._team_repo import team

REPO_ROOT = Path(__file__).resolve().parents[3]
TABLE = Path(__file__).with_name("fix_team_notice_breaks.json")

RULED = (
    "This state was written on another clone. If both will run the factory, "
    "first turn team use on, on the clone that has the project."
)
TOKENS = ("[team]", "enabled", "config set")


def _join(root):
    """One ``init`` row as the agent runs it (plan 1.4): no terminal, a
    caller marker."""
    return cli(root, "init", "--auto-allow", "off", tty=False, caller="agent-test")


class TestNoticeOff:
    def test_notice_off_is_the_ruled_sentence(self, tmp_path):
        built = team(tmp_path, enabled=False)
        code, data, err = _join(built.clone)
        print("NOTICE OFF (team use off):", repr(data["notice"]))
        assert (code, data["state"]) == (0, "ready"), err
        assert data["notice"] == RULED
        for token in TOKENS:
            assert token not in data["notice"], token

    def test_team_use_on_gives_no_notice(self, tmp_path):
        built = team(tmp_path, enabled=True)
        code, data, err = _join(built.clone)
        print("NOTICE ON (team use on):", repr(data["notice"]))
        assert (code, data["state"]) == (0, "ready"), err
        assert data["notice"] == ""
        assert data["team"]["use"] == "on"
        assert data["team"]["joined"] is True


class TestBreakTable:
    def test_every_break_old_stands_once_in_its_file(self):
        entries = json.loads(TABLE.read_text(encoding="utf-8"))
        assert entries, "the break table is empty"
        for entry in entries:
            text = (REPO_ROOT / entry["file"]).read_text(encoding="utf-8")
            count = text.count(entry["old"])
            assert count == 1, f"{entry['id']}: old stands {count} times"

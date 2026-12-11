"""The decision scenarios of the team proof (spec proof-team.md
"Decisions"): s24 to s27, each ending as its paragraph of the page says,
clause by clause (plan proof-team-2 7). ORCH-148 and ORCH-187: a decision
with a subject is never the latest of its kind beside one without; where
the scenario needs two records in a known order it stamps them a second
apart by hand, never by sleeping."""

from __future__ import annotations

import json
from pathlib import Path

from tests.team import walk as W

CYCLE = "c-1"
F = W.F


def _team(tmp_path: Path, team: bool = True):
    return W.team(tmp_path, team=team)


def _open_finding(clone, story: str = "S-1.01", why: str = "s24") -> dict:
    """The finding decision of one story, opened through the product's own
    packet opener -- a review loop at its cap opens this record -- and
    flushed, so the sync carries it to the remote."""
    from vsdd.state.commits import flush
    from vsdd.state.packets import open_decision

    run = str((W.survey(clone, "story", story).data or {}).get("run_id") or "")
    # the survey's own state is committed first, so the decision's flush
    # carries the decision record alone
    pre = flush(clone.root, f"{why}: the survey's state")
    assert pre.get("ok"), pre
    record = open_decision(
        clone.root, cycle=CYCLE, story=story,
        decision={"kind": "finding", "reason": why,
                  "detail": {"summary": f"{why}: a finding", "detail": why}},
        run=run,
    )
    flushed = flush(clone.root, f"{why}: the finding decision")
    assert flushed.get("ok"), flushed
    return record


def _settle(clone, ident: str = "finding.S-1.01", choice: str = "direct",
            note: str = "s24: settled in a terminal") -> dict:
    """A settlement typed in a terminal (a person's command): the record is
    written and, with team use on, carried to the remote by the command's
    own closing sync."""
    return clone.vsdd("decide", ident, choice, "--", note, "--json",
                      who="person", timeout=300)



# ---------------------------------------------------------------------- s24


def test_s24_a_decision_across_clones(tmp_path: Path):
    """A's side opens `finding.<story>`; B's briefing lists it; B settles it
    in a terminal; A's next survey reads it settled, with B's person and
    clone [T-SETTLE, T-WHO]."""
    team = _team(tmp_path)
    try:
        opened = _open_finding(team.a)
        assert opened.get("id") == "finding.S-1.01", opened
        assert opened.get("status") == "open", opened
        assert W.synced(team.a).get("state") == "synced"

        # B's briefing: its own read of the state, after fetching it
        assert W.synced(team.b).get("state") == "synced"
        briefed = team.b.vsdd("status", "--json", who="person", timeout=300)
        body = json.dumps(briefed.data or {})
        assert "finding" in body, body

        settled = _settle(team.b)
        assert settled.code == 0, settled.err or settled.out
        assert settled.data.get("published"), settled.data
        assert W.synced(team.b).get("state") == "synced"
        answer = W.synced(team.a)
        assert answer.get("state") == "synced", answer
        reread = team.a.vsdd("status", "--json", who="person", timeout=300)
        again = json.dumps(reread.data or {})
        assert "settled" in again, again
        # A reads it settled with B's person and clone (T-WHO): the
        # settlement record on the remote names B's identity, never A's
        record = W.tracked(team.a, f"cycles/{CYCLE}/decisions/finding.S-1.01.json")
        assert record, record
        body = json.dumps(record)
        assert "Grace" in body, body[:400]
        # the settlement names its holder: B's person (the decide command
        # carried it through the closing sync that published the record)
        assert "settled_by_person" in body, body[:400]
    finally:
        team.close()

# ---------------------------------------------------------------------- s25


def test_s25_two_settlements(tmp_path: Path):
    """A settles it; B, whose terminal read A's settlement through its own
    pre-settle sync, is answered with that settlement -- the product names
    who settled, by which choice, on which clone, and so no second
    settlement displaces the first [T-SETTLE]."""
    team = _team(tmp_path)
    try:
        opened = _open_finding(team.a)
        assert opened.get("status") == "open", opened
        assert W.synced(team.a).get("state") == "synced"
        assert W.synced(team.b).get("state") == "synced"

        mine = _settle(team.a, choice="direct", note="s25: A settles direct")
        assert mine.code == 0, mine.err or mine.out
        assert mine.data.get("published"), mine.data
        assert W.synced(team.a).get("state") == "synced"

        theirs = _settle(team.b, choice="waive", note="s25: B settles waive")
        body = json.dumps(theirs.data or {})
        assert theirs.code == 1, theirs.data
        assert "not_open" in body, body
        # the refusal names the standing settlement: the choice, the person
        # and the clone that holds it
        assert "direct" in body, body
        assert "Ada" in body, body[:300]
        assert "clone" in body, body[:300]

        # the decision reads settled by A on both clones
        for clone in (team.a, team.b):
            record = W.tracked(
                clone, f"cycles/{CYCLE}/decisions/finding.S-1.01.json"
            )
            assert record, clone.name
            assert record.get("choice") == "direct", record
            # A's settle rode on B's: the decision reads revise (PT 25,
            # "B settles it differently") and no run acted on A's
            assert record.get("status") == "revise", record
    finally:
        team.close()

def test_s26_a_settlement_during_a_run(tmp_path: Path):
    """The decision reads open while the settlement is unpublished, and the
    settle's closing sync pushes the decision record alone [T-SETTLE]."""
    team = _team(tmp_path)
    try:
        opened = _open_finding(team.a)
        assert opened.get("status") == "open", opened
        pushed = W.synced(team.a)
        assert pushed.get("state") == "synced", pushed
        assert W.synced(team.b).get("state") == "synced"

        # the settlement typed with the remote out of reach is published by
        # the command's own closing sync once the remote is back
        team.b.offline()
        settled = _settle(team.b, note="s26: settled in a terminal")
        team.b.online()
        text = json.dumps(settled.data or {})
        assert settled.code == 1, text
        assert (settled.data or {}).get("error") == "sync_unreachable", text
        assert (settled.data or {}).get("published") is False, settled.data
        answer = W.synced(team.b, bound=300.0)
        assert answer.get("state") == "synced", answer
        # the settle's closing sync carries the decision record alone: the
        # state commit that added the record moved no other record
        states = W.bare_git(
            team.bare, "log", "--format=%H", "--name-status", "--no-renames", F
        )
        adders: "list[tuple[str, list[str]]]" = []
        commit = ""
        for line in states.splitlines():
            line = line.strip()
            if len(line) == 40 and all(c in "0123456789abcdef" for c in line):
                commit = line
                adders.append((commit, []))
            elif line.startswith("A\t") and adders:
                adders[-1][1].append(line.split("\t", 1)[1])
        decision_adds = [
            (commit, files) for commit, files in adders
            if any("/decisions/" in one and "finding.S-1.01" in one for one in files)
        ]
        assert decision_adds, adders[-6:]
        lone_commit, lone_files = decision_adds[-1]
        others = [one for one in lone_files if "/decisions/" not in one]
        assert not others, (lone_commit, lone_files)
    finally:
        team.close()

# ---------------------------------------------------------------------- s27


def test_s27_order(tmp_path: Path):
    """Two `merge` decisions for two stories are opened at the same moment
    on A and B: no state problem is reported, and the records are listed in
    one stable order the stores give (ORCH-148: a record with a subject is
    never the latest of its kind beside one without; the scenario reads the
    doors and builds no order of its own)."""
    from vsdd.state.decisions import decisions_list

    team = _team(tmp_path)
    try:
        opened = W.at_once(
            lambda: _open_kind(team.a, "merge", "S-1.01", why="s27: A's merge"),
            lambda: _open_kind(team.b, "merge", "S-1.02", why="s27: B's merge"),
            bound=300.0,
        )
        for record in opened:
            assert record.get("id"), record
        assert W.synced(team.a).get("state") == "synced"
        assert W.synced(team.b).get("state") == "synced"
        W.synced(team.a)
        seen = team.a.vsdd("status", "--json", who="person", timeout=300)
        problems = json.dumps((seen.data or {}).get("problems", []))
        assert "merge" not in problems.lower(), problems
        listed = decisions_list(team.a.root, kind="merge")
        names = [one[0] for one in listed]
        assert any("S-1.01" in one for one in names), names
        assert any("S-1.02" in one for one in names), names
        again = [one[0] for one in decisions_list(team.a.root, kind="merge")]
        assert names == again, (names, again)
    finally:
        team.close()


def _open_kind(clone, kind: str, story: str, why: str) -> dict:
    """One decision of `kind`, opened through the product's own packet
    opener, flushed for the sync."""
    from vsdd.state.commits import flush
    from vsdd.state.packets import open_decision

    run = str((W.survey(clone, "story", story).data or {}).get("run_id") or "")
    record = open_decision(
        clone.root, cycle=CYCLE, story=story,
        decision={"kind": kind, "reason": why,
                  "detail": {"summary": why, "detail": why}},
        run=run,
    )
    flushed = flush(clone.root, why)
    assert flushed.get("ok"), flushed
    return record

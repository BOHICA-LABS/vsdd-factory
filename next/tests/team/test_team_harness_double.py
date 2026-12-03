"""The delivery double, shared (plan team-harness 7, ``td``; spec PT 32; D5)
and the real ``story deliver`` in ``pr`` mode from A (the seam of DP)."""

from __future__ import annotations

import time

from pathlib import Path

from tests.team.harness import make_team


def delivery_pr_fixtures_one_check():
    """The green row of the DP fixtures' ``one_check`` (a read, not a copy:
    the function is DP's promise, answered here by the double)."""
    from tests.unit.delivery_pr_fixtures import one_check

    return one_check("pass")


def _make_local_pair(tmp_path, team: bool = False):
    """A team whose project builder is the delivery fixtures' ``deliverable``:
    A carries a surveyed, evidenced story (the DP seam's shape). The answer
    is ``(team, ns)``, the fixture's own record of A."""
    from tests.unit import delivery_fixtures as fx

    box = {}

    def project(directory):
        ns = fx.deliverable(directory)
        box["ns"] = ns
        return ns.root

    built = make_team(tmp_path, project=project, team=team)
    return built, box["ns"]


def test_td_shared(tmp_path: Path):
    """Row 8: both clones' pull requests land in one store; A and B run
    ``gh pr create`` at once and each lists both."""
    team, _ = _make_local_pair(tmp_path)
    try:
        from tests.doubles.gh import control

        first = team.a.start(
            ["gh", "pr", "create", "--head", "develop", "--base", "develop",
             "--title", "from A", "--body", "b"], who="none"
        )
        second = team.b.start(
            ["gh", "pr", "create", "--head", "develop", "--base", "develop",
             "--title", "from B", "--body", "b"], who="none"
        )
        one, two = first.finish(timeout=60), second.finish(timeout=60)
        assert one.code == 0 and two.code == 0, (one.err, two.err)
        number_one = one.out.strip().rsplit("/", 1)[-1]
        number_two = two.out.strip().rsplit("/", 1)[-1]
        assert number_one != number_two, "two numbers from one shared store"

        listed_a = team.a.run(["gh", "pr", "list", "--state", "all", "--json",
                               "number"], who="none", timeout=60)
        rows = {str(row["number"]) for row in _loads(listed_a)}
        assert {number_one, number_two} <= rows, "each clone lists both"
        listed_b = team.b.run(["gh", "pr", "list", "--state", "all", "--json",
                               "number"], who="none", timeout=60)
        rows_b = {str(row["number"]) for row in _loads(listed_b)}
        assert rows_b == rows
        assert len(control.calls(team.store)) >= 2
    finally:
        team.close()


def _loads(result):
    import json

    return json.loads(result.out)


def test_td_host_clock(tmp_path: Path):
    """D5: the double keeps the real clock — the ``gh`` wrapper takes the
    clone's shifted variables out, so the double's answers never drift."""
    team, _ = _make_local_pair(tmp_path)
    try:
        # the wrapper unsets the clock and the clock path for the program it
        # execs: a stand-in gh reads its environment
        stubs = tmp_path / "stubs"
        stubs.mkdir()
        probe = stubs / "probe-gh"
        probe.write_text(
            "#!/bin/sh\n"
            "if [ -n \"${TEAM_CLOCK_SKEW:-}\" ]; then echo skew-set; else echo skew-unset; fi\n"
            "echo \"pp=${PYTHONPATH-unset}\"\n",
            encoding="utf-8",
        )
        probe.chmod(0o755)
        done = team.b.run(["gh", "anything"], who="none", timeout=30,
                          extra={"TEAM_GH": str(probe)})
        assert done.code == 0, done.err
        assert "skew-unset" in done.out, done.out
        assert "pp=unset" in done.out, done.out
    finally:
        team.close()


def test_td_delivery(tmp_path: Path):
    """The seam, DP's code, team use off: A's ``story deliver`` merges
    through the double; B's fetch shows the delivery trailer."""
    team, ns = _make_local_pair(tmp_path)
    try:
        from tests.doubles.gh import control
        from tests.unit import delivery_fixtures as fx

        story = fx.STORY
        # the double answers the story's checks green, as the DP fixtures pin
        # them: the delivery waits for CI, so an unanswered check is pending
        control.set_checks(
            team.store, {1: [delivery_pr_fixtures_one_check()]}
        )
        # A delivers its story through a pull request (the double answers);
        # the command is a job: the first call is pending, the retry attaches
        words = ("story", "deliver", "--story", story, "--run", ns.run, "--json")
        done = team.a.vsdd(*words, who="agent", timeout=240)
        assert done.code == 0, (done.out, done.err)[:400]
        assert done.data.get("ok") is True, done.data
        end = time.monotonic() + 180
        while done.data.get("state") == "pending" and time.monotonic() < end:
            import time as _time

            _time.sleep(1.0)
            done = team.a.vsdd(*words, who="agent", timeout=240)
            assert done.code == 0, (done.out, done.err)[:400]
        assert done.data.get("state") == "merged", done.data

        merged = team.remote.head("develop")
        assert merged, "the integration branch moved through the double"
        # B's fetch shows the merge and the story's trailer on it
        team.b.git("fetch", "upstream")
        message = team.b.git("log", "-1", "--format=%B", "upstream/develop")
        assert story in message, message
        assert "Factory-Story:" in message, message
    finally:
        team.close()

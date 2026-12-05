"""The route, status and misc at a hub (plan widen/wave-4/hub-state.md 3.7,
3.9; the ``r`` and ``s`` rows of section 7, mostly by hand)."""

from __future__ import annotations

import pytest

from tests.unit.hub_project import make_hub


def test_r_rows(tmp_path):
    """3.7 by hand (WR-hub-state-5): the walk through ``next_step`` answers
    `wave` and the hub widening names the member that owes its part — a
    member with no story in the wave is never named — and, every part
    closed, the wave answer widens nothing; with no cycle open, a member
    without its baseline answers `ingest`."""
    hub = make_hub(tmp_path)
    from tests.unit.story_ready import run_vsdd

    for key, value in (("commands.test", "true"),
                       ("commands.test_report", "junit:report.xml")):
        code, out, err = run_vsdd(hub, "config", "set", key, value,
                                  environ={"HOME": str(tmp_path)})
        assert code == 0, (out, err)
    from tests.e2e.fixtures.load import make_ready

    # the plan's wave lists only the web member's story: api owes no part
    make_ready(hub, cycle="c-1", title="Hub cycle",
               waves={"W-01": ["S-1.02"]}, session="hub-route", flush=False)
    _member_owes(hub, "S-1.02", "web")
    from vsdd.state.route import next_step

    answer = next_step(hub)
    assert answer["kind"] == "workflow" and answer["command"] == "wave", answer
    # web owes its part; api, with no story in the wave, is never named
    assert answer["args"].get("repo") == "web", answer
    assert answer["args"].get("repo") != "api"

    # every part closed: the wave answer widens nothing
    _register_wave_closure(hub, "c-1", "W-01", closed={"web": True, "api": True})
    from vsdd.state import hub as SH
    from vsdd.state.cycles import closure_update

    wave = {"kind": "workflow", "command": "wave", "args": {"cycle": "c-1"}}
    answer = SH.route(hub, _config(hub), lambda: dict(wave))
    assert "repo" not in answer.get("args", {}), answer

    # no baseline for one member and then for all: no cycle record stands,
    # the walk answers done, ingest follows (with args.repo once another
    # member stands)
    from tests.unit.hub_project import admitted_story

    admitted_story(hub, tmp_path, story="S-1.01", repo="api")
    admitted_story(hub, tmp_path, story="S-1.02", repo="web")
    from vsdd.state.cycles import cycle_close

    cycle_close(hub, "c-1", version="1")
    answer = SH.route(hub, _config(hub), lambda: {"kind": "done", "command": "", "args": {}})
    assert answer["command"] == "ingest" and answer["args"] == {}
    closure_update(hub, "_standing", "ingest", "api",
                   lambda record: record.update({"state": "closed"}))
    answer = SH.route(hub, _config(hub), lambda: {"kind": "done", "command": "", "args": {}})
    assert answer["command"] == "ingest" and answer["args"]["repo"] == "web"


def test_r_row3_merge_first(tmp_path):
    """WR-hub-state-26 (ORCH-43): the walk's story-less merge decision passes
    unchanged before any due stage; a due stage answers `multi` when the
    walk names no decision. The stand-in DUE is monkeypatched."""
    hub = make_hub(tmp_path)
    from vsdd.state import hub as SH

    def merge_answer():
        return {"kind": "human", "command": "", "args": {
            "reason": "the decisions: merge.maintain",
            "decisions": ["merge.maintain"]}}

    def wave_answer():
        return {"kind": "workflow", "command": "wave", "args": {}}

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(SH, "DUE", ("collect",))
        # a due judge that would fire: the ordering is what the test holds
        mp.setattr(SH, "_due", lambda stage: (lambda root: True))
        # the walk's decision row: unchanged, DUE never answers
        answer = SH.route(hub, _config(hub), merge_answer)
        assert answer["args"]["decisions"] == ["merge.maintain"]
        assert answer["command"] == ""
        # the walk's other answer: the due stage answers multi
        answer = SH.route(hub, _config(hub), wave_answer)
        assert answer == {"kind": "workflow", "command": "multi",
                          "args": {"stage": "collect"}}


def _config(hub):
    from vsdd.config import load

    return load(hub / ".factory" / "factory.toml")


def _member_owes(hub, story: str, repo: str) -> None:
    """A story file of the wave naming its member, flushed."""
    epic = "E-1"
    path = hub / ".factory" / "stories" / epic / f"{story}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(
            [
                "---",
                f"id: {story}",
                "title: Member story",
                "status: draft",
                "cycle: c-1",
                "kind: fix",
                "priority: P1",
                "criticality: medium",
                "contracts: [BC-1.00.001]",
                "demo: false",
                f"repo: {repo}",
                "---",
                "",
                "## Acceptance criteria",
                "",
                "### AC-1 (BC-1.00.001)",
                "",
                "The member story holds.",
                "",
            ]
        ),
        encoding="utf-8",
    )
    from vsdd.state.commits import flush

    result = flush(hub, "the wave's story file")
    assert result["state"] in ("committed", "clean"), result


def test_r_row3(tmp_path):
    """Row 3 answers the filled ``SH.DUE`` table (hub-run's): a ``multi``
    answer names a due stage of the table, unconditionally — on the hub with
    the split run and the pair unsettled, `contracts` (WR-hub-run-10)."""
    from tests.unit.hub_run_project import make_with_split
    from vsdd.gates import repos as RP
    from vsdd.state import hub as SH
    from vsdd.state.route import next_step

    hub = make_with_split(tmp_path)
    assert SH.DUE == ("split", "synthesize", "contracts", "integrate")
    answer = RP.split(hub)
    assert answer["ok"] is True, answer
    answer = next_step(hub)
    assert answer.get("command") == "multi", answer
    assert answer.get("args") == {"stage": "contracts"}, answer


def test_r_single(tmp_path):
    """Row 14 of 1.4: every row of the base in a single project unchanged."""
    from tests.unit._repo import make_project
    from vsdd.state.route import next_step

    single = make_project(tmp_path)
    answer = next_step(single)
    assert answer["kind"] in ("done", "human", "workflow")
    assert answer.get("command") != "multi"


def _register_wave_closure(hub, cycle: str, wave: str, *, closed: dict) -> None:
    """One part closure per member, `closed` by name."""
    from vsdd.state.cycles import closure_update

    for name, state in closed.items():
        def mutate(record: dict, state=state) -> None:
            if state:
                record["state"] = "closed"
                record["closed"] = "2026-12-02T00:00:00Z"

        closure_update(hub, cycle, "wave", f"{wave}.{name}", mutate)

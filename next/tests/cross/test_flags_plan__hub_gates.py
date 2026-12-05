"""The plan's flag checks measure once a member, over ``site.git`` (the
plan's 3.2): the member's view governs the eight keys of
``vsdd.flags.settings.REPO_KEYS``, while the ``[flags]`` state stays the
project's own."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from tests.unit.hub_project import admitted_story, caller, make_hub, vsdd
from vsdd.flags import plan_checks as PC
from vsdd.flags import settings as FS


def _home() -> Path:
    """A home of its own per call, as test_hub_gates' commands take: the
    root walk stops below ``$HOME``, and the hub must not be it."""
    return Path(tempfile.mkdtemp())


def test_flag_checks_once_a_member(tmp_path):
    hub = make_hub(tmp_path)
    factory = hub / ".factory" / "factory.toml"
    factory.write_text(
        factory.read_text()
        + '\n[flags]\nenabled = true\nrunbook = "hub-runbook.md"\n'
        + '\n[flags.approved]\ndecision = "ADR-010"\n')
    # once a member: the member's site carries the checks, the state on
    outcome = PC.plan(hub, "c-1", repo="api")
    assert outcome.metrics["state"] == "on", outcome.metrics
    assert "F-RECORD" in outcome.metrics["ran"]
    # the member's view governs the eight REPO_KEYS values: web's own
    # runbook replaces the project's (the widening's WR-hub-gates-10)
    factory.write_text(factory.read_text() + "\n[repo.flags]\n"
                       + 'runbook = "web-runbook.md"\n')
    web = PC.plan(hub, "c-1", repo="web")
    assert web.metrics["state"] == "on", web.metrics
    assert "F-RECORD" in web.metrics["ran"]
    view = PC._member_config(hub, "web")
    assert FS.value(view.data["flags"], "runbook", "web") == "web-runbook.md"
    # without the member, the hub level itself answers the guard now the
    # link stands (the round's leg c, the orchestrating session's ruling):
    # never a quiet pass — unmeasured under F-REQUIRE alone, the members
    # named for the remedy
    from vsdd.config import load as _config_load

    hub_view = _config_load(hub / ".factory" / "factory.toml")
    assert FS.value(hub_view.data["flags"], "runbook", "") == "hub-runbook.md"
    hub_outcome = PC.plan(hub, "c-1")
    assert hub_outcome.metrics["state"] == "on"
    assert hub_outcome.metrics["ran"] == ["F-REQUIRE"]
    wanted = "at a hub the flag checks run once a member: name one of api, web"
    assert any(wanted in one["observed"] for one in hub_outcome.findings), \
        hub_outcome.findings


def test_gates_run_the_checks_once_a_member(tmp_path):
    """No gate reaches the hub guard (the widening's round r2, leg c): gate
    plan and gate spec --only flags at a hub with flags on run the checks
    once a member — every member measured, the guard's sentence in no
    finding. The spec half judges a real proposal: the toolchain file
    stands committed on the hub's head, so F-CHOICE's findings are carried
    into the answer, member-titled, with ``metrics.flags`` naming the
    members (the widening's ORCH-406 (i)); the guard's sentence is in no
    finding there either."""
    from tests.unit.flags_plan_project import proposal as flags_proposal

    hub = make_hub(tmp_path)
    factory = hub / ".factory" / "factory.toml"
    factory.write_text(
        factory.read_text()
        + "\n[flags]\nenabled = true\ninterface = ['interface/i.py']\n"
        + "\n[flags.approved]\ndecision = \"ADR-010\"\n"
        + "\n[flags.approved.contracts]\nstartup = \"BC-1.00.001\"\n")
    flags_proposal(hub, detected=True, interface=["interface/i.py"],
                   contracts=None)
    guard = "at a hub the flag checks run once a member"
    admitted_story(hub, tmp_path, story="S-1.01", repo="api")
    code, out, err = vsdd(hub, "gate", "plan", "--cycle", "c-1", "--json",
                          key=caller(hub), tmp=_home())
    assert code in (0, 1), (out, err)
    answer = json.loads(out)
    assert guard not in json.dumps(answer), answer
    flags_metrics = (answer.get("metrics") or {}).get("flags", {})
    assert flags_metrics.get("members") == ["api", "web"], flags_metrics
    flag_rows = [one for one in answer.get("findings", [])
                 if str(one.get("key", "")).startswith("F-")]
    assert all(str(one["title"]).split(":", 1)[0] in ("api", "web")
               for one in flag_rows), flag_rows
    code, out, err = vsdd(hub, "gate", "spec", "--only", "flags", "--json",
                          key=caller(hub), tmp=_home())
    assert code in (0, 1), (out, err)
    assert guard not in out, out
    spec_answer = json.loads(out)
    spec_choices = [one for one in spec_answer.get("findings", [])
                    if str(one.get("key", "")).startswith("F-CHOICE")]
    assert spec_choices, spec_answer
    spec_flags = (spec_answer.get("metrics") or {}).get("flags", {})
    assert spec_flags.get("members") == ["api", "web"], spec_flags
    assert spec_flags.get("ran") == ["F-CHOICE"], spec_flags
    assert {str(one["title"]).split(":", 1)[0] for one in spec_choices} \
        == {"api", "web"}, spec_choices
    assert all(str(one["title"]).startswith(("api: ", "web: "))
               for one in spec_choices), spec_choices

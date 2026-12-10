"""The round co-final-product-433's own tests (the addition laid at the
stacking of co-final-product-259 on the rider of widen-hub-gates-r2-C2-1):
at a hub one of whose ``[[repo]]`` entries is refused as ``bad_path`` (the
grid's H65, api's own path ``repos/x/../api``, and H14, a twin ``api2`` at
``repos/x/../api`` beside ``api`` at ``repos/api``), the spec gate — whole
and ``--only flags`` — answers exit 1 with the member named and
``member_dir``'s sentence, and the sweep's spec check fails with the same
line and is not called crashed: ``internal error`` in no answer, the gate
never passes what it could not measure.

Round co-final-product-433-2 adds the member title's own bounds
(co-final-product-433-C1-1): at the flags-on hub whose member web's folder
is a plain directory on a long path, every gate answer validates against
``gate-result`` — the member title prefixed with the member's name stays at
the 160 the schema allows, and the sweep's spec check names the member
rather than its own invalid finding — and, flags off, the plan gate names a
member whose folder is gone exactly once (co-final-product-433-C1-2).
"""

from __future__ import annotations

import json
import shutil

from tests.unit.hub_project import SESSION, caller, make_hub, vsdd

#: The plain directory web's checkout is replaced by, long enough that the
#: plan's 5.1 row 1 sentence about it crosses the 160 the schema ``finding``
#: allows a title once the loop prefixes ``web: `` (77 + 2*len(dir) >= 160
#: from a directory of 42 characters on).
_PLAIN_DIR = "not-a-checkout-" + "w" * 48


def _hub_with_bad_path(tmp_path, world: str):
    """The bad_path world: the hub with the proposal, an open cycle and the
    entry's path patched — ``H65`` renames api's own path, ``H14`` adds a
    twin api2 whose path folds onto api's directory."""
    hub = make_hub(tmp_path)
    home = tmp_path / "home"
    home.mkdir()
    key = caller(hub)
    from tests.unit.flags_plan_project import decision_record, proposal
    from tests.unit.hub_project import admitted_story

    admitted_story(hub, home, story="S-1.01", repo="api")
    proposal(hub, detected=True, interface=["interface/i.py"], contracts=None,
             runbook="CLAUDE.md")
    decision_record(hub)
    factory = hub / ".factory" / "factory.toml"
    text = factory.read_text(encoding="utf-8")
    if world == "H65":
        text = text.replace('path = "repos/api"',
                            'path = "repos/x/../api"')
    else:
        text = text.rstrip("\n") + (
            "\n\n[[repo]]\nname = \"api2\"\npath = \"repos/x/../api\"\n"
            "url = \"git@example.test:hub/api2.git\"\n")
    factory.write_text(text, encoding="utf-8")
    return hub, home, key


def _assert_named(code, out, err, member: str) -> None:
    """Exit 1, the member named with member_dir's sentence, no crash."""
    assert code == 1, (out, err)
    blob = out + err
    assert "internal error" not in blob, blob[:400]
    answer = json.loads(out)
    lines = " | ".join(answer.get("failures") or [])
    assert "is not a relative path inside the project" in lines, lines
    assert f"{member}: the member path repos/x/../api" in lines, lines
    assert "correct the entry's path in factory.toml" in lines, lines


def test_spec_gate_names_the_bad_path_member(tmp_path):
    """The spec gate at a bad_path member — whole and ``--only flags`` —
    answers exit 1 with the member named and member_dir's sentence, never
    the dispatcher's crash (widen-hub-gates-r2-C2-1's addition, H65)."""
    hub, home, key = _hub_with_bad_path(tmp_path, "H65")
    code, out, err = vsdd(hub, "gate", "spec", "--only", "flags", "--json",
                          key=key, tmp=home)
    _assert_named(code, out, err, "api")
    code, out, err = vsdd(hub, "gate", "spec", "--json", key=key, tmp=home)
    _assert_named(code, out, err, "api")


def test_spec_gate_names_the_bad_path_twin(tmp_path):
    """The twin's bad path is named for the twin (H14): api measures, and
    the answer names api2 with the same sentence, exit 1."""
    hub, home, key = _hub_with_bad_path(tmp_path, "H14")
    code, out, err = vsdd(hub, "gate", "spec", "--only", "flags", "--json",
                          key=key, tmp=home)
    _assert_named(code, out, err, "api2")
    code, out, err = vsdd(hub, "gate", "spec", "--json", key=key, tmp=home)
    _assert_named(code, out, err, "api2")


def test_sweep_spec_check_is_measured_not_crashed(tmp_path):
    """The sweep's spec check at a bad_path member fails with the member's
    line and is not called crashed (widen-hub-gates-r2-C2-1's addition): the
    frame judges a measured answer, never a crash."""
    hub, home, key = _hub_with_bad_path(tmp_path, "H14")
    from vsdd.gates import gate_sweep
    from vsdd.state import hub as SH
    from vsdd.state import locks

    site = SH.site(hub, "")
    run = locks.run_begin(
        hub, scope=SH.scopes(hub, site)[0], workflow="maintain", subject="",
        session=SESSION, cycle="c-1", repository="", stories=[],
    )["run"]["id"]
    result = gate_sweep.measure(hub, "", run, only="spec", wait=180,
                                repo="api")
    assert result["ok"] is True, result
    assert result["passed"] is False, result
    lines = " | ".join(result.get("failures") or [])
    assert "crashed" not in lines, lines
    assert "api2: the member path repos/x/../api is not a relative path " \
           "inside the project" in lines, lines
    assert "correct the entry's path in factory.toml" in lines, lines


def _hub_plain_member(tmp_path):
    """The flags-on hub whose member web's folder is a plain directory on a
    long path (co-final-product-433-C1-1's measured world): the proposal
    approved and filled, then ``repos/web é`` swapped for ``_PLAIN_DIR``."""
    hub = make_hub(tmp_path)
    home = tmp_path / "home"
    home.mkdir()
    key = caller(hub)
    from tests.unit.flags_plan_project import approve, decision_record, proposal
    from tests.unit.hub_project import admitted_story

    admitted_story(hub, home, story="S-1.01", repo="api")
    proposal(hub, detected=True, interface=["interface/i.py"])
    decision_record(hub)
    approve(hub, flags="named")
    from vsdd.flags.fill import fill

    fill(hub)
    shutil.rmtree(hub / "repos" / "web é")
    (hub / "repos" / _PLAIN_DIR).mkdir()
    factory = hub / ".factory" / "factory.toml"
    text = factory.read_text(encoding="utf-8")
    replaced = text.replace('path = "repos/web é"',
                            f'path = "repos/{_PLAIN_DIR}"')
    assert replaced != text, text
    factory.write_text(replaced, encoding="utf-8")
    return hub, home, key


def test_member_titles_stay_within_the_schema(tmp_path):
    """The member title, prefixed, stays at the 160 the schema ``finding``
    allows (finding co-final-product-433-C1-1): every answer of the plan
    gate and the spec gate — whole and ``--only flags`` — at the flags-on
    hub whose member web's folder is a plain directory validates against
    ``gate-result``."""
    hub, home, key = _hub_plain_member(tmp_path)
    from vsdd.schema import validate
    from vsdd.state.store import _registry, schema_of

    schema = schema_of("gate-result")
    registry = _registry()
    for arguments in (
        ("gate", "plan", "--cycle", "c-1", "--json"),
        ("gate", "spec", "--json"),
        ("gate", "spec", "--only", "flags", "--json"),
    ):
        code, out, err = vsdd(hub, *arguments, key=key, tmp=home)
        assert code == 1, (arguments, out, err)
        answer = json.loads(out)
        problems = validate(answer, schema, registry)
        assert not problems, "; ".join(str(one) for one in problems[:5])


def test_sweep_spec_check_titles_the_member_within_the_schema(tmp_path):
    """The sweep's spec check at the plain-directory member fails with the
    member's line, prefixed with the check (finding
    co-final-product-433-C1-1) — never with its own invalid finding."""
    hub, home, key = _hub_plain_member(tmp_path)
    from vsdd.gates import gate_sweep
    from vsdd.state import hub as SH
    from vsdd.state import locks

    site = SH.site(hub, "")
    run = locks.run_begin(
        hub, scope=SH.scopes(hub, site)[0], workflow="maintain", subject="",
        session=SESSION, cycle="c-1", repository="", stories=[],
    )["run"]["id"]
    result = gate_sweep.measure(hub, "", run, only="spec", wait=180,
                                repo="api")
    assert result["ok"] is True, result
    assert result["passed"] is False, result
    lines = result.get("failures") or []
    assert any(one.startswith("spec: web: member web at") for one in lines), \
        lines
    assert not any("returned an invalid finding" in one for one in lines), \
        lines


def test_flags_off_member_is_named_once(tmp_path):
    """With no proposal and web's folder gone, the plan gate names the
    member exactly once — planned_lacks's own P-READY row — and the flag
    metrics read state ``off`` with F-REQUIRE alone and nothing unmeasured
    (finding co-final-product-433-C1-2): the member loop resolves no site
    while the state is off."""
    hub = make_hub(tmp_path)
    home = tmp_path / "home"
    home.mkdir()
    key = caller(hub)
    from tests.unit.hub_project import admitted_story

    admitted_story(hub, home, story="S-1.01", repo="api")
    shutil.rmtree(hub / "repos" / "web é")
    code, out, err = vsdd(hub, "gate", "plan", "--cycle", "c-1", "--json",
                          key=key, tmp=home)
    assert code == 1, (out, err)
    answer = json.loads(out)
    failures = answer.get("failures") or []
    named = [one for one in failures if "member web is not cloned at" in one]
    assert len(named) == 1, failures
    flags = (answer.get("metrics") or {}).get("flags") or {}
    assert flags.get("state") == "off", flags
    assert flags.get("ran") == ["F-REQUIRE"], flags
    assert flags.get("unmeasured") == [], flags

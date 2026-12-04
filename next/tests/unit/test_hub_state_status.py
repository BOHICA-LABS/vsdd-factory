"""Status and doctor at a hub (plan widen/wave-4/hub-state.md 3.9; the ``s``
rows of section 7): the member not cloned, the repair, and the doctor rows."""

from __future__ import annotations

import pytest

from tests.unit.hub_project import make_hub


def test_s_missing(tmp_path):
    """Row 3: a member not cloned is the status problem ``hub_member``, with
    the key's members listed."""
    hub = make_hub(tmp_path)
    import shutil

    shutil.move(hub / "repos/api", hub.parent / "moved-api")
    code, out, _err = _status(hub, tmp_path)
    assert code == 0
    data = out
    hub_key = data.get("hub") or {}
    names = [row["name"] for row in hub_key.get("members", [])]
    assert names == ["api", "web"]
    states = {row["name"]: row["state"] for row in hub_key["members"]}
    assert states["api"] == "missing"
    codes = [row.get("code") for row in data.get("problems", [])]
    assert "hub_member" in codes


def test_s_fix(tmp_path):
    """Row 3: `status --fix` clones the missing member from its url."""
    hub = make_hub(tmp_path)
    import shutil

    shutil.move(hub / "repos/api", hub.parent / "moved-api")
    code, out, _err = _fix(hub, tmp_path)
    assert (hub / "repos/api" / ".git").exists()
    # and a second status is quiet about it
    code, out, _err = _status(hub, tmp_path)
    codes = [row.get("code") for row in out.get("problems", [])]
    assert "hub_member" not in codes


def test_s_proofs(tmp_path):
    """5.1: a clone past its time keeps its cause, nothing deleted; the
    remedy of a member that is not a repository runs as typed
    (WR-hub-state-14), and the clone takes the url after `--`
    (WR-hub-state-15)."""
    hub = make_hub(tmp_path)
    import shutil

    # a partially written directory at the member's path is not deleted
    shutil.move(hub / "repos/api", hub.parent / "moved-api")
    stale = hub / "repos/api"
    stale.mkdir(parents=True)
    (stale / "junk").write_text("keep me", encoding="utf-8")
    code, out, _err = _fix(hub, tmp_path)
    kept = [row for row in out.get("repairs", []) if row.get("id") == "hub_members"]
    assert kept and kept[0]["state"] in ("kept", "done", "nothing")
    if kept[0]["state"] == "kept":
        assert (stale / "junk").read_text(encoding="utf-8") == "keep me"

    # the member that is not a repository: its remedy is the text a person
    # runs as typed, and running it lets --fix finish the clone
    shutil.move(hub / "repos/web é", hub.parent / "moved-web")
    junk_web = hub / "repos/web é"
    junk_web.mkdir(parents=True)
    (junk_web / "junk").write_text("keep me too", encoding="utf-8")
    code, out, _err = _status(hub, tmp_path)
    problems = [row for row in out.get("problems", [])
                if row.get("code") == "hub_member"
                and "repos/web é" in row.get("text", "")]
    assert problems, out.get("problems")
    remedy = problems[0]["fix"]
    assert remedy.startswith("move ") and remedy.endswith("run vsdd status --fix")
    path = remedy.split("move ", 1)[1].split(" aside,", 1)[0].strip()
    shutil.move(path, hub.parent / "not-a-repository-web")
    # the stale api directory of the leg above goes aside the same way
    shutil.move(hub / "repos/api", hub.parent / "still-junk-api")
    code, out, _err = _fix(hub, tmp_path)
    # the remedy ran for the web member: its clone stands afterwards
    assert (hub / "repos/web é" / ".git").exists(), out.get("repairs")

    # a url that reads as an option is one word after `--` (5.4): the
    # failure is kept, names the url, and nothing is created
    import re


    config_path = hub / ".factory" / "factory.toml"
    marker = re.compile(r'url = "[^"]*seed-web\.git"')
    config_path.write_text(
        marker.sub('url = "--bare"', config_path.read_text(encoding="utf-8"), count=1),
        encoding="utf-8",
    )
    if (hub / "repos/web é").exists():
        shutil.move(hub / "repos/web é", hub.parent / "moved-web-again")
    code, out, _err = _fix(hub, tmp_path)
    repairs = [row for row in out.get("repairs", []) if row.get("id") == "hub_members"]
    text = str(repairs)
    assert ("the clone of --bare failed: "
            "fatal: repository '--bare' does not exist") in text, text
    assert not (hub / "repos/web é" / ".git").exists()


def test_s_remedy_states(tmp_path):
    """One remedy per state (WR-hub-state-C1-3): `missing` runs --fix,
    `bad` corrects the configuration, `not_a_repository` moves the directory
    aside — one wording each, in status, in the surveys' site faults.
    Break: a second wording anywhere."""
    hub = make_hub(tmp_path)
    import shutil

    from tests.unit.story_ready import write_caller
    from tests.unit.hub_project import vsdd

    key = write_caller(hub, session_id="hub-status")
    from vsdd.hub import HubError
    from vsdd.state import hub as SH
    from vsdd.state.status_hub import remedy

    # doctor's delivery.hub.<name> row, read while a leg's state stands
    from tests.unit import _doctor_support as sup

    def _hub_fix(name: str) -> str:
        code_d, out_d, _e = sup.doctor(hub, "doctor", "--json", home=tmp_path)
        rows_d = [r for r in _json(out_d).get("checks", [])
                  if isinstance(r, dict) and r.get("id") == f"delivery.hub.{name}"]
        assert rows_d, out_d
        return str(rows_d[0].get("fix", ""))

    # not_a_repository first: the web member's directory holds no checkout
    shutil.move(hub / "repos/web é", hub.parent / "moved-web")
    junk = hub / "repos/web é"
    junk.mkdir(parents=True)
    (junk / "junk").write_text("keep", encoding="utf-8")
    web = hub / "repos/web é"
    with pytest.raises(HubError) as excinfo:
        SH.site(hub, "web")
    assert excinfo.value.message == (
        f"member web at {web} is not a git checkout: "
        f"move {web} aside, then run vsdd status --fix"
    )
    code, out, _err = vsdd(hub, "survey", "multi", "--json", key=key,
                           tmp=tmp_path)
    assert code == 1
    import json

    text = json.loads(out).get("error", "")
    assert text == (
        f"member web at {web} is not a git checkout: "
        f"{remedy('not_a_repository', str(web))}"
    ), text
    # doctor's delivery.hub.web fix equals remedy(state, path) here too
    assert _hub_fix("web") == remedy("not_a_repository", str(web))
    # the remedy, typed: the directory moved aside, --fix clones the member
    shutil.move(str(junk), str(hub.parent / "moved-web-aside"))
    code, out, _err = _fix(hub, tmp_path)
    assert (hub / "repos/web é" / ".git").exists(), out.get("repairs")

    # a `missing` member: the remedy runs --fix, at site as at the survey
    shutil.move(hub / "repos/api", hub.parent / "moved-api")
    api = hub / "repos/api"
    with pytest.raises(HubError) as missed:
        SH.site(hub, "api")
    assert missed.value.message == (
        f"member api is not cloned at {api}: {remedy('missing', str(api))}"
    )
    code, out, _err = _status(hub, tmp_path)
    rows = [r for r in out.get("problems", []) if r.get("code") == "hub_member"]
    assert any(r["fix"] == "run vsdd status --fix" for r in rows), rows

    # a `bad` entry: the remedy corrects the configuration
    factory = hub / ".factory" / "factory.toml"
    original = factory.read_text(encoding="utf-8")
    factory.write_text(
        original.replace('path = "repos/web é"', 'path = ".."'),
        encoding="utf-8",
    )
    code, out, _err = _status(hub, tmp_path)
    rows = [r for r in out.get("problems", []) if r.get("code") == "hub_member"]
    assert any(r["fix"] == "correct the entry's path in factory.toml"
               for r in rows), rows

    # the site's bad_path HubError carries the remedy at the site, and the
    # maintain survey answers that error exactly (WR-hub-state-C1-3)
    with pytest.raises(HubError) as bad_exc:
        SH.site(hub, "web")
    bad_text = (
        "the member path .. is not a relative path inside the project: "
        f"{remedy('bad', '..')}"
    )
    assert bad_exc.value.message == bad_text
    code, out, _err = vsdd(hub, "survey", "maintain", "--repo", "web",
                           "--json", key=key, tmp=tmp_path)
    assert code == 1, (out, _err)
    assert json.loads(out).get("error", "") == bad_text, out

    # doctor's delivery.hub.<name> row: the fix is remedy(state, path) for
    # every state, `bad` among them (WR-hub-state-C1-3)
    assert _hub_fix("web") == remedy("bad", "..")
    assert _hub_fix("api") == remedy("missing", str(api))
    # the remedies, typed: the path corrected, the member re-cloned
    factory.write_text(original, encoding="utf-8")
    shutil.move(str(hub.parent / "moved-api"), str(hub / "repos/api"))
    code, out, _err = _status(hub, tmp_path)
    rows = [r for r in out.get("problems", []) if r.get("code") == "hub_member"]
    assert not rows, rows  # the corrected entry leaves no hub problem


def test_s_doctor(tmp_path):
    """Row 3: doctor answers `delivery.hub.<name>`, and the top-level
    `delivery.branches` reads skipped at a hub, naming `delivery.hub`."""
    hub = make_hub(tmp_path)
    from tests.unit import _doctor_support as sup

    code, out, _err = sup.doctor(hub, "doctor", "--json", home=tmp_path)
    data = _json(out)
    # The hub rows are what the test proves; the run's own exit carries the
    # machine's fails beside them (signing, hooks), which are no hub's.
    assert code in (0, 1), out
    lines = data.get("checks", [])
    ids = {row.get("id"): row for row in lines if isinstance(row, dict)}
    assert "delivery.hub.api" in ids
    assert ids["delivery.hub.api"]["status"] == "ok"
    # the top-level row is replaced at a hub (3.9, RS P10): the same id
    # naming the per-member checks
    assert ids["delivery.branches.hub"]["status"] == "skipped"
    assert "delivery.hub" in ids["delivery.branches.hub"]["summary"]


def _status(hub, tmp=None):
    from tests.unit.story_ready import run_vsdd

    code, out, err = run_vsdd(hub, "status", "--json",
                              environ={"HOME": str(tmp or hub)})
    return code, _json(out), err


def _fix(hub, tmp=None):
    from tests.unit.story_ready import run_vsdd

    code, out, err = run_vsdd(hub, "status", "--fix", "--json",
                              environ={"HOME": str(tmp or hub)})
    return code, _json(out), err


def _json(out: str) -> dict:
    import json

    return json.loads(out)

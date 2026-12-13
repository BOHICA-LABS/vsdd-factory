"""The round co-final-product-510's own tests (the narrow build pass r2,
P3REQ-03 at a hub): the plan gate's lacks drop a member's ``ci`` lack once
that member's own CI chore stands delivered at the hub, and nothing else
moves.

The three terms of the cure, one test a term, each cell written as words:

(U1) the ten hub cells through the real commands (``vsdd gate plan --json``
and ``vsdd feature route --json``, trivial) at the five states of the
round's ladder -- no chore; each member's CI chore drafted; the chore of
web delivered; both delivered; a second cycle behind the first cycle's
close -- with what the gate says a fast route still needs behind the
delivered chore of web; the lift is seen in the six cells of the delivered
states alone and no exit, ``passed`` or P-READY key moves;

(U2) the term of the exact repo match with a merged closure: the delivered
CI chore of api lifts ``api: ci`` and leaves ``web: ci``;

(U3) the forbidden direction of the match, green on the base and on the
mark both: a drafted chore, a delivered chore of another method, a ``repo``
in another case, a prefix of the name, a longer name, none, a delivered
story that is no chore, a chore outside the standing epic E-0 and one whose
status is dropped -- the lack stands in every one, with the gate's P-READY
key for the member;

(U4) a story file that cannot be read lifts nothing: the delivered CI
chore of web lifts ``web: ci`` while its file is readable, and with the
file gone the lack stands again;

(U5) the forbidden direction of the read, green on both: the story file
gone, a story file without its front matter closer, a closure that does not
parse -- the lack stands and the gate's exit, ``passed`` and keys are the
words of the base;

(U6) the delivery flow's own pair keeps its answer in the world where the
lift is seen: the hub's root with each member's view answers true, each
member's checkout with its own view answers false;

(U7) the single project and the member's own measure keep every byte: the
route loses its ci row at the delivered chore, as it always has, and
``planlib.lacks`` handed a member's checkout and view answers as before.

The levelling mark (co-final-product-510-r2-C1-1) adds three cells of (T2)
beside them: (U2a) and (U2b), in the world of (U2), a registry row and a
catalogue that cannot be read lift nothing (the two tests where a stand-in
that raises takes a reader's place, and the only two); (U5a), beside the
corrupt closure of (U5), one member's closure that does not parse ends that
member's lift alone.
"""

from __future__ import annotations

import json

from tests.unit import gate_plan_project as gp
from tests.unit import survey_plan_project as spp
from tests.unit import test_fix_harness_lack as fh
from tests.unit import test_fix_scaffold_lack as fsl
from tests.unit._repo import make_project, set_keys
from tests.unit.hub_project import caller, make_hub
from tests.unit.hub_project import vsdd as hv
from tests.unit.state_fixtures import open_cycle, spec_file
from vsdd.config import load
from vsdd.delivery import checks
from vsdd.gates import gate_plan
from vsdd.gates import planlib as PL
from vsdd.state import hub as SH
from vsdd.state.cycles import closure_update, cycle_read, cycle_write

FOUR_LACKS = ["api: harness", "api: ci", "web: harness", "web: ci"]
THREE_LACKS = ["api: harness", "api: ci", "web: harness"]
TWO_LACKS = ["api: harness", "web: harness"]
COVER_KEY = "P-COVER:uncovered:.factory/specs/product/contracts/1.01/BC-1.01.001.md"


def _chore(story: str, method: str, repo=None, kind: str = "chore") -> str:
    """One readiness chore of ``method``, its ``repo:`` the member it
    names, as the landed harness test lays the repo line."""
    head = f"kind: {kind}" + (f"\nrepo: {repo}" if repo is not None else "")
    return fsl._chore(story, method).replace("kind: chore", head, 1)


def _delivered(root, cycle: str, story: str) -> None:
    """A delivery: the closure given a merged commit through the product's
    one write path, as the landed harness test gives it."""
    closure_update(root, cycle, "story", story,
                   lambda record: record.setdefault("delivery", {}).update(
                       {"merged_sha": "0" * 40}))


def _hub_world(tmp_path, surveyed: bool = False):
    """The hub of the kept cells: the members api and web, the hub's test
    command, report path and tests glob, ``delivery.ci = "none"``, an open
    cycle, and -- when surveyed -- the plan survey typed as a real
    command."""
    hub = make_hub(tmp_path)
    set_keys(hub, "commands", test="true", test_report=fh.REPORT)
    set_keys(hub, "paths", tests=["tests/**"])
    set_keys(hub, "delivery", ci="none")
    open_cycle(hub, "c-1")
    if surveyed:
        spp.approve_brief(hub, "c-1")
        spec_file(hub, gp.SUBSYSTEM_REL, gp.SUBSYSTEM)
        spec_file(hub, gp.DOMAIN_REL, gp.DOMAIN)
        spec_file(hub, gp.CONTRACT_REL, gp.CONTRACT_MD)
        spec_file(hub, ".factory/specs/architecture/toolchain.toml",
                  fsl.TOOLCHAIN)
        spp.approve_spec(hub, "c-1")
        spp.vsdd(hub, "survey", "plan", "--json",
                 key=spp.caller_key(hub, session="c510-survey"),
                 tmp=tmp_path / "h-tmp")
    (tmp_path / "h-tmp").mkdir(exist_ok=True)
    return hub


def _single_world(tmp_path):
    """The single project of the kept cells: a project with a remote, the
    same keys and an open cycle."""
    root = make_project(tmp_path / "s", remote=True)
    set_keys(root, "commands", test="true", test_report=fh.REPORT)
    set_keys(root, "delivery", ci="none")
    open_cycle(root, "c-1")
    return root


def _config(root):
    return load(root / ".factory" / "factory.toml")


def _lacks(hub) -> list:
    return gate_plan.planned_lacks(hub, _config(hub))


def _ready_keys(root, cycle: str = "c-1") -> list:
    findings = gate_plan._p_ready({"root": root, "config": _config(root),
                                   "cycle": cycle})
    return sorted(str(one["key"]) for one in findings)


def _gate_cell(hub, key: str, tmp, cycle: str = "c-1") -> dict:
    code, out, err = hv(hub, "gate", "plan", "--cycle", cycle, "--json",
                        key=key, tmp=tmp)
    assert out.strip(), (code, err)
    answer = json.loads(out)
    keys = sorted(str(one.get("key", ""))
                  for one in answer.get("findings") or [])
    return {"exit": code, "passed": answer.get("passed"),
            "lacks": (answer.get("metrics") or {}).get("lacks"),
            "keys": keys,
            "failures": answer.get("failures") or [],
            "error": str(answer.get("error", ""))[:160],
            "metrics": answer.get("metrics")}


def _route_cell(root, key: str, tmp, tag: str) -> dict:
    run = gp.feature_run(root, "trivial", run_session=f"c510-u1-{tag}")
    delta = gp.delta_file(tmp, contracts_changed=[], contracts_added=[])
    with gp.surveys_installed(), gp.modules_installed(
            [("app", ["app/**"], "low")]):
        code, out, err = hv(root, "feature", "route", "--run", run,
                            "--delta-file", str(delta), "--json",
                            key=key, tmp=tmp)
    assert out.strip(), (code, err)
    answer = json.loads(out)
    rows = sorted(f"{one.get('need', '')}/{one.get('repo') or '-'}"
                  for one in answer.get("readiness") or [])
    return {"exit": code, "ok": answer.get("ok"),
            "route": answer.get("route"), "rows": rows}


def test_u1_the_ten_hub_cells_through_the_real_commands(tmp_path):
    """(U1)+(P1): at the five states the gate's lacks, exit, ``passed`` and
    P-READY keys and the route's readiness rows, written as words; exactly
    the six delivered cells lose a lack, and behind the delivered chore of
    web the gate's ``missing`` names ``web: ci`` no more."""
    hub = _hub_world(tmp_path, surveyed=True)
    key = caller(hub, session="c510-session")
    tmp = tmp_path / "h-tmp"
    reads = {}

    def read(tag):
        # the route's feature run opens c-feat-1 beside c-1, so the gate is
        # typed with the cycle of the state (c-2 from the second cycle on)
        cycle = "c-2" if tag == "e" else "c-1"
        cell = {"gate": _gate_cell(hub, key, tmp, cycle),
                "route": _route_cell(hub, key, tmp, tag)}
        if tag == "c":
            cell["missing"] = gate_plan._missing(hub, "c-feat-1")
        reads[tag] = cell
        return cell

    gate_a = read("a")["gate"]
    assert gate_a["exit"] == 1 and gate_a["passed"] is False, gate_a
    assert gate_a["lacks"] == FOUR_LACKS, gate_a
    assert gate_a["keys"] == sorted([
        COVER_KEY, "P-STORY:no_story:.factory/cycles/c-1/cycle.json",
        "P-READY:no_chore:lack: api: ci", "P-READY:no_chore:lack: api: harness",
        "P-READY:no_chore:lack: web: ci", "P-READY:no_chore:lack: web: harness",
    ]), gate_a
    assert read("a")["route"] == {
        "exit": 0, "ok": True, "route": "trivial",
        "rows": ["ci/api", "ci/web", "harness/api", "harness/web",
                 "story/-"]}, reads["a"]

    gp.write_story(hub, "S-0.03", _chore("S-0.03", "ci", "web"))
    gp.write_story(hub, "S-0.04", _chore("S-0.04", "ci", "api"))
    drafted = read("b")["gate"]
    assert drafted["lacks"] == FOUR_LACKS and drafted["exit"] == 1, drafted
    assert drafted["passed"] is False, drafted
    assert drafted["keys"] == sorted([
        COVER_KEY, "P-READY:no_chore:lack: api: harness",
        "P-READY:no_chore:lack: web: harness"]), drafted

    _delivered(hub, "c-1", "S-0.03")
    web_delivered = read("c")["gate"]
    assert web_delivered["lacks"] == THREE_LACKS, web_delivered
    assert web_delivered["exit"] == 1 and web_delivered["passed"] is False, web_delivered
    assert web_delivered["keys"] == sorted([
        COVER_KEY, "P-READY:no_chore:lack: api: harness",
        "P-READY:no_chore:lack: web: harness"]), web_delivered
    assert read("c")["route"] == {
        "exit": 0, "ok": True, "route": "trivial",
        "rows": ["ci/api", "harness/api", "harness/web", "story/-"]}, reads["c"]
    # what the gate says the fast route still needs follows the route
    assert reads["c"]["missing"] == THREE_LACKS, reads["c"]

    _delivered(hub, "c-1", "S-0.04")
    both = read("d")["gate"]
    assert both["lacks"] == TWO_LACKS, both
    assert both["exit"] == 1 and both["passed"] is False, both
    assert both["keys"] == sorted([
        COVER_KEY, "P-READY:no_chore:lack: api: harness",
        "P-READY:no_chore:lack: web: harness"]), both
    assert read("d")["route"] == {
        "exit": 0, "ok": True, "route": "trivial",
        "rows": ["harness/api", "harness/web", "story/-"]}, reads["d"]

    record = cycle_read(hub, "c-1")
    record["closed"] = "2026-12-13T04:00:00Z"
    cycle_write(hub, record)
    open_cycle(hub, "c-2")
    second = read("e")["gate"]
    assert second["lacks"] == TWO_LACKS, second
    assert second["keys"] == sorted([
        COVER_KEY, "P-STORY:no_story:.factory/cycles/c-2/cycle.json",
        "P-READY:no_chore:lack: api: harness",
        "P-READY:no_chore:lack: web: harness"]), second
    assert read("e")["route"] == {
        "exit": 0, "ok": True, "route": "trivial",
        "rows": ["harness/api", "harness/web", "story/-"]}, reads["e"]


def test_u2_the_delivered_chore_of_one_member_lifts_its_own_lack(tmp_path):
    """(T1): the delivered CI chore of api lifts ``api: ci`` and leaves
    ``web: ci``, through ``planned_lacks`` itself."""
    hub = _hub_world(tmp_path)
    gp.write_story(hub, "S-0.03", _chore("S-0.03", "ci", "web"))
    gp.write_story(hub, "S-0.04", _chore("S-0.04", "ci", "api"))
    _delivered(hub, "c-1", "S-0.04")
    assert _lacks(hub) == ["api: harness", "web: harness", "web: ci"], _lacks(hub)
    assert _ready_keys(hub) == sorted([
        "P-READY:no_chore:lack: api: harness",
        "P-READY:no_chore:lack: web: harness"]), _ready_keys(hub)


def _u2_world(tmp_path):
    """The world of (U2): both members' CI chores written, the chore of
    api delivered, and the lift seen there (the control)."""
    hub = _hub_world(tmp_path)
    gp.write_story(hub, "S-0.03", _chore("S-0.03", "ci", "web"))
    gp.write_story(hub, "S-0.04", _chore("S-0.04", "ci", "api"))
    _delivered(hub, "c-1", "S-0.04")
    assert _lacks(hub) == ["api: harness", "web: harness", "web: ci"], _lacks(hub)
    return hub


def test_u2a_a_registry_row_that_cannot_be_read_lifts_nothing(tmp_path,
                                                              monkeypatch):
    """(T2), the lift's own read (the levelling of co-final-product-510-r2-C1-1):
    in the world of (U2), a registry row that cannot be read lifts nothing,
    and every member's lack stands as on the base. The one place in this
    file where a stand-in that raises takes a reader's place."""
    hub = _u2_world(tmp_path)

    def unreadable_row():
        raise OSError("the artifacts registry cannot be read")

    monkeypatch.setattr(gate_plan, "_registry_story_row", unreadable_row)
    assert _lacks(hub) == FOUR_LACKS, _lacks(hub)


def test_u2b_a_store_that_cannot_be_read_lifts_nothing(tmp_path, monkeypatch):
    """(T2), the lift's own read (the levelling of co-final-product-510-r2-C1-1):
    in the world of (U2), a catalogue whose entries cannot be read lifts
    nothing, and every member's lack stands as on the base. The second and
    last place in this file where a stand-in that raises takes a reader's
    place."""
    from vsdd.state import catalogue
    from vsdd.state.store import StoreCorrupt

    hub = _u2_world(tmp_path)

    def unreadable_entries(*args, **kwargs):
        raise StoreCorrupt("corrupt", "the catalogue cannot be read")

    monkeypatch.setattr(catalogue, "entries", unreadable_entries)
    assert _lacks(hub) == FOUR_LACKS, _lacks(hub)


def test_u3_no_chore_but_the_members_own_delivered_ci_chore_lifts(tmp_path):
    """(T1)'s forbidden direction, green on the base and on the mark: a
    drafted chore, another method, a ``repo`` in another case, a prefix of
    the name, a longer name, none, a story that is no chore, a chore
    outside E-0 and one dropped -- the lack stands in every one, with the
    gate's P-READY key for the member."""
    hub = _hub_world(tmp_path)
    met_by_the_draft = sorted(["P-READY:no_chore:lack: api: ci",
                               "P-READY:no_chore:lack: api: harness",
                               "P-READY:no_chore:lack: web: harness"])

    def stands(story, method, repo=None, kind="chore", status=None):
        text = _chore(story, method, repo, kind)
        if status:
            text = text.replace("status: draft", f"status: {status}")
        gp.write_story(hub, story, text)
        _delivered(hub, "c-1", story)
        assert _lacks(hub) == FOUR_LACKS, (story, _lacks(hub))
        assert _ready_keys(hub) == met_by_the_draft, (story, _ready_keys(hub))

    # a drafted chore is no delivery: the lack stands, and the row is met
    # by the draft, so its key stands only for api
    gp.write_story(hub, "S-0.03", _chore("S-0.03", "ci", "web"))
    assert _lacks(hub) == FOUR_LACKS, _lacks(hub)
    assert _ready_keys(hub) == met_by_the_draft, _ready_keys(hub)
    stands("S-0.05", "repo-setup", "web")            # another method
    stands("S-0.06", "ci", "web".capitalize())       # repo: Web
    stands("S-0.07", "ci", "we")                     # a prefix of the name
    stands("S-0.08", "ci", "webx")                   # the name a prefix of it
    stands("S-0.09", "ci", None)                     # no repo at all
    stands("S-0.10", "ci", "web", kind="feature")    # a story that is no chore

    # where no drafted chore meets the row, its key stands for the member
    # -- a chore outside the standing epic E-0 lifts nothing, and one whose
    # status is dropped lifts nothing either (the cells of (T1)(e))
    other = _hub_world(tmp_path / "t1p")
    for story, status in (("S-9.03", None), ("S-0.12", "dropped")):
        text = _chore(story, "ci", "web" if story == "S-9.03" else "api")
        if status:
            text = text.replace("status: draft", f"status: {status}")
        gp.write_story(other, story, text)
        _delivered(other, "c-1", story)
        assert _lacks(other) == FOUR_LACKS, (story, _lacks(other))
        assert _ready_keys(other) == sorted([
            "P-READY:no_chore:lack: api: ci",
            "P-READY:no_chore:lack: api: harness",
            "P-READY:no_chore:lack: web: ci",
            "P-READY:no_chore:lack: web: harness"]), (story, _ready_keys(other))


def test_u4_an_unreadable_story_file_leaves_the_lack_standing(tmp_path):
    """(T2), the term: the delivered CI chore of web lifts ``web: ci``
    while its story file is readable, and with the file gone the lack
    stands again."""
    hub = _hub_world(tmp_path)
    gp.write_story(hub, "S-0.03", _chore("S-0.03", "ci", "web"))
    _delivered(hub, "c-1", "S-0.03")
    assert _lacks(hub) == THREE_LACKS, _lacks(hub)
    story_file = hub / ".factory" / "stories" / "E-0" / "S-0.03.md"
    keep = story_file.read_text(encoding="utf-8")
    story_file.unlink()
    assert _lacks(hub) == FOUR_LACKS, _lacks(hub)
    assert "P-READY:no_chore:lack: web: ci" in _ready_keys(hub), _ready_keys(hub)
    story_file.write_text(keep, encoding="utf-8")
    assert _lacks(hub) == THREE_LACKS, _lacks(hub)


def test_u5_no_read_fault_lifts_and_no_exit_moves(tmp_path):
    """(T2)'s forbidden direction, green on the base and on the mark: the
    story file gone and a story file without its front matter closer leave
    the lack and the gate's words as the base's; a closure that does not
    parse leaves the gate's exit, ``passed``, its empty metrics and the
    function's own list of four lacks as the base's."""
    hub = _hub_world(tmp_path, surveyed=True)
    key = caller(hub, session="c510-session")
    tmp = tmp_path / "h-tmp"
    gp.write_story(hub, "S-0.03", _chore("S-0.03", "ci", "web"))
    _delivered(hub, "c-1", "S-0.03")

    story_file = hub / ".factory" / "stories" / "E-0" / "S-0.03.md"
    keep = story_file.read_text(encoding="utf-8")
    story_file.unlink()
    gone = _gate_cell(hub, key, tmp)
    assert gone["exit"] == 1 and gone["passed"] is False, gone
    assert gone["lacks"] == FOUR_LACKS, gone
    assert gone["keys"] == sorted([
        COVER_KEY, "P-STORY:no_story:.factory/cycles/c-1/cycle.json",
        "P-READY:no_chore:lack: api: ci", "P-READY:no_chore:lack: api: harness",
        "P-READY:no_chore:lack: web: ci", "P-READY:no_chore:lack: web: harness",
    ]), gone
    story_file.write_text(keep, encoding="utf-8")

    text = _chore("S-0.04", "ci", "api")
    head, sep, rest = text.partition("\n---\n")
    assert sep, text
    gp.write_story(hub, "S-0.04", head + "\n" + rest)
    _delivered(hub, "c-1", "S-0.04")
    unparsed = _gate_cell(hub, key, tmp)
    assert unparsed["exit"] == 1 and unparsed["passed"] is False, unparsed
    # the unreadable story of api lifts nothing for api: the api: ci lack
    # and its key stand (web's own lift stands beside it, where it stands)
    assert "api: ci" in unparsed["lacks"], unparsed
    assert {"api: harness", "web: harness"} <= set(unparsed["lacks"]), unparsed
    assert "P-READY:no_chore:lack: api: ci" in unparsed["keys"], unparsed

    closure = hub / ".factory" / "cycles" / "c-1" / "units" / "story.S-0.03.json"
    closure.write_text("{ not json", encoding="utf-8")
    corrupt = _gate_cell(hub, key, tmp)
    assert corrupt["exit"] == 1 and corrupt["passed"] is False, corrupt
    assert corrupt["lacks"] is None, corrupt
    assert corrupt["keys"] == [], corrupt
    assert _lacks(hub) == FOUR_LACKS, _lacks(hub)


def test_u5a_one_closure_that_does_not_parse_ends_its_own_lift_alone(tmp_path):
    """(T2), beside the corrupt closure of (U5) (the levelling of
    co-final-product-510-r2-C1-1): both members' CI chores delivered, then
    the closure of web's chore made a file that does not parse -- api's
    readable delivered chore still lifts ``api: ci`` and ``web: ci`` stands
    again: one story that cannot be read ends its own lift and no other."""
    hub = _hub_world(tmp_path)
    gp.write_story(hub, "S-0.03", _chore("S-0.03", "ci", "web"))
    gp.write_story(hub, "S-0.04", _chore("S-0.04", "ci", "api"))
    _delivered(hub, "c-1", "S-0.03")
    _delivered(hub, "c-1", "S-0.04")
    # the control: both lifts are seen here
    assert _lacks(hub) == TWO_LACKS, _lacks(hub)
    closure = hub / ".factory" / "cycles" / "c-1" / "units" / "story.S-0.03.json"
    closure.write_text("{ not json", encoding="utf-8")
    assert _lacks(hub) == ["api: harness", "web: harness", "web: ci"], _lacks(hub)


def test_u6_the_pairs_the_delivery_flow_hands_keep_their_answers(tmp_path):
    """(T3), the term, in the world where the lift is seen (the chore of
    web delivered): the pair a member's delivery is handed -- the hub's
    root with the member's view -- answers true for api and for web alike,
    and each member's checkout with its own view answers false, as on the
    base."""
    hub = _hub_world(tmp_path)
    gp.write_story(hub, "S-0.03", _chore("S-0.03", "ci", "web"))
    _delivered(hub, "c-1", "S-0.03")
    # the control: the lift is seen here
    assert _lacks(hub) == THREE_LACKS, _lacks(hub)
    for name in ("api", "web"):
        site = SH.site(hub, name, config=_config(hub))
        assert checks.ci_required(hub, site.config) is True, name
        assert checks.ci_required(site.git, site.config) is False, name


def test_u7_the_single_project_and_the_members_own_measure_keep_their_words(
        tmp_path):
    """(T3)'s forbidden direction, green on the base and on the mark: the
    single project's route and gate with no chore, the chore drafted and
    the chore delivered answer the words of the base, and ``planlib.lacks``
    handed a member's checkout and view answers as before."""
    root = _single_world(tmp_path)
    tmp = tmp_path / "s-tmp"
    tmp.mkdir()

    def route(tag):
        run = gp.feature_run(root, "trivial", run_session=f"c510-u7-{tag}")
        delta = gp.delta_file(tmp, contracts_changed=[], contracts_added=[])
        with gp.surveys_installed(), gp.modules_installed(
                [("app", ["app/**"], "low")]):
            code, out, err = hv(root, "feature", "route", "--run", run,
                                "--delta-file", str(delta), "--json",
                                key=caller_key(root), tmp=tmp)
        assert out.strip(), (code, err)
        answer = json.loads(out)
        rows = sorted(f"{one.get('need', '')}/{one.get('repo') or '-'}"
                      for one in answer.get("readiness") or [])
        return code, answer.get("ok"), rows

    def caller_key(project):
        return spp.caller_key(project, session=f"c510-single-{id(project)}")

    assert route("a") == (0, True, ["ci/-", "story/-"]), route("a")
    # with no chore at all the ci lack stands and its key asks for it
    assert gate_plan.planned_lacks(root, _config(root)) == ["ci"], "no chore"
    assert _ready_keys(root) == ["P-READY:no_chore:lack: ci"], "no chore keys"
    gp.write_story(root, "S-0.03", _chore("S-0.03", "ci"))
    config = _config(root)
    assert gate_plan.planned_lacks(root, config) == ["ci"], "drafted"
    assert _ready_keys(root) == [], "drafted keys"
    assert route("b") == (0, True, ["ci/-", "story/-"]), route("b")
    _delivered(root, "c-1", "S-0.03")
    assert gate_plan.planned_lacks(root, config) == [], "delivered"
    assert _ready_keys(root) == [], "delivered keys"
    assert route("c") == (0, True, ["story/-"]), route("c")

    hub = make_hub(tmp_path / "h")
    set_keys(hub, "commands", test="true", test_report=fh.REPORT)
    set_keys(hub, "paths", tests=["tests/**"])
    set_keys(hub, "delivery", ci="none")
    open_cycle(hub, "c-1")
    for name in ("api", "web"):
        site = SH.site(hub, name, config=_config(hub))
        assert PL.lacks(site.git, site.config) == ["harness", "ci"], name


def test_the_hubs_delivery_line_reaches_a_member_without_its_own_table(
        tmp_path):
    """The look's cell and its twin of the third pass (ORCH-2658), and the
    kept cell N1 behind them, through the real plan gate. With the hub's
    own line ``ci = "required"``, the twin -- every member's entry
    carrying the delivery table ``vsdd init --hub`` wrote it -- reads the
    four lacks and asks for ``web: ci``; the cell -- web's entry written
    without its delivery table by the tree's own writer -- reads the three
    lacks, its ``web: ci`` key gone and api's standing; and N1 -- the same
    entry, the hub's line set back to ``ci = "none"`` -- reads the four
    lacks again and asks for ``web: ci`` once more. Both halves of the
    sentence are held: the hub's line REACHES a member whose entry carries
    no delivery table of its own (web follows the hub's line both ways;
    the section's defaults alone would read ``ci`` required in both), and
    ONLY THERE (the twin, whose entries carry their own tables, keeps
    every lack), because ``hub.view`` lays over the hub's section only the
    tables the entry carries. It holds what the code does: no statement
    of the product moves with it."""
    import copy
    import tomllib

    hub = _hub_world(tmp_path, surveyed=True)
    key = caller(hub, session="c510-session")
    tmp = tmp_path / "h-tmp"
    set_keys(hub, "delivery", ci="required")

    twin = _gate_cell(hub, key, tmp)
    assert twin["exit"] == 1 and twin["passed"] is False, twin
    assert twin["lacks"] == FOUR_LACKS, twin
    assert "P-READY:no_chore:lack: web: ci" in twin["keys"], twin

    with (hub / ".factory" / "factory.toml").open("rb") as handle:
        rows = copy.deepcopy(tomllib.load(handle).get("repo") or [])
    for row in rows:
        if row.get("name") == "web":
            row.pop("delivery", None)
    set_keys(hub, "", repo=rows)

    cell = _gate_cell(hub, key, tmp)
    assert cell["exit"] == 1 and cell["passed"] is False, cell
    assert cell["lacks"] == THREE_LACKS, cell
    assert "P-READY:no_chore:lack: web: ci" not in cell["keys"], cell
    assert "P-READY:no_chore:lack: api: ci" in cell["keys"], cell

    # N1: the member without a table reads the hub's "none" as well
    set_keys(hub, "delivery", ci="none")
    back = _gate_cell(hub, key, tmp)
    assert back["exit"] == 1 and back["passed"] is False, back
    assert back["lacks"] == FOUR_LACKS, back
    assert "P-READY:no_chore:lack: web: ci" in back["keys"], back


def test_the_rows_of_the_round_stand_and_name_their_holders():
    """Every row of the round's table names a statement of this pass whose
    ``old`` stands exactly once in gate_plan.py and whose holders are the
    tests of this file (a raise is a stop)."""
    from pathlib import Path

    table = json.loads(
        (Path(__file__).parent / "co_final_product_510_breaks.json")
        .read_text(encoding="utf-8"))
    assert [row["id"] for row in table] == [
        "c510-lift-dropped", "c510-repo-match-loosened",
        "c510-merged-closure-unasked", "c510-epic-clause-dropped",
        "c510-read-fault-counted-as-a-lift",
        "c510-registry-fault-counted-as-a-lift",
        "c510-store-fault-counted-as-a-lift",
        "c510-story-fault-ends-the-read"], table
    text = (Path(__file__).parents[2]
            / "plugins/vsdd-factory/py/vsdd/gates/gate_plan.py"
            ).read_text(encoding="utf-8")
    holders = {
        "c510-lift-dropped": ["test_u1_the_ten_hub_cells_through_the_real_commands"],
        "c510-repo-match-loosened": [
            "test_u3_no_chore_but_the_members_own_delivered_ci_chore_lifts"],
        "c510-merged-closure-unasked": [
            "test_u3_no_chore_but_the_members_own_delivered_ci_chore_lifts"],
        "c510-epic-clause-dropped": [
            "test_u3_no_chore_but_the_members_own_delivered_ci_chore_lifts"],
        "c510-read-fault-counted-as-a-lift": [
            "test_u5_no_read_fault_lifts_and_no_exit_moves"],
        "c510-registry-fault-counted-as-a-lift": [
            "test_u2a_a_registry_row_that_cannot_be_read_lifts_nothing"],
        "c510-store-fault-counted-as-a-lift": [
            "test_u2b_a_store_that_cannot_be_read_lifts_nothing"],
        "c510-story-fault-ends-the-read": [
            "test_u5a_one_closure_that_does_not_parse_ends_its_own_lift_alone"],
    }
    seen = {name for name in globals() if name.startswith("test_")}
    for row in table:
        assert row["old"] != row["new"], row["id"]
        assert row["file"] == \
            "next/plugins/vsdd-factory/py/vsdd/gates/gate_plan.py", row["id"]
        assert text.count(row["old"]) == 1, (row["id"], text.count(row["old"]))
        assert row["why"], row["id"]
        for held in row["tests"]:
            assert held.rsplit("::", 1)[-1] in seen, (row["id"], held)
        assert [held.rsplit("::", 1)[-1] for held in row["tests"]] \
            == holders[row["id"]], row["id"]

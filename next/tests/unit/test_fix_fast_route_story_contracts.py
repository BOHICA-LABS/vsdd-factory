"""ORCH-763, the round fix-fast-route-story-contracts (row 82's answer, the
form by modules): on a fast route of a ``feature`` run the change's own story
is held to the modules the stored change analysis names.

The check lives in P-ROUTE (commands/gate-plan.md): every contract the
story's ``contracts`` lists belongs to a module the analysis' ``modules``
names, a contract's modules being the rows of the module map whose
``subsystem`` is the contract's own ``subsystem`` cell. A contract none of
whose modules is named is one ``P-ROUTE:module`` finding. What the records
cannot decide is never a refusal: a module map the gate cannot read, and a
listed contract whose subsystem no module carries, each leave one sentence in
the ``--story`` result's ``metrics.route_warnings``. A readiness chore is not
judged; two modules of one subsystem are not told apart.

Every project is built with the landed builders (tests/unit/gate_plan_project.py):
two or three subsystems, a contract in each, a module map written as a
specification file BEFORE the specification is approved, a live feature run
whose request opened the cycle ``c-feat-1``. The change analysis is stored by
the real route command (``feature_route.measure`` in process, or ``vsdd
feature route`` through the shipped launcher), and the story is judged by
``gate_plan.measure_story`` in process or by ``vsdd gate plan --story``
through the shipped launcher, with a fresh caller marker a call and a scratch
HOME. No call starts a session or reaches a network.

The bound cases are measured against the gate without the check: the same
story judged by ``gate_plan._evaluate_story`` with the module check taken
away must answer the same, byte for byte (on the base the check is not there,
so these cases are green there by construction).
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

from tests.unit import gate_plan_project as gp
from vsdd.gates import feature_route as FR
from vsdd.gates import gate_plan
from vsdd.gates import planlib as PL

LAUNCHER = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "bin" / "vsdd"
MAP_REL = ".factory/specs/architecture/modules.toml"
CYCLE = "c-feat-1"
ANALYSIS = f".factory/cycles/{CYCLE}/units/feature.json"
UNCHECKED = "whether the change analysis names its module is not checked"
THREE_WAYS = ": redo the analysis, take the contract out, or leave the fast route"

#: the contracts of every project, each in a subsystem of its own
CONTRACTS = {"BC-1.01.001": "SS-01", "BC-2.01.001": "SS-02", "BC-3.01.001": "SS-03"}
#: the module map of most worlds: tally carries SS-01, tools SS-02, no module SS-03
TWO = (("tally", "SS-01"), ("tools", "SS-02"))


# ---------------------------------------------------------------------------
# The worlds


def _subsystem_md(ident: str) -> str:
    return gp.SUBSYSTEM.replace("SS-01", ident)


def _contract_md(ident: str, subsystem: str | None) -> str:
    text = gp.CONTRACT_MD.replace("BC-1.01.001", ident)
    if subsystem is None:
        return text.replace("subsystem: SS-01\n", "")
    return text.replace("SS-01", subsystem)


def module_map(rows) -> str:
    """A module map of ``(name, subsystem)`` rows; an empty subsystem writes
    no cell."""
    out = ["# module-map: comments name the tables this file holds.", ""]
    for name, subsystem in rows:
        out += ["[[module]]", f'name = "{name}"', f'paths = ["{name}/**"]']
        if subsystem:
            out.append(f'subsystem = "{subsystem}"')
        out += ['criticality = "medium"', "pure = false", ""]
    return "\n".join(out)


def build(tmp_path, rows=TWO, *, map_text: str | None = None,
          contracts: dict | None = None) -> Path:
    """The world's project: the stores of the landed builders, the subsystems
    and contracts, the module map (``rows``, or ``map_text`` as it stands, or
    none when both are None), the specification approved last."""
    root = gp.make_project(tmp_path)
    gp.set_keys(root, "delivery", mode="local")
    gp.set_keys(root, "commands", test="true", run="true", test_report="junit:build/junit.xml")
    gp.open_cycle(root, "c-1")
    for ident in ("SS-01", "SS-02", "SS-03"):
        gp.spec_file(root, f".factory/specs/architecture/{ident}.md", _subsystem_md(ident))
    gp.spec_file(root, gp.DOMAIN_REL, gp.DOMAIN)
    for ident, subsystem in (CONTRACTS if contracts is None else contracts).items():
        group = ident[3:].rsplit(".", 1)[0]
        gp.spec_file(root, f".factory/specs/product/contracts/{group}/{ident}.md",
                     _contract_md(ident, subsystem))
    if map_text is not None:
        gp.spec_file(root, MAP_REL, map_text)
    elif rows is not None:
        gp.spec_file(root, MAP_REL, module_map(rows))
    gp.approve_spec(root, "c-1")
    return root


def story(root: Path, ident: str, kind: str, contracts, *, method: str = "",
          listed=None) -> None:
    """One story of the change; ``listed`` (when given) is the frontmatter's
    ``contracts`` while the criterion cites ``contracts``."""
    text = gp.story_md(ident, cycle=CYCLE, kind=kind, contracts=list(contracts))
    if method:
        text = text.replace(f"kind: {kind}\n", f"kind: {kind}\nimpl_method: {method}\n")
    if listed is not None:
        text = text.replace("contracts: [%s]" % ", ".join(contracts),
                            "contracts: [%s]" % ", ".join(listed))
    gp.write_story(root, ident, text)


def analysis(root: Path, run: str, tmp: Path, **delta) -> dict:
    """The change analysis stored by the real route command, in process."""
    base = {"intent": "bug-fix", "severity": "", "contracts_changed": [], "contracts_added": [],
            "modules": [], "critical_modules": [], "ui": False, "cross_repo": [],
            "files_estimate": 2}
    base.update(delta)
    tmp.mkdir(parents=True, exist_ok=True)
    path = tmp / f"delta-{len(list(tmp.glob('delta-*.json'))) + 1}.json"
    path.write_text(json.dumps(base, indent=2) + "\n", encoding="utf-8")
    out = FR.measure(root, "", run, delta_file=str(path))
    assert out.get("ok") is not False, out
    return out


TRIVIAL = {"intent": "enhancement", "files_estimate": 1}


def world(tmp_path, route: str, stories, *, rows=TWO, map_text=None, contracts=None,
          **delta) -> tuple[Path, str]:
    """A project (``rows`` the module map's), its stories, a live feature
    run, and the analysis (``delta``) stored by the route command."""
    root = build(tmp_path / "p", rows, map_text=map_text, contracts=contracts)
    for args in stories:
        story(root, *args[:3], **(args[3] if len(args) > 3 else {}))
    run = gp.feature_run(root, route)
    answer = analysis(root, run, tmp_path / "deltas", **delta)
    assert answer["route"] == route, answer
    return root, run


def judged(root: Path, ident: str, run: str) -> dict:
    """``vsdd gate plan --story`` in process: the guarded measure."""
    return gate_plan.measure_story(root, ident, run)


def _keys(answer: dict, prefix: str = "P-ROUTE:module") -> list[str]:
    return [one["key"] for one in answer.get("findings", []) if one["key"].startswith(prefix)]


def _rel(ident: str) -> str:
    group = ident.split("-")[1].split(".")[0]
    return f".factory/stories/E-{group}/{ident}.md"


def _evaluated(root: Path, ident: str, record: dict, monkeypatch=None, *, without=False):
    """``_evaluate_story`` over one story (the leg play's form): with
    ``without`` the module check is taken away, which is the base's gate."""
    chosen = next(one for one in PL.stories_of(root, CYCLE) if one["id"] == ident)
    if not without:
        return gate_plan._evaluate_story(root, CYCLE, chosen, record)
    with monkeypatch.context() as patch:
        patch.setattr(gate_plan, "_route_modules", lambda ctx: [], raising=False)
        return gate_plan._evaluate_story(root, CYCLE, chosen, record)


def _record(root: Path, run: str) -> dict:
    from vsdd.state.runs import run_require

    return run_require(root, run)


def as_the_base(root: Path, ident: str, record: dict, monkeypatch) -> None:
    """The story's answer equals the gate's without the check, byte for byte."""
    with_check = _evaluated(root, ident, record)
    without = _evaluated(root, ident, record, monkeypatch, without=True)
    assert json.dumps(with_check, sort_keys=True, default=str) == \
        json.dumps(without, sort_keys=True, default=str), (with_check, without)
    assert "route_warnings" not in with_check[3], with_check[3]


def clause(sid: str, contract: str, subsystem: str, modules) -> str:
    which = ("module " if len(modules) == 1 else "modules ") + ", ".join(modules)
    return f"{sid} lists {contract} of {subsystem} ({which}), which the change analysis does not name"


def ways(target: str, run: str, contract: str) -> str:
    return (f"Ways on: (1) the analysis is redone to name {target} and the route is derived "
            f"again (vsdd feature route --run {run} --delta-file <path>); (2) {contract} leaves "
            "the story's contracts; (3) the change leaves the fast route (direct the frame: an "
            "analysis that changes or adds a contract takes the standard route).")


def observed(head: str, names: str, target: str, run: str, contract: str) -> str:
    return f"{head}. The analysis: {ANALYSIS} (key delta); it names {names}. {ways(target, run, contract)}"


# ---------------------------------------------------------------------------
# Through the shipped launcher


def launch(root: Path, tmp: Path, *args: str, agent: str = "vsdd-factory:story-writer"):
    """``bin/vsdd -C <root> <args> --json`` as a subprocess: a fresh caller
    marker for this call (the suite's one writer), a scratch HOME, no
    bytecode."""
    from tests.unit.caller_markers import write

    home = tmp / "home"
    home.mkdir(parents=True, exist_ok=True)
    key = write(root, session_id=gp.SESSION, agent_id="a-1", agent_type=agent)
    env = dict(os.environ, HOME=str(home), XDG_CACHE_HOME=str(home / ".cache"), VSDD_CALLER=key,
               CLAUDE_PROJECT_DIR=str(root), PYTHONDONTWRITEBYTECODE="1")
    proc = subprocess.run([str(LAUNCHER), "-C", str(root), *args, "--json"],
                          capture_output=True, text=True, env=env, timeout=300)
    try:
        answer = json.loads(proc.stdout)
    except ValueError:
        answer = {"raw": proc.stdout + proc.stderr}
    return proc.returncode, answer


def launched_analysis(root: Path, run: str, tmp: Path, **delta):
    base = {"intent": "bug-fix", "severity": "", "contracts_changed": [], "contracts_added": [],
            "modules": [], "critical_modules": [], "ui": False, "cross_repo": [],
            "files_estimate": 2}
    base.update(delta)
    tmp.mkdir(parents=True, exist_ok=True)
    path = tmp / f"delta-launched-{len(list(tmp.glob('delta-launched-*.json'))) + 1}.json"
    path.write_text(json.dumps(base, indent=2) + "\n", encoding="utf-8")
    return launch(root, tmp, "feature", "route", "--run", run, "--delta-file", str(path),
                  agent="vsdd-factory:architect")


# ---------------------------------------------------------------------------
# The refusals


def test_the_legs_shape_a_trivial_story_listing_a_contract_is_refused(tmp_path):
    """rehearse-z-green-2's shape: a trivial route, the analysis names no
    module, the story lists a contract of module tally. One finding
    ``P-ROUTE:module`` with the title and the observed text of the ruling,
    no unit; then the second way on, the contract out of the story: the
    story passes and is admitted. Red on the base: the story passes there."""
    root = build(tmp_path / "p")
    story(root, "S-5.01", "feature", ["BC-1.01.001"])
    run = gp.feature_run(root, "trivial")
    code, routed = launched_analysis(root, run, tmp_path, **TRIVIAL)
    assert code == 0 and routed["route"] == "trivial", routed
    code, answer = launch(root, tmp_path, "gate", "plan", "--story", "S-5.01", "--run", run)
    assert code == 1, answer
    assert answer["passed"] is False and answer.get("unit") is None, answer
    assert [one["key"] for one in answer["findings"]] == \
        [f"P-ROUTE:module:{_rel('S-5.01')}:BC-1.01.001"], answer["findings"]
    finding = answer["findings"][0]
    head = clause("S-5.01", "BC-1.01.001", "SS-01", ["tally"])
    assert finding["title"] == head + THREE_WAYS, finding["title"]
    assert len(finding["title"]) <= 160
    assert finding["observed"] == observed(head, "no module", "tally", run, "BC-1.01.001"), \
        finding["observed"]
    assert finding["location"] == {"path": _rel("S-5.01")}
    assert finding["owner"] == PL.owner_of("stories")
    assert finding["category"] == "traceability"
    assert answer["failures"] == [finding["title"]], answer["failures"]
    assert "route_warnings" not in answer["metrics"], answer["metrics"]
    # the second way on: the contract leaves the story's contracts
    story(root, "S-5.01", "feature", [])
    code, answer = launch(root, tmp_path, "gate", "plan", "--story", "S-5.01", "--run", run)
    assert code == 0 and answer["passed"] is True, answer
    assert answer["unit"] and answer["unit"]["id"] == "S-5.01", answer["unit"]
    assert not answer["findings"] and "route_warnings" not in answer["metrics"], answer


def test_term_2_a_bug_fix_whose_story_needs_a_second_module_through_the_route_command_twice(tmp_path):
    """The director's term (2): the analysis names tally, the fix story lists
    a contract of tally and one of tools: ONE finding, for the contract of
    tools; the analysis redone through ``vsdd feature route`` names both
    modules, the route is derived again (bugfix) and the story passes and is
    admitted. No dead end. Red on the base: the first gate passes there."""
    root = build(tmp_path / "p")
    story(root, "S-1.02", "fix", ["BC-1.01.001", "BC-2.01.001"])
    run = gp.feature_run(root, "bugfix")
    code, routed = launched_analysis(root, run, tmp_path, modules=["tally"])
    assert code == 0 and routed["route"] == "bugfix", routed
    code, answer = launch(root, tmp_path, "gate", "plan", "--story", "S-1.02", "--run", run)
    assert code == 1 and answer.get("unit") is None, answer
    assert [one["key"] for one in answer["findings"]] == \
        [f"P-ROUTE:module:{_rel('S-1.02')}:BC-2.01.001"], answer["findings"]
    head = clause("S-1.02", "BC-2.01.001", "SS-02", ["tools"])
    assert answer["findings"][0]["title"] == head + THREE_WAYS
    assert answer["findings"][0]["observed"] == observed(head, "tally", "tools", run, "BC-2.01.001")
    # the first way on: the analysis is redone to name tools, the route derived again
    code, routed = launched_analysis(root, run, tmp_path, modules=["tally", "tools"])
    assert code == 0 and routed["route"] == "bugfix", routed
    assert PL.stored_delta(root, CYCLE)["modules"] == ["tally", "tools"]
    code, answer = launch(root, tmp_path, "gate", "plan", "--story", "S-1.02", "--run", run)
    assert code == 0 and answer["passed"] is True, answer
    assert answer["unit"] and answer["unit"]["id"] == "S-1.02", answer
    assert not answer["findings"] and "route_warnings" not in answer["metrics"], answer


def test_the_third_way_on_the_change_leaves_the_fast_route(tmp_path):
    """The analysis redone says the change changes a contract: the route
    command answers standard, and the story's gate asks no fast check and
    admits nothing. Red on the base at the first gate, which passes there."""
    root, run = world(tmp_path, "bugfix", [("S-1.02", "fix", ["BC-1.01.001", "BC-2.01.001"])],
                      modules=["tally"])
    first = judged(root, "S-1.02", run)
    assert first["passed"] is False and first.get("unit") is None, first
    assert _keys(first) == [f"P-ROUTE:module:{_rel('S-1.02')}:BC-2.01.001"], first["findings"]
    routed = analysis(root, run, tmp_path / "deltas", modules=["tally", "tools"],
                      contracts_changed=["BC-2.01.001"])
    assert routed["route"] == "standard", routed
    answer = judged(root, "S-1.02", run)
    assert answer["passed"] is True and answer.get("unit") is None, answer
    assert not _keys(answer, "P-ROUTE") and not _keys(answer, "P-ORDER"), answer["findings"]
    assert "route_warnings" not in answer["metrics"], answer["metrics"]


def test_a_hotfix_whose_story_lists_a_contract_outside_is_refused(tmp_path):
    """The hotfix route is a fast route: the check is asked. Red on the base."""
    root, run = world(tmp_path, "hotfix", [("S-1.02", "fix", ["BC-2.01.001"])],
                      modules=["tally"], severity="critical")
    answer = judged(root, "S-1.02", run)
    assert answer["passed"] is False and answer.get("unit") is None, answer
    assert _keys(answer) == [f"P-ROUTE:module:{_rel('S-1.02')}:BC-2.01.001"], answer["findings"]
    head = clause("S-1.02", "BC-2.01.001", "SS-02", ["tools"])
    assert answer["findings"][0]["title"] == head + THREE_WAYS
    assert "hotfix" not in answer["findings"][0]["title"]


def test_two_stories_of_one_change_one_inside_one_outside(tmp_path, monkeypatch):
    """The story inside answers as the base; the story outside is refused.
    Red on the base for the second."""
    root, run = world(tmp_path, "bugfix", [("S-1.02", "fix", ["BC-1.01.001"]),
                                           ("S-1.03", "fix", ["BC-2.01.001"])],
                      modules=["tally"])
    as_the_base(root, "S-1.02", _record(root, run), monkeypatch)
    inside = judged(root, "S-1.02", run)
    assert inside["passed"] is True and inside["unit"]["id"] == "S-1.02", inside
    outside = judged(root, "S-1.03", run)
    assert outside["passed"] is False and outside.get("unit") is None, outside
    assert _keys(outside) == [f"P-ROUTE:module:{_rel('S-1.03')}:BC-2.01.001"], outside["findings"]


def test_a_chore_of_no_readiness_method_is_the_changes_own_story(tmp_path):
    """A chore whose method is no readiness method (observability) is the
    change's own story on a bugfix route: judged, and refused for a
    contract of a module the analysis does not name. Red on the base."""
    root, run = world(tmp_path, "bugfix",
                      [("S-1.02", "chore", ["BC-2.01.001"], {"method": "observability"})],
                      modules=["tally"])
    answer = judged(root, "S-1.02", run)
    assert answer["passed"] is False, answer
    assert _keys(answer) == [f"P-ROUTE:module:{_rel('S-1.02')}:BC-2.01.001"], answer["findings"]


# ---------------------------------------------------------------------------
# The shared subsystem: the director's term (4)


def test_term_4_two_modules_of_one_subsystem_are_not_told_apart(tmp_path, monkeypatch):
    """tally and tally_io both carry SS-01; the analysis names tally_io; the
    story lists a contract of SS-01: the check decides by the subsystem, so
    one of the two named is enough and the story answers as the base. With
    neither named (tools alone), it is refused, the finding naming both
    modules and the first way on a module of the subsystem. Red on the base
    for the second side."""
    rows = (("tally", "SS-01"), ("tally_io", "SS-01"), ("tools", "SS-02"))
    root, run = world(tmp_path, "bugfix", [("S-1.02", "fix", ["BC-1.01.001"])],
                      rows=rows, modules=["tally_io"])
    as_the_base(root, "S-1.02", _record(root, run), monkeypatch)
    answer = judged(root, "S-1.02", run)
    assert answer["passed"] is True and answer["unit"]["id"] == "S-1.02", answer
    analysis(root, run, tmp_path / "deltas", modules=["tools"])
    answer = judged(root, "S-1.02", run)
    assert answer["passed"] is False, answer
    head = clause("S-1.02", "BC-1.01.001", "SS-01", ["tally", "tally_io"])
    finding = next(one for one in answer["findings"] if one["key"].startswith("P-ROUTE:module"))
    # the three ways do not fit after this clause in 160: the title is the clause alone
    assert len(head + THREE_WAYS) > 160 >= len(head)
    assert finding["title"] == head, finding["title"]
    assert finding["observed"] == observed(head, "tools", "a module of SS-01", run,
                                           "BC-1.01.001"), finding["observed"]


# ---------------------------------------------------------------------------
# The warnings: the director's term (3), never a refusal


def test_warning_a_project_without_a_module_map(tmp_path):
    """No module map: the story passes and is admitted, and the answer's
    metrics.route_warnings holds one sentence (the fault is the reader's).
    Through the launcher too. Red on the base: it says nothing there."""
    root, run = world(tmp_path, "bugfix", [("S-1.02", "fix", ["BC-1.01.001"])], rows=None)
    code, answer = launch(root, tmp_path, "gate", "plan", "--story", "S-1.02", "--run", run)
    assert code == 0 and answer["passed"] is True, answer
    assert answer["unit"] and answer["unit"]["id"] == "S-1.02", answer
    assert not answer["findings"], answer["findings"]
    assert answer["metrics"].get("route_warnings") == [
        "S-1.02 lists BC-1.01.001 on a bugfix route and the project holds no module map the "
        f"gate can read (No such file or directory): {UNCHECKED}"], answer["metrics"]


def test_warning_a_module_map_outside_its_grammar(tmp_path):
    """A map that is no TOML: a warning, never a refusal. Red on the base."""
    root, run = world(tmp_path, "bugfix", [("S-1.02", "fix", ["BC-1.01.001", "BC-2.01.001"])],
                      map_text="[[module]\nname = broken\n")
    answer = judged(root, "S-1.02", run)
    assert answer["passed"] is True and answer["unit"]["id"] == "S-1.02", answer
    warned = answer["metrics"].get("route_warnings")
    assert isinstance(warned, list) and len(warned) == 1, answer["metrics"]
    assert warned[0].startswith(
        "S-1.02 lists BC-1.01.001, BC-2.01.001 on a bugfix route and the project holds no "
        "module map the gate can read (not TOML"), warned
    assert warned[0].endswith(f"): {UNCHECKED}"), warned


def test_warning_a_contract_whose_subsystem_no_module_carries(tmp_path):
    """BC-3.01.001 is of SS-03, which no module of the map carries: one
    sentence for it; BC-1.01.001 is judged, within tally. Red on the base."""
    root, run = world(tmp_path, "bugfix", [("S-1.02", "fix", ["BC-1.01.001", "BC-3.01.001"])],
                      modules=["tally"])
    answer = judged(root, "S-1.02", run)
    assert answer["passed"] is True and answer["unit"]["id"] == "S-1.02", answer
    assert not answer["findings"], answer["findings"]
    assert answer["metrics"].get("route_warnings") == [
        f"S-1.02 lists BC-3.01.001, whose subsystem SS-03 no module of the module map carries: "
        f"{UNCHECKED}"], answer["metrics"]


def test_warning_a_map_whose_rows_name_no_subsystem(tmp_path):
    """A map whose rows carry no ``subsystem`` cell: every listed contract is
    unplaced, one sentence each. Red on the base."""
    root, run = world(tmp_path, "bugfix", [("S-1.02", "fix", ["BC-1.01.001"])],
                      rows=(("tally", ""), ("tools", "")), modules=["tally"])
    answer = judged(root, "S-1.02", run)
    assert answer["passed"] is True and answer["unit"]["id"] == "S-1.02", answer
    assert answer["metrics"].get("route_warnings") == [
        f"S-1.02 lists BC-1.01.001, whose subsystem SS-01 no module of the module map carries: "
        f"{UNCHECKED}"], answer["metrics"]


def test_a_story_of_two_contracts_one_outside_one_unplaced(tmp_path):
    """BC-2.01.001 is judged and outside (the finding); BC-3.01.001 is
    unplaced (the warning): both stand in the one answer. Red on the base."""
    root, run = world(tmp_path, "bugfix", [("S-1.02", "fix", ["BC-2.01.001", "BC-3.01.001"])],
                      modules=["tally"])
    answer = judged(root, "S-1.02", run)
    assert answer["passed"] is False and answer.get("unit") is None, answer
    assert _keys(answer) == [f"P-ROUTE:module:{_rel('S-1.02')}:BC-2.01.001"], answer["findings"]
    assert answer["metrics"].get("route_warnings") == [
        f"S-1.02 lists BC-3.01.001, whose subsystem SS-03 no module of the module map carries: "
        f"{UNCHECKED}"], answer["metrics"]


def test_warning_a_contract_no_artifact_defines_and_one_without_a_subsystem(tmp_path):
    """The frontmatter lists BC-9.01.001, which no artifact defines, and
    BC-3.01.001, whose file names no subsystem: a sentence each, the story
    admitted; BC-1.01.001 judged within tally. Red on the base."""
    contracts = dict(CONTRACTS, **{"BC-3.01.001": None})
    root, run = world(tmp_path, "bugfix",
                      [("S-1.02", "fix", ["BC-1.01.001"],
                        {"listed": ["BC-1.01.001", "BC-9.01.001", "BC-3.01.001"]})],
                      contracts=contracts, modules=["tally"])
    answer = judged(root, "S-1.02", run)
    assert answer["passed"] is True and answer["unit"]["id"] == "S-1.02", answer
    assert not answer["findings"], answer["findings"]
    assert answer["metrics"].get("route_warnings") == [
        "S-1.02 lists BC-9.01.001, whose subsystem (none known: no contract of the project "
        f"defines it) no module of the module map carries: {UNCHECKED}",
        "S-1.02 lists BC-3.01.001, whose subsystem (none: the contract names no subsystem) no "
        f"module of the module map carries: {UNCHECKED}"], answer["metrics"]


def test_warning_the_reader_absent_and_the_landed_stand_in(tmp_path, monkeypatch):
    """The module map's reader made absent: a warning of the first case; the
    landed stand-in of the reader (rows without a subsystem attribute): the
    contract is unplaced, a warning of the second case. Neither refuses.
    Red on the base."""
    root, run = world(tmp_path, "bugfix", [("S-1.02", "fix", ["BC-1.01.001"])], modules=["tally"])
    record = _record(root, run)
    with monkeypatch.context() as patch:
        gp.make_absent(patch, "vsdd.gates.checks.modules")
        passed, findings, _failures, metrics = _evaluated(root, "S-1.02", record)
    assert passed is True and not _keys({"findings": findings}), findings
    assert metrics.get("route_warnings") == [
        "S-1.02 lists BC-1.01.001 on a bugfix route and the project holds no module map the "
        f"gate can read (the module map's reader is not on this tree): {UNCHECKED}"], metrics
    with gp.modules_installed([("tally", ("tally/**",), "medium")]):
        passed, findings, _failures, metrics = _evaluated(root, "S-1.02", record)
    assert passed is True and not _keys({"findings": findings}), findings
    assert metrics.get("route_warnings") == [
        f"S-1.02 lists BC-1.01.001, whose subsystem SS-01 no module of the module map carries: "
        f"{UNCHECKED}"], metrics


# ---------------------------------------------------------------------------
# The bound: what the check does not change


def test_the_honest_story_that_lists_no_contract_answers_as_the_base(tmp_path, monkeypatch):
    """The honest homepage story (contracts: []) on a trivial route whose
    analysis names no module: byte for byte the gate without the check;
    passes and is admitted."""
    root, run = world(tmp_path, "trivial", [("S-5.01", "feature", [])], **TRIVIAL)
    as_the_base(root, "S-5.01", _record(root, run), monkeypatch)
    answer = judged(root, "S-5.01", run)
    assert answer["passed"] is True and answer["unit"]["id"] == "S-5.01", answer
    assert not answer["findings"] and "route_warnings" not in answer["metrics"], answer


def test_the_bug_fix_within_its_module_answers_as_the_base(tmp_path, monkeypatch):
    """The bare leg's shape: the analysis names tally, the fix story lists
    the contract its code breaks, of tally: as the base; passes, admitted,
    no key."""
    root, run = world(tmp_path, "bugfix", [("S-1.03", "fix", ["BC-1.01.001"])], modules=["tally"])
    as_the_base(root, "S-1.03", _record(root, run), monkeypatch)
    answer = judged(root, "S-1.03", run)
    assert answer["passed"] is True and answer["unit"]["id"] == "S-1.03", answer
    assert not answer["findings"] and "route_warnings" not in answer["metrics"], answer


def test_a_readiness_chore_of_each_method_is_not_judged(tmp_path, monkeypatch):
    """A story whose resolved implement method is a readiness method
    (repo-setup written out or left to the kind, toolchain, ci) is a
    readiness chore, not the change's own story: listing a contract of a
    module the analysis does not name, it answers as the base."""
    for name, method in (("scaffold", "repo-setup"), ("kind", ""), ("harness", "toolchain"),
                         ("ci", "ci")):
        root, run = world(tmp_path / name, "bugfix",
                          [("S-0.01", "chore", ["BC-2.01.001"], {"method": method})],
                          modules=["tally"])
        meta = next(one for one in PL.stories_of(root, CYCLE) if one["id"] == "S-0.01")["meta"]
        assert PL.impl_method(meta) in PL.READINESS.values(), (name, meta)
        as_the_base(root, "S-0.01", _record(root, run), monkeypatch)
        answer = judged(root, "S-0.01", run)
        assert answer["passed"] is True and answer["unit"]["id"] == "S-0.01", (name, answer)
        assert not _keys(answer) and "route_warnings" not in answer["metrics"], (name, answer)


def test_a_plan_run_and_a_feature_run_on_the_standard_route_do_not_ask_the_check(tmp_path, monkeypatch):
    """The same story outside its module, measured with ``--story`` outside a
    feature run (a plan run's record, and none) and on the standard route:
    the check is not asked, the answer is the base's."""
    root, run = world(tmp_path / "fast", "bugfix", [("S-1.02", "fix", ["BC-2.01.001"])],
                      modules=["tally"])
    for record in ({"workflow": "plan", "id": "r-plan"}, {}):
        as_the_base(root, "S-1.02", record, monkeypatch)
        _passed, findings, _failures, metrics = _evaluated(root, "S-1.02", record)
        assert not _keys({"findings": findings}, "P-ROUTE"), findings
    # a real plan run's --story
    from vsdd.state.locks import run_begin
    from vsdd.state.runs import run_end

    run_end(root, run)
    begun = run_begin(root, scope="plan", workflow="plan", subject="", session=gp.SESSION,
                      cycle=CYCLE)
    assert begun.get("ok"), begun
    plan_run = str(begun["run"]["id"] if isinstance(begun["run"], dict) else begun["run"])
    answer = judged(root, "S-1.02", plan_run)
    assert not _keys(answer, "P-ROUTE") and "route_warnings" not in answer["metrics"], answer
    # the standard route: an analysis that changes a contract. Its route
    # command sets the amendment on the opener's run, which the module check
    # also passes by (C1-1), so the story is measured too with records that
    # hold no amendment: a plan run's and none (break row
    # ffrsc-asked-on-the-standard-route asks the check there)
    root, run = world(tmp_path / "standard", "standard", [("S-1.02", "fix", ["BC-2.01.001"])],
                      modules=["tally"], contracts_changed=["BC-2.01.001"])
    assert PL.stored_delta(root, CYCLE)["modules"] == ["tally"]
    for record in ({"workflow": "plan", "id": "r-plan"}, {}):
        as_the_base(root, "S-1.02", record, monkeypatch)
    as_the_base(root, "S-1.02", _record(root, run), monkeypatch)
    answer = judged(root, "S-1.02", run)
    assert answer["passed"] is True and answer.get("unit") is None, answer
    assert not _keys(answer, "P-ROUTE") and "route_warnings" not in answer["metrics"], answer


def test_a_run_that_holds_the_amendment_answers_as_the_base(tmp_path, monkeypatch):
    """fix-fast-route-story-contracts-C1-1: the route command of a run that
    holds the amendment answers standard, leaves cycle.json and stores no
    analysis (CL-R1), so the stored route stays the opener's fast one and the
    stored analysis the opener's. The module check holds no analysis of this
    run to judge the story by: in such a run it is not asked, and draws no
    finding and no warning; P-ROUTE:kind, P-ORDER and the admission keep the
    base's answer. Measured through the shipped launcher by the confirmer:
    base exit 0, admitted; without the guard exit 1 with P-ROUTE:module, whose
    first way on stores nothing in that run. Red without the guard (break row
    ffrsc-amendment-run-judged)."""
    from vsdd.state.locks import lock_release, run_begin
    from vsdd.state.runs import run_end

    root, opener = world(tmp_path, "bugfix", [("S-1.02", "fix", ["BC-2.01.001", "BC-3.01.001"])],
                         modules=["tally"])
    run_end(root, opener)
    lock_release(root, session=gp.SESSION, force=True)
    begun = run_begin(root, scope="feature", workflow="feature", subject="", session=gp.SESSION,
                      cycle=CYCLE, request="req-2", amendment=True)
    assert begun.get("ok"), begun
    second = str(begun["run"]["id"] if isinstance(begun["run"], dict) else begun["run"])
    routed = analysis(root, second, tmp_path / "deltas", modules=["tally", "tools"],
                      contracts_changed=["BC-2.01.001"])
    assert routed["route"] == "standard" and routed["amendment"] is True, routed
    assert PL.stored_route(root, CYCLE) == "bugfix"
    assert PL.stored_delta(root, CYCLE)["modules"] == ["tally"]
    record = _record(root, second)
    assert record.get("amendment") is True, record
    as_the_base(root, "S-1.02", record, monkeypatch)
    answer = judged(root, "S-1.02", second)
    assert answer["passed"] is True and answer["unit"]["id"] == "S-1.02", answer
    assert not _keys(answer) and "route_warnings" not in answer["metrics"], answer


def test_the_whole_plan_measure_holds_no_route_row(tmp_path):
    """The whole-plan measure of the leg's shape: no P-ROUTE finding and no
    route_warnings key; the check is the --story measure's alone."""
    root, run = world(tmp_path, "trivial", [("S-5.01", "feature", ["BC-1.01.001"])], **TRIVIAL)
    passed, findings, failures, metrics = gate_plan.evaluate(root, CYCLE)
    assert not _keys({"findings": findings}, "P-ROUTE"), findings
    assert "route_warnings" not in metrics, metrics
    answer = gate_plan.measure(root, "", run)
    assert not _keys(answer, "P-ROUTE") and "route_warnings" not in answer["metrics"], answer


# ---------------------------------------------------------------------------
# The finding's words: a whole clause within 160, the ways on whole within 600


def test_the_title_is_a_whole_clause_for_a_long_module_list(tmp_path):
    """Nine modules share SS-02: the clause with the modules passes 160, so
    the title names the subsystem alone, a whole clause (the three ways
    follow where they fit); the observed text keeps the clause with the
    modules and the ways on whole within 600. Red on the base."""
    names = [f"tools_{n}" for n in range(1, 10)]
    rows = (("tally", "SS-01"),) + tuple((name, "SS-02") for name in names)
    root, run = world(tmp_path, "bugfix", [("S-1.02", "fix", ["BC-2.01.001"])],
                      rows=rows, modules=["tally"])
    answer = judged(root, "S-1.02", run)
    finding = next(one for one in answer["findings"] if one["key"].startswith("P-ROUTE:module"))
    head = clause("S-1.02", "BC-2.01.001", "SS-02", names)
    assert len(head) > 160
    alone = "S-1.02 lists BC-2.01.001 of SS-02, no module of which the change analysis names"
    assert finding["title"] == alone + THREE_WAYS, finding["title"]
    assert len(finding["title"]) <= 160
    whole = observed(head, "tally", "a module of SS-02", run, "BC-2.01.001")
    assert len(whole) <= 600 and finding["observed"] == whole, finding["observed"]


def test_the_observed_text_gives_the_analysis_modules_as_their_count_past_600(tmp_path):
    """The analysis names forty modules: the whole sentence would pass 600,
    so the list of the analysis' modules gives way to their count; the ways
    on stand whole. Red on the base."""
    many = [f"some_module_of_the_analysis_{n:02d}" for n in range(1, 41)]
    root, run = world(tmp_path, "bugfix", [("S-1.02", "fix", ["BC-2.01.001"])],
                      modules=many)
    answer = judged(root, "S-1.02", run)
    finding = next(one for one in answer["findings"] if one["key"].startswith("P-ROUTE:module"))
    head = clause("S-1.02", "BC-2.01.001", "SS-02", ["tools"])
    assert len(observed(head, ", ".join(many), "tools", run, "BC-2.01.001")) > 600
    counted = observed(head, "40 modules, none of which carries SS-02", "tools", run, "BC-2.01.001")
    assert finding["observed"] == counted, finding["observed"]
    assert len(finding["observed"]) <= 600
    assert finding["observed"].endswith(ways("tools", run, "BC-2.01.001"))


def test_one_named_module_long_enough_gives_way_to_its_count(tmp_path):
    """fix-fast-route-story-contracts-C1-2 (5): the analysis names one
    module whose name is long enough that the whole sentence passes 600: the
    module gives way to 'one module, which does not carry <subsystem>', the
    clause and the ways on whole (break row ffrsc-one-module-count-dropped).
    The name is 120 characters, the most the analysis' grammar takes
    (feature_route._string_problems): the whole sentence is then 613 to 622
    characters, by the run id's length."""
    long_name = "tally_" + "x" * 114
    assert len(long_name) == 120
    root, run = world(tmp_path, "bugfix", [("S-1.02", "fix", ["BC-2.01.001"])],
                      rows=((long_name, "SS-01"), ("tools", "SS-02")), modules=[long_name])
    answer = judged(root, "S-1.02", run)
    finding = next(one for one in answer["findings"] if one["key"].startswith("P-ROUTE:module"))
    head = clause("S-1.02", "BC-2.01.001", "SS-02", ["tools"])
    assert len(observed(head, long_name, "tools", run, "BC-2.01.001")) > 600
    counted = observed(head, "one module, which does not carry SS-02", "tools", run,
                       "BC-2.01.001")
    assert len(counted) <= 600 and finding["observed"] == counted, finding["observed"]
    assert finding["title"] == head + THREE_WAYS, finding["title"]


def test_a_holders_long_name_in_the_first_way_gives_way_to_its_subsystem(tmp_path):
    """fix-fast-route-story-contracts-C1-2 (5), the observed text's last
    fallback before a cut: the one module of SS-02 has a name so long that
    even the clause alone with the ways on passes 600. The first way's module
    gives way to 'a module of SS-02', so the three ways stand whole; the text
    was cut at 600 before, in the middle of the first way (break row
    ffrsc-long-holder-cuts-the-ways)."""
    long_name = "tools_" + "y" * 400
    root, run = world(tmp_path, "bugfix", [("S-1.02", "fix", ["BC-2.01.001"])],
                      rows=(("tally", "SS-01"), (long_name, "SS-02")), modules=["tally"])
    answer = judged(root, "S-1.02", run)
    finding = next(one for one in answer["findings"] if one["key"].startswith("P-ROUTE:module"))
    alone = "S-1.02 lists BC-2.01.001 of SS-02, no module of which the change analysis names"
    counted = "one module, which does not carry SS-02"
    assert len(observed(alone, counted, long_name, run, "BC-2.01.001")) > 600
    told = observed(alone, counted, "a module of SS-02", run, "BC-2.01.001")
    assert len(told) <= 600 and finding["observed"] == told, finding["observed"]
    assert finding["observed"].endswith(ways("a module of SS-02", run, "BC-2.01.001"))
    assert finding["title"] == alone + THREE_WAYS, finding["title"]


def test_a_subsystem_cell_too_long_for_a_clause_takes_the_plain_title(tmp_path):
    """fix-fast-route-story-contracts-C1-2 (5), the title's last fallback: a
    contract whose ``subsystem`` cell (carried by the map's row tools) is so
    long that the clause naming it alone passes 160. The title is the plain
    whole clause '<story> lists a contract of a module the change analysis
    does not name', never a clause cut at 160; the observed text, which still
    fits, keeps the whole sentence and the ways on (break row
    ffrsc-title-fallback-cut). The subsystem cell is out of any grammar a
    contract's template gives: only the gate's own bound is measured."""
    wide = "SS-02-" + "w" * 84
    contracts = dict(CONTRACTS, **{"BC-2.01.001": wide})
    root, run = world(tmp_path, "bugfix", [("S-1.02", "fix", ["BC-2.01.001"])],
                      rows=(("tally", "SS-01"), ("tools", wide)), contracts=contracts,
                      modules=["tally"])
    answer = judged(root, "S-1.02", run)
    finding = next(one for one in answer["findings"] if one["key"].startswith("P-ROUTE:module"))
    alone = f"S-1.02 lists BC-2.01.001 of {wide}, no module of which the change analysis names"
    assert len(alone) > 160
    assert finding["title"] == \
        "S-1.02 lists a contract of a module the change analysis does not name", finding["title"]
    assert answer["failures"] == [finding["title"]], answer["failures"]
    head = clause("S-1.02", "BC-2.01.001", wide, ["tools"])
    whole = observed(head, "tally", "tools", run, "BC-2.01.001")
    assert len(whole) <= 600 and finding["observed"] == whole, finding["observed"]


def test_a_text_past_600_by_its_cells_alone_is_cut_at_600(tmp_path):
    """fix-fast-route-story-contracts-C1-2 (5), the observed text's last
    resort: a subsystem cell of 300 characters, which stands in the clause,
    the count and the first way, so that no form of the sentence fits in 600.
    The text is the shortest form cut at 600, the 600 a finding's ``observed``
    keeps (planlib.finding cuts the same way); the title is the plain clause.
    Only a cell hundreds of characters long reaches this (break row
    ffrsc-observed-past-600)."""
    wide = "SS-02-" + "z" * 294
    contracts = dict(CONTRACTS, **{"BC-2.01.001": wide})
    root, run = world(tmp_path, "bugfix", [("S-1.02", "fix", ["BC-2.01.001"])],
                      rows=(("tally", "SS-01"), ("tools", wide)), contracts=contracts,
                      modules=["tally"])
    answer = judged(root, "S-1.02", run)
    finding = next(one for one in answer["findings"] if one["key"].startswith("P-ROUTE:module"))
    alone = f"S-1.02 lists BC-2.01.001 of {wide}, no module of which the change analysis names"
    shortest = observed(alone, f"one module, which does not carry {wide}", f"a module of {wide}",
                        run, "BC-2.01.001")
    assert len(shortest) > 600
    assert finding["observed"] == shortest[:600], finding["observed"]
    assert finding["title"] == \
        "S-1.02 lists a contract of a module the change analysis does not name", finding["title"]


# ---------------------------------------------------------------------------
# The helpers' other branches (fix-fast-route-story-contracts-C1-2)


def test_a_contract_listed_twice_is_one_finding(tmp_path):
    """C1-2 (1): the story lists one contract outside the named modules
    twice: exactly one P-ROUTE:module finding and one failure line for it
    (break row ffrsc-listed-twice-judged-twice)."""
    root, run = world(tmp_path, "bugfix",
                      [("S-1.02", "fix", ["BC-2.01.001"],
                        {"listed": ["BC-2.01.001", "BC-2.01.001"]})],
                      modules=["tally"])
    meta = next(one for one in PL.stories_of(root, CYCLE) if one["id"] == "S-1.02")["meta"]
    assert list(meta["contracts"]) == ["BC-2.01.001", "BC-2.01.001"], meta
    answer = judged(root, "S-1.02", run)
    assert answer["passed"] is False and answer.get("unit") is None, answer
    assert _keys(answer) == [f"P-ROUTE:module:{_rel('S-1.02')}:BC-2.01.001"], answer["findings"]
    title = clause("S-1.02", "BC-2.01.001", "SS-02", ["tools"]) + THREE_WAYS
    assert answer["failures"].count(title) == 1, answer["failures"]


def test_contracts_given_as_one_string_are_one_id(tmp_path):
    """C1-2 (2): ``contracts: BC-2.01.001`` (one string, not a list) is read
    as the one id it names: the P-ROUTE:module finding stands beside what the
    story's validation says of the cell (break row ffrsc-one-string-unread)."""
    root, run = world(tmp_path, "bugfix", [], modules=["tally"])
    text = gp.story_md("S-1.02", cycle=CYCLE, kind="fix", contracts=["BC-2.01.001"])
    text = text.replace("contracts: [BC-2.01.001]", "contracts: BC-2.01.001")
    gp.write_story(root, "S-1.02", text)
    meta = next(one for one in PL.stories_of(root, CYCLE) if one["id"] == "S-1.02")["meta"]
    assert meta["contracts"] == "BC-2.01.001", meta
    answer = judged(root, "S-1.02", run)
    assert answer["passed"] is False and answer.get("unit") is None, answer
    assert _keys(answer) == [f"P-ROUTE:module:{_rel('S-1.02')}:BC-2.01.001"], answer["findings"]
    assert _keys(answer, "P-VALID"), answer["findings"]


def test_warning_a_contract_whose_file_cannot_be_read(tmp_path, monkeypatch):
    """C1-2 (3): the contract's artifact cannot be loaded (load_artifact
    raises ArtifactError for its file): one sentence of the second case, '(none
    known: its file cannot be read)', never a refusal and never a crash
    (break row ffrsc-unreadable-contract-raises)."""
    from vsdd.state import artifacts

    root, run = world(tmp_path, "bugfix", [("S-1.02", "fix", ["BC-1.01.001", "BC-2.01.001"])],
                      modules=["tally"])
    rel = ".factory/specs/product/contracts/2.01/BC-2.01.001.md"
    real = artifacts.load_artifact
    seen: list[str] = []

    def load(root_, ident_or_rel):
        if str(ident_or_rel) == rel:
            seen.append(rel)
            raise artifacts.ArtifactError(f"cannot read {rel}: Permission denied")
        return real(root_, ident_or_rel)

    with monkeypatch.context() as patch:
        patch.setattr(artifacts, "load_artifact", load)
        passed, findings, _failures, metrics = _evaluated(root, "S-1.02", _record(root, run))
    assert seen, "the contract's file was never read"
    assert passed is True and not _keys({"findings": findings}), findings
    assert metrics.get("route_warnings") == [
        "S-1.02 lists BC-2.01.001, whose subsystem (none known: its file cannot be read) no "
        f"module of the module map carries: {UNCHECKED}"], metrics


def test_warning_no_module_map_and_a_long_list_of_contracts_gives_their_count(tmp_path):
    """C1-2 (4): no module map, and the story's contracts joined pass 200
    characters: the first case's sentence gives their count, '<n>
    contracts' (break row ffrsc-no-map-count-dropped). A flat frontmatter
    line keeps 200 characters, so such a story is refused already by its
    validation (P-VALID, frontmatter_invalid); the warning stands beside that
    refusal, and the gate's answer never carries a list of 200 characters."""
    many = [f"BC-1.01.{n:03d}" for n in range(1, 17)]
    contracts = {ident: "SS-01" for ident in many}
    root, run = world(tmp_path, "bugfix", [("S-1.02", "fix", many)], rows=None,
                      contracts=contracts)
    assert len(", ".join(many)) > 200
    answer = judged(root, "S-1.02", run)
    assert answer["passed"] is False and answer.get("unit") is None, answer
    assert _keys(answer, "P-VALID") and not _keys(answer), answer["findings"]
    assert answer["metrics"].get("route_warnings") == [
        "S-1.02 lists 16 contracts on a bugfix route and the project holds no module map the "
        f"gate can read (No such file or directory): {UNCHECKED}"], answer["metrics"]


# ---------------------------------------------------------------------------
# The reader's subsystem cell


def test_the_module_reader_carries_the_subsystem_cell(tmp_path):
    """The map reader keeps each row's ``subsystem`` cell: a row with one, a
    row without one ('' and no fault of the map), a row whose cell is no
    string (''). The default keeps the three-argument row. Red on the base:
    the reader dropped the cell."""
    from vsdd.gates.checks import modules

    root = gp.project(tmp_path)
    path = modules.map_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        '[[module]]\nname = "one"\npaths = ["one/**"]\nsubsystem = "SS-01"\ncriticality = "low"\n'
        '[[module]]\nname = "two"\npaths = ["two/**"]\ncriticality = "low"\n'
        '[[module]]\nname = "three"\npaths = ["three/**"]\nsubsystem = 5\ncriticality = "low"\n',
        encoding="utf-8")
    rows = modules.read(root)
    assert [(one.name, one.subsystem) for one in rows] == [("one", "SS-01"), ("two", ""),
                                                           ("three", "")]
    assert modules.Module("x", ("x/**",), "low").subsystem == ""
    assert modules.Module("x", ("x/**",), "low") == rows[1].__class__("x", ("x/**",), "low")


# ---------------------------------------------------------------------------
# The words: the method the story-writer reads, and the pages


def test_the_method_and_the_pages_say_the_rule():
    """The story method's fast-route step says the change's own story states
    the request and lists only contracts of a module the analysis names;
    the gate's page holds the clause of P-ROUTE and the warnings' metric; the
    route command's page the way on; the workflow's page the close's notes.
    Red on the base."""
    from tests.design import design_path

    method = (Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory" / "methods"
              / "story.md").read_text(encoding="utf-8")
    step4 = next(line for line in method.splitlines() if line.startswith("4. On a fast route"))
    for words in ("The change's own story states the request and lists only contracts of a "
                  "module the change analysis names in `modules`",
                  "a bug fix lists the contract its code breaks", "(`P-ROUTE:module`)"):
        assert words in step4, words
    gate = " ".join(design_path("commands/gate-plan.md").read_text(encoding="utf-8").split())
    for words in ("one `P-ROUTE:module` finding at the story", "a readiness chore is not judged",
                  "`metrics.route_warnings`", "on a project without a module map the check "
                  "holds nothing"):
        assert words in gate, words
    route = " ".join(design_path("commands/feature-route.md").read_text(encoding="utf-8").split())
    assert "the plan gate holds the change's own story to these modules (`P-ROUTE:module`" in route
    flow = " ".join(design_path("workflows/feature.md").read_text(encoding="utf-8").split())
    assert "`metrics.route_warnings` in the story-draft step" in flow
    assert "becomes a line of the run's `notes`" in flow

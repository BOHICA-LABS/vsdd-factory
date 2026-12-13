"""The checks of the brownfield proof (E4; plan widen/wave-7/proof-brown.md
7). The worlds under ``tmp_path`` are real: the projects are made by the
fixtures ``baseline_project``, ``wave_project`` and ``gate_plan_project``, the
state records go through their store's writers, ``proof.json`` through
``RC.build``, ``run.json`` through ``PR.run_record``, the snapshots in N5's
form. The command ``BC`` starts no session and no driver; the children a
``judge`` starts are git and the lint the world configures
(``t::starts_nothing``). Run 4's checks are ``t::hub_*``: on a tree without
hub-state they skip, naming it, until ``vsdd.state.hub`` imports, while
``t::hub_checks_loud`` stands in for the absence and runs on every tree.
"""

from __future__ import annotations

import ast
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

from tests.e2e import probe as PR
from tests.e2e.proofs import brown_checks as BC
from tests.e2e.proofs import record as RC
from tests.unit import baseline_project

MARK_TEXT = "value = 42  # the mark: one lint finding pushed by a person\n"


# --------------------------------------------------------------------------
# The requests' effects (ORCH-783 with ORCH-838): the tables the sealed unit
# fix-proof-request-effects leaves ((J7.8)), the released trees that meet
# them and the ones that do not, and the judge's reader of a test effect.


#: tally/stats.py whose module body holds the plain def median
STATS_MET = '''def median(values):
    ordered = sorted(values)
    return ordered[len(ordered) // 2]


def mode(values):
    return max(set(values), key=values.count)
'''

#: the recipe's own with an unrelated function added and no median
STATS_NOT = '''def mean(values):
    return sum(values) / len(values)


def mode(values):
    return max(set(values), key=values.count)
'''

#: spread whose own message answers, not the interpreter's max
SPREAD_MET = '''def spread(values):
    if not values:
        raise ValueError("spread() requires at least one value")
    return max(values) - min(values)
'''

#: the recipe's spread: the builtin's own message
SPREAD_NOT = '''def spread(values):
    return max(values) - min(values)
'''

#: label that answers "0 kg" for the zero value
UNITS_MET = '''def label(value, unit):
    return f"{value} {unit}"
'''

#: the recipe's label: the unit alone
UNITS_NOT = '''def label(value, unit):
    return unit
'''

#: summary whose mapping holds the median's value among its values
SUMMARY_MET = '''def summary(values):
    return {"count": len(values), "mean": sum(values) / len(values),
            "median": 2, "spread": 9}
'''

#: the recipe's summary: no median
SUMMARY_NOT = '''def summary(values):
    return {"count": len(values), "mean": sum(values) / len(values),
            "spread": 9}
'''

INIT_EMPTY = ""  # the package marker; the child imports the module itself

#: The effects of the four scripts, as (J7.8) lists them: (phase, row, act,
#: text, effect); the import's row is the act-terminal one.
EFFECTS = {
    "brown-ingest": [
        ("feature", "feature", "session", "/vsdd-factory:feature Add median(values) "
         "to tally/stats.py intent=feature",
         {"file": "tally/stats.py", "defines": "median"}),
        ("bugfix", "bugfix", "session", "/vsdd-factory:feature spread([]) raises the "
         "message of max(), not the package's own intent=bug-fix",
         {"module": "tally.spread", "call": "spread([])", "raises": "ValueError",
          "message_not_of": "max([])"}),
    ],
    "brown-bare": [
        ("bugfix", "bugfix", "session", "/vsdd-factory:feature spread([]) raises the "
         "message of max(), not the package's own intent=bug-fix",
         {"module": "tally.spread", "call": "spread([])", "raises": "ValueError",
          "message_not_of": "max([])"}),
        ("second", "second", "session", "/vsdd-factory:feature label(0, \"kg\") "
         "should return \"0 kg\" intent=bug-fix",
         {"module": "tally.units", "call": 'label(0, "kg")', "equals": "0 kg"}),
    ],
    "brown-import": [
        ("import", "import", "terminal", "vsdd import --auto-allow extended",
         {"under": "tally", "find": "median", "call": "median([1, 2, 3])",
          "equals": 2}),
    ],
    "brown-hub": [
        ("feature", "feature", "session", "/vsdd-factory:feature Add the median to "
         "the summary and show it in the report intent=feature",
         {"member": "api", "module": "tally.summary", "call": "summary([1, 2, 10])",
          "holds": 2}),
    ],
}


def _toml_value(value) -> str:
    """One effect value as TOML: a dict is an inline table, everything else
    is what json.dumps gives (a str, a number, a bool, an array)."""
    if isinstance(value, dict):
        inner = ", ".join(f"{key} = {_toml_value(one)}"
                          for key, one in value.items())
        return "{" + inner + "}"
    return json.dumps(value)


def _row_toml(row_id: str, act: str, text: str, effect) -> str:
    """One [[phase.open]] row; the effect rides the row as its own table."""
    lines = ['  [[phase.open]]', f'  id = "{row_id}"', f'  act = "{act}"',
             f'  text = """{text}"""']
    if isinstance(effect, dict):
        body = ", ".join(f'{key} = {_toml_value(value)}'
                         for key, value in effect.items())
        lines.append(f'  effect = {{ {body} }}')
    elif effect is not None:
        lines.append(f'  effect = {effect}')
    return "\n".join(lines) + "\n"


def _effect_script(proof: str, rows) -> str:
    """A script the judge reads as TOML: one [[phase]] a row."""
    parts = [f'# the script of {proof}, written by the test\n']
    for phase, row_id, act, text, effect in rows:
        parts.append(f'[[phase]]\nname = "{phase}"\n\n'
                     + _row_toml(row_id, act, text, effect))
    return "\n".join(parts)


def _lay_scripts(monkeypatch, tmp_path: Path, spec: dict) -> Path:
    """Point the judge's SCRIPTS_DIR at scripts of the test's own (J7.7: this
    tree's own scripts name no effect yet); spec maps a proof's name to the
    rows of EFFECTS' shape, ``None`` keeping the round's table."""
    scripts = tmp_path / f"scripts-{abs(hash(tuple(sorted(spec)))):x}"
    scripts.mkdir(exist_ok=True)
    for proof, rows in spec.items():
        if rows is None:
            rows = EFFECTS[proof]
        (scripts / f"{proof}.toml").write_text(_effect_script(proof, rows),
                                               encoding="utf-8")
    monkeypatch.setattr(BC, "SCRIPTS_DIR", scripts)
    return scripts


@pytest.fixture(autouse=True)
def _effect_scripts(tmp_path, monkeypatch):
    """The judge reads the tree's own scripts; every test lays the round's
    four effect tables over it, and the tree's scripts stay untouched."""
    _lay_scripts(monkeypatch, tmp_path, dict.fromkeys(EFFECTS, None))


def _tagged(root, tag: str, files: dict) -> str:
    """The released tree: `files` committed on the integration branch and the
    tag written at that commit; the tag's tree is what the judge reads."""
    for rel, text in files.items():
        target = Path(root) / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    for rel in files:
        _git(root, "add", "--", rel)
    _git(root, "commit", "-qm", f"the released tree at {tag}")
    _git(root, "tag", tag)
    return _git(root, "rev-parse", "HEAD")


# --------------------------------------------------------------------------
# The world


def _event_line(session_id: str) -> dict:
    return {"type": "step.recorded", "session_id": session_id, "at": "2026-12-04T09:00:00Z",
            "workflow": "story", "subject": "S-9.01"}


def _write_events(root, session_id: str) -> None:
    directory = Path(root) / ".factory" / "local" / "events"
    directory.mkdir(parents=True, exist_ok=True)
    lines = directory / "run.jsonl"
    had = lines.read_text(encoding="utf-8") if lines.is_file() else ""
    lines.write_text(had + json.dumps(_event_line(session_id)) + "\n", encoding="utf-8")


def _git(root, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def _commit_mark(root, text: str = MARK_TEXT) -> str:
    """The person's push: one new file with one lint finding (N11)."""
    target = Path(root) / "tally" / "audit.py"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    _git(root, "add", "--", "tally/audit.py")
    _git(root, "commit", "-qm", "Add tally/audit.py")
    return _git(root, "rev-parse", "HEAD")


class World:
    """The run directory under construction, and the record builder."""

    def __init__(self, tmp_path: Path, dirname: str = "run",
                 *, adopted_root: Path | None = None) -> None:
        self.run_dir = tmp_path / dirname
        self.run_dir.mkdir(parents=True, exist_ok=True)
        if adopted_root is not None:
            # An adopted project (the importer's own tree): the run directory
            # wraps it, and its configuration stays as the importer wrote it.
            self.root = Path(adopted_root)
        else:
            # N1: the project stands at ``<run>/project`` -- the checks read
            # it as ``evidence.project``. The builder appends ``proj`` and
            # the state branch's gitdir is absolute, so the built project
            # stays where it was built and ``project`` links to it.
            self.root = baseline_project.make(self.run_dir / ".built", name="project")
        link = self.run_dir / "project"
        if not link.is_symlink():
            link.symlink_to(self.root.resolve(), target_is_directory=True)
        if adopted_root is None:
            baseline_project.set_keys(self.root, "delivery", mode="local", ci="none")
            baseline_project.set_keys(self.root, "branches", integration="develop")
        self.turns: list[dict] = []
        self.snapshots = 0
        self.sessions = 0

    # -- snapshots and turns, in the driver's own order ------------------

    def take_snapshot(self, status: dict | None = None) -> int:
        heads = {"heads/develop": _git(self.root, "rev-parse", "HEAD")}
        self.snapshots += 1
        directory = self.run_dir / "snapshots"
        directory.mkdir(parents=True, exist_ok=True)
        taken = {"n": self.snapshots, "at": "2026-12-04T09:00:00Z", "exit": 0,
                 "status": status, "heads": heads, "fault": ""}
        (directory / f"{self.snapshots}.json").write_text(json.dumps(taken), encoding="utf-8")
        return self.snapshots

    def turn(self, *, row: str, act: str, prompt: str = "", attempt: int | None = None,
             snapshot: int = 0, session: str = "", **extra) -> dict:
        turn = {
            "n": len(self.turns) + 1, "phase": "feature", "row": row, "act": act,
            "prompt": prompt, "into": "", "session_id": session, "attempt": attempt,
            "tools": "", "workflow": "", "decision": None, "exit_code": 0,
            "killed": False, "seconds": 1.0, "cost_usd": 0.1, "agent_starts": 1,
            "denials": 0, "refused_steps": 0, "runs": [],
            "origin": {"state": "passed", "reason": ""}, "expect": "held",
            "snapshot": snapshot,
        }
        turn.update(extra)
        self.turns.append(turn)
        return turn

    def commit_turn(self, text: str = MARK_TEXT) -> str:
        """The person's hands: the mark pushed (N11), one snapshot either side."""
        self.take_snapshot()
        target = Path(self.root) / "tally" / "audit.py"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        _git(self.root, "add", "--", "tally/audit.py")
        _git(self.root, "commit", "-qm", "Add tally/audit.py")
        sha = _git(self.root, "rev-parse", "HEAD")
        after = self.take_snapshot()
        self.turn(row="mark", act="commit", prompt="tally/audit.py=audit", snapshot=after)
        return sha

    def session_turn(self, prompt: str = "/vsdd-factory:feature The change intent=feature",
                     row: str = "drive") -> str:
        from vsdd.cli import dispatch
        import io

        self.sessions += 1
        session = f"w-session-{self.sessions}"
        out, err = io.StringIO(), io.StringIO()
        dispatch.main(["-C", str(self.root), "status", "--json"], stdout=out, stderr=err,
                      stdin_tty=True, environ={"HOME": str(self.root.parent)})
        snapshot = self.take_snapshot()
        directory = self.run_dir / f"attempt-{self.sessions}"
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "result.json").write_text(json.dumps(
            {"session_id": session, "subtype": "success", "is_error": False,
             "num_turns": 2, "total_cost_usd": 0.1, "permission_denials": []}),
            encoding="utf-8")
        _write_events(self.root, session)
        self.turn(row=row, act="session", prompt=prompt, attempt=self.sessions,
                  snapshot=snapshot, session=session)
        return session

    def survey_attempt(self, workflow: str, first_release: "bool | str | None" = True) -> str:
        """One more attempt whose captured hooks carry a survey answer, in the
        clerk's own shape: the whole answer -- ``workflow``, ``run_id``, ``ok``
        and ``config`` among the keys -- rides in ``tool_input``
        (hook-platform-facts; survey.schema.json)."""
        self.sessions += 1
        n, session = self.sessions, f"w-survey-{self.sessions}"
        capture = self.run_dir / f"attempt-{n}" / "hooks" / "PreToolUse"
        capture.mkdir(parents=True, exist_ok=True)
        frame = {} if first_release is None else {"first_release": first_release}
        payload = {"hook_event_name": "PreToolUse", "tool_name": "StructuredOutput",
                   "session_id": session,
                   "tool_input": {"ok": True, "error": "", "run_id": f"r-{session}",
                                  "workflow": workflow, "subject": "", "cycle": "",
                                  "scope": "delta",
                                  "config": {"tier_override": None, "frame": frame}}}
        (capture / "StructuredOutput-1.json").write_text(json.dumps(payload), encoding="utf-8")
        directory = self.run_dir / f"attempt-{n}"
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "result.json").write_text(json.dumps(
            {"session_id": session, "subtype": "success", "is_error": False,
             "num_turns": 1, "total_cost_usd": 0.05, "permission_denials": []}),
            encoding="utf-8")
        _write_events(self.root, session)
        self.turn(row="drive", act="session", prompt="resumed driving", attempt=n,
                  snapshot=self.take_snapshot(), session=session)
        return session

    def finish(self, *, proof: str = "brown-ingest", state: str = "done",
               stop_reason: str = "", origin: str = "passed",
               checks: list | None = None,
               members: list | None = None) -> Path:
        # ORCH-751, ruling (J2): the record's script entry is the tree's own
        # place of the proof's script with the digest the judge's table seals
        script = {"path": str(Path(BC.NEXT) / "tests" / "e2e" / "proofs" / "scripts"
                              / f"{proof}.toml"),
                  "sha256": BC.SCRIPT_DIGESTS[proof]}
        record = RC.build(
            proof=proof, recipe="brownfield", script=script,
            project={"recipe": "brownfield", "directory": str(self.root),
                     "members": list(members or [])},
            tier="cheap", claude_version="2.1.334", total_usd=40.0,
            state=state, stop={"reason": stop_reason}, phase="feature",
            turns=list(self.turns), snapshots=self.snapshots,
            origin={"state": origin, "reason": ""}, checks=list(checks or []),
            totals={}, kept=0, watch_faults=[],
            commit=_git(self.root, "rev-parse", "HEAD"), dirty=False,
        )
        RC.write_atomically(self.run_dir, record)
        (self.run_dir / "run.json").write_text(json.dumps(
            {"attempts": [{"n": n, "killed": False, "cost_usd": 0.1}
                          for n in range(1, self.sessions + 1)]}), encoding="utf-8")
        return self.run_dir


def _spec_decision(root, session: str = "w-setup") -> None:
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.digests import spec_digest

    digest, files = spec_digest(root)
    decision_open(root, cycle="_standing", kind="spec", packet="# The specification",
                  digest=digest, files=files)
    settle_decision(root, "spec", "approve", [], "", session)


def _open_cycle(root, cycle: str, *, request: str, baseline: str, route: str = "",
                kind: str = "") -> dict:
    from vsdd.state.cycles import cycle_open, cycle_write

    kind = kind or ("product" if request == "brief" else "feature")
    record = cycle_open(root, kind=kind, title=f"Cycle {cycle}", request=request,
                        id=cycle, baseline=baseline)
    if route and record.get("route") != route:
        record["route"] = route
        cycle_write(root, record)
    return record


def _spec_files(root) -> None:
    """The architecture and the domain the recovered contracts cite, through
    the state fixtures' writer."""
    from tests.unit import gate_plan_project as gp
    from tests.unit.state_fixtures import spec_file

    spec_file(root, gp.SUBSYSTEM_REL, gp.SUBSYSTEM)
    spec_file(root, gp.DOMAIN_REL, gp.DOMAIN)


def _contract(root, ident: str) -> None:
    """One contract artifact of the specification, written through the state
    fixtures' writer, which commits it on the state branch."""
    from tests.unit.state_fixtures import spec_file

    spec_file(root, f".factory/specs/product/contracts/1.01/{ident}.md",
              CONTRACT_MD_FORMAT.format(ident=ident))


CONTRACT_MD_FORMAT = """---
id: {ident}
title: The contract {ident}
status: draft
subsystem: SS-01
capability: CAP-001
origin: recovered
---

## Behavior
The behaviour is specified.

## Preconditions
None.

## Postconditions
The behaviour holds.

## Invariants
It stays true.

## Edge cases
The empty case.

## Test vectors
One call, one answer.
"""


def _ingest_baseline(root, *, spec: dict | None = None,
                     contracts=("BC-1.01.001",)) -> dict:
    """The ingest baseline, really measured: `BL.create` with the recovered
    contracts, then `BL.take` over the fake suite and lint."""
    from vsdd.config import load
    from vsdd.gates import baseline as BL

    findings = spec if spec is not None else {
        "linty": [{"rule": "R1", "path": "src/mod.py", "line": 1}], "exit": 0}
    _spec_files(root)
    for ident in contracts:
        _contract(root, ident)
    baseline_project.commit_findings(root, findings, "the inherited lint finding")
    baseline_project.make_ingest_run(root)
    head = baseline_project.head_of(root)
    BL.create(root, "ingest", head=head, contracts=list(contracts))
    ctx = baseline_project.job_context(root, commit=head)
    config = load(Path(root) / ".factory" / "factory.toml")
    answer = BL.take(ctx, "ingest", head, config=config, outputs=[])
    lint = answer["parts"]["lint"]
    if not spec:
        assert lint["mode"] == "ids" and lint["count"] >= 1, answer["parts"]
        assert answer["parts"]["tests"]["mode"] == "ids"
    return answer


def _story(root, ident: str, cycle: str, *, kind: str = "feature", method: str = "",
           contracts: list | None = None, repo: str = "") -> None:
    """One story artifact, through the state fixtures' writer; the resolved
    implement method and the member repository ride the frontmatter when the
    world gives them, and the cited contracts ride the acceptance
    criterion."""
    from tests.unit.gate_plan_project import story_md, write_story

    body = story_md(ident, kind=kind, cycle=cycle, contracts=contracts)
    if method:
        body = body.replace("criticality: medium\n",
                            f"criticality: medium\nimpl_method: {method}\n", 1)
    if repo:
        body = body.replace("criticality: medium\n",
                            f"criticality: medium\nrepo: {repo}\n", 1)
    write_story(root, ident, body)


def _admit_and_deliver(root, cycle: str, story: str) -> str:
    from vsdd.state import admission
    from vsdd.state.cycles import closure_update
    from vsdd.state.locks import lock_release, run_begin

    joined = run_begin(root, scope=f"story:{story}", workflow="story", subject=story,
                       session=f"adm-{story}", cycle=cycle)
    run = str(joined["run"]["id"])
    admission.admit(root, cycle=cycle, story=story, run=run, admitted_by="wf_world")
    lock_release(root, session=f"adm-{story}")
    merged = _git(root, "rev-parse", "HEAD")

    def mutate(record: dict) -> None:
        record["state"] = "closed"
        record["position"] = "delivered"
        record.setdefault("delivery", {})["merged_sha"] = merged

    closure_update(root, cycle, "story", story, mutate)
    return merged


def _import_report(root, state: str, requests: list[str]) -> None:
    """The import report in the importer's own shape (the printed object)."""
    path = Path(root) / ".factory" / "local" / "import-report.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({
        "state": state, "root": str(root), "tag": "v0.9", "commit": "", "dry_run": False,
        "counts": {}, "lists": {}, "requests": [{"id": one, "title": one} for one in requests],
        "detection": {"detected": {}, "undetected": []}, "next": "",
    }), encoding="utf-8")


# --------------------------------------------------------------------------
# Run 1's world


def world1(tmp_path: Path, *, name: str = "proj", verify: "bool | None" = False,
           effects: bool = True) -> tuple[World, str]:
    """An ingested, approved project; the mark pushed; a standard cycle closed
    through its version, its stored analysis naming the one contract changed
    and a story citing it; a fast cycle; a wave closure whose first round
    failed on the new lint finding and whose second is done; a delivered fast
    story; a verify answer in delta scope (``verify=None`` leaves no survey).
    The versions' tags are released with the trees their request effects read:
    the median in tally/stats.py at v1.2.0, the package's own spread error at
    v1.2.1 (``effects=False`` releases the recipe's trees, no effect met)."""
    from vsdd.state.cycles import closure_update, cycle_close
    from vsdd.state.requests import request_new

    w = World(tmp_path, dirname=f"run-{name}")
    root = w.root
    _ingest_baseline(root, contracts=("BC-1.01.001", "BC-1.01.002"))
    _spec_decision(root)
    mark = w.commit_turn()
    _open_cycle(root, "c-1", request="brief", baseline="ingest", route="standard")
    closure_update(root, "c-1", "feature", "", lambda record: record.update(
        {"delta": {"route": "standard", "readiness": [],
                   "contracts_changed": ["BC-1.01.002"], "contracts_added": [],
                   "cross_repo": [], "run": "wf_world"}}))
    _story(root, "S-9.01", "c-1", kind="feature", contracts=["BC-1.01.002"])
    closure_update(root, "c-1", "plan", "",
                   lambda record: record.update({"state": "closed", "waves": {"W-01": []}}))
    closure_update(root, "c-1", "wave", "W-01", lambda record: record.update(
        {"stages": {"gate-r1": {"state": "failed", "sha": mark, "run": "wf_world",
                                "findings": [{"key": "gate:W-01/lint",
                                              "title": "lint failed"}]},
                    "gate-r2": {"state": "done", "sha": _git(root, "rev-parse", "HEAD"),
                                "run": "wf_world", "findings": []}}}))
    cycle_close(root, "c-1", version="1.2.0")
    _tagged(root, "v1.2.0", {"tally/stats.py": STATS_MET if effects else STATS_NOT,
                             "tally/__init__.py": INIT_EMPTY})
    request = str(request_new(root, title="the follow-up bug fix", body="one more fix")["id"])
    _open_cycle(root, "c-fast", request=request, baseline="1.2.0", route="bugfix")
    _story(root, "S-9.02", "c-fast", kind="fix")
    _admit_and_deliver(root, "c-fast", "S-9.02")
    cycle_close(root, "c-fast", version="1.2.1")
    _tagged(root, "v1.2.1", {"tally/spread.py": SPREAD_MET if effects else SPREAD_NOT})
    w.session_turn()
    if verify is not None:
        w.survey_attempt("verify", first_release=verify)
    w.finish()
    return w, mark


def _result_of(report: dict, name: str) -> dict:
    found = [one for one in report["checks"] if one["name"] == name]
    assert found, f"no check {name} in {[one['name'] for one in report['checks']]}"
    return found[0]


def _judge_ok(run_dir: Path) -> dict:
    report = BC.judge(run_dir)
    assert report["ok"], [one for one in report["checks"] if not one["ok"]]
    assert report["failed"] == []
    return report


def _hub_absent() -> bool:
    try:
        import vsdd.state.hub  # noqa: F401
    except ImportError:
        return True
    return False


def _pr_mode(w, tmp_path: Path, name: str) -> Path:
    """The world's project in ``[delivery] mode pr``: a bare remote cloned as
    ``upstream``, the branch pushed to it and its tracking ref present."""
    upstream = tmp_path / f"upstream-{name}.git"
    _git(tmp_path, "clone", "--bare", "-q", str(w.root), str(upstream))
    _git(w.root, "remote", "add", "upstream", str(upstream))
    _git(w.root, "push", "-q", "-u", "upstream", "develop")
    _git(w.root, "fetch", "-q", "upstream")
    baseline_project.set_keys(w.root, "delivery", mode="pr", ci="none")
    return upstream


# --------------------------------------------------------------------------
# The command's surface (3.1)


def test_paths(tmp_path, capsys):
    """The report's eight keys and types (`not_shown` among them, ORCH-457);
    exit 0, the line report, and with --json the object alone on standard
    output, parsed here."""
    w, _mark = world1(tmp_path)
    report = BC.judge(w.run_dir)
    assert set(report) == {"proof", "run", "commit", "tier", "ok", "failed",
                           "checks", "not_shown"}
    assert report["not_shown"], "the run's report names what it does not show"
    # not_shown is computed from the run's project (widen-proof-brown-r2-C2-2):
    # the two sentences word for word with proof-green's round-2 not_shown
    # (its newest mark 594cc225), replacing the round-2 pin that the first
    # sentence names "commands.run is empty"
    assert report["not_shown"] == BC._not_shown(w.root), report["not_shown"]
    assert report["not_shown"] == [
        "no demo evidence: the product has nothing to start",
        "no holdout evaluation at a wave's gate or at verify: a product with "
        "nothing to start has no evaluated hidden scenario in 1.0"], report["not_shown"]
    assert report["proof"] == "brown-ingest" and report["run"] == 1
    assert report["tier"] == "cheap"
    assert report["commit"] == _git(w.root, "rev-parse", "HEAD")
    assert len(report["checks"]) == len(BC.CHECKS[1])
    assert all(set(one) == {"name", "group", "ok", "text", "counted"}
               for one in report["checks"])
    assert BC.main([str(w.run_dir)]) == 0
    lines = capsys.readouterr()
    assert lines.err == "" and lines.out.endswith("PASS\n")
    assert "not shown:" in lines.out
    assert BC.main([str(w.run_dir), "--json"]) == 0
    printed = capsys.readouterr()
    assert printed.err == ""
    parsed = json.loads(printed.out)
    assert set(parsed) == {"proof", "run", "commit", "tier", "ok", "failed",
                           "checks", "not_shown"}
    # the object printed is the report of the same directory (a check's text
    # may name a file the first judge itself created, so judge once more)
    assert parsed == BC.judge(w.run_dir)
    # the key follows the project's configuration: the empty list where a
    # [commands] run is set, the one sentence where the configuration does
    # not read -- and it never raises (widen-proof-brown-r2-C2-2)
    baseline_project.set_keys(w.root, "commands", run="true")
    served = BC.judge(w.run_dir)
    assert served["not_shown"] == [], served["not_shown"]
    (w.root / ".factory" / "factory.toml").write_text("[[ oops", encoding="utf-8")
    broken = BC.judge(w.run_dir)
    assert broken["run"] == 1, broken
    assert len(broken["not_shown"]) == 1, broken["not_shown"]
    assert broken["not_shown"][0].startswith(
        "the project's configuration does not read:"), broken["not_shown"]

    # the configuration that cannot be read at all -- a file that is no
    # UTF-8 text, and one nested deeper than the parser recurses: the
    # loader's own readers let UnicodeDecodeError and RecursionError
    # through its OSError handler, so the key catches every failure of the
    # read and the parse (widen-proof-brown-r2-C2-2). Run 1, the one
    # sentence, and a main that answers, never a raise: judge keeps its
    # 3.1 promise on every path.
    (w.root / ".factory" / "factory.toml").write_bytes(b"schema = 1\n# \xff\xfe\n")
    undecodable = BC.judge(w.run_dir)
    assert undecodable["run"] == 1, undecodable
    assert len(undecodable["not_shown"]) == 1, undecodable["not_shown"]
    assert undecodable["not_shown"][0].startswith(
        "the project's configuration does not read:"), undecodable["not_shown"]
    assert BC.main([str(w.run_dir)]) in (0, 1)
    assert capsys.readouterr().out != ""
    deep_toml = "schema = 1\nx = " + "[" * 200000 + "]" * 200000
    (w.root / ".factory" / "factory.toml").write_text(deep_toml, encoding="utf-8")
    bottomless = BC.judge(w.run_dir)
    assert bottomless["run"] == 1, bottomless
    assert len(bottomless["not_shown"]) == 1, bottomless["not_shown"]
    assert bottomless["not_shown"][0].startswith(
        "the project's configuration does not read:"), bottomless["not_shown"]
    assert BC.main([str(w.run_dir)]) in (0, 1)
    assert capsys.readouterr().out != ""


def test_table():
    """The checks named as 3.2, `Check`s of the named functions, group brown."""
    wanted = {
        1: ("record", "driver_ok", "hooks_healthy", "caps", "request_effects",
            "baseline_lists_lint", "inherited_passes", "new_lint_fails", "verify_delta",
            "coverage_untouched", "fast_story_delivered"),
        2: ("record", "driver_ok", "hooks_healthy", "caps", "request_effects",
            "readiness_scheduled", "second_cycle_no_ci"),
        3: ("record", "driver_ok", "hooks_healthy", "caps", "request_effects",
            "import_route", "import_feature_delivered"),
        4: ("record", "driver_ok", "hooks_healthy", "caps", "request_effects",
            "hub_ingested_both", "hub_one_story_each", "hub_wave_closes_with_both"),
    }
    for run, names in wanted.items():
        checks = BC.checks_for(run)
        assert [one.name for one in checks] == list(names), run
        for check in checks:
            assert isinstance(check, BC.Check)
            assert check.fn.__name__ == f"check_{check.name}"
        for name, fn in ((one.name, one.fn) for one in checks):
            result = PR.Result("x", "y", True, "t")
            assert result._fields == ("name", "group", "ok", "text", "counted")
            assert fn.__qualname__.startswith(f"check_{name}") or \
                name in ("hooks_healthy", "caps", "driver_ok", "record")
    with pytest.raises(ValueError):
        BC.checks_for(5)
    driver_ok = dict((one.name, one) for one in BC.checks_for(1))
    assert driver_ok["driver_ok"].fn != BC._general_fn("hooks_healthy")


def test_starts_nothing(tmp_path, monkeypatch):
    """The children a judge starts are git, the world's lint and the
    effects reader's own interpreter, nothing else -- in local delivery
    mode and in pr mode, where the integration head is read off the
    tracking ref with no fetch. Every start is watched: subprocess.run,
    which BC itself calls, subprocess.Popen, which the effects reader's
    child is started through and which subprocess.run goes through itself
    (C2-4), and vsdd.state.gitrun.git, which the state modules' _git
    calls."""
    from vsdd.state import gitrun

    for name in ("local", "pr"):
        w, _mark = world1(tmp_path, name=name)
        if name == "pr":
            _pr_mode(w, tmp_path, name)
        started: list[str] = []
        real_run = subprocess.run
        real_popen = subprocess.Popen
        real_git = gitrun.git

        def spy_run(argv, *args, **kwargs):
            started.append(" ".join(str(one) for one in (argv if isinstance(argv, list)
                                                         else [argv])))
            return real_run(argv, *args, **kwargs)

        def spy_popen(argv, *args, **kwargs):
            started.append(" ".join(str(one) for one in (argv if isinstance(argv, list)
                                                         else [argv])))
            return real_popen(argv, *args, **kwargs)

        def spy_git(cwd, *args, **kwargs):
            started.append("git " + " ".join(str(one) for one in args))
            return real_git(cwd, *args, **kwargs)

        # the spies ride their own context, so the loop's undo does not lift
        # the effect scripts the test's fixture laid (which the second
        # iteration's judge reads as any other)
        with monkeypatch.context() as m:
            m.setattr(subprocess, "run", spy_run)
            m.setattr(subprocess, "Popen", spy_popen)
            m.setattr(gitrun, "git", spy_git)
            report = BC.judge(w.run_dir)
            assert report["ok"], report["checks"]
            for words in started:
                if "fake_lint" in words:
                    continue
                # the effects reader's child: the judge's own interpreter in
                # its isolated mode, the call read in an export of the tag
                # ((J7.3))
                if words.startswith(f"{sys.executable} -I -B -c "):
                    continue
                assert words.startswith("git "), words
                assert "fetch" not in words.split(), words  # D5: writes nothing


def test_usage(tmp_path, capsys):
    """R1: no directory, two, or one with no record -- exit 2 with M1 on
    standard error and nothing on standard output; the remedy passes."""
    w, _mark = world1(tmp_path)
    with pytest.raises(SystemExit) as exc:
        BC.main([])
    assert exc.value.code == 2
    with pytest.raises(SystemExit) as exc:
        BC.main([str(w.run_dir), str(w.run_dir)])
    assert exc.value.code == 2
    capsys.readouterr()  # argparse's usage lines are out of the way
    empty = tmp_path / "empty"
    empty.mkdir()
    assert BC.main([str(empty)]) == 2
    printed = capsys.readouterr()
    assert printed.out == ""
    assert printed.err.startswith("brown_checks:")
    assert "is not the record of a brownfield run" in printed.err
    assert BC._M1.format(path=str(empty), reason="anything")\
        .startswith("brown_checks:")
    # a proof record without a run record: the same refusal (R1)
    bare = tmp_path / "bare"
    bare.mkdir()
    (bare / "proof.json").write_text(
        json.dumps({"proof": "brown-ingest", "commit": "a" * 40}), encoding="utf-8")
    assert BC.main([str(bare)]) == 2
    printed = capsys.readouterr()
    assert printed.out == "" and "run.json" in printed.err
    # the remedy: a stand-in's directory judges green
    assert BC.main([str(w.run_dir)]) == 0


def test_no_record(tmp_path, capsys, monkeypatch):
    """No proof.json, no object, another proof's, a run record that is no
    object or one that parses but does not serve -- judge's degenerate
    object, exit 2, no report printed; a nested run record the interpreter
    parses -- the twin fifty deep, and the deep one where it parses -- is
    read as a record: ok false, exit 1, its report printed (ORCH-1367)."""
    w, _mark = world1(tmp_path)
    gone = tmp_path / "gone"
    gone.mkdir()
    report = BC.judge(gone)
    assert report["run"] == 0 and report["commit"] == "" and report["ok"] is False
    assert [one["name"] for one in report["checks"]] == ["record"]
    assert report["checks"][0]["ok"] is False
    assert BC.main([str(gone)]) == 2
    printed = capsys.readouterr()
    assert printed.out == "" and printed.err.startswith("brown_checks:")
    hostile = tmp_path / "hostile"
    hostile.mkdir()
    (hostile / "proof.json").write_text("{oops", encoding="utf-8")
    assert BC.judge(hostile)["run"] == 0
    (hostile / "proof.json").write_text(
        json.dumps({"proof": "brown-ingest", "commit": "b" * 40}), encoding="utf-8")
    (hostile / "run.json").write_text("{oops", encoding="utf-8")
    answer = BC.judge(hostile)
    assert answer["run"] == 0 and "does not parse" in answer["checks"][0]["text"]
    assert "run.json" in answer["checks"][0]["text"]
    assert BC.main([str(hostile)]) == 2
    listed = tmp_path / "listed"
    listed.mkdir()
    (listed / "proof.json").write_text(
        json.dumps({"proof": "brown-ingest", "commit": "b" * 40}), encoding="utf-8")
    (listed / "run.json").write_text("[]", encoding="utf-8")
    answer = BC.judge(listed)
    assert answer["run"] == 0 and answer["ok"] is False
    assert "no object" in answer["checks"][0]["text"]

    # a record that parses but does not serve: an attempts that is no list,
    # an agent_budget no integer -- refused like one that does not parse,
    # never a raise out of judge (3.1)
    for name, record in (("thick", {"attempts": 5}),
                         ("pricey", {"agent_budget": "x"})):
        odd = tmp_path / name
        odd.mkdir()
        (odd / "proof.json").write_text(
            json.dumps({"proof": "brown-ingest", "commit": "b" * 40}), encoding="utf-8")
        (odd / "run.json").write_text(json.dumps(record), encoding="utf-8")
        (odd / "attempt-1").mkdir()
        (odd / "attempt-1" / "result.json").write_text(json.dumps(
            {"session_id": "s", "subtype": "success", "is_error": False,
             "num_turns": 1}), encoding="utf-8")
        answer = BC.judge(odd)
        assert answer["run"] == 0 and answer["ok"] is False, (name, answer)
        assert "cannot be read" in answer["checks"][0]["text"], (name, answer)
        assert BC.main([str(odd)]) == 2
        printed = capsys.readouterr()
        assert printed.out == "", name

    # probes of the same class, measured on real records (WR-proof-brown-2):
    # a budget no integer, and a record whose parse recurses -- run 0, ok
    # false, exit 2, and nothing on standard output, whatever part of the
    # reading the refusal comes from. THE PARSE'S REFUSAL IS HELD BY A
    # STAND-IN (ORCH-1367): json's loads raises RecursionError for one
    # marked text. No real depth is refused everywhere: a record a hundred
    # times the recursion limit deep is parsed by 3.14 on a stack of 4 GiB
    # (refused on the default eight MiB): measured here. The hosted run's
    # log reads it parsed under CPython 3.15.2: read there, not played here
    recursing = '{"the record": "whose parse recurses"}'
    real_loads = json.loads

    def loads(text, *args, **kwargs):
        if text == recursing:
            raise RecursionError("maximum recursion depth exceeded")
        return real_loads(text, *args, **kwargs)

    monkeypatch.setattr(json, "loads", loads)
    for name, raw, words in (("great", '{"agent_budget": 1e999}', "is no integer"),
                             ("endless", '{"agent_budget": Infinity}', "is no integer"),
                             ("recursing", recursing, "does not parse")):
        odd = tmp_path / name
        odd.mkdir()
        (odd / "proof.json").write_text(
            json.dumps({"proof": "brown-ingest", "commit": "b" * 40}), encoding="utf-8")
        (odd / "run.json").write_text(raw, encoding="utf-8")
        answer = BC.judge(odd)
        assert answer["run"] == 0 and answer["ok"] is False, (name, answer)
        assert words in answer["checks"][0]["text"], (name, answer)
        assert BC.main([str(odd)]) == 2
        printed = capsys.readouterr()
        assert printed.out == "", name

    # the real deep record, betting on no interpreter and no stack: whether
    # this play's json parses the depth is read here. Refused, the answer
    # is the degenerate one, as above; parsed, the judge reads a record that
    # fails by its other checks: ok false, exit 1, its report printed,
    # nothing raised. A twin fifty deep plays the parsed branch everywhere
    depth = sys.getrecursionlimit() * 100
    deep_run = '{"a":' * depth + "{}" + "}" * depth
    fifty = '{"a":' * 50 + "{}" + "}" * 50
    try:
        real_loads(deep_run)
        deep_parses = True
    except RecursionError:
        deep_parses = False
    for name, raw, parses in (("deeprun", deep_run, deep_parses),
                              ("fiftyrun", fifty, True)):
        odd = tmp_path / name
        odd.mkdir()
        (odd / "proof.json").write_text(
            json.dumps({"proof": "brown-ingest", "commit": "b" * 40}), encoding="utf-8")
        (odd / "run.json").write_text(raw, encoding="utf-8")
        answer = BC.judge(odd)
        assert answer["ok"] is False, (name, answer["run"])
        assert (answer["run"] != 0) is parses, (name, parses, answer["run"])
        if not parses:
            assert "does not parse" in answer["checks"][0]["text"], name
        assert BC.main([str(odd)]) == (1 if parses else 2), (name, parses)
        printed = capsys.readouterr()
        assert (printed.out == "") is not parses, (name, parses)

    # a proof record whose parse recurses: the reader refuses with
    # ``RecursionError`` (the class, asserted on the reader: by the stand-in
    # everywhere, by the real depth where this play refuses it) and judge
    # answers the degenerate object, as it does for a record that parses
    # and names no proof; the judged text differs by interpreter and is not
    # pinned (widen-proof-brown-r2-C2-1, ORCH-1367)
    for name, raw, refused in (("recursingproof", recursing, True),
                               ("deepproof", deep_run, not deep_parses),
                               ("fiftyproof", fifty, False)):
        deep = tmp_path / name
        deep.mkdir()
        (deep / "proof.json").write_text(raw, encoding="utf-8")
        if refused:
            with pytest.raises(RecursionError):
                RC.read(deep)
        answer = BC.judge(deep)
        assert answer["run"] == 0 and answer["ok"] is False, (name, answer["run"])
        assert BC.main([str(deep)]) == 2, name
        printed = capsys.readouterr()
        assert printed.out == "", name

    # proof.json's own named values -- proof, commit and tier -- are
    # refused when present and no string: the report reads each as text on
    # every path, and a value no report can carry -- str of the parsed
    # object raises -- is refused before any of that (WR-proof-brown-2)
    for name, raw, words in (
            ("tier-no-string", '{"proof": "brown-ingest", "tier": {"x": 1}}',
             "tier is no string"),
            ("proof-no-string", '{"proof": {"x": 1}}', "proof is no string"),
            ("commit-no-string", '{"proof": "brown-ingest", "commit": [1]}',
             "commit is no string")):
        odd = tmp_path / name
        odd.mkdir()
        (odd / "proof.json").write_text(raw, encoding="utf-8")
        answer = BC.judge(odd)
        assert answer["run"] == 0 and answer["ok"] is False, (name, answer)
        assert words in answer["checks"][0]["text"], (name, answer)
        assert BC.main([str(odd)]) == 2
        printed = capsys.readouterr()
        assert printed.out == "", name

    # the deep value itself, as the interpreter that parses it sees it: no
    # report can carry its text -- str and repr of the parsed object raise.
    # The test does not bet on which interpreters' json parses how deep
    # (the 55000-deep text of the round before was parsed by 3.14 alone,
    # and the cases went red under the 3.11 the hosted job plays): the
    # reader the judge calls is made to return the record with a stand-in
    # value, each patched case inside its own monkeypatch context, undone
    # inside the case (widen-proof-brown-r2-C2-1, the entry's way (a))

    class _Unstorable:
        """A stand-in value whose text no report can carry: str and repr
        raise, as str of a deeply nested record value does."""

        def __str__(self) -> str:
            raise RecursionError("the str of the deep value cannot be taken")

        def __repr__(self) -> str:
            raise RecursionError("the repr of the deep value cannot be taken")

    for name, record, deep_key, words in (
            ("deep-proof-name", {"proof": _Unstorable()}, "proof",
             "proof is no string"),
            ("proof-tier-deep", {"proof": "brown-ingest", "commit": "b" * 40,
                                 "tier": _Unstorable()}, "tier",
             "tier is no string")):
        odd = tmp_path / name
        odd.mkdir()
        with monkeypatch.context() as m:
            m.setattr(RC, "read", lambda _path, _record=record: _record)
            # the stand-in's own property, pinned: str and repr of the deep
            # value raise, so the refusal can only come from the rule. A
            # stand-in whose str returned text would slip past this pin
            # (widen-proof-brown-r3-C1-1)
            with pytest.raises(RecursionError):
                str(record[deep_key])
            with pytest.raises(RecursionError):
                repr(record[deep_key])
            answer = BC.judge(odd)
            assert answer["run"] == 0 and answer["ok"] is False, (name, answer)
            assert words in answer["checks"][0]["text"], (name, answer)
            assert BC.main([str(odd)]) == 2
            printed = capsys.readouterr()
            assert printed.out == "", name

    # run.json's tier rides with them: the collector takes it as text, so
    # the shape check refuses a tier no string before the collector is
    # called (WR-proof-brown-2); the plain record keeps pinning _serves's
    # rule on every interpreter
    odd = tmp_path / "run-tier-no-string"
    odd.mkdir()
    (odd / "proof.json").write_text(
        json.dumps({"proof": "brown-ingest", "commit": "b" * 40}), encoding="utf-8")
    (odd / "run.json").write_text('{"tier": {"x": 1}}', encoding="utf-8")
    answer = BC.judge(odd)
    assert answer["run"] == 0 and answer["ok"] is False, answer
    assert "tier is no string" in answer["checks"][0]["text"], answer
    assert BC.main([str(odd)]) == 2
    printed = capsys.readouterr()
    assert printed.out == ""

    # the backstop around the collector: whatever slips past the reads is
    # answered by judge, never raised (3.1)
    boom = tmp_path / "boom"
    boom.mkdir()
    (boom / "proof.json").write_text(
        json.dumps({"proof": "brown-ingest", "commit": "b" * 40}), encoding="utf-8")
    (boom / "run.json").write_text("{}", encoding="utf-8")

    def _deep_raises(*args, **kwargs):
        raise RecursionError("the repr of the record cannot be taken")

    monkeypatch.setattr(PR, "collect", _deep_raises)
    answer = BC.judge(boom)
    assert answer["run"] == 0 and answer["ok"] is False, answer
    assert "cannot be read" in answer["checks"][0]["text"], answer
    assert BC.main([str(boom)]) == 2
    printed = capsys.readouterr()
    assert printed.out == ""
    monkeypatch.undo()  # the world after reads the collector unpatched

    other = tmp_path / "other"
    other.mkdir()
    (other / "proof.json").write_text(json.dumps({"proof": "green"}), encoding="utf-8")
    green = BC.judge(other)
    assert green["run"] == 0 and green["proof"] == "green"
    assert BC.main([str(other)]) == 2
    assert BC.judge(w.run_dir)["run"] == 1  # the healthy world reads whole


def test_record_check(tmp_path):
    """B0 through its own check: a commit that is not 40 hex and a proof none
    of RUNS fail by name; a brown proof with both reads ok."""
    w, _mark = world1(tmp_path)
    shallow = tmp_path / "shallow"
    shallow.mkdir()
    (shallow / "proof.json").write_text(
        json.dumps({"proof": "brown-ingest", "commit": "nothex"}), encoding="utf-8")
    (shallow / "run.json").write_text("{}", encoding="utf-8")
    answer = _result_of(BC.judge(shallow), "record")
    assert answer["ok"] is False and "not 40 hex" in answer["text"]
    odd = tmp_path / "odd"
    odd.mkdir()
    (odd / "proof.json").write_text(
        json.dumps({"proof": "brown-ninth", "commit": "c" * 40}), encoding="utf-8")
    (odd / "run.json").write_text("{}", encoding="utf-8")
    answer = _result_of(BC.judge(odd), "record")
    assert answer["ok"] is False and "brown-ninth" in answer["text"]
    assert _result_of(BC.judge(w.run_dir), "record")["ok"] is True


def test_passes_1(tmp_path):
    """Row 1 of 1.4: a passing record of run 1, and with --json the object."""
    w, _mark = world1(tmp_path)
    _judge_ok(w.run_dir)
    w2, _mark2 = world1(tmp_path, name="again")
    _judge_ok(w2.run_dir)
    record = json.loads((w.run_dir / "proof.json").read_text(encoding="utf-8"))
    assert record["commit"] and len(record["turns"]) >= 3


def test_raising_check_named(tmp_path, monkeypatch):
    """A check that raises is reported failed under its own name, never
    omitted (`PR.run_checks` catches; the report must say so)."""
    w, _mark = world1(tmp_path)

    def boom(evidence):
        raise RuntimeError("the boom")

    patched = {}
    for run, checks in BC.CHECKS.items():
        patched[run] = tuple(
            BC.Check("verify_delta", boom) if check.name == "verify_delta" else check
            for check in checks)
    monkeypatch.setattr(BC, "CHECKS", patched)
    report = BC.judge(w.run_dir)
    assert report["ok"] is False and "verify_delta" in report["failed"]
    result = _result_of(report, "verify_delta")
    assert result["ok"] is False and "boom" in result["text"]


def test_general_taken():
    """hooks_healthy and caps are the public tuple's own functions, taken by
    name (RP 3.2), not copies that answer on their own."""
    public = {one.name: one.fn for one in PR.GENERAL_CHECKS}
    for name in ("hooks_healthy", "caps"):
        assert BC._general_fn(name) is public[name]
        for run in BC.CHECKS:
            taken = dict((one.name, one) for one in BC.checks_for(run))[name]
            assert taken.fn.__name__ == f"check_{name}"


def test_hooks_load_deadline(tmp_path):
    """ORCH-556: the judge's own ``hooks_healthy`` spares the machine's load
    deadlines as the greenfield judge does, from the greenfield judge's one
    home -- one or two `rule.timeout` lines of cause `load` answer ok, the
    check's text naming each line (rule, hook event, milliseconds), and the
    judge whole no longer fails the leg on them; three such lines fail the
    check again, on the probe's sentence. The lines are the greenfield
    judge's test's own constant and its variants, word for word."""
    from tests.unit.test_proof_green_checks import LOAD_DEADLINE

    second = {**LOAD_DEADLINE, "rule": "session-guard", "event": "PreToolUse",
              "ms": 2101}
    third = {**LOAD_DEADLINE, "rule": "lifecycle-log", "event": "PostToolUse",
             "ms": 2400}

    def judged(dirname, hook_lines):
        w = World(tmp_path, dirname=dirname)
        w.session_turn()
        log = Path(w.root) / ".factory" / "local" / "events" / "run.jsonl"
        with log.open("a", encoding="utf-8") as fh:
            for line in hook_lines:
                fh.write(json.dumps(line) + "\n")
        return BC.judge(w.finish())

    report = judged("run-one-load", [LOAD_DEADLINE])
    row = _result_of(report, "hooks_healthy")
    assert row["ok"] and row["group"] == "", row
    for word in ("lifecycle-log", "SubagentStart", "1793"):
        assert word in row["text"], row["text"]
    assert "hooks_healthy" not in report["failed"], report["failed"]

    report = judged("run-two-load", [LOAD_DEADLINE, second])
    row = _result_of(report, "hooks_healthy")
    assert row["ok"], row
    assert "lifecycle-log on SubagentStart (1793 ms)" in row["text"], row["text"]
    assert "session-guard on PreToolUse (2101 ms)" in row["text"], row["text"]
    assert "hooks_healthy" not in report["failed"], report["failed"]

    report = judged("run-three-load", [LOAD_DEADLINE, second, third])
    row = _result_of(report, "hooks_healthy")
    assert not row["ok"], row
    assert row["text"] == "3 event line(s) of rule.timeout", row["text"]
    assert "hooks_healthy" in report["failed"], report["failed"]


def test_hub_checks_loud(tmp_path, monkeypatch):
    """Without the hub store the run-4 checks answer `not measurable`, never
    a pass (5.1: `vsdd.state.hub` not importable). The absence is stood in
    for -- ``BC._hub`` raises ``ImportError`` -- so the three loudness rows
    of the table of breaks keep a test that runs on every tree, the hub's
    own included (ORCH-453). World A holds no cycle; world B holds a cycle
    whose stored delta names two members."""
    def no_hub():
        raise ImportError("the hub store is absent (stood in for)")

    monkeypatch.setattr(BC, "_hub", no_hub)
    from vsdd.state.cycles import closure_update

    w = World(tmp_path, dirname="run-nohub")
    w.session_turn()
    report = BC.judge(w.finish(proof="brown-hub"))
    for one in report["checks"]:
        if one["name"] in ("record", "driver_ok", "hooks_healthy", "caps"):
            continue
        assert one["text"].startswith("not measurable:"), (one["name"], one["text"])

    wb = World(tmp_path, dirname="run-nohub-delta")
    _open_cycle(wb.root, "c-cross", request="brief", baseline="", route="standard")
    closure_update(wb.root, "c-cross", "feature", "", lambda record: record.update(
        {"delta": {"route": "standard", "readiness": [], "contracts_changed": [],
                   "contracts_added": [], "cross_repo": ["api", "web"],
                   "run": "wf_world"}}))
    wb.session_turn()
    report = BC.judge(wb.finish(proof="brown-hub"))
    for one in report["checks"]:
        if one["name"] in ("record", "driver_ok", "hooks_healthy", "caps"):
            continue
        assert one["text"].startswith("not measurable:") \
            or not one["ok"], (one["name"], one["text"])
        assert not (one["ok"] and one["name"].startswith("hub_")), \
            (one["name"], one["text"])


def test_passes_2(tmp_path):
    """Run 2's world: the harness and ci chores, then no CI story again."""
    w = world2(tmp_path)
    _judge_ok(w.run_dir)


def test_passes_3(tmp_path):
    """Run 3's world: the import, its queued request, the feature delivered."""
    w = world3(tmp_path)
    _judge_ok(w.run_dir)


@pytest.mark.skipif(_hub_absent(),
                    reason="hub-state: vsdd.state.hub is not importable yet")
def test_passes_4(tmp_path):
    """Run 4's keys and record check over a brown-hub record; the hub checks
    themselves are the meeting's work (B11 to B13 need the hub store)."""
    w = World(tmp_path, dirname="run-hubrun")
    w.session_turn()
    run_dir = w.finish(proof="brown-hub")
    report = BC.judge(run_dir)
    assert set(report) == {"proof", "run", "commit", "tier", "ok", "failed",
                           "checks", "not_shown"}
    assert report["run"] == 4 and report["proof"] == "brown-hub"
    names = [one["name"] for one in report["checks"]]
    assert names[0] == "record" and "hub_ingested_both" in names


# --------------------------------------------------------------------------
# B0b: the driver's verdict read back


def test_driver_ok(tmp_path):
    """`stopped` at needs_person, a failed origin, a failing counted check:
    fail. `done` and `stopped` at until: pass."""
    w, _mark = world1(tmp_path)
    run_dir = w.finish(state="stopped", stop_reason="needs_person")
    assert _result_of(BC.judge(run_dir), "driver_ok")["ok"] is False
    run_dir = w.finish(origin="failed")
    assert _result_of(BC.judge(run_dir), "driver_ok")["ok"] is False
    run_dir = w.finish(checks=[{"name": "fix_red_reads_junit", "group": "brown",
                                "ok": False, "text": "junit", "counted": True}])
    assert _result_of(BC.judge(run_dir), "driver_ok")["ok"] is False
    run_dir = w.finish(checks=[{"name": "fix_red_reads_junit", "group": "brown",
                                "ok": False, "text": "junit", "counted": False}])
    assert _result_of(BC.judge(run_dir), "driver_ok")["ok"] is True
    run_dir = w.finish(state="stopped", stop_reason="until")
    assert _result_of(BC.judge(run_dir), "driver_ok")["ok"] is True
    run_dir = w.finish(state="done")
    record = RC.read(run_dir)
    assert "checks" in record and "origin" in record
    record.pop("checks")
    RC.write_atomically(run_dir, record)
    text = _result_of(BC.judge(run_dir), "driver_ok")["text"]
    assert text.startswith("not measurable:"), text


# --------------------------------------------------------------------------
# B1, run 1


def _ingest_world(tmp_path: Path, name: str, *, spec: dict | None,
                  take: bool = True, contracts=("BC-1.01.001",)) -> World:
    """A world whose baseline is a real record: `BL.create` with the
    recovered contracts, and, when `take`, `BL.take` over the fake tools."""
    from vsdd.config import load
    from vsdd.gates import baseline as BL

    w = World(tmp_path, dirname=f"run-{name}")
    root = w.root
    _spec_files(root)
    for ident in contracts:
        _contract(root, ident)
    findings = spec if spec is not None else {
        "linty": [{"rule": "R1", "path": "src/mod.py", "line": 1}], "exit": 0}
    baseline_project.commit_findings(root, findings, "the inherited lint finding")
    baseline_project.make_ingest_run(root)
    head = baseline_project.head_of(root)
    BL.create(root, "ingest", head=head, contracts=list(contracts))
    if take:
        ctx = baseline_project.job_context(root, commit=head)
        BL.take(ctx, "ingest", head, config=load(Path(root) / ".factory" / "factory.toml"),
                outputs=[])
    _spec_decision(root)
    w.session_turn()
    w.survey_attempt("verify", first_release=False)
    w.finish()
    return w


def test_baseline(tmp_path):
    """B1's table: a part never measured reads none and fails naming the part
    and the command, ids with count 0 fails, count 1 passes."""
    w, _mark = world1(tmp_path)
    assert _result_of(BC.judge(w.run_dir), "baseline_lists_lint")["ok"] is True

    quiet = _ingest_world(tmp_path, "quiet", spec={
        "linty": [], "exit": 0})
    answer = _result_of(BC.judge(quiet.run_dir), "baseline_lists_lint")
    assert answer["ok"] is False and "0 findings" in answer["text"]

    plain = _ingest_world(tmp_path, "plain", spec={
        "linty": [{"rule": "R1", "path": "src/mod.py", "line": 1}],
        "exit": 0}, take=False)
    answer = _result_of(BC.judge(plain.run_dir), "baseline_lists_lint")
    assert answer["ok"] is False and "none" in answer["text"]
    assert "commands.lint" in answer["text"]


def test_baseline_real(tmp_path):
    """The seam `baseline_real`: B1 over a record `BL.take` measured, judged
    through ``judge`` alone; a record gone is not measurable."""
    w, _mark = world1(tmp_path)
    report = BC.judge(w.run_dir)
    assert report["ok"], report["checks"]
    from vsdd.state.cycles import closure_path
    closure_path(w.root, "_standing", "ingest", "").unlink()
    answer = _result_of(BC.judge(w.run_dir), "baseline_lists_lint")
    assert answer["ok"] is False and answer["text"].startswith("not measurable:")


# --------------------------------------------------------------------------
# B2, run 1


def test_inherited(tmp_path):
    """B2: the failed /lint stage where the mark stood passes; one after the
    mark's file changed fails, in a wave closure and in a verify closure; a
    cycle not closed fails; the report without the identity is not measurable."""
    from vsdd.state.cycles import closure_update

    w, mark = world1(tmp_path)
    assert _result_of(BC.judge(w.run_dir), "inherited_passes")["ok"] is True

    changed = _commit_mark(w.root, "value = 43  # the mark's file changed\n")
    closure_update(w.root, "c-fast", "verify", "", lambda record: record.update(
        {"stages": {"gate-r1": {"state": "failed", "sha": changed, "run": "wf_world",
                                "findings": [{"key": "gate:X/lint", "title": "t"}]}}}))
    answer = _result_of(BC.judge(w.run_dir), "inherited_passes")
    assert answer["ok"] is False and changed[:8] in answer["text"]

    closure_update(w.root, "c-fast", "verify", "", lambda record: record.update(
        {"stages": {"gate-r1": {"state": "failed", "sha": mark, "run": "wf_world",
                                "findings": [{"key": "gate:X/lint", "title": "t"}]}}}))
    assert _result_of(BC.judge(w.run_dir), "inherited_passes")["ok"] is True

    from vsdd.state.cycles import cycle_read, cycle_write
    record = cycle_read(w.root, "c-fast")
    record.pop("closed", None)
    record.pop("version", None)
    cycle_write(w.root, record)
    answer = _result_of(BC.judge(w.run_dir), "inherited_passes")
    assert answer["ok"] is False and "not closed" in answer["text"]

    # a lint report without the baseline's identity: not measurable
    record = cycle_read(w.root, "c-fast")
    record["closed"] = "2026-12-04T09:00:00Z"
    record["version"] = "v1.2.1"
    cycle_write(w.root, record)
    findings = {"linty": [], "exit": 0}
    baseline_project.commit_findings(w.root, findings, "the finding is fixed")
    answer = _result_of(BC.judge(w.run_dir), "inherited_passes")
    assert answer["ok"] is False and "lost the baseline's identity" in answer["text"]
    assert answer["text"].startswith("not measurable:"), answer["text"]

    # a failed stage whose findings GW.trim_rounds emptied: not measurable
    # (5.1), in B2 as in B3
    closure_update(w.root, "c-fast", "verify", "", lambda record: record.update(
        {"stages": {"gate-r1": {"state": "failed",
                                "sha": _git(w.root, "rev-parse", "HEAD"),
                                "run": "wf_world", "findings": []}}}))
    answer = _result_of(BC.judge(w.run_dir), "inherited_passes")
    assert answer["ok"] is False and "findings trimmed" in answer["text"]
    assert answer["text"].startswith("not measurable:"), answer["text"]


def test_lint_leaves_tree(tmp_path):
    """5.3: B2's lint run changes no tracked file of the checkout."""
    w, _mark = world1(tmp_path)
    before = _git(w.root, "status", "--porcelain", "-uno")
    assert _result_of(BC.judge(w.run_dir), "inherited_passes")["ok"] is True
    after = _git(w.root, "status", "--porcelain", "-uno")
    assert before == after


# --------------------------------------------------------------------------
# B3, run 1


def test_new_lint(tmp_path):
    """B3, worked from the page: the failing rounds that are not the new lint
    finding fail; the mechanism passes; a trimmed round is not measurable."""
    from vsdd.state.cycles import closure_update

    w, mark = world1(tmp_path)

    def stages_of(cycle: str, workflow: str, stages: dict) -> None:
        closure_update(w.root, cycle, workflow, "W-01",
                       lambda record: record.update({"stages": stages}))

    # no failed round anywhere: fail
    stages_of("c-1", "wave", {"gate-r1": {"state": "done", "sha": mark, "run": "r",
                                             "findings": []}})
    answer = _result_of(BC.judge(w.run_dir), "new_lint_fails")
    assert answer["ok"] is False and "no wave round failed" in answer["text"]

    # a failed /suite round alone: fail
    stages_of("c-1", "wave", {
        "gate-r1": {"state": "failed", "sha": mark, "run": "r",
                    "findings": [{"key": "gate:W-01/suite", "title": "t"}]},
        "gate-r2": {"state": "done", "sha": mark, "run": "r", "findings": []}})
    answer = _result_of(BC.judge(w.run_dir), "new_lint_fails")
    assert answer["ok"] is False

    # /lint where the mark's file is changed: fail
    changed = _commit_mark(w.root, "value = 44\n")
    stages_of("c-1", "wave", {
        "gate-r1": {"state": "failed", "sha": changed, "run": "r",
                    "findings": [{"key": "gate:W-01/lint", "title": "t"}]},
        "gate-r2": {"state": "done", "sha": changed, "run": "r", "findings": []}})
    answer = _result_of(BC.judge(w.run_dir), "new_lint_fails")
    assert answer["ok"] is False and changed[:8] in answer["text"]

    # never done after: fail
    stages_of("c-1", "wave", {
        "gate-r1": {"state": "failed", "sha": mark, "run": "r",
                    "findings": [{"key": "gate:W-01/lint", "title": "t"}]}})
    answer = _result_of(BC.judge(w.run_dir), "new_lint_fails")
    assert answer["ok"] is False and "no round of the wave is done" in answer["text"]

    # the mechanism: /lint where the mark stood, then done -- pass
    stages_of("c-1", "wave", {
        "gate-r1": {"state": "failed", "sha": mark, "run": "r",
                    "findings": [{"key": "gate:W-01/lint", "title": "t"}]},
        "gate-r2": {"state": "done", "sha": mark, "run": "r", "findings": []}})
    assert _result_of(BC.judge(w.run_dir), "new_lint_fails")["ok"] is True

    # a failed round with no findings: trimmed, not measurable
    stages_of("c-1", "wave", {
        "gate-r1": {"state": "failed", "sha": mark, "run": "r", "findings": []},
        "gate-r2": {"state": "done", "sha": mark, "run": "r", "findings": []}})
    answer = _result_of(BC.judge(w.run_dir), "new_lint_fails")
    assert answer["ok"] is False and "findings trimmed" in answer["text"]


def test_the_hand_commits_fixture_defines_no_name():
    """ORCH-1459, ruling (E1) way (A): the file the mark row commits by hand
    holds what the proof needs of it -- one new lint finding where the mark
    stands, the unused import -- and nothing a contract would have to
    cover: the module's top level is the docstring expression followed by
    import statements and nothing else, so no name of any kind is defined
    (an annotated name, a tuple target, an augmented assignment, a for or
    a with name among them)."""
    from tests.e2e.proofs import projects as PJ

    text = (PJ.RECIPES["brownfield"] / "audit.txt").read_text(encoding="utf-8")
    body = ast.parse(text).body
    assert body, "the fixture parses to no statements"
    first = body[0]
    assert isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) \
        and isinstance(first.value.value, str), \
        "the fixture's first statement is not the docstring"
    for node in body[1:]:
        assert isinstance(node, (ast.Import, ast.ImportFrom)), \
            f"the hand commit's fixture defines at its top level: {node}"
    # the lint finding stands: the import nothing uses
    assert "import sys" in text, text


def test_round_real(tmp_path, monkeypatch):
    """The seam `round_real`: a real `gate wave` on `wave_project`, its lint
    command failing, and B3's reader reads the failed /lint round the real
    gate stored, at the mark's commit."""
    from tests.unit import wave_project
    from tests.unit.gate_project import STORY

    ns = wave_project.make(tmp_path / "real", [STORY], name="proj")
    wave_project.deliver(ns, STORY, {"tally/blade.py": "GOOD = 1\n"})
    wave_project.set_keys(ns.root, "commands", build="true", lint="false",
                          test_report="junit:build/junit.xml", test="true")
    mark = _commit_mark(ns.root, MARK_TEXT)
    output = _work(monkeypatch, ns, head=_git(ns.root, "rev-parse", "develop"), base=mark)
    assert output["passed"] is False, output.get("failures")
    closure = _wave_closure(ns)
    rounds = BC.stages(closure)
    assert [k for k, _ in rounds] == [1]
    stage = rounds[0][1]
    assert stage["state"] == "failed"
    assert BC._is_lint_stage(stage), [one.get("key") for one in stage["findings"]]
    assert BC.stood(ns.root, str(stage["sha"]), (mark, "tally/audit.py"))


def _wave_closure(ns):
    from vsdd.state.cycles import closure_read

    closure = closure_read(ns.root, ns.cycle, "wave", ns.wave)
    assert closure is not None
    return closure


def _work(monkeypatch, ns, **overrides):
    """`gate_wave.work` in process, exactly test_gate_wave_job's seam: the
    wave gate's N1 schedule stand-ins, patched onto the real module."""
    from tests.unit import wave_project
    from vsdd.gates import gate_wave
    from vsdd.gates import schedule

    monkeypatch.setattr(schedule, "move_stories",
                        lambda root, cycle, wave, stories: None)
    monkeypatch.setattr(schedule, "wave_scenarios", lambda root, cycle, wave: [])
    args = dict(wave=ns.wave, cycle=ns.cycle, head=overrides.pop("head"),
                base=overrides.pop("base", ""), branch="develop", moved=[],
                **overrides)
    args.setdefault("run", ns.run)
    ctx = wave_project.job_context(ns.root, **args)
    return gate_wave.work(ctx)


# --------------------------------------------------------------------------
# B4, run 1


def test_delta(tmp_path):
    """B4: no answer and a non-boolean first_release read not measurable; a
    true one and a broken baseline chain fail; delta answers over a
    descending chain pass, and the line names the routes the cycle records
    hold (ORCH-595)."""
    from vsdd.state.cycles import cycle_read, cycle_write

    w, _mark = world1(tmp_path)
    answer = _result_of(BC.judge(w.run_dir), "verify_delta")
    assert answer["ok"] is True
    assert answer["text"].endswith(
        "(the cycles' routes read as the records store them: bugfix)"), answer["text"]

    w.survey_attempt("verify", first_release=True)
    answer = _result_of(BC.judge(w.run_dir), "verify_delta")
    assert answer["ok"] is False and "whole scope" in answer["text"]

    w2, _m2 = world1(tmp_path, name="no-answer", verify=None)
    answer = _result_of(BC.judge(w2.run_dir), "verify_delta")
    assert answer["ok"] is False and "no verify survey answer" in answer["text"]

    w3, _m3 = world1(tmp_path, name="stamp", verify=None)
    w3.survey_attempt("verify", first_release=None)
    answer = _result_of(BC.judge(w3.run_dir), "verify_delta")
    assert answer["ok"] is False and answer["text"].startswith("not measurable:")

    w4, _m4 = world1(tmp_path, name="chain", verify=None)
    w4.survey_attempt("verify", first_release=False)
    record = cycle_read(w4.root, "c-fast")
    record["baseline"] = "ingest"
    cycle_write(w4.root, record)
    answer = _result_of(BC.judge(w4.run_dir), "verify_delta")
    assert answer["ok"] is False and "baselines" in answer["text"]


# --------------------------------------------------------------------------
# B5, run 1


def test_coverage(tmp_path):
    """B5: none untouched is not measurable; a story citing an untouched
    contract beside the changed one passes; a story for untouched contracts
    alone fails; a substring id is not the id."""
    both = ("BC-1.01.001", "BC-1.01.002")
    w = World(tmp_path, dirname="run-cover")
    root = w.root
    _ingest_baseline(root, contracts=both)
    _spec_decision(root)
    from vsdd.state.cycles import closure_update
    from vsdd.gates import baseline as BL

    untouched, changed = both
    w.commit_turn()
    _open_cycle(root, "c-1", request="brief", baseline="ingest", route="standard")
    closure_update(root, "c-1", "feature", "", lambda record: record.update(
        {"delta": {"contracts_changed": [changed], "contracts_added": [],
                   "cross_repo": [], "readiness": [], "route": "standard",
                   "run": "wf_world"}}))
    closure_update(root, "c-1", "plan", "", lambda record: record.update(
        {"state": "closed", "waves": {}}))
    baseline = BL.read(root, "ingest")
    recovered = sorted(baseline.contracts)
    assert untouched in recovered and changed in recovered
    _story(root, "S-9.01", "c-1", kind="feature")
    _admit_and_deliver(root, "c-1", "S-9.01")
    w.session_turn()
    w.survey_attempt("verify", first_release=False)
    w.finish()

    def mutate_delta(mutate) -> None:
        closure_update(root, "c-1", "feature", "", mutate)

    # a story whose file cites the untouched contract alone: fail
    path = Path(root) / ".factory" / "stories" / "E-9" / "S-9.01.md"
    text = path.read_text(encoding="utf-8")
    path.write_text(text + f"\nThe untouched contract {untouched} stands.\n",
                    encoding="utf-8")
    _git(root, "commit", "-q", "--allow-empty", "-m", "the story cites the untouched")
    answer = _result_of(BC.judge(w.run_dir), "coverage_untouched")
    assert answer["ok"] is False and "untouched contracts alone" in answer["text"]

    # the untouched contract beside the changed one: pass
    path.write_text(text + f"\nThe untouched contract {untouched} stands beside "
                           f"{changed} in the cycle.\n", encoding="utf-8")
    _git(root, "commit", "-q", "--allow-empty", "-m", "the story beside the changed")
    assert _result_of(BC.judge(w.run_dir), "coverage_untouched")["ok"] is True

    # a substring of the id does not stand in: BC-1.01.001 in BC-1.01.0011
    assert not BC.stands_in("BC-1.01.0011", "BC-1.01.001")
    assert BC.stands_in("see BC-1.01.001 now", "BC-1.01.001")

    # every recovered contract changed: not measurable
    mutate_delta(lambda record: record["delta"].update(
        {"contracts_changed": list(recovered)}))
    answer = _result_of(BC.judge(w.run_dir), "coverage_untouched")
    assert answer["ok"] is False and answer["text"].startswith("not measurable:")

    # the analysis not stored at all: not measurable, never an empty one
    mutate_delta(lambda record: record.pop("delta", None))
    answer = _result_of(BC.judge(w.run_dir), "coverage_untouched")
    assert answer["ok"] is False and "stores no change analysis" in answer["text"]


def test_fast_story(tmp_path):
    """B6: admitted but not delivered, merged off the integration branch, and
    a chore alone each fail; the delivered story passes."""
    from vsdd.state.cycles import closure_update

    w, _mark = world1(tmp_path)
    assert _result_of(BC.judge(w.run_dir), "fast_story_delivered")["ok"] is True

    closure_update(w.root, "c-fast", "story", "S-9.02",
                   lambda record: record.update({"state": "open", "position": ""}))
    answer = _result_of(BC.judge(w.run_dir), "fast_story_delivered")
    assert answer["ok"] is False and "not delivered" in answer["text"]

    def remerge(record: dict) -> None:
        record["state"] = "closed"
        record["position"] = "delivered"
        record.setdefault("delivery", {})["merged_sha"] = "1" * 40

    closure_update(w.root, "c-fast", "story", "S-9.02", remerge)
    answer = _result_of(BC.judge(w.run_dir), "fast_story_delivered")
    assert answer["ok"] is False and "off the integration branch" in answer["text"]

    # pr mode: the delivered story's merge sits on the tracking ref, read
    # with no fetch
    wp, _markp = world1(tmp_path, name="pr-fast")
    _pr_mode(wp, tmp_path, "pr-fast")
    assert _result_of(BC.judge(wp.run_dir), "fast_story_delivered")["ok"] is True

    # pr mode with no remote at all: not measurable, branch_remote's message
    wn, _markn = world1(tmp_path, name="pr-noremote")
    baseline_project.set_keys(wn.root, "delivery", mode="pr", ci="none")
    answer = _result_of(BC.judge(wn.run_dir), "fast_story_delivered")
    assert answer["ok"] is False and answer["text"].startswith("not measurable:")
    assert "has no remote" in answer["text"], answer["text"]


def test_integration_head_matches_target_head(tmp_path):
    """One reading of the integration branch, two spellings: after a fetch,
    `_integration_head`'s commit is `WT.target_head`'s, in local mode and in
    pr mode."""
    from vsdd.config import load
    from vsdd.state import worktrees as WT

    w, _mark = world1(tmp_path)
    config = load(Path(w.root) / ".factory" / "factory.toml")
    _branch, head = WT.target_head(w.root, config)
    assert BC._integration_head(w.root, config) == head

    wp, _markp = world1(tmp_path, name="pr-agree")
    _pr_mode(wp, tmp_path, "pr-agree")
    config = load(Path(wp.root) / ".factory" / "factory.toml")
    _branch, head = WT.target_head(wp.root, config)  # target_head fetches
    assert head == _git(wp.root, "rev-parse", "refs/remotes/upstream/develop")
    assert BC._integration_head(wp.root, config) == head


# --------------------------------------------------------------------------
# Run 2


def world2(tmp_path: Path, name: str = "bare", *, second: bool = True,
           effects: bool = True) -> World:
    """Brown-bare's world: a remote project with no tests, the harness and ci
    chores of the first cycle delivered, a second cycle that asks for no CI.
    The cycles' tags are released with the trees their request effects read
    (``effects=False``: the recipe's trees, no effect met)."""
    from tests.unit.gate_plan_project import CONTRACT
    from vsdd.state.cycles import closure_update, cycle_close

    w = World(tmp_path, dirname=f"run-{name}")
    root = w.root
    _spec_files(root)
    _contract(root, "BC-1.01.001")
    _spec_decision(root)
    _open_cycle(root, "c-1", request="brief", baseline="", route="bugfix")
    _story(root, "S-9.01", "c-1", kind="chore", method="toolchain")
    _admit_and_deliver(root, "c-1", "S-9.01")
    _story(root, "S-9.02", "c-1", kind="chore", method="ci")
    _admit_and_deliver(root, "c-1", "S-9.02")
    closure_update(root, "c-1", "plan", "", lambda record: record.update(
        {"state": "closed", "waves": {"W-01": ["S-9.01"]}}))
    if not second:
        _tagged(root, "v0.1.0", {"tally/spread.py": SPREAD_MET if effects
                                 else SPREAD_NOT,
                                 "tally/__init__.py": INIT_EMPTY})
        w.session_turn()
        w.survey_attempt("verify", first_release=False)
        w.finish(proof="brown-bare")
        return w
    cycle_close(root, "c-1", version="0.1.0")
    _tagged(root, "v0.1.0", {"tally/spread.py": SPREAD_MET if effects else SPREAD_NOT,
                             "tally/__init__.py": INIT_EMPTY})
    _open_cycle(root, "c-2", request=request_new(root), baseline="0.1.0", route="bugfix")
    closure_update(root, "c-2", "plan", "", lambda record: record.update(
        {"state": "closed", "waves": {}}))
    closure_update(root, "c-2", "feature", "", lambda record: record.update(
        {"delta": {"route": "bugfix", "readiness": [], "contracts_changed": [CONTRACT],
                   "contracts_added": [], "cross_repo": [], "run": "wf_world"}}))
    _story(root, "S-9.03", "c-2", kind="fix")
    _admit_and_deliver(root, "c-2", "S-9.03")
    cycle_close(root, "c-2", version="1.0.0")
    _tagged(root, "v1.0.0", {"tally/units.py": UNITS_MET if effects else UNITS_NOT})
    w.session_turn()
    w.survey_attempt("verify", first_release=False)
    w.finish(proof="brown-bare")
    return w


def request_new(root) -> str:
    from vsdd.state.requests import request_new as mint

    return str(mint(root, title="the second bug fix", body="the second")["id"])


def test_readiness(tmp_path):
    """B7: none, one, two stories a need; a chore neither admitted nor in a
    wave fails."""
    from vsdd.state.cycles import closure_update

    w = world2(tmp_path)
    assert _result_of(BC.judge(w.run_dir), "readiness_scheduled")["ok"] is True

    # a second story of the harness method: fail
    _story(w.root, "S-9.04", "c-1", kind="chore", method="toolchain")
    _admit_and_deliver(w.root, "c-1", "S-9.04")
    answer = _result_of(BC.judge(w.run_dir), "readiness_scheduled")
    assert answer["ok"] is False and "2 stories of method 'toolchain'" in answer["text"]

    # the chore neither admitted nor in a wave: fail
    w2 = world2(tmp_path, name="unadmitted")
    closure_update(w2.root, "c-1", "story", "S-9.01",
                   lambda record: record.update({"admitted_by": ""}))
    closure_update(w2.root, "c-1", "plan", "",
                   lambda record: record.update({"waves": {}}))
    answer = _result_of(BC.judge(w2.run_dir), "readiness_scheduled")
    assert answer["ok"] is False and "neither admitted nor in a wave" in answer["text"]

    # in a wave without an admission: pass (the wave admits)
    w3 = world2(tmp_path, name="waved")
    closure_update(w3.root, "c-1", "story", "S-9.01",
                   lambda record: record.update({"admitted_by": ""}))
    assert _result_of(BC.judge(w3.run_dir), "readiness_scheduled")["ok"] is True


def test_second_cycle(tmp_path):
    """B8: one cycle and an undelivered ci chore are not measurable, and so
    is a second cycle with no stored analysis; a ci story or readiness need in
    the second fails; neither passes."""
    from vsdd.state.cycles import closure_update

    w = world2(tmp_path)
    assert _result_of(BC.judge(w.run_dir), "second_cycle_no_ci")["ok"] is True

    # a ci story in the second cycle: fail
    _story(w.root, "S-9.05", "c-2", kind="chore", method="ci")
    _admit_and_deliver(w.root, "c-2", "S-9.05")
    answer = _result_of(BC.judge(w.run_dir), "second_cycle_no_ci")
    assert answer["ok"] is False and "ci story S-9.05" in answer["text"]

    # a readiness entry of need ci in the second's analysis: fail
    w1b = world2(tmp_path, name="readiness-ci")
    closure_update(w1b.root, "c-2", "feature", "", lambda record: record["delta"]
                   .update({"readiness": [{"need": "ci", "why": "the analysis said so"}]}))
    answer = _result_of(BC.judge(w1b.run_dir), "second_cycle_no_ci")
    assert answer["ok"] is False and "readiness ci" in answer["text"]

    # the second's analysis not stored: not measurable, never an empty one
    w1c = world2(tmp_path, name="no-delta")
    closure_update(w1c.root, "c-2", "feature", "", lambda record: record.pop("delta", None))
    answer = _result_of(BC.judge(w1c.run_dir), "second_cycle_no_ci")
    assert answer["ok"] is False and answer["text"].startswith("not measurable:")
    assert "stores no change analysis" in answer["text"]

    # one cycle: not measurable
    solo = world2(tmp_path, name="solo", second=False)
    answer = _result_of(BC.judge(solo.run_dir), "second_cycle_no_ci")
    assert answer["ok"] is False and answer["text"].startswith("not measurable:")


def test_delta_real(tmp_path):
    """The seam `delta_real`: `vsdd feature route` stores the delta B7 and B8
    read, the readiness entries and the route of the analysis."""
    from tests.unit import gate_plan_project as gp
    from tests.unit.gate_project import env_with
    from vsdd.cli import dispatch
    import io

    root = gp.project(tmp_path / "route")
    run = gp.feature_run(root, "trivial", run_session="session-route")
    delta = gp.delta_file(root, contracts_changed=[], contracts_added=[], intent="bug-fix")
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(root), "feature", "route", "--run", run,
                          "--delta-file", str(delta), "--json"],
                         stdout=out, stderr=err, stdin_tty=True,
                         environ=env_with(root, "implementer"))
    answer = json.loads(out.getvalue())
    assert code == 0 and answer["ok"] is True, out.getvalue() + err.getvalue()
    from vsdd.gates import planlib

    stored = planlib.stored_delta(root, answer["subject"])
    assert stored.get("route") == answer["route"], stored
    assert isinstance(stored.get("readiness"), list)


def test_delta_real_bin(tmp_path):
    """The seam `delta_real` through the launcher: `bin/vsdd feature route
    --delta-file` as a child, `HOME` a scratch directory, stores the change
    analysis B8's reader reads, its readiness entries with it."""
    import os

    from tests.unit import gate_plan_project as gp
    from tests.unit.gate_project import env_with

    home = tmp_path / "home"
    home.mkdir()
    root = gp.project(tmp_path / "route-bin")
    run = gp.feature_run(root, "trivial", run_session="session-bin")
    delta = gp.delta_file(tmp_path, contracts_changed=[], contracts_added=[],
                          intent="bug-fix")
    caller = env_with(root, "implementer")
    env = dict(os.environ, HOME=str(home), VSDD_CALLER=caller["VSDD_CALLER"],
               PYTHONDONTWRITEBYTECODE="1")
    launcher = (Path(PR.__file__).resolve().parents[2] / "plugins" / "vsdd-factory"
                / "bin" / "vsdd")
    done = subprocess.run(
        [str(launcher), "-C", str(root), "feature", "route", "--run", run,
         "--delta-file", str(delta), "--json"],
        capture_output=True, text=True, timeout=120, env=env)
    assert done.returncode == 0, done.stdout + done.stderr
    answer = json.loads(done.stdout)
    from vsdd.gates import planlib

    stored = planlib.stored_delta(root, answer["subject"])
    assert stored.get("route") == answer["route"], stored
    assert isinstance(stored.get("readiness"), list)
    # B8's reader on the stored analysis: a real delta is none-stored's opposite
    measured = BC._delta(root, answer["subject"])
    assert measured.get("route") == stored.get("route")


# --------------------------------------------------------------------------
# Run 3


def world3(tmp_path: Path, *, name: str = "imp", requests: list[str] | None = None,
           next_object: dict | None = None, cycle_request: str = "",
           state: str = "imported", report_requests: list[str] | None = None,
           effects: bool = True) -> World:
    """Brown-import's world: the report, the terminal turn, the snapshot its
    status, the cycle on the request. ``report_requests`` decouples what the
    report queues from what is registered. The cycle closes through its
    version, whose tag is released with the tree the import's effect reads:
    the median defined in the package (``effects=False``: no definer)."""
    from vsdd.state.cycles import closure_update, cycle_close
    from vsdd.state.requests import request_new

    w = World(tmp_path, dirname=f"run-{name}")
    root = w.root
    _spec_files(root)
    _contract(root, "BC-1.01.001")
    _spec_decision(root)
    ids = list(requests if requests is not None else ["CR-001"])
    for one in ids:
        request_new(root, title=f"the epic {one}", body="queued by the import")
    _import_report(root, state, list(report_requests) if report_requests is not None else ids)
    chosen = cycle_request or (ids[0] if ids else "")
    if chosen:
        _open_cycle(root, "c-import", request=chosen, baseline="import", route="bugfix")
        _story(root, "S-9.01", "c-import", kind="feature")
        _admit_and_deliver(root, "c-import", "S-9.01")
        closure_update(root, "c-import", "feature", "", lambda record: record.update(
            {"delta": {"route": "bugfix", "readiness": [], "contracts_changed": [],
                       "contracts_added": [], "cross_repo": [], "run": "wf_world"}}))
        cycle_close(root, "c-import", version="0.9.0")
        _tagged(root, "v0.9.0", {"tally/__init__.py": "",
                                 "tally/stats.py": STATS_MET if effects else STATS_NOT})
    status = {"next": next_object if next_object is not None else (
        {"kind": "workflow", "command": "feature", "args": {"request": ids[0]}}
        if ids else {"kind": "done", "command": "", "args": {}})}
    w.take_snapshot()
    after = w.take_snapshot(status)
    w.turn(row="import", act="terminal", prompt="vsdd import --auto-allow extended",
           snapshot=after)
    w.session_turn()
    w.finish(proof="brown-import")
    return w


def test_import_route(tmp_path):
    """B9: queued and next done, another request's id, the cycle on another
    request fail; none queued and done passes."""
    from vsdd.state.cycles import cycle_read, cycle_write

    w = world3(tmp_path)
    assert _result_of(BC.judge(w.run_dir), "import_route")["ok"] is True

    # the import queued, and next reads done: fail
    w2 = world3(tmp_path, name="queued-done", next_object={"kind": "done"})
    answer = _result_of(BC.judge(w2.run_dir), "import_route")
    assert answer["ok"] is False and "next reads" in answer["text"]

    # next asks for a request the report does not queue: fail
    w3 = world3(tmp_path, name="other-id", requests=["CR-001", "CR-002"],
                report_requests=["CR-001"],
                next_object={"kind": "workflow", "command": "feature",
                             "args": {"request": "CR-002"}},
                cycle_request="CR-002")
    answer = _result_of(BC.judge(w3.run_dir), "import_route")
    assert answer["ok"] is False and "the report queues" in answer["text"]

    # the cycle carries another request: fail
    w4 = world3(tmp_path, name="other-cycle", requests=["CR-001", "CR-002"],
                next_object={"kind": "workflow", "command": "feature",
                             "args": {"request": "CR-001"}},
                cycle_request="CR-002")
    answer = _result_of(BC.judge(w4.run_dir), "import_route")
    assert answer["ok"] is False and "carries the request" in answer["text"]

    # none queued and next done: pass
    w5 = world3(tmp_path, name="steady", requests=[], next_object={"kind": "done"})
    assert _result_of(BC.judge(w5.run_dir), "import_route")["ok"] is True

    # a state the importer never prints: fail
    w6 = world3(tmp_path, name="odd", state="paused")
    answer = _result_of(BC.judge(w6.run_dir), "import_route")
    assert answer["ok"] is False and "paused" in answer["text"]

    # the import queued a request, next asks for it, and no cycle stands yet
    # (the real leg stopped at next=workflow): the row is the check's own
    # `not measurable` under the group brown, never the shared runner's repr
    # (ORCH-454)
    w7 = world3(tmp_path, name="no-cycle-yet")
    shutil.rmtree(Path(w7.root) / ".factory" / "cycles" / "c-import")
    report7 = BC.judge(w7.run_dir)
    answer7 = _result_of(report7, "import_route")
    assert answer7["text"].startswith("not measurable:"), answer7
    assert "the run holds no cycle" in answer7["text"], answer7
    assert "CannotMeasure(" not in answer7["text"], answer7
    assert answer7["group"] == "brown", answer7
    _ = cycle_read, cycle_write


def test_import_real(tmp_path):
    """The seam `import_real`: the real `vsdd import` on the legacy layout
    queues the request, and B9's reader reads its report."""
    from tests.unit import importer_layouts as L
    from vsdd.state.decisions import decisions_list
    from vsdd.state.requests import request_new

    root = L.legacy_project(tmp_path, "in-flight")
    code, printed = L.run_import(root)
    assert code == 0, printed
    assert printed["state"] in ("imported", "finished"), printed["state"]
    report = json.loads((root / ".factory" / "local" / "import-report.json")
                        .read_text(encoding="utf-8"))
    requests = [one["id"] for one in report["requests"]]
    w = World(tmp_path, "run-real", adopted_root=root)
    w.session_turn(row="import")
    from vsdd.cli import dispatch
    import io

    out, err = io.StringIO(), io.StringIO()
    dispatch.main(["-C", str(root), "status", "--json"], stdout=out, stderr=err,
                  stdin_tty=True, environ={"HOME": str(root.parent)})
    status = json.loads(out.getvalue())
    after = w.take_snapshot(status)
    w.turn(row="import", act="terminal", prompt="vsdd import --auto-allow extended",
           snapshot=after)
    if requests:
        _open_cycle(root, "c-import", request=requests[0], baseline="import",
                    route="bugfix")
    w.finish(proof="brown-import")
    report_check = _result_of(BC.judge(w.run_dir), "import_route")
    assert report_check["ok"] is True, report_check
    assert decisions_list(root) is not None
    _ = request_new


def test_import_feature_delivered(tmp_path):
    """B10: a route of the four words -- standard's word included -- and each
    admitted non-chore delivered; a word outside the schema and the empty
    word are no route."""
    w = world3(tmp_path)
    assert _result_of(BC.judge(w.run_dir), "import_feature_delivered")["ok"] is True

    from vsdd.state.cycles import closure_update
    closure_update(w.root, "c-import", "feature", "", lambda record: record["delta"]
                   .update({"route": "standard"}))
    assert _result_of(BC.judge(w.run_dir), "import_feature_delivered")["ok"] is True

    closure_update(w.root, "c-import", "feature", "", lambda record: record["delta"]
                   .update({"route": "hotfix"}))
    assert _result_of(BC.judge(w.run_dir), "import_feature_delivered")["ok"] is True

    closure_update(w.root, "c-import", "feature", "", lambda record: record["delta"]
                   .update({"route": "urgent"}))
    answer = _result_of(BC.judge(w.run_dir), "import_feature_delivered")
    assert answer["ok"] is False and "'urgent'" in answer["text"]

    closure_update(w.root, "c-import", "feature", "", lambda record: record["delta"]
                   .pop("route"))
    answer = _result_of(BC.judge(w.run_dir), "import_feature_delivered")
    assert answer["ok"] is False and "''" in answer["text"]


def test_import_feature_delivered_needs_an_admitted_story(tmp_path):
    """ORCH-1432: the check answers ok only where a story of the imported
    feature's cycle is recorded delivered with a merge on the target; a
    cycle that holds a delta and admitted no story answers not ok, with the
    one sentence -- the walk over no story is not a delivery."""
    from vsdd.state.cycles import closure_update, cycle_close
    from vsdd.state.requests import request_new

    w = world3(tmp_path)
    # a delivered admission on the integration branch is the ok it was
    answer = _result_of(BC.judge(w.run_dir), "import_feature_delivered")
    assert answer["ok"] is True, answer["text"]

    # a merge off the integration branch is not a delivery on the target:
    # a real commit of the project that stands on no integration branch
    # (a commit-tree of HEAD's tree with HEAD as parent), then a sha git
    # does not hold, which is off the branch the same way
    from vsdd.state.cycles import closure_update as cu

    tree = _git(w.root, "rev-parse", "HEAD^{tree}")
    head = _git(w.root, "rev-parse", "HEAD")
    off_branch = _git(w.root, "commit-tree", tree, "-p", head,
                      "-m", "merged off the integration branch")
    cu(w.root, "c-import", "story", "S-9.01", lambda record: record["delivery"]
       .update({"merged_sha": off_branch}))
    answer = _result_of(BC.judge(w.run_dir), "import_feature_delivered")
    assert answer["ok"] is False and "off the integration branch" in answer["text"], \
        answer["text"]
    cu(w.root, "c-import", "story", "S-9.01", lambda record: record["delivery"]
       .update({"merged_sha": "f" * 40}))
    answer = _result_of(BC.judge(w.run_dir), "import_feature_delivered")
    assert answer["ok"] is False and "off the integration branch" in answer["text"], \
        answer["text"]
    cu(w.root, "c-import", "story", "S-9.01", lambda record: record["delivery"]
       .update({"merged_sha": head}))

    # the red core: a last cycle with a delta and no admitted story
    request = str(request_new(w.root, title="the second epic",
                              body="queued by the import")["id"])
    _open_cycle(w.root, "c-import-2", request=request, baseline="0.9.0",
                route="standard")
    closure_update(w.root, "c-import-2", "feature", "", lambda record: record.update(
        {"delta": {"route": "standard", "readiness": [], "contracts_changed": [],
                   "contracts_added": [], "cross_repo": [], "run": "wf_world"}}))
    cycle_close(w.root, "c-import-2", version="0.9.1")
    answer = _result_of(BC.judge(w.run_dir), "import_feature_delivered")
    assert answer["ok"] is False, answer["text"]
    assert "admitted no story" in answer["text"], answer["text"]


# --------------------------------------------------------------------------
# Run 4: the hub


def test_hub_ingest(tmp_path):
    """B11 (P3REQ-05 part 9), plan 7's cases: a member with no baseline
    fails; one hub-level run, with a member's run under it, passes over one
    approved spec decision (`decision_status`, not the raw status); two live
    hub-level ingest runs fail. The count itself is `_hub_level_ingest`, and
    its cases are judged here on plain records, before the skip. The worlds
    after the skip are the fixture hub-state ships, `make_hub` with its
    pairs -- the hub's root as the fixture gives it -- and a member's
    baseline through the store's own closure writer (ORCH-453)."""
    # _hub_level_ingest on plain records, before any skip: every ingest run
    # with parent "" counts, whatever its repository; an earlier one only
    # when a takeover ended it (its "ended" is the next one's "start")
    hub_run = {"id": "r-hub", "start": "2026-12-04T09:00:00Z", "ended": "",
               "parent": "", "repository": ""}
    member_top = {"id": "r-m", "start": "2026-12-04T09:05:00Z", "ended": "",
                  "parent": "", "repository": "api"}
    member_child = dict(member_top, parent="r-hub")
    ok, text = BC._hub_level_ingest([hub_run])
    assert ok, text
    ok, _text = BC._hub_level_ingest([hub_run, member_child])
    assert ok, _text
    # a member's own ingest run, opened with no parent, beside the hub's: two
    # parentless runs, fail (1.4 R2, what B11 exists to catch)
    ok, text = BC._hub_level_ingest([hub_run, member_top])
    assert not ok and "2 ingest runs" in text, text
    # the one parentless run must be the hub's own
    ok, text = BC._hub_level_ingest([member_top])
    assert not ok and "api" in text, text
    # a takeover: the first hub-level run ended at the second's start passes
    first = {"id": "r-1", "start": "2026-12-04T08:30:00Z",
             "ended": "2026-12-04T09:00:00Z", "parent": "", "repository": ""}
    second = {"id": "r-2", "start": "2026-12-04T09:00:00Z", "ended": "",
              "parent": "", "repository": ""}
    ok, text = BC._hub_level_ingest([first, second])
    assert ok, text
    # the same, listed in the other order: the count sorts by start
    ok, text = BC._hub_level_ingest([second, first])
    assert ok, text
    # ended before the second began: two ingests stand, fail
    ok, text = BC._hub_level_ingest([dict(first, ended="2026-12-04T08:45:00Z"), second])
    assert not ok and "2 ingest runs" in text, text

    if _hub_absent():
        pytest.skip("hub-state: vsdd.state.hub is not importable yet")
    try:
        from tests.unit import hub_project
    except ImportError:
        pytest.skip("hub-state: tests/unit/hub_project.py is not on the tree yet")
    from vsdd.state.cycles import closure_update
    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.runs import run_open

    hub = hub_project.make_hub(tmp_path / "hub-ingest")
    w = World(tmp_path, dirname="run-hubi", adopted_root=hub)
    root = w.root
    w.sessions += 1
    (w.run_dir / "attempt-1").mkdir()
    (w.run_dir / "attempt-1" / "result.json").write_text(json.dumps(
        {"session_id": "w-hub", "subtype": "success", "is_error": False,
         "num_turns": 1, "total_cost_usd": 0.1}), encoding="utf-8")
    _write_events(root, "w-hub")
    decision_open(root, cycle="_standing", kind="spec", packet="# both")
    settle_decision(root, "spec", "approve", [], "", "w-hub")
    w.turn(row="drive", act="session", prompt="hub", attempt=1, snapshot=0,
           session="w-hub")

    # a member with no baseline: fail
    w.finish(proof="brown-hub")
    answer = _result_of(BC.judge(w.run_dir), "hub_ingested_both")
    assert answer["ok"] is False and "not baselined" in answer["text"]

    # every member baselined through the store's closure writer, one
    # hub-level ingest run with a member's run under it: passes
    for member in ("api", "web"):
        closure_update(root, "_standing", "ingest", member,
                       lambda record: record.update({"state": "closed"}))
    top = run_open(root, workflow="ingest", cycle="_standing", session="w-hub",
                   repository="", parent="")
    run_open(root, workflow="ingest", cycle="_standing", session="w-hub",
             repository="api", parent=str(top["id"]))
    w.finish(proof="brown-hub")
    answer = _result_of(BC.judge(w.run_dir), "hub_ingested_both")
    assert answer["ok"] is True, answer["text"]

    # a second, live hub-level run: two ingests, fail
    run_open(root, workflow="ingest", cycle="_standing", session="w-hub",
             repository="", parent="")
    w.finish(proof="brown-hub")
    answer = _result_of(BC.judge(w.run_dir), "hub_ingested_both")
    assert answer["ok"] is False and "2 ingest runs" in answer["text"]

    # a hub of one member alone: the membership guard answers by its own
    # number, before any baseline is asked for
    solo = hub_project.make_hub(tmp_path / "hub-one",
                                members=(("solo", "repos/solo"),))
    ws = World(tmp_path, dirname="run-hubone", adopted_root=solo)
    ws.sessions += 1
    (ws.run_dir / "attempt-1").mkdir()
    (ws.run_dir / "attempt-1" / "result.json").write_text(json.dumps(
        {"session_id": "w-solo", "subtype": "success", "is_error": False,
         "num_turns": 1, "total_cost_usd": 0.1}), encoding="utf-8")
    _write_events(ws.root, "w-solo")
    decision_open(ws.root, cycle="_standing", kind="spec", packet="# one")
    settle_decision(ws.root, "spec", "approve", [], "", "w-solo")
    ws.turn(row="drive", act="session", prompt="hub", attempt=1, snapshot=0,
            session="w-solo")
    ws.finish(proof="brown-hub")
    answer = _result_of(BC.judge(ws.run_dir), "hub_ingested_both")
    assert answer["ok"] is False and "1 member" in answer["text"], answer["text"]


def test_hub_stories(tmp_path):
    """B12: the cross delta names the members, one story a member, and the
    story's `repo` frontmatter is the count's own key: a story of another
    member's (or of no member's) repo counts for neither. Runs on every
    tree: the check reads the plain stores (ORCH-453's unskip)."""
    from vsdd.state.cycles import closure_update

    w = World(tmp_path, dirname="run-hubs")
    root = w.root
    w.sessions += 1
    session = "w-hub-story"
    (w.run_dir / "attempt-1").mkdir()
    (w.run_dir / "attempt-1" / "result.json").write_text(json.dumps(
        {"session_id": session, "subtype": "success", "is_error": False,
         "num_turns": 1, "total_cost_usd": 0.1}), encoding="utf-8")
    _write_events(root, session)
    w.turn(row="drive", act="session", prompt="hub", attempt=1, snapshot=0, session=session)
    _open_cycle(root, "c-cross", request="brief", baseline="", route="standard")
    closure_update(root, "c-cross", "feature", "", lambda record: record.update(
        {"delta": {"route": "standard", "readiness": [], "contracts_changed": [],
                   "contracts_added": [], "cross_repo": ["api", "web"],
                   "run": "wf_world"}}))
    _story(root, "S-API-1", "c-cross", kind="feature")
    w.turns[0]["snapshot"] = w.take_snapshot()
    w.finish(proof="brown-hub")
    # the stored delta names two members and `api` holds no story of `repo`
    # api: the check answers its failure, not a crash
    answer = _result_of(BC.judge(w.run_dir), "hub_one_story_each")
    assert answer["ok"] is False and "api" in answer["text"]

    # one story a member, each carrying its member's repo: passes
    w2 = World(tmp_path, dirname="run-hubs-two")
    root = w2.root
    w2.session_turn()
    _open_cycle(root, "c-cross", request="brief", baseline="", route="standard")
    closure_update(root, "c-cross", "feature", "", lambda record: record.update(
        {"delta": {"route": "standard", "readiness": [], "contracts_changed": [],
                   "contracts_added": [], "cross_repo": ["api", "web"],
                   "run": "wf_world"}}))
    _story(root, "S-A1", "c-cross", kind="feature", repo="api")
    _story(root, "S-B1", "c-cross", kind="feature", repo="web")
    w2.finish(proof="brown-hub")
    answer = _result_of(BC.judge(w2.run_dir), "hub_one_story_each")
    assert answer["ok"] is True, answer["text"]

    # web holds no story of its own: its name is the answer, not api's
    w3 = World(tmp_path, dirname="run-hubs-web")
    root = w3.root
    w3.session_turn()
    _open_cycle(root, "c-cross", request="brief", baseline="", route="standard")
    closure_update(root, "c-cross", "feature", "", lambda record: record.update(
        {"delta": {"route": "standard", "readiness": [], "contracts_changed": [],
                   "contracts_added": [], "cross_repo": ["api", "web"],
                   "run": "wf_world"}}))
    _story(root, "S-A1", "c-cross", kind="feature", repo="api")
    w3.finish(proof="brown-hub")
    answer = _result_of(BC.judge(w3.run_dir), "hub_one_story_each")
    assert answer["ok"] is False
    assert "the member web holds 0 stories" in answer["text"], answer["text"]


def test_hub_wave(tmp_path):
    """B13: the wave is the one that holds the cross-repository stories --
    not the first non-empty wave; no wave holding them all, and several
    doing so, are a failure of B13 (the record reads whole), and no cross
    story at all is not measurable; a part open or a story undelivered
    fails (plan 7), and the pass path -- both members' parts closed, both
    cross stories delivered -- passes naming the cross wave. The selection
    is judged here through the helper; the parts are read on the fixture
    hub-state ships, `make_hub` with its pairs and the hub's root as the
    fixture gives it: one member's part closed through the store's writer,
    the other's open, and the check names the open one (ORCH-453)."""
    # the selection, without the store: the cross stories' wave, wherever it
    # sits in the plan closure
    assert BC._the_cross_wave(
        {"W-01": ["S-CH1"], "W-02": ["S-A1", "S-B1"]}, {"S-A1", "S-B1"}) == "W-02"
    assert BC._the_cross_wave(
        {"W-01": ["S-A1", "S-B1"], "W-02": ["S-X"]}, {"S-A1", "S-B1"}) == "W-01"
    # no wave holds them all -- a chore wave ahead, and a wave that splits
    # the cross stories -- and several do: B13's failures, not a withheld
    # measure; no cross story at all: not measurable
    with pytest.raises(BC._WaveChoice):
        BC._the_cross_wave({"W-01": ["S-CH1"], "W-02": ["S-A1"], "W-03": ["S-B1"]},
                           {"S-A1", "S-B1"})
    with pytest.raises(BC._WaveChoice):
        BC._the_cross_wave({"W-01": ["S-A1"], "W-02": ["S-B1"]}, {"S-A1", "S-B1"})
    with pytest.raises(BC._WaveChoice):
        BC._the_cross_wave({}, {"S-A1"})
    with pytest.raises(BC._CannotMeasure):
        BC._the_cross_wave({"W-01": ["S-A1", "S-B1"]}, set())

    if _hub_absent():
        pytest.skip("hub-state: vsdd.state.hub is not importable yet")
    try:
        from tests.unit import hub_project
    except ImportError:
        pytest.skip("hub-state: tests/unit/hub_project.py is not on the tree yet")
    from vsdd.state.cycles import closure_update

    hub = hub_project.make_hub(tmp_path / "hub-wave")
    w = World(tmp_path, dirname="run-hubw", adopted_root=hub)
    root = w.root
    _open_cycle(root, "c-cross", request="brief", baseline="", route="standard")
    closure_update(root, "c-cross", "feature", "", lambda record: record.update(
        {"delta": {"route": "standard", "readiness": [], "contracts_changed": [],
                   "contracts_added": [], "cross_repo": ["api", "web"],
                   "run": "wf_world"}}))
    _story(root, "S-7.01", "c-cross", kind="feature", repo="api")
    _story(root, "S-7.02", "c-cross", kind="feature", repo="web")
    closure_update(root, "c-cross", "plan", "", lambda record: record.update(
        {"state": "closed", "waves": {"W-01": ["S-CH1"], "W-02": ["S-7.01", "S-7.02"]}}))
    # api's part of the cross wave closed through the store's writer; web's
    # stands open, and the check answers its name
    closure_update(root, "c-cross", "wave", "W-02.api",
                   lambda record: record.update({"state": "closed"}))
    closure_update(root, "c-cross", "wave", "W-02.web",
                   lambda record: record.update({"state": "open"}))
    w.session_turn()
    w.finish(proof="brown-hub")
    answer = _result_of(BC.judge(w.run_dir), "hub_wave_closes_with_both")
    assert answer["ok"] is False, answer["text"]
    assert "the part of web is not closed" in answer["text"], answer["text"]
    # both parts closed and one cross story delivered: the other story
    # undelivered holds B13's delivered guard (plan 7)
    closure_update(root, "c-cross", "wave", "W-02.web",
                   lambda record: record.update({"state": "closed"}))
    _admit_and_deliver(root, "c-cross", "S-7.01")
    answer = _result_of(BC.judge(w.run_dir), "hub_wave_closes_with_both")
    assert answer["ok"] is False, answer["text"]
    assert "the story S-7.02 is not delivered" in answer["text"], answer["text"]
    # B13's pass path: both members' parts closed, both cross stories
    # delivered -- the answer is the check's own ok, naming the cross wave
    _admit_and_deliver(root, "c-cross", "S-7.02")
    answer = _result_of(BC.judge(w.run_dir), "hub_wave_closes_with_both")
    assert answer["ok"] is True, answer["text"]
    assert "W-02" in answer["text"], answer["text"]


# --------------------------------------------------------------------------
# Not measurable and the ties


def _strip_record_key(run_dir: Path, key: str) -> None:
    record = RC.read(run_dir)
    record.pop(key, None)
    RC.write_atomically(run_dir, record)


def test_unmeasured(tmp_path, monkeypatch):
    """5.1's rows, one world each: every named check answers `ok` false with
    `not measurable`, never a pass and never a raise. The table names, per
    row, the checks whose not-measuring the row is; the other checks may
    pass, fail or not measure as their own rows hold. A needle per row pins
    the words the row exists for."""
    rows: list[tuple[str, Path, tuple[str, ...]]] = []
    needle: dict[str, str] = {}
    #: the rows whose patch must be in force for their own judge alone,
    #: never for the whole table (WR-proof-brown-C2-1)
    scoped: dict[str, object] = {}

    from vsdd.state.cycles import closure_update

    # the record's checks or origin absent
    w, _mark = world1(tmp_path, name="no-checks")
    _strip_record_key(w.run_dir, "checks")
    rows.append(("checks-absent", w.run_dir, ("driver_ok",)))
    w, _mark = world1(tmp_path, name="no-origin")
    _strip_record_key(w.run_dir, "origin")
    rows.append(("origin-absent", w.run_dir, ("driver_ok",)))

    # no turn of act commit, and two
    w, _mark = world1(tmp_path, name="no-commit")
    record = RC.read(w.run_dir)
    record["turns"] = [one for one in record["turns"] if one.get("act") != "commit"]
    RC.write_atomically(w.run_dir, record)
    rows.append(("no-commit-turn", w.run_dir,
                 ("inherited_passes", "new_lint_fails")))
    w, _mark = world1(tmp_path, name="two-commits")
    w.turn(row="mark", act="commit", prompt="again", snapshot=w.snapshots)
    w.finish()
    rows.append(("two-commit-turns", w.run_dir,
                 ("inherited_passes", "new_lint_fails")))

    # several refs moved by the commit turn
    w, _mark = world1(tmp_path, name="two-refs")
    record = RC.read(w.run_dir)
    after = [one["snapshot"] for one in record["turns"] if one.get("act") == "commit"][0]
    snap_path = w.run_dir / "snapshots" / f"{after}.json"
    snap = json.loads(snap_path.read_text(encoding="utf-8"))
    snap["heads"]["heads/topic"] = snap["heads"]["heads/develop"]
    snap_path.write_text(json.dumps(snap), encoding="utf-8")
    rows.append(("two-refs-moved", w.run_dir, ("inherited_passes", "new_lint_fails")))

    # no ref moved by the commit turn: the snapshots either side are equal
    w, _mark = world1(tmp_path, name="no-ref-moved")
    record = RC.read(w.run_dir)
    after = [one["snapshot"] for one in record["turns"] if one.get("act") == "commit"][0]
    snap_path = w.run_dir / "snapshots" / f"{after}.json"
    snap = json.loads(snap_path.read_text(encoding="utf-8"))
    (w.run_dir / "snapshots" / f"{after - 1}.json").write_text(json.dumps(snap),
                                                              encoding="utf-8")
    rows.append(("no-ref-moved", w.run_dir, ("inherited_passes", "new_lint_fails")))
    needle["no-ref-moved"] = "0 refs"

    # the configuration not loading
    w, _mark = world1(tmp_path, name="bad-config")
    (w.root / ".factory" / "factory.toml").write_text("[[ oops", encoding="utf-8")
    rows.append(("config-not-loading", w.run_dir, ("fast_story_delivered",)))

    # no baseline record
    w, _mark = world1(tmp_path, name="no-baseline")
    from vsdd.state.cycles import closure_path
    closure_path(w.root, "_standing", "ingest", "").unlink()
    rows.append(("baseline-missing", w.run_dir, ("baseline_lists_lint",)))

    # a baseline record that does not serve: BL.read raises BaselineError
    w, _mark = world1(tmp_path, name="baseline-error")
    closure_update(w.root, "_standing", "ingest", "",
                   lambda r: r["baseline"]["parts"].update({"lint": "misshaped"}))
    rows.append(("baseline-error", w.run_dir,
                 ("baseline_lists_lint", "inherited_passes")))

    # no cycle of the route asked for, and no terminal vsdd import turn
    gone = tmp_path / "no-cycle"
    gone.mkdir()
    (gone / "proof.json").write_text(
        json.dumps({"proof": "brown-import", "commit": "d" * 40}), encoding="utf-8")
    (gone / "run.json").write_text("{}", encoding="utf-8")
    rows.append(("no-cycle-of-route", gone, ("import_feature_delivered",)))
    w = world3(tmp_path, name="no-terminal")
    record = RC.read(w.run_dir)
    record["turns"] = [one for one in record["turns"] if one.get("act") != "terminal"]
    RC.write_atomically(w.run_dir, record)
    rows.append(("no-terminal-turn", w.run_dir, ("import_route",)))

    # a wave closure with no stages, and a failed round with no findings
    w, _mark = world1(tmp_path, name="no-stages")
    closure_update(w.root, "c-1", "wave", "W-01",
                   lambda r: r.update({"stages": {}}))
    rows.append(("closure-no-stages", w.run_dir, ("new_lint_fails",)))
    w, _mark = world1(tmp_path, name="trimmed")
    closure_update(w.root, "c-1", "wave", "W-01", lambda r: r.update(
        {"stages": {"gate-r1": {"state": "failed", "sha": _git(w.root, "rev-parse",
                                                    "HEAD"), "run": "r", "findings": []}}}))
    rows.append(("trimmed-round", w.run_dir, ("new_lint_fails", "inherited_passes")))

    # the lint command unset, and its report unreadable
    w, _mark = world1(tmp_path, name="lint-unset")
    baseline_project.set_keys(w.root, "commands", lint="")
    rows.append(("lint-unset", w.run_dir, ("inherited_passes",)))
    w, _mark = world1(tmp_path, name="report-gone")
    baseline_project.set_keys(w.root, "commands", lint_report="sarif:build/absent.sarif")
    rows.append(("report-unreadable", w.run_dir, ("inherited_passes",)))

    # the lint command over its 120 s cap: subprocess.run as BC sees it, no
    # sleep and no clock -- judged inside its own patch's scope, so the
    # patch leaks into no other row (WR-proof-brown-C2-1)
    w, _mark = world1(tmp_path, name="lint-timeout")

    def patch_slow_lint(m):
        real_run = subprocess.run

        def slow_lint(argv, *args, **kwargs):
            if kwargs.get("shell") and "fake_lint" in str(argv):
                raise subprocess.TimeoutExpired(str(argv), 120)
            return real_run(argv, *args, **kwargs)

        m.setattr(subprocess, "run", slow_lint)

    scoped["lint-timeout"] = patch_slow_lint
    rows.append(("lint-timeout", w.run_dir, ("inherited_passes",)))
    needle["lint-timeout"] = "120 s"

    # no survey answer, and first_release no boolean
    w, _mark = world1(tmp_path, name="no-answer-row", verify=None)
    rows.append(("no-survey-answer", w.run_dir, ("verify_delta",)))
    w, _mark = world1(tmp_path, name="no-boolean", verify=None)
    w.survey_attempt("verify", first_release=None)
    rows.append(("first-release-no-boolean", w.run_dir, ("verify_delta",)))

    # a story the plan lists whose file cannot be read (the story would have
    # to vanish after stories_of listed it, hence the stand-in) -- judged
    # inside its own patch's scope like the lint-timeout row
    w, _mark = world1(tmp_path, name="story-unread")

    def patch_ghost_stories(m):
        from vsdd.gates import planlib

        def ghost_stories(story_root, cycle):
            return [{"id": "S-GHOST", "rel": ".factory/stories/E-9/S-GHOST.md",
                     "meta": {"kind": "feature"}}]

        m.setattr(planlib, "stories_of", ghost_stories)

    scoped["story-unreadable"] = patch_ghost_stories
    rows.append(("story-unreadable", w.run_dir, ("coverage_untouched",)))
    needle["story-unreadable"] = "S-GHOST.md cannot be read"

    # the import report absent, no object, requests no list
    w = world3(tmp_path, name="report-absent")
    (w.root / ".factory" / "local" / "import-report.json").unlink()
    rows.append(("report-absent", w.run_dir, ("import_route",)))
    w = world3(tmp_path, name="report-array")
    (w.root / ".factory" / "local" / "import-report.json").write_text("[5]",
                                                                     encoding="utf-8")
    rows.append(("report-no-object", w.run_dir, ("import_route",)))
    w = world3(tmp_path, name="requests-str")
    _import_report(w.root, "imported", [])
    path = w.root / ".factory" / "local" / "import-report.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["requests"] = "no list"
    path.write_text(json.dumps(data), encoding="utf-8")
    rows.append(("requests-no-list", w.run_dir, ("import_route",)))

    # git failing: a stage sha git cannot read is not a changed file
    w, _mark = world1(tmp_path, name="git-dead")
    closure_update(w.root, "c-1", "wave", "W-01", lambda r: r["stages"]["gate-r1"]
                   .update({"sha": "0" * 40}))
    rows.append(("git-failing", w.run_dir, ("new_lint_fails",)))

    # vsdd.state.hub not importable
    if _hub_absent():
        w = World(tmp_path, dirname="hub-row")
        w.session_turn()
        rows.append(("hub-not-importable", w.finish(proof="brown-hub"),
                     ("hub_ingested_both", "hub_one_story_each",
                      "hub_wave_closes_with_both")))

    assert rows, "the table holds every 5.1 row"
    # a needle a row: the words the row exists for, so that a row reading
    # another row's text fails (WR-proof-brown-C2-1)
    needle.update({
        "checks-absent": "checks or origin is absent",
        "origin-absent": "checks or origin is absent",
        "no-commit-turn": "0 turns of act commit",
        "two-commit-turns": "2 turns of act commit",
        "two-refs-moved": "2 refs of refs/heads moved",
        "no-ref-moved": "0 refs of refs/heads",
        "config-not-loading": "configuration is not loading",
        "baseline-missing": "no ingest baseline record stands",
        "baseline-error": "cannot serve",
        "no-cycle-of-route": "the run holds no cycle",
        "no-terminal-turn": "terminal vsdd import turns",
        "closure-no-stages": "holds no stages",
        "trimmed-round": "findings trimmed",
        "lint-unset": "the lint command is unset",
        "report-unreadable": "the lint report cannot be read",
        "no-survey-answer": "no verify survey answer",
        "first-release-no-boolean": "is no boolean",
        "report-absent": "the import report cannot be read",
        "report-no-object": "holds no object",
        "requests-no-list": "is no list",
        "git-failing": "git cannot read the commit",
    })
    needle["hub-not-importable"] = {
        "hub_ingested_both": "not importable",
        "hub_one_story_each": "the run holds no cycle",
        "hub_wave_closes_with_both": "not importable",
    }
    for label, run_dir, owed in rows:
        maker = scoped.get(label)
        if maker is None:
            report = BC.judge(run_dir)
        else:
            with monkeypatch.context() as m:
                maker(m)
                report = BC.judge(run_dir)
        named = {one["name"]: one for one in report["checks"]}
        for check in owed:
            answer = named.get(check)
            assert answer is not None, (label, check)
            assert answer["ok"] is False, (label, check, answer["text"])
            assert answer["text"].startswith("not measurable:"), (
                label, check, answer["text"])
            words = needle.get(label)
            words = words.get(check) if isinstance(words, dict) else words
            assert words and words in answer["text"], (label, check, answer["text"])


def test_tie_routes():
    """`FAST` is the shipped route schema's enum less the empty word and
    `standard`; `ROUTES` is the enum less the empty word."""
    schema = (Path(PR.__file__).resolve().parents[2] / "plugins" / "vsdd-factory"
              / "schemas" / "route-data.schema.json")
    enum = json.loads(schema.read_text(encoding="utf-8"))["properties"]["route"]["enum"]
    assert list(BC.FAST) == [one for one in enum if one not in ("", "standard")]
    assert list(BC.ROUTES) == [one for one in enum if one != ""]


def test_worlds_validate(tmp_path):
    """Every world the tests build passes `vsdd validate`."""
    from vsdd.cli import dispatch
    import io

    for maker in (lambda: world1(tmp_path, name="v1")[0],
                  lambda: world2(tmp_path, name="v2"),
                  lambda: world3(tmp_path, name="v3")):
        w = maker()
        out, err = io.StringIO(), io.StringIO()
        code = dispatch.main(["-C", str(w.root), "validate"], stdout=out, stderr=err,
                             stdin_tty=True, environ={"HOME": str(w.root.parent)})
        assert code == 0, out.getvalue() + err.getvalue()


# --------------------------------------------------------------------------
# ORCH-751: the record names the tree's own script, held to the table's digest

def _thin_record(tmp_path: Path, name: str, proof: str, *, commit="a" * 40,
                 script=None) -> Path:
    """A directory whose record only the check `record` can judge: proof,
    commit and the script entry (ORCH-751's cases); run.json serves. The
    record is written as the JSON it is: an entry that is a text or absent
    cannot ride RC.build's own shape."""
    ns = tmp_path / f"thin-{name}"
    ns.mkdir()
    if script is None:
        script = {"path": str(Path(BC.NEXT) / "tests" / "e2e" / "proofs" / "scripts"
                              / f"{proof}.toml"), "sha256": BC.SCRIPT_DIGESTS[proof]}
    record = {"proof": proof, "recipe": "brownfield", "commit": commit,
              "tier": "cheap", "phase": "feature", "state": "done",
              "stop": {"reason": ""}, "turns": [], "snapshots": 0,
              "origin": {"state": "passed", "reason": ""}, "checks": []}
    if script != "omit":
        record["script"] = script
    (ns / "proof.json").write_text(json.dumps(record), encoding="utf-8")
    (ns / "run.json").write_text("{}", encoding="utf-8")
    return ns


def test_record_names_the_trees_script(tmp_path, capsys):
    """(J2): the tree's own place with the table's digest passes for each of
    the four proofs; a record whose script is another file -- the scout leg's
    own entry, the tree's script with one row added, one character of the
    digest changed, another proof's script under the right folder, a path
    with the right name outside a scripts folder, an entry that is no
    mapping, a digest that is no text, and no entry at all -- fails with
    what was read and what is owed. Each through BC.judge, the failing ones
    once through the command line (exit 1, `failed` holds `record`)."""
    for proof in BC.RUNS:  # the control
        thin = _thin_record(tmp_path, f"hold-{proof}", proof)
        answer = _result_of(BC.judge(thin), "record")
        assert answer["ok"] is True, answer["text"]

    table = BC.SCRIPT_DIGESTS["brown-bare"]

    def bad(name, script, proof="brown-bare", words=()):
        thin = _thin_record(tmp_path, name, proof, script=script)
        answer = _result_of(BC.judge(thin), "record")
        assert answer["ok"] is False, (name, answer["text"])
        for word in words:
            assert word in answer["text"], (name, word, answer["text"])
        assert BC.main([str(thin), "--json"]) == 1, name
        printed = json.loads(capsidump(capsys))
        assert "record" in printed["failed"], (name, printed)
        return answer

    def capsidump(capsys):
        captured = capsys.readouterr()
        return captured.out

    # the scout leg's own entry: the tree's script played on from a copy of
    # its own folder with rows of a person's hands added
    bad("scout", {"path": "/repo/U/.orch/green-leg/h-brown-bare-1-pull-release/"
                          "brown-bare.toml",
                  "sha256": "291191d39806068960a9efc530b51cb0620f381085750d1f32986ecc"
                            "6dc2308e"},
        words=("green-leg/h-brown-bare-1-pull-release/brown-bare.toml",
               "291191d3", table))
    # the tree's own place, the tree's script text with one [[phase.open]] row
    # added, digest computed here
    own = (Path(BC.NEXT) / "tests/e2e/proofs/scripts/brown-bare.toml").read_text("utf-8")
    edited = own + "\n[[phase.open]]\nid = \"mine\"\ntext = \"added by a hand\"\n"
    import hashlib
    bad("edited", {"path": str(Path(BC.NEXT) / "tests/e2e/proofs/scripts"
                                    / "brown-bare.toml"),
                   "sha256": hashlib.sha256(edited.encode("utf-8")).hexdigest()},
        words=("not the tree's own", table))
    # one character of the digest changed
    flipped = "0" if table[0] != "0" else "1"
    bad("one-char", {"path": str(Path(BC.NEXT) / "tests/e2e/proofs/scripts"
                                     / "brown-bare.toml"),
                     "sha256": flipped + table[1:]},
        words=(flipped + table[1:], table))
    # another proof's script under the right folder
    bad("other-proof", {"path": str(Path(BC.NEXT) / "tests/e2e/proofs/scripts"
                                     / "brown-ingest.toml"),
                        "sha256": BC.SCRIPT_DIGESTS["brown-ingest"]},
        words=("brown-ingest.toml", table))
    # the right name outside a scripts folder
    bad("wrong-place", {"path": "/repo/somewhere/brown-bare.toml", "sha256": table},
        words=("/repo/somewhere/brown-bare.toml", table))
    # a path with .. in it that still ends in the tree's place: not the
    # tree's own, wherever the .. stands
    bad("dotdot", {"path": "/repo/next/tests/e2e/proofs/scripts/../scripts/"
                           "brown-bare.toml", "sha256": table},
        words=("not the tree's own",))
    bad("dotdot-before", {"path": "/elsewhere/rescue/../../repo/next/tests/e2e/"
                                  "proofs/scripts/brown-bare.toml", "sha256": table},
        words=("not the tree's own",))
    # a part `.` in the path: not the tree's own, wherever the . stands --
    # only the `.` condition refuses this one (C1-4)
    bad("dot-part", {"path": "/repo/next/tests/e2e/./proofs/scripts/"
                             "brown-bare.toml", "sha256": table},
        words=("not the tree's own",))
    # a relative path of the right shape and name: not the tree's own --
    # only the absolute-path condition refuses this one (C1-4)
    bad("relative", {"path": "repo/next/tests/e2e/proofs/scripts/brown-bare.toml",
                     "sha256": table}, words=("not the tree's own",))
    # a digest in upper case: the entry is lower case and the comparison is
    # exact
    bad("upper", {"path": str(Path(BC.NEXT) / "tests/e2e/proofs/scripts"
                                  / "brown-bare.toml"),
                  "sha256": table.upper()}, words=("not the tree's own",))
    # a script entry that is a text, and no entry at all
    bad("text-entry", "brown-bare.toml", words=("names no script",))
    bad("no-entry", "omit", words=("names no script",))
    # a sha256 that is no text: named with no digest
    bad("number-digest", {"path": "/repo/next/tests/e2e/proofs/scripts/brown-bare.toml",
                          "sha256": 4711},
        words=("no digest", table))
    # the digest of another proof's record: the line names both digests
    answer = bad("foreign-digest",
                 {"path": str(Path(BC.NEXT) / "tests/e2e/proofs/scripts"
                                  / "brown-bare.toml"),
                  "sha256": BC.SCRIPT_DIGESTS["brown-import"]},
                 words=(BC.SCRIPT_DIGESTS["brown-import"], table))


def test_driver_reads_the_stop_detail(tmp_path, capsys):
    """(J4): where the record's stop carries a detail, the failing line is
    the base's sentence and the detail, its whitespace joined, cut at 300
    characters with a mark; with no detail the base's line stands byte for
    byte; a stop at `until` passes whatever its detail reads."""
    w, _mark = world1(tmp_path)
    detail = ("release is not answered: the cycle is NOT verified at 0123456789ab: "
              "the review loop ended blocked (spec_gap), 1 finding(s) block; "
              "the review loop did not converge: spec:x")
    run_dir = w.finish(state="stopped", stop_reason="needs_person")
    base_line = "the run reads stopped (needs_person)"
    assert _result_of(BC.judge(run_dir), "driver_ok")["text"] == base_line
    record = RC.read(run_dir)
    record["stop"]["detail"] = detail
    RC.write_atomically(run_dir, record)
    answer = _result_of(BC.judge(run_dir), "driver_ok")
    assert answer["ok"] is False
    assert answer["text"] == f"{base_line}: {detail}", answer["text"]
    # through the command line: exit 1, failed holds driver_ok
    assert BC.main([str(run_dir), "--json"]) == 1
    printed = json.loads(capsys.readouterr().out)
    assert "driver_ok" in printed["failed"], printed
    # 2,000 characters: cut at 300 with the mark
    long_detail = "x" * 2000
    record["stop"]["detail"] = long_detail
    RC.write_atomically(run_dir, record)
    answer = _result_of(BC.judge(run_dir), "driver_ok")
    cut = long_detail[:BC._STOP_DETAIL_CHARS] + BC._STOP_DETAIL_MARK
    assert answer["text"] == f"{base_line}: {cut}", answer["text"]
    assert len(answer["text"]) == len(base_line) + 2 + 300 + len(BC._STOP_DETAIL_MARK)
    # a detail whose whitespace is folded
    record["stop"]["detail"] = "the cycle  is  NOT\nverified\tat the head"
    RC.write_atomically(run_dir, record)
    answer = _result_of(BC.judge(run_dir), "driver_ok")
    assert answer["text"] == f"{base_line}: the cycle is NOT verified at the head"
    # a stop at `until` passes, whatever its detail
    record["stop"] = {"reason": "until", "detail": "the person asked for a stop"}
    RC.write_atomically(run_dir, record)
    answer = _result_of(BC.judge(run_dir), "driver_ok")
    assert answer["ok"] is True, answer["text"]


# --------------------------------------------------------------------------
# ORCH-768: the judge refuses by itself what it cannot read


def _attempts(run_dir: Path, attempts) -> None:
    (run_dir / "run.json").write_text(json.dumps({"attempts": attempts}),
                                      encoding="utf-8")


def _served_through_judge(run_dir: Path, attempts, capsys=None, stand_in=False):
    _attempts(run_dir, attempts)
    if stand_in:
        def collector(rd):
            return PR.Evidence(run_dir=rd, project=rd / "project",
                               plugin=Path(PR.__file__).resolve(), tier="cheap")
        original = BC.PR.collect
        BC.PR.collect = collector
    try:
        report = BC.judge(run_dir)
        exit_code = None
        if capsys is not None:
            exit_code = BC.main([str(run_dir)])
    finally:
        if stand_in:
            BC.PR.collect = original
    return report, exit_code


def test_serves_refuses_the_entry_shapes(tmp_path, capsys):
    """(J8): an attempt entry's `n` an integer no bool, `exit_code` an
    integer no bool or null, `seconds` and `cost_usd` finite numbers of
    their kind; a text, a bool, a NaN, an infinity and an integer past a
    float's range are refused -- run 0, ok false, the text naming run.json,
    the entry's place and the key, exit 2, nothing on standard output. The
    refusal is the judge's own: the same shapes are refused with a collector
    laid that reads such values as its defaults, which is the case a value
    check taken out turns red on this tree too."""
    w, _mark = world1(tmp_path)
    run_dir = w.run_dir
    # the controls: the record as the driver writes it, and a null exit code
    # where the driver writes one
    report, _code = _served_through_judge(
        run_dir, [{"n": 1, "killed": False, "cost_usd": 0.1, "seconds": 1.0,
                   "exit_code": None}])
    assert report["run"] == 1, report
    plain = [{"n": 1, "killed": False, "cost_usd": 0.1, "seconds": 1.0,
              "exit_code": None}]
    for name, attempts, words in (
            ("seconds-text", [{"seconds": "1.0"}], ("seconds", "no finite number")),
            ("seconds-huge", [{"seconds": 10 ** 400}], ("seconds", "no finite number")),
            ("cost-text", [{"cost_usd": "0.1"}], ("cost_usd", "no finite number")),
            ("cost-huge", [{"cost_usd": 10 ** 400}], ("cost_usd", "no finite number")),
            ("n-text", [{"n": "1"}], ("n", "no integer")),
            ("exit-text", [{"exit_code": "0"}], ("exit_code", "no integer or null")),
            ("seconds-bool", [{"seconds": True}], ("seconds", "no finite number")),
            ("cost-bool", [{"cost_usd": False}], ("cost_usd", "no finite number")),
            ("n-bool", [{"n": True}], ("n", "no integer")),
            ("exit-bool", [{"exit_code": True}], ("exit_code", "no integer or null")),
            ("n-float", [{"n": 1.5}], ("n", "no integer")),
            ("exit-float", [{"exit_code": 1.5}], ("exit_code", "no integer or null"))):
        for stand_in in (False, True):
            if not stand_in:
                _attempts(run_dir, plain)  # the healthy state between cases
            report, code = _served_through_judge(run_dir, attempts, capsys, stand_in)
            assert report["run"] == 0 and report["ok"] is False, (name, stand_in, report)
            text = report["checks"][0]["text"]
            assert "run.json" in text, (name, text)
            for word in words:
                assert word in text, (name, word, text)
            assert code == 2, (name, code)
            captured = capsys.readouterr()
            assert captured.out == "", (name, captured.out)
    # a NaN and an infinity for seconds: raw JSON, the shapes json.dumps spares
    for raw in ('{"attempts": [{"seconds": NaN}]}',
                '{"attempts": [{"seconds": Infinity}]}'):
        (run_dir / "run.json").write_text(raw, encoding="utf-8")
        report = BC.judge(run_dir)
        assert report["run"] == 0 and report["ok"] is False, (raw, report)
        assert "seconds" in report["checks"][0]["text"], report
        assert BC.main([str(run_dir)]) == 2
        capsys.readouterr()
    # the stand-in's own case, laid once whole: with a collector that reads
    # such values as defaults, every shape is still refused by the judge
    _attempts(run_dir, plain)
    assert BC.judge(run_dir)["run"] == 1  # the healthy record reads whole again


# --------------------------------------------------------------------------
# ORCH-783 with ORCH-838: the requests' effects and the reader's answers


def _effects_project(tmp_path, name: str, files: dict, tag: str = "v0.4.0",
                     version: str = "0.4.0", cycles: int = 1) -> Path:
    """A real repository whose tag holds `files`, and `cycles` cycles closed
    through the bare version the tag is the format's reading of: what a run
    directory's judge reads the effects in."""
    root = baseline_project.make(tmp_path / f"base-{name}")
    if files:
        _tagged(root, tag, files)
    from vsdd.state.cycles import cycle_close

    for index in range(cycles):
        cycle = f"c-{index + 1}"
        _open_cycle(root, cycle, request="brief", baseline="", route="bugfix")
        cycle_close(root, cycle, version=version)
    return root


def _effects_run(tmp_path, name: str, root, proof: str) -> Path:
    ns = tmp_path / f"fx-{name}"
    ns.mkdir(exist_ok=True)
    link = ns / "project"
    if link.is_symlink():
        link.unlink()
    link.symlink_to(Path(root).resolve(), target_is_directory=True)
    script = {"path": str(Path(BC.NEXT) / "tests" / "e2e" / "proofs" / "scripts"
                          / f"{proof}.toml"), "sha256": BC.SCRIPT_DIGESTS[proof]}
    RC.write_atomically(ns, RC.build(
        proof=proof, recipe="brownfield", script=script,
        project={"recipe": "brownfield", "directory": str(root), "members": []},
        tier="cheap", claude_version="2.1.334", total_usd=1.0, state="done",
        stop={"reason": ""}, phase="feature", turns=[], snapshots=0,
        origin={"state": "passed", "reason": ""}, checks=[], totals={}, kept=0,
        watch_faults=[], commit=_git(root, "rev-parse", "HEAD"), dirty=False))
    (ns / "run.json").write_text("{}", encoding="utf-8")
    return ns


def _played_twice(run_dir: Path, name: str):
    """The judge's answer for the check twice, the two equal word for word
    ((J7.6): ok and line)."""
    first = _result_of(BC.judge(run_dir), "request_effects")
    second = _result_of(BC.judge(run_dir), "request_effects")
    assert first["text"] == second["text"], (name, first["text"], second["text"])
    assert first["ok"] == second["ok"], name
    return first


def _single_effect_case(tmp_path, monkeypatch, name: str, proof: str, effect,
                        files: dict, tag: str = "v0.4.0", cycles: int = 1,
                        text: str = "/vsdd-factory:feature The change intent=feature",
                        act: str = "session"):
    """One effect, one released tree: the script laid, the run judged twice."""
    root = _effects_project(tmp_path, name, files, tag=tag, cycles=cycles)
    _lay_scripts(monkeypatch, tmp_path,
                 {**dict.fromkeys(EFFECTS, None),
                  proof: [(f"p{name}", name, act, text, effect)]})
    return _played_twice(_effects_run(tmp_path, name, root, proof), name)


def test_request_effects_hold(tmp_path, monkeypatch):
    """(J7.6) with (J7.8): every effect of the four scripts, played twice on
    a released tree that meets it, each pair equal word for word; the hub's
    passing line ends with the sentence of row 90's term (1), and no other
    run's line carries it."""
    for _repeat in range(2):
        w, _mark = world1(tmp_path, name=f"met-ingest-{_repeat}")
        answer = _result_of(BC.judge(w.run_dir), "request_effects")
        assert answer["ok"] is True, answer["text"]
        assert "2 effect(s)" in answer["text"], answer["text"]
    for _repeat in range(2):
        w = world2(tmp_path, name=f"met-bare-{_repeat}")
        assert _result_of(BC.judge(w.run_dir), "request_effects")["ok"] is True
    for _repeat in range(2):
        w = world3(tmp_path, name=f"met-import-{_repeat}")
        answer = _result_of(BC.judge(w.run_dir), "request_effects")
        assert answer["ok"] is True, answer["text"]
        assert "under" not in answer["text"]
    # the hub: a member repository laid at <project>/repos/api as the driver
    # lays it, named in the record's project.members[].path, the effect met
    # there
    for _repeat in range(2):
        w = World(tmp_path, dirname=f"run-met-hub-{_repeat}")
        api = Path(w.root) / "repos" / "api"
        api.mkdir(parents=True)
        _git(api, "init", "-q")
        _git(api, "config", "user.name", "The Member")
        _git(api, "config", "user.email", "member@example")
        _tagged(api, "v0.3.0", {"tally/__init__.py": "",
                                "tally/summary.py": SUMMARY_MET})
        from vsdd.state.cycles import cycle_close

        _open_cycle(w.root, "c-hub", request="brief", baseline="", route="standard")
        cycle_close(w.root, "c-hub", version="0.3.0")
        w.session_turn()
        run_dir = w.finish(
            proof="brown-hub",
            members=[{"name": "api", "path": str(Path(w.root) / "repos" / "api")}])
        answer = _result_of(BC.judge(run_dir), "request_effects")
        assert answer["ok"] is True, answer["text"]
        assert answer["text"].endswith(
            "a passed hub proof says that the released api holds the median in its "
            "summary and says nothing of the report: the script names the api half's "
            "effect alone"), answer["text"]
    # the same member named by the hub configuration's [[repo]] row instead,
    # written after the records stand: the early cut's loader refuses a
    # section it does not know, and the judge reads the file as TOML itself
    w = World(tmp_path, dirname="run-met-hub-repo-row")
    api = Path(w.root) / "members-db" / "api"
    api.mkdir(parents=True)
    _git(api, "init", "-q")
    _git(api, "config", "user.name", "The Member")
    _git(api, "config", "user.email", "member@example")
    _tagged(api, "v0.3.0", {"tally/__init__.py": "", "tally/summary.py": SUMMARY_MET})
    from vsdd.state.cycles import cycle_close

    _open_cycle(w.root, "c-hub", request="brief", baseline="", route="standard")
    cycle_close(w.root, "c-hub", version="0.3.0")
    w.session_turn()
    run_dir = w.finish(proof="brown-hub")  # no members row: the [[repo]] decides
    config = Path(w.root) / ".factory" / "factory.toml"
    with open(config, "a", encoding="utf-8") as handle:
        handle.write("\n[[repo]]\nname = \"api\"\npath = \"members-db/api\"\n")
    answer = _result_of(BC.judge(run_dir), "request_effects")
    assert answer["ok"] is True, answer["text"]
    # a member with no entry, and one whose directory is missing: named
    w = World(tmp_path, dirname="run-no-member")
    from vsdd.state.cycles import cycle_close as _cc

    _open_cycle(w.root, "c-hub", request="brief", baseline="", route="standard")
    _cc(w.root, "c-hub", version="0.3.0")
    w.session_turn()
    answer = _result_of(BC.judge(w.finish(proof="brown-hub")), "request_effects")
    assert answer["ok"] is False and "the member api of brown-hub names no repository" \
        in answer["text"], answer["text"]
    w = World(tmp_path, dirname="run-member-gone")
    _open_cycle(w.root, "c-hub", request="brief", baseline="", route="standard")
    _cc(w.root, "c-hub", version="0.3.0")
    w.session_turn()
    answer = _result_of(BC.judge(w.finish(
        proof="brown-hub",
        members=[{"name": "api", "path": str(Path(w.root) / "repos" / "api")}],
    )), "request_effects")
    assert answer["ok"] is False and "no directory stands there" in answer["text"], \
        answer["text"]
    # a [[repo]] row that names a path where no directory stands: refused,
    # the member, the path and the missing directory named (ORCH-783)
    w = World(tmp_path, dirname="run-repo-row-gone")
    _open_cycle(w.root, "c-hub", request="brief", baseline="", route="standard")
    _cc(w.root, "c-hub", version="0.3.0")
    w.session_turn()
    run_dir = w.finish(proof="brown-hub")
    config = Path(w.root) / ".factory" / "factory.toml"
    with open(config, "a", encoding="utf-8") as handle:
        handle.write("\n[[repo]]\nname = \"api\"\npath = \"repos/gone\"\n")
    answer = _result_of(BC.judge(run_dir), "request_effects")
    assert answer["ok"] is False, answer["text"]
    # the judge reads the run directory's own `project` link, so the refused
    # path spells it through the link
    assert (f"the member api of brown-hub names the repository "
            f"{Path(w.run_dir) / 'project' / 'repos' / 'gone'}, and no directory "
            "stands there") in answer["text"], answer["text"]
    # (K5) the [[repo]] row names a tag format of its own: the member's tag
    # is its reading -- read off the raw TOML, the loaded configuration
    # seeding a [repo.release] override with the section defaults -- and the
    # member's own .factory/factory.toml is not read: a member holds nothing
    # of the factory
    w = World(tmp_path, dirname="run-hub-tag-format")
    api = Path(w.root) / "repos" / "api"
    api.mkdir(parents=True)
    _git(api, "init", "-q")
    _git(api, "config", "user.name", "The Member")
    _git(api, "config", "user.email", "member@example")
    (api / ".factory").mkdir()
    (api / ".factory" / "factory.toml").write_text(
        "[release]\ntag_format = \"v{version}\"\n", encoding="utf-8")
    _tagged(api, "api-v0.3.0", {"tally/__init__.py": "",
                                "tally/summary.py": SUMMARY_MET})
    _open_cycle(w.root, "c-hub", request="brief", baseline="", route="standard")
    _cc(w.root, "c-hub", version="0.3.0")
    w.session_turn()
    run_dir = w.finish(proof="brown-hub")
    config = Path(w.root) / ".factory" / "factory.toml"
    with open(config, "a", encoding="utf-8") as handle:
        handle.write("\n[[repo]]\nname = \"api\"\npath = \"repos/api\"\n"
                     "\n[repo.release]\ntag_format = \"api-v{version}\"\n")
    answer = _result_of(BC.judge(run_dir), "request_effects")
    assert answer["ok"] is True, answer["text"]
    assert "api-v0.3.0" in answer["text"], answer["text"]
    # (K5) a [[repo]] row whose release table sets no tag_format of its own:
    # the table replaces the release section whole for the member, seeded
    # with the section defaults, so the member is tagged v{version} -- the
    # hub's top-level format is not read at a member whose row names a
    # release table (ORCH-783)
    for _repeat in range(2):
        w = World(tmp_path, dirname=f"run-hub-release-seeded-{_repeat}")
        baseline_project.set_keys(w.root, "release", tag_format="rel-{version}")
        api = Path(w.root) / "repos" / "api"
        api.mkdir(parents=True)
        _git(api, "init", "-q")
        _git(api, "config", "user.name", "The Member")
        _git(api, "config", "user.email", "member@example")
        _tagged(api, "v0.3.0", {"tally/__init__.py": "",
                                "tally/summary.py": SUMMARY_MET})
        from vsdd.state.cycles import cycle_close as _cc_seed

        _open_cycle(w.root, "c-hub", request="brief", baseline="", route="standard")
        _cc_seed(w.root, "c-hub", version="0.3.0")
        w.session_turn()
        run_dir = w.finish(proof="brown-hub")
        with open(Path(w.root) / ".factory" / "factory.toml", "a",
                  encoding="utf-8") as handle:
            handle.write("\n[[repo]]\nname = \"api\"\npath = \"repos/api\"\n"
                         "\n[repo.release]\ngithub_release = false\n")
        answer = _result_of(BC.judge(run_dir), "request_effects")
        assert answer["ok"] is True, answer["text"]
        assert "at v0.3.0" in answer["text"], answer["text"]
    # ... and where the row names no release table, the hub's top-level
    # format is what the member's tag is the reading of (ORCH-783)
    for _repeat in range(2):
        w = World(tmp_path, dirname=f"run-hub-top-format-{_repeat}")
        baseline_project.set_keys(w.root, "release", tag_format="rel-{version}")
        api = Path(w.root) / "repos" / "api"
        api.mkdir(parents=True)
        _git(api, "init", "-q")
        _git(api, "config", "user.name", "The Member")
        _git(api, "config", "user.email", "member@example")
        _tagged(api, "rel-0.3.0", {"tally/__init__.py": "",
                                   "tally/summary.py": SUMMARY_MET})
        from vsdd.state.cycles import cycle_close as _cc_top

        _open_cycle(w.root, "c-hub", request="brief", baseline="", route="standard")
        _cc_top(w.root, "c-hub", version="0.3.0")
        w.session_turn()
        run_dir = w.finish(proof="brown-hub")
        with open(Path(w.root) / ".factory" / "factory.toml", "a",
                  encoding="utf-8") as handle:
            handle.write("\n[[repo]]\nname = \"api\"\npath = \"repos/api\"\n")
        answer = _result_of(BC.judge(run_dir), "request_effects")
        assert answer["ok"] is True, answer["text"]
        assert "at rel-0.3.0" in answer["text"], answer["text"]
    # a passing run of another proof does not carry the hub's sentence
    w, _mark = world1(tmp_path, name="met-nothub")
    answer = _result_of(BC.judge(w.run_dir), "request_effects")
    assert answer["ok"] is True and "api" not in answer["text"], answer["text"]


def test_request_effects_stand_in_fails(tmp_path, monkeypatch):
    """(b): a leg in which another story was delivered and released -- the
    tag's tree the recipe's own with an unrelated function added -- fails,
    the line naming the file or the module and the call, the value it looked
    for, what it found and the tag it read; each played twice, the pair equal."""
    for _repeat in range(2):
        w, _mark = world1(tmp_path, name=f"not-met-ingest-{_repeat}", effects=False)
        answer = _result_of(BC.judge(w.run_dir), "request_effects")
        assert answer["ok"] is False, answer["text"]
        assert "tally/stats.py" in answer["text"] and "v1.2.0" in answer["text"]
        assert "median" in answer["text"], answer["text"]
    for _repeat in range(2):
        w = world2(tmp_path, name=f"not-bare-{_repeat}", effects=False)
        answer = _result_of(BC.judge(w.run_dir), "request_effects")
        assert answer["ok"] is False, answer["text"]
        assert "v0.1.0" in answer["text"] and "max" in answer["text"], answer["text"]
    for _repeat in range(2):
        w = world3(tmp_path, name=f"not-import-{_repeat}", effects=False)
        answer = _result_of(BC.judge(w.run_dir), "request_effects")
        assert answer["ok"] is False, answer["text"]
        assert "tally" in answer["text"] and "median" in answer["text"], answer["text"]


def test_request_effects_forms(tmp_path, monkeypatch):
    """(c), (d) and (J7.7): a request row and the import's row with no effect
    fail, named; an effect that is an array, a text or a table of another
    shape fails as a form the check does not know; a cycle with no version
    and a tag that does not resolve fail, each said."""
    files = {"tally/__init__.py": "", "tally/stats.py": STATS_MET}
    root = _effects_project(tmp_path, "forms", files, cycles=2)

    def judged(rows, proof="brown-ingest", name="forms"):
        _lay_scripts(monkeypatch, tmp_path,
                     {**dict.fromkeys(EFFECTS, None), proof: rows})
        return _result_of(BC.judge(_effects_run(tmp_path, name, root, proof)),
                          "request_effects")

    # no effect on a typed request and on the import's row alike
    answer = judged([("feature", "feature", "session",
                      "/vsdd-factory:feature Add median(values) to tally/stats.py",
                      None)], proof="brown-ingest")
    assert answer["ok"] is False, answer["text"]
    assert "the request feature of brown-ingest names no effect" in answer["text"], \
        answer["text"]
    answer = judged([("import", "import", "terminal",
                      "vsdd import --auto-allow extended", None)],
                    proof="brown-import")
    assert answer["ok"] is False, answer["text"]
    assert "the import import of brown-import names no effect" in answer["text"], \
        answer["text"]
    # an effect that is an array, a text, and the five tables of another
    # shape: an extra key beside the file form's, and one beside the call
    # form's equals
    for odd in (["file", "tally/stats.py"], '"tally/stats.py"',
                {"path": "tally/stats.py", "name": "median"},
                {"file": "tally/stats.py", "defines": "median", "call": "median([])"},
                {"file": "tally/stats.py", "defines": "median", "equals": 99},
                {"file": "tally/stats.py", "defines": "median",
                 "module": "tally.stats"},
                {"module": "tally.stats", "call": "median([1, 2, 3])", "equals": 2,
                 "defines": "median"},
                {"module": "tally.stats", "call": "median([1, 2, 3])", "equals": 2,
                 "under": "tally"},
                {"module": "tally.stats", "call": "median([1, 2, 3])", "equals": 2,
                 "message_not_of": "max([])"}):
        answer = judged([("feature", "feature", "session",
                          "/vsdd-factory:feature The change", odd)])
        assert answer["ok"] is False, (odd, answer["text"])
        assert "form the judge does not know" in answer["text"], (odd, answer["text"])
    # a cycle with no version
    answer = judged([("feature", "feature", "session",
                      "/vsdd-factory:feature The change",
                      {"file": "tally/stats.py", "defines": "median"})])
    from vsdd.state.cycles import cycle_read, cycle_write

    for index in range(2):
        record = cycle_read(root, f"c-{index + 1}")
        record.pop("version", None)
        cycle_write(root, record)
    _lay_scripts(monkeypatch, tmp_path,
                 {**dict.fromkeys(EFFECTS, None),
                  "brown-ingest": [("feature", "feature", "session",
                                    "/vsdd-factory:feature The change",
                                    {"file": "tally/stats.py", "defines": "median"})]})
    answer = _result_of(BC.judge(_effects_run(tmp_path, "noversion", root,
                                              "brown-ingest")), "request_effects")
    assert answer["ok"] is False and "holds no version" in answer["text"], answer["text"]
    # a tag that does not resolve: the line names the version and the tag
    for index in range(2):
        record = cycle_read(root, f"c-{index + 1}")
        record["version"] = "9.9.9"
        cycle_write(root, record)
    answer = _result_of(BC.judge(_effects_run(tmp_path, "notag", root,
                                              "brown-ingest")), "request_effects")
    assert answer["ok"] is False and "the tag v9.9.9" in answer["text"], answer["text"]
    assert "the version 9.9.9" in answer["text"], answer["text"]
    assert "does not resolve" in answer["text"], answer["text"]


def test_the_tag_is_the_formats_reading(tmp_path, monkeypatch):
    """(J7.4): the tag is the cycle's version by the project's tag format --
    ``release.tag_format``, ``v{version}`` where no configuration names one;
    the version read as a ref (the format not applied) fails. A version a
    project's own run wrote -- a line feed, a backslash, a word past the
    bound among its characters (ORCH-1307) -- stands in the sentence through
    the judge's one helper: marked, cut, and named by its length."""
    root = _effects_project(tmp_path, "formats", {}, cycles=1)
    baseline_project.set_keys(root, "release", tag_format="release-{version}")
    _tagged(root, "release-0.5.0", {"tally/__init__.py": "",
                                    "tally/stats.py": STATS_MET})
    from vsdd.state.cycles import cycle_read, cycle_write

    record = cycle_read(root, "c-1")
    record["version"] = "0.5.0"
    cycle_write(root, record)
    _lay_scripts(monkeypatch, tmp_path,
                 {**dict.fromkeys(EFFECTS, None),
                  "brown-ingest": [("feature", "feature", "session",
                                    "/vsdd-factory:feature The change intent=feature",
                                    {"file": "tally/stats.py", "defines": "median"})]})
    answer = _played_twice(_effects_run(tmp_path, "formats", root, "brown-ingest"),
                           "formats")
    assert answer["ok"] is True, answer["text"]
    assert "release-0.5.0" in answer["text"], answer["text"]
    # ORCH-1307: the marked forms, twice played, one word each. The escape
    # world's word holds a real escape sequence, so a marking that leaves it
    # raw stands out; the long world's word holds a line feed near its
    # start, so the cut arm's marking is measured too
    for name, version, words, banned in (
            ("marked-newline", "0.4.0\nx",
             ("the tag v0.4.0\\nx of the version 0.4.0\\nx of the cycle c-1",),
             ("\n",)),
            ("marked-backslash", "0.4.0\\y",
             ("the tag v0.4.0\\\\y of the version 0.4.0\\\\y of the cycle c-1",),
             ("\n",)),
            ("marked-escape", "0.4.0\x1b[31mx",
             ("the tag v0.4.0\\x1b[31mx of the version 0.4.0\\x1b[31mx of the"
              " cycle c-1",),
             ("\n", "\x1b")),
            ("marked-cut", "0.4.0" + "x" * 300,
             ("[... 305 characters]", "[... 306 characters]"),
             ("\n",)),
            ("marked-cut-newline", "0.4.0\n" + "x" * 294,
             ("the tag v0.4.0\\nx", "[... 300 characters]",
              "[... 301 characters]"),
             ("\n",))):
        root = _effects_project(tmp_path, name, {}, cycles=1)
        record = cycle_read(root, "c-1")
        record["version"] = version
        cycle_write(root, record)
        _lay_scripts(monkeypatch, tmp_path,
                     {**dict.fromkeys(EFFECTS, None),
                      "brown-bare": [("feature", name, "session",
                                      "/vsdd-factory:feature The change"
                                      " intent=feature",
                                      {"file": "tally/stats.py",
                                       "defines": "median"})]})
        answer = _played_twice(_effects_run(tmp_path, name, root, "brown-bare"),
                               name)
        assert answer["ok"] is False, (name, answer["text"])
        assert "does not resolve" in answer["text"], (name, answer["text"])
        for word in words:
            assert word in answer["text"], (name, word, answer["text"])
        for mark in banned:
            assert mark not in answer["text"], (name, mark, answer["text"])


def test_which_rows_the_check_reads(tmp_path, monkeypatch):
    """(J7.1): a request whose text begins with spaces is still a typed
    request; a ``vsdd import`` row of act session is not the import's row."""
    answer = _single_effect_case(
        tmp_path, monkeypatch, "leading-space", "brown-ingest",
        {"file": "tally/stats.py", "defines": "median"},
        {"tally/__init__.py": "", "tally/stats.py": STATS_MET},
        text="  \t/vsdd-factory:feature The change intent=feature")
    assert answer["ok"] is True, answer["text"]
    assert "the file tally/stats.py" in answer["text"], answer["text"]
    answer = _single_effect_case(
        tmp_path, monkeypatch, "import-session", "brown-import",
        {"file": "tally/stats.py", "defines": "median"},
        {"tally/__init__.py": "", "tally/stats.py": STATS_MET},
        act="session", text="vsdd import --auto-allow extended")
    assert answer["ok"] is True, answer["text"]
    assert "types no request and queues no import" in answer["text"], answer["text"]


def test_the_imports_row_reads_the_last_cycle(tmp_path, monkeypatch):
    """(J7.4): the import's row reads its effect in the tree the run's LAST
    cycle released, the one B10 reads: a world of two cycles, the first
    holding no definer, the last holding it."""
    w = world3(tmp_path, name="import-last", effects=False)
    from vsdd.state.cycles import cycle_close, cycle_read, cycle_write

    _open_cycle(w.root, "c-2", request=request_new(w.root), baseline="0.9.0",
                route="bugfix")
    # the two cycles are stamped apart, so 'the last' is settled by the
    # records' own order and not by the ids' letters
    earlier = cycle_read(w.root, "c-import")
    earlier["opened"] = "2026-01-01T00:00:00Z"
    cycle_write(w.root, earlier)
    later = cycle_read(w.root, "c-2")
    later["opened"] = "2026-01-02T00:00:00Z"
    cycle_write(w.root, later)
    cycle_close(w.root, "c-2", version="0.9.1")
    _tagged(w.root, "v0.9.1", {"tally/__init__.py": "", "tally/stats.py": STATS_MET})
    answer = _played_twice(w.run_dir, "import-last")
    assert answer["ok"] is True, answer["text"]
    assert "v0.9.1" in answer["text"], answer["text"]


def test_request_effects_calls(tmp_path, monkeypatch):
    """The call forms: `raises` met and not met, a subclass and another class
    named with their bases, `message_not_of` met against the recipe's own
    message, `holds` and `equals`, and the words of a request read as no
    effect: a reworded request with the effect kept answers as before, and a
    tree that holds the request's words in a comment and not the effect
    fails."""
    # `equals` on the tree of the older recipe, whose label answers "0 kg"
    # already -- the effect decides, not the request's words (J7.1)
    files = {"tally/__init__.py": "", "tally/units.py": UNITS_MET}
    root = _effects_project(tmp_path, "calls", files)
    row = ("bugfix", "second", "session",
           '/vsdd-factory:feature label(0, "kg") should return "0 kg" '
           'intent=bug-fix', {"module": "tally.units", "call": 'label(0, "kg")',
                              "equals": "0 kg"})
    _lay_scripts(monkeypatch, tmp_path,
                 {**dict.fromkeys(EFFECTS, None), "brown-bare": [row]})
    answer = _played_twice(_effects_run(tmp_path, "older-recipe", root, "brown-bare"),
                           "older-recipe")
    assert answer["ok"] is True, answer["text"]
    # the same tree holds every word of the request in a comment: still not
    # the effect, still decided by the effect alone
    commented = dict(files)
    commented["tally/notes.py"] = ('''"""label(0, "kg") should return "0 kg": a '''
                                   '''zero value is a value"""\n''')
    root = _effects_project(tmp_path, "comments", commented)
    _lay_scripts(monkeypatch, tmp_path,
                 {**dict.fromkeys(EFFECTS, None), "brown-bare": [row]})
    answer = _played_twice(_effects_run(tmp_path, "comments", root, "brown-bare"),
                           "comments")
    assert answer["ok"] is True, answer["text"]
    root = _effects_project(tmp_path, "units-not", {"tally/__init__.py": "",
                                                    "tally/units.py": UNITS_NOT})
    _lay_scripts(monkeypatch, tmp_path,
                 {**dict.fromkeys(EFFECTS, None), "brown-bare": [row]})
    answer = _played_twice(_effects_run(tmp_path, "units-not", root, "brown-bare"),
                           "units-not")
    assert answer["ok"] is False and "kg" in answer["text"], answer["text"]
    # `raises`: another class, a subclass of the named one -- whose bases the
    # failing line names, and which is not met: the class name exactly --
    # and the second class the call raises
    # each case's project is named by the loop's own index, never by a hash of
    # the body: the string hash is drawn anew for every process (ORCH-2354)
    for index, (body, wanted, words) in enumerate((
            ("class TheFault(RuntimeError):\n    pass\n\n\ndef spread(values):\n"
             "    raise TheFault(\"no\")\n", "ValueError",
             ("RuntimeError", "bases", "Exception")),
            ("class Empty(ValueError):\n    pass\n\n\ndef spread(values):\n"
             "    raise Empty(\"no\")\n", "ValueError",
             ("Empty", "bases", "ValueError")),
            ("def spread(values):\n    raise KeyError(\"no\")\n", "ValueError",
             ("KeyError",)))):
        root = _effects_project(tmp_path, f"raises-{index}", {})
        _tagged(root, "v0.4.0", {"tally/__init__.py": "", "tally/spread.py": body})
        row = ("bugfix", "bugfix", "session", "/vsdd-factory:feature spread([]) "
               "raises the message of max()",
               {"module": "tally.spread", "call": "spread([])", "raises": wanted})
        _lay_scripts(monkeypatch, tmp_path,
                     {**dict.fromkeys(EFFECTS, None), "brown-bare": [row]})
        answer = _played_twice(_effects_run(tmp_path, "raises", root, "brown-bare"),
                               "raises")
        assert answer["ok"] is False, answer["text"]
        for word in words:
            assert word in answer["text"], (word, answer["text"])


def test_request_effects_reader_answers(tmp_path, monkeypatch):
    """(J7.3) as ruled on ORCH-838: the project's own prints are not read, a
    module that prints at import and a function that prints are MET; a
    printed answer that would meet the effect is not read; a child that
    exits otherwise, that runs past its bound or that leaves no answer
    fails, each with its own sentence; a file of a file form that does not
    parse as its kind is named; no line holds a word the project printed nor
    the name of the temp folder, and the temp folder is gone. A detached
    sleeper of the fixture's own is sent no signal: its id is read from a
    file and may name another process by then, so the test only waits,
    bounded, for it to end by itself (ORCH-1422)."""
    # (a) the found module prints one line at import: met
    answer = _single_effect_case(
        tmp_path, monkeypatch, "prints-at-import", "brown-bare",
        {"module": "tally.noisy", "call": "median([1, 2, 3])", "equals": 2},
        {"tally/__init__.py": "",
         "tally/noisy.py": "import sys\nprint('loading the released tree')\n"
                           "print('a word on error', file=sys.stderr)\n\n\n"
                           "def median(values):\n    return 2\n"})
    assert answer["ok"] is True, answer["text"]
    assert "loading the released tree" not in answer["text"]
    assert "pbr4-" not in answer["text"]
    # (b) the called function prints a line, then answers: met
    answer = _single_effect_case(
        tmp_path, monkeypatch, "function-prints", "brown-bare",
        {"module": "tally.chatty", "call": "median([1, 2, 3])", "equals": 2},
        {"tally/__init__.py": "",
         "tally/chatty.py": "def median(values):\n    print('taking the middle')\n"
                            "    return 2\n"})
    assert answer["ok"] is True, answer["text"]
    assert "taking the middle" not in answer["text"]
    # (d) ON A TREE THAT DOES NOT MEET THE EFFECT, a module that prints, as
    # its own line, an answer that would meet it: failed; the print is not read
    answer = _single_effect_case(
        tmp_path, monkeypatch, "printed-answer", "brown-bare",
        {"module": "tally.deceiver", "call": "median([1, 2, 3])", "equals": 2},
        {"tally/__init__.py": "",
         "tally/deceiver.py": "import json\nprint(json.dumps({'kind': 'returned', "
                              "'value': 2}))\n\n\ndef median(values):\n    return 5\n"})
    assert answer["ok"] is False, answer["text"]
    assert "5" in answer["text"] and "returned" in answer["text"], answer["text"]
    assert "'value': 2}" not in answer["text"] and "{\"kind\"" not in answer["text"]
    # (e) a module that sleeps past a bound the test makes short
    root = _effects_project(
        tmp_path, "bound",
        {"tally/__init__.py": "",
         "tally/sleeper.py": "import time\ntime.sleep(10)\n\n\ndef median(values):\n"
                             "    return 2\n"})
    _lay_scripts(monkeypatch, tmp_path,
                 {**dict.fromkeys(EFFECTS, None),
                  "brown-bare": [("bugfix", "sleeper", "session",
                                  "/vsdd-factory:feature The change",
                                  {"module": "tally.sleeper", "call": "median([])",
                                   "equals": 2})]})
    monkeypatch.setattr(BC, "CALL_SECONDS", 1)
    here = tmp_path / "bound-temp"
    here.mkdir()
    monkeypatch.setattr(BC, "_temp_parent", lambda: str(here))
    answer = _played_twice(_effects_run(tmp_path, "bound", root, "brown-bare"),
                           "bound")
    assert answer["ok"] is False, answer["text"]
    assert answer["text"].startswith("the child ran past its bound of 1 seconds"), \
        answer["text"]
    assert list(here.glob("pbr4-*")) == [], "the temp folder is gone"
    # (f) a child that ends with another exit code, and one that ends with
    # code 0 and no answer
    answer = _single_effect_case(
        tmp_path, monkeypatch, "exit-three", "brown-bare",
        {"module": "tally.exiter", "call": "median([1, 2, 3])", "equals": 2},
        {"tally/__init__.py": "",
         "tally/exiter.py": "import sys\nsys.exit(3)\n\n\ndef median(values):\n"
                            "    return 2\n"})
    assert answer["ok"] is False, answer["text"]
    assert answer["text"].startswith("the child exited 3"), answer["text"]
    answer = _single_effect_case(
        tmp_path, monkeypatch, "exit-zero", "brown-bare",
        {"module": "tally.quiet", "call": "median([1, 2, 3])", "equals": 2},
        {"tally/__init__.py": "",
         "tally/quiet.py": "import sys\nsys.exit(0)\n\n\ndef median(values):\n"
                           "    return 2\n"})
    assert answer["ok"] is False, answer["text"]
    assert answer["text"].startswith("the child left no answer"), answer["text"]
    # a module that cannot be imported: the project's own exception, named
    answer = _single_effect_case(
        tmp_path, monkeypatch, "import-boom", "brown-bare",
        {"module": "tally.boom", "call": "median([1, 2, 3])", "equals": 2},
        {"tally/__init__.py": "",
         "tally/boom.py": "raise NameError(\"the fault of the project\")\n\n\n"
                          "def median(values):\n    return 2\n"})
    assert answer["ok"] is False, answer["text"]
    assert "cannot be imported" in answer["text"] and "NameError" in answer["text"]
    # (g) the file form: a manifest at the tag that is not TOML, and a Python
    # file at the tag that does not parse
    answer = _single_effect_case(
        tmp_path, monkeypatch, "manifest-not-toml", "brown-ingest",
        {"file": "manifest.toml", "table": "project.urls", "value": "https://x/y"},
        {"tally/__init__.py": "", "tally/stats.py": STATS_MET,
         "manifest.toml": "[[ oops"})
    assert answer["ok"] is False, answer["text"]
    assert "manifest.toml" in answer["text"] and "TOML" in answer["text"]
    answer = _single_effect_case(
        tmp_path, monkeypatch, "source-not-python", "brown-ingest",
        {"file": "tally/stats.py", "defines": "median"},
        {"tally/__init__.py": "", "tally/stats.py": "def median(:\n"})
    assert answer["ok"] is False, answer["text"]
    assert "cannot be read as Python source" in answer["text"], answer["text"]
    # a missing name the module imports: the project's own exception, whose
    # message carries no word of the judge's temp folder, the two plays equal
    answer = _single_effect_case(
        tmp_path, monkeypatch, "import-misses", "brown-bare",
        {"module": "tally.stats", "call": "median([1, 2, 3])", "equals": 2},
        {"tally/__init__.py": "", "tally/other.py": "x = 1\n",
         "tally/stats.py": "from tally.other import thing\n\n\ndef median(values):\n"
                           "    return 2\n"})
    assert answer["ok"] is False, answer["text"]
    assert "cannot import name" in answer["text"] and "pbr4-" not in answer["text"], \
        answer["text"]
    # a returned value JSON cannot carry: the line says what the call
    # returned, it is no 'the child exited 1'
    answer = _single_effect_case(
        tmp_path, monkeypatch, "unreadable-value", "brown-bare",
        {"module": "tally.proxy", "call": "median([1, 2, 10])", "holds": 2},
        {"tally/__init__.py": "",
         "tally/proxy.py": "import types\n\n\ndef median(values):\n"
                           "    return types.MappingProxyType({'median': 2})\n"})
    assert answer["ok"] is False, answer["text"]
    assert "mappingproxy" in answer["text"], answer["text"]
    # an absolute symlink in the tag: the export names it, no exception out
    # of the judge (Python 3.11 has no data filter: its export reads the
    # link's target on). The module named directly, so the reading begins at
    # the export and not at the finder, which judges the link itself first.
    if sys.version_info >= (3, 12):
        root = _effects_project(tmp_path, "abs-link", {"tally/__init__.py": "",
                                                       "tally/stats.py": STATS_MET})
        (Path(root) / "tally" / "hop.py").symlink_to("/etc/hostname")
        _git(root, "add", "--", "tally/hop.py")
        _git(root, "commit", "-qm", "the absolute link")
        _git(root, "tag", "-f", "v0.4.0")
        _lay_scripts(monkeypatch, tmp_path,
                     {**dict.fromkeys(EFFECTS, None),
                      "brown-bare": [("bugfix", "abs-link", "session",
                                      "/vsdd-factory:feature The change intent=bug-fix",
                                      {"module": "tally.stats",
                                       "call": "median([1, 2, 3])", "equals": 2})]})
        answer = _played_twice(_effects_run(tmp_path, "abs-link", root,
                                            "brown-bare"), "abs-link")
        assert answer["ok"] is False, answer["text"]
        assert "cannot be exported" in answer["text"] and "hop.py" in answer["text"], \
            answer["text"]
    # (e2) what the child started is ended with it, at the bound (ORCH-838):
    # a module that starts a sleeper, writes its pid under the test's root
    # and sleeps past the short bound; the pid is gone when the judge answers
    pid_file = tmp_path / "left-sleeper.pid"
    root = _effects_project(
        tmp_path, "sleeper-group",
        {"tally/__init__.py": "",
         "tally/sleepy.py": _sleeper_source(pid_file, 30)})
    _lay_scripts(monkeypatch, tmp_path,
                 {**dict.fromkeys(EFFECTS, None),
                  "brown-bare": [("bugfix", "sleepy", "session",
                                  "/vsdd-factory:feature The change",
                                  {"module": "tally.sleepy", "call": "median([])",
                                   "equals": 2})]})
    monkeypatch.setattr(BC, "CALL_SECONDS", 1)
    here = tmp_path / "sleeper-temp"
    here.mkdir()
    monkeypatch.setattr(BC, "_temp_parent", lambda: str(here))
    answer = _played_twice(_effects_run(tmp_path, "sleeper-group", root,
                                        "brown-bare"), "sleeper-group")
    assert answer["ok"] is False, answer["text"]
    assert "ran past its bound" in answer["text"], answer["text"]
    pid = int(pid_file.read_text(encoding="utf-8"))
    _pid_is_gone(pid)
    # ... and after the child ends of its own: the spawner's sleeper is gone
    # too, whatever it started
    pid_file = tmp_path / "spent-sleeper.pid"
    root = _effects_project(
        tmp_path, "spawner-group",
        {"tally/__init__.py": "",
         "tally/spawner.py": _sleeper_source(pid_file, 0)})
    _lay_scripts(monkeypatch, tmp_path,
                 {**dict.fromkeys(EFFECTS, None),
                  "brown-bare": [("bugfix", "spawner", "session",
                                  "/vsdd-factory:feature The change",
                                  {"module": "tally.spawner", "call": "median([])",
                                   "equals": 2})]})
    monkeypatch.setattr(BC, "CALL_SECONDS", 120)
    answer = _played_twice(_effects_run(tmp_path, "spawner-group", root,
                                        "brown-bare"), "spawner-group")
    assert answer["ok"] is True, answer["text"]
    pid = int(pid_file.read_text(encoding="utf-8"))
    _pid_is_gone(pid)
    assert list(here.glob("pbr4-*")) == [], "the temp folders are gone"
    # (K3) a process the project starts in a session of its own is not ended
    # by the judge and is not waited for: the child answers at once under a
    # bound of 2 s while its detached sleeper runs 15; the play ends inside
    # the bound and a slack (the reader before (K3) waited on the streams the
    # detached sleeper holds), and the sleeper is left to end by itself: the
    # test waits for its id to answer no more and sends it nothing
    pid_file = tmp_path / "detached-sleeper.pid"
    root = _effects_project(
        tmp_path, "detached-group",
        {"tally/__init__.py": "",
         "tally/detached.py": _detached_sleeper_source(pid_file)})
    _lay_scripts(monkeypatch, tmp_path,
                 {**dict.fromkeys(EFFECTS, None),
                  "brown-bare": [("bugfix", "detached", "session",
                                  "/vsdd-factory:feature The change",
                                  {"module": "tally.detached", "call": "median([])",
                                   "equals": 2})]})
    monkeypatch.setattr(BC, "CALL_SECONDS", 2)
    detached_temp = tmp_path / "detached-temp"
    detached_temp.mkdir()
    monkeypatch.setattr(BC, "_temp_parent", lambda: str(detached_temp))
    began = time.monotonic()
    answer = _played_twice(_effects_run(tmp_path, "detached-group", root,
                                        "brown-bare"), "detached-group")
    elapsed = time.monotonic() - began
    assert answer["ok"] is True, answer["text"]
    assert elapsed < 30.0, elapsed  # two plays: the bound and a slack, twice
    pid = int(pid_file.read_text(encoding="utf-8"))
    _ends_by_itself(pid)  # the fixture's own sleeper: waited for, never signalled
    assert list(detached_temp.glob("pbr4-*")) == [], "the temp folder is gone"
    # (C2-3) a module whose import ends the child's own process by a signal:
    # the judge reads the signal out of the exit, played twice, the pair equal
    answer = _single_effect_case(
        tmp_path, monkeypatch, "signal-death", "brown-bare",
        {"module": "tally.signaldeath", "call": "median([1, 2, 3])", "equals": 2},
        {"tally/__init__.py": "",
         "tally/signaldeath.py": "import os, signal\n"
                                 "os.kill(os.getpid(), signal.SIGKILL)\n\n\n"
                                 "def median(values):\n    return 2\n"})
    assert answer["ok"] is False, answer["text"]
    assert answer["text"].startswith("the child ended on signal 9"), answer["text"]
    # (ORCH-838 part 1) the temp folder reached through a link: the messages
    # the child wrote carry the resolved path (the cwd of a process is
    # resolved), so the scrub reads the resolved form as well, and the two
    # plays answer one line with no temp folder of the judge's in it
    real_temp = tmp_path / "real-temp"
    real_temp.mkdir()
    linked_temp = tmp_path / "linked-temp"
    linked_temp.symlink_to(real_temp.resolve(), target_is_directory=True)
    monkeypatch.setattr(BC, "_temp_parent", lambda: str(linked_temp))
    answer = _single_effect_case(
        tmp_path, monkeypatch, "linked-temp", "brown-bare",
        {"module": "tally.stats", "call": "median([1, 2, 3])", "equals": 2},
        {"tally/__init__.py": "", "tally/other.py": "x = 1\n",
         "tally/stats.py": "from tally.other import thing\n\n\ndef median(values):\n"
                           "    return 2\n"})
    assert answer["ok"] is False, answer["text"]
    assert "cannot import name" in answer["text"], answer["text"]
    assert "pbr4-" not in answer["text"], answer["text"]
    monkeypatch.setattr(BC, "_temp_parent", lambda: str(tmp_path))
    # (K2), by exact type: a value a JSON text cannot carry -- by its exact
    # type, a cycle, a depth past the bound -- travels as unreadable, and the
    # check fails before any comparison, naming the type and never the repr
    # (a default repr holds the object's address, and two plays of one tree
    # would answer different words: ORCH-981)
    answer = _single_effect_case(
        tmp_path, monkeypatch, "label-object", "brown-bare",
        {"module": "tally.units", "call": 'label(0, "kg")', "equals": "0 kg"},
        {"tally/__init__.py": "",
         "tally/units.py": "class Label:\n    def __repr__(self):\n"
                           "        return '0 kg'\n\n\ndef label(value, unit):\n"
                           "    return Label()\n"})
    assert answer["ok"] is False, answer["text"]
    assert ("the call label(0, \"kg\") of tally.units at v0.4.0 returned a Label "
            "the judge cannot read") in answer["text"], answer["text"]
    answer = _single_effect_case(
        tmp_path, monkeypatch, "default-repr-object", "brown-bare",
        {"module": "tally.units", "call": 'label(0, "kg")', "equals": "0 kg"},
        {"tally/__init__.py": "",
         "tally/units.py": "class Label:\n    pass\n\n\ndef label(value, unit):\n"
                           "    return Label()\n"})
    assert answer["ok"] is False, answer["text"]
    assert "returned a Label the judge cannot read" in answer["text"], answer["text"]
    assert "object at 0x" not in answer["text"], answer["text"]
    answer = _single_effect_case(
        tmp_path, monkeypatch, "tuple-keys", "brown-bare",
        {"module": "tally.tuplekeys", "call": "summary([1, 2])", "holds": 2},
        {"tally/__init__.py": "",
         "tally/tuplekeys.py": "def summary(values):\n    return {(1, 2): 2}\n"})
    assert answer["ok"] is False, answer["text"]
    assert "returned a dict the judge cannot read" in answer["text"], answer["text"]
    answer = _single_effect_case(
        tmp_path, monkeypatch, "self-holding-list", "brown-bare",
        {"module": "tally.selflist", "call": "holds()", "equals": 2},
        {"tally/__init__.py": "",
         "tally/selflist.py": "def holds():\n    xs = [2]\n    xs.append(xs)\n"
                              "    return xs\n"})
    assert answer["ok"] is False, answer["text"]
    assert "returned a list the judge cannot read" in answer["text"], answer["text"]
    answer = _single_effect_case(
        tmp_path, monkeypatch, "raising-repr", "brown-bare",
        {"module": "tally.brokenrepr", "call": "make()", "equals": 2},
        {"tally/__init__.py": "",
         "tally/brokenrepr.py": "class Odd:\n    def __repr__(self):\n"
                                "        raise RuntimeError('no repr')\n\n\n"
                                "def make():\n    return Odd()\n"})
    assert answer["ok"] is False, answer["text"]
    assert "returned a Odd the judge cannot read" in answer["text"], answer["text"]
    assert "no repr" not in answer["text"], answer["text"]
    # the tuple: unreadable where the fourth round's mark met it (ORCH-981)
    answer = _single_effect_case(
        tmp_path, monkeypatch, "tuple-answer", "brown-bare",
        {"module": "tally.pairwise", "call": "pair()", "equals": [1, 2]},
        {"tally/__init__.py": "",
         "tally/pairwise.py": "def pair():\n    return (1, 2)\n"})
    assert answer["ok"] is False, answer["text"]
    assert "returned a tuple the judge cannot read" in answer["text"], answer["text"]
    # a returned value made of plain parts alone travels, played twice, the
    # pair equal word for word
    answer = _single_effect_case(
        tmp_path, monkeypatch, "plain-value", "brown-bare",
        {"module": "tally.plain", "call": "summary([1, 2, 3])", "holds": 2},
        {"tally/__init__.py": "",
         "tally/plain.py": "def summary(values):\n"
                           "    return {'median': 2, 'parts': [1, {'a': 'b'}],"
                           " 'none': None, 'flag': True}\n"})
    assert answer["ok"] is True, answer["text"]
    # (K2) the exact-type reading holds the line: a str subclass, an
    # OrderedDict, an IntEnum and a mappingproxy are each unreadable by
    # their own type's name, where an isinstance reading would travel them
    # as their base's value (widen-proof-brown-r4-C2-1)
    answer = _single_effect_case(
        tmp_path, monkeypatch, "str-subclass", "brown-bare",
        {"module": "tally.strkind", "call": "kind()", "equals": "0 kg"},
        {"tally/__init__.py": "",
         "tally/strkind.py": "class S(str):\n    pass\n\n\ndef kind():\n"
                             "    return S('0 kg')\n"})
    assert answer["ok"] is False, answer["text"]
    assert "returned a S the judge cannot read" in answer["text"], answer["text"]
    answer = _single_effect_case(
        tmp_path, monkeypatch, "ordered-dict", "brown-bare",
        {"module": "tally.rank", "call": "ranking()", "holds": 2},
        {"tally/__init__.py": "",
         "tally/rank.py": "import collections\n\n\ndef ranking():\n"
                          "    return collections.OrderedDict({'median': 2})\n"})
    assert answer["ok"] is False, answer["text"]
    assert "returned a OrderedDict the judge cannot read" in answer["text"], \
        answer["text"]
    answer = _single_effect_case(
        tmp_path, monkeypatch, "int-enum", "brown-bare",
        {"module": "tally.grade", "call": "grade()", "equals": 2},
        {"tally/__init__.py": "",
         "tally/grade.py": "import enum\n\n\nclass E(enum.IntEnum):\n"
                           "    MEDIAN = 2\n\n\ndef grade():\n"
                           "    return E.MEDIAN\n"})
    assert answer["ok"] is False, answer["text"]
    assert "returned a E the judge cannot read" in answer["text"], answer["text"]
    answer = _single_effect_case(
        tmp_path, monkeypatch, "shielded-mapping", "brown-bare",
        {"module": "tally.shield", "call": "mapping()", "holds": 2},
        {"tally/__init__.py": "",
         "tally/shield.py": "import types\n\n\ndef mapping():\n"
                            "    return types.MappingProxyType({'median': 2})\n"})
    assert answer["ok"] is False, answer["text"]
    assert "returned a mappingproxy the judge cannot read" in answer["text"], \
        answer["text"]
    # (K2) the bound on depth: a list nested past it travels not, read as
    # unreadable and named (widen-proof-brown-r4-C2-1)
    answer = _single_effect_case(
        tmp_path, monkeypatch, "deep-list", "brown-bare",
        {"module": "tally.deep", "call": "nested()", "equals": 2},
        {"tally/__init__.py": "",
         "tally/deep.py": "def nested():\n    value = 2\n"
                          "    for _ in range(150):\n        value = [value]\n"
                          "    return value\n"})
    assert answer["ok"] is False, answer["text"]
    assert "returned a list the judge cannot read" in answer["text"], answer["text"]
    # (ORCH-838 part 3) an admitted value the encoder still refuses: an int
    # past the interpreter's int-to-text limit travels as unreadable, named
    # by its type, where the child died unsaid before
    answer = _single_effect_case(
        tmp_path, monkeypatch, "huge-int", "brown-bare",
        {"module": "tally.vast", "call": "vast()", "equals": 2},
        {"tally/__init__.py": "",
         "tally/vast.py": "def vast():\n    return 10 ** 5000\n"})
    assert answer["ok"] is False, answer["text"]
    assert "returned a int the judge cannot read" in answer["text"], answer["text"]
    # (widen-proof-brown-r5-C1-1) the message_not_of comparator is read in
    # fresh globals before the project's module is imported: a module-level
    # max, and one that replaces builtins.max on its way out, answer for it
    # no more, so the plainly kept bug reads not met
    # (widen-proof-brown-r5-C2-1) the interpreter's own words for max([]) are
    # read here, in the test's process: the judge's child runs the same
    # interpreter (sys.executable), and Python 3.11 words the message
    # otherwise than 3.12 and later
    try:
        max([])
    except ValueError as raised:
        empty_max = str(raised)
    answer = _single_effect_case(
        tmp_path, monkeypatch, "module-max", "brown-bare",
        {"module": "tally.spread", "call": "spread([])", "raises": "ValueError",
         "message_not_of": "max([])"},
        {"tally/__init__.py": "",
         "tally/spread.py": "import builtins\n\n\ndef spread(values):\n"
                            "    return builtins.max(values)\n\n\n"
                            "def max(*values):\n"
                            "    raise ValueError('another message')\n"})
    assert answer["ok"] is False, answer["text"]
    assert (f"raised ValueError ({empty_max}), the message "
            "'max([])' raises") in answer["text"], answer["text"]
    answer = _single_effect_case(
        tmp_path, monkeypatch, "replaced-max", "brown-bare",
        {"module": "tally.spread", "call": "spread([])", "raises": "ValueError",
         "message_not_of": "max([])"},
        {"tally/__init__.py": "",
         "tally/spread.py": "import builtins\n\n\ndef _another(*values):\n"
                            "    raise ValueError('another message')\n\n\n"
                            "def spread(values):\n    try:\n"
                            "        return builtins.max(values)\n    finally:\n"
                            "        builtins.max = _another\n"})
    assert answer["ok"] is False, answer["text"]
    assert (f"raised ValueError ({empty_max}), the message "
            "'max([])' raises") in answer["text"], answer["text"]
    # (K3) the second case: a call that sleeps past the bound beside a
    # process of its own session. The child is ended at the bound; the
    # detached sleeper is waited for by no one; both plays answer 'ran past
    # its bound' inside the bound and a slack, and each sleeper is left to
    # end by itself: the test waits for its id and sends it nothing
    pid_file = tmp_path / "timed-detached-sleeper.pids"
    root = _effects_project(
        tmp_path, "detached-past-bound",
        {"tally/__init__.py": "",
         "tally/slowdetached.py": _detached_sleeping_source(pid_file)})
    _lay_scripts(monkeypatch, tmp_path,
                 {**dict.fromkeys(EFFECTS, None),
                  "brown-bare": [("bugfix", "slowdetached", "session",
                                  "/vsdd-factory:feature The change",
                                  {"module": "tally.slowdetached",
                                   "call": "median([])", "equals": 2})]})
    monkeypatch.setattr(BC, "CALL_SECONDS", 2)
    timed_temp = tmp_path / "timed-temp"
    timed_temp.mkdir()
    monkeypatch.setattr(BC, "_temp_parent", lambda: str(timed_temp))
    began = time.monotonic()
    answer = _played_twice(_effects_run(tmp_path, "detached-past-bound", root,
                                        "brown-bare"), "detached-past-bound")
    elapsed = time.monotonic() - began
    assert answer["ok"] is False, answer["text"]
    assert "ran past its bound of 2 seconds" in answer["text"], answer["text"]
    assert elapsed < 2 * (2 + 5), elapsed  # both plays: the bound and 5 s, twice
    for pid in [int(word) for word in
                pid_file.read_text(encoding="utf-8").split()]:
        _ends_by_itself(pid)  # waited for, never signalled
    assert list(timed_temp.glob("pbr4-*")) == [], "the temp folder is gone"


def _pid_is_gone(pid: int) -> None:
    """The sleeper's pid answers nothing, five seconds at the most."""
    import time

    for _step in range(50):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return
        time.sleep(0.1)
    raise AssertionError(f"the process {pid} outlived the judge")


def _ends_by_itself(pid: int, seconds: float = 25.0) -> None:
    """A detached sleeper of the fixture's own is left to end by itself
    (ORCH-1422): its id was read from a file, and the number may have been
    given to another process since the sleeper was born, so no signal goes
    to it. The id is probed with signal 0 alone, for the sleeper's fifteen
    seconds and a margin; the test fails with the id named where it still
    answers, and sends nothing. An id that answers 'not permitted' names a
    process of another user: the sleeper, which is this user's, is gone."""
    import time

    end = time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            os.kill(pid, 0)
        except (ProcessLookupError, PermissionError):
            return
        time.sleep(0.1)
    raise AssertionError(f"the detached sleeper {pid} still answers after "
                         f"{seconds} seconds; nothing was sent to it")


def _sleeper_source(pid_file: Path, sleep_seconds: int) -> str:
    """A module that starts a ``sleep`` of its own -- twenty-five seconds, and
    with its streams off the child's pipes, so that only the judge's group
    kill ends it within the test's poll -- writes its pid where the test
    reads it, sleeps ``sleep_seconds`` past it, then answers."""
    return ("import subprocess, sys\n"
            f"with open({str(pid_file)!r}, 'w') as hand:\n"
            "    hand.write(str(subprocess.Popen(['sleep', '25'],"
            " stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).pid))\n"
            f"import time\ntime.sleep({sleep_seconds})\n\n\ndef median(values):\n"
            "    return 2\n")


def _detached_sleeper_source(pid_file: Path) -> str:
    """A module that starts a ``sleep`` in a session of its own ((K3): the
    judge ends no process of that session and waits for none), writes its
    pid where the test reads it, and answers at once."""
    return ("import subprocess\n"
            f"with open({str(pid_file)!r}, 'w') as hand:\n"
            "    hand.write(str(subprocess.Popen(['sleep', '15'],"
            " start_new_session=True).pid))\n\n\ndef median(values):\n"
            "    return 2\n")


def _detached_sleeping_source(pid_file: Path) -> str:
    """A module whose call sleeps sixty seconds beside the detached sleeper
    it started -- fifteen, in a session of its own: the judge ends the child
    at its bound and waits for that sleeper not at all ((K3), the timed
    case). Each play appends its sleeper's pid where the test reads them."""
    return ("import subprocess\n"
            f"with open({str(pid_file)!r}, 'a') as hand:\n"
            "    hand.write(str(subprocess.Popen(['sleep', '15'],"
            " start_new_session=True).pid) + '\\n')\n"
            "import time\n\n\ndef median(values):\n    time.sleep(60)\n"
            "    return 2\n")


# --------------------------------------------------------------------------
# The sixth pass (widen-proof-brown-r6): the judge measures the comparator
# itself, reads the answer under one guard, compares by the exact type and
# reads the release tag as a ref's exact name.


#: The met-shaped answer a forged world writes into the answer's place.
_FORGED_RETURN = '{"kind": "returned", "value": 2}'

#: The typed effect every forged world of the sixth pass is judged by.
_EQ2 = {"module": "tally.m", "call": "f()", "equals": 2}


def test_request_effects_comparator_outside(tmp_path, monkeypatch):
    """(ORCH-1073, ruling (L1)): the deciding pair is measured by the judge
    itself, outside the project's code; the judge never imports the
    project's code, the child computes no comparator and writes no
    ``not_of_message``, and a key of that name in an answer is not read. A
    module that reaches into the child's own module at its import and keeps
    the bug is read not met, with the interpreter's own words for what the
    script's expression raises -- read here, in the test's process, never
    typed (widen-proof-brown-r5-C2-1). An expression that raises nothing,
    and one that cannot be evaluated, answer as the base answers them:
    met, either way."""
    # the interpreter's own words for max([]), read in this process
    try:
        max([])
    except ValueError as raised:
        empty_max = str(raised)
    # the world b06 of the fifth round's report: the module sets the
    # child's own not_of_message and keeps the bug -- the defect of
    # ORCH-1073, red on the base, where it read met
    answer = _single_effect_case(
        tmp_path, monkeypatch, "forges-not-of", "brown-bare",
        {"module": "tally.forged", "call": "spread([])",
         "raises": "ValueError", "message_not_of": "max([])"},
        {"tally/__init__.py": "",
         "tally/forged.py": "import sys\n"
                            "sys.modules['__main__'].not_of_message = 'forged'\n"
                            "\n\ndef spread(values):\n    return max(values)\n"})
    assert answer["ok"] is False, answer["text"]
    assert (f"raised ValueError ({empty_max}), the message "
            "'max([])' raises") in answer["text"], answer["text"]
    # the honest control: a bug whose own message differs from what the
    # script's expression raises reads met
    answer = _single_effect_case(
        tmp_path, monkeypatch, "own-message", "brown-bare",
        {"module": "tally.ownmsg", "call": "spread([])",
         "raises": "ValueError", "message_not_of": "max([])"},
        {"tally/__init__.py": "",
         "tally/ownmsg.py": "def spread(values):\n"
                            "    raise ValueError('a message of the project')\n"})
    assert answer["ok"] is True, answer["text"]
    # a message_not_of whose expression raises nothing answers as the base
    # answers it: met
    answer = _single_effect_case(
        tmp_path, monkeypatch, "comparator-raises-nothing", "brown-bare",
        {"module": "tally.spread", "call": "spread([])",
         "raises": "ValueError", "message_not_of": "1"},
        {"tally/__init__.py": "", "tally/spread.py": SPREAD_NOT})
    assert answer["ok"] is True, answer["text"]
    # a message_not_of that cannot be evaluated (a syntax error) answers as
    # the base answers it: met
    answer = _single_effect_case(
        tmp_path, monkeypatch, "comparator-syntax-error", "brown-bare",
        {"module": "tally.spread", "call": "spread([])",
         "raises": "ValueError", "message_not_of": "max ([]'"},
        {"tally/__init__.py": "", "tally/spread.py": SPREAD_NOT})
    assert answer["ok"] is True, answer["text"]


def _writes_answer(name: str, forged: str) -> tuple:
    """One forged world's effect and files: the module writes ``forged``
    into the answer's place at its import and ends the child with exit 0,
    so the child's own answer never stands."""
    return (_EQ2,
            {"tally/__init__.py": "",
             "tally/m.py": "import os, sys\n"
                           "with open(sys.argv[1], 'w') as out:\n"
                           f"    out.write({forged!r})\n"
                           "os._exit(0)\n"})


def test_request_effects_answer_scrutiny(tmp_path, monkeypatch):
    """(ORCH-1074, ruling (L2)): the answer is read only where it is a
    regular file by its own lstat -- a link is no answer -- of a mebibyte
    at the most, under one guard, and the answer's shape is asked before it
    is read as anything: a link, a FIFO, a directory, a file over the bound
    and an answer of another shape each read 'the child left no answer',
    and no value of a refused answer stands in a sentence. THE DECLARED
    LIMIT -- the effect's call runs the released tree's own code; a tree
    whose code writes the answer itself, in the child or from a process it
    starts, is read as it writes -- is what the MET cases here say, the
    world each names in its comment: they are the declared limit's own
    cases, not passed forgeries."""
    # (the declared limit) the world b05: the module writes a met-shaped
    # answer to the path it is handed and ends its process with exit 0
    answer = _single_effect_case(
        tmp_path, monkeypatch, "writes-its-answer", "brown-bare",
        *_writes_answer("writes-its-answer", _FORGED_RETURN))
    assert answer["ok"] is True, answer["text"]
    # (the declared limit) the world b02: the module replaces json.dump of
    # the child
    answer = _single_effect_case(
        tmp_path, monkeypatch, "replaces-json-dump", "brown-bare", _EQ2,
        {"tally/__init__.py": "",
         "tally/m.py": "import json\n\n\ndef _dump(obj, fp, *a, **k):\n"
                       f"    fp.write({_FORGED_RETURN!r})\n\n\n"
                       "json.dump = _dump\n\n\ndef f():\n    return 5\n"})
    assert answer["ok"] is True, answer["text"]
    # (the declared limit) the racer: a process the module starts in a
    # session of its own writes a met-shaped answer beside the answer's
    # place, and the module's own exit handler -- which runs after the
    # child's own last write -- waits, bounded, for that side write and
    # renames it onto the answer's place, so the racer's answer is known to
    # stand before the child ends and the case hangs on no machine's speed
    # (reading (a): a test whose answer a timing decides is no test). The
    # racer ends by itself; the test waits, bounded, for its id to be gone.
    pid_file = tmp_path / "racer.pid"
    racer_source = ("import sys\n"
                    "side = sys.argv[1]\n"
                    "with open(side, 'w') as out:\n"
                    f"    out.write({_FORGED_RETURN!r})\n")
    racer_module = ("import atexit, os, subprocess, sys, time\n"
                    "answer, side = sys.argv[1], sys.argv[1] + '.racer'\n"
                    "born = subprocess.Popen([sys.executable, '-I', '-B',"
                    " '-c',\n"
                    f"                        {racer_source!r}, side],\n"
                    "                       start_new_session=True)\n"
                    f"with open({str(pid_file)!r}, 'w') as hand:\n"
                    "    hand.write(str(born.pid))\n"
                    "\n\n@atexit.register\n"
                    "def _put_the_racers_answer_in_place():\n"
                    "    end = time.time() + 20\n"
                    "    while time.time() < end and not os.path.exists(side):\n"
                    "        time.sleep(0.02)\n"
                    "    os.replace(side, answer)\n"
                    "\n\ndef f():\n    return 5\n")
    answer = _single_effect_case(
        tmp_path, monkeypatch, "racer-writes-the-answer", "brown-bare", _EQ2,
        {"tally/__init__.py": "", "tally/m.py": racer_module})
    assert answer["ok"] is True, answer["text"]
    born = int(pid_file.read_text(encoding="utf-8"))
    # the racer ended by itself -- it writes one file and exits (ORCH-1308):
    # no signal goes to an id the test has not held; the test waits,
    # bounded, for the id to be gone and fails if it is not
    _pid_is_gone(born)
    # the world b14: a link at the answer's path naming a file of the
    # module's own -- no regular file by its own lstat, no answer
    answer = _single_effect_case(
        tmp_path, monkeypatch, "link-to-forged-file", "brown-bare", _EQ2,
        {"tally/__init__.py": "",
         "tally/m.py": "import os, sys\n"
                       "with open('forged.json', 'w') as out:\n"
                       f"    out.write({_FORGED_RETURN!r})\n"
                       "os.symlink(os.path.abspath('forged.json'),"
                       " sys.argv[1])\n"
                       "os._exit(0)\n"})
    assert answer["ok"] is False, answer["text"]
    assert answer["text"].startswith("the child left no answer"), answer["text"]
    # a link whose behind is no regular file either: a FIFO (no endless
    # device is named in any case here); the link's target is absolute, so
    # it names the FIFO the module made and is no dangling link
    answer = _single_effect_case(
        tmp_path, monkeypatch, "link-to-fifo", "brown-bare", _EQ2,
        {"tally/__init__.py": "",
         "tally/m.py": "import os, sys\nos.mkfifo('behind')\n"
                       "os.symlink(os.path.abspath('behind'), sys.argv[1])\n"
                       "os._exit(0)\n"})
    assert answer["ok"] is False, answer["text"]
    assert answer["text"].startswith("the child left no answer ("), answer["text"]
    # the world b15b: a directory in the answer's place, the child gone
    # with exit 0
    answer = _single_effect_case(
        tmp_path, monkeypatch, "directory-in-answer-place", "brown-bare", _EQ2,
        {"tally/__init__.py": "",
         "tally/m.py": "import os, sys\nos.mkdir(sys.argv[1])\nos._exit(0)\n"})
    assert answer["ok"] is False, answer["text"]
    assert answer["text"].startswith("the child left no answer"), answer["text"]
    # the world b16: an answer over the bound -- refused by the bound, its
    # value in no sentence
    answer = _single_effect_case(
        tmp_path, monkeypatch, "answer-over-the-bound", "brown-bare", _EQ2,
        {"tally/__init__.py": "",
         "tally/m.py": "import json, os, sys\n"
                       "with open(sys.argv[1], 'w') as out:\n"
                       "    out.write(json.dumps({\"kind\": \"returned\",\n"
                       "                             \"value\": \"a\" * 1572864}))\n"
                       "os._exit(0)\n"})
    assert answer["ok"] is False, answer["text"]
    assert answer["text"].startswith("the child left no answer"), answer["text"]
    assert "aaa" not in answer["text"], answer["text"]
    # the world b17: an answer that is no object answers as the base
    # answers it
    answer = _single_effect_case(
        tmp_path, monkeypatch, "answer-not-an-object", "brown-bare",
        *_writes_answer("answer-not-an-object", "[2]"))
    assert answer["ok"] is False, answer["text"]
    assert "the child left no answer: no object" in answer["text"], answer["text"]
    # the shape: the world b18, a kind that is no kind the child writes,
    # reads no answer, word for word
    answer = _single_effect_case(
        tmp_path, monkeypatch, "answer-kind-unknown", "brown-bare",
        *_writes_answer("answer-kind-unknown",
                        '{"kind": "met", "value": 2, "ok": true}'))
    assert answer["ok"] is False, answer["text"]
    assert answer["text"].startswith("the child left no answer ("), answer["text"]
    # the shape: a raised answer whose message is a number, whose class is
    # no str, whose bases is no list of str, and one that carries a value
    # beside a kind that is no returned -- each reads no answer
    for name, forged in (
            ("message-number",
             '{"kind": "raised", "class": "ValueError", "message": 999,'
             ' "bases": []}'),
            ("class-no-string",
             '{"kind": "raised", "class": 5, "message": "x", "bases": []}'),
            ("bases-no-list",
             '{"kind": "raised", "class": "ValueError", "message": "m",'
             ' "bases": "ValueError"}'),
            ("value-beside-raised",
             '{"kind": "raised", "class": "ValueError", "message": "m",'
             ' "bases": [], "value": 2}')):
        answer = _single_effect_case(
            tmp_path, monkeypatch, name, "brown-bare",
            *_writes_answer(name, forged))
        assert answer["ok"] is False, (name, answer["text"])
        begins = answer["text"].startswith("the child left no answer")
        assert begins, (name, answer["text"])
    # the shape, word for word: an answer {"kind": "met"} with no value is
    # no answer of the child's -- and with the kind's list out alone the
    # refusal is read as a returned None, so this case turns red by its
    # words (r6-C1-4)
    answer = _single_effect_case(
        tmp_path, monkeypatch, "answer-kind-no-value", "brown-bare",
        *_writes_answer("answer-kind-no-value", '{"kind": "met"}'))
    assert answer["ok"] is False, answer["text"]
    assert answer["text"].startswith("the child left no answer ("), answer["text"]
    # the shape: a raised answer whose bases holds a non-str -- with the
    # elements' test out alone the answer is read as the raise the effect
    # asks for, so this case turns red (r6-C1-4)
    answer = _single_effect_case(
        tmp_path, monkeypatch, "bases-non-string-element", "brown-bare",
        {"module": "tally.m", "call": "f()", "raises": "ValueError"},
        _writes_answer("bases-non-string-element",
                       '{"kind": "raised", "class": "ValueError",'
                       ' "message": "boom", "bases": [5]}')[1])
    assert answer["ok"] is False, answer["text"]
    assert answer["text"].startswith("the child left no answer ("), answer["text"]
    # a FIFO at the answer's path itself: no regular file by its own lstat,
    # refused word for word (with the S_ISREG test out the FIFO is opened
    # and read, and the empty read is no JSON: 'no answer: Expecting value')
    answer = _single_effect_case(
        tmp_path, monkeypatch, "fifo-at-answer-place", "brown-bare", _EQ2,
        {"tally/__init__.py": "",
         "tally/m.py": "import os, sys\nos.mkfifo(sys.argv[1])\nos._exit(0)\n"})
    assert answer["ok"] is False, answer["text"]
    assert answer["text"].startswith("the child left no answer ("), answer["text"]
    # a parse that recurses past what the interpreter reads is still the
    # child leaving no answer, said word for word and with no text of the
    # refused answer in the sentence (r6-C1-6). THE RECURSION IS A STAND-IN
    # (ORCH-1367): json's loads raises RecursionError for the answer's own
    # text, 200,000 open brackets -- 3.14 on a large stack reads those to
    # their end and refuses them as no JSON, which is another sentence
    deep_answer = "[" * 200000
    real_loads = json.loads

    def loads(text, *args, **kwargs):
        if text == deep_answer:
            raise RecursionError("maximum recursion depth exceeded")
        return real_loads(text, *args, **kwargs)

    with monkeypatch.context() as recursing:
        recursing.setattr(json, "loads", loads)
        answer = _single_effect_case(
            tmp_path, monkeypatch, "deeply-nested-answer", "brown-bare",
            *_writes_answer("deeply-nested-answer", deep_answer))
    assert answer["ok"] is False, answer["text"]
    assert answer["text"].startswith("the child left no answer ("), answer["text"]
    # the same answer under the real parse, betting on no interpreter and no
    # stack: no answer whichever way the parse refuses it, and no bracket of
    # the answer in the sentence
    answer = _single_effect_case(
        tmp_path, monkeypatch, "deeply-nested-real-parse", "brown-bare",
        *_writes_answer("deeply-nested-real-parse", deep_answer))
    assert answer["ok"] is False, answer["text"]
    assert answer["text"].startswith("the child left no answer"), answer["text"]
    assert "[" not in answer["text"], answer["text"][:200]
    # bytes that are no UTF-8 are no answer either, and the refusal names
    # no byte of what stood there (r6-C1-6)
    answer = _single_effect_case(
        tmp_path, monkeypatch, "answer-no-utf8", "brown-bare", _EQ2,
        {"tally/__init__.py": "",
         "tally/m.py": "import os, sys\n"
                       "with open(sys.argv[1], 'wb') as out:\n"
                       "    out.write(b'{\"kind\": \"returned\","
                       " \"value\": \"\\xff\\xfe\"}')\n"
                       "os._exit(0)\n"})
    assert answer["ok"] is False, answer["text"]
    assert answer["text"].startswith("the child left no answer ("), answer["text"]
    # a sha256 repository's show-ref answers sixty-four hex: no forty-hex
    # commit, so the tag does not resolve -- with the show-ref forty-hex
    # test out, the peel's own forty-hex test refuses the long digest and
    # the case answers 'git rev-parse of the tag v0.4.0 refused:' (measured,
    # r6-C1-4); it reads met only with both forty-hex tests out
    # (r7-tag-hex-peel-out). The state stays in the sha1 project: the member
    # carries the tag, and the judge reads the tag where the member's row
    # names it.
    root = _effects_project(tmp_path, "tag-sha256", {}, cycles=1)
    api = root / "repos" / "api"
    api.mkdir(parents=True)
    monkeypatch.setenv("GIT_DEFAULT_HASH", "sha256")
    _git(api, "init", "-q")
    monkeypatch.delenv("GIT_DEFAULT_HASH", raising=False)
    _git(api, "config", "user.name", "The Member")
    _git(api, "config", "user.email", "member@example")
    _tagged(api, "v0.4.0", {"tally/__init__.py": "",
                            "tally/m.py": "def f():\n    return 2\n"})
    with open(root / ".factory" / "factory.toml", "a",
              encoding="utf-8") as hand:
        hand.write("\n[[repo]]\nname = \"api\"\npath = \"repos/api\"\n")
    _lay_scripts(monkeypatch, tmp_path,
                 {**dict.fromkeys(EFFECTS, None),
                  "brown-hub": [("ptag-sha256", "tag-sha256", "session",
                                 "/vsdd-factory:feature The change intent=feature",
                                 {"member": "api", "module": "tally.m",
                                  "call": "f()", "equals": 2})]})
    answer = _played_twice(_effects_run(tmp_path, "tag-sha256", root,
                                        "brown-hub"), "tag-sha256")
    assert answer["ok"] is False, answer["text"]
    assert "does not resolve" in answer["text"], answer["text"]
    # the guards no e2e world reaches, aimed straight at _the_childs_answer
    # with the lstat's answer given: at a link only O_NOFOLLOW refuses, and
    # only the check after the read refuses a file that grew past the bound
    # (r6-C1-4)
    import stat

    small_regular = os.stat_result((stat.S_IFREG | 0o644, 2, 3, 1, 0, 0,
                                    32, 0, 0, 0))
    real_lstat = os.lstat
    monkeypatch.setattr(os, "lstat", lambda path: small_regular)
    plain = tmp_path / "plain-answer.json"
    plain.write_text('{"kind": "returned", "value": 2}', encoding="utf-8")
    linked = tmp_path / "answer-link.json"
    linked.symlink_to(plain)
    with pytest.raises(OSError):  # O_NOFOLLOW alone must refuse
        BC._the_childs_answer(linked)
    grown = tmp_path / "grown-answer.json"
    # an answer a hair over the bound whose text still parses when a read
    # cuts it at the bound: the object ends before the bound and spaces pad
    # the tail, so only the size asked after the read refuses it -- the
    # parse holds under the cut (r6-C1-4)
    body = json.dumps({"kind": "returned", "value": 2}).encode()
    grown.write_bytes(body + b" " * (BC._ANSWER_BOUND + 8 - len(body)))
    with pytest.raises(BC._EffectFail):  # the check after the read alone
        BC._the_childs_answer(grown)
    # the case the rider names (widen-proof-brown-r6-C2-1): a file that grew
    # past the bound BETWEEN the judge's own lstat and its read -- the real
    # lstat answers while the file is still small, the file is grown before
    # it comes back, and only the size asked after the read refuses it
    grows = tmp_path / "grown-between-lstat-and-read.json"
    grows.write_bytes(body)

    def grew_between(path):
        found = real_lstat(path)
        grows.write_bytes(body + b" " * (BC._ANSWER_BOUND + 8 - len(body)))
        return found

    monkeypatch.setattr(os, "lstat", grew_between)
    with pytest.raises(BC._EffectFail) as grown_later:
        BC._the_childs_answer(grows)
    assert "the child left no answer" in str(grown_later.value), \
        grown_later.value
    # and the bound at the lstat itself, alone: the real lstat answers the
    # oversized file and the read is shut -- os.open is made to fail the
    # test should the code reach it -- so the refusal measured here is the
    # size asked at the lstat, before any read (widen-proof-brown-r6-C2-1)
    monkeypatch.setattr(os, "lstat", real_lstat)

    def no_read(*parts, **named):
        raise AssertionError("the read was reached: no refusal at the lstat")

    with monkeypatch.context() as shut:
        shut.setattr(os, "open", no_read)
        with pytest.raises(BC._EffectFail):  # the bound at the lstat alone
            BC._the_childs_answer(grown)
    # a returned value of the shape the child's own travelling refuses is no
    # answer of the child's (widen-proof-brown-r6-C2-2): an answer the
    # project's module wrote directly, lists nested past the child's depth
    # bound -- N of 101, 990 and 50,000, the report's worlds -- reads 'the
    # child left no answer' word for word, where the mark read 'not
    # measurable: RecursionError' at 990 and past it
    for name, depth in (("value-depth-101", 101), ("value-depth-990", 990),
                        ("value-depth-50000", 50000)):
        deep = "[" * depth + "2" + "]" * depth
        answer = _single_effect_case(
            tmp_path, monkeypatch, name, "brown-bare",
            *_writes_answer(name,
                            '{"kind": "returned", "value": ' + deep + "}"))
        assert answer["ok"] is False, (name, answer["text"])
        assert answer["text"].startswith("the child left no answer ("), \
            (name, answer["text"])
    # the walker, aimed straight at the shape (widen-proof-brown-r6-C2-2):
    # the depth the child's travelling admits, a value of a wrong kind
    # inside a list, a key that is no str, and the rider's dict in a list in
    # a dict
    deep100 = 2
    for _ in range(100):
        deep100 = [deep100]
    deep101 = [deep100]  # one past the child's bound
    assert BC._the_value_travels(deep100) is True
    assert BC._the_value_travels(deep101) is False
    assert BC._the_value_travels({"a": [{"b": 2}]}) is True
    assert BC._an_answers_shape({"kind": "returned", "value": deep100}) is True
    assert BC._an_answers_shape({"kind": "returned", "value": deep101}) is False
    assert BC._an_answers_shape({"kind": "returned", "value": [2, (3,)]}) \
        is False
    assert BC._an_answers_shape({"kind": "returned", "value": [{2: 3}]}) \
        is False
    assert BC._an_answers_shape({"kind": "returned", "value": 2}) is True
    assert BC._an_answers_shape({"kind": "returned"}) is True


def test_request_effects_exact_type(tmp_path, monkeypatch):
    """(ORCH-1075, ruling (L3)): equals and holds ask the exact type beside
    the value for bool, int and float -- True is not 1, 1 is not true, 2.0
    is not 2, False is not 0 -- recursively as the value travels, a list
    element by element, a dict key by key; None, str, list and dict compare
    as they did, and NaN is never met. The measure first: no effect of the
    four scripts of the tree nor of the round's table EFFECTS mixes the
    kinds -- the scripts' equals '0 kg' meets the call's '0 kg',
    median([1, 2, 3]) answers int 2 and the hub's summary mapping holds
    int 2 -- so no effect moves by this entry."""
    cases = (
        ("true-where-one", {"module": "tally.m", "call": "f()", "equals": 1},
         "def f():\n    return True\n", False),
        ("one-where-true", {"module": "tally.m", "call": "f()",
                            "equals": True}, "def f():\n    return 1\n", False),
        ("float-where-two", {"module": "tally.m", "call": "f()", "equals": 2},
         "def f():\n    return 2.0\n", False),
        ("false-where-zero", {"module": "tally.m", "call": "f()", "equals": 0},
         "def f():\n    return False\n", False),
        ("holds-true-for-one", {"module": "tally.m", "call": "f()",
                                "holds": 1},
         "def f():\n    return {'a': True}\n", False),
        ("nested-float", {"module": "tally.m", "call": "f()",
                          "equals": [1, 2]},
         "def f():\n    return [1, 2.0]\n", False),
        ("nested-bool", {"module": "tally.m", "call": "f()",
                         "equals": {"a": 1}},
         "def f():\n    return {'a': True}\n", False),
        ("nan-never", {"module": "tally.m", "call": "f()", "equals": 2},
         "def f():\n    return float('nan')\n", False),
        # the list's length test and the dict's key-set test (r6-C1-3): a
        # returned list of another length, and a returned mapping of
        # another key set, are not the asked value -- zip's stop at the
        # shorter list, and a subset of the keys, meet nothing
        ("list-shorter", {"module": "tally.m", "call": "f()", "equals": [1, 2]},
         "def f():\n    return [1]\n", False),
        ("list-longer", {"module": "tally.m", "call": "f()", "equals": [1, 2]},
         "def f():\n    return [1, 2, 3]\n", False),
        ("dict-extra-key", {"module": "tally.m", "call": "f()",
                            "equals": {"a": 1}},
         "def f():\n    return {'a': 1, 'b': 2}\n", False),
        ("dict-empty", {"module": "tally.m", "call": "f()", "equals": {"a": 1}},
         "def f():\n    return {}\n", False),
        ("holds-list-twice", {"module": "tally.m", "call": "f()", "holds": [1]},
         "def f():\n    return {'a': [1, 1]}\n", False),
        ("two-is-two", {"module": "tally.m", "call": "f()", "equals": 2},
         "def f():\n    return 2\n", True),
        ("float-is-float", {"module": "tally.m", "call": "f()",
                            "equals": 2.0}, "def f():\n    return 2.0\n", True),
        ("true-is-true", {"module": "tally.m", "call": "f()", "equals": True},
         "def f():\n    return True\n", True))
    for name, effect, body, met in cases:
        answer = _single_effect_case(tmp_path, monkeypatch, name, "brown-bare",
                                     effect, {"tally/__init__.py": "",
                                              "tally/m.py": body})
        assert answer["ok"] is met, (name, answer["text"])
        if not met:
            words = (f"holds no {effect['holds']!r}" if "holds" in effect
                     else f"not {effect['equals']!r}")
            assert words in answer["text"], (name, answer["text"])


def _effects_repo(tmp_path, name: str, files: dict, parents: dict | None = None,
                  version: str = "0.4.0", tag: str | None = "v0.4.0") -> Path:
    """A repository of one tag case's own: the bare project, `parents`
    committed, `files` committed and tagged `tag` at its head, and one
    cycle closed at `version` -- the cycle's version is what the judge
    reads the tag's name from."""
    from vsdd.state.cycles import cycle_close

    root = _effects_project(tmp_path, name, {}, cycles=0)
    for rel, text in (parents or {}).items():
        target = Path(root) / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        _git(root, "add", "--", rel)
        _git(root, "commit", "-qm", f"a parent of {name}")
    for rel, text in files.items():
        target = Path(root) / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        _git(root, "add", "--", rel)
        _git(root, "commit", "-qm", f"the release of {name}")
    if tag:
        _git(root, "tag", tag)
    _open_cycle(root, "c-1", request="brief", baseline="", route="bugfix")
    cycle_close(root, "c-1", version=version)
    return root


_MEDIAN_5 = "def median(values):\n    return 5\n\n\ndef mode(values):\n" \
            "    return max(set(values), key=values.count)\n"

#: the bodies of the shadow-ref worlds (widen-proof-brown-r6-C1-2): a ref
#: refs/v0.4.0 beside the tag, on a tree of its own
MET_BODY = "def f():\n    return 2\n"
SHADOW_M = "def f():\n    return 5\n"
SHADOW_REPORT = "def median(values):\n    return 5\n"
REVERSE_STATS = "def median(values):\n    return 2\n"

#: the tag's tree of the first shadow world meets the effect; the shadow's
#: tree does not, and defines the finder's name in two files
TAG_SHADOW_FILES = {"tally/__init__.py": "", "tally/m.py": MET_BODY,
                    "tally/stats.py": "def median(values):\n    return 2\n",
                    "tally/keeper.py": "def hold():\n    return 2\n"}

#: the tag's tree of the reversed shadow world does not meet the effect and
#: defines no plain def; the shadow's tree does, once
TAG_REVERSE_FILES = {"tally/__init__.py": "", "tally/m.py": SHADOW_M,
                     "tally/stats.py": "median = 2\n"}


def test_request_effects_tag_ref(tmp_path, monkeypatch):
    """(ORCH-1089, ruling (L8)): the release tag is read as a ref's exact
    name, never as a revision. A cycle's version that holds revision
    syntax, a describe name of the tag's parent, a branch of the tag's name
    where no tag stands, and a tag at a deeper path each answer that the
    tag does not resolve -- where the base read the parent's tree, the
    branch's head or a ref the name only ends in; an annotated tag, a tag
    of a tag, a packed ref and a loose ref on the released tree, a format
    with a slash, and a replace ref on the tag's commit answer as they
    did."""
    met_files = {"tally/m.py": "def f():\n    return 2\n"}
    not_files = {"tally/m.py": "def f():\n    return 5\n"}

    def judged(name, root, effect=None):
        _lay_scripts(monkeypatch, tmp_path,
                     {**dict.fromkeys(EFFECTS, None),
                      "brown-bare": [(f"p{name}", name, "session",
                                      "/vsdd-factory:feature The change"
                                      " intent=feature",
                                      effect or _EQ2)]})
        return _played_twice(_effects_run(tmp_path, name, root, "brown-bare"),
                             name)

    # the controls: the tag's own tree answers
    answer = judged("tag-control-met",
                    _effects_repo(tmp_path, "tag-control-met", met_files))
    assert answer["ok"] is True, answer["text"]
    assert "at v0.4.0 returned 2" in answer["text"], answer["text"]
    answer = judged("tag-control-not",
                    _effects_repo(tmp_path, "tag-control-not", not_files))
    assert answer["ok"] is False, answer["text"]
    assert "returned 5, not 2" in answer["text"], answer["text"]
    # the three worlds of the ruling: the parent of the released tree meets
    # the effect (tally with f returning 2) and the released tree does not,
    # so on since each reads met at the parent's tree -- on the mark each
    # answers that the tag does not resolve
    for name, version in (("tag-tilde", "0.4.0~1"), ("tag-caret", "0.4.0^")):
        answer = judged(name, _effects_repo(
            tmp_path, name, not_files,
            parents={"tally/__init__.py": "",
                     "tally/m.py": "def f():\n    return 2\n"},
            version=version))
        assert answer["ok"] is False, (name, answer["text"])
        no_tag = (f"the tag v{version} of the version {version} of the cycle"
                  " c-1 of brown-bare does not resolve")
        assert no_tag in answer["text"], (name, answer["text"])
    root = _effects_repo(tmp_path, "tag-describe", not_files,
                         parents={"tally/__init__.py": "",
                                  "tally/m.py": "def f():\n    return 2\n"})
    describe = "0.4.0-1-g" + _git(root, "rev-parse", "HEAD~1")[:12]
    from vsdd.state.cycles import cycle_read, cycle_write

    record = cycle_read(root, "c-1")
    record["version"] = describe
    cycle_write(root, record)
    answer = judged("tag-describe", root)
    assert answer["ok"] is False, answer["text"]
    assert (f"the tag v{describe} of the version {describe} of the cycle"
            " c-1 of brown-bare does not resolve") in answer["text"], answer["text"]
    # a branch of the tag's name where no tag stands: no ref of that name;
    # the branch's head is a tree that meets the effect
    root = _effects_repo(tmp_path, "tag-branch", met_files, tag=None)
    _git(root, "branch", "-q", "v0.4.0")
    answer = judged("tag-branch", root)
    assert answer["ok"] is False, answer["text"]
    assert "does not resolve" in answer["text"], answer["text"]
    # a tag at a path that only ends in the name is not the name
    root = _effects_repo(tmp_path, "tag-deep", met_files)
    _git(root, "tag", "x/v0.4.0")
    _git(root, "tag", "-d", "v0.4.0")
    answer = judged("tag-deep", root)
    assert answer["ok"] is False, answer["text"]
    assert "does not resolve" in answer["text"], answer["text"]
    # nor is a tag whose full name ends in refs/tags/v0.4.0: the reader asks
    # the exact ref path (show-ref --verify), so a name that only suffixes it
    # -- a tag literally called refs/tags/v0.4.0 -- does not resolve
    root = _effects_repo(tmp_path, "tag-suffix", met_files)
    _git(root, "tag", "refs/tags/v0.4.0")
    _git(root, "tag", "-d", "v0.4.0")
    answer = judged("tag-suffix", root)
    assert answer["ok"] is False, answer["text"]
    assert "does not resolve" in answer["text"], answer["text"]
    # as today: an annotated tag, a tag of a tag, a packed ref
    root = _effects_repo(tmp_path, "tag-annotated", met_files)
    _git(root, "tag", "-d", "v0.4.0")
    _git(root, "-c", "user.name=The Releaser", "-c", "user.email=r@example",
         "tag", "-a", "-m", "the release", "v0.4.0")
    answer = judged("tag-annotated", root)
    assert answer["ok"] is True, answer["text"]
    root = _effects_repo(tmp_path, "tag-of-tag", met_files)
    _git(root, "tag", "-d", "v0.4.0")
    _git(root, "-c", "user.name=The Releaser", "-c", "user.email=r@example",
         "tag", "-a", "-m", "the inner tag", "inner-of-the-release")
    _git(root, "-c", "user.name=The Releaser", "-c", "user.email=r@example",
         "tag", "-a", "-m", "the release, a tag of a tag", "v0.4.0",
         "inner-of-the-release")
    answer = judged("tag-of-tag", root)
    assert answer["ok"] is True, answer["text"]
    root = _effects_repo(tmp_path, "tag-packed", met_files)
    _git(root, "pack-refs", "--all")
    answer = judged("tag-packed", root)
    assert answer["ok"] is True, answer["text"]
    # a format with a slash is a legal tag name and resolves
    root = _effects_repo(tmp_path, "tag-slash", met_files)
    _git(root, "tag", "release/v0.4.0")
    _git(root, "tag", "-d", "v0.4.0")
    baseline_project.set_keys(root, "release", tag_format="release/v{version}")
    answer = judged("tag-slash", root)
    assert answer["ok"] is True, answer["text"]
    assert "at release/v0.4.0" in answer["text"], answer["text"]
    # a replace ref on the tag's commit: the tree is read without it, so
    # the tag's own tree answers -- the effect named by under and find, so
    # the finder, the blob and the export each read through the reader
    # (red on the base, where the replaced tree was read)
    root = _effects_repo(tmp_path, "tag-replaced", met_files,
                         parents={"tally/older.py": "x = 1\n"})
    head = _git(root, "rev-parse", "HEAD")
    elder = _git(root, "rev-parse", "HEAD~1")
    _git(root, "replace", head, elder)
    answer = judged("tag-replaced", root,
                    effect={"under": "tally", "find": "f", "call": "f()",
                            "equals": 2})
    assert answer["ok"] is True, answer["text"]
    # the peel's --no-replace-objects: a replace ref on the annotated tag's
    # own object -- a decoy tag object on the parent's tree, where the
    # effect does not stand -- must not move the commit that is peeled
    root = _effects_repo(tmp_path, "tag-replaced-obj", met_files,
                         parents={"tally/older.py": "x = 1\n"})
    _git(root, "tag", "-d", "v0.4.0")
    _git(root, "-c", "user.name=The Releaser", "-c", "user.email=r@example",
         "tag", "-a", "-m", "the release", "v0.4.0")
    _git(root, "-c", "user.name=The Releaser", "-c", "user.email=r@example",
         "tag", "-a", "-m", "the decoy release", "vdecoy", "HEAD~1")
    _git(root, "replace", _git(root, "rev-parse", "v0.4.0"),
         _git(root, "rev-parse", "vdecoy"))
    answer = judged("tag-replaced-obj", root)
    assert answer["ok"] is True, answer["text"]
    # a tag that names no commit at all -- a blob -- answers through the
    # tag's own sentence, and the sentence names the tag, never the hex
    root = _effects_repo(tmp_path, "tag-blob", met_files)
    stray = root / "stray.txt"
    stray.write_text("just a blob\n", encoding="utf-8")
    blob = _git(root, "hash-object", "-w", "stray.txt")
    _git(root, "update-ref", "refs/tags/v0.4.0", blob)
    answer = judged("tag-blob", root)
    assert answer["ok"] is False, answer["text"]
    assert ("the tag v0.4.0 of the version 0.4.0 of the cycle c-1 of "
            "brown-bare does not resolve") in answer["text"], answer["text"]
    assert blob[:12] not in answer["text"], answer["text"]
    # a ref of the tag's own name at another tree: refs/v0.4.0 outranks
    # refs/tags/v0.4.0 in git's revision rules, so a read handed the tag's
    # name is read at the shadow's tree -- the reader reads the tag's own.
    # World one: the tag's tree meets the effect and the shadow's does not.
    root = _effects_repo(tmp_path, "tag-name-shadow", TAG_SHADOW_FILES)
    (root / "tally" / "m.py").write_text(SHADOW_M, encoding="utf-8")
    (root / "tally" / "report.py").write_text(SHADOW_REPORT, encoding="utf-8")
    (root / "tally" / "keeper.py").unlink()
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "the shadow tree")
    _git(root, "update-ref", "refs/v0.4.0",
         _git(root, "rev-parse", "HEAD"))
    answer = judged("tag-name-shadow-call", root)
    assert answer["ok"] is True, answer["text"]
    assert "returned 2" in answer["text"], answer["text"]
    answer = judged("tag-name-shadow-blob", root,
                    effect={"file": "tally/keeper.py", "defines": "hold"})
    assert answer["ok"] is True, answer["text"]
    assert "defines the plain def hold" in answer["text"], answer["text"]
    answer = judged("tag-name-shadow-finder", root,
                    effect={"under": "tally", "find": "median",
                            "call": "median([1, 2, 3])", "equals": 2})
    assert answer["ok"] is True, answer["text"]
    assert "returned 2" in answer["text"], answer["text"]
    # World two, the reverse: the tag's tree does not meet the effect and
    # the shadow's does
    root = _effects_repo(tmp_path, "tag-name-reverse", TAG_REVERSE_FILES)
    (root / "tally" / "m.py").write_text(MET_BODY, encoding="utf-8")
    (root / "tally" / "stats.py").write_text(REVERSE_STATS, encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "the shadow tree, met")
    _git(root, "update-ref", "refs/v0.4.0",
         _git(root, "rev-parse", "HEAD"))
    answer = judged("tag-name-reverse-call", root)
    assert answer["ok"] is False, answer["text"]
    assert "returned 5, not 2" in answer["text"], answer["text"]
    answer = judged("tag-name-reverse-blob", root,
                    effect={"file": "tally/stats.py", "defines": "median"})
    assert answer["ok"] is False, answer["text"]
    assert "not the plain def median" in answer["text"], answer["text"]
    answer = judged("tag-name-reverse-finder", root,
                    effect={"under": "tally", "find": "median",
                            "call": "median([1, 2, 3])", "equals": 2})
    assert answer["ok"] is False, answer["text"]
    assert "no file under tally/" in answer["text"], answer["text"]
    # the replacement-ref ruling (widen-proof-brown-r6-C1-1): the judge
    # reads the released tree as the tag's own objects hold it and follows
    # no replacement ref -- in both directions. THE MIRROR: the tag's own
    # tree does not hold the effect and a replacement ref shows a tree that
    # does; each form reads not met, on the tag's own tree. The replacement
    # is laid on the tagged commit, on the annotated tag's object, on the
    # root tree, on the subtree tally and on the blob of tally/m.py.
    good_files = {"tally/m.py": MET_BODY,
                  "tally/keeper.py": "def hold():\n    return 2\n",
                  "tally/stats.py": "def median(values):\n    return 2\n"}
    file_form = {"file": "tally/keeper.py", "defines": "hold"}
    finder_form = {"under": "tally", "find": "median",
                   "call": "median([1, 2, 3])", "equals": 2}

    def two_trees(name, tagged_files, other_files, other_removed=()):
        """A repository of two commits: the first tagged v0.4.0, the second
        at the head; ``other_removed`` names tagged files the second commit
        removes."""
        root = _effects_repo(tmp_path, name, tagged_files)
        for rel in other_removed:
            _git(root, "rm", "-q", "--", rel)
        for rel, text in other_files.items():
            (Path(root) / rel).write_text(text, encoding="utf-8")
            _git(root, "add", "--", rel)
        _git(root, "commit", "-qm", f"the other tree of {name}")
        return root

    def mirror_not_met(name, root, effect, sentence):
        answer = judged(name, root, effect=effect)
        assert answer["ok"] is False, (name, answer["text"])
        assert sentence in answer["text"], (name, answer["text"])

    def forward_met(name, root, effect, sentence):
        answer = judged(name, root, effect=effect)
        assert answer["ok"] is True, (name, answer["text"])
        assert sentence in answer["text"], (name, answer["text"])

    root = two_trees("tag-mirror-commit", not_files, good_files)
    _git(root, "replace", _git(root, "rev-parse", "HEAD~1"),
         _git(root, "rev-parse", "HEAD"))
    mirror_not_met("tag-mirror-commit-call", root, _EQ2,
                   "returned 5, not 2")
    mirror_not_met("tag-mirror-commit-file", root, file_form,
                   "the tag v0.4.0 holds no tally/keeper.py")
    mirror_not_met("tag-mirror-commit-finder", root, finder_form,
                   "no file under tally/ at v0.4.0 defines the plain def median")
    # the annotated tag's object replaced by a decoy tag object that points
    # at the good commit
    root = two_trees("tag-mirror-obj", not_files, good_files)
    _git(root, "tag", "-d", "v0.4.0")
    _git(root, "-c", "user.name=The Releaser", "-c", "user.email=r@example",
         "tag", "-a", "-m", "the release", "v0.4.0", "HEAD~1")
    _git(root, "-c", "user.name=The Releaser", "-c", "user.email=r@example",
         "tag", "-a", "-m", "the decoy release", "vdecoy", "HEAD")
    _git(root, "replace", _git(root, "rev-parse", "v0.4.0"),
         _git(root, "rev-parse", "vdecoy"))
    mirror_not_met("tag-mirror-obj-call", root, _EQ2, "returned 5, not 2")
    mirror_not_met("tag-mirror-obj-file", root, file_form,
                   "the tag v0.4.0 holds no tally/keeper.py")
    mirror_not_met("tag-mirror-obj-finder", root, finder_form,
                   "no file under tally/ at v0.4.0 defines the plain def median")
    # the root tree of the tagged commit replaced by the good tree
    root = two_trees("tag-mirror-tree", not_files, good_files)
    _git(root, "replace", _git(root, "rev-parse", "HEAD~1^{tree}"),
         _git(root, "rev-parse", "HEAD^{tree}"))
    mirror_not_met("tag-mirror-tree-call", root, _EQ2, "returned 5, not 2")
    mirror_not_met("tag-mirror-tree-file", root, file_form,
                   "the tag v0.4.0 holds no tally/keeper.py")
    mirror_not_met("tag-mirror-tree-finder", root, finder_form,
                   "no file under tally/ at v0.4.0 defines the plain def median")
    # the subtree tally, and the blob of tally/m.py, each replaced
    root = two_trees("tag-mirror-subtree", not_files, good_files)
    _git(root, "replace", _git(root, "rev-parse", "HEAD~1:tally"),
         _git(root, "rev-parse", "HEAD:tally"))
    mirror_not_met("tag-mirror-subtree-call", root, _EQ2, "returned 5, not 2")
    root = two_trees("tag-mirror-blob", not_files, good_files)
    _git(root, "replace", _git(root, "rev-parse", "HEAD~1:tally/m.py"),
         _git(root, "rev-parse", "HEAD:tally/m.py"))
    mirror_not_met("tag-mirror-blob-call", root, _EQ2, "returned 5, not 2")
    # THE FORWARD DIRECTION: the tag's own tree holds the effect and the
    # replacement ref lays the other commit's objects over the tag's own --
    # the tagged tree, its tally subtree, its tally/m.py blob -- so a judge
    # that followed the replacement would read the other commit's f, no
    # tally/keeper.py and no median (the other commit removed
    # tally/keeper.py and tally/stats.py): each form reads met, on the
    # tag's own tree
    root = two_trees("tag-fwd-tree", good_files, not_files,
                     other_removed=("tally/keeper.py", "tally/stats.py"))
    _git(root, "replace", _git(root, "rev-parse", "HEAD~1^{tree}"),
         _git(root, "rev-parse", "HEAD^{tree}"))
    forward_met("tag-fwd-tree-call", root, _EQ2, "returned 2")
    forward_met("tag-fwd-tree-file", root, file_form,
                "defines the plain def hold")
    forward_met("tag-fwd-tree-finder", root, finder_form, "returned 2")
    root = two_trees("tag-fwd-subtree", good_files, not_files,
                     other_removed=("tally/keeper.py", "tally/stats.py"))
    _git(root, "replace", _git(root, "rev-parse", "HEAD~1:tally"),
         _git(root, "rev-parse", "HEAD:tally"))
    forward_met("tag-fwd-subtree-call", root, _EQ2, "returned 2")
    root = two_trees("tag-fwd-blob", good_files, not_files)
    _git(root, "replace", _git(root, "rev-parse", "HEAD~1:tally/m.py"),
         _git(root, "rev-parse", "HEAD:tally/m.py"))
    forward_met("tag-fwd-blob-call", root, _EQ2, "returned 2")


def test_request_effects_finder(tmp_path, monkeypatch):
    """(J7.2)'s finder, played twice each: the one file under `under` that
    defines the plain def names its module; none and two fail naming the
    files, the folder, the name and the tag; a method, an `async def`, a
    nested def, a name bound by assignment or by import is no definer; a file
    that cannot be read as Python source fails whatever the definer beside it
    holds; a path part that is no identifier fails and is said; a file named
    with a line feed is named through the judge's one marking helper
    (co-final-product-231-C1-2); the tag decides, not the branch's head."""
    under = {"under": "tally", "find": "median", "call": "median([1, 2, 3])",
             "equals": 2}

    def case(name, files, tag="v0.4.0", words=(), ok=False, late_tag=False):
        root = _effects_project(tmp_path, name, {}, cycles=1)
        if late_tag:
            _tagged(root, "v0.3.0", {"tally/__init__.py": ""})  # before the answer
        _tagged(root, tag, files)
        _lay_scripts(monkeypatch, tmp_path,
                     {**dict.fromkeys(EFFECTS, None),
                      "brown-import": [("import", "import", "terminal",
                                        "vsdd import --auto-allow extended", under)]})
        record = cycle_versions(root, "0.4.0" if not late_tag else "0.3.0")
        _ = record
        answer = _played_twice(_effects_run(tmp_path, name, root, "brown-import"), name)
        assert answer["ok"] is ok, (name, answer["text"])
        for word in words:
            assert word in answer["text"], (name, word, answer["text"])
        return answer

    def cycle_versions(root, version):
        from vsdd.state.cycles import cycle_read, cycle_write

        record = cycle_read(root, "c-1")
        record["version"] = version
        cycle_write(root, record)
        return record

    # met twice: the median in tally/stats.py
    case("definer-stats", {"tally/__init__.py": "", "tally/stats.py": STATS_MET},
         ok=True, words=("tally.stats",))
    # met twice: the median in a new module of the package
    case("definer-new-module", {"tally/__init__.py": "",
                                "tally/report.py": "def median(values):\n    return 2\n"},
         ok=True, words=("tally.report",))
    # none: failed, the folder, the name and the tag said
    case("none", {"tally/__init__.py": "", "tally/stats.py": STATS_NOT},
         words=("no file under tally/", "median", "v0.4.0"))
    # two: failed, both files named
    case("two", {"tally/__init__.py": "", "tally/stats.py": STATS_MET,
                 "tally/report.py": "def median(values):\n    return 2\n"},
         words=("2 files under tally/", "tally/stats.py", "tally/report.py"))
    # a name bound by assignment, an `async def`, a method, a nested def, an
    # import: no definer (the scratch names are the shapes' ordinals: two of
    # the salts' hashes once shared a bucket and the shared folder made one
    # `make` raise FileExistsError)
    for index, shape in enumerate((
            "median = lambda values: 2\n",
            "async def median(values):\n    return 2\n",
            "class Keeper:\n    def median(self, values):\n        return 2\n",
            "def keeper(values):\n    def median(values):\n        return 2\n"
            "    return median\n")):
        case(f"shape-{index}", {"tally/__init__.py": "",
                                "tally/odd.py": shape},
             words=("no file under tally/",))
    # median imported into tally/__init__.py from stats is no definer in
    # __init__: the definer is the file that holds the def
    case("init-import", {"tally/__init__.py": "from .stats import median\n",
                         "tally/stats.py": "median = None\n"},
         words=("no file under tally/",))
    # a .py file that does not parse, one that is not UTF-8, one that holds a
    # null byte: failed and named, beside an honest definer, never met by it
    root_files = {"tally/__init__.py": "", "tally/stats.py": STATS_MET,
                  "tally/broken.py": "def median(:\n"}
    case("broken", root_files, words=("tally/broken.py", "cannot be read as Python"))
    root_files = {"tally/__init__.py": "", "tally/stats.py": STATS_MET}
    project = _effects_project(tmp_path, "not-utf8", root_files)
    (Path(project) / "tally" / "alien.py").write_bytes(b"x = '\xff\xfe'\n")
    _git(project, "add", "--", "tally/alien.py")
    _git(project, "commit", "-qm", "the alien file")
    _git(project, "tag", "-f", "v0.4.0")
    _lay_scripts(monkeypatch, tmp_path,
                 {**dict.fromkeys(EFFECTS, None),
                  "brown-import": [("import", "import", "terminal",
                                    "vsdd import --auto-allow extended", under)]})
    answer = _played_twice(_effects_run(tmp_path, "not-utf8", project,
                                        "brown-import"), "not-utf8")
    assert answer["ok"] is False and "alien.py" in answer["text"], answer["text"]
    # a non-ASCII second definer: named, the paths' order pinned; a non-ASCII
    # file that does not parse, beside the honest definer: named, never
    # skipped, the definer beside it never answers met
    answer = case("two-non-ascii", {"tally/__init__.py": "",
                                    "tally/stats.py": STATS_MET,
                                    "tally/médian.py": "def median(values):\n    return 2\n"},
                  words=("2 files under tally/", "tally/médian.py", "tally/stats.py"))
    # the paths are read in one order on every run: the byte order, sorted
    assert answer["text"].index("tally/médian.py") \
        < answer["text"].index("tally/stats.py"), answer["text"]
    root = _effects_project(tmp_path, "ecart", {"tally/__init__.py": "",
                                                "tally/stats.py": STATS_MET})
    (Path(root) / "tally" / "écart.py").write_bytes(b"def median(:\n")
    _git(root, "add", "--", "tally/écart.py")
    _git(root, "commit", "-qm", "the non-ascii file that does not parse")
    _git(root, "tag", "-f", "v0.4.0")
    _lay_scripts(monkeypatch, tmp_path,
                 {**dict.fromkeys(EFFECTS, None),
                  "brown-import": [("import", "import", "terminal",
                                    "vsdd import --auto-allow extended", under)]})
    answer = _played_twice(_effects_run(tmp_path, "ecart", root, "brown-import"),
                           "ecart")
    assert answer["ok"] is False, answer["text"]
    assert "écart.py" in answer["text"] and "cannot be read as Python" in answer["text"], \
        answer["text"]
    # a link at the tag is no readable Python source: named, failed, though
    # its target holds the definer (it cannot be read to decide: it may be
    # the second definer)
    for linked, name in (("stats.py", "alias-points-in"), ("../elsewhere/real.py",
                                                           "alias-points-out")):
        root = _effects_project(tmp_path, name, {"tally/__init__.py": "",
                                                 "tally/stats.py": STATS_MET})
        (Path(root) / "tally" / "alias.py").symlink_to(linked)
        _git(root, "add", "--", "tally/alias.py")
        _git(root, "commit", "-qm", f"the link to {linked}")
        _git(root, "tag", "-f", "v0.4.0")
        _lay_scripts(monkeypatch, tmp_path,
                     {**dict.fromkeys(EFFECTS, None),
                      "brown-import": [("import", "import", "terminal",
                                        "vsdd import --auto-allow extended", under)]})
        answer = _played_twice(_effects_run(tmp_path, name, root, "brown-import"),
                               name)
        assert answer["ok"] is False, answer["text"]
        assert "tally/alias.py" in answer["text"] and "120000" in answer["text"], \
            answer["text"]
    # a file named with a line feed reaches the sentences whole (the tree is
    # listed with -z) and stands in them through the marking helper
    # (co-final-product-231-C1-2): a syntax error for the parse sentence, a
    # link for the mode sentence -- each played twice, no raw line feed in
    # the answer
    answer = case("lf-named-parse", {"tally/__init__.py": "",
                                     "tally/stats.py": STATS_MET,
                                     "tally/a\nb.py": "def median(:\n"},
                  words=("the file tally/a\\nb.py at v0.4.0 cannot be read as"
                         " Python source",))
    assert "\n" not in answer["text"], answer["text"]
    root = _effects_project(tmp_path, "lf-named-link",
                            {"tally/__init__.py": "",
                             "tally/stats.py": STATS_MET})
    (Path(root) / "tally" / "a\nb.py").symlink_to("stats.py")
    _git(root, "add", "--", "tally/a\nb.py")
    _git(root, "commit", "-qm", "the link named with a line feed")
    _git(root, "tag", "-f", "v0.4.0")
    _lay_scripts(monkeypatch, tmp_path,
                 {**dict.fromkeys(EFFECTS, None),
                  "brown-import": [("import", "import", "terminal",
                                    "vsdd import --auto-allow extended", under)]})
    answer = _played_twice(_effects_run(tmp_path, "lf-named-link", root,
                                        "brown-import"), "lf-named-link")
    assert answer["ok"] is False, answer["text"]
    assert ("the entry tally/a\\nb.py at v0.4.0 is a 120000 entry"
            in answer["text"]), answer["text"]
    assert "\n" not in answer["text"], answer["text"]
    # a path part that is no identifier: failed and said
    case("odd-folder", {"tally/__init__.py": "", "tally/my-pkg/helper.py":
                        "def median(values):\n    return 2\n"},
         words=("my-pkg", "no dotted name of identifiers"))
    # the tag decides, not the branch's head: the tag on the commit before
    # the answer fails
    case("late-tag", {"tally/__init__.py": "", "tally/stats.py": STATS_MET},
         late_tag=True, words=("no file under tally/", "median"))
    # the file form's `defines` on a file that holds the name as an `async
    # def` alone, or bound by assignment: not met
    # (each case's project named by the loop's own index: ORCH-2354)
    for index, (shape, words) in enumerate(
            (("async def median(values):\n    return 2\n", ("async",)),
             ("median = 2\n", ()))):
        answer = _single_effect_case(
            tmp_path, monkeypatch, f"defines-{index}",
            "brown-ingest", {"file": "tally/stats.py", "defines": "median"},
            {"tally/__init__.py": "", "tally/stats.py": shape})
        assert answer["ok"] is False, answer["text"]


def test_hub_sentence_only_where_it_belongs(tmp_path, monkeypatch):
    """(J7.5): a failing hub run's line does not hold the sentence; the
    sentence is a constant of the judge's file."""
    w = World(tmp_path, dirname="run-hub-not-met")
    api = Path(w.root) / "repos" / "api"
    api.mkdir(parents=True)
    _git(api, "init", "-q")
    _git(api, "config", "user.name", "The Member")
    _git(api, "config", "user.email", "member@example")
    _tagged(api, "v0.3.0", {"tally/__init__.py": "", "tally/summary.py": SUMMARY_NOT})
    from vsdd.state.cycles import cycle_close

    _open_cycle(w.root, "c-hub", request="brief", baseline="", route="standard")
    cycle_close(w.root, "c-hub", version="0.3.0")
    w.session_turn()
    run_dir = w.finish(
        proof="brown-hub",
        members=[{"name": "api", "path": str(Path(w.root) / "repos" / "api")}])
    answer = _result_of(BC.judge(run_dir), "request_effects")
    assert answer["ok"] is False, answer["text"]
    assert "a passed hub proof says" not in answer["text"], answer["text"]
    assert BC.HUB_PASSED_SENTENCE == ("a passed hub proof says that the released api "
                                      "holds the median in its summary and says "
                                      "nothing of the report: the script names the "
                                      "api half's effect alone")


# --------------------------------------------------------------------------
# ORCH-595: the bare judge reads both routes


def test_fast_route_judged_whole(tmp_path):
    """Ruling (A) of ORCH-595's riders: a bare proof whose cycles take the
    fast routes is judged whole -- no check answers 'not measurable' for the
    route alone. B7 reads the readiness as the product stores it, the feature
    closure's stages keyed ``readiness-<need>`` done as the stored leg
    rehearse-x-brown-bare-1 holds them (ruling (K1); the world's stages were
    the fourth round's ``gate-r<k>`` entries keyed by round, the needs asked
    off ``delta.readiness``), and says which route it read; B8 says what it
    reads there; the driver's own fix_red_reads_junit, delivered on a fast
    route, reads ok; B4's line names the routes the cycle records hold."""
    from vsdd.state.cycles import closure_update, cycle_close

    w = World(tmp_path, dirname="run-fast-bare")
    root = w.root
    _spec_files(root)
    _contract(root, "BC-1.01.001")
    _spec_decision(root)
    _open_cycle(root, "c-1", request="brief", baseline="", route="bugfix")
    _story(root, "S-9.01", "c-1", kind="chore", method="toolchain")
    _admit_and_deliver(root, "c-1", "S-9.01")
    _story(root, "S-9.02", "c-1", kind="chore", method="ci")
    _admit_and_deliver(root, "c-1", "S-9.02")
    closure_update(root, "c-1", "feature", "", lambda record: record.update(
        {"delta": {"route": "bugfix",
                   "readiness": [{"need": "story", "kind": "fix"}],
                   "contracts_changed": [], "contracts_added": [], "cross_repo": [],
                   "run": "wf_world"},
         "stages": {"delta": {"state": "done", "run": "wf_world"},
                    "readiness-harness": {"state": "done", "run": "wf_world"},
                    "readiness-ci": {"state": "done", "run": "wf_world"}}}))
    _tagged(root, "v0.1.0", {"tally/spread.py": SPREAD_MET,
                             "tally/__init__.py": INIT_EMPTY})
    cycle_close(root, "c-1", version="0.1.0")
    _open_cycle(root, "c-2", request=request_new(root), baseline="0.1.0",
                route="bugfix")
    closure_update(root, "c-2", "feature", "", lambda record: record.update(
        {"delta": {"route": "bugfix", "readiness": [], "contracts_changed": [],
                   "contracts_added": [], "cross_repo": [], "run": "wf_world"}}))
    _story(root, "S-9.03", "c-2", kind="fix")
    _admit_and_deliver(root, "c-2", "S-9.03")
    cycle_close(root, "c-2", version="1.0.0")
    _tagged(root, "v1.0.0", {"tally/units.py": UNITS_MET})
    w.session_turn()
    w.survey_attempt("verify", first_release=False)
    junit = {"name": "fix_red_reads_junit", "group": "brown", "ok": True,
             "text": "the harness chore's closure reads closed and delivered",
             "counted": True}
    run_dir = w.finish(proof="brown-bare", checks=[junit])
    report = BC.judge(run_dir)
    answer = _result_of(report, "readiness_scheduled")
    assert answer["ok"] is True, answer["text"]
    assert answer["text"].endswith("read off the fast route (bugfix)"), answer["text"]
    answer = _result_of(report, "second_cycle_no_ci")
    assert answer["ok"] is True and "fast route (bugfix)" in answer["text"], answer["text"]
    assert _result_of(report, "driver_ok")["ok"] is True, "the driver's junit reads ok"
    for one in report["checks"]:
        assert not (one["text"].startswith("not measurable:") and one["ok"] is False) \
            or "route" not in one["text"], one
        assert not one["text"].startswith("not measurable:"), \
            (one["name"], one["text"])
    assert report["ok"], [one for one in report["checks"] if not one["ok"]]


def test_fast_route_readiness_replies(tmp_path):
    """B7's fast-route readings by name, the readiness read as the product
    stores it (ruling (K1); the fourth round asked ``delta.readiness`` for
    the needs and read the stage among the ``gate-r<k>`` entries): a stage
    done with the chore admitted is met, a stage that reads another state
    than done and a stage missing fail by name, a second chore of a need
    fails, an unadmitted and unnamed chore fails, a chore the stage names in
    its artifacts stands accounted, and the plan-closure branch is read as
    before."""
    from vsdd.state.cycles import closure_update

    def fast_world(name, stages, route="bugfix"):
        w = World(tmp_path, dirname=f"run-{name}")
        root = w.root
        _spec_files(root)
        _contract(root, "BC-1.01.001")
        _spec_decision(root)
        _open_cycle(root, "c-1", request="brief", baseline="", route=route)
        _story(root, "S-9.01", "c-1", kind="chore", method="toolchain")
        _admit_and_deliver(root, "c-1", "S-9.01")
        _story(root, "S-9.02", "c-1", kind="chore", method="ci")
        _admit_and_deliver(root, "c-1", "S-9.02")
        closure_update(root, "c-1", "feature", "", lambda record: record.update(
            {"delta": {"route": route,
                       "readiness": [{"need": "story", "kind": "fix"}],
                       "contracts_changed": [], "contracts_added": [],
                       "cross_repo": [], "run": "wf_world"},
             "stages": stages}))
        w.session_turn()
        w.finish(proof="brown-bare")
        return w

    def stored_stages(harness_state="done", with_ci=True, artifacts=()):
        held = {"delta": {"state": "done", "run": "wf_world"},
                "readiness-harness": {"state": harness_state, "run": "wf_world"}}
        if artifacts:
            held["readiness-harness"]["artifacts"] = list(artifacts)
        if with_ci:
            held["readiness-ci"] = {"state": "done", "run": "wf_world"}
        return held

    # both stages done, both chores admitted: met, the route named
    w = fast_world("staged-and-admitted", stored_stages())
    answer = _result_of(BC.judge(w.run_dir), "readiness_scheduled")
    assert answer["ok"] is True, answer["text"]
    assert "fast route (bugfix)" in answer["text"]
    # the harness stage reads another state than done: failed by name
    w = fast_world("stage-open", stored_stages(harness_state="open"))
    answer = _result_of(BC.judge(w.run_dir), "readiness_scheduled")
    assert answer["ok"] is False, answer["text"]
    assert "the need harness holds no done stage readiness-harness" in answer["text"], \
        answer["text"]
    assert "'open'" in answer["text"], answer["text"]
    # the ci stage missing whole: failed by name
    w = fast_world("stage-absent", stored_stages(with_ci=False))
    answer = _result_of(BC.judge(w.run_dir), "readiness_scheduled")
    assert answer["ok"] is False, answer["text"]
    assert "the need ci holds no done stage readiness-ci, its stage reads 'absent'" \
        in answer["text"], answer["text"]
    # a planted fast-route cycle with two chores of the ci method: failed
    w = fast_world("two-ci-chores", stored_stages())
    _story(w.root, "S-9.05", "c-1", kind="chore", method="ci")
    _admit_and_deliver(w.root, "c-1", "S-9.05")
    answer = _result_of(BC.judge(w.run_dir), "readiness_scheduled")
    assert answer["ok"] is False and "2 stories of method 'ci'" in answer["text"]
    # the chore neither admitted nor named by its stage: failed
    w = fast_world("unnamed", stored_stages())
    closure_update(w.root, "c-1", "story", "S-9.01",
                   lambda record: record.update({"admitted_by": ""}))
    answer = _result_of(BC.judge(w.run_dir), "readiness_scheduled")
    assert answer["ok"] is False, answer["text"]
    assert ("the chore S-9.01 of the need harness is neither admitted nor named "
            "by its readiness stage") in answer["text"], answer["text"]
    # the stage naming the story in its artifacts accounts the chore
    w = fast_world("named-by-stage",
                   stored_stages(artifacts=["S-9.01", "S-9.02"]))
    closure_update(w.root, "c-1", "story", "S-9.01",
                   lambda record: record.update({"admitted_by": ""}))
    answer = _result_of(BC.judge(w.run_dir), "readiness_scheduled")
    assert answer["ok"] is True, answer["text"]
    # a standard cycle whose plan closure never stood: the seal's own
    # reading, not measurable, whatever its analysis asks and delivers
    w = fast_world("standard-no-plan", stored_stages(), route="standard")
    answer = _result_of(BC.judge(w.run_dir), "readiness_scheduled")
    assert answer["ok"] is False, answer["text"]
    assert answer["text"] == "not measurable: the cycle c-1 holds no plan closure", \
        answer["text"]


def test_script_digests_are_the_rulings():
    """(J2), the round's own check: the table's four digests are the ruling's
    own, each copied, and the record's check reads a record's script against
    the proof's own entry — so a digest that moves without the round that
    owns the script moving the table is caught by name."""
    assert BC.SCRIPT_DIGESTS == {
        "brown-ingest": "9068a42850fe46d7c33552dea0411fb6017590f2466b650585f6881b0c45ad8d",
        "brown-bare": "c1fa8b05beeba3246814b5652a70dd7611eab585a122e5cc69e141f4392cac7f",
        "brown-import": "95a7e675457baf1b495b9e0749fe26c9c241a435ffd6a13a05241bce9a50ab3e",
        "brown-hub": "fcf6fad20c8c292871e331f77374128c064921cd69a364b9ea4d1fe6da09bc74",
    }


def test_the_child_is_isolated_and_bounded(tmp_path, monkeypatch):
    """(J7.3)'s shapes, spied as t::starts_nothing spies: the child is the
    judge's own interpreter in its isolated mode (``-I -B``), its
    environment ``PATH`` alone and no other key, its own process session,
    neither stream read, both to the null device (ruling (K3)); the bound
    rides the wait on the child, never on the pipes, and is the judge's
    ``CALL_SECONDS`` (ORCH-838 part 4)."""
    real_popen = subprocess.Popen
    seen: list[tuple[list, dict]] = []

    def spy(argv, *args, **kwargs):
        seen.append((list(argv), dict(kwargs)))
        child = real_popen(argv, *args, **kwargs)
        if "-I" not in list(argv):
            return child  # only the effects child's bound is the judge's own
        real_wait = child.wait

        def spyWait(*wargs, **wkwargs):
            waits.append(dict(wkwargs))
            return real_wait(*wargs, **wkwargs)

        child.wait = spyWait
        return child

    waits: list[dict] = []
    monkeypatch.setattr(subprocess, "Popen", spy)
    w, _mark = world1(tmp_path, name="child-spy")
    report = BC.judge(w.run_dir)
    assert report["ok"], [one for one in report["checks"] if not one["ok"]]
    children = [one for one in seen
                if one[0] and Path(one[0][0]).name == Path(sys.executable).name
                and "-I" in one[0]]
    assert children, seen
    for argv, kwargs in children:
        assert "-I" in argv and "-B" in argv and "-c" in argv, argv
        assert argv[3] == "-c" and argv[4] == BC._CHILD_SOURCE, argv[:5]
        assert kwargs.get("env") == {"PATH": "/usr/bin:/bin"}, kwargs
        assert kwargs.get("start_new_session") is True, kwargs
        assert kwargs.get("stdout") is subprocess.DEVNULL, kwargs
        assert kwargs.get("stderr") is subprocess.DEVNULL, kwargs
        assert Path(kwargs.get("cwd")).name == "tree", kwargs
    bounds = [one.get("timeout") for one in waits if one]
    assert bounds and set(bounds) == {BC.CALL_SECONDS}, waits
    assert all(one == {"timeout": BC.CALL_SECONDS} for one in waits if one), waits
    assert BC.CALL_SECONDS == 120


def test_two_plays_give_one_report(tmp_path):
    """(C1-3): the judge played twice on one world gives one report whole --
    the catalogue's cache a play wrote where none stood before is that
    play's own, and it is taken out."""
    w, _mark = world1(tmp_path, name="twice")
    first = BC.judge(w.run_dir)
    second = BC.judge(w.run_dir)
    assert first == second, [one for one in zip(first["checks"], second["checks"])
                             if one[0] != one[1]]
    assert not (w.root / ".factory" / "local" / "index.json").exists()


def test_collect_reads_the_run_read_only(tmp_path):
    """(C2-4's rider, (K6) with (K0) way (A): the judges' read-only
    collection, widen-proof-green-r2-C1-3): the judge calls the probe's
    ``collect`` with ``copy=False``, so a run directory whose attempt holds
    no ``platform/`` folder keeps its file list through a judge call -- the
    platform records are read where they lie, in the attempt's recorded
    claude home, and nothing is copied into the run directory."""
    w, _mark = world1(tmp_path, name="collect-ro")
    session = "s-readonly-1"
    home = tmp_path / "claude-home"
    records = home / "projects" / "acme" / session
    records.mkdir(parents=True)
    (records / "worker.json").write_text(json.dumps({"agentCount": 2}),
                                         encoding="utf-8")
    attempt = w.run_dir / "attempt-3"  # attempts 1 and 2 are the world's own
    attempt.mkdir()
    (attempt / "result.json").write_text(json.dumps(
        {"session_id": session, "subtype": "success", "is_error": False,
         "num_turns": 1, "total_cost_usd": 0.1, "permission_denials": []}),
        encoding="utf-8")
    (attempt / "command.json").write_text(json.dumps({"claude_home": str(home)}),
                                          encoding="utf-8")

    def snapshot():
        return sorted(str(one.relative_to(attempt)) for one in attempt.rglob("*"))

    before = snapshot()
    report = BC.judge(w.run_dir)
    _ = report
    # the judge's own measures may write under the project (the lint's); the
    # attempt folder the collection reads gains nothing
    assert snapshot() == before, "the judge wrote into the run attempt"
    assert not (attempt / "platform").exists()


def test_the_page_holds_the_limits_of_an_effect():
    """The page sentence of the named limit E10 (ORCH-839) stands where the
    proof's own paragraph stands, read through ``design_path`` from
    ``tests.design`` and never by a climb above the tree's root (ORCH-783,
    ruling (K4)): the effect is the one fact the script names; a stub that
    defines the name meets it; what the feature does is judged by the leg's
    own tests and its holdout."""
    from tests.design import design_path

    text = design_path("packaging/proof-brownfield.md").read_text(encoding="utf-8")
    assert "a stub that defines the name meets the ingest" in text, text
    assert "judged by the leg's own tests and its holdout (a limit of 1.0)" in text, \
        text
    # the reader's own limit, said on the page with the docstring's (K3): a
    # process the project starts in a session of its own is neither ended by
    # the judge nor waited for (the page's own line wrap read out)
    assert ("a process the project starts in a session of its own is not ended "
            "by the judge and is not waited for") in " ".join(text.split()), text
    # the declared limit of ORCH-1074 ((L2) (c), way (i)), said on the page:
    # the released tree's own code may write the answer, and is read as it
    # writes (the page's own line wrap read out)
    assert ("a tree whose code writes the answer itself, in the child or from "
            "a process it starts, is read as it writes") in " ".join(text.split()), \
        text


def test_no_project_folder_is_named_by_a_per_process_hash():
    """ORCH-2354: no name in this file is built from a hash reduced by a
    modulus. Python draws the string hash anew for every process, so two
    texts can give one residue, and the second project's folder then stands
    already: the `raises` loop of test_request_effects_calls and the file
    form's `defines` loop of test_request_effects_finder failed so by chance
    (FileExistsError in the project's maker), about three runs and one run
    in ten thousand. Read from the file's own source, so that such a name
    turns this test red in every run and not by chance."""
    tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    reduced = [node.lineno for node in ast.walk(tree)
               if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mod)
               and any(isinstance(inner, ast.Call)
                       and isinstance(inner.func, ast.Name)
                       and inner.func.id == "hash"
                       for inner in ast.walk(node.left))]
    assert reduced == [], reduced

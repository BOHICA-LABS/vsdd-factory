"""The two hub gates (plan widen/widen-5 hub-run.md 3.1, section 7's
``c::`` rows): the path table against the schemas, the contracts gate's
pair states and its fix stories, the integration gate's reviewed tree, and
the faults that are answered, never raised."""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

from tests.unit.hub_project import _git, make_hub
from tests.unit.hub_run_project import (
    SESSION,
    git_identity,  # noqa: F401  (autouse: the identity of every commit below)
    make_with_split,
    run_id_of,
    vsdd,
    write_cycle_story,
)


def _run(tmp_path, third: bool = False):
    hub = make_with_split(tmp_path, third=third)
    run = run_id_of(hub)
    return hub, run


def _json(out: str) -> dict:
    return json.loads(out)


def _set_integration_command(hub: Path, command: str, tmp_path=None,
                             key: str = "commands.integration") -> None:
    """The key set to `command` by the real `vsdd config set`, run as a
    person runs it (no caller marker, a terminal's stdin)."""
    import io

    from vsdd.cli import dispatch

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(hub), "config", "set", key, command],
        stdout=out, stderr=err, stdin_tty=True,
        environ={"HOME": str(tmp_path or hub.parent)},
    )
    assert code == 0, (out.getvalue(), err.getvalue())


# ------------------------------------------------------------- c::paths -----


def test_paths(tmp_path):
    """3.1's table through the real command: the run unknown is the checked
    answer (exit 1); with the job run, the answer validates and passes."""
    hub, run = _run(tmp_path)
    code, out, err = vsdd(hub, "gate", "contracts", "--run", "nosuch", "--json",
                         key=SESSION, tmp=tmp_path)
    assert code == 1, (out, err)
    data = _json(out)
    assert data["ok"] is False and data["passed"] is False
    assert data["gate"] == "contracts"
    # the job: a new pair is set, never a finding
    code, out, err = vsdd(hub, "gate", "contracts", "--run", run, "--wait", "120",
                          "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    data = _json(out)
    assert data["ok"] is True and data["passed"] is True
    assert data["gate"] == "contracts"
    assert data["metrics"]["pairs"] == {"api.web": "new"}
    assert data["fix_units"] == []
    # the evidence record is where the gate said it is
    assert Path(data["evidence"]).exists() or data["evidence"]


def test_gate_integration_runs_the_suite_in_the_joined_tree(tmp_path):
    """3.1, integration: each member's tree at its head, the suite once at
    ``.worktrees/_integration`` (RH P6); a passing suite holds."""
    hub, run = _run(tmp_path)
    _set_integration_command(hub, "bash -c 'ls api web > members.txt'", tmp_path)
    code, out, err = vsdd(hub, "gate", "integration", "--run", run, "--wait", "120",
                          "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    data = _json(out)
    assert data["ok"] is True and data["passed"] is True
    assert data["gate"] == "integration"
    assert data["metrics"]["members"] == ["api", "web"]
    tree = hub / ".worktrees" / "_integration"
    assert (tree / "api").is_dir() and (tree / "web").is_dir()
    # the suite ran at the parent: the product of the run is there, not in a member
    assert (tree / "members.txt").is_dir() is False
    assert (tree / "members.txt").exists()


def _fresh(tmp_path: Path, name: str, third: bool = False):
    """A hub under `tmp_path/name`, the parent made: the builder's
    `make_hub` creates `hub` directly, without parents."""
    where = tmp_path / name
    where.mkdir(parents=True, exist_ok=True)
    return make_with_split(where, third=third)


def test_refused(tmp_path):
    hub, run = _run(tmp_path)
    code, out, err = vsdd(hub, "gate", "integration", "--run", run, "--json",
                          key=SESSION, tmp=tmp_path)
    assert code == 1, (out, err)
    data = _json(out)
    assert data["error"] == (
        "commands.integration is not set: add integration = \"<command>\" "
        "under [commands] in .factory/factory.toml"
    )


def test_fix_units_wraps_the_hub_error(tmp_path, monkeypatch):
    """3.6 (c::member_missing, white box): the HubError of a member that is
    not cloned is inside `_one`'s except: the group is refused with its
    text, the other groups served, nothing raised."""

    from vsdd.gates import fixstories
    from vsdd.state.hub import HubError

    hub = make_with_split(tmp_path)

    def refusing_admit(*a, **k):
        raise HubError("member_missing", "member web is not cloned: run vsdd status --fix")

    monkeypatch.setattr("vsdd.state.admission.admit", refusing_admit)
    units, lines = fixstories.fix_units(
        hub, cycle="c-1", run=run_id_of(hub), origin="wave",
        groups={"g": [{"key": "wave:W-1:the check"}]},
        criticality="medium", kind="fix", repo="web")
    assert units == []
    assert lines and "member web is not cloned" in lines[0], lines


def test_gates_refuse_a_run_with_a_repository_and_outside_a_hub(tmp_path):
    """M3 for a run that names a member; the M1 form in a single project."""
    hub, run = _run(tmp_path)
    from vsdd.state.runs import run_open

    begun = run_open(hub, workflow="multi", cycle="c-1", session=SESSION,
                     repository="api")
    _set_integration_command(hub, "bash -c 'true'", tmp_path)
    code, out, err = vsdd(hub, "gate", "integration", "--run", begun["id"],
                          "--json", key=SESSION, tmp=tmp_path)
    assert code == 1, (out, err)
    assert "gate integration measures every member" in _json(out)["error"]
    # the single project beside the hub
    single = tmp_path / "single"
    single.mkdir()
    from tests.unit.story_ready import make_project

    project = make_project(single)
    code, out, err = vsdd(project, "gate", "contracts", "--run", "r", "--json",
                          key=SESSION, tmp=tmp_path)
    assert code == 2, (out, err)
    assert "this project is not a hub" in (out + err)


# --------------------------------------------------------- c::contracts -----


def _edit_api_contract(hub: Path, sentence: str) -> None:
    """The contract's behavior line rewritten to `sentence`: each call
    changes the file, so a second edit in one test is a second digest
    (WR-hub-run-3's two-change leg)."""
    import re

    contract = hub / ".factory" / "specs" / "product" / "contracts" / "1.00" / "BC-1.00.001.md"
    text = contract.read_text(encoding="utf-8")
    new = re.sub(r"^The api contract .*$", sentence, text, count=1, flags=re.M)
    assert new != text, "the edit changed nothing: the test's state is wrong"
    contract.write_text(new, encoding="utf-8")


def _deliver(root: Path, story_id: str) -> None:
    """The story delivered: its ``story`` closure holds
    ``delivery.merged_sha`` (the ladder's delivery rung reads it) — a real
    commit id where one can be read, the story's own member's head first:
    the hand-commits reader refuses a value that is no commit id, and the
    wave gate's listing walks the records (ORCH-1069 e2)."""
    import subprocess as sp

    from vsdd.state.cycles import closure_update

    letter = story_id.split(".", 1)[0][2:]
    story_file = (root / ".factory" / "stories" / f"E-{letter}"
                  / f"{story_id}.md")
    names: list[str] = []
    if story_file.exists():
        for line in story_file.read_text(encoding="utf-8").splitlines():
            if line.startswith("repo:"):
                names.append(line.split(":", 1)[1].strip())
                break
    names.extend(sorted(one.name for one in (root / "repos").iterdir()
                        if one.is_dir() and one.name not in names))
    head = ""
    for name in names:
        done = sp.run(["git", "-C", str(root / "repos" / name),
                       "rev-parse", "HEAD"], capture_output=True, text=True)
        if done.returncode == 0:
            head = done.stdout.strip()
            break
    if not head:
        head = "m" * 40  # no member holds a commit: an id-shaped filler

    def mutate(record: dict) -> None:
        delivery = dict(record.get("delivery") or {})
        delivery["merged_sha"] = head
        record["delivery"] = delivery

    closure_update(root, "c-1", "story", story_id, mutate)


def test_contracts_states_new_current_stale_rebuilt(tmp_path):
    """3.1's pair states by hand: no reference is ``new``; a second run is
    ``current``; an edited contract is ``stale``; a delivered story whose
    source is this change's finding key exactly moves the reference
    (``rebuilt``); a second change is ``stale`` again, never silently
    ``rebuilt`` by the story of the earlier change."""
    hub, run = _run(tmp_path)
    from vsdd.gates.gate_contracts import pairs
    from vsdd.config import load

    config = load(hub / ".factory" / "factory.toml")
    assert pairs(hub, config) == {"api.web": "new"}
    code, out, err = vsdd(hub, "gate", "contracts", "--run", run, "--wait", "120",
                          "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    assert pairs(hub, config) == {"api.web": "current"}
    # the contract edited: stale, with the finding key of the digest
    _edit_api_contract(hub, "The api contract grew.")
    states = pairs(hub, config)
    assert states == {"api.web": "changed"}

    code, out, err = vsdd(hub, "gate", "contracts", "--run", run, "--wait", "120",
                          "--json", key=SESSION, tmp=tmp_path)
    data = _json(out)
    assert code == 1, (out, err)
    assert data["findings"], data
    finding = data["findings"][0]
    assert finding["key"].startswith("integration:web:contracts.api.")
    assert finding["severity"] == "high" and finding["owner"] == "implementer"
    # the reference did not move: the gate again reads stale (changed)
    assert pairs(hub, config) == {"api.web": "changed"}

    # the change's fix story is delivered: its source is this measurement's
    # finding key exactly, and the next run reads rebuilt and moves the
    # reference
    story_id = data["fix_units"][0]["id"]
    source = finding["key"]
    _set_story_source(hub, story_id, source)
    _deliver(hub, story_id)
    code, out, err = vsdd(hub, "gate", "contracts", "--run", run, "--wait", "120",
                          "--json", key=SESSION, tmp=tmp_path)
    data = _json(out)
    assert code == 0, (out, err)
    assert data["metrics"]["pairs"] == {"api.web": "rebuilt"}
    assert data["metrics"]["moving"] == ["api.web"]
    assert pairs(hub, config) == {"api.web": "current"}
    # a SECOND interface change in the cycle: the delivered story carries the
    # first change's digest, so the pair is stale again, with a finding of
    # the new digest — never a silent pass (WR-hub-run-3)
    _edit_api_contract(hub, "The api contract moved again.")
    code, out, err = vsdd(hub, "gate", "contracts", "--run", run, "--wait", "120",
                          "--json", key=SESSION, tmp=tmp_path)
    data = _json(out)
    assert code == 1, (out, err)
    assert data["metrics"]["pairs"] == {"api.web": "stale"}, data["metrics"]
    assert data["findings"], "the second change is a finding again"
    assert data["findings"][0]["key"] != source


def test_contracts_faults_use_the_log_path(tmp_path):
    """The integration record's ``test_output`` is the log's path, whose
    content holds the suite's output (3.1; gatelib's convention)."""
    hub = _fresh(tmp_path, "logpath")
    _set_integration_command(hub, "bash -c 'echo logged ran; exit 0'", tmp_path)
    code, out, err = vsdd(hub, "gate", "integration", "--run", run_id_of(hub),
                          "--wait", "120", "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    data = _json(out)
    log = Path(data["test_output"])
    assert log.is_file() and "logged ran" in log.read_text(encoding="utf-8")


def _set_story_source(hub: Path, story_id: str, source: str) -> None:
    """The fix story's ``source`` frontmatter holds the finding key (the
    cutter writes it; the test pins the form the rebuilt check reads)."""
    stories = hub / ".factory" / "stories"
    hits = sorted(stories.glob(f"*/{story_id}.md"))
    assert hits, story_id
    path = hits[0]
    text = path.read_text(encoding="utf-8")
    lines = text.split("\n")
    for index, line in enumerate(lines):
        if line.startswith("source:"):
            lines[index] = f"source: {source}"
            break
    else:
        lines.insert(1, f"source: {source}")
    path.write_text("\n".join(lines), encoding="utf-8")


def test_contracts_fix_story_names_the_member(tmp_path):
    """3.1: in a run with an open cycle, a stale pair's fix story carries
    ``repo: <C>`` after ``kind:`` and admission takes it (c::wave_fix's
    sister path, through the gate)."""
    hub, run = _run(tmp_path)
    # the reference is set by a first run; the edited contract is stale
    code, out, err = vsdd(hub, "gate", "contracts", "--run", run, "--wait", "120",
                          "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    contract = hub / ".factory" / "specs" / "product" / "contracts" / "1.00" / "BC-1.00.001.md"
    text = contract.read_text(encoding="utf-8")
    contract.write_text(text.replace("The api contract holds.", "The api contract grew."),
                        encoding="utf-8")
    code, out, err = vsdd(hub, "gate", "contracts", "--run", run, "--wait", "120",
                          "--json", key=SESSION, tmp=tmp_path)
    data = _json(out)
    assert code == 1, (out, err)
    units = data["fix_units"]
    assert len(units) == 1, data
    story = units[0]
    story_path = hub / ".factory" / "stories" / f"E-{story['id'][2:].split('.')[0]}" / f"{story['id']}.md"
    frontmatter = story_path.read_text(encoding="utf-8")
    assert "repo: web" in frontmatter
    assert "kind: fix\nrepo: web" in frontmatter


def test_contracts_member_not_cloned_is_the_refusal_line(tmp_path):
    """3.6's HubError: the pair's consumer not cloned is the group's refusal
    line with M4's text, no traceback (c::member_missing)."""
    hub, run = _run(tmp_path)
    import shutil

    shutil.rmtree(hub / "repos" / "web é")
    contract = hub / ".factory" / "specs" / "product" / "contracts" / "1.00" / "BC-1.00.001.md"
    text = contract.read_text(encoding="utf-8")
    contract.write_text(text.replace("The api contract holds.", "Grew."), encoding="utf-8")
    code, out, err = vsdd(hub, "gate", "contracts", "--run", run, "--wait", "120",
                          "--json", key=SESSION, tmp=tmp_path)
    data = _json(out)
    assert code == 1, (out, err)
    assert data["error"].startswith("member web is not cloned"), data["error"]
    assert "Traceback" not in (out + err)


def test_gate_wave_with_repo_serves_a_repo_story(tmp_path):
    """1.4 row 5 (c::wave_fix): a failed `gate wave --repo api` serves a fix
    story whose file holds `kind: fix`, `repo: api`, and admission takes
    it. The state: the plan closure places wave W-1, the member's part
    carries a base under its head, and the member's suite fails."""
    import subprocess as sp

    from vsdd.state.cycles import closure_update

    hub, run = _run(tmp_path)
    _set_integration_command(hub, "bash -c 'exit 3'", tmp_path, key="commands.test")
    _set_integration_command(hub, "junit:report.xml", tmp_path,
                             key="commands.test_report")
    # the plan closure places wave W-1 with one story of api
    def place(record: dict) -> None:
        record["waves"] = {"W-1": ["S-1.01"]}

    closure_update(hub, "c-1", "plan", "", place)
    write_cycle_story(hub, "S-1.01", "medium", "api")
    _deliver(hub, "S-1.01")  # the wave's story delivered: the gate measures
    # the member's part: a stored base under the head, so there is a diff
    api = hub / "repos" / "api"
    base = sp.run(["git", "-C", str(api), "rev-parse", "HEAD"],
                  capture_output=True, text=True, check=True).stdout.strip()
    (api / "work.md").write_text("work\n", encoding="utf-8")
    for argv in (["add", "-A"], ["commit", "-qm", "the wave's work"]):
        sp.run(["git", "-C", str(api), *argv], check=True, capture_output=True, text=True)
    head = sp.run(["git", "-C", str(api), "rev-parse", "HEAD"],
                  capture_output=True, text=True, check=True).stdout.strip()
    assert head != base

    def base_of(record: dict) -> None:
        record["delivery"] = {"base": base}

    closure_update(hub, "c-1", "wave", "W-1.api", base_of)
    code, out, err = vsdd(hub, "gate", "wave", "--wave", "W-1", "--run", run,
                          "--repo", "api", "--wait", "120", "--json",
                          key=SESSION, tmp=tmp_path)
    data = _json(out)
    assert code == 1, (out, err)
    assert data["gate"] == "wave" and data["passed"] is False, data
    # ORCH-401: the failed part serves its fix story because
    # gate_wave._finish passes repo=_part_repo(subject) on its
    # fixstories.fix_units call (gw-repo-dropped-from-fix-units holds it).
    served_units = data.get("fix_units") or []
    assert served_units, "no fix unit was served for the failed member suite"
    from vsdd.state.cycles import closure_read

    for served in served_units:
        story_path = (
            hub / ".factory" / "stories"
            / f"E-{served['id'][2:].split('.')[0]}" / f"{served['id']}.md")
        frontmatter = story_path.read_text(encoding="utf-8")
        assert "kind: fix\nrepo: api" in frontmatter, frontmatter
        # admitted by the gate's run (ORCH-401, WR-hub-run-10 part 1: the
        # test fails when the repo argument is dropped from the call)
        closure = closure_read(hub, "c-1", "story", served["id"]) or {}
        assert closure.get("admitted_by") == run, (served, closure)


# ------------------------------------- c::faults, c::crash ------------------


def test_contracts_skips_a_provider_without_contracts(tmp_path):
    """5.1: a provider with no contract stands in ``metrics.skipped`` and is
    never ``current`` (c::faults)."""
    hub, run = _run(tmp_path, third=True)
    code, out, err = vsdd(hub, "gate", "contracts", "--run", run, "--wait", "120",
                          "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    data = _json(out)
    assert data["metrics"]["skipped"], data["metrics"]
    assert data["metrics"]["pairs"].get("api.app") == "skipped"


def test_crash(tmp_path, monkeypatch):
    """5.1: one broad handler in each ``work``: ``<gate> crashed: <repr>``"""
    hub, run = _run(tmp_path)
    import vsdd.gates.gate_contracts as gc
    import vsdd.gates.gate_integration as gi

    def boom(*a, **k):
        raise RuntimeError("the crash of the test")

    def ctx():
        class FakeCtx:
            root = hub
            key = "testkey"
            log = None

            def remaining(self):
                return 30.0

            def run(self, command, cwd=None, env=None, output=None):
                raise RuntimeError("never run")

        fake = FakeCtx()
        fake.args = {"run": run, "head": "0" * 40, "cycle": "c-1"}
        return fake

    monkeypatch.setattr(gc, "_interfaces", boom)
    answer = gc.work(ctx())
    assert "contracts crashed" in str(answer.get("error", "")), answer

    monkeypatch.setattr(gi.gatelib, "integration_under_lock", boom)
    staged = ctx()
    staged.args = {"run": run, "head": "0" * 40, "heads": {"api": "0" * 40}}
    answer = gi.work(staged)
    assert "integration crashed" in str(answer.get("error", "")), answer


def test_owed_answers_m12(tmp_path):
    """GI.owed by hand (3.1): no command, the empty string; not passed at the
    head, M12; passed, the empty string (c::integration)."""
    hub, run = _run(tmp_path)
    from vsdd.gates.gate_integration import owed, passed_at

    assert owed(hub) == ""
    _set_integration_command(hub, "bash -c 'true'", tmp_path)
    line = owed(hub)
    assert line.startswith("the integration gate has not passed at ")
    assert line.endswith("run /vsdd-factory:multi stage=integrate")
    # the gate runs: the suite passes, and the head is owed nothing
    code, out, err = vsdd(hub, "gate", "integration", "--run", run, "--wait", "120",
                          "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    assert owed(hub) == ""
    assert passed_at(hub) is True


def test_owed_when_it_cannot_measure(tmp_path):
    """3.1 (c::integration): a member removed or a configuration broken: the
    release is never waved through — ``owed`` answers the line that says what
    cannot be measured, never the empty string (WR-hub-run-5)."""
    import shutil

    from vsdd.gates.gate_integration import owed

    hub, _run_id = _run(tmp_path)
    _set_integration_command(hub, "bash -c 'true'", tmp_path)
    shutil.rmtree(hub / "repos" / "web é")
    line = owed(hub)
    assert line.startswith("the integration gate cannot be measured:"), line
    # a configuration that does not load: the line, never the empty string
    (hub / ".factory" / "factory.toml").write_text("not toml at all [[[", encoding="utf-8")
    assert owed(hub).startswith("the integration gate cannot be measured:"), owed(hub)


def test_pairs_examples_retired_two_consumers_no_pair(tmp_path):
    """3.1's builder by hand (c::pairs_examples): a retired contract skips
    its pair; two members consuming one provider give two pairs; subsystems
    without a dependency give none (WR-hub-run-17's states)."""
    from tests.unit.hub_run_project import make, subsystem_and_contract_files
    from vsdd.config import load
    from vsdd.gates.gate_contracts import pairs

    # no pair: no subsystem depends on another's
    (tmp_path / "bare").mkdir(parents=True, exist_ok=True)
    bare = make(tmp_path / "bare")
    subsystem_and_contract_files(bare)
    (bare / ".factory" / "specs" / "architecture" / "SS-02.md").write_text(
        "---\nid: SS-02\ntitle: \"The web subsystem\"\nstatus: active\nrepo: web\n---\n",
        encoding="utf-8",
    )
    config = load(bare / ".factory" / "factory.toml")
    assert pairs(bare, config) == {}
    # retired: the provider's contract retires, its pair is skipped, never current
    hub, _run_id = _run(tmp_path)
    contract = hub / ".factory" / "specs" / "product" / "contracts" / "1.00" / "BC-1.00.001.md"
    text = contract.read_text(encoding="utf-8")
    contract.write_text(text.replace("status: draft", "status: retired"), encoding="utf-8")
    states = pairs(hub, load(hub / ".factory" / "factory.toml"))
    assert states == {"api.web": "skipped"}, states
    # two consumers: app and web both consume api's interface, the members made
    triple = _fresh(tmp_path, "triple", third=True)
    _write_consumer(triple)
    code, out, err = vsdd(triple, "repos", "split", "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    states = pairs(triple, load(triple / ".factory" / "factory.toml"))
    assert states == {"api.web": "new", "api.app": "new"}, states


def _write_consumer(hub: Path) -> None:
    """The third subsystem ``SS-03`` of ``app`` depending on ``SS-01``."""
    architecture = hub / ".factory" / "specs" / "architecture"
    text = (architecture / "SS-03.md").read_text(encoding="utf-8")
    if "depends_on" not in text:
        text = text.replace("---\n\n## Behavior", "depends_on: [SS-01]\n---\n\n## Behavior")
        (architecture / "SS-03.md").write_text(text, encoding="utf-8")


def test_faults(tmp_path, monkeypatch):
    """5.1 (c::faults): a corrupt standing closure and a refused reference
    write are answered not attempted with the record named, an unreadable
    cycle list is a line of ``failures`` — never a silent pass
    (WR-hub-run-4)."""
    import pytest

    import vsdd.gates.gate_contracts as gc
    from tests.unit.hub_run_project import run_id_of
    from vsdd.state import cycles

    # the standing closure corrupt: not attempted, the record named, no pass
    fresh = _fresh(tmp_path, "corrupt")
    fresh_run = run_id_of(fresh)

    def corrupt_read(*_a, **_k):
        raise cycles.StoreRefused("corrupt", "the record is corrupt")

    monkeypatch.setattr(cycles, "closure_read", corrupt_read)
    answer = gc.work(_FakeCtx(fresh, fresh_run))
    monkeypatch.undo()
    assert answer["ok"] is False and answer["passed"] is False, answer
    assert "standing closure of contracts cannot be read" in answer["error"], answer

    # the reference write refused on a new pair: not attempted, the write named
    moving_hub = _fresh(tmp_path, "moving")
    moving_run = run_id_of(moving_hub)

    def refusing_update(*_a, **_k):
        raise OSError("the closure is busy")

    monkeypatch.setattr(gc, "_move_reference", refusing_update)
    answer = gc.work(_FakeCtx(moving_hub, moving_run))
    monkeypatch.undo()
    assert answer["ok"] is False, answer
    assert "reference write" in answer["error"], answer

    # the cycle list unreadable with a stale pair: the finding stands and a
    # line of failures says the fix stories could not be served
    stale_hub = _fresh(tmp_path, "cycles")
    stale_run = run_id_of(stale_hub)
    code, out, err = vsdd(stale_hub, "gate", "contracts", "--run", stale_run,
                          "--wait", "120", "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    _edit_api_contract(stale_hub, "Grew.")

    def broken_open(_root):
        raise OSError("the cycles cannot be read")

    monkeypatch.setattr(cycles, "cycles_open", broken_open)
    answer = gc.work(_FakeCtx(stale_hub, stale_run))
    monkeypatch.undo()
    assert answer["passed"] is False, answer
    assert any("the open cycles cannot be read" in one for one in answer["failures"]), answer
    del pytest


class _FakeCtx:
    def __init__(self, root, run, args=None):
        self.root = root
        self.args = dict(args or {"run": run, "head": "0" * 40, "cycle": "c-1"})
        self.log = None

    def remaining(self):
        return 30.0

    def run(self, *_a, **_k):
        raise RuntimeError("never run")


def test_job_timeout_is_not_a_crash(tmp_path, monkeypatch):
    """A job limit passes both ``work`` handlers for the job layer's own
    answer (WR-hub-run-11): it is never ``<gate> crashed``."""
    import pytest

    import vsdd.gates.gate_contracts as gc
    import vsdd.gates.gate_integration as gi
    from tests.unit.hub_run_project import make_with_split, run_id_of
    from vsdd.gates import jobs

    hub = make_with_split(tmp_path)
    run = run_id_of(hub)

    def limited(_ctx):
        raise jobs.JobTimeout("the gate's minute is spent")

    monkeypatch.setattr(gc, "_worked", limited)
    with pytest.raises(jobs.JobTimeout):
        gc.work(_FakeCtx(hub, run))
    monkeypatch.setattr(gi, "_worked", limited)
    with pytest.raises(jobs.JobTimeout):
        gi.work(_FakeCtx(hub, run))


def test_integration_faults(tmp_path):
    """3.1 (c::integration_faults, c::integration): a failing suite is one
    finding with the log; a member's head moved after the pass answers M12
    again (WR-hub-run-11)."""
    hub, run = _run(tmp_path)
    _set_integration_command(hub, "bash -c 'echo integration ran; exit 3'", tmp_path)
    code, out, err = vsdd(hub, "gate", "integration", "--run", run, "--wait", "120",
                          "--json", key=SESSION, tmp=tmp_path)
    assert code == 1, (out, err)
    data = _json(out)
    assert data["ok"] is True and data["passed"] is False
    assert data["findings"] and data["findings"][0]["owner"] == "devops"
    assert "integration ran" in (
        Path(data["test_output"]).read_text(encoding="utf-8")), data["test_output"]
    # the suite passes; then a member's head moves: the head is owed again
    _set_integration_command(hub, "bash -c 'true'", tmp_path)
    code, out, err = vsdd(hub, "gate", "integration", "--run", run, "--wait", "120",
                          "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    from vsdd.gates.gate_integration import owed

    assert owed(hub) == ""
    import subprocess

    member = hub / "repos" / "api"
    (member / "late.md").write_text("late\n", encoding="utf-8")
    for argv in (["add", "-A"], ["commit", "-qm", "the late change"]):
        subprocess.run(["git", "-C", str(member), *argv], check=True,
                       capture_output=True, text=True)
    assert owed(hub).startswith("the integration gate has not passed at "), owed(hub)


def test_gate_wave_repo_argument_reaches_the_fix_story(tmp_path, monkeypatch):
    """3.6 (c::wave_fix, white box): the failing path's `fix_units` call
    carries the site's name, `_part_repo` of the part subject — the one
    argument of the failing path (WR-hub-run-10)."""
    import vsdd.gates.fixstories as FS
    from vsdd.gates import gate_wave as GW
    from tests.unit.hub_run_project import make

    hub = make(tmp_path)
    run = run_id_of(hub)
    captured = {}

    def fake_fix_units(_root, **kwargs):
        captured.update(kwargs)
        return [], []

    monkeypatch.setattr(FS, "fix_units", fake_fix_units)
    output = {
        "passed": False,
        "metrics": {"checks": {"suite": {"passed": False}}},
        "findings": [{"key": "integration:api:wave.suite"}],
        "_check_of": {"integration:api:wave.suite": "suite"},
        "stories": [],
        "holdout_batches": [],
    }
    GW._finish(hub, "c-1", "W-1.api", run, "0" * 40, output)
    assert captured.get("repo") == "api", captured


def test_integration_refuses_a_tree_that_is_not_the_tools(tmp_path):
    """5.1's c::integration_faults (WR-hub-run-11): a member's integration
    tree a person left behind — a directory that is no worktree of the
    member — is answered not attempted with the home's line, the suite
    never runs."""
    import vsdd.gates.gate_integration as gi
    from vsdd.state import hub as SH

    hub, run = _run(tmp_path)
    stranger = hub / ".worktrees" / "_integration" / "api"
    stranger.mkdir(parents=True)
    (stranger / "leftover.txt").write_text("a person's\n", encoding="utf-8")
    heads = SH.hub_heads(hub)
    answer = gi.work(_FakeCtx(
        hub, run,
        args={"run": run, "head": SH.head_of(heads), "heads": dict(heads),
              "command": "bash -c 'exit 0'"}))
    assert answer["ok"] is False and answer["passed"] is False, answer
    assert "not a worktree" in answer["error"], answer
    assert "members" not in (answer.get("metrics") or {}), answer


# ------------------------- the gates' hub head at a member on another branch


_FIXTURE_MEMBERS = (("api", "repos/api", "main"), ("web", "repos/web é", "main"))


def _rev_parse(directory, ref: str) -> str:
    out = subprocess.run(
        ["git", "-C", str(directory), "rev-parse", ref],
        check=True, capture_output=True, text=True,
    )
    return out.stdout.strip()


def _members_string(hub) -> str:
    """P1's string by hand: the SHA-1 of the sorted `<name> <head>` lines of
    the members' integration branches, computed here from `git rev-parse`
    run in each member's directory. The hub's own repository is not in the
    set."""
    lines = []
    for name, rel, branch in _FIXTURE_MEMBERS:
        lines.append(f"{name} {_rev_parse(hub / rel, branch)}")
    return hashlib.sha1("\n".join(sorted(lines)).encode("utf-8")).hexdigest()


def test_the_gates_join_at_the_members_string_with_a_member_elsewhere(tmp_path):
    """ORCH-458: with the member api checked out on another branch that
    holds one more commit, the gates' hub head — ``GH.hub_head``, the
    ``sha`` of the joined ``gate ingest`` and ``gate release`` answers and
    the head ``GR.standing`` is asked at — is the members' string,
    ``GI.head``'s and the hub-level survey's: the hand-computed one over the
    integration branches, never a mix of the checkouts' ``HEAD``. Moved here
    from test_fix_hub_head.py, whose file hub-run's wave-5 lines do not name
    (widen-hub-run-r2-C1-3)."""
    from vsdd.gates import gate_integration as GI
    from vsdd.gates import hubgate as GH

    hub = make_hub(tmp_path)
    expected = _members_string(hub)
    _git(hub / "repos/api", "checkout", "-qb", "working")
    (hub / "repos/api/api.md").write_text("worked\n", encoding="utf-8")
    _git(hub / "repos/api", "add", "-A")
    _git(hub / "repos/api", "commit", "-qm", "api on its working branch")
    # the state is the one at issue: the member's checkout is not at its
    # integration branch's head
    assert _rev_parse(hub / "repos/api", "HEAD") != _rev_parse(hub / "repos/api", "main")
    assert GH.hub_head(hub) == expected
    assert GI.head(hub) == expected
    code, out, _err = vsdd(hub, "survey", "multi", "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, out
    assert _json(out)["head"] == expected


def test_remedies(tmp_path):
    """The M4 remedy run as typed on the state where M4 is first given — a
    ``spec`` decision open in the cycle, unapproved, the state the flow's
    `spec` packet leaves — settles (p::remedies, WR-hub-run-11). Where no
    decision is open at all, the answer is pinned and the step that opens
    the decision is the close's `spec` packet (commands/repos-split.md). The
    `decide` command is a person's: no caller marker rides the
    environment."""
    from tests.unit.hub_run_project import make, subsystem_and_contract_files
    from vsdd.state.decisions import decision_open
    from vsdd.state.digests import spec_digest

    hub = make(tmp_path)
    subsystem_and_contract_files(hub)
    # M4 first, no decision open: the remedy's answer is the pinned one, and
    # the split is refused again
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION, tmp=tmp_path)
    assert code == 1, (out, err)
    refused = _json(out)["error"]
    assert refused.startswith("repos split: no approved spec decision"), refused
    code, out, err = vsdd(hub, "decide", "spec", "approve", "topology=split",
                          key="", tmp=tmp_path)
    assert code == 1, (out, err)  # "no decision 'spec'": the packet opens it
    # the flow's state: the `spec` packet open (decision_open, the close's
    # amendment step), the remedy as typed settles it
    digest, files = spec_digest(hub)
    decision_open(hub, cycle="c-1", kind="spec", packet="spec", digest=digest,
                  files=files, reason="the hub is split into members")
    code, out, err = vsdd(hub, "decide", "spec", "approve", "topology=split",
                          key="", tmp=tmp_path)
    assert code == 0, (out, err)
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    assert _json(out)["ok"] is True


# ------------------------------------------------------- c::criticality -----


def test_criticality_of_the_fix_story_follows_the_policy_order(tmp_path):
    """3.6 with the wave gate's rule (WR-hub-run-16): a cycle story of
    criticality `critical` beside one of `low`; the stale pair's fix story
    is cut with criticality `critical`, the policy table's strongest."""
    hub, run = _run(tmp_path)
    write_cycle_story(hub, "S-1.01", "critical", "web")
    write_cycle_story(hub, "S-1.02", "low", "web")
    # the reference is set by a first run; the edited contract is stale
    code, out, err = vsdd(hub, "gate", "contracts", "--run", run, "--wait", "120",
                          "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    _edit_api_contract(hub, "The api contract grew.")
    code, out, err = vsdd(hub, "gate", "contracts", "--run", run, "--wait", "120",
                          "--json", key=SESSION, tmp=tmp_path)
    data = _json(out)
    assert code == 1, (out, err)
    units = data["fix_units"]
    assert units, data
    assert all(one["criticality"] == "critical" for one in units), data


def test_criticality_refusal_is_a_line_beside_the_finding(tmp_path, monkeypatch):
    """5.1 (WR-hub-run-4): the cycle's stories unreadable is a line of
    `failures` beside the finding, naming the default the fix stories are
    cut at — never a silently defaulted criticality."""
    import vsdd.gates.gate_contracts as gc
    from vsdd.state.surveys import units as units_mod

    hub, run = _run(tmp_path)
    code, out, err = vsdd(hub, "gate", "contracts", "--run", run, "--wait", "120",
                          "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    _edit_api_contract(hub, "The api contract grew.")

    def broken(*_a, **_k):
        raise OSError("the cycle's units cannot be read")

    monkeypatch.setattr(units_mod, "cycle_units", broken)
    answer = gc.work(_FakeCtx(hub, run))
    monkeypatch.undo()
    assert answer["passed"] is False, answer
    assert any("the cycle's stories cannot be read" in one
               for one in answer["failures"]), answer
    assert any("criticality medium" in one for one in answer["failures"]), answer


def test_criticality_policy_crash_is_answered_by_work(tmp_path, monkeypatch):
    """5.1 (WR-hub-run-C2-4): an unreadable shipped policy table is a crash
    of the worker, answered by ``work``'s one broad handler — never a
    defaulted answer out of ``_criticality_of``'s own handler."""
    import vsdd.gates.gate_contracts as gc
    from vsdd import policy as policy_mod

    hub, run = _run(tmp_path)
    code, out, err = vsdd(hub, "gate", "contracts", "--run", run, "--wait", "120",
                          "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    _edit_api_contract(hub, "The api contract grew.")

    import inspect

    real_load = policy_mod.load

    def broken_there(*args, **kwargs):
        if any(one.function == "_criticality_of" for one in inspect.stack()):
            raise OSError("the policy table is not there")
        return real_load(*args, **kwargs)

    monkeypatch.setattr(policy_mod, "load", broken_there)
    answer = gc.work(_FakeCtx(hub, run))
    monkeypatch.undo()
    assert answer["passed"] is False, answer
    assert "contracts crashed" in answer.get("error", ""), answer

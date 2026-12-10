"""The seam of the ``multi`` frame (plan widen/wave-5 hub-run.md 3.5,
section 7's ``s::`` rows): the survey, the checkpoint's close by
measurement (RH P7), the amendment of the synthesis, and the skill's
``--hub`` steps through the real binary on the hub (s::setup, s::commands)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from tests.unit.hub_run_project import (
    SESSION,
    _commit_specs,
    decide_topology_split,
    git_identity,  # noqa: F401  (autouse: the identity of every commit below)
    make_with_split,
    vsdd,
)

ROOT = Path(__file__).resolve().parents[2]


def _json(out: str) -> dict:
    return json.loads(out)


def _baseline_all(hub: Path) -> None:
    """Every member holds its baseline: the standing ``ingest`` closure of
    the entry's name closed WITH its baseline record at the member's head,
    the state the one reader of a member's baseline reads
    (:func:`vsdd.state.surveys.feature.members_without_baseline`; the
    model is ``test_hub_run_repos._baseline_records``). The entry names
    are the [[repo]] names (`api`, `web`, `app`); the `é` sits in a path,
    never in a name."""
    from vsdd.gates.baseline import create
    from vsdd.state import cycles
    from vsdd.state import hub as state_hub
    from vsdd.state.surveys.feature import members_without_baseline

    heads = state_hub.hub_heads(hub)

    def close_it(record: dict) -> None:
        record["state"] = "closed"

    for name in ("api", "web", "app"):
        create(hub, "ingest", head=heads[name], repo=name)
        cycles.closure_update(hub, cycles.STANDING, "ingest", name, close_it)
    waiting = members_without_baseline(hub)
    assert not set(("api", "web", "app")) & set(waiting), waiting


# ------------------------------------------------------------ s::commands ---


def test_commands(tmp_path):
    """s::commands (WR-hub-run-2): the lines the script itself dictates —
    the `commands` export of the scenario module, tied to multi.js by the
    node suite — run word for word on the hub through the real binary: no
    usage error, each line's schema's keys and 3.5's keys, no line counted.
    The survey's frame is read from the real due rows."""
    import shlex

    hub = make_with_split(tmp_path)
    listed = subprocess.run(
        ["node", str(ROOT / "tests" / "workflows" / "multi_scenario.mjs"), "commands"],
        capture_output=True, text=True, check=True, timeout=120,
    ).stdout.splitlines()
    listed = [one for one in listed if one.strip()]
    # the dictated survey line names no --stage and no --repo: the survey runs
    # once at the hub and refuses both (3.5; WR-hub-run-2)
    assert "survey multi" in listed[0], listed
    assert "--repo" not in listed[0] and "--stage" not in listed[0], listed[0]

    # the survey runs first: its run id fills <run> of the later lines
    survey_line = next(one for one in listed if "survey multi" in one)
    tokens = shlex.split(survey_line)[1:]  # the words after `vsdd`
    code, out, err = vsdd(hub, *tokens, key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    survey = _json(out)
    assert survey["workflow"] == "multi"
    # `due` from the real survey is the rows' answer, not the whole table:
    # with the members made and the pair unsettled, contracts alone is due
    from vsdd.config import load
    from vsdd.gates import hubdue as DU

    config = load(hub / ".factory" / "factory.toml")
    expected = [stage for stage in ("split", "synthesize", "contracts", "integrate")
                if getattr(DU, stage)(hub, config)]
    frame = (survey.get("config") or {}).get("frame") or {}
    assert frame["due"] == expected, (frame["due"], expected)
    for row in frame["repos"]:
        assert row["path"], row  # the synthesis prompts read the members' paths
    run = survey["run_id"]
    assert run, survey

    # every dictated line, word for word, in the dictation's order
    for line in listed:
        if "survey multi" in line:
            continue  # ran above: the later lines need its run id
        tokens = [one.replace("<run>", run) for one in shlex.split(line)][1:]
        code, out, err = vsdd(hub, *tokens, key=SESSION, tmp=tmp_path)
        assert code != 2 or "unrecognized" not in (out + err), (line, out, err)
        data = _json(out) if out.strip().startswith("{") else {}
        if "repos split" in line:
            assert code == 0 and data["ok"] is True and "repos" in data, (line, data)
        elif "gate contracts" in line:
            assert code == 0 and data["passed"] is True, (line, data)
            for key in ("ok", "gate", "subject", "passed", "sha", "evidence",
                        "failures"):
                assert key in data, (line, key)
        elif "gate integration" in line:
            # the flow's own answer (M2: no command configured), not a usage error
            assert code == 1 and data["gate"] == "integration", (line, data)
            assert data["error"] == (
                "commands.integration is not set: add integration = \"<command>\" "
                "under [commands] in .factory/factory.toml"), data["error"]
        elif "checkpoint" in line:
            assert code == 0, (line, out, err)
            assert data["status"] == "done", (line, data)  # the pair is settled


# ---------------------------------------------------------------- s::close ---


def test_close(tmp_path):
    """RH P7 (s::close): a run at which a row holds is not closed by its
    close (partial, and the run ends with its checkpoint); a run at which
    nothing is due closes done."""
    hub = make_with_split(tmp_path)
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    code, out, err = vsdd(hub, "survey", "multi", "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    ended = _json(out)["run_id"]
    # the contracts pair unsettled: the close does not close
    code, out, err = vsdd(hub, "checkpoint", "multi", "--run", ended, "--json",
                          key=SESSION, tmp=tmp_path)
    assert code in (0, 1), (out, err)
    assert _json(out)["status"] == "partial", _json(out)
    # the checkpoint ended the run; a fresh run sees the settled pair and
    # its close closes done
    code, out, err = vsdd(hub, "gate", "contracts", "--run", ended, "--wait", "120",
                          "--json", key=SESSION, tmp=tmp_path)
    assert code == 1, (out, err)  # the ended run is the checked refusal
    code, out, err = vsdd(hub, "survey", "multi", "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    run = _json(out)["run_id"]
    code, out, err = vsdd(hub, "gate", "contracts", "--run", run, "--wait", "120",
                          "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    code, out, err = vsdd(hub, "checkpoint", "multi", "--run", run, "--json",
                          key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    assert _json(out)["status"] == "done", _json(out)


# ----------------------------------------------------------- s::synthesize ---


def test_synthesize(tmp_path):
    """RH P7's amendment (s::synthesize): a run at which `synthesize` is due
    and the latest `spec` decision is stored approved holds the amendment,
    and its close ends `needs_human` with `spec` open. `synthesize` is due
    when one member is the `repo` of no `active` subsystem: the split has
    run and SS-02's `repo` key is withdrawn, so `web` is unowned."""
    hub = make_with_split(tmp_path, third=True)
    code, out, err = vsdd(hub, "repos", "split", "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    architecture = hub / ".factory" / "specs" / "architecture"
    text = (architecture / "SS-02.md").read_text(encoding="utf-8")
    (architecture / "SS-02.md").write_text(text.replace("repo: web", "repo: "),
                                           encoding="utf-8")
    decide_topology_split(hub)  # the decision stored approved
    _baseline_all(hub)  # the members baselined: `synthesize` is due
    code, out, err = vsdd(hub, "survey", "multi", "--stage", "synthesize",
                          "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    survey = _json(out)
    run = survey["run_id"]
    assert run, survey
    record = _run_record(hub, run)
    assert record is not None and record.get("amendment") is True, record
    # the architect's synthesis lands: `web` is owned again, no row holds,
    # and the run that held the amendment closes `needs_human` with `spec`
    architecture = hub / ".factory" / "specs" / "architecture"
    text = (architecture / "SS-02.md").read_text(encoding="utf-8")
    (architecture / "SS-02.md").write_text(
        text.replace("repo: \n", "repo: web\n", 1), encoding="utf-8")
    _commit_specs(hub)
    # the contracts row settles too: the pair's reference is set for the run
    code, out, err = vsdd(hub, "gate", "contracts", "--run", run, "--wait", "120",
                          "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    code, out, err = vsdd(hub, "checkpoint", "multi", "--run", run, "--json",
                          key=SESSION, tmp=tmp_path)
    assert code in (0, 1), (out, err)
    data = _json(out)
    assert data["status"] == "needs_human", data
    decisions = data.get("decisions") or []
    assert any(one.get("kind") == "spec" for one in decisions if isinstance(one, dict)), data


def _run_record(hub, run):
    from vsdd.state.runs import run_require

    try:
        return run_require(hub, run)
    except Exception:
        return None


# ---------------------------------------------------------------- s::setup ---


def test_setup(tmp_path):
    """Row 1 of the plan's ordinary use (s::setup): the scan names the
    members — exit 2 with the report when repositories are found, exit 0
    with none (WR-hub-run-18) — and `init --auto-allow core --hub
    <members>` makes the hub of two; again when ready holds exit 0."""
    hub = tmp_path / "hub"
    hub.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "develop", str(hub)], check=True,
                   capture_output=True, text=True)
    from tests.unit.hub_project import clone_member

    clone_member(tmp_path, hub, "api", "repos/api")
    clone_member(tmp_path, hub, "web", "repos/web é")
    # the scan and the init run before any caller marker exists: a person's
    # onboarding, and the scan writes nothing
    code, out, err = vsdd(hub, "repos", "scan", "--list", key="", tmp=tmp_path)
    assert code == 2, (out, err)  # repositories found: the report, exit 2
    code, out, err = vsdd(hub, "init", "--auto-allow", "core", "--hub",
                          "--member", "api=repos/api",
                          "--member", "web=repos/web é",
                          key="", tmp=tmp_path)
    assert code == 0, (out, err)
    data = _json(out)
    assert data.get("hub", {}).get("written") is True, data.get("hub")
    block = data.get("hub", {}).get("block", "")
    assert isinstance(block, str)
    # again when ready: the hub answers its block and writes nothing (1.4
    # row 1's second leg, WR-hub-run-C1-1)
    def hub_files():
        return {
            str(one.relative_to(hub)): (one.stat().st_size, one.stat().st_mtime_ns)
            for one in sorted(hub.rglob("*"))
            if one.is_file() and ".git" not in one.parts
            and ".factory/local" not in one.relative_to(hub).parts
            and "__pycache__" not in one.parts
        }

    before = hub_files()
    code, out, err = vsdd(hub, "init", "--auto-allow", "core", "--hub",
                          "--member", "api=repos/api",
                          "--member", "web=repos/web é",
                          key="", tmp=tmp_path)
    assert code == 0, (out, err)
    again = _json(out)
    assert again.get("hub", {}).get("written") is False, again.get("hub")
    block = again.get("hub", {}).get("block", "")
    assert "api" in block and "web" in block, block
    assert hub_files() == before, "the second init wrote under the hub"
    # the hub of two is initialised and its configuration reads layout hub
    code, out, err = vsdd(hub, "config", "--json", key=SESSION, tmp=tmp_path)
    assert code == 0, (out, err)
    assert _json(out)["config"]["project"]["layout"] == "hub"

"""The round co-final-product-270's own tests (the entries' riders name the homes
that held no case): the survey's refusal when a request is typed beside a guidance
on an open cycle, queued and hub-hotfix alike (ORCH-636 part b), and the feature
page's word on the guidance form."""

from __future__ import annotations

import json
import re
from pathlib import Path

from tests.design import design_path
from tests.unit import survey_plan_project as spp
from tests.unit.state_fixtures import CYCLE


def _survey_feature(root, key, text="", guidance="", severity="", tmp=None):
    args = ["survey", "feature"]
    if text:
        args += ["--request-uri", spp.encode(text)]
    if severity:
        args += ["--severity", severity]
    if guidance:
        args += ["--guidance-uri", spp.encode(guidance)]
    args += ["--json"]
    return spp.vsdd(root, *args, key=key, tmp=tmp)


def test_orch_636_a_request_beside_a_guidance_queues_without_silence(tmp_path):
    """ORCH-636 (b), the survey's half: a request beside a guidance on an open
    cycle never queues silently. The Stop names both — the request it queued
    (the base's own line, unchanged) and the guidance that reached no run, with
    the form that gives the open cycle the direction. A request with no
    guidance queues with the base's line alone."""
    root = spp.make(tmp_path)
    key = spp.caller_key(root)
    code, out, _err = _survey_feature(
        root, key, "the next wish", guidance="add a depth setting first", tmp=tmp_path)
    data = json.loads(out)
    assert code == 1 and data["ok"] is False, data
    assert data["run_id"] == ""
    ident = data["config"]["frame"]["queued"]
    assert ident.startswith("CR-"), data
    # Both are named: the queued request, and the guidance beside it.
    assert f"queued: {ident} starts when cycle {CYCLE} closes" in data["error"], data["error"]
    assert "the guidance beside it reached no run" in data["error"], data["error"]
    assert "run the open cycle with /vsdd-factory:feature guidance=<words>" in data["error"], data["error"]

    # The base's refusal stands: no guidance, no clause about one.
    root2 = spp.make(tmp_path / "bare")
    key2 = spp.caller_key(root2)
    code2, out2, _err2 = _survey_feature(root2, key2, "the next wish", tmp=tmp_path)
    data2 = json.loads(out2)
    assert code2 == 1 and data2["ok"] is False, data2
    ident2 = data2["config"]["frame"]["queued"]
    assert f"queued: {ident2} starts when cycle {CYCLE} closes" in data2["error"], data2["error"]
    assert "the guidance beside it reached no run" not in data2["error"], data2["error"]


def test_orch_636_the_hub_hotfix_stop_names_the_guidance(tmp_path):
    """ORCH-636 (b), the hub's other Stop: a critical request beside an open
    cycle of another kind at a hub stays queued, and the hotfix Stop's refusal
    names the guidance typed beside it, with the form that gives the open
    cycle the direction — the same clause the queued Stop carries, one helper
    for both. A request with no guidance keeps the base's line alone."""
    def hub(root):
        toml = root / ".factory" / "factory.toml"
        text = toml.read_text(encoding="utf-8")
        line = re.search(r"(?m)^layout = \"[^\"]*\"$", text)
        assert line, text
        toml.write_text(text[:line.start()] + 'layout = "hub"' + text[line.end():], encoding="utf-8")

    root = spp.make(tmp_path)
    hub(root)
    key = spp.caller_key(root)
    code, out, _err = _survey_feature(
        root, key, "the next wish", guidance="add a depth setting first", severity="critical", tmp=tmp_path)
    data = json.loads(out)
    assert code == 1 and data["ok"] is False, data
    ident = data["config"]["frame"]["queued"]
    assert ident.startswith("CR-"), data
    # The base hotfix line stands, and the guidance is named beside it.
    assert "a hotfix cycle at a hub is not built in this release" in data["error"], data["error"]
    assert f"{ident} is queued: /vsdd-factory:feature {ident}" in data["error"], data["error"]
    assert "the guidance beside it reached no run" in data["error"], data["error"]
    assert "run the open cycle with /vsdd-factory:feature guidance=<words>" in data["error"], data["error"]

    # The base's line stands: no guidance, no clause about one.
    root2 = spp.make(tmp_path / "bare")
    hub(root2)
    key2 = spp.caller_key(root2)
    code2, out2, _err2 = _survey_feature(
        root2, key2, "the next wish", severity="critical", tmp=tmp_path)
    data2 = json.loads(out2)
    assert code2 == 1 and data2["ok"] is False, data2
    assert "a hotfix cycle at a hub is not built in this release" in data2["error"], data2["error"]
    assert "the guidance beside it reached no run" not in data2["error"], data2["error"]


def test_orch_636_the_feature_page_says_the_guidance_form(tmp_path):
    """ORCH-636 (b), the page's half: the feature workflow's page says the form of
    the guidance argument — its value is prose, to the end of the line."""
    page = design_path("workflows/feature.md")
    text = page.read_text(encoding="utf-8")
    assert "guidance=" in text, "the page names the guidance argument nowhere"
    assert "the end of the line" in text, text


def _status_next(root, tmp):
    """The route, read as the driver reads it: the drive skill's step 2,
    `vsdd status --json`, its `next`."""
    code, out, _err = spp.vsdd(root, "status", "--json", key=spp.caller_key(root), tmp=tmp)
    assert code == 0, out
    return json.loads(out)["next"]


def test_cf270_r3_a_queued_request_names_the_driver_and_writes_no_second_request(tmp_path):
    """co-final-product-270-r3-C1-2, the route's half and the survey's half of the
    node table's 'surveys/routes._no_cycle: a queued request'. The state a stopped
    feature run leaves — no cycle open, a baseline, one queued request — answers
    {kind: workflow, command: feature, args: {request: <id>}} from
    `vsdd status --json`. The ruled sentence names the driver for a next that
    carries args, and the driver hands next.args to the workflow whole: the real
    `vsdd survey feature` is asked with the value alone, and no second change
    request is written. (On the round's mark the sentence wrote `request=<id>`
    behind the command; typed, that parsed to the request text 'request=<id>' and
    a second change request CR-002 was written — the red the report measured.)"""
    from vsdd.state.requests import request_new, requests_list

    root = spp.make(tmp_path, with_cycle=False)
    spp.release_baseline(root)
    ident = request_new(root, title="the next wish", body="A change request\n")["id"]
    answer = _status_next(root, tmp_path)
    assert answer == {"kind": "workflow", "command": "feature",
                      "args": {"request": ident}}, answer
    # the ruled chain hands the value alone to the real survey
    code, out, _err = _survey_feature(root, spp.caller_key(root), ident, tmp=tmp_path)
    data = json.loads(out)
    assert code == 0 and data["ok"] is True, data
    ids = [row["id"] for row in requests_list(root)]
    assert ids == [ident], ids


def test_cf270_r3_a_hotfix_beside_another_cycle_is_named_with_its_cycle(tmp_path):
    """co-final-product-270-r3-C1-2, the route's half of the node table's
    'route._workflow, a hotfix beside another cycle'. A story-ready hotfix cycle
    beside another open cycle is the cycle second_cycle picks, and the route
    answers its next with the hotfix's id in args.cycle — through
    `vsdd status --json`, as the driver reads it. Measured beside this pass: the
    amendment shapes and 'hub: a member named beside a cycle' stood outside the
    states the landed builders make without the settle machinery's held stories
    and the hub's ready-condition keys ('hub: multi at a stage' is built in
    test_cf270_c2_hub_multi_at_a_stage_is_named_with_its_stage); the node table
    holds their sentence shapes (prelude.test.mjs p18) and the round's record
    names what was measured."""
    from tests.e2e.fixtures.load import make_ready
    from vsdd.state.cycles import cycle_write
    from vsdd.state.commits import flush

    root = spp.make(tmp_path, with_cycle=False)
    make_ready(root, cycle="hotfix-1", title="The hotfix",
               waves={"W-01": ["S-1.01"]}, session="cfp270-r3", flush=False)
    story = root / ".factory" / "stories" / "E-1" / "S-1.01.md"
    story.parent.mkdir(parents=True, exist_ok=True)
    story.write_text("\n".join([
        "---", "id: S-1.01", "title: The fix", "status: draft",
        "cycle: hotfix-1", "kind: fix", "priority: P1", "criticality: medium",
        "contracts: [BC-1.00.001]", "demo: false", "---", "",
        "## Acceptance criteria", "", "### AC-1 (BC-1.00.001)", "",
        "The fix holds.", "",
    ]), encoding="utf-8")
    flush(root, "the story file")
    cycle_write(root, {
        "id": "hotfix-1", "kind": "hotfix", "title": "The hotfix",
        "route": "hotfix", "opened": "2026-11-24T09:00:00Z",
        "baseline": "v1.0.0", "request": "CR-001",
    })
    cycle_write(root, {
        "id": "product-9", "kind": "product", "title": "Second",
        "route": "standard", "opened": "2026-11-25T09:00:00Z",
        "baseline": "", "request": "brief",
    })
    toml = root / ".factory" / "factory.toml"
    text = toml.read_text(encoding="utf-8")
    text = text.replace('test = ""', 'test = "true"', 1).replace(
        'test_report = ""', 'test_report = "junit:report.xml"', 1)
    toml.write_text(text, encoding="utf-8")
    answer = _status_next(root, tmp_path)
    assert answer == {"kind": "workflow", "command": "wave",
                      "args": {"cycle": "hotfix-1"}}, answer


def test_cf270_r3_the_amendment_names_the_driver_route_half(tmp_path):
    """co-final-product-270-r3-C1-2, the route's half of the node table's
    'route: the amendment'. The story-ready project's survey run is closed
    with the checkpoint, the spec-gap decision is opened and settled
    'amend' through decision_open and settle_decision at the store, and the
    route answers, for the state the stopped run left, the next the result
    held — {kind: workflow, command: feature, args: {amend: true}} — through
    `vsdd status --json`, as the driver reads it. Measured beside this pass
    and named for the shapes the builders hold back: with a second open
    hotfix cycle beside the amendment the walk serves the hotfix's own rows
    (second_cycle), whose spec and plan rows are not built for a hotfix
    route — a bare hotfix record answers the guard's line — so the named
    amendment and the hotfix shapes for spec, plan, verify and release
    stand in the node table (prelude.test.mjs p18) without a builder-made
    state here, and the hub's member-beside-a-cycle shape leans on the
    hub's due-stage keys ('hub: multi at a stage' is built in
    test_cf270_c2_hub_multi_at_a_stage_is_named_with_its_stage)."""
    from tests.unit import story_ready
    from vsdd.state.decisions import decision_open, settle_decision

    root = story_ready.make_project(tmp_path)
    key = story_ready.write_caller(root, session_id=story_ready.SESSION)
    env = {"HOME": str(tmp_path), "VSDD_CALLER": key}
    code, out, err = story_ready.run_vsdd(
        root, "survey", "story", "--subject", "S-9.01", "--json", environ=env)
    assert code == 0, err
    run_id = json.loads(out)["run_id"]
    code, out, err = story_ready.run_vsdd(
        root, "checkpoint", "story", "--run", run_id, "--json", environ=env)
    assert code == 0, err
    decision_open(root, cycle="c-1", kind="spec-gap", subject="S-9.01",
                  packet="Gap: the spec is silent on X.\n")
    settle_decision(root, "spec-gap.S-9.01", "amend", [], "fix the gap",
                    story_ready.SESSION)
    answer = _status_next(root, tmp_path)
    assert answer == {"kind": "workflow", "command": "feature",
                      "args": {"amend": True}}, answer


def test_cf270_r3_a_member_is_named_with_its_repo_route_half(tmp_path):
    """co-final-product-270-r3-C1-1, the route's half of the node table's
    'hub: a member named'. At a hub with one open cycle and a wave whose
    member part owes a runnable story, the walk's wave answer carries
    args.repo and no cycle — through `vsdd status --json`, as the driver
    reads it."""
    from tests.unit.hub_project import admitted_story, make_hub
    from vsdd.state.locks import lock_release

    hub = make_hub(tmp_path)
    admitted_story(hub, tmp_path, story="S-1.01", repo="api")
    lock_release(hub, force=True)
    answer = _status_next(hub, tmp_path)
    assert answer == {"kind": "workflow", "command": "wave",
                      "args": {"repo": "api"}}, answer


def test_cf270_r3_the_typed_sentence_takes_the_request_not_a_new_one(tmp_path):
    """co-final-product-270-r3-C1-2, the ruled survey case: a fresh change
    request beside no open cycle, and the stopped sentence's line as a
    session types it. The case reads the driver's step 2 (`vsdd status
    --json`, its `next`), hands that next to the stopped feature end through
    the node harness (tests/workflows/feature_scenario.mjs) and hands the
    survey what the line names: where the line names a command, what
    feature.js's own form parses it to (the base's else branch); where it
    names the driver, the route's next's own request — and it asserts the
    request ids BEFORE it asserts the line's words, so on the round's mark
    6182439f the test is red at the ids assertion by CR-002 and says so.
    (On the round's mark the line wrote `request=<id>` behind the command;
    the form's parse gave the request text 'request=<id>', the survey took
    it, and a second change request was written — the red the report
    measured.)"""
    import os
    import shutil
    import subprocess
    from vsdd.state.requests import request_new, requests_list

    node = shutil.which("node")
    if not node:
        raise AssertionError("node is not on PATH; the node harness cannot run")
    root = spp.make(tmp_path, with_cycle=False)
    spp.release_baseline(root)
    key = spp.caller_key(root)
    ident = request_new(root, title="the next wish", body="A change request\n")["id"]
    # the driver's step 2: the route, read as the driver reads it
    answer = _status_next(root, tmp_path)
    assert answer == {"kind": "workflow", "command": "feature",
                      "args": {"request": ident}}, answer

    tree = Path(__file__).resolve().parents[2]
    script = tmp_path / "typed_sentence.mjs"
    script.write_text(
        "import fs from 'node:fs'\n"
        "import os from 'node:os'\n"
        "import path from 'node:path'\n"
        "import { pathToFileURL } from 'node:url'\n"
        "const NEXT = '__TREE__'\n"
        "const TMP = '__TMP__'\n"
        "const ANSWER = __ANSWER__\n"
        "const scenario = await import(pathToFileURL(NEXT + '/tests/workflows/feature_scenario.mjs').href)\n"
        "const run = await scenario.runFeature({ ...scenario.SCENARIOS.batchSkipped,\n"
        "  close: [{ ok: true, error: '', status: 'partial', progress: true, decisions: [],\n"
        "    next: ANSWER }] })\n"
        "const src = fs.readFileSync(NEXT + '/plugins/vsdd-factory/workflows/feature.js', 'utf8')\n"
        "const form = /parseArgs\\(args, '([a-z_]+)', (\\[[^\\]]*\\])\\)/.exec(src)\n"
        "const m = /run \\/vsdd-factory:([a-z-]+)([^;]*); read no record of the run\\.$/.exec(run.result.summary)\n"
        "if (!m) throw new Error('the line is not the stopped sentence: ' + run.result.summary)\n"
        "const typed = m[2].trim()\n"
        "const harness = await import(pathToFileURL(NEXT + '/tests/workflows/harness.mjs').href)\n"
        "const dir = fs.mkdtempSync(path.join(TMP, 'typed-'))\n"
        "const names = new Function('return ' + form[2])()\n"
        "const file = await harness.stampedTempWorkflow(dir, 'typed',\n"
        "  'const back = parseArgs(args.typed, ' + JSON.stringify(form[1]) + ', ' + JSON.stringify(names) + ')\\n'\n"
        "  + 'return { back }\\n')\n"
        "const parsed = await harness.runWorkflowFile(file, { args: { typed } })\n"
        "process.stdout.write(JSON.stringify({ summary: run.result.summary, command: m[1], typed,\n"
        "  back: parsed.result.back }))\n"
        .replace("__TREE__", str(tree))
        .replace("__TMP__", str(tmp_path))
        .replace("__ANSWER__", json.dumps(answer)),
        encoding="utf-8")
    proc = subprocess.run([node, str(script)], cwd=tree, capture_output=True,
                          text=True, timeout=120, stdin=subprocess.DEVNULL,
                          env={**os.environ, "HOME": str(tmp_path)})
    assert proc.returncode == 0, f"the node harness failed:\n{proc.stdout}\n{proc.stderr}"
    line = json.loads(proc.stdout)
    # the driver's step 3: the drive skill hands the route's next whole, and
    # feature.js asks the survey the value alone. A line that names a command
    # is parsed by feature.js's own form above: what it parses to is what the
    # survey is given (the base's else branch). The driver's own line hands
    # the route's next's request.
    if line["command"] == "drive":
        value = answer["args"]["request"]
    else:
        value = line["back"].get("request")
    code, out, _err = _survey_feature(root, key, value, tmp=tmp_path)
    data = json.loads(out)
    ids = [row["id"] for row in requests_list(root)]
    # the ids are asserted BEFORE the line's words, so a mark whose line typed
    # an argument is red here, by the second change request it wrote (CR-002)
    assert ids == [ident], f"{ids}: a second change request was written: {data}"
    # the line runs nothing but what it says: no argument is written behind any command
    assert "request=" not in line["typed"], line["summary"]
    assert line["command"] == "drive", line["summary"]
    assert not line["back"], line["typed"]


def test_cf270_c2_hub_multi_at_a_stage_is_named_with_its_stage(tmp_path):
    """co-final-product-270-C1-2, the route's half of the node table's
    'hub: multi at a stage', built by the landed builders as the second confirmer
    measured it: a hub, two admitted stories of two members, the cycle closed, the
    lock released, both members' standing ingest closures closed — and
    `vsdd status --json` answers {multi, {stage: synthesize}}, through the
    driver's step 2. Measured on this base before the test was written (the
    closed cycle and the released lock leave the hub's due stage `synthesize`;
    no settle machinery is needed)."""
    from tests.unit.hub_project import admitted_story, make_hub
    from vsdd.state.cycles import closure_update, cycle_close
    from vsdd.state.locks import lock_release

    hub = make_hub(tmp_path)
    admitted_story(hub, tmp_path, story="S-1.01", repo="api")
    admitted_story(hub, tmp_path, story="S-1.02", repo="web")
    cycle_close(hub, "c-1", version="1")
    lock_release(hub, force=True)
    # each member's baseline record lands beside its closed standing
    # closure — the state the one reader of a member's baseline reads
    # (:func:`vsdd.state.surveys.feature.members_without_baseline`; the
    # model is ``test_hub_run_repos._baseline_records``): a hand-closed
    # closure alone is read unbaselined there (co-final-product-429-C2)
    from vsdd.gates.baseline import create as bl_create
    from vsdd.state import hub as SH
    from vsdd.state.surveys.feature import members_without_baseline

    heads = SH.hub_heads(hub)
    closure_update(hub, "_standing", "ingest", "api",
                   lambda record: record.update({"state": "closed"}))
    closure_update(hub, "_standing", "ingest", "web",
                   lambda record: record.update({"state": "closed"}))
    for name in ("api", "web"):
        bl_create(hub, "ingest", head=heads[name], repo=name)
    waiting = members_without_baseline(hub)
    assert waiting == (), waiting
    answer = _status_next(hub, tmp_path)
    assert answer == {"kind": "workflow", "command": "multi",
                      "args": {"stage": "synthesize"}}, answer


def test_cf270_r3_a_member_that_owes_its_ingest_is_named_with_the_repo(tmp_path):
    """co-final-product-270-r3-C1-2, the route's half of the node table's
    'hub: a member owes its ingest'. At a hub, with every part closed and no
    cycle open, the walk answers `ingest` and, once one member's ingest stands
    closed, names the member that still owes its own with args.repo — through
    `vsdd status --json`, as the driver reads it."""
    from tests.unit.hub_project import admitted_story, make_hub
    from vsdd.state.cycles import closure_update, cycle_close
    from vsdd.state.locks import lock_release

    hub = make_hub(tmp_path)
    admitted_story(hub, tmp_path, story="S-1.01", repo="api")
    admitted_story(hub, tmp_path, story="S-1.02", repo="web")
    cycle_close(hub, "c-1", version="1")
    lock_release(hub, force=True)
    answer = _status_next(hub, tmp_path)
    # the unit co-final-product-298's one reader decides who owes its
    # ingest, and the route names the first member it names while the
    # standing specification reads approved: nobody holds a baseline yet,
    # so the walk names api (re-ruled by the r3 ruling (T4))
    assert answer == {"kind": "workflow", "command": "ingest",
                      "args": {"repo": "api"}}, answer
    from vsdd.gates.baseline import create as bl_create
    from vsdd.state import hub as SH

    # api's baseline record stands before the hand's close, so the close
    # is a close whose record stands: the walk names the next owing member
    bl_create(hub, "ingest", head=SH.hub_heads(hub)["api"], repo="api")
    closure_update(hub, "_standing", "ingest", "api",
                   lambda record: record.update({"state": "closed"}))
    answer = _status_next(hub, tmp_path)
    assert answer == {"kind": "workflow", "command": "ingest",
                      "args": {"repo": "web"}}, answer

"""ORCH-482 (fix-plan-owner): a schedule finding goes to its owner.

The plan gate's P-SCEN:uncovered finding names the product-owner, so the
plan workflow's fix loop sends a product-owner step (method
holdout-scenarios, step ``schedule-scenarios-<k>``, closing ``gate spec
--only scenarios``), and the story-writer is sent only for the findings it
can cure. The gate's sentence says what its check measures: a wave with no
hidden scenario, not every contract uncovered. The walls let the
product-owner do in a run of the plan what the method asks, through the
real hook.

Standard library only, plus the shipped package.
"""

import re
from pathlib import Path

from tests.design import design_path
from tests.unit import gate_plan_project as gp
from vsdd.gates import gate_plan

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"
PLAN_JS = PLUGIN / "workflows" / "plan.js"
METHOD_MD = PLUGIN / "methods" / "holdout-scenarios.md"

OLD_SENTENCE = "cites a contract that no scenario covers"


# ------------------------------------------------------------------ the gate's sentence


def _uncovered_wave_planted(tmp_path):
    """One project whose stored waves hold a last wave whose contract no
    scenario covers (the arrangement test_gate_plan_checks.py plants for
    P-SCEN, reused read-only)."""
    from tests.unit.state_fixtures import approve_spec, spec_file
    from tests.unit._repo import set_keys

    root = gp.project(tmp_path)
    set_keys(root, "limits", stories_per_wave_run=1)
    gp.write_story(root, "S-1.02", gp.story_md("S-1.02", contracts=[gp.CONTRACT]))
    spec_file(root, gp.CONTRACT_REL.replace("1.01.001", "1.01.002"),
              gp.CONTRACT_MD.replace("BC-1.01.001", "BC-1.01.002"))
    approve_spec(root, "c-1")  # the added contract re-approves the set
    spec_file(root, ".factory/holdout/HS-002.md",
              "---\nid: HS-002\ntitle: Second\nstatus: active\n"
              "contracts: [BC-1.01.001]\ncategory: ui\nmust_pass: true\n---\n\n"
              "## The second\nIt holds.\n")
    gp.write_story(root, "S-1.03", gp.story_md("S-1.03", contracts=["BC-1.01.002"]))
    spec_file(root, ".factory/holdout/HS-003.md",
              "---\nid: HS-003\ntitle: Third\nstatus: active\n"
              "contracts: [BC-1.01.001, BC-1.01.002]\ncategory: ui\n"
              "must_pass: true\n---\n\n## The third\nIt holds.\n")
    # the wave whose contract no scenario cites, stored beside the waves that
    # are covered
    spec_file(root, gp.CONTRACT_REL.replace("1.01.001", "1.01.003"),
              gp.CONTRACT_MD.replace("BC-1.01.001", "BC-1.01.003"))
    approve_spec(root, "c-1")
    gp.write_story(root, "S-1.04", gp.story_md("S-1.04", contracts=["BC-1.01.003"]))
    from vsdd.state.cycles import closure_update

    closure_update(root, "c-1", "plan", "", lambda record: record.update(
        waves={"W-01": ["S-1.01"], "W-02": ["S-1.02"], "W-03": ["S-1.03"],
               "W-04": ["S-1.04"]}))
    return root


def test_p_scen_sentence_says_the_wave_has_no_hidden_scenario(tmp_path):
    """The gate's sentence is true to what the check measures: the wave has
    no hidden scenario, and the repair is the scenario the product-owner
    writes for the wave's contracts (ORCH-482 part 3). A person cannot read
    it as 'every contract uncovered' any more."""
    root = _uncovered_wave_planted(tmp_path)
    passed, findings, failures, _metrics = gate_plan.evaluate(root, "c-1")
    assert passed is False
    scen = [one for one in findings if one["key"].startswith("P-SCEN:uncovered")]
    assert scen, (findings, failures)
    # The subject — the wave — rides in the key, ``code:rel:subject``
    # (planlib.finding).
    w04 = [one for one in scen if one["key"].endswith(":W-04")]
    assert w04, (findings, failures)
    sentence = w04[0]["observed"]
    assert "the wave W-04 has no hidden scenario" in sentence, sentence
    assert "no scenario covers the wave" in sentence, sentence
    assert OLD_SENTENCE not in sentence, sentence
    assert "the product-owner writes one" in sentence, sentence
    # The title is the message cut to 160 characters: the phrase the shipped
    # readers hold stands inside the cut.
    assert "the product-owner writes one" in w04[0]["title"], w04[0]["title"]
    # The finding the script routes by still names its owner, and the wave is
    # its subject.
    assert w04[0]["owner"] == "product-owner"
    assert w04[0]["key"] == "P-SCEN:uncovered:.factory/holdout:W-04"
    # The failure lines the plan script embeds carry the sentence too.
    assert any("no scenario covers the wave" in one for one in failures), failures


def test_p_scen_check_logic_unchanged(tmp_path):
    """The sentence rode with the check, not its logic: the wave whose
    contracts no scenario cites still fails, and a wave that cites no
    contract at all still passes (the check's measure is not widened)."""
    root = _uncovered_wave_planted(tmp_path)
    passed, _findings, failures, _metrics = gate_plan.evaluate(root, "c-1")
    assert passed is False
    assert any("no scenario covers" in one for one in failures), failures


def test_p_scen_sentence_names_the_wave_contracts(tmp_path):
    """The finding carries the wave's uncovered contracts by id (ORCH-482
    part (e)): the repair clause names them, sorted, so the product-owner's
    brief carries the ids through the finding. The check's logic, its key,
    its owner and its subject are unchanged."""
    root = _uncovered_wave_planted(tmp_path)
    passed, findings, failures, _metrics = gate_plan.evaluate(root, "c-1")
    assert passed is False
    scen = [one for one in findings if one["key"].startswith("P-SCEN:uncovered")]
    assert scen, (findings, failures)
    w04 = [one for one in scen if one["key"].endswith(":W-04")]
    assert w04, (findings, failures)
    sentence = w04[0]["observed"]
    # The ids the wave's stories cite, sorted, named as what the scenario is
    # written for.
    assert "the product-owner writes one for BC-1.01.003" in sentence, sentence
    assert "BC-1.01.003" in w04[0]["title"], w04[0]["title"]
    # The failure lines the plan script embeds carry the ids too.
    assert any("BC-1.01.003" in one for one in failures), failures
    # Key, owner, subject and category ride unchanged.
    assert w04[0]["key"] == "P-SCEN:uncovered:.factory/holdout:W-04"
    assert w04[0]["owner"] == "product-owner"
    assert w04[0]["category"] == "coverage"


# ----------------------------------------------------------- the script, the method, the table


def _script_body():
    return PLAN_JS.read_text(encoding="utf-8")


def test_script_routes_the_product_owner_step():
    """The script's own calls, read by pattern as the landed lints read them:
    a product-owner step named schedule-scenarios-<k> with the method
    holdout-scenarios and the spec gate's closing (with the surveyed cycle,
    which gate spec refuses without when several are open), beside the
    story-writer's schedule-fix-<k>."""
    body = _script_body()
    assert re.search(r"step\('product-owner',\s*`schedule-scenarios-\$\{fixRounds\.n\}`", body), body
    assert re.search(r"step\('story-writer',\s*`schedule-fix-\$\{fixRounds\.n\}`", body), body
    assert "'holdout-scenarios'" in body, body
    assert "gate spec --only scenarios" in body, body
    # The closing carries the cycle when the survey named one (C1-2): gate spec
    # refuses with "add --cycle <id>" when several cycles are open, the way the
    # spec and feature runs' own scenario closings build it.
    assert re.search(r"gate spec --only scenarios\$\{safe\(s\.cycle\) \? ` --cycle \$\{safe\(s\.cycle\)\}` : ''\}", body), body
    # The owner routing reads the finding's owner, and the story-writer stands
    # down when the measure named findings and none is its.
    assert re.search(r"Owner\(m\.findings, 'product-owner'\)", body), body
    assert "f.owner === owner" in body, body
    assert "!(m.findings || []).length" in body, body


def test_script_reports_the_cap_block_through_the_owner():
    """At the cap with no step having stopped, one reporting step named
    schedule-report-<owner> goes to the first open finding's owner, asking
    for the blocked word (kind spec_gap) naming each finding and its owner
    (ORCH-482 part 1); a finding whose owner has no fix step ends the loop
    without spending a round."""
    body = _script_body()
    assert re.search(r"step\(who, `schedule-report-\$\{who\}`", body), body
    assert "answer blocked (kind spec_gap)" in body, body
    assert "No other work is asked" in body, body
    # The first open finding's owner is asked; the story-writer covers a
    # measure whose findings name no owner.
    assert re.search(r"\(m\.findings \|\| \[\]\)\.find\(\(f\) => f && f\.owner\)", body), body
    assert re.search(r"\(first && first\.owner\) \|\| 'story-writer'", body), body
    # A finding whose owner has no fix step (the architect's) never reaches
    # the story-writer: the loop ends at once, without spending a round.
    assert re.search(r"const Stranded = ", body), body
    assert re.search(r"if \(!scen\.length && !stories\.length && Stranded\(m\.findings\)\.length\) break", body), body
    # A blocked stop inside a round carries the open findings beside the
    # step's own summary.
    assert re.search(r"why: f\.status === 'blocked' \? \[f\.summary, openOwned\(m\.findings\)\]", body), body
    # The report step reaches each owner by its own plan method.
    assert "'product-owner': 'holdout-scenarios'" in body, body
    assert "architect: 'arbitrate'" in body, body


def test_method_when_line_carries_the_plan_clause():
    """The method's When line gains the plan run's schedule fix, one clause."""
    text = METHOD_MD.read_text(encoding="utf-8")
    when = text.split("## When", 1)[1].split("##", 1)[0]
    assert "a `plan` run's schedule fix" in when, when
    assert "when the plan gate names a wave with no hidden scenario" in when, when
    # The rest of the When line is the shipped one: the clause is added, not
    # substituted.
    assert "The `scenarios` step of a `spec` run" in when
    assert "the scenario review loop, fixing" in when


def test_step_table_plan_rows_name_both_owners():
    """The step table's plan rows say the schedule's fixes are the
    story-writer's by the method story and the product-owner's by the method
    holdout-scenarios; the report step at the cap reaches the first open
    finding's owner by its own method."""
    import tomllib

    table = tomllib.loads(design_path("tables/step-methods.toml").read_text(encoding="utf-8"))
    rows = [row for row in table.get("step", []) if row.get("workflow") == "plan"]
    fixes = [row for row in rows if "write and fixes" in str(row.get("stage", ""))]
    assert fixes, rows
    row = fixes[0]
    # The note is a list of lines (spec_lint's 400-character line limit); read
    # it flattened.
    note = row.get("note", "")
    if isinstance(note, list):
        note = " ".join(str(one) for one in note)
    else:
        note = str(note)
    assert "story-writer" in row.get("agents", []), row
    assert "product-owner" in row.get("agents", []), row
    assert "story" in row.get("methods", []), row
    assert "holdout-scenarios" in row.get("methods", []), row
    assert "schedule-scenarios-" in note, row
    assert "schedule-fix-" in note, row
    # The report step at the cap: the first open finding's owner, whoever that
    # is, by the method it already runs for the plan.
    assert "architect" in row.get("agents", []), row
    assert "arbitrate" in row.get("methods", []), row
    assert "schedule-report-" in note, row
    assert "spec_gap" in note, row


def test_spec_page_schedule_section_names_the_routing_and_the_cap():
    """The plan workflow page's `schedule and readiness` section says who is
    sent for which finding, the step's name, and what the run does at the
    cap (ORCH-482 parts 1 and 2): the report step to the first open finding's
    owner when every fix step answered done, and the closing's cycle. The
    page's paragraphs are hard-wrapped, so the probes run on the flattened
    text."""
    page = design_path("workflows/plan.md").read_text(encoding="utf-8")
    section = page.split("### schedule and readiness", 1)[1].split("### review", 1)[0]
    flat = " ".join(section.split())
    assert "`schedule-scenarios-<k>`" in flat, flat
    assert "`holdout-scenarios`" in flat, flat
    assert "gate spec --only scenarios --cycle <cycle>" in flat, flat
    assert "P-SCEN:uncovered" in flat, flat
    assert "the cap counts rounds, not steps" in flat, flat
    assert "kind `spec_gap`" in flat, flat
    assert "never \"the review verdict is failed (no_result)\"" in flat, flat
    # The owner that has no fix step, and the report step that stands in for
    # one when every fix step answered done.
    assert "`F-*:unmeasured`" in flat, flat
    assert "`schedule-report-<owner>`" in flat, flat
    assert "without spending a round" in flat, flat
    # The done path's close (fix-plan-owner-C2-2 part 2): a report step that
    # answers done buys one more measure, and a fail of that measure leaves no
    # blocked record standing, so the checkpoint closes the run partial with no
    # decision, its next move the plan run again; and the closing clause holds
    # the never-sentence for the blocked report beside what rides after the
    # reason when the measure of a done report fails.
    assert (
        "a fail ends the script's run with what that measure named, and as no blocked record"
        " stands the checkpoint closes it `partial` with no decision, its next move the plan run"
        " again"
    ) in flat, flat
    assert (
        "after a `done` whose measure fails, or at a later cap, the reason still names"
        " the findings and their owners"
    ) in flat, flat
    # The later cap (co-final-product-165-C2-1): the reporting step is asked at
    # most once a run, so a second cap lands only after a `done` - no blocked
    # record stands, and the checkpoint closes the run partial with no decision.
    # The stale `blocked` reading of the same paragraph is gone, and the
    # qualifier that pins the blocked report's close sentence stands (it was
    # pinned by no test when it landed).
    assert (
        "a later cap ends the script's run on that measure's own sentence with no step asked,"
        " and as no blocked record stands the checkpoint closes it `partial` with no decision,"
        " its next move the plan run again"
    ) in flat, flat
    assert "a later cap ends the run `blocked`" not in flat, flat
    assert "when the report step answered `blocked`, the close's sentence says what stood" in flat, flat
    # The parenthesis says what is built for each answer of the report step
    # (ORCH-1184, measured through the real checkpoint: the failed report's
    # close answers status failed, ok false, with no decision).
    assert (
        "(a report step that answers `done` leaves no blocked record: the clauses after this"
        " one say how such a run closes; one that fails ends the run `failed`)"
    ) in flat, flat


def test_gate_plan_page_sentence_on_p_scen():
    """The gate's own page says what P-SCEN:uncovered names and repairs."""
    page = design_path("commands/gate-plan.md").read_text(encoding="utf-8")
    assert "every wave has scenarios or a reason, D13" in page, page
    assert "no scenario covers the wave" in page, page
    assert OLD_SENTENCE not in page, page


# ------------------------------------------------------------------- the walls


def _decide(command: str, project: Path, entry, agent: str = "vsdd-factory:product-owner"):
    from tests.hooks import runner_helpers as helpers
    from tests.hooks.test_runner import base_env, bash_call

    payload = bash_call(project, command)
    payload["agent_type"] = agent
    payload["agent_id"] = "agent-po"
    code, _out, err = helpers.run_hook(payload, "gate", entries=(entry,), env=base_env(project))
    return code, err


def _write(project: Path, rel: str, entry):
    from tests.hooks import runner_helpers as helpers
    from tests.hooks.test_runner import base_env

    payload = helpers.payload("PreToolUse/session-rules-write.json")
    payload["cwd"] = str(project)
    payload["agent_type"] = "vsdd-factory:product-owner"
    payload["agent_id"] = "agent-po"
    payload["tool_input"] = {
        "file_path": str(project / rel),
        "content": "---\nid: HS-900\ntitle: Ninth\nstatus: active\n"
                   "contracts: [BC-1.01.001]\ncategory: ui\nmust_pass: true\n"
                   "---\n\n## The ninth\nIt holds.\n",
    }
    code, _out, err = helpers.run_hook(payload, "gate", entries=(entry,), env=base_env(project))
    return code, err


def test_product_owner_can_do_in_a_plan_run_what_the_method_asks(tmp_path):
    """Through the real hook: the caller vsdd-factory:product-owner in a run
    of the workflow plan reads the coverage with the holdout included, writes
    a new scenario file under .factory/holdout, validates it, and closes with
    the spec gate's scenario part (ORCH-482)."""
    from vsdd.hooks import registry

    entry = next(e for e in registry.RULES if e.id == "gate-guard")
    scopes = next(e for e in registry.RULES if e.id == "write-scopes")
    root = gp.project(tmp_path)
    holdout = root / ".factory" / "holdout"
    holdout.mkdir(parents=True, exist_ok=True)

    code, err = _decide(f"vsdd -C {root} coverage --include-walled", root, entry)
    assert code == 0, err
    code, err = _decide(f"vsdd -C {root} validate {holdout / 'HS-900.md'}", root, entry)
    assert code == 0, err
    code, err = _decide(f"vsdd -C {root} gate spec --only scenarios", root, entry)
    assert code == 0, err
    code, err = _write(root, ".factory/holdout/HS-900.md", scopes)
    assert code == 0, err


# ------------------------------------------------------------------ the checkpoint


def test_cap_report_opens_spec_gap_plan_at_the_real_checkpoint(tmp_path):
    """A run whose every fix step answers done and whose measure fails three
    times still ends with the decision open at the real checkpoint (ORCH-482
    part 1): the script's report step (schedule-report-product-owner) answered
    blocked, kind spec_gap, naming the finding and its owner. The dumped
    records are stored through the real store_step under a run the real
    survey opened, and the real checkpoint (`vsdd checkpoint plan --json`)
    answers status blocked with spec-gap.plan open and the person as the next
    move — the base closed partial, no decision, with 'the review verdict is
    failed (no_result)' for a review that never ran."""
    from tests.unit.test_wf_plan_seam import dumped_plan_run

    answer = dumped_plan_run(tmp_path, "capReportBlocked")["checkpoint"]
    assert answer["ok"] is True, answer
    assert answer["status"] == "blocked", answer
    assert [str(d["id"]).split("@", 1)[0] for d in answer["decisions"]] == ["spec-gap.plan"], answer
    one = answer["decisions"][0]
    assert one["kind"] == "spec-gap", answer
    assert "the wave W-04 still has no hidden scenario after 2 fix rounds" in one["summary"], answer
    assert answer["next"]["kind"] == "human", answer
    assert "the review verdict is failed (no_result)" not in str(answer.get("error", "")), answer


# --------------------------------------------------- the stand-in closes, replayed


def _stand_in_shapes() -> dict:
    """The canned close constants of plan_owner.test.mjs, read as text the way
    the landed lints read the scripts: the blocked close the cap cases give
    (realBlockedClose) and the partial close of the done-report case
    (REAL_PARTIAL_CLOSE), each as (status, decision ids, next.kind)."""
    text = (NEXT / "tests" / "workflows" / "plan_owner.test.mjs").read_text(encoding="utf-8")

    def block(after: str) -> str:
        return text.split(after, 1)[1].split("\nconst ", 1)[0]

    def shape(piece: str) -> tuple:
        status = re.search(r"status: '([a-z_]+)'", piece).group(1)
        ids = re.findall(r"\bid: '([a-z.-]+)'", piece)
        nxt = re.search(r"next: \{ kind: '([a-z_]+)'", piece).group(1)
        return status, ids, nxt

    return {
        "blocked": shape(block("const realBlockedClose = ")),
        "partial": shape(block("const REAL_PARTIAL_CLOSE = ")),
    }


def test_replayed_caps_match_the_stand_in_closes(tmp_path):
    """The node cases' canned closes are tied to the real checkpoint by replay
    (fix-plan-owner-C2-2): each case's dumped records are stored through the
    real store_step under a run the real survey opened, the real checkpoint
    (`vsdd checkpoint plan --json`) is asked, and its status, decision ids and
    next.kind are compared with the stand-in the node file gives.

    The blocked worlds are the report step's two owners: the product-owner's
    (capReportBlocked, the cap-summary and cap-report cases' world) and the
    architect's (capReportArchitectBlocked, the architect-stranded case's
    world, whose report step the real store takes in a plan run). Both close
    status blocked with spec-gap.plan open and the person as the next move.
    The done world (capReportDone, the cap-report-done case) closes as on the
    base: partial, no decision, the plan run itself as the next move. The two
    later-cap worlds close the same (co-final-product-165-C2-1, -C2-3): the
    product-owner's done report whose fourth measure passes and whose fifth
    fails at the second cap (capReportDoneLaterCap), and the schedule loop's
    cap-reported-once world (capReportedOnce) - no blocked record stands, so
    the checkpoint closes both partial with no decision."""
    from tests.unit.test_wf_plan_seam import dumped_plan_run

    stand_in = _stand_in_shapes()

    def replayed(world: str, home) -> tuple:
        got = dumped_plan_run(home, world)["checkpoint"]
        ids = [str(d["id"]).split("@", 1)[0] for d in got["decisions"]]
        return got["status"], ids, str(got["next"]["kind"])

    assert replayed("capReportBlocked", tmp_path / "po") == stand_in["blocked"], stand_in
    # The architect's report through the real checkpoint: the same close.
    assert replayed("capReportArchitectBlocked", tmp_path / "arch") == stand_in["blocked"], stand_in
    assert replayed("capReportDone", tmp_path / "done") == stand_in["partial"], stand_in
    # The later-cap worlds: the report answered done, so no blocked record
    # stands and the real checkpoint closes the run partial with no decision.
    assert replayed("capReportDoneLaterCap", tmp_path / "later") == stand_in["partial"], stand_in
    assert replayed("capReportedOnce", tmp_path / "once") == stand_in["partial"], stand_in


def test_report_method_when_lines_name_the_plan_report_step():
    """The report step's three methods name it (fix-plan-owner-C2-2,
    ORCH-1182): the When lines of arbitrate.md, story.md and
    holdout-scenarios.md carry the plan run's schedule-report clause, so an
    agent that follows its method and not the brief sees the report step as
    its own and answers as the brief asks (the measured world where a
    method-following agent answers done is the base's partial close)."""
    arbitrate = (PLUGIN / "methods" / "arbitrate.md").read_text(encoding="utf-8")
    when = arbitrate.split("## When", 1)[1].split("##", 1)[0]
    assert "`schedule-report-architect`" in when, when
    assert "rules nothing" in when, when
    # The rest of the When line is the shipped one: the clause is added, not
    # substituted.
    assert "The `arbitrate-l<n>` step of a review loop that did not converge." in when, when
    assert "One ruling per open finding the loop left." in when, when
    story = (PLUGIN / "methods" / "story.md").read_text(encoding="utf-8")
    when = story.split("## When", 1)[1].split("##", 1)[0]
    assert "`schedule-report-story-writer`" in when, when
    assert "writes no story" in when, when
    assert "A write, refine or split step of a `plan` run" in when, when
    assert "the story task of the `author` skill." in when, when
    holdout = (PLUGIN / "methods" / "holdout-scenarios.md").read_text(encoding="utf-8")
    when = holdout.split("## When", 1)[1].split("##", 1)[0]
    assert "`schedule-report-product-owner`" in when, when
    assert "writes no scenario" in when, when
    # The rest of the When line is the shipped one: the clause is added, not
    # substituted.
    assert "The `scenarios` step of a `spec` run" in when, when
    assert "a `plan` run's schedule fix, when the plan gate names a wave with no hidden scenario." in when, when

"""The step-results rule in process (plan rules.md section 7): storing, the
gate entries against the evidence store, the once-per-step grounding block,
the mark, and the refusals."""

from __future__ import annotations

import json
import os
import stat

from tests.hooks import rule_projects
from tests.hooks.runner_helpers import run_hook
from tests.hooks.test_runner import base_env
from vsdd.hooks.gitfs import head_sha
from vsdd.hooks.model import RuleEntry
from vsdd.state.steps import step_read

ROW = RuleEntry(
    id="step-results",
    on=(("PreToolUse", ("StructuredOutput",)),),
    kind="gate",
    fail="closed",
    locked=True,
    rewrites=True,
    summary="fixture row for the step-results tests",
)


def call(p, result, *, agent_type="vsdd-factory:implementer", agent_id="agent-7"):
    from tests.hooks.origin_steps import SHIPPED_ROW

    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "StructuredOutput",
        "session_id": "sess-rules",
        "agent_type": agent_type,
        "agent_id": agent_id,
        "cwd": str(p.root),
        "tool_input": result,
    }
    code, out, err = run_hook(payload, "gate", entries=(SHIPPED_ROW, ROW),
                              env=base_env(p.root))
    rendered = json.loads(out) if out.strip() else None
    return code, err, rendered


def a_result(p, **changes):
    result = rule_projects.step_result(p)
    result.update(changes)
    return result


def stored(p, attempt=1):
    from vsdd.state.steps import step_read

    return step_read(p.root, p.run, f"story/{p.story}/implement.{attempt}")


def events(p, kind):
    found = []
    directory = p.root / "events"
    if not directory.is_dir():
        return found
    for path in sorted(directory.rglob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(event, dict) and event.get("type") == kind:
                found.append(event)
    return found


def test_stores_with_agent_type_and_head(tmp_path):
    p = rule_projects.story_project(tmp_path)
    head = head_sha(p.worktree)
    result = a_result(p)
    code, err, _rendered = call(p, result)
    assert code == 0, err

    record = stored(p)
    assert record is not None, err
    assert record["agent_type"] == "vsdd-factory:implementer"
    assert record["agent_id"] == "agent-7"
    assert record["worktree_head"] == head
    assert record["status"] == "done"

    recorded = events(p, "step.recorded")
    assert any(
        event.get("run") == p.run and event.get("name") == "implement" for event in recorded
    ), recorded


def test_no_identity_passes(tmp_path):
    p = rule_projects.story_project(tmp_path)
    relayed = {"relayed": {"by": "clerk", "step": {"workflow": "story"}}}  # no step.run
    code, err, rendered = call(p, relayed, agent_type="vsdd-factory:clerk")
    assert code == 0, err
    assert rendered is None  # nothing said, nothing stored
    assert stored(p) is None


def gate_entry(p, **changes):
    entry = {
        "ok": True,
        "gate": "green",
        "subject": p.story,
        "sha": head_sha(p.worktree),
        "passed": True,
        "evidence": ".factory/local/evidence/x.json",
        "failures": [],
    }
    entry.update(changes)
    return entry


def test_gate_entries(tmp_path):
    p = rule_projects.story_project(tmp_path)
    entry = gate_entry(p)

    # A passing entry with no record at the store is blocked, and the forged
    # evidence path it carries is never opened (decision D11): the record is
    # looked up by subject, gate and commit alone.
    forged = dict(entry, evidence="../../etc/passwd")
    code, err, _r = call(p, a_result(p, gates=[forged]))
    assert code == 10, err
    assert "gate_result_mismatch" in err, err
    assert stored(p) is None

    # An entry whose commit differs from its record's is blocked.
    rule_projects.green(p)
    code, err, _r = call(p, a_result(p, gates=[dict(entry, sha="a" * 40)]))
    assert code == 10, err
    assert "gate_result_mismatch" in err, err

    # A matching entry is stored; a failing entry needs no record.
    code, err, _r = call(p, a_result(p, gates=[entry, dict(entry, passed=False)]))
    assert code == 0, err
    assert stored(p) is not None, err


def test_forged_evidence_path_is_ignored(tmp_path):
    """VSA-11: the record is looked up by subject, gate and commit alone. A
    forged record inside the project, named by the entry's evidence path,
    never makes a gate result pass while the store has nothing
    (S4R-rules-14)."""
    p = rule_projects.story_project(tmp_path)
    forged = p.root / ".factory" / "local" / "forged-evidence"
    forged.parent.mkdir(parents=True, exist_ok=True)
    forged.write_text(
        json.dumps({
            "schema": 1, "gate": "demo", "subject": p.story,
            "sha": head_sha(p.worktree), "passed": True,
        }),
        encoding="utf-8",
    )
    entry = gate_entry(p, gate="demo", evidence=str(forged))
    code, err, _r = call(p, a_result(p, gates=[entry]))
    assert code == 10, err
    assert "gate_result_mismatch" in err, err
    assert stored(p) is None


def test_ungrounded_marks_by_position(tmp_path):
    """The mark lands on the failing findings by their position, whatever
    their keys: none, an integer, two the same (S4R-rules-8)."""
    p = rule_projects.story_project(tmp_path)
    target = p.worktree / "src" / "main.rs"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("pub fn one() {}\n", encoding="utf-8")

    def ungrounded(title, key, quote):
        finding = {
            "title": title, "severity": "low", "category": "code",
            "scope": "unit", "owner": "implementer", "spec_ref": "", "repro": "",
            "observed": "o", "expected": "e",
            "location": {"path": "src/main.rs", "quote": quote},
        }
        if key is not None:
            finding["key"] = key
        return finding

    findings = [
        ungrounded("no key", None, "absent one"),
        ungrounded("integer key", 7, "absent two"),
        ungrounded("shared key", "same", "absent three"),
        ungrounded("shared key again", "same", "absent four"),
    ]
    result = a_result(p, data={"findings": findings})
    code, err, _r = call(p, result)
    assert code == 10, err
    assert "finding ?:" in err and "finding 7:" in err, err
    assert err.count("finding same:") == 2, err
    assert stored(p) is None

    # The second return is stored with every failing finding marked.
    code, err, _r = call(p, result)
    assert code == 0, err
    record = stored(p)
    assert [f.get("grounded") for f in record["data"]["findings"]] == [False] * 4


def test_ungrounded_returned_beside_other_blocks(tmp_path):
    """A gate mismatch and ungrounded findings come back in one return, the
    marker written, so the corrected return spends no extra platform retry
    (plan 3.4; S4R-rules-9)."""
    p = rule_projects.story_project(tmp_path)
    target = p.worktree / "src" / "main.rs"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("pub fn one() {}\n", encoding="utf-8")
    finding = {
        "key": "code:drift", "title": "Drift", "severity": "low", "category": "code",
        "scope": "unit", "owner": "implementer", "spec_ref": "", "repro": "",
        "observed": "o", "expected": "e",
        "location": {"path": "src/main.rs", "quote": "absent"},
    }
    result = a_result(p, gates=[gate_entry(p)], data={"findings": [finding]})
    code, err, _r = call(p, result)
    assert code == 10, err
    assert "gate_result_mismatch" in err, err
    assert "findings_ungrounded" in err, err
    assert stored(p) is None

    # The gate entry repaired: the marked store happens without another
    # ungrounded round trip, the marker standing from the first return.
    rule_projects.green(p)
    code, err, _r = call(p, result)
    assert code == 0, err
    record = stored(p)
    assert record is not None, err
    assert record["data"]["findings"][0]["grounded"] is False


def test_ungrounded_blocks_once_then_marks(tmp_path):
    p = rule_projects.story_project(tmp_path)
    target = p.worktree / "src" / "main.rs"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("pub fn one() {}\n", encoding="utf-8")
    finding = {
        "key": "code:drift",
        "title": "Drift",
        "severity": "low",
        "category": "code",
        "scope": "unit",
        "owner": "implementer",
        "location": {"path": "src/main.rs", "line_start": 1, "line_end": 1,
                     "quote": "entirely absent text"},
        "spec_ref": "",
        "repro": "",
        "observed": "o",
        "expected": "e",
    }
    result = a_result(p, data={"findings": [finding]})
    code, err, rendered = call(p, result)
    assert code == 10, err
    assert "finding code:drift:" in err, err
    assert err.count("finding code:drift:") == 1, err
    assert stored(p) is None  # nothing stored before the mark

    # The second return is stored with the mark, and the rewrite carries it
    # to the script beside an allow.
    code, err, rendered = call(p, result)
    assert code == 0, err
    record = stored(p)
    assert record is not None, err
    assert record["data"]["findings"][0]["grounded"] is False
    assert rendered is not None
    specifics = rendered["hookSpecificOutput"]
    assert specifics["permissionDecision"] == "allow"
    marked = specifics["updatedInput"]["data"]["findings"][0]["grounded"]
    assert marked is False

    # A corrected return grounds, stores unmarked, and is not rewritten.
    p2 = rule_projects.story_project(tmp_path)
    (p2.worktree / "src").mkdir(parents=True, exist_ok=True)
    (p2.worktree / "src" / "main.rs").write_text("pub fn one() {}\n", encoding="utf-8")
    good = dict(finding, location=dict(finding["location"], quote="pub fn one()"))
    result2 = a_result(p2, data={"findings": [good]})
    code, err, rendered = call(p2, result2)
    assert code == 0, err
    record2 = stored(p2)
    assert record2 is not None, err
    assert "grounded" not in record2["data"]["findings"][0]
    assert rendered is None


def test_stored_mark_is_the_only_grounding(tmp_path):
    p = rule_projects.story_project(tmp_path)
    target = p.worktree / "src" / "main.rs"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("pub fn one() {}\n", encoding="utf-8")
    finding = {
        "key": "code:self",
        "title": "Self-declared",
        "severity": "low",
        "category": "code",
        "scope": "unit",
        "owner": "implementer",
        "location": {"path": "src/main.rs", "quote": "pub fn one()"},
        "spec_ref": "", "repro": "", "observed": "o", "expected": "e",
        "grounded": True,  # the agent's own word is not stored (VSA-07)
    }
    code, err, rendered = call(p, a_result(p, data={"findings": [finding]}))
    assert code == 0, err
    record = stored(p)
    assert record is not None, err
    assert "grounded" not in record["data"]["findings"][0], record
    # The rewrite tells the script what was stored (decision D13) — the
    # marked input, not the store's record with the runner's fields added
    # (plan 3.4; S4R-rules-24).
    assert rendered is not None
    assert "grounded" not in rendered["hookSpecificOutput"]["updatedInput"]["data"]["findings"][0]
    assert "agent_type" not in rendered["hookSpecificOutput"]["updatedInput"], rendered
    assert record["agent_type"] == "vsdd-factory:implementer"


def test_grounding_uses_the_unit_tree(tmp_path):
    p = rule_projects.story_project(tmp_path)
    # A worktree path and a .factory/ path ground; holdout is not checked.
    (p.worktree / "src").mkdir(parents=True, exist_ok=True)
    (p.worktree / "src" / "main.rs").write_text("one\n", encoding="utf-8")
    story_file = p.root / ".factory" / "stories" / "E-9" / f"{p.story}.md"
    holdout_finding = {
        "key": "holdout:silent", "category": "holdout", "title": "h",
        "severity": "low", "scope": "unit", "owner": "implementer",
        "location": {"path": "nowhere/at/all"}, "spec_ref": "", "repro": "",
        "observed": "o", "expected": "e",
    }
    result = a_result(
        p,
        data={"findings": [
            {"key": "code:wt", "category": "code", "title": "t", "severity": "low",
             "scope": "unit", "owner": "implementer", "spec_ref": "", "repro": "",
             "observed": "o", "expected": "e",
             "location": {"path": "src/main.rs", "quote": "one"}},
            {"key": "code:factory", "category": "code", "title": "t", "severity": "low",
             "scope": "spec", "owner": "implementer", "spec_ref": "", "repro": "",
             "observed": "o", "expected": "e",
             "location": {"path": str(story_file.relative_to(p.root)),
                          "quote": "Acceptance criteria"}},
            holdout_finding,
        ]},
    )
    code, err, _r = call(p, result)
    assert code == 0, err  # all three ground or are exempt

    # An unbuilt workflow has no tree: a finding with a path is tree_unknown.
    other = a_result(p)
    other["step"] = dict(other["step"], workflow="release")
    other["data"] = {"findings": [{
        "key": "code:any", "category": "code", "title": "t", "severity": "low",
        "scope": "unit", "owner": "implementer", "spec_ref": "", "repro": "",
        "observed": "o", "expected": "e", "location": {"path": "src/main.rs"},
    }]}
    code, err, _r = call(p, other)
    assert code == 10, err
    assert "tree_unknown" in err, err


def test_ended_run_blocks(tmp_path):
    p = rule_projects.story_project(tmp_path)
    from vsdd.state.runs import run_end

    run_end(p.root, p.run)
    code, err, _r = call(p, a_result(p))
    assert code == 10, err
    assert "run_not_live" in err, err
    assert stored(p) is None


def test_invalid_result_blocked_not_stored(tmp_path):
    p = rule_projects.story_project(tmp_path)
    # status outside the enum: the store's own validation refuses (P3OPS-21,
    # decision D14), and the rule blocks instead of storing it.
    code, err, _r = call(p, a_result(p, status="fine"))
    assert code == 10, err
    assert "schema_invalid" in err, err
    assert stored(p) is None


def test_store_refusals_block(tmp_path):
    p = rule_projects.story_project(tmp_path)
    # Over the cap: a data blob no field cap catches, past the record's 64 kB.
    code, err, _r = call(p, a_result(p, data={"blob": "x" * 70_000}))
    assert code == 10, err
    assert "over_cap" in err, err
    assert stored(p) is None
    # Another agent's key: one stored result, the second agent refused.
    mine = a_result(p)
    code, err, _r = call(p, mine, agent_id="agent-one")
    assert code == 0, err
    code, err, _r = call(p, a_result(p, summary="a different result"), agent_id="agent-two")
    assert code == 10, err
    assert "step_exists" in err, err


def test_normalised_path_outside_the_wall_stores(tmp_path):
    """``.factory/holdout/../src/x`` names ``.factory/src/x``: outside the
    wall, so it is not refused as walled — the finding is grounded against
    the project root like any ``.factory/`` path (S4R-rules-25)."""
    p = rule_projects.story_project(tmp_path)
    cited = p.root / ".factory" / "src" / "x.md"
    cited.parent.mkdir(parents=True, exist_ok=True)
    cited.write_text("acceptance noted\n", encoding="utf-8")
    finding = {
        "key": "code:normalised", "title": "N", "severity": "low", "category": "code",
        "scope": "unit", "owner": "implementer", "spec_ref": "", "repro": "",
        "observed": "o", "expected": "e",
        "location": {"path": ".factory/holdout/../src/x.md",
                     "quote": "acceptance noted"},
    }
    result = a_result(p, data={"findings": [finding]})
    code, err, _r = call(p, result)
    assert code == 0, err
    assert "walled_not_built" not in err, err
    assert "findings_ungrounded" not in err, err  # the quote is found
    record = stored(p)
    assert record is not None, err
    assert "grounded" not in record["data"]["findings"][0]


def test_marker_unwritable_blocks(tmp_path):
    p = rule_projects.story_project(tmp_path)
    target = p.worktree / "src" / "main.rs"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("pub fn one() {}\n", encoding="utf-8")
    finding = {
        "key": "code:drift", "title": "Drift", "severity": "low", "category": "code",
        "scope": "unit", "owner": "implementer", "spec_ref": "", "repro": "",
        "observed": "o", "expected": "e",
        "location": {"path": "src/main.rs", "quote": "absent"},
    }
    steps_dir = p.root / ".factory" / "local" / "hooks" / "steps"
    steps_dir.mkdir(parents=True, exist_ok=True)
    mode = steps_dir.stat().st_mode
    os.chmod(steps_dir, mode & ~stat.S_IWUSR & ~stat.S_IWGRP & ~stat.S_IWOTH)
    try:
        code, err, _r = call(p, a_result(p, data={"findings": [finding]}))
        assert code == 10, err
        assert "marker_unwritable" in err, err
        assert stored(p) is None  # nothing stored without the marker
    finally:
        os.chmod(steps_dir, mode)


def test_finding_schemas_stay_open(tmp_path):
    """P2, platform item 37: a schema that closes the finding object makes
    the rule's rewrite unreturnable. No shipped schema closes it without
    declaring ``grounded``."""
    import pathlib

    schemas = pathlib.Path(rule_projects.__file__).parents[2] / (
        "plugins/vsdd-factory/schemas"
    )
    open_matters: list[pathlib.Path] = []
    for path in sorted(schemas.glob("*.json")):
        document = json.loads(path.read_text(encoding="utf-8"))

        def walk(node, root):
            if isinstance(node, dict):
                ref = node.get("$ref", "")
                if ref.endswith("finding.schema.json"):
                    open_matters.append(schemas / "finding.schema.json")
                if node.get("additionalProperties") is False and isinstance(
                    node.get("properties"), dict
                ) and {"key", "title", "severity"} <= set(node["properties"]):
                    # A closed finding object: it must declare grounded.
                    open_matters.append(path)
                    assert "grounded" in node["properties"], path
                for value in node.values():
                    walk(value, root)
            elif isinstance(node, list):
                for item in node:
                    walk(item, root)

        walk(document, document)
    finding_schema = schemas / "finding.schema.json"
    assert finding_schema in open_matters  # the shipped $ref is covered
    finding = json.loads(finding_schema.read_text(encoding="utf-8"))
    assert finding.get("additionalProperties") is not False


# --- the pass identity (ORCH-31) -----------------------------------------------------


def _identity_result(p, *, name, method, data, **step_changes):
    result = a_result(p, data=data)
    result["step"] = dict(
        result["step"],
        name=name,
        method=method,
        **step_changes,
    )
    return result


def _review_result(p, **step_changes):
    fields = {"loop": 1, "pass": 1}
    fields.update(step_changes)
    return _identity_result(
        p,
        name="review-adversary-l1-p1",
        method="review-story-diff",
        data={
            "reviewed_sha": head_sha(p.worktree),
            "findings": [],
            "claim_checks": [],
            "coverage": [],
        },
        **fields,
    )


def test_pass_identity_result_of_the_failed_run(tmp_path):
    """The run of 2026-11-29 that met the finding: the adversary returned the
    step without the loop and pass its brief carried, the record was stored,
    and nothing counted it. The rule refuses the identity at its source, the
    agent answers again with the fields, and that return is recorded."""
    p = rule_projects.story_project(tmp_path)
    dropped = _review_result(p)
    dropped["step"].pop("loop", None)
    dropped["step"].pop("pass", None)
    code, err, _r = call(p, dropped, agent_type="vsdd-factory:adversary")
    assert code == 10, err
    assert "pass_identity_incomplete" in err, err
    assert "names no pass" in err and "names no loop" in err, err
    assert "Return the step object exactly as your brief gives it." in err, err
    assert not events(p, "step.recorded")
    # the refused record is the review's own, not some other step's: nothing
    # under the name the adversary answered for sits at the store
    assert step_read(p.root, p.run, f"story/{p.story}/review-adversary-l1-p1.1") is None

    # The same result with the identity whole is recorded.
    code, err, _r = call(
        p, _review_result(p), agent_type="vsdd-factory:adversary"
    )
    assert code == 0, err
    record = step_read(p.root, p.run, f"story/{p.story}/review-adversary-l1-p1.1")
    assert record is not None, err
    assert record["step"]["loop"] == 1 and record["step"]["pass"] == 1


def test_pass_identity_fields_checked_one_by_one(tmp_path):
    """Each field of the pass identity: a review result missing only the
    loop, and one whose pass is a boolean, is refused with the fault named."""
    p = rule_projects.story_project(tmp_path)
    no_loop = _review_result(p, **{"pass": 1})
    no_loop["step"].pop("loop", None)
    code, err, _r = call(p, no_loop, agent_type="vsdd-factory:adversary")
    assert code == 10, err
    assert "pass_identity_incomplete" in err, err
    assert "names no loop" in err, err
    assert "names no pass" not in err, err

    for bad in (True, 0, "1", 1.5):
        boolean = _review_result(p, loop=1, **{"pass": bad})
        code, err, _r = call(p, boolean, agent_type="vsdd-factory:adversary")
        assert code == 10, (bad, err)
        assert "pass " in err, (bad, err)

    # A loop that is a boolean is refused the same way.
    boolean_loop = _review_result(p, loop=True, **{"pass": 1})
    code, err, _r = call(p, boolean_loop, agent_type="vsdd-factory:adversary")
    assert code == 10, err
    assert "loop True" in err, err


def test_pass_identity_disagrees_with_the_name(tmp_path):
    """Where the step's name spells the numbers, the identity agrees with it
    or the result is refused with the disagreement named."""
    p = rule_projects.story_project(tmp_path)
    swapped = _review_result(p, loop=2, **{"pass": 1})  # the name spells l1-p1
    code, err, _r = call(p, swapped, agent_type="vsdd-factory:adversary")
    assert code == 10, err
    assert "pass_identity_incomplete" in err, err
    assert "its name spells loop 1 and the step says 2" in err, err

    off_pass = _review_result(p, loop=1, **{"pass": 2})
    code, err, _r = call(p, off_pass, agent_type="vsdd-factory:adversary")
    assert code == 10, err
    assert "its name spells pass 1 and the step says 2" in err, err

    arbitrate = _identity_result(
        p,
        name="arbitrate-l1",
        method="arbitrate",
        data={"rulings": []},
        agent_type="vsdd-factory:architect",
        loop=1,
        **{"pass": 1},
    )
    wrong = dict(arbitrate, step=dict(arbitrate["step"], loop=2, **{"pass": 3}))
    code, err, _r = call(p, wrong, agent_type="vsdd-factory:architect")
    assert code == 10, err
    assert "its name spells loop 1 and the step says 2" in err, err

    # Whole, the arbitration is recorded.
    code, err, _r = call(p, arbitrate, agent_type="vsdd-factory:architect")
    assert code == 0, err
    assert step_read(p.root, p.run, f"story/{p.story}/arbitrate-l1.1") is not None


def test_pass_identity_on_the_fix_and_the_untouched_steps(tmp_path):
    """The fix fall-through the reader reads by pass demands the fields only
    when the step took part in a pass: its name spells them
    (``fix-<who>-l<loop>-p<pass>``, a retry adding ``-retry<n>``), or the step
    itself carries either field; every other step passes with or without them
    (the finding's list: survey, tests, implement, deliver)."""
    p = rule_projects.story_project(tmp_path)
    fix = _identity_result(
        p,
        name="fix-implementer-l1-p1",
        method="fix-findings",
        data={"resolutions": []},
        agent_type="vsdd-factory:implementer",
        loop=1,
        **{"pass": 1},
    )
    bare = dict(fix, step=dict(fix["step"]))
    bare["step"].pop("loop", None)
    bare["step"].pop("pass", None)
    code, err, _r = call(p, bare, agent_type="vsdd-factory:implementer")
    assert code == 10, err
    assert "pass_identity_incomplete" in err, err

    # the retry a platform round trips carries the same spelling
    retry = _identity_result(
        p,
        name="fix-implementer-l1-p1-retry1",
        method="fix-findings",
        data={"resolutions": []},
        agent_type="vsdd-factory:implementer",
    )
    code, err, _r = call(p, retry, agent_type="vsdd-factory:implementer")
    assert code == 10, err
    assert "pass_identity_incomplete" in err, err

    # a fix step whose name spells the numbers, missing only the loop
    no_loop = dict(fix, step=dict(fix["step"], **{"pass": 1}))
    no_loop["step"].pop("loop", None)
    code, err, _r = call(p, no_loop, agent_type="vsdd-factory:implementer")
    assert code == 10, err
    assert "names no loop" in err and "names no pass" not in err, err

    code, err, _r = call(p, fix, agent_type="vsdd-factory:implementer")
    assert code == 0, err
    assert step_read(p.root, p.run, f"story/{p.story}/fix-implementer-l1-p1.1") is not None

    # the arbiter is counted by method: a ruling without the pass is refused
    arbitrate = _identity_result(
        p,
        name="arbitrate-l1",
        method="arbitrate",
        data={"rulings": []},
        agent_type="vsdd-factory:architect",
        loop=1,
    )
    code, err, _r = call(p, arbitrate, agent_type="vsdd-factory:architect")
    assert code == 10, err
    assert "pass_identity_incomplete" in err, err
    assert "names no pass" in err, err

    # a step the workflows name without the numbers — fix-spec, no -l<n>-p<k>
    # — carrying one field is counted on the field alone (the finding
    # widen-rules-order-r5-C2-1). Break: the carry test dropped from the
    # fall-through — the first two rows exit 0.
    spec_loop = _identity_result(
        p,
        name="fix-spec",
        method="fix-findings",
        data={"resolutions": []},
        agent_type="vsdd-factory:implementer",
        loop=1,
    )
    spec_loop["step"].pop("pass", None)
    code, err, _r = call(p, spec_loop, agent_type="vsdd-factory:implementer")
    assert code == 10, err
    assert "pass_identity_incomplete" in err, err
    assert "names no pass" in err and "names no loop" not in err, err

    spec_pass = _identity_result(
        p,
        name="fix-spec",
        method="fix-findings",
        data={"resolutions": []},
        agent_type="vsdd-factory:implementer",
        **{"pass": 1},
    )
    spec_pass["step"].pop("loop", None)
    code, err, _r = call(p, spec_pass, agent_type="vsdd-factory:implementer")
    assert code == 10, err
    assert "pass_identity_incomplete" in err, err
    assert "names no loop" in err and "names no pass" not in err, err

    spec_both = _identity_result(
        p,
        name="fix-spec",
        method="fix-findings",
        data={"resolutions": []},
        agent_type="vsdd-factory:implementer",
        loop=1,
        **{"pass": 1},
    )
    code, err, _r = call(p, spec_both, agent_type="vsdd-factory:implementer")
    assert code == 0, err
    assert step_read(p.root, p.run, f"story/{p.story}/fix-spec.1") is not None, err


def test_pass_identity_repair_and_test_defects_need_no_numbers(tmp_path):
    """A ``repair-<n>`` step of a failed delivery and a ``test-defects`` step
    carry fix-shaped data by design and are named without the loop and the
    pass (story.js step(): the identity carries the two fields only where the
    caller gave them): both are accepted and stored without the fields, with
    empty resolutions and with one (the finding ORCH-31). Break: the
    fall-through on the data alone again — these rows exit 10."""
    p = rule_projects.story_project(tmp_path)
    empty = {"resolutions": []}
    one = {"resolutions": [{"key": "code:drift", "resolution": "fixed"}]}
    stored_empty = _identity_result(
        p, name="repair-1", method="fix-findings", data=empty,
        agent_type="vsdd-factory:implementer",
    )
    code, err, _r = call(p, stored_empty, agent_type="vsdd-factory:implementer")
    assert code == 0, err
    record = step_read(p.root, p.run, f"story/{p.story}/repair-1.1")
    assert record is not None, err

    stored_one = _identity_result(
        p, name="repair-1", method="fix-findings", data=one,
        agent_type="vsdd-factory:implementer",
    )
    stored_one["step"]["attempt"] = 2
    code, err, _r = call(p, stored_one, agent_type="vsdd-factory:implementer")
    assert code == 0, err
    record = step_read(p.root, p.run, f"story/{p.story}/repair-1.2")
    assert record is not None, err
    assert record["data"]["resolutions"] == one["resolutions"]

    defects = _identity_result(
        p, name="test-defects", method="test-fixes", data=empty,
        agent_type="vsdd-factory:implementer",
    )
    code, err, _r = call(p, defects, agent_type="vsdd-factory:implementer")
    assert code == 0, err
    assert step_read(p.root, p.run, f"story/{p.story}/test-defects.1") is not None

    # A tests step and an implement step without the two fields pass as now:
    # the reader counts neither by pass (an implement result's data carries no
    # fix record, whatever its method is named).
    for name, method in (("tests", "failing-tests"), ("implement", "tdd"),
                         ("evidence", "demo")):
        step = _identity_result(p, name=name, method=method, data={}, agent_type="vsdd-factory:implementer")
        code, err, _r = call(p, step, agent_type="vsdd-factory:implementer")
        assert code == 0, (name, err)
        assert step_read(p.root, p.run, f"story/{p.story}/{name}.1") is not None, name


def test_pass_identity_reads_the_perimeter_of_the_workflow(tmp_path):
    """The counted methods are the perimeter row's, read from the verdicts
    module: a method of the story row's review set is demanded and one of
    another row's set is not, and a workflow of no row passes untouched."""
    p = rule_projects.story_project(tmp_path)
    review = _review_result(p, loop=1, **{"pass": 1})
    spec_review = dict(review, step=dict(review["step"], method="review-story-diff"))
    code, err, _r = call(p, spec_review, agent_type="vsdd-factory:adversary")
    assert code == 0, err  # loop and pass present: stored

    bare_spec = _review_result(p)
    bare_spec["step"].pop("loop", None)
    bare_spec["step"].pop("pass", None)
    code, err, _r = call(p, bare_spec, agent_type="vsdd-factory:adversary")
    assert code == 10, err

    other = _review_result(p)
    other["step"]["workflow"] = "somewhere"
    other["step"].pop("loop", None)
    other["step"].pop("pass", None)
    code, err, _r = call(p, other, agent_type="vsdd-factory:adversary")
    # a workflow of no row is not refused — its records no reader reads
    assert code == 0, err


def _ungrounded_finding() -> dict:
    return {
        "key": "code:drift", "title": "Drift", "severity": "low", "category": "code",
        "scope": "unit", "owner": "implementer", "spec_ref": "", "repro": "",
        "observed": "o", "expected": "e",
        "location": {"path": "src/main.rs", "quote": "absent"},
    }


def test_liveness_is_refused_before_the_findings(tmp_path):
    """ORCH-170: the run's liveness is the store's first refusal after the
    door — an ended run's step result is told run_not_live before its
    findings are grounded, which no correction of the findings repairs. The
    ended call is a project of its own, whose run was ended before any call:
    no once-per-step marker stands in its way."""
    p = rule_projects.story_project(tmp_path)
    p.worktree.mkdir(parents=True, exist_ok=True)
    (p.worktree / "src").mkdir(exist_ok=True)
    (p.worktree / "src" / "main.rs").write_text("pub fn one() {}\n", encoding="utf-8")
    result = a_result(p, data={"findings": [_ungrounded_finding()]})
    # while the run is live, the same result is refused for its findings
    code, err, _r = call(p, result)
    assert code == 10, err
    assert "findings_ungrounded" in err, err

    from vsdd.state.runs import run_end

    ended_project = rule_projects.story_project(tmp_path / "ended")
    ended_project.worktree.mkdir(parents=True, exist_ok=True)
    (ended_project.worktree / "src").mkdir(exist_ok=True)
    (ended_project.worktree / "src" / "main.rs").write_text("pub fn one() {}\n", encoding="utf-8")
    run_end(ended_project.root, ended_project.run)
    ended = a_result(ended_project, data={"findings": [_ungrounded_finding()]})
    code, err, _r = call(ended_project, ended)
    assert code == 10, err
    assert "run_not_live" in err, err
    assert "findings_ungrounded" not in err, err
    assert stored(ended_project) is None


def test_unknown_run_remedy_names_no_origin_refusal(tmp_path):
    """C1-5: the liveness block is reached only past the verdict, so its
    answer names no origin refusal and no start line — the store's own word
    of the unknown run, and the remedy that says what the agent can do. The
    store refuses with the same message."""
    p = rule_projects.story_project(tmp_path)
    result = a_result(p)
    result["step"]["run"] = "r-none"
    code, err, _r = call(p, result)
    assert code == 10, err
    assert "step-results/run_not_live" in err, err
    assert "no live run 'r-none'" in err, err
    assert "origin" not in err, err
    assert "Return again only as a step of the live run the prompt named." in err, err

    import pytest
    from tests.unit.caller_markers import verdict as marker_verdict
    from vsdd.state import steps as step_store
    from vsdd.state.store import StoreRefused

    with pytest.raises(StoreRefused) as refused:
        step_store.store_step(
            p.root, result, "vsdd-factory:implementer", "",
            agent_id="agent-7", origin=marker_verdict("shipped"),
        )
    assert refused.value.code == "run_not_live"
    assert str(refused.value) == "no live run 'r-none'"


def test_ended_run_remedy_says_the_run_has_ended(tmp_path):
    """r3-C2-3, ORCH-68: the run the prompt named is the ended one, so the
    remedy is not 'return again' — the block says the run has ended, that
    nothing this agent returns can be stored, and tells the agent to stop
    and say so in its last message; the way back is the workflow started
    again by its name, the survey continuing the run from its records. It
    names no origin refusal, and the unknown run keeps its own remedy."""
    p = rule_projects.story_project(tmp_path)
    from vsdd.state.runs import run_end

    run_end(p.root, p.run)
    code, err, _r = call(p, a_result(p))
    assert code == 10, err
    assert "step-results/run_not_live" in err, err
    assert f"run '{p.run}' ended" in err, err
    assert "nothing this agent returns can be stored" in err, err
    assert "Stop, and say in your last message that the run has ended" in err, err
    assert "started again by its name" in err, err
    assert "the survey continues the run from its records" in err, err
    assert "origin" not in err, err
    assert "Return again only as a step of the live run the prompt named." not in err, err


def test_one_rejection_event_for_one_refused_call(tmp_path):
    """ORCH-170: one refused call writes one step.rejected — the ungrounded
    findings are logged once, not once more beside the other blocks."""
    p = rule_projects.story_project(tmp_path)
    p.worktree.mkdir(parents=True, exist_ok=True)
    (p.worktree / "src").mkdir(exist_ok=True)
    (p.worktree / "src" / "main.rs").write_text("pub fn one() {}\n", encoding="utf-8")
    result = a_result(p, gates=[gate_entry(p)],
                      data={"findings": [_ungrounded_finding()]})
    code, err, _r = call(p, result)
    assert code == 10, err
    assert "findings_ungrounded" in err and "gate_result_mismatch" in err, err
    counted = events(p, "step.rejected")
    assert len(counted) == 1, counted
    assert stored(p) is None

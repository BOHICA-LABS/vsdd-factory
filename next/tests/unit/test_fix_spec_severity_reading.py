"""Row 74 as answered (ORCH-738, ORCH-737 part (2); the round
fix-spec-severity-reading): the severity levels of a specification live in
the review's method (one sentence at the end of step 3, the stamped table
byte for byte what it was), and the small rule of the specification loop --
a claim of the pass before that the review leaves unresolved is open as
rated now, and a rating falls only with the reviewer's sentence -- stands in
the prelude's ``converge()`` and in the tool's ``replay()``, at the
perimeter ``spec`` and at no other, with the packet naming a fallen rating
with both ratings and the sentence, and the advisory findings left open in
the product domain files under one sentence.

The three definitions of the reading are held word for word from row 74
(index USER 74, answered 2026-12-05); the stamped severity table is held
byte for byte from the base e531b553 -- the reading is the method's, and
nothing of the stamped table moves. The verdict cases A to F replay the six
conformance cases of the round through the tool's own ``replay()`` (the
conformance runners run the same files through both copies). The packet
cases run the real survey and checkpoint on the landed builders of
``test_fix_spec_close_packet``. RED ON THE BASE e531b553: the reading's
sentence, the method's step 4 sentence, the packet's two kinds of line and
the rule's cases B, C, D and E; the severity table and the cases A and F
stand on the base as controls and stand on the mark.
"""

from __future__ import annotations
import json
from pathlib import Path

from tests.design import design_path

from .test_fix_spec_close_packet import (
    CLAIM,
    CLAIM_TITLE,
    ITER,
    ITER_TITLE,
    _capped,
    _finding,
    _packet,
    _review,
    _review_section,
    _spec_world,
)

#: The reading of row 74, part (1) (a), word for word; the three level names
#: stand in backticks, nothing else differs.
READING = (
    "At a specification the levels read: `high` is two normative statements a test or a builder "
    "would have to choose between (contracts, the error taxonomy, the interfaces, the "
    "requirements, a property, a decision's choice), behaviour the brief or the request demands "
    "that no contract states, or a contract no test can decide; `medium` is a statement of the "
    "analysis around them (the domain files, the risks, the glossary, a record's reasons) that "
    "disagrees with a normative statement, or a gap with a concrete consequence that no contract "
    "covers; `low` is wording, a citation of the wrong id, a stale status."
)

#: The reviewer's sentence (row 74 term ii), as step 4 of the method asks it.
NOTE_SENTENCE = (
    "A `not_resolved` claim whose key you raise again carries a `note`: one sentence on what "
    "changed since it was raised; without it a lower rating does not count."
)

#: The one sentence under which the packet names the advisory findings left
#: open in the domain files (row 74 term i).
DOMAIN_SENTENCE = (
    "advisory findings left open in the domain files; where a domain file and a contract "
    "disagree, the contract is what a builder follows:"
)

#: The stamped severity table, byte for byte from the base e531b553 (the
#: finding ORCH-738: one text, stamped into every reviewer file, unchanged).
SEVERITY_MD = """| Severity | Definition |
|---|---|
| `critical` | The change breaks a stated contract in normal use, loses or corrupts data, opens an exploitable security hole, or breaks the build or the suite. |
| `high` | A stated contract clause, acceptance criterion or listed edge case is unmet or untested, or a test cannot fail. |
| `medium` | A real defect with a concrete consequence that no contract covers. |
| `low` | Style, naming, wording, preference. |
"""

SEVERITY_TOML = """# Severity: one definition and one text, stamped into every agent file whose hand-written text carries the `## Severity` heading.
#
# Sources: BLUEPRINT.md#4.10, pipeline.md#2.7, agents-skills.md#2.7
# Built by package A1. The text below is the file workflow-lib/severity.md;
# the build stamps it into every agent file whose hand-written text carries the `## Severity`
# heading, so lint compares bytes
# against this one source. The blocking rules over these levels (anchors,
# scope reach, grounding) are the pipeline design's, not the reviewers'.

[[severity]]
id = "critical"
definition = "The change breaks a stated contract in normal use, loses or corrupts data, opens an exploitable security hole, or breaks the build or the suite."

[[severity]]
id = "high"
definition = "A stated contract clause, acceptance criterion or listed edge case is unmet or untested, or a test cannot fail."

[[severity]]
id = "medium"
definition = "A real defect with a concrete consequence that no contract covers."

[[severity]]
id = "low"
definition = "Style, naming, wording, preference."

[stamping]
source_file = "workflow-lib/severity.md"
heading = "## Severity"
carried_by = "every agent file whose hand-written text carries the `## Severity` heading, checked byte for byte by lint"
key_rule = "<category>:<path>:<symbol or clause>"
key_rule_note = "the finding key rule, the same in every pass, stamped with the table"
"""

NEXT = Path(__file__).resolve().parents[2]
METHOD = NEXT / "plugins" / "vsdd-factory" / "methods" / "review-specs.md"
CASES = NEXT / "tests" / "conformance" / "cases"

#: The six conformance cases of the small rule, one a case A to F at the
#: perimeter ``spec`` (l22 holds case B, the rule's own case: a fallen rating
#: with its sentence).
CASE_FILES = {
    "B": "l22-a-fallen-rating-with-its-sentence.json",
    "A": "l23-raised-again-at-its-rating.json",
    "C": "l24-a-fall-in-silence-stands-as-before.json",
    "D": "l25-fallen-out-of-the-loop-with-its-sentence.json",
    "E": "l26-fallen-out-of-the-loop-in-silence.json",
    "F": "l27-not-raised-again.json",
}


# ---------------------------------------------------------------- the reading


def test_the_method_holds_the_reading_whole_in_step_3():
    """The review's method holds the three definitions word for word, once,
    in the line of step 3 -- and steps 5, 6 and 7 stand as the base's."""
    text = METHOD.read_text(encoding="utf-8")
    assert text.count(READING) == 1, text
    step3 = [line for line in text.split("\n") if line.startswith("3. ")]
    assert len(step3) == 1 and READING in step3[0], text
    # the sentence is not moved into the shaping or reporting steps
    for starter in ("5. ", "6. ", "7. "):
        line = [one for one in text.split("\n") if one.startswith(starter)]
        assert len(line) == 1 and READING not in line[0], text


def test_the_method_step_4_asks_the_reviewers_sentence():
    """Step 4 of the method asks the sentence whenever a key is raised
    again: the reviewer is not told the earlier rating, so the sentence is
    owed on every raise."""
    text = METHOD.read_text(encoding="utf-8")
    step4 = [line for line in text.split("\n") if line.startswith("4. ")]
    assert len(step4) == 1 and NOTE_SENTENCE in step4[0], text


def test_the_stamped_severity_table_is_byte_for_byte_the_bases():
    """The stamped table (next/workflow-lib/severity.md) is byte for byte
    the string held from the base: the reading is the method's; nothing of
    the stamped table moves. Its toml (the design's tables/severity.toml)
    is byte for byte the string held here: the base's but for three places
    -- the head comment, the comment on the build's stamp and the field
    ``carried_by`` -- which said ``every reviewer file`` and which the
    round co-final-spec-49 (ORCH-2592) brought level with the build step's
    rule: every agent file whose hand-written text carries the
    ``## Severity`` heading. The pin moved with the page it pins; the test
    keeps its name."""
    severity_md = (NEXT / "workflow-lib" / "severity.md").read_text(encoding="utf-8")
    assert severity_md == SEVERITY_MD
    toml = design_path("tables/severity.toml").read_text(encoding="utf-8")
    assert toml == SEVERITY_TOML


# ------------------------------------------------------------ the small rule


def _case(letter: str) -> dict:
    return json.loads((CASES / CASE_FILES[letter]).read_text(encoding="utf-8"))


def _letters():
    for letter in "ABCDEF":
        yield letter, _case(letter)


def test_the_small_rule_at_the_specification_perimeter():
    """Each of A to F through the tool's replay() at the perimeter ``spec``:
    A and F answer as on the base (controls); a rating falls only with the
    reviewer's sentence (B, D carry fell_from and fell_note; C, E stand as
    the pass before rated them)."""
    from vsdd.state import convergence

    for letter, case in _letters():
        verdict = convergence.replay(dict(case["input"]))
        assert verdict == case["expect"]["verdict"], (letter, case["name"])


def test_the_rule_answers_other_perimeters_as_on_the_base():
    """The rule is read at the perimeter ``spec`` and at no other: the same
    inputs at story, plan, wave and release answer as on the base -- a
    rating that falls is open as rated now, carrying no fell_from, and a
    fall in silence stands open at the rating of now, not of the pass
    before (the contrary of cases B and C at ``spec``)."""
    from vsdd.state import convergence

    for perimeter in ("story", "plan", "wave", "release"):
        for letter in ("B", "C"):
            input_ = dict(_case(letter)["input"])
            input_["perimeter"] = perimeter
            verdict = convergence.replay(input_)
            for finding in verdict["blocking"] + verdict["advisory"]:
                assert "fell_from" not in finding and "fell_note" not in finding, (
                    perimeter,
                    letter,
                    finding,
                )
            assert [f["key"] for f in verdict["blocking"]] == ["spec:k-1"], (perimeter, letter)
            assert verdict["blocking"][0]["severity"] == "high", (perimeter, letter)


# ------------------------------------------------------------------ the packet


def test_the_packet_names_advisory_domain_findings_under_the_sentence(tmp_path, monkeypatch):
    """Through the real checkpoint: a specification whose last pass holds one
    advisory finding in domain/capabilities.md and one in a contract file.
    The packet holds the builder's sentence once and the line of the first,
    not of the second."""
    domain = _finding("spec:domain-stale", "capabilities still calls the spread formula open",
                      severity="medium",
                      path=".factory/specs/product/domain/capabilities.md")
    contract = _finding("spec:prd-stale", "the prd's tally names a stale import path",
                        severity="medium")
    root, code, data = _spec_world(tmp_path, monkeypatch, [(1, [domain, contract])])
    assert code == 0, data
    packet = _packet(root)
    assert packet.count(DOMAIN_SENTENCE) == 1, packet
    section = _review_section(packet)
    assert f"- advisory: {domain['key']} (medium): {domain['title']}" in section, packet
    assert not [line for line in section if line.startswith(f"- advisory: {contract['key']}")], packet


def test_the_packet_with_no_domain_advisory_is_the_bases(tmp_path, monkeypatch):
    """With no advisory finding in a domain file and no fallen rating, the
    packet's review section is byte for byte the base's: the head line and
    the two blocking lines, nothing beside them."""
    root, code, data = _spec_world(
        tmp_path, monkeypatch,
        _capped(_finding(ITER, ITER_TITLE), _finding(CLAIM, CLAIM_TITLE)))
    assert code == 0, data
    packet = _packet(root)
    assert DOMAIN_SENTENCE not in packet, packet
    assert "- advisory:" not in packet, packet
    assert _review_section(packet) == [
        "- the review blocked (cap): 3 passes, 3 rounds used",
        f"- blocking: {ITER} (high): {ITER_TITLE}",
        f"- blocking: {CLAIM} (high): {CLAIM_TITLE}",
        "- the scenario review has no pass on record",
    ], packet


def test_the_packet_names_a_fallen_rating_among_the_blocking_lines(tmp_path, monkeypatch):
    """Case B through the real checkpoint: the last pass raises the key at
    `high` where the pass before gave `critical`, with the sentence. The
    blocking line carries both ratings and the sentence."""
    checks = [
        [],
        [{"key": "spec:k-1", "outcome": "not_resolved", "note": "rewritten in VP-006 and VP-007"}],
        [{"key": "spec:k-1", "outcome": "not_resolved", "note": "VP-002 line 11 was the wrong place; VP-006 carries the rule"}],
    ]
    passes = [
        (1, [_finding("spec:k-1", "no property pins the TypeError rule", severity="critical")]),
        (2, [_finding("spec:k-1", "no property pins the TypeError rule", severity="critical")]),
        (3, [_finding("spec:k-1", "no property pins the TypeError rule", severity="high")]),
    ]
    root, code, data = _spec_world(tmp_path, monkeypatch, passes, claim_checks=checks)
    assert code == 0, data
    packet = _packet(root)
    assert (
        "- blocking: spec:k-1 (high, rated critical by the pass before): "
        "no property pins the TypeError rule; "
        "the reviewer's sentence: VP-002 line 11 was the wrong place; "
        "VP-006 carries the rule"
    ) in packet, packet


def test_the_packet_names_a_fallen_advisory_rating_outside_the_domain(tmp_path, monkeypatch):
    """Case D through the real checkpoint: the last pass raises the key at
    `medium` with the sentence. It stands in the advisory list, is printed
    with both ratings and the sentence even where it lies outside the domain
    files, and the loop converges. The builder's sentence is not printed for
    it: no finding of this world lies in a domain file (ORCH-738)."""
    checks = [
        [],
        [{"key": "spec:k-1", "outcome": "not_resolved", "note": "the fix landed in VP-006; the demand is smaller now"}],
    ]
    passes = [
        (1, [_finding("spec:k-1", "no property pins the TypeError rule", severity="critical")]),
        (2, [_finding("spec:k-1", "the TypeError rule lacks one property", severity="medium")]),
    ]
    root, code, data = _spec_world(tmp_path, monkeypatch, passes, claim_checks=checks)
    assert code == 0, data
    packet = _packet(root)
    assert (
        "- advisory: spec:k-1 (medium, rated critical by the pass before): "
        "the TypeError rule lacks one property; "
        "the reviewer's sentence: the fix landed in VP-006; the demand is smaller now"
    ) in packet, packet
    assert packet.splitlines()[2] == "the specification is ready to approve", packet
    assert DOMAIN_SENTENCE not in packet, packet


# --------------------------------------------- the rule across passes (r2)
#
# The second round (fix-spec-severity-reading-C1-1, ORCH-737 part (2),
# ORCH-738): the rule reads `raised` in step with itself across passes, a key
# raised again that no longer blocks answers D or E whatever its rank, and
# the packet's fallen lines stand outside the builder's sentence. RED ON THE
# FIRST ROUND'S MARK: a pass after a fall in silence read the lowered rating,
# an unanchored raise stood open at the pass before's rating, a walled
# advisory finding printed its key in clear, and a fallen line rode under the
# sentence that belongs to the domain files alone.

#: The conformance cases of the rule across passes, under the globs of the
#: round: a fall in silence holds a third pass (C then F, and C then C), a
#: second fall names the rating the rule left standing, an unanchored raise
#: at the rating the pass before gave stays open as the pass before rated it
#: (ORCH-829: a fall is a lower severity; the case brought level by name was
#: l25-fallen-out-of-the-loop-for-want-of-an-anchor), the same above its
#: rating, a lower severity without an anchor falls as launched, and a named
#: fall is kept through a pass that does not raise the key (B then F).
ACROSS_FILES = [
    "l24-a-fall-in-silence-holds-a-third-pass.json",
    "l25-a-second-fall-names-the-standing-rating.json",
    "l25-unanchored-at-its-rating-stays-open.json",
    "l25-unanchored-above-its-rating-stays-open.json",
    "l25-unanchored-below-its-rating-falls.json",
    "l26-a-named-fall-kept-through-a-quiet-pass.json",
    "l27-unanchored-at-its-rating-at-the-perimeter-story.json",
    "l27-a-note-of-control-characters.json",
    "l27-a-note-that-is-no-string.json",
]


def _case_finding(severity: str, *, anchored: bool = True) -> dict:
    """One located finding of the specification loop for a replay world, the
    shape the round's conformance cases carry; `anchored` false takes the
    anchor away (no `spec_ref`, no `repro`), so the finding does not block."""
    finding = {
        "key": "spec:k-1", "title": "no property pins the TypeError rule",
        "severity": severity, "category": "code", "scope": "unit",
        "owner": "product-owner",
        "location": {"path": ".factory/specs/product/prd.md", "line_start": 1, "line_end": 2},
        "observed": "wrong", "expected": "right",
    }
    if anchored:
        finding["spec_ref"] = "BC-1"
        finding["repro"] = "read it"
    return finding


def test_the_rule_holds_across_passes():
    """Each across-passes case through the tool's replay(): a rating the rule
    restored in silence is the one a third pass reads (C then F, C then C),
    the second fall names the standing rating, an unanchored raise at the
    rating the pass before gave -- or above it -- stays open as the pass
    before rated it, with no fell_from (ORCH-829: a fall is a lower
    severity), a lower severity without an anchor falls as launched, and a
    named fall survives a quiet pass."""
    from vsdd.state import convergence

    for name in ACROSS_FILES:
        case = json.loads((CASES / name).read_text(encoding="utf-8"))
        verdict = convergence.replay(dict(case["input"]))
        assert verdict == case["expect"]["verdict"], name


def test_the_mirror_treats_a_note_that_is_no_string_as_silence():
    """The mirror's guard on the claim check's note (ORCH-737 part (3),
    minor): the review data's schema types `note` a string, and the mirror
    reads one that is not as silence — case C's answer — instead of failing.
    With the guard dropped this replay dies on `int.strip`."""
    from vsdd.state import convergence

    def world(note):
        return {
            "perimeter": "spec",
            "subject": "spec",
            "cap": 2,
            "used": 0,
            "waived": [],
            "arbiter": False,
            "passes": [
                {
                    "review": {"ok": True, "head": "h1",
                               "findings": [_case_finding("critical")],
                               "claim_checks": [], "coverage_missing": []},
                    "fix": {"ok": True, "resolutions": [{"key": "spec:k-1",
                                                         "resolution": "fixed",
                                                         "commit": "h2"}]},
                },
                {
                    "review": {"ok": True, "head": "h2",
                               "findings": [_case_finding("high")],
                               "claim_checks": [{"key": "spec:k-1",
                                                 "outcome": "not_resolved",
                                                 "note": note}],
                               "coverage_missing": []},
                    "fix": {"ok": True, "resolutions": []},
                },
            ],
        }

    verdict = convergence.replay(world(7))
    assert verdict == convergence.replay(world(None)), verdict
    assert verdict["blocking"][0]["severity"] == "critical", verdict


def test_a_walled_advisory_finding_is_masked_when_the_loop_converged(tmp_path, monkeypatch):
    """C1-1, world (a): the scenario loop converged with one walled finding
    (a scenario-reviewer's, at a domain file). Its advisory line is the
    walled key, the severity and the wall's line — the key and the title in
    clear nowhere in the packet, the masked line standing."""
    from vsdd.state.verdicts import walled_key

    secret = _finding("spec:scenario-secret", "scenario secret title", severity="medium",
                      path=".factory/specs/product/domain/capabilities.md")
    root, code, data = _spec_world(tmp_path, monkeypatch, [(1, [])], scenarios=[(1, [secret])])
    assert code == 0, data
    packet = _packet(root)
    assert packet.splitlines()[2] == "the specification is ready to approve", packet
    section = _review_section(packet)
    assert (f"- advisory: {walled_key(secret['key'])} (medium): "
            "details are inside the holdout wall") in section, packet
    assert secret["key"] not in packet, packet
    assert secret["title"] not in packet, packet
    assert not [line for line in section
                if line.startswith(f"- advisory: {secret['key']}")], packet


def test_a_walled_fallen_finding_is_masked_with_both_ratings(tmp_path, monkeypatch):
    """C1-1, world (b), with ORCH-737 part (3)'s both-ratings line: the
    specification loop converged on a case D finding at a holdout path — the
    pass before gave `high`, the last pass `medium` with the sentence. The
    advisory line is the walled key with both ratings and the wall's line, no
    sentence and no title; the builder's sentence stands nowhere, the
    finding's place owing to no domain file (ORCH-738)."""
    from vsdd.state.verdicts import walled_key

    walled = _finding("spec:holdout-k", "secret two", severity="high",
                      path=".factory/holdout/HS-001.md")
    checks = [[], [{"key": "spec:holdout-k", "outcome": "not_resolved", "note": "smaller now"}]]
    passes = [
        (1, [walled]),
        (2, [_finding("spec:holdout-k", "secret two", severity="medium",
                      path=".factory/holdout/HS-001.md")]),
    ]
    root, code, data = _spec_world(tmp_path, monkeypatch, passes, claim_checks=checks)
    assert code == 0, data
    packet = _packet(root)
    assert packet.splitlines()[2] == "the specification is ready to approve", packet
    section = _review_section(packet)
    assert (f"- advisory: {walled_key('spec:holdout-k')} (medium, rated high by the pass "
            "before): details are inside the holdout wall") in section, packet
    assert "spec:holdout-k" not in packet, packet
    assert "secret two" not in packet, packet
    assert "smaller now" not in packet, packet
    assert "HS-001" not in packet and ".factory/holdout" not in packet, packet
    assert DOMAIN_SENTENCE not in packet, packet


def test_the_fallen_line_stands_outside_the_sentences_block(tmp_path, monkeypatch):
    """ORCH-738: a domain finding and a fallen finding in a property file.
    The fallen line stands on its own after the open findings, the builder's
    sentence once before the domain line and nothing else."""
    domain = _finding("spec:domain-stale", "capabilities still calls the spread formula open",
                      severity="medium",
                      path=".factory/specs/product/domain/capabilities.md")
    property_ = _finding("spec:vp-002-stale", "the property VP-002 misses the empty edge",
                         severity="medium",
                         path=".factory/specs/architecture/properties/VP-002.md")
    checks = [
        [],
        [{"key": "spec:vp-002-stale", "outcome": "not_resolved",
          "note": "VP-006 now carries the rule"}],
    ]
    passes = [
        (1, [_finding("spec:vp-002-stale", "the property VP-002 misses the empty edge",
                      severity="critical",
                      path=".factory/specs/architecture/properties/VP-002.md"),
             domain]),
        (2, [property_, domain]),
    ]
    root, code, data = _spec_world(tmp_path, monkeypatch, passes, claim_checks=checks)
    assert code == 0, data
    packet = _packet(root)
    section = _review_section(packet)
    assert packet.count(DOMAIN_SENTENCE) == 1, packet

    def at(line: str) -> int:
        assert line in section, (line, section)
        return section.index(line)

    fallen_at = at(
        "- advisory: spec:vp-002-stale (medium, rated critical by the pass before): "
        "the property VP-002 misses the empty edge; "
        "the reviewer's sentence: VP-006 now carries the rule")
    said_at = at(f"- {DOMAIN_SENTENCE}")
    domain_at = at(f"- advisory: {domain['key']} (medium): {domain['title']}")
    assert fallen_at < said_at < domain_at, (fallen_at, said_at, domain_at, section)


def test_the_fallen_note_is_cut_at_300_characters(tmp_path, monkeypatch):
    """ORCH-737 part (3): the reviewer's sentence is cut at 300 characters.
    The world is case B whose note is one 400-character word: the line holds
    the first 300 and no more."""
    checks = [
        [],
        [],
        [{"key": "spec:k-1", "outcome": "not_resolved", "note": "w" * 400}],
    ]
    passes = [
        (1, [_finding("spec:k-1", "no property pins the TypeError rule", severity="critical")]),
        (2, [_finding("spec:k-1", "no property pins the TypeError rule", severity="critical")]),
        (3, [_finding("spec:k-1", "no property pins the TypeError rule", severity="high")]),
    ]
    root, code, data = _spec_world(tmp_path, monkeypatch, passes, claim_checks=checks)
    assert code == 0, data
    packet = _packet(root)
    assert "the reviewer's sentence: " + "w" * 300 + " …" in packet, packet
    assert "w" * 301 not in packet, packet


# ---------------------------------------- the unanchored raise at its rating
#
# ORCH-829, the ruling of 06:06 on 2026-12-06: a fall is a lower severity. A
# key raised again at the same or a higher severity that no longer blocks (it
# lost its anchor) has not fallen: the earlier rating stands and the finding
# stays open, exactly as on the base, with or without a sentence.


def _unanchored_passes(count):
    """`count` passes that each raise spec:k-1 at `critical`, the first with
    its anchor, the rest without it (no `spec_ref`, no `repro`)."""
    bare = _finding("spec:k-1", "no property pins the TypeError rule",
                    severity="critical")
    bare["spec_ref"] = ""
    bare["repro"] = ""
    check = [{"key": "spec:k-1", "outcome": "not_resolved",
              "note": "the demand is smaller now"}]
    passes = [(1, [_finding("spec:k-1", "no property pins the TypeError rule",
                            severity="critical")])]
    for _ in range(count - 1):
        passes.append((len(passes) + 1, [dict(bare)]))
    return passes, [[], *([check] * (count - 1))]


def test_an_unanchored_raise_at_its_rating_never_leaves_the_loop(tmp_path, monkeypatch):
    """Through the real checkpoint: critical with its anchor, then critical
    without it with a sentence, then a third pass the same, under the cap.
    The packet names spec:k-1 as blocking at critical and no line of it holds
    `by the pass before` or the reviewer's sentence -- as on the base; on the
    unit as sealed the loop converged at the second pass (the struck half of
    case D)."""
    passes, checks = _unanchored_passes(3)
    root, code, data = _spec_world(tmp_path, monkeypatch, passes, claim_checks=checks)
    assert code == 0, data
    packet = _packet(root)
    assert (
        "- blocking: spec:k-1 (critical): no property pins the TypeError rule"
    ) in packet, packet
    assert "by the pass before" not in packet, packet
    assert "the reviewer's sentence" not in packet, packet


def test_two_passes_of_three_leave_no_packet(tmp_path, monkeypatch):
    """Through the real checkpoint: the same unanchored raise at its rating,
    with the sentence, and a second pass only -- of a cap of three the loop
    goes on: the checkpoint refuses with the review failed for want of a
    result (measured on the mark of 2026-12-06), and no decision packet is
    written. As on the base; on the unit as sealed the loop converged and
    wrote one."""
    from . import survey_plan_project as spp

    passes, checks = _unanchored_passes(2)
    root, code, data = _spec_world(tmp_path, monkeypatch, passes, claim_checks=checks)
    assert code == 1, data
    assert data["ok"] is False, data
    assert data["error"] == "the review verdict is failed (no_result)", data
    assert data["next"]["kind"] == "workflow" and data["next"]["command"] == "spec", data
    assert not (root / ".factory" / "cycles" / spp.CYCLE / "decisions"
                / "spec.md").exists()


# ------------------------------------------------- the block's own frames
#
# ORCH-828, ruling (b) narrow, with the launch's ruling on the feature frame:
# the domain block stands at every specification's decision and never at the
# plan's.


def _plan_world(tmp_path, monkeypatch, path):
    """The first report's world w11, built on the landed builders: a plan
    whose review of the story leaves one advisory finding at `path`."""
    from tests.unit import story_progress
    from tests.unit import survey_build_project as sbp
    from vsdd.hooks.gitfs import head_sha
    from vsdd.state import gate_evidence
    from vsdd.state import steps as steps_store
    from vsdd.state.runs import run_open

    story, cycle = story_progress.STORY, story_progress.CYCLE
    monkeypatch.setitem(gate_evidence._REGISTERED, "plan",
                        lambda root, subject, run, wait=0, retry="":
                        {"ok": True, "state": "ok", "passed": True,
                         "metrics": {"estimate": {"agents": 601}}})
    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {"w1": [story]})
    run = run_open(root, workflow="plan", cycle=cycle, session="s-fssr",
                   subject="", request="")
    head = head_sha(root)
    stale = _finding("spec:domain-stale", "capabilities still calls the spread formula open",
                     severity="medium", path=path)
    for pass_ in (1, 2):
        steps_store.store_step(
            root, _review(run["id"], head, workflow="plan", pass_=pass_,
                          findings=[dict(stale)], method="review-stories",
                          coverage=[{"item": story, "state": "checked", "note": "ok"}]),
            "vsdd-factory:adversary", head)
    code, out, err = sbp.vsdd(root, "checkpoint", "plan", "--run", run["id"], "--json")
    assert out.strip(), (code, err)
    return root, cycle, code, json.loads(out)


def test_the_plans_close_carries_no_domain_block(tmp_path, monkeypatch):
    """ORCH-828, way (b): the plan's packet of a world whose advisory finding
    lies in a domain file is byte for byte the packet of the same world with
    the finding placed outside the domain files -- neither carries the
    builder's sentence or an advisory line. On the unit as sealed the
    domain-file packet gained the block: red there."""
    packets = []
    for name, path in (
        ("domain", ".factory/specs/product/domain/capabilities.md"),
        ("plain", ".factory/specs/architecture/properties/VP-002.md"),
    ):
        root, cycle, code, data = _plan_world(tmp_path / name, monkeypatch, path)
        assert code == 0, data
        packets.append(_packet(root, cycle, ident="plan"))
    assert packets[0] == packets[1], packets
    assert DOMAIN_SENTENCE not in packets[0], packets[0]


def test_the_ingests_close_carries_the_domain_block(tmp_path, monkeypatch):
    """ORCH-828 keeps the block at the ingest's close too: a project ingest
    whose review leaves one advisory finding in a domain file of the product
    part, the loop at its cap of two. The recovered baseline's packet holds
    the builder's sentence once and the finding's line; the break row that
    narrows the frame test to the `spec` frame alone turns this red
    (fix-spec-severity-reading-r2-C1-2)."""
    from .test_fix_spec_close_packet import _ingest_world

    stale = _finding("spec:domain-stale", "capabilities still calls the spread formula open",
                     severity="medium",
                     path=".factory/specs/product/domain/capabilities.md")
    contract = _finding("spec:contract-cap-001", "the recovered contract names no error path")
    root, code, data = _ingest_world(
        tmp_path, [(1, [dict(contract), dict(stale)]), (2, [dict(contract), dict(stale)])])
    assert code == 0, data
    packet = _packet(root, "_standing")
    assert packet.count(DOMAIN_SENTENCE) == 1, packet
    section = _review_section(packet)
    assert f"- advisory: {stale['key']} (medium): {stale['title']}" in section, packet


def test_the_frames_of_a_specifications_decision():
    """The block's frames are named beside REVIEW_LOOPS: the `spec` and
    `ingest` frames read a specification, and the stacked feature frame's
    close is a specification's too (fix-feature-close-packet); the plan's is
    not, so the set is named, never `not plan` -- a frame added later joins
    it by name."""
    from vsdd.state.surveys.packet import SPEC_FRAMES

    assert {"spec", "ingest", "feature"} <= SPEC_FRAMES
    assert "plan" not in SPEC_FRAMES


# ------------------------------------------------------- one sentence a packet
#
# ORCH-831, tests only: the builder's sentence is printed once a packet, not
# once a loop.


def test_the_sentence_is_printed_once_across_two_loops(tmp_path, monkeypatch):
    """A world through the real checkpoint with an advisory finding in a
    domain file of the specification loop AND of the scenario loop: the
    builder's sentence exactly once, and each domain line under its own
    loop's head. A break row that starts `domain_said` at True turns this
    red."""
    from vsdd.state.verdicts import walled_key

    domain = _finding("spec:domain-stale", "capabilities still calls the spread formula open",
                      severity="medium",
                      path=".factory/specs/product/domain/capabilities.md")
    scenario = _finding("spec:scenario-stale", "the scenario's tally misses the empty edge",
                        severity="medium",
                        path=".factory/specs/product/domain/entities.md")
    root, code, data = _spec_world(tmp_path, monkeypatch, [(1, [domain])],
                                   scenarios=[(1, [scenario])])
    assert code == 0, data
    packet = _packet(root)
    section = _review_section(packet)
    assert packet.count(DOMAIN_SENTENCE) == 1, packet

    def at(line):
        assert line in section, (line, section)
        return section.index(line)

    review_at = at("- the review converged (clean): 1 pass, 1 round used")
    said_at = at(f"- {DOMAIN_SENTENCE}")
    domain_at = at(f"- advisory: {domain['key']} (medium): {domain['title']}")
    scenario_at = at("- the scenario review converged (clean): 1 pass, 1 round used")
    scenario_line_at = at(f"- advisory: {walled_key('spec:scenario-stale')} (medium): "
                          "details are inside the holdout wall")
    assert review_at < said_at < domain_at < scenario_at < scenario_line_at, section


# ---------------------------------------------------------- the two pages (r2)
#
# fix-spec-severity-reading-C2-2: the two design pages say the small rule as
# the code holds it when this round ends, with ORCH-829's ruling holding over
# the entry's words: a fall is a lower severity, never a lost anchor.

#: The one sentence of the clean-pass paragraph of topics/convergence.md,
#: directly after "came back resolved or withdrawn.".
CONVERGENCE_RULE_PAGE = (
    "At the specification a claim not resolved whose key the reviewer raises again is open as rated "
    "now while it still blocks at its rating or a higher one. A rating falls only at a lower "
    "severity, still blocking or out of the loop where it no longer blocks (by that severity "
    "itself, or for want of an anchor, a place or its grounding), and then only with the reviewer's "
    "sentence, which names it with both ratings; without the sentence the earlier rating stands and "
    "the finding stays open. A key raised again at the same or a higher severity that no longer "
    "blocks has not fallen: the earlier rating stands and the finding stays open."
)

#: The same rule in the prose above the listing of topics/prelude-converge.md;
#: the listing itself follows the function and is no word of this entry.
PRELUDE_CONVERGE_RULE_PAGE = (
    "At the specification perimeter alone, a claim the review leaves unresolved is open as the "
    "reviewer rates it now while it still blocks at its rating or a higher one. A rating falls only "
    "at a lower severity, still blocking or out of the loop where it no longer blocks (by that "
    "severity itself, or for want of an anchor, a place or its grounding), and then only with the "
    "claim check's sentence, which names it with both ratings; without the sentence the earlier "
    "rating stands and the finding stays open. A key raised again at the same or a higher severity "
    "that no longer blocks has not fallen: the earlier rating stands and the finding stays open — "
    "a rating never falls in silence."
)


#: The blank-note clause of the ruling of 2026-12-06 (ORCH-908), one
#: sentence on each page beside the rule.
BLANK_NOTE_CLAUSE = "A note of blanks, controls or invisible characters alone is no sentence."


def test_the_design_pages_say_the_rule_the_code_holds():
    """Each page holds its sentence of the small rule whole, once, through
    ``design_path``: open as rated now while the raise still blocks at its
    rating or a higher one, a fall only at a lower severity -- still blocking
    or out of the loop -- and then only with the reviewer's sentence, the
    earlier rating standing without the sentence, and an unanchored raise at
    its rating or above no fall at all (ORCH-829, fix-spec-severity-reading
    -C2-2). Each page also says once what a blank note is (ORCH-908)."""
    def whole(page: str, sentence: str, name: str) -> None:
        flat = " ".join(page.split())
        assert flat.count(" ".join(sentence.split())) == 1, (name, page)

    whole(design_path("topics/convergence.md").read_text(encoding="utf-8"),
          CONVERGENCE_RULE_PAGE, "topics/convergence.md")
    whole(design_path("topics/prelude-converge.md").read_text(encoding="utf-8"),
          PRELUDE_CONVERGE_RULE_PAGE, "topics/prelude-converge.md")
    whole(design_path("topics/convergence.md").read_text(encoding="utf-8"),
          BLANK_NOTE_CLAUSE, "topics/convergence.md")
    whole(design_path("topics/prelude-converge.md").read_text(encoding="utf-8"),
          BLANK_NOTE_CLAUSE, "topics/prelude-converge.md")


# ----------------------------------------- one blank class in both copies
#
# fix-spec-severity-reading-r2-C1-3, beside C2-1 and ORCH-908: the one
# explicit class of a blank note holds the same blanks, controls and
# invisible characters in both copies, and no character of it can leave
# either copy unheard.

#: The ruled union (ORCH-908, the ruling of 2026-12-06), by code point: a
#: note is blank when every code point of it lies in one of 22 explicit
#: ranges -- 4259 code points. Beside the thirty of the first ruling (tab,
#: line feed, vertical tab, form feed, carriage return, space, U+001C to
#: U+001F, U+0085, U+00A0, U+1680, U+2000 to U+200A, U+2028, U+2029, U+202F,
#: U+205F, U+3000 and U+FEFF) the class holds the controls (U+0000 to
#: U+0020, U+007F to U+00A0) and the code points Unicode calls default
#: ignorable, written as explicit ranges in both copies so no runtime's
#: Unicode tables can divide them; U+2800 (the braille blank) is added and
#: named. Measured over every code point, both runners agreeing, on the tree
#: of this round.
BLANK_CODEPOINTS = (
    set(range(0x00, 0x21))
    | set(range(0x7F, 0xA1))
    | {0xAD, 0x34F, 0x61C}
    | set(range(0x115F, 0x1161))
    | {0x1680}
    | set(range(0x17B4, 0x17B6))
    | set(range(0x180B, 0x1810))
    | set(range(0x2000, 0x2010))
    | set(range(0x2028, 0x2030))
    | set(range(0x205F, 0x2070))
    | {0x2800, 0x3000, 0x3164}
    | set(range(0xFE00, 0xFE10))
    | {0xFEFF, 0xFFA0}
    | set(range(0xFFF0, 0xFFF9))
    | set(range(0x1BCA0, 0x1BCA4))
    | set(range(0x1D173, 0x1D17B))
    | set(range(0xE0000, 0xE1000))
)


def test_the_blank_classes_agree_over_every_code_point():
    """The blank class the prelude's literal carries and the mirror's class
    read from its name (``vsdd.state.convergence.SENTENCE_CHARACTER.pattern``,
    ORCH-1299: the module's compiled pattern, no longer cut out of the
    module's source text), every code point through each: the prelude's
    through node, the mirror's through ``re``. Both blank sets
    are the ruled class -- 22 explicit ranges, 4259 code points, the count
    said in the assertions -- and the same set, so the copies cannot divide
    again on a character of the class without this turning red. The flag
    travels with the source: the prelude's literal carries ``u`` and the
    brace form above U+FFFF."""
    import re as re_mod
    import subprocess
    import sys

    proc = subprocess.run(
        [sys.executable, "-c", "import shutil, sys; sys.exit(0 if shutil.which('node') else 1)"],
        capture_output=True,
    )
    assert proc.returncode == 0, "node is not available; the blank-class check cannot be trusted"

    prelude = (NEXT / "workflow-lib" / "prelude.js").read_text(encoding="utf-8")
    literal = re_mod.search(r"!/(\[[^\]]*\])/([a-z]*)\.test\(note\)", prelude)
    assert literal, "the prelude's blank-note regular expression was not found"
    js_class, js_flags = literal.group(1), literal.group(2)

    from vsdd.state.convergence import SENTENCE_CHARACTER

    py_class = SENTENCE_CHARACTER.pattern

    script = (
        "const re = new RegExp(process.argv[1], process.argv[2]);const out=[];"
        "for (let cp = 0; cp <= 0x10ffff; cp++){"
        "if (cp >= 0xd800 && cp <= 0xdfff) continue;"
        "if (!re.test(String.fromCodePoint(cp))) out.push(cp);}"
        "process.stdout.write(JSON.stringify(out))"
    )
    proc = subprocess.run(["node", "-e", script, js_class, js_flags],
                          capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0, proc.stderr
    js_blanks = set(json.loads(proc.stdout))

    rx = re_mod.compile(py_class)
    py_blanks = {cp for cp in range(0x110000)
                 if not 0xD800 <= cp <= 0xDFFF and not rx.search(chr(cp))}

    assert len(BLANK_CODEPOINTS) == 4259, len(BLANK_CODEPOINTS)
    assert js_blanks == BLANK_CODEPOINTS, sorted(BLANK_CODEPOINTS ^ js_blanks)
    assert py_blanks == BLANK_CODEPOINTS, sorted(BLANK_CODEPOINTS ^ py_blanks)


#: The 22 explicit ranges of the ruling of 2026-12-06 (ORCH-908) by their
#: bounds, the source of the note the around-one-letter case plays.
EDGE_RANGES = (
    (0x0000, 0x0020), (0x007F, 0x00A0), (0x00AD, 0x00AD), (0x034F, 0x034F),
    (0x061C, 0x061C), (0x115F, 0x1160), (0x1680, 0x1680), (0x17B4, 0x17B5),
    (0x180B, 0x180F), (0x2000, 0x200F), (0x2028, 0x202F), (0x205F, 0x206F),
    (0x2800, 0x2800), (0x3000, 0x3000), (0x3164, 0x3164), (0xFE00, 0xFE0F),
    (0xFEFF, 0xFEFF), (0xFFA0, 0xFFA0), (0xFFF0, 0xFFF8), (0x1BCA0, 0x1BCA3),
    (0x1D173, 0x1D17A), (0xE0000, 0xE0FFF),
)


def test_the_around_one_letter_case_holds_the_class_edges():
    """The case l27-sentence-around-one-letter-not-blocking really plays what
    its `about` says: the first and the last code point of each of the 22
    ruled blank ranges, on both sides of one letter (its reproduction was
    once eleven blanks before the letter and none after, weaker than its
    name). The note is the same string in the input and in the expected
    advisory's fell_note, its only non-blank is the letter, and the ranges
    here are the ruled class itself."""
    covered = set()
    edges = ""
    for lo, hi in EDGE_RANGES:
        covered.update(range(lo, hi + 1))
        for cp in dict.fromkeys((lo, hi)):
            assert cp in BLANK_CODEPOINTS, hex(cp)
            edges += chr(cp)
    assert covered == set(BLANK_CODEPOINTS), "the ranges here are not the ruled class"
    note = edges + "x" + edges

    case = json.loads((CASES / "l27-sentence-around-one-letter-not-blocking.json")
                      .read_text(encoding="utf-8"))
    played = case["input"]["passes"][1]["review"]["claim_checks"][0]["note"]
    assert played == note, "the case's note is not the class's edges around one letter"
    assert case["expect"]["verdict"]["advisory"][0]["fell_note"] == played
    assert [c for c in played if ord(c) not in BLANK_CODEPOINTS] == ["x"]

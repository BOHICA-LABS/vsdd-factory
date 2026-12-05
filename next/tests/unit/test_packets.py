"""The decision packets (plan survey-2.md 3.6, section 7; D7, VSA-09,
D33-21). Rendering reads the project's records; only ``open_decision``
writes."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from . import story_progress, story_ready
from .story_ready import make_project as make_story_project

from vsdd.state.packets import open_decision, render

STORY = story_progress.STORY
CYCLE = story_progress.CYCLE

_ROW_BASE = {"kind": "finding", "id": f"finding.{STORY}", "reason": "",
             "summary": "the review loop ended blocked at the cap",
             "detail": "the review verdict is blocked: cap", "open": True}


def _row(**kw):
    return {**_ROW_BASE, **kw}


def _ready(tmp_path):
    root = make_story_project(tmp_path)
    key = story_ready.write_caller(root)
    environ = {"HOME": str(Path(root).parent), "VSDD_CALLER": key}
    code, out, err = story_ready.run_vsdd(
        root, "survey", "story", "--subject", STORY, "--json", environ=environ
    )
    assert code == 0, err
    return root, json.loads(out)["run_id"]


def test_render_each_kind_within_cap(tmp_path, monkeypatch):
    """Fat evidence is cut ("and N more"): the packet stays under 11,000 bytes
    and the summary under 160 characters, for every kind."""
    root, _run = _ready(tmp_path)
    fat = [{"key": f"F-{n:04d}", "severity": "high",
            "location": {"path": f"src/mod_{n}.py", "line_start": n},
            "message": "x" * 300} for n in range(400)]
    from vsdd.state import verdicts

    monkeypatch.setattr(verdicts, "public_verdict", lambda project, subject: {
        "blocking": fat, "coverage_missing": [f"AC-{n}" for n in range(50)],
        "advisory": [], "dismissed": [], "deferred": [],
    })
    for kind, row in (
        ("finding", _row()),
        ("spec-gap", _row(kind="spec-gap", id=f"spec-gap.{STORY}",
                          detail="a step reported the gap")),
        ("blocked", _row(kind="blocked", id=f"blocked.{STORY}", reason="reviewer",
                         summary="a reviewer returned blocked",
                         detail="the review verdict is blocked: reviewer_blocked")),
        ("blocked", _row(kind="blocked", id=f"blocked.{STORY}", reason="stuck",
                         summary="2 runs without progress",
                         detail="2 runs without progress")),
    ):
        summary, packet = render(row["kind"], STORY, row, root=root)
        assert len(summary) <= 160, kind
        assert len(packet.encode("utf-8")) <= 11_000, kind
        assert "## How to decide" in packet
        assert "vsdd decide" in packet
        assert "## The evidence" in packet


def test_render_finding_lists_choices_and_waived(tmp_path, monkeypatch):
    root, _run = _ready(tmp_path)
    story_progress.decision_open(root, "finding")
    story_progress.decide(root, f"finding.{STORY}", "waive", values=[("key", "F-1")],
                          note="accepted")
    monkeypatch.setattr(
        "vsdd.state.verdicts.public_verdict",
        lambda project, subject: {
            "blocking": [{"key": "F-2", "severity": "high",
                          "location": {"path": "src/a.py", "line_start": 3}}],
            "coverage_missing": ["AC-1"], "advisory": [], "dismissed": [],
            "deferred": [],
        },
    )
    _summary, packet = render("finding", STORY, _row(), root=root)
    assert "F-2 [high] at src/a.py:3" in packet
    assert "Uncovered items: AC-1" in packet
    # D7: opening the finding again replaces the waived keys, so they are named.
    assert "Waived before (repeat them to keep them): F-1" in packet
    assert "waive key=<value> [key=<value> ...]" in packet
    assert "waive-coverage item=<value> [item=<value> ...]" in packet
    assert "direct -- <note>" in packet
    assert "descope" in packet


def test_open_decision_writes_record_packet_and_event(tmp_path):
    root, run_id = _ready(tmp_path)
    record = open_decision(root, cycle=CYCLE, story=STORY, decision=_row(), run=run_id)
    assert record["status"] == "open" and record["id"] == f"finding.{STORY}"
    from vsdd.state.decisions import decision_read

    stored = decision_read(root, f"finding.{STORY}@{CYCLE}")
    assert stored is not None
    packet_path = root / ".factory" / "cycles" / CYCLE / "decisions" / f"finding.{STORY}.md"
    assert packet_path.is_file()
    assert "## How to decide" in packet_path.read_text(encoding="utf-8")
    events = (root / ".factory" / "local" / "events").rglob("*.jsonl")
    found = [line for path in events for line in path.read_text(encoding="utf-8").splitlines()]
    assert any('"decision.opened"' in line and f"finding.{STORY}" in line
               for line in found)


def test_reopened_finding_lists_earlier_waivers(tmp_path):
    """D7: opening `finding.<s>` again lists the keys waived before, because
    the new record replaces them."""
    root, run_id = _ready(tmp_path)
    story_progress.decision_open(root, "finding")
    story_progress.decide(root, f"finding.{STORY}", "waive", values=[("key", "F-9")],
                          note="accepted earlier")
    open_decision(root, cycle=CYCLE, story=STORY, decision=_row(), run=run_id)
    packet = (root / ".factory" / "cycles" / CYCLE / "decisions" / f"finding.{STORY}.md").read_text(
        encoding="utf-8"
    )
    assert "F-9" in packet


def test_stuck_packet_names_delivery(tmp_path):
    """VSA-09 and D33-21: the stuck packet carries the position, the failing
    gate lines, and the last delivery state with its detail and
    needs_person — the paths relative to the project root, the gate error's
    job-log path included (finding S4R-survey-2-7)."""
    root, run_id = _ready(tmp_path)
    head = story_progress.head(root)
    story_progress.step(
        root, run_id, "implement",
        gates=[story_progress.gate_entry("green", head, passed=False,
                                         failures=[f"{root}/.factory/local/jobs/x.log: "
                                                   "the suite would not start"])],
    )
    story_progress.delivery(
        root, state="refused", sha=head, run=run_id,
        detail=f"the merge was refused at {root}/.worktrees/_integration",
        needs_person="protected_path",
    )
    row = _row(kind="blocked", id=f"blocked.{STORY}", reason="stuck",
               summary="2 runs without progress", detail="2 runs without progress")
    _summary, packet = render("blocked", STORY, row, root=root)
    assert "Last delivery state: refused." in packet
    assert "A person is needed: protected_path." in packet
    assert "the merge was refused at .worktrees/_integration" in packet
    assert str(root) not in packet  # D33-21: no machine-local absolute path
    assert (f"green at {head[:12]}: .factory/local/jobs/x.log: "
            "the suite would not start") in packet
    assert "Position:" in packet


def test_choices_follow_the_reason(tmp_path):
    """A blocked packet offers only the choices its reason allows, since
    settle_decision refuses the rest (finding S4R-survey-2-6): `skip` belongs
    to an environment check alone, and every line offered settles."""
    root, run_id = _ready(tmp_path)

    def packet_for(reason):
        row = _row(kind="blocked", id=f"blocked.{STORY}", reason=reason,
                   summary="the story cannot continue", detail=f"the cause: {reason}")
        return render("blocked", STORY, row, root=root)[1]

    stuck = packet_for("stuck")
    assert f"vsdd decide blocked.{STORY} retry" in stuck
    assert f"vsdd decide blocked.{STORY} skip" not in stuck

    environment = packet_for("environment")
    # ORCH-206: `skip` is listed only for a blocked step the script may
    # leave out — the decision's own `skips` mark — and no step of the base
    # is marked, so the packet lists it for no blocked decision and
    # settle_decision refuses it with the packet's own words.
    assert f"vsdd decide blocked.{STORY} skip" not in environment

    from vsdd.state.decisions import decision_open, settle_decision
    from vsdd.state.store import DecisionRefused

    decision_open(root, cycle=CYCLE, kind="blocked", subject=STORY,
                  reason="environment", packet=environment)
    with pytest.raises(DecisionRefused):
        settle_decision(root, f"blocked.{STORY}@{CYCLE}", "skip", [],
                        "the clock drifted", "sess-packet")
    marked = _row(kind="blocked", id=f"blocked.{STORY}", reason="environment",
                  summary="the story cannot continue",
                  detail="the cause: environment")
    marked["skips"] = True
    listed = render("blocked", STORY, marked, root=root)[1]
    assert f"vsdd decide blocked.{STORY} skip" in listed
    decision_open(root, cycle=CYCLE, kind="blocked", subject=STORY,
                  reason="environment", packet=listed, skips=True)
    settled = settle_decision(root, f"blocked.{STORY}@{CYCLE}", "skip", [],
                              "the clock drifted", "sess-packet")
    assert settled["status"] == "approved"

    decision_open(root, cycle=CYCLE, kind="blocked", subject=STORY,
                  reason="stuck", packet=stuck)
    with pytest.raises(DecisionRefused):
        settle_decision(root, f"blocked.{STORY}@{CYCLE}", "skip", [], "", "sess-packet")


def test_render_clips_a_single_fat_line(tmp_path, monkeypatch):
    """One evidence line longer than the whole budget is clipped: the packet
    stays under the cap instead of driving decision_open into over_cap
    (finding S4R-survey-2-10)."""
    root, _run = _ready(tmp_path)
    from vsdd.state import verdicts

    fat_path = "src/" + "y" * 40_000
    monkeypatch.setattr(verdicts, "public_verdict", lambda project, subject: {
        "blocking": [{"key": "F-1", "severity": "high",
                      "location": {"path": fat_path, "line_start": 1}}],
        "coverage_missing": [], "advisory": [], "dismissed": [], "deferred": [],
    })
    _summary, packet = render("finding", STORY, _row(), root=root)
    assert len(packet.encode("utf-8")) <= 11_000
    # ORCH-285: the fat word keeps its start — the cut falls at the cap
    # itself (a 40,000-character path is one word; the last space lies far
    # outside the 80-character window), so the finding's mark and the path's
    # start are both in the packet, the line ending with the named cut.
    assert "F-1 [high]" in packet and "yy" in packet
    line = next(line for line in packet.splitlines() if line.startswith("- F-1 "))
    assert line.endswith(" …"), line

    # The spec-gap fallback line (a step's reason) is clipped the same way.
    row = _row(kind="spec-gap", id=f"spec-gap.{STORY}", detail="z" * 40_000)
    _summary, packet = render("spec-gap", STORY, row, root=root)
    assert len(packet.encode("utf-8")) <= 11_000
    assert packet.count("z") < 40_000


def test_clip_cuts_prose_at_a_word_inside_the_window():
    """ORCH-285: prose — a line whose last space lies inside the last 80
    characters before the cap — is cut at that word, never mid-word."""
    from vsdd.state.packets import _clip

    prose = "alpha beta gamma delta " * 200
    cut = _clip(prose)
    assert cut.endswith(" …")
    assert cut[:-2].rstrip().split()[-1] in ("alpha", "beta", "gamma", "delta")


def test_clip_cuts_a_fat_word_at_the_cap():
    """ORCH-285: a word longer than any sentence has no word boundary worth
    keeping — the mark alone is not the answer (the word cut of ORCH-166
    dropped everything after the last space): the cut falls at the cap, the
    name keeps its first 1,200 characters."""
    from vsdd.state.packets import _LINE_CAP, _clip, _cut_word

    fat = "- product/" + "a" * 1300 + "/BC-000.md"
    assert _clip(fat) == fat[:_LINE_CAP] + " …"
    assert _cut_word("y" * 900, 600) == "y" * 600


def test_clip_bytes_ends_with_a_whole_word():
    """fix-packet-sections-C2-1: the byte cut falls back to the last space of
    the cut when the cut ends inside a word, so a multi-word and a
    multi-byte line over the cap each end with a whole word and the named
    cut — never a mid-word fragment."""
    from vsdd.state.packets import _LINE_BYTES, _clip_bytes

    prose = ("alpha beta gamma delta " * 200).strip()
    assert _bytes(prose) > _LINE_BYTES
    cut = _clip_bytes(prose)
    assert cut.endswith(" …")
    assert cut[:-2].rstrip().split()[-1] in ("alpha", "beta", "gamma", "delta"), cut

    accented = "ó " * 800  # two bytes a character plus the space
    assert _bytes(accented) > _LINE_BYTES
    cut = _clip_bytes(accented)
    assert cut.endswith(" …")
    assert cut[-3] == "ó", cut  # the last word stands whole


def _bytes(text: str) -> int:
    return len(text.encode("utf-8"))


def test_fit_drops_lines_when_five_clipped_cross_the_budget(tmp_path, monkeypatch):
    """The list cut proper (finding S4R-survey-2-9): five evidence lines, each
    within the line cap, still cross 11,000 bytes when they are multi-byte —
    the fit drops a line, names the rest with "(and N more)", and the decide
    lines survive."""
    root, _run = _ready(tmp_path)
    fat = "ó" * 1_100  # two bytes a character: 1,100 characters, 2,200 bytes
    from vsdd.state import verdicts

    monkeypatch.setattr(verdicts, "public_verdict", lambda project, subject: {
        "blocking": [
            {"key": f"F-{n}", "severity": "high",
             "location": {"path": fat, "line_start": n}} for n in range(10)
        ],
        "coverage_missing": [], "advisory": [], "dismissed": [], "deferred": [],
    })
    _summary, packet = render("finding", STORY, _row(), root=root)
    shown = [line for line in packet.splitlines() if line.startswith("- F-")]
    assert len(shown) < 5, "the fit must drop a line, not serve all five"
    assert "(and 7 more)" in packet  # the review-show line of ORCH-560 is evidence too, the fit drops it first

    assert len(packet.encode("utf-8")) <= 11_000
    assert "## How to decide" in packet
    assert "vsdd decide" in packet


def test_stuck_packet_keeps_decide_lines_within_budget(tmp_path):
    """Finding S4R-survey-2-C1-1: a stuck packet whose gate lines and delivery
    fields are multi-byte and closure-sized stays within the budget with the
    head and the decide lines whole — the fit never eats '## How to decide'."""
    root, run_id = _ready(tmp_path)
    head = story_progress.head(root)
    # 400 characters is the record schema's cap on one failure line; four
    # bytes a character make it 1,600 bytes — five lines cross the budget.
    story_progress.step(
        root, run_id, "implement",
        gates=[
            story_progress.gate_entry("green", head, passed=False,
                                      failures=["𝕩" * 399 + str(n)])
            for n in range(5)
        ],
    )
    story_progress.delivery(
        root, state="refused", sha=head, run=run_id,
        detail="拒" * 1_300,
        needs_person="人" * 1_300,
    )
    row = _row(kind="blocked", id=f"blocked.{STORY}", reason="stuck",
               summary="2 runs without progress",
               detail="𝕩" * 400)  # 400 four-byte characters: a 1,600-byte evidence line
    _summary, packet = render("blocked", STORY, row, root=root)
    assert len(packet.encode("utf-8")) <= 11_000
    assert "## How to decide" in packet
    assert f"vsdd decide blocked.{STORY}" in packet
    assert "Position:" in packet  # the head of the stuck block survives
    assert "Failing gates:" in packet
    assert f"green at {head[:12]}" in packet  # at least one gate line too
    assert "Last delivery state: refused." in packet
    # S4R-survey-2-C1-1: every choice line whole, by its verb — a tail clip
    # that eats any of the three decide lines must fail this test.
    for verb in ("retry [-- note]", "direct -- <note>", "descope [-- note]"):
        assert f"vsdd decide blocked.{STORY} {verb}" in packet
    # And the byte clip of the delivery detail is held: the line the packet
    # shows is the clip's 1,200 bytes, the marker and the label besides.
    for line in packet.splitlines():
        if line.startswith("Delivery said:"):
            assert len(line.encode("utf-8")) <= 1_220, line
            break
    else:
        raise AssertionError("the 'Delivery said:' line is missing")


def test_stuck_delivery_detail_scrubbed_before_clipped(tmp_path):
    """Finding S4R-survey-2-C2-1: the delivery detail and needs_person are
    scrubbed of machine paths before their byte clip, so a cut landing inside
    the project root's path cannot leave a fragment of an absolute path of
    this machine in the tracked packet (D33-21)."""
    root, run_id = _ready(tmp_path)
    head = story_progress.head(root)
    # Multi-byte text first, so the 1,200-byte cut falls inside the root's
    # path: clip-then-scrub would leave a prefix _scrub no longer matches.
    # Both fields carry it: the detail, and needs_person the same shape.
    story_progress.delivery(
        root, state="refused", sha=head, run=run_id,
        detail="拒" * 375 + " at " + str(root) + "/.worktrees/_integration",
        needs_person="独" * 375 + " at " + str(root) + "/.factory",
    )
    row = _row(kind="blocked", id=f"blocked.{STORY}", reason="stuck",
               summary="2 runs without progress", detail="2 runs without progress")
    _summary, packet = render("blocked", STORY, row, root=root)
    assert str(root)[:20] not in packet  # no fragment of the absolute path
    assert ".worktrees/_integration" in packet  # the scrubbed relative form
    assert "Delivery said:" in packet
    for line in packet.splitlines():
        if line.startswith("A person is needed:"):
            assert ".factory" in line or line.endswith("….")  # scrubbed, or the clip marker
            break
    else:
        raise AssertionError("the 'A person is needed:' line is missing")

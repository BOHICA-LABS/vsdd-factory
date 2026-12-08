"""ORCH-771 (round co-final-product-267): the change log of a release named
a descoped story as delivered and omitted a frame's child story that was
delivered. The ruling (the orchestrating session, 19:14 on 2026-12-07):
``gates.release_files.stories`` lists a story when its delivery record says
merged and never among the delivered when its closure carries ``descoped``;
a descoped story with no recorded merge is named apart, after the delivered
ones, ``- descoped: <title> (<id>)``; the closure of a frame's child story
stays the frame's — the reader reads the delivery record alone. Until the
frame's checkpoint closes it, the child's own closure record stays open;
``vsdd status`` (delivered), ``vsdd list`` (done) and coverage (the
contract implemented) already read the story as delivered — measured on
the round's base and on its mark; no limit of 1.0 is named for it
(ORCH-1449).

Red on the base 579abd1b: the frame's child (state open, position ready,
``delivery.state`` merged) was omitted, and the descoped story with no
recorded merge was silent where the ruling names it apart. Measured there
with the probe of the round: the base answered one line of three shapes
(delivered, descoped, frame's child) and the fix answers three.
"""

from __future__ import annotations

import io
import json
from pathlib import Path
from types import SimpleNamespace

from tests.unit import delivery_fixtures as dfx
from tests.unit import release_project as rp
from tests.unit import story_ready
from tests.unit import survey_build_project as sbp

STORY = sbp.STORY                      # S-9.01
OTHER = "S-9.02"
THIRD = "S-9.03"
CYCLE = sbp.CYCLE
C1 = "BC-1.00.001"
WAVE = "W-01"

#: The record of a merge the delivery writes (state merged beside a sha or
#: a merged pull request); a frame's child carries it beside an open closure.
MERGED_LOCAL = {"state": "merged", "merged_sha": "b" * 12}
MERGED_PR = {"state": "merged", "merged_sha": "c" * 12,
             "pr": "https://example.invalid/acme/tally/pull/9"}


def _world(tmp_path, name) -> Path:
    """The survey-build project the landed release worlds start from: the
    sample story admitted beside its contract, a wave planned."""
    root = sbp.make(tmp_path / name)
    rp.write_contract(SimpleNamespace(root=root, cycle=CYCLE), C1)
    sbp.plan_waves(root, {WAVE: [STORY]})
    sbp.admit(root)
    return root


def _story(root, story: str) -> None:
    """A second or third story of the cycle: the sample's file copied, its
    contract ties cut, admitted (the landed tests' way)."""
    from tests.unit.story_ready import _story_file

    _story_file(root, story, cycle=CYCLE)
    sbp.admit(root, CYCLE, story)
    path = next((root / ".factory" / "stories").glob(f"*/{story}.md"))
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace(f"contracts: [{C1}]", "contracts: []")
                    .replace(f"### AC-1 ({C1})", "### AC-1"), encoding="utf-8")


def _descoped(root, story: str, cycle: str = CYCLE, *, mark: str = "") -> None:
    """The mark the survey's descope writes (state/surveys/units.py) — the
    closure closed with the mark, nothing merged. The mark is the decision's
    qualified id: ``blocked.<story>@<cycle>`` beside the forms the shipped
    writers leave as well (ORCH-1506), ``merge.<story>@<cycle>``,
    ``spec-gap.<story>@<cycle>`` and the frame's
    ``blocked.<frame workflow>@<cycle>``."""
    from vsdd.state.cycles import closure_update

    closure_update(root, cycle, "story", story,
                   lambda record: record.update({"descoped": mark or f"blocked.{story}@{cycle}",
                                                 "state": "closed",
                                                 "closed": "2026-12-05T22:00:00Z"}))


def _frame_child(root, story: str, delivery: dict) -> None:
    """A frame's child story delivered: the closure the frame's unit leaves
    after the delivery — state open, position ready, stages empty, the
    delivery record merged. No shipped command writes it; the frame's unit
    does (ORCH-771's part b)."""
    from vsdd.state.cycles import closure_update

    def mutate(record: dict) -> None:
        record["position"] = "ready"
        record["stages"] = {}
        delivery_keys = record.setdefault("delivery", {})
        delivery_keys.update(delivery)

    closure_update(root, CYCLE, "story", story, mutate)


def test_the_entry_world_delivered_descoped_and_a_frames_child(tmp_path):
    """The entry's world: one delivered story, one descoped, one verify's
    fix story merged with its closure open. The change log lists the first
    and the third as delivered and the second apart — the base omitted the
    third and said nothing of the second."""
    root = _world(tmp_path, "entry")
    _story(root, OTHER)
    _story(root, THIRD)
    sbp.deliver(root, CYCLE, STORY, merged_sha="a" * 12)
    _descoped(root, OTHER)
    _frame_child(root, THIRD, dict(MERGED_LOCAL))
    from vsdd.gates import release_files

    assert release_files.stories(root, CYCLE) == [
        "- Sample story (S-9.01)",
        "- Sample story (S-9.03)",
        "- descoped: Sample story (S-9.02)",
    ]


def test_the_delivery_record_roads_the_reader_reads(tmp_path):
    """The reader reads the delivery record: ``state`` ``merged`` beside a
    ``merged_sha`` (the local road, and the pr road that holds its sha
    beside the link) lists the story. The one definition of a recorded
    merge (ORCH-1450) is the stricter one: a merged pull request's link
    alone, no ``merged_sha`` beside it, is no recorded merge, and the
    pr-no-sha road's story takes no delivered line; a delivery that waits,
    a record that says merged with no merge recorded beside it, and a state
    that is not merged with the sha standing do not list it either."""
    from vsdd.gates import release_files

    def one(name, delivery, **extra):
        root = _world(tmp_path, name)
        _frame_child(root, STORY, dict(delivery, **extra))
        return release_files.stories(root, CYCLE)

    assert one("road-local", MERGED_LOCAL) == ["- Sample story (S-9.01)"]
    assert one("road-pr", MERGED_PR) == ["- Sample story (S-9.01)"]
    assert one("road-pr-no-sha",
               {"state": "merged",
                "pr": "https://example.invalid/acme/tally/pull/7"}) == []
    assert one("road-waiting", {"state": "awaiting_merge",
                                "needs_person": "configured"}) == []
    assert one("road-bare", {"state": "merged"}) == []
    assert one("road-stopped-with-a-sha", {"state": "ci_failed",
                                           "merged_sha": "d" * 12}) == []


def _repo(root: Path, story: str, member: str) -> None:
    """The story's ``repo`` frontmatter at a hub: the member's name (P9)."""
    path = next((root / ".factory" / "stories").glob(f"*/{story}.md"))
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("---\n", f"---\nrepo: {member}\n", 1),
                    encoding="utf-8")


def test_the_hub_repo_filter_holds_for_the_apart_lines(tmp_path):
    """At a hub the apart lines read the same ``repo`` frontmatter the
    delivered lines do (RESOLUTIONS-hub.md P9): a member's change log names
    the descoped stories whose ``repo`` is that member, and no other
    member's descoped story."""
    from vsdd.gates import release_files

    root = _world(tmp_path, "hub-not-ours")
    _descoped(root, STORY)
    _repo(root, STORY, "m2")
    assert release_files.stories(root, CYCLE, repo="m1") == []

    root = _world(tmp_path, "hub-ours")
    _descoped(root, STORY)
    _repo(root, STORY, "m1")
    assert release_files.stories(root, CYCLE, repo="m1") == [
        "- descoped: Sample story (S-9.01)",
    ]


def test_a_descoped_story_with_no_recorded_merge_stands_apart(tmp_path):
    """A descoped story, nothing merged, is named apart and never among the
    delivered — whatever its position reads: the closure closed with the
    mark, and the position-delivered shape with no merge behind it (no
    shipped command writes that position without the merge)."""
    from vsdd.gates import release_files

    root = _world(tmp_path, "apart-closed")
    _descoped(root, STORY)
    _story(root, OTHER)
    sbp.deliver(root, CYCLE, OTHER, merged_sha="a" * 12)
    assert release_files.stories(root, CYCLE) == [
        "- Sample story (S-9.02)",
        "- descoped: Sample story (S-9.01)",
    ]

    root = _world(tmp_path, "apart-position")
    _descoped(root, STORY)
    from vsdd.state.cycles import closure_update

    closure_update(root, CYCLE, "story", STORY,
                   lambda record: record.update({"position": "delivered"}))
    _story(root, OTHER)
    sbp.deliver(root, CYCLE, OTHER, merged_sha="a" * 12)
    assert release_files.stories(root, CYCLE) == [
        "- Sample story (S-9.02)",
        "- descoped: Sample story (S-9.01)",
    ]


def test_a_descoped_story_whose_merge_is_recorded_keeps_its_line(tmp_path):
    """A closure that carries the mark and a recorded merge is said as the
    reader finds it: the line the base gave the story stands among the
    delivered, and no apart line is added beside it (a merged delivery
    wins; the commit is in the release)."""
    root = _world(tmp_path, "apart-merged")
    _descoped(root, STORY)
    from vsdd.state.cycles import closure_update

    closure_update(root, CYCLE, "story", STORY,
                   lambda record: record.update({"position": "delivered",
                                                 "delivery": dict(MERGED_LOCAL)}))
    _story(root, OTHER)
    sbp.deliver(root, CYCLE, OTHER, merged_sha="a" * 12)
    from vsdd.gates import release_files

    assert release_files.stories(root, CYCLE) == [
        "- Sample story (S-9.01)",
        "- Sample story (S-9.02)",
    ]


def test_a_cycle_without_a_descoped_story_or_a_frame_child_is_the_bases(tmp_path):
    """The bound: a cycle with no descoped story and no frame's child story
    answers the base's lines, byte for byte — one delivered line a story,
    in the closures' path order, and nothing after them."""
    root = _world(tmp_path, "plain")
    _story(root, OTHER)
    sbp.deliver(root, CYCLE, STORY, merged_sha="a" * 12)
    sbp.deliver(root, CYCLE, OTHER, merged_sha="b" * 12)
    from vsdd.gates import release_files

    assert release_files.stories(root, CYCLE) == [
        "- Sample story (S-9.01)",
        "- Sample story (S-9.02)",
    ]


def test_a_played_cycle_the_real_delivery_the_mark_and_the_frame_child(tmp_path):
    """The entry's world played: the delivered story delivered through the
    real ``vsdd story deliver`` (the shipped command, whose merged record
    the reader reads), the mark and the frame's child written the way the
    survey's descope and the frame's unit write them. The story artifacts of
    the two hand-written closures do not stand, so their titles fall back to
    the id, as the delivery's own title read gives."""
    ns = dfx.deliverable(tmp_path)
    _descoped(ns.root, OTHER)
    _frame_child(ns.root, THIRD, dict(MERGED_LOCAL))
    out, err = io.StringIO(), io.StringIO()
    from vsdd.cli import dispatch

    code = dispatch.main(["-C", str(ns.root), "story", "deliver", "--story", ns.story,
                          "--run", ns.run, "--json"],
                         stdout=out, stderr=err, stdin_tty=True, cwd=str(ns.root),
                         environ={"HOME": str(tmp_path),
                                  "VSDD_CALLER": story_ready.write_caller(ns.root)})
    raw = out.getvalue()
    payload = json.loads(raw) if raw.strip() else {}
    assert code == 0 and payload.get("ok") is True and payload.get("state") == "merged", \
        (code, payload, err.getvalue()[-300:])
    from vsdd.gates import release_files

    assert release_files.stories(ns.root, ns.cycle) == [
        "- Sample story (S-9.01)",
        "- S-9.03 (S-9.03)",
        "- descoped: S-9.02 (S-9.02)",
    ]


def test_only_a_state_that_says_merged_lists_a_story_whatever_stands_beside_it(tmp_path):
    """co-final-product-267-C2-1: the state check of the delivery-record arm
    under one rule. For every delivery state the shipped writers write
    (``delivery/checks.py`` and ``delivery/governed.py``) and for every merge
    record (none, a ``merged_sha``, a pull request's link, both), a frame's
    child story is listed if and only if the state says merged and a
    ``merged_sha`` stands beside it — the one definition of a recorded merge
    (ORCH-1450): a pull request's link alone is no recorded merge, and a
    record that names no state is no merge either.
    The shipped waiting road is among them: a
    pull-request delivery that waits carries its link beside the wait
    (``delivery/pr.py`` writes ``pr`` into the closure's delivery as soon as
    the pull request stands), and the link is no merge. A state check
    widened to another of these shipped states lists a story that was not
    merged."""
    from vsdd.delivery import checks, governed
    from vsdd.gates import release_files
    from vsdd.state.cycles import closure_update

    root = _world(tmp_path, "states")
    link = "https://example.invalid/acme/tally/pull/11"
    states = (checks.MERGED, checks.REFUSED, checks.CHECKOUT_DIRTY, checks.REVIEW_STALE,
              checks.CONFLICT, checks.CI_FAILED, checks.QUEUED, governed.AWAITING_MERGE)
    records = ({}, {"merged_sha": "f" * 12}, {"pr": link},
               {"merged_sha": "f" * 12, "pr": link})
    assert len(set(states)) == 8

    def lines(delivery):
        def mutate(record: dict) -> None:
            record["position"] = "ready"
            record["stages"] = {}
            record["delivery"] = dict(delivery)

        closure_update(root, CYCLE, "story", STORY, mutate)
        return release_files.stories(root, CYCLE)

    for state in states:
        for merge in records:
            want = (["- Sample story (S-9.01)"]
                    if state == checks.MERGED and merge.get("merged_sha") else [])
            assert lines(dict(merge, state=state)) == want, (state, merge)
    # a record that names no state says nothing of a merge, whatever stands beside it
    for merge in records[1:]:
        assert lines(dict(merge)) == [], merge
        assert lines(dict(merge, state="")) == [], merge
    # the shipped waiting road with four of the keys its record carries: the
    # state, the link, the wait's kind and the reviewed head; a real record
    # holds more beside them (pushed, patch_id, dependencies, detail, run,
    # at, branch, base, and rebased and hand_commits where they arose): the
    # next test plays the whole shape
    assert lines({"state": governed.AWAITING_MERGE, "pr": link,
                  "needs_person": "configured", "head": "e" * 40}) == []


def test_a_descoped_story_whose_pull_request_stood_open_takes_no_delivered_line(tmp_path):
    """co-final-product-267-C2-1, the second form (the reviewer's breaks E1
    and E2b): a pull request's link is no merge for a descoped story. A
    pull-request delivery writes ``pr`` into the closure's delivery as soon
    as the pull request stands (``delivery/pr.py``) and then waits or stops;
    a person rejects the story, and the survey's descope
    (``state/surveys/units.py``) closes the pull request and the closure
    with the mark — the delivery keeps its state and its link. For every
    state the shipped writers write, with the link beside it and no
    ``merged_sha`` (and with the reviewed head, as a wait's record carries
    it), the change log is the delivered cycle-mate's line and the descoped
    story named apart, by exact equality. The state merged is among them:
    no shipped writer writes it without its ``merged_sha``
    (``delivery/deliver.py::_remember_merged``), and for a descoped story
    the recorded merge is the ``merged_sha`` alone (the landed guard). A
    descope guard that reads the link as a recorded merge lists the story
    that was never merged among the delivered; an apart check that reads it
    so drops the story's apart line. The third record of each state is the
    whole shape the shipped writers leave in a delivery that was not merged
    (the third form, the reviewer's second look): beside the state, the
    link and the head, the push step's ``pushed`` (``delivery/pr.py``
    records it before the pull request is opened), the wait's ``patch_id``,
    ``dependencies``, ``detail`` and ``needs_person``, the outcome's ``run``
    and ``at``, the admission's ``branch`` and ``base``, the tool's
    ``rebased`` record (``delivery/pr.py``) and the ``hand_commits``
    (``delivery/branch.py``) — so a guard or an apart check that reads any
    one of those keys as a recorded merge fails here. The loop runs the
    descope mark in each form the shipped writers leave, beside
    ``blocked.<story>``, and its closures carry the stages a gated story
    holds (ORCH-1506): a guard or an apart check that counts the mark by
    its ``blocked.`` prefix, or reads the stages as a recorded merge, fails
    the exact equality here."""
    from vsdd.delivery import checks, governed
    from vsdd.gates import release_files
    from vsdd.state.cycles import closure_update

    link = "https://example.invalid/acme/tally/pull/12"
    states = (governed.AWAITING_MERGE, checks.CI_FAILED, checks.REFUSED, checks.CHECKOUT_DIRTY,
              checks.REVIEW_STALE, checks.CONFLICT, checks.QUEUED, checks.MERGED)
    assert len(set(states)) == 8
    # the descope mark in each form the shipped writers leave (ORCH-1506):
    # no reader of the product parses the mark, and a guard or an apart
    # check that counts only the marks beginning ``blocked.`` stays green
    # against one form alone
    marks = (f"blocked.{STORY}@{CYCLE}", f"merge.{STORY}@{CYCLE}",
             f"spec-gap.{STORY}@{CYCLE}", f"blocked.wave@{CYCLE}")
    assert len(set(marks)) == 4
    # the stages a gated story carries (state/checkpoint.py's write): a
    # guard that reads them as a recorded merge stays green while the
    # closures of the test hold none
    stages = {"green": {"state": "done", "sha": "e" * 40, "artifacts": [],
                        "at": "2026-12-06T00:00:00Z"}}
    root = _world(tmp_path, "descoped-pr")
    _story(root, OTHER)
    sbp.deliver(root, CYCLE, OTHER, merged_sha="a" * 12)
    for mark in marks:
        for state in states:
            whole = {"state": state, "pr": link, "head": "e" * 40, "pushed": "e" * 40,
                     "patch_id": "f" * 40,
                     "dependencies": ["pyproject.toml: requests==2.32.0"],
                     "detail": "the pull request waits for its checks",
                     "needs_person": "configured", "run": "run-1",
                     "at": "2026-12-06T00:00:00Z", "branch": "vsdd/c-1/S-9.01",
                     "base": "0abc123",
                     "rebased": {"from": "d" * 40, "to": "e" * 40, "built": True},
                     "hand_commits": [{"commit": "c" * 40, "author": "A Person"}]}
            assert len(whole) == 14 and all(whole.values()) and "merged_sha" not in whole
            for delivery in ({"state": state, "pr": link},
                             {"state": state, "pr": link, "head": "e" * 40}, whole):
                # the delivery's record first, then the mark as the descope writes it
                closure_update(root, CYCLE, "story", STORY,
                               lambda record, keys=delivery: record.update(
                                   {"delivery": dict(keys), "stages": stages}))
                _descoped(root, STORY, mark=mark)
                assert release_files.stories(root, CYCLE) == [
                    "- Sample story (S-9.02)",
                    "- descoped: Sample story (S-9.01)",
                ], (mark, state, delivery)


def test_a_descoped_story_whose_merged_sha_stands_beside_another_state_keeps_its_line(tmp_path):
    """ORCH-1450's second record: a recorded merge is a delivery that holds
    ``merged_sha``, whatever state the record carries beside it. No shipped
    writer leaves the record — ``delivery/deliver.py`` writes the state and
    the sha in one ``_remember_merged`` write, and the refused answer's
    ``_remember`` cannot fire for a record that holds a sha (the resumption
    goes straight to the cleanup, whose faults ``_cleanup`` answers as
    notes) — but the reader reads it one way: the descope guard asks the
    sha alone, so the descoped story's delivered line stands, and no apart
    line is added beside it. The state that is not merged does not list a
    story whose closure stands open (the stopped road of the roads test):
    the descope closed this closure, as the survey's descope does."""
    root = _world(tmp_path, "descoped-sha-other-state")
    _descoped(root, STORY)
    from vsdd.state.cycles import closure_update

    closure_update(root, CYCLE, "story", STORY,
                   lambda record: record.update({"delivery": {"state": "refused",
                                                              "merged_sha": "g" * 12}}))
    _story(root, OTHER)
    sbp.deliver(root, CYCLE, OTHER, merged_sha="a" * 12)
    from vsdd.gates import release_files

    assert release_files.stories(root, CYCLE) == [
        "- Sample story (S-9.01)",
        "- Sample story (S-9.02)",
    ]

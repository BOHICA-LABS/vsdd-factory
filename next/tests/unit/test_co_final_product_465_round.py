"""The round co-final-product-465: at a wave and at the verify the fix
story ``vsdd story new-fix`` writes for a round's blocking findings hands
that round's advisory findings over once, under a heading of their own
(``Advisory, fix where cheap``, one line ``<key> (<severity>): <title>`` a
finding), with no criterion and no claim owed -- ORCH-2356, the hand-over
half of ORCH-770 (the naming half, the release packet's earlier-pass block,
is round co-final-product-453's).

Worlds through the landed helpers: the verify world of
``test_co_final_product_453_round`` through the real command, and the
governed-delivery wave world of ``test_delivery_governed_newfix`` with the
verdict stood in (the one attribute the landed stand-in patches, here with
the advisory list filled). The measure on the base a3f89bf58 (2026-12-10,
played through the real command): the bodies of (i), (ii) and (iv) read
alike -- the blocking findings alone -- and (iii) writes no story. Held
here: (i) stays the base's byte for byte, (ii) and (iv) differ in the
heading and its lines alone, (iii) writes no story still, a walled advisory
finding prints its walled key and severity with the wall's words and
nothing of its own, and a later round's story lists no finding an earlier
fix story of the same cycle listed already."""

from __future__ import annotations

import json

from tests.unit import delivery_governed_fixtures as gf
from tests.unit import story_ready
from tests.unit import survey_build_project as sbp
from tests.unit import test_co_final_product_453_round as r453
from tests.unit.survey_plan_project import caller_key
# team_pair is the fixture the team writer's test is parametrized with,
# read from its one home (the shared conftest of tests/unit is gone,
# WR-team-handoff-C2-1: the re-import reads as a redefinition to ruff)
from tests.unit.test_team_handoff_support import team_pair  # noqa: F401
# the landed contracts-gate world of test_hub_run_gates, by that file's own
# builders, imported and never copied (the third pass, (P1)(b)(ii)):
# ``git_identity`` is autouse in every test file that imports it, so it
# stands before every test of this file too
from tests.unit.hub_run_project import (
    SESSION as HUB_SESSION,
    git_identity,  # noqa: F401
    vsdd as hub_vsdd,
)
from tests.unit.test_hub_run_gates import (
    _edit_api_contract,
    _json as hub_json,
    _run as hub_run,
)

WAVE = "W-01"


def _body_of(root, ident: str) -> str:
    """The story file's body: everything behind the frontmatter's closing
    fence."""
    text = gf.story_file(root, ident).read_text(encoding="utf-8")
    return text.split("---\n", 2)[2]


def _serve_verify_round(tmp_path, monkeypatch, pass_no, findings, run_box,
                        checks=None):
    """One verify pass stored into the landed world, its fix stories served
    through the real ``vsdd story new-fix``. ``run_box`` holds the run id of
    the first call; the cycle's one run serves every pass."""
    root = run_box.get("root") or r453._verify_world(tmp_path, monkeypatch)
    run_box["root"] = root
    run = run_box.get("run") or r453._open_run(root)
    run_box["run"] = run
    head = sbp.head_of(root)
    r453._store_verify_pass(root, run, "review-system", pass_no, findings,
                            checks=checks)
    r453._stand_rounds(monkeypatch, run,
                       [(n, head) for n in range(1, pass_no + 1)])
    code, out, err = sbp.vsdd(root, "story", "new-fix", "--verify",
                              "--round", str(pass_no), "--run", run, "--json",
                              key=caller_key(root))
    answer = json.loads(out) if out.strip() else {}
    assert code == 0 and answer.get("ok"), f"refused: {out} {err}"
    return root, answer


_BLOCKING = ("code:no-public-module", "high", "src/math.py", "VP-001")
_ADVISORY_ONE = ("code:msg-prefix", "medium", "src/message.py",
                 "Empty-sequence messages do not begin with the prefix")
_ADVISORY_TWO = ("code:nan-member", "medium", "src/nan.py",
                 "NaN member raises ValueError instead of propagating")


def _verify_finding(spec):
    key, severity, path, spec_ref = spec
    return r453._verify_finding(key, severity, path, spec_ref=spec_ref)


def _verify_advisory(spec):
    key, severity, path, title = spec
    return r453._verify_finding(key, severity, path, title=title)


# ----------------------------------------------------- the heading and its lines


def test_the_advisory_findings_stand_under_their_own_heading(
        tmp_path, monkeypatch):
    """ORCH-2356 at the verify: the fix story lists both advisory findings
    under ``Advisory, fix where cheap``, after the acceptance criteria, one
    line a finding, and carries criteria for the blocking finding alone."""
    run_box: dict = {}
    root, answer = _serve_verify_round(
        tmp_path, monkeypatch, 1,
        [_verify_finding(_BLOCKING), _verify_advisory(_ADVISORY_ONE),
         _verify_advisory(_ADVISORY_TWO)], run_box)
    assert [one["fixes"] for one in answer["units"]] == \
        [["code:no-public-module"]]
    body = _body_of(root, answer["units"][0]["id"])
    assert "## Advisory, fix where cheap" in body, body
    assert ("code:msg-prefix (medium): Empty-sequence messages do not begin "
            "with the prefix") in body
    assert ("code:nan-member (medium): NaN member raises ValueError instead "
            "of propagating") in body
    # the heading stands after the criteria, the red-gate one among them
    assert body.index("## Advisory, fix where cheap") > \
        body.index("A regression test keeps the defect")
    tail = body.split("## Advisory, fix where cheap", 1)[1]
    assert "### AC-" not in tail  # no criterion and no claim owed


def test_the_walled_advisory_prints_its_walled_key(tmp_path, monkeypatch):
    """ORCH-2356: a walled advisory finding beside a blocking one prints its
    walled key and its severity with the wall's line -- no title, no path,
    no quote of it stands in the story's body."""
    from vsdd.state import verdicts

    walled = r453._verify_finding("code:hidden", "medium",
                                  ".factory/holdout/scenarios/x.md",
                                  title="The hidden scenario finding")
    run_box: dict = {}
    root, answer = _serve_verify_round(
        tmp_path, monkeypatch, 1,
        [_verify_finding(_BLOCKING), _verify_advisory(_ADVISORY_ONE), walled],
        run_box)
    body = _body_of(root, answer["units"][0]["id"])
    assert "## Advisory, fix where cheap" in body, body
    assert (f"{verdicts.walled_key('code:hidden')} (medium): details are "
            "inside the holdout wall") in body
    assert "The hidden scenario finding" not in body
    assert "code:hidden" not in body
    assert ".factory/holdout" not in body
    # the clear advisory beside it is listed as itself
    assert ("code:msg-prefix (medium): Empty-sequence messages do not begin "
            "with the prefix") in body


def test_a_second_rounds_story_does_not_list_them_again(
        tmp_path, monkeypatch):
    """ORCH-2356, the hand-over happens once: a finding the first round's fix
    story lists under the heading is not listed by the second round's story,
    whose own fresh advisory finding still stands there."""
    run_box: dict = {}
    root, first = _serve_verify_round(
        tmp_path, monkeypatch, 1,
        [_verify_finding(_BLOCKING), _verify_advisory(_ADVISORY_ONE)],
        run_box)
    assert [one["fixes"] for one in first["units"]] == \
        [["code:no-public-module"]]

    # the first round's fix story is delivered, as a round's story is
    src = root / "src"
    src.mkdir(exist_ok=True)
    (src / "math.py").write_text("def mean(xs):\n"
                                 "    return sum(xs) / len(xs)\n",
                                 encoding="utf-8")
    r453._git(root, "add", "-A")
    r453._git(root, "commit", "-qm", "fix: the public module tally.stats "
              "stands")
    head1 = sbp.head_of(root)
    from vsdd.state.cycles import closure_update

    def delivered(record: dict) -> None:
        record.setdefault("delivery", {}).update({
            "state": "merged", "base": head1, "head": head1,
            "merged_sha": head1})

    closure_update(root, r453.SBP_CYCLE, "story",
                   first["units"][0]["id"], delivered)

    fresh = r453._verify_finding("code:blocker-two", "high", "src/other.py",
                                 spec_ref="VP-002")
    fresh_advisory = r453._verify_finding("code:fresh-medium", "medium",
                                          "src/fresh.py",
                                          title="The fresh advisory finding")
    # pass 2 raises code:msg-prefix again: the first round's fix story
    # handed it over, so its listing now would be a second hand-over
    raised_again = r453._verify_finding("code:msg-prefix", "medium",
                                        "src/message.py")
    _root, second = _serve_verify_round(
        tmp_path, monkeypatch, 2,
        [fresh, fresh_advisory, raised_again], run_box,
        checks=[{"key": "code:no-public-module", "outcome": "resolved",
                 "note": "delivered"}])
    assert [one["fixes"] for one in second["units"]] == \
        [["code:blocker-two"]]
    body = _body_of(root, second["units"][0]["id"])
    assert "## Advisory, fix where cheap" in body, body
    # the fresh advisory finding is handed over; the one the first round's
    # story carried is not listed again
    assert "code:fresh-medium (medium): The fresh advisory finding" in body
    assert "code:msg-prefix" not in body
    assert "code:nan-member" not in body


def test_the_body_without_advisories_is_the_bases(tmp_path, monkeypatch):
    """ORCH-2356's bound: a fix story for a round with no advisory finding
    is byte for byte the base's -- the whole body, as the measure of the
    base a3f89bf58 printed it on 2026-12-10."""
    run_box: dict = {}
    root, answer = _serve_verify_round(tmp_path, monkeypatch, 1,
                                       [_verify_finding(_BLOCKING)], run_box)
    body = _body_of(root, answer["units"][0]["id"])
    assert body == (
        "## Acceptance criteria\n"
        "\n"
        "### AC-1\n"
        "\n"
        "expected\n"
        "\n"
        "### AC-2\n"
        "\n"
        "A regression test keeps the defect of code:no-public-module fixed "
        "on the integration head.\n"
    )


# ------------------------------------------------------------------- the wave


def _wave_rebuilt(monkeypatch, *, blocking, advisory, walled=()):
    """The verdict stood in over the wave source with its advisory list
    filled: the one attribute the landed ``gf.rebuilt_with`` patches, here
    carrying the hand-over."""
    from vsdd.state import verdicts

    def rebuilt(project, subject, *, workflow="wave"):
        return {
            "verdict": {
                "perimeter": workflow, "subject": subject, "head": "0" * 40,
                "passes": 1, "outcome": "failed", "reason": "opened",
                "rounds_used": 1, "blocking": list(blocking),
                "advisory": list(advisory), "deferred": [], "dismissed": [],
                "coverage_missing": [],
            },
            "loops": [], "skipped": [], "chain": False, "passes_used": 1,
            "walled": list(walled), "problems": [],
        }

    monkeypatch.setattr(verdicts, "rebuilt", rebuilt)


def test_a_wave_lists_the_rounds_advisories(tmp_path, monkeypatch):
    """ORCH-2356 at a wave: the story lists the round's advisory findings
    under the heading, the criteria for the blocking finding alone."""
    blocking = gf.finding("wave:1:code:a")
    advisory = gf.finding("wave:1:code:m", severity="medium")
    _wave_rebuilt(monkeypatch, blocking=[blocking], advisory=[advisory])
    ns = story_ready.make_project(tmp_path)
    run = gf.make_run(ns, workflow="wave", subject=WAVE)
    from vsdd.delivery.newfix import new_fix

    answer = new_fix(ns, run_id=run, wave=WAVE, round_number=2)
    assert answer["ok"] and answer["error"] == "", answer
    assert [one["fixes"] for one in answer["units"]] == [["wave:1:code:a"]]
    body = _body_of(ns, answer["units"][0]["id"])
    assert "## Advisory, fix where cheap" in body, body
    assert "wave:1:code:m (medium): the defect wave:1:code:m" in body
    assert body.index("## Advisory, fix where cheap") > \
        body.index("A regression test keeps the defect")
    tail = body.split("## Advisory, fix where cheap", 1)[1]
    assert "### AC-" not in tail


def test_a_wave_with_advisories_alone_writes_no_story(tmp_path, monkeypatch):
    """ORCH-2356 at a wave: a round with advisory findings alone writes no
    fix story -- the loop converges, as the base's answer stands."""
    advisory = gf.finding("wave:1:code:m", severity="medium")
    _wave_rebuilt(monkeypatch, blocking=[], advisory=[advisory])
    ns = story_ready.make_project(tmp_path)
    run = gf.make_run(ns, workflow="wave", subject=WAVE)
    from vsdd.delivery.newfix import new_fix

    answer = new_fix(ns, run_id=run, wave=WAVE, round_number=2)
    assert answer["ok"] and answer["units"] == []


# ------------------------------------------ the two worlds of the confirmer
#
# The second pass of the unit: the advisory block is harmless to the
# blocking finding's story by construction. The two worlds are the round
# confirmer's, to the letter of its probe: (W1) one advisory title that
# cites a file and a line, matching the story kind's forbid pattern;
# (W2) ninety low advisory findings with long titles, over the kind's size
# cap together. Each is asked at the verify through the real command and at
# a wave through ``new_fix`` with the verdict stood in.

_BASE_BODY = (
    "## Acceptance criteria\n"
    "\n"
    "### AC-1\n"
    "\n"
    "expected\n"
    "\n"
    "### AC-2\n"
    "\n"
    "A regression test keeps the defect of code:no-public-module fixed "
    "on the integration head.\n"
)
CITED = "The message built at src/message.py:14 lacks the prefix"
#: The wave's body of (i): what ``_body`` writes for the blocking finding
#: ``wave:1:code:a`` alone -- the kept cell w-i (162 bytes, sha256 read in
#: the kept play on the second pass's mark), its criterion the finding's
#: ``expected`` and its red-gate criterion the wave's group.
_WAVE_I_BODY = (
    "## Acceptance criteria\n"
    "\n"
    "### AC-1\n"
    "\n"
    "the proof of wave:1:code:a passes\n"
    "\n"
    "### AC-2\n"
    "\n"
    "A regression test keeps the defect of wave:1:code:a fixed on the "
    "integration head.\n"
)
_LONG = ("A low finding whose title is near the schema's cap of one hundred "
         "and sixty characters, as a reviewer writes it " + "x" * 40)


def _w1_world():
    return [("code:msg-prefix", "medium", "src/message.py", CITED)]


def _ninety_world():
    return [(f"code:src/module_{n:03d}.py:function_name_{n:03d}", "low",
             f"src/module_{n:03d}.py", _LONG) for n in range(90)]


def _listed_keys(body: str) -> list:
    assert "## Advisory, fix where cheap" in body, body
    section = body.split("## Advisory, fix where cheap", 1)[1]
    return [line.split(" (", 1)[0] for line in section.splitlines()
            if line.startswith("code:")]


def _unlisted_of(body: str) -> int:
    assert "## Advisory, fix where cheap" in body, body
    section = body.split("## Advisory, fix where cheap", 1)[1]
    for line in section.splitlines():
        if line.startswith("Advisory findings of this round not listed here: "):
            return int(line.split(": ", 1)[1].split(";", 1)[0])
    return 0


def _assert_the_listed_run_is_the_longest(text: str, listed: list,
                                          advisory: list) -> None:
    """The listed run is the longest that fits, with no count pinned: the
    line of the first finding of the round's list that the block leaves
    unlisted, as ``_advisory_line`` gives it, added to the story's text with
    its newline would cross the story kind's own cap, read from the
    registry."""
    from vsdd.gates import fixstories
    from vsdd.state.artifacts import registry

    rest = [one for one in advisory if one["key"] not in listed]
    assert rest, "no advisory finding of the round is left unlisted"
    line = fixstories._advisory_line(rest[0])
    assert line is not None, rest[0]
    longer = len(text.encode("utf-8")) + len((line + "\n").encode("utf-8"))
    cap = registry().kinds["story"].max_bytes
    assert longer > cap, (
        f"one more line fits: {len(listed)} listed, and the text with the "
        f"next finding's line would be {longer} bytes; the cap is {cap}")


def test_an_advisory_title_citing_a_file_serves_the_blocking_story(
        tmp_path, monkeypatch):
    """(W1) at the verify through the real command: the blocking finding's
    story is served with the advisory line reduced to the key and severity
    alone -- the title's file:line citation stands nowhere -- and the body
    before the heading is the body of (i) with one blank line."""
    run_box: dict = {}
    root, answer = _serve_verify_round(
        tmp_path, monkeypatch, 1,
        [_verify_finding(_BLOCKING), _verify_advisory(_w1_world()[0])], run_box)
    assert [one["fixes"] for one in answer["units"]] == \
        [["code:no-public-module"]]
    body = _body_of(root, answer["units"][0]["id"])
    assert "## Advisory, fix where cheap" in body, body
    assert "code:msg-prefix (medium)" in body
    assert "src/message.py:14" not in body
    assert body.split("## Advisory, fix where cheap", 1)[0] == _BASE_BODY + "\n"


def test_ninety_long_advisories_serve_under_the_cap(tmp_path, monkeypatch):
    """(W2) at the verify: the story is served within the kind's own cap,
    the block listing what fits, its last line and the command's answer
    saying the same count of the findings left unlisted."""
    from vsdd.state.artifacts import registry

    run_box: dict = {}
    nineties = [_verify_advisory(one) for one in _ninety_world()]
    root, answer = _serve_verify_round(
        tmp_path, monkeypatch, 1, [_verify_finding(_BLOCKING), *nineties],
        run_box)
    assert [one["fixes"] for one in answer["units"]] == \
        [["code:no-public-module"]]
    ident = answer["units"][0]["id"]
    text = gf.story_file(root, ident).read_text(encoding="utf-8")
    assert len(text.encode("utf-8")) <= registry().kinds["story"].max_bytes
    body = _body_of(root, ident)
    listed = _listed_keys(body)
    unlisted = _unlisted_of(body)
    assert len(listed) + unlisted == 90
    assert len(set(listed)) == len(listed)
    # the run is the longest that fits: one more line would cross the cap
    _assert_the_listed_run_is_the_longest(text, listed, nineties)
    assert (f"Advisory findings of the round not listed in {ident}: "
            f"{unlisted}; they stand in the review's own record"
            ) in answer["error"]


def test_a_wave_serves_an_advisory_title_citing_a_file(tmp_path, monkeypatch):
    """(W1) at a wave through ``new_fix``: the blocking finding's story is
    served, its advisory line the key and severity alone."""
    blocking = gf.finding("wave:1:code:a")
    advisory = gf.finding("wave:1:code:m", severity="medium")
    advisory["title"] = CITED
    _wave_rebuilt(monkeypatch, blocking=[blocking], advisory=[advisory])
    ns = story_ready.make_project(tmp_path)
    run = gf.make_run(ns, workflow="wave", subject=WAVE)
    from vsdd.delivery.newfix import new_fix

    answer = new_fix(ns, run_id=run, wave=WAVE, round_number=2)
    assert answer["ok"] and answer["error"] == "", answer
    assert [one["fixes"] for one in answer["units"]] == [["wave:1:code:a"]]
    body = _body_of(ns, answer["units"][0]["id"])
    assert "## Advisory, fix where cheap" in body, body
    assert "wave:1:code:m (medium)" in body
    assert "src/message.py:14" not in body
    # the twin's assertion, taken from the verify: the body before the
    # heading is the wave's body of (i) with one blank line
    assert body.split("## Advisory, fix where cheap", 1)[0] == _WAVE_I_BODY + "\n"


def test_a_wave_carries_ninety_long_advisories_under_the_cap(
        tmp_path, monkeypatch):
    """(W2) at a wave through ``new_fix``: the story is served within the
    kind's own cap, read from the registry as its twin at the verify reads
    it; the block's last line and the answer say the count, and no key is
    listed twice."""
    from vsdd.state.artifacts import registry

    blocking = gf.finding("wave:1:code:a")
    advisory = [gf.finding(one[0], severity=one[1]) for one in _ninety_world()]
    for one in advisory:
        one["title"] = _LONG
    _wave_rebuilt(monkeypatch, blocking=[blocking], advisory=advisory)
    ns = story_ready.make_project(tmp_path)
    run = gf.make_run(ns, workflow="wave", subject=WAVE)
    from vsdd.delivery.newfix import new_fix

    answer = new_fix(ns, run_id=run, wave=WAVE, round_number=2)
    assert answer["ok"], answer
    assert [one["fixes"] for one in answer["units"]] == [["wave:1:code:a"]]
    ident = answer["units"][0]["id"]
    text = gf.story_file(ns, ident).read_text(encoding="utf-8")
    assert len(text.encode("utf-8")) <= registry().kinds["story"].max_bytes
    body = _body_of(ns, ident)
    listed = _listed_keys(body)
    unlisted = _unlisted_of(body)
    assert len(listed) + unlisted == 90
    assert len(set(listed)) == len(listed)  # no key is listed twice
    # the run is the longest that fits: one more line would cross the cap
    _assert_the_listed_run_is_the_longest(text, listed, advisory)
    assert (f"Advisory findings of the round not listed in {ident}: "
            f"{unlisted}; they stand in the review's own record"
            ) in answer["error"]


def test_a_second_pass_lists_what_the_first_left_unlisted(
        tmp_path, monkeypatch):
    """The not-handed-over half: a finding the first pass's story left
    unlisted -- over the cap -- is listed by the second pass's story, and
    none the first listed stands there again."""
    run_box: dict = {}
    nineties = [_verify_advisory(one) for one in _ninety_world()]
    root, first = _serve_verify_round(
        tmp_path, monkeypatch, 1, [_verify_finding(_BLOCKING), *nineties],
        run_box)
    first_id = first["units"][0]["id"]
    first_listed = set(_listed_keys(_body_of(root, first_id)))

    # the first round's fix story is delivered, as a round's story is
    src = root / "src"
    src.mkdir(exist_ok=True)
    (src / "math.py").write_text("def mean(xs):\n"
                                 "    return sum(xs) / len(xs)\n",
                                 encoding="utf-8")
    r453._git(root, "add", "-A")
    r453._git(root, "commit", "-qm", "fix: the public module tally.stats "
              "stands")
    head1 = sbp.head_of(root)
    from vsdd.state.cycles import closure_update

    def delivered(record: dict) -> None:
        record.setdefault("delivery", {}).update({
            "state": "merged", "base": head1, "head": head1,
            "merged_sha": head1})

    closure_update(root, r453.SBP_CYCLE, "story", first_id, delivered)

    fresh = r453._verify_finding("code:blocker-two", "high", "src/other.py",
                                 spec_ref="VP-002")
    _root, second = _serve_verify_round(
        tmp_path, monkeypatch, 2, [fresh, *nineties], run_box,
        checks=[{"key": "code:no-public-module", "outcome": "resolved",
                 "note": "delivered"}])
    assert [one["fixes"] for one in second["units"]] == [["code:blocker-two"]]
    second_listed = set(_listed_keys(_body_of(root, second["units"][0]["id"])))
    all_keys = {one[0] for one in _ninety_world()}
    assert first_listed | second_listed == all_keys
    assert first_listed & second_listed == set()


def test_the_story_stands_without_the_block_when_even_the_reduced_line_is_refused(
        tmp_path, monkeypatch):
    """The fallback that makes it a construction: with the reduction stood
    out of the way, so that the advisory line carries its title, the story
    kind's own check refuses every body with the block and passes the body
    without -- the story is then written without the block, its body byte
    for byte the base's, and the answer names the one finding unlisted."""
    from vsdd.gates import fixstories

    def full(one):
        finding = one if isinstance(one, dict) else {"key": str(one)}
        key = str(finding.get("key", ""))
        severity = str(finding.get("severity", "") or "") or "-"
        title = " ".join(str(finding.get("title", "")).split())
        return f"{key} ({severity}): {title}"

    monkeypatch.setattr(fixstories, "_advisory_line", full)
    run_box: dict = {}
    root, answer = _serve_verify_round(
        tmp_path, monkeypatch, 1,
        [_verify_finding(_BLOCKING), _verify_advisory(_w1_world()[0])], run_box)
    assert [one["fixes"] for one in answer["units"]] == \
        [["code:no-public-module"]]
    ident = answer["units"][0]["id"]
    assert _body_of(root, ident) == _BASE_BODY
    assert (f"Advisory findings of the round not listed in {ident}: "
            "1; they stand in the review's own record") in answer["error"]


def test_the_team_writer_serves_the_refused_line_without_the_block(
        team_pair, monkeypatch):  # noqa: F811
    """The fallback at the team clone's writer (the check stands in
    ``state/minting.py``): with the list of (W1) and the reduction stood
    out of the way, both writers serve one id and the same bytes -- the
    story without the block."""
    from tests.unit import story_ready
    from tests.unit._team_repo import set_keys
    from tests.unit.test_team_handoff_support import CYCLE, STORY
    from vsdd.gates import fixstories
    from vsdd.state.locks import run_begin

    def full(one):
        finding = one if isinstance(one, dict) else {"key": str(one)}
        key = str(finding.get("key", ""))
        severity = str(finding.get("severity", "") or "") or "-"
        title = " ".join(str(finding.get("title", "")).split())
        return f"{key} ({severity}): {title}"

    monkeypatch.setattr(fixstories, "_advisory_line", full)
    ns = team_pair
    findings = [{"key": "code:a", "title": "t", "severity": "high",
                 "category": "code", "scope": "unit", "owner": "implementer",
                 "location": {"path": "p", "line_start": 1, "line_end": 2},
                 "spec_ref": "BC-1.00.001", "repro": "", "observed": "o",
                 "expected": "e", "_check": "gate red"}]
    advisory = ({"key": "code:msg-prefix", "severity": "medium",
                 "title": CITED},)
    solo = story_ready.make_project(ns.origin.parent / "solo")
    set_keys(solo, "team", enabled=False)
    offline_run = run_begin(solo, scope=f"repo:{CYCLE}", workflow="story",
                            subject=STORY, session="s-off", cycle=CYCLE,
                            stories=[STORY])
    offline_units, offline_lines = fixstories.fix_units(
        solo, cycle=CYCLE, run=offline_run["run"]["id"], origin="offline",
        groups={"code:a": [dict(one) for one in findings]},
        criticality="high", advisory=advisory)
    # no refusal: the count of the unlisted rides, the story stands
    assert not [one for one in offline_lines if "cannot be served" in one], offline_lines
    online_run = run_begin(ns.origin, scope=f"repo:{CYCLE}", workflow="story",
                           subject=STORY, session="s-on", cycle=CYCLE,
                           stories=[STORY])
    online_units, online_lines = fixstories.fix_units(
        ns.origin, cycle=CYCLE, run=online_run["run"]["id"], origin="offline",
        groups={"code:a": [dict(one) for one in findings]},
        criticality="high", advisory=advisory)
    assert not [one for one in online_lines if "cannot be served" in one], online_lines
    assert offline_units[0]["id"] == online_units[0]["id"]
    offline_text = (solo / ".factory" / "stories" / "E-0"
                    / f"{offline_units[0]['id']}.md").read_text(encoding="utf-8")
    online_text = (ns.origin / ".factory" / "stories" / "E-0"
                   / f"{online_units[0]['id']}.md").read_text(encoding="utf-8")
    assert offline_text == online_text
    assert "## Advisory, fix where cheap" not in offline_text


def test_an_earlier_cycles_story_hands_nothing_over(tmp_path, monkeypatch):
    """The judged-cycle filter of ``_handed_over``: a fix story of another
    cycle lists the key under the heading, and the judged cycle's round
    lists it still -- an earlier cycle's story is another loop's."""
    from vsdd.gates import fixstories

    run_box: dict = {}
    root = run_box.get("root") or r453._verify_world(tmp_path, monkeypatch)
    run_box["root"] = root
    seed = {"key": "code:seed", "title": "The seed finding",
            "severity": "high", "category": "code", "scope": "unit",
            "owner": "implementer",
            "location": {"path": "p", "line_start": 1, "line_end": 2},
            "spec_ref": "VP-009", "repro": "", "observed": "o",
            "expected": "expected",
            "_advisory": [{"key": "code:msg-prefix", "severity": "medium",
                           "title": "Empty-sequence messages do not begin "
                                    "with the prefix"}]}
    text = (fixstories._frontmatter(
        "S-0.01", "Fix verify:r9 integration findings (code:seed)",
        "c-other", "high", "code:seed", "fix", "")
        + fixstories._body("verify:r9", "code:seed", [seed], "fix"))
    target = root / ".factory" / "stories" / "E-0" / "S-0.01.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")

    _root, answer = _serve_verify_round(
        tmp_path, monkeypatch, 1,
        [_verify_finding(_BLOCKING), _verify_advisory(_ADVISORY_ONE)], run_box)
    assert answer["units"][0]["id"] == "S-0.02"
    body = _body_of(root, "S-0.02")
    assert ("code:msg-prefix (medium): Empty-sequence messages do not begin "
            "with the prefix") in body


# --------------------------------------- the third pass: copies and the rows


def test_fix_units_leaves_the_callers_records_untouched(
        team_pair, tmp_path, monkeypatch):  # noqa: F811
    """The third pass's cure: ``fix_units`` serves each group on copies of
    its findings, so the private fields the hand-over stamps (``_advisory``,
    ``_advisory_unlisted``, ``_advisory_written``) reach no record a caller
    handed in. Called as the base's callers call it, with no ``advisory``
    keyword, in the landed team world, the finding dict the test holds is
    behind the call the one it handed, key for key and value for value; and
    at a wave through ``new_fix``, with the verdict stood in and an advisory
    list riding, the blocking dict and the advisory dict are what they were
    before the call."""
    from tests.unit._team_repo import set_keys
    from tests.unit.test_team_handoff_support import CYCLE, STORY
    from vsdd.delivery.newfix import new_fix
    from vsdd.gates import fixstories
    from vsdd.state.locks import run_begin

    # the base's arity, no advisory riding: the landed team world's own
    # finding, held, copied, served
    ns = team_pair
    handed = [{"key": "code:a", "title": "t", "severity": "high",
               "category": "code", "scope": "unit", "owner": "implementer",
               "location": {"path": "p", "line_start": 1, "line_end": 2},
               "spec_ref": "BC-1.00.001", "repro": "", "observed": "o",
               "expected": "e", "_check": "gate red"}]
    before = [dict(one) for one in handed]
    solo = story_ready.make_project(ns.origin.parent / "solo")
    set_keys(solo, "team", enabled=False)
    offline_run = run_begin(solo, scope=f"repo:{CYCLE}", workflow="story",
                            subject=STORY, session="s-off", cycle=CYCLE,
                            stories=[STORY])
    units, lines = fixstories.fix_units(
        solo, cycle=CYCLE, run=offline_run["run"]["id"], origin="offline",
        groups={"code:a": handed}, criticality="high")
    assert units and not lines, lines
    assert handed == before, handed

    # an advisory list riding: the round's body (ii) at a wave, the verdict
    # stood in by this file's own helper
    blocking = gf.finding("wave:1:code:a")
    advisory = gf.finding("wave:1:code:m", severity="medium")
    before_wave = (dict(blocking), dict(advisory))
    _wave_rebuilt(monkeypatch, blocking=[blocking], advisory=[advisory])
    project = story_ready.make_project(tmp_path)
    run = gf.make_run(project, workflow="wave", subject=WAVE)
    answer = new_fix(project, run_id=run, wave=WAVE, round_number=2)
    assert answer["ok"] and answer["error"] == "", answer
    assert [one["fixes"] for one in answer["units"]] == [["wave:1:code:a"]]
    assert (blocking, advisory) == before_wave, (blocking, advisory)


def test_the_contracts_answer_holds_only_its_schema_keys(tmp_path):
    """The landed contracts-gate world of
    ``test_contracts_states_new_current_stale_rebuilt``, by that test's own
    builders and steps: the hub, the first gate call, the contract edited as
    that test edits it, the second gate call whose pair is stale and whose
    fix story is written -- every finding of the printed answer holds no key
    outside the properties of the finding schema, read through the product's
    own schema reader at the test's run."""
    from pathlib import Path

    from vsdd.schema import load_registry

    hub, run = hub_run(tmp_path)
    code, out, err = hub_vsdd(hub, "gate", "contracts", "--run", run,
                              "--wait", "120", "--json", key=HUB_SESSION,
                              tmp=tmp_path)
    assert code == 0, (out, err)
    _edit_api_contract(hub, "The api contract grew.")
    code, out, err = hub_vsdd(hub, "gate", "contracts", "--run", run,
                              "--wait", "120", "--json", key=HUB_SESSION,
                              tmp=tmp_path)
    data = hub_json(out)
    assert code == 1, (out, err)
    assert data["findings"], data
    plugin = Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory"
    allowed = set(load_registry(plugin / "schemas")
                  ["finding.schema.json"]["properties"])
    for finding in data["findings"]:
        extra = set(finding) - allowed
        assert not extra, f"{finding.get('key', '')}: {sorted(extra)}"


def test_a_key_and_severity_line_counts_as_handed_over(
        tmp_path, monkeypatch):
    """A line the story kind's own checks reduced to the key and the severity
    alone is a hand-over still: (W1) at the verify, the first round's story
    lists ``code:msg-prefix (medium)`` and is delivered; the second pass
    raises the same advisory finding again beside a fresh blocking one, and
    its story lists no code:msg-prefix."""
    run_box: dict = {}
    root, first = _serve_verify_round(
        tmp_path, monkeypatch, 1,
        [_verify_finding(_BLOCKING), _verify_advisory(_w1_world()[0])],
        run_box)
    first_id = first["units"][0]["id"]
    assert "code:msg-prefix (medium)\n" in _body_of(root, first_id)

    # the first round's fix story is delivered, as a round's story is
    src = root / "src"
    src.mkdir(exist_ok=True)
    (src / "math.py").write_text("def mean(xs):\n"
                                 "    return sum(xs) / len(xs)\n",
                                 encoding="utf-8")
    r453._git(root, "add", "-A")
    r453._git(root, "commit", "-qm", "fix: the public module tally.stats "
              "stands")
    head1 = sbp.head_of(root)
    from vsdd.state.cycles import closure_update

    def delivered(record: dict) -> None:
        record.setdefault("delivery", {}).update({
            "state": "merged", "base": head1, "head": head1,
            "merged_sha": head1})

    closure_update(root, r453.SBP_CYCLE, "story", first_id, delivered)

    fresh = r453._verify_finding("code:blocker-two", "high", "src/other.py",
                                 spec_ref="VP-002")
    _root, second = _serve_verify_round(
        tmp_path, monkeypatch, 2, [fresh, _verify_advisory(_w1_world()[0])],
        run_box,
        checks=[{"key": "code:no-public-module", "outcome": "resolved",
                 "note": "delivered"}])
    assert [one["fixes"] for one in second["units"]] == [["code:blocker-two"]]
    assert "code:msg-prefix" not in _body_of(root, second["units"][0]["id"])


def test_serve_keeps_the_bases_advisory_default():
    """Row cfp465-serve-default-out's own test: the ``advisory`` parameter of
    ``_serve`` keeps its default, so a caller with the base's five
    positional arguments is taken. Under the row's break the parameter is
    required again and this assertion fails; the landed callers of the line
    die at the call with ``TypeError: _serve() missing 1 required positional
    argument: 'advisory'``."""
    import inspect

    from vsdd.delivery import newfix

    parameter = inspect.signature(newfix._serve).parameters["advisory"]
    assert parameter.default == (), (
        "::_serve asks for `advisory`: a caller with the base's arity is "
        f"refused (default {parameter.default!r})")


def test_serve_calls_fix_units_with_the_bases_keywords(
        tmp_path, monkeypatch):
    """Row cfp465-fix-units-keyword-always's own test: where nothing rides,
    ``_serve`` hands ``fix_units`` the base's keywords and no ``advisory`` --
    the call stood in by a recorder in the landed wave world with no
    advisory finding. Under the row's break the call carries ``advisory``
    too and this assertion fails; the landed caller dies with ``fix_units()
    got an unexpected keyword argument 'advisory'``."""
    from vsdd.delivery.newfix import new_fix
    from vsdd.gates import fixstories

    seen = []

    def recorder(root, **kwargs):
        seen.append(sorted(kwargs))
        return [], []

    monkeypatch.setattr(fixstories, "fix_units", recorder)
    _wave_rebuilt(monkeypatch, blocking=[gf.finding("wave:1:code:a")],
                  advisory=[])
    ns = story_ready.make_project(tmp_path)
    run = gf.make_run(ns, workflow="wave", subject=WAVE)
    answer = new_fix(ns, run_id=run, wave=WAVE, round_number=2)
    assert answer["ok"], answer
    assert seen == [["criticality", "cycle", "groups", "kind", "origin",
                     "repo", "run"]], seen


def test_sources_answers_the_bases_pair(tmp_path, monkeypatch):
    """Row cfp465-sources-three-values's own test: ``_sources`` answers the
    base's pair, and the count is asserted before the values are taken
    apart. Under the row's break three values are answered and this
    assertion fails; the landed readers of the line die with ``ValueError:
    too many values to unpack (expected 2, got 3)``."""
    from vsdd.delivery import newfix

    _wave_rebuilt(monkeypatch, blocking=[gf.finding("wave:1:code:a")],
                  advisory=[gf.finding("wave:1:code:m", severity="medium")])
    ns = story_ready.make_project(tmp_path)
    answer = newfix._sources(ns, {"subject": WAVE}, "wave")
    assert len(answer) == 2, answer
    findings, lines = answer
    assert [one["key"] for one in findings] == ["wave:1:code:a"]
    assert lines == []

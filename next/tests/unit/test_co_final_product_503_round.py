"""co-final-product-503: the hub's joined gate answer holds the schema.

ORCH-2570: at a hub, asked with no ``--repo``, the joined answer prefixed
the member's name behind the member's own 400-character cut and appended
the member's whole ``error`` as one more line, so one member's failure line
of 396 characters (``api``: 399 less the name's length, four open stories
of the standard verify close) came out 401 in ``failures`` and the command
refused its own answer. The join holds one rule: where the base's joined
answer holds the schema it is the base's byte for byte; where it does not,
every joined line is cut at 400 characters behind the member's name, a
list of more than 20 lines puts every failing member's first line first
and is cut once by the gates' one cap
(:func:`vsdd.gates.gatelib.capped_failures` — 19 lines and one
``and <n> more`` — while at most 19 members fail each is named), no line
stands twice, and the joined ``error`` holds the first joined line whole
(or the head fault whole). Measured on the base: 396 for ``api`` breaks,
395 holds (four and three open stories).

The tests play the landed builders alone (``hub_project.make_hub``, the
hub gates' admitted pair, the fix-story builder of the 299 round); a cell
no landed builder lays is computed with the tree's own functions and its
test says so.
"""

from __future__ import annotations

import json

from tests.unit.hub_project import caller, data, make_hub, vsdd
from tests.unit.test_co_final_product_299_round import _write_fix_story
from tests.unit.test_hub_gates import _admitted_pair, _deliver
from vsdd.gates import hubgate
from vsdd.schema import validate
from vsdd.state.store import _registry, schema_of


def _no_schema_problems(answer: dict) -> list:
    dressed = dict(answer)
    # the keys _measure_joined dresses the join with before the command's
    # own check sees it
    dressed.setdefault("gate", "release")
    dressed.setdefault("subject", "c-1")
    dressed.setdefault("evidence", "")
    return validate(dressed, schema_of("gate-result"), _registry())


def test_joined_cuts_each_prefixed_line_and_holds_the_schema():
    """The join's lines stand under the cap behind the prefix (ORCH-2570):
    a member's line of 396 characters — the bound 399 less ``api`` — is 401
    behind ``api: `` on the base and the command refused its own answer; the
    join cuts it to 400. The member's whole ``error`` rides in the joined
    ``error`` with its prefix, where the schema binds no length. One under
    the edge (395) answers as before, line of exactly 400."""
    edge_under = {"ok": False, "passed": False, "sha": "a" * 40,
                  "failures": ["x" * 395], "error": "x" * 395, "repo": "api"}
    one = hubgate.joined([dict(edge_under)], "head-1")
    assert one["failures"] == ["api: " + "x" * 395]
    assert len(one["failures"][0]) == 400
    assert one["error"] == "api: " + "x" * 395
    assert one["ok"] is False and one["passed"] is False
    assert one["state"] == "joined"
    assert not _no_schema_problems(one)

    edge_over = {"ok": False, "passed": False, "sha": "b" * 40,
                 "failures": ["x" * 396], "error": "x" * 396, "repo": "api"}
    two = hubgate.joined([dict(edge_over)], "head-2")
    # the joined line cut at 400 behind the prefix; the whole line in `error`
    assert two["failures"] == ["api: " + "x" * 395], two["failures"]
    assert two["error"] == "api: " + "x" * 396, two["error"]
    assert all(len(one) <= 400 for one in two["failures"]), two["failures"]
    assert len(two["failures"]) <= 20
    assert not _no_schema_problems(two), _no_schema_problems(two)

    # a member whose whole error its cut failures do not carry: the error's
    # line in `failures` under the cap too, and the whole line in `error`
    whole = "y" * 472
    cut = {"ok": False, "passed": False, "sha": "c" * 40,
           "failures": [whole[:400]], "error": whole, "repo": "api"}
    three = hubgate.joined([dict(cut)], "head-3")
    assert all(len(one) <= 400 for one in three["failures"]), three["failures"]
    assert three["error"] == "api: " + whole
    assert len(three["error"]) > 400
    assert not _no_schema_problems(three), _no_schema_problems(three)

    # the first failing member's line is the joined error; a member whose
    # lines are short answers exactly as before the round
    good = {"ok": True, "passed": True, "sha": "d" * 40, "failures": [],
            "repo": "web"}
    four = hubgate.joined([dict(edge_under), dict(good, error="w" * 395,
                                                  sha="e" * 40)],
                          "head-4")
    assert four["failures"][0].startswith("api: ")
    assert four["error"].startswith("api: "), four["error"]
    assert four["metrics"]["repos"][0]["repo"] == "api"
    assert not _no_schema_problems(four), _no_schema_problems(four)


def test_hub_release_gate_without_repo_answers_inside_the_schema(tmp_path):
    """ORCH-2570 at the hub, through the real command: five open fix stories
    of ``api`` put the member's refusal line over the cap (the base's bound
    is 396 for a name of three letters; four open stories reach it), and
    ``vsdd gate release`` with no ``--repo`` answers the gate's own refusal
    — exit 1, state ``joined``, the stories named — and its answer holds the
    gate result's schema, where the base refused its own answer with ``the
    release gate result fails its schema``. The member alone answers the
    line whole in ``error``, and the joined error carries that whole line
    behind ``api: `` — one ``api: `` line only, the member's own error and
    its cut being one line (no line stands twice)."""
    hub = make_hub(tmp_path)
    run = _admitted_pair(hub, tmp_path)
    _deliver(hub, "S-1.01", "api")
    _deliver(hub, "S-2.01", "web")
    for story in ("S-9.92", "S-9.93", "S-9.94", "S-9.95", "S-9.96"):
        _write_fix_story(hub, story=story, cycle="c-1",
                         source="code:leg", repo="api")
    key = caller(hub)

    code, out, err = vsdd(hub, "gate", "release", "--run", run,
                          "--wait", "180", "--json", key=key, tmp=tmp_path)
    assert code == 1, (out, err)
    joined = data(out)
    assert "fails its schema" not in out + err, (out, err)
    assert joined.get("state") == "joined", joined
    assert joined.get("ok") is False and joined.get("passed") is False, joined
    assert any(str(one).startswith("api: ") and "S-9.92" in str(one)
               for one in joined.get("failures") or []), joined
    assert len(joined["failures"]) <= 20, joined["failures"]
    assert all(len(str(one)) <= 400 for one in joined["failures"]), joined
    assert not _no_schema_problems(joined), _no_schema_problems(joined)
    # five open stories: one line of 400 exactly, and the line stands once —
    # the member's own error and its cut are one joined line, never two
    assert len(joined["failures"]) == 1, joined["failures"]
    assert len(str(joined["failures"][0])) == 400, joined["failures"]

    # the member alone: the line whole in its own answer's `error`, and the
    # joined error is that whole line behind the member's name
    own_code, own_out, own_err = vsdd(
        hub, "gate", "release", "--run", run, "--repo", "api",
        "--wait", "180", "--json", key=key, tmp=tmp_path)
    assert own_code == 1, (own_out, own_err)
    own = json.loads(own_out)
    assert "fails its schema" not in own_out + own_err, (own_out, own_err)
    own_line = str(own.get("error", ""))
    assert "S-9.92" in own_line, own
    assert joined["error"] == "api: " + own_line, (joined["error"], own_line)


def _open_story_hub(tmp_path, api_n, web_n):
    """World (H) of the ruling: one hub whose admitted pair is delivered
    and ``n`` open fix stories a member, the release gate asked with no
    ``--repo`` through the real command."""
    hub = make_hub(tmp_path)
    run = _admitted_pair(hub, tmp_path)
    _deliver(hub, "S-1.01", "api")
    _deliver(hub, "S-2.01", "web")
    for i in range(api_n):
        _write_fix_story(hub, story=f"S-9.{91 + i}", cycle="c-1",
                         source="code:leg", repo="api")
    for i in range(web_n):
        _write_fix_story(hub, story=f"S-8.{91 + i}", cycle="c-1",
                         source="code:leg", repo="web")
    key = caller(hub)
    code, out, err = vsdd(hub, "gate", "release", "--run", run,
                          "--wait", "180", "--json", key=key, tmp=tmp_path)
    assert "fails its schema" not in out + err, (out, err)
    return hub, run, key, code, out, err


def test_three_open_stories_answer_the_bases_own_line(tmp_path):
    """Three open stories of ``api``: the joined line is 325 characters,
    under the edge, and the answer is the join's own — one line, the
    `error` the first line (green too where the long lines are cut: this
    pins that no short answer moves)."""
    _, _, _, code, out, err = _open_story_hub(tmp_path, 3, 0)
    assert code == 1, (out, err)
    joined = data(out)
    assert joined.get("state") == "joined", joined
    assert len(joined["failures"]) == 1, joined["failures"]
    assert len(str(joined["failures"][0])) == 325, joined["failures"]
    assert joined["error"] == joined["failures"][0], joined
    assert not _no_schema_problems(joined), _no_schema_problems(joined)


def test_four_open_stories_are_cut_behind_the_prefix(tmp_path):
    """Four open stories of ``api``: the member's refusal line of 396
    characters is 401 behind ``api: ``; the joined answer is exit 1, state
    ``joined``, one line of 400, and the `error` holds the member's own
    refusal whole behind ``api: `` (401 characters), as the member alone
    answers it."""
    hub, run, key, code, out, err = _open_story_hub(tmp_path, 4, 0)
    assert code == 1, (out, err)
    joined = data(out)
    assert joined.get("state") == "joined", joined
    assert joined.get("ok") is False and joined.get("passed") is False, joined
    assert len(joined["failures"]) == 1, joined["failures"]
    assert len(str(joined["failures"][0])) == 400, joined["failures"]
    own_code, own_out, own_err = vsdd(
        hub, "gate", "release", "--run", run, "--repo", "api",
        "--wait", "180", "--json", key=key, tmp=tmp_path)
    assert own_code == 1, (own_out, own_err)
    own = json.loads(own_out)
    own_line = str(own.get("error", ""))
    assert joined["error"] == "api: " + own_line, (joined["error"], own_line)
    assert len(joined["error"]) == 401, joined["error"]
    assert not _no_schema_problems(joined), _no_schema_problems(joined)


def test_four_and_four_answer_one_line_a_member(tmp_path):
    """Four open stories of each member: every member's joined line is cut
    at 400 behind its name, one line a member, and the `error` holds the
    first member's own refusal whole behind ``api: ``."""
    _, _, _, code, out, err = _open_story_hub(tmp_path, 4, 4)
    assert code == 1, (out, err)
    joined = data(out)
    assert joined.get("state") == "joined", joined
    assert len(joined["failures"]) == 2, joined["failures"]
    assert str(joined["failures"][0]).startswith("api: "), joined
    assert str(joined["failures"][1]).startswith("web: "), joined
    assert all(len(str(one)) == 400 for one in joined["failures"]), joined
    assert joined["error"].startswith("api: "), joined
    assert not _no_schema_problems(joined), _no_schema_problems(joined)


def test_the_joined_error_holds_the_whole_first_line():
    """(P2), computed with the tree's own functions: a measured member
    whose first line is 472 characters — no landed builder lays one, its
    answer is made as ``gate_release.result`` builds it, the line cut at
    400 and the `error` whole — answers the joined `error` of 477
    characters, the line whole behind ``api: ``; a refused member whose
    error is not its first line keeps the base's `error`, the first joined
    line, written here as words."""
    measured = {"ok": True, "passed": False, "sha": "a" * 40,
                "failures": ["x" * 400], "error": "x" * 472, "repo": "api"}
    one = hubgate.joined([dict(measured)], "head-1")
    assert one["failures"] == ["api: " + "x" * 395], one["failures"]
    assert one["error"] == "api: " + "x" * 472, one["error"]
    assert not _no_schema_problems(one), _no_schema_problems(one)
    refused = {"ok": False, "passed": False, "sha": "b" * 40,
               "failures": ["the first line"], "error": "the error",
               "repo": "api"}
    two = hubgate.joined([dict(refused)], "head-2")
    assert two["failures"] == ["api: the first line", "api: the error"]
    assert two["error"] == "api: the first line", two["error"]
    assert not _no_schema_problems(two), _no_schema_problems(two)


def test_more_than_twenty_lines_name_every_failing_member_first():
    """(P1), computed with the tree's own functions: a measured member's
    answer of 25 lines stands as its own cap makes it — 19 lines and one
    ``and 6 more``, as ``gate_release.result`` answers it; with web's 3
    lines the joined list holds 23 lines, and the answer names both
    members, the failing members' first lines first, the last line
    ``and 4 more`` — where the join of the first pass named web nowhere.
    A list of exactly 20 short lines stands whole, and of twenty members
    of one line each every member is named."""
    api = ["api line %d" % i for i in range(19)] + ["and 6 more"]
    api_answer = {"ok": True, "passed": False, "sha": "a" * 40,
                  "failures": api, "error": api[0], "repo": "api"}
    web = ["web line %d" % i for i in range(3)]
    web_answer = {"ok": True, "passed": False, "sha": "b" * 40,
                  "failures": web, "error": web[0], "repo": "web"}
    one = hubgate.joined([dict(api_answer), dict(web_answer)], "head-1")
    assert len(one["failures"]) == 20, one["failures"]
    assert one["failures"][0] == "api: api line 0", one["failures"]
    assert any(line.startswith("web: ") for line in one["failures"]), one
    assert one["failures"][-1] == "and 4 more", one["failures"]
    assert not _no_schema_problems(one), _no_schema_problems(one)

    pair = {"ok": True, "passed": False, "sha": "a" * 40,
            "failures": ["suite %d" % i for i in range(10)], "repo": "api"}
    twin = {"ok": True, "passed": False, "sha": "b" * 40,
            "failures": ["suite %d" % i for i in range(10)], "repo": "web"}
    two = hubgate.joined([dict(pair), dict(twin)], "head-2")
    assert two["failures"] == ["api: suite 0", "api: suite 1",
                               "api: suite 2", "api: suite 3",
                               "api: suite 4", "api: suite 5",
                               "api: suite 6", "api: suite 7",
                               "api: suite 8", "api: suite 9",
                               "web: suite 0", "web: suite 1",
                               "web: suite 2", "web: suite 3",
                               "web: suite 4", "web: suite 5",
                               "web: suite 6", "web: suite 7",
                               "web: suite 8", "web: suite 9"], two["failures"]
    assert not _no_schema_problems(two), _no_schema_problems(two)

    many = [{"ok": True, "passed": False, "sha": "z" * 40,
             "failures": ["late"], "error": "late", "repo": "m%02d" % i}
            for i in range(20)]
    three = hubgate.joined(many, "head-3")
    assert len(three["failures"]) == 20, three["failures"]
    assert three["failures"] == ["m%02d: late" % i for i in range(20)]

    more = [{"ok": True, "passed": False, "sha": "z" * 40,
             "failures": ["late"], "error": "late", "repo": "m%02d" % i}
            for i in range(25)]
    four = hubgate.joined(more, "head-4")
    assert len(four["failures"]) == 20, four["failures"]
    assert four["failures"][:19] == ["m%02d: late" % i for i in range(19)]
    assert four["failures"][-1] == "and 6 more", four["failures"]


def test_the_head_faults_line_stands_under_the_same_one_cap():
    """(P3), computed with the tree's own functions — no landed world gives
    a 30-line join or a fault of 432 characters: a join of 30 lines dressed
    with the hub head's fault answers 20 lines, the fault's line first,
    both members named, inside the schema; a fault of 432 characters over a
    one-line join is cut at 400 in ``failures`` and stands whole in
    ``error`` — where the dress of the first pass laid the fault behind the
    join's cut and the command refused its own answer."""
    class _Gone(Exception):
        pass

    api = {"ok": True, "passed": False, "sha": "a" * 40,
           "failures": ["api suite %d" % i for i in range(27)],
           "error": "api suite 0", "repo": "api"}
    web = {"ok": True, "passed": False, "sha": "b" * 40,
           "failures": ["web suite %d" % i for i in range(3)],
           "error": "web suite 0", "repo": "web"}
    answer = hubgate.joined([dict(api), dict(web)], "")
    words = "web's integration branch is gone "
    fault = _Gone(words + "z" * (432 - len(words)))
    assert len(str(fault)) == 432
    dressed = hubgate.joined_head_fault(answer, fault)
    assert len(dressed["failures"]) == 20, dressed["failures"]
    assert dressed["failures"][0] == str(fault)[:400], dressed["failures"]
    assert any(line.startswith("api: ") for line in dressed["failures"])
    assert any(line.startswith("web: ") for line in dressed["failures"])
    assert dressed["error"] == str(fault), dressed["error"]
    assert dressed["ok"] is False and dressed["passed"] is False
    assert dressed.get("sha") == "" and dressed.get("evidence") == ""
    assert not _no_schema_problems(dressed), _no_schema_problems(dressed)

    loner = {"ok": True, "passed": False, "sha": "c" * 40,
             "failures": ["only line"], "error": "only line", "repo": "api"}
    short = hubgate.joined([dict(loner)], "")
    dressed_short = hubgate.joined_head_fault(short, fault)
    assert len(dressed_short["failures"]) == 2, dressed_short["failures"]
    assert dressed_short["failures"] == ["api: only line",
                                         str(fault)[:400]]
    assert dressed_short["error"] == str(fault)
    assert len(dressed_short["failures"][-1]) == 400
    assert not _no_schema_problems(dressed_short), _no_schema_problems(dressed_short)


def test_a_members_branch_gone_fault_line_stands_last(tmp_path):
    """(P3a) through the real command, the landed head-fault world of
    ``test_hub_deliver_release.py`` — the member's integration branch taken
    away as its own test takes it: the short head-fault answer is the
    base's, three lines with the fault's line last and whole in `error`
    (green too where long lines are cut: this pins the byte-for-byte
    rule)."""
    from tests.unit.hub_run_project import _git, vsdd as run_vsdd
    from tests.unit.test_hub_deliver_release import _prepared
    from vsdd.state.hub import site

    hub, cycle, run_id = _prepared(tmp_path)
    del cycle
    before = run_vsdd(hub, "gate", "release", "--run", run_id, "--wait", "120",
                      "--json", key="gate-release-606", tmp=tmp_path)
    assert before[0] == 1, before
    member = site(hub, "web")
    _git(member.git, "checkout", "-qb", "elsewhere")
    _git(member.git, "branch", "-D", member.branch)
    code, out, err = run_vsdd(hub, "gate", "release", "--run", run_id,
                          "--wait", "120", "--json", key="gate-release-606",
                          tmp=tmp_path)
    assert code == 1, (out, err)
    assert "fails its schema" not in out + err, (out, err)
    answer = json.loads(out)
    assert answer.get("state") == "joined", answer
    assert answer.get("ok") is False and answer.get("passed") is False, answer
    assert answer.get("sha", "") == "" and answer.get("evidence", "") == ""
    assert len(answer["failures"]) == 3, answer["failures"]
    assert answer["failures"][-1] == answer["error"], answer
    assert "web" in answer["failures"][-1], answer
    assert not _no_schema_problems(answer), _no_schema_problems(answer)


def test_the_ingest_dress_holds_the_ingest_commands_check():
    """(P4), computed: the same long cells dressed as the ingest command
    dresses the join (``gate`` ``ingest``, ``subject`` ``ingest``) hold the
    ingest command's own schema check."""
    from vsdd.gates.cmd_gate_ingest import _validate as ingest_check
    from vsdd.cli.dispatch import Refuse

    class _Gone(Exception):
        pass

    api = {"ok": True, "passed": False, "sha": "a" * 40,
           "failures": ["api suite %d" % i for i in range(27)],
           "error": "api suite 0", "repo": "api"}
    web = {"ok": True, "passed": False, "sha": "b" * 40,
           "failures": ["web suite %d" % i for i in range(3)],
           "error": "web suite 0", "repo": "web"}
    answer = hubgate.joined([dict(api), dict(web)], "")
    words = "web's integration branch is gone "
    fault = _Gone(words + "z" * (432 - len(words)))
    dressed = hubgate.joined_head_fault(answer, fault)
    dressed["gate"] = "ingest"
    dressed["subject"] = "ingest"
    dressed.setdefault("evidence", "")
    ingest_check(dressed)

    loner = {"ok": True, "passed": False, "sha": "c" * 40,
             "failures": ["only line"], "error": "only line", "repo": "api"}
    dressed_long_error = hubgate.joined_head_fault(
        hubgate.joined([dict(loner)], ""), _Gone("w" * 432))
    dressed_long_error["gate"] = "ingest"
    dressed_long_error["subject"] = "ingest"
    dressed_long_error.setdefault("evidence", "")
    ingest_check(dressed_long_error)
    assert dressed_long_error["failures"] == ["api: only line", "w" * 400]
    assert dressed_long_error["error"] == "w" * 432

    broken = dict(dressed)
    broken["failures"] = list(dressed["failures"]) + ["one line over"]
    broken["failures"][0] = dressed["failures"][0] + "!" * 33
    try:
        ingest_check(broken)
    except Refuse:
        pass
    else:  # pragma: no cover - the check really refuses a 21-line answer
        raise AssertionError("the ingest command's check took 21 lines")


def test_short_cells_answer_the_bases_words():
    """(P5), computed: the cells of ``test_hub_gates.py::test_joined`` and
    two members of two short lines each answer the base's words, written
    here as words — where the whole joined answer holds the schema it is
    the base's byte for byte."""
    good = {"ok": True, "passed": True, "sha": "a", "failures": [],
            "repo": "api"}
    bad = {"ok": True, "passed": False, "sha": "b",
           "failures": ["suite failed"], "repo": "web"}
    one = hubgate.joined([dict(good), dict(bad)], "head-1")
    assert one["failures"] == ["web: suite failed"]
    assert one["error"] == "web: suite failed"
    raised = {"ok": False, "error": "boom", "repo": "web"}
    broken = hubgate.joined([dict(good), raised], "head-3")
    assert broken["error"] == broken["failures"][0] == "web: boom"
    doubled = hubgate.joined(
        [{"ok": False, "error": "x", "failures": ["x"], "repo": "web"}],
        "head-5")
    assert doubled["failures"] == ["web: x"], doubled
    first = {"ok": False, "passed": False, "sha": "c",
             "failures": ["alpha broke", "alpha lagged"],
             "error": "alpha broke", "repo": "api"}
    second = {"ok": False, "passed": False, "sha": "d",
              "failures": ["beta broke"], "error": "beta broke",
              "repo": "web"}
    two = hubgate.joined([dict(first), dict(second)], "head-2")
    assert two["failures"] == ["api: alpha broke", "api: alpha lagged",
                               "web: beta broke"], two["failures"]
    assert two["error"] == "api: alpha broke", two["error"]
    assert not _no_schema_problems(two), _no_schema_problems(two)


def test_nineteen_failing_members_under_a_head_fault_name_eighteen():
    """(R2), computed with the tree's own functions — no landed builder lays
    a hub of nineteen members: nineteen failing members, the first with two
    lines and the others refused with one, joined on the release path and
    dressed with the hub head's fault (a ``GitError``, as the head-fault
    world answers it): 20 lines, the fault's line first, the first lines of
    the first eighteen members in their order, ``and 2 more`` last,
    ``error`` the fault whole — the count cut takes one place of the bound
    and the fault's line takes it, so the nineteenth member is named
    nowhere. Eighteen members: the count is not cut, every member is named
    and the fault's line stands last. Both answers hold the command's own
    check."""
    from types import SimpleNamespace

    from vsdd.state.gitrun import GitError

    fault = GitError("member web: git rev-parse develop failed", 128, "")

    def members(n):
        first = {"ok": False, "passed": False, "sha": "a" * 40,
                 "failures": ["late one", "late two"], "error": "late one",
                 "repo": "m01"}
        rest = [{"ok": False, "passed": False, "sha": "b" * 40,
                 "failures": [], "error": "%s refused" % name, "repo": name}
                for name in (f"m{i:02d}" for i in range(2, n + 1))]
        return [first, *rest]

    results = members(19)
    sites = [SimpleNamespace(git="", name=str(one["repo"])) for one in results]
    answer = hubgate.joined_release(sites, [dict(one) for one in results], "")
    dressed = hubgate.joined_head_fault(answer, fault)
    assert len(dressed["failures"]) == 20, dressed["failures"]
    assert dressed["failures"][0] == str(fault), dressed["failures"]
    assert dressed["failures"][1:19] == (
        ["m01: late one"]
        + [f"m{i:02d}: m{i:02d} refused" for i in range(2, 19)]), dressed
    assert dressed["failures"][-1] == "and 2 more", dressed["failures"]
    assert dressed["error"] == str(fault), dressed["error"]
    assert dressed["ok"] is False and dressed["passed"] is False
    dumped = json.dumps(dressed)
    assert "m19" not in dumped, dumped
    assert not _no_schema_problems(dressed), _no_schema_problems(dressed)

    results = members(18)
    sites = [SimpleNamespace(git="", name=str(one["repo"])) for one in results]
    answer = hubgate.joined_release(sites, [dict(one) for one in results], "")
    dressed = hubgate.joined_head_fault(answer, fault)
    assert dressed["failures"] == (
        ["m01: late one", "m01: late two"]
        + [f"m{i:02d}: m{i:02d} refused" for i in range(2, 19)]
        + [str(fault)]), dressed["failures"]
    assert dressed["error"] == str(fault), dressed["error"]
    assert not _no_schema_problems(dressed), _no_schema_problems(dressed)


def test_a_pending_answer_under_a_head_fault_is_answered_whole():
    """(R3), computed with the tree's own functions: the branch of
    :func:`hubgate.joined_head_fault` that dresses a pending member's answer
    under a head fault — the command does not check a pending answer, and
    its dress is the base's. The pending answer's own keys and lines stand,
    the fault's line last and whole (a fault of 432 characters among the
    cases), ``error`` the fault, ``ok`` false, ``passed`` false,
    ``evidence`` empty, the state ``pending``. Where the one dress answered
    a pending answer too, a fault of 432 characters was cut at 400 and a
    twenty-line answer was cut and reordered."""
    from vsdd.state.gitrun import GitError

    fault = GitError("member web: " + "z" * 420, 128, "")
    assert len(str(fault)) == 432
    waiting = {"ok": True, "state": "pending",
               "retry": "vsdd gate release --run r", "repo": "api",
               "failures": ["api: one", "api: two", "api: three"]}
    answer = hubgate.joined([dict(waiting)], "head-1")
    assert answer.get("state") == "pending"

    dressed = hubgate.joined_head_fault(answer, fault)
    assert dressed.get("state") == "pending", dressed
    assert dressed["ok"] is False and dressed["passed"] is False
    assert dressed["error"] == str(fault), dressed["error"]
    assert dressed.get("evidence", "") == ""
    assert dressed["failures"] == ["api: one", "api: two", "api: three",
                                   str(fault)], dressed["failures"]

    twenty = dict(waiting, failures=["api: suite %d" % i for i in range(20)])
    answer = hubgate.joined([twenty], "head-2")
    dressed = hubgate.joined_head_fault(answer, fault)
    assert dressed["failures"] == [*("api: suite %d" % i
                                    for i in range(20)), str(fault)], dressed
    assert len(dressed["failures"]) == 21, dressed["failures"]


def test_the_printed_joined_answer_holds_the_bases_keys(tmp_path):
    """(R4), through the real command in the landed hub world: three open
    stories of ``api``, and the delivered pair with none. The printed joined
    answer's key set is the base's, in the order the command prints it,
    written here as words — ``ok passed sha state error failures metrics
    findings diff_patch evidence gate subject`` — and no key begins with an
    underscore, where the ride of the members' uncut lines as an entry of
    the answer printed ``_members_lines`` behind ``metrics``."""
    for name, api_n, web_n in (("three", 3, 0), ("none", 0, 0)):
        _, _, _, code, out, err = _open_story_hub(tmp_path / name,
                                                  api_n, web_n)
        answer = data(out)
        assert list(answer) == ["ok", "passed", "sha", "state", "error",
                                "failures", "metrics", "findings",
                                "diff_patch", "evidence", "gate",
                                "subject"], list(answer)
        assert not [one for one in answer if one.startswith("_")], answer


def test_the_dressed_join_holds_the_join_and_evidence_alone():
    """(R4), computed: a join dressed with the hub head's fault holds the
    keys of the join and ``evidence``, written here as words, and no key
    begins with an underscore; ``dict()`` of the dressed answer and
    ``json.dumps`` of it hold the same keys."""
    from vsdd.state.gitrun import GitError

    good = {"ok": True, "passed": True, "sha": "a", "failures": [],
            "repo": "api"}
    bad = {"ok": True, "passed": False, "sha": "b",
           "failures": ["suite failed"], "repo": "web"}
    dressed = hubgate.joined_head_fault(
        hubgate.joined([dict(good), dict(bad)], ""),
        GitError("member web: git rev-parse develop failed", 128, ""))
    assert list(dressed) == ["ok", "passed", "sha", "state", "error",
                             "failures", "metrics",
                             "evidence"], list(dressed)
    assert not [one for one in dressed if one.startswith("_")]
    assert list(json.loads(json.dumps(dressed))) == list(dressed)
    assert list(dict(dressed)) == list(dressed)


def test_the_ingests_joined_answer_holds_ten_keys():
    """(R4), computed: the ingest command's join dressed as
    ``gate_ingest._joined`` dresses it, over a join that is no head fault,
    holds ten keys, written here as words — where the ride of the members'
    uncut lines as an entry of the answer printed an eleventh,
    ``_members_lines``, behind ``metrics``."""
    good = {"ok": True, "passed": True, "sha": "a", "failures": [],
            "repo": "api"}
    bad = {"ok": True, "passed": False, "sha": "b",
           "failures": ["suite failed"], "repo": "web"}
    answer = hubgate.joined([dict(good), dict(bad)], "head-1")
    answer["gate"] = "ingest"
    answer["subject"] = "ingest"
    answer["evidence"] = "evidence/ingest.json"
    assert list(answer) == ["ok", "passed", "sha", "state", "error",
                            "failures", "metrics", "gate", "subject",
                            "evidence"], list(answer)
    assert not [one for one in answer if one.startswith("_")]

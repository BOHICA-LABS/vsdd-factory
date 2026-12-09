"""ORCH-1742's round (co-final-product-356): the typed road of a decision
commits the settled decision's own record and packet, the subject's unit
record and the settle's request file, and no uncommitted file beside them.

The measure this round answers (the sweep of 2026-12-08, m1, equal on the
unit's base and its mark): the hook call of a typed decision ran the whole
flush, which checks and commits every uncommitted state file — 4.014 s at
1,003 stories, exit 10, ``decisions/runner_timeout``, the person told the
call was blocked while the descope stood recorded. The cure (rules/
decisions.py) gives the flush its paths: the settled decision's own record
and packet, the subject's unit record, and the request file a settled
``spec-gap amend`` or ``blocked open-spike`` writes. ORCH-1876 narrows the
cure once more: the cycle's whole tree is not named — a pile of uncommitted
records under cycles/<cycle>/ rode the call past its deadline at about four
thousand of them — so the cycle's other records (another unit's record
among them) wait for the next whole flush, which commits them as it always
did, and the call's work no longer grows with the pile.

The clock has no test here: the seconds are the report's measure
(U/.orch/leftovers/free-sweep-20261208-0022/measures/orch-1742/). The
red-first property has no seconds in it: on the base the typed call commits
the whole pile, and the pile asserts below fail before the cure.
"""


def test_the_settles_request_file_commits_with_its_record(tmp_path):
    """ORCH-1742, the request half: a settled ``blocked open-spike`` (team
    use off, so the settle writes the request itself) commits its request
    file and its record through the typed road's partial flush, and story
    files that stand uncommitted stand as they stood."""
    from tests.hooks.test_rules_order_decisions import call
    from tests.unit import wave_project
    from tests.unit.gate_project import STORY
    from vsdd.state.decisions import BLOCKED_REASONS, decision_open
    from vsdd.state.gitrun import git
    from vsdd.state.requests import requests_list

    ns = wave_project.make(tmp_path / "w", [STORY, "S-9.02", "S-9.03"],
                           deps={"S-9.02": [STORY], "S-9.03": [STORY]})
    for i in range(2):
        wave_project._story_file(ns.root, f"S-41.{i + 1:02d}", cycle=ns.cycle,
                                 deps=[STORY])

    def porcelain():
        return git(ns.root / ".factory", "status", "--porcelain", check=True,
                   timeout=10).splitlines()

    decision_open(ns.root, cycle=ns.cycle, kind="blocked",
                  packet="# blocked\n\nStuck on the spike limit.\n",
                  subject=STORY, reason=BLOCKED_REASONS[0])
    before = porcelain()

    code, err, _rendered = call(str(ns.root),
                                f"blocked.{STORY} open-spike name=fold-1")
    assert code == 0, err

    mine = [one for one in requests_list(ns.root, cycle=ns.cycle)
            if str(one.get("decision", "")) == f"blocked.{STORY}"]
    assert mine, "the open-spike settle wrote no request file"
    after = porcelain()
    assert not [one for one in after if "/decisions/" in one], after
    # the porcelain path, not a slashed substring: the request store sits
    # at the top of the state directory, so its lines read ``?? requests/``
    # and hold no slash before the name (co-final-product-356-C1-1)
    assert not [one for one in after if one[3:].startswith("requests/")], after
    # the pile the measure spoke of: the uncommitted files outside the
    # settled decision's own cycle's tree and its request store
    pile_before = [one for one in before
                   if "cycles/" not in one and "requests/" not in one]
    pile_after = [one for one in after
                  if "cycles/" not in one and "requests/" not in one]
    assert pile_before, before
    assert pile_after == pile_before, after


def test_the_settle_commits_its_record_beside_a_request_that_does_not_parse(
        tmp_path):
    """co-final-product-356-C1-2: a request file that does not parse costs
    the typed road's flush its request half alone. The settle's guard
    around its own sync swallows the same fault, the decision stands
    recorded either way — and the settle's own record and packet are
    committed by the call all the same (the cycle's other records wait for
    the next whole flush, ORCH-1876); the wide guard the request listing
    sat under before threw the cycle's tree away with the fault, and the
    flush was given nothing to commit."""
    from tests.hooks.test_rules_order_decisions import call
    from tests.unit import wave_project
    from tests.unit.gate_project import STORY
    from vsdd.state.decisions import BLOCKED_REASONS, decision_open
    from vsdd.state.gitrun import git

    ns = wave_project.make(tmp_path / "w", [STORY, "S-9.02", "S-9.03"],
                           deps={"S-9.02": [STORY], "S-9.03": [STORY]})
    decision_open(ns.root, cycle=ns.cycle, kind="blocked",
                  packet="# blocked\n\nStuck.\n", subject=STORY,
                  reason=BLOCKED_REASONS[0])

    def porcelain():
        return git(ns.root / ".factory", "status", "--porcelain", check=True,
                   timeout=10).splitlines()

    before = porcelain()
    record_lines = [one for one in before if "/decisions/" in one]
    assert record_lines, before

    # a request file no reader can parse, beside the settle
    requests_dir = ns.root / ".factory" / "requests"
    requests_dir.mkdir(parents=True, exist_ok=True)
    (requests_dir / "CR-900.md").write_text("no frontmatter here\n")

    code, err, _rendered = call(str(ns.root),
                                f"blocked.{STORY} descope -- not wanted")
    assert code == 0, err

    after = porcelain()
    # the record the settle wrote is committed despite the unreadable
    # neighbour: no line under the cycle's decisions tree stands open
    assert not [one for one in after if "/decisions/" in one], after


def test_a_fault_of_the_units_half_leaves_the_record_committed(tmp_path):
    """co-final-product-381-C1-1: a fault of the unit-record half of
    ``_settlement_files`` costs that half alone — the settle's own record
    and packet are committed by the typed call all the same. Two worlds
    typed through ``call``: a subject that is no safe segment by itself
    while the whole id is one (``blocked._x``, which ``decision_open``
    accepts, for it validates the id and not the subject), and a decision
    with a subject whose cycle has no units tree to list. On the code
    before this round the first world raised ``StoreRefused`` through the
    half's OSError-only guard (the confirmer's probe: the call exited 0,
    the decision read ``rejected``, and ``?? cycles/c-1/decisions/
    blocked._x.json`` and ``.md`` stayed uncommitted), and the second
    raised with the guard made ``raise`` — either way the flush was given
    nothing, the direction ORCH-1742's round forbids."""
    import shutil

    from tests.hooks.test_rules_order_decisions import call
    from tests.unit import wave_project
    from tests.unit.gate_project import STORY
    from vsdd.state.decisions import BLOCKED_REASONS, decision_open
    from vsdd.state.gitrun import git

    def flushed_no_open_record(root, typed):
        code, err, _rendered = call(str(root), typed)
        assert code == 0, err
        lines = git(root / ".factory", "status", "--porcelain",
                    check=True, timeout=10).splitlines()
        assert not [one for one in lines if "/decisions/" in one], lines

    # world one: the subject is no safe segment by itself; the whole id is
    ns = wave_project.make(tmp_path / "wu", [STORY, "S-9.02", "S-9.03"],
                           deps={"S-9.02": [STORY], "S-9.03": [STORY]})
    decision_open(ns.root, cycle=ns.cycle, kind="blocked",
                  packet="# blocked\n\nStuck.\n", subject="_x",
                  reason=BLOCKED_REASONS[0])
    flushed_no_open_record(ns.root, "blocked._x descope -- not wanted")

    # world two: the subject's cycle has no units tree
    nb = wave_project.make(tmp_path / "wn", [], deps={})
    units = nb.root / ".factory" / "cycles" / nb.cycle / "units"
    shutil.rmtree(units)
    decision_open(nb.root, cycle=nb.cycle, kind="blocked",
                  packet="# blocked\n\nStuck.\n", subject=STORY,
                  reason=BLOCKED_REASONS[0])
    flushed_no_open_record(nb.root, f"blocked.{STORY} descope -- not wanted")


def test_the_typed_call_leaves_the_cycles_other_records_uncommitted(tmp_path):
    """ORCH-1876: the typed road's partial flush names less than the cycle's
    whole tree — the settled decision's record and packet, the subject's
    unit record and the settle's request file — so a pile of uncommitted
    unit records in the cycle's own units tree no longer rides the call and
    stands after it as it stood before. On the base this test's pile assert
    fails: the call committed every record of the pile (the report's
    measure, through the hook entry: 1.9 s at two thousand uncommitted unit
    records of the cycle itself, the deadline passed at four thousand, and
    at six thousand the call cut with nothing committed)."""
    import json

    from tests.hooks.test_rules_order_decisions import call
    from tests.unit import wave_project
    from tests.unit.gate_project import STORY
    from vsdd.state.decisions import BLOCKED_REASONS, decision_open
    from vsdd.state.gitrun import git

    ns = wave_project.make(tmp_path / "w", [STORY, "S-9.02", "S-9.03"],
                           deps={"S-9.02": [STORY], "S-9.03": [STORY]})
    for i in range(3):
        story = f"S-41.{i + 1:02d}"
        wave_project._story_file(ns.root, story, cycle=ns.cycle, deps=[STORY])
        units_dir = ns.root / ".factory" / "cycles" / ns.cycle / "units"
        model = json.loads((units_dir / f"story.{STORY}.json").read_text())
        model["subject"] = story
        (units_dir / f"story.{story}.json").write_text(json.dumps(model) + "\n")

    decision_open(ns.root, cycle=ns.cycle, kind="blocked",
                  packet="# blocked\n\nStuck on the spike limit.\n",
                  subject=STORY, reason=BLOCKED_REASONS[0])

    def porcelain():
        return git(ns.root / ".factory", "status", "--porcelain", "-uall",
                   check=True, timeout=30).splitlines()

    before = porcelain()
    pile = [one for one in before if "/units/story.S-41." in one]
    assert len(pile) == 3, before

    code, err, _rendered = call(str(ns.root),
                                f"blocked.{STORY} descope -- not wanted")
    assert code == 0, err

    after = porcelain()
    # the settle's own files are committed: its record and packet, and the
    # subject's unit record, stand in the call's commit
    assert not [one for one in after if "/decisions/" in one], after
    assert not [one for one in after if f"/units/story.{STORY}.json" in one], after
    # the cycle's other unit records — the pile and every record the cycle
    # held beside it — ride no more: every units line the world stood with
    # but the subject's own still stands after the call
    units_after = [one for one in after if "/units/" in one]
    units_expected = [one for one in before if "/units/" in one
                      and f"/units/story.{STORY}.json" not in one]
    assert units_after == units_expected, after
    assert len([one for one in units_after if "/units/story.S-41." in one]) == 3, after

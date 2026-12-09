"""ORCH-1742's round (co-final-product-356): the typed road of a decision
commits the settled decision's own cycle's records and the settle's request
file, and no uncommitted file outside them.

The measure this round answers (the sweep of 2026-12-08, m1, equal on the
unit's base and its mark): the hook call of a typed decision ran the whole
flush, which checks and commits every uncommitted state file — 4.014 s at
1,003 stories, exit 10, ``decisions/runner_timeout``, the person told the
call was blocked while the descope stood recorded. The cure (rules/
decisions.py) gives the flush its paths: the tree of the settled decision's
own cycle (the record and its packet, and whatever else of that cycle
stands uncommitted: another unit's record rides it), and the request file
a settled ``spec-gap amend`` or ``blocked open-spike`` writes. The pile is
what stands outside those paths; uncommitted records inside the cycle's own
tree are still checked and committed by the call (the report's measure:
1.8 s at two thousand of them, the deadline passed at four thousand).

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
    recorded either way — and the cycle's records are committed by the
    call all the same; the wide guard the request listing sat under before
    threw the cycle's tree away with the fault, and the flush was given
    nothing to commit."""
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

"""The close-out round co-final-product-55: WB-catalogue-1, the shared
heading reader (state.artifacts.heading_lines) learning the tilde fence.

Measured on the base d847f584 (2026-12-06): a heading inside a ~~~ fence
was read as a heading by the walker, so F-RUNBOOK's judge
(flags.tree_checks.headed) passed a runbook whose only `## Kill switch`
heading sat inside a ~~~ fence, the write check answered `id_mismatch`
for a heading inside a ~~~ fence, and artifacts.criteria read a
criterion inside a ~~~ fence that story_unit.acs did not (the review
part-tk.json plays, each reproduced on the base before the change). The
owed rule is CommonMark's for both markers: a fence opens with three or
more of one marker, backtick or tilde, and closes with a run of the same
marker at least as long."""

from __future__ import annotations

import ast
from pathlib import Path

from vsdd.flags import tree_checks as TC
from vsdd.state import artifacts

TILDE_KILL_SWITCH = "~~~\n## Kill switch\nstep one\n~~~\n"
BACKTICK_KILL_SWITCH = "```\n## Kill switch\nstep one\n```\n"


def test_walker_hides_tilde_fenced_heading():
    """WB-catalogue-1: a heading inside a ~~~ fence is no heading. On the
    base d847f584 the walker answered [(1, 2, 'Kill switch')] here."""
    assert artifacts.heading_lines(TILDE_KILL_SWITCH) == []
    assert artifacts.heading_lines(BACKTICK_KILL_SWITCH) == []


def test_play_one_f_runbook_headed():
    """Play 1: through the flags-jobs judge the release gate reads — a
    `## Kill switch` heading inside a ~~~ fence is not present, as the
    ``` form always was; on the base d847f584 the tilde answer was True
    (F-RUNBOOK's page: 'A heading is present when the body holds it
    outside a code fence')."""
    assert TC.headed(TILDE_KILL_SWITCH, "Kill switch") is False
    assert TC.headed(BACKTICK_KILL_SWITCH, "Kill switch") is False


def test_play_two_write_check_item_headings():
    """Play 2: the write check's item-headings walk reads a ~~~ fence, so a
    fenced '## OAuth-2: ...' is no heading and raises no id_mismatch; on
    the base d847f584 the tilde body answered id_mismatch where the ```
    body answered []. The bare heading stays an offender."""
    registry = artifacts.registry()
    kind = registry.kinds["domain-spec"]
    rel = ".factory/probe/note.md"
    body = "## OAuth-2: an example heading\n"
    assert [p.code for p in artifacts._check_item_headings(registry, kind, rel, body)] == [
        "id_mismatch"
    ]
    fenced = "~~~markdown\n## OAuth-2: an example heading\n~~~\n"
    assert artifacts._check_item_headings(registry, kind, rel, fenced) == []
    fenced = "```markdown\n## OAuth-2: an example heading\n```\n"
    assert artifacts._check_item_headings(registry, kind, rel, fenced) == []


def test_play_three_criteria_and_acs_agree():
    """Play 3: the criteria reader and the verdict's acs read one body
    alike. On the base d847f584 the criterion inside the ~~~ fence was
    read by artifacts.criteria and missed by story_unit.acs."""
    from vsdd.state import story_unit

    body = "~~~markdown\n### AC-9 (BC-2.03.001)\n~~~\n\n### AC-1 (SC-1)\n"
    assert artifacts.criteria(body) == [("AC-1", ("SC-1",))]
    assert story_unit.acs(body) == ["AC-1"]


def test_walker_tilde_fence_with_a_backtick_line_inside():
    """WB-catalogue-1: a ``` line inside a ~~~ fence is the fence's
    content, neither a closer nor an opener; the tilde fence runs to a
    tilde run of at least its own length, so the '## Kill switch' after
    the inner ``` pair stays fenced. The base d847f584 answered
    [(5, 2, 'Kill switch')] on this body."""
    body = "~~~\n```\n~~~\n## Between\n```\n## Kill switch\n~~~\n"
    assert artifacts.heading_lines(body) == [(3, 2, "Between")]


def test_walker_backtick_fence_with_a_tilde_line_inside():
    """WB-catalogue-1: a ~~~ line inside a ``` fence neither closes nor
    opens anything — the answer the base gave and the widened rule keeps."""
    body = "```\n~~~\n## Kill switch\n~~~\n```\n## Real\n"
    assert artifacts.heading_lines(body) == [(5, 2, "Real")]


def test_walker_closing_run_at_least_as_long():
    """WB-catalogue-1: a fence closes by a run of the same marker at least
    as long as its opener, so '~~~' does not close a ```` fence (the
    reading the landed WR-importer-9 leg spells out for the importer's
    walker: a walker that closes on any three backticks loses the rest).
    The last body is confirm C1-2's break (1): a longer closer closes, and
    a closer rule of the opener's own length only would answer [] there."""
    assert artifacts.heading_lines("~~~~\n## K\n~~~\n## Real\n") == []
    assert artifacts.heading_lines("````\n## K\n```\nx\n```\n## R\n") == []
    assert artifacts.heading_lines("````\n## K\n````\n## Real\n") == [(3, 2, "Real")]
    assert artifacts.heading_lines("```\n## K\n````\n## Real\n") == [(3, 2, "Real")]


def test_tables_toggle_reads_both_markers():
    """WB-catalogue-1, the file's second fence toggle (_check_tables,
    'if it reads the same grammar: measure it' — measured on the base
    d847f584: the fenced malformed row answered table_malformed): table
    rows inside a ~~~ fence are no rows, as with ```. The last three
    bodies are confirm C1-2's breaks (2) and (3): a closed ~~~ fence
    releases the rows after it to the check, and a ``` line inside a ~~~
    fence (or a ~~~ line inside a ``` fence) is content, no closer."""
    registry = artifacts.registry()
    kind = registry.kinds["domain-spec"]
    rel = ".factory/probe/note.md"
    assert artifacts._check_tables(kind, rel, "~~~\n| a | b |\n| c | d | e |\n~~~\n") == []
    assert artifacts._check_tables(kind, rel, "```\n| a | b |\n| c | d | e |\n```\n") == []
    assert [p.code for p in artifacts._check_tables(
        kind, rel, "~~~\nx\n~~~\n| a | b |\n| c | d | e |\n")] == ["table_malformed"]
    assert artifacts._check_tables(
        kind, rel, "~~~\n```\n| a | b |\n| c | d | e |\n~~~\n") == []
    assert [p.code for p in artifacts._check_tables(
        kind, rel, "```\n~~~\n```\n| a | b |\n| c | d | e |\n")] == ["table_malformed"]


def test_tables_toggle_closing_run_at_least_as_long():
    """co-final-product-55-C2-1: the second toggle (_check_tables) closes a
    fence as the walker does, on a run of the same marker at least as long
    as the opener. A shorter run closes nothing, so the rows after it stay
    fenced and are no rows; a longer run closes and releases the rows after
    it to the check. Measured before this test stood, on the product's
    lines as the round's last mark 294435f8 has them: with the length
    clause taken out (any run of the marker closes) the first two bodies
    answered table_malformed, and with the clause made `==` (a longer run
    closes nothing) the last two answered [], and no test of the round
    failed under either."""
    registry = artifacts.registry()
    kind = registry.kinds["domain-spec"]
    rel = ".factory/probe/note.md"
    rows = "| a | b |\n| c | d | e |\n"
    assert artifacts._check_tables(kind, rel, "~~~~\n~~~\n" + rows + "~~~~\n") == []
    assert artifacts._check_tables(kind, rel, "````\n```\n" + rows + "````\n") == []
    assert [p.code for p in artifacts._check_tables(
        kind, rel, "```\nx\n````\n" + rows)] == ["table_malformed"]
    assert [p.code for p in artifacts._check_tables(
        kind, rel, "~~~\nx\n~~~~\n" + rows)] == ["table_malformed"]


def _base_heading_lines(body: str) -> list[tuple[int, int, str]]:
    """The base's walker, verbatim of commit d847f584: the fence toggle
    read backticks only. Serves the bound below alone."""
    found: list[tuple[int, int, str]] = []
    fenced = False
    for index, line in enumerate(body.splitlines()):
        stripped = line.strip()
        if stripped.startswith("```"):
            fenced = not fenced
            continue
        if fenced or not stripped.startswith("#"):
            continue
        level = len(stripped) - len(stripped.lstrip("#"))
        text = stripped[level:].strip()
        if text:
            found.append((index, level, text))
    return found


def _rule_backtick_only(body: str) -> list[tuple[int, int, str]]:
    """The base's walker plus the owed closing rule, backtick fences only:
    the reference for the bound below, written from the rule itself, not
    from the product's code."""
    found: list[tuple[int, int, str]] = []
    fenced = False
    opened = 3
    for index, line in enumerate(body.splitlines()):
        stripped = line.strip()
        if stripped.startswith("```"):
            run = len(stripped) - len(stripped.lstrip("`"))
            if fenced:
                if run >= opened:
                    fenced = not fenced
            else:
                fenced = not fenced
                opened = run
            continue
        if fenced or not stripped.startswith("#"):
            continue
        level = len(stripped) - len(stripped.lstrip("#"))
        text = stripped[level:].strip()
        if text:
            found.append((index, level, text))
    return found


def test_bound_on_tilde_free_bodies(monkeypatch):
    """WB-catalogue-1's bound, shown over the tree's corpus: for a body
    with no ~~~ in it, the walker answers as the base's did, unless the
    body's own backtick runs are unequal, where the owed closing rule
    (a run at least as long closes) is the only thing that moves, and
    `criteria` and `headed` move with the walker they read — their base
    answers are recomputed here through the base's walker, monkeypatched
    in place of artifacts.heading_lines, as confirm C1-2's break (4)
    asks. The comparisons carry the line index, the third datum `headed`
    reads. The corpus is every .md under the tree (the shipped pages,
    templates and fixtures) and every string constant of the landed
    tests, deduplicated."""
    tree = Path(__file__).resolve().parents[2]  # next/: nothing above is read

    def corpus():
        for md in sorted(tree.rglob("*.md")):
            parts = md.parts
            if ".venv" in parts or "__pycache__" in parts or "node_modules" in parts:
                continue
            yield md.relative_to(tree), md.read_text(encoding="utf-8", errors="ignore")
        for py in sorted((tree / "tests").rglob("*.py")):
            if "__pycache__" in py.parts:
                continue
            try:
                module = ast.parse(py.read_text(encoding="utf-8", errors="ignore"))
            except SyntaxError:
                continue
            for node in ast.walk(module):
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    yield py.relative_to(tree), node.value

    def uneven_runs(body: str) -> bool:
        runs = {
            len(line) - len(line.lstrip("`"))
            for line in body.splitlines()
            if line.strip().startswith("```")
        }
        return len(runs) > 1

    seen: set[str] = set()
    checked = 0
    for where, body in corpus():
        if "~~~" in body or body in seen:
            continue
        seen.add(body)
        walked = artifacts.heading_lines(body)
        crit = artifacts.criteria(body)
        headed = TC.headed(body, "kill switch")
        rule = _rule_backtick_only(body)
        assert walked == rule, where
        base_walked = _base_heading_lines(body)
        if not uneven_runs(body):
            # The owed rule is idle on this body: the base's every answer stands.
            assert walked == base_walked, where
            with monkeypatch.context() as m:
                m.setattr(artifacts, "heading_lines", _base_heading_lines)
                base_crit = artifacts.criteria(body)
                base_headed = TC.headed(body, "kill switch")
            assert crit == base_crit, where
            assert headed == base_headed, where
        checked += 1
    assert checked > 1000  # measured 56,125 deduplicated bodies, 2026-12-06

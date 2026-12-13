"""The close-out round ``co-skills-lint``'s own guards.

Fast companions to the loudness battery of
``tests/lint/test_skills_authoring_files.py`` (no generated loop, no hook
subprocess here): every kind that has a root is judged through one helper by
the root rule and the walls check alike, the ``TaskWordsFound`` quotation is
the closed table's and no other, the fragments of ``## Inputs`` are the head
list and no procedure debris, and each refusal branch the round's loudness
breaks exercise is refused by its rule alone -- problems empty with that rule
silenced (widen-skills-authoring-r4-C1-2, r5-C2-1, r5-C2-2, r5-C1-2).
"""

import json
import re
import shutil
from pathlib import Path

import pytest

from tests.tree import ROOT, tree_path
from tests.lint import test_skills_authoring_files as L
from tests.unit import test_skills_authoring_support as S


def _scratched(tmp_path: Path, name: str) -> Path:
    plugin = tmp_path / name / "plugins" / "vsdd-factory"
    for n in S.NAMES:
        shutil.copytree(L.PLUGIN / "skills" / n, plugin / "skills" / n)
    shutil.copytree(L.PLUGIN / "agents", plugin / "agents")
    shutil.copytree(L.PLUGIN / "methods", plugin / "methods")
    return plugin


def _written(plugin: Path, method: str, entries: tuple) -> Path:
    """The scratch method file with the variant row's rendering in it, so
    equality holds and the typed rules have their say."""
    path = plugin / "methods" / f"{method}.md"
    shipped = path.read_text(encoding="utf-8")
    old = L._render_sentence(L._ctx_for(L.PLUGIN, method), L.ON_DEMAND_ROWS[method])
    new = L._render_sentence(L._ctx_for(plugin, method), entries)
    if old and old in shipped:
        path.write_text(shipped.replace(old, new, 1), encoding="utf-8")
    return path


def test_roots_of_holds_every_kind_with_a_root():
    """The one table of roots: Glob, TaskWordsGlob and TaskWordsFound give
    their root, every kind without one gives none."""
    assert L._roots_of(L.Glob(root="`<project dir>/.factory/specs`")) == (
        "`<project dir>/.factory/specs`",)
    assert L._roots_of(L.TaskWordsGlob(root="the project directory line")) == (
        "the project directory line",)
    assert L._roots_of(L.TaskWordsFound(root="the Stories directory line",
                                        quote="epic and the contracts")) == (
        "the Stories directory line",)
    for carrier in (L.Label(name="the Scope"), L.TaskWords(), L.None_(),
                    L.DeclaredNone(), L.ContractGlob(), L.FirstEmpty()):
        assert L._roots_of(carrier) == (), carrier


def test_walls_judge_taskfound_roots(tmp_path, monkeypatch):
    """The walls check reads every root through ``_roots_of``: a
    TaskWordsFound rooted in ``<project dir>/.factory/holdout`` is judged and
    named for the story-writer, whose walls row may not read it
    (widen-skills-authoring-r5-C2-1; the shipped story row's directory-line
    root is no state directory and stays unjudged)."""
    row = L.ON_DEMAND_ROWS["story"]
    entries = ((row[0][0],
                L.TaskWordsFound(root="`<project dir>/.factory/holdout`",
                                 quote="epic and the contracts")),) + row[1:]
    plugin = _scratched(tmp_path, "walls-found")
    _written(plugin, "story", entries)
    monkeypatch.setitem(L.ON_DEMAND_ROWS, "story", entries)
    monkeypatch.setattr(L, "_walls_allow", lambda agent, rel: rel != ".factory/holdout")
    named = L.method_dispatch_problems(plugin)
    assert any("methods/story.md" in p and "may not read" in p and "holdout" in p
               for p in named), named
    monkeypatch.setattr(L, "_walls_allow", lambda agent, rel: True)
    assert L.method_dispatch_problems(plugin) == []


def test_taskfound_quote_is_the_tables(tmp_path, monkeypatch):
    """The quotation is the method's own entry in ``_TASKFOUND_QUOTES`` and no
    other (widen-skills-authoring-r5-C2-1): the shipped rows carry exactly
    the table's, a foreign quote is refused, and a TaskWordsFound in a review
    row is refused for the row it stands in."""
    for method, at in (("story", 0), ("spec-delta", 2)):
        carrier = L.ON_DEMAND_ROWS[method][at][1]
        assert carrier.quote == L._TASKFOUND_QUOTES[method], method
    # A content word of each table entry stands in the ## Inputs fragment of
    # its method's head (co-skills-lint-C1-1): the table is tied to the
    # method's text, so a head that changes leaves no quote lawful unseen.
    for method, at in (("story", 0), ("spec-delta", 2)):
        head_ctx = L._ctx_for(L.PLUGIN, method)
        fragment = L._frag_of(head_ctx, L.ON_DEMAND_ROWS[method][at][0])
        words = re.findall(r"[a-z][a-z'-]{3,}", L._TASKFOUND_QUOTES[method].lower())
        assert fragment and any(L._has(fragment, word) for word in words), (method, fragment)
    ctx = L._ctx_for(L.PLUGIN, "story")
    foreign = L.TaskWordsFound(root="the Stories directory line",
                               quote="epic, or every story file there is,")
    problems = L._taskfound_rule("story", ctx, L.ON_DEMAND_ROWS["story"][0][0], foreign)
    assert any("is not the one _TASKFOUND_QUOTES gives methods/story.md" in p for p in problems), problems
    lawful = L.ON_DEMAND_ROWS["story"][0][1]
    assert L._taskfound_rule("story", ctx, L.ON_DEMAND_ROWS["story"][0][0], lawful) == []
    row = L.ON_DEMAND_ROWS["review-stories"]
    entries = row[:2] + (("the module map",
                          L.TaskWordsFound(root="`<project dir>/.factory/specs`",
                                           quote="epic and the contracts")),) + row[3:]
    plugin = _scratched(tmp_path, "quote-review")
    _written(plugin, "review-stories", entries)
    monkeypatch.setitem(L.ON_DEMAND_ROWS, "review-stories", entries)
    named = L.method_dispatch_problems(plugin)
    assert any("stand in a review row" in p for p in named), named
    monkeypatch.setattr(L, "_taskfound_rule", lambda *a, **k: [])
    assert L.method_dispatch_problems(plugin) == []


def test_fragments_hold_no_procedure_debris():
    """The fragments of ``## Inputs`` are the head list: the cut at "Use
    paths as given" leaves no marker debris behind, whichever punctuation the
    method writes -- the semicolon methods' 'build none' tail is gone
    (widen-skills-authoring-r4-C1-2, heads taken from the fragments). The
    prose tails that stand before the marker in docs's own wording are the
    measured remainder of widen-skills-authoring-r5-C1-2's open list, whose
    coverage-over-every-row needs that method's sentence changed."""
    for method in sorted(L._dispatched_methods(L.PLUGIN)):
        ctx = L._ctx_for(L.PLUGIN, method)
        assert "build none" not in ctx.fragments, method
        for fragment in ctx.fragments:
            assert not fragment.startswith("use paths as given"), (method, fragment)


_BRANCH_CASES = (
    ("taskfound-review", "review-stories", "taskfound-review", "_taskfound_rule",
     "stand in a review row"),
    ("taskfound-head", "story", "taskfound-head", "_taskfound_rule",
     "no word of the quotation"),
    ("taskglob-review", "review-stories", "taskglob-review", "_taskglob_rule",
     "stand in a review row"),
    ("task-review", "review-stories", "task-review", "_task_rule",
     "stand in a review row"),
    ("label-block", "review-specs", "label-block", "_label_rule",
     "is no label of the review prompt block"),
    ("tail", "review-specs", "tail", "_root_rule", "is no path tail"),
    ("root-pairing", "review-specs", "root-pairing", "_root_rule",
     "against the lens pairing"),
    ("pair-entry", "review-specs", "pair-entry", "_scope_pair_rule", "has no entry"),
    ("root-review-block", "review-system", "root-review-block", "_root_rule",
     "is no root the review prompt block gives"),
    ("cites-noglob", "review-story-diff", "cites-noglob", "_relation_rule",
     "cites a head no Glob found"),
    ("root-author", "architecture", "root-author", "_root_rule",
     "which the skill gives no row that dispatches it"),
    ("dirline-author", "architecture", "dirline-author", "_label_rule",
     "which the skill gives no row that dispatches it"),
    ("noun", "docs", "noun", "_task_rule", "is of no closed table"),
    ("declared-nohead", "review-diff", "declared-nohead", "_declared_rule",
     "is no head of ## Inputs"),
)


def _entries_for(case: str) -> tuple:
    rows = L.ON_DEMAND_ROWS
    if case == "taskfound-review":
        row = rows["review-stories"]
        return row[:2] + (("the module map",
                           L.TaskWordsFound(root="`<project dir>/.factory/specs`",
                                            quote="epic and the contracts")),) + row[3:]
    if case == "taskfound-head":
        # The method's own quotation under another head of its row
        # (co-skills-lint-C1-1): the table's entry, a wrong head.
        row = rows["story"]
        return row[:1] + ((row[1][0], row[0][1]),) + row[2:]
    if case == "taskglob-review":
        row = rows["review-stories"]
        return row[:2] + (("the module map",
                           L.TaskWordsGlob(root="`<project dir>/.factory/specs`",
                                           quote="widgets")),)
    if case == "task-review":
        row = rows["review-stories"]
        return row[:2] + (("the module map", L.TaskWords()),) + row[3:]
    if case == "label-block":
        row = rows["review-specs"]
        return row[:2] + (("the brief", L.Label(name="the Brief")),) + row[3:]
    if case == "tail":
        row = rows["review-specs"]
        return row[:2] + (("the brief", L.Glob(root="`<project dir>/.factory/specs`",
                                               tail="Brief.md")),) + row[3:]
    if case == "root-pairing":
        row = rows["review-specs"]
        return row[:1] + (("the contracts of the unit", L.Glob(root="the Scope")),) + row[2:]
    if case == "pair-entry":
        return rows["review-specs"][1:]
    if case == "root-review-block":
        row = rows["review-system"]
        return row[:1] + (("the subsystem's architecture and properties",
                           L.Glob(root="the Architecture directory line")),) + row[2:]
    if case == "cites-noglob":
        row = rows["review-story-diff"]
        return row[:1] + (("the changed files",
                           L.Relation(form="cites", target="the diff patch")),) + row[2:]
    if case == "root-author":
        row = rows["architecture"]
        return row[:1] + (("the scope", L.Glob(root="the Research directory line")),) + row[2:]
    if case == "dirline-author":
        row = rows["architecture"]
        return row[:1] + (("the scope", L.Label(name="the Analysis directory line")),) + row[2:]
    if case == "noun":
        row = rows["docs"]
        return row[:1] + (("the scope", L.TaskWords(noun="widget")),) + row[2:]
    if case == "declared-nohead":
        return (("the claims of the items", L.DeclaredNone()),)
    raise AssertionError(case)


@pytest.mark.parametrize("case", [case[0] for case in _BRANCH_CASES])
def test_refusal_branch_is_refused_by_its_rule_alone(case, tmp_path, monkeypatch):
    """Each refusal branch the round's loudness breaks exercise: the case is
    named by its rule's own words, and the problems are empty when that rule
    alone is silenced (widen-skills-authoring-r4-C1-2)."""
    _case, method, _name, rule, needle = next(c for c in _BRANCH_CASES if c[0] == case)
    entries = _entries_for(case)
    plugin = _scratched(tmp_path, f"branch-{case}")
    _written(plugin, method, entries)
    monkeypatch.setitem(L.ON_DEMAND_ROWS, method, entries)
    named = L.method_dispatch_problems(plugin)
    assert any(f"methods/{method}.md" in p and needle in p for p in named), (case, needle, named)
    monkeypatch.setattr(L, rule, lambda *a, **k: [])
    assert L.method_dispatch_problems(plugin) == [], (case, rule)


def test_the_break_table_keeps_itself_honest():
    """The one test over this round's own break table
    (``next/tests/unit/co_skills_lint_breaks.json``): every entry's file
    exists, the old text stands in it exactly once, old and new differ, and
    every named test id names a test of this tree."""
    table_path = Path(__file__).resolve().parent / "co_skills_lint_breaks.json"
    table = json.loads(table_path.read_text(encoding="utf-8"))
    assert isinstance(table, list) and table, "the break table is a non-empty array"
    ids = [entry["id"] for entry in table]
    assert len(ids) == len(set(ids)), "every break is named once"
    for entry in table:
        target = tree_path(entry["file"])
        assert target.is_file(), f"{entry['id']}: {entry['file']} does not exist"
        text = target.read_text(encoding="utf-8")
        assert entry["old"] != entry["new"], f"{entry['id']}: old and new are the same"
        found = text.count(entry["old"])
        assert found == 1, f"{entry['id']}: the old text stands {found} times, not once"
        assert entry["tests"], f"{entry['id']}: names no test"
        for test_id in entry["tests"]:
            file_part, _, name = test_id.partition("::")
            source = ROOT / file_part
            assert source.is_file(), f"{entry['id']}: {file_part} does not exist"
            bare = name.partition("[")[0]
            assert f"def {bare}(" in source.read_text(encoding="utf-8"), (
                f"{entry['id']}: {bare} is not a test of {file_part}"
            )

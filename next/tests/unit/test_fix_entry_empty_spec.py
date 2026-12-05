"""The round trip of an entry text whose ``spec`` is empty (ORCH-474; the
ruling of the round fix-entry-empty-spec, 2026-12-04).

An entry text in a decision record is ``<ecosystem>:<name>``, one space, the
``spec`` to the end. A dependency the manifest names with no constraint —
``ruff``, or a first ``pyproject.toml``'s ``hatchling`` under
``[build-system] requires`` — has an empty ``spec``, so the readers write
``pypi:ruff ``: one space, nothing after it. ``parse_entry`` refused that
text, so a merge decision a person approved added nothing to the approved
list, every later reason carried ``the decision ... holds a bad entry
text``, and the next story asked the person again. Measured on the base
43a13ded (2026-12-04, the round's measure): the approval of ``pypi:ruff ``
approved nothing and the note read ``the decision merge.S-9.01 holds a bad
entry text``; the second story whose manifest added the same entry waited
again with ``dependency pypi:ruff  (the decision merge.S-9.01 holds a bad
entry text)``.

Which readers can write an empty spec: the pypi readers (a bare name in
``pyproject.toml``'s ``project.dependencies``, ``optional-dependencies``,
``dependency-groups`` or ``build-system.requires``, or a bare line of a
requirements file), npm and cargo (a value of ``""``). ``go.mod`` cannot: a
``require`` line is ``<path> <version>``, two words. Tests ``fes``.
"""

from __future__ import annotations

import ast
from pathlib import Path

from tests.design import design_path
from tests.unit import delivery_governed_fixtures as gf
from tests.unit import delivery_fixtures as fx
from tests.unit import story_progress

PLUGIN = Path(fx.__file__).resolve().parents[2] / "plugins" / "vsdd-factory"


def _topic() -> Path:
    """governed-delivery.md, read through the design's one reader: the spec
    beside this tree today, the copy under tests/design after cutover step
    X8 (never a path built from the spec's own folder)."""
    return design_path("topics/governed-delivery.md")


# ------------------------------------------------------------ the round trip ---


def test_the_round_trip_of_an_unconstrained_entry_of_each_reader():
    """5.4 (3): ``parse_entry`` reads back the entry text every reader that
    can write an empty spec wrote — the round trip the first confirmers
    measured broken (ORCH-474)."""
    from vsdd.delivery import dependencies

    entries = [
        # pyproject: project.dependencies
        dependencies.read(
            "pyproject.toml", '[project]\nname = "p"\ndependencies = ["ruff"]\n').entries[0],
        # pyproject: project.optional-dependencies
        dependencies.read(
            "pyproject.toml",
            '[project]\nname = "p"\n[project.optional-dependencies]\nlint = ["ruff"]\n',
        ).entries[0],
        # pyproject: dependency-groups
        dependencies.read(
            "pyproject.toml",
            '[project]\nname = "p"\n[dependency-groups]\ndev = ["ruff"]\n').entries[0],
        # pyproject: build-system.requires
        dependencies.read(
            "pyproject.toml",
            '[build-system]\nrequires = ["hatchling"]\nbuild-backend = "hatchling.build"\n',
        ).entries[0],
        # requirements
        dependencies.read("requirements.txt", "ruff\n").entries[0],
        # package.json and Cargo.toml: a value of ""
        dependencies.read("package.json", '{"dependencies": {"x": ""}}').entries[0],
        dependencies.read("Cargo.toml", '[dependencies]\nx = ""\n').entries[0],
    ]
    assert all(entry.spec == "" for entry in entries)
    for entry in entries:
        assert dependencies.parse_entry(dependencies.entry_text(entry)) == entry, entry


def test_go_mod_cannot_write_an_empty_spec():
    """``go.mod``'s require line is ``<path> <version>``, two words: its
    reader writes no empty spec, so no round trip is owed for one."""
    from vsdd.delivery import dependencies

    made = dependencies.read("go.mod", "module m\n\nrequire github.com/rs/xid\n")
    assert made is None
    made = dependencies.read("go.mod", "module m\n\nrequire github.com/rs/xid v1.5.0\n")
    assert made.entries[0].spec == "v1.5.0"


def test_a_text_without_the_space_is_still_none():
    """A text without the space stays outside the grammar: the landed
    assertion of
    tests/unit/test_delivery_governed_deps.py::test_entry_texts_round_trip
    stands."""
    from vsdd.delivery import dependencies

    assert dependencies.parse_entry("pypi:requests") is None
    assert dependencies.parse_entry("pypi:") is None


def test_two_spaces_keep_the_second_in_the_spec():
    """The second space of a text stays in the ``spec``, as before the
    round's change."""
    from vsdd.delivery import dependencies

    entry = dependencies.Entry("pypi", "ruff", " >=0.5")
    assert dependencies.parse_entry("pypi:ruff  >=0.5") == entry
    assert dependencies.parse_entry(dependencies.entry_text(entry)) == entry


# --------------------------------------------------------- the approved list ---


def test_an_approved_merge_decision_of_an_empty_spec_approves_it(tmp_path):
    """The measure's middle case through ``dependencies.approved``: a merge
    decision a person approved, whose ``dependencies`` hold ``pypi:ruff ``
    — the text ``entry_text`` writes for a dependency a manifest names with
    no constraint — puts the entry on the approved list, and the note is
    empty."""
    from vsdd.delivery import dependencies
    from vsdd.state.decisions import decision_open, settle_decision

    ns = fx.deliverable(tmp_path)
    gf.dependencies_toml(ns.root, [
        {"ecosystem": "pypi", "name": "requests", "version": ">=2.30"}])
    decision_open(ns.root, cycle=fx.CYCLE, kind="merge", subject=fx.STORY,
                  dependencies=["pypi:ruff "], packet="# m")
    # settled long after init's own approved spec decision: equal is not
    # later (D33-7), and a settle in the same second would read so
    settle_decision(ns.root, f"merge.{fx.STORY}@{fx.CYCLE}", "approve", [], "",
                    story_progress.SESSION, now="3000-01-01T00:00:00Z")
    approved = dependencies.approved(ns.root)
    assert any(one == dependencies.Entry("pypi", "ruff", "") for one in approved.entries)
    assert dependencies.matches(approved, dependencies.Entry("pypi", "ruff", ""))
    assert approved.note == ""


def test_a_second_story_adding_the_same_entry_opens_no_decision(tmp_path):
    """The measure's end, played whole: the first story's manifest adds
    ``ruff`` with no constraint, the person approves the merge decision its
    wait record carries, and the second story — its own manifest adds the
    same entry — is delivered with no dependency reason and opens no
    decision."""
    from tests.unit import story_ready
    from vsdd.delivery import dependencies
    from vsdd.state.admission import admit as admit_story
    from vsdd.state.cycles import closure_update
    from vsdd.state.decisions import decision_open, decisions_list, settle_decision
    from vsdd.state.digests import spec_digest

    ns = fx.deliverable(tmp_path)
    gf.dependencies_toml(ns.root, [
        {"ecosystem": "pypi", "name": "requests", "version": ">=2.30"}])
    decision_open(ns.root, cycle=fx.CYCLE, kind="spec", packet="# s",
                  digest=spec_digest(ns.root)[0])
    settle_decision(ns.root, f"spec@{fx.CYCLE}", "approve", [], "",
                    story_progress.SESSION, now="2000-01-01T00:00:00Z")

    gf.worktree_write(ns.root, "requirements.txt", "ruff\n")
    fx.refresh(ns.root, fx.STORY)
    out = fx.work(ns.root, run=ns.run)
    assert out["state"] == "awaiting_merge", out
    assert out["needs_person"] == "dependency"
    delivery = (fx.closure_of(ns.root, fx.STORY).get("delivery") or {})
    assert delivery["dependencies"] == ["pypi:ruff "]

    # the second story is admitted while the first waits: its base lacks the
    # entry its manifest adds
    closure_update(ns.root, fx.CYCLE, "plan", "",
                   lambda record: record["waves"].update({"w1": ["S-9.01", "S-9.02"]}))
    story_ready._story_file(ns.root, "S-9.02", cycle=fx.CYCLE)
    fx.set_kind(ns.root, "S-9.02", "feature")
    admit_story(ns.root, cycle=fx.CYCLE, story="S-9.02", run=ns.run, admitted_by=ns.run)

    # the person approves the first story's merge decision, carrying the
    # entry texts the wait record holds
    gf.decide_merge(ns.root, fx.STORY, digest=delivery["patch_id"],
                    dependencies=delivery["dependencies"])
    assert fx.work(ns.root, run=ns.run)["state"] == "merged"

    tree = fx.story_tree(ns.root, "S-9.02")
    # the same entry, written by another manifest the first story's merge did
    # not land: the story's delta against the target holds the entry again
    (tree / "pyproject.toml").write_text(
        '[project]\nname = "second"\nversion = "0.1.0"\n\n'
        '[dependency-groups]\ndev = ["ruff"]\n', encoding="utf-8")
    fx._git(tree, "add", "-A")
    fx._git(tree, "commit", "-qm", "the second story's manifest")
    fx.refresh(ns.root, "S-9.02")
    out2 = fx.work(ns.root, story="S-9.02", run=ns.run)
    assert out2["state"] == "merged", out2
    assert "dependency " not in out2["detail"], out2
    assert not any(record.get("id", "") == "merge.S-9.02"
                   for _qualified, record in decisions_list(ns.root, kind="merge"))
    assert dependencies.Entry("pypi", "ruff", "") in dependencies.approved(ns.root).entries


# -------------------------------------------------------- the topic follows ---


def test_the_topic_says_the_spec_may_be_empty():
    """The topic's entry-text sentence carries the empty-spec clause: the
    design follows what the readers write and ``parse_entry`` reads
    (the ruling's third act)."""
    topic = _topic()
    assert "the `spec` may be empty" in topic.read_text(encoding="utf-8"), topic


_GUARD = "test_the_module_builds_no_road_to_the_spec_folder"


def test_the_module_builds_no_road_to_the_spec_folder():
    """The module reads the topic only through the design's one reader, by
    the ast: outside this guard's own body it holds no string constant
    ``rewrite`` and no single-step ``.parent`` climb of the tree's root —
    the road built from the spec's own folder, which dies with a
    FileNotFoundError once cutover step X8 has removed ``rewrite/`` — and
    ``_topic`` calls ``design_path`` with the topic's path relative to the
    design's home. The guard of the break row
    ``fes-topic-road-built-from-rewrite``: staged, the break leaves
    ``test_the_topic_says_the_spec_may_be_empty`` green (the spec stands
    beside the tree), so the row names this cheap test, which fails on the
    break at once, as release-tools' ``test_the_readers_pass_as_after_x8``
    does in about ninety seconds."""
    module = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    trees = [list(ast.walk(node)) for node in module.body
             if not (isinstance(node, ast.FunctionDef) and node.name == _GUARD)]

    def gather(want):
        return [item for tree in trees for item in tree if want(item)]

    constants = {node.value for node in gather(lambda n: isinstance(n, ast.Constant))
                 if isinstance(node.value, str)}
    assert "rewrite" not in constants, sorted(name for name in constants if "rewr" in name)
    assert not gather(lambda n: isinstance(n, ast.Attribute) and n.attr == "parent"), \
        "a .parent climb of the tree's root is back"
    topic = next(node for node in module.body
                 if isinstance(node, ast.FunctionDef) and node.name == "_topic")
    calls = [node for node in ast.walk(topic) if isinstance(node, ast.Call)
             and isinstance(node.func, ast.Name) and node.func.id == "design_path"]
    assert calls and any(argument.value == "topics/governed-delivery.md"
                         for argument in calls[0].args
                         if isinstance(argument, ast.Constant)), "design_path is not the read"

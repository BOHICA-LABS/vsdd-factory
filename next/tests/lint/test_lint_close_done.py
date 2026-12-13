"""T18, T21: the lint's close, done (lint-close.md section 7).

``done::live`` -- with the switch on, every half that waited holds on the
tree, with no exemption: the design's commands and the registered ones agree
both ways; every roster name stands on disk; every design schema is shipped
and every mapped schema has its file; every rule of tables/rules.toml has its
row; every relayed schema is shipped; the changelog's clause (c) holds; every
mention and every [callers] entry names a registered command; every method
file is reached; every documented event type is emitted; every ``open`` cell
of tests/lint/checks.toml is empty. A half that fails is named with its
problems, each read live from the tree: nothing here pins a count or a list
of the tree's names.

``done::open_cells`` -- D16: every ``open`` cell is ``""``; L-DOC's may hold
the clause on the generated pages only while ``tools/gen_reference.py`` is no
file, and may be ``""`` then too: no fixed text is required. ``done::tag`` --
RT-F3: ``version_tagged`` reads the tag ``tools/release.py`` makes,
``vsdd-factory--v<version>``. ``done::ruff`` -- T21, LINT-F1: ``RUFF_KNOWN``
is empty and ruff is clean. ``done::version`` -- RT-F7: ``plugin_manifest``
reads the version form and the newest released heading by
``tools/release.py``'s own readers (WR-lint-close-8).
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tomllib
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"
CHECKS = NEXT / "tests" / "lint" / "checks.toml"
GENERATOR = NEXT / "tools" / "gen_reference.py"
if str(PLUGIN / "py") not in sys.path:
    sys.path.insert(0, str(PLUGIN / "py"))


def _load(name: str, relative: str):
    spec = importlib.util.spec_from_file_location(name, NEXT / relative)
    module = importlib.util.module_from_spec(spec)
    assert spec is not None and spec.loader is not None
    spec.loader.exec_module(module)
    return module


CK = _load("vsdd_check_done", "tools/check.py")
SL = _load("vsdd_sl_done", "tests/lint/shipped_lint.py")
RL = _load("vsdd_roster_done", "tests/lint/test_roster_lint.py")
EV = _load("vsdd_events_done", "tests/lint/test_lint_close_events.py")
RT = _load("vsdd_release_done", "tools/release.py")

#: The one clause L-DOC's cell may hold, and only while the generator of the
#: reference pages is no file (D16; RESOLUTIONS-tree.md L3).
GEN_CLAUSE = "the generated reference pages wait for docs-user's gen_reference --check (D2's SKIP line)"


def open_cell_problems(table: dict, generator_present: bool) -> list[str]:
    """D16: every ``open`` cell of the checks table is ``""``. L-DOC's may
    hold ``GEN_CLAUSE`` instead, and only while the generator is absent: the
    clause is allowed then, never required, and once the generator is a file
    only ``""`` passes. A row with no cell is named too; no row: cannot
    measure."""
    if not table:
        return ["cannot measure: the checks table holds no row"]
    problems: list[str] = []
    for row_id, row in sorted(table.items()):
        if "open" not in row:
            problems.append(f"[{row_id}] has no open cell")
            continue
        cell = row["open"]
        allowed = ("", GEN_CLAUSE) if row_id == "L-DOC" and not generator_present else ("",)
        if cell not in allowed:
            problems.append(
                f"[{row_id}].open is {cell!r}, wanted {' or '.join(repr(a) for a in allowed)}: "
                "no half waits once COMPLETE is on"
                + ("" if row_id != "L-DOC" else ", and L-DOC's clause stands only while tools/gen_reference.py is no file")
            )
    return problems


def _schema_halves() -> list[str]:
    shipped = {path.name for path in (PLUGIN / "schemas").glob("*.schema.json")}
    return CK.schema_name_problems(shipped, CK.COMPLETE)


def _relay_half() -> list[str]:
    try:
        CK.relayed_outputs_require_every_property()
    except CK.CheckError as exc:
        return [str(exc)]
    return []


def _rule_rows() -> list[str]:
    from vsdd.hooks import registry

    table = tomllib.loads(CK.design_path("tables/rules.toml").read_text(encoding="utf-8"))
    order = [key.removeprefix("rules.") for key in table.get("rules", {})]
    return SL.rule_order_problems([row.id for row in registry.RULES], order, CK.COMPLETE)


def _changelog_half() -> list[str]:
    version = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    text = (NEXT / "CHANGELOG.md").read_text(encoding="utf-8")
    return SL.changelog_problems(text, version, SL.version_tagged(NEXT, version), CK.COMPLETE)


def _mention_half() -> list[str]:
    texts, problems = SL.shipped_texts(PLUGIN)
    return problems + SL.mention_problems(texts, SL.command_names(CK.COMPLETE))


def _callers_half() -> list[str]:
    walls = tomllib.loads((PLUGIN / "py" / "vsdd" / "policy" / "walls.toml").read_text(encoding="utf-8"))
    return SL.callers_problems(walls, SL.command_names(CK.COMPLETE))


def _reach_half() -> list[str]:
    methods = tomllib.loads(CK.design_path("tables/methods.toml").read_text(encoding="utf-8"))
    steps = tomllib.loads(CK.design_path("tables/step-methods.toml").read_text(encoding="utf-8"))
    kinds = tomllib.loads((PLUGIN / "py" / "vsdd" / "policy" / "artifacts.toml").read_text(encoding="utf-8"))
    return SL.reach_problems(
        PLUGIN, {row["name"]: row for row in methods["method"]}, steps["step"],
        kinds.get("story-kind") or [], CK.COMPLETE,
    )


def _event_half() -> list[str]:
    documented = set(EV.OE.documented_types())
    return SL.never_emitted_problems(documented, EV.emitted_types(), {})


def live_problems() -> dict[str, list[str]]:
    """Every half that waited, read live with the switch the tree holds, and
    no exemption passed."""
    switch = [] if CK.COMPLETE is True and SL.COMPLETE is CK.COMPLETE else [
        f"COMPLETE is {CK.COMPLETE!r} in tools/check.py: the halves below wait in silence; set it to True"
    ]
    return {
        "the switch": switch,
        "design commands": SL.design_command_problems(
            SL.command_names_design(), SL.command_names_registered(), CK.COMPLETE
        ),
        "roster names on disk": RL.absence_problems(PLUGIN, RL.load_roster()),
        "schemas": _schema_halves(),
        "relayed schemas": _relay_half(),
        "rule rows": _rule_rows(),
        "changelog clause (c)": _changelog_half(),
        "mentions": _mention_half(),
        "callers": _callers_half(),
        "method reach": _reach_half(),
        "event types": _event_half(),
        "open cells": open_cell_problems(tomllib.loads(CHECKS.read_text(encoding="utf-8")), GENERATOR.is_file()),
    }


def test_live():
    """T18 :: done::live -- the tree clean with the switch on, no half
    skipped and nothing exempt."""
    found = {half: problems for half, problems in live_problems().items() if problems}
    assert found == {}, "\n".join(f"{half}: {problem}" for half, problems in found.items() for problem in problems)


class TestOpenCells:
    """T18 :: done::open_cells -- D16 worked, then the live table."""

    def _with(self, doc_cell: str, man_cell: str = "") -> dict:
        return {"L-MAN": {"home": "tools/check.py", "open": man_cell}, "L-DOC": {"home": "x", "open": doc_cell}}

    def test_the_clause_with_the_generator_absent_passes(self):
        assert open_cell_problems(self._with(GEN_CLAUSE), generator_present=False) == []

    def test_the_clause_with_the_generator_present_fails(self):
        problems = open_cell_problems(self._with(GEN_CLAUSE), generator_present=True)
        assert len(problems) == 1 and problems[0].startswith("[L-DOC]"), problems

    def test_an_empty_cell_with_the_generator_absent_passes(self):
        # D16: the unit sets no fixed text -- the clause may stand while the
        # generator is absent, and an empty cell is lawful then too
        # (WR-lint-close-6).
        assert open_cell_problems(self._with(""), generator_present=False) == []

    def test_another_text_with_the_generator_absent_fails(self):
        problems = open_cell_problems(self._with("clause (c) waits for COMPLETE (lint-close)"),
                                      generator_present=False)
        assert len(problems) == 1 and problems[0].startswith("[L-DOC]"), problems

    def test_another_cell_not_empty_fails_naming_the_row(self):
        problems = open_cell_problems(self._with("", man_cell="waits for someone"), generator_present=True)
        assert len(problems) == 1 and problems[0].startswith("[L-MAN]"), problems

    def test_a_row_with_no_cell_is_named(self):
        problems = open_cell_problems({"L-MAN": {"home": "tools/check.py"}}, generator_present=True)
        assert problems == ["[L-MAN] has no open cell"], problems

    def test_no_row_cannot_measure(self):
        problems = open_cell_problems({}, generator_present=True)
        assert len(problems) == 1 and problems[0].startswith("cannot measure"), problems

    def test_the_live_table(self):
        table = tomllib.loads(CHECKS.read_text(encoding="utf-8"))
        assert open_cell_problems(table, GENERATOR.is_file()) == []


def _git(repo: Path, *arguments: str) -> None:
    env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=lint-close", "-c", "user.email=lint-close@example.invalid",
         "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", *arguments],
        check=True, capture_output=True, text=True, env=env, stdin=subprocess.DEVNULL,
    )


def test_tag(tmp_path):
    """T18 :: done::tag (RT-F3): a scratch repository with no tag, then
    ``v1.2.3``, then ``vsdd-factory--v1.2.3``: false, false, true. The form
    is ``tools/release.py``'s ``tag_name``, read from there."""
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "first")
    assert SL.version_tagged(repo, "1.2.3") is False
    _git(repo, "tag", "v1.2.3")
    assert SL.version_tagged(repo, "1.2.3") is False, "the old form v<version> is not the release's tag"
    _git(repo, "tag", RT.tag_name("1.2.3"))
    assert RT.tag_name("1.2.3") == "vsdd-factory--v1.2.3"
    assert SL.version_tagged(repo, "1.2.3") is True


class TestVersionReader:
    """T22 :: done::version (RT-F7, WR-lint-close-8): ``plugin_manifest``
    holds the version to ``tools/release.py``'s form and to the newest
    released heading as ``release.py`` reads it -- one reader, so the check
    and ``prepare`` never disagree on a heading either reads."""

    #: A heading ``prepare`` does not write but ``release.py`` reads: the
    #: case on which a second reader once disagreed (1.0.0 against 1.0.1).
    HYPHEN = "# Changelog\n\n## [Unreleased]\n\n## 1.0.1 - 2026-12-02\n\n- a fix\n\n## 1.0.0\n\n- first\n"

    def test_the_newest_heading_is_the_release_tools(self):
        assert RT._newest_released(self.HYPHEN) == "1.0.1"
        assert CK.newest_released_version(self.HYPHEN) == "1.0.1"
        em = "## [Unreleased]\n\n## 1.0.2 — 2026-12-03\n\n## 1.0.1 - 2026-12-02\n\n## 1.0.0\n"
        assert CK.newest_released_version(em) == RT._newest_released(em) == "1.0.2"
        assert CK.newest_released_version("# Changelog\n\n## [Unreleased]\n") is None

    def _manifest_tree(self, tmp_path, version: str, changelog: str):
        """A scratch tree for one run of ``plugin_manifest``: the shipped
        manifest with ``version`` written in, the changelog, and the release
        tool beside the checker, as the layout of X3 holds them."""
        checker = _load(f"vsdd_check_done_manifest_{abs(hash(str(tmp_path)))}", "tools/check.py")
        tree = tmp_path / "tree"
        (tree / "tools").mkdir(parents=True)
        (tree / "tools" / "release.py").write_text((NEXT / "tools" / "release.py").read_text(encoding="utf-8"),
                                                    encoding="utf-8")
        (tree / "CHANGELOG.md").write_text(changelog, encoding="utf-8")
        plugin = tree / "plugins" / "vsdd-factory"
        (plugin / ".claude-plugin").mkdir(parents=True)
        manifest = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        manifest["version"] = version
        (plugin / ".claude-plugin" / "plugin.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                                               encoding="utf-8")
        checker.NEXT, checker.PLUGIN = tree, plugin
        return checker

    def test_plugin_manifest_takes_the_releases_reading(self, tmp_path):
        checker = self._manifest_tree(tmp_path / "hyphen", "1.0.1", self.HYPHEN)
        checker.plugin_manifest()
        stale = self._manifest_tree(tmp_path / "stale", "1.0.0", self.HYPHEN)
        try:
            stale.plugin_manifest()
        except stale.CheckError as exc:
            assert "## 1.0.1" in str(exc) and "tools/release.py prepare" in str(exc), exc
        else:
            raise AssertionError("a version below the newest released heading passed")

    def test_the_version_form_is_the_release_tools(self, tmp_path):
        for version in ("1.0", "v1.0.1", "1.0.1\n", "1.0.1-rc.1"):
            checker = self._manifest_tree(tmp_path / f"form-{abs(hash(version))}", version, "## [Unreleased]\n")
            assert RT.VERSION_RE.fullmatch(version) is None, version
            try:
                checker.plugin_manifest()
            except checker.CheckError as exc:
                assert "must be <x.y.z>" in str(exc), (version, exc)
            else:
                raise AssertionError(f"the version {version!r} passed the form")


class TestSpecMarkdown:
    """RT-F8: the two spec readers read ``CK.spec_markdown`` -- ``SPEC_DIR``
    while it stands, the copies under ``tests/design`` after X8 -- and an
    absent spec is cannot measure, never a silent pass."""

    def _homes(self, tmp_path, spec: bool, copies: bool, page: bool):
        tree = tmp_path / "tree"
        (tree / "tests" / "design").mkdir(parents=True)
        (tree / "tests" / "design" / "MANIFEST.toml").write_text('dirs = ["topics"]\n', encoding="utf-8")
        if copies:
            (tree / "tests" / "design" / "topics").mkdir()
            if page:
                (tree / "tests" / "design" / "topics" / "a.md").write_text("# a\n", encoding="utf-8")
        spec_dir = tmp_path / "rewrite" / "spec"
        if spec:
            (spec_dir / "topics").mkdir(parents=True)
            (spec_dir / "topics" / "b.md").write_text("# b\n", encoding="utf-8")
        return tree, spec_dir

    def _read(self, tree, spec_dir):
        saved = CK.NEXT, CK.SPEC_DIR
        CK.NEXT, CK.SPEC_DIR = tree, spec_dir
        try:
            return CK.spec_markdown()
        finally:
            CK.NEXT, CK.SPEC_DIR = saved

    def test_the_spec_is_read_while_it_stands(self, tmp_path):
        tree, spec_dir = self._homes(tmp_path, spec=True, copies=True, page=True)
        assert [label for label, _ in self._read(tree, spec_dir)] == ["rewrite/spec/topics/b.md"]

    def test_the_copies_are_read_after_x8(self, tmp_path):
        tree, spec_dir = self._homes(tmp_path, spec=False, copies=True, page=True)
        assert [label for label, _ in self._read(tree, spec_dir)] == ["tests/design/topics/a.md"]

    def test_no_spec_and_no_copy_cannot_measure(self, tmp_path):
        tree, spec_dir = self._homes(tmp_path, spec=False, copies=False, page=False)
        try:
            self._read(tree, spec_dir)
        except CK.CheckError as exc:
            assert str(exc).startswith("cannot measure") and "no copy of the design" in str(exc), exc
        else:
            raise AssertionError("an absent spec passed in silence")

    def test_copies_holding_no_page_cannot_measure(self, tmp_path):
        tree, spec_dir = self._homes(tmp_path, spec=False, copies=True, page=False)
        try:
            self._read(tree, spec_dir)
        except CK.CheckError as exc:
            assert str(exc).startswith("cannot measure") and "no Markdown page" in str(exc), exc
        else:
            raise AssertionError("copies with no page passed in silence")

    def test_a_registered_reader_refuses_an_absent_spec(self, tmp_path):
        tree, spec_dir = self._homes(tmp_path, spec=False, copies=False, page=False)
        saved = CK.NEXT, CK.SPEC_DIR
        CK.NEXT, CK.SPEC_DIR = tree, spec_dir
        try:
            CK.checkpoint_calls_match_the_signature()
        except CK.CheckError as exc:
            assert str(exc).startswith("cannot measure"), exc
        else:
            raise AssertionError("checkpoint_calls_match_the_signature passed with no spec")
        finally:
            CK.NEXT, CK.SPEC_DIR = saved

    def test_the_live_readers_read_the_spec(self):
        labels = [label for label, _ in CK.spec_markdown()]
        assert labels and all(label.startswith(("rewrite/spec/", "tests/design/")) for label in labels)


def test_ruff():
    """T21 :: done::ruff (LINT-F1): the table of tolerated findings is empty,
    and ruff over its scope reports nothing it would have to hold."""
    assert CK.RUFF_KNOWN == {}, CK.RUFF_KNOWN
    findings = CK.ruff_findings()
    assert CK.ruff_problems(findings, CK.RUFF_KNOWN) == [], "\n".join(CK.ruff_problems(findings, CK.RUFF_KNOWN))
    assert findings == [], findings

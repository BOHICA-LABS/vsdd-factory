# staging-only: the promotion commit deletes this file
"""The list of the staging-only entries keeps itself (ORCH-318, CO2).

The deletions page's last section names, one bullet a file, the entries that
exist only while the tree is staged -- the promotion commit deletes them
with the old tree, and the rehearsal's proof script reads exactly that list.
This file holds the page's list against the tree: every file that carries
the mark is on it, every entry on it is marked, the root workflow stands in
the repository while the tree is staged, and no entry is imported by a file
that itself survives the promotion -- a survivor would break the import the
day the promotion deleted its module.
"""

from __future__ import annotations

import ast

from tests.design import design_path
from tests.tree import ROOT, repository, staged, tree_path

MARK = "staging-only: the promotion commit deletes this file"
ROOT_WORKFLOW = ".github/workflows/next.yml"


def _page_bullets() -> list[str]:
    """The page's bullets of the last section, in the form the proof script
    reads: after the line that names the section, every bullet that begins
    with a path in backticks, spelled as it is before the move."""
    text = design_path("packaging/cutover-deletions.md").read_text(encoding="utf-8")
    bullets: list[str] = []
    on = False
    for line in text.splitlines():
        if "exist only while the tree is staged" in line:
            on = True
            continue
        if on and line.startswith("- `"):
            bullets.append(line[3:].split("`", 1)[0])
    return bullets


def _marked_files() -> set[str]:
    """The tree's files that carry the mark in their first fifteen lines,
    the tests' modules and the tools' among them, as paths from the root."""
    marked: set[str] = set()
    for directory in (ROOT / "tests", ROOT / "tools"):
        for path in sorted(directory.rglob("*.py")):
            head = path.read_text(encoding="utf-8").splitlines()[:15]
            if any(MARK in line for line in head):
                marked.add(path.relative_to(ROOT).as_posix())
    return marked


def test_the_marked_files_are_exactly_the_pages_list():
    """The page's list without the root workflow is exactly the set of the
    tree's marked files, each resolved by the tree's own root."""
    listed = _page_bullets()
    assert ROOT_WORKFLOW in listed, listed
    assert len(listed) == len(set(listed)), listed
    from_page = {tree_path(bullet).relative_to(ROOT).as_posix()
                 for bullet in listed if bullet != ROOT_WORKFLOW}
    assert from_page == _marked_files(), (from_page, _marked_files())


def test_the_root_workflow_stands_in_the_repository_while_staged():
    """The root workflow is on the page's list and, while the tree is
    staged, stands in the repository that holds the tree."""
    assert ROOT_WORKFLOW in _page_bullets()
    if staged():
        top, _prefix = repository()
        assert (top / ".github" / "workflows" / "next.yml").is_file(), top


def _imported_names(node) -> list[str]:
    """Every name an import brings in, for the survivor test: a plain
    import's dotted names, and an ImportFrom's module -- the module read
    whole and every alias name joined to it, relative imports included
    (``from . import x`` brings x), so a package import of a marked module
    is read as the marked module it is."""
    names: list[str] = []
    if isinstance(node, ast.Import):
        names.extend(alias.name for alias in node.names)
    elif isinstance(node, ast.ImportFrom):
        if node.module:
            names.append(node.module)
        for alias in node.names:
            joined = f"{node.module}.{alias.name}" if node.module else alias.name
            names.append(joined)
    return names


def test_the_import_reader_judges_the_package_spellings(tmp_path):
    """ORCH-318: the reader sees a marked module in every spelling a
    survivor may write -- the member import and the package import and the
    relative one among them -- and passes an unmarked one."""
    _ = tmp_path

    def names_of(line: str) -> list[str]:
        return _imported_names(ast.parse(line).body[0])

    for line in (
        "from tests.unit.release_tools_layout import lay_out",
        "from tests.unit import release_tools_layout",
        "from . import release_tools_layout",
        "import tests.unit.release_tools_layout",
    ):
        stems = {name.rsplit(".", 1)[-1] for name in names_of(line)}
        assert "release_tools_layout" in stems, (line, stems)
    passed = names_of("from tests.unit import flags_project as FP")
    assert "flags_project" in {name.rsplit(".", 1)[-1] for name in passed}, passed
    assert not any(
        name.rsplit(".", 1)[-1] in {"release_tools_layout", "test_release_tools_x3",
                                    "test_staging_only"}
        for name in passed
    ), passed


def test_no_survivor_imports_a_marked_module():
    """No file that is not marked names a marked module in an import: the
    walk is over the tests' modules and the tools', by ast."""
    marked = _marked_files()
    marked_stems = {path.rsplit("/", 1)[-1].rsplit(".", 1)[0] for path in marked}
    survivors = [path for path in sorted((ROOT / "tests").rglob("*.py"))
                 + sorted((ROOT / "tools").rglob("*.py"))
                 if path.relative_to(ROOT).as_posix() not in marked]
    assert survivors, "the walk found no survivor: it is broken"
    for path in survivors:
        tree_ast = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree_ast):
            for name in _imported_names(node):
                stem = name.rsplit(".", 1)[-1]
                assert stem not in marked_stems, (
                    f"{path.relative_to(ROOT).as_posix()} imports the "
                    f"staging-only module {name}: it breaks at the promotion"
                )

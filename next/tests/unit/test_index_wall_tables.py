"""ORCH-47, the cache class in the two policy tables, read from the tables.

The catalogue's index cache (``.factory/local/index.json``) gathers every
artifact's frontmatter, title, criteria and items, so it carries the content
of classes a caller's row may deny past the read walls (the finding's
measurement: after one ``catalogue.index`` call a Read of the cache answers
for the implementer while the implementer's Read of the holdout scenario
itself is refused). The class table therefore gives the cache a class of its
own, contained in ``local``, and every row of the wall table denies it, the
way every row denies ``runs``.

Generated, not typed: the row test reads the table. Break: one row losing
its ``cache`` entry fails ``test_every_row_denies_the_cache``, as the
demonstration below shows.
"""

from __future__ import annotations

from vsdd import policy
from vsdd.hooks import reads
from vsdd.hooks.model import _HookProject

CLASSES = policy.load("classes")
WALLS = policy.load("walls")

CACHE = "cache"


def rows_missing(walls: dict, cls: str) -> set[str]:
    """The caller rows whose ``read_deny`` does not name ``cls``."""
    return {
        name
        for name, row in walls.items()
        if isinstance(row, dict) and name not in ("reveals", "callers")
        and cls not in (row.get("read_deny") or [])
    }


class TestCacheClass:
    def test_the_cache_class_names_the_cache_file(self):
        globs = CLASSES[CACHE]["globs"]
        assert globs == [".factory/local/index.json"]

    def test_the_cache_is_written_by_code_like_its_container(self):
        assert CLASSES[CACHE]["write"] == "code"

    def test_the_containment_is_declared_by_the_glob_prefix(self):
        # The nesting of classes.toml is the globs-prefix relation (state.md
        # 2.4): every glob of the cache begins inside local's glob, so a
        # denial of local covers the cache and the cache is matched first by
        # the one specificity scan of the class table.
        bases = [glob.rstrip("*") for glob in CLASSES["local"]["globs"]]
        for glob in CLASSES[CACHE]["globs"]:
            assert any(glob.startswith(base) and len(glob) > len(base) for base in bases)

    def test_the_cache_is_matched_before_local(self, tmp_path):
        from vsdd.hooks import paths

        home = tmp_path / "home"
        project_root = home / "factory-project"
        (project_root / ".factory").mkdir(parents=True)
        (project_root / ".factory" / "factory.toml").write_text("schema = 1\n", encoding="utf-8")
        project = _HookProject.build(project_root, {"HOME": str(home)})
        cache = project_root / ".factory" / "local" / "index.json"
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text("{}", encoding="utf-8")
        names = paths.classes_of(cache, project)
        assert names[0] == CACHE
        assert "local" in names

    def test_local_denial_covers_the_cache_despite_an_evidence_allow(self):
        # The code-reviewer denies local and reads evidence; the cache is
        # evidence's neighbour inside local and is not lifted by the allow.
        row = WALLS["vsdd-factory:code-reviewer"]
        hits = reads.denied(
            [CACHE, "local"], row["read_deny"], row.get("read_allow", []), CLASSES
        )
        assert CACHE in hits


class TestEveryRowDeniesTheCache:
    def test_every_row_denies_the_cache(self):
        # Generated from the table (the ruling, part 1): the cache holds what
        # walled classes hold, so no row may read it, the main session and
        # `other` included.
        assert rows_missing(WALLS, CACHE) == set()

    def test_break_a_row_without_the_entry_fails(self):
        # The break, demonstrated on a copy: one row losing its cache entry
        # is named by the same reading the test above makes.
        copy = dict(WALLS)
        row = dict(copy["vsdd-factory:implementer"])
        row["read_deny"] = [c for c in row["read_deny"] if c != CACHE]
        copy["vsdd-factory:implementer"] = row
        assert rows_missing(copy, CACHE) == {"vsdd-factory:implementer"}

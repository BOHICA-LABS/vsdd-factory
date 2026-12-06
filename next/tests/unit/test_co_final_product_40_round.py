"""A named limit of 1.0, said where a user reads it (fix-import-unkeyed-C2-1).

A real ``vsdd import`` writes each over-cap file's new path, whole, into
``[caps] waived`` of ``.factory/factory.toml`` (``state/imports/apply.py``,
``_factory_toml``). That file is of the ``config`` class, which a wall row
reads unless the row denies ``config``, so the NAME of a waived file -- never
its contents -- can reach a role denied the file's own class: the
holdout evaluator and the scenario reviewer deny ``spec-ux`` and do not deny
``config``. Measured on the round's base f0009f0e (2026-12-06): the code had
the behaviour, and no page held the limit's sentence. These tests pin the
sentence on the three pages it was recorded on -- the "Files over their cap"
page (topics/importer-caps.md, split out of topics/importer.md because that
page sat 13 bytes under the design's 16 KB file cap, with a pointer left at
the old spot), the ``import`` command page, and the user's migration page
beside the ``vsdd import`` step.
``rewrite/spec/topics/information-walls.md`` is another unit's page
(fix-holdout-git-wall) and is not pinned here.
"""

from pathlib import Path

from tests.design import design_path

NEXT = Path(__file__).resolve().parents[2]


def _norm(text: str) -> str:
    return " ".join(text.split())


def test_caps_page_names_the_waived_configuration_limit():
    page = _norm(design_path("topics/importer-caps.md").read_text(encoding="utf-8"))
    assert "## Files over their cap" in page or "Files over their cap" in page
    assert "the waived entry is the file's new path, whole" in page
    assert "`.factory/factory.toml` is of the `config` class" in page
    assert "unless its wall row denies `config`" in page
    assert "the holdout evaluator or the scenario reviewer" in page
    assert "The name travels, never the contents" in page
    assert "named limit of 1.0 (fix-import-unkeyed-C2-1)" in page


def test_importer_page_still_points_at_the_caps_material():
    text = _norm(design_path("topics/importer.md").read_text(encoding="utf-8"))
    assert "## Files over their cap" in text
    assert "[[topic:importer-caps]]" in text
    assert "The rules of the waived paths" in text


def test_import_command_page_names_the_waived_configuration_limit():
    text = _norm(design_path("commands/import.md").read_text(encoding="utf-8"))
    assert "One path escapes those digests" in text
    assert "the import writes each over-cap file's new path, whole, into" in text
    assert "`[caps] waived` of `factory.toml`, which is configuration" in text
    assert "every wall row that reads configuration may read" in text
    assert "never its contents" in text
    assert "can be read by a role denied the file's own class" in text
    assert "named limit of 1.0 (fix-import-unkeyed-C2-1)" in text


def test_migration_page_tells_the_person_the_waived_limit():
    page = NEXT / "docs" / "migrating-from-rc.md"
    text = _norm(page.read_text(encoding="utf-8"))
    assert "listed by its new path, whole, under `[caps] waived` in `.factory/factory.toml`" in text
    assert "That file is configuration, which every role that reads configuration may read" in text
    assert "the file's name (not its contents) can be read by a role denied the file's own class" in text
    assert "This is a named limit of 1.0." in text

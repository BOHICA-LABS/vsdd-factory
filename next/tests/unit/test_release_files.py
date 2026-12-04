"""The release's files (plan widen/wave-4/release.md 3.5, 5.4; the rf
tests of section 7)."""

from __future__ import annotations

import pytest

from . import delivery_fixtures as fx
from . import release_cmd_project as rcp
from . import release_oracle as oracle
from vsdd.gates import release_files as RF

ENTRY = {"path": "pyproject.toml", "key": "project.version"}


def test_release_files_lists_the_configured_paths():
    class Config:
        def get(self, section, key):
            data = {
                "release": {
                    "version_files": [{"path": "a.json", "key": "v"},
                                      {"path": "b.toml", "key": "v"}],
                    "changelog": "CHANGELOG.md",
                },
            }
            return data[section][key]

    assert RF.release_files(Config()) == ("a.json", "b.toml", "CHANGELOG.md")


def test_read_grammar():
    assert RF.read_version('[project]\nversion = "1.2.0"\n', ENTRY) == "1.2.0"
    assert RF.read_version('{"project": {"version": "2.0.0"}}',
                           {"path": "x.json", "key": "project.version"}) == "2.0.0"
    # a file without a key: the whole file is the version
    assert RF.read_version("1.2.0\n", {"path": "VERSION"}) == "1.2.0"


def test_write_grammar_and_first_working_occurrence():
    text = '[project]\nname = "t"\nversion = "1.2.0"\ny = { version = "9.9.9" }\n'
    written = RF.write_version(text, ENTRY, "1.3.0")
    assert 'version = "1.3.0"' in written
    assert 'y = { version = "9.9.9" }' in written
    # the same value twice: only the one the key names may move (F5)
    twin = '[project]\nversion = "1.2.0"\n[meta]\nnote = "1.2.0"\n'
    written = RF.write_version(twin, ENTRY, "1.3.0")
    assert written.index('"1.3.0"') < written.index('[meta]')
    assert 'note = "1.2.0"' in written


def test_write_without_key_is_version_and_newline():
    assert RF.write_version("1.2.0\n", {"path": "VERSION"}, "2.0.0") == "2.0.0\n"


@pytest.mark.parametrize("form", ("toml", "json"))
def test_differential(form):
    """``rf::differential``: the second writer of 5.4 (1), against
    ``write_version`` over 300 seeded documents a form."""
    entry = {"path": f"doc.{form}", "key": "version"}
    for text in oracle.seeded_documents(form, 300):
        try:
            mine = RF.write_version(text, entry, "9.9.9")
            mine_failed = False
        except RF.ReleaseFileError:
            mine, mine_failed = "", True
        theirs = oracle.set_key(text, entry, "9.9.9")
        if theirs is oracle._FAIL:
            assert mine_failed, (form, text)
            continue
        assert not mine_failed and mine == theirs, (form, text)


def test_faults():
    """``rf::faults``: absent, unparsable, the key absent or no string, the
    suffix neither, a tag format and a change-log path outside (5.1)."""
    with pytest.raises(RF.ReleaseFileError):
        RF.read_version("", ENTRY)
    with pytest.raises(RF.ReleaseFileError):
        RF.read_version("[package\nversion = 1", ENTRY)
    with pytest.raises(RF.ReleaseFileError):
        RF.read_version('[package]\nother = "1.2.0"\n', ENTRY)
    with pytest.raises(RF.ReleaseFileError):
        RF.read_version("[package]\nversion = 1\n", ENTRY)  # no string
    with pytest.raises(RF.ReleaseFileError):
        RF.read_version("version = \"1.2.0\"", {"path": "x.yaml", "key": "version"})
    with pytest.raises(RF.ReleaseFileError):
        RF.write_version("[package]\nversion = \"1\"\n[package.version]\nx = 1\n",
                         ENTRY, "2")


def test_tuple_rows_are_read(tmp_path, monkeypatch):
    """``rf::sections`` (WR-release-9): a row in the promised tuple form
    ``("<name>", "<module>:<function>")`` writes its lines, and a row that
    cannot be read is a ReleaseError, never a crash."""
    root = rcp.make(tmp_path).root
    monkeypatch.setattr(RF, "SECTIONS",
                        (("stories", "vsdd.gates.release_files:stories"),))
    lines = RF.section_lines(root, rcp.CYCLE)
    assert lines and lines[0].startswith("- "), lines
    monkeypatch.setattr(RF, "SECTIONS", (("empty", "no.module.there:fn"),))
    with pytest.raises(RF.ReleaseError):
        RF.section_lines(root, rcp.CYCLE)


def test_changelog_placement():
    lines = ["- first (S-9.01)"]
    fresh = RF.changelog("", "1.2.0", "2026-12-02", lines)
    assert fresh.startswith("# Changelog\n")
    assert "## 1.2.0 - 2026-12-02" in fresh
    assert "- first (S-9.01)" in fresh
    grown = RF.changelog(fresh, "1.3.0", "2026-12-03", ["- second (S-9.02)"])
    body = grown.splitlines()
    assert body.index("## 1.3.0 - 2026-12-03") < body.index("## 1.2.0 - 2026-12-02")
    # a section for the version that is there: nothing is added
    again = RF.changelog(grown, "1.3.0", "2026-12-03", ["- second (S-9.02)"])
    assert again.count("## 1.3.0") == 1
    # no heading, no blank-line drift
    assert grown.endswith("\n")


def test_odd_titles_and_paths(tmp_path):
    """``rf::odd``: a delivered story's line is one line, the title cut at
    120 characters, control characters dropped, accents kept; the release
    files of the builder carry a non-ASCII directory and a space."""
    root = rcp.make(tmp_path).root
    odd = "é " + "word " * 60 + " tail with\tcontrol"
    fx._set_frontmatter(root, rcp.STORY, "title", odd)
    lines = RF.section_lines(root, rcp.CYCLE)
    assert lines and lines[0].startswith("- é word")
    assert "\n" not in lines[0] and "\t" not in lines[0]
    assert len(lines[0][len("- "):-len(" (S-9.01)")]) <= 120
    assert lines[0].endswith("(S-9.01)")
    assert (root / rcp.PACKAGE_JSON).is_file()
    assert (root / rcp.CHANGELOG_MD).is_file()

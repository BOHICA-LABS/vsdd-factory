"""The close-out round ``co-importer``, its second pass: the stored record's
digests (fix-import-titles-C1-1), the STATE.md shapes whose remedies work as
printed (widen-importer-r6-C2-2), and the round's table of breaks, each
break's ``old`` text standing in its file exactly once so the break tool can
apply it and put the file back."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import vsdd.globs as globs

_REPO = Path(__file__).resolve().parents[3]  # the worktree root; the table's
# `file` fields are repository-relative, as the break tool reads them


def test_f2_1_the_matchers_literal_escape_matches_the_path_alone():
    """WR-importer-F2-1: ``globs.literal_glob`` turns a literal path into
    the pattern that matches that path alone, the same end-anchored shape
    ``glob_regex`` compiles to. A path holding ``*`` is the case the glob
    grammar cannot spell: the helper meets the path alone where the glob
    reading of the same text widens; every plain character -- the dot
    included -- rides as the path's own."""
    literal = globs.literal_glob("specs/ux/design-system/a*b.json")
    assert isinstance(literal, type(globs.glob_regex("*")))
    assert literal.pattern.endswith(r"\Z")
    assert literal.fullmatch("specs/ux/design-system/a*b.json")
    assert not literal.fullmatch("specs/ux/design-system/aXb.json")
    # the contrast the helper exists for: the glob reading of the same text
    # is wider than the one path
    assert globs.glob_regex("specs/ux/design-system/a*b.json")\
        .fullmatch("specs/ux/design-system/aXb.json")
    # a plain dot is a character of the path, not the regex's any-char
    plain = globs.literal_glob("specs/ux/name.json")
    assert plain.fullmatch("specs/ux/name.json")
    assert not plain.fullmatch("specs/ux/namXjson")
    # and the helper agrees with the spelling the importer's waived writer
    # puts in the toml for every path the grammar spells exactly
    agreed = "specs/ux/design-system/plain.json"
    assert globs.literal_glob(agreed).pattern == globs.glob_regex(agreed).pattern


def test_every_break_of_the_round_stands_onside_in_its_file():
    """The table's ``old`` text is what the break tool looks for: exactly
    once in its file, different from ``new``, with at least one test to
    judge the break by."""
    table = json.loads(
        (_REPO / "next" / "tests" / "unit" / "co_importer_breaks.json").read_text()
    )
    assert isinstance(table, list) and table, "the round's table of breaks"
    for entry in table:
        assert entry["old"] != entry["new"], entry["id"]
        assert entry["tests"], entry["id"]
        text = (_REPO / entry["file"]).read_text()
        assert text.count(entry["old"]) == 1, (
            entry["id"], entry["file"],
        )


# ------------------------- fix-import-titles-C1-1: the stored record --------


def test_c1_1_the_stored_record_names_old_files_by_digest_only(tmp_path):
    """The stored record ``.factory/local/import-report.json`` names an old
    file by nothing its name can carry (fix-import-titles-C1-1): every
    ``converted`` entry holds ``from_digest`` and no ``from``, every
    ``left_out`` entry a ``path_digest`` and no ``path``, and
    ``not_imported`` is digests throughout -- each the SHA-256 of an old
    path the plan held. The counts are untouched, and the printed object a
    person's run sees keeps the old paths (cut to fifty)."""
    from tests.unit.importer_layouts import LAYOUTS, legacy_project, run_import

    old_paths = set(LAYOUTS["skeleton"])
    root = legacy_project(tmp_path)
    code, planned = run_import(root, "--dry-run", "--json")
    assert code == 0 and planned["state"] == "planned", planned
    printed_counts = planned["counts"]
    assert planned["converted"] and all(
        "from" in entry and "to" in entry for entry in planned["converted"]
    )
    code, imported = run_import(root, "--json")
    assert code == 0 and imported["state"] == "imported", imported
    stored = json.loads(
        (root / ".factory" / "local" / "import-report.json").read_text()
    )
    digests = {p: hashlib.sha256(p.encode("utf-8")).hexdigest() for p in old_paths}
    assert stored["counts"] == printed_counts, stored["counts"]
    for entry in stored["converted"]:
        assert "from" not in entry, entry
        assert "to" not in entry, entry
        assert entry["from_digest"] in digests.values(), entry
        assert len(entry["to_digest"]) == 64, entry
    for entry in stored["left_out"]:
        assert "path" not in entry, entry
        assert entry["path_digest"] in digests.values(), entry
    for rel in stored["not_imported"]:
        assert isinstance(rel, str) and rel in digests.values(), rel
    for name in ("defaults", "nonconforming", "waived"):
        for entry in stored[name]:
            assert "path" not in entry, (name, entry)
            assert len(entry["path_digest"]) == 64, (name, entry)
    # the digests are of the paths the import converted: every digest keys
    # back to one old path, so a person with the archive tag's tree can read
    # the record again
    assert {entry["from_digest"] for entry in stored["converted"]} <= set(
        digests.values()
    )
    # a person's printed object keeps the paths
    code, again = run_import(root, "--json")
    assert code == 0 and again["state"] == "already", again


def test_c1_1_the_stored_lists_digest_the_new_paths_too():
    """The one rule of the record, in its pure form
    (co-importer-r2-C1-1): a NEW path that keeps the old basename -- the
    design-system kind's ``<rest>``, the analysis kinds' ``<name>`` --
    carries the marked name, so ``stored_lists`` digests the converted
    ``to`` beside the ``from`` and the path of a ``defaults`` entry
    likewise; the record's readers see digests where any path stood."""
    from vsdd.state.imports.report import stored_lists

    stored = stored_lists({
        "converted": [{
            "from": "design-system/MKLZ07-buttons.md",
            "to": ".factory/specs/ux/design-system/MKLZ07-buttons.md",
            "kind": "design-system", "id": "DS-1",
        }],
        "defaults": [{
            "path": ".factory/stories/E-1/S-1.01-MKLZ08.md",
            "key": "priority", "value": "P1",
        }],
        "left_out": [], "not_imported": [], "nonconforming": [], "waived": [],
    })
    entry = stored["converted"][0]
    assert "from" not in entry and "to" not in entry, entry
    assert entry["from_digest"] == hashlib.sha256(
        b"design-system/MKLZ07-buttons.md"
    ).hexdigest()
    assert entry["to_digest"] == hashlib.sha256(
        b".factory/specs/ux/design-system/MKLZ07-buttons.md"
    ).hexdigest()
    assert entry["kind"] == "design-system" and entry["id"] == "DS-1"
    default = stored["defaults"][0]
    assert "path" not in default, default
    assert default["path_digest"] == hashlib.sha256(
        b".factory/stories/E-1/S-1.01-MKLZ08.md"
    ).hexdigest()
    assert default["key"] == "priority" and default["value"] == "P1"


# ------------- widen-importer-r6-C2-2: the remedies work as printed ---------


def _parenthesised(remedies_text: str) -> list[str]:
    """Every command the blocked answer prints in parentheses, in order."""
    return re.findall(r"\(([^()]*)\)", remedies_text)


def _sh_run(remedy: str, root: Path):
    """One remedy as a person types it: through sh, in the project's root,
    with the plugin's ``vsdd`` on the path and the scratch home."""
    env = dict(os.environ)
    env["PATH"] = str(Path(__file__).resolve().parents[2] / "plugins"
                      / "vsdd-factory" / "bin") + os.pathsep + env.get("PATH", "")
    env["HOME"] = str(root.parent)
    return subprocess.run(["sh", "-c", remedy], cwd=root, env=env,
                          capture_output=True, text=True)


def _remedies_lead_to_planned(root: Path, clean_converted: int) -> None:
    """Every dry run exits 0 or 1, never 2; every printed remedy, run as
    printed, walks the blocked answer down; the last dry run answers
    ``planned`` with the clean layout's converted count."""
    from tests.unit.importer_layouts import run_import

    for _round in range(7):
        code, data = run_import(root, "--dry-run")
        assert code != 2, data
        if data["state"] == "planned":
            assert data["counts"]["converted"] == clean_converted, data
            return
        assert data["state"] == "blocked", data
        remedies = [one for one in _parenthesised(data["next"]) if "git" in one]
        assert remedies, data["next"]
        for remedy in remedies:
            done = _sh_run(remedy, root)
            assert done.returncode == 0, (remedy, done.stderr)
    raise AssertionError("the remedies never led to planned")


def test_c2_2_a_moved_state_md_gets_a_remedy_that_works_as_printed(tmp_path):
    """Shape (i): a staged rename takes STATE.md out of the tip's tree when
    M1's commit remedy swallows it. The blocked answer's remedies, run as
    printed, end in a dry run that answers ``planned`` with the clean
    layout's converted count -- the dead end of exiting 2 is gone
    (widen-importer-r6-C2-2)."""
    from tests.unit.importer_layouts import legacy_project, run_import

    from vsdd.state.gitrun import git

    clean = legacy_project(tmp_path / "clean")
    _code, planned = run_import(clean, "--dry-run")
    clean_converted = planned["counts"]["converted"]
    root = legacy_project(tmp_path)
    git(root / ".factory", "mv", "STATE.md", "STATE-old.md")
    _remedies_lead_to_planned(root, clean_converted)


def test_c2_2_a_staged_deletion_gets_a_remedy_that_works_as_printed(tmp_path):
    """Shape (ii): ``git -C .factory rm -q STATE.md``, staged -- its own
    test, the confirmer's break having held no status code but the disk."""
    from tests.unit.importer_layouts import legacy_project, run_import

    from vsdd.state.gitrun import git

    clean = legacy_project(tmp_path / "clean")
    _code, planned = run_import(clean, "--dry-run")
    clean_converted = planned["counts"]["converted"]
    root = legacy_project(tmp_path)
    git(root / ".factory", "rm", "-q", "STATE.md")
    _remedies_lead_to_planned(root, clean_converted)


def test_c2_2_the_link_shape_gets_a_remedy_that_works_as_printed(tmp_path):
    """Shape (iii): the mount a link to a holder whose ``.git`` pointer
    names the registration, every file of the old state reading as
    deleted. The whole-mount restore, run as printed, ends in ``planned``
    with the clean layout's converted count -- converting nothing is no
    more (widen-importer-r6-C2-2)."""
    from tests.unit.importer_layouts import legacy_project, run_import

    clean = legacy_project(tmp_path / "clean")
    _code, planned = run_import(clean, "--dry-run")
    clean_converted = planned["counts"]["converted"]
    root = legacy_project(tmp_path)
    pointer = (root / ".factory" / ".git").read_text(encoding="utf-8")
    shutil.rmtree(root / ".factory")
    holder = root / "state-holder"
    holder.mkdir()
    (holder / ".git").write_text(pointer, encoding="utf-8")
    os.symlink(holder, root / ".factory")
    _remedies_lead_to_planned(root, clean_converted)


# ------------- co-importer-r2-C2-2: the edited shapes and the by-name ------


def _commit_as_ordered(root: Path) -> None:
    """M1's remedy, where the answer orders a commit and prints no command
    for it: the commit a person types, run for the chain."""
    from vsdd.state.gitrun import git

    git(root / ".factory", "add", "-A")
    git(root / ".factory", "commit", "-qm", "vsdd test: the uncommitted work")


def _edited_chain_to_planned(root: Path, clean_converted: int) -> None:
    """The chain where M1's own prose carries no command: every printed
    remedy runs as printed, a blocked answer that orders the commit alone
    gets it, and the last dry run answers ``planned`` with the clean
    layout's converted count."""
    from tests.unit.importer_layouts import run_import

    for _round in range(7):
        code, data = run_import(root, "--dry-run")
        assert code != 2, data
        if data["state"] == "planned":
            assert data["counts"]["converted"] == clean_converted, data
            return
        assert data["state"] == "blocked", data
        remedies = [one for one in _parenthesised(data["next"]) if "git" in one]
        for remedy in remedies:
            done = _sh_run(remedy, root)
            assert done.returncode == 0, (remedy, done.stderr)
        if not remedies:
            _commit_as_ordered(root)
    raise AssertionError("the remedies never led to planned")


_WHOLE_MOUNT = "restore --staged --worktree .)"
_BY_NAME = "git -C .factory restore --staged --worktree STATE.md"
_BY_NAME_FROM_INDEX = "git -C .factory restore --worktree STATE.md"


def test_c2_2_a_modified_rename_keeps_its_edit(tmp_path):
    """The rename with an edit: ``git -C .factory mv STATE.md
    STATE-old.md`` plus an appended line reads ``RM``, whose record loses
    the person's edit to the whole-mount restore. No whole-mount restore
    is printed; the by-name remedy runs and M1 keeps the renamed file, the
    edit survives, and the chain ends planned with the clean layout's
    converted count (co-importer-r2-C2-2)."""
    from tests.unit.importer_layouts import legacy_project, run_import

    clean = legacy_project(tmp_path / "clean")
    _code, planned = run_import(clean, "--dry-run")
    clean_converted = planned["counts"]["converted"]
    root = legacy_project(tmp_path)
    from vsdd.state.gitrun import git

    git(root / ".factory", "mv", "STATE.md", "STATE-old.md")
    state_old = root / ".factory" / "STATE-old.md"
    state_old.write_text(
        state_old.read_text(encoding="utf-8") + "\nan edit of the round\n",
        encoding="utf-8",
    )
    _code, blocked = run_import(root, "--dry-run")
    assert blocked["state"] == "blocked", blocked
    assert _WHOLE_MOUNT not in blocked["next"], blocked["next"]
    assert _BY_NAME in blocked["next"], blocked["next"]
    _edited_chain_to_planned(root, clean_converted)
    assert "an edit of the round" in state_old.read_text(encoding="utf-8")


def test_c2_2_a_staged_edit_behind_a_deletion_survives(tmp_path):
    """The staged edit behind the deletion: STATE.md edited, staged, then
    deleted from the worktree reads ``MD``, and a restore from HEAD would
    discard the staged edit. The index-source remedy is printed, the edit
    ends committed, and the chain ends planned with the clean layout's
    converted count (co-importer-r2-C2-2)."""
    from tests.unit.importer_layouts import legacy_project, run_import

    clean = legacy_project(tmp_path / "clean")
    _code, planned = run_import(clean, "--dry-run")
    clean_converted = planned["counts"]["converted"]
    root = legacy_project(tmp_path)
    from vsdd.state.gitrun import git

    state_md = root / ".factory" / "STATE.md"
    state_md.write_text(
        state_md.read_text(encoding="utf-8") + "\na staged edit of the round\n",
        encoding="utf-8",
    )
    git(root / ".factory", "add", "STATE.md")
    os.remove(state_md)
    _code, blocked = run_import(root, "--dry-run")
    assert blocked["state"] == "blocked", blocked
    assert _WHOLE_MOUNT not in blocked["next"], blocked["next"]
    assert _BY_NAME_FROM_INDEX in blocked["next"], blocked["next"]
    assert _BY_NAME not in blocked["next"], blocked["next"]
    _edited_chain_to_planned(root, clean_converted)
    assert "a staged edit of the round" in state_md.read_text(encoding="utf-8")


def test_c2_2_a_deletion_beside_other_dirt_is_restored_by_name(tmp_path):
    """The by-name branch, its own test: ``rm STATE.md`` beside an edit of
    another file -- dirt of another kind, so the whole-mount restore is
    not printed. The answer restores STATE.md by name and M1 keeps the
    rest; run as printed, the chain ends planned with the clean layout's
    converted count (co-importer-r2-C2-2)."""
    from tests.unit.importer_layouts import legacy_project, run_import

    clean = legacy_project(tmp_path / "clean")
    _code, planned = run_import(clean, "--dry-run")
    clean_converted = planned["counts"]["converted"]
    root = legacy_project(tmp_path)
    os.remove(root / ".factory" / "STATE.md")
    (root / ".factory" / "loose-edit.txt").write_text("an edit\n", encoding="utf-8")
    _code, blocked = run_import(root, "--dry-run")
    assert blocked["state"] == "blocked", blocked
    assert _WHOLE_MOUNT not in blocked["next"], blocked["next"]
    assert _BY_NAME in blocked["next"], blocked["next"]
    _edited_chain_to_planned(root, clean_converted)

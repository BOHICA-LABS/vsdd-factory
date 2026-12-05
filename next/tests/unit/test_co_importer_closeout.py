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

import pytest

import vsdd.globs as globs

# The tree's root; the table's `file` fields are repository-relative, as the
# break tool reads them, and resolve by the tree's own place (ORCH-317).
from tests.tree import ROOT, tree_path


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
        (ROOT / "tests" / "unit" / "co_importer_breaks.json").read_text()
    )
    assert isinstance(table, list) and table, "the round's table of breaks"
    for entry in table:
        assert entry["old"] != entry["new"], entry["id"]
        assert entry["tests"], entry["id"]
        text = tree_path(entry["file"]).read_text()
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
    path the plan held. The stored record's counts are the real run's
    printed counts, every key, and the dry run's printed counts equal them
    in every key but ``dangling`` -- a dry run plans no write, so the list
    is read on the written state: empty and 0 there, 1 on this layout's
    real run --, and the printed object a person's run sees keeps the old
    paths (cut to fifty)."""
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
    # the stored record's counts are the real run's, every key, by number
    assert stored["counts"] == imported["counts"], stored["counts"]
    assert imported["counts"]["dangling"] == 1, imported["counts"]
    # the dry run's counts equal them in every key but `dangling`, which
    # only a run that wrote can read: none planned, one on the written state
    for key, count in imported["counts"].items():
        if key != "dangling":
            assert printed_counts[key] == count, (key, printed_counts)
    assert printed_counts["dangling"] == 0, printed_counts
    assert planned["dangling"] == [], planned["dangling"]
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
        "left_out": [{"path": "research/undated-MKLZ11.md", "reason": "id_unfit"}],
        "not_imported": [], "nonconforming": [], "waived": [],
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
    left = stored["left_out"][0]
    assert "path" not in left, left
    assert left["path_digest"] == hashlib.sha256(
        b"research/undated-MKLZ11.md"
    ).hexdigest()
    assert left["reason"] == "id_unfit"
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


# --------------- ORCH-195: a call that is not a person's is fail closed -----
#
# The dry run that setup has the main session make on a pre-1.0 project is
# never keyed: a caller key exists only where the hook wrote a marker, the
# hook writes one only inside a governing project -- an initialised
# .factory/factory.toml -- and a pre-1.0 project has STATE.md and no
# factory.toml, where the hooks stay silent (decision D24). The ruling: the
# printed object names an old file whole only on the person's route, and the
# person's route is the tool's own check (Invocation.require_person): no
# caller key AND a terminal on standard input. Every other call is not
# provably a person's and gets the fail-closed reader.


@pytest.fixture(scope="module")
def marked(tmp_path_factory):
    """The battery's marked plants as a pre-1.0 project, built once: the
    scene the ruling's legs run over (the battery's own import scene,
    tests/unit/test_index_wall_markers.py, and its markers with it)."""
    from tests.unit import test_index_wall_markers as batt

    root = tmp_path_factory.mktemp("unkeyed") / "factory-import"
    batt.build_import(root)
    return root


def _keyed_run(root, marker, agent_type=""):
    """One keyed dry run as the hook writes the marker: the marker file of
    the given agent_type, the key riding VSDD_CALLER, a terminal on
    standard input (the call carries a key, its row judges it)."""
    from tests.unit.importer_layouts import run_import

    calls = root / ".factory" / "local" / "hooks" / "calls"
    calls.mkdir(parents=True, exist_ok=True)
    (calls / f"{marker}.json").write_text(json.dumps({
        "session_id": "sess_closeout", "agent_id": "", "agent_type": agent_type,
        "cwd": str(root),
    }), encoding="utf-8")
    return run_import(root, "--dry-run", "--json", tty=True,
                      environ_extra={"VSDD_CALLER": marker})


def test_orch_195_a_the_real_hook_writes_no_marker_on_a_pre_1_0_project(tmp_path):
    """Through the real hook runner (tests/hooks/runner_helpers), the
    PreToolUse payload of `vsdd import --dry-run --json` with the pre-1.0
    project as its cwd: exit 0, nothing printed, no rewrite returned, and
    no calls directory made under .factory/local/hooks -- the call is not
    keyed because no governing project stands (find_project_root asks for
    an initialised factory.toml; D24), which is the measurement the other
    legs stand on."""
    from tests.hooks import runner_helpers as helpers
    from tests.hooks.test_runner import base_env
    from tests.unit.importer_layouts import legacy_project, run_import

    root = legacy_project(tmp_path)
    payload = helpers.payload("PreToolUse/bash-main.json")
    payload["cwd"] = str(root)
    payload["tool_input"] = {"command": "vsdd import --dry-run --json"}
    code, out, err = helpers.run_hook(
        payload, "PreToolUse", env=base_env(root, {"HOME": str(root.parent)}),
    )
    assert code == 0, (code, out, err)
    assert not out.strip(), out
    assert not (root / ".factory" / "local" / "hooks" / "calls").exists()
    # the project stays pre-1.0: the command runs as typed, nothing rewrote
    code, data = run_import(root, "--dry-run", "--json", tty=False)
    assert code == 0 and data["state"] == "planned", data


def test_orch_195_b_a_session_of_a_pre_1_0_project_is_shown_no_marked_name(marked):
    """The dry run with no key and no terminal over the marked plants prints
    no marker of ANY class, in no case of letters, and `next` carries the
    withheld sentence that names the two places the names show (ORCH-195
    leg b): the call is not provably a person's, so the fail-closed reader
    withholds every old name."""
    from tests.unit.importer_layouts import run_import

    code, data = run_import(marked, "--dry-run", "--json", tty=False)
    assert code == 0 and data["state"] == "planned", data
    text = json.dumps(data).lower()
    for cls, mark in batt_markers().items():
        assert mark.lower() not in text, (cls, mark)
    assert "withheld" in data["next"], data["next"]
    assert "the person's terminal" in data["next"], data["next"]
    # the ruling's fourth note: the fail-closed sentence says what is true
    # of a call with no row -- never the keyed sentence's words
    assert "the call is not a person's own terminal" in data["next"], data["next"]
    assert "caller's row" not in data["next"], data["next"]
    assert data["counts"]["converted"], data["counts"]


def test_orch_195_c_the_persons_terminal_is_untouched(marked):
    """The same call with a terminal prints every marked name, the
    converted entries whole and no withheld sentence: what a person in a
    terminal sees does not change by one character (ORCH-195 leg c, the
    ruling's fifth note -- the person's route is the tool's own check, and
    the real import is person-only before anything is read)."""
    from tests.unit.importer_layouts import run_import

    code, data = run_import(marked, "--dry-run", "--json", tty=True)
    assert code == 0 and data["state"] == "planned", data
    text = json.dumps(data)
    for cls in ("holdout", "reviews", "stories"):
        assert batt_markers()[cls] in text, (cls, text)
    assert planned_entries_whole(data)
    assert "withheld" not in data["next"], data["next"]


def planned_entries_whole(data) -> bool:
    """The person's printed lists carry paths, never digests: a converted
    entry keeps from and to, a left-out entry its path, a defaults entry
    the NEW path of the 1.0 tree."""
    assert data["converted"] and all(
        "from" in entry and "to" in entry for entry in data["converted"]
    ), data["converted"]
    assert any(
        entry["path"] == "research/undated-MKLZ11.md"
        for entry in data["left_out"]
    ), data["left_out"]
    assert all(
        entry["path"].startswith(".factory/") for entry in data["defaults"]
    ), data["defaults"]
    return True


def sessions_object_withholds(person: dict, session: dict) -> None:
    """The differential of the two readers (co-importer-r2-C1-1): list by
    list, every entry of the person's object that carries a path -- a
    ``from``, a ``to`` or a ``path``, outside ``.worktrees/`` -- or is a
    string, carries none of them in the session's object and carries its
    digest instead. A list the one walk skips leaves a path where the
    digest stands, so no list of the walk is judged in silence."""
    digests = {"from": ("from_digest", "to_digest"),
               "to": ("to_digest",), "path": ("path_digest",)}
    for name, entries in person.items():
        if not isinstance(entries, list) or not entries:
            continue
        session_entries = session.get(name)
        assert isinstance(session_entries, list), (name, session_entries)
        assert len(session_entries) == len(entries), (name, entries, session_entries)
        for person_entry, session_entry in zip(entries, session_entries):
            if isinstance(person_entry, str):
                assert isinstance(session_entry, dict) and session_entry.get(
                    "path_digest"
                ), (name, person_entry, session_entry)
                continue
            if not isinstance(person_entry, dict):
                continue
            carried = [
                key for key in ("from", "to", "path")
                if key in person_entry
                and ".worktrees/" not in f"/{person_entry[key]}"
            ]
            for key in carried:
                assert key not in session_entry, (
                    name, key, person_entry, session_entry)
                for digest in digests[key]:
                    assert digest in session_entry, (
                        name, key, person_entry, session_entry)


def test_orch_195_d_the_blocked_answer_gives_the_count_and_never_a_path(tmp_path):
    """The blocked answer of a call with no key and no terminal gives the
    count and never the paths, as M1 gives it to a caller that carries a
    marker (ORCH-195 leg d, the ruling's sixth note)."""
    from tests.unit.importer_layouts import legacy_project, run_import

    root = legacy_project(tmp_path)
    (root / ".factory" / "HS-002-MKLZ01.md").write_text(
        "an uncommitted marked file of the round\n", encoding="utf-8")
    code, data = run_import(root, "--dry-run", "--json", tty=False)
    assert code == 1 and data["state"] == "blocked", data
    assert "1 uncommitted file(s)" in data["next"], data["next"]
    assert "git -C .factory status names them" in data["next"], data["next"]
    assert "withheld" in data["next"], data["next"]
    # the ruling's fourth note: the fail-closed sentence, never the keyed
    assert "the call is not a person's own terminal" in data["next"], data["next"]
    assert "caller's row" not in data["next"], data["next"]
    text = json.dumps(data)
    assert "MKLZ01" not in text, text
    assert "HS-002" not in text, text


# -------- fix-import-titles-C1-1, the remainders: the fail-closed guards ----


def test_fit_c1_1_a_marker_without_session_id_withholds_every_name(marked):
    """(a) A marker file without session_id reads StoreCorrupt: the call
    carries a key whose marker cannot be read, and the import withholds
    every old name (fix-import-titles-C1-1)."""
    calls = marked / ".factory" / "local" / "hooks" / "calls"
    calls.mkdir(parents=True, exist_ok=True)
    (calls / "corrupted.json").write_text(json.dumps({
        "agent_id": "", "agent_type": "", "cwd": str(marked)}), encoding="utf-8")
    from tests.unit.importer_layouts import run_import

    code, data = run_import(marked, "--dry-run", "--json", tty=True,
                            environ_extra={"VSDD_CALLER": "corrupted"})
    assert code == 0 and data["state"] == "planned", data
    assert data["converted"], data["counts"]
    for entry in data["converted"]:
        assert "from" not in entry and "to" not in entry, entry
        assert entry["from_digest"] and entry["to_digest"], entry
    assert "withheld" in data["next"], data["next"]


def test_fit_c1_1_an_unreadable_table_withholds_every_name(marked, monkeypatch):
    """(b) ``hooks.policy.tables`` faulting reads fail closed: a keyed call
    whose table cannot load withholds every name
    (fix-import-titles-C1-1)."""
    import vsdd.hooks.policy as policy
    from vsdd.state.imports.apply import run

    def broken():
        raise policy.PolicyInvalid("the table cannot be read")

    monkeypatch.setattr(policy, "tables", broken)
    data = run(marked, dry_run=True, auto_allow="off",
               caller={"agent_type": ""}, keyed=True)
    assert data["state"] == "planned", data
    for entry in data["converted"]:
        assert "from" not in entry and "to" not in entry, entry
    text = json.dumps(data).lower()
    for cls, mark in batt_markers().items():
        assert mark.lower() not in text, (cls, mark)


def batt_markers():
    from tests.unit import test_index_wall_markers as batt

    return batt.MARKERS


def test_fit_c1_1_an_unreadable_place_withholds_and_never_raises(marked, monkeypatch):
    """(c) ``_path_classes`` faulting withholds a converted, a left_out and
    a not_imported entry, and nothing raises: the classing fault of any
    list is fail closed (fix-import-titles-C1-1)."""
    import vsdd.hooks.policy as policy
    import vsdd.state.imports.apply as apply_module
    from tests.unit.importer_layouts import run_import

    def broken(root, rel):
        raise policy.PolicyInvalid("the place cannot be read")

    monkeypatch.setattr(apply_module, "_path_classes", broken)
    data = apply_module.run(marked, dry_run=True, auto_allow="off",
                            caller={"agent_type": ""}, keyed=True)
    assert data["state"] == "planned", data
    assert data["converted"], data["counts"]
    for entry in data["converted"]:
        assert "from" not in entry and "to" not in entry, entry
        assert entry["withheld_classes"] == ["unreadable"], entry
    for entry in data["left_out"]:
        assert "path" not in entry and entry["path_digest"], entry
    for each in data["not_imported"]:
        assert isinstance(each, dict) and each["path_digest"], each
    # the NEW-path branch's own guard: an unreadable place withholds the
    # NEW paths of defaults, nonconforming and waived too, the classing
    # fault claimed as `unreadable` (fix-import-unkeyed-C1-1)
    for name in ("defaults", "nonconforming", "waived"):
        for entry in data[name]:
            assert "path" not in entry, (name, entry)
            assert entry["path_classes"] == ["unreadable"], (name, entry)
    # a person's call is untouched by the fault: the reader is None
    code, person = run_import(marked, "--dry-run", "--json", tty=True)
    assert code == 0 and person["state"] == "planned", person
    assert planned_entries_whole(person)


def test_fit_c1_1_the_note_names_the_tip_for_a_dry_run_and_the_tag_after(marked):
    """(d) A keyed dry run's withheld-names note names the state branch's
    tip and not the archive tag; the applied object's note names the tag,
    beside which tree a NEW name's digest hashes (fix-import-titles-C1-1,
    part 3; co-importer-r2-C1-1)."""
    from vsdd.state.imports import TAG, apply as apply_module

    _code, data = _keyed_run(marked, "noteplc01")
    assert f"ls-tree -r --name-only {data['tip']}" in data["next"], data["next"]
    assert TAG not in data["next"], data["next"]
    # the keyed sentence names the caller's row; the fail-closed sentence
    # never does (ORCH-195, the ruling's fourth note)
    assert "caller's row" in data["next"], data["next"]
    out = apply_module._withheld_object(
        marked, {"next": "", "uncommitted": ["STATE.md"]},
        apply_module._WITHHOLD_ALL, dry_run=False)
    assert TAG in out["next"], out["next"]
    assert "'.factory/'" in out["next"], out["next"]


# --------- widen-importer-r6-C2-2: the lossless-rename guard has its test ---


def test_c2_2_a_staged_edit_rename_keeps_its_edit(tmp_path):
    """The staged-edit rename of the gone STATE.md: `git -C .factory mv
    STATE.md STATE-old.md`, a line appended, `git add` -- status `R ` with
    a blob the index carries changed, so the whole-mount restore would
    discard the staged edit. (The state file is padded and committed
    first: on the skeleton's sixteen-byte STATE.md git's status pairs no
    rename and the shape reads A+D, which the lossless guard never sees.)
    No whole-mount restore is printed; the by-name remedy is, and the
    chain ends planned with the clean layout's converted count and the
    edit kept (widen-importer-r6-C2-2)."""
    from tests.unit.importer_layouts import legacy_project, run_import

    clean = legacy_project(tmp_path / "clean")
    _code, planned = run_import(clean, "--dry-run")
    clean_converted = planned["counts"]["converted"]
    root = legacy_project(tmp_path)
    from vsdd.state.gitrun import git

    state_md = root / ".factory" / "STATE.md"
    state_md.write_text(
        state_md.read_text(encoding="utf-8") + "padding of the round\n" * 12,
        encoding="utf-8",
    )
    git(root / ".factory", "add", "STATE.md")
    git(root / ".factory", "commit", "-qm", "vsdd test: a padded state file")
    git(root / ".factory", "mv", "STATE.md", "STATE-old.md")
    state_old = root / ".factory" / "STATE-old.md"
    state_old.write_text(
        state_old.read_text(encoding="utf-8") + "\nan edit of the round\n",
        encoding="utf-8",
    )
    git(root / ".factory", "add", "STATE-old.md")
    assert git(root / ".factory", "status", "--porcelain=v1", "-z", "-uall"
               ).startswith("R  "), git(root / ".factory", "status", "--porcelain")
    _code, blocked = run_import(root, "--dry-run")
    assert blocked["state"] == "blocked", blocked
    assert _WHOLE_MOUNT not in blocked["next"], blocked["next"]
    assert _BY_NAME in blocked["next"], blocked["next"]
    _edited_chain_to_planned(root, clean_converted)
    assert "an edit of the round" in state_old.read_text(encoding="utf-8")


# ------- the remainders: the walk measured list by list, and .worktrees ----


def test_co_importer_r2_the_walk_holds_for_both_readers(marked):
    """The differential (co-importer-r2-C1-1, the remainders): the person's
    object and the session's object side by side, list by list -- every
    entry that carries a path in the person's object carries none in the
    session's, and its digest instead. The lists the one walk holds stand
    non-empty by name, a waived entry among them since the padded debt
    plant, so no list of the walk is judged in silence -- not
    `nonconforming`, not `waived`."""
    from tests.unit.importer_layouts import run_import

    _code, person = run_import(marked, "--dry-run", "--json", tty=True)
    assert person["state"] == "planned", person
    code, session = run_import(marked, "--dry-run", "--json", tty=False)
    assert code == 0 and session["state"] == "planned", session
    for name in ("converted", "left_out", "not_imported", "defaults",
                 "nonconforming", "waived"):
        assert person[name], name
    sessions_object_withholds(person, session)


def test_c1_1_a_story_worktrees_path_stands_for_every_reader(tmp_path):
    """The `.worktrees/` stand of the one walk (fix-import-unkeyed-C1-1):
    a story worktree directly under <root>/.worktrees, made with `git
    worktree add`, is the session's thing to show -- setup's step 6 shows
    `worktrees` -- so the session's call (no key, no terminal) and a keyed
    row's call keep each `worktrees` entry's `path` whole, as the
    person's call does."""
    from tests.unit.importer_layouts import legacy_project, run_import

    root = legacy_project(tmp_path, worktrees=("S-1.01",))
    _code, person = run_import(root, "--dry-run", "--json", tty=True)
    assert person["state"] == "planned", person
    paths = [entry["path"] for entry in person["worktrees"]]
    assert paths and all(".worktrees/" in path for path in paths), paths
    code, session = run_import(root, "--dry-run", "--json", tty=False)
    assert code == 0 and session["state"] == "planned", session
    assert [entry["path"] for entry in session["worktrees"]] == paths, (
        session["worktrees"])
    _code, keyed = _keyed_run(root, "worktr01")
    assert keyed["state"] == "planned", keyed
    assert [entry["path"] for entry in keyed["worktrees"]] == paths, (
        keyed["worktrees"])

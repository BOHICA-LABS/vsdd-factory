"""The close-out round co-final-product-396's own tests (ORCH-644).

One major, one ruling, part (a): a greenfield project's
``release.version_files`` is detected by ``vsdd init`` before any manifest
exists and never again — the key stays ``[]`` and every release ships the
old version in the manifest. The fix re-detects the version files by code
where the manifest comes to stand (the toolchain's application, the plan's
checkpoint) and, at the latest, at the release's start, when the key is
empty and a manifest with a version stands. The guards, word for word: only
where the key is empty and was never set by a person; only a manifest the
toolchain names, of a kind the release's own readers can write; a manifest
with a dynamic version, or two candidates, sets nothing and says why; the
plan's line says what is set.

Measured before the fix (base ded76e02, 2026-12-09): ``vsdd init`` on a
scratch tree that already held a ``pyproject.toml`` of version 0.1.0 wrote
``version_files = []`` — the key is never detected by init, whatever stands
in the tree; ``release.version_files`` is read in the product by the loader's
default, the release gate and the release files alone; no line of
``state/detection.py`` named a version.

The parts of the ruling this round does not build — the release decision's
packet naming the files (state/decisions.py, state/packets.py) and the
release gate's refusal of a tag whose tree disagrees (gates/gate_release.py)
— stand in files this round does not own; nothing here pins them.
"""

from __future__ import annotations

import json
import subprocess
import tomllib
from types import SimpleNamespace

from tests.design import design_path

from . import release_cmd_project as rcp
from . import survey_build_project as sb
from . import survey_plan_project as spp
from . import survey_upkeep_project as sup
from .test_packet_sections_units import _write_toolchain


def _git(root, *args: str, check: bool = True) -> str:
    done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    if check and done.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {done.stderr}")
    return done.stdout.strip()


def _factory(root) -> dict:
    return tomllib.loads(
        (root / ".factory" / "factory.toml").read_text(encoding="utf-8"))


def _run(ns) -> dict:
    return rcp.work(ns.root, ns.cycle, ns.run)


_STATIC_PYPROJECT = '[project]\nname = "t"\nversion = "1.2.0"\n'
_DYNAMIC_PYPROJECT = '[project]\nname = "t"\ndynamic = ["version"]\n'


# --- the plan's checkpoint: the key set by code -----------------------------


def test_the_plan_checkpoint_sets_the_version_files_by_code(tmp_path):
    """ORCH-644, the toolchain's application: a manifest the toolchain names
    holding a version the release's own readers can write sets the empty key
    by code, the plan's line says so, and a second plan reads current (no
    rewrite of what a person may now edit)."""
    from vsdd.state.toolchain import toolchain_apply, toolchain_plan

    root = sup.make(tmp_path)
    (root / "pyproject.toml").write_text(_STATIC_PYPROJECT, encoding="utf-8")
    _write_toolchain(root, '[paths]\nmanifests = ["pyproject.toml"]\n')
    spp.approve_spec(root, standing=True)

    plan = toolchain_plan(root)
    assert plan["state"] == "pending", plan
    line = next(one for one in plan["lines"] if one.get("table") == "release")
    assert line["key"] == "version_files", line
    assert line["value"] == [{"path": "pyproject.toml",
                              "key": "project.version"}], line
    assert "set by code" in line.get("note", ""), line

    applied = toolchain_apply(root)
    assert applied["state"] == "applied", applied
    held = _factory(root)["release"]["version_files"]
    assert held == [{"path": "pyproject.toml", "key": "project.version"}], held
    # a second plan reads current: nothing is applied twice
    again = toolchain_plan(root)
    assert again["state"] == "current", again
    assert not [one for one in again["lines"] if one.get("table") == "release"]


def test_the_plan_checkpoint_sets_nothing_where_the_answer_is_not_one(tmp_path):
    """ORCH-644's guards: a dynamic version, or two candidates, set nothing
    — and the detection says why."""
    from vsdd.state import detection as DT
    from vsdd.state.toolchain import toolchain_apply

    root = sup.make(tmp_path)
    (root / "pyproject.toml").write_text(_DYNAMIC_PYPROJECT, encoding="utf-8")
    _write_toolchain(root, '[paths]\nmanifests = ["pyproject.toml"]\n')
    spp.approve_spec(root, standing=True)
    applied = toolchain_apply(root)
    release_lines = [one for one in applied.get("lines", [])
                     if one.get("table") == "release"]
    assert not release_lines, applied
    assert _factory(root)["release"]["version_files"] == []
    _entry, why = DT.version_files(root, ["pyproject.toml"])
    assert "dynamic" in why, why

    (root / "package.json").write_text('{"name": "t", "version": "1.2.0"}\n',
                                       encoding="utf-8")
    # one candidate stands (the dynamic pyproject is no candidate): the
    # answer is that one
    _entry, why = DT.version_files(root, ["pyproject.toml", "package.json"])
    assert _entry == [{"path": "package.json", "key": "version"}], (why, _entry)
    (root / "pyproject.toml").write_text(_STATIC_PYPROJECT, encoding="utf-8")
    _entry, why = DT.version_files(root, ["pyproject.toml", "package.json"])
    assert not _entry and "two manifests hold a version" in why, why


def test_a_persons_own_value_is_never_replaced(tmp_path):
    """The guard word for word: where the key holds a person's value (here
    one set by hand to another file), the plan's checkpoint sets nothing."""
    from tests.unit._repo import set_keys
    from vsdd.state.toolchain import toolchain_apply

    root = sup.make(tmp_path)
    (root / "pyproject.toml").write_text(_STATIC_PYPROJECT, encoding="utf-8")
    _write_toolchain(root, '[paths]\nmanifests = ["pyproject.toml"]\n')
    persons = [{"path": "VERSION", "key": ""}]
    set_keys(root, "release", version_files=persons)
    spp.approve_spec(root, standing=True)

    applied = toolchain_apply(root)
    assert not [one for one in applied.get("lines", [])
                if one.get("table") == "release"], applied
    assert _factory(root)["release"]["version_files"] == persons


# --- the release's start ----------------------------------------------------


def _greenfield_release(tmp_path, pyproject: str):
    """The greenfield world through a real release: a manifest standing, the
    version files unconfigured, one released baseline. Answers the job's
    own result beside the project."""
    root = sup.make(tmp_path)
    (root / "pyproject.toml").write_text(pyproject, encoding="utf-8")
    from tests.unit._repo import set_keys

    set_keys(root, "paths", manifests=["pyproject.toml"])
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "the manifest")
    head = rcp._deliver_story(root)
    rcp.approve_release(root)
    run = rcp.open_run(root)
    return SimpleNamespace(root=root, cycle=rcp.CYCLE, run=run, head=head)


def test_the_release_start_sets_the_version_files_and_the_tag_reads_it(tmp_path):
    """ORCH-644, at the latest at the release's start: the release sets the
    empty key by code from the manifest, its commit changes the manifest's
    version, and the tag's tree reads it."""
    ns = _greenfield_release(tmp_path, _STATIC_PYPROJECT)
    answer = _run(ns)
    assert answer["ok"] and answer["state"] == "published", answer
    assert answer["version"] == "1.3.0", answer
    root = ns.root
    commit = rcp.release_of(root)["commit"]
    changed = _git(root, "diff", "--name-only", ns.head, commit)
    assert "pyproject.toml" in changed, changed
    tagged = _git(root, "rev-parse", "refs/tags/v1.3.0^{}")
    assert tagged == commit
    shown = _git(root, "show", f"{tagged}:pyproject.toml")
    assert 'version = "1.3.0"' in shown, shown
    assert _factory(root)["release"]["version_files"] == [
        {"path": "pyproject.toml", "key": "project.version"}]


def test_the_release_start_replaces_no_persons_value(tmp_path):
    """A person's own value stands: the release writes the file the person
    configured and leaves both the key and the manifest alone."""
    root = sup.make(tmp_path)
    (root / "pyproject.toml").write_text(_STATIC_PYPROJECT, encoding="utf-8")
    (root / "VERSION").write_text("1.2.0\n", encoding="utf-8")
    from tests.unit._repo import set_keys

    set_keys(root, "paths", manifests=["pyproject.toml"])
    set_keys(root, "release", version_files=[{"path": "VERSION"}])
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "the person's files")
    head = rcp._deliver_story(root)
    rcp.approve_release(root)
    run = rcp.open_run(root)
    ns = SimpleNamespace(root=root, cycle=rcp.CYCLE, run=run, head=head)
    answer = _run(ns)
    assert answer["ok"] and answer["state"] == "published", answer
    commit = rcp.release_of(root)["commit"]
    changed = _git(root, "diff", "--name-only", head, commit)
    assert "pyproject.toml" not in changed, changed
    assert _factory(root)["release"]["version_files"] == [{"path": "VERSION"}]
    shown = _git(root, "show", f"{commit}:VERSION")
    assert shown == "1.3.0", shown


def test_the_release_notes_the_way_when_no_answer(tmp_path):
    """A dynamic version sets nothing at the release's start, and the why is
    said: the release's own record carries it."""
    ns = _greenfield_release(tmp_path, _DYNAMIC_PYPROJECT)
    answer = _run(ns)
    assert answer["ok"] and answer["state"] == "published", answer
    assert _factory(ns.root)["release"]["version_files"] == []
    notes = rcp.release_of(ns.root).get("notes") or []
    assert any("dynamic" in one for one in notes), notes


def test_the_set_is_stable_once_it_lands(tmp_path):
    """The release's start answers current once the key stands: no release
    rewrites the key a person may now edit."""
    ns = _greenfield_release(tmp_path, _STATIC_PYPROJECT)
    answer = _run(ns)
    assert answer["state"] == "published", answer
    from vsdd.state.toolchain import set_version_files

    again = set_version_files(ns.root)
    assert again["state"] == "current", again
    assert _factory(ns.root)["release"]["version_files"] == [
        {"path": "pyproject.toml", "key": "project.version"}]


# --- the four pages say what is built ---------------------------------------


def test_the_pages_say_what_is_built():
    """The four pages the rider names carry the by-code detection: the key's
    row, the configuration topic's sample, the release workflow's does-line
    and the release command's version rule. The row no longer claims the
    key detected by vsdd init — init writes the empty list whatever stands —
    and the pages state the emptied-list limit."""
    row = next(
        one for one in tomllib.loads(
            design_path("tables/config-keys.toml").read_text(encoding="utf-8")
        )["config_key"]
        if one.get("key") == "release.version_files"
    )
    assert "init" not in row, row
    assert "Set by code while empty" in row["meaning"], row
    assert "an emptied list reads as unset" in row["meaning"], row
    topic = design_path("topics/project-configuration.md").read_text(
        encoding="utf-8")
    assert "set by code from a manifest at the release's start" in topic
    assert "an emptied list reads as unset" in topic
    workflow = design_path("workflows/release.md").read_text(encoding="utf-8")
    assert "one is set by code from the manifest the configuration names" in \
        workflow
    command = design_path("commands/release.md").read_text(encoding="utf-8")
    assert "the tool sets it by code from the manifest" in command
    assert "the list `vsdd init` writes" in command
    assert "emptied reads as unset" in command
    # the ruled second pass: the hub's silence, the first-release wait and
    # the manifest left alone
    assert "the version files are a person's to name, per member" in command
    assert ("the first release's version is not taken from a manifest by "
            "code") in command
    assert ("a manifest whose version stands above the version the release "
            "computes is left alone") in command


# --- the second round: the why on the plan, the placement, the walk ---------


def test_the_plan_says_why_nothing_was_set(tmp_path):
    """ORCH-644, 'sets nothing and says why' at the toolchain's application:
    the plan's answer carries the why where the key is left unset — the
    dynamic world's and the two-candidates world's — through the plan and
    the application both, on the why's own key (T2,
    co-final-product-396-C2-1: `waited` holds the [paths].source sentence
    alone, as on the base)."""
    from vsdd.state.toolchain import toolchain_apply, toolchain_plan

    root = sup.make(tmp_path)
    (root / "pyproject.toml").write_text(_DYNAMIC_PYPROJECT, encoding="utf-8")
    _write_toolchain(root, '[paths]\nmanifests = ["pyproject.toml"]\n')
    spp.approve_spec(root, standing=True)
    plan = toolchain_plan(root)
    assert plan.get("version_files_why", "").startswith(
        "release.version_files is not set by code: "), plan
    assert "dynamic" in plan["version_files_why"], plan
    assert not any(one.startswith("release.version_files is not set by code: ")
                   for one in plan.get("waited", [])), plan
    applied = toolchain_apply(root)
    assert applied.get("version_files_why", "").startswith(
        "release.version_files is not set by code: "), applied
    assert not any(one.startswith("release.version_files is not set by code: ")
                   for one in applied.get("waited", [])), applied
    assert _factory(root)["release"]["version_files"] == []

    two = sup.make(tmp_path / "two")
    (two / "pyproject.toml").write_text(_STATIC_PYPROJECT, encoding="utf-8")
    (two / "package.json").write_text('{"name": "t", "version": "1.2.0"}',
                                      encoding="utf-8")
    _write_toolchain(two, '[paths]\nmanifests = '
                          '["pyproject.toml", "package.json"]\n')
    spp.approve_spec(two, standing=True)
    plan = toolchain_plan(two)
    assert "two manifests hold a version" in plan.get("version_files_why",
                                                      ""), plan
    assert not any(one.startswith("release.version_files is not set by code: ")
                   for one in plan.get("waited", [])), plan


def test_the_commented_empty_line_applies_the_rest_and_says_why(tmp_path):
    """The version line is placed only where the candidate with it still
    measures: the empty line with a trailing comment (the topic page's own
    sample) cannot take the placement, the key is left out, the why is
    said, and every other planned line applies."""
    from vsdd.state.toolchain import toolchain_apply, toolchain_plan

    root = sup.make(tmp_path)
    (root / "pyproject.toml").write_text(_STATIC_PYPROJECT, encoding="utf-8")
    _write_toolchain(root, '[paths]\nmanifests = ["pyproject.toml"]\n')
    spp.approve_spec(root, standing=True)
    path = root / ".factory" / "factory.toml"
    text = path.read_text(encoding="utf-8")
    assert "version_files = []\n" in text, text
    # the topic page's own sample: the empty line carries a trailing comment
    path.write_text(text.replace("version_files = []\n",
                                 "version_files = []  # none yet\n", 1),
                    encoding="utf-8")
    plan = toolchain_plan(root)
    assert plan["state"] == "pending", plan
    applied = toolchain_apply(root)
    assert applied["state"] == "applied", applied
    held = _factory(root)
    assert held["paths"]["manifests"] == ["pyproject.toml"], held
    assert held["release"]["version_files"] == [], held
    assert "cannot be placed by code" in applied.get("version_files_why",
                                                     ""), applied
    assert not any("cannot be placed by code" in one
                   for one in applied.get("waited", [])), applied


def test_the_detection_counts_a_file_once_and_stops_at_two_candidates(tmp_path):
    """The walk de-duplicates the hits by their path below the root and
    stops only when a second candidate stands: two dynamic manifests hide
    no static third, and a file the manifests name twice counts once."""
    from vsdd.state import detection as DT

    root = sup.make(tmp_path)
    for name in ("a", "b", "c"):
        (root / name).mkdir()
    (root / "a" / "pyproject.toml").write_text(_DYNAMIC_PYPROJECT,
                                               encoding="utf-8")
    (root / "b" / "pyproject.toml").write_text(_DYNAMIC_PYPROJECT,
                                               encoding="utf-8")
    (root / "c" / "package.json").write_text(
        '{"name": "t", "version": "1.2.0"}', encoding="utf-8")
    entries, why = DT.version_files(
        root, ["a/pyproject.toml", "b/pyproject.toml", "c/package.json"])
    assert entries == [{"path": "c/package.json", "key": "version"}], \
        (why, entries)

    (root / "pyproject.toml").write_text(_STATIC_PYPROJECT, encoding="utf-8")
    entries, why = DT.version_files(root, ["pyproject.toml", "*.toml"])
    assert entries == [{"path": "pyproject.toml", "key": "project.version"}], \
        (why, entries)


# --- the second round: the release's start before the version is read -------


def _primordial(tmp_path, route: str = "standard"):
    """The primordial world of the check's measurement (base ded76e02,
    2026-12-09): sb.make's tree, pyproject.toml 2.0.0 committed,
    paths.manifests = ["pyproject.toml"] and the key empty — what real
    ``vsdd init`` leaves on such a tree — the route named on the open
    cycle."""
    root = sb.make(tmp_path)
    (root / "pyproject.toml").write_text(
        '[project]\nname = "t"\nversion = "2.0.0"\n', encoding="utf-8")
    from tests.unit._repo import set_keys

    set_keys(root, "paths", manifests=["pyproject.toml"])
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "the manifest")
    head = rcp._deliver_story(root)
    rcp._set_route(root, route)
    rcp.approve_release(root)
    return SimpleNamespace(root=root, cycle=rcp.CYCLE, run=rcp.open_run(root),
                           head=head)


def test_the_primordial_first_release_takes_the_manifest_version(tmp_path):
    """The primordial 2.0.0 world through a real release, re-ruled to the
    base's version (T4, ORCH-2063; old: the version was 2.0.0, the tag
    v2.0.0 and the key stood set by code): the by-code set waits before a
    first release, the release answers the base's 0.1.0, the manifest is
    untouched, the key stands empty and the note is said."""
    ns = _primordial(tmp_path)
    answer = _run(ns)
    assert answer["ok"] and answer["state"] == "published", answer
    assert answer["version"] == "0.1.0", answer
    root = ns.root
    commit = rcp.release_of(root)["commit"]
    changed = _git(root, "diff", "--name-only", ns.head, commit)
    assert "pyproject.toml" not in changed, changed
    tagged = _git(root, "rev-parse", "refs/tags/v0.1.0^{}")
    assert tagged == commit
    shown = _git(root, "show", f"{tagged}:pyproject.toml")
    assert 'version = "2.0.0"' in shown, shown
    assert _factory(root)["release"]["version_files"] == []
    notes = rcp.release_of(root).get("notes") or []
    assert any("the first release's version is not taken from a manifest "
               "by code" in one for one in notes), notes


def test_the_primordial_trivial_route_takes_the_manifest_version(tmp_path):
    """The trivial route's first release waits too (T4, ORCH-2063; old: the
    version was 2.0.0 with the key set): the note is said and the base's
    0.0.1 stands."""
    ns = _primordial(tmp_path, route="trivial")
    answer = _run(ns)
    assert answer["ok"] and answer["state"] == "published", answer
    assert answer["version"] == "0.0.1", answer
    commit = rcp.release_of(ns.root)["commit"]
    changed = _git(ns.root, "diff", "--name-only", ns.head, commit)
    assert "pyproject.toml" not in changed, changed
    assert _factory(ns.root)["release"]["version_files"] == []
    notes = rcp.release_of(ns.root).get("notes") or []
    assert any("the first release's version is not taken from a manifest "
               "by code" in one for one in notes), notes


def test_the_version_memo_does_not_cross_the_by_code_set(tmp_path):
    """The Rel the by-code set builds carries no memo: a version computed
    against the empty key before the set never reaches the parts nor the
    result (a named baseline's world, where the set lifts the version the
    release computes — the primordial shape of the old world waits now,
    T4, ORCH-2063; old: 2.0.0 with no baseline)."""
    root = sb.make(tmp_path)
    (root / "pyproject.toml").write_text(
        '[project]\nname = "t"\nversion = "2.0.0"\n', encoding="utf-8")
    from tests.unit._repo import set_keys
    from vsdd.state.cycles import cycle_read, cycle_write

    set_keys(root, "paths", manifests=["pyproject.toml"])
    record = cycle_read(root, rcp.CYCLE)
    record["baseline"] = "v1.2.0"
    cycle_write(root, record)
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "the manifest")
    rcp._deliver_story(root)
    rcp.approve_release(root)
    run = rcp.open_run(root)
    from vsdd.gates.release import Rel, _work

    ctx = rcp.job_of(root, run, rcp.CYCLE)
    rel = Rel(ctx=ctx, config=ctx.config, cycle=rcp.CYCLE, run_id=run,
              session=rcp.SESSION)
    rel.version  # memoized against the configuration the release came in with
    answer = _work(rel)
    assert answer["ok"] and answer["state"] == "published", answer
    assert answer["version"] == "2.1.0", answer


def test_the_release_reads_the_manifest_at_the_approved_commit(tmp_path):
    """The candidates are read at the approved commit, not the tree's: the
    approved commit's manifest is dynamic and sets nothing (the note says
    why), whatever static text the working tree holds (the released world
    the by-code set answers in — the primordial 2.0.0 shape of the old
    world waits now, T4, ORCH-2063)."""
    root = sup.make(tmp_path)
    from tests.unit._repo import set_keys

    set_keys(root, "paths", manifests=["pyproject.toml"])
    (root / "pyproject.toml").write_text(_DYNAMIC_PYPROJECT, encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "the dynamic manifest")
    head = rcp._deliver_story(root)
    # the tree's static text is not the ground the by-code set reads
    (root / "pyproject.toml").write_text(_STATIC_PYPROJECT, encoding="utf-8")
    rcp.approve_release(root)
    ns = SimpleNamespace(root=root, cycle=rcp.CYCLE, run=rcp.open_run(root),
                         head=head)
    answer = _run(ns)
    assert answer["ok"] and answer["state"] == "published", answer
    assert answer["version"] == "1.3.0", answer
    assert _factory(root)["release"]["version_files"] == []
    notes = rcp.release_of(root).get("notes") or []
    assert any("declares a dynamic version" in one for one in notes), notes


# --- the second round: the guards, each with its row of breaks --------------


def test_a_members_part_leaves_the_roots_key_alone(tmp_path):
    """The member guard: a member's part runs the by-code side never — the
    hub root's factory.toml stands as it was, the member's key with it."""
    ns = _greenfield_release(tmp_path, _STATIC_PYPROJECT)
    from dataclasses import replace

    from vsdd.gates.release import Rel, _version_files_by_code

    ctx = rcp.job_of(ns.root, ns.run, ns.cycle)
    rel = Rel(ctx=ctx, config=ctx.config, cycle=ns.cycle, run_id=ns.run,
              session=rcp.SESSION)
    member = replace(rel, repo="member-one")
    out = _version_files_by_code(member)
    assert out is member, out
    assert _factory(ns.root)["release"]["version_files"] == []


def test_the_detection_skips_hidden_and_outside_names(tmp_path):
    """A glob that reaches .factory/ or .git/ sets nothing from there, and
    a manifest spelled outside the tree (an absolute name, one that climbs)
    sets nothing at all."""
    from vsdd.state import detection as DT

    root = sup.make(tmp_path)
    (root / "pyproject.toml").write_text(_STATIC_PYPROJECT, encoding="utf-8")
    (root / ".factory" / "pyproject.toml").write_text(_STATIC_PYPROJECT,
                                                      encoding="utf-8")
    (root / ".git" / "pyproject.toml").write_text(_STATIC_PYPROJECT,
                                                  encoding="utf-8")
    entries, why = DT.version_files(
        root, ["pyproject.toml", ".factory/pyproject.toml",
               ".git/pyproject.toml"])
    assert entries == [{"path": "pyproject.toml", "key": "project.version"}], \
        (why, entries)

    absolute, why = DT.version_files(root, [str(root / "pyproject.toml")])
    assert absolute == [], (why, absolute)

    (tmp_path / "spy").mkdir()
    (tmp_path / "spy" / "pyproject.toml").write_text(_STATIC_PYPROJECT,
                                                     encoding="utf-8")
    climbing, why = DT.version_files(root, ["../spy/pyproject.toml"])
    assert climbing == [], (why, climbing)


def test_a_busy_flush_lock_leaves_the_release_published(tmp_path, monkeypatch):
    """A flush lock busy at the release's start is refused once and the
    release goes on: the by-code side is no gate, the key stands empty, and
    a busy lock is no lawful why on the release's record."""
    ns = _greenfield_release(tmp_path, _STATIC_PYPROJECT)
    import vsdd.state.store as store

    real_locked = store.locked
    seen = {"n": 0}

    def busy_first(project, name="flush.lock", wait=3.0):
        if name == "flush.lock" and seen["n"] == 0:
            seen["n"] += 1
            raise store.StoreBusy("busy")
        return real_locked(project, name, wait)

    monkeypatch.setattr(store, "locked", busy_first)
    answer = _run(ns)
    assert answer["ok"] and answer["state"] == "published", answer
    assert _factory(ns.root)["release"]["version_files"] == []
    notes = rcp.release_of(ns.root).get("notes") or []
    assert not any("version file" in one for one in notes), notes


def test_a_by_code_fault_leaves_the_release_published(tmp_path, monkeypatch):
    """A fault of the by-code side is no gate: the record carries the
    traceback and the release publishes with the key empty. (T6,
    co-final-product-396-C2-2:) the job's log holds the fault — the
    traceback lands there, `_traceback` reading the release, not the
    context's context."""
    ns = _greenfield_release(tmp_path, _STATIC_PYPROJECT)
    import vsdd.state.toolchain as toolchain

    def boom(project, **kw):
        raise RuntimeError("the by-code fault")

    monkeypatch.setattr(toolchain, "set_version_files", boom)
    answer = _run(ns)
    assert answer["ok"] and answer["state"] == "published", answer
    assert _factory(ns.root)["release"]["version_files"] == []
    log = (ns.root / ".factory" / "local" / "jobs" / "release-test.log") \
        .read_text(encoding="utf-8")
    assert "the by-code fault" in log, log
    assert "Traceback" in log, log


def test_the_note_names_the_path_once(tmp_path):
    """(T6, co-final-product-396-C2-3): the approved-commit reader raises
    the unreadability alone, so the release's note names the path once and
    carries no git text."""
    root = sup.make(tmp_path)
    from tests.unit._repo import set_keys

    set_keys(root, "paths", manifests=["pyproject.toml"])
    head = rcp._deliver_story(root)
    # the manifest stands on disk and never at the approved commit
    (root / "pyproject.toml").write_text(_STATIC_PYPROJECT, encoding="utf-8")
    rcp.approve_release(root)
    ns = SimpleNamespace(root=root, cycle=rcp.CYCLE, run=rcp.open_run(root),
                         head=head)
    answer = _run(ns)
    assert answer["ok"] and answer["state"] == "published", answer
    assert _factory(root)["release"]["version_files"] == []
    notes = rcp.release_of(root).get("notes") or []
    expected = ("no version file is configured: pyproject.toml: "
                "not readable at the approved commit")
    assert expected in notes, notes
    assert not any(f"{expected}: git show" in one for one in notes), notes


def test_a_begun_release_sets_nothing_more(tmp_path):
    """The by-code set runs while the release is not begun: a resumed run
    whose version stands reads the record and leaves the key as the hand
    emptied it."""
    ns = _greenfield_release(tmp_path, _STATIC_PYPROJECT)
    answer = _run(ns)
    assert answer["ok"] and answer["state"] == "published", answer
    from tests.unit._repo import set_keys

    set_keys(ns.root, "release", version_files=[])
    again = _run(SimpleNamespace(root=ns.root, cycle=ns.cycle,
                                 run=rcp.open_run(ns.root), head=ns.head))
    assert again["ok"] and again["state"] == "published", again
    assert _factory(ns.root)["release"]["version_files"] == []


def test_an_emptied_list_reads_as_unset(tmp_path):
    """The ruled limit: the store cannot tell a person's emptied list from
    init's empty list, and an emptied list reads as unset — the release's
    start sets the key by code again."""
    root = sup.make(tmp_path)
    (root / "pyproject.toml").write_text(_STATIC_PYPROJECT, encoding="utf-8")
    from tests.unit._repo import set_keys

    set_keys(root, "release", version_files=[{"path": "VERSION", "key": ""}])
    set_keys(root, "release", version_files=[])
    set_keys(root, "paths", manifests=["pyproject.toml"])
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "the manifest")
    head = rcp._deliver_story(root)
    rcp.approve_release(root)
    ns = SimpleNamespace(root=root, cycle=rcp.CYCLE, run=rcp.open_run(root),
                         head=head)
    answer = _run(ns)
    assert answer["ok"] and answer["state"] == "published", answer
    assert _factory(root)["release"]["version_files"] == [
        {"path": "pyproject.toml", "key": "project.version"}]


# --- the ruled second pass ---------------------------------------------------


def test_the_hub_sets_nothing_by_code(tmp_path):
    """(T1, ORCH-2062), through the real hub release: at a hub nothing is
    set by code. The plan's application leaves the hub's top-level
    `release.version_files` empty, every member's view reads no version
    file, every factory.toml under the hub is byte for byte what the
    application alone left, and the release publishes the base's
    versions."""
    from tests.unit.test_cycles_support import write_state
    from tests.unit.test_hub_deliver_release import _prepared, _release
    from tests.unit.test_hub_state_misc import _approve_spec
    from vsdd.config import load
    from vsdd.hub import entries, member_dir, view
    from vsdd.state import toolchain as TC

    hub, _cycle, run = _prepared(tmp_path)
    # a released cycle in the hub's store, so the by-code set's
    # first-release wait does not mask the hub's own silence here
    sup.released(hub, version="1.2.0")
    (hub / "pyproject.toml").write_text(
        '[project]\nname = "t"\nversion = "1.2.0"\n', encoding="utf-8")
    write_state(hub, "specs/architecture/toolchain.toml",
                '[paths]\nmanifests = ["pyproject.toml"]\n')
    _approve_spec(hub)

    applied = TC.toolchain_apply(hub)
    assert applied["state"] == "applied", applied
    hub_text = (hub / ".factory" / "factory.toml").read_bytes()
    assert tomllib.loads(hub_text.decode("utf-8"))["release"][
        "version_files"] == []
    # every factory.toml under the hub, as the application alone left it
    before = {one: one.read_bytes() for one in sorted(hub.rglob(
        "factory.toml"))}

    code, out, err = _release(hub, run, tmp_path)
    assert code == 0, (out, err)
    answer = json.loads(out)
    assert answer["ok"] is True and answer["state"] == "published", answer
    # the base's own words in this world (the ruling's measure of ORCH-2062,
    # on the base's export: api-0.1.0 web-0.1.0; each member holds no
    # version file, the first release raises 0.0.0 by the standard route)
    assert answer["version"] == "api-0.1.0 web-0.1.0", answer
    assert answer["tag"] == "api-v0.1.0 web-v0.1.0", answer
    # byte for byte what the application alone left, hub and members both
    after = {one: one.read_bytes() for one in sorted(hub.rglob(
        "factory.toml"))}
    assert after == before
    assert (hub / ".factory" / "factory.toml").read_bytes() == hub_text
    config = load(hub / ".factory" / "factory.toml")
    for entry in entries(config):
        name = str(entry.get("name"))
        seen = view(config, name)
        assert not list(seen.get("release", "version_files") or ()), name
        assert not (member_dir(hub, entry) / "pyproject.toml").is_file(), name


def test_the_status_reads_no_row_from_the_version_why(tmp_path):
    """(T2, co-final-product-396-C2-1): the why of the by-code version line
    rides the plan's answer on its own key, `waited` holds the
    [paths].source sentence alone, and the status's readiness answers no
    `readiness_source_waits` row from it — while a world whose source line
    does wait answers its row word for word."""
    from tests.unit._repo import set_keys
    from vsdd.state.status_readiness import checks as readiness_checks
    from vsdd.state.toolchain import toolchain_plan

    def world(name, pyproject_text, toolchain_text, extra=()):
        root = sup.make(tmp_path / name)
        (root / "pyproject.toml").write_text(pyproject_text,
                                             encoding="utf-8")
        for rel_name, text in extra:
            (root / rel_name).write_text(text, encoding="utf-8")
        _write_toolchain(root, toolchain_text)
        spp.approve_spec(root, standing=True)
        return root

    def no_row(root):
        return not [one for one in readiness_checks(root, None, None)
                    if one.get("code") == "readiness_source_waits"]

    # the dynamic version's world
    root = world("dyn", _DYNAMIC_PYPROJECT,
                 '[paths]\nmanifests = ["pyproject.toml"]\n')
    plan = toolchain_plan(root)
    assert "release.version_files is not set by code: " \
           "pyproject.toml declares a dynamic version" \
           in plan["version_files_why"], plan
    assert not [one for one in plan.get("waited", [])
                if one.startswith("release.version_files")], plan
    assert no_row(root), readiness_checks(root, None, None)

    # the two-candidates world
    root = world("two", _STATIC_PYPROJECT,
                 '[paths]\nmanifests = '
                 '["pyproject.toml", "package.json"]\n',
                 extra=[("package.json", '{"name": "t", "version": "1.2.0"}')])
    plan = toolchain_plan(root)
    assert "two manifests hold a version" in plan["version_files_why"], plan
    assert no_row(root)

    # a Cargo workspace root's world
    root = world("cargo", _STATIC_PYPROJECT,
                 '[paths]\nmanifests = ["Cargo.toml"]\n',
                 extra=[("Cargo.toml", '[workspace]\nmembers = []\n\n'
                                       '[workspace.package]\n'
                                       'version = "2.0.0"\n')])
    plan = toolchain_plan(root)
    assert plan["version_files_why"], plan
    assert no_row(root)

    # the empty line that carries a comment: the why of the placement
    root = world("comment", _STATIC_PYPROJECT,
                 '[paths]\nmanifests = ["pyproject.toml"]\n')
    path = root / ".factory" / "factory.toml"
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("version_files = []\n",
                                 "version_files = []  # none yet\n", 1),
                    encoding="utf-8")
    plan = toolchain_plan(root)
    assert "cannot be placed by code" in plan["version_files_why"], plan
    assert no_row(root)

    # a world whose source line does wait answers its row, word for word
    root = world("source", _DYNAMIC_PYPROJECT,
                 '[paths]\nmanifests = ["pyproject.toml"]\n'
                 'source = ["nosuch/**"]\n')
    set_keys(root, "paths", source=["**"])
    rows = [one for one in readiness_checks(root, None, None)
            if one.get("code") == "readiness_source_waits"]
    assert len(rows) == 1, rows
    assert rows[0]["text"].startswith(
        "the toolchain file's plan holds a line back: [paths].source "
        "waits:"), rows
    assert "release.version_files" not in rows[0]["text"], rows


def test_the_plan_waits_for_the_first_release(tmp_path):
    """(T4, ORCH-2063), the plan's seat: in a primordial world — no
    released cycle, the open cycle naming no baseline — no
    release.version_files line is planned and the why is said on the
    plan's own key; with a named baseline (the ingested shape) the line is
    planned as ever."""
    from vsdd.state.cycles import cycle_read, cycle_write
    from vsdd.state.toolchain import toolchain_plan

    root = sb.make(tmp_path)
    (root / "pyproject.toml").write_text(
        '[project]\nname = "t"\nversion = "2.0.0"\n', encoding="utf-8")
    _write_toolchain(root, '[paths]\nmanifests = ["pyproject.toml"]\n')
    spp.approve_spec(root, standing=True)
    plan = toolchain_plan(root)
    assert plan["state"] == "pending", plan
    assert not [one for one in plan["lines"] if one.get("table") == "release"]
    assert plan["version_files_why"] == (
        "release.version_files is not set by code: the first release's "
        "version is not taken from a manifest by code"), plan

    two = sb.make(tmp_path / "two")
    (two / "pyproject.toml").write_text(
        '[project]\nname = "t"\nversion = "2.0.0"\n', encoding="utf-8")
    _write_toolchain(two, '[paths]\nmanifests = ["pyproject.toml"]\n')
    spp.approve_spec(two, standing=True)
    record = cycle_read(two, rcp.CYCLE)
    record["baseline"] = "v1.2.0"
    cycle_write(two, record)
    plan = toolchain_plan(two)
    line = next(one for one in plan["lines"]
                if one.get("table") == "release")
    assert line["value"] == [{"path": "pyproject.toml",
                              "key": "project.version"}], line
    assert not plan.get("version_files_why"), plan


def test_the_release_publishes_when_the_manifests_tag_stands(tmp_path):
    """(T4, ORCH-2063), the report's world R20: a first release whose
    manifest's version's tag stands already. On the last mark the release
    was refused at the tag part with a sentence that told a person to
    remove their tag; the by-code set waits instead, and the release
    answers the base's 0.1.0 with the person's tag unmoved."""
    ns = _primordial(tmp_path)
    _git(ns.root, "tag", "v2.0.0")
    answer = _run(ns)
    assert answer["ok"] and answer["state"] == "published", answer
    assert answer["version"] == "0.1.0", answer
    assert _factory(ns.root)["release"]["version_files"] == []
    notes = rcp.release_of(ns.root).get("notes") or []
    assert any("the first release's version is not taken from a manifest "
               "by code" in one for one in notes), notes
    assert _git(ns.root, "rev-parse", "refs/tags/v2.0.0^{}") == ns.head


# --- the third pass: the key a person set, the (N5) guard, the hub ----------


def test_the_release_sets_no_note_over_a_persons_key_before_the_first_release(
        tmp_path):
    """(co-final-product-396-r2-C1-1), the world W1: a person's key stands
    before the first release. The release answers the base's version — the
    first-release rule reads the person's file — and notes no 'no version
    file is configured' line: the key check comes before the detection, the
    wait and the (N5) decision."""
    root = sb.make(tmp_path)
    (root / "pyproject.toml").write_text(
        '[project]\nname = "t"\nversion = "2.0.0"\n', encoding="utf-8")
    (root / "VERSION").write_text("1.2.0\n", encoding="utf-8")
    from tests.unit._repo import set_keys

    set_keys(root, "paths", manifests=["pyproject.toml"])
    set_keys(root, "release", version_files=[{"path": "VERSION"}])
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "the person's files")
    head = rcp._deliver_story(root)
    rcp.approve_release(root)
    ns = SimpleNamespace(root=root, cycle=rcp.CYCLE, run=rcp.open_run(root),
                         head=head)
    answer = _run(ns)
    assert answer["ok"] and answer["state"] == "published", answer
    assert answer["version"] == "1.2.0", answer
    commit = rcp.release_of(root)["commit"]
    changed = _git(root, "diff", "--name-only", head, commit)
    assert changed == "CHANGELOG.md", changed
    tagged = _git(root, "rev-parse", "refs/tags/v1.2.0^{}")
    assert tagged == commit
    shown = _git(root, "show", f"{tagged}:VERSION")
    assert shown == "1.2.0", shown
    assert _factory(root)["release"]["version_files"] == [{"path": "VERSION"}]
    notes = rcp.release_of(root).get("notes") or []
    assert not any(one.startswith("no version file is configured")
                   for one in notes), notes


def test_the_release_sets_no_note_over_a_persons_key_after_a_release(
        tmp_path):
    """(co-final-product-396-r2-C1-1), the world W2: a person's key stands
    over a released cycle. The release writes the manifest down by the
    person's key, as on the base, and notes no 'no version file is
    configured' line — neither the wait nor the left-alone note."""
    root = sup.make(tmp_path)
    (root / "pyproject.toml").write_text(
        '[project]\nname = "t"\nversion = "5.0.0"\n', encoding="utf-8")
    from tests.unit._repo import set_keys

    set_keys(root, "paths", manifests=["pyproject.toml"])
    set_keys(root, "release", version_files=[
        {"path": "pyproject.toml", "key": "project.version"}])
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "the person's files")
    head = rcp._deliver_story(root)
    rcp.approve_release(root)
    ns = SimpleNamespace(root=root, cycle=rcp.CYCLE, run=rcp.open_run(root),
                         head=head)
    answer = _run(ns)
    assert answer["ok"] and answer["state"] == "published", answer
    assert answer["version"] == "1.3.0", answer
    commit = rcp.release_of(root)["commit"]
    changed = _git(root, "diff", "--name-only", head, commit)
    assert "pyproject.toml" in changed, changed
    shown = _git(root, "show", f"{commit}:pyproject.toml")
    assert 'version = "1.3.0"' in shown, shown
    assert _factory(root)["release"]["version_files"] == [
        {"path": "pyproject.toml", "key": "project.version"}]
    notes = rcp.release_of(root).get("notes") or []
    assert not any(one.startswith("no version file is configured")
                   for one in notes), notes


def test_the_release_leaves_a_manifest_above_the_computed_version_alone(
        tmp_path):
    """(N5), ORCH-2063's part the check left open, the release's seat: a
    manifest whose version at the approved commit stands above the version
    the release computes is left alone, the why said exactly once, the key
    empty, the version and the tag the base's."""
    root = sup.make(tmp_path)
    (root / "pyproject.toml").write_text(
        '[project]\nname = "t"\nversion = "5.0.0"\n', encoding="utf-8")
    from tests.unit._repo import set_keys

    set_keys(root, "paths", manifests=["pyproject.toml"])
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "the manifest")
    head = rcp._deliver_story(root)
    rcp.approve_release(root)
    ns = SimpleNamespace(root=root, cycle=rcp.CYCLE, run=rcp.open_run(root),
                         head=head)
    answer = _run(ns)
    assert answer["ok"] and answer["state"] == "published", answer
    assert answer["version"] == "1.3.0", answer
    assert _factory(root)["release"]["version_files"] == []
    commit = rcp.release_of(root)["commit"]
    changed = _git(root, "diff", "--name-only", head, commit)
    assert "pyproject.toml" not in changed, changed
    shown = _git(root, "show", f"{commit}:pyproject.toml")
    assert 'version = "5.0.0"' in shown, shown
    note = ("no version file is configured: the manifest's version 5.0.0 "
            "is above the version the release computes (1.3.0): the file "
            "is left alone")
    notes = rcp.release_of(root).get("notes") or []
    assert notes.count(note) == 1, notes


def test_the_plan_leaves_a_manifest_above_the_newest_released_alone(
        tmp_path):
    """(N5), the plan's seat: a manifest whose version stands above the
    newest released version sets no line, the why rides the plan's own
    key, and the configuration's key stays empty."""
    from vsdd.state.toolchain import toolchain_apply, toolchain_plan

    root = sup.make(tmp_path)
    (root / "pyproject.toml").write_text(
        '[project]\nname = "t"\nversion = "5.0.0"\n', encoding="utf-8")
    _write_toolchain(root, '[paths]\nmanifests = ["pyproject.toml"]\n')
    spp.approve_spec(root, standing=True)
    plan = toolchain_plan(root)
    assert not [one for one in plan["lines"] if one.get("table") == "release"]
    assert plan["version_files_why"] == (
        "release.version_files is not set by code: the manifest's version "
        "5.0.0 is above the newest released version 1.2.0: the file is "
        "left alone"), plan
    applied = toolchain_apply(root)
    assert applied["state"] == "applied", applied
    assert _factory(root)["release"]["version_files"] == []


def test_set_version_files_answers_current_at_a_hub(tmp_path):
    """(co-final-product-396-r2-C1-2): the hub guard of the release's
    start, held directly — :func:`set_version_files` at a hub answers
    ``current`` with no why and leaves the hub's factory.toml byte for
    byte the same."""
    from tests.unit.test_cycles_support import write_state
    from tests.unit.test_hub_deliver_release import _prepared
    from tests.unit.test_hub_state_misc import _approve_spec
    from vsdd.state import toolchain as TC

    hub, _cycle, _run = _prepared(tmp_path)
    sup.released(hub, version="1.2.0")
    (hub / "pyproject.toml").write_text(
        '[project]\nname = "t"\nversion = "1.2.0"\n', encoding="utf-8")
    write_state(hub, "specs/architecture/toolchain.toml",
                '[paths]\nmanifests = ["pyproject.toml"]\n')
    _approve_spec(hub)
    applied = TC.toolchain_apply(hub)
    assert applied["state"] == "applied", applied
    before = (hub / ".factory" / "factory.toml").read_bytes()
    answer = TC.set_version_files(hub)
    assert answer == {"state": "current", "entry": None, "why": ""}, answer
    assert (hub / ".factory" / "factory.toml").read_bytes() == before


def test_a_members_part_crash_is_logged(tmp_path, monkeypatch):
    """(co-final-product-396-r2-C1-3): a member's part crash is traced into
    the job's log — the crash branch hands :func:`_traceback` the release —
    and the hub release answers ok false with the member, the part and the
    fault named. The work runs in process, the job context of the release
    built on the hub (its log the job's own file)."""
    from tests.unit.test_hub_deliver_release import _prepared
    from vsdd.gates import release as release_gate

    hub, cycle, run = _prepared(tmp_path)

    def boom(rel):
        raise RuntimeError("<marker>")

    monkeypatch.setattr(release_gate, "part_tag", boom)
    ctx = rcp.job_of(hub, run, cycle)
    answer = release_gate.work(ctx)
    assert answer["ok"] is False, answer
    member = answer["error"].partition(": part tag crashed")[0]
    assert member in ("api", "web"), answer
    assert "<marker>" in answer["error"], answer
    logs = list((hub / ".factory" / "local" / "jobs").glob("*.log"))
    assert logs, "no job log beside the run"
    assert any("<marker>" in one.read_text(encoding="utf-8")
               and "Traceback" in one.read_text(encoding="utf-8")
               for one in logs), [one.name for one in logs]


# --- the ruled third pass: the no-UTF-8 manifest, the wide except ------------


def test_the_release_takes_no_manifest_that_is_no_utf8_text(tmp_path):
    """(T1, ORCH-2165), through the real release work: a manifest the
    configuration names whose text at the approved commit is no UTF-8 text
    (one Latin-1 byte, built here as bytes and never typed as text) sets
    nothing -- the release answers the base's version and tag, its commit
    changes no manifest, the key stands empty and the note names the path
    once with the why of the refusal."""
    worlds = (
        ("pyproject", "pyproject.toml",
         b'[project]\nname = "caf\xe9"\nversion = "1.2.0"\n'),
        ("package-json", "package.json",
         b'{\n  "name": "caf\xe9",\n  "version": "1.2.0"\n}\n'),
    )
    for name, manifest, raw in worlds:
        root = sup.make(tmp_path / name)
        (root / manifest).write_bytes(raw)
        from tests.unit._repo import set_keys

        set_keys(root, "paths", manifests=[manifest])
        _git(root, "add", "-A")
        _git(root, "commit", "-qm", f"the {manifest} with a latin-1 byte")
        head = rcp._deliver_story(root)
        rcp.approve_release(root)
        ns = SimpleNamespace(root=root, cycle=rcp.CYCLE,
                             run=rcp.open_run(root), head=head)
        answer = _run(ns)
        assert answer["ok"] and answer["state"] == "published", (name, answer)
        assert answer["version"] == "1.3.0", (name, answer)
        assert _factory(root)["release"]["version_files"] == [], answer
        commit = rcp.release_of(root)["commit"]
        assert _git(root, "rev-parse", "refs/tags/v1.3.0^{}") == commit
        changed = _git(root, "diff", "--name-only", head, commit)
        assert manifest not in changed, (name, changed)
        notes = rcp.release_of(root).get("notes") or []
        expected = (f"no version file is configured: {manifest}: "
                    "is no UTF-8 text at the approved commit")
        assert expected in notes, (name, notes)


def test_a_detection_fault_is_logged_and_no_gate(tmp_path, monkeypatch):
    """(T2, ORCH-2166), through the real release work: a fault of the
    detection at the release's start is written to the job's log and the
    release goes on untouched -- the base's version and tag, the key
    empty."""
    ns = _greenfield_release(tmp_path, _STATIC_PYPROJECT)
    import vsdd.state.detection as detection

    def boom(root, manifests, **kw):
        raise RuntimeError("the detection's fault")

    monkeypatch.setattr(detection, "version_files", boom)
    answer = _run(ns)
    assert answer["ok"] and answer["state"] == "published", answer
    assert answer["version"] == "1.3.0", answer
    assert _factory(ns.root)["release"]["version_files"] == []
    commit = rcp.release_of(ns.root)["commit"]
    assert _git(ns.root, "rev-parse", "refs/tags/v1.3.0^{}") == commit
    log = (ns.root / ".factory" / "local" / "jobs" / "release-test.log") \
        .read_text(encoding="utf-8")
    assert "the detection's fault" in log, log
    assert "Traceback" in log, log


def test_a_first_release_wait_fault_sets_nothing(tmp_path, monkeypatch):
    """(co-final-product-396-r3-C1-1), through the real release work: a
    fault raised in the first-release wait as the by-code step calls it is
    written to the job's log and the release goes on untouched with the
    key empty -- the step's broad except returns the release, so the run
    never falls through to ::set_version_files, which checks neither the
    wait nor the reads above it (the primordial world: no released cycle,
    the wait is the branch the fault fires in; the stand-in raises only
    for the by-code caller, the release's other calls of the wait go
    through)."""
    ns = _primordial(tmp_path)
    import sys

    import vsdd.gates.release as release_gate

    real = release_gate.first_release_waits

    def wait_faults_in_the_by_code_step(root, record=None, **kw):
        caller = sys._getframe(1).f_code.co_name
        if caller == "_version_files_by_code":
            raise RuntimeError("the first release wait's fault")
        return real(root, record, **kw)

    monkeypatch.setattr(release_gate, "first_release_waits",
                        wait_faults_in_the_by_code_step)
    answer = _run(ns)
    assert answer["ok"] and answer["state"] == "published", answer
    assert answer["version"] == "0.1.0", answer
    assert _factory(ns.root)["release"]["version_files"] == []
    log = (ns.root / ".factory" / "local" / "jobs" / "release-test.log") \
        .read_text(encoding="utf-8")
    assert "the first release wait's fault" in log, log
    assert "Traceback" in log, log

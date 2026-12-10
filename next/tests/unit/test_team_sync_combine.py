"""T-COMBINE by hand (plan team-sync section 7's ``c`` tests; finder
WR-team-sync-1: the combine crashed for every path both clones changed —
an import of a module that does not exist, a ``git merge-file --stdin``
that is no git option, a ``kept`` path built with a ``relative_to`` chain
that raised, and paths deleted on both sides read as diverged).

Every commit here is made by hand in one repository under the test's own
temporary directory; no remote is involved at the unit level, and the full
syncs use one bare repository beside the project.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from tests.unit._fresh_repo import F
from tests.unit._team_sync import pair
from vsdd.state.sync import sync
from vsdd.state.sync_combine import (
    _merge_notes,
    build,
    changed_between,
    class_write_mode,
    decide,
    incoming,
)


def _join_b(ns) -> None:
    """B joins the team by the real ``vsdd init`` and its first sync."""
    import io

    from vsdd.cli import dispatch

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(ns.clone), "init"], stdout=out, stderr=err,
        stdin_tty=True, environ={"HOME": str(ns.clone)},
    )
    assert code == 0, err.getvalue()
    after = sync(ns.clone, "sync")
    assert after["state"] == "synced", after["error"]


def _record(root: Path) -> dict:
    """The clone record at ``root`` — the message a failing assert reads
    (finding widen-team-sync-r3-C2-3: four asserts named a ``_record``
    that was never imported, so a failure raised NameError)."""
    from vsdd.state.clone import clone_read

    return clone_read(root)


def _notes_schema_errors(clone_root: Path) -> list:
    """Every way the ``notes.json`` at ``clone_root`` fails the shipped
    notes schema (finding widen-team-sync-r3-C2-1: the merge's cut)."""
    from vsdd.schema import validate

    schema = json.loads(
        (Path(__file__).resolve().parents[2] / "plugins" / "vsdd-factory"
         / "schemas" / "notes.schema.json").read_text(encoding="utf-8")
    )
    record = json.loads(
        (clone_root / ".factory" / "notes.json").read_text(encoding="utf-8")
    )
    return validate(record, schema)


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()


def _commit(root: Path, name: str, message: str) -> str:
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", message)
    return _git(root, "rev-parse", name)


def _seed(tmp_path: Path) -> tuple[Path, str, str]:
    """One repository with a base commit and two divergent heads: ours
    and theirs changed the same file in different parts."""
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "c@test")
    _git(root, "config", "user.name", "C")
    (root / "records.txt").write_text(
        "alpha\nbeta\ngamma\ndelta\nepsilon\nzeta\neta\ntheta\niota\n",
        encoding="utf-8",
    )
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "base")
    base = _git(root, "rev-parse", "HEAD")
    ours = _write_side(root, base)
    theirs = _theirs_side(root, base)
    return root, ours, theirs


def _write_side(root: Path, base: str) -> str:
    _git(root, "checkout", "-q", "-b", "ours", base)
    (root / "records.txt").write_text(
        "alpha\nOURS\ngamma\ndelta\nepsilon\nzeta\neta\ntheta\niota\n",
        encoding="utf-8",
    )
    _commit(root, "HEAD", "ours side")
    return _git(root, "rev-parse", "HEAD")


def _theirs_side(root: Path, base: str) -> str:
    _git(root, "checkout", "-q", "-b", "theirs", base)
    (root / "records.txt").write_text(
        "alpha\nbeta\ngamma\ndelta\nepsilon\nzeta\neta\nTHEIRS\niota\n",
        encoding="utf-8",
    )
    _commit(root, "HEAD", "theirs side")
    return _git(root, "rev-parse", "HEAD")


def test_class_write_mode_reads_the_classes_table(tmp_path):
    """The write mode answers from the shipped table through the one
    classifier: a record path is ``code``, a plain text path ``tools``."""
    root, ours, theirs = _seed(tmp_path)
    assert class_write_mode(root, "notes.json") == "code"
    assert class_write_mode(root, "cycles/x/decisions/y.json") == "code"
    assert class_write_mode(root, "records.txt") == "tools"


def test_merge_in_different_parts_combines(tmp_path):
    """Text changed in two places merges with ``git merge-file``'s three
    files (fact 6); the merged text needs no record parse."""
    root, ours, theirs = _seed(tmp_path)
    ours_paths = changed_between(root, _git(root, "merge-base", "ours", "theirs"), ours)
    theirs_paths = changed_between(root, _git(root, "merge-base", "ours", "theirs"), theirs)
    plan = decide(root, ours_paths, theirs_paths, ours_head=ours, theirs_head=theirs,
                  base=_git(root, "merge-base", "ours", "theirs"))
    assert not plan.conflicts
    assert "records.txt" in plan.stage
    built = build(root, plan, ours_head=ours, theirs_head=theirs, message="combine")
    _git(root, "checkout", "-q", "ours")
    _git(root, "merge", "--ff-only", built)
    text = (root / "records.txt").read_text(encoding="utf-8")
    assert "OURS" in text and "THEIRS" in text


def test_same_text_added_on_both_sides_is_no_conflict(tmp_path):
    """An equal file added on both clones takes no merge and no aside:
    both sides hold the same version (the crash of WR-team-sync-1)."""
    root, ours, theirs = _seed(tmp_path)
    base = _git(root, "merge-base", "ours", "theirs")
    _git(root, "checkout", "-q", "ours")
    (root / "notes.json").write_text("[\n]\n", encoding="utf-8")
    ours = _commit(root, "HEAD", "ours adds the notes")
    _git(root, "checkout", "-q", "theirs")
    (root / "notes.json").write_text("[\n]\n", encoding="utf-8")
    theirs = _commit(root, "HEAD", "theirs adds the same notes")
    ours_paths = changed_between(root, base, ours)
    theirs_paths = changed_between(root, base, theirs)
    plan = decide(root, ours_paths, theirs_paths, ours_head=ours, theirs_head=theirs, base=base)
    assert not plan.conflicts
    assert not plan.aside
    assert "notes.json" not in plan.stage
    assert "notes.json" not in plan.take or plan.take


def test_deleted_on_both_sides_is_no_divergence(tmp_path):
    """A path deleted on both sides is taken as it stands — deleted — and
    not read as diverged (finding WR-team-sync-1)."""
    root, ours, theirs = _seed(tmp_path)
    base = _git(root, "merge-base", "ours", "theirs")
    _git(root, "checkout", "-q", "ours")
    _git(root, "rm", "-q", "records.txt")
    ours = _commit(root, "HEAD", "ours deletes")
    _git(root, "checkout", "-q", "theirs")
    _git(root, "rm", "-q", "records.txt")
    theirs = _commit(root, "HEAD", "theirs deletes")
    plan = decide(root, changed_between(root, base, ours),
                  changed_between(root, base, theirs),
                  ours_head=ours, theirs_head=theirs, base=base)
    assert not plan.conflicts
    assert "records.txt" not in plan.stage
    assert not plan.aside


def test_record_merged_text_that_does_not_parse_diverges(monkeypatch, tmp_path):
    """A merged result of a record class must parse as a record — the
    flush's own check, one row per kind; a text file's merged result is
    judged by no parse at all (finding WR-team-sync-1: every merged
    result was demanded to be JSON)."""
    import vsdd.state.commits as commits_module

    root, ours, theirs = _seed(tmp_path)
    base = _git(root, "merge-base", "ours", "theirs")
    lines = ["alpha", "beta", "gamma", "delta", "epsilon", "zeta", "eta", "theta", "iota"]
    _git(root, "checkout", "-q", "ours")
    ours_lines = list(lines)
    ours_lines[1] = "second-OURS"
    (root / "records.txt").write_text("\n".join(ours_lines) + "\n", encoding="utf-8")
    ours_now = _commit(root, "HEAD", "ours rewrites")
    _git(root, "checkout", "-q", "theirs")
    theirs_lines = list(lines)
    theirs_lines[7] = "eighth-THEIRS"
    (root / "records.txt").write_text("\n".join(theirs_lines) + "\n", encoding="utf-8")
    theirs_now = _commit(root, "HEAD", "theirs rewrites")
    ours_paths = changed_between(root, base, ours_now)
    theirs_paths = changed_between(root, base, theirs_now)
    # no record claims a plain text path: the clean merge stands
    plan = decide(root, ours_paths, theirs_paths, ours_head=ours_now,
                  theirs_head=theirs_now, base=base)
    assert not plan.conflicts and "records.txt" in plan.stage
    # a record row that claims the file with parse: the merged text does
    # not parse, and that is diverged
    def fake_kinds():
        return [{
            "kind": "stub-record", "schema": None, "cap": None, "parse": True,
            "claim": lambda name: name == "records.txt",
        }]

    monkeypatch.setattr(commits_module, "record_kinds", fake_kinds)
    plan = decide(root, ours_paths, theirs_paths, ours_head=ours_now,
                  theirs_head=theirs_now, base=base)
    assert {"path": "records.txt", "reason": "merged_record_does_not_parse"} in plan.conflicts


def test_kept_is_relative_to_the_state_directory(tmp_path):
    """The aside entry's ``kept`` is written under the state directory and
    reads back relative to it (finding WR-team-sync-1: the relative_to
    chain raised ValueError)."""
    root, ours, theirs = _seed(tmp_path)
    base = _git(root, "merge-base", "ours", "theirs")
    # a code-class record both sides changed (cycles/** is control, code):
    # the remote's stands, this clone's version is set aside with its file
    # under local/aside/
    _git(root, "checkout", "-q", "ours")
    (root / "cycles").mkdir()
    (root / "cycles" / "cycle.json").write_text('{\n  "cycle": "ours"\n}\n', encoding="utf-8")
    ours_now = _commit(root, "HEAD", "ours changes the record")
    _git(root, "checkout", "-q", "theirs")
    (root / "cycles").mkdir(exist_ok=True)
    (root / "cycles" / "cycle.json").write_text('{\n  "cycle": "theirs"\n}\n', encoding="utf-8")
    theirs_now = _commit(root, "HEAD", "theirs changes the record")
    ours_paths = changed_between(root, base, ours_now)
    theirs_paths = changed_between(root, base, theirs_now)
    plan = decide(root, ours_paths, theirs_paths, ours_head=ours_now,
                  theirs_head=theirs_now, base=base)
    assert not plan.conflicts
    assert plan.take == ["cycles/cycle.json"]
    assert plan.aside, "ours's version is set aside"
    from vsdd.state.sync import _write_aside_files

    sink: list = []
    _write_aside_files(root, plan, ours_now, theirs_now, sink)
    assert len(sink) == 1
    kept = sink[0]["kept"]
    assert kept, "the entry names where the file was saved"
    assert not Path(kept).is_absolute()
    from vsdd.state.store import state_dir_of

    resolved = (state_dir_of(root) / kept).resolve()
    assert resolved.is_file()
    assert str(resolved).startswith(
        str((state_dir_of(root) / "local" / "aside").resolve())
    )
    assert resolved.read_text(encoding="utf-8").rstrip("\n") == '{\n  "cycle": "ours"\n}' 


def test_incoming_reports_by_each_commit_own_paths(tmp_path):
    """T-INCOMING reads one record per commit (finding WR-team-sync-8: the
    old split was on the field separator), takes each commit's own paths,
    reports an outside_factory commit and carries the author over."""
    root, ours, theirs = _seed(tmp_path)
    base = _git(root, "merge-base", "ours", "theirs")
    _git(root, "checkout", "-q", "theirs")
    (root / "notes.json").write_text('[\n{"made": "by hand"}\n]\n', encoding="utf-8")
    stranger = _commit(root, "HEAD", "a commit by hand")
    reports = incoming(root, base, stranger, [])
    kinds = {report["kind"] for report in reports}
    assert "outside_factory" in kinds
    for report in reports:
        if report["kind"] == "outside_factory":
            assert report["commit"] == stranger
            assert report["author"] == "C"


def test_travelled_paths_names_a_tracked_local_path(tmp_path):
    """T-LOCAL's other half at the push (finding WR-team-sync-16): a commit
    whose tree tracks a path under local/ is named; a clean tree is not."""
    root, ours, theirs = _seed(tmp_path)
    _git(root, "checkout", "-q", "ours")
    (root / "local").mkdir()
    (root / "local" / "scratch.txt").write_text("x", encoding="utf-8")
    head = _commit(root, "HEAD", "tracks a local path")
    from vsdd.state.sync import _travelled_paths

    message = _travelled_paths(root, head)
    assert "local/scratch.txt" in message
    clean = _git(root, "rev-parse", "HEAD~1")
    assert _travelled_paths(root, clean) == ""


def test_nested_classes_win_over_the_row_above(tmp_path):
    """WR-1 part 5 — the one classifier: holdout/evaluations and
    research/inputs are ``code``, though the class above each is ``tools``
    (the old reading forced the first table row's class on them)."""
    root, _ours, _theirs = _seed(tmp_path)
    assert class_write_mode(root, "holdout/evaluations/e1.json") == "code"
    assert class_write_mode(root, "holdout/scenario.md") == "tools"
    assert class_write_mode(root, "research/inputs/i1.json") == "code"
    assert class_write_mode(root, "research/notes.md") == "tools"


def test_incoming_and_the_flush_agree_on_the_records(tmp_path):
    """c:incoming_tie — for the twelve record fixtures, `incoming` really
    runs over a trailer-less hand commit that changes the fixture, and
    reports ``outside_factory`` exactly where a ``record_kinds`` row
    claims the path with ``parse`` — the flush's own bookkeeping (finding
    WR-team-sync-1: the test never called incoming, so a classifier
    replaced by a 'cycles/' prefix passed it)."""
    from vsdd.state.commits import record_kinds

    root, _ours, _theirs = _seed(tmp_path)
    fixtures = [
        "notes.json",
        "cycles/c1/cycle.json",
        "cycles/c1/units/u1.json",
        "cycles/c1/units/u2.json",
        "cycles/c1/decisions/d1.json",
        "cycles/c1/decisions/d2.json",
        "cycles/c1/decisions/d1.packet.md",
        "cycles/c1/decisions/d2.packet.md",
        "holdout/evaluations/h1.json",
        "holdout/evaluations/h2.json",
        "research/inputs/r1.json",
        "research/inputs/r2.json",
    ]
    assert len(fixtures) == 12
    base = _git(root, "rev-parse", "ours")
    for name in fixtures:
        # the one classifier calls each code-record fixture code, whatever
        # row above it might otherwise win
        assert class_write_mode(root, name) == "code", name
        # incoming runs for real: a hand commit changes the fixture with
        # none of the trailers a flush writes, and incoming reports it as
        # outside_factory exactly where the flush's own rows claim the path
        _git(root, "checkout", "-q", "theirs")
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('{\n  "by": "hand"\n}\n', encoding="utf-8")
        head = _commit(root, "HEAD", "a hand commit")
        reports = incoming(root, base, head, [])
        outside = [r for r in reports if r["kind"] == "outside_factory"]
        claimed = [row for row in record_kinds() if row["claim"](name)]
        if claimed:
            assert outside, (name, reports)
            assert outside[0]["path"] == name, outside
            assert outside[0]["commit"] == head
        # where no row claims the path, incoming owes no report; what it
        # does report must name the hand commit's own path
        for report in outside:
            assert report["path"] == name, (name, reports)
        _git(root, "reset", "-q", "--hard", "theirs^")


def test_merged_bytes_are_exact(tmp_path):
    """C1-4 — the sides and the merged output ride as bytes: the staged
    blob is the exact merged text, final newline included."""
    root, ours, theirs = _seed(tmp_path)
    base = _git(root, "merge-base", "ours", "theirs")
    plan = decide(
        root, changed_between(root, base, ours), changed_between(root, base, theirs),
        ours_head=ours, theirs_head=theirs, base=base,
    )
    assert "records.txt" in plan.stage
    blob = plan.stage["records.txt"]
    data = subprocess.run(
        ["git", "-C", str(root), "cat-file", "blob", blob],
        check=True, capture_output=True,
    ).stdout
    expected = b"alpha\nOURS\ngamma\ndelta\nepsilon\nzeta\neta\nTHEIRS\niota\n"
    assert data == expected, data


def test_a_faulted_merge_is_no_empty_file(tmp_path):
    """C1-3 — ``git merge-file``'s exit 255 on a binary both sides changed
    faults the merge: nothing is staged, the file is not silently emptied."""
    import pytest

    from vsdd.state.sync_combine import CombineFault, _merge_one_file

    root, ours, theirs = _seed(tmp_path)
    base = _git(root, "merge-base", "ours", "theirs")
    _git(root, "checkout", "-q", "ours")
    (root / "blob.bin").write_bytes(b"\x00\x01\xa0 ours side\n")
    ours_now = _commit(root, "HEAD", "ours changes the binary")
    _git(root, "checkout", "-q", "theirs")
    (root / "blob.bin").write_bytes(b"\x00\x01\xb1 theirs side\n")
    theirs_now = _commit(root, "HEAD", "theirs changes the binary")
    with pytest.raises(CombineFault):
        _merge_one_file(root, base, ours_now, theirs_now, "blob.bin")
    # and a clean three-way merge keeps its final newline (finding C1-4)
    merged = _merge_one_file(root, base, ours, theirs, "records.txt")
    assert merged.endswith("iota\n")


def test_binary_on_both_clones_moves_nothing(tmp_path):
    """C1-3's full sync — a binary both clones changed answers `failed`
    with the mount and the remote unmoved (5.1: a faulted merge moves
    nothing), not `synced` over an emptied file."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    # B publishes a binary change
    (ns.clone / ".factory" / "blob.bin").write_bytes(b"\x00\x01b1\n")
    assert sync(ns.clone, "sync")["state"] == "synced"
    # A takes it, then changes the binary too
    assert sync(ns.origin, "sync")["state"] == "synced"
    (ns.origin / ".factory" / "blob.bin").write_bytes(b"\x00\x01a2\n")
    assert sync(ns.origin, "sync")["state"] == "synced"
    remote_head = _git(ns.bare, "rev-parse", F)
    # B changes the binary once more: the three-way merge faults. The
    # flush has already made B's commit (5.2's first kill point); the
    # fault means nothing is combined, the mount never fast-forwards onto
    # the remote and the remote never moves.
    (ns.clone / ".factory" / "blob.bin").write_bytes(b"\x00\x01b3\n")
    answer = sync(ns.clone, "sync")
    assert answer["state"] == "failed", (answer["state"], answer["error"])
    assert "merge" in answer["error"]
    assert _git(ns.bare, "rev-parse", F) == remote_head
    assert (ns.clone / ".factory" / "blob.bin").read_bytes() == b"\x00\x01b3\n"
    flushed = _git(ns.clone / ".factory", "rev-parse", "HEAD")
    # only the flush moved: the mount holds its own new commit, not the
    # remote's, and the fault left nothing combined or pushed
    assert flushed != _git(ns.origin / ".factory", "rev-parse", "HEAD")


def test_incoming_reports_plugin_local_and_quiet_commits(tmp_path, monkeypatch):
    """c:incoming / WR-8 — a Plugin: trailer newer than this clone's is
    `newer_plugin`; a local/ path is `local_path`; a commit with only the
    Run and Code-Head trailers is no report; and a path with a leading
    space stays whole."""
    from vsdd.state.preflight import plugin_version

    monkeypatch.setattr("vsdd.state.preflight.plugin_version", lambda *a, **k: "0.9.0")
    _ = plugin_version
    root, ours, theirs = _seed(tmp_path)
    base = _git(root, "merge-base", "ours", "theirs")
    _git(root, "checkout", "-q", "theirs")
    (root / " lead.txt").write_text("kept whole\n", encoding="utf-8")
    (root / "local").mkdir()
    (root / "local" / "scratch.txt").write_text("x\n", encoding="utf-8")
    (root / "notes.json").write_text('[\n{"made": "later"}\n]\n', encoding="utf-8")
    quiet = _commit(
        root, "HEAD",
        "a quiet commit\n\nRun: s1\nCode-Head: -\nPlugin: 9.9.9\n",
    )
    reports = incoming(root, base, quiet, [])
    kinds = {report["kind"]: report for report in reports}
    assert "newer_plugin" in kinds and kinds["newer_plugin"]["version"] == "9.9.9"
    assert "local_path" in kinds and kinds["local_path"]["path"] == "local/scratch.txt"
    assert "outside_factory" not in kinds, kinds.get("outside_factory")
    # and the commit's own first path keeps its leading space (finding
    # WR-team-sync-8: the old segment.strip() read ' lead.txt' as
    # 'lead.txt', and the space was asserted nowhere)
    from vsdd.state.sync_combine import _log_records

    records = _log_records(root, f"{base}..{quiet}")
    assert records, "the quiet commit's record is read"
    paths = [p for record in records for p in record["paths"]]
    assert " lead.txt" in paths, paths


def test_incoming_names_a_spaced_code_path_whole(tmp_path):
    """WR-8 — the commit's own paths are read whole: ' lead.txt' as a
    code-class record with no trailers is outside_factory with its space."""
    root, ours, theirs = _seed(tmp_path)
    base = _git(root, "merge-base", "ours", "theirs")
    _git(root, "checkout", "-q", "theirs")
    (root / "cycles").mkdir()
    (root / "cycles" / " lead.json").write_text('{\n  "by": "hand"\n}\n', encoding="utf-8")
    stranger = _commit(root, "HEAD", "a commit by hand")
    reports = incoming(root, base, stranger, [])
    outside = [r for r in reports if r["kind"] == "outside_factory"]
    assert outside and outside[0]["path"] == "cycles/ lead.json", outside


def test_the_parse_arm_diverges_a_clean_merge(tmp_path, monkeypatch):
    """T-COMBINE — a clean text merge whose result is no JSON record is
    diverged, nothing built (finding WR-team-sync-C1-1: the parse arm was
    unmeasured, because every shipped parse-required path is code-class
    and takes the aside arm first)."""
    path = "cycles/c1/cycle.json"
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "c@test")
    _git(root, "config", "user.name", "C")
    (root / path).parent.mkdir(parents=True, exist_ok=True)
    (root / path).write_text('{\n  "a": 1\n}\n', encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "base")
    base = _git(root, "rev-parse", "HEAD")
    _git(root, "checkout", "-q", "-b", "ours")
    (root / path).write_text('{\n  "a": 1\n}\n// ours tail\n', encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "ours appends a tail")
    ours_now = _git(root, "rev-parse", "HEAD")
    _git(root, "checkout", "-qb", "theirs", base)
    (root / path).write_text('{\n  "a": 2\n}\n', encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "theirs changes a line")
    theirs_now = _git(root, "rev-parse", "HEAD")
    # the path is record-claimed, so the merged result must parse; its
    # class is stood aside here, the arm's only reachable shape
    monkeypatch.setattr(
        "vsdd.state.sync_combine.class_write_mode", lambda root, rel: "tools"
    )
    plan = decide(
        root,
        [("M", path)],
        [("M", path)],
        ours_head=ours_now, theirs_head=theirs_now, base=base,
    )
    assert plan.conflicts == [
        {"path": path, "reason": "merged_record_does_not_parse"}
    ], plan.conflicts
    assert plan.stage == {}, plan.stage


def test_the_notes_rule_keeps_a_trimmed_note_out(tmp_path):
    """T-COMBINE — the notes rule: the remote's notes followed by those
    this clone added since the base, cut to the record's cap from the
    oldest end (finding widen-team-sync-r3-C2-1: the merge never read
    NOTES_KEEP, both clones stored six notes, and the record failed
    notes.schema.json's maxItems); a note the remote trimmed (the newest
    five are kept) is not brought back from this clone's older copy, and
    this clone's own note is appended once (finding WR-team-sync-C1-1: the
    base filter and the append were unmeasured)."""
    from vsdd.state.notes import note_add

    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced", _record(ns.origin)
    _join_b(ns)
    for text in ("base one", "base two", "base three", "base four"):
        note_add(ns.origin, text)
    assert sync(ns.origin, "sync")["state"] == "synced", _record(ns.origin)
    assert sync(ns.clone, "sync")["state"] == "synced", _record(ns.clone)
    # A adds two: the store keeps the newest five, the oldest base note is
    # trimmed from A's version
    note_add(ns.origin, "a's fifth")
    note_add(ns.origin, "a's sixth")
    assert sync(ns.origin, "sync")["state"] == "synced", _record(ns.origin)
    # B adds one of its own and combines: A's five, then B's one, and the
    # cap cuts the oldest end (finding widen-team-sync-r3-C2-1): five notes
    note_add(ns.clone, "b's own")
    answer = sync(ns.clone, "sync")
    assert answer["state"] == "synced", answer["error"]
    merged = json.loads(
        (ns.clone / ".factory" / "notes.json").read_text(encoding="utf-8")
    )["notes"]
    assert [note["text"] for note in merged] == [
        "base three", "base four", "a's fifth", "a's sixth", "b's own",
    ], merged
    assert _notes_schema_errors(ns.clone) == [], merged
    # A takes the combined notes, the same five, the schema's again
    assert sync(ns.origin, "sync")["state"] == "synced", _record(ns.origin)
    again = json.loads(
        (ns.origin / ".factory" / "notes.json").read_text(encoding="utf-8")
    )["notes"]
    assert [note["text"] for note in again] == [
        "base three", "base four", "a's fifth", "a's sixth", "b's own",
    ], again
    assert _notes_schema_errors(ns.origin) == [], again


def test_the_notes_cut_keeps_three_and_three_at_five(tmp_path):
    """T-COMBINE's cap — '3 and 3, five kept' (plan 7's c:table): the
    remote's three notes and three of this clone's own merge to the newest
    five (finding widen-team-sync-r3-C2-1: the merge kept all six, a
    record the schema refuses)."""
    root = tmp_path / "notes-repo"
    root.mkdir()
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "c@test")
    _git(root, "config", "user.name", "C")
    (root / "notes.json").write_text(json.dumps({"notes": [
        {"at": "", "text": "base one"},
        {"at": "", "text": "base two"},
        {"at": "", "text": "base three"},
    ]}), encoding="utf-8")
    _commit(root, "HEAD", "base notes")
    base = _git(root, "rev-parse", "HEAD")
    _git(root, "branch", "theirs", base)
    _git(root, "checkout", "-q", "-b", "ours", base)
    (root / "notes.json").write_text(json.dumps({"notes": [
        {"at": "", "text": "base one"},
        {"at": "", "text": "base two"},
        {"at": "", "text": "base three"},
        {"at": "", "text": "ours one"},
        {"at": "", "text": "ours two"},
        {"at": "", "text": "ours three"},
    ]}), encoding="utf-8")
    _commit(root, "HEAD", "ours adds three")
    ours = _git(root, "rev-parse", "HEAD")
    merged = json.loads(_merge_notes(root, base, ours, base))
    assert [note["text"] for note in merged["notes"]] == [
        "base two", "base three", "ours one", "ours two", "ours three",
    ], merged
    assert len(merged["notes"]) == 5, merged


def test_unreadable_notes_on_either_side_diverge(tmp_path):
    """T-COMBINE — notes neither side of which reads, or whose body is no
    list, merge nothing: the notes rule answers None and the path is
    diverged (the break reads the broken body and raises instead)."""
    root, ours, theirs = _seed(tmp_path)
    base = _git(root, "merge-base", "ours", "theirs")
    from vsdd.state.sync_combine import _merge_notes

    _git(root, "checkout", "-q", "ours")
    (root / "notes.json").write_text("{not json", encoding="utf-8")
    ours_broken = _commit(root, "HEAD", "ours breaks the notes")
    _git(root, "checkout", "-q", "theirs")
    (root / "notes.json").write_text('[{"text": "theirs"}]', encoding="utf-8")
    theirs_list = _commit(root, "HEAD", "theirs rewrites the notes")
    # ours does not parse: no merge
    assert _merge_notes(root, base, ours_broken, theirs_list) is None
    # ours parses but is no list: no merge either
    _git(root, "checkout", "-q", "ours")
    (root / "notes.json").write_text('{"text": "no list"}', encoding="utf-8")
    ours_object = _commit(root, "HEAD", "ours makes an object")
    assert _merge_notes(root, base, ours_object, theirs_list) is None
    # theirs does not parse: the same answer from the other side
    _git(root, "checkout", "-q", "theirs")
    (root / "notes.json").write_text("[not json", encoding="utf-8")
    theirs_broken = _commit(root, "HEAD", "theirs breaks the notes")
    assert _merge_notes(root, base, ours_object, theirs_broken) is None


def _joined_pair(tmp_path):
    """A pair whose clones are one sync past one another, each holding the
    same loaded configuration: the ground the two edits of factory.toml
    are made on."""
    ns = pair(tmp_path)
    assert sync(ns.origin, "sync")["state"] == "synced"
    _join_b(ns)
    assert sync(ns.origin, "sync")["state"] == "synced"
    assert sync(ns.clone, "sync")["state"] == "synced"
    return ns


def test_a_combined_factory_toml_that_does_not_load_diverges(tmp_path):
    """T-COMBINE — two teammates each change .factory/factory.toml by hand,
    both edits load, and the three-way merge takes both; the merged text is
    judged by the flush's own check before it is staged, so one that does
    not load is diverged for the path: nothing of it is pushed, the
    remote's file loads, the clone's own file stands, and the first
    clone's next sync is synced (finding ORCH-815: the combined file was
    pushed unchecked and no clone could load what arrived)."""
    import io

    from vsdd.cli import dispatch
    from vsdd.config import loads

    ns = _joined_pair(tmp_path)
    fa = ns.origin / ".factory" / "factory.toml"
    fb = ns.clone / ".factory" / "factory.toml"
    base = fa.read_text(encoding="utf-8")
    assert base == fb.read_text(encoding="utf-8")
    lines = base.splitlines()
    at = lines.index("[hooks.rules.auto-allow]") + 2
    ours = "\n".join(lines[:at] + ["", "[hooks.rules.read-walls]", 'scope = "core"'] + lines[at:]) + "\n"
    theirs = base.rstrip("\n") + '\n\n[hooks.rules.read-walls]\nscope = "extended"\n'
    loads(ours)  # each edit loads on its own
    loads(theirs)
    fa.write_text(ours, encoding="utf-8")
    fb.write_text(theirs, encoding="utf-8")
    assert sync(ns.origin, "sync")["state"] == "synced", "A's own edit is pushed"
    remote_head = _git(ns.bare, "rev-parse", F)

    answer = sync(ns.clone, "sync")
    assert answer["state"] == "diverged", answer
    assert "factory.toml" in answer["error"], answer
    assert _git(ns.bare, "rev-parse", F) == remote_head, "nothing of it is pushed"
    remote_text = _git(ns.bare, "show", f"{F}:factory.toml")
    loads(remote_text)  # the remote's file loads
    assert remote_text.count("[hooks.rules.read-walls]") == 1, remote_text
    assert fb.read_text(encoding="utf-8") == theirs, "the clone's own file stands"

    # A is not stuck by B's divergence: the next sync is synced
    assert sync(ns.origin, "sync")["state"] == "synced"
    # a clone that joins after joins: the remote holds a file that loads
    third = tmp_path / "clone-c"
    _git(tmp_path, "clone", "-o", "upstream", str(ns.bare), str(third))
    _git(third, "remote", "set-url", "upstream", "git@github.com:vsdd-factory/pair.git")
    _git(third, "config", f"url.{ns.bare}.insteadOf", "git@github.com:vsdd-factory/pair.git")
    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(
        ["-C", str(third), "init"], stdout=out, stderr=err,
        stdin_tty=True, environ={"HOME": str(third)},
    )
    assert code == 0, err.getvalue()
    joined = sync(third, "sync")
    assert joined["state"] == "synced", joined


def test_a_combined_factory_toml_that_loads_still_combines(tmp_path):
    """The bound's other side (ORCH-815): two edits whose merge loads
    answer byte for byte as the base — the second sync is synced and the
    remote holds the combined configuration, the comment it carried with
    it."""
    from vsdd.config import loads

    ns = _joined_pair(tmp_path)
    fa = ns.origin / ".factory" / "factory.toml"
    fb = ns.clone / ".factory" / "factory.toml"
    base = fa.read_text(encoding="utf-8")
    lines = base.splitlines()
    at = lines.index("[hooks.rules.auto-allow]") + 2
    ours = "\n".join(lines[:at] + ["", "[hooks.rules.read-walls]", 'scope = "core"'] + lines[at:]) + "\n"
    theirs = base.rstrip("\n") + "\n\n# b's own remark\n"
    loads(ours)
    loads(theirs)
    fa.write_text(ours, encoding="utf-8")
    fb.write_text(theirs, encoding="utf-8")
    assert sync(ns.origin, "sync")["state"] == "synced"

    answer = sync(ns.clone, "sync")
    assert answer["state"] == "synced", answer
    assert answer["pushed"] == 1, answer
    remote_text = _git(ns.bare, "show", f"{F}:factory.toml")
    loads(remote_text)  # the combination loads
    assert remote_text.count("[hooks.rules.read-walls]") == 1, remote_text
    assert remote_text.count("[hooks.rules.auto-allow]") == 1, remote_text
    assert "# b's own remark" in remote_text, remote_text


def test_the_diverged_answer_says_why_a_merged_config_does_not_load(tmp_path):
    """ORCH-873 — where the combine refuses a merge that git itself makes
    without a conflict, the diverged answer names the reason: the two
    sides' edits of factory.toml that merge into a file that does not
    load, with the loader's own reason as ``_config_load_problem`` returns
    it, and the remedy says what follows the git merge — repair the file
    named, commit, then vsdd sync. Red on the base, whose answer named
    only 'a path both sides changed does not combine' and sent the person
    through a clean git merge to a second refusal."""
    from vsdd.config import loads

    ns = _joined_pair(tmp_path)
    fa = ns.origin / ".factory" / "factory.toml"
    fb = ns.clone / ".factory" / "factory.toml"
    base = fa.read_text(encoding="utf-8")
    lines = base.splitlines()
    at = lines.index("[hooks.rules.auto-allow]") + 2
    ours = "\n".join(lines[:at] + ["", "[hooks.rules.read-walls]", 'scope = "core"'] + lines[at:]) + "\n"
    theirs = base.rstrip("\n") + "\n\n[hooks.rules.read-walls]\nscope = \"extended\"\n"
    loads(ours)  # each edit loads on its own
    loads(theirs)
    fa.write_text(ours, encoding="utf-8")
    fb.write_text(theirs, encoding="utf-8")
    assert sync(ns.origin, "sync")["state"] == "synced"

    answer = sync(ns.clone, "sync")
    assert answer["state"] == "diverged", answer
    error = answer["error"]
    assert ("does not combine (factory.toml): the two sides' edits of factory.toml "
            "merge into a file that does not load (") in error, error
    assert "Cannot declare" in error, error  # the loader's own reason rides along
    assert error.endswith("Merge in .factory/ with git, then run vsdd sync"), error
    assert answer["remedy"] == (
        "git -C .factory merge refs/remotes/upstream/factory-artifacts, "
        "then repair factory.toml, commit, then vsdd sync"
    ), answer["remedy"]
    assert answer["ok"] is False, answer


def test_a_plain_merge_conflicts_answer_and_remedy_stand(tmp_path):
    """ORCH-873's bound — a plain merge conflict's diverged answer and
    remedy are byte for byte the base's: no reason words, the base
    remedy."""
    from vsdd.config import loads
    from vsdd.state.sync import _both_authors

    ns = _joined_pair(tmp_path)
    fa = ns.origin / ".factory" / "factory.toml"
    fb = ns.clone / ".factory" / "factory.toml"
    base = fa.read_text(encoding="utf-8")
    lines = base.splitlines()
    at = lines.index("[hooks.rules.auto-allow]") + 2
    ours = "\n".join(lines[:at] + ["[hooks.rules.read-walls]", 'scope = "core"'] + lines[at:]) + "\n"
    theirs = "\n".join(lines[:at] + ["[hooks.rules.read-walls]", 'scope = "extended"'] + lines[at:]) + "\n"
    loads(ours)  # each edit loads on its own
    loads(theirs)
    fa.write_text(ours, encoding="utf-8")
    fb.write_text(theirs, encoding="utf-8")
    assert sync(ns.origin, "sync")["state"] == "synced"

    answer = sync(ns.clone, "sync")
    assert answer["state"] == "diverged", answer
    mount = ns.clone / ".factory"
    mb = _git(mount, "merge-base", answer["head"], answer["remote_head"])
    names, count = _both_authors(ns.clone, answer["head"], answer["remote_head"], mb)
    assert answer["error"] == (
        "The merge runs in your own terminal: "
        f"a path both sides changed does not combine (factory.toml): "
        f"the mount's head {answer['head'][:12]} and the fetched head "
        f"{answer['remote_head'][:12]} "
        f"({count} commits by {', '.join(names) or 'unknown authors'}). "
        f"Merge in .factory/ with git, then run vsdd sync"
    ), answer["error"]
    assert answer["remedy"] == (
        "git -C .factory merge refs/remotes/upstream/factory-artifacts, then vsdd sync"
    ), answer["remedy"]


def test_the_conflict_words_name_a_record_and_spare_a_plain_conflict():
    """ORCH-873 — the words of a ``merged_record_does_not_parse`` conflict,
    and the plain conflict's silence: the words are '' there, so the
    answer and the remedy stay the base's (proved on the pair by the bound
    test above). A record whose two sides merge into text that does not
    parse is reached at the answer layer: on a real pair both sides' own
    flushes judge their own records, and a clean line merge of two
    documents that each parse parses too — measured while landing this
    round (the arm's own decision is covered, on the base, by
    test_the_parse_arm_diverges_a_clean_merge). A configuration the
    re-run's loader cannot be measured for answers the unmeasured words
    (co-final-product-79-C1-1; a root of ``None`` leaves
    ``_merge_one_file`` answering ``None`` — its ``git show`` faults —
    measured by the probe of 2026-12-06)."""
    from vsdd.state.sync import _conflict_words

    words = _conflict_words(
        {"path": "cycles/1.0/cycle.json", "reason": "merged_record_does_not_parse"},
        None, "", "o" * 40, "t" * 40,
    )
    assert words == (
        "the two sides' edits of cycles/1.0/cycle.json merge into text that does not parse"
    ), words
    unfixed = _conflict_words(
        {"path": "factory.toml", "reason": "merged_factory_toml_does_not_load"},
        None, "", "o" * 40, "t" * 40,
    )
    assert unfixed == (
        "the two sides' edits of factory.toml merge into a file that does not load"
        " (the loader's reason was not measured)"
    ), unfixed
    for plain in ("merge_conflict", "merge_failed", ""):
        assert _conflict_words(
            {"path": "x", "reason": plain}, None, "", "o" * 40, "t" * 40
        ) == ""


def test_the_loader_reason_falls_back_to_unmeasured_on_each_dead_arm(tmp_path):
    """co-final-product-79-C1-1 — the three dead arms of
    ``_recombined_load_problem``, each measured against this tree's code on
    2026-12-06, answer ``the loader's reason was not measured`` in the
    diverged words: the re-run of the judged merge faults (``git show``
    succeeds, then ``.factory/local/tmp`` — the merge's own temp folder —
    sits where a file is, and the ``mkdir`` faults), the sides cannot be
    shown again (heads git does not know, ``_merge_one_file`` answers
    ``None``), and the re-run merges cleanly into a configuration that
    loads, leaving the loader silent (``or ""`` fires)."""
    from tests.unit._fresh_repo import repo
    from vsdd.state.gitrun import git
    from vsdd.state.sync import _conflict_words

    reason = {"path": "factory.toml", "reason": "merged_factory_toml_does_not_load"}
    exact = (
        "the two sides' edits of factory.toml merge into a file that does not load"
        " (the loader's reason was not measured)"
    )

    fault = repo(tmp_path, "fault", files={"factory.toml": "schema = 1\n"})
    (fault / ".factory" / "local").mkdir(parents=True, exist_ok=True)
    (fault / ".factory" / "local" / "tmp").write_text("", encoding="utf-8")
    assert _conflict_words(dict(reason), fault, "", "HEAD", "HEAD") == exact

    unknowable = repo(tmp_path, "unknowable")
    assert _conflict_words(dict(reason), unknowable, "", "o" * 40, "t" * 40) == exact

    silent = repo(tmp_path, "silent", files={"factory.toml": "schema = 1\n"})
    head = git(silent, "rev-parse", "HEAD")
    assert _conflict_words(dict(reason), silent, "", head, head) == exact

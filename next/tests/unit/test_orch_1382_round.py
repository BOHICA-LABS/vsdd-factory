"""Round co-final-product-276 (ORCH-1382) and its pass -r2 (ORCH-1522,
ORCH-1523, ORCH-1525): the close's questions whether a changed path
stands, in the flush and in the leftovers selection, are asked without
raising; the selection classes each candidate by its real place and
passes over a link whose real place lies outside the state tree.

``pathlib.Path.exists`` re-raised every OSError but ENOENT, ENOTDIR, EBADF
and ELOOP until 3.14, so on 3.11 to 3.13 a changed file under a state
folder that can be listed and not entered made the whole close answer
``flush failed unexpectedly: PermissionError(13, 'Permission denied')``
and commit nothing, where 3.14 answers ``False`` and the close commits the
checkpoint's own record (the page's sentence, topics/state-commits.md point
3). The flush's asks go through ``os.path.exists`` in a try
(:func:`vsdd.state.commits._stands`), and the leftovers selection's ask
goes through the same reading (``vsdd.state.surveys.row_leftovers``::
``_is_file``, an ``os.path.isfile`` in a try): an OSError reads as "not
there to commit", respectively "no file to select" (package S3, finding
co-final-product-276-C1-3), the path is left uncommitted, and the asks
follow links as ``Path.exists`` and ``Path.is_file`` do — a dangling link
reads as "not there to commit" too, on every interpreter. Under 3.11 to
3.13 the selection's pathlib ask re-raised the same OSError first, so the
close ended before the flush's own asks were reached; both asks now answer
what 3.14 answers, and the page's sentence holds on every interpreter.

The stand-in test stages the asks refusing under the holdout's border
(``Path.exists`` and ``Path.is_file`` re-raising ``PermissionError``
there, as 3.11 to 3.13 spell them, and ``os.path.exists`` refusing the
same way) and is RED on the base's asks, on every interpreter: the raise
rises out of the flush. The real-mode test takes the holdout's search bit
away for truth, gives it back in a ``finally``, and is skipped where the
tests run as uid 0 (root enters a mode-0o444 folder, so the fault cannot
be staged there); its walled file stands directly inside the 0o444 folder,
which git's ``-uall`` listing names (measured on this base: a file two
folders below the wall is listed by no one while the wall stands), so the
asks are reached. It pins the page's sentence on every interpreter, under
3.11 and 3.12 included (the unmarked runs are recorded in the pass's
outcome file). Two more selection rules live beside the ask, and are
tested below through the real close: a candidate whose real place lies
outside the state tree is passed over without the walls' classifier, the
flush's own judgement of a link answering for it (ORCH-1523), and every
remaining candidate is classed by its real place, so a project reached
through a link inside itself closes a checkpoint as the plain spelling
does (ORCH-1525, the reading's own test file test_orch_1278_linked_root.py).
A third rule binds the two to each other (co-final-product-276-r2-C1-1):
the classing spells the candidate under the resolved root, which the
classifier joins with the candidate's resolved form, so a link inside the
state tree keeps the class of the place it stands at instead of taking its
target's classes alone.
"""

from __future__ import annotations

import os
import stat
import subprocess

from .state_fixtures import git_env, make_project
from vsdd.state import commits

_ROOT_SKIP = "the process is root: a folder's mode does not hold"

WALLED = ".factory/holdout/u-1.json"


def _skip_if_root() -> None:
    if hasattr(os, "getuid") and os.getuid() == 0:
        import pytest

        pytest.skip(_ROOT_SKIP)


def _world_with_walled_file(tmp_path):
    """One project whose state has a changed record of its own (the open
    cycle's file, uncommitted since the project began) and one changed file
    directly inside the state folder that cannot be entered — a place git's
    ``-uall`` listing names while the wall stands (measured on this base,
    3.11.17: only ``cycles/product-1/cycle.json`` besides it is listed; a
    file two folders below the wall is listed by no one). Answers
    ``(root, hold, walled)``."""
    root = make_project(tmp_path)
    hold = root / ".factory" / "holdout"
    walled = root / WALLED
    walled.parent.mkdir(parents=True, exist_ok=True)
    walled.write_text("{}\n", encoding="utf-8")
    return root, hold, walled


def test_close_commits_its_record_where_the_ask_refuses(tmp_path, monkeypatch):
    """ORCH-1382 and ORCH-1522, the direct test of the close's asks, the
    floor interpreter's refusal staged by a stand-in: the asks the close
    owns — ``Path.exists`` and ``Path.is_file``, as 3.11 to 3.13 spell
    them, and the hardened ``os.path.exists`` — refuse with
    ``PermissionError`` for every path under the holdout's border, and the
    close still commits the cycle record and leaves the walled file
    uncommitted, with no interpreter's error in its answer. The
    selection's is-file ask is staged here beside the flush's own stands
    asks (ORCH-1522; package S3, finding co-final-product-276-C1-3): it is
    the ask the selection makes first, before the flush's own are reached.
    RED on the base's asks (the raise rises out of the leftovers
    selection's ``_classified``, and out of ``vsdd.state.commits``
    beside it), on every interpreter."""
    root, hold, walled = _world_with_walled_file(tmp_path)

    real_exists = type(walled).exists
    real_is_file = type(walled).is_file
    real_path_exists = os.path.exists
    border = str(hold) + os.sep

    def refusing(border_ask, path, *a, **k):
        """The ask as the refusing folder makes it: it raises."""
        if str(path).startswith(border):
            raise PermissionError(13, "Permission denied")
        return border_ask(path, *a, **k)

    monkeypatch.setattr(
        type(walled), "exists", lambda self, *a, **k: refusing(real_exists, self, *a, **k))
    monkeypatch.setattr(
        type(walled), "is_file", lambda self, *a, **k: refusing(real_is_file, self, *a, **k))
    monkeypatch.setattr(
        os.path, "exists", lambda path, *a, **k: refusing(real_path_exists, path, *a, **k))

    result = commits.flush(root, "checkpoint spec", run="r-orch1382-1")
    assert result["state"] == "committed", result
    assert result["ok"], result
    assert "unexpectedly" not in result["error"], result
    assert "PermissionError" not in result["error"], result
    assert any(rel.endswith("cycles/product-1/cycle.json") for rel in result["files"]), result
    assert not any("holdout" in rel for rel in result["files"]), result
    assert real_is_file(walled), "the walled file is left on disk, uncommitted"


def test_close_answers_a_real_refused_folder_like_the_page_says(tmp_path):
    """The real mode world: with the holdout at 0o444 (listed, not
    entered) holding a changed file directly inside it, the close commits
    the record of its own and the valid records, and leaves the walled
    file uncommitted. The selection's ask reads the refusal as "no file to
    select" and the flush's own asks read it as "not there to commit"
    (ORCH-1522; package S3, finding co-final-product-276-C1-3), so the
    page's sentence holds on every interpreter: this test runs unmarked
    under 3.11 and 3.12 as well (the pass's outcome records those runs),
    the asks exercised through the real folder's refusal. The mode is
    given back in a ``finally``."""
    _skip_if_root()
    root, hold, walled = _world_with_walled_file(tmp_path)

    was = hold.stat().st_mode & 0o777
    os.chmod(hold, 0o444)
    try:
        result = commits.flush(root, "checkpoint spec", run="r-orch1382-2")
    finally:
        os.chmod(hold, was | stat.S_IWUSR | stat.S_IXUSR)

    assert result["state"] == "committed", result
    assert result["ok"], result
    assert "unexpectedly" not in result["error"], result
    assert "PermissionError" not in result["error"], result
    assert any(rel.endswith("cycles/product-1/cycle.json") for rel in result["files"]), result
    assert not any("holdout" in rel for rel in result["files"]), result
    assert walled.exists(), "the walled file is left on disk, uncommitted"


def test_the_ask_reads_an_oserror_as_not_there(tmp_path, monkeypatch):
    """The ask's own rule, one home: an OSError of
    ``os.path.exists`` reads as "not there to commit" — the answer the
    close carries on every interpreter, where the asking itself refusing
    must never rise out of the flush. RED with the try taken out and the
    ask handed to ``Path.exists``'s old spelling."""
    real_path_exists = os.path.exists

    def refusing_path_exists(path):
        """The ask itself refusing, as a folder without its search bit."""
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(os.path, "exists", refusing_path_exists)
    assert commits._stands(tmp_path / "gone") is False
    monkeypatch.setattr(os.path, "exists", real_path_exists)
    assert commits._stands(tmp_path / "gone") is False


def test_flush_leaves_an_untracked_dangling_link_out(tmp_path):
    """ORCH-1382's ask follows links, as ``Path.exists`` and 3.14's
    ``Path.exists`` do: an untracked dangling symbolic link under a state
    folder reads as "not there to commit" — left out, the flush answers
    ``ok`` with its state committed, and the link is named nowhere in the
    answer. RED on the round's first ask ``os.path.lexists``, which made
    the dangling link stand: measured on this base (3.14.10, world
    ``/tmp/co-final-product-276.2aAC2W/worlds/dangling``), the flush then
    answered ``partial``, ``ok false``, "some changed files stay
    uncommitted" naming no file."""
    root = make_project(tmp_path)
    link = root / ".factory" / "specs" / "dangling.md"
    link.parent.mkdir(parents=True, exist_ok=True)
    os.symlink("nowhere.md", link)

    result = commits.flush(root, "checkpoint spec", run="r-orch1382-3")

    assert result["state"] == "committed", result
    assert result["ok"], result
    assert "unexpectedly" not in result["error"], result
    assert not any("dangling" in rel for rel in result["files"]), result
    assert "dangling" not in result["error"], result
    assert link.is_symlink(), "the link is left on disk, uncommitted"


def test_the_selection_ask_reads_an_oserror_as_no_file(tmp_path, monkeypatch):
    """ORCH-1522, the selection's ask, one reading with the flush's own
    (commits._stands): an OSError of the is-file ask reads as "no file to
    select", never risen out of the leftovers selection. RED with the try
    taken out and the ask handed back to pathlib's old spelling, which
    re-raised the interpreter's error."""
    from vsdd.state.surveys import row_leftovers

    def refusing(path):
        """The ask itself refusing, as a folder without its search bit."""
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(os.path, "isfile", refusing)
    assert row_leftovers._is_file(tmp_path / "gone") is False

    monkeypatch.setattr(os.path, "isfile", os.path.exists)
    assert row_leftovers._is_file(tmp_path / "gone") is False


def test_close_passes_a_link_out_of_the_state_tree_over(tmp_path):
    """ORCH-1523: an untracked link in the state tree whose real place
    lies outside it — to a file of the project (``../../notes-beside.md``),
    to a folder beside the state folder whose name begins with the state
    folder's (``.factory-sibling/x.md``, which a textual comparison of the
    places takes for the state tree), or out of the project altogether —
    is no file of a state class: the
    selection passes it over without asking the walls' classifier, and the
    flush's own judgement of a link answers for it. The close commits the
    checkpoint's record, leaves each link uncommitted and says so in the
    flush's sentence, as it does for a link to a tracked file of the state
    tree (measured on this base: that world answers ``partial``, the link
    refused by the artifact-kind check, no mode-120000 file in any head
    commit); neither the links' targets nor the interpreter's error are
    named anywhere in the answer. RED on the selection that hands the
    links to the classifier: their destination forms fall into the branch
    that reads a configuration the selection's Project does not carry
    (measured on this base, 3.14.10: ``flush failed unexpectedly:
    AttributeError("'Project' object has no attribute 'config'")``)."""
    root = make_project(tmp_path)
    outside = tmp_path / "gate-and-notes.txt"
    outside.write_text("outside the state tree\n", encoding="utf-8")
    beside = root / "notes-beside.md"
    beside.write_text("a project file outside the state tree\n", encoding="utf-8")
    sibling = root / ".factory-sibling"
    sibling.mkdir(exist_ok=True)
    sibling_file = sibling / "x.md"
    sibling_file.write_text("beside the state folder\n", encoding="utf-8")
    specs = root / ".factory" / "specs"
    specs.mkdir(parents=True, exist_ok=True)
    analysis = root / ".factory" / "analysis"
    analysis.mkdir(parents=True, exist_ok=True)
    out_link = specs / "outlink.md"
    os.symlink(str(outside), out_link)
    in_link = specs / "inproj.md"
    os.symlink("../../notes-beside.md", in_link)
    sib_link = analysis / "sib.md"
    os.symlink("../../.factory-sibling/x.md", sib_link)
    # The worlds cannot fall back to a dangling link: the targets stand.
    assert os.path.realpath(in_link) == str(beside), in_link
    assert in_link.exists(), in_link
    assert os.path.realpath(sib_link) == str(sibling_file), sib_link
    assert sib_link.exists(), sib_link

    result = commits.flush(root, "checkpoint spec", run="r-orch1523-1")

    assert result["state"] == "partial", result
    assert result["ok"] is False, result
    assert any(
        rel.endswith("cycles/product-1/cycle.json") for rel in result["files"]
    ), result
    assert result["error"] == "some changed files stay uncommitted", result
    assert "unexpectedly" not in result["error"], result
    assert "AttributeError" not in result["error"], result
    assert not any("outlink" in rel for rel in result["files"]), result
    assert not any("inproj" in rel for rel in result["files"]), result
    assert not any("sib.md" in rel for rel in result["files"]), result
    for link, target_name in (
        (out_link, "gate-and-notes"),
        (in_link, "notes-beside"),
        (sib_link, "factory-sibling"),
    ):
        assert link.is_symlink(), "the link is left on disk, uncommitted"
        assert target_name not in result["error"], result
        assert all(target_name not in str(row) for row in result["rejected"]), result


def test_a_state_file_through_the_roots_own_link_is_of_the_states_class(tmp_path):
    """ORCH-1525, the classing measured through the real close: at a
    project root reached through a link inside itself, an untracked file of
    a create-only state class is of the state's class exactly as by the
    plain spelling — the selection answers both spellings alike, and the
    flush called by the linked spelling commits the cycle record and leaves
    the leftover untracked. RED with the selection passing over every
    candidate reached through the root's link (its real place resolved, the
    state folder spelled): the classing then answers empty and the flush
    judges the leftover itself, ``partial``, ``ok false``, naming it
    ``unknown_artifact_path`` (measured in process on this base)."""
    from vsdd.state.surveys import row_leftovers

    root = make_project(tmp_path)
    analysis = root / ".factory" / "analysis"
    analysis.mkdir(parents=True, exist_ok=True)
    leftover = analysis / "leftover.md"
    leftover.write_text("an untracked analysis file\n", encoding="utf-8")
    inlink = root / "inlink"
    os.symlink(".", inlink)

    assert row_leftovers.classified(inlink) == row_leftovers.classified(root)
    assert row_leftovers.classified(root) == ["analysis/leftover.md"]

    result = commits.flush(inlink, "checkpoint spec", run="r-orch1525-1")

    assert result["state"] == "committed", result
    assert result["ok"], result
    assert any(
        rel.endswith("cycles/product-1/cycle.json") for rel in result["files"]
    ), result
    assert not any("leftover" in rel for rel in result["files"]), result
    assert leftover.is_file(), "the leftover is left on disk, untracked"


def test_a_link_inside_the_state_tree_keeps_the_class_of_its_place(tmp_path):
    """co-final-product-276-r2-C1-1, cell (i), through the real close: an
    untracked link standing under ``.factory/analysis`` that leads to
    another file of the state tree keeps the analysis class — the
    selection classes the candidate as it is spelled under the resolved
    root, the classifier joining that form with the link's resolved form —
    so it is left out of the flush and the close commits. RED with the
    candidate classed by its link's target alone: the classing then
    answers empty, the flush judges the link itself and refuses it
    (``unknown_artifact_path``), and the close fails (measured through the
    real bin/vsdd, mark against base: exit 1, ``ok false``, 'some changed
    files stay uncommitted')."""
    from vsdd.state.surveys import row_leftovers

    root = make_project(tmp_path)
    analysis = root / ".factory" / "analysis"
    analysis.mkdir(parents=True, exist_ok=True)
    alink = analysis / "alink.md"
    os.symlink("../.gitignore", alink)
    assert (root / ".factory" / ".gitignore").is_file()

    assert "analysis/alink.md" in row_leftovers.classified(root)

    result = commits.flush(root, "checkpoint spec", run="r-c1-1-i")

    assert result["state"] == "committed", result
    assert result["ok"], result
    assert not any("alink" in rel for rel in result["files"]), result
    assert alink.is_symlink(), "the link is left on disk, uncommitted"


def test_a_link_to_a_state_file_is_selected_beside_its_target(tmp_path):
    """co-final-product-276-r2-C1-1, cell (ii), through the real close: a
    link under ``.factory/specs`` whose target is an untracked file of the
    analysis class is selected beside it — both spellings in the answer —
    so the selection's is-file ask must follow links and the classing must
    keep the target's class, as on the base. RED with the ask reading a
    link as no file."""
    from vsdd.state.surveys import row_leftovers

    root = make_project(tmp_path)
    analysis = root / ".factory" / "analysis"
    analysis.mkdir(parents=True, exist_ok=True)
    new = analysis / "new.md"
    new.write_text("an untracked analysis file\n", encoding="utf-8")
    specs = root / ".factory" / "specs"
    specs.mkdir(parents=True, exist_ok=True)
    slink = specs / "slink.md"
    os.symlink("../analysis/new.md", slink)
    assert os.path.realpath(slink) == str(new), slink

    classes = row_leftovers.classified(root)
    assert "specs/slink.md" in classes, classes
    assert "analysis/new.md" in classes, classes

    result = commits.flush(root, "checkpoint spec", run="r-c1-1-ii")

    assert result["state"] == "committed", result
    assert result["ok"], result
    assert not any("slink" in rel for rel in result["files"]), result


def test_a_nested_repository_under_analysis_is_no_candidate(tmp_path):
    """co-final-product-276-r2-C1-1, cell (iii), asked of the selection
    alone. The flush is not asked here: finding
    co-final-product-276-r2-C1-2 records that it hands such a folder to
    ``git add``, which exits 128 (played through the real checkpoint by
    the pass's report; not run by this test). An
    untracked nested repository under ``.factory/analysis`` stands in no
    class the set-aside takes — the selection's is-file ask reads a folder
    as "no file to select", so the selection passes it over. RED with the
    ask answering True for a folder."""
    from vsdd.state.surveys import row_leftovers

    root = make_project(tmp_path)
    nested = root / ".factory" / "analysis" / "nested"
    nested.mkdir(parents=True)
    subprocess.run(
        ["git", "init", "-q", "-b", "main"],
        cwd=str(nested),
        check=True,
        capture_output=True,
        env=git_env(),
    )
    (nested / "inner.md").write_text("a nested repository\n", encoding="utf-8")

    assert "analysis/nested/" in row_leftovers._untracked_state_files(root)
    assert row_leftovers.classified(root) == []


def test_a_dangling_link_under_analysis_is_no_candidate(tmp_path):
    """The selection's is-file ask follows links, as ``Path.is_file`` does
    (ORCH-1522): an untracked dangling link under ``.factory/analysis``
    reads as "no file to select" and stands in no class the set-aside
    takes, so the survey's row moves no dangling link aside and the flush's
    own judgement answers for it, as on the base. RED with the ask taking
    a dangling link for a file (measured: ``classified`` then answers the
    link)."""
    from vsdd.state.surveys import row_leftovers

    root = make_project(tmp_path)
    analysis = root / ".factory" / "analysis"
    analysis.mkdir(parents=True, exist_ok=True)
    link = analysis / "dangling.md"
    os.symlink("nowhere.md", link)

    assert "analysis/dangling.md" in row_leftovers._untracked_state_files(root)
    assert row_leftovers.classified(root) == []
    assert row_leftovers.candidates(root) == []


def _analysis_leftovers(tmp_path, *names):
    """One project with an untracked file of each name under
    ``.factory/analysis``. Answers ``(root, analysis)``."""
    root = make_project(tmp_path)
    analysis = root / ".factory" / "analysis"
    analysis.mkdir(parents=True, exist_ok=True)
    for name in names:
        (analysis / name).write_text("an untracked analysis file\n", encoding="utf-8")
    return root, analysis


def _committed_leaving_analysis(result) -> None:
    """The flush committed, ``ok``, with no file under analysis in it."""
    assert result["state"] == "committed", result
    assert result["ok"], result
    assert not any("analysis/" in rel for rel in result["files"]), result


def test_an_unreadable_leftover_under_analysis_is_selected(tmp_path):
    """The selection asks a candidate's kind and nothing of its mode (the
    repair's reviewer, break E1): an untracked file under
    ``.factory/analysis`` that the caller may not read is selected, left
    out of the flush, and the flush commits. RED with the ask taking only
    a file the caller may read: the selection then answers empty.
    Skipped as root, whom no mode refuses a read."""
    from vsdd.state.surveys import row_leftovers

    if hasattr(os, "getuid") and os.getuid() == 0:
        import pytest

        pytest.skip("the process is root: a file's mode does not hold")
    root, analysis = _analysis_leftovers(tmp_path, "leftover.md")
    os.chmod(analysis / "leftover.md", 0)
    try:
        selected = row_leftovers.classified(root)
        result = commits.flush(root, "checkpoint spec", run="r-repair-e1")
    finally:
        os.chmod(analysis / "leftover.md", 0o644)

    assert selected == ["analysis/leftover.md"]
    _committed_leaving_analysis(result)


def test_a_leftover_of_two_names_under_analysis_is_selected(tmp_path):
    """The selection asks nothing of a candidate's link count (the repair's
    reviewer, break E2): an untracked analysis file with a second name
    beside it, a hard link, is selected by both names, both are left out
    of the flush, and the flush commits. RED with the ask taking only a
    file of one name: the selection then answers neither."""
    from vsdd.state.surveys import row_leftovers

    root, analysis = _analysis_leftovers(tmp_path, "leftover.md")
    os.link(analysis / "leftover.md", analysis / "leftover-2.md")

    assert sorted(row_leftovers.classified(root)) == [
        "analysis/leftover-2.md",
        "analysis/leftover.md",
    ]
    _committed_leaving_analysis(
        commits.flush(root, "checkpoint spec", run="r-repair-e2")
    )


def _lay_mode(mode):
    """A layer for a shape that needs a mode's rare bit: ``False`` when the
    system would not keep the bit, so the shape is dropped."""
    def lay(place):
        os.chmod(place, mode)
        if os.stat(place).st_mode & 0o7777 != mode:
            return False  # the system dropped the bit: the shape cannot be made here
        return True

    return lay


def _lay_xattr(place):
    """One extended attribute, ``False`` where the system or the file
    system holds none, so the shape is dropped."""
    try:
        os.setxattr(place, "user.vsdd-orch-1752", b"1")
    except (AttributeError, OSError):
        return False  # no extended attributes on this system or file system
    return True


def _lay_unless_precomposed(place):
    """The NFD spelling of an accented name, ``False`` where the state
    repository precomposes names, so the shape is dropped there. Git's own
    ``init`` probe on a system whose file system composes the spellings
    (macOS) writes ``core.precomposeunicode`` into the repository, and the
    untracked listing then reports the composed spelling, which is not the
    spelling the table keeps; where the probe says nothing the spelling
    survives and the shape is kept."""
    probe = subprocess.run(
        ["git", "-C", str(place.parent), "config", "--bool", "core.precomposeunicode"],
        capture_output=True,
        text=True,
        env=git_env(),
    )
    return probe.stdout.strip() != "true"


# A leftover's name -> what is done to the file after it is written; a
# layer that answers ``False`` drops its shape (the bit cleared, no
# extended attribute, the name precomposed), and a layer that answers
# ``True`` or ``None`` keeps it. The first eleven shapes are the repair's
# own, the twelve that follow are the reviewer's second look (ORCH-1752):
# each of the thirteen breaks it holds is a condition one of them does not
# meet.
_LEFTOVER_SHAPES = {
    "read-only.md": lambda place: os.chmod(place, 0o444),
    "executable.md": lambda place: os.chmod(place, 0o755),
    "owner-only.md": lambda place: os.chmod(place, 0o600),
    "empty.md": lambda place: place.write_bytes(b""),
    "old.md": lambda place: os.utime(place, (978307200, 978307200)),
    "ahead.md": lambda place: os.utime(place, (4102444800, 4102444800)),
    "\u00e6on.md": None,
    "left over.md": None,
    ".hidden.md": None,
    "NOTES": None,
    "long-" * 20 + "name.md": None,
    "setuid.md": _lay_mode(0o4644),
    "setgid.md": _lay_mode(0o2644),
    "sticky.md": _lay_mode(0o1644),
    "world-writable.md": _lay_mode(0o666),
    "binary.md": lambda place: place.write_bytes(b"\x00\x01\xff binary\n") or True,
    "xattr.md": _lay_xattr,
    "tab\there.md": None,
    "new\nline.md": None,
    "-dash.md": None,
    " lead.md": None,
    "trail.md ": None,
    "n" * 252 + ".md": None,
    "cafe\u0301.md": _lay_unless_precomposed,
}


def test_a_leftover_is_selected_whatever_its_mode_size_age_and_name(tmp_path):
    """The class of the two tests above, in one world: the selection asks
    a candidate's kind and nothing else of the file. Twenty-four untracked
    files under ``.factory/analysis`` — read-only, executable, readable by
    the owner alone, empty, last changed in 2001, last changed in 2100, a
    name outside ASCII, a name with a blank, a hidden name, a name with no
    suffix, a name of 107 characters (the repair's eleven), and — the
    reviewer's second look (ORCH-1752) — a file with the setuid bit, one
    with the setgid bit, one with the sticky bit, one writable by others,
    one whose first bytes hold a NUL byte, one that carries an extended
    attribute, and names with a tab, a newline, a leading dash, a leading
    blank, a trailing blank, 255 bytes, and one spelling of an accented
    name in NFD (thirteen shapes for eleven of the thirteen breaks: the
    tab and the newline are one family, and the two blanks at the edges
    are another) — are all selected and left out of the flush, and the
    flush commits (the repair's eleven close through the real checkpoint
    on the base and with this unit, measured by the repair). A shape the
    worker cannot make — the system clears the mode's bit, the file system
    holds no extended attribute, the state repository precomposes the name
    (git's own init probe on that system set core.precomposeunicode, as
    macOS's init does) — is dropped by its layer from the table this test
    expects, never skipped. RED with a condition added to the
    ask that one of the twenty-four does not meet, as the repair laid nine
    and the second look laid thirteen more — on the mode (no setuid, setgid
    or sticky bit; not writable by others), on the name (printable; no
    leading dash; no blank at an edge; at most 200 bytes; in NFC), on the
    content (no NUL byte), on an extended attribute, and ceilings on the
    size and on the count of names asked through ``os.fstat``, those two
    held beside this test by the ghost test below (its staging fails the
    ``fstat`` ask) — the selection then answers without the shape, and the
    rows of that name stand in ``orch_1382_breaks.json``. NOT RED with a
    condition all twenty-four meet and neither end of the ghost test's
    staged record refuses: the class is held, not the list."""
    from vsdd.state.surveys import row_leftovers

    root, analysis = _analysis_leftovers(tmp_path, *_LEFTOVER_SHAPES)
    kept = list(_LEFTOVER_SHAPES)
    for name, shape in _LEFTOVER_SHAPES.items():
        if shape is not None and shape(analysis / name) is False:
            (analysis / name).unlink()  # its layer could not make it here
            kept.remove(name)

    assert sorted(row_leftovers.classified(root)) == sorted(
        "analysis/" + name for name in kept
    )
    _committed_leaving_analysis(
        commits.flush(root, "checkpoint spec", run="r-repair-class")
    )


def test_the_ask_answers_the_kind_whatever_way_the_record_is_asked(
    tmp_path, monkeypatch
):
    """ORCH-1752, the ghost: the ask ``::_is_file`` makes of a path that
    stands nowhere on disk, its record staged whole, so the ask is held by
    the class and by no list of real files. ``os.stat`` and ``os.lstat``
    answer a regular file at both ends of every field of the ten-field
    record they rebuild — the mode plain and with all of its bits, one
    link and 2**31 of them, inode and device 1 and 2**62, another owner
    and another group and the caller's own, a size of 0 and of 2**62, the
    three times at 0 and, at the other end, the access time far ahead of
    the clock and the change and status-change times in 2100 — under hard
    names (a leading dash, a tab, a newline, a leading blank, a trailing
    blank, an accent outside ASCII, 200 letters inside, a hidden name, a
    name with no suffix, a plain one). The fields beyond the ten — the
    ``_ns`` forms of the three times, ``st_blocks``, ``st_blksize`` — are
    answered at both ends of their own, in ``os.stat_result``'s second,
    dict form, where a record rebuilt from the ten fields alone would
    carry ``None``: a condition on one of those fields in its plain
    spelling is refused at one end where its bound lies between the two
    ends, the high end reading as a sparse file's record (1 << 30 of
    blocks against a size of 2**62) and the low end answering no blocks,
    a block size of one and no time at all. NOT HELD HERE (measured at
    the round's take, 2026-12-09; what is left of ORCH-1752, for a round
    after 1.0): a spelling that reads a 0 as no answer — ``st_ctime_ns or
    time.time_ns()``, ``st_ctime or time.time()``, ``st_blocks or 0`` —
    passes the low end, whose times and blocks are 0, and passes the high
    end where that end meets the condition (a status change in 2100 reads
    as "in the last day"; 1 << 30 of blocks stands under a ceiling of
    2**40 bytes); that ceiling spelled plainly is red only in the staged
    test below, by the ``TypeError`` of its ``None``. The
    classing of the real files is the class test's work beside this one;
    this test holds the ask under the staging alone. The other spellings
    the ask could be read by cannot stand where nothing is on disk —
    ``os.fstat`` on an opened file, a directory entry of a listing,
    ``open`` and a read all fail — and their failing reads as "no file to
    select", red at this test's own assertion too; pathlib's ask goes
    through ``os.stat`` and is held by the staging. What no world on this
    worker can make for real — another owner, a status change that is not
    now, another device for a file than its folder's — is said here as
    that and held by the staging in its plain spelling. The unbroken
    answers do not move under
    the staging: a path with nothing staged and nothing on disk, and a
    staged folder, both read as "no file to select"."""
    from vsdd.state.surveys import row_leftovers

    folder = tmp_path / "analysis"  # never made: nothing of these paths stands on disk
    names = [
        "-\tnew\nline e\u0301 " + "n" * 200 + " ",
        " lead.md",
        ".hidden",
        "NOTES",
        "plain.md",
    ]
    own_uid, own_gid = os.getuid(), os.getgid()
    other_uid = 0 if own_uid else 1
    other_gid = 0 if own_gid else 1
    # os.stat_result's order: 0 the mode, 1 the inode, 2 the device, 3 the
    # link count, 4 the owner, 5 the group, 6 the size, 7 to 9 the times
    # of last access, change and status change; a regular file at both
    # ends of every field.
    records = {
        "low": (stat.S_IFREG, 1, 1, 1, other_uid, other_gid, 0, 0, 0, 0),
        "high": (
            stat.S_IFREG | 0o7777,
            1 << 62,
            1 << 62,
            1 << 31,
            own_uid,
            own_gid,
            1 << 62,
            1 << 62,
            4102444800,
            4102444800,
        ),
    }
    # The five fields beyond the ten — the _ns forms of the three times,
    # the blocks, the block size — which a record rebuilt from the ten
    # fields alone would carry as None, answered at both ends of their own
    # in os.stat_result's second, dict form. The low end holds no blocks,
    # a block size of one and no time at all; the high end holds 1 << 30
    # of blocks against its size of 2**62 — a sparse file's ratio — and
    # its change times in 2100.
    extras = {
        "low": {
            "st_atime_ns": 0,
            "st_mtime_ns": 0,
            "st_ctime_ns": 0,
            "st_blocks": 0,
            "st_blksize": 1,
        },
        "high": {
            "st_atime_ns": (1 << 62) * 10**9,
            "st_mtime_ns": 4102444800 * 10**9,
            "st_ctime_ns": 4102444800 * 10**9,
            "st_blocks": 1 << 30,
            "st_blksize": 1 << 30,
        },
    }
    ghost: dict = {"path": "", "record": None, "extras": None}
    real_stat, real_lstat = os.stat, os.lstat

    def staged(real):
        def ask(path, *args, **kwargs):
            if (
                isinstance(path, (str, os.PathLike))
                and os.fspath(path) == ghost["path"]
            ):
                return os.stat_result(ghost["record"], ghost["extras"])
            return real(path, *args, **kwargs)

        return ask

    for name in names:
        assert row_leftovers._is_file(folder / name) is False, name

    monkeypatch.setattr(os, "stat", staged(real_stat))
    monkeypatch.setattr(os, "lstat", staged(real_lstat))

    for name in names:
        for end, record in records.items():
            ghost["path"], ghost["record"] = str(folder / name), record
            ghost["extras"] = extras[end]
            assert row_leftovers._is_file(folder / name) is True, (end, name)
            ghost["record"] = (stat.S_IFDIR | 0o755,) + record[1:]
            assert row_leftovers._is_file(folder / name) is False, (
                end,
                name,
                "a folder",
            )


def test_a_leftover_is_selected_whatever_a_record_no_test_can_make_says(
    tmp_path, monkeypatch
):
    """What this test stages: a leftover of another owner and a time of
    last status change that is not now, which a test on this worker
    cannot make for real, and one of a terabyte and one of a thousand
    names, which it can (the repair's reviewer made a sparse file of
    2**40 bytes and a thousand names here) and which are staged all the
    same. The record ``os.stat`` and ``os.lstat`` answer for the leftover
    is staged, twice — another owner, another group, a thousand links,
    that size and its three times at 0; then its three times in 2100 —
    its kind and the other fields of the ten-field record as the disk
    gives them; the staged record is rebuilt from those ten fields, so
    its fields with ``_ns``, ``st_blocks`` and ``st_blksize`` read
    ``None``; and the selection alone is asked (git reads the disk
    itself, so no flush is run). RED by its own assertion with the ask
    taking only the caller's own file, only a file under a size or under
    a count of names, or only a file whose status changed lately or not
    ahead of the clock, where the ask is spelled through ``os.stat``,
    ``os.lstat`` or pathlib: the selection then answers empty. Spelled
    on a field with ``_ns`` or on ``st_blocks`` such a condition is red
    here only by the ``TypeError`` of the ``None`` it meets, and spelled
    through ``os.fstat`` it leaves this test green (the repair's
    reviewer, second look) — green here, and held by the ghost test
    beside it, which stages the record for ``os.stat`` and ``os.lstat``,
    answers the fields beyond the ten at both ends of its own and lets
    every other call fail: a condition spelled through ``os.fstat``, a
    listing's entry, or an open and a read is red there at its own
    assertion, and a spelling that tolerates the ``None`` of the rebuilt
    record finds no ``None`` there to tolerate — though one that reads a
    0 as no answer passes the ghost's low end as well, which no test
    holds (ORCH-1752; what is left of it is for a round after 1.0)."""
    from vsdd.state.surveys import row_leftovers

    root, _analysis = _analysis_leftovers(tmp_path, "leftover.md")
    other = 0 if os.getuid() else 1
    # index of os.stat_result -> staged value: 3 links, 4 owner, 5 group,
    # 6 size, 7 to 9 the times of last access, change and status change
    records = {
        "another owner, vast, of many names, ancient": {
            3: 1000, 4: other, 5: other, 6: 1 << 40, 7: 0, 8: 0, 9: 0,
        },
        "ahead of the clock": {7: 4102444800, 8: 4102444800, 9: 4102444800},
    }
    current: dict = {}

    def staged(real):
        def ask(path, *args, **kwargs):
            record = real(path, *args, **kwargs)
            if (
                isinstance(path, (str, os.PathLike))
                and os.path.basename(os.fspath(path)) == "leftover.md"
            ):
                fields = list(record[:10])
                for index, value in current.items():
                    fields[index] = value
                return os.stat_result(fields)
            return record

        return ask

    monkeypatch.setattr(os, "stat", staged(os.stat))
    monkeypatch.setattr(os, "lstat", staged(os.lstat))

    for name, record in records.items():
        current.clear()
        current.update(record)
        assert row_leftovers.classified(root) == ["analysis/leftover.md"], name

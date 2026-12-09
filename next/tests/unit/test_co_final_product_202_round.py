"""Round co-final-product-202 (ORCH-960, its remainder) and its second pass
(co-final-product-202-2): the one line of ``state.artifacts.tree_rels`` — a
path that cannot be asked whether it is a file is NO file, the answer Python
3.14 gives, so a folder that can be listed and not entered is read past on
every interpreter, where 3.11 to 3.13 raised out of ``Path.is_file`` — and,
since, the read past is never silent where a caller judges.

The second pass's answers, measured through the real ``bin/vsdd`` and in
process on the base and the mark of the round:

- the reference probe of S-VALID (``check_text``) answers the existence
  question through ``os.path.exists``, whose OSError reads as ABSENT — the
  answer 3.14's ``Path.exists`` gives — so a reference into a folder that
  can be listed and not entered is a ``dangling_reference`` under 3.11 to
  3.13 as under 3.14, never the walk's PermissionError;
- ``tree_rels`` takes an optional list and appends every folder whose
  entries it read past, once per folder, named alone and nothing inside it,
  on every interpreter (where 3.14 and later swallow the entry's ask, the
  entry's own ``stat`` is asked);
- a whole-tree caller is never silent: ``check_paths(rels=None)`` and
  ``tree_problems`` over the whole tree add one ``unreadable`` error per
  such folder, so ``vsdd validate`` exits 1 and names the folder on every
  interpreter, where the mark answered ``ok true`` with empty problems and
  the base's 3.11 answered an internal error;
- the allocator never mints over a folder it could not read: ``next_id``
  and ``_item_ids`` raise ``ArtifactError`` naming the folder, where the
  mark minted an id the unreadable file already held and the base's 3.11
  raised a bare PermissionError.

The direct tests stand here: the raise is staged on stand-in entries whose
``is_file`` is made to raise (no real folder needs its mode taken away, and
the tests are not skipped for root), and the real-mode worlds put the
folder's mode back in a ``finally`` block and are skipped where the process
is root: root lists a mode-0 folder, so the fault cannot be staged there.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from . import survey_plan_project as spp
from .caller_markers import write as write_marker
from .test_co_final_product_78_round import FOLDER, _world, real, _answer

#: The clause of the allocator's ``ArtifactError`` for a folder it could
#: not read: the folder named, then the never-a-silent-skip sentence.
FOLDER_REFUSED = "cannot be read: the allocator does not mint"

HOLDOUT = ".factory/holdout"
HIDDEN = HOLDOUT + "/HS-77.md"
SHOWN = ".factory/specs/architecture/a.md"

_ROOT_SKIP = "the process is root: a folder's mode does not hold"


def _skip_if_root() -> None:
    if hasattr(os, "getuid") and os.getuid() == 0:
        pytest.skip(_ROOT_SKIP)


def test_tree_rels_skips_an_entry_whose_is_file_raises(tmp_path, monkeypatch):
    """ORCH-960, the direct test of the one line: an entry of a folder that
    can be listed and not entered is read past — the walk answers the
    readable tree minus the refused folder's paths, and never raises. The
    stand-in: every entry under ``.factory/holdout`` whose ``is_file`` is
    asked raises ``PermissionError``, what 3.11 to 3.13 raise on the
    entries of a folder whose search bit is taken away; 3.14 and later
    raise there no more, which is why the stand-in and not a real folder.
    RED with the raise back, on every interpreter."""
    from vsdd.state import artifacts

    hold = tmp_path / ".factory" / "holdout"
    hold.mkdir(parents=True)
    (hold / "HS-77.md").write_text(
        "---\nid: HS-77\n---\n# HS-77\n", encoding="utf-8")
    arch = tmp_path / ".factory" / "specs" / "architecture"
    arch.mkdir(parents=True)
    (arch / "a.md").write_text("# the architecture\n", encoding="utf-8")

    plain = artifacts.tree_rels(tmp_path)
    assert HIDDEN in plain and SHOWN in plain, plain

    real_is_file = Path.is_file
    border = str(tmp_path / HOLDOUT) + os.sep

    def refusing_is_file(self):
        """The entries' own ask, made to refuse under the holdout."""
        if str(self).startswith(border):
            raise PermissionError(13, "Permission denied")
        return real_is_file(self)

    monkeypatch.setattr(Path, "is_file", refusing_is_file)

    got = artifacts.tree_rels(tmp_path)
    assert got == [rel for rel in plain if not rel.startswith(HOLDOUT + "/")], \
        (got, plain)
    assert HIDDEN not in got and SHOWN in got, got


def test_tree_rels_reports_each_refused_folder_once(tmp_path, monkeypatch):
    """The read past is never silent where a caller judges: ``tree_rels``
    appends every folder whose entries it read past to the list it is
    given, once per folder, named alone and nothing inside it. RED when the
    collector's recording is taken out, on every interpreter."""
    from vsdd.state import artifacts

    hold = tmp_path / ".factory" / "holdout"
    hold.mkdir(parents=True)
    (hold / "HS-77.md").write_text("# x\n", encoding="utf-8")
    (hold / "deep").mkdir()
    (hold / "deep" / "SS-01.md").write_text("# y\n", encoding="utf-8")

    real_is_file = Path.is_file
    border = str(tmp_path / HOLDOUT) + os.sep

    def refusing_is_file(self):
        """The entries' own ask, made to refuse under the holdout: the
        folder's OWN entry still answers (only what lies inside it is
        refused, as a real 0o444 folder's entries are)."""
        if str(self).startswith(border):
            raise PermissionError(13, "Permission denied")
        return real_is_file(self)

    monkeypatch.setattr(Path, "is_file", refusing_is_file)

    folders: list[str] = []
    got = artifacts.tree_rels(tmp_path, folders)
    # every entry below the border refuses, the walk records each folder
    # ONCE, named alone: the holdout and, because the listing here still
    # descends (the real permissions are whole), the subfolder — and no
    # file's name ever stands in the list
    assert folders == [HOLDOUT, HOLDOUT + "/deep"], (folders, got)
    assert got == [], got

    again: list[str] = []
    artifacts.tree_rels(tmp_path, again)
    assert again == [HOLDOUT, HOLDOUT + "/deep"], again  # once per folder


def test_tree_rels_hears_a_real_refused_folder_without_raising(tmp_path):
    """The collector hears the folder on the quiet path too: where the
    interpreter itself swallows the entry's ask (3.14 and later), the
    entry's own ``stat`` refuses and the folder is named — the real mode
    0o444 world, no stand-in. RED with the recording out, wherever the
    process is not root."""
    _skip_if_root()
    from vsdd.state import artifacts

    hold = tmp_path / ".factory" / "holdout"
    hold.mkdir(parents=True)
    (hold / "HS-77.md").write_text("# x\n", encoding="utf-8")
    (hold / "HS-78.md").write_text("# y\n", encoding="utf-8")
    arch = tmp_path / ".factory" / "specs" / "architecture"
    arch.mkdir(parents=True)
    (arch / "a.md").write_text("# the architecture\n", encoding="utf-8")

    readable = artifacts.tree_rels(tmp_path)
    folders: list[str] = []
    os.chmod(hold, 0o444)
    try:
        got = artifacts.tree_rels(tmp_path, folders)
    finally:
        os.chmod(hold, 0o755)
    assert got == [rel for rel in readable
                   if not rel.startswith(HOLDOUT + "/")], got
    assert folders == [HOLDOUT], folders


def test_check_paths_names_a_refused_folder_for_a_whole_tree_check(tmp_path):
    """``check_paths(rels=None)`` is never silent: one ``unreadable`` error
    per folder the walk read past, the folder named alone and nothing
    inside it. A caller that checks a given scope gets no folder lines: its
    own wall decides what a refused folder means for it. RED with the
    emission out, wherever the process is not root."""
    _skip_if_root()
    from vsdd.state import artifacts

    arch = tmp_path / ".factory" / "specs" / "architecture"
    arch.mkdir(parents=True)
    (arch / "a.md").write_text("# the architecture\n", encoding="utf-8")
    hold = tmp_path / ".factory" / "holdout"
    hold.mkdir(parents=True)
    (hold / "HS-77.md").write_text("# x\n", encoding="utf-8")

    os.chmod(hold, 0o444)
    try:
        problems = artifacts.check_paths(tmp_path, None, config=None)
    finally:
        os.chmod(hold, 0o755)
    named = [(p.rel, p.code) for p in problems if p.code == "unreadable"]
    assert (HOLDOUT, "unreadable") in named, (named, problems)
    for rel, _code in named:
        assert rel == HOLDOUT, (rel, named)  # the folder alone, nothing inside

    os.chmod(hold, 0o444)
    try:
        scoped = artifacts.check_paths(
            tmp_path, [".factory/specs/architecture/a.md"], config=None)
    finally:
        os.chmod(hold, 0o755)
    assert not [p for p in scoped if p.rel == HOLDOUT], scoped


def test_validate_names_a_refused_folder_through_bin_vsdd(tmp_path):
    """C1-1 case (1), through the real ``bin/vsdd``: with the holdout at
    0o444 holding the scenario, ``vsdd validate --json`` answers exit 1 and
    names the folder — an ``unreadable`` error naming ``.factory/holdout``
    and nothing inside it — on every interpreter. The mark answered
    ``ok true`` with empty problems (the read past silent); the base's
    3.11 answered exit 2, an internal error with the hidden file's path.
    RED with the whole-tree emission out."""
    _skip_if_root()
    root, home, _run_id = _world(tmp_path)
    os.chmod(root / FOLDER, 0o444)
    try:
        code, out, err = real(root, home, "validate", "--json",
                              key=spp.caller_key(root))
    finally:
        os.chmod(root / FOLDER, 0o755)
    assert code == 1, (code, out, err)
    data = _answer(out)
    assert data["ok"] is False, data
    lines = [p for p in data["problems"] if p["code"] == "unreadable"]
    assert lines, data
    assert any(p["path"] == FOLDER and FOLDER in p["message"] and
               "HS-77" not in p["message"] for p in lines), data


def test_allocator_names_a_refused_folder_instead_of_minting(tmp_path):
    """C1-1 case (3), in process: with the contract folder at 0o444 holding
    ``BC-1.01.001.md``, ``next_id`` raises ``ArtifactError`` naming the
    folder — never a silent skip: the allocator must not mint a number the
    unreadable file already holds. The mark minted an id beside the one it
    could not see; the base's 3.11 raised a bare PermissionError. RED with
    the allocator's raise out, wherever the process is not root."""
    _skip_if_root()
    from vsdd.state import artifacts

    contracts = tmp_path / ".factory" / "specs" / "product" / "contracts" / "1.01"
    contracts.mkdir(parents=True)
    (contracts / "BC-1.01.001.md").write_text(
        "---\nid: \"BC-1.01.001\"\ntitle: Contract\nstatus: draft\n"
        "subsystem: SS-01\norigin: new\n---\n\n## Behavior\n\nIt ingests.\n",
        encoding="utf-8")

    os.chmod(contracts, 0o444)
    try:
        with pytest.raises(artifacts.ArtifactError) as exc_info:
            artifacts.next_id(tmp_path, "contract", "1.01")
    finally:
        os.chmod(contracts, 0o755)
    message = str(exc_info.value)
    assert ".factory/specs/product/contracts/1.01" in message, message
    assert FOLDER_REFUSED in message, message


def test_item_ids_name_a_refused_folder_instead_of_reading_past(tmp_path):
    """The item branch of the allocator: ``_item_ids`` raises
    ``ArtifactError`` naming a refused folder where a file of the item's
    kind could stand — the folder refused here is the domain folder itself,
    the fixed stem of the domain-spec glob. (The round's first world — the
    contract folder refused for an item of the domain's kind — is TURNED by
    the pass co-final-product-202-r2's ruling (R3), where that folder is no
    place a domain-spec file could stand and the allocator answers as if it
    were not there.) RED with the raise out, wherever the process is not
    root."""
    _skip_if_root()
    from vsdd.state import artifacts

    domain = tmp_path / ".factory" / "specs" / "product" / "domain"
    domain.mkdir(parents=True)
    (domain / "SS-01.md").write_text(
        "---\ndomain: S-01\n---\n\n# the domain\n\n## CAP-001: it ingests\n",
        encoding="utf-8")

    item = artifacts.registry().items.get("capability")
    if item is None:
        pytest.skip("no capability item in this registry")
    os.chmod(domain, 0o444)
    try:
        with pytest.raises(artifacts.ArtifactError) as exc_info:
            artifacts._item_ids(tmp_path, item)
    finally:
        os.chmod(domain, 0o755)
    message = str(exc_info.value)
    assert ".factory/specs/product/domain" in message, message
    assert FOLDER_REFUSED in message, message


def test_reference_probe_answers_absent_when_the_ask_refuses(
        tmp_path, monkeypatch):
    """ORCH-960's round-2 remainder, the direct stand-in: the reference
    probe of S-VALID answers the existence question through
    ``os.path.exists``, whose OSError reads as ABSENT — so a reference
    into a folder that can be listed and not entered is a
    ``dangling_reference`` on every interpreter, the answer 3.14 gives.
    RED where the probe asks ``Path.exists`` itself: the stand-in's
    PermissionError then rises out of ``check_text``."""
    from vsdd.state import artifacts

    arch = tmp_path / ".factory" / "specs" / "architecture"
    arch.mkdir(parents=True)
    (arch / "toolchain.toml").write_text("[flags]\n", encoding="utf-8")
    contracts = tmp_path / ".factory" / "specs" / "product" / "contracts" / "1.01"
    contracts.mkdir(parents=True)
    body = (
        "---\nid: \"BC-1.01.001\"\ntitle: Contract\nstatus: draft\n"
        "subsystem: SS-01\norigin: new\n---\n\n## Behavior\n\nIt ingests.\n")
    (contracts / "BC-1.01.001.md").write_text(body, encoding="utf-8")

    real_exists = Path.exists
    target = str(arch / "SS-01.md")

    def refusing_exists(self, *a, **k):
        """The probe's ask on 3.11 to 3.13: the folder cannot be entered."""
        if str(self) == target:
            raise PermissionError(13, "Permission denied")
        return real_exists(self, *a, **k)

    monkeypatch.setattr(Path, "exists", refusing_exists)

    problems = artifacts.check_text(
        ".factory/specs/product/contracts/1.01/BC-1.01.001.md",
        body,
        config=None,
        references=tmp_path,
        root=tmp_path,
    )
    dangling = [p for p in problems if p.code == "dangling_reference"]
    assert dangling, [(p.code, p.rel, p.message) for p in problems]
    assert any("SS-01" in p.message for p in dangling), problems
    others = [p.message for p in problems if p.code != "dangling_reference"]
    assert all("Permission" not in n for n in others), problems


def test_tree_problems_name_a_refused_folder_in_any_order(tmp_path):
    """C1-1 part (1), the pass co-final-product-202-r2's ruling (R1): the
    whole tree is judged by what it holds, not by its order. Beside two
    analysis folders whose names begin alike (``auth``, ``auth-service``:
    the string order of the paths and the walk's own order part ways), both
    ``tree_problems(root, None)`` and ``tree_problems(root,
    tree_rels(root))`` name the holdout — the comparison
    ``sorted(rels) == tree`` held the walk's list against a re-sorted one
    and dropped the error, on every interpreter. RED with the comparison
    back to the two orders."""
    _skip_if_root()
    from vsdd.state import artifacts

    hold = tmp_path / ".factory" / "holdout"
    hold.mkdir(parents=True)
    (hold / "HS-77.md").write_text("# x\n", encoding="utf-8")
    analysis = tmp_path / ".factory" / "analysis"
    (analysis / "auth").mkdir(parents=True)
    (analysis / "auth" / "a.md").write_text(
        "# the analysis\n", encoding="utf-8")
    (analysis / "auth-service").mkdir()
    (analysis / "auth-service" / "b.md").write_text("# more\n", encoding="utf-8")

    os.chmod(hold, 0o444)
    try:
        folders: list[str] = []
        walk = artifacts.tree_rels(tmp_path, folders)
        whole = artifacts.tree_problems(tmp_path, None, config=None)
        given = artifacts.tree_problems(tmp_path, walk, config=None)
    finally:
        os.chmod(hold, 0o755)
    assert folders == [HOLDOUT], folders
    for problems in (whole, given):
        named = [(p.rel, p.code) for p in problems if p.code == "unreadable"]
        assert named == [(HOLDOUT, "unreadable")], (named, problems)


def test_validate_names_a_refused_folder_beside_alike_names(tmp_path):
    """C1-1 part (1) through the real ``bin/vsdd``, the report's world w6:
    with the analysis scopes ``auth`` and ``auth-service`` beside the
    holdout at 0o444, ``vsdd validate --json`` answers exit 1 with one
    ``unreadable`` error naming ``.factory/holdout`` and nothing inside it —
    where the whole tree was told by an order, and the tree this pass
    started from answered ``ok true`` with empty problems under 3.11 and
    3.14 both. RED with the comparison back to the two orders."""
    _skip_if_root()
    root, home, _run_id = _world(tmp_path)
    analysis = root / ".factory" / "analysis"
    (analysis / "auth").mkdir(parents=True, exist_ok=True)
    (analysis / "auth" / "a.md").write_text("# the analysis\n", encoding="utf-8")
    (analysis / "auth-service").mkdir(exist_ok=True)
    (analysis / "auth-service" / "b.md").write_text("# more\n", encoding="utf-8")
    os.chmod(root / FOLDER, 0o444)
    try:
        code, out, err = real(root, home, "validate", "--json",
                              key=spp.caller_key(root))
    finally:
        os.chmod(root / FOLDER, 0o755)
    assert code == 1, (code, out, err)
    data = _answer(out)
    assert data["ok"] is False, data
    lines = [p for p in data["problems"] if p["code"] == "unreadable"]
    assert lines, data
    for line in lines:
        assert line["path"] == FOLDER, (line, data)  # the folder alone
    assert any(FOLDER in line["message"] and "HS-77" not in line["message"]
               for line in lines), data


def test_allocator_answers_a_refused_folder_outside_the_kind(tmp_path):
    """C2-2, the pass's ruling (R3): the allocator's refusal is as wide as
    its reason. With the holdout at 0o444 beside a READABLE contract
    folder, ``next_id`` answers the next number — ``BC-1.01.001`` is the
    only contract the tree holds, so the answer is ``BC-1.01.002`` — where
    the tree raised for a folder under which no contract can stand. RED
    with the narrowing out (the stem test out: every refused folder raises
    again)."""
    _skip_if_root()
    from vsdd.state import artifacts

    contracts = tmp_path / ".factory" / "specs" / "product" / "contracts" / "1.01"
    contracts.mkdir(parents=True)
    (contracts / "BC-1.01.001.md").write_text(
        "---\nid: \"BC-1.01.001\"\ntitle: Contract\nstatus: draft\n"
        "subsystem: SS-01\norigin: new\n---\n\n## Behavior\n\nIt ingests.\n",
        encoding="utf-8")
    hold = tmp_path / ".factory" / "holdout"
    hold.mkdir()
    (hold / "HS-77.md").write_text("# x\n", encoding="utf-8")

    os.chmod(hold, 0o444)
    try:
        answer = artifacts.next_id(tmp_path, "contract", "1.01")
    finally:
        os.chmod(hold, 0o755)
    assert answer == "BC-1.01.002", answer


def test_item_ids_answer_a_refused_folder_outside_the_kind(tmp_path):
    """C2-2, the item branch of the same ruling (R3): ``_item_ids`` answers
    the ids the readable files hold when the refused folder is no place a
    file of the item's kind could stand. RED with the narrowing out."""
    _skip_if_root()
    from vsdd.state import artifacts

    domain = tmp_path / ".factory" / "specs" / "product" / "domain"
    domain.mkdir(parents=True)
    (domain / "SS-01.md").write_text(
        "---\ndomain: S-01\n---\n\n# the domain\n\n## CAP-001: it ingests\n",
        encoding="utf-8")
    hold = tmp_path / ".factory" / "holdout"
    hold.mkdir()
    (hold / "HS-77.md").write_text("# x\n", encoding="utf-8")

    item = artifacts.registry().items.get("capability")
    if item is None:
        pytest.skip("no capability item in this registry")
    os.chmod(hold, 0o444)
    try:
        answer = artifacts._item_ids(tmp_path, item)
    finally:
        os.chmod(hold, 0o755)
    assert "CAP-001" in answer, answer


def test_the_walk_matches_the_rglob_walk_link_for_link(tmp_path):
    """R4: the loop's answer in a tree whose every folder can be listed and
    entered is byte for byte the walk ``sorted(base.rglob("*"))`` gives —
    the same files in the same order. A link in the place of a folder, a
    link to nowhere and a link loop are read exactly as that walk reads
    them: a link is judged where it points, and the loop descends into
    real folders only. Holds on every interpreter this file runs under."""
    from vsdd.state import artifacts

    fac = tmp_path / ".factory"
    for place, text in (
        (fac / "analysis" / "auth" / "a.md", "# the analysis\n"),
        (fac / "analysis" / "auth-service" / "b.md", "# more\n"),
        (fac / "analysis" / "auth.md", "# a file beside the folders\n"),
        (fac / "specs" / "product" / "contracts" / "1.01" / "BC-1.01.001.md",
         "# a contract\n"),
        (fac / "holdout" / "deep" / "HS-77.md", "# deep\n"),
    ):
        place.parent.mkdir(parents=True, exist_ok=True)
        place.write_text(text, encoding="utf-8")
    (fac / "linked-folder").symlink_to(fac / "holdout" / "deep")
    (fac / "dangling.md").symlink_to(fac / "nowhere.md")
    (fac / "loop").symlink_to(fac)

    expected = [p.relative_to(tmp_path).as_posix()
                for p in sorted(fac.rglob("*")) if p.is_file()]
    assert expected, expected
    got = artifacts.tree_rels(tmp_path)
    assert got == expected, (got, expected)
    folders: list[str] = []
    assert artifacts.tree_rels(tmp_path, folders) == got
    assert folders == [], folders  # nothing refused in a readable tree


def test_tree_rels_names_a_folder_that_cannot_be_listed(tmp_path):
    """C2-1, the pass's ruling (R4) way (i): a folder of the state tree
    that cannot be LISTED (mode 0o000) is recorded once, named alone — the
    walk's own loop hears the listing's OSError, which ``rglob`` swallowed
    without a word on every interpreter, so the whole tree was judged
    silent pass. RED with the listing error swallowed again."""
    _skip_if_root()
    from vsdd.state import artifacts

    arch = tmp_path / ".factory" / "specs" / "architecture"
    arch.mkdir(parents=True)
    (arch / "a.md").write_text("# the architecture\n", encoding="utf-8")
    hold = tmp_path / ".factory" / "holdout"
    hold.mkdir()
    (hold / "HS-77.md").write_text("# x\n", encoding="utf-8")

    readable = artifacts.tree_rels(tmp_path)
    os.chmod(hold, 0o000)
    try:
        folders: list[str] = []
        got = artifacts.tree_rels(tmp_path, folders)
        again: list[str] = []
        artifacts.tree_rels(tmp_path, again)
    finally:
        os.chmod(hold, 0o755)
    assert got == [rel for rel in readable
                   if not rel.startswith(HOLDOUT + "/")], (got, readable)
    assert folders == [HOLDOUT], folders
    assert again == [HOLDOUT], again  # once per folder, named alone


@pytest.mark.parametrize("mode", [0o000, 0o111])
def test_validate_names_a_folder_it_cannot_list(tmp_path, mode):
    """C2-1 through the real ``bin/vsdd``, the report's worlds w2 and w3:
    with the holdout at 0o000 and at 0o111, ``vsdd validate --json``
    answers exit 1 with one ``unreadable`` error naming ``.factory/holdout``
    — where the tree this pass started from answered ``ok true`` with empty
    problems on every interpreter, and the same world readable answers
    exit 1 with three errors. A VERDICT TURNS FROM PASSED TO REFUSED.
    RED with the listing error swallowed again."""
    _skip_if_root()
    root, home, _run_id = _world(tmp_path)
    os.chmod(root / FOLDER, mode)
    try:
        code, out, err = real(root, home, "validate", "--json",
                              key=spp.caller_key(root))
    finally:
        os.chmod(root / FOLDER, 0o755)
    assert code == 1, (code, out, err)
    data = _answer(out)
    assert data["ok"] is False, data
    lines = [p for p in data["problems"] if p["code"] == "unreadable"]
    assert lines, data
    for line in lines:
        assert line["path"] == FOLDER, (line, data)  # the folder alone
    assert any(FOLDER in line["message"] for line in lines), data


def test_close_with_a_refused_scope_folder_commits_its_record(tmp_path):
    """C1-1 part (2), the pass's ruling (R2) way (i): THE 3.14 ANSWER IS
    THE ANSWER ON EVERY INTERPRETER, pinned here (green on the tree this
    pass started from and after — no line of ``state/commits.py`` moves).
    The close with a refused folder of the spec's own scope (architecture
    at 0o444: it can be listed and not entered) answers exit 1, status
    ``failed``, 'some changed files stay uncommitted', and the state
    branch's last commit is the checkpoint's own record: a state folder
    that can be listed and not entered leaves its files uncommitted, and
    the checkpoint's own record is committed."""
    _skip_if_root()
    root, home, run_id = _world(tmp_path)
    arch = root / ".factory" / "specs" / "architecture"
    os.chmod(arch, 0o444)
    try:
        code, out, err = real(root, home, "checkpoint", "spec", "--run",
                              run_id, "--outcome", "failed", "--json",
                              key=spp.caller_key(root))
    finally:
        os.chmod(arch, 0o755)
    assert code == 1, (code, out, err)
    data = _answer(out)
    assert data["status"] == "failed", data
    assert "some changed files stay uncommitted" in data["error"], data
    last = subprocess.run(
        ["git", "-C", str(root / ".factory"), "log", "--format=%s", "-1"],
        check=True, capture_output=True, text=True).stdout.strip()
    assert last == "factory: checkpoint spec", last


@pytest.mark.parametrize("mode", [0o444, 0o000])
def test_allocator_names_a_refused_story_folder_instead_of_minting(
        tmp_path, mode):
    """The pass co-final-product-202-r2's own finding C1-1: a fixed stem of
    a kind's glob is a whole folder, cut at the last ``/`` before its first
    wildcard. The story's glob (``.factory/stories/E-*/S-*.md``) and the
    epic's (``.factory/stories/E-<N>/epic.md``) cut mid-segment came out
    ``.factory/stories/E-`` — no folder — so a refused ``E-3`` was no
    relation of the stem: ``_refused_places`` dropped it and the allocator
    minted S-3.01 and E-1 over files it could not see. With
    ``.factory/stories/E-3`` refused at 0o444 and at 0o000, ``next_id``
    raises ``ArtifactError`` naming the folder, for the story and for the
    epic. RED with the cut put back to the first wildcard, wherever the
    process is not root."""
    _skip_if_root()
    from vsdd.state import artifacts

    e3 = tmp_path / ".factory" / "stories" / "E-3"
    e3.mkdir(parents=True)
    (e3 / "S-3.01.md").write_text(
        "---\nid: S-3.01\n---\n# the story\n", encoding="utf-8")
    (e3 / "epic.md").write_text(
        "---\nid: E-3\n---\n# the epic\n", encoding="utf-8")

    os.chmod(e3, mode)
    try:
        with pytest.raises(artifacts.ArtifactError) as story_exc:
            artifacts.next_id(tmp_path, "story", "3")
        with pytest.raises(artifacts.ArtifactError) as epic_exc:
            artifacts.next_id(tmp_path, "epic")
    finally:
        os.chmod(e3, 0o755)
    for exc_info in (story_exc, epic_exc):
        message = str(exc_info.value)
        assert ".factory/stories/E-3" in message, message
        assert FOLDER_REFUSED in message, message


def test_allocator_names_a_refused_ancestor_of_the_kind(tmp_path):
    """The ancestor clause of the same finding: a refused folder that is an
    ANCESTOR of a fixed stem of the kind's glob is a place a file of the
    kind could stand. With ``.factory/specs/product`` at 0o000 (the
    contract's stem ``.factory/specs/product/contracts`` lies inside it),
    ``next_id`` for the contract raises ``ArtifactError`` naming
    ``.factory/specs/product``. RED with the ancestor clause taken out,
    wherever the process is not root."""
    _skip_if_root()
    from vsdd.state import artifacts

    contracts = tmp_path / ".factory" / "specs" / "product" / "contracts" / "1.01"
    contracts.mkdir(parents=True)
    (contracts / "BC-1.01.001.md").write_text(
        "---\nid: \"BC-1.01.001\"\ntitle: Contract\nstatus: draft\n"
        "subsystem: SS-01\norigin: new\n---\n\n## Behavior\n\nIt ingests.\n",
        encoding="utf-8")

    product = tmp_path / ".factory" / "specs" / "product"
    os.chmod(product, 0o000)
    try:
        with pytest.raises(artifacts.ArtifactError) as exc_info:
            artifacts.next_id(tmp_path, "contract", "1.01")
    finally:
        os.chmod(product, 0o755)
    message = str(exc_info.value)
    assert ".factory/specs/product" in message, message
    assert FOLDER_REFUSED in message, message


def test_tree_rels_names_a_listed_but_unentered_folder_alone(tmp_path):
    """The pass co-final-product-202-r2's finding C1-2: a subfolder of a
    folder that can be listed and not entered (0o444) is not named beside
    its parent. The subfolder's own listing refuses too, and the loop
    records it only while the folder itself stands -- here its stat refuses
    with the parent's search bit gone, so the entry tail names the parent
    ONCE and nothing inside it. The folder list is ``['.factory/holdout']``
    with the holdout holding a file and ``evaluations/`` beside it. RED
    with the stat answer taken back out of the listing-error branch,
    wherever the process is not root."""
    _skip_if_root()
    from vsdd.state import artifacts

    hold = tmp_path / ".factory" / "holdout"
    hold.mkdir(parents=True)
    (hold / "HS-77.md").write_text("# x\n", encoding="utf-8")
    (hold / "evaluations" / "c1").mkdir(parents=True)
    (hold / "evaluations" / "c1" / "u-1.json").write_text(
        "{}\n", encoding="utf-8")

    readable = artifacts.tree_rels(tmp_path)
    folders: list[str] = []
    os.chmod(hold, 0o444)
    try:
        got = artifacts.tree_rels(tmp_path, folders)
    finally:
        os.chmod(hold, 0o755)
    assert got == [rel for rel in readable
                   if not rel.startswith(HOLDOUT + "/")], (got, readable)
    assert folders == [HOLDOUT], folders  # the folder alone, nothing inside


def test_validate_names_only_the_folder_when_its_insides_refuse(tmp_path):
    """The same finding through the real ``bin/vsdd``, for the main session
    and for the implementer: with the holdout at 0o444 holding the scenario
    and ``evaluations/c1/u-1.json``, ``vsdd validate --json`` exits 1 and
    names ``.factory/holdout`` alone — no name inside the refused folder
    ('evaluations' in no answer) for either caller, the walls of the pass's
    ruling (K3). RED with the stat answer taken back out of the
    listing-error branch, wherever the process is not root."""
    _skip_if_root()
    root, home, _run_id = _world(tmp_path)
    main_key = spp.caller_key(root)
    impl_key = write_marker(
        root, session_id="sess-202-implementer",
        agent_type="vsdd-factory:implementer")
    hold = root / FOLDER
    (hold / "evaluations" / "c1").mkdir(parents=True, exist_ok=True)
    (hold / "evaluations" / "c1" / "u-1.json").write_text(
        "{}\n", encoding="utf-8")
    os.chmod(hold, 0o444)
    try:
        answers = [real(root, home, "validate", "--json", key=key)
                   for key in (main_key, impl_key)]
    finally:
        os.chmod(hold, 0o755)
    for code, out, err in answers:
        assert code == 1, (code, out, err)
        data = _answer(out)
        assert data["ok"] is False, data
        lines = [p for p in data["problems"] if p["code"] == "unreadable"]
        assert lines, data
        for line in lines:
            assert line["path"] == FOLDER, (line, data)  # the folder alone
        assert any(FOLDER in line["message"] for line in lines), data
        assert "evaluations" not in out, out  # nothing inside the folder


@pytest.mark.parametrize("gone", [FileNotFoundError, NotADirectoryError])
def test_tree_rels_passes_over_a_listing_gone_between_the_asks(
        tmp_path, monkeypatch, gone):
    """The narrow branch of the loop's listing: a folder whose listing
    answers 'no such file' or 'not a directory' is GONE between its
    parent's listing and this ask — no fault, nothing recorded. Staged on
    an ``os.scandir`` stand-in that raises the error for the holdout's
    listing alone. RED with the narrow branch out: the error then reaches
    the refused-listing branch, and a folder that stands is recorded for a
    listing it never owed."""
    from vsdd.state import artifacts

    hold = tmp_path / ".factory" / "holdout"
    hold.mkdir(parents=True)
    (hold / "HS-77.md").write_text("# x\n", encoding="utf-8")
    arch = tmp_path / ".factory" / "specs" / "architecture"
    arch.mkdir(parents=True)
    (arch / "a.md").write_text("# the architecture\n", encoding="utf-8")

    real_scandir = os.scandir
    gone_folder = str(hold)

    def staged_scandir(path):
        """The holdout vanishes between the asks."""
        if str(path) == gone_folder:
            raise gone(2, "No such file or directory")
        return real_scandir(path)

    monkeypatch.setattr(os, "scandir", staged_scandir)

    folders: list[str] = []
    got = artifacts.tree_rels(tmp_path, folders)
    assert folders == [], folders  # a gone folder is no refused folder
    assert HIDDEN not in got and SHOWN in got, got


def test_tree_rels_survives_an_entry_whose_is_dir_refuses(
        tmp_path, monkeypatch):
    """The guard around the loop's own ask: an entry whose ``is_dir``
    refuses (an ``OSError``, the answer of a ``d_type``-less listing where
    the stat refuses) is judged by its stat in the tail, and the walk
    never raises — the folder whose entries it read past is recorded ONCE.
    Staged on stand-in entries whose ``is_dir`` raises under the holdout,
    with the entries' ``is_file`` made to refuse the same way. RED with the
    guard out: the ``OSError`` rises out of the walk."""
    from vsdd.state import artifacts

    hold = tmp_path / ".factory" / "holdout"
    hold.mkdir(parents=True)
    (hold / "HS-77.md").write_text("# x\n", encoding="utf-8")
    (hold / "deep").mkdir()
    (hold / "deep" / "SS-01.md").write_text("# y\n", encoding="utf-8")

    real_scandir = os.scandir
    border = str(hold) + os.sep

    class _RefusingEntry:
        """The entry's own ask, made to refuse under the holdout."""

        def __init__(self, entry):
            self._entry = entry

        @property
        def name(self):
            return self._entry.name

        @property
        def path(self):
            return self._entry.path

        def is_dir(self, follow_symlinks=True):
            if self.path.startswith(border):
                raise PermissionError(13, "the entry's own ask refuses")
            return self._entry.is_dir(follow_symlinks=follow_symlinks)

    class _Listing:
        """The listing, its entries wrapped."""

        def __init__(self, cm):
            self._cm = cm

        def __enter__(self):
            return [_RefusingEntry(e) for e in self._cm.__enter__()]

        def __exit__(self, *args):
            return self._cm.__exit__(*args)

    def staged_scandir(path):
        return _Listing(real_scandir(path))

    monkeypatch.setattr(os, "scandir", staged_scandir)

    real_is_file = Path.is_file

    def refusing_is_file(self):
        """The entries' own ask, made to refuse under the holdout."""
        if str(self).startswith(border):
            raise PermissionError(13, "Permission denied")
        return real_is_file(self)

    monkeypatch.setattr(Path, "is_file", refusing_is_file)

    folders: list[str] = []
    got = artifacts.tree_rels(tmp_path, folders)
    assert got == [], got
    assert folders == [HOLDOUT], folders  # recorded once, the folder alone


def test_tree_rels_records_listing_refused_folders_in_its_walk_order(tmp_path):
    """Two folders that cannot be LISTED are recorded in the walk's own
    order, which the listing's sort sets: the stack pops the last sibling
    pushed first, so ``.factory/holdout`` (after ``analysis`` in the sorted
    listing) is named before ``.factory/analysis``. RED with the recording
    out (the listing error swallowed again), wherever the process is not
    root."""
    _skip_if_root()
    from vsdd.state import artifacts

    analysis = tmp_path / ".factory" / "analysis"
    analysis.mkdir(parents=True)
    (analysis / "a.md").write_text("# the analysis\n", encoding="utf-8")
    hold = tmp_path / ".factory" / "holdout"
    hold.mkdir()
    (hold / "HS-77.md").write_text("# x\n", encoding="utf-8")

    readable = artifacts.tree_rels(tmp_path)
    folders: list[str] = []
    os.chmod(hold, 0o000)
    os.chmod(analysis, 0o000)
    try:
        got = artifacts.tree_rels(tmp_path, folders)
    finally:
        os.chmod(analysis, 0o755)
        os.chmod(hold, 0o755)
    assert got == [rel for rel in readable
                   if not rel.startswith((HOLDOUT + "/", ".factory/analysis/"))
                   ], (got, readable)
    assert folders == [HOLDOUT, ".factory/analysis"], folders


def test_tree_rels_sorts_a_listing_before_it_walks_on(tmp_path, monkeypatch):
    """The walk's order is the listing's SORT, not the order the file system
    hands the entries in (co-final-product-202-r2-C1-3, part 3): with
    ``os.scandir`` stood in so that ``.factory`` lists its two folders in
    reverse name order (``holdout`` before ``analysis``) and the listing of
    each of the two refuses, the folders are recorded as the sorted walk
    names them: ``.factory/holdout`` first, because the stack pops the last
    sibling pushed first. RED with the sort out (``listing =
    list(entries)``): the walk then pops ``analysis`` first. No mode is
    changed, so the test runs under every user."""
    from vsdd.state import artifacts

    analysis = tmp_path / ".factory" / "analysis"
    analysis.mkdir(parents=True)
    (analysis / "a.md").write_text("# the analysis\n", encoding="utf-8")
    hold = tmp_path / ".factory" / "holdout"
    hold.mkdir()
    (hold / "HS-77.md").write_text("# x\n", encoding="utf-8")
    real_scandir = os.scandir

    class _ReverseListing:
        def __init__(self, directory):
            self._inner = real_scandir(directory)

        def __enter__(self):
            self._inner.__enter__()
            return iter(sorted(
                self._inner, key=lambda entry: entry.name, reverse=True))

        def __exit__(self, *exc):
            return self._inner.__exit__(*exc)

    def scandir(directory):
        if Path(directory) in (analysis, hold):
            raise PermissionError(13, "Permission denied", str(directory))
        return _ReverseListing(directory)

    folders: list[str] = []
    with monkeypatch.context() as patch:
        patch.setattr(artifacts.os, "scandir", scandir)
        got = artifacts.tree_rels(tmp_path, folders)
    assert got == [], got
    assert folders == [HOLDOUT, ".factory/analysis"], folders


@pytest.mark.parametrize("mode", [0o000, 0o444])
def test_allocator_answers_a_refused_folder_the_glob_cannot_reach(
        tmp_path, mode):
    """The round co-final-product-202-r2's finding C2-1, the round
    co-final-product-275's fix: a refused folder inside a stem of the kind's
    glob that the kind's glob cannot reach below — a subfolder of
    ``.factory/specs/architecture`` where the subsystem's glob puts no file
    below a subfolder, ``holdout/evaluations`` for the holdout scenario,
    ``stories/flags`` ('flags' does not match ``E-*``), a folder below the
    contract's ``<group>`` folder, a folder below the domain — is no place a
    file of the kind could stand, and the allocator answers as the readable
    tree does. The narrowing the earlier pass confirmed, that the wider
    stem test undid. All five worlds are laid in one tree and every ask is
    read beside the other four refusals: no kind's answer leans on another
    kind's folder being readable. RED with the reach test replaced by
    ``folder.startswith(stem + '/')``, at both modes, wherever the process
    is not root."""
    _skip_if_root()
    from vsdd.state import artifacts

    architecture = tmp_path / ".factory" / "specs" / "architecture"
    (architecture / "decisions").mkdir(parents=True)
    (architecture / "SS-01.md").write_text(
        "---\nid: SS-01\ntitle: the shape\nstatus: draft\n---\n# SS-01\n",
        encoding="utf-8")
    (architecture / "decisions" / "x.md").write_text("# x\n", encoding="utf-8")
    hold = tmp_path / ".factory" / "holdout"
    (hold / "evaluations" / "c1").mkdir(parents=True)
    (hold / "HS-001.md").write_text("---\nid: HS-001\n---\n# x\n",
                                    encoding="utf-8")
    (hold / "evaluations" / "c1" / "u.json").write_text("{}\n",
                                                        encoding="utf-8")
    stories = tmp_path / ".factory" / "stories"
    (stories / "E-1").mkdir(parents=True)
    (stories / "E-1" / "epic.md").write_text("---\nid: E-1\n---\n# e\n",
                                             encoding="utf-8")
    (stories / "E-1" / "S-1.01.md").write_text("---\nid: S-1.01\n---\n# s\n",
                                               encoding="utf-8")
    (stories / "flags").mkdir()
    (stories / "flags" / "n.md").write_text("# n\n", encoding="utf-8")
    contracts = tmp_path / ".factory" / "specs" / "product" / "contracts" / "1.01"
    (contracts / "sub").mkdir(parents=True)
    (contracts / "BC-1.01.001.md").write_text(
        "---\nid: \"BC-1.01.001\"\ntitle: Contract\nstatus: draft\n"
        "subsystem: SS-01\norigin: new\n---\n\n## Behavior\n\nIt ingests.\n",
        encoding="utf-8")
    (contracts / "sub" / "z.md").write_text("# z\n", encoding="utf-8")
    domain = tmp_path / ".factory" / "specs" / "product" / "domain"
    (domain / "old").mkdir(parents=True)
    (domain / "SS-01.md").write_text(
        "---\ndomain: S-01\n---\n\n# the domain\n\n## CAP-001: it ingests\n",
        encoding="utf-8")
    (domain / "old" / "y.md").write_text("# y\n", encoding="utf-8")

    refused = (architecture / "decisions", hold / "evaluations",
               stories / "flags", contracts / "sub", domain / "old")
    for folder in refused:
        os.chmod(folder, mode)
    try:
        assert artifacts.next_id(tmp_path, "subsystem") == "SS-02"
        assert artifacts.next_id(tmp_path, "holdout-scenario") == "HS-002"
        assert artifacts.next_id(tmp_path, "epic") == "E-2"
        assert artifacts.next_id(tmp_path, "story", "1") == "S-1.02"
        assert artifacts.next_id(tmp_path, "contract", "1.01") == "BC-1.01.002"
        item = artifacts.registry().items.get("capability")
        if item is None:
            pytest.skip("no capability item in this registry")
        assert artifacts._item_ids(tmp_path, item) == ["CAP-001"]
        assert artifacts.next_id(tmp_path, "capability") == "CAP-002"
    finally:
        for folder in refused:
            os.chmod(folder, 0o755)


def test_the_double_star_clause_counts_where_the_glob_reaches():
    """The round co-final-product-275's finding C1-3: the ``**`` clause of
    ``_refused_places`` is reached by no allocator call — the one ``**``
    glob, the design-system's, has no mint, so ``next_id`` and ``_item_ids``
    never ask it — and the clause is asked directly: a refused folder below
    the design-system stem, where the glob's ``**`` can name a path, counts,
    and a refused folder beside the stem does not. RED with the clause out
    (then no folder below the stem counts, whatever its depth)."""
    from vsdd.state import artifacts

    kind = artifacts.registry().kinds.get("design-system")
    if kind is None:
        pytest.skip("no design-system kind in this registry")
    counted = artifacts._refused_places(
        [".factory/specs/ux/design-system/a/b", ".factory/specs/ux/other"],
        kind)
    assert counted == [".factory/specs/ux/design-system/a/b"], counted

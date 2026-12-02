"""The re-open packet of a stale specification fits its budget
(fix-spec-files-C1-3): the packet ``reopen_stale_spec`` builds pays its
head, sentence and choice section first and never cuts them, and fits the
changed-file lines into the bytes left of the same budget the packet
builder of ``surveys/packet.py`` uses (``packets.fit``; 11,000 bytes inside
the store's 12,000-byte packet cap), whole lines dropped from the tail, the
cut named ``(and N more)``. Before the fix a wide specification set opened
its decision's packet over the store's cap: the re-open was refused
(``over_cap``), the decision stayed approved but stale, and every
``survey story`` answered the refusal (measured on commit 26621e524:
n=100 reopened at 6,104 bytes; n=199, the widest that fits, at 11,945
bytes; n=200 refused at 12,004 bytes — the first refusing n is 200).
"""

from __future__ import annotations

import json

import pytest

from .test_survey_story_close import STORY_CYCLE, _checkpoint, _survey
from .story_ready import make_project as make_story_project
from vsdd.state.commits import flush
from vsdd.state.decisions import PACKET_CAP, decisions_list

#: The ruled size of the wide set: specification files added after the
#: approval, named as the finding's example names them.
N_MANY = 250
#: The first n the base refused (measured, see the module docstring).
N_BASE_FIRST_REFUSED = 200
_HEAD = (
    "# spec\n\nThe approved specification reads stale: what it approved has "
    "changed since the approval.\n\n## What is decided\n\nApprove the "
    "specification again, or revise.\n\n"
)
_SECTION = "## The files changed since the approval\n\n"


def _name(i: int) -> str:
    return f"product/behavioral-contracts/BC-{i:03d}.{i:03d}-contract-name.md"


def _stale_with_files(root, n: int) -> None:
    """The approved specification, its decision made stale by hand, and n
    untracked specification files added after the approval."""
    code, data, err = _survey(root)
    run_id = data["run_id"]
    _checkpoint(root, run_id)
    flush(root, "commit the approved specification")
    path = root / ".factory" / "cycles" / STORY_CYCLE / "decisions" / "spec.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    record["digest"] = "0" * 16
    path.write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    flush(root, "the stale digest, committed")
    contracts = root / ".factory" / "specs" / "product" / "behavioral-contracts"
    contracts.mkdir(parents=True, exist_ok=True)
    for i in range(n):
        (contracts / f"BC-{i:03d}.{i:03d}-contract-name.md").write_text(
            f"# contract {i}\n", encoding="utf-8"
        )


def _reopened(root):
    """One re-opening survey, and the packet it left."""
    code, data, err = _survey(root)
    packet = (
        root / ".factory" / "cycles" / STORY_CYCLE / "decisions" / "spec.md"
    ).read_text(encoding="utf-8")
    return code, data, packet


@pytest.fixture(scope="module")
def cut_project(tmp_path_factory):
    """A project whose re-open packet is cut: N_MANY files added after the
    approval. Read-only once built; the tests only read it."""
    root = make_story_project(tmp_path_factory.mktemp("reopen-wide"))
    _stale_with_files(root, N_MANY)
    code, data, packet = _reopened(root)
    return {"root": root, "code": code, "data": data, "packet": packet}


def test_many_files_reopen_within_budget(cut_project):
    """(a) 250 specification files added after the approval: the survey
    answers "is open again", spec.md is at most the store's packet cap, its
    list ends with "(and N more)" with N the number not shown, shown plus N
    is 250, the lines shown are the first names in the tool's order, the
    sentence that says how to see the rest is there, and the record is
    open."""
    data, packet = cut_project["data"], cut_project["packet"]
    assert cut_project["code"] == 1
    assert "is open again" in data["error"]
    assert len(packet.encode("utf-8")) <= PACKET_CAP
    section = packet.split(_SECTION, 1)[1]
    shown = [line for line in section.splitlines() if line.startswith("- ")]
    assert 0 < len(shown) < N_MANY  # a cut happened
    hidden = N_MANY - len(shown)
    assert f"(and {hidden} more)" in section  # the cut is named
    # The lines shown are the first names in the tool's order: sorted, cut
    # from the tail only.
    assert shown[0] == f"- {_name(0)}"
    assert shown[1] == f"- {_name(1)}"
    assert shown[-1] == f"- {_name(len(shown) - 1)}"
    # How to see the rest: no command of the tool lists the changed
    # specification files, so the sentence gives the count only.
    assert f"{N_MANY} specification files changed since the approval in all." in section
    reopened = decisions_list(cut_project["root"], kind="spec")
    assert reopened[-1][1]["status"] == "open"


def test_head_and_choice_are_whole_in_the_cut_packet(cut_project):
    """(d) the head, the sentence and the section "What is decided" are
    whole in the cut packet — paid first, never cut."""
    assert cut_project["packet"].startswith(_HEAD)


def test_the_base_first_refused_n_reopens(tmp_path):
    """(b) the first n the base refused (200, measured on 26621e524) now
    reopens, and its packet stays inside the store's cap."""
    root = make_story_project(tmp_path)
    _stale_with_files(root, N_BASE_FIRST_REFUSED)
    code, data, packet = _reopened(root)
    assert code == 1
    assert "is open again" in data["error"]
    assert len(packet.encode("utf-8")) <= PACKET_CAP
    assert decisions_list(root, kind="spec")[-1][1]["status"] == "open"


def test_small_list_lists_every_name_uncut(tmp_path):
    """(c) n=100: no cut, no "(and " line, every name listed — and the
    packet is byte for byte what the uncut construction of the base
    wrote."""
    root = make_story_project(tmp_path)
    _stale_with_files(root, 100)
    code, data, packet = _reopened(root)
    assert code == 1
    assert "is open again" in data["error"]
    assert "(and " not in packet
    expected = _HEAD + _SECTION + "\n".join(f"- {_name(i)}" for i in range(100)) + "\n"
    assert packet == expected


def test_second_survey_does_not_open_it_again(tmp_path):
    """(e) a second survey does not open the decision again — as
    test_reopen holds for the small case."""
    root = make_story_project(tmp_path)
    _stale_with_files(root, 1)
    code, data, packet = _reopened(root)
    assert "is open again" in data["error"]
    before = len(decisions_list(root, kind="spec"))
    code, data, err = _survey(root)
    assert code == 1
    assert len(decisions_list(root, kind="spec")) == before
    assert decisions_list(root, kind="spec")[-1][1]["status"] == "open"


def test_long_name_is_clipped_by_the_fit(tmp_path, monkeypatch):
    """A name longer than the line cap of ``packets._clip`` is clipped by
    the fit: the person reads the line's first 1,200 characters, then
    " …" — the cut named — never the whole name. A real project-relative
    name that long cannot exist on macOS (the absolute path passes the
    1,024-byte PATH_MAX long before 1,200 characters), so the changed set
    is named by hand and the same packet builder runs."""
    root = make_story_project(tmp_path)
    _stale_with_files(root, 0)
    from vsdd.state.surveys import settle as settle_rows

    rel = "product/" + "a" * 1_200 + "/BC-000.000-contract-name.md"
    assert len(rel) > 1_200  # over the line cap
    monkeypatch.setattr(settle_rows, "_changed_since", lambda _root, _cycle: [rel])
    code, data, packet = _reopened(root)
    assert code == 1
    assert "is open again" in data["error"]
    assert "- " + rel not in packet  # the whole name is not there
    assert ("- " + rel)[:1_200] + " …" in packet  # the line, clipped, named
    assert "(and " not in packet  # one line: the list itself is not cut


def test_no_tracked_file_changed_line_stands(tmp_path):
    """With no specification file changed the packet keeps the one
    "(no tracked file changed)" line, uncut (test_reopen's small case)."""
    root = make_story_project(tmp_path)
    _stale_with_files(root, 0)
    code, data, packet = _reopened(root)
    assert "- (no tracked file changed)" in packet
    assert packet == _HEAD + _SECTION + "- (no tracked file changed)\n"

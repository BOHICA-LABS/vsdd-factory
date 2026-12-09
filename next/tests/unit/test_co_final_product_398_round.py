"""The close-out's last round on a typed decision's answer beside a request
file that is no UTF-8 text (ORCH-1878).

ORCH-1878: a request file that is no UTF-8 text is the request store's own
fault, named with the file, read where a request that does not parse is
read — so the settle's sync goes on past it as it goes past a request that
does not parse, the typed call answers the settle's own sentence, the
settlement's record is committed by the call, and ``vsdd status`` names the
damaged file. Measured on the base 106ab755 through the hook entry (the
fork's play, U/.check/co-final-product-356-report): the unreadable file
answered exit 10 with ``The decision store failed`` and the remedy
``Type the command again`` while the decision's record read ``rejected`` and
nothing was committed; the play's other six faults answered exit 0 with the
record committed, and they stay that way.

The first case asks the request reader itself, in process, on files of its
own; the second goes through the hook entry and the third runs the real
``bin/vsdd``, each on a project of the landed builders; no case starts a
session and none reaches a network.
"""

from __future__ import annotations

import json

from .test_flags_approve_decide import _run_bin


# ---------------------------------------------------------------- ORCH-1878


def test_a_request_file_that_is_no_utf8_is_the_store_s_own_fault(tmp_path):
    """The reader's own fault, named with the file: ``_read_path`` of a
    request file that holds a byte that is no UTF-8 raises the store's own
    ``corrupt`` error whose text names the file — the same fault a file that
    does not parse raises — and a list of the store stops at it, never
    skipping it. Beside these, the worlds that read as on the base keep
    their answers: a request file that is a folder is the store's fault by
    its own name, and a dangling link reads as absent."""
    from vsdd.state.requests import _read_path, requests_list
    from vsdd.state.store import StoreCorrupt

    bad = tmp_path / "proj" / ".factory" / "requests"
    bad.mkdir(parents=True)
    (bad / "CR-904.md").write_bytes(b"---\nid: CR-904\ntitle: \xff\xfe\n---\n")
    try:
        _read_path(bad / "CR-904.md")
        raise AssertionError("the unreadable file read as nothing")
    except StoreCorrupt as exc:
        assert "CR-904.md" in str(exc), exc
    try:
        requests_list(str(tmp_path / "proj"))
        raise AssertionError("the list skipped the unreadable file")
    except StoreCorrupt as exc:
        assert "CR-904.md" in str(exc), exc

    folder = tmp_path / "second" / ".factory" / "requests"
    (folder / "CR-903.md").mkdir(parents=True)
    try:
        _read_path(folder / "CR-903.md")
        raise AssertionError("the folder read as a request")
    except StoreCorrupt as exc:
        assert "CR-903.md" in str(exc), exc

    link = folder / "CR-905.md"
    link.symlink_to("nowhere.md")
    assert _read_path(link) is None


def test_a_typed_decision_beside_a_request_file_that_is_no_utf8_is_answered_and_committed(tmp_path):
    """The typed road of the finding's measure: with a request file that
    holds a byte that is no UTF-8, the typed ``blocked.<s> descope`` answers
    the settle's own sentence — exit 0, no store-fault answer and no remedy
    that types a settled decision again — and the call commits the
    settlement's record; the decision's record reads its new status. The
    request reader's fault is taken by the settle's sync as the unparsed
    request's is (D3: the record stands, the request follows)."""
    from tests.hooks.test_rules_order_decisions import call
    from tests.unit import wave_project
    from tests.unit.gate_project import STORY
    from vsdd.state.decisions import BLOCKED_REASONS, decision_open, decision_read
    from vsdd.state.gitrun import git

    ns = wave_project.make(tmp_path / "w", [STORY, "S-9.02", "S-9.03"],
                           deps={"S-9.02": [STORY], "S-9.03": [STORY]})
    base = ns.root / ".factory"
    wave_project._story_file(ns.root, "S-41.01", cycle=ns.cycle, deps=[STORY])
    decision_open(ns.root, cycle=ns.cycle, kind="blocked",
                  packet="# blocked\n\nStuck.\n", subject=STORY,
                  reason=BLOCKED_REASONS[0])
    requests = base / "requests"
    requests.mkdir(parents=True, exist_ok=True)
    (requests / "CR-904.md").write_bytes(b"---\nid: CR-904\ntitle: \xff\xfe\n---\n")

    def porcelain():
        return sorted(git(base, "status", "--porcelain", check=True,
                          timeout=30).splitlines())

    head0 = git(base, "rev-parse", "HEAD", check=True, timeout=10).strip()
    code, err, _rendered = call(str(ns.root), f"blocked.{STORY} descope -- not wanted")
    assert code == 0, err
    assert "The decision store failed" not in err, err
    assert "Type the command again with the line above in mind" not in err, err
    record = decision_read(ns.root, f"blocked.{STORY}")
    assert record["status"] == "rejected", record
    head1 = git(base, "rev-parse", "HEAD", check=True, timeout=10).strip()
    committed = [] if head1 == head0 else sorted(
        one for one in git(base, "diff", "--name-only", head0, head1, check=True,
                           timeout=30).splitlines() if one)
    assert any(f"decisions/blocked.{STORY}.json" in one for one in committed), committed
    after = porcelain()
    assert not [one for one in after if f"decisions/blocked.{STORY}" in one], after


def test_status_names_a_request_file_that_is_no_utf8(tmp_path):
    """``vsdd status`` names the damaged request file: the unreadable
    request store is one of the status's problems, and the problem whose
    code is ``unreadable`` carries the file's own name. The damaged file is
    committed into the state repository first: the tree is clean, so no
    untracked-file problem names it and the reader's own answer is what the
    status reports — the file on the mark, the folder alone on the base
    (measured by the confirm on the last mark against the base)."""
    from tests.unit import wave_project
    from tests.unit.gate_project import STORY
    from vsdd.state.gitrun import git

    ns = wave_project.make(tmp_path / "w", [STORY])
    base = ns.root / ".factory"
    requests = base / "requests"
    requests.mkdir(parents=True, exist_ok=True)
    (requests / "CR-904.md").write_bytes(b"---\nid: CR-904\ntitle: \xff\xfe\n---\n")
    who = ["-c", "user.name=the round's test",
           "-c", "user.email=round@test.invalid"]
    git(base, *who, "add", "-A", timeout=30)
    git(base, *who, "commit", "-m", "the damaged request file", timeout=30)
    proc = _run_bin(ns.root, "status", "--json")
    data = json.loads(proc.stdout) if proc.stdout.strip() else {}
    problems = data.get("problems") or []
    unreadable = " ".join(str(one.get("text", "")) for one in problems
                          if isinstance(one, dict) and one.get("code") == "unreadable")
    assert "CR-904.md: cannot be read" in unreadable, json.dumps(problems, default=str)

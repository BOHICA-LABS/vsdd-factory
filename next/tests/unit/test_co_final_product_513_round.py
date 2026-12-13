"""ORCH-311, part (a): the spike's finding file is unique to the project and
the entry, and the record and the close refuse another entry's file.

The base measured (b2928800, 2026-12-13): two projects' first spikes are both
SP-001 and the method named one path for every project
(`/tmp/vsdd-spike-finding-<ledger id>.json`), so one project's record command
read what another project's runner had written. The ruling of 2026-12-04, its
part (a): `vsdd spike open` answers `finding_file`, the record and the close
refuse a `--json-file` of the product's own finding form that is not this
entry's, and the method's step 4 sends the runner to the reply's path. Every
play here goes through the real command, as the landed spikes' support opens
and records; the finding files themselves are written under the test's own
directory, their names the reply's — the record reads the file it is handed.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.unit import _repo
from tests.unit import test_registers_spikes_support as sup
from tests.unit.test_registers_spikes_support import promised_registry  # noqa: F401
from vsdd.state import spikes

pytestmark = pytest.mark.usefixtures("promised_registry")

QUESTION_A = "Does the fold hold in project A?"
QUESTION_B = "Does the linker of project B accept the section?"


def _finding(ledger_id: str, question: str, answer: str) -> dict:
    return sup.finding(question, answer=answer, ledger_id=ledger_id)


def _open(root, question: str, agent: str = "a-runner"):
    code, reply, _run_id = sup.open_step(root, question, agent_id=agent)
    assert code == 0 and reply["state"] == "opened", reply
    return reply


def _write_finding(path, ledger_id: str, question: str, answer: str) -> None:
    path.write_text(json.dumps(_finding(ledger_id, question, answer)), encoding="utf-8")


def _record(root, ledger_id: str, path, agent: str = "a-runner"):
    return sup.spike(root, "spike", "record", "--id", ledger_id,
                     "--json-file", str(path), "--json",
                     environ=sup.marker_for(root, agent_id=agent))


def _named_worktree(root, name):
    from tests.unit._repo import _git
    from vsdd.state import gitrun

    head = gitrun.git(root, "rev-parse", "develop").strip()
    _git(root, "worktree", "add", "-q", "-b", f"spike/{name}",
         str(root / ".worktrees" / f"spike-{name}"), head)
    return root / ".worktrees" / f"spike-{name}"


def _open_named(root, name, *, agent: str = "a-runner"):
    run = sup.open_run(root, request="The mission")
    code, reply = sup.spike(root, "spike", "open", "--run", run["id"],
                            "--name", name, "--json",
                            environ=sup.marker_for(root, agent_id=agent))
    assert code == 0 and reply["state"] == "opened", reply
    return reply


def test_two_projects_print_two_finding_files(tmp_path):
    """Two projects' first spikes answer two different `finding_file` paths,
    each the one home's own answer for its project and entry; the reopen and
    the cached answers carry the same path again."""
    a = _repo.make_project(tmp_path / "a")
    b = _repo.make_project(tmp_path / "b")
    reply_a = _open(a, QUESTION_A)
    reply_b = _open(b, QUESTION_B)
    assert reply_a["ledger_id"] == "SP-001" and reply_b["ledger_id"] == "SP-001"
    assert "finding_file" in reply_a, reply_a
    path_a = reply_a["finding_file"]
    path_b = reply_b["finding_file"]
    assert path_a != path_b, "two projects share one finding file path"
    # The form the method teaches: /tmp/vsdd-spike-finding-<project>-<id>.json
    for path in (path_a, path_b):
        assert path.startswith("/tmp/vsdd-spike-finding-"), path
        assert path.endswith(".json"), path
        stem = path[len("/tmp/vsdd-spike-finding-"):-len(".json")]
        digest, ident = stem.split("-", 1)
        assert len(digest) == 8 and all(c in "0123456789abcdef" for c in digest), path
        assert ident == "SP-001", path
    assert path_a == spikes.finding_file_of(a, "SP-001")
    assert path_b == spikes.finding_file_of(b, "SP-001")
    # The same agent's second open of the same open entry: the reply too.
    code, again = sup.spike(a, "spike", "open", "--run", _run_of(reply_a),
                            "--step", "story/S-9.01/implement.1", "--json",
                            environ=sup.marker_for(a))
    assert code == 0 and again["state"] == "opened", again
    assert again["finding_file"] == path_a


def _run_of(reply) -> str:
    return reply["entry"]["run"]


def test_record_takes_its_own_file_and_refuses_another_projects(tmp_path):
    """Each project's record answers `recorded` from its own finding file;
    the record of a file at the other project's path, and of the old fixed
    name, is refused `wrong_file` with the path to write."""
    a = _repo.make_project(tmp_path / "a")
    b = _repo.make_project(tmp_path / "b")
    reply_a = _open(a, QUESTION_A)
    reply_b = _open(b, QUESTION_B)
    path_a = reply_a["finding_file"]
    path_b = reply_b["finding_file"]
    (tmp_path / "a-finding").mkdir()
    (tmp_path / "b-finding").mkdir()
    own_a = tmp_path / "a-finding" / path_a.rsplit("/", 1)[-1]
    own_b = tmp_path / "b-finding" / path_b.rsplit("/", 1)[-1]
    at_b_path = tmp_path / "b-finding" / path_b.rsplit("/", 1)[-1]
    # Project A's record of the file project B's runner wrote: the same
    # ledger id, B's question and B's answer.
    _write_finding(at_b_path, reply_b["ledger_id"], QUESTION_B, "the answer of project B")
    code, refused = _record(a, reply_a["ledger_id"], at_b_path)
    assert code == 1 and refused["state"] == "refused", refused
    assert refused["reason"] == "wrong_file", refused
    assert path_a in refused["error"], refused
    # The old fixed name of the method before the cure: of the finding form,
    # and not this entry's.
    fixed_dir = tmp_path / "stands-for-the-old-fixed-path"
    fixed_dir.mkdir()
    fixed = fixed_dir / "vsdd-spike-finding-SP-001.json"
    _write_finding(fixed, reply_b["ledger_id"], QUESTION_B, "the answer of project B")
    code2, refused2 = _record(a, reply_a["ledger_id"], fixed)
    assert code2 == 1 and refused2["state"] == "refused", refused2
    assert refused2["reason"] == "wrong_file", refused2
    # Each project's own file records with its own answer.
    _write_finding(own_a, reply_a["ledger_id"], QUESTION_A, "the answer of project A")
    code3, recorded_a = _record(a, reply_a["ledger_id"], own_a)
    assert code3 == 0 and recorded_a["state"] == "recorded", recorded_a
    assert recorded_a["finding"]["answer"] == "the answer of project A"
    _write_finding(own_b, reply_b["ledger_id"], QUESTION_B, "the answer of project B")
    code4, recorded_b = _record(b, reply_b["ledger_id"], own_b)
    assert code4 == 0 and recorded_b["state"] == "recorded", recorded_b
    assert recorded_b["finding"]["answer"] == "the answer of project B"


def test_named_close_takes_its_own_file_and_refuses_another(tmp_path):
    """A named spike's close is held to the same: the open reply carries the
    finding file, a close of another entry's finding-form file is refused
    `wrong_file`, and the close of the reply's own path closes."""
    root = _repo.make_project(tmp_path)
    _named_worktree(root, "polite")
    reply = _open_named(root, "polite")
    assert "finding_file" in reply, reply
    path = reply["finding_file"]
    assert path == spikes.finding_file_of(root, reply["entry"]["id"])
    close_dir = tmp_path / "close"
    close_dir.mkdir()
    final = close_dir / path.rsplit("/", 1)[-1]
    _write_finding(final, reply["entry"]["id"], "The mission", "done with it")
    # A file of the product's finding form that is another entry's — the
    # ledger id the same, another project's digest and answer: refused.
    stranger = close_dir / f"vsdd-spike-finding-0123abcd-{reply['entry']['id']}.json"
    _write_finding(stranger, reply["entry"]["id"], "The mission",
                   "another entry's answer")
    code_s, refused = sup.spike(root, "spike", "close", "--name", "polite",
                                "--json-file", str(stranger), "--json",
                                environ=sup.marker_for(root))
    assert code_s == 1 and refused["state"] == "refused", refused
    assert refused["reason"] == "wrong_file", refused
    assert path in refused["error"], refused
    code_c, closed = sup.spike(root, "spike", "close", "--name", "polite",
                               "--json-file", str(final), "--json",
                               environ=sup.marker_for(root))
    assert code_c == 0 and closed["state"] == "closed", closed


def test_records_from_any_other_name_keep_their_answers(tmp_path):
    """The twins: a record from a file of another name answers as on the
    base, and the declared-id refusal of an honest file stands."""
    root = _repo.make_project(tmp_path)
    reply = _open(root, QUESTION_A)
    plain = tmp_path / "finding.json"
    _write_finding(plain, reply["ledger_id"], QUESTION_A, "it holds")
    code, recorded = _record(root, reply["ledger_id"], plain)
    assert code == 0 and recorded["state"] == "recorded", recorded
    # A file that declares another ledger id: `id_mismatch`, as before.
    other_root = _repo.make_project(tmp_path / "other")
    other = _open(other_root, QUESTION_B)
    mislabelled = tmp_path / "mislabelled.json"
    _write_finding(mislabelled, "SP-002", QUESTION_B, "an answer under another id")
    code2, refused = _record(other_root, other["ledger_id"], mislabelled)
    assert code2 == 1 and refused["state"] == "refused", refused
    assert refused["reason"] == "id_mismatch", refused


def test_attached_reply_names_the_first_opens_finding_file(tmp_path):
    """The attached leg: a named spike's second opener answers `attached` and
    carries the first open's `finding_file` — the one home's path for the
    entry — and a close from a file of that name, typed by the second caller,
    closes (the workflows' close session meets exactly this: it types the
    opening first, and the method's step 5 sends it to the reply's path)."""
    root = _repo.make_project(tmp_path)
    _named_worktree(root, "double")
    first = _open_named(root, "double")
    run = sup.open_run(root, request="The mission")
    code, attached = sup.spike(root, "spike", "open", "--run", run["id"],
                               "--name", "double", "--json",
                               environ=sup.marker_for(root, agent_id="a-second"))
    assert code == 0 and attached["state"] == "attached", attached
    assert "finding_file" in attached, attached
    assert attached["finding_file"] == first["finding_file"]
    assert attached["finding_file"] == spikes.finding_file_of(
        root, attached["ledger_id"])
    # The second caller writes the final finding under the reply's file name,
    # and the close of a file of that name closes.
    final = tmp_path / Path(attached["finding_file"]).name
    final.write_text(
        json.dumps(_finding(attached["ledger_id"], "The mission", "done with it")),
        encoding="utf-8")
    code2, closed = sup.spike(root, "spike", "close", "--name", "double",
                              "--json-file", str(final),
                              "--json",
                              environ=sup.marker_for(root, agent_id="a-second"))
    assert code2 == 0 and closed["state"] == "closed", closed


def test_cached_reply_names_the_cached_ledgers_finding_file(tmp_path):
    """The cached leg: the same question asked again in the unit answers
    `cached` with the earlier ledger id and no entry, and the reply carries
    `finding_file` for that cached ledger id (the method's step 2 sends the
    runner back with the earlier finding, which nothing rewrites)."""
    root = _repo.make_project(tmp_path)
    code, reply, _ = sup.open_step(root)
    assert code == 0 and reply["state"] == "opened", reply
    entry = reply["entry"]
    finding_path = tmp_path / "f.json"
    finding_path.write_text(
        json.dumps(sup.finding(entry["question"], ledger_id=entry["id"])),
        encoding="utf-8")
    sup.spike(root, "spike", "record", "--id", entry["id"],
              "--json-file", str(finding_path), "--json",
              environ=sup.marker_for(root))
    code2, again, _ = sup.open_step(root)
    assert code2 == 0 and again["state"] == "cached", again
    assert again["ledger_id"] == entry["id"]
    assert again["entry"] is None
    assert "finding_file" in again, again
    assert again["finding_file"] == spikes.finding_file_of(
        root, again["ledger_id"])


def test_finding_file_holds_under_both_spellings_of_the_root(tmp_path):
    """The spelling guard: an entry opened under one spelling of the project's
    root records from the reply's own file under the other — link then real,
    real then link, and a named close spelled through the link — and the open
    prints one path under both spellings (on macOS every path under /tmp and
    /var is a link)."""
    root = _repo.make_project(tmp_path)
    link = tmp_path / "root-link"
    try:
        link.symlink_to(root, target_is_directory=True)
    except OSError:
        pytest.skip("a filesystem without symlinks keeps the other proofs")

    def write_at(path, ledger_id: str, question: str) -> str:
        own = tmp_path / Path(path).name
        own.write_text(json.dumps(_finding(ledger_id, question, "it holds")),
                       encoding="utf-8")
        return str(own)

    # Opened through the link, reopened through the real spelling: one path.
    run_id, key = sup.prepare(root, QUESTION_A)
    code, opened = sup.spike(link, "spike", "open", "--run", run_id, "--step", key,
                             "--json",
                             environ=sup.marker_for(root, agent_id="a-runner",
                                                    cwd=link))
    assert code == 0 and opened["state"] == "opened", opened
    mine = opened["finding_file"]
    assert mine == spikes.finding_file_of(root, opened["ledger_id"])
    code2, reopened = sup.spike(root, "spike", "open", "--run", run_id,
                                "--step", key, "--json",
                                environ=sup.marker_for(root, agent_id="a-runner"))
    assert code2 == 0 and reopened["state"] == "opened", reopened
    assert reopened["finding_file"] == mine
    # Recorded through the real spelling, from the reply's own name.
    mine_file = write_at(mine, opened["ledger_id"], QUESTION_A)
    code3, recorded = sup.spike(root, "spike", "record", "--id", opened["ledger_id"],
                                "--json-file", mine_file, "--json",
                                environ=sup.marker_for(root))
    assert code3 == 0 and recorded["state"] == "recorded", recorded
    # Opened through the real spelling, recorded through the link.
    code4, second, _r = sup.open_step(root, "Second spelling question",
                                      key="story/S-9.01/implement.2",
                                      agent_id="a-second")
    assert code4 == 0 and second["state"] == "opened", second
    theirs = second["finding_file"]
    assert theirs == spikes.finding_file_of(root, second["ledger_id"])
    theirs_file = write_at(theirs, second["ledger_id"], "Second spelling question")
    code5, recorded2 = sup.spike(link, "spike", "record", "--id",
                                 second["ledger_id"], "--json-file", theirs_file,
                                 "--json",
                                 environ=sup.marker_for(root, agent_id="a-second",
                                                        cwd=link))
    assert code5 == 0 and recorded2["state"] == "recorded", recorded2
    # A named spike opened through the real spelling, closed through the link.
    _named_worktree(root, "spelled")
    named = _open_named(root, "spelled")
    final = named["finding_file"]
    final_file = write_at(final, named["entry"]["id"], "The mission")
    code6, closed = sup.spike(link, "spike", "close", "--name", "spelled",
                              "--json-file", final_file, "--json",
                              environ=sup.marker_for(root, agent_id="a-third",
                                                     cwd=link))
    assert code6 == 0 and closed["state"] == "closed", closed

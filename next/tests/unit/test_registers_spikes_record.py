"""``spike record``: the flush-visible completion and the refusals (plan 7, ``rec``)."""

from __future__ import annotations

import json

import pytest

from tests.unit import _repo
from tests.unit import test_registers_spikes_support as sup
from tests.unit.test_registers_spikes_support import promised_registry  # noqa: F401
from vsdd.schema import validate
from vsdd.state import commits, spikes

pytestmark = pytest.mark.usefixtures("promised_registry")


ENTRY_KEYS = {
    "id", "name", "question", "asker", "asker_type", "read_deny", "agent", "run",
    "ref", "opened", "minutes", "verdict", "method", "answer", "evidence",
    "artifacts", "follow_up", "confidence", "recorded", "worktree", "branch",
    "question_hash", "sessions", "path",
}


def test_reply_shape(tmp_path):
    """3.1's table, recorded row: ``finding`` validates against the shipped
    ``spike-finding`` schema; ``entry`` the object."""
    root = _repo.make_project(tmp_path)
    code, reply, run_id = sup.open_step(root)
    entry = reply["entry"]
    path = tmp_path / "f.json"
    path.write_text(json.dumps(sup.finding(entry["question"], ledger_id=entry["id"])))
    code_r, recorded = sup.spike(root, "spike", "record", "--id", entry["id"],
                                 "--json-file", str(path), "--json",
                                 environ=sup.marker_for(root))
    assert code_r == 0 and recorded["state"] == "recorded"
    assert set(recorded["entry"]) == ENTRY_KEYS
    errors = validate(recorded["finding"], sup.REGISTRY["spike-finding.schema.json"], sup.REGISTRY)
    assert not errors, errors
    # The identical second call: the same answer again.
    code2, again = sup.spike(root, "spike", "record", "--id", entry["id"],
                             "--json-file", str(path), "--json",
                             environ=sup.marker_for(root))
    assert code2 == 0 and again["state"] == "recorded"


def _opened(root, question="Does the fold hold?"):
    code, reply, run_id = sup.open_step(root, question)
    assert code == 0, reply
    return reply["entry"]


def _record(root, entry, finding=None, agent="a-runner", incremental=False):
    path = root.parent / f"finding-{entry['id']}.json"
    if finding is None:
        finding = sup.finding(entry["question"], ledger_id=entry["id"])
    path.write_text(json.dumps(finding))
    argv = ["spike", "record", "--id", entry["id"], "--json-file", str(path)]
    if incremental:
        argv.append("--increment")
    return sup.spike(root, *argv, "--json", environ=sup.marker_for(root, agent_id=agent))


def test_record_then_flush(tmp_path):
    """O2: the body carries the answer, ``recorded`` and the verdict are set,
    and a flush commits the entry."""
    root = _repo.make_project(tmp_path)
    entry = _opened(root)
    code, reply = _record(root, entry)
    assert code == 0 and reply["state"] == "recorded", reply
    stored = spikes.spikes_list(root)[0]
    assert stored["verdict"] == "confirmed"
    assert stored["answer"] == "it holds"
    assert stored["recorded"]
    text = (root / ".factory" / "spikes" / f"{entry['id']}.md").read_text()
    assert "## Answer" in text and "it holds" in text
    result = commits.flush(root, "the spike's record")
    assert result["ok"] is True, result
    assert any(
        str(f).endswith(f"spikes/{entry['id']}.md") for f in result.get("files", [])
    ), result["files"]


def test_refusals(tmp_path):
    """R3: a record by another agent, an unknown id, an invalid finding, a
    finding naming another entry — each first accepted through the front
    door."""
    root = _repo.make_project(tmp_path)
    entry = _opened(root)
    # Another agent's record is refused:
    code, reply = _record(root, entry, agent="someone-else")
    assert code == 1 and reply["reason"] == "not_your_entry", reply
    # Eleven evidence lines do not validate (the schema holds ten):
    bloated = sup.finding(entry["question"], evidence=[f"e{i}" for i in range(11)])
    code2, reply2 = _record(root, entry, finding=bloated)
    assert code2 == 1 and reply2["reason"] == "finding_invalid", reply2
    # No verdict does not validate:
    verdict_less = sup.finding(entry["question"])
    verdict_less.pop("verdict")
    code3, reply3 = _record(root, entry, finding=verdict_less)
    assert code3 == 1 and reply3["reason"] == "finding_invalid", reply3
    # A finding naming another entry is id_mismatch (decision D14; finding
    # WR-registers-spikes-3): SP-042 cannot be recorded into SP-001.
    mislabelled = sup.finding(entry["question"], ledger_id="SP-042")
    code5, reply5 = _record(root, entry, finding=mislabelled)
    assert code5 == 1 and reply5["reason"] == "id_mismatch", reply5
    # The empty ledger_id is accepted — and records, its owner matching:
    anonymous = sup.finding(entry["question"], ledger_id="")
    code6, reply6 = _record(root, entry, finding=anonymous)
    assert code6 == 0 and reply6["state"] == "recorded", reply6
    # The entry's own id is accepted; the same answer again is D14's repeat:
    own = sup.finding(entry["question"], ledger_id=entry["id"])
    code4, reply4 = _record(root, entry, finding=own)
    assert code4 == 0 and reply4["state"] == "recorded", reply4


def test_unsafe_id(tmp_path):
    """5.1: ``--id ../../x``, ``SP-1``, ``sp-001`` are ``unknown_id`` — the
    rewrite happens only at a path an identifier matched and that exists."""
    root = _repo.make_project(tmp_path)
    entry = _opened(root)
    for bad in ("../../x", "SP-1", "sp-001"):
        path = root.parent / "f.json"
        path.write_text(json.dumps(sup.finding("q")))
        code, reply = sup.spike(root, "spike", "record", "--id", bad,
                                "--json-file", str(path), "--json",
                                environ=sup.marker_for(root))
        assert code == 1 and reply["reason"] == "unknown_id", (bad, reply)
        assert (root / ".factory" / "x.md").exists() is False
    # A well-formed id that names no entry:
    code2, reply2 = sup.spike(root, "spike", "record", "--id", "SP-777",
                              "--json-file", str(root.parent / "f.json"), "--json",
                              environ=sup.marker_for(root))
    assert code2 == 1 and reply2["reason"] == "unknown_id"
    _ = entry


def test_bad_file(tmp_path):
    """5.1: an absent file, a directory, 64,001 bytes and a JSON list are all
    exit 2."""
    root = _repo.make_project(tmp_path)
    entry = _opened(root)
    absent = tmp_path / "absent.json"
    directory = tmp_path / "adir"
    directory.mkdir()
    big = tmp_path / "big.json"
    big.write_text("x" * 64_001, encoding="utf-8")
    listed = tmp_path / "listed.json"
    listed.write_text("[]", encoding="utf-8")
    for what, value in (("absent", absent), ("directory", directory),
                        ("big", big), ("list", listed)):
        code, reply = sup.spike(root, "spike", "record", "--id", entry["id"],
                                "--json-file", str(value), "--json",
                                environ=sup.marker_for(root))
        assert code == 2, (what, reply)
    _ = json


def test_second_record(tmp_path):
    """D14: the identical second call is the same answer again; a different
    answer is ``already_recorded``. A two-paragraph answer records and
    repeats (finding WR-registers-spikes-1's ordinary-use consequence)."""
    root = _repo.make_project(tmp_path)
    entry = _opened(root)
    two_paragraphs = sup.finding(
        entry["question"], answer="Paragraph one.\n\nParagraph two.\n",
        ledger_id=entry["id"],
    )
    code, reply = _record(root, entry, finding=two_paragraphs)
    assert code == 0 and reply["state"] == "recorded", reply
    stored = spikes.spikes_list(root)[0]
    assert stored["answer"] == "Paragraph one.\n\nParagraph two.\n"
    code2, reply2 = _record(root, entry, finding=two_paragraphs)
    assert code2 == 0 and reply2["state"] == "recorded", reply2
    different = sup.finding(entry["question"], answer="something else entirely",
                            ledger_id=entry["id"])
    code3, reply3 = _record(root, entry, finding=different)
    assert code3 == 1 and reply3["reason"] == "already_recorded", reply3


def test_record_keeps_line_endings(tmp_path):
    """The reader of ``spike record`` keeps the file's own line endings: a
    question with a carriage return survives the record unchanged (finding
    WR-registers-spikes-C1-2, part 4 — the ``_read_entry`` half, beside
    ``led::round_trip_through_the_file`` for ``spikes_list``; break: read with
    ``path.read_text``, whose universal newlines turn the question into
    ``a\\nb`` before the entry is written back)."""
    root = _repo.make_project(tmp_path)
    from tests.unit.test_registers_spikes_ledger import entry_of

    entry = entry_of(root, question="a\rb", path=".factory/spikes/SP-001.md")
    sup.write_entry(root, entry)
    code, reply = _record(root, entry)
    assert code == 0 and reply["state"] == "recorded", reply
    assert reply["entry"]["question"] == "a\rb"
    assert spikes.spikes_list(root)[0]["question"] == "a\rb"


def test_increment_schema(tmp_path):
    """The increment's file is the finding schema with ``required`` cut to
    ``answer`` and no ``verdict`` (decision D13; finding
    WR-registers-spikes-6, part 6): no answer is refused, a verdict is noise,
    and the derived schema agrees with the plan."""
    root = _repo.make_project(tmp_path)
    from tests.unit.test_registers_spikes_named import _worktree
    from vsdd.state import spikes as spikes_lib

    schema = spikes_lib._increment_schema()
    base = sup.REGISTRY["spike-finding.schema.json"]
    assert schema["required"] == ["answer"]
    assert "verdict" not in schema["properties"]
    assert schema["properties"]["answer"] == base["properties"]["answer"]
    _worktree(root, "schematised")
    code_open, opened = sup.spike(
        root, "spike", "open", "--run", sup.open_run(root, request="The mission")["id"],
        "--name", "schematised", "--json", environ=sup.marker_for(root),
    )
    assert code_open == 0, opened
    entry = opened["entry"]
    answerless = {"method": "no answer"}
    code, reply = _record(root, entry, finding=answerless, incremental=True)
    assert code == 1 and reply["reason"] == "finding_invalid", reply
    # No verdict, answer present: the increment is accepted.
    increment = {"answer": "progress without a verdict"}
    code2, reply2 = _record(root, entry, finding=increment, incremental=True)
    assert code2 == 0 and reply2["state"] == "incremented", reply2


def test_over_cap_then_shorter(tmp_path):
    """The cap: an entry over 4,000 bytes is ``entry_invalid`` with the
    remedy; a shortened answer records."""
    root = _repo.make_project(tmp_path)
    entry = _opened(root)
    # Schema-valid throughout, past the registry's 4,000-byte cap:
    too_big = sup.finding(
        entry["question"],
        answer="w" * 990,
        method="m" * 700,
        evidence=["e" * 300] * 10,
        ledger_id=entry["id"],
    )
    code, reply = _record(root, entry, finding=too_big)
    assert code == 1 and reply["reason"] == "entry_invalid", reply
    assert "Shorten the answer" in reply["error"]
    shorter = sup.finding(entry["question"], answer="short and true",
                          ledger_id=entry["id"])
    code2, reply2 = _record(root, entry, finding=shorter)
    assert code2 == 0 and reply2["state"] == "recorded", reply2
    _ = spikes

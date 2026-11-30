"""The ledger's file format and its readers (plan section 7, ``led``)."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from tests.unit import _repo
from tests.unit import test_registers_spikes_support as sup
from tests.unit.test_registers_spikes_support import promised_registry  # noqa: F401
from vsdd.state import spikes
from vsdd.state.store import StoreCorrupt

pytestmark = pytest.mark.usefixtures("promised_registry")


def entry_of(root, **changes):
    base = {
        "id": "SP-001",
        "name": "",
        "question": "Does the fold hold?",
        "asker": "story/S-9.01/implement.1",
        "asker_type": "vsdd-factory:implementer",
        "read_deny": ["holdout", "runs", "cache", "outside"],
        "agent": "a-runner",
        "run": "r-x",
        "ref": "0123456789abcdef",
        "opened": "2026-11-26T00:00:00Z",
        "minutes": 20,
        "verdict": "",
        "method": "",
        "answer": "",
        "evidence": [],
        "artifacts": [],
        "follow_up": "",
        "confidence": 0,
        "recorded": "",
        "worktree": "",
        "branch": "",
        "question_hash": "h",
        "sessions": [{"at": "2026-11-26T00:00:00Z", "run": "r-x", "agent": "a-runner"}],
        "path": ".factory/spikes/SP-001.md",
    }
    base.update(changes)
    return base


ROUNDTRIP_INPUTS = [
    "Does the fold hold?",
    'A question with "quotes" and \\backslashes\nand a newline',
    "unicode: é — fullwidth ＵＶ",
    "---\nfrontmatter-lookalike",
    "line that starts like a heading:\n## Answer",
    "mixed\ttabs and  spaces",
    "blank paragraph:\n\nsecond paragraph\n\ngap after a space line \nkept",
    # Carriage returns, U+0085 and the Unicode line separators (finding
    # WR-registers-spikes-C1-2): the writer folds them in the frontmatter,
    # the body keeps them, and the reader's newline='' keeps them exact.
    "a\rb",
    "a\r\nb",
    "a\u0085b",
    "a\u2028b",
    "a\u2029b\nu",
]



#: The generated alphabet of the round trip (finding WR-registers-spikes-1):
#: newline, space, '#', backslash, '-' and 'é' over one short and one long
#: base letter, so empty lines, heading forgeries, escape collisions, dashes
#: and non-ASCII all occur in the generated texts.
_ALPHABET = "a\n #\\-é"


def _generated_texts():
    from itertools import product

    for length in (0, 1, 2, 3):
        for combo in product(_ALPHABET, repeat=length):
            yield "".join(combo)
    # Two longer mixes a short product cannot reach.
    yield "## Evidence\n- item \\\\# tail-\né é\n\n# loss"
    yield "- start\n\\# mid\n- - nested -\n  ## indented\n"


def test_round_trip(tmp_path):
    """D1 over generated texts and 5.1's inputs: ``parse_entry(render_entry(e))
    == e``, the whole question in the body, every line kept."""
    path = ".factory/spikes/SP-001.md"
    cases = [*ROUNDTRIP_INPUTS, *_generated_texts()]
    for index, question in enumerate(cases):
        entry = entry_of(Path(tmp_path), id=f"SP-{index + 1:03d}", question=question,
                         path=path, verdict="confirmed", answer="the answer stands",
                         method="read and compare", evidence=["e1", "e2"],
                         confidence=0.5, recorded="2026-11-26T01:00:00Z",
                         name=("named" if index % 2 else ""))
        text = spikes.render_entry(entry)
        parsed = spikes.parse_entry(text, path)
        differences = [(k, parsed.get(k), entry.get(k)) for k in entry if parsed.get(k) != entry.get(k)]
        assert not differences, (differences, text)


def test_round_trip_generated_answers(tmp_path):
    """The same alphabet in the answer: an empty line, a space-final line and
    a backslash-hash line all read back (break: skip empty lines again)."""
    path = ".factory/spikes/SP-001.md"
    cases = [*_generated_texts(), *_generated_texts()]
    for index, answer in enumerate(cases):
        entry = entry_of(Path(tmp_path), id=f"SP-{index + 1:03d}", question="q",
                         path=path, verdict="confirmed", answer=answer,
                         method="read and compare", evidence=["e1"],
                         confidence=0.5, recorded="2026-11-26T01:00:00Z")
        text = spikes.render_entry(entry)
        parsed = spikes.parse_entry(text, path)
        assert parsed["answer"] == answer, (repr(answer), repr(parsed["answer"]), text)


def test_round_trip_through_the_file(tmp_path):
    """The file round trip keeps a carriage return, U+0085 and U+2028 exact:
    the ledger is read with ``newline=''``, so no universal-newline
    translation stands between the file and the entry (finding
    WR-registers-spikes-C1-2, part 4; break: read with ``read_text``)."""
    cases = ["a\rb", "a\r\nb", "a\u0085b", "a\u2028b", "a\rb\nc"]
    for index, question in enumerate(cases):
        identifier = f"SP-{index + 1:03d}"
        sup.write_entry(tmp_path, entry_of(tmp_path, id=identifier, question=question,
                                           path=f".factory/spikes/{identifier}.md"))
    listed = spikes.spikes_list(tmp_path)
    assert [entry["question"] for entry in listed] == cases, [
        (repr(entry["question"]), repr(expected)) for entry, expected in zip(listed, cases)
    ]


def test_frontmatter_folds_line_separators(tmp_path):
    """U+0085, U+2028 and U+2029 never reach the frontmatter: they are folded
    to a space, so the reader's line split cannot break the block (finding
    WR-registers-spikes-C1-2, part 3; break: fold only C0 and DEL)."""
    entry = entry_of(Path(tmp_path),
                     question="Does a\u0085b c\u2028d\u2029e hold?")
    rendered = spikes.render_entry(entry)
    block = rendered.split("---\n")[1]
    for separator in ("\u0085", "\u2028", "\u2029"):
        assert separator not in block, (separator, block)
    parsed = spikes.parse_entry(rendered, ".factory/spikes/SP-001.md")
    # The body keeps the separators: the whole question reads back.
    assert parsed["question"] == entry["question"]


def test_long_frontmatter_values(tmp_path):
    """Only ``question`` and ``method`` are cut: any other frontmatter string
    whose line would pass the bound refuses ``entry_invalid`` naming the
    field, and ``read_deny`` is written whole past the ordinary bound
    (finding WR-registers-spikes-C1-2, parts 1 and 2; breaks: cut the value;
    bound the list)."""
    root = _repo.make_project(tmp_path)
    from vsdd.config import load

    config = load(root / ".factory" / "factory.toml")
    long_types = "+".join(f"vsdd-factory:type-{index}-abcdefghij" for index in range(8))
    assert len(f"asker_type: \"{long_types}\"") > 200
    entry = entry_of(root, asker_type=long_types, path=".factory/spikes/SP-001.md")
    with pytest.raises(Exception) as raised:
        spikes._write_entry(root, entry, config)
    assert raised.value.code == "entry_invalid", raised.value
    assert "asker_type" in str(raised.value)
    assert not (root / ".factory" / "spikes" / "SP-001.md").exists()
    # read_deny is written whole, whatever its length, and reads back:
    deny = ["holdout", "runs", "outside", "evidence"] * 12
    deny_entry = entry_of(root, id="SP-002", path=".factory/spikes/SP-002.md",
                          read_deny=deny)
    spikes._write_entry(root, deny_entry, config)
    stored = (root / ".factory" / "spikes" / "SP-002.md").read_text(encoding="utf-8")
    deny_line = next(line for line in stored.split("\n") if line.startswith("read_deny:"))
    assert len(deny_line) > 200  # whole, past the ordinary frontmatter bound
    assert spikes.spikes_list(root)[-1]["read_deny"] == deny


def test_round_trip_list_items_fold_newlines(tmp_path):
    """A list item's newlines are folded to one space on writing — an item
    cannot forge an Answer section (finding WR-registers-spikes-1, part 6)."""
    entry = entry_of(Path(tmp_path), evidence=["one\ntwo\n## Answer\nforged"])
    text = spikes.render_entry(entry)
    parsed = spikes.parse_entry(text, ".factory/spikes/SP-001.md")
    assert parsed["evidence"] == ["one two ## Answer forged"], parsed["evidence"]
    assert parsed["answer"] == ""  # no section was forged
    assert "\n## Answer" not in text  # nothing at a line start


def test_round_trip_sessions_last_ten_and_dash_run(tmp_path):
    """The file keeps the last ten session lines, and an empty run is written
    ``-`` and reads back empty (finding WR-registers-spikes-1, part 7, and
    WR-registers-spikes-8)."""
    sessions = [{"at": f"2026-11-26T00:{index % 60:02d}:{index // 60:02d}Z", "run": "",
                 "agent": f"a-{index}"}
                for index in range(58)]
    entry = entry_of(Path(tmp_path), sessions=sessions)
    text = spikes.render_entry(entry)
    stored_lines = [line for line in text.split("\n") if line.startswith("- ")]
    assert len(stored_lines) == 10
    assert stored_lines[-1].endswith("a-57")
    # The kept span is the last ten, and the empty run is written '-':
    assert "2026-11-26T00:48:00Z - a-48" in text
    assert "- 2026-11-26T00:57:00Z - a-57" in text
    assert "2026-11-26T00:47:00Z" not in text
    parsed = spikes.parse_entry(text, ".factory/spikes/SP-001.md")
    assert parsed["sessions"][-1] == {"at": "2026-11-26T00:57:00Z", "run": "", "agent": "a-57"}
    assert len(parsed["sessions"]) == 10


def test_frontmatter_lines(tmp_path):
    """No frontmatter line over 200 characters, over every generated text and
    5.1's inputs; the question and method are cut into it."""
    for index, question in enumerate(ROUNDTRIP_INPUTS):
        entry = entry_of(Path(tmp_path), question=question + " pad " * 60,
                         method="m " * 100)
        text = spikes.render_entry(entry)
        block = text.split("---\n")[1]
        for line in block.split("\n"):
            assert len(line) <= 200, (index, line)


def test_spike_entry_paths(tmp_path):
    """3.2: the key set and types on every path of ``spike_entry`` — by
    agent, by worktree, none."""
    root = _repo.make_project(tmp_path)
    recorded = entry_of(root, id="SP-001", verdict="confirmed",
                        worktree=".worktrees/other", agent="a-one")
    open_entry = entry_of(root, id="SP-002", worktree=".worktrees/spike-named", agent="a-two")
    sup.write_entry(root, recorded)
    sup.write_entry(root, open_entry)

    found = spikes.spike_entry(root, "missing", "")
    assert found is None
    by_id = spikes.spike_entry(root, "a-one", str(root / ".worktrees" / "nowhere"))
    assert by_id["id"] == "SP-001"  # the agent, recorded or not
    by_worktree = spikes.spike_entry(root, "a-three", str(root / ".worktrees" / "spike-named"))
    assert by_worktree["id"] == "SP-002"  # the newest open one at the worktree

    keys = {
        "id", "name", "question", "asker", "asker_type", "read_deny", "agent", "run",
        "ref", "opened", "minutes", "verdict", "method", "answer", "evidence",
        "artifacts", "follow_up", "confidence", "recorded", "worktree", "branch",
        "question_hash", "sessions", "path",
    }
    assert set(by_id) == keys and set(by_worktree) == keys
    strings = (
        "id", "name", "question", "asker", "asker_type", "agent", "run", "ref",
        "opened", "verdict", "method", "answer", "follow_up", "recorded", "worktree",
        "branch", "question_hash", "path",
    )
    for key in strings:
        assert isinstance(by_id[key], str), key
    assert isinstance(by_id["minutes"], int)
    assert isinstance(by_id["confidence"], (int, float))
    for key in ("read_deny", "evidence", "artifacts"):
        assert isinstance(by_id[key], list), key
    assert all(isinstance(item, str) for item in by_id["read_deny"])
    assert all(set(s) == {"at", "run", "agent"} for s in by_id["sessions"])


def test_spike_entry_resolved(tmp_path):
    """``spike_entry`` matches the stored worktree and the given one both
    resolved: a relative spelling, a symlinked path to the same worktree and
    a resolved root all agree (finding WR-registers-spikes-6, part 5)."""
    root = _repo.make_project(tmp_path)
    from tests.unit._repo import _git
    from vsdd.state import gitrun

    head = gitrun.git(root, "rev-parse", "develop").strip()
    wt = root / ".worktrees" / "spike-resolved"
    _git(root, "worktree", "add", "-q", "-b", "spike/resolved", str(wt), head)
    sup.write_entry(root, entry_of(root, id="SP-001", worktree=".worktrees/spike-resolved",
                                   agent="a-none", verdict=""))

    # A relative spelling of the same worktree:
    found = spikes.spike_entry(root, "", str(wt))
    assert found is not None and found["id"] == "SP-001"
    # A deeper directory is not the worktree root; nothing matches there:
    sub = wt / "deep"
    sub.mkdir()
    assert spikes.spike_entry(root, "", str(sub)) is None
    # A symlink pointing at the worktree matches too:
    if hasattr(os, "symlink"):
        link = tmp_path / "wt-link"
        try:
            link.symlink_to(wt, target_is_directory=True)
        except OSError:
            pass  # a filesystem without symlinks keeps the first two proofs
        else:
            assert spikes.spike_entry(root, "", str(link))["id"] == "SP-001"
    # A different open worktree matches nothing:
    assert spikes.spike_entry(root, "", str(root / ".worktrees" / "other")) is None


def test_corrupt_entry(tmp_path):
    """A ledger entry that does not parse, or has no id: exit 2 naming the
    path, and ``spike_entry`` raising ``StoreCorrupt``."""
    root = _repo.make_project(tmp_path)
    ledger = root / ".factory" / "spikes"
    ledger.mkdir(parents=True)
    bad_parse = ledger / "SP-001.md"
    bad_parse.write_text("---\nid: \"SP-001\n---\nbroken", encoding="utf-8")
    with pytest.raises(StoreCorrupt) as raised:
        spikes.spike_entry(root, "", "")
    assert "SP-001.md" in str(raised.value)
    # Through the dispatcher a corrupt ledger is an environment fault: exit 2.
    good = tmp_path / "good.json"
    good.write_text(json.dumps(sup.finding("q")), encoding="utf-8")
    code2, reply2 = sup.spike(root, "spike", "record", "--id", "SP-001",
                              "--json-file", str(good), "--json",
                              environ=sup.marker_for(root))
    assert code2 == 2 and "SP-001.md" in json.dumps(reply2), reply2

    bad_parse.unlink()
    no_id = ledger / "SP-002.md"
    no_id.write_text("---\nquestion: \"q\"\n---\nbody", encoding="utf-8")
    with pytest.raises(StoreCorrupt):
        spikes.spike_entry(root, "", "")
    no_id.unlink()

    # A file whose stem is no ledger identifier is not an entry and is
    # ignored (finding WR-registers-spikes-11; break: parse every *.md):
    stray = ledger / "notes.md"
    stray.write_text("personal notes, no frontmatter at all\n", encoding="utf-8")
    assert spikes.spikes_list(root) == []
    assert spikes.spike_entry(root, "", "") is None
    stray.unlink()

    # A corrupt minutes value corrupts, naming the path (finding
    # WR-registers-spikes-11; break: read it as 0):
    minutes_bad = ledger / "SP-003.md"
    minutes_bad.write_text(
        '---\nid: "SP-003"\nminutes: "x"\n---\n## Question\nq\n', encoding="utf-8"
    )
    with pytest.raises(StoreCorrupt) as raised_minutes:
        spikes.spikes_list(root)
    assert "SP-003.md" in str(raised_minutes.value)
    minutes_bad.unlink()

    # A corrupt confidence corrupts too (finding WR-registers-spikes-11;
    # break: ignore it):
    confidence_bad = ledger / "SP-004.md"
    confidence_bad.write_text(
        '---\nid: "SP-004"\n---\n## Question\nq\n\n## Record\nconfidence: x\n',
        encoding="utf-8",
    )
    with pytest.raises(StoreCorrupt) as raised_confidence:
        spikes.spikes_list(root)
    assert "SP-004.md" in str(raised_confidence.value)
    confidence_bad.unlink()


def test_empty_ledger(tmp_path):
    """No ledger folder: the lists are empty and the first identifier is
    ``SP-001``."""
    root = _repo.make_project(tmp_path)
    assert spikes.spikes_list(root) == []
    assert spikes.named_entry(root, "anything") is None
    assert spikes.spike_entry(root, "a-runner", "") is None
    code, reply, _ = sup.open_step(root)
    assert code == 0
    assert reply["entry"]["id"] == "SP-001"


def test_next_id(tmp_path):
    """D3: none gives ``SP-001``; ``SP-999`` gives ``SP-1000``; a gap is not
    filled."""
    root = _repo.make_project(tmp_path)
    code, reply, _ = sup.open_step(root)
    assert reply["entry"]["id"] == "SP-001"
    # A gap is not filled: SP-001 and SP-003 on disk mint SP-004.
    sup.write_entry(root, entry_of(root, id="SP-003"))
    code3, reply3, _ = sup.open_step(root, question="A different question")
    assert reply3["entry"]["id"] == "SP-004"
    # A fourth digit grows past 999.
    sup.write_entry(root, entry_of(root, id="SP-999"))
    fourth = spikes.spikes_list(root)
    sup.write_entry(root, entry_of(root, id="SP-004"))
    code9, reply9, _ = sup.open_step(root, question="Yet another question")
    assert reply9["entry"]["id"] == "SP-1000"
    assert len(spikes.spikes_list(root)) == 5
    _ = fourth, code3, code9

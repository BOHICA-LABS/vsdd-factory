"""The corpus through this rule (plan spike-bounds 7, ``co``): the hundred
ordinary commands of ``cases/ordinary-commands.toml`` run as the spike
runner — the rule's own caller. With no ledger entry every one but the
rule's own openings (the entries ``spike-bounds-1`` to ``-3``, the ``open``
kinds the 5.2 table passes unopened) is ``no_open_entry``; with an open
entry none of them is a block of this rule (finding WR-spike-bounds-5: the
measured gap). Every call runs through the real hook runner with this rule's
row alone, asserting on this rule's own tags, not on the whole of what the
hooks print — a session start prints a briefing once the status unit lands."""

from __future__ import annotations

import pytest

from tests.hooks import test_spike_bounds_support as sup
from tests.unit import test_registers_spikes_support as rs_sup
from tests.unit.test_registers_spikes_support import promised_registry  # noqa: F401

OPENINGS = tuple(f"spike-bounds-{index}" for index in (1, 2, 3))


def corpus_entries():
    from tests.hooks.test_ordinary_commands import corpus

    # the runner's entries are the commands as it types them: the question
    # file named by the method's pinned ``/tmp`` spelling (platform item 80,
    # the sandboxed child's TMPDIR differs, so the method names ``/tmp``), not
    # the session's resolved temporary directory — a directory holding a
    # space would put that space inside a ``--question-file`` argument, which
    # S1's grammar reads as an unreadable argument, cutting the call to
    # ``other``. The other substitutions are quoted (finding
    # WR-spike-bounds-C1-5): a temporary root holding a space would otherwise
    # turn a command's {root} into words its grammar cannot read.
    return [entry for entry in corpus(tmp="/tmp")]


def run(root, entry):
    """One corpus entry as its own caller (the spike runner), judged by this
    rule's own tag alone. The {root} substitution is quoted, so a temporary
    root holding a space keeps the command's words (the same finding)."""
    command = entry["command"].replace("{root}", sup.quoted(root))
    value = sup.payload(root, "Bash", {"command": command})
    code, _out, err = sup.fire(root, value, entries=(sup.ROW,))
    return code, err


def _corpus_param():
    """Parametrize over the corpus by name, so the ids are readable."""
    return [pytest.param(entry["name"], entry, id=entry["name"]) for entry in corpus_entries()]


@pytest.mark.parametrize("name,entry", _corpus_param())
def test_corpus_unopened(name, entry, tmp_path):
    """``co::unopened``: with no ledger entry, an opening passes (no tag of
    this rule) and every other corpus entry is ``no_open_entry``."""
    root = sup.make_project(tmp_path)
    code, err = run(root, entry)
    if name in OPENINGS:
        assert "spike-bounds/" not in err, (name, err)
    else:
        assert code == 10, (name, err)
        assert "spike-bounds/no_open_entry" in err, (name, err)


@pytest.mark.parametrize("name,entry", _corpus_param())
def test_corpus_opened(name, entry, tmp_path):
    """``co::opened``: with an open ledger entry no corpus entry is a block
    of this rule — the pass and the block both judged by this rule's tag."""
    root = sup.make_project(tmp_path)
    run_id, key = rs_sup.prepare(root, f"Corpus opened {name}")
    env = rs_sup.marker_for(root, agent_id="a-runner", cwd=root)
    code, reply = rs_sup.spike(
        root, "spike", "open", "--run", run_id, "--step", key, "--json", environ=env
    )
    assert code == 0 and reply["state"] == "opened", reply
    code, err = run(root, entry)
    assert code == 0, (name, err)
    assert "spike-bounds/" not in err, (name, err)

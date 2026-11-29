"""The runner under read-walls (plan spike-bounds 7, ``wl``): the asker's
walls joined to the spike row, the opening commands, and the corrupt ledger
beside this rule. Every call runs with ``entries=`` naming both rows."""

from __future__ import annotations

import json

import pytest

from vsdd.hooks import registry

from tests.hooks import test_spike_bounds_support as sup
from tests.unit.test_registers_spikes_support import promised_registry  # noqa: F401
from tests.unit import test_registers_spikes_support as rs_sup

WALLS = next(entry for entry in registry.RULES if entry.id == "read-walls")
ROWS = (WALLS, sup.ROW)


def allowed(root, value, **kw):
    code, _out, err = sup.fire(root, value, entries=ROWS, **kw)
    assert code == 0, err


def blocked(root, value, tag, **kw):
    code, _out, err = sup.fire(root, value, entries=ROWS, **kw)
    assert code == 10, err
    assert tag in err, err
    return err


def test_inherits(tmp_path):
    """O2, B3: with an open entry the runner reads the project source and is
    denied the asker's classes: the entry's ``read_deny`` joins the row's own
    list. Without the entry the same read is this rule's ``no_open_entry``.
    The holdout block names no proof — the row denies holdout itself — so
    the code-reviewer asker's architecture read proves the join: the row
    does not deny ``spec-arch`` (finding WR-spike-bounds-5, B3 through both
    entrances)."""
    root = sup.make_project(tmp_path)
    blocked(root, sup.payload(root, "Read", {"file_path": str(root / "src" / "lib.rs")}), "spike-bounds/no_open_entry")
    run_id, key = rs_sup.prepare(root, "Walls inheritance", agent_type="vsdd-factory:implementer")
    env = rs_sup.marker_for(root, agent_id="a-runner", cwd=root)
    code, reply = rs_sup.spike(
        root, "spike", "open", "--run", run_id, "--step", key, "--json", environ=env
    )
    assert code == 0, reply
    # the entry carries the asker's deny classes
    assert "source" not in reply["entry"]["read_deny"]
    allowed(root, sup.payload(root, "Read", {"file_path": str(root / "src" / "lib.rs")}))
    # holdout: denied by the row; the asker's review walls ride along
    blocked(
        root,
        sup.payload(root, "Read", {"file_path": str(root / ".factory" / "holdout" / "HS-001.md")}),
        "read-walls/class_denied",
    )


def test_inherits_reviewer_architecture(tmp_path):
    """B3's code-reviewer case (finding WR-spike-bounds-5), through both
    entrances: a step-asked entry and a dispatch-asked entry whose asker is
    the code-reviewer deny ``spec-arch``, which the spike row does not name —
    the runner's architecture read blocks only through the join."""
    root = sup.make_project(tmp_path)
    arch = root / ".factory" / "specs" / "architecture" / "overview.md"
    arch.parent.mkdir(parents=True, exist_ok=True)
    arch.write_text("the shape\n", encoding="utf-8")
    # the step entrance: a code-reviewer's step asked the spike
    run_id, key = rs_sup.prepare(root, "Reviewer walls", agent_type="vsdd-factory:code-reviewer")
    env = rs_sup.marker_for(root, agent_id="a-runner", cwd=root)
    code, reply = rs_sup.spike(
        root, "spike", "open", "--run", run_id, "--step", key, "--json", environ=env
    )
    assert code == 0 and reply["state"] == "opened", reply
    assert "spec-arch" in reply["entry"]["read_deny"]
    blocked(
        root,
        sup.payload(root, "Read", {"file_path": str(arch)}),
        "read-walls/class_denied",
    )
    # the dispatch entrance: the code-reviewer dispatches the runner
    root2 = sup.make_project(tmp_path / "second")
    arch2 = root2 / ".factory" / "specs" / "architecture" / "overview.md"
    arch2.parent.mkdir(parents=True, exist_ok=True)
    arch2.write_text("the shape\n", encoding="utf-8")
    code, _out, err = sup.fire(
        root2,
        sup.payload(
            root2, "Agent",
            {"subagent_type": sup.SPIKE, "prompt": "go"},
            agent_id="a-reviewer", agent_type="vsdd-factory:code-reviewer",
        ),
        entries=(sup.ROW,),
    )
    assert code == 0, err
    request = root2 / "question.json"
    request.write_text(json.dumps(rs_sup.spike_request("Reviewer dispatch walls")), encoding="utf-8")
    env2 = rs_sup.marker_for(root2, agent_id="a-runner", cwd=root2)
    code, reply = rs_sup.spike(
        root2, "spike", "open", "--question-file", str(request), "--json", environ=env2
    )
    assert code == 0 and reply["state"] == "opened", reply
    assert reply["entry"]["asker_type"] == "vsdd-factory:code-reviewer"
    blocked(
        root2,
        sup.payload(root2, "Read", {"file_path": str(arch2)}),
        "read-walls/class_denied",
    )


def test_opening(tmp_path):
    """D7: before an entry this rule alone holds the runner to its opening
    command; `vsdd spike open` is no denied read (the row's judge passes it)."""
    root = sup.make_project(tmp_path)
    # the tool's opening command, as one plain command
    code, _out, err = sup.fire(
        root,
        sup.payload(
            root,
            "Bash",
            {"command": "vsdd spike open --run r-1 --step story/S-9.01/implement.1 --ref integration --json"},
        ),
        entries=ROWS,
    )
    assert code == 0, err
    # the method read the agent file asks first
    code, _out, err = sup.fire(
        root,
        sup.payload(
            root,
            "Read",
            {"file_path": str(sup.helpers.PLUGIN / "methods" / "spike.md")},
        ),
        entries=ROWS,
    )
    assert code == 0, err
    # the question file written with the Write tool
    code, _out, err = sup.fire(
        root,
        sup.payload(root, "Write", {"file_path": "/tmp/vsdd-spike-question-ab12cd.json"}),
        entries=ROWS,
    )
    assert code == 0, err


def test_corrupt(tmp_path):
    """5.1: a corrupt ledger crashes read-walls closed for the row and this
    rule answers ``ledger_unreadable``."""
    root = sup.make_project(tmp_path)
    spikes = root / ".factory" / "spikes"
    spikes.mkdir(parents=True, exist_ok=True)
    (spikes / "SP-001.md").write_text("no frontmatter\n", encoding="utf-8")
    err = blocked(
        root,
        sup.payload(root, "Read", {"file_path": str(root / "src" / "lib.rs")}),
        "read-walls",
    )
    assert "read-walls" in err
    err = blocked(
        root,
        sup.payload(root, "Bash", {"command": "ls"}),
        "spike-bounds/ledger_unreadable",
    )
    assert "the spike ledger cannot be read" in err


def test_join_blocks_recursive_search(tmp_path):
    """The join in the search judgments (finding WR-spike-bounds-10): a stub
    entry whose ``read_deny`` is ``source`` — a class the spike row's own
    list does not name — makes the recursive grep from the root and the Grep
    whose search root is above the project ``ancestor_search`` blocks.
    Break: ``_joined_row`` answering the row alone, which reads no
    ``source``."""
    root = sup.make_project(tmp_path)
    rs_sup.write_entry(root, _stub_entry())
    blocked(
        root,
        sup.payload(root, "Bash", {"command": f"grep -r fn {sup.quoted(root)}"}),
        "read-walls/ancestor_search",
    )
    blocked(
        root,
        sup.payload(root, "Grep", {"pattern": "fn", "path": str(root.parent)}),
        "read-walls/ancestor_search",
    )


def test_join_search_above_worktree(tmp_path):
    """The join in the bases taken from the ``.worktrees`` listing (finding
    STACK-spike-bounds-3): a stub entry whose ``read_deny`` is ``source`` —
    a product class the spike row's own list does not name — refuses the
    search rooted at the ``.worktrees`` directory itself, whose bases the
    listing of ``.worktrees`` answers, the recursive grep there, and the
    worktree root read at a spelling in another case, which the file
    identity of the containing-worktree lookup folds back. Break:
    ``_product_ancestry`` reading the row alone in its loop, which names no
    product class and so blocks nothing."""
    root = sup.make_project(tmp_path)
    lib = root / ".worktrees" / "S-9.01" / "src"
    lib.mkdir(parents=True, exist_ok=True)
    (lib / "lib.rs").write_text("fn main() {}\n", encoding="utf-8")
    rs_sup.write_entry(root, _stub_entry())
    err = blocked(
        root,
        sup.payload(root, "Grep", {"pattern": "fn", "path": str(root / ".worktrees")}),
        "read-walls/ancestor_search",
    )
    assert "the search reaches a product class the row denies" in err, err
    err = blocked(
        root,
        sup.payload(root, "Bash", {"command": f"grep -r fn {sup.quoted(root / '.worktrees')}"}),
        "read-walls/ancestor_search",
    )
    assert "the search reaches a product class the row denies" in err, err
    other_case = root / ".WORKTREES" / "S-9.01"
    if not other_case.is_dir():
        pytest.skip("the file system does not fold case: the variant spelling is another path")
    err = blocked(
        root,
        sup.payload(root, "Grep", {"pattern": "fn", "path": str(other_case)}),
        "read-walls/ancestor_search",
    )
    assert "the search reaches a product class the row denies" in err, err


def test_join_search_glob_state(tmp_path):
    """The join in the round's search machinery (finding
    STACK-spike-bounds-1): with the asker's holdout wall riding in the
    entry, the runner is refused the Grep whose glob reaches the state
    directory exactly as the asker is, through the full registry, and
    passes the search above the project whose glob stays short of it;
    refused once the entry's wall names a class the row lacks. Break: a
    ``denies_product`` or ``_deny_list`` call of the round's new code left
    reading the bare row."""
    root = sup.make_project(tmp_path)
    run_id, key = rs_sup.prepare(root, "Walls search", agent_type="vsdd-factory:implementer")
    env = rs_sup.marker_for(root, agent_id="a-runner", cwd=root)
    code, reply = rs_sup.spike(
        root, "spike", "open", "--run", run_id, "--step", key, "--json", environ=env
    )
    assert code == 0 and reply["state"] == "opened", reply
    # the glob that reaches the state directory: refused, and the asker's
    # own identical call is refused the same verdict through the registry
    blocked(
        root,
        sup.payload(root, "Grep", {"pattern": "attacker", "glob": "*"}),
        "read-walls/ancestor_search",
    )
    blocked(
        root,
        sup.payload(root, "Grep", {"pattern": "attacker", "glob": "**"}),
        "read-walls/ancestor_search",
    )
    blocked(
        root,
        sup.payload(
            root,
            "Grep",
            {"pattern": "attacker", "glob": "*"},
            agent_type="vsdd-factory:implementer",
            agent_id="an-asker",
        ),
        "read-walls/ancestor_search",
    )
    # the same search without the glob reaching the state directory passes
    allowed(
        root,
        sup.payload(root, "Grep", {"pattern": "attacker", "path": str(root.parent)}),
    )
    allowed(
        root,
        sup.payload(
            root, "Grep", {"pattern": "attacker", "glob": "src/**/*.rs", "path": str(root.parent)}
        ),
    )
    # an entry wall the row's own list lacks drives the round's product
    # branch: the search above the project is refused the moment the entry
    # denies one, and passes when the entry's walls name none
    root2 = sup.make_project(tmp_path / "second")
    rs_sup.write_entry(root2, _stub_entry())
    blocked(
        root2,
        sup.payload(root2, "Grep", {"pattern": "attacker", "path": str(root2.parent)}),
        "read-walls/ancestor_search",
    )
    root3 = sup.make_project(tmp_path / "third")
    unwall = _stub_entry()
    unwall["read_deny"] = []
    rs_sup.write_entry(root3, unwall)
    allowed(
        root3,
        sup.payload(root3, "Grep", {"pattern": "attacker", "path": str(root3.parent)}),
    )


def test_device_stdin_read_passes_outside_still_denied(tmp_path):
    """widen-spike-bounds-r3-C2-1: with an open entry the runner's ordinary
    command with stdin closed passes — a read of ``/dev/null`` is a device
    the Bash word lookup exempts (the reader's ``reads._DEVICES``, dropped
    in ``reads._collect_text``), not the outside class the spike row
    denies — and every other outside read, here ``/etc/hosts``, is still
    this rule's ``class_denied``."""
    root = sup.make_project(tmp_path)
    run_id, key = rs_sup.prepare(root, "Device reads", agent_type="vsdd-factory:implementer")
    env = rs_sup.marker_for(root, agent_id="a-runner", cwd=root)
    code, reply = rs_sup.spike(
        root, "spike", "open", "--run", run_id, "--step", key, "--json", environ=env
    )
    assert code == 0, reply
    allowed(root, sup.payload(root, "Bash", {"command": "git status </dev/null"}))
    allowed(root, sup.payload(root, "Bash", {"command": "python3 -m pytest -q </dev/null"}))
    blocked(
        root,
        sup.payload(root, "Bash", {"command": "cat /etc/hosts"}),
        "read-walls/class_denied",
    )


def test_join_stream_redirect_targets(tmp_path):
    """The stream rule joined (STACK-spike-bounds-4): when the command spells
    a stream name, the path its redirect opens is judged by the joined row —
    with the entry's ``read_deny`` naming ``source``, a class the spike row
    does not deny, ``cat /dev/stderr 2>>S`` on a source path is refused
    ``class_denied`` and the same append to a path no class holds passes;
    the ``cat /dev/null`` rows of the unit stand, the reader exempting the
    device names and the ordinary judgment deciding the argument. Break: the
    stream rule judged for a spike row by the row alone, which names no
    ``source`` — the new row then passes where it must block."""
    root = sup.make_project(tmp_path)
    rs_sup.write_entry(root, _stub_entry())
    blocked(
        root,
        sup.payload(
            root,
            "Bash",
            {"command": f"cat /dev/stderr 2>>{sup.quoted(root / 'src' / 'lib.rs')}"},
        ),
        "read-walls/class_denied",
    )
    allowed(
        root,
        sup.payload(
            root,
            "Bash",
            {"command": f"cat /dev/stderr 2>>{sup.quoted(root / 'README.md')}"},
        ),
    )
    allowed(
        root,
        sup.payload(
            root,
            "Bash",
            {"command": f"cat /dev/null {sup.quoted(root / 'README.md')}"},
        ),
    )
    blocked(
        root,
        sup.payload(
            root,
            "Bash",
            {"command": f"cat /dev/null {sup.quoted(root / 'src' / 'lib.rs')}"},
        ),
        "read-walls/class_denied",
    )


def _stub_entry() -> dict:
    """One open ledger entry of the runner, its ``read_deny`` the one class
    the join must carry."""
    return {
        "id": "SP-001",
        "name": "",
        "question": "Does the fold hold?",
        "asker": "story/S-9.01/implement.1",
        "asker_type": "vsdd-factory:implementer",
        "read_deny": ["source"],
        "agent": "a-runner",
        "run": "r-1",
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
        "sessions": [],
        "path": ".factory/spikes/SP-001.md",
    }

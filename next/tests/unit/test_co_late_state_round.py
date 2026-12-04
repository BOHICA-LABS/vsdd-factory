"""The late round co-late-state (2026-12-04): small repairs of the state
code, each with the test that fails without it, and the table of breaks that
measures each repair (``co_late_state_breaks.json``). Six entries of the
first pass and the repairs of the second (co-late-state-2) among them; the
test of the table itself closes the file.

Every command that answers a refusal runs in a real project through the
dispatcher in process; ``config set`` runs ``bin/vsdd`` with a pty, as a
person (the landed T-runner of test_config_set_cmd).
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

from vsdd.cli.dispatch import main as dispatch_main

from ._repo import make_project
from .test_config_set_cmd import _run_bin

REPO = Path(__file__).resolve().parents[3]
BREAKS_TABLE = Path(__file__).resolve().parent / "co_late_state_breaks.json"

#: The rows of the round's table, by name: the walk below is not empty and
#: names these (note 4 of the round; never a bare count).
ROW_IDS = (
    "wb-catalogue-6-new-help-branch",
    "wb-catalogue-6-help-json-data",
    "wr-config-set-c2-2-early-refusal",
    "co-late-state-c1-2-u007f-recheck",
    "co-late-state-c1-1-epics-add",
    "fix-method-paths-c1-3-epilog",
    "fix-method-paths-c1-3-forms-clause",
    "wr-status-14-store-catch",
)


def _vsdd(capsys, root, *args):
    """One whole run of the dispatcher in process; argparse's ``-h`` ends in
    a ``SystemExit`` the helper reads."""
    code = None
    try:
        code = dispatch_main(["-C", str(root), *args])
    except SystemExit as exc:  # argparse's own exits
        code = exc.code
    out, err = capsys.readouterr()
    return code, out, err


def test_new_help_is_a_usage_text(tmp_path, capsys):
    """WB-catalogue-6: ``vsdd new --help`` (and ``-h``) answers a usage text
    at exit 0 — the form the command page has it and the kinds the registry
    lets ``new`` make, read from the registry and never a count — where the
    base refused the kind ``--help`` and exited 2 (measured on the base
    ae9b6575: ``no artifact kind named '--help'``, exit 2). The list leaves
    out the kinds _split refuses (deferred-item, whose usage line stands:
    the second pass of WB-catalogue-6), and ``--json --help`` carries the
    usage text in its ``usage`` cell, where the first pass answered
    ``{"ok": true}`` and nothing else."""
    from vsdd.state import artifacts
    from vsdd.state.cmd_new import _REFUSED_KINDS

    kinds = [
        name
        for name, row in artifacts.registry().kinds.items()
        if row.template
        and not (row.mint and row.id_re is None)
        and name not in _REFUSED_KINDS
    ]
    assert "adr" in kinds and "story" in kinds  # the walk is not empty
    assert "deferred-item" not in kinds  # _split refuses it; the line stays

    root = make_project(tmp_path / "newhelp")
    for form in ("--help", "-h"):
        code, out, err = _vsdd(capsys, root, "new", form)
        assert code == 0, (form, code, out, err)
        assert "usage: vsdd new <kind> [<name>] [<key>=<value> ...]" in out
        for kind in kinds:  # the registry's kinds, not a typed list
            assert kind in out, (form, kind)
        assert "deferred-item" not in out, out  # no kind _split refuses
        assert "vsdd defer add --title <text>" in out, out

    code, out, err = _vsdd(capsys, root, "new", "deferred-item")
    assert code == 2, (code, out, err)
    assert "add a deferred item with: vsdd defer add --title <text>" in out + err, out + err

    code, out, err = _vsdd(capsys, root, "new", "--json", "--help")
    assert code == 0, (code, out, err)
    payload = json.loads(out)
    assert payload["usage"].startswith("usage: vsdd new <kind>"), out


def test_path_help_carries_the_registry_forms(tmp_path, capsys):
    """fix-method-paths-C1-3: ``vsdd path --help`` ends in an epilog built
    from the registry: each kind with an ``id`` cell and a mint at its least
    form, each [[item]] with its first form. Two forms stand as the finding
    measured them (``ADR-001``, ``CAP-001``); every form named fullmatches
    its own row's pattern, read from the registry."""
    from vsdd.state import artifacts

    registry_ = artifacts.registry()
    root = make_project(tmp_path / "pathhelp")
    code, out, err = _vsdd(capsys, root, "path", "--help")
    assert code == 0, (code, out, err)
    assert "ADR-001" in out and "CAP-001" in out, out
    lines = out.splitlines()

    def forms_of(marker):
        return [line[len(marker) :].strip() for line in lines if line.startswith(marker)]

    named = 0
    for name, row in registry_.kinds.items():
        if row.id_re is None or not row.mint:
            continue  # the epilog names each kind with an id cell and a mint
        forms = forms_of(f"  {name}: ")
        assert forms, name
        for form in forms:
            assert row.id_re.fullmatch(form), (name, form)
        named += 1
    assert named > 0
    for name, item in (registry_.items or {}).items():
        forms = forms_of(f"  {name}: ")
        assert forms, name
        for form in forms:
            assert item.pattern.fullmatch(form), (name, form)


def test_path_no_identifier_refusal_names_where_the_forms_are(tmp_path):
    """fix-method-paths-C1-3, the refusal's last clause: the answer to a name
    that is no identifier — AD-001, the guess the finding measured — ends by
    naming `vsdd path --help` as where the identifier forms stand, so the
    forms are readable where the architect reads. The base answered the
    sentence without the clause (measured through bin/vsdd with a pty on the
    base 88e7ae8a: exit 1, no clause); the row
    ``fix-method-paths-c1-3-forms-clause`` of the round's table drops the
    clause and this test fails."""
    root = make_project(tmp_path / "pathclause")
    proc = _run_bin(root, "path", "AD-001", "--json")
    out = proc.stdout + proc.stderr
    assert proc.returncode == 1, out
    assert "vsdd path is not asked for it" in out, out
    assert "their forms: vsdd path --help" in out, out


def test_config_set_list_u007f_takes_the_editor_remedy(tmp_path):
    """WR-config-set-C2-2 (the T19 row the entry gives): a value of a list
    kind whose only fault is a string holding U+007F through a TOML escape
    is refused at exit 2 with the editor remedy, the file byte for byte as
    it was — refused by set_key_text, as a text kind's already is. The base
    refused with no remedy ('… is not one TOML value', measured)."""
    root = make_project(tmp_path / "u007f")
    factory = root / ".factory" / "factory.toml"
    original = factory.read_bytes()
    # The argument as typed: ["a\u007fb"] in ASCII, one TOML unicode escape.
    proc = _run_bin(root, "config", "set", "paths.tests", '["a\\u007fb"]', "--json")
    out = proc.stdout + proc.stderr
    assert proc.returncode == 2, out
    assert factory.read_bytes() == original
    assert "a value holding U+007F is not one writable TOML value" in out, out
    assert "in an editor" in out, out


def test_config_set_u007f_order_leaves_the_other_fault_standing(tmp_path):
    """co-late-state-C1-2: the U+007F branch of _value_argument decides on
    the value's only fault, not on the first one toml_value meets. Both
    member orders of ``["a\\u007fb", 1979-05-27]`` answer the date's early
    refusal with no editor remedy, the file byte for byte as it was, and the
    single-fault list still takes the remedy. Measured on the mark 21158d18
    through bin/vsdd with a pty: order A took the editor remedy for U+007F
    and the date's refusal did not stand; order B answered the date. The
    table member is the pin of co-late-state-C2-1: the dict's early refusal
    with no remedy, the same answer with the dead copy branch and without it
    (measured on the base 88e7ae8a both ways)."""
    root = make_project(tmp_path / "u007forder")
    factory = root / ".factory" / "factory.toml"
    original = factory.read_bytes()
    for argument in ('["a\\u007fb", 1979-05-27]', '[1979-05-27, "a\\u007fb"]'):
        proc = _run_bin(root, "config", "set", "paths.tests", argument, "--json")
        out = proc.stdout + proc.stderr
        assert proc.returncode == 2, out
        assert factory.read_bytes() == original
        assert "a value of type date is not one writable TOML value" in out, out
        assert "in an editor" not in out, out
    proc = _run_bin(root, "config", "set", "paths.tests", '["a\\u007fb"]', "--json")
    out = proc.stdout + proc.stderr
    assert proc.returncode == 2, out
    assert "a value holding U+007F is not one writable TOML value" in out, out
    assert "in an editor" in out, out
    # The table member the U+007F branch's comment names (co-late-state-C2-1):
    # pinned, not order-dependent — the dict is refused by its type whether
    # _without_u007f copies it or passes it through, with no editor remedy.
    proc = _run_bin(root, "config", "set", "paths.tests", '["a\\u007fb", {x = 1}]', "--json")
    out = proc.stdout + proc.stderr
    assert proc.returncode == 2, out
    assert factory.read_bytes() == original
    assert "a value of type dict is not one writable TOML value" in out, out
    assert "in an editor" not in out, out


def test_import_plan_spare_epic_counts_a_converted_epic_without_fit_story():
    """co-late-state-C1-1: the first epic number above all in use counts the
    converted epics — ``in_use = set(occupied) | set(out.epics)`` (plan D6).
    A converted epic E-5 with no fit story of its own lifts the spare epic
    to 6, so a story with an unfit id and no epic_id is minted S-6.01, not
    S-1.01. Measured on the mark 21158d18: with the ``out.epics.add`` line
    replaced by ``pass`` the landed importer suites stay green, for every
    layout's converted epic also holds a fit story; this test is the one
    that does not."""
    from vsdd.state.imports.plan import build_plan

    epic = (
        "---\ndocument_type: epic\nid: E-5\nepic_id: E-5\ntitle: Vault\n"
        "cycle: old-cycle\nstatus: open\n---\n# E-5: Vault\n"
    )
    story = (
        "---\ndocument_type: story\nstory_id: S-ODD\nstatus: in-progress\n"
        "behavioral_contracts: [BC-1.02.003]\n"
        "---\n\n# Story S-ODD: stray\n\n## Acceptance Criteria\n\n- works\n"
    )
    files = {
        "stories/E-5/epic.md": epic.encode(),
        "stories/S-ODD.md": story.encode(),
    }
    plan = build_plan(
        files, now="2026-12-04T10:00:00", head="a" * 40, release_tag="v0.9.0",
        config_text="schema = 1\n",
    )
    assert ".factory/stories/E-5/epic.md" in plan.writes, sorted(plan.writes)
    assert ".factory/stories/E-6/S-6.01.md" in plan.writes, sorted(plan.writes)


def test_push_record_store_fault_is_one_error_line(monkeypatch):
    """WR-status-14, corroborated: a store that refuses (a busy flush.lock
    is the store's StoreBusy) is one line in the frame's errors naming the
    push answer that was not stored, and no fault rises out of the row. The
    catch is on the tree (row_push_record.py since the unit's own commit
    1e23ad3aa); the table's row ``wr-status-14-store-catch`` removes it and
    this test fails."""
    from vsdd.state import runs as runs_mod
    from vsdd.state.store import StoreBusy
    from vsdd.state.surveys.row_push_record import _store_push

    ctx = SimpleNamespace(root=None, run_id="r1", push={"state": "pushed", "error": ""}, errors=[])
    monkeypatch.setattr(runs_mod, "run_set", lambda *a, **kw: (_ for _ in ()).throw(StoreBusy("flush.lock is busy")))
    _store_push(ctx)
    assert len(ctx.errors) == 1, ctx.errors
    assert "the push answer was not stored in the run record" in ctx.errors[0]
    assert "flush.lock is busy" in ctx.errors[0]


def test_break_rows_stand_in_their_files():
    """The round's own table is honest: each row's ``old`` stands exactly
    once in the file it names, and the walk names the rows it means."""
    rows = json.loads(BREAKS_TABLE.read_text(encoding="utf-8"))
    assert rows, "the table is not empty"
    assert {row["id"] for row in rows} == set(ROW_IDS)
    for row in rows:
        source = (REPO / row["file"]).read_text(encoding="utf-8")
        assert source.count(row["old"]) == 1, row["id"]
        assert source.count(row["new"]) == 0, row["id"]

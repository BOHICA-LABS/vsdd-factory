"""F-APPROVE (3.2): the paths of ``settle_check``, by hand and through the
helper of RR P2; the rows 1, 2, R1 and R2 of the plan's 1.4; the messages
M1 to M3 and M5; 5.1's unreadable toolchain file and 5.4's grants. A
refusal test first runs its input accepted (section 7)."""

from __future__ import annotations

import pytest

from . import flags_lifecycle_project as FL
from .state_fixtures import CYCLE

TODAY = "2026-12-05"


def _records_module():
    from vsdd.state.store import StoreRefused

    return StoreRefused


def _confirmation(root):
    from vsdd.flags.lifecycle import confirmation
    from vsdd.state.decisions import decision_read

    return confirmation(root, decision_read(root, "spec"))


def _settle_check(root, choice, values, note="", today=TODAY, ident="spec"):
    from vsdd.flags.lifecycle import settle_check
    from vsdd.state.decisions import decision_read

    record = decision_read(root, ident)
    return settle_check(root, CYCLE, record, choice, values, note, now=today)


def test_examples(tmp_path):
    """ap::examples — D1 by hand: each refusal's cause is the only one; a
    record confirmed by an approved decision needs no second one."""
    root = FL.project(tmp_path)
    needed = _confirmation(root)
    assert needed.needed and needed.source == "named"
    assert needed.decision == "ADR-007" and needed.error == ""

    # the toolchain file's enabled = false: not needed
    FL.write_toolchain(root, FL.toolchain_text(enabled=False))
    assert _confirmation(root).needed is False

    # enabled = true, the id not in accepted: not needed
    FL.write_toolchain(root, FL.toolchain_text())
    FL.spec_decision(root, accepted=["OTHER-1"])
    conf = _confirmation(root)
    assert conf.needed is False and conf.error == ""

    # confirmed by an approved decision: not needed, and refused one (D1's
    # last sentence)
    FL.spec_decision(root, accepted=["ADR-007"])
    FL.settle(root, "spec", "approve", {"flags": "named"},
              note="", now=TODAY + "T00:00:00Z")
    again = _confirmation(root)
    assert again.needed is False
    from vsdd.state.decisions import decision_read

    assert decision_read(root, "spec")["status"] == "approved"


def test_paths(tmp_path):
    """ap::paths — 3.2's paths by ``settle_check`` and through the helper,
    each code with its text; rows 1, 2 and R1; a refusal writes nothing;
    M1 and M2."""
    from vsdd.flags.lifecycle import approve_refusal
    from vsdd.state.decisions import decision_read

    root = FL.project(tmp_path)
    record = decision_read(root, "spec")

    # rows 1 and 2: the settled inputs pass; the helper settles them
    settled = FL.settle(root, "spec", "approve", {"flags": "named"},
                        now="2026-12-05T00:00:00Z")
    assert settled["status"] == "approved" and settled["values"] == {"flags": "named"}

    # R1: approve lacking a needed flags
    FL.spec_decision(root, accepted=["ADR-007"])
    record = decision_read(root, "spec")
    pair = approve_refusal(root, record, "approve", {}, "", TODAY)
    assert pair[0] == "flags_needed"
    assert "`spec approve flags=named`" in pair[1]
    assert pair[1].startswith("spec confirms the flag system of ADR-007")

    # a plain approve through the helper is refused, nothing written
    with pytest.raises(Exception) as excinfo:
        FL.settle(root, "spec", "approve", {}, now=TODAY + "T00:00:00Z")
    assert getattr(excinfo.value, "code", "") == "flags_needed"
    assert decision_read(root, "spec")["status"] == "open"

    # naming another source: refused the same way
    pair = approve_refusal(root, record, "approve", {"flags": "other"}, "", TODAY)
    assert pair[0] == "flags_needed"

    # decline with words on the named source: refused flags_needed — only
    # an `existing` source takes a decline (plan 3.2; M1's remedy names
    # the named source's way)
    FL.spec_decision(root, accepted=["ADR-007"])
    pair = approve_refusal(root, decision_read(root, "spec"), "approve",
                           {"flags": "decline"}, "the team declines", TODAY)
    assert pair[0] == "flags_needed"
    assert "`spec approve flags=named`" in pair[1]

    # decline wordless on the named source: refused the same way — the
    # note_required path is the existing source's (see test_remedy_existing)
    pair = approve_refusal(root, decision_read(root, "spec"), "approve",
                           {"flags": "decline"}, "", TODAY)
    assert pair[0] == "flags_needed"

    # flags on a plain approval (nothing to confirm): flags_unasked, M2
    FL.write_toolchain(root, FL.toolchain_text(enabled=False))
    FL.spec_decision(root, accepted=[])
    pair = approve_refusal(root, decision_read(root, "spec"), "approve",
                           {"flags": "named"}, "", TODAY)
    assert pair[0] == "flags_unasked"
    assert pair[1] == "this approval confirms no flag system: `spec approve`"
    # a plain approval with nothing to confirm passes (row 2)
    settled = FL.settle(root, "spec", "approve", {}, now=TODAY + "T00:00:00Z")
    assert settled["status"] == "approved"


def test_remedy_existing(tmp_path):
    """ap::paths — M1's existing branch: on `existing` a decline with words
    settles and the note keeps the words (D3); wordless it is
    ``note_required``, M1 naming both ways."""
    from vsdd.flags.lifecycle import approve_refusal
    from vsdd.state.decisions import decision_read

    root = FL.project(tmp_path)
    FL.write_toolchain(root, FL.toolchain_text(source="existing"))
    FL.spec_decision(root, accepted=["ADR-007"])

    pair = approve_refusal(root, decision_read(root, "spec"), "approve",
                           {"flags": "decline"}, "", TODAY)
    assert pair[0] == "note_required"
    assert pair[1] == ("spec confirms the flag system of ADR-007: "
                       "`spec approve flags=existing` or "
                       "`spec approve flags=decline -- <why>`")

    settled = FL.settle(root, "spec", "approve", {"flags": "decline"},
                        note="we keep the switch", now=TODAY + "T00:00:00Z")
    assert settled["status"] == "approved"
    assert settled["values"] == {"flags": "decline"}
    assert settled["note"] == "we keep the switch"


def test_no_toolchain(tmp_path):
    """A project whose tree carries no toolchain file at all: nothing to
    confirm, no fault — the base's ``toolchain._evaluate`` reads absence
    as ``none`` — a plain approve settles, and the spec packet prints no
    fault line."""
    from vsdd.flags.lifecycle import approve_refusal, packet_spec
    from vsdd.state.decisions import decision_read

    root = FL.project(tmp_path)
    (root / ".factory/specs/architecture/toolchain.toml").unlink()
    FL.spec_decision(root, accepted=["ADR-007"])  # the digest of the bare set
    conf = _confirmation(root)
    assert conf.needed is False and conf.error == "" and conf.source == ""
    pair = approve_refusal(root, decision_read(root, "spec"), "approve",
                           {}, "", TODAY)
    assert pair is None
    lines = packet_spec(root, CYCLE, {"_kind": "spec",
                                      "accepted": ["ADR-007"]})
    assert lines == []
    settled = FL.settle(root, "spec", "approve", {}, now=TODAY + "T00:00:00Z")
    assert settled["status"] == "approved"


def test_outside_the_specification_set(tmp_path, monkeypatch):
    """ap — a toolchain file outside the approved specification set is
    nothing to confirm: the file the set carries is the one judged
    (WR-flags-lifecycle-C1-4)."""
    import vsdd.state.digests as digests

    root = FL.project(tmp_path)
    real = digests.spec_file_set
    monkeypatch.setattr(
        digests, "spec_file_set",
        lambda project: [one for one in real(project)
                         if one != FL.TOOLCHAIN_REL])
    conf = _confirmation(root)
    assert conf.needed is False and conf.error == ""

    from vsdd.flags.lifecycle import approve_refusal
    from vsdd.state.decisions import decision_read

    pair = approve_refusal(root, decision_read(root, "spec"), "approve", {},
                           "", TODAY)
    assert pair is None


def test_absent_file_named_by_the_set(tmp_path, monkeypatch):
    """ap — WR-flags-lifecycle-C2-3: a toolchain file the approved set
    names but the disk does not (gone between the walk and the read) is
    nothing to confirm, no fault: absence stays answered by the
    ``FileNotFoundError`` branch, not by the unreadable line."""
    import vsdd.state.digests as digests

    root = FL.project(tmp_path)
    (root / ".factory/specs/architecture/toolchain.toml").unlink()
    monkeypatch.setattr(digests, "spec_file_set",
                        lambda project: [FL.TOOLCHAIN_REL])
    conf = _confirmation(root)
    assert conf.needed is False and conf.error == "" and conf.source == ""


def test_unreadable(tmp_path):
    """ap::unreadable — 5.1's first row: the toolchain file not TOML, a
    ``[flags]`` failing ``ST.check``, ``enabled = true`` with no ``decision``
    or ``source``: ``flags_unreadable`` and M5; the store's ``store_corrupt``
    stays the store's. M5's remedy is the gate."""
    from vsdd.flags.lifecycle import approve_refusal
    from vsdd.state.decisions import decision_read

    root = FL.project(tmp_path)
    (root / ".factory/specs/architecture/toolchain.toml").write_text(
        "[flags\nbroken", encoding="utf-8")
    pair = approve_refusal(root, decision_read(root, "spec"), "approve", {},
                           "", TODAY)
    assert pair[0] == "flags_unreadable"
    assert pair[1].startswith("the flag proposal in .factory/specs/")
    assert pair[1].endswith("vsdd gate spec --only flags names the fault")

    FL.write_toolchain(root, FL.toolchain_text(extra='unknown_key = 1\n'))
    pair = approve_refusal(root, decision_read(root, "spec"), "approve", {},
                           "", TODAY)
    assert pair[0] == "flags_unreadable"

    FL.write_toolchain(root, FL.toolchain_text())
    text = FL.toolchain_text().replace('source = "named"\n', "")
    FL.write_toolchain(root, text)
    pair = approve_refusal(root, decision_read(root, "spec"), "approve", {},
                           "", TODAY)
    assert pair[0] == "flags_unreadable"


def test_differential(tmp_path):
    """ap::differential — 5.4 (1): a second reader written from D1's
    sentence, over 300 seeded tables: what it reads as nothing to confirm,
    needing a value, and unable to judge, the code reads the same."""
    import random

    from vsdd.flags.lifecycle import approve_refusal
    from vsdd.state.decisions import decision_read

    root = FL.project(tmp_path)

    rng = random.Random(20261203)
    enabled_pool = [True, False, None]
    decision_pool = ["ADR-007", "ADR-999", "", None]
    source_pool = ["named", "existing", "", None]
    extra_pool = [
        {},
        {"standard": "openfeature"},
        {"removal": "auto"},
        {"runbook": "docs/runbook.md", "kill_switch_seconds": 60},
        {"kill_switch_seconds": "soon"},
        {"unknown_key": 1},
        {},
    ]
    accepted_pool = [["ADR-007"], ["ADR-999"], []]

    for index in range(300):
        table = {}
        for name, pool in (("enabled", enabled_pool),
                           ("decision", decision_pool),
                           ("source", source_pool)):
            value = pool[rng.randrange(len(pool))]
            if value is not None:
                table[name] = value
        table.update(extra_pool[rng.randrange(len(extra_pool))])
        accepted = accepted_pool[rng.randrange(len(accepted_pool))]

        base_code, _dec = second_reader(table, accepted, False)
        patch = _patch_toolchain(root, table)
        try:
            # a fresh record a leg, its digest bound to the patched set and
            # its accepted list the leg's
            FL.spec_decision(root, accepted=list(accepted))
            confirmed = False
            if base_code == "needed" and rng.random() < 0.5:
                # the system confirmed already: an approved spec decision
                # holds the decision with a flags value (D1's set)
                source = str(table.get("source", "") or "named")
                FL.settle(root, "spec", "approve", {"flags": source},
                          now=TODAY + "T00:00:00Z")
                from vsdd.flags.lifecycle import _already_confirmed

                confirmed = _already_confirmed(root, table["decision"])
            conf = _confirmation(root)
            want_code, _want_decision = second_reader(table, accepted,
                                                      confirmed)
            got_code = ("unreadable" if conf.error
                        else "needed" if conf.needed else "plain")
            assert got_code == want_code, (index, table, accepted, confirmed,
                                           conf)
            pair = approve_refusal(root, decision_read(root, "spec"),
                                   "approve", {}, "", TODAY)
            assert ((pair is not None and pair[0] == "flags_unreadable")
                    ) == (want_code == "unreadable"), \
                (index, table, pair)
        finally:
            _restore_toolchain(root, patch)


def second_reader(table: dict, accepted: list, confirmed: bool) -> tuple:
    """D1's sentence, written out: the table is judged when every key it
    holds is a known one of the documented shape; it needs ``flags`` when
    ``enabled`` is exactly true with a decision and a source, the decision
    in the record's accepted list, and no approved decision confirmed the
    system already; anything else is nothing to confirm or, when a key's
    shape is off, cannot be judged."""
    shapes = {"enabled": bool, "decision": str, "source": str,
              "standard": str, "removal": str, "declined": str,
              "runbook": str, "kill_switch_seconds": int}
    choices = {"source": ("existing", "named", "researched", "home-built"),
               "standard": ("openfeature", "partial", "none"),
               "removal": ("human", "auto")}
    if not isinstance(table, dict):
        return "unreadable", ""
    for key, value in table.items():
        if key not in shapes or not isinstance(value, shapes[key]):
            return "unreadable", ""
        if key in choices and value not in choices[key]:
            return "unreadable", ""
    if not isinstance(table.get("enabled", False), bool):
        return "unreadable", ""
    enabled = table.get("enabled") is True
    decision = str(table.get("decision", "") or "")
    source = str(table.get("source", "") or "")
    if not enabled:
        return "plain", ""
    if not decision or not source:
        return "unreadable", ""
    if decision not in accepted or confirmed:
        return "plain", decision
    return "needed", decision


def _patch_toolchain(root, table: dict):
    """Rewrite only the ``[flags]`` table of the committed file; the old
    table's lines, for the restore."""
    path = root / FL.TOOLCHAIN_REL
    old = path.read_text(encoding="utf-8")
    head = old.split("[flags]")[0]
    lines = "\n".join(f"{key} = {jsonish(value)}" for key, value in table.items())
    path.write_text(head + "[flags]\n" + lines + ("\n" if table else ""), encoding="utf-8")
    return old


def _restore_toolchain(root, old: str):
    path = root / FL.TOOLCHAIN_REL
    path.write_text(old, encoding="utf-8")


def jsonish(value) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    return f'"{value}"'


def test_until(tmp_path):
    """ap::until — by hand, today 2026-12-05: the day after settles, no day,
    today, a past day and an impossible day refused; ``until`` on another
    ``merge`` refused; M3's texts."""
    from vsdd.flags.lifecycle import approve_refusal
    from vsdd.state.decisions import decision_read

    root = FL.project(tmp_path, flags=False)
    # accepted first: a day after today settles through the helper
    FL.removal_decision(root, FL.KEY, cycle=CYCLE)
    settled = FL.settle(root, "merge.flag-checkout-v2", "reject",
                        {"until": "2026-12-06"}, now=TODAY + "T00:00:00Z")
    assert settled["values"] == {"until": "2026-12-06"}

    # the same record re-opened: the refusal paths
    FL.removal_decision(root, FL.KEY, cycle="m-2")
    record = decision_read(root, "merge.flag-checkout-v2@m-2")
    pair = approve_refusal(root, record, "reject", {}, "", TODAY)
    assert pair[0] == "until_needed"
    assert pair[1] == (f"rejecting a flag's removal needs a day after {TODAY}: "
                       "`merge.flag-checkout-v2 reject until=<yyyy-mm-dd>`")
    for day in (TODAY, "2026-12-04", "2027-02-30", "nope"):
        pair = approve_refusal(root, record, "reject", {"until": day},
                               "", TODAY)
        assert pair[0] == "until_needed", day
    pair = approve_refusal(root, record, "reject", {"until": "2026-12-07"},
                           "", TODAY)
    assert pair is None

    # until on another merge: until_unasked; plain reject passes
    FL.plain_merge(root)
    other = decision_read(root, "merge.S-1.01")
    pair = approve_refusal(root, other, "reject", {"until": "2026-12-07"},
                           "", TODAY)
    assert pair[0] == "until_unasked"
    assert pair[1] == "`until` is for a flag's removal: `merge.S-1.01 reject`"
    assert approve_refusal(root, other, "reject", {}, "", TODAY) is None

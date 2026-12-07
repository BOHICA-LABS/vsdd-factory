"""The round's own hold on the origin refusal's joins (finding
co-final-product-23-C1-2): every junction is a sentence's. The message's
second part ends in exactly one full stop before the third part begins, and
in ``lead`` the filled ``do`` ends in a full stop before the ``told``
sentence, whose own full stop then leads into the third part. The walk covers
every code of the codes table, every wording of ``not_shipped`` and
``unjudged``, with and without a known workflow, at both of ``lead``'s
junctions.

MEASUREMENT, recorded 2026-12-06, the base 5ab7e497 against this tree: the
message built for every code and every wording, with and without a known
workflow, is 28 messages on each side (14 combinations — the ten keys of
``CODES``, nine codes and ``unjudged``, plus the four wordings of
``not_shipped`` — times the two workflow forms). All 28 ``instead`` lines
differ between the trees, and each difference is that one full stop before
`` Do not copy`` — the base junction character is a letter in every row, of
these four kinds (written again from the same walk run on this tree's own
base 4b3f6845 on 2026-12-06; its counts are the pass-two record's, e x 8,
h x 10, n x 6, f x 4):

    'e'  the blind start line, "…gives the next one"       (wf="", 8)
    'h'  the named start line, "…no script or scriptPath"  (wf=story, 8)
         and records_disagree, "…tested through" once the ``(<tested>)``
         mark drops with its space while TESTED_THROUGH is ``""``  (both
         workflow forms, 2)
    'f'  "…failing or switched off"   (launch_not_seen and unjudged, both
         workflow forms, 4)
    'n'  "…in a new session", "…done again"   (platform_unrecognised,
         unreadable and resumed_elsewhere, both workflow forms, 6)

``lead``'s junction into the third part is ``told``'s own full stop in every
row of both trees. Its other junction, the filled ``do`` into ``told``,
measured a letter in all 28 leads of the first pass's tree, the same four
kinds, and this tree takes there the one full stop the second pass of the
finding adds: no lead's other byte moves.

MEASUREMENT of the guard's other arm (2026-12-06): no ``do`` of ``CODES`` or
``WORDINGS`` ends in a full stop once filled, so the arm that adds nothing is
reached by no shipped input;
:func:`test_a_do_that_already_ends_in_a_stop_holds_one` drives it with a
monkeypatched row.

The sentence walk (ORCH-952): every sentence of the message, of the store's
message and of the lead begins with a capital letter, a backtick or a
bracket; the lead's first word after the ``[origin/<code>]`` tag counts as
a sentence's start, so the one wording whose ``do`` began in lower case is
held there too.
"""

from __future__ import annotations

import tomllib

from tests.design import design_path
from tests.unit.caller_markers import verdict
from vsdd.state import origin_refusal as RF

#: The two spellings of the way back the message can take: no workflow
#: known, and a workflow the start line names with its subject.
WORKFLOWS = (("", ""), ("story", "S-9.01"))

#: The wordings of ``not_shipped`` and the keys of the verdict that choose
#: each (plan 3.2); ``changed`` and ``install`` are forced through
#: ``_installed_state`` so the test does not read the checkout's manifest.
WORDING_KEYS = {
    "file": ["scriptPath"],
    "inline": [],
    "changed": ["name"],
    "install": ["name"],
}


def _origin_for(code: str):
    """One verdict told as ``code``: a state that tells it, ``None`` for the
    code no state carries."""
    for state, told_as in RF.STATE_CODES.items():
        if told_as == code:
            return verdict(state)
    return None


def _force_wording(monkeypatch, wording: str) -> None:
    """Pin ``_installed_state`` for the walk: the wording's own state when
    one is walked, else the checkout-blind split of the two manifest
    wordings."""
    if wording:
        monkeypatch.setattr(RF, "_installed_state", lambda name, w=wording: w)
    else:
        monkeypatch.setattr(
            RF,
            "_installed_state",
            lambda name: "changed" if name.endswith(":story") else "install",
        )


def every_combo():
    """Every (key, origin, workflow, subject) the message is built for."""
    for code in RF.CODES:
        origin = _origin_for(code)
        for wf, subj in WORKFLOWS:
            yield f"{code}|wf={wf}", origin, wf, subj, ""
    for wording in ("file", "inline", "changed", "install"):
        keys = WORDING_KEYS[wording]
        if wording == "file" or wording == "inline":
            origin = verdict("not_shipped", keys=keys)
        else:
            origin = verdict(
                "not_shipped", keys=keys, name="vsdd-factory:story"
            )
        for wf, subj in WORKFLOWS:
            yield f"not_shipped/{wording}|wf={wf}", origin, wf, subj, wording


def _hold(key: str, text: str) -> None:
    """Exactly one full stop stands directly before the third part's first
    word."""
    mark = " Do not copy"
    index = text.find(mark)
    assert index > 0, (key, text)
    assert text[index - 1] == ".", (key, text[index - 40 : index + 20])
    assert text[index - 2] != ".", (key, text[index - 40 : index + 20])


def test_no_letter_stands_directly_before_part3(monkeypatch):
    """The second part ends in exactly one full stop before the third part
    begins, for every code and every wording, with and without a known
    workflow — in ``parts``' message and in ``lead``, whose third part
    follows ``told``."""
    codes_seen: set[str] = set()
    wordings_seen: set[str] = set()
    built = 0
    for key, origin, wf, subj, wording in every_combo():
        _force_wording(monkeypatch, wording)
        codes_seen.add(RF.code_of(origin))
        if RF.code_of(origin) == "not_shipped":
            wordings_seen.add(RF.wording_of(origin))
        message = RF.message(origin, workflow=wf, subject=subj)
        _hold(key, message)
        _hold(key, RF.lead(origin, workflow=wf, subject=subj))
        built += 1
    # Every code the verdicts are told as, every wording, both workflow
    # forms: the walk is not empty and it moves with the tables.
    assert set(RF.ALL_CODES) <= codes_seen, codes_seen
    assert set(RF.WORDINGS) <= wordings_seen, wordings_seen
    assert built == 2 * (len(RF.CODES) + len(RF.WORDINGS)), built


def test_lead_joins_filled_to_told_with_a_stop(monkeypatch):
    """In ``lead`` the filled ``do`` is a sentence too: exactly one full
    stop stands before the ``told`` sentence it runs into, and the
    character before that stop is no stop, for every code, every wording
    and both workflow forms (finding co-final-product-23-C1-2, the lead
    half; the exact-one hold, co-final-product-88-C2-1)."""
    built = 0
    for key, origin, wf, subj, wording in every_combo():
        _force_wording(monkeypatch, wording)
        lead = RF.lead(origin, workflow=wf, subject=subj)
        code = RF.code_of(origin)
        if code == "not_shipped":
            told = RF._tested(RF.WORDINGS[RF.wording_of(origin)][0])
        else:
            told = RF._tested(RF.CODES[code][0])
        pos = lead.find(told)
        assert pos > 0, (key, lead)
        assert lead[pos - 1] == " ", (key, lead[max(0, pos - 40) : pos + 20])
        assert lead[pos - 2] == ".", (key, lead[max(0, pos - 40) : pos + 20])
        assert lead[pos - 3] != ".", (key, lead[max(0, pos - 40) : pos + 20])
        built += 1
    assert built == 2 * (len(RF.CODES) + len(RF.WORDINGS)), built


def test_a_do_that_already_ends_in_a_stop_holds_one(monkeypatch):
    """The guard's other arm: a ``do`` that already ends in a full stop
    stays with exactly one stop before the third part, in both workflow
    forms (finding co-final-product-88-C1-1)."""
    monkeypatch.setitem(
        RF.CODES,
        "direct_dispatch",
        (RF.CODES["direct_dispatch"][0], "The start line."),
    )
    origin = _origin_for("direct_dispatch")
    assert RF.code_of(origin) == "direct_dispatch"
    for wf, subj in WORKFLOWS:
        _hold(
            f"direct_dispatch/do-ended|wf={wf}",
            RF.message(origin, workflow=wf, subject=subj),
        )


#: The characters a sentence of the refusal may begin with: a capital
#: letter, a backtick (a command the reader runs) or the bracket of the
#: ``[origin/<code>]`` tag (ORCH-952).
ALLOWED_STARTS = tuple("ABCDEFGHIJKLMNOPQRSTUVWXYZ") + ("`", "[")


def _starts(text: str, head: int = 0) -> list[int]:
    """The offsets a sentence begins at: ``head`` when it is inside the
    text, then the offset after every full stop that a space follows."""
    offsets = [head] if head < len(text) else []
    index = text.find(". ")
    while index != -1:
        offsets.append(index + 2)
        index = text.find(". ", index + 2)
    return offsets


def test_every_sentence_begins_capital_backtick_or_bracket(monkeypatch):
    """Every sentence of the message, of the store's message and of the
    lead begins with a capital letter, a backtick or a bracket, for every
    code, every wording and both workflow forms (ORCH-952). The lead's own
    first word after the ``[origin/<code>]`` tag is a sentence's start, so
    a ``do`` that begins in lower case is held there too."""
    built = 0
    for key, origin, wf, subj, wording in every_combo():
        _force_wording(monkeypatch, wording)
        texts = (
            RF.message(origin, workflow=wf, subject=subj),
            RF.message(origin, workflow=wf, subject=subj, store=True),
            RF.lead(origin, workflow=wf, subject=subj),
        )
        for text in texts:
            for start in _starts(text):
                assert text[start] in ALLOWED_STARTS, (
                    key, text[start], text[max(0, start - 30) : start + 30])
        lead = texts[2]
        for start in _starts(lead, lead.find("]") + 2):
            assert lead[start] in ALLOWED_STARTS, (
                key, lead[start], lead[max(0, start - 30) : start + 30])
        built += 1
    assert built == 2 * (len(RF.CODES) + len(RF.WORDINGS)), built


def test_not_shipped_wordings_are_the_table_row():
    """The codes table's ``[code.not_shipped]`` row and ``WORDINGS`` tie
    word for word (finding co-final-product-109-C1-2; ``ms::table_tie``
    holds ``CODES`` word for word, this row's wordings by name only): the
    row's ``do``, its line breaks folded, carries ``changed``'s and
    ``install``'s wording whole with the full stop that ends it, and the
    shared ``file``/``inline`` do with its first letter lower-cased, as the
    row writes it, with its full stop too (finding
    co-final-product-109-C2-1: without the stop that hold was a prefix).
    The row's ``do`` is those three in the row's order and nothing else: a
    word or a sentence the table gains beside them turns this red."""
    row = tomllib.loads(
        design_path("tables/script-origin-codes.toml").read_text(encoding="utf-8")
    )["code"]["not_shipped"]
    do = " ".join(row["do"].split())
    assert "`changed`: " + RF.WORDINGS["changed"][1] + "." in do
    assert "`install`: " + RF.WORDINGS["install"][1] + "." in do
    shared = RF.WORDINGS["file"][1]
    assert shared == RF.WORDINGS["inline"][1]
    shared_as_written = "`file` and `inline`: " + shared[0].lower() + shared[1:] + "."
    assert shared_as_written in do
    assert do == " ".join((
        shared_as_written,
        "`changed`: " + RF.WORDINGS["changed"][1] + ".",
        "`install`: " + RF.WORDINGS["install"][1] + ".",
    ))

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
these four kinds:

    'e'  the blind start line, "…gives the next one"      (wf="")
    'h'  the named start line, "…no script or scriptPath" (wf=story)
    'f'  "…failing or switched off"                       (launch_not_seen,
                                                           unjudged, wf="")
    'n'  "…done again", "…in a new session", "…(<tested>)" (others)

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
"""

from __future__ import annotations

from vsdd.state import origin_refusal as RF
from tests.unit.caller_markers import verdict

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
    """In ``lead`` the filled ``do`` is a sentence too: a full stop stands
    before the ``told`` sentence it runs into, for every code, every wording
    and both workflow forms (finding co-final-product-23-C1-2, the lead
    half)."""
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

"""The five minting sites' shared surface (T-MINT; plan widen/wave-5/
team-mint.md 3.1).

``vsdd.state.minting`` is the mint's one home; this module is the one home
of what its five other callers share: :data:`KINDS` and :func:`minted`, the
two-question test a site asks before it branches; :func:`through`, the one
wrapper around :func:`vsdd.state.minting.mint` that turns every answer into
a result no site has to interpret twice; and :func:`line`, the M-MINT
message a refused site carries. Only the standard library is imported at
module level; the mint is imported inside the functions, so a clone with
team use off loads none of this module's imports.

Every site branches first — the mint is a first branch, outside the site's
own ``flush.lock`` (plan D1) — and, inside the mint's render, decides
again: the render looks once more for what would make the mint needless,
raises the site's own refusal when it finds it, and otherwise returns the
file's path and bytes for the id it is given. A site writes nothing itself:
the file reaches the mount with the mint's commit (D2, one file a mint).
"""

from __future__ import annotations

__all__: list[str] = []

#: The kinds T-MINT's ``runs`` cell names (tables/work-claim-checks.toml),
#: each with the group it holds for: an empty word for a kind minted without
#: a group, ``"0"`` for the stories of the standing epic, and ``"*"`` for a
#: kind minted under any group. The table's sentence is the tie
#: (``tests/unit/test_team_mint_sites.py::test_s_kinds_tie``).
KINDS: dict[str, str] = {
    "epic": "",
    "change-request": "",
    "idea": "",
    "spike-ledger-entry": "",
    "review-report": "*",
    "story": "0",
}

#: The remedy a lost push answer names: the entry joined ``sync.unknown``,
#: which the same command's next run settles and recovers.
_UNPUSHED_REMEDY = "run the same command again"

#: The not-ok states the same command's next run settles: the mint repeats
#: after a rival's landing, a lost answer is recovered from the clone
#: record, and a failed round's fault may be gone. A ``refused`` render is
#: not among them: it stands until a person acts (WR-team-mint-8).
_RERUN_SETTLES = ("busy", "failed")


def minted(kind: str, group: str = "") -> bool:
    """Whether this unit mints ``kind`` with ``group`` — the branch question
    of every site. A kind outside :data:`KINDS` is never minted here; the
    site keeps its own allocator."""
    rule = KINDS.get(str(kind))
    if rule is None:
        return False
    if rule == "*":
        return True
    return str(group) == rule


def through(root, kind: str, group: str, values, render, *, found=None, run: str = "") -> dict:
    """Mint one id for a site, never raising. Calls
    :func:`vsdd.state.minting.mint`; when it does not succeed and ``found``
    is given, ``found()`` is asked — after the mint, never before — and a
    pair ``(id, path)`` it returns means another clone, or an earlier call,
    made what was asked for. Every path answers ``ok``, ``state``, ``id``,
    ``path``, ``error`` and ``remedy``."""

    def _answer(ok: bool, state: str, *, ident: str = "", path: str = "",
                error: str = "", remedy: str = "") -> dict:
        return {
            "ok": bool(ok),
            "state": str(state),
            "id": str(ident),
            "path": str(path),
            "error": str(error),
            "remedy": str(remedy),
        }

    from . import minting as mt

    try:
        answer = mt.mint(root, str(kind), str(group), dict(values or {}),
                         render, run=str(run or ""))
    except Exception as exc:  # noqa: BLE001 — the mint never raises, nor do we
        return _answer(False, "failed", error=str(exc), remedy=_UNPUSHED_REMEDY)
    state = str(answer.get("state", ""))
    if answer.get("ok"):
        return _answer(True, state, ident=answer.get("id", ""),
                       path=answer.get("path", ""))
    if found is not None:
        try:
            pair = found()
        except Exception as exc:  # noqa: BLE001 — a finder's fault is ours to answer
            return _answer(False, "failed", error=str(exc),
                           remedy=_UNPUSHED_REMEDY)
        if pair is not None:
            ident, path = pair
            return _answer(True, "found", ident=ident, path=path)
    remedy = str(answer.get("remedy", ""))
    if state == "unpushed" or (not remedy and state in _RERUN_SETTLES):
        # M-MINT carries the same-command remedy on every not-ok path whose
        # state the same command settles: a lost answer, a busy mint, a
        # failed one. A render refusal keeps the site's own remedy — it
        # stands until a person acts, and no rerun settles it
        # (WR-team-mint-8).
        remedy = _UNPUSHED_REMEDY
    return _answer(False, state, ident=answer.get("id", ""),
                   path=answer.get("path", ""),
                   error=answer.get("error", ""), remedy=remedy)


def line(result: dict) -> str:
    """The M-MINT message for a result of :func:`through` that answered
    ``ok`` false: it names the state, the fault and the remedy a person
    runs, the fault and the remedy parted by ``; `` so a remedy with a
    verb of its own is read as the remedy (every remedy a refusal prints
    is runnable)."""
    detail = "; ".join(
        one
        for one in (str(result.get("error", "")), str(result.get("remedy", "")))
        if one
    )
    return f"no id was taken ({result.get('state', '')}): {detail}".rstrip()

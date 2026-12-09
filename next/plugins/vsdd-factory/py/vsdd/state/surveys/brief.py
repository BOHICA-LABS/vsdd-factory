"""``checkpoint brief`` and the ``discover`` assess close (plan
survey-plan.md 3.3; [[command:checkpoint-brief]]).

Takes no run. Opens the cycle and the ``brief`` decision when the person
says the draft is ready; the checkpoint of ``discover`` in assess mode does
the same through :func:`open_brief`.
"""

from __future__ import annotations

from ..store import root_of

__all__: list[str] = []

#: The one home of the brief path (WR-survey-plan-25): the route reads it.
BRIEF_REL = ".factory/specs/product/brief.md"

_BRIEF_REL = BRIEF_REL


def open_brief(root, *, session: str = "", run: str = "", assessment: str = "") -> dict:
    """The one opener of a cycle: the ``brief`` decision opened, the cycle
    with it when none is. Returns the checkpoint-result shape, with the
    cycle the decision opened in beside the rows (WR-survey-plan-C2-6)."""
    from ...config import ConfigError, load
    from ..artifacts import check_paths
    from ..cycles import cycle_next_id, cycle_open, cycles_open
    from ..decisions import decision_open
    from ..digests import digest
    from ..store import StoreError
    from ...gates.baseline import BaselineError
    from .feature import baseline_of  # the name the feature survey stores (fix-feature-baseline-C2-1)

    root = root_of(root)
    config = None
    try:
        config = load(root / ".factory" / "factory.toml")
    except (ConfigError, OSError):
        config = None

    def result(ok: bool, status: str, progress: bool, error: str = "",
               decisions=None, cycle: str = "") -> dict:
        from ...cli.dispatch import empty_of

        out = empty_of("checkpoint-result")
        out.update({
            "ok": ok,
            "error": error,
            "status": status,
            "progress": progress,
            "decisions": list(decisions or []),
            "cycle": cycle,
            "next": _next(root),
            # The team keys this unit's schemas declare, at their empty
            # spellings: a producer of the shape answers every key the
            # schema knows (finding WR-team-claims-1).
            "sync": None,
            "not_pushed": [],
            "uncommitted": [],
        })
        return out

    brief_rel = _BRIEF_REL
    open_cycles = cycles_open(root)
    # 3.3 row 1: the product cycle opens beside a hotfix one; only another
    # kind refuses.
    others = [
        c for c in open_cycles
        if str(c.get("kind", "")) not in ("product", "hotfix")
    ]
    if others:
        return result(False, "", False, f"cycle {others[0].get('id', '')} is open")
    problems = check_paths(root, [brief_rel], config=config)
    if problems:
        return result(False, "", False, f"the brief {brief_rel} is not readable: "
                                        f"{problems[0]}")
    products = [c for c in open_cycles if c.get("kind") == "product"]

    try:
        file_digest = digest([brief_rel], root=root)
    except StoreError as exc:
        return result(False, "", False, f"the brief cannot be digested: {exc}")

    # The checkpoint's own refusals, asked before the first write: the ask
    # reads, it writes nothing, opens no cycle and no decision; that this
    # ask and the close's own answers agree, state for state, is what
    # tests/unit/test_hub_run_repos.py::
    # test_the_brief_answers_agree_with_the_checkpoint holds
    # (co-final-product-401-C2-1).
    refusal = brief_refusal(root)
    if refusal:
        return result(False, "", False, refusal)

    opened = None
    if not products:
        # The baseline is read before anything is written, so a record that
        # cannot serve refuses with a typed line instead of a crash
        # (co-final-product-44-C1-1); the name is the feature survey's own
        # (fix-feature-baseline-C2-1). Beside a record that fails its
        # schema, one the store cannot read answers the same typed line,
        # never the exit-2 internal error (ORCH-934): the store's own error
        # class, as state/surveys/verify.py::scope reads.
        from ..preconditions import baseline_line

        try:
            baseline = baseline_of(root)
        except (BaselineError, StoreError) as exc:
            return result(False, "", False, baseline_line(root, exc))
        try:
            opened = cycle_open(
                root, kind="product", title="a product cycle", request="brief",
                id=cycle_next_id(root, "product"),
                baseline=baseline,
            )
        except StoreError as exc:
            return result(False, "", False, f"the cycle could not open: {exc}")

    cycle_id = products[0].get("id", "") if products else opened.get("id", "")

    packet = _packet(file_digest, assessment)
    try:
        record = decision_open(
            root, cycle=str(cycle_id), kind="brief", packet=packet,
            files=[brief_rel], digest=file_digest,
        )
    except StoreError as exc:
        return result(False, "", False, f"the brief decision could not open: {exc}")
    flushed = _flush(root)
    error = ""
    if not flushed.get("ok", False) and flushed.get("state") in ("failed", "partial"):
        # Loud, not silent: the decision stands, the answer names the flush.
        error = f"the flush is {flushed.get('state', 'failed')}: {flushed.get('error', '')}"
    row = {
        "id": str(record.get("id", "")),
        "kind": str(record.get("kind", "")),
        "summary": _packet_summary(root, str(cycle_id), str(record.get("id", ""))),
    }
    # The cycle rides beside the rows, never on one (WR-survey-plan-C2-6):
    # the caller that needs it — the assess close's own ctx.opened copies —
    # marks it there (surveys/discover.py).
    return result(True, "needs_human", bool(opened is not None), error, [row],
                  cycle=str(cycle_id))


def brief_refusal(root) -> str:
    """What the brief flow's own close — :func:`open_brief`, the
    ``checkpoint brief`` the ``/vsdd-factory:brief`` remedy ends with —
    refuses before it opens the decision, asked without writing: the one
    home of the checkpoint's refusals of the cycles and of the ``brief``
    decision's state (co-final-product-401-C2-1). ``""`` where the
    checkpoint goes on and opens the decision — no cycle of a kind other
    than product or hotfix open, and the open product cycle's ``brief``
    decision absent, ``open``, settled ``revise``, or one that reads
    ``stale`` after the brief was edited — and otherwise the checkpoint's
    own sentence: a cycle of another kind open, an ``approved`` decision,
    a settled ``drop`` (status ``rejected``), and a decision record the
    store cannot read, named by the store's own words and the record's
    path (a typed refusal, never the exit-2 internal error: ORCH-2053, as
    for the baseline record since ORCH-934). The refusals of the brief
    file and of the baseline record are not this function's: the flow's
    own work cures them, where they stand. :func:`open_brief` asks it
    before its first write and the gate reads it through
    :func:`brief_settles`, so neither drifts from the close; the leg
    tests/unit/test_hub_run_repos.py::
    test_the_brief_answers_agree_with_the_checkpoint holds the answers
    against the close, state for state."""
    from ..cycles import cycles_open
    from ..store import StoreError

    open_cycles = cycles_open(root)
    others = [
        c for c in open_cycles
        if str(c.get("kind", "")) not in ("product", "hotfix")
    ]
    if others:
        return f"cycle {others[0].get('id', '')} is open"
    products = [c for c in open_cycles if c.get("kind") == "product"]
    if not products:
        return ""
    cycle_id = str(products[0].get("id", "") or "")
    try:
        state = _brief_state(root, cycle_id)
    except StoreError as exc:
        return f"the decisions cannot be read: {exc}"
    if state == "approved":
        return "a brief decision is already approved"
    if state in ("drop", "rejected"):  # the brief's drop choice settles rejected
        return ("the brief was dropped; close the cycle: vsdd cycle close "
                f"--cycle {cycle_id}")
    return ""


def _brief_state(root, cycle_id: str) -> str:
    """The open product cycle's ``brief`` decision's state: ``""`` absent,
    else the decision's read: ``approved``, ``drop``, ``revise`` or
    ``open``. A corrupt record read rises (5.1)."""
    from ..decisions import decision_status, decisions_list

    for qualified, _record in decisions_list(root, cycle=cycle_id, kind="brief"):
        return decision_status(root, qualified) or "open"
    return ""


def brief_settles(root, cycle_id) -> tuple[bool, str]:
    """What the brief flow's own close — :func:`open_brief`, the
    ``checkpoint brief`` the ``/vsdd-factory:brief`` remedy ends with —
    does with the cycle's ``brief`` state: the gate's ask
    (co-final-product-401-C1-1), read at the one home of what the
    checkpoint refuses, :func:`brief_refusal`. ``(True, '')`` where the
    checkpoint accepts the state and opens the decision again — the
    decision absent (``''``), ``open``, settled ``revise``, or one that
    reads ``stale`` after the brief was edited — and ``(False,
    <refusal>)`` where it refuses, the checkpoint's own sentence: a
    settled ``drop`` (status ``rejected``) and an ``approved`` one among
    them, a cycle of another kind than product or hotfix open, and a
    decision record the store cannot read, the store's own words with the
    record's path."""
    del cycle_id  # the one home reads the store itself
    refusal = brief_refusal(root)
    if refusal:
        return False, refusal
    return True, ""


def _packet_summary(root, cycle: str, ident: str) -> str:
    """The one-line question of the packet: the schema's decision row
    carries ``{id, kind, summary}``."""
    from ..cycles import cycle_dir

    path = cycle_dir(root, cycle) / "decisions" / f"{ident}.md"
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if stripped and not stripped.startswith("# "):
                return stripped
    except OSError:
        return ""
    return ""


def _packet(file_digest: str, assessment: str) -> str:
    text = (
        "# brief\n\nApprove the brief to open the specification.\n\n"
        f"## What is decided\n\nThe brief draft at `.factory/specs/product/"
        f"brief.md` (digest {file_digest}). Settle with `vsdd decide brief "
        "approve`.\n"
    )
    if assessment:
        text += "\n## The assessment\n\n" + assessment.strip() + "\n"
    return text


def _flush(root) -> dict:
    from ..commits import flush

    return flush(root, "checkpoint brief")


def _next(root) -> dict:
    try:
        from ..route import next_step

        return next_step(root)
    except Exception:
        return {"kind": "human", "command": "", "args": {
            "reason": "the route could not be computed"}}

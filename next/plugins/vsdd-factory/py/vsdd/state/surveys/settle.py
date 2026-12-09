"""The shared settle step: what every locking frame's survey does once the
lock is held (plan survey-plan.md 5.2; decisions D3, D9; findings RI-2,
CL-R2, P3REQ-08, P3OPS-08).

The rows run after the ``settle`` step of the survey and after the
``assess`` step of the checkpoint. A refusal of ``apply_selection`` or
``toolchain_apply`` never stops the survey: it starts, and the reason is in
``config.notes`` (5.1).
"""

from __future__ import annotations

from . import Row

__all__: list[str] = []

#: The head sentence of the reopen packet (D9), at its one name: the
#: builder below builds the packet's head from it, and the decision gate
#: (:func:`vsdd.state.decisions._cap_packet_reopened`) reads the same name
#: for the packet's own telling (ORCH-1153; co-final-product-190-r2-C2-3).
#: A packet of a real close carries a verdict in its head; this one does
#: not.
REOPEN_PACKET_HEAD = (
    "The approved specification reads stale: what it approved has changed "
    "since the approval."
)


def _settle(ctx) -> None:
    """The mark (CL-R2, P3REQ-08), the revise clearance (D3), the
    amendment clearance (ORCH-1492), the toolchain, the idea selection
    (RI-2), and the stale specification opened again (D9)."""
    _mark_amendment(ctx)
    _clear_revised(ctx)
    _clear_amendment(ctx)
    _apply_toolchain(ctx)
    _apply_selection(ctx)
    reopen_stale_spec(ctx)


def _amend_review(ctx) -> None:
    """ORCH-1492: the review stage of an amendment run is owed again — the
    two pages name the reviews and checks among the stages an amendment
    runs again — but the review verdict's overlay
    (:func:`row_stages._stages_row`) reads ``review`` done from the
    pre-amendment records. This row is an answer row: the survey's answer
    step copied the done measurement, and this row unmakes the overlay's
    stage from the copy, so the script the answer is handed plays the
    review loop over the amended set. The one predicate — the amendment's
    review was entered (:func:`feature._review_entered`, the review loop's
    records of a run begun at or after the later of the receipt and the
    newest settled revise, hold or direct of a decision of the cycle's
    feature frame, whose step method is one the verdict counts) — decides:
    where such a run entered the review
    loop — a resume after a kill plays no review twice — the measured
    review stands and nothing is taken out. The checkpoint's own
    measurement keeps the overlay untouched: there the verdict is the
    close's judge (ORCH-754), and the close is what stores the amendment's
    verdict after the review this run played."""
    if ctx.frame.workflow != "feature":
        return
    from .done import amendment_point

    if not amendment_point(ctx.root, ctx.cycle):
        return
    from .feature import _review_entered

    if _review_entered(ctx):
        return
    done = ctx.output.get("done")
    if isinstance(done, list):
        done[:] = [name for name in done if name != "review"]


def _amend_review_checkpoint(ctx) -> None:
    """ORCH-1637, ruled r3 (R2): at the checkpoint the review of an
    amendment counts only where a run begun at or after the later of the
    newest active request's receipt and the newest settled revise, hold or
    direct of a decision of the cycle's feature frame entered it. The row
    runs behind the verdict's overlay
    (:func:`row_stages._stages_row`, which adds the review the
    pre-amendment verdict lends) and before the close: it takes ``review``
    out of the checkpoint's measurement, so the close rule answers by its
    own line and ``checkpoint_closure`` stamps no ``review`` entry.
    ``checks`` is stamped as its gate measures it."""
    if ctx.frame.workflow != "feature":
        return
    from .feature import _amendments_active, _review_entered

    if not _amendments_active(ctx.root, ctx.cycle):
        return
    if _review_entered(ctx):
        return
    measured = ctx.measured.get("done")
    if isinstance(measured, list):
        measured[:] = [name for name in measured if name != "review"]


def _clear_revised(ctx) -> None:
    """D3: a ``revise`` or ``hold`` settled at T clears the closure entry
    the values' ``stage`` names (default ``review``) and each later one —
    in stored order — whose ``at`` is not after T, and reopens a closed
    closure (5.2's (closed, revise) to open). The run's measurement then
    redoes the cleared stages. An earlier stage's entry keeps its place;
    when the named stage is stored nowhere, the at rule stands for every
    entry."""
    from ..cycles import closure_read, closure_update
    from .done import revise_records

    unit = ctx.subject or ctx.frame.workflow
    records = revise_records(ctx.root, ctx.cycle, unit, ctx.frame.workflow,
                             ctx.frame.decision)
    newest = ""
    for _qualified, record in records:
        settled = str(record.get("settled", "") or "")
        if settled > newest:
            newest = settled
    if not newest:
        return
    stage_values = _revise_stages(records, newest)

    closure = closure_read(ctx.root, ctx.cycle, ctx.frame.workflow, ctx.subject) or {}
    stages = closure.get("stages") or {}
    clear: set = set()
    seen_named = False
    for name, entry in stages.items():
        if not isinstance(entry, dict) or entry.get("state", "") != "done":
            continue
        at = str(entry.get("at", "") or "")
        if not at:
            continue
        if name in stage_values:
            seen_named = True
            clear.add(name)  # the named entry goes whatever its at
        elif seen_named and not at > newest:
            clear.add(name)  # a later one at or before T goes
        elif not seen_named and not stage_values.intersection(stages) \
                and not at > newest:
            clear.add(name)  # the named stage is stored nowhere: the at rule

    if not clear:
        return
    was_closed = str(closure.get("state", "")) == "closed"

    def mutate(record: dict) -> None:
        held = record.get("stages") or {}
        for name in clear:
            held.pop(name, None)
        record["stages"] = held
        if was_closed:
            record["state"] = "open"
            record.pop("closed", None)
            record.pop("decision", None)

    closure_update(ctx.root, ctx.cycle, ctx.frame.workflow, ctx.subject, mutate)


def _revise_stages(records, settled: str) -> set:
    """The stage names the newest revise's values name."""
    names: set = set()
    for _qualified, record in records:
        if str(record.get("settled", "")) != settled:
            continue
        stage = str((record.get("values") or {}).get("stage", "") or "review")
        if stage:
            names.add(stage)
    return names


#: The state of a closure entry the amendment has reopened: no longer
#: ``done`` for every reader that counts done (the survey, the assess
#: step's progress, the checkpoint's keep-stored-at rule), with the ``at``
#: kept — the runless streak's history stands, so the runs that earned the
#: entries are not recounted as runless.
REOPENED = "reopened"


def _clear_amendment(ctx) -> None:
    """ORCH-1492's closure side, by the revise's own mechanism
    (:func:`_clear_revised`): for the feature frame, where
    :func:`done.amendment_point` answers a point, the closure entries of
    :data:`done.AMENDMENT_STAGES` whose ``at`` is not after the point leave
    the done set — rewritten from ``done`` to :data:`REOPENED`, their
    ``at`` kept — and a closed closure is reopened (state ``open``;
    ``closed`` and ``decision`` popped), as the revise's clearance clears
    and reopens. The checkpoint then stamps the re-entered stages anew (the
    keep-stored-at rule reads ``done`` entries alone), the assess step's
    progress reads a re-entered stage as new, and a later revise keeps the
    amendment's entries. A closure whose every done entry is younger than
    the point — the amendment's own work, stamped by its checkpoint — is
    left as it stands: closed stays closed."""
    if ctx.frame.workflow != "feature":
        return
    from ..cycles import closure_read, closure_update
    from .done import AMENDMENT_STAGES, amendment_point

    point = amendment_point(ctx.root, ctx.cycle)
    if not point:
        return
    closure = closure_read(ctx.root, ctx.cycle, ctx.frame.workflow, ctx.subject) or {}
    clear: list = []
    for name, entry in (closure.get("stages") or {}).items():
        if not isinstance(entry, dict) or entry.get("state", "") != "done":
            continue
        at = str(entry.get("at", "") or "")
        if name in AMENDMENT_STAGES and at and not at > point:
            clear.append(name)
    if not clear:
        return
    was_closed = str(closure.get("state", "")) == "closed"

    def mutate(record: dict) -> None:
        held = record.get("stages") or {}
        for name in clear:
            entry = held.get(name)
            if isinstance(entry, dict):
                entry["state"] = REOPENED
        if was_closed:
            record["state"] = "open"
            record.pop("closed", None)
            record.pop("decision", None)

    closure_update(ctx.root, ctx.cycle, ctx.frame.workflow, ctx.subject, mutate)


def _mark_amendment(ctx) -> None:
    from ..store import StoreError
    from ..runs import run_set

    def mark() -> None:
        try:
            run_set(ctx.root, ctx.run_id, amendment=True)
        except StoreError as exc:
            ctx.errors.append(f"the amendment mark could not be stored: {exc}")

    if ctx.frame.workflow == "spec":
        from .spec import frame_config

        if frame_config(ctx).get("amendment"):
            mark()
        return
    if ctx.frame.workflow == "feature" and getattr(ctx, "amendment_mark", False):
        mark()


def _apply_toolchain(ctx) -> None:
    """The approved toolchain file fills the unset keys; applied only under
    the run's lock (T21), and only for a frame that has one. A fault rises
    (5.1); the apply's own refusal is the survey's note. A refusal of the
    file's shape carries the file, so the note names it (ORCH-449); the
    lock, hub and factory.toml refusals are printed as they stand."""
    if not ctx.frame.lock:
        return
    from ..toolchain import toolchain_apply

    result = toolchain_apply(ctx.root)
    if str(result.get("state", "")) == "refused":
        file = str(result.get("file", "") or "")
        error = str(result.get("error", "") or "")
        note = f"{file}: {error}" if file else error
        ctx.errors.append(f"the toolchain could not be applied: {note}")


def _apply_selection(ctx) -> None:
    """RI-2: a settled ``ideas`` decision moves its selected ideas out of
    ``proposed``. Called with the decision's values and settled date. A
    refusal is the survey's note (5.1); any result code the apply answers
    is noted too, never silence (WR-survey-plan-19). A corrupt record read
    or an invalid configuration rises (5.1)."""
    from ...config import load
    from ..decisions import decision_status, decisions_list
    from ..store import StoreRefused

    pairs = decisions_list(ctx.root, kind="ideas")
    approved = [
        (qualified, record)
        for qualified, record in pairs
        if decision_status(ctx.root, qualified) == "approved"
    ]
    if not approved:
        return
    from ..decisions import order_key

    approved.sort(key=order_key(approved))
    _qualified, record = approved[-1]
    values = record.get("values") or {}
    decided = str(record.get("settled", "") or "")[:10]  # a YYYY-MM-DD date
    if not values or not decided:
        return
    try:
        from ..registers import apply_selection

        result = apply_selection(
            ctx.root, values, decided,
            config=load(ctx.root / ".factory" / "factory.toml"), wait=3.0,
        )
    except StoreRefused as exc:
        ctx.errors.append(f"the idea selection could not be applied: {exc}")
        return
    code = str(((result or {}).get("code", "")) or "")
    if code:
        ctx.errors.append(
            f"the idea selection could not be applied: "
            f"{result.get('error') or code}"
        )


def stale_approved_spec(root, cycle: str = "") -> tuple | None:
    """The latest ``spec`` decision stored ``approved`` that reads ``stale``:
    ``(qualified, record)``, else ``None`` — the one reading the reopening
    below, the story survey's refusal (D1) and the status ``spec-stale`` row
    share (WR-survey-story-10; decision_status's own store errors answer
    ``None``, a corrupt record is the caller's to name). ``cycle`` narrows
    the search to that cycle's own decisions; ``""`` reads every cycle's."""
    from ..decisions import decision_read, decision_status as status_of
    from ..store import StoreError

    found = _latest_spec(root, cycle)
    if found is None:
        return None
    qualified, record = found
    if record.get("status") != "approved":
        return None
    try:
        if status_of(root, qualified) != "stale":
            return None
    except StoreError:
        return None
    return qualified, decision_read(root, qualified)


def _latest_spec(root, cycle: str) -> tuple | None:
    """The newest ``spec`` decision, by the records' stored places
    (T-ORDER): the cycle's own when a cycle is given, else the project's
    (:func:`decisions.latest_decision`)."""
    from ..decisions import decisions_list, latest_decision, order_key

    if not cycle:
        return latest_decision(root, "spec")
    pairs = decisions_list(root, kind="spec", cycle=cycle)
    if not pairs:
        return None
    pairs.sort(key=order_key(pairs))
    return pairs[-1]


def reopen_stale_spec(ctx) -> None:
    """D9: a latest ``spec`` decision stored ``approved`` that reads
    ``stale`` is opened again, in its cycle, once — the record file committed
    and unchanged; else nothing is replaced: "flush first" (5.3)."""
    from ..cycles import committed_and_unchanged
    from ..digests import spec_digest

    read = stale_approved_spec(ctx.root, ctx.cycle)
    if read is None:
        return
    qualified, _record = read
    cycle = qualified.split("@", 1)[1]
    rel = f"cycles/{cycle}/decisions/spec.json"
    if not committed_and_unchanged(ctx.root, rel):
        from . import Stop

        raise Stop(
            "the approved specification reads stale but its record is not "
            "committed: flush first"
        )
    changed = _changed_since(ctx.root, cycle)
    lines = [f"- {name}" for name in changed] or ["- (no tracked file changed)"]
    # The packet is built under the same budget rule as surveys/packet.py's
    # own builder (fix-spec-files-C1-3): the head, the sentence and the
    # choice section are paid first and are never cut, and the changed-file
    # lines fit into the bytes that are left of the same budget, whole lines
    # dropped from their tail, the cut named "(and N more)" as packets.fit
    # names it — so no packet crosses the store's PACKET_CAP, and a wide
    # specification set cannot leave its decision approved but stale.
    from ..packets import fit as _fit
    from .packet import _BUDGET

    head = (
        f"# spec\n\n{REOPEN_PACKET_HEAD}\n\n## What is decided\n\nApprove the "
        "specification again, or revise.\n\n"
    )
    section = "## The files changed since the approval\n\n"
    spent = len(head.encode("utf-8")) + len(section.encode("utf-8"))
    block, _evidence = _fit(lines, [], max(_BUDGET - spent, 0))
    fitted = block.removeprefix("## What is decided\n").removesuffix("\n\n")
    last = fitted.rsplit("\n", 1)[-1]
    if last.startswith("(and ") and last.endswith(" more)"):
        # The fit cut the tail: after the cut, the count of the whole set
        # (no command of the tool lists the changed specification files,
        # so the sentence gives the count only).
        fitted += (
            "\n\n"
            f"{len(lines)} specification files changed since the approval in all."
        )
    packet = head + section + fitted + "\n"
    digest, files = spec_digest(ctx.root)
    from ..decisions import decision_open

    decision_open(ctx.root, cycle=cycle, kind="spec", packet=packet, digest=digest,
                  files=files)


def _changed_since(root, cycle: str) -> list[str]:
    """The specification files changed since the approval (D9): ``git diff
    --name-only`` over ``specs`` against the decision record's own commit —
    edited and deleted tracked files alike — plus the untracked
    specification files (the plan's section 4 facts). The record may have
    been recommitted without a specification change since (this survey's
    own flush does), so the record's previous commit stands in when the
    newest diff is empty. A git fault rises to the caller (5.1)."""
    import subprocess

    state = root / ".factory"
    rel = f"cycles/{cycle}/decisions/spec.json"
    names: list[str] = []
    bases = _record_commits(state, rel)
    for base in bases[:2]:  # the record's last two commits
        diff = subprocess.run(
            ["git", "diff", "--name-only", "-z", base, "--", "specs"],
            cwd=str(state), check=True, capture_output=True, timeout=30,
        )
        names += [
            _spec_rel(name)
            for name in diff.stdout.decode("utf-8", "replace").split("\0")
            if name
        ]
        if names:
            break
    others = subprocess.run(
        ["git", "ls-files", "-z", "--others", "--exclude-standard", "--", "specs"],
        cwd=str(state), check=True, capture_output=True, timeout=30,
    )
    names += [
        _spec_rel(name)
        for name in others.stdout.decode("utf-8", "replace").split("\0")
        if name
    ]
    return sorted(set(names))


def _record_commits(state, rel: str) -> list[str]:
    """The commits of the state branch that touched the record file,
    newest first; empty before the record's first commit."""
    import subprocess

    done = subprocess.run(
        ["git", "log", "-n", "5", "--format=%H", "--", rel],
        cwd=str(state), check=True, capture_output=True, timeout=30,
    )
    return [
        line for line in done.stdout.decode("utf-8", "replace").split() if line
    ]


def _spec_rel(name: str) -> str:
    return name[len("specs/"):] if name.startswith("specs/") else name


def _state_rel(name: str) -> str:
    return name[len(".factory/"):] if name.startswith(".factory/") else name


def _checkpoint_reopen(ctx) -> None:
    """D9 by the checkpoint, before the close rule is judged."""
    reopen_stale_spec(ctx)


def hold(root, cycle: str, story: str) -> dict | None:
    """The story's hold (P3OPS-14 part 2, plan widen/wave-2/survey-story.md
    3.1; D2): the first ``active`` request of the cycle whose decision is
    this story's ``blocked.<story>`` or ``spec-gap.<story>``, as
    ``{request, decision, spike}``; ``None`` when none. The hold reads
    requests, not decisions: the story is held until
    :func:`requests_reconcile` marks the request ``done``, so the cycle's
    requests are brought level first — a settled decision whose request was
    never written has it written here, and a spike closed after the request
    was received releases the story (CY D10).

    Raises ``StoreError`` (WR-survey-story-3): ``StoreCorrupt`` for a
    request file that does not parse or validate, ``StoreBusy`` when
    ``flush.lock`` is held by another process for the reconcile, and
    ``StoreRefused`` from a reconcile it cannot complete. The route reads
    the write-free :func:`held_by` instead; this function is the survey's.
    """
    from ..requests import requests_reconcile

    if not cycle:
        return None
    requests_reconcile(root, cycle)
    return held_by(root, cycle, story)


def held_by(root, cycle: str, story: str) -> dict | None:
    """The read-only hold (WR-survey-story-2): the request :func:`hold`
    would answer, judged without taking ``flush.lock`` and without writing
    one file — the route's and the status's reading. D10's release is
    judged through the same predicate the reconcile marks it by
    (:func:`requests.spike_release_due`), so a spike closed after the
    request's ``received`` releases the story here as the next survey's
    reconcile would write it. Raises only ``StoreCorrupt``."""
    from ..requests import requests_list, spike_release_due

    if not cycle:
        return None
    wanted = (f"blocked.{story}", f"spec-gap.{story}")
    for item in requests_list(root, cycle=cycle, status="active"):
        if str(item.get("decision", "")) not in wanted:
            continue
        if item["kind"] == "spike" and spike_release_due(root, item):
            continue
        return {
            "request": str(item.get("id", "")),
            "decision": str(item.get("decision", "")),
            "spike": str(item.get("spike", "")),
        }
    return None


ROWS = [
    Row("survey", "settle", "settle_shared", _settle),
    Row("survey", "answer", "amend_review", _amend_review),
    Row("checkpoint", "assess", "reopen_stale_spec", _checkpoint_reopen),
    Row("checkpoint", "assess", "amend_review_checkpoint",
        _amend_review_checkpoint),
]

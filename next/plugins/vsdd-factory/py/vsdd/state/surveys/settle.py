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


def _settle(ctx) -> None:
    """The mark (CL-R2, P3REQ-08), the revise clearance (D3), the
    toolchain, the idea selection (RI-2), and the stale specification
    opened again (D9)."""
    _mark_amendment(ctx)
    _clear_revised(ctx)
    _apply_toolchain(ctx)
    _apply_selection(ctx)
    _reopen_stale_spec(ctx)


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
    (5.1); the apply's own refusal is the survey's note."""
    if not ctx.frame.lock:
        return
    from ..toolchain import toolchain_apply

    result = toolchain_apply(ctx.root)
    if str(result.get("state", "")) == "refused":
        ctx.errors.append(f"the toolchain could not be applied: {result.get('error', '')}")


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
    approved.sort(key=lambda pair: str(pair[1].get("settled", "")))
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


def _reopen_stale_spec(ctx) -> None:
    """D9: a latest ``spec`` decision stored ``approved`` that reads
    ``stale`` is opened again, in its cycle, once — the record file committed
    and unchanged; else nothing is replaced: "flush first" (5.3)."""
    from ..cycles import committed_and_unchanged
    from ..decisions import decision_status as status_of
    from ..digests import spec_digest

    read = _readable_spec(ctx)
    if read is None:
        return
    qualified, record = read
    if record.get("status") != "approved":
        return
    if status_of(ctx.root, qualified) != "stale":
        return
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
    packet = (
        "# spec\n\nThe approved specification reads stale: what it approved has "
        "changed since the approval.\n\n## What is decided\n\nApprove the "
        "specification again, or revise.\n\n## The files changed since the "
        "approval\n\n" + "\n".join(lines) + "\n"
    )
    digest, files = spec_digest(ctx.root)
    from ..decisions import decision_open

    decision_open(ctx.root, cycle=cycle, kind="spec", packet=packet, digest=digest,
                  files=files)


def _readable_spec(ctx):
    from ..decisions import decision_read, decisions_list

    pairs = decisions_list(ctx.root, kind="spec", cycle=ctx.cycle or None)
    if not pairs:
        return None
    pairs.sort(key=lambda pair: str(pair[1].get("opened", "")))
    qualified, _record = pairs[-1]
    return qualified, decision_read(ctx.root, qualified)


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
    _reopen_stale_spec(ctx)


ROWS = [
    Row("survey", "settle", "settle_shared", _settle),
    Row("checkpoint", "assess", "reopen_stale_spec", _checkpoint_reopen),
]

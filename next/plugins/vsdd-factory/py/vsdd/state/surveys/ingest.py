"""The ``ingest`` frame (plan survey-plan.md 3.1, 3.2; decisions D4, D8;
promise P4)."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

__all__: list[str] = []

from . import Frame  # noqa: E402

#: The inventory cap of D4.
INVENTORY_ROWS = 60

_LANGUE = (".py", ".js", ".mjs", ".ts", ".go", ".rs", ".java", ".rb", ".c", ".h",
           ".cpp", ".hpp", ".cs", ".sh", ".md")

FRAME = Frame(
    workflow="ingest",
    lock=True,
    options=("subject", "guidance"),
    preconditions=("reference_present",),
    gates=(("coverage", "ingest"),),
    decision="spec",
    module=sys.modules[__name__],
)

#: The sections of the project ingest's ``spec`` packet, in the design's
#: order (rewrite/spec/workflows/ingest.md, "Produces"; ORCH-112, ruling 2):
#: the report's parts first — the low-confidence areas and any critical
#: security finding — then the recovered contract set, the measured
#: baseline's parts, the toolchain lines the approval will write, and the
#: tool's verdict of the review last (ORCH-686). Each pair's second half is
#: the line the section prints when neither its field nor its rows hold
#: data, in the part's own words — for the review, what is true when no
#: review pass stands.
PACKET_SECTIONS = (
    ("confidence", "no low-confidence area and no critical security finding "
                   "is named"),
    ("contracts", "the recovered contract set is empty"),
    ("baseline", "the measured baseline has no part on record"),
    ("toolchain", "the recovered toolchain holds no command the "
                  "configuration lacks"),
    ("review", "the recovered baseline has no review pass on record"),
)

#: ORCH-181: above "## How to decide", the sentence under which the packet
#: prints the recovered commands the person may set before the approval.
PACKET_RECOVERY = ("Set these before you approve: the baseline is taken again "
                   "at the next survey of a cycle.")

#: ORCH-185: what an approval starts, after the choices and before the
#: who-settles sentence.
PACKET_AFTER = "After approve: start work with /vsdd-factory:feature <what you want>."


def frame_config(ctx) -> dict:
    ref = _is_reference(ctx)
    frame = {
        "mode": "reference" if ref else "project",
        "source": _source(ctx) if ref else "",
        "inventory": [] if ref else _hub_inventory(ctx),
    }
    if not ref:
        members = _frame_members(ctx)
        if members is not None:
            frame["members"] = members
    return frame


def _frame_members(ctx) -> list[dict] | None:
    """At a hub the ``[{name, path}]`` of the ``[[repo]]`` entries, the
    member's directory relative to the root (the widening's
    WR-hub-gates-C1-6): the hub sentence of ``workflows/ingest.js`` reads
    ``frame.members``, so the hub prompts fire in a real run. A single
    project holds no key."""
    from ... import hub as vh
    from .steps import config_of

    config = config_of(ctx.root)
    if config is None or not vh.is_hub(config):
        return None
    return [{"name": str(entry.get("name", "")),
             "path": str(entry.get("path", ""))}
            for entry in vh.entries(config)]


def reference_run(root, subject, *, unread: bool = True) -> bool:
    """Whether an ingest run of ``subject`` at ``root`` is a reference run
    (widen-survey-build-r6-C1-1, the rule's one home): the frame ``ingest``
    with a subject that is no member of a hub (WR-hub-state-4) — a subject
    naming a hub's entry is that member's project run, and a run without a
    subject is a project run. Read by ``_is_reference`` and, with the root
    and the subject the step was given, by the gated stage's skip in
    ``row_stages`` and by the frame's done step (``done.stages``). Those two
    ask it with ``unread=False`` (co-final-product-63-r2-C1-1): a run whose
    configuration does not read is no known reference to their skip and
    measures its gate as on the base, while the mode's own reader keeps the
    fallback — ``unread`` is the answer when ``config_of`` reads nothing."""
    subject = str(subject or "")
    if not subject:
        return False
    from ... import hub as vh
    from .steps import config_of

    config = config_of(root)
    if config is None:
        return unread
    if vh.is_hub(config):
        return vh.member_entry(config, subject) is None
    return True


def _samefile(first, second) -> bool:
    """The comparison's one read, under a name of this module's own so a
    test can plant a second spelling of one folder for the span of a
    direct call and no wider."""
    return os.path.samefile(first, second)


#: The helper's folder read, under a name of this module's own with the
#: comparison's reader, so a test can plant a read that fails for one
#: folder for the span of a direct call and no wider.
_stat = os.stat


def _same_or_under(real: Path, folder: Path):
    """Condition (4)'s comparison, asked by identity and not by a spelling
    (ORCH-1135, the world of a disk that folds case): is ``folder`` the
    real path, or does the real path lie under it — ``os.path.samefile``
    on the folder and on the real path and each of its parents, the
    containment ``state/registers.py`` asks where the file system folds
    case. Answers ``True`` or ``False``, and ``None`` where a read leaves
    the answer unknowable: a folder that is not there —
    ``FileNotFoundError`` or ``NotADirectoryError`` of the folder's own
    read — is no parent and answers ``False``; every other error of a
    read, of the folder, of the real path or of one of its parents, is
    ``None`` and the caller asks the gate."""
    try:
        _stat(folder)
    except (FileNotFoundError, NotADirectoryError):
        return False
    except OSError:
        return None
    for candidate in (real, *real.parents):
        try:
            if _samefile(folder, candidate):
                return True
        except OSError:
            # The folder's own read stands above: a failed read here is a
            # read of the real path or of one of its parents — the answer
            # is unknowable and the gate is asked.
            return None
    return False


def _reference_skip(root, subject, run_id) -> bool:
    """Whether the ingest frame's gated stage is skipped at the done step
    and at the row (ORCH-967, the third round's way (A)): the skip of
    ``reference_run`` is a known reference's alone, and never wider. True
    only when all four hold.

    (1) The subject is no member of the hub's file read now —
    ``reference_run`` with ``unread=False``, as the two callers asked it
    before (co-final-product-63-r2-C1-1). (2) A git work tree stands
    under ``.reference/<subject>`` — the survey's own ``reference_present``
    row's test, kept here by its arithmetic and not by a call into
    ``state/preconditions.py``. (3) The run's own record does not name the
    subject as its ``repository`` — a run opened by ``--repo <member>`` is
    that member's project run whatever the hub's file says later. A step
    given no run id cannot know this and takes no skip; a record that is
    not there, and one that cannot be read, is no known reference either.
    (4) The real path of ``.reference/<subject>``, every link followed, is
    no member's folder and lies under none (W7: a link under
    ``.reference/`` to a member's own folder is that member's project run
    at the checkpoint), and — at a hub — is neither the hub's own root nor
    a folder under it outside the hub's own ``.reference`` folder nor that
    folder itself (Y7d: the base's checkpoint asks the gate for the folder
    itself, measured by the real path; the ruling's (iii): those answer as
    the base, whose checkpoint asked the gate; the link to the project
    itself at a single project stays the reference-mode run the second
    round ruled it, V8). Every comparison of the condition is asked by
    identity — ``os.path.samefile`` on the folder and on the real path and
    each of its parents, ``_same_or_under`` — and never by a spelling
    (ORCH-1135: on a disk that folds case ``resolve`` keeps the spelling it
    is given, so one folder reads as two); an error of a read other than
    the asked folder's own absence leaves the answer unknowable and the
    gate is asked, and a folder that is not there is no parent. That
    folder is the hub's real root with the one name ``.reference`` behind
    it, read by its place and never by the real path a link named
    ``.reference`` leads to (ORCH-1046: a ``.reference`` that is itself a
    link into the hub's own tree exempts nothing) — so a real path under
    it and under no member is a known reference whether the entry is the
    clone or a link or a chain of links to it (the ruling's reading of
    (iii): a link under ``.reference/`` to a real clone that stands under
    the hub's own ``.reference/``, in no member's and no project's tree,
    is a known reference).

    Where the function cannot know — a member's folder that cannot be
    resolved, a reference path that cannot be read, a configuration that
    stops reading between the two reads — it answers ``False`` and the
    gate is asked. ``reference_run`` and the frame's mode do not move by
    one byte."""
    if not reference_run(root, subject, unread=False):
        return False
    run_id = str(run_id or "")
    if not run_id:
        return False
    subject = str(subject or "")
    tree = Path(root) / ".reference" / subject
    if not tree.is_dir() or not (tree / ".git").exists():
        return False
    from ..runs import run_read
    from ..store import StoreError

    try:
        record = run_read(root, run_id)
    except StoreError:
        return False
    if record is None:
        return False
    if str(record.get("repository", "") or "") == subject:
        return False
    try:
        real = tree.resolve()
        home = Path(root).resolve()
        reference = home / ".reference"
    except (RuntimeError, OSError):
        return False
    from ... import hub as vh
    from .steps import config_of

    config = config_of(root)
    if config is None:
        return False
    if not vh.is_hub(config):
        return True
    within_home = _same_or_under(real, home)
    if within_home is None:
        return False
    if within_home:
        # The ruling's (iii): a real path that is the hub's own root, or
        # lies under it under no member and outside the hub's own
        # .reference folder, is the base's world — the gate is asked. The
        # comparisons are asked by identity, never by a spelling
        # (ORCH-1135), and an error of a read answers unknowable — the
        # gate is asked. The folder is read by its place, home /
        # ".reference", never by the real path a link named .reference
        # leads to (ORCH-1046: a .reference that is itself a link into
        # the hub's own tree exempts nothing): identity is asked of the
        # entry named .reference only where that entry is a real folder.
        # At a single project the link to the project itself stays the
        # reference-mode run the second round ruled it (V8). Lying under
        # the folder is not lying on it: the folder itself is the base's
        # world too (Y7d, the base's answer measured by the real path).
        under_reference = False
        if not reference.is_symlink() and reference.is_dir():
            under_reference = _same_or_under(real, reference)
            if under_reference:
                try:
                    under_reference = not _samefile(real, reference)
                except OSError:
                    under_reference = False
        if not under_reference:
            return False
    for entry in vh.entries(config):
        try:
            member = vh.member_dir(root, entry)
        except vh.HubError:
            return False
        within_member = _same_or_under(real, member)
        if within_member is None:
            return False
        if within_member:
            return False
    return True


def _is_reference(ctx) -> bool:
    """The mode is reference only for a subject that is no member
    (WR-hub-state-4): at a hub the run's member is ``ctx.site``'s name, and
    a subject naming an entry is that member's project run."""
    return reference_run(ctx.root, ctx.subject)


def _hub_inventory(ctx) -> list[dict]:
    """The inventory rows: at a hub, every member's, the bucket prefixed
    with the member's path (plan widen/wave-4/hub-state.md 3.6); a run with
    ``--repo`` lists that member's rows alone. A single project's rows are
    the root's, as built."""
    from ... import hub as vh
    from .steps import config_of

    config = config_of(ctx.root)
    if config is None or not vh.is_hub(config):
        return _inventory(ctx.root)
    repo = str(getattr(getattr(ctx, "site", None), "name", "") or "")
    rows: list[dict] = []
    if not repo:
        for member in vh.entries(config):
            name = str(member.get("name", ""))
            prefix = _member_prefix(member)
            for row in _inventory(_member_dir_of(ctx.root, member, name)):
                row["dir"] = f"{prefix}/{row['dir']}"
                rows.append(row)
        return rows
    entry = vh.member_entry(config, repo) or {}
    prefix = _member_prefix(entry)
    for row in _inventory(_member_dir_of(ctx.root, entry, repo)):
        row["dir"] = f"{prefix}/{row['dir']}"
        rows.append(row)
    return rows


def _member_prefix(entry: dict) -> str:
    """The member's path as the entry spells it (3.6: the rows are
    ``<member path>/<dir>``)."""
    return str(entry.get("path", "") or "").rstrip("/") or "."


def _member_dir_of(root, entry: dict, name: str):
    from ...hub import member_dir

    # No handler for a bad entry: the survey's site row refuses a bad entry
    # first (SH.site), so this lookup cannot meet one (WR-hub-state-16).
    return member_dir(root, entry)


def _source(ctx) -> str:
    """WB-wf-ingest-3: a reference run's ``source`` is the clone's absolute
    root (``<root>/.reference/<subject>``) when the clone is there; the
    reference's name alone would lean on the script resolving it. A project
    run answers ``''`` — the script's fallback takes the project
    directory."""
    if not ctx.subject:
        return ""
    clone = ctx.root / ".reference" / ctx.subject
    return str(clone) if clone.is_dir() else ctx.subject


def decision_kind(ctx) -> str:
    """A reference ingest closes with no decision (D8); a member's project
    run ends at the hub's one ``spec`` decision as the hub-level run does
    (ORCH-903, the round co-final-product-209's ruling (1a)) — the kind is
    the frame's mode, never the bare subject."""
    return "" if _is_reference(ctx) else "spec"


def gate_hold_note(ctx, measured) -> str:
    """At a hub the ingest gate cannot measure until ``hub-gates`` builds
    the gate's hub half: its refusal is reported with the gated coverage
    stage not done, the reason as a note, instead of ending the survey
    (WR-hub-state-4). The gate's answer is reshaped to measured-not-passed
    (D2), which the staged rows reuse. A failure the gate measured is no
    note."""
    if measured.get("state") != "failed":
        return ""
    from ... import hub as vh
    from .steps import config_of

    config = config_of(ctx.root)
    if config is None or not vh.is_hub(config):
        return ""
    answer = (measured.get("gates") or {}).get("ingest") or {}
    error = str(answer.get("error", "") or "")
    if "the project is a hub" in error or "the specification is approved" in error:
        answer["ok"] = True
        answer["passed"] = False
        return error
    return ""


def close_rule(ctx) -> bool:
    """D8: a project ingest closes like ``spec``; a reference one when its
    ``port-analysis`` is done and its ``disposition`` with it — since the
    WR-5 reorder a run whose disposition blocks or fails closes done
    without the disposition owed and routes to spec, so port-analysis alone
    closes early (WR-wf-ingest-C1-1). A member's project run — a subject
    naming a hub's entry — is a project run here as the frame's mode says
    (ORCH-903, way (A)): it closes by the project rule, never by the two
    reference stages."""
    if _is_reference(ctx):
        done = set(ctx.measured.get("done", []))
        return "port-analysis" in done and "disposition" in done
    done = set(ctx.measured.get("done", []))
    if "review" not in done:
        return False
    for stage, _gate in ctx.frame.gates:
        if stage not in done:
            return False
    return True


def close_detail(ctx) -> dict:
    """The project ingest's ``spec`` packet: the digest and files of the
    recovered specification set, the accepted ADR ids, and the tool's own
    verdict of the unit's review — a review stopped at its cap of 2 names
    the cap and the count in the summary, and each open finding in the
    review section (ORCH-686). A member's project run is given the same
    packet, the digest and files of the hub's specification set and the
    accepted ADR ids (ORCH-903, the ruling's (1a)); a reference run's
    detail holds the review alone. The hub's ``multi`` close borrows this
    detail: its frame runs no review loop, so its review section is empty
    and prints the packet's line for an empty section, never a verdict of
    another perimeter (fix-spec-close-packet-C1-1)."""
    from ..digests import spec_digest
    from . import steps as shared
    from .packet import close_review

    summary, review = close_review(ctx, "the recovered baseline")
    detail: dict = {"summary": summary, "review": review}
    if not _is_reference(ctx):
        from ..store import StoreError

        try:
            digest, files = spec_digest(ctx.root)
            detail["digest"] = digest
            detail["files"] = files
        except StoreError as exc:
            ctx.errors.append(f"the specification digest could not be taken: {exc}")
        detail["accepted"] = sorted(shared.accepted(ctx.root))
    return detail


def checkpoint_closure(ctx) -> None:
    """The ingest unit's closure stores the tool's verdict of its review as
    a story's does (ORCH-686), after the built-in closure write; a
    reference ingest runs no review, and no counted pass writes nothing.
    At a hub, the same close closes every member whose baseline the run's
    gate took (P3REQ-05, ORCH-1442). A checkpoint that closes a member an
    earlier checkpoint of the hub's closed unit left open — the heal —
    says so in its answer (ORCH-1600): the one sentence, only there, in the
    answer's ``notes``, so ``ok`` and the exit code are composed as the
    base composes them — the healing checkpoint does not read as a failed
    run. An ordinary hub-level close answers as the base answered it, and
    the close asks no predicate (the r3 ruling (T1) of
    co-final-product-298-C2-1): the checkpoint of a hub whose unit read
    closed before — a death between the writes, the run typed again after
    a drop of the specification — closes every member whose record stands,
    as the base does, and ``ctx.hub_closed_before`` decides the ``notes``
    alone; a member the survey's heal declines is named in the survey's
    answer, never here."""
    from .packet import store_review_verdict

    store_review_verdict(ctx)
    close_members_baselines(ctx)
    closed = getattr(ctx, "baselined_members", [])
    if closed and getattr(ctx, "hub_closed_before", False):
        ctx.output["notes"] = [_healed_sentence(closed)]


def checkpoint_run(ctx) -> None:
    """ORCH-1600's discriminator, read before this checkpoint's own closure
    step: whether the hub's standing ``ingest`` closure reads closed
    already — closed by an earlier checkpoint of the hub's closed unit,
    which is what left the members the hook closes on this one open (the
    heal's world). A checkpoint of a run with a subject (a member's own,
    the reference's) closes nothing of the hub's and reads nothing."""
    if str(getattr(ctx, "subject", "") or ""):
        return
    from ... import hub as vh
    from ..cycles import STANDING, closure_read
    from ..store import StoreError
    from .steps import config_of

    config = config_of(ctx.root)
    if config is None or not vh.is_hub(config):
        return
    try:
        record = closure_read(ctx.root, STANDING, "ingest", "")
    except StoreError:
        return
    ctx.hub_closed_before = (record is not None
                             and str(record.get("state", "")) == "closed")


def survey_flush(ctx) -> None:
    """The hub-level ingest whose specification is approved, refused before
    the run opens (ORCH-1567, the round co-final-product-298's rule (1));
    the heal stands before the refusal (ORCH-1600, rule (1)). The reader of
    "the specification is approved" is the gate's own —
    :func:`vsdd.state.decisions.spec_approved`, the one
    ``gates/gate_ingest.py``'s refusal reads. The hook runs after the
    opening flush and before ``begin``: no run, no lock, no agent. A run
    with a subject (a member's own, the reference's) is not the refusal's;
    a project that is no hub is not either; and where the specification is
    not approved — after a revise or a drop among them — the base's road
    stands: the hub-level run is the road there ((g) of the round's
    notes)."""
    if str(getattr(ctx, "subject", "") or ""):
        return
    from ... import hub as vh
    from ..decisions import spec_approved
    from ..store import StoreError
    from . import Stop
    from .steps import config_of, route_next

    config = config_of(ctx.root)
    if config is None or not vh.is_hub(config):
        return
    try:
        approved, _detail = spec_approved(ctx.root)
    except StoreError as exc:
        # C1-4 (the confirm of ORCH-1600): an unreadable approved state is
        # the refusal family of row_hub._set_amendment — the run it would
        # open holds no amendment where one is owed and could not end.
        # Refused before the run opens.
        raise Stop(
            "the specification's approved state cannot be read "
            f"({exc}); the run would hold no amendment where one is owed "
            "and could not end"
        ) from exc
    if not approved:
        return
    # the survey's close is the heal: the hub's own unit read closed when
    # the run was flushed — this survey opens no run and closes nothing of
    # the hub's own — so the one predicate gates every member here, passed
    # by the caller (the r3 ruling (T1) of co-final-product-298-C2-1)
    before = len(ctx.errors)
    close_members_baselines(ctx, heal=True)
    waiting = members_without_baseline(ctx.root, config)
    route = route_next(ctx.root)
    closed = getattr(ctx, "baselined_members", [])
    if closed:
        # ORCH-1600's rule (1): the answer names the members the heal
        # closed, and the healed hub answers where its route stands —
        # `multi` after the approval — not the refusal. The sentence rides
        # the answer's error, the one checked-end shape the shipped
        # script's survey branch already ends a run on with nothing opened
        # (its early return, the run id empty: no agent starts, and the
        # run ends on the survey's next); no line of the script moves.
        # A member the heal declines is named beside the healed sentence,
        # in the same error — the Stop, not ctx.errors, is what reaches
        # the answer here.
        message = _healed_sentence(closed)
        declined = ctx.errors[before:]
        if declined:
            message += "; " + "; ".join(declined)
        raise Stop(message, fields={"next": route})
    raise Stop(_hub_refusal(waiting), code=1, fields={"next": route})


def _healed_sentence(names: list[str]) -> str:
    return ("the members " + ", ".join(names)
            + " are baselined by the records this run took")


def _hub_refusal(waiting: list[str]) -> str:
    """The refusal's sentence, word for word where a member holds no
    baseline (the rider of ORCH-1567), with the members named; where every
    member holds its baseline, the sentence names the route's answer."""
    head = ("the specification is approved: a hub-level ingest cannot be "
            "measured now")
    if not waiting:
        return head + ("; every member holds its baseline: the hub's route "
                       "answers the next stage")
    commands = ", ".join(f"vsdd survey ingest --repo {name}"
                         for name in waiting)
    return (head + "; ingest each member that holds no baseline by its own "
            "run: " + commands)


def members_without_baseline(root, config) -> list[str]:
    """The one reader of "a member that holds no baseline" (ORCH-1567's
    rule (2), the round co-final-product-298's): the hub's names in file
    order that co-final-product-284's own reader —
    :func:`vsdd.state.surveys.feature.members_without_baseline` — reads
    unbaselined: the member's standing ``ingest`` closure closed with its
    record, or its ``import`` closure the same way. This module keeps no
    rule of its own, so the two readers cannot drift: the route, the
    survey's refusal, the row's ``its baseline stands`` seat and the
    route's last branch all ask this one reader, so no command the survey
    or the route prints is refused when it is typed. ``config`` rides for
    the callers' signatures; the reader loads the hub's file itself."""
    from .feature import members_without_baseline as _feature_reads

    del config
    return list(_feature_reads(root))


def _inventory(root) -> list[dict]:
    """At most 60 rows ``{dir, files, languages}`` from ``git ls-files -z``,
    depth 2, the rest as ``(other)`` (D4)."""
    try:
        done = subprocess.run(
            ["git", "ls-files", "-z"],
            cwd=str(root), check=True, capture_output=True, timeout=30,
        )
        names = [name for name in done.stdout.decode("utf-8", "replace").split("\0") if name]
    except Exception:
        return []
    rows: dict[str, dict] = {}

    def bucket_of(path: str) -> str:
        parts = path.split("/")
        if len(parts) <= 2:
            return "/".join(parts[:-1]) or "(root)"
        return "/".join(parts[:2])

    for name in names:
        if name.startswith(".factory/"):
            continue
        bucket = bucket_of(name)
        row = rows.setdefault(bucket, {"dir": bucket, "files": 0, "languages": set()})
        row["files"] += 1
        for suffix in _LANGUE:
            if name.endswith(suffix):
                row["languages"].add(suffix.lstrip("."))
                break
        else:
            if "." in name.rsplit("/", 1)[-1]:
                row["languages"].add(name.rsplit(".", 1)[-1][:8])
    out = []
    for bucket in sorted(rows):
        row = rows[bucket]
        out.append({
            "dir": bucket,
            "files": row["files"],
            "languages": sorted(row["languages"])[:8],
        })
    if len(out) > INVENTORY_ROWS:
        rest = out[INVENTORY_ROWS - 1:]
        head = out[: INVENTORY_ROWS - 1]
        merged = sum(row["files"] for row in rest)
        return head + [{"dir": "(other)", "files": merged, "languages": []}]
    return out


def close_members_baselines(ctx, heal: bool = False) -> None:
    """P3REQ-05's seam (ORCH-1442; the ruling of 2026-12-07, (J1) as the
    addition narrowed it): at a checkpoint of the hub-level ingest frame at
    a hub — the frame's subject is the hub — where the hub's own ingest
    unit reads closed after the built-in write, by this checkpoint or by an
    earlier one, each member's standing ingest closure that is open is
    closed where its baseline record stands, reads whole by the record's
    own reader and was taken at the member's present head — and, when
    ``heal`` is given, also where no run of the member's own stands behind
    it (:func:`_heal_takes`, C2-1). The caller decides the heal:
    :func:`survey_flush` passes it, and it is the survey's heal alone that
    asks the predicate here (the r3 ruling (T1));
    :func:`checkpoint_closure` does not pass it, so the ordinary close of
    a hub-level checkpoint — the checkpoint's own close and the checkpoint
    of a hub whose unit read closed before alike — closes every member
    whose record stands, ungated, and ``ctx.hub_closed_before`` decides
    the caller's ``notes`` alone. What a member's
    closed closure holds is what the member's own close writes: ``state``
    closed, the close's ``closed`` stamp and the decision pointer — the
    closure's readers are taught no second condition. A member whose record
    does not stand, does not read, or is not at the member's present head
    stays open and is named, and the route then answers as its table says;
    in the heal a member whose own run failed, was abandoned or stands open
    stays open and is named the same way, its road its own run (ORCH-1567's
    rule (2)); no member is ever counted baselined without its record. The
    names this call closed are held on ``ctx.baselined_members``
    (ORCH-1600: the survey's heal and the healing checkpoint name them)."""

    if str(getattr(ctx, "subject", "") or ""):
        return  # the frame's subject is the hub; a member's or a reference run has one
    from ... import hub as vh
    from ..cycles import STANDING, closure_read, closure_update
    from ..store import now as now_stamp
    from .steps import config_of

    config = config_of(ctx.root)
    if config is None or not vh.is_hub(config):
        return
    hub = closure_read(ctx.root, STANDING, "ingest", "")
    if hub is None or str(hub.get("state", "")) != "closed":
        return
    stamp = str(hub.get("closed", "") or "") or now_stamp()
    pointer = str(hub.get("decision", "") or "")
    closed: list[str] = []
    for name in vh.names(config):
        record = closure_read(ctx.root, STANDING, "ingest", name)
        if record is not None and str(record.get("state", "")) == "closed":
            continue
        why = _baseline_shortcoming(ctx.root, name)
        if why:
            ctx.errors.append(f"the member {name} stays open: {why}")
            continue
        if heal and not _heal_takes(ctx.root, name):
            ctx.errors.append(
                f"the member {name} stays open: its own run stands behind "
                f"its record; run survey ingest --repo {name}")
            continue

        def mutate(record: dict, _stamp: str = stamp, _pointer: str = pointer) -> None:
            record["state"] = "closed"
            record["closed"] = _stamp
            if _pointer:
                record["decision"] = _pointer

        closure_update(ctx.root, STANDING, "ingest", name, mutate)
        closed.append(name)
    # ORCH-1600: the callers' answers name the members this call closed —
    # the survey's heal and the healing checkpoint's sentence alike.
    ctx.baselined_members = closed


def _baseline_shortcoming(root, name: str) -> str:
    """Why the member's open closure may not close: ``""`` when its
    baseline record stands, reads whole by the record's own reader and was
    taken at the member's present head — the take's and the gate's own
    readers (:func:`vsdd.gates.baseline.read`,
    :func:`vsdd.gates.hubgate.member_head`), never a second reading of
    either. The record names no run of its own: the head's equality is the
    tie, and it says the same in every world where the member's integration
    branch is the tree the take measured. The member's checkout is asked
    through ``SH.site``, whose hub error (a member not cloned, a member
    behind a link that leaves the project) is caught beside the git error
    and answered as the member's sentence (ORCH-1599)."""
    from ... import hub as vh
    from ...gates import baseline as BL
    from ...gates.hubgate import member_head
    from .. import gitrun
    from .. import hub as state_hub

    try:
        baseline = BL.read(root, "ingest", repo=name)
    except BL.BaselineError as exc:
        return f"its baseline record does not read whole ({exc}); " \
               f"run survey ingest --repo {name}"
    if baseline is None:
        return f"its baseline record does not stand; run survey ingest --repo {name}"
    try:
        head = member_head(state_hub.site(root, name))
    except (gitrun.GitError, vh.HubError) as exc:
        return f"the member's checkout could not be read ({exc})"
    if str(baseline.head) != str(head):
        return (f"its baseline was taken at {baseline.head}, the member's "
                f"head is {head}; the next ingest run measures it again")
    return ""


def _heal_takes(root, name: str) -> bool:
    """C2-1's one predicate: whether the hub-level run's heal may take the
    member ``name`` — a standing record of a hub-level run covers it and no
    standing run record has the member as its subject. Read concretely: the
    member's baseline record stands whole at the member's present head
    (:func:`_baseline_shortcoming` reads ``''`` — the readers of the take
    and of the gate), and no standing run record of the ``ingest`` frame
    carries the member as its subject, so the record the heal leans on was
    taken by the hub-level run's gate and by nothing of the member's own:
    a member whose own run failed, was abandoned or stands open keeps
    ORCH-1567's rule (2)'s road, its own run, and is never counted
    baselined without its review. Called from
    :func:`close_members_baselines` where its ``heal`` argument is given —
    the survey's heal — and by :func:`vsdd.state.hub.route`'s
    ``_heals_first``: by nothing else. The checkpoint's close, ordinary
    and ungated, never asks it (the r3 ruling (T1)): there every member
    whose record stands whole at its head is closed beside the hub, as
    the base closed it."""
    from ..runs import runs_list
    from ..store import StoreError

    if _baseline_shortcoming(root, name):
        return False
    try:
        return not runs_list(root, workflow="ingest", subject=name)
    except (StoreError, OSError):
        return False

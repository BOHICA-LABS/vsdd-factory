"""The ``ingest`` frame (plan survey-plan.md 3.1, 3.2; decisions D4, D8;
promise P4)."""

from __future__ import annotations

import subprocess
import sys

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


def _is_reference(ctx) -> bool:
    """The mode is reference only for a subject that is no member
    (WR-hub-state-4): at a hub the run's member is ``ctx.site``'s name, and
    a subject naming an entry is that member's project run."""
    subject = str(ctx.subject or "")
    if not subject:
        return False
    from ... import hub as vh
    from .steps import config_of

    config = config_of(ctx.root)
    if config is not None and vh.is_hub(config):
        return vh.member_entry(config, subject) is None
    return True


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
    """A reference ingest closes with no decision (D8)."""
    return "" if ctx.subject else "spec"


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
    closes early (WR-wf-ingest-C1-1)."""
    if ctx.subject:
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
    review section (ORCH-686). The hub's ``multi`` close borrows this
    detail: its frame runs no review loop, so its review section is empty
    and prints the packet's line for an empty section, never a verdict of
    another perimeter (fix-spec-close-packet-C1-1)."""
    from ..digests import spec_digest
    from . import steps as shared
    from .packet import close_review

    summary, review = close_review(ctx, "the recovered baseline")
    detail: dict = {"summary": summary, "review": review}
    if not ctx.subject:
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
    reference ingest runs no review, and no counted pass writes nothing."""
    from .packet import store_review_verdict

    store_review_verdict(ctx)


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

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


def frame_config(ctx) -> dict:
    ref = ctx.subject
    return {
        "mode": "reference" if ref else "project",
        "source": _source(ctx),
        "inventory": [] if ref else _inventory(ctx.root),
    }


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
    from ..digests import spec_digest
    from . import steps as shared

    detail: dict = {
        "summary": "the recovered baseline is ready to approve",
        "review": ["the tool has not recomputed this review"],
    }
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

"""The ``discover`` frame: scan and assess (plan survey-plan.md 3.1, 3.2;
decisions D4, D8; finding RI-2 through settle.py's selection row)."""

from __future__ import annotations

import sys

__all__: list[str] = []

from . import Frame  # noqa: E402

FRAME = Frame(
    workflow="discover",
    lock=False,
    options=("subject", "request"),
    preconditions=(),
    gates=(),
    decision="ideas",
    module=sys.modules[__name__],
)


def _mode(ctx) -> str:
    """Assess with a subject or a request text (D4). The checkpoint reads
    the run record — its ``ctx`` carries no survey texts."""
    run = getattr(ctx, "run", None)
    if run is not None:
        return "assess" if (str(run.get("subject", "") or "")
                            or str(run.get("request", "") or "")) else "scan"
    return "assess" if (ctx.subject or ctx.texts.get("request")) else "scan"


#: The one home of the scan/assess reading, public for the frames' rows
#: that read it (WR-survey-upkeep-15: a row imports no underscore name).
mode = _mode


def frame_config(ctx) -> dict:
    from ...config import ConfigError, load

    sources: list[str] = []
    try:
        config = load(ctx.root / ".factory" / "factory.toml")
        table = config.data.get("discover") or {}
        names = table.get("source") or {}
        sources = sorted(str(name) for name in names)
    except (ConfigError, OSError, AttributeError):
        sources = []
    return {
        "mode": _mode(ctx),
        "sources": sources,
        "ideas_dir": ".factory/ideas",
    }


def decision_kind(ctx) -> str:
    """Scan closes with ``ideas``; assess with ``brief`` (D8)."""
    return "brief" if _mode(ctx) == "assess" else "ideas"


def close_rule(ctx) -> bool:
    """Discover: ``register`` (ideas) or ``synthesize`` (open_brief)."""
    done = set(ctx.measured.get("done", []))
    return "register" in done or "synthesize" in done


def open_decision(ctx) -> bool:
    """The assess close goes through ``open_brief`` — the one opener of the
    cycle and the brief decision, with the brief file and its digest (3.3,
    D8). It builds its own answer rows, clean of internal keys (D8,
    WR-survey-plan-C2-6); this close marks its own ``ctx.opened`` copies
    with the cycle the decision opened in, so the notification and the
    answer read the packet from the right cycle."""
    if _mode(ctx) != "assess":
        return True
    from .brief import open_brief

    result = open_brief(ctx.root, session=_session(ctx), assessment=_assessment(ctx))
    if result.get("ok"):
        cycle = str(result.get("cycle", "") or "")
        ctx.opened = [
            dict(row, _cycle=cycle) for row in (result.get("decisions") or [])
        ]
    else:
        from ..surveys import Stop

        raise Stop(result.get("error", ""))
    return False


def close_detail(ctx) -> dict:
    return {
        "summary": "the discovery is ready to settle",
        "mode": _mode(ctx),
        "subject": ctx.subject,
    }


def _session(ctx) -> str:
    return str(((getattr(ctx, "run", {}) or {}).get("session", "")) or "")


def _assessment(ctx) -> str:
    """The assess close's packet section: the subject assesses an idea."""
    subject = str((getattr(ctx, "run", {}) or {}).get("subject", "") or "") or ctx.subject
    return f"The assessment of {subject} is synthesized; approve the brief." if subject else ""

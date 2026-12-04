"""The body of ``vsdd survey`` (commands/survey.md; plans survey.md 3.1 and
survey-2.md 3.1, decisions D2, D3, D6, D7, D11, D13).

Every built workflow is a frame of :mod:`vsdd.state.surveys` — the story
included (plan widen/wave-3/survey-build.md D1) — so the dispatch is one
branch and what a workflow's survey does lives in its frame module. A
workflow of no frame refuses out loud, exit 2, naming what is built. The
empty object a refusal carries is :func:`_empty`, whose ``config`` is the
schema's own empty object (the prelude's H6); the body prints nothing and
returns ``(object, code)``.
"""

from __future__ import annotations

__all__: list[str] = []  # the facade lists only state-api names


def _built_workflows() -> list[str]:
    """Every built workflow: the frames (the story among them; the refusal
    names what is built, so the unbuilt one is not guessed at)."""
    from .surveys import FRAMES

    return sorted(FRAMES.keys())


def run_survey(inv, args) -> tuple[dict, int]:
    """One whole survey; returns ``(output, exit_code)``."""
    from .store import root_of

    root = root_of(inv.root)
    # A project path holding a control character cannot be relayed as one
    # shell word — the caller grammar refuses every control character, inside
    # quotes too — so no run opens in one that cannot close
    # (widen-prelude-r5-C1-1): the refusal names the character.
    if bad := [c for c in str(root) if ord(c) < 0x20 or ord(c) == 0x7F]:
        from ..cli.dispatch import Refuse

        raise Refuse(
            "the project path holds the control character "
            + ", ".join(f"U+{ord(c):04X} {ascii(c)}" for c in dict.fromkeys(bad))
            + "; use a project directory without control characters"
        )
    workflow = str(getattr(args, "workflow", ""))
    from .surveys import FRAMES

    if workflow in FRAMES:  # the frame machine serves every built workflow
        from . import surveys

        return surveys.run_survey(inv, args)
    from ..cli.dispatch import Refuse

    raise Refuse(
        f"vsdd survey {workflow} is not built yet; built: "
        f"{', '.join(_built_workflows())}"
    )


def _empty_config() -> dict:
    """The `config` of a refused survey: the empty object of the schema's own
    `config` node (the prelude's ``emptyOf(S_SURVEY).config``; stage 2 of
    L2-catchup-fix-1), one home for the fact."""
    from ..cli.dispatch import empty_of

    return empty_of("survey")["config"]


def _empty(inv, workflow: str, subject: str, cycle_id: str) -> dict:
    """The whole survey object, empty where there is nothing to say."""
    return {
        "ok": False,
        "error": "",
        "run_id": "",
        "workflow": workflow,
        "subject": subject,
        "cycle": cycle_id,
        "scope": "",
        "project_dir": str(inv.root),
        "plugin_root": str(inv.plugin_root),
        "head": "",
        "preconditions": [],
        "done": [],
        "units": [],
        "config": _empty_config(),
        "limits": {},
        "leftovers": [],
        "spikes_used": 0,
        "rounds_used": 0,
        "elsewhere": [],
        "hand_commits": [],
        "decisions": [],
        "waived": [],
        "next": {"kind": "", "command": "", "args": {}},
    }


def _tier_override(inv) -> dict | None:
    """``VSDD_TEST_TIER`` is ``<model>[:<effort>]``, effort ``low`` by default
    (decision D13)."""
    raw = ""
    try:
        raw = str((inv.environ or {}).get("VSDD_TEST_TIER", "") or "")
    except Exception:
        raw = ""
    if not raw:
        return None
    model, _, effort = raw.partition(":")
    return {"model": model, "effort": effort or "low"}


def _review_rules(root) -> str:
    path = root / ".factory" / "specs" / "architecture" / "review-rules.md"
    return str(path) if path.is_file() else ""


def _holdout(config) -> dict:
    data = config.data["holdout"] if config else {}
    return {
        "mean_min": data.get("mean_min", 0.0),
        "must_pass_min": data.get("must_pass_min", 0.0),
        "stddev_max": data.get("stddev_max", 0.0),
    }


# Public names of the shared step helpers (finding WR-survey-plan-25): the
# frame package imports these, not the underscore originals.
tier_override = _tier_override
review_rules = _review_rules
holdout = _holdout


def cycle_record_baseline(root, cycle_id: str) -> str:
    """The cycle record's ``baseline``, ``""`` when the record names none —
    the story frame's ``delta``/``full`` reader."""
    from .cycles import cycle_read

    cycle = cycle_read(root, cycle_id) or {}
    return str(cycle.get("baseline", "") or "")

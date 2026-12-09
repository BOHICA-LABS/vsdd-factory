"""The per-workflow survey and checkpoint frame (plan widen/wave-2/
survey-plan.md 3.4, 3.1, 3.2).

Every workflow but ``story`` runs through one frame machine. A frame is one
module of this package defining a ``FRAME``; its optional ``ROWS`` list adds
rows to the three ordered tables (survey steps, checkpoint steps, packet
sections). On first use the package imports each module once, in name order
(``notify_worker`` excepted: it is a script), taking its ``FRAME`` into
:data:`FRAMES` and its ``ROWS`` into the tables — a later frame or row is one
new module, no edit here.

A step raises :class:`Stop` and nothing else; only the dispatcher's ``Refuse``
(a usage error, exit 2) leaves :func:`run_survey` and :func:`run_checkpoint`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from ..store import root_of

__all__ = [
    "Ctx",
    "FRAMES",
    "Frame",
    "GATE_SUBJECTS",
    "Row",
    "Stop",
    "rows_after",
    "run_checkpoint",
    "run_survey",
    "tables",
]

#: The gate each frame's gated stage is measured under: the subject the
#: gate's own function is called with (plan 3.1; promise P2).
GATE_SUBJECTS = {"spec": "spec", "plan": "plan", "ingest": ""}

#: The ordered steps of each table; a :class:`Row` names the step it
#: follows. The packet sections are the sections of one decision packet.
SURVEY_STEPS = (
    "usage", "marker", "request", "preconditions", "waits", "flush",
    "begin", "settle", "done", "answer",
)
CHECKPOINT_STEPS = (
    "run", "stages", "assess", "decide", "closure", "notify", "flush",
    "push", "release", "answer",
)


@dataclass(frozen=True)
class Frame:
    """One workflow's frame (plan 3.4). ``preconditions`` names rows of
    ``vsdd.state.preconditions.ROWS``; ``gates`` maps a gated stage to the
    gate that must pass now (decision D2); ``decision`` is the kind the
    close rule opens; ``begin`` and ``close`` are the frame's own step
    functions, both ``fn(ctx)``."""

    workflow: str
    lock: bool
    options: tuple[str, ...]
    preconditions: tuple[str, ...]
    gates: tuple[tuple[str, str], ...]
    decision: str
    begin: object = None
    close: object = None
    module: object = None
    #: The frame's own step functions, keyed ``(table, step)`` (RS P15):
    #: each runs in place of the table's built-in; rows after the step still
    #: run.
    steps: object = None


@dataclass(frozen=True)
class Row:
    """One added row: ``fn`` runs after the named step of the table. A
    survey or checkpoint row is ``fn(ctx)``; a packet row is
    ``fn(root, cycle, detail) -> list[str]``."""

    table: str
    after: str
    name: str
    fn: object


class Stop(Exception):
    """The one exception a step raises: the survey or checkpoint ends with
    ``ok`` false, this ``error``, this exit ``code``, and ``fields`` merged
    into the answer."""

    def __init__(self, error: str, code: int = 1, fields: dict | None = None):
        super().__init__(error)
        self.error = error
        self.code = code
        self.fields = dict(fields or {})


@dataclass
class Ctx:
    """What one survey or checkpoint step sees (plan 3.4). ``push`` is set
    by the checkpoint's push step: the answer of ``commits.push``."""

    root: Path
    frame: Frame
    cycle: str
    subject: str
    run_id: str
    errors: list = field(default_factory=list)
    push: dict = field(default_factory=dict)
    inv: object = None
    args: object = None
    marker: dict | None = None
    texts: dict = field(default_factory=dict)
    output: dict = field(default_factory=dict)
    measured: dict = field(default_factory=dict)
    opened: list = field(default_factory=list)
    code: int = 0
    # the frame module, for its own step hooks
    module: object = None
    # The site of the run (hub-state 3.6): set by the ``hub_usage`` row, a
    # ``Site`` in every frame — ``name`` ``""`` at the hub level and in a
    # single project, the member's in a run with ``--repo``. ``scopes`` are
    # the lock scopes of the run; ``site_fault`` holds a member fault until
    # the ``hub_site`` row makes it a ``Stop``.
    site: object = None
    scopes: tuple = ()
    site_fault: object = None
    # The reasons a close is held (RS P15): a row appends one, and the
    # closure step closes nothing while the list is not empty — the unit
    # stays open and the reasons join the result's error.
    hold: list = field(default_factory=list)


# ------------------------------------------------------------- the tables ---

_FRAMES: dict[str, Frame] | None = None
_ROWS: list[Row] = []


def _load() -> tuple[dict[str, Frame], list[Row]]:
    """Import every module of the package once, in name order, and take its
    ``FRAME`` and ``ROWS``. Each call rebuilds both tables."""
    frames: dict[str, Frame] = {}
    rows: list[Row] = []
    for path in sorted(Path(__file__).resolve().parent.glob("*.py")):
        name = path.stem
        if name.startswith("_") or name == "notify_worker":
            continue
        import importlib

        module = importlib.import_module(f"vsdd.state.surveys.{name}")
        frame = getattr(module, "FRAME", None)
        if frame is not None:
            held = frames.get(frame.workflow)
            if held is not None:
                raise RuntimeError(
                    f"two frames claim workflow {frame.workflow!r}: "
                    f"{held.module.__name__} and {module.__name__}"
                )
            frames[frame.workflow] = frame
        declared = getattr(module, "ROWS", ()) or ()
        for row in declared:
            if not isinstance(row, Row):
                raise RuntimeError(f"{module.__name__}: ROWS holds a {type(row).__name__}")
            rows.append(row)
    return frames, rows


class _FramesDict(dict):
    """The ``FRAMES`` mapping: loads the package's modules on first use."""

    def _current(self) -> dict:
        global _FRAMES
        if _FRAMES is None:
            _FRAMES, _loaded_rows = _load()
            _ROWS[:] = _loaded_rows
        return _FRAMES

    def __contains__(self, key) -> bool:
        return key in self._current()

    def __getitem__(self, key):
        return self._current()[key]

    def get(self, key, default=None):
        return self._current().get(key, default)

    def __iter__(self):
        return iter(self._current())

    def __len__(self) -> int:
        return len(self._current())

    def keys(self):
        return self._current().keys()

    def items(self):
        return self._current().items()

    def values(self):
        return self._current().values()


FRAMES = _FramesDict()


def tables() -> tuple[dict[str, Frame], list[Row]]:
    """``(FRAMES, ROWS)`` after the one lazy load."""
    list(FRAMES)  # forces the lazy load
    return _FRAMES, _ROWS


def rows_after(table: str, step: str) -> list:
    """The rows registered after ``step`` of ``table``, in module order, as
    ``(name, fn)`` pairs — the name a fault of the row is reported with."""
    return [(row.name, row.fn) for row in tables()[1] if row.table == table and row.after == step]


def _run_rows(ctx: Ctx, table: str, step: str) -> None:
    for name, fn in rows_after(table, step):
        if table == "checkpoint" and step == "push":
            # The push rows never break the checkpoint: a fault is the named
            # text in the answer's error, as the story body's push runner
            # gave (WR-records-locks-6; WR-survey-build-7 — the rows run
            # once, after the machine's own push step).
            try:
                fn(ctx)
            except Exception as exc:  # noqa: BLE001 — the row's fault is text
                ctx.errors.append(f"the push row {name} failed: {exc}")
            continue
        fn(ctx)


# ---------------------------------------------------------------- survey ----


def run_survey(inv, args) -> tuple[dict, int]:
    """One whole frame survey; returns ``(output, exit_code)``."""
    from ...cli.dispatch import Refuse

    root = root_of(inv.root)
    frame = FRAMES[str(getattr(args, "workflow", ""))]
    ctx = Ctx(
        root=root, frame=frame, cycle="", subject="",
        run_id="", errors=[], inv=inv, args=args,
    )
    ctx.module = frame.module
    try:
        ctx.subject = _subject(ctx)
    except Stop as stop:
        ctx.output = _survey_empty(inv, frame, "")
        ctx.output["error"] = stop.error
        return ctx.output, stop.code
    ctx.output = _survey_empty(inv, frame, ctx.subject)
    try:
        for step in SURVEY_STEPS:
            _survey_step(ctx, step)
            _run_rows(ctx, "survey", step)
    except Stop as stop:
        ctx.output.update(stop.fields)
        if stop.error:
            ctx.output["ok"] = False
            ctx.output["error"] = stop.error
            if ctx.run_id:  # a stop after the lock releases it (3.1 path H)
                from . import steps as builtin

                fault = builtin.release_quietly(ctx)
                if fault:  # the release fault reaches the error, not silence
                    ctx.output["error"] += f"; the release left a fault: {fault}"
                ctx.output["run_id"] = ""
                # ORCH-734: the route answer was taken before the run began
                # and can name a lock this very answer has just released;
                # it is read again once the release is done.
                ctx.output["next"] = builtin.route_next(ctx.root)
            return ctx.output, stop.code or 1
        return ctx.output, 0
    except Refuse:
        raise  # a usage error is the dispatcher's exit 2 (3.1 path J)
    except Exception as exc:  # a fault after the lock is path H
        _fault(ctx, f"the {frame.workflow} survey could not finish: {exc}")
        return ctx.output, 1
    return ctx.output, 0


def _survey_step(ctx: Ctx, step: str) -> None:
    from . import steps as builtin

    mine = (getattr(ctx.frame, "steps", None) or {}).get(("survey", step))
    if mine is not None:  # the frame's own step, in place of the built-in
        mine(ctx)
    else:
        fn = getattr(builtin, f"survey_{step}", None)
        if fn is not None:
            fn(ctx)
    hook = getattr(ctx.module, f"survey_{step}", None) if ctx.module else None
    if hook is not None:
        hook(ctx)


def _subject(ctx: Ctx) -> str:
    """The run subject: the frame's, not the caller's, unless the frame
    takes ``subject`` (plan 3.1). ``feature`` runs under subject ``""``
    (D4); its ``--subject`` is D6's request text — a change-request id —
    and rides to the request step."""
    frame = ctx.frame
    if "subject" in frame.options:
        value = str(getattr(ctx.args, "subject", "") or "")
        if frame.workflow == "feature" and value:
            from ..requests import REQUEST_ID_RE
            from ...cli.dispatch import Refuse

            if not REQUEST_ID_RE.fullmatch(value.strip()):
                raise Refuse(
                    f"--subject {value!r} is not a change request id (CR-<digits>)"
                )
            ctx.texts["subject_request"] = value.strip()
            return ""
        return _checked_subject(value) if value else ""
    return ""


def _checked_subject(value: str) -> str:
    from .. import origin_refusal as _origin_refusal

    if not _origin_refusal.SUBJECT_RE.fullmatch(value):
        from ...cli.dispatch import Refuse

        raise Refuse(f"--subject {value!r} is not a subject name (letters, digits, ., _, -)")
    return value


def _survey_empty(inv, frame: Frame, subject: str) -> dict:
    """The 21 keys of ``survey.schema.json``, empty where there is nothing
    to say (plan 3.1: one function builds the object)."""
    from ...cli.dispatch import empty_of

    root = root_of(inv.root)
    return {
        "ok": False,
        "error": "",
        "run_id": "",
        "workflow": frame.workflow,
        "subject": subject,
        "cycle": "",
        "scope": "",
        "project_dir": str(root),
        "plugin_root": str(inv.plugin_root),
        "head": "",
        "preconditions": [],
        "done": [],
        "units": [],
        "config": empty_of("survey")["config"],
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


def _fault(ctx: Ctx, error: str) -> None:
    """Path H: after the lock something broke — the lock is released, the
    run ends, the answer names no run and names the fault. A fault of the
    release itself reaches the error, never silence (WR-survey-plan-15);
    a run whose frame never opened its cycle stops naming it
    (WR-survey-plan-C2-4), and the clear hook's own store fault is text
    like the release's, never a second way off the path
    (widen-survey-plan-r3-C1-1)."""
    if ctx.run_id:
        from . import steps as builtin

        fault = builtin.release_quietly(ctx)
        if fault:
            error = f"{error}; the release left a fault: {fault}"
        clear = getattr(ctx.module, "clear_reserved_cycle", None)
        if clear is not None:
            cleared = clear(ctx)  # the store's typed faults come back as text
            if cleared:
                error = f"{error}; the reserve could not be cleared: {cleared}"
        ctx.output["run_id"] = ""
        # ORCH-734: as the checked stop's own path does, the route answer
        # is read again after the release, never kept from before the run.
        ctx.output["next"] = builtin.route_next(ctx.root)
    ctx.output["ok"] = False
    ctx.output["error"] = error


# ------------------------------------------------------------ checkpoint ----


def run_checkpoint(inv, args) -> tuple[dict, int]:
    """One whole frame checkpoint; returns ``(output, exit_code)``."""
    from ...cli.dispatch import Refuse

    root = root_of(inv.root)
    frame = FRAMES[str(getattr(args, "workflow", ""))]
    ctx = Ctx(
        root=root, frame=frame, cycle="", subject="",
        run_id=str(getattr(args, "run", "") or ""), errors=[],
        inv=inv, args=args,
    )
    ctx.module = frame.module
    ctx.output = {
        "ok": False,
        "error": "",
        "status": "",
        "progress": False,
        "decisions": [],
        "next": {"kind": "", "command": "", "args": {}},
        "sync": None,
        "not_pushed": [],
        "uncommitted": [],
    }
    try:
        for step in CHECKPOINT_STEPS:
            _checkpoint_step(ctx, step)
            _run_rows(ctx, "checkpoint", step)
        ctx.code = 0 if ctx.output.get("ok") else 1
    except Stop as stop:
        ctx.output.update(stop.fields)
        if stop.error:
            ctx.output["ok"] = False
            ctx.output["error"] = stop.error
            ctx.code = stop.code or 1
            # A checked end under the lock releases it — the run does not
            # stay live behind an exit 1 (3.2), unless the run had already
            # ended and holds no lock of ours. A fault of the release
            # itself reaches the error, never silence (WR-survey-plan-15).
            ended = str((getattr(ctx, "run", {}) or {}).get("ended", "") or "")
            if ctx.run_id and not ended:
                from . import steps as builtin

                fault = builtin.release_quietly(ctx)
                if fault:
                    ctx.output["error"] = (
                        str(ctx.output.get("error", "") or "")
                        + f"; the release left a fault: {fault}"
                    ).lstrip("; ")
                # ORCH-1186: the release done, the route answer is read
                # again, as the survey's checked stop's own path does and
                # the fault arms do (the shared reader never raises) — a
                # stop under the lock answers no lock it has just released.
                ctx.output["next"] = builtin.route_next(ctx.root)
        else:
            ctx.code = 0
    except Refuse:
        raise  # a usage error is the dispatcher's exit 2 (3.2)
    except Exception as exc:
        _fault(ctx, f"the {frame.workflow} checkpoint could not finish: {exc}")
        ctx.code = 1
    return ctx.output, ctx.code


def _checkpoint_step(ctx: Ctx, step: str) -> None:
    from . import steps as builtin

    mine = (getattr(ctx.frame, "steps", None) or {}).get(("checkpoint", step))
    if mine is not None:  # the frame's own step, in place of the built-in
        mine(ctx)
    else:
        fn = getattr(builtin, f"checkpoint_{step}", None)
        if fn is not None:
            fn(ctx)
    hook = getattr(ctx.module, f"checkpoint_{step}", None) if ctx.module else None
    if hook is not None:
        hook(ctx)


# ----------------------------------------------- the cycle frames' shared ----
# The helpers of the five frames survey-build adds (plan widen/wave-3/
# survey-build.md 3.1): the cycle each survey runs in, the frame's own
# preconditions step, and the hold a close reads.


def pick_cycle(root, args) -> str:
    """The cycle a survey of a cycle frame runs in: ``--cycle`` when given —
    an open cycle, else the dispatcher's ``Refuse`` — else the open cycle
    that is no hotfix, else the open hotfix, else ``""``, for which
    ``cycle_open`` is unmet. A store it cannot read raises (5.1): the
    survey names the file, it does not read as no cycle
    (WR-survey-build-18)."""
    from ...cli.dispatch import Refuse
    from ..cycles import cycles_open

    root = root_of(root)
    open_cycles = cycles_open(root)
    given = str(getattr(args, "cycle", "") or "")
    if given:
        for record in open_cycles:
            if str(record.get("id", "")) == given:
                return given
        if not open_cycles:
            raise Refuse("no cycle is open; --cycle must name the open cycle")
        names = ", ".join(str(record.get("id", "")) for record in open_cycles)
        raise Refuse(
            f"the open {'cycle is' if len(open_cycles) == 1 else 'cycles are'} "
            f"{names}; --cycle must name one of them"
        )
    plain = [str(record.get("id", "")) for record in open_cycles
             if record.get("kind", "") != "hotfix"]
    if plain:
        return plain[0]
    hotfix = [str(record.get("id", "")) for record in open_cycles
              if record.get("kind", "") == "hotfix"]
    return hotfix[0] if hotfix else ""


def preconditions_step(ctx, *, stale_reopen: bool = False,
                       pick: bool = True) -> None:
    """The frame's own preconditions step (``Frame.steps`` keyed
    ``("survey", "preconditions")``): the picked cycle, then the frame's
    rows through :func:`vsdd.state.preconditions.check` — and, for the story
    frame only, D1's reopening when the one unmet row is the approved
    specification that reads stale (SP-F4: the hunk survey-story left in
    ``S/survey.py``, moved into the frame). ``pick=False`` keeps the cycle
    the frame's request step chose (the standing cycle for ``maintain``)."""
    from ..preconditions import COMMON, check
    from . import Stop

    if pick:
        ctx.cycle = pick_cycle(ctx.root, ctx.args)
    names_hook = getattr(ctx.module, "precondition_rows", None)
    names = tuple(names_hook(ctx)) if names_hook is not None else (
        COMMON + ctx.frame.preconditions
    )
    rows = check(
        ctx.root, ctx.frame.workflow, subject=ctx.subject, cycle=ctx.cycle,
        hooks_alive=ctx.marker is not None, origin=(ctx.marker or {}).get("origin"),
        row_names=names,
    )
    ctx.output["preconditions"] = rows
    unmet = [row for row in rows if not row["met"]]
    if not unmet:
        return
    if stale_reopen:
        refusal = _stale_spec_refusal(ctx, unmet)
        if refusal:
            raise Stop(refusal)
    raise Stop("; ".join(
        f"{row['name']}: {row['detail'] or 'unmet'}" for row in unmet
    ))


def _stale_spec_refusal(ctx, unmet: list) -> str:
    """D1 (P3OPS-10 part 2; SV D9): the one unmet row an edited
    specification gives opens the spec decision again, once, and the refusal
    names it. A store or git fault inside the reopening is the survey's
    exit 1 naming the fault, never a usage refusal (WR-survey-story-12)."""
    import subprocess

    if len(unmet) != 1 or str(unmet[0].get("name", "")) != "spec_approved":
        return ""
    from ..store import StoreError
    from .settle import reopen_stale_spec, stale_approved_spec

    try:
        found = stale_approved_spec(ctx.root, ctx.cycle)
        if found is None:
            return ""
        qualified, _record = found
        reopen_stale_spec(ctx)
    except Stop as stop:  # 5.3: the record is not committed: flush first
        return stop.error
    except (StoreError, subprocess.SubprocessError) as exc:
        return f"the stale specification could not be opened again: {exc}"
    ident = qualified.split("@", 1)[0]
    return (
        f"the approved specification reads stale: decision {ident} is open again "
        "with the files changed since the approval; settle it"
    )


def held(ctx) -> bool:
    """RS P15: whether the close is held. ``True`` when ``ctx.hold`` is not
    empty — the close stands down and the reasons travel to the answer's
    error; the unit stays open."""
    if ctx.hold:
        ctx.errors.extend(reason for reason in ctx.hold if reason not in ctx.errors)
        return True
    return False

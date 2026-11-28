"""The survey's preconditions (tables/preconditions.toml; plan survey.md 3.1,
decision D2).

One function per predicate and ``check`` over them, in the order the plan
fixes, evaluated before anything is written — an unmet precondition stops the
survey with every row listed and only the caller marker consumed. The route's
"could run" test is the same ``check`` with ``hooks_alive=None``, which leaves
that row out.
"""

from __future__ import annotations

from .store import root_of

__all__: list[str] = []  # the facade lists only state-api names


#: The named rows a frame may ask for (plan survey-plan.md 3.4):
#: ``fn(root, cycle, subject) -> (met, detail)``. A frame names its rows;
#: ``COMMON`` holds those of all. One home per row.
ROWS: dict[str, object] = {}

#: The rows every frame is checked against beyond its own.
COMMON: tuple[str, ...] = ()


def _row_cycle_open(root, cycle: str, subject: str) -> tuple[bool, str]:
    """One open cycle, no hotfix."""
    del subject
    from .cycles import cycles_open

    try:
        open_cycles = cycles_open(root)
    except Exception as exc:
        return False, f"the cycles cannot be read: {exc}"
    if not open_cycles:
        return False, "no cycle is open"
    if len(open_cycles) > 1:
        return False, "more than one cycle is open"
    if open_cycles[0].get("kind") == "hotfix":
        return False, "a hotfix cycle is open"
    return True, ""


def _row_brief_approved(root, cycle: str, subject: str) -> tuple[bool, str]:
    """The open cycle's ``brief`` decision reads ``approved``."""
    del subject
    from .decisions import decision_status, decisions_list

    try:
        for qualified, _record in decisions_list(root, cycle=cycle, kind="brief"):
            return decision_status(root, qualified) == "approved", "" if decision_status(
                root, qualified
            ) == "approved" else f"the brief decision is {decision_status(root, qualified)}"
    except Exception as exc:
        return False, f"the decisions cannot be read: {exc}"
    return False, "no brief decision is open for the cycle"


def _row_spec_approved(root, cycle: str, subject: str) -> tuple[bool, str]:
    del cycle, subject
    try:
        return _spec_approved(root)
    except Exception as exc:
        return False, f"the decisions cannot be read: {exc}"


def _row_own_spec(root, cycle: str, subject: str) -> tuple[bool, str]:
    """The request is not ``brief``, or ``own_spec_status`` is ``approved``
    (finding CL-R2)."""
    from .cycles import cycle_read, own_spec_status

    del subject
    try:
        record = cycle_read(root, cycle) or {}
        if str(record.get("request", "")) != "brief":
            return True, ""
        return own_spec_status(root, cycle) == "approved", (
            "" if own_spec_status(root, cycle) == "approved"
            else "the cycle began with a brief and has no approved spec decision of its own"
        )
    except Exception as exc:
        return False, f"the cycle cannot be judged: {exc}"


def _row_baseline_exists(root, cycle: str, subject: str) -> tuple[bool, str]:
    del cycle, subject
    try:
        from .surveys.feature import baseline_of

        name = baseline_of(root)
    except Exception as exc:
        return False, f"the baseline cannot be judged: {exc}"
    return bool(name), "" if name else "no baseline exists (a release, an ingest, or an import)"


def _row_gap_amended(root, cycle: str, subject: str) -> tuple[bool, str]:
    """An ``active`` amendment request."""
    del cycle, subject
    from .requests import requests_list

    try:
        rows = requests_list(root, kind="amendment", status="active")
    except Exception as exc:
        return False, f"the requests cannot be read: {exc}"
    return bool(rows), "" if rows else "no amendment request is active"


def _row_reference_present(root, cycle: str, subject: str) -> tuple[bool, str]:
    """``.reference/<ref>`` is a git work tree; with no reference the run
    reads the project itself and the row holds."""
    del cycle
    if not subject:
        return True, ""
    tree = root / ".reference" / subject
    if not tree.is_dir():
        return False, f".reference/{subject} is not there"
    if not (tree / ".git").exists():
        return False, f".reference/{subject} is not a git work tree"
    return True, ""


ROWS.update(
    {
        "cycle_open": _row_cycle_open,
        "brief_approved": _row_brief_approved,
        "spec_approved": _row_spec_approved,
        "own_spec": _row_own_spec,
        "baseline_exists": _row_baseline_exists,
        "gap_amended": _row_gap_amended,
        "reference_present": _row_reference_present,
    }
)


def check(root, workflow: str, *, subject: str = "", cycle: str = "", hooks_alive=None,
          row_names=None) -> list[dict]:
    """Every precondition of ``workflow`` as ``{name, met, detail}`` rows.

    ``hooks_alive=None`` leaves that row out — the route's "could run" form.
    ``story`` keeps the slice's rows; a workflow of the frame machine gets
    ``COMMON`` and the rows its frame names.
    """
    root = root_of(root)
    rows = [_project_ready(root)]
    if hooks_alive is not None:
        rows.append(
            {
                "name": "hooks_alive",
                "met": bool(hooks_alive),
                "detail": "" if hooks_alive else "no caller marker: the hooks are not active for this session",
            }
        )
    if workflow == "story":
        ok, detail = _spec_approved(root)
        rows.append({"name": "spec_approved", "met": ok, "detail": detail})
        ok, detail = admissible_row(root, cycle, subject)
        rows.append({"name": "story_admitted", "met": ok, "detail": detail})
        ok, detail = _dependencies(root, cycle, subject)
        rows.append({"name": "dependencies_delivered", "met": ok, "detail": detail})
        ok, detail = _commands(root)
        rows.append({"name": "commands_configured", "met": ok, "detail": detail})
    elif workflow != "story" and _framed(workflow):
        from .surveys import FRAMES

        names = tuple(row_names) if row_names is not None else (
            COMMON + FRAMES[workflow].preconditions
        )
        for name in names:
            fn = ROWS.get(name)
            if fn is None:
                rows.append({"name": name, "met": False,
                             "detail": "the row is not built"})
                continue
            ok, detail = fn(root, cycle, subject)
            rows.append({"name": name, "met": bool(ok), "detail": detail})
    return rows


def _framed(workflow: str) -> bool:
    from .surveys import FRAMES

    return workflow in FRAMES


def _project_ready(root) -> dict:
    from .mount import detect

    condition = detect(root)
    met = condition == "ready"
    detail = "" if met else f"the project is {condition}"
    return {"name": "project_ready", "met": met, "detail": detail}


def _spec_approved(root) -> tuple[bool, str]:
    from .decisions import spec_approved

    try:
        return spec_approved(root)
    except Exception as exc:  # a corrupt record is an unmet row, not a crash
        return False, f"the decisions cannot be read: {exc}"


def admissible_row(root, cycle: str, story: str) -> tuple[bool, str]:
    if not cycle:
        return False, "no cycle is open"
    from .admission import admissible

    try:
        return admissible(root, cycle, story)
    except Exception as exc:
        return False, f"the story cannot be judged: {exc}"


def _dependencies(root, cycle: str, story: str) -> tuple[bool, str]:
    """The closure of every ``depends_on`` story holds ``delivery.merged_sha``."""
    if not cycle:
        return False, "no cycle is open"
    from .artifacts import ArtifactError, load_artifact
    from .cycles import closure_read

    try:
        meta = load_artifact(root, story).frontmatter
    except ArtifactError:
        return True, ""  # the missing file is story_admitted's refusal to name
    waiting = []
    for dep in meta.get("depends_on") or []:
        dep = str(dep)
        closure = closure_read(root, cycle, "story", dep)
        if closure is None or not (closure.get("delivery") or {}).get("merged_sha"):
            waiting.append(dep)
    if waiting:
        return False, "waiting on " + ", ".join(waiting)
    return True, ""


def _commands(root) -> tuple[bool, str]:
    from ..config import ConfigError, load

    try:
        config = load(root / ".factory" / "factory.toml")
        commands = config.data["commands"]
    except ConfigError as exc:
        return False, f"the configuration does not load: {exc}"
    missing = [key for key in ("test", "test_report") if not commands.get(key)]
    if missing:
        return False, "[commands] is missing " + ", ".join(missing)
    return True, ""

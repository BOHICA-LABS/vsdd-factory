"""The project builder the flags-lifecycle tests start from (plan
widen/wave-5/flags-lifecycle.md 2, "Test support"): the flags project, one
toolchain file, one spec decision whose accepted list holds the flag
decision record, the settle helper of RR P2 (stage 1). No record JSON by
hand: every decision is opened through the code's own doors.
"""

from __future__ import annotations

from pathlib import Path

from .flags_project import KEY, write_record, write_story  # re-exported
from .state_fixtures import CYCLE, make_project

__all__ = ["CYCLE", "KEY", "lock", "make_project", "settle", "spec_decision",
           "store_sweep", "toolchain_text", "write_record", "write_story",
           "write_toolchain"]

TOOLCHAIN_REL = ".factory/specs/architecture/toolchain.toml"

#: The proposal's ``[flags]`` table, granted: ``enabled = true`` with a
#: decision and a source (5.4 (1); F-CHOICE's keys).
FLAGS_TABLE = """
[source]
flag_env = "FLAGS_SOURCE_URL"
"""


def toolchain_text(*, enabled: bool = True, decision: str = "ADR-007",
                   source: str = "named", extra: str = "") -> str:
    """The toolchain file's text: ``[commands]``, ``[paths]`` and the
    ``[flags]`` table of the proposal (the file the digest approves)."""
    state = "true" if enabled else "false"
    return (
        "[commands]\n"
        'test = "pytest -q"\n'
        "\n"
        "[paths]\n"
        'source = ["src/**/*.py"]\n'
        "\n"
        "[flags]\n"
        f"enabled = {state}\n"
        f'decision = "{decision}"\n'
        f'source = "{source}"\n'
        'standard = "openfeature"\n'
        'removal = "human"\n'
        "kill_switch_seconds = 60\n"
        f"{extra}"
    )


def write_toolchain(root: Path, text: str) -> str:
    """Write and commit the toolchain file (through the state tree's own
    git, as every spec file is); the project-relative path."""
    from .state_fixtures import spec_file

    spec_file(root, TOOLCHAIN_REL, text)
    return TOOLCHAIN_REL


def spec_decision(root: Path, *, cycle: str = CYCLE, ident: str = "spec",
                  accepted: list[str] | None = None, **kwargs) -> dict:
    """The ``spec`` decision of the cycle, open, ``accepted`` naming the
    flag decision record (D1), the digest bound so the settle reads it
    current; the packet through the code's own door. The record holds no
    ``files`` (the round ``fix-spec-files``: D1 corrected)."""
    from vsdd.state.decisions import decision_open
    from vsdd.state.digests import spec_digest

    try:
        digest, _files = spec_digest(root)
    except Exception:  # noqa: BLE001 - a set that cannot be read binds none
        digest = ""
    return decision_open(
        root, cycle=cycle, kind="spec", digest=digest,
        packet="# spec\n\nthe specification is ready to approve\n",
        accepted=list(accepted or []), **kwargs)


def removal_decision(root: Path, key: str, *, cycle: str = CYCLE,
                     ident: str | None = None, **kwargs) -> dict:
    """The ``merge.flag-<stem>`` decision of ``key``, open."""
    from vsdd.state.artifacts import percent_stem
    from vsdd.state.decisions import decision_open

    unit = ident or f"flag-{percent_stem(key)}"
    return decision_open(
        root, cycle=cycle, kind="merge", subject=unit,
        packet=f"# merge.{unit}\n\nremove flag?\n", **kwargs)


def plain_merge(root: Path, *, cycle: str = CYCLE) -> dict:
    """The story's ``merge.S-1.01`` decision, open (R2's other ``merge``)."""
    from vsdd.state.decisions import decision_open

    return decision_open(
        root, cycle=cycle, kind="merge", subject="S-1.01",
        packet="# merge.S-1.01\n\nstory S-1.01 waits to merge\n")


def settle(project, id: str, choice: str, values, note: str = "",
           now: str | None = None) -> dict:
    """RR P2, stage 1: the settle through :func:`LC.settle_check` and
    ``settle_decision``, the two ``KINDS`` cells set to H1's for the call
    (built with ``dataclasses.replace`` from the base's cells, the mode of
    the new key read from a key the cell has; saved and restored in a
    ``try``/``finally``). Stage 2 (flags-approve) reduces it to the plain
    ``settle_decision`` call."""
    from vsdd.flags.lifecycle import settle_check
    from vsdd.state import decisions as DEC

    id = _qualified(project, id)
    record = DEC.decision_read(project, id)
    cycle, _bare = DEC.resolve_decision(project, id)
    cells = _h1_cells(DEC)
    saved = {(kind, group): DEC.KINDS[kind][group]
             for kind, group, _cell in cells}
    try:
        for kind, group, cell in cells:
            DEC.KINDS[kind][group] = (cell,)
        settle_check(project, cycle, record, choice, values, note,
                     now=now or "")
        return DEC.settle_decision(project, id, choice, values, note, "",
                                   now=now)
    finally:
        for kind, group, _cell in cells:
            DEC.KINDS[kind][group] = saved[(kind, group)]


def _h1_cells(DEC):
    """H1's two cells for one call (P2): the ``spec`` ``approve`` line with
    ``flags=<source>`` and the ``merge`` ``reject`` line with ``until=``,
    each built from the base's cell."""
    import dataclasses

    spec = DEC.KINDS["spec"]["approved"][0]
    spec_mode = next(iter(spec.keys.values()), _OPTIONAL) if spec.keys \
        else _OPTIONAL
    spec_keys = dict(spec.keys)
    spec_keys["flags"] = spec_mode
    spec_cell = dataclasses.replace(spec, keys=spec_keys)
    merge = DEC.KINDS["merge"]["rejected"][0]
    merge_mode = next(iter(merge.keys.values()), _OPTIONAL) if merge.keys \
        else _OPTIONAL
    merge_keys = dict(merge.keys)
    merge_keys["until"] = merge_mode
    merge_cell = dataclasses.replace(merge, keys=merge_keys)
    return [("spec", "approved", spec_cell),
            ("merge", "rejected", merge_cell)]


_OPTIONAL = "optional"


def _qualified(project, id: str) -> str:
    """The decision's qualified id: the landed store seeks a bare id in the
    open cycles and ``_standing`` alone, and this builder's projects close
    their cycle, so the helper names the cycle that holds the record
    (ORCH-267). One holder qualifies; none or two are left to the store's
    own answer."""
    from pathlib import Path

    if "@" in id:
        return id
    holders = sorted(
        path.parent.parent.name
        for path in Path(project).glob(
            f".factory/cycles/*/decisions/{id}.json"))
    if len(holders) == 1:
        return f"{id}@{holders[0]}"
    return id


def project(tmp_path, *, flags: bool = True, decision: str = "ADR-007",
            remote: bool = False):
    """A scratch project with the toolchain file committed and the ``spec``
    decision open, its ``accepted`` holding the flag decision record."""
    root = make_project(tmp_path, remote=remote)
    write_toolchain(root, toolchain_text(enabled=flags, decision=decision))
    spec_decision(root, accepted=[decision] if flags else [])
    return root


def lock(root: Path, run: str, *, workflow: str = "maintain") -> None:
    """One run lock entry naming ``run``, written by the store's own
    writer (the door the lock's readers read)."""
    from vsdd.state.store import write_record

    write_record(Path(root) / ".factory" / "local" / "lock.json", {
        "locks": [{
            "scope": "acme-api:develop", "run": run, "workflow": workflow,
            "subject": "", "session": "0c1d2e3f4a5b6701",
            "taken": "2026-12-03T10:00:00Z", "seen": "2026-12-03T10:00:00Z",
        }],
    }, cap=None, schema="lock")


def store_sweep(root: Path, run: str, findings, *, check: str = "flags",
                workflow: str = "maintain") -> None:
    """The run's sweep data, as ``gate_sweep.work`` deposits it, through
    the public doors: the run record and its lock entry written, the data
    record of ``check`` under the run's evidence directory."""
    from vsdd.state.runs import run_path, run_read
    from vsdd.state.store import write_record

    root = Path(root)
    if run_read(root, run) is None:
        write_record(run_path(root, run), {
            "id": run, "workflow": workflow, "subject": "",
            "repository": "", "cycle": "c-1", "session": "0c1d2e3f4a5b6701",
            "start": "2026-12-03T10:00:00Z", "agents": 0, "parent": "",
            "stories": [], "request": "", "amendment": False, "ended": "",
        }, cap=None, schema="run-record")
    from vsdd.state.gate_evidence import evidence_dir
    from vsdd.state.store import safe_segment

    directory = evidence_dir(root, "sweep") / "data" / safe_segment(run)
    write_record(directory / f"{check}.json", {
        "sweep": check, "findings": list(findings),
        "fixable": [str(one.get("key", "")) for one in findings
                    if isinstance(one, dict)],
        "run": run, "sha": "", "truncated": False,
    }, cap=None, schema="sweep-data")
    lock(root, run, workflow=workflow)

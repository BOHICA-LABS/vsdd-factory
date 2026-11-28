"""Fix stories for a failed wave gate (plan gate-wave.md 3.4, D8).

One story of kind ``fix`` per failing check: minted in ``E-0``, its
``source`` the first finding's key, written where ``check_text`` is clean,
admitted by ``admission.admit(..., admitted_by=run)``. An undelivered story
of the cycle that already carries the ``source`` is admitted again, never
written twice. ``story new-fix`` reuses this module.

Nothing leaves the module: a group whose story cannot be written or admitted
is answered as a line, and the other groups are served.
"""

from __future__ import annotations

from ..state.store import locked, root_of

__all__ = ["fix_units"]


def fix_units(root, *, cycle: str, run: str, origin: str, groups: dict, criticality: str):
    """One fix story per group. Answers ``(units, lines)``: the admitted
    story units, each carrying ``fixes`` (the group's finding keys), and a
    line per group that could not be served."""
    root = root_of(root)
    units: list[dict] = []
    lines: list[str] = []
    for group in sorted(groups):
        findings = list(groups[group] or ())
        if not findings:
            continue
        try:
            units.append(_one(root, cycle, run, origin, group, findings, criticality))
        except _Refusal as exc:  # a group not served is a line, never a crash
            lines.append(f"the fix story for {group} cannot be served: {exc}")
    return units, lines


def _one(root, cycle: str, run: str, origin: str, group: str, findings: list, criticality: str) -> dict:
    """One served group. 3.4: nothing leaves ``fix_units`` — the lookup, the
    write and the admission alike convert exactly the four named error
    classes (``AdmissionError``, ``WorktreeError``, ``ArtifactError``,
    ``StoreError`` — a busy or refused store included) into a refusal line."""
    from ..state import admission
    from ..state.admission import AdmissionError
    from ..state.artifacts import ArtifactError
    from ..state.store import StoreError
    from ..state.worktrees import WorktreeError

    try:
        source = _source_of(str(findings[0].get("key", "")) if findings else group)
        ident = _undelivered_with_source(root, cycle, source)
        if ident is None:
            ident = _write_story(root, cycle, origin, group, findings, criticality, source)
        unit = admission.admit(root, cycle=cycle, story=ident, run=run, admitted_by=run)
    except (AdmissionError, WorktreeError, ArtifactError, StoreError) as exc:
        raise _Refusal(str(exc)) from exc
    unit = dict(unit)
    unit["fixes"] = [str(one.get("key", "")) for one in findings]
    return unit


#: The most a flat frontmatter line may hold (the artifacts rule's own cap).
_SOURCE_LIMIT = 190


def _source_of(key: str) -> str:
    """The finding key as the story's ``source`` (D8): a key over the flat
    line's 200 characters keeps its head and gains a short digest, so one
    key answers one source and the lookup finds the story again."""
    if len(key) <= _SOURCE_LIMIT:
        return key
    import hashlib

    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]
    return f"{key[:_SOURCE_LIMIT - 17]}~{digest}"


class _Refusal(Exception):
    pass


def _write_story(root, cycle: str, origin: str, group: str, findings: list,
                 criticality: str, source: str) -> str:
    """The fix story's id and file under one ``locked(root)`` (5.2): minted,
    checked and written by rename inside the lock, so two writers at once
    mint different ids and a kill mid-write leaves no truncated story."""
    from ..state.artifacts import check_text, next_id, path_for
    from ..state.store import write_via_tmp

    with locked(root):
        ident = next_id(root, "story", "0")
        _kind, rel = path_for(ident)
        title = f"Fix {origin} integration findings ({group})"
        text = _frontmatter(ident, title, cycle, criticality, source) + _body(origin, group, findings)
        problems = check_text(rel, text, config=_config_of(root), references=root)
        real = [one for one in problems if one.severity == "error"]
        if real:
            raise _Refusal("; ".join(sorted(f"{one.code}: {one.message}" for one in real[:3])))
        path = root / rel
        if path.exists():  # the minted path never exists (5.3)
            raise _Refusal(f"{rel} exists already")
        path.parent.mkdir(parents=True, exist_ok=True)
        write_via_tmp(path, text.encode("utf-8"))
    return ident


def _undelivered_with_source(root, cycle: str, source: str) -> str | None:
    """The undelivered story of the cycle whose file carries this ``source``
    (3.4, 5.2: found by source, admitted) — a draft with no closure of its
    own too. The story's frontmatter cycle is the cycle given: wave ids
    repeat per cycle, so an earlier cycle's story is never served again, and
    a story delivered in its cycle is never admitted twice."""
    from ..state.artifacts import ArtifactError, load_artifact
    from ..state.story_unit import position
    from ..state.store import StoreRefused

    directory = root / ".factory" / "stories"
    if not directory.is_dir():
        return None
    for path in sorted(directory.glob("*/[SVCDFHM]*.md")):
        ident = path.stem
        try:
            meta = load_artifact(root, ident).frontmatter
        except ArtifactError:
            continue
        if str(meta.get("source", "")) != source:
            continue
        if str(meta.get("status", "")) != "draft":
            continue
        story_cycle = str(meta.get("cycle", ""))
        if story_cycle != cycle:
            continue  # an earlier cycle's story is not this wave's
        try:
            if position(root, cycle, ident) == "delivered":
                continue
        except StoreRefused:  # an unplaced draft is undelivered (3.4)
            pass
        return ident
    return None


def _config_of(root):
    from ..config import load

    return load(root / ".factory" / "factory.toml")


def _frontmatter(ident: str, title: str, cycle: str, criticality: str, source: str) -> str:
    return "\n".join(
        [
            "---",
            f"id: {ident}",
            f'title: "{_clean(title)}"',
            "status: draft",
            f"cycle: {cycle}",
            "kind: fix",
            "priority: P0",
            f"criticality: {criticality}",
            "contracts: []",
            f'source: "{_clean(source)}"',
            "---",
            "",
        ]
    )


def _clean(title: str) -> str:
    return str(title).replace('"', "'").replace("\n", " ").strip()


def _body(origin: str, group: str, findings: list) -> str:
    from .treejob import command_of

    lines = ["## Acceptance criteria", ""]
    seen: set[str] = set()
    number = 1
    for one in findings:
        tail = str(one.get("key", "")).rsplit("/", 1)[-1] or group
        command = command_of(tail)
        if command in seen:
            continue  # one acceptance criterion a failing check (D8)
        seen.add(command)
        lines.append(f"### AC-{number}")
        lines.append("")
        lines.append(f"`commands.{command}` passes on the integration head of {origin}.")
        lines.append("")
        number += 1
    lines.append(f"### AC-{number}")
    lines.append("")
    lines.append(
        f"A regression test keeps the defect of {group} fixed on the integration head."
    )
    lines.append("")
    return "\n".join(lines)

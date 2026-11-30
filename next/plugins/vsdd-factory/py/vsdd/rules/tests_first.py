"""The tests-first rule (rules/tests-first.md; plan rules.md 3.2).

Delivery-order gate H5: in a story, product source is written only once a
passing red record exists, the test writer's ``source:before-red`` grant is
spent once it does, and the tests frozen at the red gate stay frozen for
every other caller. One module, ``check`` and nothing else; the state modules
import inside ``check`` (decision D1), so the runner's import stays cheap and
a missing state module is the rule's own crash.
"""

from __future__ import annotations

import os
from pathlib import Path

from ..hooks import paths
from ..hooks.writes import shell_command_targets, write_targets

__all__: list[str] = []


def check(ctx, cfg):
    """Every path the call writes, held to the evidence the story has. The
    per-story lookups (the kind's red gate, the red record) are taken once
    per story: forty written paths are not forty record reads
    (S4R-rules-19). By decision ORCH-8 the rule blocks only the writes whose
    targets it reads, in the plain forms an agent writes; a command it
    cannot read passes, silently — the green and red gates are the
    guarantee."""
    facts: dict[str, tuple] = {}
    for path in _targets(ctx):
        block = _one_path(ctx, path, facts)
        if block is not None:
            return block
    return None


def _targets(ctx):
    """The absolute paths this call writes: the file tool's target, or every
    shell write of every segment — each read target, what the segment runs
    inside itself, and the readable command string of a ``sh -c``/``bash
    -c`` (decision D5, ORCH-8)."""
    if ctx.tool != "Bash":
        target = ctx.target
        return (target,) if target is not None else ()
    command = ctx.command
    if command is None:
        return ()
    found: list[Path] = []
    for segment in command.segments:
        # shell_command_targets is inner_targets, one object under two
        # names: the inner targets are gathered once (the finding
        # WR-rules-order-C1-3).
        for path in write_targets(segment) + shell_command_targets(segment):
            found.append(Path(path))
    return found


def _one_path(ctx, path: Path, facts: dict | None = None):
    """The verdict for one written path, at its first ``no``; ``None`` passes."""
    story = ctx.story_at(path.parent)
    if not story:
        return None  # the rule applies inside a story only
    if facts is None:
        facts = {}
    known = facts.get(story)
    if known is None:
        known = (_has_red_gate(ctx, story), _red_record(ctx, story))
        facts[story] = known
    has_red_gate, record = known
    if not has_red_gate:
        return None  # the story's kind has no red gate
    if _config_invalid(ctx):
        # The path classes fell back to empty with the configuration: an
        # unjudged write inside a story worktree is not a pass
        # (S4R-rules-10).
        return _block(
            "config_invalid",
            f"{path} in story {story} cannot be classified ({ctx.project.config_error}); "
            "the configuration fell back to defaults with no path classes.",
            "Fix .factory/factory.toml; the rule blocks until the file parses.",
        )
    classes = ctx.classes_of(path)
    if "source" not in classes and "tests" not in classes:
        return None

    if "source" in classes:
        before_red = _holds(ctx, story, "source", "before-red")
        if record is None:
            if not before_red:
                return _block(
                    "no_red_evidence",
                    f"{path} in story {story} is product source, and no passing red "
                    "record for the story exists yet.",
                    f"Run vsdd gate red --story {story}; write source once it passes.",
                )
        elif before_red:
            return _block(
                "red_already_recorded",
                f"{path} in story {story} is product source, and a passing red record "
                "already exists: the before-red grant is spent.",
                f"Run vsdd gate red --story {story} again after the change; the "
                "implementer writes source from here on.",
            )
        return None

    return _frozen_block(ctx, path, story, record)


def _config_invalid(ctx) -> bool:
    """Whether the governing project's ``factory.toml`` did not parse, so the
    path classes are the empty defaults."""
    project = ctx.project
    if project is None:
        return False
    try:
        return project.config_error is not None
    except Exception:
        return False


def _frozen_block(ctx, path: Path, story: str, record):
    """A frozen test stays frozen for every caller without ``tests:frozen``
    (an ``@<method>`` grant only when the caller's stage method is the
    grant's; decision D5)."""
    if record is None or _holds(ctx, story, "tests", "frozen"):
        return None
    if not _is_frozen(path, record):
        return None
    return _block(
        "red_test_frozen",
        f"{path} is frozen by the red record of story {story}; the red gate measured "
        "these tests, and another builder changing them voids the evidence.",
        f"Return blocked again, with data.test_defects naming {path}.",
    )


def _is_frozen(path: Path, record) -> bool:
    """The path, literal or resolved, relative to its own worktree root
    (POSIX), against the record's frozen set. Each form is measured against
    the root its own spelling gives: a symlinked parent (macOS ``/tmp``,
    a linked home) leaves the resolved form in a different spelling of the
    same worktree, and one form's failure is not the other's
    (S4R-rules-2)."""
    frozen = {
        entry.get("file", "")
        for entry in (record.get("frozen") or [])
        if isinstance(entry, dict)
    }
    if not frozen:
        return False
    from ..hooks import gitfs

    relatives = []
    for form in (path, Path(os.path.realpath(path))):
        root = gitfs.worktree_root(form)
        if root is None:
            continue
        try:
            relatives.append(form.relative_to(root).as_posix())
        except ValueError:
            continue  # this form sits in no worktree root; the other may
    return any(relative in frozen for relative in relatives)


def _grants(ctx) -> tuple:
    """The caller's write grants, parsed (finding WR-walls-write-11: one
    table, :mod:`vsdd.hooks.paths`)."""
    return paths.write_grants(ctx.row)


def _holds(ctx, story: str, cls: str, marker: str) -> bool:
    """Whether the caller's row grants ``<cls>:<marker>`` — a grant with an
    ``@<method>`` restriction only when the stage the story's kind gives the
    caller is that method (decision D5, finding WB-walls-write-2)."""
    try:
        grants = _grants(ctx)
    except Exception:
        return False  # a row outside the grant grammar grants nothing here
    for grant in grants:
        if grant.cls != cls or grant.marker != marker:
            continue
        if grant.method:
            from ..state import story_unit

            if story_unit.stage_method(ctx.project.root, story,
                                       ctx.agent_type) != grant.method:
                continue
        return True
    return False


def _has_red_gate(ctx, story: str) -> bool:
    """Whether the story's kind has a red gate. A kind that cannot be read
    counts as having one, and the fault surfaces at the red gate instead of
    the rule crashing (decision D4)."""
    from ..state import story_unit

    try:
        kind = story_unit.story_kind(ctx.project, story)
    except Exception:
        return True
    if not kind:
        return True
    return story_unit.kind_has_red_gate(kind)


def _red_record(ctx, story: str):
    """The passing red record for the story, on any commit of its branch
    since its base. A corrupt record raises: the rule fails closed."""
    from ..state import gate_evidence

    return gate_evidence.evidence(ctx.project, "red", story)


def _block(code: str, reason: str, fix: str):
    from ..hooks.model import Block

    return Block(code, reason, fix)

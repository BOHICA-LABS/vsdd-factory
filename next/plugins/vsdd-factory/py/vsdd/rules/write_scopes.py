"""The write-scopes rule (rules/write-scopes.md; package H3, the write half).

Every path a file tool or a readable ``Bash`` write would change is held to
the checks of rules/write-scopes.md against the caller's wall row — the
seven ordered checks of the page, then the git-directory clause (check 8,
ORCH-1471) consulted last. Two clauses answer for a walled row only — a row
no full grant of the project class covers (``_behind_no_wall``); the main
session and a caller of no page are never asked, and no cell of their own
moves. The directory clause (ORCH-591, ``_directory_refusal``): where the
call's effect is a whole directory — the source of ``mv`` and ``git mv``,
the operand of ``rm -r`` and ``git rm -r``, a copy-over destination that
stands (``hooks.writes.whole_directory_targets``) — a standing directory
target is judged by the files it holds, each walked file answering exactly
as it answers when it is the call's own target, its base question riding
the call's one batch (``_listing_paths``), and the whole answer stands only
for a directory of the project — the gate (``_directory_of_project``) reads
where the directory resolves to, and a folder that holds the project's root
or a recorded worktree; outside the gate the answer is the base's; the walk
is bounded
(``_DIRECTORY_BOUND``, 256 files) and over the bound the call is refused
whole, under the code ``class_not_granted``, its sentence naming the
directory, the bound and the ways that work (``_over_bound_block``). The
planted anchor (fix-create-own-file-C1-7, ``_planted_class``): an
unclassified shell target of a walled row, where a ``.git`` entry stands
between the target and the governing worktree the product recorded, is
re-read against that root, and the ordered checks answer for the class they
name there; a fault of the anchor's own readings fails closed — the block,
never the pass (``_AnchorFault``). One module, ``check`` and nothing else;
the state modules import inside ``check`` (decision D1), so the runner's
import stays cheap.

By decision ORCH-8's shape (5.4 of the plan) a shell write is judged only
where its target is read by :mod:`vsdd.hooks.writes`: in the state
directory, in a class no tool may write, or in a product class the caller's
row does not grant. A shell write to a path no class matches is not
blocked for the main session and for a caller behind no wall — except into
a git directory (the git-directory clause, check 8, ORCH-1471); a walled
row's unclassified target is re-read by the planted anchor, and a standing
directory the call takes whole is judged by the files it holds. Nothing
else measures an unclassified target — read a story's diff for files
outside ``[paths]``. Outside the project the callers other than ``main``
pass unwalled (D4); the main session's shell form passes only into a
``/dev`` device or into Claude Code's own memory and plan directories —
the memory folder of the payload's transcript directory or of a derived
slug (D11, D39 answer 6, platform item 77) — every other
shell target of the main session outside the project is ``outside_project``.

The checks run down the ordered tuple ``_CHECKS``; each check answers a
:class:`~vsdd.hooks.model.Block`, the sentinel ``PASS`` (the form passes at
once) or ``None`` (go on). Every block is built by ``_block(code, **facts)``
over ``_BLOCK_TEXT``, the one table of the 3.2 reasons and fixes. The open
list of what the shell reader does not measure is ledger entry WW-6
(findings/by-package/H3.md).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import stat
import subprocess
from collections.abc import Callable
from pathlib import Path

from ..hooks import paths
from ..hooks.policy import PolicyInvalid, tables

__all__ = ["check", "file_forms", "SELFTEST_CASES"]

_FILE_TOOLS = paths.FILE_TOOLS

#: The sentinel a check returns when the form passes at once (3.2).
PASS = "pass"

#: The selftest case of the rule (row R2 of the wave's ORDER): the b6 call
#: by the main session, a shell write into the state directory. ``{root}`` in
#: every string is replaced by the project root of the selftest's project.
SELFTEST_CASES = (
    {
        "code": "shell_state_write",
        "payload": {
            "hook_event_name": "PreToolUse",
            "tool_name": "Bash",
            "session_id": "selftest",
            "cwd": "{root}",
            "permission_mode": "default",
            "tool_input": {"command": "echo x > .factory/demo/a.txt"},
        },
    },
)


def check(ctx, cfg):
    """The first block of the first target; ``None`` when every form of
    every target passes, or when a ``Bash`` call left no target read."""
    row = ctx.row
    grants = paths.write_grants(row)
    if ctx.tool in _FILE_TOOLS:
        target = ctx.target_literal
        if target is None:
            return _block("no_target", tool=ctx.tool)
        forms = file_forms(ctx)
        for form in forms:
            block = _one_form(ctx, form, grants, bash=False, target=None)
            if block is not None:
                return block
        return _git_directory(ctx, forms)
    if ctx.tool != "Bash":
        return None
    main = ctx.row.name == "main"
    pending = None
    link_pending = None
    move_pending = None
    for segment, segment_paths in _segment_targets(ctx):
        for path in segment_paths:
            abspath = os.path.abspath(path)
            if main and _process_device_path(abspath):
                # The process-relative device names cannot be resolved by the
                # hook process, so they pass on their spelling before any
                # form exists (finding WR-walls-write-C1-1).
                continue
            forms = paths.forms_of(
                path, ctx.project, where=ctx.cwd, plugin_root=_plugin_root(ctx)
            )
            for form in forms:
                # Every form of every other target is judged, a /dev-spelled
                # one included (finding WR-walls-write-C2-1).
                block = _one_form(ctx, form, grants, bash=True, target=abspath)
                if block is not None:
                    return block
            # The directory clause (ORCH-591, narrowed): for a walled row, a
            # standing directory target whose call takes the directory whole
            # — the source of a move, a recursive removal, a copy-over
            # destination that stands — is judged by the files it holds,
            # each walked file answering as it answers when it is the call's
            # own target, its base question riding the call's one batch; the
            # walk is bounded, and over the bound the call is refused whole.
            pending = pending or _directory_refusal(
                ctx, abspath, grants, segment
            )
            # The unread-link clause (ORCH-1792, the ruling (F-3) widened):
            # a write behind a link maker one of whose words the reader
            # cannot read whole, read beside the clause of the git
            # directory and only when the ordered checks passed.
            link_pending = link_pending or _unread_link(
                ctx, segment, path, abspath, grants, forms)
            # The git-directory clause, consulted last and held for the whole
            # call: every check of the ordered tuple has passed every form of
            # this target, and a shell word that holds `..` brings its
            # physical form beside them, for this check alone (ORCH-1471).
            # The first held block is returned only after every target of the
            # call has passed the ordered checks, so a call another check
            # refuses keeps that check's code and its remedy — the clause can
            # only add a refusal (ruling GD1).
            physical = paths.physical_form(path, ctx.cwd)
            if physical is not None:
                forms = forms + paths.forms_of(
                    str(physical),
                    ctx.project,
                    where=ctx.cwd,
                    plugin_root=_plugin_root(ctx),
                )
            pending = pending or _git_directory(ctx, forms)
        link_pending = link_pending or _unread_word_write(ctx, segment, grants)
        move_pending = move_pending or _unread_move_write(ctx, segment)
    return pending or link_pending or move_pending


def _raw_file_field(ctx):
    """The file path as the call typed it, when the tool names one: the
    physical form of a path spelled with ``..`` is measured beside the
    lexical forms (findings WR-walls-write-8)."""
    field = {"NotebookEdit": "notebook_path"}.get(ctx.tool, "file_path")
    value = ctx.tool_input.get(field)
    return value if isinstance(value, str) and value else None


def _plugin_root(ctx) -> str:
    return ctx.env.get("CLAUDE_PLUGIN_ROOT", "") or ""


def file_forms(ctx):
    """The file-tool target's forms as this rule reads them: the file field
    and the plugin root read once, the raw spelling beside them, and
    :func:`paths.forms_of` called with the very arguments ``check`` gives it.
    Public for the rules that must read the same forms write-scopes reads —
    the scratch facts of auto-allow rest on them, and a change here that the
    copy there misses would let the permit and the wall disagree in silence
    (the rider fix-tmp-permits-C1-4)."""
    return paths.forms_of(
        ctx.target_literal,
        ctx.project,
        where=ctx.cwd,
        plugin_root=_plugin_root(ctx),
        raw=_raw_file_field(ctx),
    )


def _shell_targets(ctx):
    """Every read target of every segment, one group per segment: the write
    targets and the readable command string of a ``sh -c``."""
    for _segment, seg_paths in _segment_targets(ctx):
        yield seg_paths


def _segment_targets(ctx):
    """Every segment with its read targets, one ``(segment, paths)`` pair: the
    pairs the unread-link clause (ORCH-1792) reads beside the plain targets
    of ``_shell_targets``."""
    command = ctx.command
    if command is None:
        return
    from ..hooks.writes import shell_command_targets, write_targets

    for segment in command.segments:
        yield segment, write_targets(segment) + shell_command_targets(segment)


#: The step that works, as the clause names it: the link made in a call of
#: its own, whose words the reader reads whole.
_LINK_STEP = "Make the link in a call of its own."


def _behind_no_wall(grants) -> bool:
    """Whether the caller's row stands behind no wall of the unread link
    maker: it holds a full grant of the project class — the main session
    and a caller of no page (co-final-product-357-C1-4, the ruling (T2)).
    Every other row is walled, whatever else its own grants cover."""
    return any(grant.cls == "project" and not grant.create for grant in grants)


def _unread_link(ctx, segment, path, abspath, grants, forms):
    """The clause the ruling (F-3) widened (ORCH-1792, and ORCH-1698's
    unresolved source): a command that makes a link one of whose words the
    reader cannot read whole, and writes through that link's name by a
    relative or unread target, is refused for a caller under a create-only grant or a class
    wall, the sentence naming the step that works — the link made in a call
    of its own. A write by a readable absolute path is no write behind the
    link by this clause; the landings the segment carries are the link
    makers of its earlier segments. A caller a full grant of the project
    class covers — the main session, a caller of no page — stands behind
    no wall, and the clause leaves it alone; every walled row is answered,
    create_only where the landing's covering grants are all create-only
    and unread_link otherwise, never left unblocked because one full grant
    covers the landing (co-final-product-357-C1-4)."""
    landings = getattr(segment, "unread_links", ())
    if not landings:
        return None
    landings = (*landings, *_carried_before(ctx, segment))
    norm = os.path.normpath(abspath)
    for landing in landings:
        if norm == landing or norm.startswith(landing + os.sep):
            break
    else:
        return None
    # the write behind the link, as the segment spells it: a word the
    # command itself expands, or a relative one — resolved, as the reader
    # resolves a write target, at the segment's own place and at every
    # candidate placement the walk gives it (ORCH-1792)
    raws = [redirect.target for redirect in segment.redirects]
    raws.extend(segment.args)
    if segment.where:
        places = (segment.where,)
    else:
        places = tuple(getattr(segment, "placements", ()) or ("",))
    behind = any(
        raw and ("$" in raw or "`" in raw
                 or (not os.path.isabs(raw) and _placed(raw, places, norm)))
        for raw in raws if isinstance(raw, str)
    )
    if not behind:
        return None
    if _behind_no_wall(grants):
        return None
    for form in forms:
        covering = [grant for grant in grants if grant.cls in form.classes]
        if covering:
            if all(grant.create for grant in covering):
                return _block(
                    "create_only",
                    p=path,
                    row=ctx.row.name,
                    cls=covering[0].cls,
                    base_held=False,
                    fix=_LINK_STEP,
                )
            return _block(
                "unread_link",
                p=path,
                row=ctx.row.name,
            )
        if form.classes and "unclassified" not in form.classes:
            return _block(
                "unread_link",
                p=path,
                row=ctx.row.name,
            )
    # no class, no covering grant: the walled row is answered unread_link,
    # as (T2)'s otherwise reads (co-final-product-357-C1-4)
    return _block("unread_link", p=path, row=ctx.row.name)


def _placed(raw, places, norm):
    """Whether a raw relative word, resolved at one of the segment's places
    as the reader resolves a write target, is the judged write."""
    for at in places:
        if os.path.normpath(os.path.abspath(os.path.join(at, raw))) == norm:
            return True
    return False


def _carried_before(ctx, segment) -> tuple[str, ...]:
    """The landings an earlier carrier moved (ORCH-2092's (C)): the command's
    segments are walked up to the write's own, each carrier's destination
    joined, so a link whose landing the unread-link clause holds and that a
    ``mv`` or a link-keeping ``cp`` sets down at a new name is read behind
    that name. A carrier only adds landings; the record is walked in the
    command's order, a landing carried twice carried the second hop too."""
    command = ctx.command
    if command is None:
        return ()
    from ..hooks.writes import carried_unread

    record: tuple[str, ...] = ()
    for before in command.segments:
        if before is segment:
            break
        landings = (*getattr(before, "unread_links", ()), *record)
        record = (*record, *carried_unread(before, landings))
    return record


def _one_form(ctx, form: paths.Form, grants, bash: bool, target=None):
    """One form down the ordered checks; the first failing check's block
    returns (3.2 of the plan). ``target`` is the Bash reader's target as the
    call spells it, normalised lexically, whose form this is (``None`` for a
    file tool)."""
    for check_fn in _CHECKS:
        outcome = check_fn(ctx, form, grants, bash, target)
        if outcome is None:
            continue
        return None if outcome is PASS else outcome
    return None


def _unread_word_write(ctx, segment, grants):
    """A write by an unread word behind an unread link maker (ORCH-1698's
    (f), beside _unread_link): a redirect or an operand holding ``$`` or a
    backtick names no file the reader resolves — the reader leaves it out —
    so the raw word is read here against the landings the segment stands
    behind, for a caller under a create-only grant or a class wall, with the
    step that works named."""
    from ..hooks.writes import write_words

    words = [raw for raw in write_words(segment)
             if isinstance(raw, str) and raw and ("$" in raw or "`" in raw)]
    if not words:
        return None
    landings = getattr(segment, "unread_links", ())
    if not landings:
        return None
    if segment.where:
        places = (segment.where,)
    else:
        places = tuple(getattr(segment, "placements", ()) or ("",))
    for raw in words:
        for at in places:
            norm = os.path.normpath(os.path.abspath(os.path.join(at, raw)))
            if any(norm == landing or norm.startswith(landing + os.sep)
                   for landing in landings):
                break
        else:
            continue
        if _behind_no_wall(grants):
            return None
        # the landing's own class the sentence names: the forms of the
        # landing resolved as the reader resolves a write target
        # (co-final-product-357-C1-4)
        forms = paths.forms_of(
            norm, ctx.project, where=ctx.cwd, plugin_root=_plugin_root(ctx)
        )
        for form in forms:
            covering = [grant for grant in grants if grant.cls in form.classes]
            if covering:
                if all(grant.create for grant in covering):
                    return _block(
                        "create_only",
                        p=norm,
                        row=ctx.row.name,
                        cls=covering[0].cls,
                        base_held=False,
                        fix=_LINK_STEP,
                    )
                return _block("unread_link", p=norm, row=ctx.row.name)
            if form.classes and "unclassified" not in form.classes:
                return _block("unread_link", p=norm, row=ctx.row.name)
        # no class, no covering grant: the walled row is answered
        # unread_link, as (T2)'s otherwise reads (co-final-product-357-C1-4)
        return _block("unread_link", p=norm, row=ctx.row.name)
    return None


def _unread_move_write(ctx, segment):
    """The clause of user row 126 (ORCH-2030): a Bash segment that stands
    behind a move to a directory the command's own text does not name — a
    substitution, a backtick, a name the command gave no literal value, a
    tilde spelling, a glob, a brace, an arithmetic word, a default
    expansion, or a CDPATH the command itself sets — and writes by a
    relative path is refused for every caller, the sentence naming the two
    ways that work: the file's absolute path, or a literal move. The record
    of the move is the walk's own (``hooks.writes``, the field
    ``unread_move``, read on every inner segment the reader walks, ending
    with its subshell and — while every segment between the move and the
    judged one is joined by ``&&`` — at a later move by a literal absolute
    directory, standing again behind ``cd -``, ``popd`` and a bare ``cd``,
    a ``for`` header's literal words read as the move's readings);
    the write words are the write reader's own, marked relative by one more
    reading at a place that cannot exist. Consulted after the ordered checks
    and the other clauses of the shell branch, so a call another check
    refuses keeps that check's code and its remedy."""
    from ..hooks.writes import relative_write_targets

    if getattr(segment, "unread_move", False):
        for word in relative_write_targets(segment):
            return _block("unread_move", p=word)
    for inner in segment.inner or ():
        block = _unread_move_write(ctx, inner)
        if block is not None:
            return block
    return None


# --- the ordered checks of 3.2 -----------------------------------------------


def _check_stray(ctx, form, grants, bash, target):
    stray = paths.stray_state_path(form.path, ctx.project)
    if stray is not None:
        return _block("stray_state_path", p=str(form.path), stray=str(stray))
    return None


def _check_shell_state(ctx, form, grants, bash, target):
    if bash and form.region == "state":
        return _block("shell_state_write", p=str(form.path))
    return None


def _check_unmounted(ctx, form, grants, bash, target):
    if form.region == "state":
        condition = _mount_condition(ctx.project)
        if condition != "ready":
            return _block("state_unmounted", c=condition)
    return None


def _check_class_modes(ctx, form, grants, bash, target):
    fault = _modes_fault(form)
    if fault is None:
        return None
    cls, mode = fault
    if mode == "none":
        return _block("class_read_only", p=str(form.path), cls=cls, fix=_route(form))
    return _block("class_code_only", p=str(form.path), cls=cls, fix=_route(form))


def _check_state_grants(ctx, form, grants, bash, target):
    # A state path goes from the class checks straight to the grants.
    if form.region != "state":
        return None
    return _grants_verdict(ctx, form, grants) or PASS


def _check_tmp(ctx, form, grants, bash, target):
    return PASS if form.region == "tmp" else None


def _check_outside(ctx, form, grants, bash, target):
    if form.region not in ("plugin", "outside"):
        return None
    main = ctx.row.name == "main"
    if bash:
        if not main:
            return PASS  # D4: other callers' shell targets outside pass
        # The main session's shell form outside passes into a /dev device —
        # the reader's target as spelled, or the form's own path, whose
        # resolved destination may itself be a device — or into the
        # platform's memory and plan directories; any other target is
        # refused (D11, D39 answer 6, platform item 77; finding
        # WR-walls-write-C2-1).
        if _device_path(target) or _device_path(form.path) or _platform_path(form.path, ctx):
            return PASS
    elif main and _platform_path(form.path, ctx):
        return PASS  # the main session's file tool at its memory or plans
    return _block("outside_project", p=str(form.path), fix=_outside_fix(form.path))


def _check_region_grant(ctx, form, grants, bash, target):
    if form.region != "project":
        return None
    for grant in grants:
        if grant.method:
            continue
        if grant.cls == "project":
            return PASS
        if grant.cls == "own-worktree" and "own-worktree" in form.classes:
            return PASS
    return None


def _check_config_invalid(ctx, form, grants, bash, target):
    error = _config_error(ctx.project)
    if error is not None:
        return _block("config_invalid", p=str(form.path), error=error)
    return None


def _check_bash_unclassified(ctx, form, grants, bash, target):
    # A Bash target in no class is not measured (D4): it passes directly
    # after config_invalid, before story_only. Narrowed for the spike row
    # (finding WR-spike-bounds-8, the hunk the round grants): a row whose
    # write list grants own-worktree — the spike row's — is refused an
    # unclassified Bash target whose every form lies outside
    # own_roots(where, root, project) and outside the tmp region, decided
    # once per target (finding widen-spike-bounds-r3-C1-1), with the Write
    # tool's remedy text. For every other row the pass stands but for the
    # two clauses of the walled rows: the planted anchor below (a walled
    # row's unclassified target is re-read against the governing worktree
    # the product recorded, its faults failing closed), and the directory
    # clause of check(); the main session and a caller of no page are
    # behind no wall, and no ordinary command of either changes its verdict.
    if bash and "unclassified" in form.classes:
        if any(grant.cls == "own-worktree" for grant in grants) and not _own_reach(
            ctx, target
        ):
            return _block(
                "class_not_granted",
                p=str(form.path),
                cls=form.classes[0],
                row=ctx.row.name,
                fix=_route(form),
            )
        # The planted anchor (fix-create-own-file-C1-7): for a walled row,
        # where an entry named .git stands between the target and the
        # governing worktree the product recorded, the class is read again
        # against that root, and the ordered checks answer for the class
        # they name there — a class the row may not write refuses, a class
        # the row's grants cover leaves the pass as it was. A fault of the
        # anchor's own readings fails closed: it answers as a plant answers,
        # the block, never the pass.
        if not _behind_no_wall(grants):
            try:
                planted = _planted_class(ctx, form)
            except _AnchorFault:
                return _block(
                    "class_not_granted",
                    p=str(form.path),
                    cls=form.classes[0],
                    row=ctx.row.name,
                    fix=_route(form),
                )
            if planted is not None:
                swayed = paths.Form(form.path, (planted,), form.region)
                verdict = _grants_verdict(ctx, swayed, grants)
                if verdict is not None:
                    return verdict
        return PASS
    return None


def _own_reach(ctx, target) -> bool:
    """The one decision of the spike row's unclassified target: relief when
    any form of the target lies inside own_roots(where, root, project) or is
    of the tmp region — the first match of the regions, so a form of the
    project never relieves as tmp; a link is judged by its destination form,
    the resolved path where it lands (finding widen-spike-bounds-r3-C1-1).
    No project, or a target whose reading left no path, names nothing."""
    if ctx.project is None or not target:
        return False
    forms = paths.forms_of(
        target, ctx.project, where=ctx.cwd, plugin_root=_plugin_root(ctx)
    )
    for form in forms:
        real = Path(os.path.realpath(str(form.path)))
        for root in paths.own_roots(ctx.cwd, ctx.project.root, ctx.project):
            try:
                real.relative_to(Path(os.path.realpath(str(root))))
            except ValueError:
                continue
            return True
        if form.region == "tmp":
            return True
    return False


#: The bound of the directory clause's walk, in files held: over the bound
#: the call is refused whole (the head's word (W2), the answer the director's
#: row rules — not the pass the measure alone had placed here). The number is
#: the head's word (W6): 256, where a walk of a create-only class reads under
#: half the runner's own deadline once a whole suite runs beside it; a
#: directory of the .venv scale stands over it.
_DIRECTORY_BOUND = 256


class _AnchorFault(Exception):
    """A fault of the planted anchor's own readings — the layout's question,
    the class table, the re-read: the anchor answers it as a plant answers,
    the block, never the pass (finding fix-create-own-file-C1-7 (2))."""


def _within(inner: Path, outer: Path) -> bool:
    """Whether ``inner`` lies in ``outer``, ``inner == outer`` among it."""
    try:
        inner.relative_to(outer)
    except ValueError:
        return False
    return True


def _directory_of_project(ctx, abspath) -> bool:
    """The gate to the project (the ruling's (P5), the director's answer on
    the addition of 10:04 to USER row 248, terms (16) to (18)): whether the
    standing directory ``abspath`` is of the project — (i) where it
    resolves into the project, its resolved place lying in the project's
    root or in a story worktree the product recorded, each root resolved:
    the gate reads where the directory resolves to, not the word as typed;
    or (ii) where it holds the project's root or the product's folder of
    recorded worktrees: one word on a parent must not take the project.
    The recorded worktrees are read at the layout's own place,
    ``<root>/.worktrees`` (:mod:`vsdd.state.worktrees`), resolved — a story
    worktree stands under the root by that layout, so in every landed world
    the two halves read the root. Outside the gate the answer is the
    base's. LIMIT, named in the round's record: the gate reads the word's
    own letters first and then their resolution — a word whose parent
    components stand behind a link is read where its letters lead, not
    where the disk leads, so a directory of the project reached through the
    disk behind such letters is not asked, and the hole stays open there as
    on the base; nor is a directory typed inside the project that resolves
    outside it (a link in the project that leads out) asked here."""
    root = Path(os.path.realpath(str(ctx.project.root)))
    place = Path(os.path.realpath(abspath))
    worktrees = Path(os.path.realpath(str(root / ".worktrees")))
    for home in (root, worktrees):
        if _within(place, home):
            return True
        if _within(home, place):
            return True
    return False


def _directory_refusal(ctx, abspath, grants, segment=None):
    """The directory clause (finding ORCH-591, narrowed): for a walled row —
    a row no full grant of the project class covers — a readable shell write
    whose target is a standing directory is judged by the files the
    directory holds, but only where the call's effect is the whole
    directory: the source of ``mv`` and of ``git mv``, the operand of ``rm``
    with a recursive option and of ``git rm`` with ``-r``, a copy-over
    destination that stands (``hooks.writes.whole_directory_targets``
    answers the targets, by the reader's own readings). Every other program
    the reader names a target for — a ``find``, ``touch``, a restore, a
    redirect, an archiver — is judged as the base judged it, byte for byte.
    A row that may only create files of a class cannot move, copy over or
    remove a whole directory of the base's files of that class by one shell
    word, and then create new files at the old paths. The clause answers
    only for a directory of the project — ``_directory_of_project`` is the
    gate, read before the walk here and inside ``_walked_state``; outside
    the gate the answer is the base's. Each walked file
    answers exactly as that file answers when it is the call's own target:
    its base question rides the call's one batch (``_listing_paths``), no
    second git call is made, and where the question has no answer the block
    stands as it does for a named target. The walk is bounded
    (``_DIRECTORY_BOUND``): a directory that holds more files than the
    bound is refused whole, over the code ``class_not_granted``, by
    :func:`_over_bound_block`; a directory that does not stand, and every
    target the call does not take whole, leave the base's answer."""
    if ctx.project is None or _behind_no_wall(grants):
        return None
    if not os.path.isdir(abspath):
        return None
    if segment is None or not _whole_directory_taken(segment, abspath):
        return None
    if not _directory_of_project(ctx, abspath):
        return None
    held, over = _walked(ctx, abspath)
    if over:
        return _over_bound_block(abspath)
    for member in held:
        forms = paths.forms_of(
            member, ctx.project, where=ctx.cwd, plugin_root=_plugin_root(ctx)
        )
        for form in forms:
            block = _one_form(ctx, form, grants, bash=True, target=member)
            if block is not None:
                return _directory_block(block, abspath)
    return None


def _whole_directory_taken(segment, abspath) -> bool:
    """Whether the segment's call takes ``abspath`` whole: the target stands
    among the spellings :func:`hooks.writes.whole_directory_targets` answers
    — the mover's sources, the recursive remover's operands, the copy-over
    destination that stands — resolved as ``check`` resolves its own
    targets. A target of any other program is judged by no walk."""
    from ..hooks.writes import whole_directory_targets

    taken = whole_directory_targets(segment)
    if not taken:
        return False
    return abspath in {os.path.abspath(word) for word in taken}


def _walked(ctx, abspath):
    """The files ``abspath`` holds for this call, up to the bound, and
    whether the bound is over: the walk of :func:`_directory_refusal`, made
    once for the call and shared with ``_listing_paths``, whose members ride
    the call's one batch. ``(held, over)``: ``held`` the walked file paths,
    ``over`` whether the directory held more files than the bound."""
    state = _walked_state(ctx)
    return state.get(abspath, ([], False))


def _walked_state(ctx) -> dict:
    """Every standing directory of the call that the call takes whole,
    walked once to the bound: ``{abspath: (held, over)}``, cached on the
    call's own context. The walk reads the file system alone — no
    subprocess — and stops one file past the bound. A directory outside the
    gate (``_directory_of_project``) is walked no further: no file of it
    rides the call's batch."""
    cached = ctx._cache.get(("directory-walked",))
    if cached is not None:
        return cached
    state: dict = {}
    ctx._cache[("directory-walked",)] = state
    from ..hooks.writes import whole_directory_targets

    for segment, segment_paths in _segment_targets(ctx):
        try:
            taken = {
                os.path.abspath(word)
                for word in whole_directory_targets(segment)
            }
        except Exception:
            taken = set()
        for path in segment_paths:
            abspath = os.path.abspath(path)
            if abspath not in taken or abspath in state:
                continue
            if not os.path.isdir(abspath):
                continue
            if not _directory_of_project(ctx, abspath):
                continue
            held: list[str] = []
            over = False
            for base, _dirs, names in os.walk(abspath):
                for name in names:
                    if len(held) >= _DIRECTORY_BOUND:
                        over = True
                        break
                    held.append(os.path.join(base, name))
                if over:
                    break
            state[abspath] = (held, over)
    return state


def _walked_targets(ctx) -> list[str]:
    """Every file the call's whole-directory walks hold: the names that ride
    the call's one batch beside its own targets, so each walked file's base
    question is answered in the same read-only git call (no second call)."""
    members: list[str] = []
    for held, _over in _walked_state(ctx).values():
        members.extend(held)
    return members


def _over_bound_block(abspath):
    """The clause's answer over the bound (the head's word (W2)): the block,
    under a code the rule already holds, its sentence naming the directory,
    the bound, and the three ways that work — the files, or the
    subdirectories of at most the bound, moved or removed by their own
    names; the build output removed by the tool that made it; the directory
    left to the main session, whose own call meets no new refusal."""
    from ..hooks.model import Block

    reason = (
        f"The directory {abspath} holds more files than this rule reads of "
        f"one call ({_DIRECTORY_BOUND}), so the call is refused whole."
    )
    fix = (
        "Move or remove the files, or the subdirectories of at most the "
        "bound, by their own names; remove build output by the tool that "
        "made it; or leave the directory to the main session."
    )
    return Block("class_not_granted", reason, fix)


#: The codes a walked file's block carries in every kept cell of the
#: clause (the ruling's (P1), the head's word (W4)): there the ruled
#: remedy stands; every other code keeps the walked file's own remedy.
_RULED_REMEDY_CODES = ("create_only", "class_not_granted")


def _directory_block(block, directory):
    """The clause's block: the contained file's own code and reason, the
    directory the call names said beside the file's reason, and — for the
    codes a walked file carries in every kept cell of the clause,
    ``create_only`` and ``class_not_granted`` — a remedy that names the
    ways that work: the files the row may write are moved or removed by
    their own names, and a directory that holds another's file is left to
    the caller that may write it. Every other code keeps the walked file's
    own remedy, with the directory beside it either way."""
    from ..hooks.model import Block

    if block.code in _RULED_REMEDY_CODES:
        fix = (
            "Move or remove the files the row may write, each by its own "
            "name; a directory that holds another caller's file is left to "
            "the caller that may write it."
        )
    else:
        fix = block.fix
    return Block(
        block.code,
        f"{block.reason} The call's target is the directory {directory}; "
        "this answer is the first of the files it holds (ORCH-591).",
        fix,
        block.looked,
    )


def _planted_class(ctx, form):
    """The planted anchor's question (finding fix-create-own-file-C1-7): the
    product class of a walled row's unclassified target, read against the
    governing worktree the product recorded — the story worktree the
    product cut when one holds the path, else the project's root — where a
    ``.git`` entry stands between the two. The walk to the nearest holder
    is the classifier's own, asked of
    :func:`project.holding_worktree_root` (one home for the walk, (P4)(3));
    the re-read matches the precedence over the shipped table by
    :func:`project.class_against_root`, the root handed in and the
    context's parsed table carried (no second load, ORCH-1644 (T1)).
    ``None`` when no plant is proven — the governing root holds the target's
    nearest ``.git``, or the holder stands above or beside it, or the
    layout names the tree a hub member's, whose own root governs it — or
    when the re-read matches no class either: the pass of D4 stands. A
    fault of the layout's question or of the class table fails closed:
    :class:`_AnchorFault`, answered by the block, never the pass."""
    if ctx.project is None or form.region != "project":
        return None
    governing = Path(os.path.abspath(str(ctx.project.root)))
    story = ctx.story_at(str(form.path.parent))
    if story:
        story_worktree = _story_worktree(ctx, story)
        if story_worktree is not None:
            governing = Path(os.path.abspath(str(story_worktree)))
    else:
        from ..hub import is_hub as _layout_is_hub

        try:
            if _layout_is_hub(ctx.project.config):
                from ..hub import repo_of_tree

                if repo_of_tree(governing, ctx.project.config, form.path):
                    return None  # a member's tree the layout names governs
        except Exception as fault:
            raise _AnchorFault(str(fault)) from fault
    from ..project import class_against_root, holding_worktree_root

    holder = holding_worktree_root(form.path)
    if holder is None:
        return None
    if os.path.realpath(str(holder)) == os.path.realpath(str(governing)):
        return None
    try:
        holder.relative_to(governing)
    except ValueError:
        return None  # the holder stands above or beside the governing root
    try:
        classes = ctx._class_table()
    except Exception as fault:
        raise _AnchorFault(str(fault)) from fault
    data = getattr(ctx.project.config, "data", ctx.project.config)
    try:
        name = class_against_root(
            form.path, governing, data=data, classes=classes
        )
    except Exception as fault:
        raise _AnchorFault(str(fault)) from fault
    if name is None or name == "unclassified":
        return None
    return name


def _check_story_only(ctx, form, grants, bash, target):
    if ctx.row.get("story_only") is True and ctx.story_at(str(form.path.parent)) is None:
        return _block(
            "story_only",
            p=str(form.path),
            row=ctx.row.name,
            root=_project_root(ctx.project),
        )
    return None


def _check_unclassified(ctx, form, grants, bash, target):
    if "unclassified" not in form.classes or not _grants_a_product_class(grants):
        return None
    return _block(
        "unclassified",
        p=str(form.path),
        fix=_unclassified_fix(form.path, ctx.project, grants),
    )


def _check_grants(ctx, form, grants, bash, target):
    return _grants_verdict(ctx, form, grants)


_CHECKS = (
    _check_stray,
    _check_shell_state,
    _check_unmounted,
    _check_class_modes,
    _check_state_grants,
    _check_tmp,
    _check_outside,
    _check_region_grant,
    _check_config_invalid,
    _check_bash_unclassified,
    _check_story_only,
    _check_unclassified,
    _check_grants,
)


def _git_directory(ctx, forms):
    """The git-directory clause, the rule's check 8 (ORCH-1471, ruling GD1),
    consulted LAST: it is handed a target only after every check of the
    ordered tuple has had its say and none refused, so a call another check
    refuses keeps its code and its remedy, and the clause can only add a
    refusal. Every caller is bound, the main session and ``other`` among
    them, the file tools and a readable shell write alike, with no grant and
    no relax key (ruling GD2, the director's answer on user row 116).

    The clause refuses where a form of the target lies in the project — its
    region is ``project`` or ``state`` — and holds, BELOW the project's
    resolved root, a path part named ``.git``, compared without regard to
    case (the comparison of ORCH-720): a repository's own directory, a file
    below it, a worktree's own ``.git`` entry, a hub member's. Only the
    parts below the root are read, so a project kept under a folder named
    ``.git`` stays writable, as co-final-product-19-C2-1 ruled for
    ``.factory``. The check reads names only — no file content, no git child
    is started — so an entry that is not there yet is refused as a standing
    one, and a form in the temp region or outside the project is not this
    check's. A form's PASS from an earlier check (D4's unclassified shell
    write) shields nothing here: the clause is consulted by ``check`` after
    the ordered checks, not inside their first verdict."""
    if ctx.project is None:
        return None
    root = Path(os.path.realpath(ctx.project.root))
    for form in forms:
        if form.region not in ("project", "state"):
            continue
        try:
            below = form.path.relative_to(root).parts
        except ValueError:
            continue
        if any(part.casefold() == ".git" for part in below):
            return _block("git_directory", p=str(form.path))
    return None


def _on_disk(path) -> bool:
    """Whether ``path`` answers as an existing entry of the file system
    (findings fix-create-own-file-r3-C1-2, fix-create-own-file-r3-C2-1):
    ``False`` only when the file system itself says the name is free — no
    entry behind the links the name holds, or a walk over a component that
    is no directory. A path the call cannot measure — a directory the
    caller may not search, a loop, a name too long — answers ``True``, the
    doubtful case: the question becomes the base's, and the doubtful
    answers of the base keep the block (fail closed). Asked with ``stat``,
    which follows links as the ``os.path.exists`` before it did: a link
    whose target is absent reads as a free name here, and a write through
    it makes the target (finding fix-create-own-file-r3-C2-1) — yet the
    free name is owed the create-only question where a link stands at the
    name itself: that question is asked of the name where the link stands,
    so the name is a new one only as the story's own link (finding
    ORCH-855). ``stat`` of an entry behind an unsearchable directory
    raises, as ``lstat``'s does."""
    try:
        os.stat(path)
    except (FileNotFoundError, NotADirectoryError):
        return False
    except OSError:
        return True
    return True


def _link_stands(path) -> bool:
    """Whether a symbolic link stands at the name itself — asked with
    ``lstat``, the last component not followed (finding ORCH-855). A name
    ``stat`` refuses and ``lstat`` resolves is a link whose target the file
    system cannot reach; the create-only question is then asked of the name
    where the link stands, never of the link's target."""
    try:
        return stat.S_ISLNK(os.lstat(path).st_mode)
    except (OSError, ValueError):
        return False


def _base_question_path(path) -> Path:
    """The one name the create-only base question is asked of (finding
    co-final-product-18-r2-C1-2): for a link whose target is absent, the
    name where the link stands — its directory resolved, its last component
    not followed, never the link's target; for every other entry the path
    resolved, the place a link whose target exists lands. One name a form,
    so every target of the call rides the one ``cat-file --batch`` and no
    second git call is spent on a link the listing spelled by its target."""
    if _link_stands(path) and not _on_disk(path):
        return Path(os.path.realpath(str(Path(path).parent))) / Path(path).name
    return Path(os.path.realpath(str(path)))


def _grants_verdict(ctx, form: paths.Form, grants):
    """Checks 2 and 3 over one form's classes: any matched class grants
    (P3SEAM-23), ``:create`` holds for a new file and, by the story's-own
    clause (finding ORCH-534), for a file the story's base does not hold
    when the grant covers the caller's stage by its method; a link whose
    target is absent is asked as for an existing file, of the name where
    the link stands, so the name is free only as the story's own link
    (finding ORCH-855); an ``@<method>``
    grant holds only when the stage the caller's story kind gives the agent
    is that method (decision D5, finding WB-walls-write-2); when no covering
    grant holds, the class is not granted."""
    p = form.path
    covering = [grant for grant in grants if grant.cls in form.classes]
    if covering:
        if (_on_disk(p) or _link_stands(p)) and all(
            grant.create for grant in covering
        ):
            holds = _create_grant_holds(ctx, form, covering)
            if holds is not False:
                # The base question was answered (a file of the base: the
                # block says so) or it was not asked or could not be
                # answered (fail closed, the words the block always had).
                return _block(
                    "create_only",
                    p=str(p),
                    row=ctx.row.name,
                    cls=covering[0].cls,
                    base_held=holds is True,
                )
        if all(grant.method for grant in covering):
            wanted = _stage_method(ctx, form)
            for grant in covering:
                if grant.method == wanted:
                    return None
            first = covering[0]
            return _block(
                "class_not_granted",
                p=str(p),
                cls=first.cls,
                row=ctx.row.name,
                fix=_route(form),
            )
        return None
    if form.classes:
        return _block(
            "class_not_granted",
            p=str(p),
            cls=form.classes[0],
            row=ctx.row.name,
            fix=_route(form),
        )
    return _block(
        "class_not_granted",
        p=str(p),
        cls="",
        row=ctx.row.name,
        fix="The state directory holds only the factory's own files.",
    )


def _create_grant_holds(ctx, form: paths.Form, covering) -> bool | None:
    """The story's-own clause (finding ORCH-534): whether the covering
    all-``:create`` grants hold for an existing file after all. ``True``
    when the story's base holds the path — a file of the codebase, refused
    in every form; ``False`` when the base provably does not hold it — the
    file is the story's own, made in this story's worktree, and its maker
    may write it again, edit it, move it or remove it. ``None`` when the
    question was not asked (no covering grant carries the caller's stage by
    its method) or cannot be answered: every doubtful case keeps the block
    as it stood."""
    wanted = _stage_method(ctx, form)
    if not any(grant.method == wanted for grant in covering):
        return None
    return _story_base_holds(ctx, form)


def _story_worktree(ctx, story: str) -> Path | None:
    """The story's worktree as the product cuts it,
    ``<project root>/.worktrees/<story>`` (:func:`state.worktrees.story_path`),
    the location no walled caller can move — unlike the nearest ``.git``,
    which one shell write can plant (finding fix-create-own-file-C1-1).
    ``None`` when the layout refuses the id."""
    from ..state import worktrees as state_worktrees

    try:
        return Path(state_worktrees.story_path(ctx.project.root, story))
    except Exception:
        return None


def _listing_paths(ctx, worktree: Path) -> list[str]:
    """Every project-region path of the call that reads into this story
    worktree, relative to its root (finding fix-create-own-file-C1-5): one
    ``cat-file --batch`` answers them all, so the second target of a shell
    call is not lost to the one-subprocess budget. The walked files of the
    directory clause ride the same batch (ORCH-591, the point (P2) of the
    ruled pass): each file a walk finds answers exactly as it answers when
    it is the call's own target, and no second git call is made. A link
    whose target is absent is listed by the name where it stands, never by
    its absent target (finding co-final-product-18-r2-C1-2). A target the
    listing is not asked for answers through no cache and fails closed."""
    raw = _raw_file_field(ctx) if ctx.tool in _FILE_TOOLS else None
    if ctx.tool in _FILE_TOOLS:
        candidates = [ctx.target_literal] if ctx.target_literal else []
    elif ctx.tool == "Bash":
        candidates = []
        for segment_paths in _shell_targets(ctx):
            candidates.extend(segment_paths)
        candidates.extend(_walked_targets(ctx))
    else:
        return []
    root = Path(os.path.realpath(str(worktree)))
    names: list[str] = []
    for candidate in candidates:
        for form in paths.forms_of(
            candidate, ctx.project, where=ctx.cwd, plugin_root=_plugin_root(ctx), raw=raw
        ):
            if form.region != "project":
                continue
            try:
                names.append(
                    _base_question_path(form.path).relative_to(root).as_posix()
                )
            except ValueError:
                continue  # a link that leaves the worktree
            if _link_stands(form.path):
                # A link stands at the name: the base is asked both at the
                # name where it stands and at the place it lands (finding
                # co-final-product-18-r2-C1-1), and every name of every
                # form's question rides the one batch.
                landing = Path(os.path.realpath(str(form.path)))
                standing = (
                    Path(os.path.realpath(str(form.path.parent))) / form.path.name
                )
                for place in (landing, standing):
                    try:
                        names.append(place.relative_to(root).as_posix())
                    except ValueError:
                        continue  # a place outside the worktree is asked through no batch
    seen: set[str] = set()
    return [name for name in names if not (name in seen or seen.add(name))]


def _story_base_holds(ctx, form: paths.Form) -> bool | None:
    """Whether the story's base — the commit the story's worktree was cut
    from — holds a file at the form's path: ``True``, ``False``, or ``None``
    when no answer can be read. The base is the ``delivery.base`` the tool
    records at admission and re-records at a rebase, read from the story's
    closure record in the state directory, which no walled caller writes.
    The question runs against the story's own worktree
    (:func:`_story_worktree`): a path whose nearest ``.git`` stands before
    that root is shadowed by an entry the caller itself wrote, and is
    answered by the block (finding fix-create-own-file-C1-1); so is a file
    whose stat is not a regular file of one link — a directory, a FIFO, a
    hard link whose write would reach the base's inode under a name of the
    story's own (finding fix-create-own-file-C1-2, fix-create-own-file-C1-4).
    A link whose target is absent is asked as for an existing file, of the
    name where the link stands — its directory resolved, its last component
    not followed, never of the link's target (finding ORCH-855): the base
    provably holds no entry at that name, the link is the story's own; the
    base holds an entry there, a link or a file, and the block keeps it.
    Wherever a link stands, the one batch asks the base both at the name
    where the link stands and at the place it lands, and an entry at either
    holds — also where the link's target exists, its name having been made
    by the story since (finding co-final-product-18-r2-C1-1) — and every
    place asked rides the same batch as the listing's names (finding
    co-final-product-18-r2-C1-2).
    The path question is answered only from the objects of one read-only git
    call, no replace objects, no optional locks, bounded as the rule's other
    git reads are: one ``cat-file --batch`` with no pathspec, asked for the
    recorded base, its tree and the path's directory prefixes, whose every
    answer the rule hashes itself — a commit whose hash is the recorded
    base, the tree its ``tree`` line names, and each subtree under the id its
    hashed parent names — so no replace ref, no packed line and no pack
    git serves unhashed can make a file of the base read as the story's own
    (finding fix-create-own-file-C2-1, ORCH-589). Every project-region
    target of the call is walked and its answer cached (finding
    fix-create-own-file-C1-5). ``None`` when no story worktree holds the
    path, no base of the object-id shape is recorded, a link leaves the
    worktree, the path is not a file of one link, or the batch answer is
    missing, of another shape or out of time: the caller blocks (ORCH-534).
    A component's absence is proved by the file's identity, not by a
    predicted fold alone: the walk is handed the question ``same``, which
    asks the file system whether an entry of the level is the path's own
    file, or directory, at that level (finding ORCH-657)."""
    if form.region != "project" or ctx.project is None:
        return None
    story = ctx.story_at(str(form.path.parent))
    if not story:
        return None
    from ..hooks import gitfs

    worktree = _story_worktree(ctx, story)
    if worktree is None:
        return None
    located = gitfs.worktree_root(form.path)
    if located is None or os.path.realpath(str(located)) != os.path.realpath(
        str(worktree)
    ):
        return None  # a .git entry stands between the path and the story worktree
    # A link whose target is absent stands at the name (finding ORCH-855):
    # the question is asked of the name where the link stands — its
    # directory resolved, its last component not followed — never of the
    # link's target alone; wherever a link stands, the same batch asks the
    # base both at the name where the link stands and at the place it
    # lands, and a base entry at either holds (finding
    # co-final-product-18-r2-C1-1). A proven miss at every place asked is
    # the story's own, and no answer keeps the block.
    dangling = _link_stands(form.path) and not _on_disk(form.path)
    resolved = _base_question_path(form.path)
    root_dir = Path(os.path.realpath(str(worktree)))
    try:
        relative = resolved.relative_to(root_dir)
    except ValueError:
        return None  # a link that leaves the worktree
    others: list[str] = []
    if _link_stands(form.path):
        standing = Path(os.path.realpath(str(form.path.parent))) / form.path.name
        for place in (standing, Path(os.path.realpath(str(form.path)))):
            if place == resolved:
                continue
            try:
                other = place.relative_to(root_dir).as_posix()
            except ValueError:
                continue  # a place outside the worktree is asked through no batch
            if other not in others:
                others.append(other)

    def same(level: list[str], entry: str, component: str) -> bool | None:
        """The identity question (finding ORCH-657): whether the base's
        entry is, on the file system, the thing the call names at this
        level — the file at the last component, the directory at one above.
        The base's own entry under another spelling shares the path's own
        ``st_dev`` and ``st_ino``. A failed lstat of an entry is not the
        path; a failed lstat of the path's own component means the identity
        cannot be asked at all: ``None``, and the walk does not read the
        miss as absence (finding ORCH-657). The component's own answer is
        taken once a question: a level of a thousand entries is a thousand
        lstat calls, not two thousand."""
        key = (*level, component)
        try:
            mine = owned[key]
        except KeyError:
            try:
                owned[key] = mine = os.lstat(str(Path(root_dir, *level, component)))
            except (OSError, ValueError):
                owned[key] = mine = None
        if mine is None:
            return None
        try:
            theirs = os.lstat(str(Path(root_dir, *level, entry)))
        except (OSError, ValueError):
            return False
        return (theirs.st_dev, theirs.st_ino) == (mine.st_dev, mine.st_ino)

    owned: dict[tuple, object] = {}
    try:
        st = os.lstat(form.path) if dangling else os.stat(form.path)
    except OSError:
        return None
    if dangling:
        if st.st_nlink != 1:
            return None  # a link of more than one name: not a file of one link
    elif not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
        return None  # a directory, a FIFO or a hard link: not a file of one link

    def with_others(get, verdict: bool | None) -> bool | None:
        """The question's answer beside the places the one batch asked for
        the link's sake: a proven miss at the place the question fell is no
        story's own while the base holds an entry at another place asked
        (finding co-final-product-18-r2-C1-1)."""
        if verdict is False and others:
            if any(get(other) is True for other in others):
                return True
        return verdict

    key = ("create-base", str(worktree), relative.as_posix())
    cached = ctx._cache.get(key)
    if cached is not None:
        return with_others(
            lambda name: ctx._cache.get(("create-base", str(worktree), name)),
            cached,
        )
    from ..state import cycles

    try:
        closure = cycles.closure_find(ctx.project, "story", story)
    except Exception:
        return None  # a record that cannot be read leaves the answer unreadable
    delivery = (closure or {}).get("delivery") or {}
    base = str(delivery.get("base", ""))
    if not _base_id_shape(base):
        return None  # a base in no object-id shape answers nothing
    targets = _listing_paths(ctx, worktree)
    for mine in (relative.as_posix(), *others):
        if mine not in targets:
            targets.insert(0, mine)
    asked = _batch_requests(base, targets)
    if asked is None:
        return None  # a prefix the batch framing cannot carry
    payload, prefixes = asked
    try:
        done = gitfs.git(
            ctx,
            ("--no-replace-objects", "--no-optional-locks", "cat-file", "--batch"),
            cwd=worktree,
            stdin=payload,
        )
    except (RuntimeError, subprocess.TimeoutExpired, OSError):
        return None
    if done.returncode != 0 or not isinstance(done.stdout, bytes):
        return None
    answers = _batch_objects(done.stdout, 2 + len(prefixes))
    if answers is None:
        return None
    verdicts = _walk_base_answers(answers, base, prefixes, targets, same)
    for name, verdict in verdicts.items():
        if verdict is not None:
            ctx._cache[("create-base", str(worktree), name)] = verdict
    return with_others(verdicts.get, verdicts.get(relative.as_posix()))


# --- the hashed reading of the base (finding fix-create-own-file-C2-1) --------

#: The lower-case hexadecimal digits of an object id, as git prints one.
_OCTETS = frozenset("0123456789abcdef")

#: The modes of a tree entry that name a file the base holds: a regular file
#: either executable or not, and a symbolic link.
_FILE_MODES = frozenset({"100644", "100755", "120000"})

#: The mode of a tree entry that names a directory: no leading zero, as git
#: writes it.
_TREE_MODE = "40000"

#: The hash of an object id's width.
_HASHES = {40: hashlib.sha1, 64: hashlib.sha256}


def _base_id_shape(base: str) -> bool:
    """Whether ``base`` is an object id in the shape the recorded base takes:
    40 or 64 lower-case hexadecimal digits (SHA-1 or SHA-256)."""
    if len(base) not in (40, 64):
        return False
    return all(character in _OCTETS for character in base)


def _object_id(raw: bytes) -> str | None:
    """The object id ``raw`` spells, 40 or 64 lower-case hexadecimal digits,
    as ``str``; ``None`` otherwise."""
    if len(raw) in (40, 64) and all(character in _OCTETS for character in raw.decode("latin-1")):
        return raw.decode("ascii")
    return None


def _batch_requests(base: str, targets: list[str]) -> tuple[bytes, list[str]] | None:
    """The input of the one ``cat-file --batch`` call and the directory
    prefixes it answers: the recorded base, its tree, and ``<base>:<D>`` for
    every directory prefix D of every target, in order, none twice. A prefix
    that holds a newline cannot ride the batch framing and answers nothing:
    ``None`` (finding fix-create-own-file-C2-1)."""
    prefixes: list[str] = []
    seen: set[str] = set()
    for name in targets:
        parts = name.split("/")
        for depth in range(1, len(parts)):
            prefix = "/".join(parts[:depth])
            if "\n" in prefix:
                return None
            if prefix not in seen:
                seen.add(prefix)
                prefixes.append(prefix)
    lines = [base, base + "^{tree}", *(base + ":" + prefix for prefix in prefixes)]
    return ("\n".join(lines) + "\n").encode("utf-8", "surrogateescape"), prefixes


def _batch_objects(
    stdout: bytes, count: int
) -> list[tuple[str, str, bytes] | None] | None:
    """The answers of a ``cat-file --batch`` output stream, one per request
    line: ``(oid, kind, body)``, or ``None`` where the request names no
    object. A found object's head is ``<oid> <kind> <size>``; any other
    shape of the head is a missing answer, and a body shorter than its size,
    or without the newline behind it, is a short read that answers ``None``
    for the whole read (finding fix-create-own-file-C2-1)."""
    answers: list[tuple[str, str, bytes] | None] = []
    at = 0
    for _ in range(count):
        end = stdout.find(b"\n", at)
        if end < 0:
            return None  # a short read
        head = stdout[at:end]
        at = end + 1
        fields = head.split(b" ")
        oid = _object_id(fields[0]) if len(fields) == 3 else None
        if (
            oid is None
            or fields[1] not in (b"commit", b"tree", b"blob", b"tag")
            or not fields[2].isdigit()
        ):
            answers.append(None)  # the request names no object
            continue
        size = int(fields[2])
        body = stdout[at:at + size]
        if len(body) != size or stdout[at + size:at + size + 1] != b"\n":
            return None  # a short read
        at += size + 1
        answers.append((oid, fields[1].decode("ascii"), body))
    return answers


def _tree_entries(body: bytes, raw_len: int) -> dict[bytes, tuple[str, str]] | None:
    """The entries of a tree body the rule has hashed: name ->
    (mode, id hex). An entry is ``<mode> <name>\\0<the raw id>``; a body that
    does not parse, or an entry whose raw id is short, is no tree: ``None``."""
    entries: dict[bytes, tuple[str, str]] = {}
    at = 0
    while at < len(body):
        space = body.find(b" ", at)
        nul = body.find(b"\0", space + 1)
        if space < 0 or nul < 0:
            return None
        ident = body[nul + 1:nul + 1 + raw_len]
        if len(ident) != raw_len:
            return None
        entries[body[space + 1:nul]] = (
            body[at:space].decode("ascii", "replace"),
            ident.hex(),
        )
        at = nul + 1 + raw_len
    return entries


def _hashed(hashes, kind: str, body: bytes) -> str:
    """The id an object of ``kind`` and ``body`` is named by: the hash over
    ``<kind> <size>\\0<body>`` (finding fix-create-own-file-C2-1)."""
    return hashes(kind.encode() + b" " + str(len(body)).encode() + b"\0" + body).hexdigest()


def _walk_base_answers(
    answers: list[tuple[str, str, bytes] | None],
    base: str,
    prefixes: list[str],
    targets: list[str],
    same: Callable[[list[str], str, str], bool | None] | None = None,
) -> dict[str, bool | None]:
    """The verdict for every target, walked component by component through
    tree bodies the rule has hashed first: ``True`` — a last component held
    with the mode of a file or a link (100644, 100755, 120000), which proves
    the base holds the path; ``False`` — a component whose absence the file
    system itself confirms: no entry of its level is the thing the call
    names, the identity question ``same`` says (the level's directory parts,
    the entry's name, the component), and no entry equals it under the
    walls' own fold (``paths._folded``: NFC, then casefold); ``None`` — no
    answer: a component its level holds under the fold or by identity and
    not byte for byte — a base file the listing of a folding file system
    spells otherwise than the tree does (finding fix-create-own-file-r2-C1-1),
    or whose alias the file system resolves to the same file (finding
    ORCH-657) —, a miss with no identity question given (fail closed), a
    miss the identity question cannot measure (it answers ``None``: the file
    system says nothing for the path's own component), a gitlink (160000), a
    last component that is a tree, a missing answer, another type, another
    id, a wrong hash, a short read. No answer's claimed kind or id is
    consulted anywhere — a body of another kind or under another id cannot
    also hash to the id its hashed parent names, and each body is believed
    only when its own hash over ``tree <size>\\0<body>``
    is the id the walk asks it under (finding fix-create-own-file-r2-C2-1).
    The commit's own hash over ``commit <size>\\0<body>`` is the recorded
    base and its
    ``tree <id>`` line names the root tree the second answer hashes to; a
    directory component is stepped into only when the batch answered
    ``<base>:<D>`` under the very id its hashed parent names and
    its own body hashes to that id (finding fix-create-own-file-C2-1)."""
    hashes = _HASHES[len(base)]
    raw_len = 32 if len(base) == 64 else 20
    commit, root_tree, sub_trees = answers[0], answers[1], answers[2:]
    no_answer = {name: None for name in targets}

    if commit is None or _hashed(hashes, "commit", commit[2]) != base:
        return no_answer
    header = commit[2].split(b"\n\n", 1)[0]
    tree_id = None
    for line in header.split(b"\n"):
        if line.startswith(b"tree "):
            tree_id = _object_id(line[5:])
            break
    if tree_id is None:
        return no_answer
    if root_tree is None or _hashed(hashes, "tree", root_tree[2]) != tree_id:
        return no_answer
    root = _tree_entries(root_tree[2], raw_len)

    asked = dict(zip((base + ":" + prefix for prefix in prefixes), sub_trees))
    verdicts: dict[str, bool | None] = {}
    believed: dict[str, tuple[str, dict[bytes, tuple[str, str]] | None]] = {}
    for name in targets:
        entries = root
        verdict: bool | None = None
        parts = name.split("/")
        for depth, member in enumerate(parts):
            if entries is None:
                verdict = None  # the level above parsed badly: no answer
                break
            hit = entries.get(member.encode("utf-8", "surrogateescape"))
            if hit is None:
                # Absence is proved only when the file system itself says
                # that no entry of the level is the thing the call names
                # (the identity question, ORCH-657) and no entry equals the
                # component under the walls' own fold (paths._folded: NFC,
                # then casefold), on every file system. An entry that
                # matches under either but not byte for byte — a base file
                # whose listing on a folding file system spells it otherwise
                # than the tree does, or whose alias the file system resolves
                # to the same file — is no answer: the block (findings
                # fix-create-own-file-r2-C1-1, ORCH-657). With no identity
                # question the miss is no answer at all: fail closed.
                folded = paths._folded(member)
                near = any(
                    paths._folded(name.decode("utf-8", "surrogateescape")) == folded
                    for name in entries
                )
                if near or same is None:
                    verdict = None
                    break
                identified = False
                for entry in entries:
                    told = same(
                        parts[:depth], entry.decode("utf-8", "surrogateescape"), member
                    )
                    if told is not False:
                        # The entry is the same file, or the file system
                        # cannot say: the miss is no answer either way
                        # (fail closed, finding ORCH-657).
                        identified = True
                        break
                verdict = None if identified else False
                break
            mode, ident = hit
            if depth == len(parts) - 1:
                verdict = True if mode in _FILE_MODES else None
                break
            if mode != _TREE_MODE:
                verdict = None  # a gitlink or another type: no answer
                break
            prefix = "/".join(parts[:depth + 1])
            answer = asked.get(base + ":" + prefix)
            if answer is None:
                verdict = None  # the level's answer is missing
                break
            stepped = believed.get(prefix)
            if stepped is None:
                if _hashed(hashes, "tree", answer[2]) != ident:
                    verdict = None  # the body is not the object its id names
                    break
                stepped = (ident, _tree_entries(answer[2], raw_len))
                believed[prefix] = stepped
            entries = stepped[1]
        verdicts[name] = verdict
    return verdicts


def _stage_method(ctx, form: paths.Form) -> str:
    """The method of the stage the path's story kind gives this caller;
    ``""`` for the main session, an unknown agent or no story (decision D5)."""
    story = ctx.story_at(str(form.path.parent))
    if not story:
        return ""
    from ..state import story_unit

    return story_unit.stage_method(ctx.project.root, story, ctx.agent_type)


# --- the classes, the mount and the routes -----------------------------------


def _modes_fault(form: paths.Form):
    """The first ``(class, mode)`` of the form whose mode is not ``tools``,
    checked ``none`` before ``code`` (check 1)."""
    worst = None
    for cls in form.classes:
        mode = _write_mode(cls)
        if mode == "none":
            return cls, "none"
        if mode == "code" and worst is None:
            worst = cls, "code"
    return worst


def _write_mode(cls: str) -> str:
    """The write mode of one class name: ``tools`` by default and for the
    computed classes; a mode that is none of the three is
    :class:`PolicyInvalid`."""
    if cls in paths.COMPUTED_CLASSES:
        return "tools"
    spec = tables().classes.get(cls)
    mode = spec.get("write", "tools") if isinstance(spec, dict) else "tools"
    if mode not in ("tools", "code", "none"):
        raise PolicyInvalid(f"the class {cls} writes with an unknown mode {mode!r}")
    return mode


def _route(form: paths.Form) -> str:
    """The fix of a class wall: the ``route`` of the innermost class; with
    none, its ``writer`` up to the first full stop; with neither, the plain
    sentence; for a state path in no class, the state directory's own."""
    if not form.classes:
        return "The state directory holds only the factory's own files."
    innermost = form.classes[0]
    spec = tables().classes.get(innermost)
    if isinstance(spec, dict):
        route = spec.get("route")
        if isinstance(route, str) and route.strip():
            return route.strip()
        writer = spec.get("writer")
        if isinstance(writer, str) and writer.strip():
            return f"The {innermost} class is written by: {writer.split('. ')[0]}."
    return "Nothing in this caller's row grants it."


def _grants_a_product_class(grants) -> bool:
    product = tables().classes.get("_product", {}).get("precedence", [])
    return any(grant.cls in product for grant in grants)


def _first_product_grant(grants) -> str:
    product = tables().classes.get("_product", {}).get("precedence", [])
    for grant in grants:
        if grant.cls in product:
            return grant.cls
    return "source"


def _unclassified_glob(p: Path, project) -> str:
    """The path's first component below its worktree root, and ``/**``; a
    path of one component is its own glob (finding WR-walls-write-4)."""
    from ..hooks.gitfs import worktree_root

    base = worktree_root(p) or Path(_project_root(project))
    relative = p.relative_to(Path(base))
    if len(relative.parts) <= 1:
        return relative.as_posix()
    return f"{relative.parts[0]}/**"


#: The manifest basenames the product classes as ``manifests`` (finding
#: ORCH-587): the names state/detection.py's ``_paths`` spells — the tuple
#: is local to it, so the names are spelled here once — beside every basename
#: delivery/dependencies.py keeps a reader for, asked through its own table.
_MANIFEST_BASENAMES = frozenset((
    "package.json", "package-lock.json", "Cargo.toml", "Cargo.lock",
    "pyproject.toml", "uv.lock", "poetry.lock", "go.mod", "go.sum",
))

#: The doc names detection always puts in ``paths.docs`` (VSA-17), and the
#: directory the docs globs hang from.
_DOC_BASENAMES = frozenset(("README.md", "CLAUDE.md"))


def _known_class(p: Path, project) -> str | None:
    """The class the product knows the file by, from the homes that read such
    files (finding ORCH-587): ``manifests`` when the basename is one of
    state/detection.py's manifest names or one delivery/dependencies.py has
    a reader for; ``docs`` when the name is a readme's. The class is named
    only where the printed pattern answers it — the file's own name for a
    path of one component, the root docs directory's ``docs/**`` for a path
    whose first component is ``docs`` (finding co-final-product-18-C1-2): a
    deeper readme, docs folder or manifest is offered no whole top directory
    of a class it does not belong to, and answers ``None``, the caller's
    first product grant deciding, as the hint always said. The names are
    read below the worktree root, never above it; ``p`` stands under
    ``worktree_root(p)`` or the project root exactly as
    :func:`_unclassified_glob` is entered after it."""
    from ..delivery import dependencies
    from ..hooks.gitfs import worktree_root

    base = worktree_root(p) or Path(_project_root(project))
    relative = Path(p).relative_to(Path(base))
    parts = relative.parts
    if len(parts) == 1:
        name = relative.name
        if name in _MANIFEST_BASENAMES or dependencies._reader_of(name) is not None:
            return "manifests"
        if name in _DOC_BASENAMES:
            return "docs"
    elif parts and parts[0] == "docs":
        return "docs"
    return None


def _unclassified_fix(p: Path, project, grants) -> str:
    """The ``unclassified`` fix: the [paths] line that classes ``p``,
    merging the class's existing globs so the printed line can replace them
    (finding WR-walls-write-4); the class is the one the product knows the
    file by where it does (finding ORCH-587, and
    co-final-product-18-C1-2 for where), else the caller's first product
    grant as before; and the sentence names the person's command beside the
    file — ``vsdd config set paths.<class> ...``, typed at a terminal. The
    command sets the same list the printed line reads: ``vsdd config set``
    replaces the key's whole value, so where the key holds globs the
    command carries the merged list and the pattern alone would lose them
    (finding co-final-product-18-C1-1). Each item is a TOML basic string
    and the command's value is one shell word, so a name that holds a quote
    prints as TOML and splits to one word (finding
    co-final-product-18-C2-1)."""
    key = _known_class(p, project) or _first_product_grant(grants)
    pattern = _unclassified_glob(p, project)
    merged = _merged_paths_line(project, key, pattern)
    if merged is not None:
        # Every item is a TOML basic string (quote and backslash escaped)
        # and the command's value is one shell word (finding
        # co-final-product-18-C2-1): a file name that holds a quote or a
        # backslash still reads as TOML and still splits to one word.
        command = f"vsdd config set paths.{key} {shlex.quote(f'[{merged}]')}"
        return (
            f"Ask the person to make the [paths] line in .factory/factory.toml "
            f"read {key} = [{merged}]; scratch files go under {paths.tmp_root()}; "
            f"or the person runs {command}."
        )
    value = "[" + _toml_string(pattern) + "]"
    command = f"vsdd config set paths.{key} {shlex.quote(value)}"
    return (
        f"Ask the person to add {key} = [{_toml_string(pattern)}] to [paths] in "
        f".factory/factory.toml; scratch files go under {paths.tmp_root()}; "
        f"or the person runs {command}."
    )


def _toml_string(item: str) -> str:
    """The item as one TOML basic string (finding co-final-product-18-C2-1
    and its round-two rider co-final-product-18-r2-C1-4): the quote and the
    backslash escaped, every control character but tab escaped with it, and
    every other character itself — ``ensure_ascii=False``, for TOML refuses
    the surrogate-pair escapes a default ``json.dumps`` writes for a
    character outside the Basic Multilingual Plane, and the raw DEL
    (``\\u007f``) it leaves beside them."""
    return json.dumps(item, ensure_ascii=False).replace("\x7f", "\\u007f")


def _merged_paths_line(project, key: str, pattern: str) -> str | None:
    """The class's existing [paths] globs with ``pattern`` merged in, as the
    inside of a TOML list, each item a TOML basic string with its quote and
    backslash escaped (finding co-final-product-18-C2-1); ``None`` when the
    key holds no list of strings."""
    existing = project.config.get("paths", key) if project is not None else None
    if not isinstance(existing, list) or any(
        not isinstance(item, str) for item in existing
    ):
        return None
    return ", ".join(_toml_string(item) for item in [*existing, pattern])


def _outside_fix(p) -> str:
    """The ``outside_project`` fix: for a saved workflow script, where such
    a change belongs (D36-19); otherwise the plain sentence."""
    parts = Path(p).parts
    if (
        len(parts) >= 3
        and parts[-3] == "workflows"
        and parts[-2] == "scripts"
        and parts[-1].endswith(".js")
    ):
        return (
            "Keep a workflow of your own as a file in the project and start it from "
            "there; a factory workflow is changed by its maintainers and reaches a "
            "project by a release: tell the person what you wanted changed."
        )
    return (
        "A file outside the project is not yours to change: tell the person "
        f"what you wanted there. Scratch files go under {paths.tmp_root()}."
    )


def _device_path(p) -> bool:
    """Whether the spelling judged is a device path — ``/dev`` or under
    ``/dev/`` — which lands in the platform, not in a wall (probe round 8,
    F5). Called on the reader's target, normalised lexically, and on each
    form's own path: a ``/dev`` name can resolve outside ``/dev`` (Linux's
    ``/dev/log``), so the target's own spelling counts, and a project file
    can be a link to a device (``logs/debug.log`` -> ``/dev/null``), so the
    form's own path counts. It is never the reason a process-relative name
    passes — those are decided by ``_process_device_path`` before any form
    exists (finding widen-walls-write-r3-C1-2)."""
    text = str(p)
    return text == "/dev" or text.startswith("/dev/")


#: The device names the hook process cannot resolve: they name the calling
#: process's own descriptors, whose resolutions differ per process (finding
#: WR-walls-write-C2-1).
_PROCESS_DEVICE = re.compile(r"^/dev(?:/fd/[0-9]+|/std(?:in|out|err))$")


def _process_device_path(p) -> bool:
    """Whether ``p`` is one of the process-relative device names
    (``/dev/stdin``, ``/dev/stdout``, ``/dev/stderr``, ``/dev/fd/<n>``):
    they pass on their spelling before any form exists."""
    return bool(_PROCESS_DEVICE.match(str(p)))


def _platform_path(p, ctx) -> bool:
    """D11: ``p`` and its resolved form both lie under Claude Code's own
    memory directory — the memory folder of the session's transcript
    directory, or of a slug derived from the project root and the call's
    directory (D39 answer 6) — or under the plans directory."""
    config = ctx.env.get("CLAUDE_CONFIG_DIR") or ""
    if not config:
        home = ctx.env.get("HOME") or ""
        if not home:
            return False
        config = os.path.join(home, ".claude")
    slugs = _session_slugs(ctx)
    folders = _session_folders(ctx)
    if not slugs and not folders:
        return False
    resolved = Path(os.path.realpath(p))
    return _under_platform(p, config, slugs, folders) and _under_platform(
        resolved, config, slugs, folders
    )


def _session_slugs(ctx) -> tuple[str, ...]:
    """The slugs Claude Code derives for the project's memory directory
    (probe round 8): one per spelling of each candidate session directory —
    the governing project root and the call's directory, as the core spells
    them and resolved, because the slug follows the directory Claude Code
    itself runs in, whose spelling does not follow the call's
    (finding WR-walls-write-C1-3)."""
    candidates = []
    if ctx.project is not None:
        candidates.append(str(ctx.project.root))
    if ctx.cwd:
        candidates.append(str(ctx.cwd))
    slugs: list[str] = []
    for candidate in candidates:
        for spelling in (candidate, os.path.realpath(candidate)):
            slug = re.sub(r"[^A-Za-z0-9]", "-", spelling)
            if slug not in slugs:
                slugs.append(slug)
    return tuple(slugs)


def _session_folders(ctx) -> tuple[Path, ...]:
    """The session's own project folder, the directory of the payload's
    ``transcript_path`` — <config>/projects/<slug>/, the folder the platform
    itself derives (platform-proven-3, item 55) — in the spelling the
    payload gives and resolved. Where the derived slugs miss the spelling
    the platform used, this folder is what the platform itself named
    (finding WR-walls-write-C1-3)."""
    raw = ctx.raw.get("transcript_path") if isinstance(ctx.raw, dict) else None
    if not isinstance(raw, str) or not raw or not os.path.isabs(raw):
        return ()
    folder = Path(raw).parent
    return (folder, Path(os.path.realpath(folder)))


def _under_platform(p, config: str, slugs, folders=()) -> bool:
    parts = Path(p).parts
    bases = [Path(config), Path(os.path.realpath(config))]
    for base in bases:
        head = base.parts
        if len(parts) <= len(head) or parts[:len(head)] != head:
            continue
        rest = parts[len(head):]
        # <config>/projects/<this project's slug>/memory/... or
        # <config>/plans/...
        if len(rest) >= 3 and rest[0] == "projects" and rest[1] in slugs and rest[2] == "memory":
            return True
        if len(rest) >= 2 and rest[0] == "plans":
            return True
    # <folder>/memory/..., the folder of the payload's transcript_path
    for folder in folders:
        head = folder.parts + ("memory",)
        if len(parts) >= len(head) and parts[:len(head)] == head:
            return True
    return False


# --- services ----------------------------------------------------------------


def _mount_condition(project) -> str:
    from ..state import mount

    return mount.detect(_project_root(project))


def _config_error(project):
    if project is None:
        return None
    return project.config_error


def _project_root(project) -> str:
    return str(project.root)


def _block(code: str, **facts):
    from ..hooks.model import Block

    reason, fix = _BLOCK_TEXT[code](**facts)
    return Block(code, reason, fix)


#: The one table of the 3.2 reasons and fixes; each builder answers
#: ``(reason, fix)`` from its facts.
_BLOCK_TEXT = {
    "no_target": lambda tool: (
        f"this {tool} call names no file path.",
        "Name the file as an absolute path.",
    ),
    "stray_state_path": lambda p, stray: (
        f"{p} is not in this project's state directory.",
        f"Write {stray} instead.",
    ),
    "shell_state_write": lambda p: (
        f"this command writes {p} in the state directory.",
        "Use the Edit or Write tool, or the vsdd command.",
    ),
    "state_unmounted": lambda c: (
        f"the state directory is not mounted on the state branch ({c}).",
        "Ask the person to run /vsdd-factory:status --fix.",
    ),
    "class_read_only": lambda p, cls, fix: (
        f"{p} is in the {cls} class, which no tool call may write.",
        fix,
    ),
    "class_code_only": lambda p, cls, fix: (
        f"{p} is in the {cls} class, which only vsdd writes.",
        fix,
    ),
    "outside_project": lambda p, fix: (
        f"{p} is outside the project and the temporary directory.",
        fix,
    ),
    "config_invalid": lambda p, error: (
        f"{p} cannot be classified: {error}.",
        "Fix .factory/factory.toml.",
    ),
    "story_only": lambda p, row, root: (
        f"{p} is outside a story worktree; {row} writes project code only inside one.",
        f"Write under {root}/.worktrees/<story id>/.",
    ),
    "unclassified": lambda p, fix: (
        f"{p} matches no [paths] class.",
        fix,
    ),
    "unread_link": lambda p, row: (
        f"the target of the link this command makes cannot be read whole: "
        f"{p} is written behind it, and {row} writes under a wall.",
        "Make the link in a call of its own.",
    ),
    "unread_move": lambda p: (
        f"{p} is written by a relative path behind a move to a directory the "
        "command's text does not name.",
        "Write the file's absolute path, or move by a literal directory in "
        "the same command.",
    ),
    "create_only": lambda p, row, cls, base_held=False, fix=None: (
        (
            f"{p} is a file the story's base holds; {row} may only create "
            f"files in the {cls} class and write again the files this story made."
            if base_held
            else f"{p} exists; {row} may only create files in the {cls} class."
        ),
        fix or "Write a new file.",
    ),
    # `method_grant_unread` is gone: the stage method is read from the story
    # (state/story_unit.stage_method), and an unmet grant answers
    # `class_not_granted` (the finding WR-rules-order-13, D5).
    "class_not_granted": lambda p, cls, row, fix: (
        f"{p} is in the {cls} class, which {row} may not write."
        if cls
        else f"{p} is in the state directory, which {row} may not write.",
        fix,
    ),
    "git_directory": lambda p: (
        f"{p} is in a repository's own directory (a path with a part named "
        ".git), which no tool call writes.",
        "Tell the person what you wanted there. What git itself changes (a "
        "commit, a branch, a configuration key) is asked of git by its own "
        "command, which the git rules judge; a file of a git directory is "
        "written by git, by the vsdd tool or by a person.",
    ),
}

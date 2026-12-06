"""The write-scopes rule (rules/write-scopes.md; package H3, the write half).

Every path a file tool or a readable ``Bash`` write would change is held to
the seven checks of rules/write-scopes.md against the caller's wall row. One
module, ``check`` and nothing else; the state modules import inside
``check`` (decision D1), so the runner's import stays cheap.

By decision ORCH-8's shape (5.4 of the plan) a shell write is judged only
where its target is read by :mod:`vsdd.hooks.writes`: in the state
directory, in a class no tool may write, or in a product class the caller's
row does not grant. A shell write to a path no class matches is not
blocked, and nothing else measures it — read a story's diff for files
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

import os
import re
from pathlib import Path

from ..hooks import paths
from ..hooks.policy import PolicyInvalid, tables

__all__ = ["check", "SELFTEST_CASES"]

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
        raw = _raw_file_field(ctx)
        forms = paths.forms_of(
            target, ctx.project, where=ctx.cwd, plugin_root=_plugin_root(ctx), raw=raw
        )
        for form in forms:
            block = _one_form(ctx, form, grants, bash=False, target=None)
            if block is not None:
                return block
        return None
    if ctx.tool != "Bash":
        return None
    main = ctx.row.name == "main"
    for segment_paths in _shell_targets(ctx):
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
    return None


def _raw_file_field(ctx):
    """The file path as the call typed it, when the tool names one: the
    physical form of a path spelled with ``..`` is measured beside the
    lexical forms (findings WR-walls-write-8)."""
    field = {"NotebookEdit": "notebook_path"}.get(ctx.tool, "file_path")
    value = ctx.tool_input.get(field)
    return value if isinstance(value, str) and value else None


def _plugin_root(ctx) -> str:
    return ctx.env.get("CLAUDE_PLUGIN_ROOT", "") or ""


def _shell_targets(ctx):
    """Every read target of every segment, one group per segment: the write
    targets and the readable command string of a ``sh -c``."""
    command = ctx.command
    if command is None:
        return
    from ..hooks.writes import shell_command_targets, write_targets

    for segment in command.segments:
        yield write_targets(segment) + shell_command_targets(segment)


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
    # tool's remedy text; the pass stands for every other row, and no
    # ordinary command of any other caller changes its verdict.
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


def _grants_verdict(ctx, form: paths.Form, grants):
    """Checks 2 and 3 over one form's classes: any matched class grants
    (P3SEAM-23), ``:create`` holds only for a new file, and an ``@<method>``
    grant holds only when the stage the caller's story kind gives the agent
    is that method (decision D5, finding WB-walls-write-2); when no covering
    grant holds, the class is not granted."""
    p = form.path
    covering = [grant for grant in grants if grant.cls in form.classes]
    if covering:
        if os.path.exists(p) and all(grant.create for grant in covering):
            return _block(
                "create_only",
                p=str(p),
                row=ctx.row.name,
                cls=covering[0].cls,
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


def _unclassified_fix(p: Path, project, grants) -> str:
    """The ``unclassified`` fix: the [paths] line that classes ``p``,
    merging the class's existing globs so the printed line can replace them
    (finding WR-walls-write-4)."""
    key = _first_product_grant(grants)
    pattern = _unclassified_glob(p, project)
    merged = _merged_paths_line(project, key, pattern)
    if merged is not None:
        return (
            f"Ask the person to make the [paths] line in .factory/factory.toml "
            f"read {key} = [{merged}]; scratch files go under {paths.tmp_root()}."
        )
    return (
        f"Ask the person to add {key} = [\"{pattern}\"] to [paths] in "
        f".factory/factory.toml; scratch files go under {paths.tmp_root()}."
    )


def _merged_paths_line(project, key: str, pattern: str) -> str | None:
    """The class's existing [paths] globs with ``pattern`` merged in, as the
    inside of a TOML list; ``None`` when the key holds no list of strings."""
    existing = project.config.get("paths", key) if project is not None else None
    if not isinstance(existing, list) or any(
        not isinstance(item, str) for item in existing
    ):
        return None
    return ", ".join(f'"{item}"' for item in [*existing, pattern])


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
    "create_only": lambda p, row, cls: (
        f"{p} exists; {row} may only create files in the {cls} class.",
        "Write a new file.",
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
}

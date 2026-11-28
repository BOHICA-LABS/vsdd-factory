"""The read-walls rule ([[rule:read-walls]]; plan
``rewrite/plans/widen/wave-1/walls-read.md``).

Blocks a read of a path class the caller's row denies: the ``Read`` path, a
``Grep``/``Glob`` search root and its ancestors (D5, D6), the paths a
``Bash`` command reads (5.4 S1, through :mod:`vsdd.hooks.reads`), the classes
a ``vsdd`` read command reveals (D7, through ``gate_guard``'s reader), the
agents ``Agent``/``Task`` may dispatch (D8) and the ``file:`` addresses of
the browser tools (D9). On ``SubagentStop`` it holds a final message that
quotes scenario text (D10, through :mod:`vsdd.scenario_text`).

Fail closed, locked. The wall's one home is ``ctx.row`` (D2): the relaxation
of the main session's wall is the row's, never a configuration key here. The
rule writes nothing (5.2): a ``Block`` or ``None``, one per call, first in
the order of the codes below.
"""

from __future__ import annotations

import os
from pathlib import Path

from ..hooks import paths, policy, reads
from ..hooks.model import Block
from ..hooks.policy import PolicyInvalid, tables

__all__ = ["check", "SELFTEST_CASES"]

#: The block codes, in the order blocks are returned (3.1).
CODES: tuple[str, ...] = (
    "spike_walls_unbuilt",
    "config_invalid",
    "stray_state_path",
    "class_denied",
    "ancestor_search",
    "reveal_denied",
    "dispatch_denied",
    "address_unreadable",
    "quotes_scenario",
    "final_message_unreadable",
)

_F_RUNS = "No caller reads step records; findings are shown by vsdd review show <unit>."
_F_LOCKED = "This wall is locked. Work from what your prompt gives you, or return blocked and say what you need."

#: The selftest case (row R2 of the wave's ORDER): the implementer's ``Read``
#: of a holdout scenario, blocked ``class_denied``.
SELFTEST_CASES: tuple[dict, ...] = (
    {
        "code": "class_denied",
        "payload": {
            "hook_event_name": "PreToolUse",
            "tool_name": "Read",
            "session_id": "selftest",
            "cwd": "{root}",
            "agent_type": "vsdd-factory:implementer",
            "agent_id": "selftest",
            "permission_mode": "default",
            "tool_input": {"file_path": "{root}/.factory/holdout/x.md"},
        },
        "files": {".factory/holdout/x.md": "holdout scenario text\n"},
    },
)


def _block(code: str, reason: str, fix: str) -> Block:
    return Block(code, reason, fix)


def check(ctx, cfg) -> Block | None:
    """The rule's one entry point: the first block of the call, or ``None``."""
    if ctx.event == "SubagentStop":
        try:
            return _stop(ctx)
        except Exception:
            return _block(
                "final_message_unreadable",
                "the final message could not be checked against the holdout "
                "scenarios.",
                "Reply again in plain text.",
            )
    return _pretool(ctx)


# --- the PreToolUse judgments -------------------------------------------------


def _pretool(ctx) -> Block | None:
    row = _validated_row(ctx)
    if ctx.tool == "Read":
        return _read_tool(ctx, row)
    if ctx.tool in ("Grep", "Glob"):
        return _search_tool(ctx, row, ctx.tool)
    if ctx.tool == "Bash":
        return _bash(ctx, row)
    if ctx.tool in ("Agent", "Task"):
        return _dispatch(ctx, row)
    if _is_browser(ctx.tool):
        return _browser(ctx, row)
    return None


def _validated_row(ctx):
    """The wall row, with the shape 5.1 holds: ``read_deny`` a list of
    strings, ``read_allow`` and ``dispatch`` when present, and an
    ``agent_type`` that is no wall-table key. A fault raises
    :class:`PolicyInvalid` — ``policy_invalid`` for the rule."""
    row = ctx.row
    if row.name in ("reveals", "callers"):
        raise PolicyInvalid(
            f"the agent_type {row.name} is a wall-table key, not a caller row"
        )
    if "read_deny" not in row.data:
        raise PolicyInvalid(f"the wall row {row.name} has no read_deny key")
    for key in ("read_deny", "read_allow", "dispatch"):
        value = row.get(key, [])
        if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
            raise PolicyInvalid(
                f"the wall row {row.name} has a {key} key that is no list of strings"
            )
    return row


def _deny_list(row):
    return row.get("read_deny", []) or []

def _allow_list(row):
    return row.get("read_allow", []) or []


def _path_block(ctx, row, path):
    """The judgments of one path in order: the invalid configuration (D12),
    check 5 and the class denial (D3, D4). ``None`` when the path passes."""
    project = ctx.project
    root = Path(os.path.realpath(project.root)) if project is not None else None
    if project is not None:
        error = getattr(project, "config_error", None)
        if error is not None and reads.denies_product(row, tables().classes):
            if not _under_state(path, root):
                return _block(
                    "config_invalid",
                    f"the project configuration is invalid ({error}); with no "
                    f"product classes the {row.name} caller may not read outside "
                    "the state directory.",
                    "Fix .factory/factory.toml.",
                )
    stray = paths.stray_state_path(path, project)
    if stray is not None:
        return _block(
            "stray_state_path",
            f"{path} is a .factory path inside a linked worktree; the state "
            f"directory is at {stray}.",
            f"Read {stray}.",
        )
    names = ctx.classes_of(_judged(path))
    hits = reads.denied(names, _deny_list(row), _allow_list(row), tables().classes)
    if hits:
        return _class_block(row, hits[0], path)
    return None


def _judged(path):
    """D3: an existing directory is judged as a file ``_`` directly in it,
    so the directory a class begins at is in the class."""
    try:
        if os.path.isdir(path):
            return Path(os.path.abspath(str(path))) / "_"
    except OSError:
        pass
    return path


def _class_block(row, cls: str, shown) -> Block:
    fix = _F_LOCKED
    deny = _deny_list(row)
    if cls == "runs" and "reviews" not in deny:
        fix = _F_RUNS
    return _block(
        "class_denied",
        f"{shown} is in the {cls} class, which the {row.name} caller may not read.",
        fix,
    )


def _under_state(path, root) -> bool:
    if root is None:
        return False
    try:
        Path(os.path.realpath(str(path))).relative_to(
            Path(os.path.realpath(str(root / ".factory")))
        )
    except ValueError:
        return False
    return True


# --- Read ----------------------------------------------------------------------


def _read_tool(ctx, row) -> Block | None:
    target = ctx.target_literal
    if target is None:
        return None
    if row.spike:
        return _spike_block(ctx, row, [str(target)])
    return _path_block(ctx, row, target)


# --- Grep and Glob (D5, D6, item 75) ---------------------------------------------


def _search_tool(ctx, row, tool) -> Block | None:
    evaluate, rest = reads.search_root(tool, ctx.tool_input, ctx.cwd)
    if row.spike:
        return _spike_block(ctx, row, [evaluate])
    return _search_judged(ctx, row, Path(evaluate), rest, tool)


def _search_judged(ctx, row, evaluate: Path, rest: str, tool: str) -> Block | None:
    block = _path_block(ctx, row, evaluate)
    if block is not None:
        return block
    classes = tables().classes
    root = _project_root(ctx)
    if root is None:
        return None
    if reads.denies_product(row, classes):
        # D5's first branch: a row that denies a product class is blocked
        # from a search above the project, or on one line of ancestry with a
        # configured glob of such a class.
        if not _same_or_below(evaluate, root):
            return _ancestor_block(evaluate, "the search starts above the project")
        if _product_ancestry(ctx, row, evaluate, root):
            return _ancestor_block(
                evaluate, "the search reaches a product class the row denies"
            )
    denied_globs = [
        name for name in _deny_list(row) if reads.has_globs(name, classes)
    ]
    if denied_globs and _climbs_out_of_wildcard(rest):
        # The rest carries the one climb search_root cannot resolve — a `..`
        # out of a wildcard component, `**` included (finding
        # WR-walls-read-C1-3): where the pattern leads cannot be read, so
        # the call is refused before the rest is measured.
        return _ancestor_block(
            evaluate,
            "the pattern climbs with .. out of a wildcard component, so "
            "where it leads cannot be read",
            fix="Name the directory the pattern climbs to as the path.",
        )
    if not _above_any(evaluate, root, denied_globs, classes):
        return None
    # E above a denied class with shipped globs: the four allowances (D5).
    if _under_state(evaluate, root):
        return _ancestor_block(evaluate, "the search root is the state directory")
    if ".factory" in (rest or "").lower():
        return _ancestor_block(evaluate, "the pattern names the state directory")
    if (
        tool == "Glob"
        and reads.denies_state(row, classes)
        and _pattern_reaches(rest, evaluate, root, row, classes)
    ):
        # Item 75: a Glob from above the state folder lists its files even
        # where the exclusion hides them from Grep — judged only when the
        # unjoined rest of the pattern can reach a denied class below E
        # (finding WR-walls-read-1).
        return _ancestor_block(evaluate, "a glob from above the state directory lists its files")
    if not _exclude_ok(root):
        return _ancestor_block(
            evaluate,
            "the project's .git/info/exclude does not hide the state directory",
            fix="Add the line .factory/ to .git/info/exclude, or narrow the path.",
        )
    return None


def _climbs_out_of_wildcard(rest: str) -> bool:
    """Whether the unjoined rest holds a ``..``: search_root leaves a climb
    in the rest only when it cannot resolve it — a climb out of a wildcard
    component, ``**`` included (finding WR-walls-read-C1-3)."""
    return ".." in (rest or "").split("/")


def _pattern_reaches(rest: str, evaluate: Path, root: Path, row, classes) -> bool:
    """Whether the unjoined rest of the pattern can descend into a denied
    class below the search root E (finding WR-walls-read-1): a ``**`` or a
    brace expansion reaches anywhere, and a plain rest reaches as deep as
    the shortest denied-class prefix below E. The parts are read once, from
    :func:`_resolved_parts` (finding WR-walls-read-C2-2)."""
    text = rest or ""
    if "**" in text or "{" in text:
        return True
    depth = len([part for part in text.split("/") if part])
    if not depth:
        return False
    for name in _deny_list(row):
        for prefix in reads.prefixes(name, classes):
            candidate = root.joinpath(*prefix.split("/"))
            # the depth is measured on the resolved paths: a search root
            # spelled through a symlink is one realpath away from the
            # candidate, and an unresolved relative_to must not read as
            # "reaches" (finding WR-walls-read-1)
            below = _resolved_parts(candidate, evaluate)
            if below is None:
                continue
            if depth >= len(below):
                return True
    return False


def _project_root(ctx):
    """The resolved project root, or ``None`` without a project."""
    project = ctx.project
    return Path(os.path.realpath(project.root)) if project is not None else None


def _ancestor_block(evaluate, why: str, fix: str | None = None) -> Block:
    if fix is None:
        # the remedy names the search root E, the directory to narrow below
        # (finding WR-walls-read-10)
        fix = f"Narrow the path to a directory below {evaluate}."
    return _block(
        "ancestor_search",
        f"{evaluate} is above a denied class: {why}.",
        fix,
    )


def _exclude_ok(root: Path) -> bool:
    """D6: ``<project root>/.git/info/exclude`` hides ``.factory`` — one of
    the four lines. A file that cannot be read fails the measurement."""
    try:
        text = (root / ".git" / "info" / "exclude").read_text(encoding="utf-8")
    except OSError:
        return False
    lines = [line.strip() for line in text.splitlines()]
    return any(line in (".factory/", ".factory", "/.factory/", "/.factory") for line in lines)


def _above_any(evaluate: Path, root: Path, names, classes) -> bool:
    """Whether ``evaluate`` is the state directory, or an ancestor of, or
    inside, any of the named classes."""
    for name in names:
        for prefix in reads.prefixes(name, classes):
            candidate = root / prefix
            if _same_or_below(candidate, evaluate) or _same_or_below(evaluate, candidate):
                return True
    return False


def _resolved_parts(inner: Path, outer: Path) -> tuple[str, ...] | None:
    """The parts of ``inner`` resolved, relative to ``outer`` resolved, or
    ``None`` when it lies outside — the one reading for both callers
    (finding WR-walls-read-C2-2)."""
    try:
        return Path(os.path.realpath(str(inner))).relative_to(
            Path(os.path.realpath(str(outer)))
        ).parts
    except ValueError:
        return None


def _same_or_below(inner: Path, outer: Path) -> bool:
    return _resolved_parts(inner, outer) is not None


# --- Bash (5.4 S1) -----------------------------------------------------------------


def _bash(ctx, row) -> Block | None:
    command = ctx.command
    if command is None:
        return None
    classes = tables().classes
    mentions = _mention_pairings(row, classes)
    for segment in command.segments:
        if not row.spike and reads.denies_product(row, tables().classes):
            # D13: a recursive search is judged only for a row that denies a
            # product class; every other row's recursive search passes (the
            # spec's limit, the shell's own).
            for root_text in reads.recursive_roots(segment, _home(ctx)):
                verdict = _recursive_root(ctx, row, root_text)
                if verdict is not None:
                    return verdict
        # B2: an occurrence of a denied class's own path in the raw text is
        # judged before the tokens, whose reading of an argument that is a
        # code string, not a path, is noise beside it
        block = _mentions(ctx, row, segment, mentions)
        if block is not None:
            return block
        for target in reads.read_targets(segment, _home(ctx)):
            if row.spike:
                block = _spike_block(ctx, row, [target])
            else:
                block = _path_block(ctx, row, target)
            if block is not None:
                return block
        block = _vsdd(ctx, row, segment)
        if block is not None:
            return block
    return None


def _home(ctx) -> str:
    return ctx.env.get("HOME", "") or ""


def _recursive_root(ctx, row, root_text: str) -> Block | None:
    """One recursive root judged as D5 judges E (D13) — the same judgment of
    E as a search root gets, product half and state half alike (finding
    WR-walls-read-2). The rest is empty: a recursive root names the walked
    directory itself."""
    if not root_text:
        return None
    evaluate = Path(os.path.abspath(root_text))
    return _search_judged(ctx, row, evaluate, "", "Bash")


def _product_ancestry(ctx, row, evaluate: Path, root: Path) -> bool:
    """Whether ``evaluate`` is on one line of ancestry with
    ``<worktree root>/<prefix>`` of a configured glob of a denied product
    class (D5)."""
    classes = tables().classes
    project = ctx.project
    if project is None:
        return False
    from ..project import containing_worktree

    worktree = containing_worktree(evaluate, root=root)
    base = Path(os.path.realpath(worktree.path)) if worktree is not None else root
    config = getattr(project, "config", None)
    for name in _deny_list(row):
        if not reads.is_product(name, classes):
            continue
        spec = classes.get(name) or {}
        field = spec.get("from_config")
        if not isinstance(field, str) or "." not in field:
            continue
        section, key = field.split(".", 1)
        try:
            globs = config.get(section, key)
        except KeyError:
            # only the absence of the configured globs is the measured miss;
            # any other fault leaves as rule_error (finding WR-walls-read-11)
            globs = None
        if not isinstance(globs, list):
            continue
        for glob in globs:
            stem = reads.glob_stem(str(glob))
            if not stem:
                continue
            candidate = base.joinpath(*stem.split("/"))
            if _same_or_below(candidate, evaluate) or _same_or_below(evaluate, candidate):
                return True
    return False


def _mention_pairings(row, classes) -> list[tuple[str, str, tuple[str, ...]]]:
    """The (class, prefix, allowed-nested-prefixes) triplets of B2."""
    pairings = []
    allow = _allow_list(row)
    for name in _deny_list(row):
        class_prefixes = reads.prefixes(name, classes)
        if not class_prefixes:
            continue
        nested = tuple(
            nested_prefix.lower()
            for allowed in allow
            if reads.contains(name, allowed, classes)
            for nested_prefix in reads.prefixes(allowed, classes)
        )
        for prefix in class_prefixes:
            pairings.append((name, prefix.lower(), nested))
    return pairings


def _mentions(ctx, row, segment, pairings) -> Block | None:
    """B2: an occurrence of a denied class's own path in the raw command
    text, without case, bounded by characters outside ``[A-Za-z0-9_.-]``, and
    not going on as a prefix of an allowed nested class. The input-redirect
    targets — the here-string body among them — are scanned beside the raw
    text, which the parse keeps apart from them (finding WR-walls-read-11)."""
    if not pairings:
        return None
    raw = segment.text or ""
    hit = _mention_hit(raw, pairings)
    if hit is not None:
        return _class_block(row, hit, raw.strip())
    for redirect in segment.redirects:
        if "<" not in redirect.op:
            continue
        hit = _mention_hit(redirect.target or "", pairings)
        if hit is not None:
            return _class_block(row, hit, redirect.target)
    return None


def _mention_hit(text: str, pairings):
    """The class of the first B2 mention in ``text``, or ``None``."""
    lowered = text.lower()
    for name, prefix, nested in pairings:
        start = 0
        while True:
            index = lowered.find(prefix, start)
            if index < 0:
                break
            start = index + 1
            before = text[index - 1] if index > 0 else ""
            after_index = index + len(prefix)
            after = text[after_index] if after_index < len(text) else ""
            if before and before in _BOUNDARY_STOPS:
                continue
            if after and after in _BOUNDARY_STOPS:
                continue
            if any(lowered[index:].startswith(n) for n in nested):
                continue
            return name
    return None


#: One home for the word characters (finding WR-walls-read-14): the set
#: reads' ``file:`` scheme match keeps, shared here for B2's boundary test.
_BOUNDARY_STOPS = reads.WORD_CHARACTERS


# --- vsdd read commands (D7) ----------------------------------------------------


def _revealed(entry) -> list[str]:
    """A copy of one ``[reveals]`` entry, which must be a list of strings
    (finding widen-walls-read-r3-C1-1): anything else — a bare string, whose
    characters would each read as a class and reveal nothing — is a policy
    fault, raised before the entry is converted."""
    if not isinstance(entry, list) or any(
        not isinstance(item, str) for item in entry
    ):
        raise PolicyInvalid("the [reveals] table holds an entry that is no list of strings")
    return list(entry)


def _vsdd(ctx, row, segment) -> Block | None:
    from . import gate_guard

    call = gate_guard.tool_call(segment)
    if call is None:
        return None
    if not call.words:
        return None
    reveals = policy.tables().walls.get("reveals")
    reveals = reveals if isinstance(reveals, dict) else {}
    if call.words[0] == "list":
        # the kind's entry when the kind was read (the flag adds nothing on
        # list, D7); a kind with no entry reveals every class the row denies,
        # so a misspelt or new kind is refused for a walled caller
        names: list[str] = []
        cut_names: list[str] = []
        if len(call.words) > 1:
            named = reveals.get(f"list {call.words[1]}")
            names = _revealed(named) if named is not None else list(_deny_list(row))
        else:
            # the kind was not read: the words spoken alone name nothing, and
            # every class the row denies is judged fail closed (finding
            # WR-walls-read-C1-2)
            cut_names = list(_deny_list(row))
    else:
        key = gate_guard.longest_entry(call, list(reveals.keys()))
        names = _revealed(reveals[key]) if key else []
        # an unread argument may carry --include-walled: that entry's
        # classes are judged beside the longest one, fail closed
        # (finding WR-walls-read-3)
        cut_names = _flagged_names(call, reveals) if call.cut else []
    # the words that were read alone are judged first: when they already
    # deny, the written-out call would be refused too, and the answer is the
    # lock (finding WR-walls-read-C1-2)
    hits = reads.denied(names, _deny_list(row), _allow_list(row), tables().classes)
    if hits:
        named = " ".join(call.words)
        return _block(
            "reveal_denied",
            f"vsdd {named} reveals the {hits[0]} class, which the "
            f"{row.name} caller may not read.",
            _F_LOCKED,
        )
    cut_hits = reads.denied(
        names + cut_names, _deny_list(row), _allow_list(row), tables().classes
    )
    if cut_hits:
        # only the fail-closed addition denies: the way out is to spell the
        # call, and the refusal says which argument was unread
        named = " ".join(call.words)
        if call.words[0] == "list":
            why = (
                f"the kind of vsdd {named} cannot be read, so every class "
                f"the {row.name} caller may not read is judged."
                if call.cut
                # nothing was left unread: the call names no kind, and the
                # refusal says that instead of an unread kind (finding
                # widen-walls-read-r3-C1-2)
                else f"vsdd {named} names no kind, so every class "
                f"the {row.name} caller may not read is judged."
            )
            return _block(
                "reveal_denied",
                why,
                "Write the kind out: vsdd list <kind> is judged on the kind it names.",
            )
        return _block(
            "reveal_denied",
            f"an argument of vsdd {named} cannot be read and may carry "
            "--include-walled.",
            "Write the arguments out: vsdd <words> <id> is judged on what it names.",
        )
    return None


def _flagged_names(call, reveals) -> list[str]:
    """The classes of every ``--include-walled`` entry whose subcommand words
    the call spoke (finding WR-walls-read-3). Each entry extended with is
    tested for its shape first (finding widen-walls-read-r3-C1-1)."""
    spoken = " ".join(call.words)
    out: list[str] = []
    for entry, entry_names in reveals.items():
        head, sep, flag = entry.partition("--include-walled")
        if not sep or flag.strip():
            continue
        base = head.strip()
        if not base:
            continue
        if spoken == base or spoken.startswith(base + " "):
            out.extend(_revealed(entry_names))
    return out


# --- dispatch (D8) ------------------------------------------------------------------


def _dispatch(ctx, row) -> Block | None:
    wanted = ctx.tool_input.get("subagent_type")
    members = row.get("dispatch", [])
    if "*" in members:
        return None
    if isinstance(wanted, str) and wanted and wanted in members:
        return None
    started = wanted if isinstance(wanted, str) and wanted else "the default agent"
    grant = ", ".join(members) if members else "no agent"
    return _block(
        "dispatch_denied",
        f"{started} is not a row the {row.name} caller may start.",
        f"{row.name} may start only: {grant}.",
    )


# --- browser tools (D9) ----------------------------------------------------------------


def _browser_atom() -> str:
    """The playwright atom of the matcher, derived from
    :data:`registry.TOOL_ATOMS` (one home: the atom is the registry's)."""
    from ..hooks import registry

    return next((atom for atom in registry.TOOL_ATOMS if "playwright" in atom), "")


def _is_browser(tool: str) -> bool:
    atom = _browser_atom()
    if not atom:
        return False
    from ..hooks import registry

    return registry.matches(atom, tool)


def _browser(ctx, row) -> Block | None:
    upload = ctx.tool.endswith("file_upload")
    candidates: list[str] = []
    for text in _strings_of(ctx.tool_input):
        try:
            address = reads.file_address(text)
        except reads.AddressUnreadable:
            return _block(
                "address_unreadable",
                f"{text!r} is a file: address the wall cannot read.",
                "Open an http address, or use the Read tool.",
            )
        if address is not None:
            candidates.append(address)
        elif upload:
            # an upload path is judged joined with the working directory, so
            # a relative one answers for the file it names (finding
            # WR-walls-read-11)
            candidates.append(os.path.join(ctx.cwd or "", text))
    if row.spike:
        return _spike_block(ctx, row, candidates)
    for path in candidates:
        block = _path_block(ctx, row, path)
        if block is not None:
            return block
    return None


def _strings_of(value) -> list[str]:
    found: list[str] = []
    if isinstance(value, str):
        found.append(value)
    elif isinstance(value, dict):
        for key, item in value.items():
            found.extend(_strings_of(key))
            found.extend(_strings_of(item))
    elif isinstance(value, (list, tuple)):
        for item in value:
            found.extend(_strings_of(item))
    return found


# --- the spike row (D11) ------------------------------------------------------------


def _spike_block(ctx, row, candidates) -> Block | None:
    """Until spike-bounds builds (1.3): a spike row reads only ``tmp`` and
    the plugin."""
    from .gate_guard import PLUGIN_ROOT

    plugin_root = os.path.realpath(
        str(ctx.env.get("CLAUDE_PLUGIN_ROOT") or PLUGIN_ROOT)
    )
    for path in candidates:
        if not path:
            continue
        absolute = os.path.realpath(os.path.abspath(str(path)))
        if _under_region(absolute, paths.tmp_root()):
            continue
        if _under_region(absolute, Path("/tmp")):
            continue
        if _under_region(absolute, Path(plugin_root)):
            continue
        return _block(
            "spike_walls_unbuilt",
            f"{path} is outside the temporary directory and the plugin; the "
            "spike runner's walls are not built yet.",
            "Return blocked: spike containment is not built yet.",
        )
    return None


def _under_region(path: str, base: Path) -> bool:
    try:
        Path(path).relative_to(base)
    except ValueError:
        return False
    return True


# --- the stop check (D10) ------------------------------------------------------------


def _stop(ctx) -> Block | None:
    row = ctx.row
    if "holdout" in _deny_list(row):
        return None
    if not ctx.main_session_wall:
        return None
    transcript_path = ctx.raw.get("agent_transcript_path", "")
    if isinstance(transcript_path, str) and "/subagents/workflows/" in transcript_path:
        return None
    message = ctx.raw.get("last_assistant_message")
    if not isinstance(message, str) or not message:
        message = _transcript_text(transcript_path)
    project = ctx.project
    if project is None:
        return None
    state_root = Path(os.path.realpath(project.root)) / ".factory" / "holdout"
    named = _scenario_text().quoted(message, state_root)
    if named is None:
        return None
    return _block(
        "quotes_scenario",
        f"the reply repeats words of {named}; the {row.name} caller may not "
        "carry scenario text to the main session.",
        "Say what you did without quoting scenario text.",
    )


def _scenario_text():
    from .. import scenario_text

    return scenario_text


def _transcript_text(transcript_path) -> str:
    """The text of the transcript's last answer: the ``text`` blocks of
    ``message.content`` in the ``assistant`` lines after the last ``user``
    line. A missing file or no assistant text is the caller's refusal."""
    import json

    if not isinstance(transcript_path, str) or not transcript_path:
        raise ValueError("no last_assistant_message and no agent_transcript_path")
    spoken: list[str] = []
    with open(transcript_path, "r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if not isinstance(event, dict):
                continue
            envelope = event.get("message") if isinstance(event.get("message"), dict) else {}
            role = event.get("type") or envelope.get("role") or event.get("role")
            content = envelope.get("content")
            if role == "user":
                spoken.clear()
                continue
            if role == "assistant":
                if isinstance(content, list):
                    for part in content:
                        if isinstance(part, dict) and part.get("type") == "text":
                            text = part.get("text")
                            if isinstance(text, str):
                                spoken.append(text)
                elif isinstance(content, str):
                    spoken.append(content)
    text = " ".join(part for part in spoken if part)
    if not text:
        raise ValueError("the transcript holds no assistant text")
    return text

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

import dataclasses
import fcntl
import functools
import fnmatch
import glob as _glob
import itertools
import os
import re
import unicodedata
from pathlib import Path

from ..hooks import paths, policy, reads, shell
from ..hooks.model import Block
from ..hooks.policy import PolicyInvalid, tables

__all__ = ["check", "SELFTEST_CASES"]

#: The block codes, in the order blocks are returned (3.1).
CODES: tuple[str, ...] = (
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
_F_CACHE = (
    "The tool's index cache is no caller's to read; an artifact's frontmatter is shown by "
    "vsdd list <kind>, which the walls judge; without a shell, work from what your prompt "
    "gives you, or return blocked and say what you need."
)

#: The most brace expansions one rest is expanded into (finding
#: WR-walls-read-C1-3): past it, or with an unbalanced brace, where the
#: pattern leads cannot be read, and the pattern counts as climbing and
#: reaching.
_BRACE_CAP = 256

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


def _deny_list(ctx, row):
    """The classes the caller may not read: the row's list and, for the spike
    row alone, the ``read_deny`` of the ledger entry its admission store
    records (plan spike-bounds 2; the asker's walls, never the runner's
    word). Every other row's answer is as built."""
    names = list(row.get("read_deny", []) or [])
    if row.spike:
        from ..hooks import admissions

        names.extend(admissions.read_deny(ctx))
    return names


#: The public name the other rules read the joined list by (the finding
#: WR-rules-bash-19: no underscore name crosses a module's edge).
deny_list = _deny_list


class _JoinedDeny:
    """The row as :func:`reads.denies_product` and :func:`reads.denies_state`
    read it, the joined list of :func:`_deny_list` in place of the row's own
    (finding WR-spike-bounds-10): the entry's walls of a spike row carry
    product and state classes too, and the branches keyed on a denied class
    — the invalid configuration, the ancestor search, the state ``Glob``, the
    recursive shell search — must see them. Every other key and attribute
    reads through, and a row with no entry is the row itself."""

    def __init__(self, row, names):
        self._row = row
        self._names = names

    def get(self, key, default=None):
        if key == "read_deny":
            return self._names
        return self._row.get(key, default)

    def __getattr__(self, name):
        return getattr(self._row, name)


def _joined_row(ctx, row):
    if not row.spike:
        return row
    return _JoinedDeny(row, _deny_list(ctx, row))


def _row_deny_list(row):
    """The row's own list, the stop check's reading: the relief of a row that
    denies ``holdout`` is the row's, never the entry's."""
    return row.get("read_deny", []) or []

def _allow_list(row):
    return row.get("read_allow", []) or []


def _path_block(ctx, row, path, shown=None):
    """The judgments of one path in order: the invalid configuration (D12),
    check 5 and the class denial (D3, D4). ``None`` when the path passes.
    ``shown`` is the text the Why names for the path when it refuses — the
    word as the command typed it, for a target the reader made
    (ORCH-1645); the path itself when it is none."""
    project = ctx.project
    root = Path(os.path.realpath(project.root)) if project is not None else None
    if project is not None:
        error = getattr(project, "config_error", None)
        if error is not None and reads.denies_product(_joined_row(ctx, row), tables().classes):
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
        if shown and shown != path:
            # a target the reader made (ORCH-1645): the Why names the word as
            # the command typed it, and the remedy names the state directory
            # itself, never the mapped file's own path
            state_dir = str(root / ".factory")
            return _block(
                "stray_state_path",
                f"{shown} is a .factory path inside a linked worktree; the state "
                f"directory is at {state_dir}.",
                f"Read {state_dir}.",
            )
        return _block(
            "stray_state_path",
            f"{path} is a .factory path inside a linked worktree; the state "
            f"directory is at {stray}.",
            f"Read {stray}.",
        )
    names = ctx.classes_of(_judged(path))
    hits = reads.denied(names, _deny_list(ctx, row), _allow_list(row), tables().classes)
    if hits:
        return _class_block(ctx, row, hits[0], shown or path, judged=path)
    return None


def _made_shown(origins: dict, target: str) -> str:
    """The text the Why names for ``target``: the segment as the command
    typed it, when the target is one the reader made — a word resolved
    through a name or expanded from a glob — and the target's own path when
    the command typed that path (ORCH-1645; the origins of
    ``reads.read_targets``): a refusal names no file under the holdout the
    command did not type, and a typed word refused as typed reads as it
    does without the reader's own targets."""
    word, _text = origins.get(target, ("", ""))
    if word and ("$" in word or "*" in word or "?" in word or "[" in word):
        return _text or target
    return target


def _judged(path):
    """D3: an existing directory is judged as a file ``_`` directly in it,
    so the directory a class begins at is in the class."""
    try:
        if os.path.isdir(path):
            return Path(os.path.abspath(str(path))) / "_"
    except OSError:
        pass
    return path


def _class_block(ctx, row, cls: str, shown, judged=None) -> Block:
    fix = _F_LOCKED
    deny = _deny_list(ctx, row)
    if cls == "cache":
        fix = _F_CACHE
    elif cls == "runs" and "reviews" not in deny:
        fix = _F_RUNS
    # the walled spike is found from the judged path (a made target's
    # ``shown`` is the command's own text and holds no worktree's name), the
    # sentence keeps ``shown`` either way (co-final-product-304-r2-C1-2)
    spike = (
        _walled_spike(ctx, row, judged if judged is not None else shown)
        if cls == "holdout" else None
    )
    if spike is not None:
        return _block(
            "class_denied",
            f"{shown} is in the kept worktree of {_walled_name(spike)}, read "
            f"as the holdout class; the {row.name} caller may not read it.",
            fix,
        )
    return _block(
        "class_denied",
        f"{shown} is in the {cls} class, which the {row.name} caller may not read.",
        fix,
    )


# --- the kept worktree of a walled spike, read as holdout ----------------------


def _walled(ctx, row):
    """The kept worktrees the one class reading gives ``holdout`` for this
    call (:func:`paths.walled_roots`), when the joined row denies
    ``holdout``; else ``()``."""
    if ctx.project is None or "holdout" not in _deny_list(ctx, row):
        return ()
    return paths.walled_roots(ctx.project, ctx.cwd)


def _walled_name(spike: str) -> str:
    return f"walled spike {spike}" if spike else "a spike, while the spike ledger cannot be read"


def _walled_prefix(walled_root: Path, root) -> str:
    """The worktree's own path as a command writes it out: relative to the
    project root, or absolute for a worktree outside it; lower case."""
    if root is not None:
        try:
            return walled_root.relative_to(root).as_posix().lower()
        except ValueError:
            pass
    return str(walled_root).lower()


def _walled_spike(ctx, row, shown):
    """The id of the walled spike a ``holdout`` refusal is about (``""``
    while the ledger cannot be read), or ``None`` for the class's own files:
    a judged path by its forms, a command's text by the worktree's own path
    in it."""
    walled = _walled(ctx, row)
    if not walled:
        return None
    if os.path.isabs(str(shown)):
        try:
            forms = paths.forms_of(str(shown), ctx.project, where=ctx.cwd)
        except (OSError, ValueError):
            forms = ()
        for form in forms:
            ident = paths.walled_at(form.path, ctx.project, ctx.cwd)
            if ident is not None:
                return ident
    text = paths._folded(str(shown))
    root = _project_root(ctx)
    for walled_root, ident in walled:
        if paths._folded(_walled_prefix(walled_root, root)) in text:
            return ident
    return None


def _walled_pairings(ctx, row):
    """B2 for the kept worktrees: each one's own path, a mention of the
    class ``holdout`` — the pairing the base read it by, the path as
    :func:`_walled_prefix` spells it, and, where the walls' own fold
    (:func:`paths._folded`, NFC then casefold) spells the path differently,
    that fold beside it. The base pairing keeps every answer the base gave
    (a name stored composed and typed decomposed, one whose letters
    ``str.lower()`` and the fold part — a Cherokee letter among them); the
    fold pairing takes for the name what a disk that folds case takes, the
    upper-case spelling of a name that holds a sharp s or a ligature
    (finding ORCH-2255). Beside them, where the composed and the decomposed
    spelling of the path differ, both spellings are paired (ORCH-2333 with
    ORCH-2300, the named limit H94): each member made as the base makes its
    own, by its lower and by its fold -- the fold of either spelling is the
    fold already carried, the fold's own normalization composing first -- so
    a mention typed whole in either normal form is read; a name that mixes
    the two forms is compared as typed, not composed, and a path whose two
    spellings agree gains no pairing. The loop's composed spelling is
    appended for no name the tests hold: for the name they hold it is the
    path itself where the name is stored composed and the fold where it is
    stored decomposed (the members are counted in both stored forms by
    tests/unit/test_co_final_product_467_round.py::test_the_held_name_gets_two_members_in_either_stored_form),
    and it changes no answer where the fold member already reads the
    composed typing."""
    root = _project_root(ctx)
    pairings = []
    for walled_root, _ident in _walled(ctx, row):
        prefix = _walled_prefix(walled_root, root)
        pairings.append(("holdout", prefix, ()))
        folded = paths._folded(prefix)
        if folded != prefix:
            pairings.append(("holdout", folded, ()))
        # the path's two normal forms beside them (ORCH-2333 with ORCH-2300,
        # the named limit H94): where the composed and the decomposed spelling
        # of the path differ, both are paired, each made as the base makes its
        # own, by its lower -- the fold of either spelling is the fold already
        # carried (paths._folded normalizes to NFC first), so only the lowers
        # are added, and a path whose two spellings agree, plain ASCII among
        # them, gains no pairing. The pairings only add mentions: nothing the
        # base refused passes.
        for spelling in (unicodedata.normalize("NFC", prefix),
                         unicodedata.normalize("NFD", prefix)):
            lowered = spelling.lower()
            if lowered != prefix and lowered != folded:
                pairings.append(("holdout", lowered, ()))
    return pairings


def _walled_homes(ctx, row, forms, stems, root: Path):
    """The hidden directories a search from above must not open, beside the
    state directory: each home — the parent directory of a kept worktree of
    :func:`_walled` that lies below a form of E or a stem — once, with the
    name a refusal gives it, the class table of its worktrees' own globs
    (``None`` for a home outside the project root, which no line can hide)
    and the form that is above it."""
    homes: dict = {}
    for walled_root, spike in _walled(ctx, row):
        for form in forms + tuple(stems):
            if _same_or_below(walled_root, form):
                homes.setdefault(walled_root.parent, (form, spike, []))[2].append(walled_root)
                break
    found = []
    for home, (shown, spike, kept) in homes.items():
        try:
            table = {"holdout": {"globs": [one.relative_to(root).as_posix() + "/**" for one in kept]}}
        except ValueError:
            table = None
        found.append((home, f"the worktree home of {_walled_name(spike)}", table, shown))
    return found


def _from_above(ctx, row, forms, rest: str, tool: str, root: Path, hidden: Path, name: str, table, shown, spelled, reads_excludes: bool = True) -> Block | None:
    """D5's allowances for a search from above one hidden directory — the
    state directory, or the home of a walled spike's kept worktree: the one
    sequence for both. ``table`` is the class table whose globs lie in the
    hidden directory; ``None`` refuses every Glob, fail closed. A recursive
    Bash root whose walking program reads no ignore file is refused whatever
    the line of the exclude file says (finding ORCH-36)."""
    for form in forms:
        if _same_or_below(form, hidden):
            return _ancestor_block(form, f"the search root is {name}")
    relative = _hidden_rel(root, hidden)
    if relative and relative.lower() in (rest or "").lower():
        return _ancestor_block(forms[0], f"the pattern names {name}")
    if tool == "Glob" and reads.denies_state(_joined_row(ctx, row), tables().classes):
        # Item 75: a Glob from above the hidden directory lists its files even
        # where the exclusion hides them from Grep — judged only when the
        # unjoined rest of the pattern can reach a denied class below E
        # (finding WR-walls-read-1). The verdict names the form whose reach
        # fired, not forms[0] (finding fix-walls-read-C1-1).
        reaching = None
        for form in forms:
            if table is None or _pattern_reaches(ctx, rest, form, root, row, table):
                reaching = form
                break
        if reaching is not None:
            return _ancestor_block(reaching, f"a glob from above {name} lists its files")
    if tool == "Grep":
        # A Grep glob is ripgrep's --glob, a whitelist applied before the
        # ignore files and the hidden filter: a glob that matches the hidden
        # directory's name brings the search into it whatever the exclude
        # file holds, so the glob is judged before the D6 allowance
        # (finding fix-walls-read-r2-C1-2; break: the Grep glob not judged).
        firing = _grep_glob_form(forms, root, ctx.tool_input, ctx.cwd, hidden, spelled)
        if firing is not None:
            return _block(
                "ancestor_search",
                f"{firing} is above a denied class: a Grep glob overrides "
                f"the exclusion that hides {name}.",
                f"Narrow the path to a directory below {firing}, or name "
                "the files, as in *.rs.",
            )
    if tool == "Bash" and not reads_excludes:
        # Finding ORCH-36, the measured choice (a): the walking program
        # reads no ignore file, so the line of .git/info/exclude is no
        # allowance for it and the root above the hidden directory is
        # refused whatever the line says.
        return _ancestor_block(
            shown,
            f"the recursive walk does not read the exclusion that hides {name}",
        )
    if not _exclude_ok(root, hidden):
        return _ancestor_block(
            shown,
            f"the project's .git/info/exclude does not hide {name}",
            fix=f"Ask the person to add the line {relative}/ to .git/info/exclude in a terminal of their own (a tool call cannot write there), or narrow the path." if relative else None,
        )
    return None


def _under_state(path, root) -> bool:
    if root is None:
        return False
    return _same_or_below(Path(str(path)), root / ".factory")


# --- Read ----------------------------------------------------------------------


def _read_tool(ctx, row) -> Block | None:
    target = ctx.target_literal
    if target is None:
        return None
    # the physical form of the text as typed: a '..' after a symlinked
    # component leads where the lexical form does not, so the typed text is
    # resolved once and classified at that form too (finding
    # widen-walls-read-r3-C2-4); the one derivation is paths.physical_form
    # (finding fix-walls-read-C1-3)
    typed = ctx.tool_input.get("file_path") if isinstance(ctx.tool_input, dict) else None
    physical = paths.physical_form(typed, ctx.cwd) if isinstance(typed, str) else None
    block = _path_block(ctx, row, target)
    if block is not None:
        return block
    if physical is not None:
        return _path_block(ctx, row, physical)
    return None


# --- Grep and Glob (D5, D6, item 75) ---------------------------------------------


def _search_tool(ctx, row, tool) -> Block | None:
    lexical, physical, rest = reads.search_root(tool, ctx.tool_input, ctx.cwd)
    forms = _search_forms(lexical, physical)
    stems = ()
    confined = False
    if tool == "Grep":
        # the glob's literal stem judged as the path it spells, beside the
        # search root: where ripgrep anchors the glob is its working
        # directory, not the search root, but a glob whose literal prefix
        # names a denied class is refused the same as a search root there
        # (finding fix-walls-read-r2-C1-2)
        stem_lexical, stem_physical = reads.glob_stem_path(tool, ctx.tool_input, ctx.cwd)
        if stem_lexical:
            stems = _search_forms(stem_lexical, stem_physical)
            confined = _confined_to_stem(
                ctx, lexical, physical, stem_lexical, stem_physical
            )
    return _search_judged(ctx, row, forms, rest, tool, stems, confined)


def _confined_to_stem(
    ctx, lexical: str, physical: str, stem_lexical: str, stem_physical: str
) -> bool:
    """Whether a Grep's glob confines the files ripgrep reads to the glob's
    literal stem (finding fix-walls-glob-C1-2, narrowed by finding
    fix-walls-glob-C2-1): the ``glob`` field one piece after the tool's own
    split (:func:`reads.split_glob_field`) that holds ``/`` and is not
    negated, the search root E the working directory itself —
    ``realpath(E)`` is ``realpath(cwd)`` — where the anchor ripgrep reads
    the glob at and the search root coincide, and the stem at or below E.
    When E is strictly below the working directory, ripgrep anchors a
    ``/``-holding glob at the working directory, so the files it reads lie
    under ``<cwd>/<prefix>`` and not under the joined ``E/<prefix>`` the
    stem spells, and the confinement would judge a path ripgrep never reads
    (finding fix-walls-glob-C2-1). Then every file the search can print lies
    under the stem. Any other reading keeps E, fail closed. The one-piece
    guard is kept and pinned by a unit test: through ``_search_tool`` it is
    unreachable, because :func:`reads.glob_stem_path` gives a field of
    several pieces no stem and the confinement is tried only when a stem
    was read (finding fix-walls-glob-r2-C1-4)."""
    tool_input = ctx.tool_input
    glob_field = tool_input.get("glob") if isinstance(tool_input, dict) else None
    if not isinstance(glob_field, str) or not glob_field:
        return False
    pieces = reads.split_glob_field(glob_field)
    if len(pieces) != 1:
        return False
    if pieces[0].startswith("!") or "/" not in pieces[0]:
        return False
    cwd = ctx.cwd
    if not cwd:
        return False
    real_cwd = os.path.realpath(cwd)
    for text in (lexical, physical):
        # only the working directory itself: the stem's anchor is the
        # working directory, so a search root below it reads files the stem
        # does not name (finding fix-walls-glob-C2-1)
        if os.path.realpath(text) != real_cwd:
            return False
    for text, anchor in ((stem_lexical, lexical), (stem_physical, physical)):
        try:
            Path(os.path.realpath(text)).relative_to(
                Path(os.path.realpath(anchor))
            )
        except ValueError:
            return False
    return True


def _search_forms(lexical: str, physical: str) -> tuple[Path, ...]:
    """The forms of the search root E, duplicates dropped (finding
    WR-walls-read-C1-3): the lexical form of the joined text and its
    physical form, where a ``..`` binds to a symlink's target."""
    forms: list[Path] = []
    for text in (lexical, physical):
        path = Path(text)
        if path not in forms:
            forms.append(path)
    return tuple(forms)


def _search_judged(ctx, row, forms, rest: str, tool: str, stems=(), confined=False, reads_excludes: bool = True) -> Block | None:
    evaluate = forms[0]
    classes = tables().classes
    # every form of E is judged — the lexical spelling and the physical form
    # of the text as typed (finding WR-walls-read-C1-3); any block wins. A
    # Grep glob's literal stem is judged beside them, as the path it spells
    # (finding fix-walls-read-r2-C1-2)
    for form in forms + tuple(stems):
        block = _path_block(ctx, row, form)
        if block is not None:
            return block
    root = _project_root(ctx)
    if root is None:
        return None
    # a confined Grep reads only under its glob's literal stem, so the
    # product-ancestry branch runs at the stem (finding fix-walls-glob-C1-2);
    # the state-side measure below keeps E, since the glob can still
    # whitelist the exclusion past for the paths it does read
    judged_forms = tuple(stems) if confined and stems else forms
    if reads.denies_product(_joined_row(ctx, row), classes):
        # D5's first branch: a row that denies a product class is blocked
        # from a search above the project, or on one line of ancestry with a
        # configured glob of such a class.
        for form in judged_forms:
            if not _same_or_below(form, root):
                return _ancestor_block(form, "the search starts above the project")
            if _product_ancestry(ctx, row, form, root):
                return _ancestor_block(
                    form, "the search reaches a product class the row denies"
                )
    denied_globs = [
        name for name in _deny_list(ctx, row) if reads.has_globs(name, classes)
    ]
    if denied_globs and _climbs_out_of_wildcard(rest):
        # The rest carries the one climb the split cannot resolve — a `..`
        # after a wildcard component, `**` included, or one inside a brace
        # or bracket alternative (finding WR-walls-read-C1-3): where the
        # pattern leads cannot be read, so the call is refused before the
        # rest is measured. An unbalanced brace, or a rest past the
        # expansion cap, holds no climb anyone can name — its own refusal,
        # not the climb's (finding fix-walls-read-C2-1 part 6; break: the
        # climb sentence for a pattern that holds no '..').
        if _expand_braces(rest or "", _BRACE_CAP) is None:
            return _braces_unreadable(
                "ancestor_search",
                "Write the alternatives out as separate patterns.",
            )
        return _climb_block(evaluate)
    above = None
    for form in forms + tuple(stems):
        if _above_any(form, root, denied_globs, classes):
            above = form
            break
    if above is None:
        # E above no denied state class: the homes of the walled worktrees
        # are still judged, each one's own allowances beside the state's
        hidden = []
    else:
        # E above a hidden directory — the state directory when a denied class
        # with shipped globs lies below E, then each home of a walled spike's
        # kept worktree: the four allowances (D5), one sequence for each.
        hidden = [(root / ".factory", "the state directory", classes, above)]
    hidden.extend(_walled_homes(ctx, row, forms, stems, root))
    spelled: dict = {}
    for directory, name, table, shown in hidden:
        block = _from_above(ctx, row, forms, rest, tool, root, directory, name, table, shown, spelled, reads_excludes)
        if block is not None:
            return block
    return None


def _climb_block(evaluate) -> Block:
    """The climb refusal, in its own sentence and not the ancestor frame
    (finding widen-walls-read-r3-C2-2): E here is above no denied class the
    stock frame would name."""
    return _block(
        "ancestor_search",
        f"the pattern climbs with .. out of a wildcard component below "
        f"{evaluate}, so where it leads cannot be read.",
        "Name the directory the pattern climbs to as the path.",
    )


def _braces_unreadable(code: str, fix: str) -> Block:
    """The refusal of a rest whose braces cannot be read — unbalanced, or
    past the expansion cap — one helper for both branches of the search row
    (finding fix-walls-read-C2-1): the sentence is the rule's own, the code
    and the remedy are the caller's."""
    return _block(
        code,
        f"the pattern's braces cannot be read (unbalanced, or past "
        f"{_BRACE_CAP} expansions), so where it leads cannot be read.",
        fix,
    )


def _grep_glob_form(forms, root: Path, tool_input, cwd, hidden: Path | None = None, spelled: dict | None = None) -> Path | None:
    """The form of E named in the refusal when a Grep glob whitelists the
    state directory, or ``None`` (finding fix-walls-read-r2-C1-2): the glob
    field becomes ripgrep's ``--glob``, a whitelist applied before the
    ignore files and the hidden filter, so a glob that matches the state
    directory's path makes the search read it whatever the exclude file
    holds. The glob is judged whatever the anchor (finding
    fix-walls-glob-C1-1), at every spelling ripgrep can match the walked
    directories at, computed by ripgrep's own strip (finding
    fix-walls-glob-r2-C2-1): the Grep tool spawns rg inside the search
    directory with target ``.`` and, when rg is found by name on PATH, from
    the session's directory with the absolute path (a code reading of the
    installed tool, [[topic:hook-platform-facts]]); the ordinary spawn
    matches a glob at the state directory's parts below the search
    directory, the by-name spawn at the walked path with rg's working
    directory removed as a byte prefix where it begins it — measured with
    ripgrep 15.2.0, where ``rg -n attacker -g 'factory-project/**'
    factory-project`` run from the project's parent prints the holdout
    line, and ``rg -n attacker -g '**/src/**'`` run at the canonical root
    of a project under a directory ``src`` prints nothing. The by-name arm
    matches relative to the working directory where the strip applies, and
    as the whole lexical path where it does not; beside the rule, the bare
    name, the working-directory relative path and the typed ``path`` stay
    as stated over-approximations, and a payload without a working
    directory reads both absolute spellings, and each absolute spelling's
    walked text stripped at every byte offset — with no working directory
    any byte offset may be the strip — fail closed (finding
    fix-walls-glob-r2-C2-2). A glob that can match the state directory at
    any one spelling refuses. Every brace expansion of the glob, escapes
    removed and read as a gitignore glob — ``**`` matches any number of
    components, and ``*`` and ``?`` match a leading ``.`` too — is judged
    at each spelling; unreadable braces refuse, fail closed."""
    lexical, physical = str(forms[0]), str(forms[-1])
    for relative in _state_readings(root, cwd, tool_input, lexical, physical, hidden, spelled):
        if _glob_overrides(tool_input, relative):
            return forms[0]
    return None


def _components(text: str) -> tuple[str, ...]:
    """The components of a walked path as rg's walker carries them: runs of
    ``/`` as separators, a ``.`` component dropped (measured: a leading
    ``./`` of the typed path is not walked), a ``..`` kept as the component
    it spells, empties dropped."""
    return tuple(part for part in text.split("/") if part and part != ".")


def _components_kept(text: str) -> tuple[str, ...]:
    """The components of a walked remainder with a ``.`` kept: rg drops only
    a leading ``./`` of the candidate path, before its strip (finding
    fix-walls-anchor-r2-C1-1), so a ``.`` the strip leaves at the
    remainder's head, or one inside it, stays in the path the glob is
    matched at — and ``*`` matches it. Read beside :func:`_components`,
    which only drops; empties dropped, a ``..`` kept as the component it
    spells."""
    return tuple(part for part in text.split("/") if part)


def _f_getpath_spelling(real: str) -> str | None:
    """The on-disk spelling the platform answers for an open of ``real``:
    ``F_GETPATH``'s answer, cut at its first NUL byte and decoded with
    :func:`os.fsdecode` — one call, the spelling ``getcwd`` returns where
    the resolved text keeps the payload's case, Unicode form or Data-volume
    prefix (finding fix-walls-anchor-r2-C2-3). ``None`` where the platform
    has no ``F_GETPATH``, or the open or the call raises."""
    command = getattr(fcntl, "F_GETPATH", None)
    if command is None:
        return None
    fd = None
    try:
        fd = os.open(real, os.O_RDONLY)
        raw = fcntl.fcntl(fd, command, bytes(1024))
    except (OSError, ValueError):
        return None
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass
    cut = raw.split(b"\0", 1)[0]
    return os.fsdecode(cut) if cut else None


def _on_disk_spelling(real: str) -> str | None:
    """The on-disk spelling of a resolved path, asked of the system: the
    platform's ``F_GETPATH`` answer where it has one
    (:func:`_f_getpath_spelling`), else the walk that replaces each
    component with the parent directory's entry that names it, the exact
    name when one matches, else the entry :func:`os.path.samefile`
    identifies (finding fix-walls-anchor-r2-C1-2). rg strips with
    ``getcwd``, which returns the names on disk; on a case-insensitive file
    system the payload's cwd text can hold a case the disk does not, and
    the real path read from the payload keeps it, where the on-disk
    spelling is what rg's working directory spells. ``None`` when neither
    can be read — a parent directory cannot be read, or a component is
    found in none of its entries: the walked path is kept whole, fail
    closed."""
    if real == "/":
        return real
    asked = _f_getpath_spelling(real)
    if asked is not None:
        return asked
    parts = real.split("/")
    if not parts or parts[0] != "":
        return None
    current = ""
    for index in range(1, len(parts)):
        part = parts[index]
        if not part:
            return None
        parent = current or "/"
        try:
            with os.scandir(parent) as entries:
                names = [entry.name for entry in entries]
        except OSError:
            return None
        if part not in names:
            chosen = None
            for name in names:
                try:
                    if os.path.samefile(
                        os.path.join(parent, name), os.path.join(parent, part)
                    ):
                        chosen = name
                        break
                except OSError:
                    continue
            if chosen is None:
                return None
            part = chosen
        current = os.path.join(parent, part)
    return current


def _byname_readings(
    readings: list[tuple[str, ...]],
    typed, cwd: str, lexical: str, physical: str, below: tuple[str, ...],
    spelled: dict | None = None,
) -> None:
    """The by-name spawn's readings, one rule over every spelling the tool
    may give rg for the search root (a code reading of the installed tool,
    [[topic:hook-platform-facts]]): the walked path — the spelling joined
    with the state directory's parts below it — with ripgrep's working
    directory removed as a byte prefix where it begins the walked text, one
    leading ``/`` removed, the remainder split at ``/``; the walked path's
    parts kept whole wherever a base does not strip it (finding
    fix-walls-glob-r2-C2-1). Each strip base is judged on its own, failing
    closed: rg's override root is its working directory read by ``getcwd``,
    the real path, and ``PWD`` is its fallback — so where the payload's cwd
    text is a symlinked spelling, the walked path begins with the text and
    not with the real path, rg matches it whole, and the whole reading
    stands beside the text's stripped one. The strips are by bytes, not by
    components — a working directory whose name is a byte prefix of a
    sibling's leaves ``-project/.factory`` standing (measured). Read in
    turn: the ``path`` as typed, not normalized (``sub/../alias`` is walked
    as written, a leading ``./`` dropped, runs of ``/`` as given), the
    working directory joined with a relative ``path``, raw and normalized,
    and the real path of the spelling. Each stripped remainder is read with
    its ``.`` components kept beside the reading that drops them — rg drops
    only a leading ``./`` of the candidate path (finding
    fix-walls-anchor-r2-C1-1) — and a third strip base stands beside the
    real path and the cwd text: the on-disk spelling of the real path,
    which is what ``getcwd`` answers and a case-insensitive file system
    can distinguish from the payload's spelling (finding
    fix-walls-anchor-r2-C1-2); unreadable, the walked path is kept whole,
    fail closed."""
    candidates: list[str] = []
    if isinstance(typed, str) and typed:
        if os.path.isabs(typed):
            candidates.append(typed)
        else:
            candidates.append(os.path.join(cwd, typed))
    candidates.extend([lexical, physical])
    real = os.path.realpath(cwd)
    if spelled is None:
        spelled = {}
    if real not in spelled:
        # read once a call: a search from above several hidden directories
        # asks for the same spelling for each
        spelled[real] = _on_disk_spelling(real)
    on_disk = spelled[real]
    forced_whole = on_disk is None
    strips = [real, cwd]
    if on_disk is not None and on_disk != real:
        strips.insert(1, on_disk)
    for candidate in candidates:
        walked = candidate + "/" + "/".join(below)
        stripped_all = True
        for base in strips:
            if walked.startswith(base):
                rest = walked[len(base):]
                if rest.startswith("/"):
                    rest = rest[1:]
                readings.append(_components(rest))
                readings.append(_components_kept(rest))
            else:
                stripped_all = False
        if not stripped_all or forced_whole:
            readings.append(Path(walked).parts)


def _state_readings(
    root: Path, cwd, tool_input, lexical: str = "", physical: str = "",
    hidden: Path | None = None, spelled: dict | None = None,
) -> list[tuple[str, ...]]:
    """The component tuples a ``--glob`` of the call can match the state
    directory at: one rule taken from ripgrep's own strip (finding
    fix-walls-glob-r2-C2-1), read for each of the two spawns the Grep tool
    makes (a code reading of the installed tool,
    [[topic:hook-platform-facts]]). For the ordinary spawn, rg inside the
    search directory with target ``.``, the state directory's parts below
    the search directory. For the by-name spawn, rg from the session's
    directory with the absolute path, the walked path — the spelling of the
    search root joined with the state directory's parts below it — with
    ripgrep's working directory removed as a byte prefix where it begins
    the walked text, one leading ``/`` removed, split at ``/``; the walked
    path's parts kept whole wherever a strip base does not strip it
    (:func:`_byname_readings`). The state directory's parts below the
    search root are read by :func:`_resolved_parts` — on the resolved
    text, and by file identity where the text says outside, so a search
    root spelled in a case, Data-volume or Unicode-variant spelling the
    resolver does not unify is contained all the same (finding ORCH-28,
    which takes the folded reading of fix-walls-anchor-r2-C1-2 over). A
    canonical E at or below the working
    directory is therefore read stripped to the state directory's path
    relative to the working directory (its own name when E is the working
    directory), so a ``**``-glob naming an ancestor of the project there,
    ``**/src/**`` for a project under a directory ``src``, is an ordinary
    search the tool cannot leak (measured, ripgrep 15.2.0); a path typed
    through a link to the project, or to the project root inside it, is
    walked as it is spelled and refuses. Kept beside the rule as stated
    over-approximations: the bare name, which a glob without ``/`` matches
    at any depth whatever the anchor is; the state directory's path
    relative to the working directory; and the typed ``path``'s components
    joined with the parts below E. A payload without a working directory is
    failed closed (finding fix-walls-glob-r2-C2-2): the spawn's anchor is
    then unknown — any byte offset of the walked text may be the strip the
    unknown working directory removes — so both absolute spellings, the
    lexical and the physical, are read wherever the state directory lies
    below E, and each absolute spelling's walked text is read stripped at
    every byte offset, the remainder one leading ``/`` removed and split at
    ``/``, a ``.`` kept beside the drop (finding
    fix-walls-anchor-r2-C1-1). Each reading only
    adds refusals. Duplicates dropped, order stable."""
    state = hidden if hidden is not None else root / ".factory"
    readings: list[tuple[str, ...]] = [(state.name,)]
    relative = _state_relative(root, cwd, state)
    if relative is not None:
        readings.append(relative)
    typed = (
        tool_input.get("path") if isinstance(tool_input, dict) else None
    )
    if isinstance(typed, str) and typed and not os.path.isabs(typed) and cwd:
        base = os.path.realpath(os.path.join(cwd, typed))
        below_typed = _resolved_parts(state, Path(base))
        if below_typed:
            readings.append(
                _components(typed)
                + below_typed
            )
    # the tool's ordinary spawn anchors the glob at the search directory
    # itself: the state directory's parts below E (finding
    # fix-walls-glob-C1-1); E's lexical and physical forms resolve to the
    # same parts, one reading
    below = (
        _resolved_parts(state, Path(physical))
        if physical
        else None
    )
    if below:
        readings.append(below)
    if below is not None:
        if not cwd:
            # no working directory to strip with: the by-name spawn's
            # anchor is unknown, and any byte offset of the walked text may
            # be the strip rg's unknown working directory removes. Both
            # absolute spellings read whole, and each absolute spelling's
            # walked text read at every byte offset — the remainder, one
            # leading '/' removed, split at '/' — fail closed (finding
            # fix-walls-glob-r2-C2-2)
            readings.append(Path(physical).parts + below)
            readings.append(Path(lexical).parts + below)
            walked_texts = [physical, lexical]
            if isinstance(typed, str) and typed and os.path.isabs(typed):
                walked_texts.append(typed)
            for text in walked_texts:
                walked = text + "/" + "/".join(below)
                for offset in range(len(walked)):
                    rest = walked[offset:]
                    if rest.startswith("/"):
                        rest = rest[1:]
                    readings.append(_components(rest))
                    # a '.' the offset leaves at the remainder's head, or
                    # one inside it, stays in the path rg matches: rg drops
                    # only a leading './' of the candidate path (finding
                    # fix-walls-anchor-r2-C1-1)
                    readings.append(_components_kept(rest))
        else:
            _byname_readings(
                readings, typed, cwd, lexical, physical, below, spelled
            )
    unique: list[tuple[str, ...]] = []
    for reading in readings:
        if reading not in unique:
            unique.append(reading)
    return unique


def _state_relative(root: Path, cwd: str, hidden: Path | None = None) -> tuple[str, ...] | None:
    """The state directory's path relative to the working directory the
    Grep tool runs in, kept as a stated over-approximation beside the
    strip rule of :func:`_state_readings` (finding fix-walls-read-r2-C1-2),
    contained by :func:`_resolved_parts` — text, and identity where the
    text says outside (finding ORCH-28). ``None`` when no working directory
    is given or the state directory is not below it; the other readings
    then carry the spellings the walked paths can hold (finding
    fix-walls-glob-C1-1, and fix-walls-glob-r2-C2-1 for the one rule that
    reads them)."""
    if not cwd:
        return None
    return _resolved_parts(hidden if hidden is not None else root / ".factory", Path(cwd))


def _glob_overrides(tool_input, relative: tuple[str, ...]) -> bool:
    """Whether the call's ``glob`` field — one string or a list of them,
    what the one reader of :func:`search_root` reads — whitelists the path
    ``relative`` names (finding fix-walls-read-r2-C1-2). The field is split
    the way the Grep tool splits it (:func:`reads.split_glob_field`:
    whitespace, then commas, a ``{...}`` piece kept whole), and every piece
    is judged, each being its own ``--glob`` (finding
    fix-walls-read-r2-C1-2). An unreadable brace group counts as a match,
    fail closed."""
    glob_field = tool_input.get("glob") if isinstance(tool_input, dict) else None
    globs = (
        [glob_field]
        if isinstance(glob_field, str)
        else [g for g in glob_field if isinstance(g, str)]
        if isinstance(glob_field, list)
        else []
    )
    for field in globs:
        for piece in reads.split_glob_field(field):
            expansions = _expand_braces(piece, _BRACE_CAP)
            if expansions is None:
                return True
            for expansion in expansions:
                if _gitignore_match(expansion.replace("\\", ""), relative):
                    return True
    return False


def _gitignore_match(pattern: str, parts: tuple[str, ...]) -> bool:
    """Whether one gitignore glob matches the components of the path
    relative to the anchor: a pattern holding ``/`` is matched whole, one
    without matches the last component at any depth. Read as written — the
    case-sensitive reading of the globset grammar, where ``[!A-Z]`` keeps
    its capital letters — without case, a state spelling in a variant case
    judged by the on-disk name (finding WR-walls-read-12), and in the NFC
    form, the other Unicode form matched by the disk's (finding
    fix-walls-identity-C1-1); any match refusing, so the folded readings
    only add refusals (finding fix-walls-read-r2-C1-2: folded alone read
    ``[!A-Z]`` as ``[!a-z]`` and allowed what ripgrep prints)."""
    forms = (
        lambda text: text,
        lambda text: unicodedata.normalize("NFC", text),
    )

    if "/" in pattern:
        typed = [part for part in pattern.split("/") if part]
        for fold in forms:
            left = [fold(part) for part in typed]
            right = [fold(str(part)) for part in parts]
            if _parts_match(left, right) or _parts_match(
                [part.lower() for part in left],
                [part.lower() for part in right],
            ):
                return True
        return False
    if not parts:
        return False
    for fold in forms:
        left, right = fold(pattern), fold(str(parts[-1]))
        if _wildmatch(left, right) or _wildmatch(left.lower(), right.lower()):
            return True
    return False


def _parts_match(pattern_parts: list[str], parts: list[str]) -> bool:
    """Whether the pattern's components match the path's, ``**`` matching
    zero or more components in one step."""
    if not pattern_parts:
        return not parts
    head = pattern_parts[0]
    if head == "**":
        return any(
            _parts_match(pattern_parts[1:], parts[index:])
            for index in range(len(parts) + 1)
        )
    if not parts:
        return False
    if _wildmatch(head, parts[0]):
        return _parts_match(pattern_parts[1:], parts[1:])
    return False


def _wildmatch(pattern: str, text: str) -> bool:
    """Whether one component matches, by the grammar of a globset component
    (finding fix-walls-read-r2-C1-2): ``*`` any run of characters, ``?`` one
    character, a leading ``.`` included — the ignore files hold the dotfile
    rule, the glob does not — and bracket expressions, their sets, ranges
    and negation read by :func:`fnmatch.fnmatchcase`, the standard library's
    matcher, which gives the same answers on the grammar it models. A
    construct the reader does not model — an unclosed ``[``, a POSIX class
    — counts as a match, so the rule never allows a glob it cannot read."""
    index = pattern.find("[")
    if index >= 0:
        while index < len(pattern):
            if pattern[index] == "[":
                end = index + 1
                if end < len(pattern) and pattern[end] in "!^":
                    end += 1
                if end < len(pattern) and pattern[end] == "]":
                    # a leading ']' is a literal of the set
                    end += 1
                while end < len(pattern) and pattern[end] != "]":
                    end += 1
                if end >= len(pattern):
                    return True
                if pattern.find("[:", index, end) >= 0:
                    return True
                index = end + 1
            else:
                index += 1
    return fnmatch.fnmatchcase(text, pattern.replace("[^", "[!"))


def _expand_braces(text: str, cap: int = _BRACE_CAP) -> list[str] | None:
    """The brace expansions of ``text``: the comma alternatives of every
    group, a nested group expanded before the group around it. ``None``
    when a brace is unbalanced or the expansions pass ``cap`` (finding
    WR-walls-read-C1-3)."""
    groups = [text]
    while True:
        outgoing: list[str] = []
        changed = False
        for group in groups:
            close = group.find("}")
            if close >= 0:
                opener = group.rfind("{", 0, close)
            else:
                opener = group.rfind("{")
            if close >= 0 and opener >= 0:
                for option in group[opener + 1 : close].split(","):
                    outgoing.append(group[:opener] + option + group[close + 1 :])
                changed = True
            elif close < 0 and opener < 0:
                outgoing.append(group)
            else:
                # a brace without its pair: where the pattern leads cannot
                # be read
                return None
        groups = outgoing
        if not changed:
            return groups
        if len(groups) > cap:
            return None


def _climbs_out_of_wildcard(rest: str) -> bool:
    """Whether any component of any brace expansion of the unjoined rest is
    or holds ``..``, backslash escapes dropped — a bare climb after a
    wildcard component, or one written inside a brace or bracket
    alternative, or built by a brace standing beside a ``.`` (finding
    WR-walls-read-C1-3): search_root leaves in the rest every climb the
    split cannot resolve, and an unbalanced brace, or an expansion past the
    cap, cannot be read either."""
    expansions = _expand_braces(rest or "", _BRACE_CAP)
    if expansions is None:
        return True
    return any(
        ".." in part
        for expansion in expansions
        for part in expansion.replace("\\", "").split("/")
    )


def _pattern_reaches(ctx, rest: str, evaluate: Path, root: Path, row, classes) -> bool:
    """Whether the unjoined rest of the pattern can descend into a denied
    class below the search root E (finding WR-walls-read-1): each brace
    expansion of the rest — escapes dropped — is judged by the same rule,
    a ``**`` reaching anywhere, a plain expansion reaching as deep as the
    shortest denied-class prefix below E (finding fix-walls-read-C1-7).
    The expansions are always readable here: the climb refusal above
    answered every rest whose braces cannot be read, so there is no
    ``None`` case to judge (finding fix-walls-read-C2-1 part 5). The parts
    are read once, from :func:`_resolved_parts` (finding
    WR-walls-read-C2-2)."""
    expansions = _expand_braces(rest or "", _BRACE_CAP)
    depths: list[int] = []
    for expansion in expansions:
        if "**" in expansion:
            return True
        depths.append(len([part for part in expansion.split("/") if part]))
    for name in _deny_list(ctx, row):
        for prefix in reads.prefixes(name, classes):
            candidate = root.joinpath(*prefix.split("/"))
            # the depth is measured on the resolved paths: a search root
            # spelled through a symlink is one realpath away from the
            # candidate, and an unresolved relative_to must not read as
            # "reaches" (finding WR-walls-read-1)
            below = _resolved_parts(candidate, evaluate)
            if below is None:
                continue
            if any(depth >= len(below) for depth in depths):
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


def _hidden_rel(root: Path, hidden: Path | None) -> str:
    """The hidden directory's path below the project root as an exclude line
    spells it — ``.factory`` for the state directory — or ``""`` for one
    outside the root, which no line of the project's exclude file hides."""
    if hidden is None:
        return ".factory"
    try:
        return hidden.relative_to(root).as_posix()
    except ValueError:
        return ""


def _exclude_ok(root: Path, hidden: Path | None = None) -> bool:
    """D6: ``<project root>/.git/info/exclude`` hides ``.factory`` — one of
    the four lines. A file that cannot be read fails the measurement."""
    try:
        text = (root / ".git" / "info" / "exclude").read_text(encoding="utf-8")
    except OSError:
        return False
    lines = [line.strip() for line in text.splitlines()]
    rel = _hidden_rel(root, hidden)
    if not rel:
        return False
    return any(line in (rel + "/", rel, "/" + rel + "/", "/" + rel) for line in lines)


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
    (finding WR-walls-read-C2-2). The text answer stands wherever the text
    gives it; where the text says outside, containment is read by file
    identity (findings ORCH-28, fix-walls-anchor-r2-C2-1): the parts of the
    resolved ``inner`` below its nearest self-or-ancestor that exists and is
    :func:`os.path.samefile` the resolved ``outer`` — the walk of
    ``hooks.paths._disk_spelling`` turned round. An ancestor whose stat
    raises :class:`OSError` is skipped and the walk goes on upward; an
    ``outer`` that cannot be stat'ed answers ``None`` by identity."""
    inner_real = Path(os.path.realpath(str(inner)))
    outer_real = Path(os.path.realpath(str(outer)))
    try:
        return inner_real.relative_to(outer_real).parts
    except ValueError:
        pass
    parts = inner_real.parts
    for index in range(len(parts), 0, -1):
        ancestor = Path(*parts[:index])
        try:
            if os.path.exists(ancestor) and os.path.samefile(ancestor, outer_real):
                return parts[index:]
        except OSError:
            continue
    return None


def _same_or_below(inner: Path, outer: Path) -> bool:
    return _resolved_parts(inner, outer) is not None


# --- Bash (5.4 S1) -----------------------------------------------------------------


def _command_judgments(ctx, command):
    """The judgments of the whole command, not of one segment, made once a
    hook call and handed to the per-segment walk (ORCH-2023): the second
    reading with the identities of its walked segments (a set built once,
    where the walk ran again for every segment), the exported names, and the
    function rule's answer. They ride in the call's own context under the
    command's identity — the entry holds the command itself, so its id stays
    its own and a second command of the same context cannot read the first's
    — and nothing outlives the call: no module name, no attribute of a
    module, a class or a function, no ``lru_cache``. A context without the
    call's store (a hand-built one) keeps nothing: it computes afresh. The
    answers are the judgments' own: hoisting them moves no answer, and a
    refusal is never turned into a pass to save time. Each claim is held by
    a test: the key, by
    tests/unit/test_co_final_product_410_round.py::test_a_second_command_of_one_context_reads_not_the_first_s_judgments;
    the store being the call's own, by
    tests/unit/test_co_final_product_410_round.py::test_the_command_judgments_run_once_a_hook_call
    and tests/unit/test_co_final_product_410_round.py::test_no_state_between_hook_calls;
    no answer moving, by
    tests/hooks/test_fix_holdout_git_wall.py::test_every_cell_answers_as_ruled."""
    if command is None:
        return None, frozenset(), (), None
    from ..hooks import gitrev

    def made():
        second = shell.second_reading(command)
        walked = frozenset(map(id, shell.walk(second))) if second is not None else frozenset()
        return second, walked, gitrev.exported_names(command.segments), \
            gitrev.function_rule(command), command

    store = getattr(ctx, "_cache", None)
    if store is None:
        return made()[:4]
    found = store.setdefault("read-walls.command", {}).get(id(command))
    if found is None:
        found = made()
        store["read-walls.command"][id(command)] = found
    return found[0], found[1], found[2], found[3]


def _git_revisions(ctx, row, segment, candidates, unplaced, whole) -> Block | None:
    """ORCH-697, row 72 (B): for a caller walled from the holdout (the joined
    list of :func:`_deny_list`), a git call that names a revision other than a
    HEAD form, widens to every branch, reads objects by id or brings another
    history in is refused ([[topic:git-wall]], the wall's own page): the
    state branch tracks the holdout, and the walls judge paths, never what a
    revision prints. The grammar is :mod:`vsdd.hooks.gitrev`; every other
    caller is not judged here. Where the shell reader arms its second reading
    (the command as typed, the fourth round's (F1)), the wall judges that
    reading's git calls alone; where it arms none, it judges today's, as now.
    Whichever reading the wall judges, a git call that stands in a
    construction the judged reading cannot read — an interior that is opaque
    with no inner whose words hold git anywhere, and a function definition
    whose words hold git — is refused as unread (the fifth round's (G1) and
    (G2), fix-holdout-git-wall-r4-C1-1, r4-C1-2)."""
    if "holdout" not in _deny_list(ctx, row):
        return None
    from ..hooks import gitcmd, gitrev

    command = ctx.command
    second, walked, exported, condemned = _command_judgments(ctx, command)
    if second is not None and id(segment) not in walked:
        return None
    project = ctx.project
    root = _project_root(ctx)
    state = getattr(project, "state_dir", None) if project is not None else None
    try:
        from ..hub import is_hub

        hub = project is not None and is_hub(ctx.config)
    except Exception:
        hub = False
    call = gitcmd.read(segment)
    # (G2): the command defines a function whose words hold git, and the keyword is used or
    # a redirecting name is assigned — the body's placements no reading follows, so the
    # command's git calls are refused as unread (the fifth round's closed rule); a definition
    # segment of its own is refused with the keyword's words, its body's call hiding in it
    if condemned is not None and (call is not None
                                  or getattr(segment, "program", "") == "function"):
        return _block(
            "class_denied",
            f"{condemned}: a revision can name the state branch, which holds the holdout "
            f"class; the {row.name} caller may not read it.",
            gitrev.fix_for(condemned),
        )
    if call is None:
        why = gitrev.unread_interior(segment)
        if why is None:
            return None
        return _block(
            "class_denied",
            f"{why}: a revision can name the state branch, which holds the holdout "
            f"class; the {row.name} caller may not read it.",
            gitrev.fix_for(why),
        )
    why, fix = gitrev.verdict(
        call,
        segment,
        gitrev.call_places(segment, call, candidates, unplaced, whole),
        state_dir=str(state) if state is not None else None,
        project_root=str(root) if root is not None else None,
        exported=exported,
        hub=hub,
        enclosed=gitrev.enclosed_names(command.segments if command is not None else (), segment),
    )
    if why is None:
        return None
    return _block(
        "class_denied",
        f"{why}: a revision can name the state branch, which holds the holdout "
        f"class; the {row.name} caller may not read it.",
        fix,
    )


def _bash(ctx, row) -> Block | None:
    command = ctx.command
    if command is None:
        return None
    classes = tables().classes
    mentions = _mention_pairings(ctx, row, classes) + _walled_pairings(ctx, row)
    # widen-agents-reviewers-r5-C1-1, the ruling of the sixth round: when any
    # segment of the command spells a stream name, every path any redirect of
    # the command opens is a read target, judged once for the whole command,
    # before the segments — a stream name reads the redirects of every
    # segment, and the reader answers paths and never a verdict
    origins: dict = {}
    for target in reads.stream_redirect_targets(command.segments, _home(ctx), origins):
        block = _path_block(ctx, row, target, _made_shown(origins, target))
        if block is not None:
            return block
    # ORCH-45 (b): a shell string the parse could not enter is judged by what
    # its text alone tells — for a caller whose row denies a state class, one
    # that holds cd, pushd or a recursive program is refused, for its reads
    # move or walk where no judgment reaches (the three wait loops the
    # reviewers type hold none of these and pass).
    block = _unreadable_strings(ctx, row, command, classes)
    if block is not None:
        return block
    product_row = reads.denies_product(_joined_row(ctx, row), classes)
    deny_globs = any(reads.has_globs(name, classes) for name in _deny_list(ctx, row))
    # ORCH-52: every segment at every depth is judged — the top-level
    # segments, and recursively what each runs inside itself at its own
    # placement (a subshell's interior, a shell's command string).
    seed = os.path.abspath(ctx.cwd) if ctx.cwd else ""
    for segment, candidates, unplaced, whole, wide, wide_whole, cut in _walked_wide(
            command.segments, (seed,) if seed else ()):
        # The one rule of fix-walls-rule-C2-1. R0: a segment the reader
        # placed is judged at its one placement. R1: a segment the reader
        # cannot place is judged at its candidate placements — the reads and
        # the recursive roots at each candidate by the judgment a placed
        # segment gets there (an absolute operand is judged once, as
        # absolute); a denial at any candidate refuses.
        block = _git_revisions(ctx, row, segment, candidates, unplaced, whole)
        if block is not None:
            return block
        if unplaced:
            # ORCH-864 (P2, the one rule's R1): the read wall judges an
            # unplaced segment at the widened candidate placements — a move
            # whose word holds a glob character or a brace group adds every
            # directory the glob names (tests/unit/test_co_final_product_506_round.py).
            # The holdout's git wall above is handed the candidates as the base
            # computes them; the widened ones reach this judgment alone.
            candidates = wide
            whole = wide_whole
        # ORCH-864 (P2): where the widened walk could not measure — the cap
        # having cut the hits of a move's word or its expansion having raised
        # — every unplaced segment behind that move is refused for every row
        # whose joined list denies a class: the directories the move's word
        # names could not all be read, so the judgment behind it would pass
        # where it cannot see. Held by the cap's cells and the raising
        # reader's test of tests/unit/test_co_final_product_506_round.py.
        if cut and _deny_list(ctx, row):
            return _block(
                "class_denied",
                "the directories the move's word names could not all be "
                "read, so what the command reads behind the move cannot be "
                "judged.",
                "Cd to a literal directory in a command of its own, or name "
                "the directory.",
            )
        placements = candidates if unplaced else (segment.where,)
        walk_excludes = _walk_reads_excludes(segment)
        for where in placements:
            placed = dataclasses.replace(segment, where=where) if unplaced else segment
            # D13, extended by finding ORCH-52 part (1): a recursive search is
            # judged for every row whose root is the state directory or below it,
            # or at or below a kept worktree's parent (finding
            # fix-walls-rule-C1-1) — the state half of D5, which
            # `_search_judged` reads for a row that denies no product class; a
            # root at or above the project root stays the limit of the rows that
            # deny a product class, the search that reads the ignore line there
            # being the Grep tool. For a row that denies a product class, every
            # root is judged as it was.
            for root_text in reads.recursive_roots(placed, _home(ctx)):
                if not product_row and not _root_judged(ctx, row, root_text):
                    continue
                verdict = _recursive_root(ctx, row, root_text, walk_excludes)
                if verdict is not None:
                    return verdict
        # R2: when the candidates are not whole — a move since the last
        # placement whose target is not a literal, a substitution or a
        # variable — a row that denies a product class is refused as the
        # first round refused it; a row that denies no product class is
        # never refused for being unplaced: it is judged at the candidates
        # the reader has, which is the limit the page states for a variable
        # and a substitution.
        if unplaced and not whole and product_row and deny_globs and _reader_is_recursive(segment):
            return _block(
                "ancestor_search",
                "the working directory of the recursive search cannot be "
                "read, so the paths it walks cannot be judged.",
                "Cd to a literal directory in a command of its own, or name "
                "the directory.",
            )
        # B2: an occurrence of a denied class's own path in the raw text is
        # judged before the tokens, whose reading of an argument that is a
        # code string, not a path, is noise beside it
        block = _mentions(ctx, row, segment, mentions)
        if block is not None:
            return block
        for where in placements:
            placed = dataclasses.replace(segment, where=where) if unplaced else segment
            origins: dict = {}
            for target in reads.read_targets(placed, _home(ctx), origins):
                block = _path_block(ctx, row, target, _made_shown(origins, target))
                if block is not None:
                    return block
        block = _vsdd(ctx, row, segment)
        if block is not None:
            return block
    return None


def _home(ctx) -> str:
    return ctx.env.get("HOME", "") or ""


def _reader_is_recursive(segment) -> bool:
    """The reader's one recursive predicate (finding fix-walls-rule-C2-3):
    the rule calls ``reads._is_recursive`` at this one place, so the public
    name the round fix-walls-paths adds becomes a one-line change."""
    return reads._is_recursive(segment)


#: The builtins whose move the reader's own tracking covers.
_MOVE_BUILTINS = ("cd", "pushd", "popd")

#: The reserved words an opaque shell string's text is cut at beside the
#: operators, so a loop's body stands as simple commands of its own
#: (finding fix-walls-rule-C2-1).
_STRING_CUT_WORDS = ("do", "then", "else", "done")

#: The move builtins an opaque shell string's simple commands are refused
#: for (finding fix-walls-rule-C2-1).
_STRING_MOVES = ("cd", "pushd", "popd")

#: How deep a text nobody read is read (ORCH-2778, the read wall's cure of
#: ORCH-2673): the segment's own text and the spans of its words stand at
#: depth nought, a text read in turn stands one depth below the text it was
#: cut from, and texts down to this fourth depth are read; a text that
#: would stand deeper is not read, and the command is refused.
_UNREAD_SPAN_DEPTH = 4

#: The short flags of ripgrep that take a value (rg --help, ripgrep
#: 15.2.0): inside a short cluster such a letter takes the rest of the
#: cluster, or the next word, as its value; every other letter stands alone
#: (finding ORCH-36).
_RG_VALUE_SHORTS = frozenset("ABCdEefgjMmrTt")


def _walked(segments, placed=(), moves=(), whole=True):
    """Every segment of the command at every depth (finding ORCH-52), with
    the candidate placements an unplaced segment is judged at (the one rule
    of fix-walls-rule-C2-1, R1), yielded as ``(segment, candidates,
    unplaced, whole)``. ``candidates`` holds every directory the command has
    been placed in so far — the payload's working directory among them — and
    every literal target of a move since the last placement that exists,
    each resolved at every candidate; the set only grows, for popd and
    ``cd -`` add nothing and take nothing away. ``whole`` says whether the
    candidates are whole (R2): a move since the last placement whose target
    is not a literal — a substitution, a variable — leaves them wanting. An
    inner level is judged with the state its parent left, which is where the
    parse read it. (The depth the third round carried for the interior mender
    went out again with the mender, the fourth round's (F1): the wall reads
    the shell reader's second reading where it is armed, and no deeper state.)"""
    placed = list(placed)
    moves = list(moves)
    for segment in segments:
        unplaced = not segment.where
        candidates: tuple[str, ...] = ()
        if unplaced:
            seen: dict[str, None] = {}
            for one in placed + moves:
                if one:
                    seen.setdefault(one, None)
            candidates = tuple(seen)
        yield segment, candidates, unplaced, whole
        if segment.where:
            if segment.where not in placed:
                placed.append(segment.where)
            whole = True
        if segment.program in _MOVE_BUILTINS:
            moves, whole = _move_targets(segment.args, placed, moves, whole)
        if segment.inner:
            yield from _walked(segment.inner, placed, moves, whole)


def _move_targets(args, placed, moves, whole):
    """The candidate placements a move adds (the one rule of
    fix-walls-rule-C2-1, R1): the literal directories the move's first word
    names, resolved at every candidate — the placed directories and each
    recorded target — every one that exists joining the set. ``cd DIR`` and
    ``pushd DIR`` name one; ``cd -`` and a missing directory name none, and
    a move whose word the reader cannot read whole — a substitution, a
    variable, a tilde spelling, of which only the shell expands a home
    (finding fix-walls-rule-r2-C1-1) — leaves the candidates not whole
    (R2)."""
    word = args[0] if args else ""
    if not word:
        return moves, whole
    if "$" in word or "`" in word or word.startswith("~"):
        whole = False
    resolved: dict[str, None] = {}
    for base in list(placed) + list(moves):
        text = word if os.path.isabs(word) else os.path.join(base, word)
        if os.path.isdir(text):
            resolved.setdefault(os.path.abspath(text), None)
    for one in resolved:
        if one not in moves:
            moves.append(one)
    return moves, whole


def _brace_groups_as_star(text: str) -> str:
    """ORCH-864 (P1): the word for the widened placements with every balanced
    brace group read as the character ``*`` — a group holds no glob character
    of its own and the :mod:`glob` module does not expand it, and reading it
    so over-reads: every directory the group can name is among the hits. An
    unmatched brace stays as it is."""
    while True:
        start = text.find("{")
        if start < 0:
            return text
        depth = 0
        for index in range(start, len(text)):
            if text[index] == "{":
                depth += 1
            elif text[index] == "}":
                depth -= 1
                if depth == 0:
                    text = text[:start] + "*" + text[index + 1:]
                    break
        else:
            return text


def _widened_patterns(word):
    """ORCH-864 (P1, P3): the spelling a move's word takes for the widened
    candidate placements, or ``None`` when the word adds none. A word that
    holds a glob character — read as the segment holds it, quoted or not, as
    the read targets' reader reads it — or a brace group, which holds no glob
    character of its own and which the :mod:`glob` module does not expand,
    takes the widened reading; a word a substitution, a variable or a leading
    tilde opens is the base's not-whole already and adds none. Held by
    tests/unit/test_co_final_product_506_round.py."""
    if not word or "$" in word or "`" in word or word.startswith("~"):
        return None
    text = _brace_groups_as_star(word)
    if not any(mark in text for mark in reads._GLOB_MARKS):
        return None
    return text


def _widened_variants(word):
    """ORCH-864 (W4) and the round of ORCH-2662: the spellings a move's word
    takes for the widened candidate placements — :func:`_widened_patterns`'s
    reading first and, where stars begin path parts, that reading with the
    dot laid before every set of those parts: the sets of one part in the
    parts' order, then the larger sets (the round's (Q1)). The :mod:`glob`
    module reads a star at a part's start over the visible names alone, so a
    hidden directory a part names is among the hits only where that part is
    spelled under its dot. The base's own spellings stand at the head for a
    word of any number of parts, and the cap ``_BRACE_CAP`` bounds only the
    larger sets the cure adds; nothing
    else of the expansion moves; empty when the word adds no widened reading.
    Held by tests/unit/test_co_final_product_506_round.py and
    tests/unit/test_co_final_product_528_round.py."""
    single = _widened_patterns(word)
    if single is None:
        return ()
    variants = [single]
    for dotted in _dotted_spellings(single):
        if len(variants) >= _BRACE_CAP:
            break
        variants.append(dotted)
    if len(variants) >= _BRACE_CAP:
        variants.extend(
            dotted
            for pieces in [single.split("/")]
            for index, part in enumerate(pieces)
            if part.startswith("*")
            for dotted in ["/".join(pieces[:index] + ["." + part]
                                     + pieces[index + 1:])]
            if dotted not in variants
        )
    return tuple(variants)


def _dotted_spellings(single):
    """ORCH-2662 (Q1): the readings of :func:`_widened_patterns`'s spelling
    with the dot laid before every set of the path parts that begin with a
    star — the sets of one part first, in the parts' order, then the larger
    sets. A generator; its callers bound how much of it they read."""
    parts = single.split("/")
    starred = [index for index, part in enumerate(parts) if part.startswith("*")]
    for size in range(1, len(starred) + 1):
        for chosen in itertools.combinations(starred, size):
            dotted = list(parts)
            for index in chosen:
                dotted[index] = "." + dotted[index]
            yield "/".join(dotted)


def _widened_spellings_cut(word):
    """ORCH-2662 (Q2): whether the word's spellings number more than
    ``_BRACE_CAP`` — a word whose sets number more is not spelled short in
    silence: the walk reads its move as one it could not measure, and the
    read wall refuses what it cannot judge behind the move."""
    single = _widened_patterns(word)
    if single is None:
        return False
    count = 1
    for _ in _dotted_spellings(single):
        count += 1
        if count > _BRACE_CAP:
            return True
    return False


def _cd_move_word(args):
    """ORCH-2707: the word a ``cd`` is moved by, for the widened walk alone —
    the shell reader's own rule read again, as :mod:`vsdd.hooks.shell` reads
    it twice (``_cd_target`` and ``_moves_are_literal``): a word that begins
    with a dash and is longer than one character is an option, the two dashes
    end the options, the next word is the word, and no word left is no
    word."""
    end_of_options = False
    for word in args:
        if not end_of_options and word == "--":
            end_of_options = True
            continue
        if not end_of_options and word.startswith("-") and len(word) > 1:
            continue  # an option; the operand comes later
        return word
    return ""


def _move_words(segment):
    """The words the widened walk reads for a move's segment, the union of
    the pass of ORCH-2707 (co-final-product-528-r2, ruling (P1)): none where
    the segment is no move; a ``pushd``'s or a ``popd``'s first argument, as
    the base reads it; a ``cd``'s first argument, as the base reads it, and
    behind it, where it is another word, the word past the option words by
    :func:`_cd_move_word` — the widened places are the union of the two
    readings, the base's first and in the base's order, and where both are
    one word it is one reading."""
    if segment.program not in _MOVE_BUILTINS:
        return ()
    first = segment.args[0] if segment.args else ""
    if segment.program == "cd":
        past = _cd_move_word(segment.args)
        if past != first:
            return (first, past)
    return (first,)


def _walked_wide(segments, placed=(), moves=(), whole=True):
    """The walk of :func:`_walked`, widened for the read wall's own judgment
    (ORCH-864, the one rule's R1): yields ``(segment, candidates, unplaced,
    whole, wide, wide_whole, cut)``. ``candidates``, ``unplaced`` and
    ``whole`` are the base walk's own, byte for byte, which is what the
    holdout's git wall is handed (P2). ``wide`` is the segment's candidate
    placements — the base's, in their order, with the widened state behind
    them. The widened walk keeps ONE state from the first segment to the
    last, over the segments of every inner level in the order the base walk
    yields them: the directories the moves of an inner level name stay in
    the widened state for the segments of the outer level behind it, and a
    segment the reader places inside an inner level ends ``cut`` and
    ``wide_whole`` for the outer segments behind it as well. At every move
    (``cd`` and ``pushd``; ``popd`` and ``cd -`` add nothing) the word is
    resolved at every place the walk holds then, the base's and the
    widened — a literal word as :func:`_move_targets` resolves it (joined to
    each place, a directory that exists), a word that holds a glob
    character or a brace group expanded as :func:`_widened_variants` spells
    it (the glob module, sorted, at most ``reads._MAX_EXPANDED``) — and
    every directory so named joins the widened state, which only grows. For
    a ``cd`` the walk reads BOTH words — the first argument, as on the base,
    and, where it is another word, the word past the option words by the
    reader's own rule read again (:func:`_cd_move_word`, ORCH-2707), the
    widened places the union of the two readings, the base's first and in
    the base's order (:func:`_move_words`); a word
    whose spellings ``_BRACE_CAP`` would exceed is read as one the walk
    could not measure, as a move whose hits the cap cut is (ORCH-2662).
    ``wide_whole`` is false where the base's ``whole`` is, and from a move
    whose hits the cap cut or whose expansion raised until the reader places
    a segment again — set and reset where ``cut`` is — as R2 reads it;
    ``cut`` says where the widened walk could not measure — the cap cut a
    move's hits or its expansion raised — for a segment the reader could not
    place, and for no other, and it lasts until the reader places a segment
    again: the read wall refuses on that value what it cannot judge behind
    the move (the finding's (P2)). The widened candidates are never fewer
    than the base's. Held by
    tests/unit/test_co_final_product_506_round.py."""
    places: list[str] = [one for one in placed if one]
    wide_places: list[str] = []
    cut = False
    wide_whole = True
    for segment, candidates, unplaced, whole_now in _walked(segments, placed, moves, whole):
        if segment.where:
            wide_whole = True
            cut = False
            if segment.where not in places:
                places.append(segment.where)
        for word in _move_words(segment):
            if _widened_spellings_cut(word):
                wide_whole = False
                cut = True
            grounds: dict[str, None] = {}
            for one in tuple(places) + tuple(wide_places):
                if one:
                    grounds.setdefault(one, None)
            for variant in _widened_variants(word):
                for base in grounds:
                    spelling = variant if os.path.isabs(variant) else os.path.join(base, variant)
                    try:
                        hits = _glob.glob(spelling)
                    except Exception:
                        cut = True
                        wide_whole = False
                        continue
                    if len(hits) > reads._MAX_EXPANDED:
                        wide_whole = False
                        cut = True
                    for hit in sorted(hits)[:reads._MAX_EXPANDED]:
                        if os.path.isdir(hit):
                            one = os.path.abspath(hit)
                            if one not in wide_places:
                                wide_places.append(one)
            if word and not _widened_variants(word):
                for base in grounds:
                    text = word if os.path.isabs(word) else os.path.join(base, word)
                    if os.path.isdir(text):
                        one = os.path.abspath(text)
                        if one not in wide_places:
                            wide_places.append(one)
        wide: tuple[str, ...] = tuple(candidates)
        if unplaced and wide_places:
            seen: dict[str, None] = {}
            for one in tuple(candidates) + tuple(wide_places):
                if one:
                    seen.setdefault(one, None)
            wide = tuple(seen)
        yield segment, candidates, unplaced, whole_now, wide, whole_now and wide_whole, cut and unplaced


def _unreadable_strings(ctx, row, command, classes) -> Block | None:
    """ORCH-45 (b), narrowed by R3 of the one rule (fix-walls-rule-C2-1): a
    shell string the parse could not enter — an ``exec``, a ``for`` header, a
    substitution, an unread string of the grammar's other kinds. For a row
    that denies a product class the string is cut into simple commands and
    each is read as the reader reads a segment: refused when one is a move
    or a recursive walk, never by a word list of the rule's (``xargs -r`` is
    not ``grep -r``). For a row that denies no product class the string is
    refused only when its words name the state directory or can reach a walled
    worktree through its home (findings fix-walls-rule-r2-C2-1,
    fix-walls-rule-r3-C1-1); the rest passes the
    written limit, its reads unjudged except a denied class's own path prefix
    typed whole (the raw-text mention)."""
    product_row = reads.denies_product(_joined_row(ctx, row), classes)
    walked = _walked(command.segments)
    if product_row:
        for segment, _candidates, _unplaced, _whole in walked:
            if not (segment.opaque and segment.inner is None and segment.text):
                continue
            if _string_reader_refused(segment):
                return _block(
                    "class_denied",
                    "the shell string cannot be read, and it holds a move or "
                    "a recursive search: what it reads cannot be judged.",
                    "Write the reads out in commands of their own.",
                )
            if _unread_text_refuses(segment, 0) == "deep":
                return _block(
                    "class_denied",
                    "the command nests substitutions or shell strings deeper "
                    "than the wall reads: what the innermost reads cannot be "
                    "judged.",
                    "Write the reads out in commands of their own.",
                )
        return None
    root = _project_root(ctx)
    homes: dict[str, set[str]] = {}
    for walled, _ident in _walled(ctx, row):
        prefix = _walled_prefix(walled.parent, root)
        if prefix:
            homes.setdefault(prefix, set()).add(walled.name.lower())
    if not homes and root is None:
        return None
    homes_abs: dict[str, set[str]] = {}
    for prefix, names in homes.items():
        if os.path.isabs(prefix) or root is None:
            home = prefix
        else:
            home = os.path.normpath(os.path.join(str(root), prefix))
        homes_abs[home] = names
    for segment, candidates, unplaced, _whole in walked:
        if not (segment.opaque and segment.inner is None and segment.text):
            continue
        words = {word.lower() for word in re.findall(r"[A-Za-z0-9_.\-]+", segment.text)}
        named_state = ".factory" in words
        placements = tuple(candidates) if unplaced else (segment.where,)
        if not placements:
            placements = (segment.where or "",)
        # finding fix-walls-rule-r3-C2-2 (a): every placement is judged at
        # the spelling the payload gives and at its real path, so a working
        # directory spelled through a symbolic link to the project is judged
        # as any other
        spellings: list[str] = []
        for where in placements:
            spellings.append(where)
            if where:
                real_where = os.path.realpath(where)
                if real_where != where:
                    spellings.append(real_where)
        placements = tuple(spellings)
        named_home = any(
            _home_reached_by_words(segment.text, placements, home, names, root)
            for home, names in homes_abs.items()
        )
        if named_state or named_home:
            return _block(
                "class_denied",
                "the shell string cannot be read, and it names the state "
                "directory or can reach a walled worktree through its home: "
                "what it reads cannot be judged.",
                "Write the reads out in commands of their own.",
            )
    return None


#: The characters an opaque string's text is cut at beside blank space: the
#: metacharacters of the shell's grammar, which no word holds.
_OPAQUE_CUTS = " \t\n;|&<>()"


def _opaque_words(text: str) -> list[tuple[str, str]]:
    """The shell words of an opaque string's text, each a ``(word, marks)``
    pair: quotes and backslashes removed — the reading of hooks/shell.py's
    tokenizer, which file the round fix-walls-paths owns — and ``marks``, one
    character per character of the word: ``q`` where the quotes or an escape
    hid it, a character that globs nothing, ``.`` where the character stands
    bare (finding fix-walls-rule-r3-C1-1). An expansion character keeps its
    own judgment beside the marks: ``$`` and a backtick count quoted or
    not."""
    words: list[tuple[str, str]] = []
    parts: list[str] = []
    marks: list[str] = []

    def flush():
        if parts:
            words.append(("".join(parts), "".join(marks)))
            parts.clear()
            marks.clear()

    index, size = 0, len(text)
    while index < size:
        char = text[index]
        if char in _OPAQUE_CUTS:
            flush()
            index += 1
            continue
        if char == "'":
            end = text.find("'", index + 1)
            end = size if end < 0 else end
            span = text[index + 1 : end]
            parts.append(span)
            marks.append("q" * len(span))
            index = end + 1
            continue
        if char == '"':
            index += 1
            while index < size and text[index] != '"':
                if text[index] == "\\" and index + 1 < size and text[index + 1] in '"\\$`':
                    parts.append(text[index + 1])
                    marks.append("q")
                    index += 2
                    continue
                parts.append(text[index])
                marks.append("q")
                index += 1
            index += 1
            continue
        if char == "\\":
            if index + 1 < size:
                following = text[index + 1]
                if following == "\n":  # line continuation joins the words
                    index += 2
                    continue
                parts.append(following)
                marks.append("q")
                index += 2
                continue
            index += 1
            continue
        parts.append(char)
        marks.append(".")
        index += 1
    flush()
    return words


def _home_reached_by_words(
    text: str, placements, home: str, names: set[str], root
) -> bool:
    """Whether any shell word of the opaque ``text`` can reach a walled
    worktree through its home — the one reading of finding
    fix-walls-rule-r3-C1-1, every word judged as the shell resolves it:
    quotes and backslashes removed, joined at every candidate placement the
    walk gives and normalized with :func:`os.path.normpath`, lexical. A word
    is counted when it names the home and climbs over ``..`` after it, when
    it resolves to the home itself, or when it resolves below the home and
    its first part below the home is a walled worktree's own name, or holds
    an unquoted glob that matches one of ``names``, or holds an expansion
    (``$`` or a backtick, quoted or not). A first part that is a literal name
    no walled worktree bears — a story worktree's own path, under the same
    home — is an ordinary path and is not counted."""
    for word, marks in _opaque_words(text):
        expansions = _expand_word(word, marks)
        if expansions is None:
            # finding fix-walls-rule-r3-C2-2 (b): braces that cannot be read
            # count, fail closed
            return True
        for expanded, expanded_marks in expansions:
            pieces: list[tuple[str, str]] = []
            start = 0
            for piece in expanded.split("/"):
                pieces.append((piece, expanded_marks[start : start + len(piece)]))
                start += len(piece) + 1
            for placement in placements:
                if _word_reaches(pieces, placement, home, names, root):
                    return True
    return False


def _expand_word(word: str, marks: str) -> list[tuple[str, str]] | None:
    """The brace expansions of one shell word with the marks carried: each
    alternative keeps the marks of the characters between the braces, so a
    quoted character stays quoted through the expansion (finding
    fix-walls-rule-r3-C2-2, part b). The braces expand as the shell expands
    them: a group whose braces or commas are quoted does not expand, and a
    brace without its pair is literal text, not an unread word (finding
    fix-walls-rule-r4-C1-1). ``None`` only when the expansions pass the
    cap, read as :func:`_expand_braces` reads them."""
    groups: list[list[tuple[str, str]]] = [list(zip(word, marks))]
    while True:
        outgoing: list[list[tuple[str, str]]] = []
        changed = False
        for group in groups:
            span = _group_span(group)
            if span is None:
                outgoing.append(group)
                continue
            opener, close = span
            if opener < 0:
                # a brace without its pair, a quoted brace or a quoted
                # comma: the shell reads literal text (finding
                # fix-walls-rule-r4-C1-1)
                outgoing.append(group)
                continue
            for option in _brace_alternatives(group[opener + 1 : close]):
                outgoing.append(group[:opener] + option + group[close + 1 :])
            changed = True
        groups = outgoing
        if not changed:
            return [
                (
                    "".join(char for char, _mark in group),
                    "".join(mark for _char, mark in group),
                )
                for group in groups
            ]
        if len(groups) > _BRACE_CAP:
            return None


def _group_span(group):
    """The span of the next brace group to expand in one marked word: a
    ``(opener, close)`` pair of character indexes for a group the shell
    expands — both braces unquoted, every comma between them unquoted —
    ``(-1, -1)`` for a word that holds a brace but no group the shell would
    expand (a brace without its pair, a quoted brace, a quoted comma, each
    literal text, finding fix-walls-rule-r4-C1-1), and ``None`` for a word
    that holds no brace character at all."""
    if not any(pair[0] in "{}" for pair in group):
        return None
    close = -1
    for index, (char, mark) in enumerate(group):
        if char == "}" and mark != "q":
            close = index
            break
    opener = -1
    if close >= 0:
        for index in range(close - 1, -1, -1):
            if group[index][0] == "{" and group[index][1] != "q":
                opener = index
                break
    if close < 0 or opener < 0 or any(
        pair[0] == "," and pair[1] == "q" for pair in group[opener + 1 : close]
    ):
        return (-1, -1)
    return opener, close


def _brace_alternatives(group: list[tuple[str, str]]) -> list[list[tuple[str, str]]]:
    """The comma alternatives of one brace group's characters, the commas the
    cuts — the reading of :func:`_expand_braces`'s split."""
    options: list[list[tuple[str, str]]] = [[]]
    for pair in group:
        if pair[0] == ",":
            options.append([])
        else:
            options[-1].append(pair)
    return options


def _climb_after_home_counts(pieces, index, base, lowered_home: str, names) -> bool:
    """The landing judgment of a word that passes through the home and
    climbs out of it over ``..`` (finding fix-walls-rule-r3-C2-1): the whole
    word, normalized at the placement, is counted when it is the home
    itself, an ancestor of the home, or a path below the home that reaches a
    walled worktree by :func:`_parts_reach`; a landing off the home —
    ``../../README.md`` from a story worktree — counts nothing here, for the
    later prefixes of the walk read it. A piece between the home and the
    word's last ``..`` that holds ``$`` or a backtick counts the word
    without a landing: the normalization folds the expansion into one
    component, and the value it stands for may hold slashes (finding
    fix-walls-rule-r4-C1-2)."""
    climbs = [slot for slot, piece in enumerate(pieces) if piece[0] == ".."]
    if any(
        _expansion_part(piece)
        for piece, _marks in pieces[index : climbs[-1]]
    ):
        return True
    whole = os.path.normpath(
        os.path.join(base, "/".join(piece for piece, _marks in pieces))
    ).lower()
    if whole == "/" or whole == lowered_home or lowered_home.startswith(whole + "/"):
        return True
    if not whole.startswith(lowered_home + "/"):
        return False
    below = whole.split("/")[len(lowered_home.split("/")) :]
    return _parts_reach(below, names)


def _expansion_part(part: str) -> bool:
    """Whether a path part holds an expansion — ``$`` or a backtick, quoted
    or not. The one expansion reading of the rule, shared by the landing
    judgment and the climb (findings fix-walls-rule-r4-C1-2,
    fix-walls-rule-r4-C1-3)."""
    return "$" in part or "`" in part


def _parts_reach(parts, names) -> bool:
    """The mark-less judgment of the parts below the home, the reading the
    suffix walk gives a word's own parts: a first part that is a walled
    worktree's name, holds an expansion or holds a glob matching one counts;
    a literal name no walled worktree bears is an ordinary path."""
    for part in parts:
        if part in ("", "."):
            continue
        lowered = part.lower()
        if lowered in names or _expansion_part(part):
            return True
        if any(char in "*?[" for char in lowered) and any(
            fnmatch.fnmatch(name, lowered) for name in names
        ):
            return True
        break
    return False


def _word_reaches(pieces, placement: str, home: str, names: set[str], root) -> bool:
    """Whether one word's parts reach ``home`` or a walled worktree below it
    at the one placement, by the prefix walk of
    :func:`_home_reached_by_words`."""
    base = placement or ""
    if not os.path.isabs(base):
        base = str(root) if root is not None else "."
    lowered_home = home.lower()
    count = len(pieces)
    for index in range(count + 1):
        prefix = "/".join(piece for piece, _marks in pieces[:index])
        if os.path.normpath(os.path.join(base, prefix)).lower() != lowered_home:
            continue
        if index == count:
            return True
        if any(piece == ".." for piece, _marks in pieces[index:]):
            if _climb_after_home_counts(pieces, index, base, lowered_home, names):
                return True
            continue
        for piece, piece_marks in pieces[index:]:
            if piece in ("", "."):
                continue
            lowered = piece.lower()
            if lowered in names or "$" in piece or "`" in piece:
                return True
            if any(
                char in "*?["
                for char, mark in zip(piece, piece_marks)
                if mark != "q"
            ) and any(fnmatch.fnmatch(name, lowered) for name in names):
                return True
            break
    return False


def _string_reader_refused(segment) -> bool:
    """Whether an unread shell string holds a move or a recursive walk
    (finding fix-walls-rule-C2-1, R3): the string's text is cut into simple
    commands — at ``;``, ``|``, ``&&``, ``||`` and a newline, and at the
    reserved words ``do``, ``then``, ``else`` and ``done`` — and each is
    read as the reader reads a segment, a wrapper by its own options; the
    refusal is one simple command that is a move or that the reader's one
    recursive predicate holds for. No word list of the rule's stands in
    between: ``xargs -r`` is not ``grep -r``, and ``sort -rn`` or
    ``ls -lrt`` beside a grep walks nothing. Since ORCH-2778 the walk reads
    in turn the substitution spans of the segment's own words, assignment
    values and redirect targets, and the text of every unread interior
    their parse hands back, to the bound of :data:`_UNREAD_SPAN_DEPTH`."""
    return _unread_text_refuses(segment, 0) == "move"


def _unread_text_refuses(segment, standing: int) -> str:
    """The verdict on a text nobody read, at its depth ``standing``
    (ORCH-2778, the read wall's cure of ORCH-2673): ``"move"`` when the
    text, the substitution spans of the segment's own words, assignment
    values and redirect targets, or an unread interior's text read in turn
    holds a move or a recursive walk; ``"deep"`` when an interior would
    stand deeper than :data:`_UNREAD_SPAN_DEPTH` and is left unread; and
    ``""`` otherwise. A span of the segment's words stands at the
    segment's own depth; a text read in turn stands one depth below the
    text it was cut from; a text that reads again as the text it was cut
    from — the reader hands a piece back as one unread segment whose text
    is the piece, its blanks retyped (a for header, an exec, a function
    body, a span that does not close) — is not read again and refuses
    nothing; a piece whose quotes the parse dissolved reads as a new text,
    the cuts its closing quotes had hidden now standing bare."""
    def _the_text_returns(the_text, from_text) -> bool:
        return the_text.split() == from_text.split()

    def _spans_of(seg) -> list[str]:
        words = [seg.program, *(value for _name, value in seg.assignments),
                 *seg.args]
        words.extend(one.target for one in seg.redirects)
        return [span for word in words if word
                for span in shell.spans(word) if span.strip()]

    verdict = ""
    for piece in _string_pieces(segment.text):
        parsed = shell.parse(piece, segment.where)
        for sub in parsed.segments:
            stack = [sub]
            while stack:
                one = stack.pop()
                if one.program in _STRING_MOVES:
                    return "move"
                if _reader_is_recursive(one):
                    return "move"
                if one.inner:
                    stack.extend(one.inner)
                    continue
                if not (one.opaque and one.text):
                    continue
                deeper = standing + 1
                if deeper > _UNREAD_SPAN_DEPTH:
                    if not _the_text_returns(one.text, piece) or _spans_of(one):
                        verdict = "deep"
                    continue
                if not _the_text_returns(one.text, piece):
                    answer = _unread_text_refuses(one, deeper)
                    if answer == "move":
                        return "move"
                    if answer == "deep":
                        verdict = "deep"
                for span in _spans_of(one):
                    answer = _unread_text_refuses(
                        shell.Segment(text=span, joiner="", assignments=(),
                                      program="", args=(), redirects=(),
                                      where=one.where, opaque=True), deeper)
                    if answer == "move":
                        return "move"
                    if answer == "deep":
                        verdict = "deep"
    for span in _spans_of(segment):
        answer = _unread_text_refuses(
            shell.Segment(text=span, joiner="", assignments=(),
                          program="", args=(), redirects=(),
                          where=segment.where, opaque=True), standing)
        if answer == "move":
            return "move"
        if answer == "deep":
            verdict = "deep"
    return verdict


def _string_pieces(text: str) -> tuple[str, ...]:
    """The simple commands an opaque string's text cuts into, at ``;``,
    ``|``, ``&&``, ``||`` and a newline, and at the reserved words ``do``,
    ``then``, ``else`` and ``done``; a quoted span is kept whole."""
    pieces: list[str] = []
    current: list[str] = []
    quote = ""

    def flush() -> None:
        piece = "".join(current).strip()
        if piece:
            pieces.append(piece)
        current.clear()

    index = 0
    count = len(text)
    while index < count:
        char = text[index]
        if quote:
            current.append(char)
            if quote == "\"" and char == "\\" and index + 1 < count:
                current.append(text[index + 1])
                index += 2
                continue
            if char == quote:
                quote = ""
            index += 1
            continue
        if char in "'\"":
            quote = char
            current.append(char)
            index += 1
            continue
        if char in ";|&\n":
            flush()
            index += 1
            continue
        if char.isspace():
            word = "".join(current).strip().lower()
            if word in _STRING_CUT_WORDS:
                current.clear()
            else:
                current.append(" ")
            index += 1
            continue
        current.append(char)
        index += 1
    flush()
    return tuple(pieces)


def _walk_reads_excludes(segment) -> bool:
    """Whether the recursive program reads ``.git/info/exclude`` as it walks
    (finding ORCH-36): ``rg`` does, without ``--unrestricted``, a word of the
    ``--no-ignore`` family, a short cluster holding ``u``, or a whitelist
    glob — a ``-g``/``--glob``/``--iglob`` word, attachment or cluster
    member whose value is not an ignoring glob, one beginning with ``!``
    (a ``--no-ignore`` word, a ``u`` cluster or a glob overrides the ignore
    files, the exclusion among them); ``grep -r``, ``find``, ``ls -R``,
    ``du`` and ``tree`` read no ignore file, so the exclusion is no
    allowance for them and a root above a hidden directory is refused
    whatever the line says."""
    program = os.path.basename(segment.program) if segment.program else ""
    if program != "rg":
        return False
    args = list(segment.args)
    for index, arg in enumerate(args):
        if arg.startswith("--"):
            if arg == "--unrestricted" or arg.startswith("--no-ignore"):
                return False
            if arg == "--glob" or arg == "--iglob":
                if not _ignoring_glob(args[index + 1:index + 2]):
                    return False
            elif arg.startswith("--glob=") or arg.startswith("--iglob="):
                if not _ignoring_glob([arg.split("=", 1)[1]]):
                    return False
        elif arg.startswith("-") and len(arg) > 1:
            # a short cluster, read the way rg parses it: a flag letter
            # stands alone (u among them); a value-taking letter takes the
            # rest of the cluster, or the next word, as its value
            for position, letter in enumerate(arg[1:]):
                if letter in _RG_VALUE_SHORTS:
                    value = arg[position + 2:]
                    if not value:
                        value = args[index + 1] if index + 1 < len(args) else ""
                    if letter == "g" and not _ignoring_glob([value]):
                        return False
                    break
                if letter == "u":
                    return False
    return True


def _ignoring_glob(values) -> bool:
    """Whether the one value of a ``-g``/``--glob``/``--iglob`` word begins
    with ``!``: an ignoring glob, which excludes and so may keep the
    credit."""
    if not values:
        return False
    return values[0].startswith("!")


def _root_judged(ctx, row, root_text: str) -> bool:
    """Whether a recursive root is judged for every row (findings ORCH-52
    part (1), fix-walls-rule-C1-1): at or below the state directory, or at
    or below the parent of a walled spike's kept worktree — where the page
    holds every row to the same answer."""
    root = _project_root(ctx)
    if root is None:
        return False
    candidate = Path(os.path.abspath(root_text))
    if _same_or_below(candidate, root / ".factory"):
        return True
    for walled_root, _ident in _walled(ctx, row):
        if _same_or_below(candidate, walled_root.parent):
            return True
    return False


def _recursive_root(ctx, row, root_text: str, reads_excludes: bool = True) -> Block | None:
    """One recursive root judged as D5 judges E (D13) — the same judgment of
    E as a search root gets, product half and state half alike (finding
    WR-walls-read-2). The rest is empty: a recursive root names the walked
    directory itself. Whether the walking program reads the ignore file is
    the caller's reading (finding ORCH-36)."""
    if not root_text:
        return None
    evaluate = Path(os.path.abspath(root_text))
    return _search_judged(ctx, row, (evaluate,), "", "Bash", reads_excludes=reads_excludes)


def _product_ancestry(ctx, row, evaluate: Path, root: Path) -> bool:
    """Whether ``evaluate`` is on one line of ancestry with
    ``<worktree root>/<prefix>`` of a configured glob of a denied product
    class (D5): the containing worktree is looked up at the root's own
    spelling of the search root, read by identity (finding
    fix-walls-identity-C1-2), and, no worktree containing it, at every
    worktree root under ``.worktrees`` the search reaches — an unreadable
    listing refusing (finding fix-walls-identity-C1-3)."""
    classes = tables().classes
    project = ctx.project
    if project is None:
        return False
    from ..project import classify_worktree, containing_worktree

    parts = _resolved_parts(evaluate, root)
    located = root.joinpath(*parts) if parts is not None else evaluate
    worktree = containing_worktree(located, root=root)
    if worktree is not None:
        bases = [Path(os.path.realpath(worktree.path))]
    else:
        bases = [root]
        anchor = root / ".worktrees"
        try:
            names = sorted(os.listdir(anchor))
        except FileNotFoundError:
            names = []
        except OSError:
            return True
        for name in names:
            kind = classify_worktree(name)
            if kind is None:
                continue
            holder = anchor / name
            bases.append(holder)
            if kind.kind != "integration":
                continue
            try:
                bases.extend(
                    holder / repo
                    for repo in sorted(os.listdir(holder))
                    if not repo.startswith(".")
                )
            except FileNotFoundError:
                pass
            except OSError:
                return True
    config = getattr(project, "config", None)
    for base in bases:
        for name in _deny_list(ctx, row):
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
                # only the absence of the configured globs is the measured
                # miss; any other fault leaves as rule_error (finding
                # WR-walls-read-11)
                globs = None
            if not isinstance(globs, list):
                continue
            for glob in globs:
                stem = reads.glob_stem(str(glob))
                if not stem:
                    continue
                candidate = base.joinpath(*stem.split("/"))
                if _same_or_below(candidate, evaluate) or _same_or_below(
                    evaluate, candidate
                ):
                    return True
    return False


def _mention_pairings(ctx, row, classes) -> list[tuple[str, str, tuple[str, ...]]]:
    """The (class, prefix, allowed-nested-prefixes) triplets of B2."""
    pairings = []
    allow = _allow_list(row)
    for name in _deny_list(ctx, row):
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


#: The body refusal's own preamble (the ruling (W1) of the pass
#: co-final-product-334-r2; findings co-final-product-334-C2-1 and
#: ORCH-1785): the sentence names what is refused and a step every caller
#: can take, and the class's own route — the fix ::_class_block gives —
#: follows it unchanged.
_BODY_NOTE = (
    "A path of a denied class typed in a here-document's body is refused "
    "whatever reads the body, as it is in an argument: leave the path out "
    "of the text, or write the note with the Write tool where your writes "
    "are allowed."
)

#: The ops whose redirect opens a here-document: a here-string's ``<<<``
#: feeds one word and opens nothing.
_HEREDOC_OPS = ("<<", "<<-")

#: Marks a context cache that holds no body hit under a key yet. State of
#: this module, never a hit, a block or a verdict.
_UNSCANNED = object()

#: An opener as it is typed in the command's own text: ``<<`` or ``<<-``,
#: blanks, then the delimiter as a word — quoted whole (``<<'EOF'``,
#: ``<< "EOF"``), quoted in parts (``<<E'OF'``), backslash-escaped
#: (``<<\\EOF``) or bare — the quotes and the dash stand in the text alone,
#: the parse's redirect target keeps neither. A ``<<`` that stands behind
#: another ``<`` — the here-string's ``<<<`` — is no opener, and a ``<<``
#: inside quotes opens nothing.
_OPENER = re.compile("(?<!<)<<(-?)[ \\t]*((?:'[^'\\n]*'|\"[^\"\\n]*\"|\\\\[^\\n]|[^\\s'\";|&<>()`\\\\])+)")


def _unquote(token: str) -> str:
    """The delimiter a token spells with its quoting removed: the quotes and
    the backslashes stand in the text alone (the cut's ``\\EOF`` and the
    parse's ``EOF`` are one delimiter, as are ``E'OF'`` and ``EOF``)."""
    out = []
    index = 0
    while index < len(token):
        ch = token[index]
        if ch == "\\":
            index += 1
            if index < len(token):
                out.append(token[index])
            index += 1
        elif ch in "'\"":
            index += 1
        else:
            out.append(ch)
            index += 1
    return "".join(out)


def _outside_quotes(text: str) -> list:
    """Per position of ``text``, whether the reader stands outside quotes
    there: a ``<<`` inside quotes (``echo "<<-EOF"``) opens nothing."""
    flags = [True] * len(text)
    single = double = False
    index = 0
    while index < len(text):
        ch = text[index]
        if single:
            if ch == "'":
                single = False
            else:
                flags[index] = False
        elif double:
            flags[index] = False
            if ch == "\\":
                index += 1
                if index < len(flags):
                    flags[index] = False
            elif ch == '"':
                double = False
        else:
            if ch == "'":
                single = True
            elif ch == '"':
                double = True
            elif ch == "\\":
                index += 1
                if index < len(flags):
                    flags[index] = False
        index += 1
    return flags


def _typed_spans(text: str) -> list:
    """The command's openers as typed, in the order the reader meets them in
    its own text: ``(position, spelling, delimiter)`` triples, the delimiter
    with its quoting removed. A ``<<`` inside quotes and the here-string's
    ``<<<`` open nothing."""
    flags = _outside_quotes(text)
    found = []
    for match in _OPENER.finditer(text):
        start = match.start()
        if not (flags[start] and flags[start + 1]):
            continue
        found.append((start, match.group(0), _unquote(match.group(2))))
    return found


@functools.lru_cache(maxsize=64)
def _cleaned_text(text: str) -> str:
    """The command's text with every here-document body cut out, paid once a
    command: the openers keep their places and spellings, the bodies' own
    words are gone from the reader's ordering."""
    return shell._cut_heredocs(text)[0]


def _body_hit_line(body: str, pairings) -> str:
    """The body's own line where the B2 mention stands: the Why names the
    line as the caller typed it, not the whole body."""
    for line in body.splitlines():
        if _mention_hit(line, pairings) is not None:
            return line
    return body


def _split_body_line(body: str, pairings) -> str:
    """The body's own typed line where the joined body's mention begins: an
    unquoted body is read as sh hands it on, with every backslash-newline
    pair removed, and the Why shows the line as the caller typed it, where
    the path begins (the ruling (Z5) of the pass
    co-final-product-334-r3). The loop always answers: the caller found the
    mention in the body joined exactly as the first ``rest`` joins it, and
    the tail of the greatest index whose ``rest`` hits is the next ``rest``,
    so a line is returned before the walk runs out — the body whole is
    answered only for a body with no lines at all (finding
    co-final-product-334-r3-C1-3)."""
    lines = body.splitlines()
    for index, line in enumerate(lines):
        rest = "\n".join(lines[index:]).replace("\\\n", "")
        if _mention_hit(rest, pairings) is None:
            continue
        tail = "\n".join(lines[index + 1:]).replace("\\\n", "")
        if tail and _mention_hit(tail, pairings) is not None:
            continue
        return line
    return body


@functools.lru_cache(maxsize=64)
def _heredoc_bodies(text: str) -> tuple[tuple[str, str, bool], ...]:
    """The here-document bodies of a whole command text, as the reader's own
    lexer cuts them out: ``(delimiter, body, quoted)`` triples in order of
    appearance, at every depth the reader's scan reaches (a body inside a
    substitution, a subshell or a compound's closer stands in the raw text
    its opener stands in). B2 reads every body of the command, as it reads
    the segment's own text (finding ORCH-1687): the parse hangs a body on a
    segment only where the reader is a shell, and here the path was typed by
    the caller whoever the body's reader is. The reading is paid once a
    command, not once a segment: the cache keys on the whole text, and the
    scan of the bodies for the row's pairings is paid once a command too,
    beside the cut (:func:`_command_body_hit`)."""
    if "<<" not in text:
        return ()
    return tuple(shell._cut_heredocs(text)[1])


def _body_hit(text: str, pairings):
    """The first of the command's bodies that carries a B2 mention, as
    ``(index, delimiter, class, line)`` — the body's place among the
    command's bodies, its delimiter, the class of the mention and the body's
    own line where it stands — or ``None``. Where the cut marks the body's
    delimiter unquoted, the body is first read with every backslash-newline
    pair removed, as sh hands an unquoted body on, and the body as typed is
    read behind it; nothing else of an unquoted body is expanded (the
    ruling (Z5) of the pass co-final-product-334-r3; the joined body first,
    so the refusal names the class the argument's spelling answers for
    ORCH-2117). The join is skipped too where the cut's delimiter is
    spelled with a quote or a backslash its flag does not count
    (``<<\\EOF``, ``<<E'OF'``): the shell treats both spellings as quoted
    and hands the body on unjoined (finding co-final-product-334-r3-C1-2)."""
    for index, (delimiter, body, quoted) in enumerate(_heredoc_bodies(text)):
        if quoted or _unquote(delimiter) != delimiter:
            hit = _mention_hit(body, pairings)
            if hit is not None:
                return index, delimiter, hit, _body_hit_line(body, pairings)
            continue
        joined = body.replace("\\\n", "")
        hit = _mention_hit(joined, pairings)
        if hit is not None:
            return index, delimiter, hit, _split_body_line(body, pairings)
        hit = _mention_hit(body, pairings)
        if hit is not None:
            return index, delimiter, hit, _body_hit_line(body, pairings)
    return None


def _command_body_hit(ctx, pairings):
    """The command's first body hit for these pairings, found once a command
    and kept beside the cut in the cache the call's own context carries: a
    command of n segments has its bodies scanned once, not once a segment.
    No state of this module holds a hit, a block or a verdict; the cache
    holds this call's scan alone, under a key of the rule's own that holds
    the pairings."""
    text = ctx.command.text or ""
    key = ("read-walls/heredoc-body-hit", repr(tuple(pairings)), text)
    cache = getattr(ctx, "_cache", None)
    if cache is None:
        return _body_hit(text, pairings)
    hit = cache.get(key, _UNSCANNED)
    if hit is _UNSCANNED:
        hit = _body_hit(text, pairings)
        cache[key] = hit
    return hit


def _collect_openers(text: str, segments, out) -> None:
    """Every ``(segment, redirect)`` whose redirect opens a here-document,
    paired with the opener as the reader meets it in the command's own text
    and given as the walk finds them: the segment's inner segments are
    walked for the openers they carry first, and each redirect then takes
    the first opener still free that carries its delimiter (finding
    co-final-product-334-r2-C1-1). For one and the same
    delimiter the walk's order is the reader's own — a pair of the
    delimiter and a pair inside it are never both taken, so the pairs of a
    delimiter are siblings, met in the text's order — and the body's
    pairing reads the pairs of its delimiter in that order (the cut's own
    index over the pairs is not used; see :func:`_body_opener`). A segment
    found where the reader stands inside quotes pairs none of its
    redirects, for the cut reads no body there (finding
    co-final-product-334-r2-C2-1). Neither is a pair taken where the
    segment and a substitution inside it open a here-document of one and
    the same delimiter: the two readers order the bodies of that delimiter
    differently, the reader's cut against the shell, so no carrier is named
    and the Why shows the opener alone with the line (the ruling (N2) of
    the pass co-final-product-334-r3). The redirects of ``<<`` and ``<<-``
    are counted, never ``<<<`` and never a ``<<`` inside quotes; the
    delimiter is compared with its quoting removed."""
    spans = _typed_spans(text)
    quoted = _outside_quotes(text)
    used = [False] * len(spans)
    numbered: list = []
    counter = 0

    def take(target: str, floor: int):
        wanted = _unquote(target)
        for index, (position, _spelling, token) in enumerate(spans):
            if not used[index] and token == wanted:
                used[index] = True
                return position
        return None

    def inner_delimiters(group) -> set:
        """The delimiters of the here-document openers the group's segments
        and their own inner segments carry, to the parse's depth."""
        found: set = set()
        for segment in group:
            for redirect in segment.redirects:
                if redirect.op in _HEREDOC_OPS:
                    found.add(_unquote(redirect.target))
            if segment.inner:
                found |= inner_delimiters(segment.inner)
        return found

    def walk(group, floor: int, above: set) -> None:
        nonlocal counter
        for segment in group:
            stext = segment.text or ""
            at = text.find(stext, floor) if stext else floor
            if at < 0:
                at = floor
            own = {
                _unquote(redirect.target) for redirect in segment.redirects
                if redirect.op in _HEREDOC_OPS
            }
            if segment.inner:
                walk(segment.inner, at, above | own)
            hidden = stext and at < len(quoted) and not quoted[at]
            inner_openers = inner_delimiters(segment.inner or ())
            for redirect in segment.redirects:
                if redirect.op not in _HEREDOC_OPS:
                    continue
                token = _unquote(redirect.target)
                if hidden or token in above or token in inner_openers:
                    continue
                position = take(redirect.target, at)
                if position is not None:
                    numbered.append((position, counter, segment, redirect))
                    counter += 1
    walk(segments, 0, set())
    out.extend((segment, redirect) for _p, _c, segment, redirect in numbered)


def _typed_openers(text: str, delimiter: str) -> list:
    """The openers of the command's own text that carry ``delimiter``, as
    the caller typed them (``<<'EOF'``, ``<<-EOF``, ``<< "EOF"``,
    ``<<\\\\EOF``), in the order the reader meets them: a ``<<`` is looked
    for by its delimiter, never alone — an arithmetic shift, a here-string
    or a quoted word can hold one that opens nothing — and the delimiter is
    compared with its quoting removed."""
    wanted = _unquote(delimiter)
    return [
        spelling for _position, spelling, token in _typed_spans(text)
        if token == wanted
    ]


def _body_opener(ctx, index: int, delimiter: str):
    """The segment that carries the opener of the ``index``-th body of the
    command, and that opener as the caller typed it. The body is paired by
    its delimiter's place among the equal delimiters, the quoting removed on
    both sides, under the count bound: the opener is taken by its place
    among the equal delimiters only where the parse holds as many openers of
    the delimiter as the cut has bodies of it, and otherwise no segment is
    named — the shown text is the opener alone with the line (the ruling
    (Z1) of the pass co-final-product-334-r3). The cut's own index is never
    used on the pairs: the exclusion of the same delimiters drops pairs
    whose bodies the cut still counts, so an index over the pairs would name
    a later pair of the delimiter where the shell gives the body to the
    earlier one (finding co-final-product-334-r3-C1-1)."""
    text = ctx.command.text or ""
    openers: list = []
    _collect_openers(_cleaned_text(text), ctx.command.segments, openers)
    place = sum(
        1 for name, _body, _quoted in _heredoc_bodies(text)[:index]
        if _unquote(name) == _unquote(delimiter)
    )
    alike = sum(
        1 for name, _body, _quoted in _heredoc_bodies(text)
        if _unquote(name) == _unquote(delimiter)
    )
    equal = [pair for pair in openers
             if _unquote(pair[1].target) == _unquote(delimiter)]
    chosen = None
    if place < len(equal) and len(equal) == alike:
        chosen = equal[place]
    typed = _typed_openers(_cleaned_text(text), delimiter)
    if place < len(typed):
        opener = typed[place]
    else:
        opener = f"<<{delimiter}"
    return (chosen[0] if chosen is not None else None), opener


def _body_shown(ctx, index: int, delimiter: str, line: str) -> str:
    """The Why's shown text of a body hit: the text of the segment that
    carries the body's opener, that opener as the caller typed it, then the
    body's own line where the path stands."""
    segment, opener = _body_opener(ctx, index, delimiter)
    head = " ".join(
        part
        for part in ((segment.text.strip() if segment else ""), opener)
        if part.strip()
    )
    return f"{head} ... {line.strip()}"


def _mentions(ctx, row, segment, pairings) -> Block | None:
    """B2: an occurrence of a denied class's own path in the raw command
    text, without case, bounded by characters outside ``[A-Za-z0-9_.-]``, and
    not going on as a prefix of an allowed nested class. The input-redirect
    targets — the here-string body among them — are scanned beside the raw
    text, which the parse keeps apart from them (finding WR-walls-read-11);
    so is the body of every here-document of the command, which the parse
    keeps apart the same way and hangs on a segment only where the reader is
    a shell (finding ORCH-1687). The hit of the bodies for the row's
    pairings is found once and kept for the call, so a command of n segments
    has its bodies scanned once, as its cut is: the docstrings of
    :func:`_heredoc_bodies` and :func:`_command_body_hit` say what is paid
    once."""
    if not pairings:
        return None
    raw = segment.text or ""
    hit = _mention_hit(raw, pairings)
    if hit is not None:
        return _class_block(ctx, row, hit, raw.strip())
    for redirect in segment.redirects:
        if "<" not in redirect.op:
            continue
        hit = _mention_hit(redirect.target or "", pairings)
        if hit is not None:
            return _class_block(ctx, row, hit, redirect.target)
    body_hit = _command_body_hit(ctx, pairings)
    if body_hit is not None:
        index, delimiter, hit, line = body_hit
        block = _class_block(ctx, row, hit, _body_shown(ctx, index, delimiter, line))
        return dataclasses.replace(block, fix=f"{_BODY_NOTE} {block.fix}")
    return None


def _mention_hit(text: str, pairings):
    """The class of the first B2 mention in ``text``, or ``None``. The scan
    first reads the text as the base read it, lowered by ``str.lower()`` on
    the text's side, against the pairings the pairing builders give — the
    paths the base read by their lower and, beside them, the paths' folds
    (:func:`_walled_pairings`) — so every cell answers as on the base where
    that comparison decides, byte for byte. Where it decides nothing, and
    the text holds a letter outside ASCII (a text of ASCII letters alone
    folds to its lower, and the scan above answered it), the same scan is
    run on the fold — every typed character folded on its own and the
    pieces joined, the walls' own fold :func:`paths._folded` reached a
    character at a time (finding ORCH-2255: a disk that folds case takes
    the upper-case spelling of a walled name that holds a sharp s or a
    ligature for the name, and the walls take both spellings by the same
    fold; the fold can hold more characters than the text as typed, so the
    character before the match and the character behind it are read at the
    typed characters the match's first and last folded characters came
    from — findings co-final-product-334-C2-3, ORCH-2118 and ORCH-2180)."""
    lowered = text.lower()
    if len(lowered) == len(text):
        owners = None
    else:
        owners = []
        starts = []
        filled = 0
        for position, char in enumerate(text):
            starts.append(filled)
            width = len(char.lower())
            owners.extend([position] * width)
            filled += width
    for name, prefix, nested in pairings:
        start = 0
        while True:
            index = lowered.find(prefix, start)
            if index < 0:
                break
            start = index + 1
            if owners is None:
                before = text[index - 1] if index > 0 else ""
                after_index = index + len(prefix)
                after = text[after_index] if after_index < len(text) else ""
            else:
                first = owners[index]
                last = owners[index + len(prefix) - 1]
                if starts[first] != index or starts[last] + len(
                    text[last].lower()
                ) != index + len(prefix):
                    continue
                before = text[first - 1] if first > 0 else ""
                after = text[last + 1] if last + 1 < len(text) else ""
            if before and before in _BOUNDARY_STOPS:
                continue
            if after and after in _BOUNDARY_STOPS:
                continue
            if any(lowered[index:].startswith(n) for n in nested):
                continue
            return name
    if text.isascii():
        # an ASCII text's fold is its lower: the fold scan would search the
        # lowered text above for the pairings' folded members and answer
        # exactly as that scan answers, so the text is not folded again
        return None
    return _mention_hit_by_fold(text, pairings)


def _mention_hit_by_fold(text: str, pairings):
    """The fold scan the base comparison leaves undecided (:func:
    ``_mention_hit``): both sides of the comparison go through the walls' own
    fold, :func:`paths._folded`, and the scan's mapping is built from the
    fold itself — every typed character's width is the length of its own
    fold, and the folded text is the pieces' join, so the folded index of
    every typed character stands. Where the fold keeps the length — every
    text of ASCII letters alone among it — every cell answers as on the
    base, byte for byte; the pieces' join turns a sharp s into two letters
    and a ligature into two or three, so the upper-case spelling of a walled
    name that holds one is a mention of it, while a capital I with a dot,
    whose fold holds more than the plain i's, keeps its distance: a match
    that begins or ends inside one typed character is no mention, the
    boundary test reading the typed characters the match's folded characters
    came from."""
    pieces = [paths._folded(char) for char in text]
    lowered = "".join(pieces)
    owners = []
    starts = []
    filled = 0
    for position, piece in enumerate(pieces):
        starts.append(filled)
        owners.extend([position] * len(piece))
        filled += len(piece)
    for name, prefix, nested in pairings:
        start = 0
        while True:
            index = lowered.find(prefix, start)
            if index < 0:
                break
            start = index + 1
            first = owners[index]
            last = owners[index + len(prefix) - 1]
            if starts[first] != index or starts[last] + len(
                pieces[last]
            ) != index + len(prefix):
                continue
            before = text[first - 1] if first > 0 else ""
            after = text[last + 1] if last + 1 < len(text) else ""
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
            names = _revealed(named) if named is not None else list(_deny_list(ctx, row))
        else:
            # the kind was not read: the words spoken alone name nothing, and
            # every class the row denies is judged fail closed (finding
            # WR-walls-read-C1-2)
            cut_names = list(_deny_list(ctx, row))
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
    hits = reads.denied(names, _deny_list(ctx, row), _allow_list(row), tables().classes)
    if hits:
        named = " ".join(call.words)
        return _block(
            "reveal_denied",
            f"vsdd {named} reveals the {hits[0]} class, which the "
            f"{row.name} caller may not read.",
            _F_LOCKED,
        )
    cut_hits = reads.denied(
        names + cut_names, _deny_list(ctx, row), _allow_list(row), tables().classes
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


# --- the stop check (D10) ------------------------------------------------------------


def _stop(ctx) -> Block | None:
    row = ctx.row
    if "holdout" in _row_deny_list(row):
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

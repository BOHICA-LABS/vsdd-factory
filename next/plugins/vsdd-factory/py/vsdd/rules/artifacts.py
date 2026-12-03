"""The ``artifacts`` rule ([[rule:artifacts]]): a ``Write`` or ``Edit`` whose
result is a state artifact is judged before the write lands.

Every form of the call's path is judged (plan D3): the place the call names
and the place it lands, each state form in turn — the kind, the lock, the
text after the call, and the content checks of the registry plus the
item-heading conflicts. The text is what :func:`vsdd.hooks.edits.result`
computes; a call it cannot measure is blocked ``edit_unmeasured`` — a
fail-closed gate never guesses, and ``Write`` is always a way through (D2).

Five blocks at most; a warning is advice; a corrupt record is
``lock_unreadable``, the one handler this rule keeps. Anything else — a
registry row, a policy table, the configuration — crashes the rule and its
row's declared failure answers ([[topic:hook-failure]]).
"""

from __future__ import annotations

import os
from pathlib import Path

from ..hooks.model import Advise, Block

__all__ = ["SELFTEST_CASES", "check"]

_MAX_BLOCKS = 5


def check(ctx, cfg):
    """The rule's one entry: ``None`` when nothing here is judged, else the
    blocks and advices of every state form of the call."""
    if not (
        _mentions_state(ctx.tool_input.get("file_path"))
        or _mentions_state(ctx.target_literal)
        or _mentions_state(ctx.target)
    ):
        return None  # no state form: no state module imported
    project = ctx.project
    if project is None:
        return None
    from ..hooks import paths

    forms = paths.forms_of(
        ctx.target_literal,
        project,
        where=ctx.cwd,
        plugin_root=ctx.env.get("CLAUDE_PLUGIN_ROOT", ""),
    )
    outcomes: list = []
    seen: list[tuple[str, str, str]] = []
    for form in forms:
        if form.region == "state":
            before = len(outcomes)
            _form_outcomes(ctx, project, form, outcomes)
            for item in outcomes[before:]:
                key = (getattr(item, "code", ""), getattr(item, "reason", "") or
                       getattr(item, "message", ""))
                if key not in seen:
                    seen.append(key)
                else:
                    outcomes.remove(item)
    return _capped(outcomes)


def _project_rel(path, project):
    """The project-relative POSIX spelling of one form: the place the call
    names when it lies below the root by spelling, else the place it lands
    measured against the root's real spelling — the root resolved, the form
    never, so a form that travels through a link is judged by its own
    spelling, which the resolved leaf would erase."""
    try:
        return path.relative_to(project.root).as_posix()
    except ValueError:
        pass
    try:
        return path.relative_to(Path(project.root).resolve()).as_posix()
    except ValueError:
        return None


def _mentions_state(path) -> bool:
    """Whether one spelling of the call's path carries a ``.factory``
    component, compared case-insensitively — on a folding filesystem a
    variant of the spelling is the same directory, and the state form must
    not slip past the early exit; anything else is no state form."""
    if path is None:
        return False
    spelled = path if isinstance(path, str) else str(path)
    return any(part.casefold() == ".factory" for part in Path(spelled).parts)


def _form_outcomes(ctx, project, form, outcomes) -> None:
    """One state form, judged in the order the plan fixes: the kind, the
    lock, the text after the call, the content. An error at 1 to 3 ends the
    form."""
    from ..hooks import edits
    from ..state import artifact_lock as AL
    from ..state import artifacts as A
    from ..state.store import StoreError

    rel = _project_rel(form.path, project)
    if rel is None:
        # A state form the project cannot place is refused, never skipped
        # silently (the lock's own doctrine, WR-artifacts-rule-9).
        outcomes.append(
            _block(
                "lock_unreadable",
                Path(form.path).name,
                cause=f"{form.path} is not inside the project", tool=ctx.tool,
            )
        )
        return
    kind_name = A.kind_of(rel)
    if kind_name is None:
        return  # a state form of no kind is no outcome here (promise 3.3)
    if kind_name == "_unknown":
        for problem in A.check_text(rel, "", config=project.config):
            outcomes.append(_outcome(problem, _facts(kind_name)))
        return
    try:
        lock = AL.write_lock(project, rel)
    except (StoreError, AL.LockUnmeasured) as exc:
        if isinstance(exc, AL.LockUnmeasured) and exc.cause == "unplaced_stem":
            # A stem no record carries is a fault of the file's name against
            # its kind, not of the environment (WR-artifacts-rule-15).
            outcomes.append(
                _block("id_mismatch", rel, why=str(exc), **_facts(kind_name))
            )
            return
        outcomes.append(_block("lock_unreadable", rel, cause=str(exc), tool=ctx.tool))
        return
    if lock is not None:
        outcomes.append(_block("artifact_frozen", rel, lock=lock))
        return
    try:
        text = edits.result(ctx.tool, ctx.tool_input, ctx.target)
    except edits.EditUnreadable as exc:
        outcomes.append(_block("edit_unmeasured", rel, message=exc.message, tool=ctx.tool))
        return
    problems = A.check_text(
        rel, text, config=project.config, references=None, old_size=_old_size(ctx.target)
    )
    problems.extend(AL.taken(project.root, rel, text))
    folded = _folded_twin(ctx, rel)
    for problem in problems:
        facts = _facts(kind_name)
        if folded:
            # Every error of a folded form carries the fact (WB-flags-core-8);
            # the remedies that read it are id_mismatch's and
            # frontmatter_invalid's.
            facts["folded"] = folded
        outcomes.append(_outcome(problem, facts))


def _old_size(target) -> int | None:
    """The bytes the target holds now, when it holds one: a write that does
    not grow an over-cap file passes (D8)."""
    if target is None:
        return None
    try:
        return os.path.getsize(target)
    except OSError:
        return None


def _folded_twin(ctx, rel: str) -> str:
    """The name the write's own spelling folds onto, or ``""``: the call names
    one spelling and the platform resolves it onto the existing file, spelled
    differently (WB-flags-core-8, the measured fact: where the platform folds
    case, a write to a name that differs only in case lands in the existing
    file). A platform that folds nothing answers ``""`` everywhere: there the
    call's spelling is the file's spelling, so the remedy says nothing."""
    literal = ctx.target_literal
    if literal is None:
        return ""
    called = literal.name
    name = Path(rel).name
    if called == name or called.casefold() != name.casefold():
        return ""
    return name


def _facts(kind_name) -> dict:
    """The facts the remedy sentences read: the kind's name and its keys."""
    from ..state import artifacts as A

    row = A.registry().kinds.get(kind_name) if kind_name is not None else None
    keys = ", ".join((row.fm_spec or {}).keys()) if row is not None and row.fm_spec else ""
    return {"kind": kind_name or "", "keys": keys}


def _outcome(problem, facts):
    """One problem of the registry or the taken scan: an error blocks, a
    warning advises."""
    if problem.severity == "warning":
        return Advise(problem.code, problem.message)
    return _block(problem.code, problem.rel, why=problem.message, **facts)


def _block(code: str, rel: str, why: str = "", **facts) -> Block:
    """Every block of the rule, the remedy sentences of plan 3.3."""
    lock = facts.get("lock")
    if code == "artifact_frozen" and lock is not None:
        return Block(code, why or _lock_reason(lock), _frozen_fix(lock))
    if code == "artifact_frozen":
        return Block(code, why, "Report the change you need in your result.")
    if code == "unknown_artifact_path":
        return Block(code, why, "Write it at the path of its kind. Kinds here: " + _kind_globs(rel) + ".")
    if code == "lock_unreadable":
        return Block(
            code,
            f"the lock on {rel} cannot be read: {facts.get('cause', '')}",
            "Return blocked, kind environment.",
        )
    if code == "edit_unmeasured":
        tool = facts.get("tool", "")
        return Block(
            code,
            f"this {tool} call cannot be worked out: {facts.get('message', '')}",
            "Give the file's text as content." if tool == "Write" else "Write the whole file with the Write tool.",
        )
    if code == "frontmatter_invalid":
        remedy = (
            "Correct the frontmatter and write again. Keys of a "
            f"{facts.get('kind', '')}: {facts.get('keys', '')}."
        )
        return Block(code, why, remedy + _fold_fact(facts))
    if code == "id_mismatch":
        return Block(code, why, "Correct that and write the file again." + _fold_fact(facts))
    if code == "unreadable":
        return Block(code, why, "Return blocked, kind environment.")
    if code == "reference_malformed":
        return Block(
            code,
            why,
            "Look the identifier up: `vsdd list <kind> --json` lists a kind's"
            " identifiers, an item's are the headings of its kind's files."
            " Take one from there and write the file again.",
        )
    return Block(code, why, "Correct that and write the file again.")


def _fold_fact(facts: dict) -> str:
    """The one case-folding sentence of the remedies (WB-flags-core-8): a
    write to a name that differs only in case lands in the existing file, so
    the remedy names the file the write went into. Empty when the form is no
    folded one. One helper, one wording: the remedies of ``id_mismatch`` and
    ``frontmatter_invalid`` append it alike."""
    folded = facts.get("folded", "")
    if not folded:
        return ""
    return (
        " Where the platform folds case, a write to a name that differs only"
        f" in case lands in the existing file: this one went into {folded}."
    )


def _lock_reason(lock) -> str:
    from ..state import artifact_lock as AL

    return AL.reason(lock)


def _frozen_fix(lock) -> str:
    if lock.kind in ("set", "guidance"):
        return "Report the change you need in your result."
    stem = Path(lock.rel).stem
    if lock.artifact == "adr":
        return f"Write a new adr for the change (one whose supersedes names {stem})."
    return f"Write a new {lock.artifact} for the change."


def _kind_globs(rel: str) -> str:
    """The globs of the kinds under the second component of ``rel``, eight at
    most — the paths the write could have taken."""
    from ..state import artifacts as A

    parts = Path(rel).parts
    prefix = "/".join(parts[:2]) if len(parts) >= 2 else ".factory"
    found: list[str] = []
    for name, row in A.registry().kinds.items():
        alternatives = [
            alternative.strip()
            for alternative in row.raw_glob.split(",")
            if alternative.strip().startswith(prefix + "/")
        ]
        if alternatives:
            found.append(f"{name} {alternatives[0]}")
        if len(found) >= 8:
            break
    return "; ".join(found)


def _capped(outcomes: list) -> list:
    """Five blocks at most; the fifth's reason carries the count of the
    rest. Advices are kept beside them."""
    blocks = [item for item in outcomes if isinstance(item, Block)]
    advises = [item for item in outcomes if isinstance(item, Advise)]
    if len(blocks) <= _MAX_BLOCKS:
        return outcomes
    overflow = len(blocks) - _MAX_BLOCKS
    last = blocks[_MAX_BLOCKS - 1]
    blocks = blocks[:_MAX_BLOCKS]
    blocks[-1] = Block(last.code, f"{last.reason} (and {overflow} more)", last.fix)
    return blocks + advises


#: The selftest case of [[command:hooks-selftest]] (3.6's mapping form): an
#: unknown path under the stories, which no artifact kind answers for.
SELFTEST_CASES = (
    {
        "code": "unknown_artifact_path",
        "payload": {
            "hook_event_name": "PreToolUse",
            "tool_name": "Write",
            "tool_input": {
                "file_path": "{root}/.factory/stories/notes.txt",
                "content": "scratch\n",
            },
            "session_id": "selftest",
            "agent_type": "vsdd-factory:story-writer",
            "agent_id": "selftest",
            "cwd": "{root}",
        },
        "files": {
            ".factory/factory.toml": "schema = 1\n",
            ".factory/.git": "gitdir: {root}/.statemachine\n",
            ".statemachine/HEAD": "ref: refs/heads/factory-artifacts\n",
        },
    },
)

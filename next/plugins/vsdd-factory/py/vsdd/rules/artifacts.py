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

import functools
import os
import re
from pathlib import Path

from ..hooks.model import Advise, Block

__all__ = ["SELFTEST_CASES", "check"]

_MAX_BLOCKS = 5

_LISTED_RE = re.compile(r"Your methods: (.*?)\.")
_NAME_RE = re.compile(r"`([a-z0-9-]+)`")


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


def _plugin_root() -> Path:
    """The root of the plugin this code runs from: the ``agents`` and
    ``methods`` folders are its own, beside the ``py`` tree."""
    return Path(__file__).resolve().parents[3]


@functools.lru_cache(maxsize=None)
def _agent_methods(agent: str, root: Path) -> tuple[str, ...] | None:
    """The method names the agent's own file lists, in the file's order;
    ``None`` when the file is missing or unreadable. Read once a process:
    the plugin's files do not change under a run."""
    try:
        text = (root / "agents" / f"{agent}.md").read_text(encoding="utf-8")
    except OSError:
        return None
    part = text.split("## Method", 1)
    if len(part) != 2:
        return ()
    sentence = _LISTED_RE.search(part[1].split("\n## ", 1)[0])
    return tuple(_NAME_RE.findall(sentence.group(1))) if sentence else ()


def story_method_problems(rel: str, text: str, *, root: Path | None = None) -> list:
    """The stage-method problems of one written story's frontmatter, the one
    reader of the shipped lists (ORCH-526; the later rounds for ``vsdd
    validate``, the plan gate and the survey call it where their homes
    stand): no problem when a key is absent or empty — the kind's own method
    stands — no problem when the key names a method of that stage's agent
    with a shipped file, one problem a key otherwise, each of the code
    ``frontmatter_invalid``. The shipped table it reads is kept by the
    loader against the table file's own bytes, and every reader is handed
    its own copy (ORCH-1797): a flush that calls here for every story file
    parses the table once, a table whose file has changed is read anew, and
    no reader's write reaches another."""
    root = root if root is not None else _plugin_root()
    from ..frontmatter import FrontmatterError, split as split_frontmatter
    from ..policy import load as load_policy

    try:
        meta, _body = split_frontmatter(text)
    except FrontmatterError:
        return []  # no story frontmatter to read: the frontmatter check answers
    kind = str(meta.get("kind", "") or "")
    row = next(
        (
            candidate
            for candidate in load_policy("artifacts").get("story-kind", [])
            if isinstance(candidate, dict) and candidate.get("id") == kind
        ),
        {},
    )
    if not row:
        return []  # a kind with no row: the kind's own check answers first
    problems: list = []
    problems.extend(
        _key_problem(rel, "impl_method", "implement", meta, row, "implement_method", root)
    )
    problems.extend(
        _key_problem(rel, "tests_method", "tests", meta, row, "tests_method", root)
    )
    return problems


def _key_problem(
    rel: str, key: str, stage: str, meta: dict, row: dict, default_key: str, root: Path
) -> list:
    """One key's answer: nothing when absent or empty, else the stage's
    judgement."""
    from ..state import artifacts as A

    name = str(meta.get(key, "") or "")
    if not name:
        return []  # absent or empty: the kind's own method stands
    agent = str(row.get(f"{stage}_agent", "") or "")
    if not agent:
        return [
            A.Problem(
                rel,
                "frontmatter_invalid",
                f"{key} `{name}` names a method for the {stage} stage, but"
                f" the story's kind has no {stage} stage; drop the key",
                "error",
            )
        ]
    listed = _agent_methods(agent, root)
    shipped = [m for m in (listed or ()) if (root / "methods" / f"{m}.md").is_file()]
    if listed is None or not shipped:
        # Fails closed: an agent file that is missing, unreadable, or lists
        # nothing the plugin ships is a problem that names the file, never a
        # pass for a name the reader could not check.
        return [
            A.Problem(
                rel,
                "frontmatter_invalid",
                f"{key} `{name}` cannot be checked: agents/{agent}.md is"
                " missing or lists no method the plugin ships; correct the"
                " key or leave it empty for the kind's own",
                "error",
            )
        ]
    if name not in shipped:
        return [
            A.Problem(
                rel,
                "frontmatter_invalid",
                f"{key} `{name}` is no method of the {agent}; its methods:"
                f" {', '.join(shipped)}; leave the key empty for the kind's"
                f" own ({row.get(default_key, '')})",
                "error",
            )
        ]
    return []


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
    # The written story's stage-method keys are read inside A.check_text
    # since ORCH-526's move: the write, `vsdd validate` and the plan gate
    # answer alike from the one home, and no story is judged twice.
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

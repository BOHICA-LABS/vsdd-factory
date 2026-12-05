"""``vsdd validate``: check artifacts of the state tree against the registry
(command:validate). One syntax: ``vsdd validate [--changed] [PATH...]``."""

from __future__ import annotations

from pathlib import Path

from ..cli.dispatch import Command, Reply, Refuse


def _configure(parser) -> None:
    parser.add_argument("--changed", action="store_true", help="check the changed files only")
    parser.add_argument("paths", nargs="*", help="state files to check, relative to the root")


def _run(inv, args) -> Reply:
    from . import artifacts

    root = inv.root
    if args.paths and args.changed:
        raise Refuse("give either --changed or paths, not both")
    if args.paths:
        rels = []
        for given in args.paths:
            path = Path(given)
            if not path.is_absolute():
                relative = path
                path = inv.start / path
                if (
                    not path.exists()
                    and relative.parts
                    and relative.parts[0] == ".factory"
                ):
                    # The printed paths are relative to the project root: a
                    # call from below the root reads one there when its own
                    # directory holds no such file (WR-skills-authoring-F13).
                    path = inv.root / relative
            try:
                rel = path.resolve().relative_to(root.resolve()).as_posix()
            except ValueError:
                raise Refuse(f"{given} is not inside the project") from None
            if not (root / rel).is_file():
                raise Refuse(f"{given} is not a file in the project")
            rels.append(rel)
    elif args.changed:
        rels = artifacts.changed_paths(root)
    else:
        rels = None
    # Only files of the artifact territories are checked; the count says so.
    lock_rels = rels  # None when neither --changed nor a path was given
    if args.changed:
        # Under --changed the lock weighs the deletions too, so a deleted
        # done story is reported (WB-artifacts-rule-4); the content checks'
        # rels stay without them, there being no file to read.
        lock_rels = artifacts.changed_paths(root, deletions=True)
    if rels is None:
        rels = artifacts.tree_rels(root)
    checked = sum(1 for rel in rels if artifacts.kind_of(rel) is not None)
    problems = artifacts.check_paths(root, rels, config=inv.config, references=True)
    # ORCH-374 part 4, r3-C1-1 way (b): the empty-repository minimum is a
    # project-level judgement, reported here, by status and by the spec
    # gate's S-VALID — and never a per-file problem, so the opening flush
    # does not refuse a file the write took.
    from .toolchain import TOOLCHAIN_REL, green_minimum_refusal

    if TOOLCHAIN_REL in rels:
        green = green_minimum_refusal(root)
        if green:
            problems.append(
                artifacts.Problem(TOOLCHAIN_REL, "toolchain_green_refused", green, "error")
            )
    # The tree as a whole: register limits (always as warnings) and an item
    # defined twice (command:validate). A file both scans read is one
    # problem, not two (a finding of the widening): merged on
    # (path, code, severity, message).
    problems = list(problems) + artifacts.tree_problems(root, rels, config=inv.config)
    # The lock (artifacts-rule): a frozen file changed behind the hook, the
    # set changed after its approval, and the unmeasurable cases, each an
    # error ([[command:validate]], "The lock").
    from . import artifact_lock

    problems = list(problems) + artifact_lock.tree_problems(
        root, lock_rels, condition=inv.condition
    )
    seen: set[tuple[str, str, str, str]] = set()
    merged = []
    for problem in problems:
        key = (problem.rel, problem.code, problem.severity, problem.message)
        if key not in seen:
            seen.add(key)
            merged.append(problem)
    problems = merged
    errors = [p for p in problems if p.severity == "error"]
    warnings = [p for p in problems if p.severity == "warning"]
    return Reply(
        ok=not errors,
        code=0 if not errors else 1,
        data={
            "checked": checked,
            "problems": [
                {
                    "path": p.rel,
                    "code": p.code,
                    "message": p.message,
                    "severity": p.severity,
                }
                for p in problems
            ],
            "warnings": [
                {"path": p.rel, "code": p.code, "message": p.message} for p in warnings
            ],
        },
    )


COMMANDS = (
    Command(
        words=("validate",),
        summary="check artifacts against the registry",
        run=_run,
        configure=_configure,
        needs="initialised",
    ),
)

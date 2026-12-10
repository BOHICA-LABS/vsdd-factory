"""``vsdd validate``: check artifacts of the state tree against the registry
(command:validate). One syntax: ``vsdd validate [--changed] [PATH...]``."""

from __future__ import annotations

import os
from pathlib import Path

from ..cli.dispatch import Command, Reply, Refuse


def _configure(parser) -> None:
    parser.add_argument("--changed", action="store_true", help="check the changed files only")
    parser.add_argument("paths", nargs="*", help="state files to check, relative to the root")


def _judged_path(root, problem) -> str:
    """The path the fold judges a problem by (the pass's (G3)(b)): its own
    file's, or the holdout's own when the problem's MESSAGE names a place
    strictly under the wall while its path lies outside it — the lock's
    ``lock_unreadable`` at ``.factory``. The boundary folder's own
    ``unreadable`` problem names the wall's edge alone, the answer the
    walls print at the boundary, and is not folded for it. The judged
    path is the fold's alone and never printed."""
    from .artifacts import (holdout_stem, names_place_under_holdout,
                            resolves_behind_holdout)

    if names_place_under_holdout(str(problem.message)) and not resolves_behind_holdout(root, problem.rel):
        return holdout_stem() + "/message"
    return problem.rel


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
    # A story whose criteria the plan gate cannot read (ORCH-615, ORCH-635):
    # one answer of artifacts.criteria_unread a warning, the definition's own
    # sentence, nothing refused — a project-level judgement of the command
    # beside the empty repository's minimum, never a problem of check_text:
    # the story's own plan gate refuses by it, `vsdd validate` says the form.
    # The status report and the spec gate's S-VALID are not given it.
    from .story_unit import _kind_row as _story_kind_row

    for rel in rels:
        if artifacts.kind_of(rel) != "story":
            continue
        try:
            text = (root / rel).read_text(encoding="utf-8")
            story_frontmatter, story_body = artifacts.split_frontmatter(text)
        except Exception:  # noqa: BLE001 — an unreadable story is check_text's answer
            continue
        stage = bool(str(_story_kind_row(str((story_frontmatter or {}).get("kind", ""))).get("tests_agent", "") or ""))
        for _code, sentence in artifacts.criteria_unread(dict(story_frontmatter or {}), story_body, tests_stage=stage):
            problems.append(artifacts.Problem(rel, "criterion_unread", sentence, "warning"))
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
    # ORCH-1291, the ruling (Y1): what stands behind the holdout wall is
    # folded for a caller the wall does not admit — a count and the wall's
    # word, no name, no word of a problem's text, no absolute place. One
    # home, asked with this call's caller and this call's root (each
    # problem's file judged where it resolves, the link world with it); a
    # caller the wall admits reads the answer the base printed, byte for
    # byte. The folded problem keeps the gate's own precedence: the answer
    # still fails, and says who may see the findings it folded.
    # (G3)(b) of the pass: a problem whose MESSAGE names a place under the
    # wall while its own path lies outside it folds with the others — the
    # one measured carrier on the unit's own files is the lock's
    # ``lock_unreadable`` at ``.factory`` (state/artifact_lock._unreadable,
    # the state walk's fault whose text carries a holdout file's absolute
    # place under 3.11 to 3.13); the judged path is the wall's own and
    # never printed.
    problems, walled = artifacts.fold_behind_holdout(
        root, [(_judged_path(root, problem), problem) for problem in problems],
        inv)
    if walled:
        problems.append(
            artifacts.Problem(
                artifacts.holdout_stem(),
                "holdout_walled",
                artifacts.holdout_wall_word(len({p.rel for p in walled})),
                "error",
            )
        )
    # ORCH-2247, way (b): the fold widened — the problems of a file whose
    # class the caller's row denies fold the same way, the walls' own
    # judgment asked (:func:`artifacts.fold_denied`; the holdout's fold has
    # answered above, by its own judgment). One folded error per denied
    # class: the count and the walls' word, no name, no word of a problem's
    # text, no value, no absolute place; the word says who may read them.
    # A caller no row denies anything of, and every call with no row at
    # hand, answer byte for byte as before.
    problems, buckets = artifacts.fold_denied(root, problems, inv)
    # no ``holdout`` bucket is answered here, and none is made: a holdout
    # file of a caller whose row denies the holdout is folded by
    # ``fold_behind_holdout`` above, before this fold reads — the holdout's
    # own word answers there, once (
    # test_co_final_product_443_round.py::
    # test_the_holdout_and_a_denied_class_keep_each_their_own_word), so
    # every bucket this loop answers is another denied class.
    for cls, items in buckets:
        problems.append(
            artifacts.Problem(
                cls,
                "class_walled",
                artifacts.class_wall_word(cls, len({p.rel for p in items})),
                "error",
            )
        )
    # co-final-product-275-C2-4: whole-tree validate says that the files
    # under a holdout folder that is itself a link are not checked — one
    # line naming the path alone, to every caller (the boundary's own name
    # is no leak), and a real holdout folder draws nothing. A warning: the
    # call answers as today, and says what it passed in silence. The link
    # whose target cannot be read (ORCH-1994) is warned by the block's
    # second line, the path alone, the exit unchanged; both asks of the
    # block go through artifacts.link_to_folder and os.path.islink, which
    # cannot raise on any Python (co-final-product-384-C2-1) (held by
    # tests/unit/test_co_final_product_384_round.py::
    # test_the_two_blocks_ask_no_raising_path_object).
    if lock_rels is None:
        boundary = root / artifacts.holdout_stem()
        if artifacts.link_to_folder(boundary):
            problems.append(
                artifacts.Problem(
                    artifacts.holdout_stem(),
                    "holdout_link",
                    f"{artifacts.holdout_stem()} is a link to a folder; the "
                    "files under it are not checked",
                    "warning",
                )
            )
        elif os.path.islink(boundary):
            problems.append(
                artifacts.Problem(
                    artifacts.holdout_stem(),
                    "holdout_link",
                    f"{artifacts.holdout_stem()} is a link whose target "
                    "cannot be read; the files under it are not checked",
                    "warning",
                )
            )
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

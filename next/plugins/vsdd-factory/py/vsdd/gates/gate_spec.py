"""The ``spec`` gate (commands/gate-spec.md): the cross-set check of the
specification, whole with ``--full`` or one part with ``--only`` (plan
widen/wave-2/gate-plan.md 3.2, D3, D4).

One module, one gate: the records' registry imports ``gate_<name>.py`` by
file name and calls what it registers here. The checks are the rows of
:data:`CHECKS` — S-VALID, S-ITEMS, S-METHOD and F-CHOICE — over a scope
that is the specification file set and the scenario files, whole or
delta since the cycle opened. A finding under ``.factory/holdout/`` is
printed only to a caller the wall rule admits; the gate still fails, and
says who may see the findings.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

from . import planlib as PL

_GATE = "spec"

#: The parts (plan gate-plan.md 3.2): the part name a planner passes to
#: ``--only``, and the class of the files it covers. One home.
PARTS = {"product": "spec-product", "architecture": "spec-arch", "ux": "spec-ux",
         "scenarios": "holdout"}

_HOLDOUT_REL = ".factory/holdout/"


# --------------------------------------------------------------------------
# The scope (D3)


def _class_globs(config) -> dict[str, list]:
    from ..policy import load as load_policy

    classes = load_policy("classes")
    out: dict[str, list] = {}
    for part, klass in PARTS.items():
        row = classes.get(klass, {})
        out[part] = [str(one) for one in (row.get("globs", []) or [])]
    return out


def _matches(rel: str, globs: list) -> bool:
    from ..globs import glob_regex

    return any(glob_regex(glob).fullmatch(rel) for glob in globs)


def _scope_stems(config) -> dict[str, list[str]]:
    """The literal folder each class glob's head names, by part: the
    folders that can hold a file of the part (``.factory/specs/product``
    for spec-product, ``.factory/holdout`` for holdout)."""
    out: dict[str, list[str]] = {}
    for part, globs in _class_globs(config).items():
        stems: list[str] = []
        for glob in globs:
            head = glob.split("*", 1)[0].rstrip("/")
            if head and head not in stems:
                stems.append(head)
        out[part] = stems
    return out


def _hidden_parts(rel: str, stems: dict[str, list[str]]) -> list[str]:
    """The parts a folder can hide: those whose literal stem the folder
    stands at, under or above."""
    out: list[str] = []
    for part, part_stems in stems.items():
        for stem in part_stems:
            if rel == stem or rel.startswith(stem + "/") or stem.startswith(rel + "/"):
                out.append(part)
                break
    return out


def _named_folder(rel: str) -> str:
    """The folder a fault names: itself, but under the holdout wall the
    holdout folder alone — the fault names the FOLDER's path and nothing
    inside it (D4)."""
    return _HOLDOUT_REL.rstrip("/") if rel.startswith(_HOLDOUT_REL) else rel


#: A path under the holdout inside a refusal's text: the token that carries
#: the folder's own name, absolute or project-relative, plus whatever of the
#: tree under it follows. Kept for the break row that restores the token
#: substitution; the fold itself asks only whether the message names the
#: holdout at all — a token rule cannot carry a file's name across a blank
#: without eating half the message, so nothing is substituted (r2-2, C1-4).
_WALLED_PATH = re.compile(r"[^\s'\"]*" + re.escape(_HOLDOUT_REL) + r"\S*")


def _refusal_line(exc, keywords) -> str:
    """The failure line of a refusal or an error caught by ``guarded``
    (co-final-product-78-C1-4, ruling (G3)): a caller the wall admits reads
    the line of today; a caller the wall does not admit, whose text names
    the holdout, reads a line built from the error's class and the FOLDER
    alone — no file's name, no subfolder's name, no absolute path, no
    scenario's id, and no substitution inside the message (a file whose
    name holds a blank leaked the rest of its name through the token
    rule). The fold has one home with the fault's own naming,
    :func:`_named_folder`."""
    text = PL._message_of(exc)
    if keywords.get("holdout") or _HOLDOUT_REL.rstrip("/") not in text:
        return text
    folder = _named_folder(f"{_HOLDOUT_REL}inside")
    return f"{type(exc).__name__}: {folder}: a file inside the holdout cannot be read"


class _Judged(dict):
    """The judged folders of the scope, {project-relative folder: [the
    parts it can hide]}: the listing's refusals (ORCH-832) and, since
    ORCH-961, the places where a link stands in the place of a folder of
    the scope, in one mapping — every reader of the refusal set reads the
    two kinds alike, and a world whose scope holds no link answers as on
    the base. ``links`` names the link places alone, by which
    :func:`_folder_findings` gives the fault its own words."""

    links: dict


def _link_parts(rel: str, stems: dict[str, list[str]]) -> list[str]:
    """The parts a link hides when it stands IN the place of a folder of
    the scope (ORCH-961): at a class glob's literal stem or above one,
    where a folder that can hold a file of the part would stand. A link
    inside one of the judged folders is read as a link — a link to a file
    where it points, a link to a folder never entered — so the files
    behind a folder link are no part of the set the walk reads (a limit
    of 1.0, the page's own words), and no fault of the gate's."""
    out: list[str] = []
    for part, part_stems in stems.items():
        for stem in part_stems:
            if rel == stem or stem.startswith(rel + "/"):
                out.append(part)
                break
    return out


def _unreadable_folders(root: Path, config) -> _Judged:
    """The folders of the scope that exist and cannot be listed (ORCH-832):
    the walk of :func:`vsdd.state.artifacts.tree_rels` passes them over in
    silence, so a scope folder the process cannot list would read as an
    empty one and a specification would close with no scenario review.
    Judges only the folders that can hold a file of the scope — those at,
    under or above a class glob's literal stem (``.factory``,
    ``.factory/specs``, the three spec folders, ``.factory/holdout``, every
    folder under a stem): a folder outside them (``.factory/notes``,
    ``.factory/local``) hides no file of the scope, and its unreadability
    is no fault of the specification. Answers {project-relative folder:
    [the parts it can hide]}, sorted. A folder that is absent answers
    nothing, an absent folder being not a fault but an empty one; the
    judgement is by the exception the listing raises, never by the folder's
    presence afterwards — a folder whose entries cannot all be enumerated
    and asked what they are is a fault on every interpreter.

    Since ORCH-961 the same walk judges a link that stands in the place of
    a folder of the scope: the walk never follows a link, so such a place
    reads as an absent folder and the part behind it as an empty one, while
    the folder itself is elsewhere. It is named a fault like a refusal, the
    parts named by :func:`_link_parts`."""
    stems = _scope_stems(config)
    judged: dict[str, list[str]] = {}
    links: dict[str, list[str]] = {}
    seen: set[str] = set()

    def refuse(rel: str) -> None:
        if rel not in seen:
            seen.add(rel)
            parts = _hidden_parts(rel, stems)
            if parts:
                judged[rel] = parts

    def listed(abs_dir: Path, rel: str) -> None:
        """Enumerate one folder of the scope; a folder whose entries cannot
        all be enumerated is refused by name."""
        try:
            entries = os.scandir(abs_dir)
        except (FileNotFoundError, NotADirectoryError):
            return  # gone between the listing and the read: an absent folder
        except OSError:
            refuse(rel)  # this folder exists and cannot be listed
            return
        try:
            with entries:
                for entry in entries:
                    # The listing alone is not proof: an entry's kind read
                    # from the listing stands even where the folder would
                    # refuse to give the entry up (the search bit taken
                    # away), and a file system can give no kind at all —
                    # every entry is asked its own lstat, and an OSError but
                    # a missing entry refuses the folder. A folder that can
                    # be listed and not entered is then the fault whatever
                    # it holds, on every interpreter (G1 of the unit's r2).
                    try:
                        entry.stat(follow_symlinks=False)
                    except (FileNotFoundError, NotADirectoryError):
                        continue  # gone between the listing and the lstat
                    except OSError:
                        refuse(rel)  # listable, not enterable
                        return
                    child = f"{rel}/{entry.name}" if rel else entry.name
                    # is_symlink reads the lstat the check above cached: it
                    # cannot raise here.
                    linked = entry.is_symlink()
                    if linked:
                        # ORCH-961: a link in the place of a folder of the
                        # scope is named a fault — the place is judged, the
                        # link's target is never read and nothing of it is
                        # named. A link inside one of the judged folders is
                        # read as a link — a link to a file where it points,
                        # a link to a folder never entered — so the files
                        # behind a folder link stay outside the set the walk
                        # reads (the page's limit of 1.0), no fault here.
                        hidden = _link_parts(child, stems)
                        if hidden:
                            links[child] = hidden
                    if not entry.is_dir(follow_symlinks=False):
                        continue
                    if _hidden_parts(child, stems):
                        listed(abs_dir / entry.name, child)
        except OSError:
            refuse(rel)  # the enumeration broke midway: what the folder holds is unknown

    listed(root / ".factory", ".factory")
    every = {**judged, **links}
    answer = _Judged({rel: every[rel] for rel in sorted(every)})
    answer.links = {rel: links[rel] for rel in sorted(links)}
    return answer


def _folder_findings(root, config, only: str, unreadable: dict | None = None) -> list[dict]:
    """The unreadable-folder findings the measure names (ORCH-832): the
    flag part names none; a class part the folders that can hide its files;
    the whole gate every folder of the scope. One finding a folder, owned
    by the first part the folder can hide, and naming the folder's path and
    nothing inside it. The judged folders may be handed in (the measure
    asks the refusal set once and decides the catch on it whole). A link
    place carried by the judged folders (ORCH-961, see :class:`_Judged`)
    takes its own fault, with the remedy a person carries out: the folder
    itself is put back in the link's place."""
    if only == "flags":
        return []
    out: list[dict] = []
    if unreadable is None:
        unreadable = _unreadable_folders(root, config)
    links = getattr(unreadable, "links", {}) or {}
    for rel, hidden in unreadable.items():
        parts = [one for one in hidden if not only or one == only or only == "flags"]
        if not parts:
            continue
        named = _named_folder(rel)
        if rel in links:
            out.append(PL.finding(
                named, "S-ITEMS:scope_folder_is_link",
                f"the folder {named} is a symbolic link where a folder of the "
                f"scope stands; put the folder itself in the link's place",
                PL.owner_of(PARTS[parts[0]])))
        else:
            out.append(PL.finding(
                named, "S-ITEMS:scope_folder_unreadable",
                f"the folder {named} cannot be listed; the scope's file set is "
                f"not whole", PL.owner_of(PARTS[parts[0]])))
    return out


def _scenario_files(root: Path, config) -> list[str]:
    from ..state.artifacts import tree_rels

    globs = _class_globs(config)
    return [rel for rel in tree_rels(root) if _matches(rel, globs["scenarios"])]


def scope_of(project, config) -> list[str]:
    """The whole set (D3): ``digests.spec_file_set`` — the three
    specification classes without ``brief`` and ``guidance`` — plus the
    scenario files."""
    from ..state import digests

    files = set(digests.spec_file_set(project))
    files |= set(_scenario_files(Path(project), config))
    return sorted(files)


def _scope_past_refused(root: Path, config) -> list[str]:
    """:func:`scope_of`, read past a folder of the scope the listing refused
    (r2 of co-final-product-78, G2): the one tolerant walk of the file set,
    shared with :func:`items`, ``_measure`` and ``_flags_files``, and
    matching :func:`scope_of` file for file — the specification classes as
    ``digests.spec_file_set`` reads them (the outside classes taken out of
    them), plus the scenario files as ``_scenario_files`` reads them (no
    outside classes taken out of those). The refused folder's own finding
    stands in for its paths — an entry whose own stat is refused is left
    out of the set, never asked again. The parts the refused folder cannot
    hide then answer what a readable folder answers, on every
    interpreter."""
    from ..globs import glob_regex
    from ..policy import load as load_policy
    from ..state.digests import OUTSIDE_CLASSES, SPEC_CLASSES

    classes = load_policy("classes")
    outside = [glob_regex(one) for name in OUTSIDE_CLASSES
               for one in classes.get(name, {}).get("globs", [])]
    inside = [glob_regex(one) for name in SPEC_CLASSES
              for one in classes.get(name, {}).get("globs", [])]
    scenario = [glob_regex(one) for one in _class_globs(config)["scenarios"]]
    base = root / ".factory"
    out: list[str] = []
    if not base.is_dir():
        return out
    for path in sorted(base.rglob("*")):
        try:
            standing = path.is_file()
        except OSError:
            continue  # the refused folder's paths: its finding stands in
        if not standing:
            continue
        rel = path.relative_to(root).as_posix()
        if any(one.fullmatch(rel) for one in scenario):
            out.append(rel)
        elif any(one.fullmatch(rel) for one in inside) \
                and not any(one.fullmatch(rel) for one in outside):
            out.append(rel)
    return out


def changed_files(root: Path, cycle: str) -> set[str]:
    """The specification files changed since the cycle opened (D6): the diff
    against the state commit the cycle opened on — the first parent of the
    commit that added the cycle's ``cycle.json``, whose own diff may hold the
    record and the cycle's first files together (the survey's checkpoint,
    ORCH-476) — else, while the record is not committed yet, against the
    state ``HEAD``. A record added in the state branch's first commit has no
    parent: the base is the empty tree, and the whole set is the delta. Plus
    the untracked. No fallback: when nothing differs the set is empty (facts
    1 and 2 of the plan's section 4). A git that fails is 5.1's row 2 — the
    error rises."""
    from ..state.store import git

    state = root / ".factory"
    added = git(state, "log", "--diff-filter=A", "--format=%H", "-1", "--",
                f"cycles/{cycle}/cycle.json").strip()
    if added:
        parents = git(state, "log", "--format=%P", "-n", "1", added).strip()
        # no parent: the empty tree, of the repository's own object format
        # (4b825dc642cb6eb9a060e54bf8d69288fbee4904 under SHA-1) — the whole
        # set is the delta. input="" keeps git off the caller's own standard
        # input: with none given, the child would read and spend it
        # (fix-plan-delta-base-C1-1).
        base = parents.split()[0] if parents else git(
            state, "hash-object", "-t", "tree", "--stdin", input="").strip()
    else:
        base = git(state, "rev-parse", "HEAD").strip()
    changed: set[str] = set()
    raw = git(state, "diff", "--name-only", "-z", base, "--", ".") if base else ""
    for one in raw.split("\0"):
        if one:
            changed.add(f".factory/{one.lstrip('./')}")
    raw = git(state, "ls-files", "--others", "--exclude-standard", "-z")
    for one in raw.split("\0"):
        if one:
            changed.add(f".factory/{one.lstrip('./')}")
    return changed


def _changed_since(root: Path, cycle: str, candidates: list[str]) -> list[str]:
    """The spec gate's delta scope (D3): the files of ``candidates`` changed
    since the cycle opened — or the whole set when nothing changed, which is
    D3's rule for the ``spec`` gate, not D6's for the plan's delta."""
    changed = changed_files(root, cycle)
    return [rel for rel in candidates if rel in changed] or list(candidates)


def files_of(project, config, *, full: bool, cycle: str) -> tuple[list[str], str]:
    """The measured scope: the whole set, or the delta when ``plan_scope``
    (P5) answers ``delta`` and the delta is not empty. Returns the files and
    the scope's name."""
    every = scope_of(project, config)
    if full:
        return every, "full"
    if PL._plan_scope(project, cycle) != "delta":
        return every, "full"
    changed = _changed_since(Path(project), cycle, every)
    return changed, ("delta" if changed != every else "full")


def part_of(files: list[str], config) -> dict[str, list[str]]:
    """The scope's files by part; a file of no part's class is in no part."""
    globs = _class_globs(config)
    parts: dict[str, list[str]] = {part: [] for part in PARTS}
    for rel in files:
        for part, part_globs in globs.items():
            if _matches(rel, part_globs):
                parts[part].append(rel)
                break
    return parts


# --------------------------------------------------------------------------
# The checks (S-VALID, S-ITEMS, S-METHOD, F-CHOICE)


def _s_valid(scope: dict) -> list:
    from ..state.artifacts import Problem, check_paths
    from ..state.toolchain import TOOLCHAIN_REL, green_minimum_refusal

    # every problem, warnings included: the measure counts the warnings and
    # turns the errors into findings (3.2's ``metrics.warnings``)
    problems = list(check_paths(scope["root"], scope["files"], config=scope["config"],
                                references=True))
    # ORCH-374 part 4, r3-C1-1 way (b): the empty-repository minimum rides
    # here as its own error-grade problem, the file its own finding — the
    # per-file check (the flush's channel) carries it no more.
    if TOOLCHAIN_REL in scope["files"]:
        green = green_minimum_refusal(scope["root"])
        if green:
            problems.append(
                Problem(TOOLCHAIN_REL, "toolchain_green_refused", green, "error")
            )
    return problems


def _s_method_set(config, table: str, key: str, supplied: dict) -> bool:
    """A key counts as set when the loaded configuration holds a value for
    it, or the toolchain file supplies one. At a hub the top level or any
    ``[[repo]]`` entry — configured or proposed — may hold it."""
    return _s_method_configured(config, table, key) or key in supplied


def _s_method_configured(config, table: str, key: str) -> bool:
    """Whether the loaded configuration holds a value: a command not empty,
    a path class not ``[]`` — the top level, or at a hub any ``[[repo]]``
    entry, the entries read through :func:`hub.entries`, their one home."""
    from ..hub import entries as hub_entries

    section = config.data.get(table)
    if isinstance(section, dict) and _s_method_holds(section.get(key)):
        return True
    for row in hub_entries(config):
        section = row.get(table)
        if isinstance(section, dict) and _s_method_holds(section.get(key)):
            return True
    return False


def _s_method_holds(value) -> bool:
    """Set, for a command (a non-empty string) or a path class (a non-empty
    list)."""
    return bool(value) if isinstance(value, (str, list)) else False


def _s_method(scope: dict) -> list:
    """S-METHOD (ORCH-553): every verification property of the gate's scope
    whose status is neither ``withdrawn`` nor ``retired`` and whose method is
    one the release gate measures (``checks/properties.py::METHODS``: proof,
    model-check, fuzz — never a list of this gate's own) stands only where
    its command is set — ``commands.fuzz`` for fuzz, ``commands.proofs`` for
    proof and model-check, the same keys the release gate's formal check
    runs — and the harness class ``paths.harness`` with it: in the loaded
    configuration, or in the toolchain file of the same specification. Each
    property still missing one is one error on its own file, the architect's
    by the file's class: at the release gate the formal check would fail
    where no fix story of the verify loop cures it. The check reads; it runs
    no command and writes nothing."""
    from ..state.artifacts import Problem
    from ..state.catalogue import ArtifactError, entries
    from ..state.toolchain import TOOLCHAIN_REL, planned_lines
    from .checks.formal import FUZZ, PROOFS
    from .checks.properties import LISTED, METHODS

    try:
        listed = entries(scope["root"], "verification-property")
    except ArtifactError:
        return []  # the catalogue cannot be listed: another check's finding
    files = set(scope["files"])
    # ORCH-599: the toolchain file's supply is read whenever the file stands
    # in the specification — planned_lines answers ``none`` for a project
    # whose toolchain file is not of the specification — so the delta and
    # the full scope give one answer for one project. A file refused whole
    # supplies nothing: where the file stands in the gate's file set S-VALID
    # names the refusal, and this row's finding stands with its own
    # sentence.
    supplied_commands: dict = {}
    supplied_paths: dict = {}
    plan = planned_lines(scope["root"])
    for line in plan.get("lines") or []:
        value = line.get("value")
        if line.get("table") == "commands" and isinstance(value, str) and value:
            supplied_commands[str(line["key"])] = value
        elif line.get("table") == "paths" and isinstance(value, list) and value:
            supplied_paths[str(line["key"])] = value
    config = scope["config"]
    fuzz_key, proofs_key = FUZZ.name, PROOFS.name
    cures = f"({', '.join(LISTED[:-1])} or {LISTED[-1]})"
    problems: list = []
    for entry in listed:
        if entry.rel not in files or not entry.readable:
            continue  # a part judges what it holds; an unreadable file is another check's
        meta = entry.frontmatter if isinstance(entry.frontmatter, dict) else {}
        ident = str(meta.get("id", "") or entry.id or "")
        method = str(meta.get("method", ""))
        if not ident or method not in METHODS:
            continue  # the listed methods, and an unknown word, are not measured here
        if str(meta.get("status", "")) in ("withdrawn", "retired"):
            continue
        key = fuzz_key if method == fuzz_key else proofs_key
        missing = []
        if not _s_method_set(config, "commands", key, supplied_commands):
            missing.append(f"[commands].{key}")
        if not _s_method_set(config, "paths", "harness", supplied_paths):
            missing.append("[paths].harness")
        if not missing:
            continue
        if len(missing) == 2:
            clause = f"sets neither {missing[0]} nor {missing[1]}"
            again = f"both {missing[0]} and {missing[1]}"
        else:
            clause = f"sets no {missing[0]}"
            again = missing[0]
        message = (
            f"property {ident} of method {method} {clause}: set {again} in "
            f"{TOOLCHAIN_REL}, or give the property a method the project can run {cures}"
        )
        problems.append(Problem(entry.rel, "method_command_unset", message, "error"))
    return problems


def _s_items(scope: dict) -> list:
    from ..state.artifacts import tree_problems

    return list(tree_problems(scope["root"], scope["files"], config=scope["config"]))


def _f_choice(scope: dict) -> list:
    """F-CHOICE (tables/flag-checks.toml): the toolchain file's ``[flags]``
    proposal judged. Runs over the whole scope, or alone under
    ``--only flags``; a class part runs it not (plan flags-plan 3.1). At a
    hub the proposal is judged once a member, each finding named for it (the
    widening's WR-hub-gates-13), and the members' outcome is merged into the
    scope as the guard's is — ``metrics.flags`` then shows the members
    measured, and the flag part's nothing-to-check yields to their findings
    (the widening's widen-hub-gates-r2-C1-1, ORCH-406 (i))."""
    if not scope.get("run_flags", True):
        return []
    from ..flags import plan_checks as PC

    names = _hub_names(scope)
    if not names:
        outcome = PC.choice(scope["root"])
        scope["flags_outcome"] = outcome
        return list(outcome.findings)
    from ..flags.plan_checks import Outcome
    from ..hub import HubError
    from ..state import hub as SH

    findings: list = []
    ran: set = set()
    unmeasured: list = []
    for name in names:
        # the member's site resolved once, before any row runs (the rider
        # of widen-hub-gates-r2-C2-1): a member's own fault — a member not
        # cloned (M4), one that is no checkout, an entry whose path is
        # refused — is the designed unmeasured finding naming the member,
        # never a crash
        try:
            SH.site(scope["root"], name, config=scope.get("config"))
        except HubError as exc:
            one = PC.member_outcome(name, exc, scope.get("config"),
                                    check="F-CHOICE")
        else:
            one = PC.choice(scope["root"], repo=name)
        findings.extend(PC.member_titled(name, row) for row in one.findings)
        ran |= set(one.metrics.get("ran") or ())
        unmeasured.extend(one.metrics.get("unmeasured") or ())
    metrics = dict(one.metrics, ran=sorted(ran), unmeasured=unmeasured,
                   members=list(names))
    outcome = Outcome(tuple(findings), metrics)
    scope["flags_outcome"] = outcome
    return list(findings)


def _hub_names(scope: dict) -> list | None:
    """The members of a hub, ``None`` in a single project (the widening's
    WR-hub-gates-13)."""
    from ..hub import is_hub, names

    config = scope.get("config")
    if config is None:
        return None
    if not is_hub(config):
        return None
    return list(names(config))


#: Ordered ``(id, fn(scope) -> problems)`` (plan gate-plan.md 3.2): every
#: problem, of every severity; the measure sorts errors from warnings. The
#: F-CHOICE row is last (plan widen/wave-3/flags-plan.md 3.1): it runs over
#: the whole scope and no class part runs it.
CHECKS = (("S-VALID", _s_valid), ("S-ITEMS", _s_items), ("S-METHOD", _s_method), ("F-CHOICE", _f_choice))


# --------------------------------------------------------------------------
# The measurement


def _owner_of_rel(rel: str, config) -> str:
    for part, part_globs in _class_globs(config).items():
        if _matches(rel, part_globs):
            return PL.owner_of(PARTS[part])
    return PL.owner_of("stories")


def _walled(rel: str) -> bool:
    return rel.startswith(_HOLDOUT_REL)


def _measure(project, subject: str, run: str, *, wait=None, retry="", full=False,
             only="", cycle="", holdout=False) -> dict:
    """The registered ``spec`` measurement (P5): the subject is ignored.
    Measures in the caller's process — the scope is read, never executed —
    and never raises for anything a caller causes."""
    from ..cli.dispatch import Refuse
    from ..config import load
    from ..state import digests
    from ..state.store import root_of

    del wait, retry  # the gate measures in the caller's process
    del subject  # P5: the registered gate answers as ``spec`` whatever it is given
    root = Path(root_of(project))
    config = load(root / ".factory" / "factory.toml")
    cycle_id = PL.cycle_of(root, run=run, cycle=cycle)
    if only and only not in PARTS and only != "flags":
        raise Refuse(f"unknown part {only!r}; the parts are: "
                     f"{', '.join(sorted(PARTS))}, flags")
    # ORCH-832: a folder of the scope that exists and cannot be listed or
    # entered is a named fault, not a silently empty part — the listing and
    # each entry's own lstat tell it from an empty one, and the gate fails
    # with the folder named. The decision to catch is whether ANY folder of
    # the scope is refused, not whether the asked part carries a folder
    # finding: under an interpreter whose file-set walk raises on the
    # refused folder (3.11 to 3.13), the part the refused folder cannot
    # hide and the flag part are read past it with the one tolerant walk
    # (:func:`_scope_past_refused`) and measured as 3.14 measures them (G2
    # of the unit's r2); the part the refused folder CAN hide answers the
    # folder lines alone, through ::_split_walled as now, never with the
    # exception's text.
    # The judged set carries ORCH-961's link places too: a link where a
    # folder of the scope stands names its own fault with them, and a world
    # whose scope holds no link answers as before.
    unreadable = _unreadable_folders(root, config)
    folder_findings = _folder_findings(root, config, only, unreadable)
    sha = ""
    try:
        files, scope = files_of(root, config, full=bool(full), cycle=cycle_id)
    except OSError:
        if not unreadable:
            raise  # no folder of the scope is refused: the error rises as on the base
        if folder_findings:
            # the refused folder can hide the asked part: the gate answers
            # the folder lines alone (G2)
            shown, walled, folder_failures = _split_walled(folder_findings, holdout)
            metrics = _metrics("", only, 0, 0, walled)
            _add_flags_metrics(metrics, root, config, only, None)
            return PL.gate_result(
                _GATE, _GATE, sha,
                passed=False,
                findings=shown,
                failures=folder_failures,
                metrics=metrics,
            )
        # a folder is refused, but cannot hide the asked part: the set is
        # read past the refused folders, and the asked part is measured as
        # 3.14 measures it (G2)
        files, scope = _scope_past_refused(root, config), "full"
    if only and only != "flags":
        wanted = part_of(files, config)
        files = wanted[only]
    if only == "flags":
        # the flag part's own files (plan flags-plan 3.1): the toolchain
        # file, the decision record and the four contracts
        files = _flags_files(root, config)
    existing = [rel for rel in files if (root / rel).is_file()]
    if existing:
        sha = digests.digest(existing, root=root)
    if not files:
        # the nothing-to-check return walls the folder findings as any other:
        # a fault under the holdout wall is not named to a caller it does not
        # admit (D4)
        _shown, walled, folder_failures = _split_walled(folder_findings, holdout)
        metrics = _metrics(scope, only, 0, 0, walled)
        _add_flags_metrics(metrics, root, config, only, None)
        return PL.gate_result(
            _GATE, _GATE, sha,
            passed=False,
            failures=[f"nothing to check: no file in the {scope} scope"
                      + (f" of {only}" if only else "")]
            + folder_failures,
            metrics=metrics,
        )
    check_scope = {"root": root, "files": files, "config": config, "cycle": cycle_id,
                   # F-CHOICE runs over the whole scope or alone as the flag
                   # part; no class part runs it (plan flags-plan 3.1)
                   "run_flags": only in ("", "flags"),
                   "flags_only": only == "flags"}
    findings: list[dict] = list(folder_findings)
    warnings = 0
    for check_id, check in CHECKS:
        if only == "flags" and check_id != "F-CHOICE":
            continue
        for problem in check(check_scope):
            if isinstance(problem, dict):
                # a built finding of the flag row (F-CHOICE): its key, owner
                # and path are the check's own
                findings.append(problem)
                continue
            owner = _owner_of_rel(str(problem.rel), config)
            if problem.severity != "error":
                warnings += 1
                continue
            findings.append(PL.finding(str(problem.rel), f"{check_id}:{problem.code}",
                                       str(problem.message), owner,
                                       # the message is the subject: two problems
                                       # of one file and check are two keys
                                       # (WR-gate-plan-26)
                                       subject=str(problem.message)))
    shown, walled, failures = _split_walled(findings, holdout)
    passed = not (shown or walled)  # the gate fails while a finding is unseen (D4)
    outcome = check_scope.get("flags_outcome")
    metrics = _metrics(scope, only, len(files), warnings, walled)
    # S5 (wf-spec H1): the review's items, by part in scope. With ``--only <part>`` that
    # part alone; ``scenarios`` only for a caller the wall admits; a part whose list
    # cannot be read is left out. The workflow's scripts read ``metrics.items``.
    metrics["items"] = {
        part: one for part in (list(PARTS) if not only else ([] if only == "flags" else [only]))
        for one in [items(str(root), _GATE, part)]
        if one is not None and (part != "scenarios" or holdout)
    }
    # F-CHOICE's nine keys (plan flags-plan 3.1), one statement of its own:
    # the dict literal above is not edited.
    _add_flags_metrics(metrics, root, config, only, outcome)
    # the flag part with nothing to measure is the gate's nothing-to-check:
    # taken only while the outcome carries no finding either, so the
    # no_detected path is never masked (plan flags-plan 3.1; findings
    # WR-flags-plan-9, WR-flags-plan-C1-2)
    if only == "flags" and not metrics["flags"]["ran"] \
            and not metrics["flags"]["unmeasured"] \
            and not (outcome.findings if outcome is not None else []):
        return PL.gate_result(
            _GATE, _GATE, sha,
            passed=False,
            failures=["nothing to check: the flag part has no check to run"],
            metrics=metrics,
        )
    evidence_path = ""
    if sha:
        # the evidence record carries metrics.flags on every path (finding
        # WR-flags-plan-12)
        from ..flags.plan_checks import evidence_form

        evidence_path = PL.stamp(
            root, gate=_GATE, subject=_GATE, sha=sha, passed=passed,
            evidence_metrics={"flags": evidence_form(metrics["flags"])})
    return PL.gate_result(
        _GATE, _GATE, sha,
        passed=passed,
        failures=failures,
        findings=shown,
        metrics=metrics,
        evidence=evidence_path,
    )


def _flags_files(root: Path, config) -> list[str]:
    """The flag part's files (plan flags-plan 3.1): the toolchain file, the
    decision record its ``[flags]`` names and the four contract files,
    each resolved by its id (finding WR-flags-plan-21). A file that cannot
    be read leaves the list: F-CHOICE's own findings or unmeasured lines
    say what is wrong."""
    from ..state import digests
    from ..state.artifacts import path_for
    from ..state.toolchain import TOOLCHAIN_REL

    try:
        every = set(digests.spec_file_set(root))
    except OSError:
        # a folder of the scope is refused and this interpreter's file-set
        # walk raises on it (3.11 to 3.13): the set is read past the
        # refused folders with the one tolerant walk, as 3.14 reads it
        every = set(_scope_past_refused(root, config))
    out = [rel for rel in every if rel == str(TOOLCHAIN_REL)]
    import tomllib

    decision = ""
    contract_ids: list[str] = []
    try:
        table = tomllib.loads((root / TOOLCHAIN_REL).read_text(encoding="utf-8")).get(
            "flags", {})
        decision = str(table.get("decision", "") or "")
        contracts = table.get("contracts")
        if isinstance(contracts, dict):
            contract_ids = [str(one) for one in contracts.values()]
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError, ValueError):
        pass  # F-CHOICE's own finding or unmeasured line says what is wrong
    for ident in [decision, *contract_ids]:
        if not ident:
            continue
        located = path_for(ident)
        if located and located[1] in every:
            out.append(located[1])
    return sorted(set(out))


def _add_flags_metrics(metrics: dict, root: Path, config, only: str, outcome) -> None:
    """``metrics["flags"]``: the nine keys of
    :mod:`vsdd.flags.plan_checks`, on every path (RESOLUTIONS-state P7)."""
    from ..flags import plan_checks as PC

    if outcome is not None:
        metrics["flags"] = dict(outcome.metrics)
        return
    state, _flags = PC.flags_state(config)
    metrics["flags"] = PC.build_metrics(state, [])


def _split_walled(findings: list[dict], holdout: bool) -> tuple[list[dict], int, list[str]]:
    """D4: a finding under ``.factory/holdout/`` is printed only to a caller
    the wall rule admits; the others are counted, one failure line says who
    sees them, and the gate fails. The findings the caller may see are the
    failure lines either way."""
    shown = [one for one in findings if holdout or not _walled(one["location"]["path"])]
    walled = len(findings) - len(shown)
    failures: list[str] = []
    if walled:
        failures.append(
            f"{walled} findings are inside the holdout wall; the product-owner runs: "
            "vsdd gate spec --only scenarios"
        )
    failures.extend(one["title"] for one in shown)
    return shown, walled, failures


def _metrics(scope: str, only: str, files: int, warnings: int, walled: int) -> dict:
    return {"scope": scope, "part": only, "files": files, "warnings": warnings,
            "walled": walled}


def items(project, workflow, subject, cycle: str = "") -> list[str] | None:
    """P8: the sorted paths of the files in the ``spec`` gate's scope now; a
    ``subject`` that is a part name gives that part, any other every part
    but ``scenarios``. ``None`` when the list cannot be read. ``cycle``
    names the cycle the verdict judges: the read is that cycle's, so a
    hotfix cycle open beside the judged one does not leave the list
    unreadable (fix-feature-close-packet-C2-1). A named cycle whose record
    is closed reads ``None``: the checkpoint of a run in a closed cycle
    holds, as it did when the one open cycle was the only read (ORCH-1811)."""
    from ..config import load
    from ..state.cycles import cycle_read
    from ..state.store import root_of

    try:
        root = Path(root_of(project))
        config = load(root / ".factory" / "factory.toml")
        cycle_id = PL.cycle_of(root, cycle=cycle)
        if cycle and (cycle_read(root, cycle) or {}).get("closed"):
            return None  # ORCH-1811: a closed cycle is judged by no read
        # ORCH-832: a folder of the scope that exists and cannot be listed
        # or entered is not an empty part. The reader answers None when the
        # folder can hide a file of the asked part — the list cannot be
        # read, and the close's own fault holds — and the parts it cannot
        # hide it answers as on the readable base: the set is read past the
        # refused folder, whose paths the finding stands in for. A link in
        # the place of a folder of the scope hides the part the same way
        # (ORCH-961): the walk never follows a link, and the fault the gate
        # names is the reader's answer here.
        unreadable = _unreadable_folders(root, config)
        wanted = [subject] if subject in PARTS else ["product", "architecture", "ux"]
        if any(set(hidden) & set(wanted) for hidden in unreadable.values()):
            return None
        try:
            files, _scope = files_of(root, config, full=True, cycle=cycle_id)
        except OSError:
            files = _scope_past_refused(root, config)
        parts = part_of(files, config)
        if subject in PARTS:
            return sorted(parts[subject])
        out: list[str] = []
        for name, part_files in parts.items():
            if name != "scenarios":
                out.extend(part_files)
        return sorted(set(out))
    except Exception:  # noqa: BLE001 - P8 answers None, it never raises
        return None


def _refusal_subject(_project, _subject, _run, _keywords) -> str:
    """Every refused path answers gate and subject ``spec`` (3.1)."""
    return _GATE


# The gate name sits on the bare function before wrapping: ``guarded`` reads
# ``fn.gate``, never the wrapper's attribute.
_measure.gate = _GATE
measure = PL.guarded(_measure, gate=_GATE, subject=_refusal_subject,
                     refusal_line=_refusal_line)

from ..state.gate_evidence import register_gate  # noqa: E402

register_gate("spec", measure)

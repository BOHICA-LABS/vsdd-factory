"""The status section ``readiness`` (ORCH-585): a path class a readiness
chore's method writes in while the class holds no glob.

The section's ``checks`` verb (C1-4): what needs git here is a check of the
command, never a part of the status object — the object stays file reads
(topics/status-report.md, D4). The verb reads the toolchain file's plan
(:func:`state.toolchain.planned_lines`, the reading the specification
gate's S-METHOD already makes), the empty-repository minimum's own scoping
(:func:`state.toolchain._green_scoping`) and the approval of the
specification (:func:`state.decisions.spec_approved`), and only where a row
can stand does it ask the plan's own facts for the lack (r2-C2-2:
:func:`gates.planlib.lacks` is not asked by the status — that reading
reaches :func:`state.worktrees.target_head`, which fetches in pr mode):
:func:`gates.planlib._has_remote` and :func:`gates.planlib._ci_required`
for the CI row, neither of which needs the head, and
:func:`gates.planlib._has_source_file` and
:func:`gates.planlib._scaffold_done` over the files tracked at the
integration branch as it stands locally — a ``git ls-tree`` at the local
branch, in pr mode at the tracking ref as it stands, never fetched — for
the scaffold row. The verb starts no network call, writes no ref, and reads
nothing more where neither row can stand. A class that holds a glob — in
the configuration or in the toolchain file's plan — and a lack that cannot
arise, say nothing; before the specification is approved the minimum is
what names ``[paths].manifests``.
"""

from __future__ import annotations

import json
import subprocess

__all__: list[str] = []

#: The glob init writes where a remote stands and no pipeline file is found
#: (ORCH-585, part 2 (c)): the value the write hook's own refusal names.
_CI_GLOB = ".github/**"

#: The first manifest of each ecosystem detection names (C1-1): the fix
#: line names one only where the ecosystem is known — the project's own
#: languages (detection's ``project.languages``), else the test command's
#: own words. Where no ecosystem stands the text asks the person to name
#: the file the scaffold chore writes, and no file is guessed.
_MANIFESTS = {
    "python": ("pyproject.toml",),
    "rust": ("Cargo.toml", "Cargo.lock"),
    "go": ("go.mod", "go.sum"),
    "typescript": ("package.json", "package-lock.json"),
}

#: A word of a test command that names its ecosystem, when the project's
#: languages name none.
_TEST_WORDS = {
    "cargo": "rust",
    "pytest": "python",
    "python": "python",
    "unittest": "python",
    "npm": "typescript",
    "pnpm": "typescript",
    "yarn": "typescript",
    "go": "go",
}


def checks(root, obj, inv) -> list[dict]:
    """One problem per empty class of a standing readiness lack: ``ci``
    where a remote stands and CI is not arranged (``delivery.ci`` ``none``,
    no delivered CI chore) and the scaffold's ``manifests`` where the
    specification is approved, the project is an empty repository by the
    minimum's own scoping and the readiness lists the scaffold. A class
    counts as held where the configuration holds a glob or the toolchain
    file's plan supplies one. The text names the class and says why a chore
    of that method will be refused there; the fix is the person's own line
    (a problem's remedy never edits ``factory.toml`` by an agent's hand).
    The file reads come first: where neither row can stand the readiness
    part returns ``[]`` and asks nothing more, and a ``vsdd status`` call
    starts no network call and writes no ref, in every state (r2-C2-2).
    The verb itself returns the plan's waited problem first, read by its
    own helper (:func:`_waited`, ORCH-997), followed by the helper's rows
    (:func:`_readiness`)."""
    del obj, inv  # the configuration is read afresh; the object carries no fact of this
    from .store import root_of

    root = root_of(root)
    out: list[dict] = _waited(root)
    out.extend(_readiness(root))
    return out


def _waited(root) -> list[dict]:
    """ORCH-997: the plan's waited sentence, read by one command a person
    meets after the approval — the status's readiness part. While the
    source line waits (the class classes no file of the project yet) the
    status says so, in the plan's own words, until a file of the class
    exists and the next survey applies the line. Empty where the plan
    holds no line back. The fix names what a person can do and nothing
    that cannot come about (ORCH-1444; the words of ORCH-1602, the ruling
    of 2026-12-08): a regular file the planned globs name that no class
    above claims, read as the walls read it, makes the next survey apply
    the line; a file in a nested repository that no ``[[repo]]`` entry
    names, behind a link, or under ``.git`` or ``.factory`` is of no
    class. At a hub the fix says that a member that is a repository of
    its own without ``[paths]`` of its own reads the hub's table from its
    own root — the clause no fix line carries at a single project."""
    from .toolchain import _MEMBER_CLAUSE, planned_lines

    plan = planned_lines(root)
    waited = list(plan.get("waited") or [])
    out: list[dict] = []
    if waited:
        # the one reading of the hub (the check of co-final-product-283-r3,
        # ORCH-1602): the sentence the application built already knows the
        # project is a hub — its waited line carries the member's clause at
        # a hub alone — so the plan the status holds is asked no second
        # time, and no handler of a failed reading stands here
        hub = any(one.endswith(_MEMBER_CLAUSE) for one in waited)
        out.append({
            "code": "readiness_source_waits",
            "text": "the toolchain file's plan holds a line back: "
                    + " ".join(waited),
            "fix": "a regular file the planned globs name that no class "
                   "above claims, read as the walls read it, makes the "
                   "next survey apply the line; a file in a nested "
                   "repository that no [[repo]] entry names, behind a "
                   "link, or under .git or .factory is of no class"
                   + (_MEMBER_CLAUSE if hub else ""),
        })
    return out


def _readiness(root) -> list[dict]:
    """The standing readiness lacks — the verb's own body: the CI row and
    the scaffold row, their openness read before any ask beyond the file
    reads the rows stand on."""
    from ..config import ConfigError, load as load_config
    from ..gates.planlib import REFUSALS

    try:
        config = load_config(root / ".factory" / "factory.toml")
        planned, planned_test = _planned(root)
        out: list[dict] = []
        ci_open = _empty(config, "ci") and "ci" not in planned
        scaffold_open = (
            _empty(config, "manifests")
            and "manifests" not in planned
            and _approved(root)
            and _green_scoping(root)
        )
        if not ci_open and not scaffold_open:
            return []
        from ..gates import planlib

        if (ci_open and planlib._has_remote(root)
                and not planlib._ci_required(root, config)):
            out.append({
                "code": "readiness_class_empty",
                "text": (
                    "the CI chore's method writes in the path class ci, and "
                    "[paths] holds no glob for it: the chore's files under "
                    ".github/ match no class and the write is refused"
                ),
                "fix": f"vsdd config set paths.ci '[\"{_CI_GLOB}\"]'",
            })
        if scaffold_open and _lacks_scaffold(root, config):
            out.append(_manifests_problem(config, planned_test))
        return out
    except (*REFUSALS, ConfigError):
        # a configuration, a store or a closure that cannot be read is no
        # problem of this row: the sections' loop carries what raised
        # (plan 3.3: check_failed naming the section)
        return []


def _lacks_scaffold(root, config) -> bool:
    """The scaffold lack (r2-C2-2), asked through planlib's own facts and
    never through :func:`gates.planlib.lacks`: the two facts its ``scaffold``
    arm asks — :func:`gates.planlib._has_source_file` and
    :func:`gates.planlib._scaffold_done` — over the files tracked at the
    integration branch as it stands locally. Where ``[paths].source`` names
    no glob, or no ref resolves locally, the row is silent: a status that
    cannot measure is silent."""
    from ..gates import planlib

    source_globs = [str(one) for one in (config.get("paths", "source") or [])]
    if not source_globs:
        return False
    files = _tracked_locally(root, config)
    if files is None:
        return False
    return (not planlib._has_source_file(root, config, files, source_globs)
            and not planlib._scaffold_done(root))


def _tracked_locally(root, config) -> set[str] | None:
    """Every file tracked at the integration branch as it stands locally
    (r2-C2-2), worktree-relative: the local branch in local mode, the
    tracking ref in pr mode — read, never fetched. ``None`` where no ref
    resolves (the row says nothing) or where git itself fails. The rule
    this copies is :func:`state.worktrees.target_head`, the integration
    target's other definition, until that module's owner gives the reading
    one home (r3-C1-3). The child's environment is
    :func:`state.gitrun._environment`'s, so the caller's ``GIT_DIR`` moves
    no answer (ORCH-1415, ruling (P4))."""
    from .gitrun import _environment
    from .remotes import branch_remote

    data = getattr(config, "data", config)
    branches = data.get("branches", {}) if isinstance(data, dict) else {}
    integration = str(branches.get("integration", "develop")
                      if isinstance(branches, dict) else "develop")
    delivery = data.get("delivery", {}) if isinstance(data, dict) else {}
    mode = (delivery.get("mode", "pr") if isinstance(delivery, dict) else "pr")
    if mode == "pr":
        choice = branch_remote(root, integration)
        if not choice.ok:
            return None
        ref = f"refs/remotes/{choice.remote}/{integration}"
    else:
        ref = integration
    try:
        raw = subprocess.run(
            ["git", "ls-tree", "-r", "--name-only", "-z", ref],
            cwd=str(root), check=True, capture_output=True, text=True,
            env=_environment(),
        ).stdout
    except (subprocess.SubprocessError, OSError):
        return None
    return {one for one in raw.split("\0") if one}


def _planned(root) -> tuple[set[str], str]:
    """The toolchain file's plan, read as the specification gate reads it
    (:func:`state.toolchain.planned_lines`): the path classes it supplies
    and its test command. A file that is absent or refused whole supplies
    nothing (the state is ``none`` or ``refused``, the lines empty)."""
    from .toolchain import planned_lines

    plan = planned_lines(root)
    classes: set[str] = set()
    test = ""
    for line in plan.get("lines", []):
        value = line.get("value")
        if not value:
            continue
        if line.get("table") == "paths":
            classes.add(str(line.get("key")))
        elif line.get("table") == "commands" and line.get("key") == "test":
            test = str(value)
    return classes, test


def _approved(root) -> bool:
    """Whether the specification is approved (C1-1): before the approval the
    empty repository's minimum is what names ``[paths].manifests``, at
    validate, at the specification's gate and at the spec close."""
    from .decisions import spec_approved

    approved, _reason = spec_approved(root)
    return approved


def _green_scoping(root) -> bool:
    from .toolchain import _green_scoping

    return _green_scoping(root)


def _manifests_problem(config, planned_test: str) -> dict:
    """The scaffold's row (C1-1): a manifest is named where the ecosystem is
    known — the project's languages, else the toolchain file's test
    command — and where it is not, the text asks the person to name the file
    the scaffold chore writes. The line is one JSON list over the names
    (r2-C2-1: two names are two elements, not one comma inside the quotes)."""
    names = _known_manifests(config, planned_test)
    text = (
        "the scaffold chore's method writes the first manifest, and "
        "[paths] holds no glob for manifests: the manifest at the "
        "worktree's root matches no class and the write is refused"
    )
    if not names:
        return {
            "code": "readiness_class_empty",
            "text": text + "; name the file the scaffold chore writes",
            "fix": "name the file the scaffold chore writes under [paths].manifests",
        }
    listed = json.dumps(list(names))
    return {
        "code": "readiness_class_empty",
        "text": text,
        "fix": f"vsdd config set paths.manifests '{listed}'",
    }


def _known_manifests(config, planned_test: str) -> list[str]:
    """The manifest names of the project's ecosystem, where the ecosystem is
    known (C1-1): detection's own languages, else the toolchain file's test
    command (r2-C2-1: the configuration's test command is no witness — the
    minimum's scoping is false wherever it is set); nothing where no
    witness stands."""
    data = getattr(config, "data", {})
    languages = list((data.get("project") or {}).get("languages") or [])
    if not languages:
        hinted = _hinted_language(planned_test)
        if hinted:
            languages = [hinted]
    names: list[str] = []
    for language, known in _MANIFESTS.items():
        if language in languages:
            for name in known:
                if name not in names:
                    names.append(name)
    return names


def _hinted_language(command: str) -> str:
    """The ecosystem one word of the test command names, "" where none does."""
    tokens = set(str(command or "").split())
    for word, language in _TEST_WORDS.items():
        if word in tokens:
            return language
    return ""


def _empty(config, key: str) -> bool:
    """Whether the configuration's path class ``key`` holds no glob."""
    data = getattr(config, "data", config)
    section = data.get("paths") or {}
    held = section.get(key) if isinstance(section, dict) else None
    return not (
        isinstance(held, list)
        and any(isinstance(one, str) and one for one in held)
    )

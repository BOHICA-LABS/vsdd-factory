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

    findings: list = []
    ran: set = set()
    unmeasured: list = []
    for name in names:
        one = PC.choice(scope["root"], repo=name)
        findings.extend(dict(row, title=f"{name}: {row.get('title', '')}")
                        for row in one.findings)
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
    files, scope = files_of(root, config, full=bool(full), cycle=cycle_id)
    if only and only != "flags":
        wanted = part_of(files, config)
        files = wanted[only]
    if only == "flags":
        # the flag part's own files (plan flags-plan 3.1): the toolchain
        # file, the decision record and the four contracts
        files = _flags_files(root, config)
    sha = ""
    existing = [rel for rel in files if (root / rel).is_file()]
    if existing:
        sha = digests.digest(existing, root=root)
    if not files:
        metrics = _metrics(scope, only, 0, 0, 0)
        _add_flags_metrics(metrics, root, config, only, None)
        return PL.gate_result(
            _GATE, _GATE, sha,
            passed=False,
            failures=[f"nothing to check: no file in the {scope} scope"
                      + (f" of {only}" if only else "")],
            metrics=metrics,
        )
    check_scope = {"root": root, "files": files, "config": config, "cycle": cycle_id,
                   # F-CHOICE runs over the whole scope or alone as the flag
                   # part; no class part runs it (plan flags-plan 3.1)
                   "run_flags": only in ("", "flags"),
                   "flags_only": only == "flags"}
    findings: list[dict] = []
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

    every = set(digests.spec_file_set(root))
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


def items(project, workflow, subject) -> list[str] | None:
    """P8: the sorted paths of the files in the ``spec`` gate's scope now; a
    ``subject`` that is a part name gives that part, any other every part
    but ``scenarios``. ``None`` when the list cannot be read."""
    from ..config import load
    from ..state.store import root_of

    try:
        root = Path(root_of(project))
        config = load(root / ".factory" / "factory.toml")
        cycle_id = PL.cycle_of(root)
        files, _scope = files_of(root, config, full=True, cycle=cycle_id)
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
measure = PL.guarded(_measure, gate=_GATE, subject=_refusal_subject)

from ..state.gate_evidence import register_gate  # noqa: E402

register_gate("spec", measure)

"""What the planning gates share (plan widen/wave-2/gate-plan.md 3.1; plan
gates.md 3.1). Not named ``gate_*``: the records' registry imports those by
file name.

Here live the shapes (``gate_result`` and its finding cap), the refusal
wrapper (``guarded``), the cycle resolver (``cycle_of``), the holdout-wall
rule (``reads_holdout``, rule R1 of ``RESOLUTIONS-gates.md`` 4), the owners
and methods read from the shipped tables (``owner_of``, ``impl_method``),
the readiness lacks (D9), and the scope helpers (D3) the ``spec`` gate's
parts share. Every planning gate answers one object valid against
``gate-result`` and writes one evidence record for what it measured.
"""

from __future__ import annotations

import functools
import subprocess
from pathlib import Path

from .gatelib import capped_failures, record_path

#: The result's finding cap (plan gate-plan.md 3.1); ``metrics.findings_total``
#: carries the true count beyond it.
FINDINGS_MAX = 40

#: D8: a story over 13 points is two stories; a ``trivial`` route over
#: ``FEATURE_ROUTE.STORY_FILES_MAX`` files is not trivial. Constants, not
#: keys (D8): other numbers change two lines.
STORY_POINTS_MAX = 13

#: The fallbacks of the shipped configuration (5.1): the wave limit and the
#: convergence passes when ``factory.toml`` carries none. One home here, so
#: no gate retypes the number.
DEFAULT_STORIES_PER_WAVE = 24
DEFAULT_CONVERGENCE_PASSES = 3

#: The readiness lacks (D9) and the resolved method of the ``chore`` story
#: that meets each. One home of the pairing; the kinds live in the shipped
#: ``artifacts.toml`` and the methods' agents in the roster.
READINESS = {"scaffold": "repo-setup", "harness": "toolchain", "ci": "ci"}
READINESS_ORDER = ("scaffold", "harness", "ci")

_CANNOT_TELL_EMPTY = "cannot tell whether the repository is empty"

#: The plan checks' rows, ``(id, scopes, fn)`` (plan gate-plan.md 3.3):
#: :mod:`gate_plan` — the gate that runs them, where the rows' functions
#: live — replaces this with its table at import. The name is defined here
#: so a reader sees an empty table, not a missing attribute, before that.
PLAN_CHECKS: tuple = ()


class PlanRefused(Exception):
    """The gate cannot measure; ``code`` is the machine-readable cause and
    ``message`` the one line the result carries."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class GrammarProblems(Exception):
    """A measured input failed its grammar: ``problems`` are the failure
    lines of a ``passed: false`` answer — never an ``ok: false`` refusal."""

    def __init__(self, problems: list[str]):
        super().__init__("; ".join(str(one) for one in problems))
        self.problems = list(problems)


# --------------------------------------------------------------------------
# The result shape


def gate_result(
    gate: str,
    subject: str,
    sha: str,
    *,
    ok: bool = True,
    passed: bool,
    failures=(),
    findings=(),
    metrics=None,
    evidence: str = "",
    unit=None,
    extra=None,
) -> dict:
    """One planning gate's result, valid against ``gate-result`` (plan
    gate-plan.md 3.1): every path carries ``ok``, ``gate``, ``subject``,
    ``passed``, ``sha``, ``evidence``, ``failures``, ``findings``,
    ``metrics`` with ``findings_total``, and ``error`` — ``""`` or the first
    failure. ``unit`` only where a table says (a ``--story`` pass)."""
    failure_lines = capped_failures(failures)
    found = list(findings)
    built: dict = {
        "ok": bool(ok),
        "gate": gate,
        "subject": subject,
        "passed": bool(passed),
        "sha": sha,
        "evidence": evidence,
        "failures": failure_lines,
        "findings": found[:FINDINGS_MAX],
        "metrics": dict(metrics or {}),
    }
    built["metrics"]["findings_total"] = len(found)
    if unit is not None:
        built["unit"] = unit
    if extra:
        built.update(extra)
    if failure_lines:
        built["error"] = built.get("error") or failure_lines[0]
    else:
        built.setdefault("error", "")
    return built


def _message_of(exc: Exception) -> str:
    return f"{type(exc).__name__}: {exc}"


def finding(rel: str, code: str, message: str, owner: str, *,
            category: str = "spec", severity: str = "error",
            subject: str = "") -> dict:
    """One valid finding for the result (schema ``finding``): the gate routes
    the fix by ``owner``, the roster agent that owns the file or the check.
    ``subject`` — the one thing the finding is about when its check can find
    several of one kind (a cited contract id, a missing dependency, a wave) —
    is carried by the key, ``code:rel:subject``, so two subjects of one check
    are two findings with two keys (WR-gate-plan-26). Without it the key
    keeps today's text, ``code:rel``: no stored key of a check with one
    subject changes. Either way the key is at most the 200 characters the
    schema ``finding`` allows."""
    return {
        "key": (f"{code}:{rel}:{subject}" if subject else f"{code}:{rel}")[:200],
        "title": message[:160],
        "severity": "high" if severity == "error" else "low",
        "category": category,
        "scope": "spec",
        "owner": owner,
        "location": {"path": rel},
        "spec_ref": "",
        "repro": "",
        "observed": message[:600],
        "expected": "",
    }


def guarded(fn, *, gate: str = "", subject=None, refusal_line=None):
    """Make a measure of this library: the wrapped function takes
    ``(project, subject, run, **keywords)`` and answers one gate result
    without raising for anything a caller causes (plan gate-plan.md 3.1). A
    :class:`PlanRefused`, a store, artifact, registry, policy, worktree or
    admission refusal, and any ``OSError``, become ``ok: false`` whose
    ``error`` names the class and the message. ``ConfigError`` and the
    dispatcher's :class:`Refuse` pass through: the first is exit 2 by
    itself, the second is a usage error.

    The gate and subject of the refusal come from the module, not the
    caller: ``gate`` names the gate here (or ``fn.gate``, set on the bare
    function before wrapping — never on the wrapper, which ``guarded``
    does not read), and ``subject`` is a callable
    ``(project, subject, run, keywords) -> str`` that fills the subject of
    every refused path; without it the caller's subject echoes.

    ``refusal_line`` is optional and of the module too: a callable
    ``(exception, keywords) -> str`` that answers the failure line of a
    refused path in place of the class and message — the holdout wall's
    fold of C1-4, where a message that names a path inside the wall is
    read only by a caller the wall admits. Without it the line is the
    class and the message, as everywhere else."""

    @functools.wraps(fn)
    def wrapper(project, subject_arg: str = "", run: str = "", **keywords):
        try:
            return fn(project, subject_arg, run, **keywords)
        except REFUSALS as exc:
            refusal_subject = subject_arg
            if subject is not None:
                try:
                    refusal_subject = str(subject(project, subject_arg, run,
                                                  keywords) or "")
                except REFUSALS:  # the subject's own read failing changes nothing
                    refusal_subject = subject_arg
            line = _message_of(exc) if refusal_line is None \
                else str(refusal_line(exc, keywords))
            return gate_result(
                gate or getattr(fn, "gate", ""),
                refusal_subject,
                "",
                ok=False,
                passed=False,
                failures=[line],
            )

    return wrapper


def stamp(project, *, gate: str, subject: str, sha: str, passed: bool,
          evidence_metrics=None) -> str:
    """Write the measured result's one evidence record, last (plan
    gate-plan.md 3.1); returns the record path. A refused or busy write
    rises, so the gate answers ``ok: false``, never a pass without its
    record (T2). No record without a commit-sized digest. With
    ``evidence_metrics``, the record's ``metrics`` object carries it (the
    flag part's ``PC.evidence_form``, RESOLUTIONS-state P7)."""
    from ..state.gate_evidence import evidence_write

    if len(str(sha)) < 12:
        return ""
    record = {"gate": gate, "subject": subject, "sha": sha, "passed": bool(passed)}
    if evidence_metrics:
        record["metrics"] = evidence_metrics
    evidence_write(project, record)
    return record_path(project, subject, gate, sha)


# --------------------------------------------------------------------------
# Shared resolvers


def cycle_of(project, *, run: str = "", cycle: str = "") -> str:
    """The cycle the gate measures (plan gate-plan.md 3.1): the run's cycle,
    else ``--cycle``, else the one open cycle. An unknown or unsafe cycle,
    and several open cycles with none given, are usage errors (exit 2)."""
    from ..cli.dispatch import Refuse
    from ..state.cycles import cycle_read, cycles_open
    from ..state.runs import run_require
    from ..state.store import safe_segment

    if run:
        record = run_require(project, run)
        return str(record.get("cycle", ""))
    if cycle:
        if not safe_segment(cycle) or safe_segment(cycle) != cycle:
            raise Refuse(f"{cycle!r} is not a cycle id")
        if cycle_read(project, cycle) is None:
            raise Refuse(f"no cycle {cycle!r}")
        return cycle
    open_cycles = cycles_open(project)
    if len(open_cycles) > 1:
        ids = ", ".join(str(one.get("id", "")) for one in open_cycles)
        raise Refuse(f"several cycles are open ({ids}); add --cycle <id>")
    if not open_cycles:
        raise Refuse("no open cycle; pass --cycle <id>")
    return str(open_cycles[0].get("id", ""))


def reads_holdout(inv) -> bool:
    """Rule R1 of ``RESOLUTIONS-gates.md`` 4: who may see a finding from
    inside the holdout wall. The call without a caller key and on a
    terminal, and the agent whose wall row is no spike row and holds no
    ``holdout`` in ``read_deny``. A marker that cannot be read, a policy
    table that does not parse, and an unknown caller are denied."""
    if not inv.caller_key:
        return bool(inv.stdin_tty)
    from ..hooks.policy import PolicyInvalid, tables
    from ..state.callers import caller
    from ..state.store import StoreCorrupt

    try:
        marker = caller(inv.caller_key, project=inv.root)
    except StoreCorrupt:
        # ORCH-1845: a marker that cannot be read is denied, as the rule's
        # own description says — the fold and the ordinary exit, never an
        # internal error. callers.caller raises for a marker without a
        # session_id (a damaged store); the wall's word answers through the
        # printers' fold, level in validate, status and the spec gate.
        return False
    if not marker:
        return False
    try:
        row = tables().row(str(marker.get("agent_type", "")))
    except PolicyInvalid:
        return False
    if row.spike:
        return False
    denied = row.get("read_deny", [])
    return "holdout" not in (denied if isinstance(denied, list) else [])


def owner_of(class_name: str) -> str:
    """The roster agent that owns a class's files: the first writer of the
    shipped classes table's row (one home: ``classes.toml``)."""
    from ..policy import load as load_policy

    row = load_policy("classes").get(class_name, {})
    writer = row.get("writer", "") if isinstance(row, dict) else ""
    return str(writer).split("(")[0].split()[0].strip(":;,.")


def impl_method(meta: dict) -> str:
    """A story's resolved implement-stage method (one home): the story's
    ``impl_method``, else the kind row's; empty when the kind has no
    implement stage. Tied to ``story_unit.build``'s resolution by T3."""
    kind = str(meta.get("kind", "") or "")
    return str(meta.get("impl_method") or kind_row(kind).get("implement_method", "") or "")


def kind_row(kind: str) -> dict:
    """The shipped kind row (one home of the ``story_unit`` table read): the
    ``[[story-kind]]`` row of ``artifacts.toml``, empty without one."""
    from ..state.story_unit import _kind_row

    return _kind_row(kind)


def depend_ids(meta: dict) -> list[str]:
    """A story's ``depends_on`` as a list of ids (one home; the plan gate and
    the layering read the same cell the same way)."""
    raw = meta.get("depends_on", "")
    if isinstance(raw, (list, tuple)):
        return [str(one).strip() for one in raw if str(one).strip()]
    return [one.strip() for one in str(raw or "").split(",") if one.strip()]


def natural(story_id: str):
    """The natural id order (D11): ``S-2`` before ``S-10`` — the catalogue's
    own comparator, one home here for the wave ordering (WR-gate-plan-23)."""
    from ..state.catalogue import _natural

    return _natural(str(story_id))


def priority(meta: dict) -> tuple:
    """A story's wave-order key (D11): the priority class, then the id in
    natural order — ``S-2`` before ``S-10``."""
    raw = str(meta.get("priority", "") or "")
    number = {"P0": 0, "P1": 1, "P2": 2}.get(raw, 0)
    return (number, natural(str(meta.get("id", ""))))


def admitted_by(root, cycle: str, story: str) -> str:
    """Who admitted the story: the closure's ``admitted_by``, ``""`` when
    the story is not admitted (one home; D11 reads it twice)."""
    from ..state.cycles import closure_read

    closure = closure_read(root, cycle, "story", story) or {}
    return str(closure.get("admitted_by", "") or "")


def stored_delta(project, cycle: str) -> dict:
    """The stored change analysis: the ``delta`` key of the cycle's
    ``feature`` closure, ``{}`` when none is stored."""
    from ..state.cycles import closure_read

    closure = closure_read(project, cycle, "feature", "") or {}
    delta = closure.get("delta")
    return delta if isinstance(delta, dict) else {}


def story_meta(project, story: str) -> tuple[dict, str]:
    """One story's frontmatter and project-relative path, ``({}, "")``
    without the file."""
    from ..state.artifacts import ArtifactError, load_artifact

    try:
        artifact = load_artifact(project, story)
    except ArtifactError:
        return {}, ""
    if artifact.kind != "story":
        return {}, ""
    return dict(artifact.frontmatter), artifact.rel


def stories_of(project, cycle: str) -> list[dict]:
    """The cycle's stories (T7): every story artifact whose ``cycle`` is the
    cycle's id, in id order; a ``dropped`` status is out."""
    from ..state.catalogue import entries

    found: list[dict] = []
    for entry in entries(project, "story"):
        meta = entry.frontmatter if isinstance(entry.frontmatter, dict) else {}
        if str(meta.get("cycle", "")) != cycle:
            continue
        if str(meta.get("status", "")) == "dropped":
            continue
        found.append({"id": str(entry.id or meta.get("id", "")), "rel": entry.rel,
                      "meta": dict(meta), "readable": bool(entry.readable)})
    return found


def stored_route(project, cycle: str) -> str:
    """The cycle's stored route (record cycle): ``""`` when the cycle is
    unknown or carries none."""
    from ..state.cycles import cycle_read

    record = cycle_read(project, cycle) or {}
    return str(record.get("route", "") or "")


def _plan_scope(project, cycle: str) -> str:
    """P5: ``surveys.plan.plan_scope`` answers ``delta`` or ``full``; while
    survey-plan is not on the stack the scope is ``full`` (plan gate-plan.md
    D3, "absent: full")."""
    try:
        from ..state.surveys.plan import plan_scope
    except ImportError:
        return "full"
    return plan_scope(project, cycle)


# --------------------------------------------------------------------------
# The readiness lacks (D9)


def _head_files(root: Path, config) -> set[str]:
    """Every file tracked at the integration branch's head, worktree-relative.
    The configuration in force is the caller's: at a hub the measure runs
    once a ``[[repo]]`` entry, over the member's view and its own head,
    where no ``.factory/factory.toml`` of the member's own is there to load
    (fix-scaffold-lack-C1-3, the widening's ORCH-428). The child's
    environment is :func:`state.gitrun._environment`'s, so the caller's
    ``GIT_DIR`` moves no answer (ORCH-1415, ruling (P4))."""
    from ..state.gitrun import _environment
    from ..state.worktrees import WorktreeError, target_head

    try:
        _, head = target_head(root, config)
    except WorktreeError as exc:
        raise PlanRefused("no_integration_head", f"{_CANNOT_TELL_EMPTY}: {exc}") from exc
    try:
        raw = subprocess.run(
            ["git", "ls-tree", "-r", "--name-only", "-z", head],
            cwd=str(root), check=True, capture_output=True, text=True,
            env=_environment(),
        ).stdout
    except (subprocess.SubprocessError, OSError) as exc:
        raise PlanRefused("no_integration_head", f"{_CANNOT_TELL_EMPTY}: {exc}") from exc
    return {one for one in raw.split("\0") if one}


def _tracked_at(head_files: set[str], globs: list[str]) -> list[str]:
    from ..globs import glob_regex

    patterns = [glob_regex(str(one)) for one in globs]
    return [rel for rel in head_files if any(p.fullmatch(rel) for p in patterns)]


#: What a document is, for the lack ``scaffold`` (ORCH-373): a lower-cased
#: name that ends one of the suffixes, or whose part before the first ``.``
#: or ``-`` is one of the stems — and then either the name holds no other
#: dot (``README``, ``LICENSE-MIT``, ``Copying``) or the stem is written in
#: upper-case letters only in its own spelling (``COPYING.LESSER``); a bare
#: upper-case name the stems do not name (``NEWS``, ``TODO``) is a document
#: too. A stem that a code suffix follows is the product's source again
#: (``license.py``, ``readme-gen.sh``). The list is short on purpose: a name
#: it does not name counts as a source file of the product.
_DOCUMENTS = (
    # the suffixes, each with its separating dot
    (".md", ".markdown", ".txt", ".rst", ".adoc"),
    # the stems of the document names, before any ``.`` or ``-`` tail:
    # licences and notices, a readme, a changelog, credits, contribution
    # guides
    ("license", "licence", "copying", "notice",
     "readme", "changelog", "authors", "contributing"),
)

def _is_document(rel: str) -> bool:
    """Whether the tracked file ``rel`` is a document: its lower-cased name
    ends one of the document suffixes, or the part of it before the first
    ``.`` or ``-`` is one of the document stems and either the name holds
    no ``.`` or the part is written in upper-case letters only in its own
    spelling (``NOTES.MD``, ``LICENSE``, ``LICENSE-MIT``, ``COPYING.LESSER``,
    ``README``); a bare upper-case name with no stem (``NEWS``, ``TODO``)
    is a document too, and a stem that a code suffix follows is source
    again (``license.py``, ``readme-gen.sh``)."""
    suffixes, stems = _DOCUMENTS
    name = rel.rsplit("/", 1)[-1]
    lower = name.lower()
    stem, dot, suffix = lower.rpartition(".")
    if dot and stem and "." + suffix in suffixes:
        return True
    head = name.replace("-", ".").split(".", 1)[0]
    bare = "." not in lower
    if head.lower() in stems:
        return bare or head.isupper()
    return bare and head.isupper()


def _is_root_config(rel: str) -> bool:
    """Whether the tracked file ``rel`` is a root configuration file of the
    repository: any path a part of which begins with a dot (every
    ``.gitignore``, ``.gitattributes``, ``.editorconfig``, ``.nvmrc``,
    ``.vscode/settings.json``, ``logs/.gitkeep``), and the named root tool
    configurations — no product source, whatever init found. The named tool
    configurations are the non-dotted names of the one constant
    ``state.detection.REPO_CONFIG_NAMES`` keeps (ORCH-478), read inside this
    function so the two readers cannot drift apart."""
    from ..state.detection import REPO_CONFIG_NAMES

    if any(part.startswith(".") for part in rel.split("/")):
        return True
    return rel.lower() in tuple(
        name for name in REPO_CONFIG_NAMES if not name.startswith(".")
    )


def _scaffold_done(root: Path) -> bool:
    """Whether the scaffold's repo-setup chore stands done in the plan of
    the current cycle (the close-out's ruling): a delivered scaffold whose
    files are all configuration is not asked for twice. A cycle record or
    a story that cannot be read is no done chore."""
    from ..state.cycles import cycles_open
    from ..state.decisions import story_done

    for record in cycles_open(root):
        cycle = str(record.get("id", "") or "")
        if not cycle:
            continue
        for story in stories_of(root, cycle):
            meta = story["meta"]
            if str(meta.get("kind", "")) != "chore":
                continue
            if impl_method(meta) != READINESS["scaffold"]:
                continue
            if story_done(root, str(story["id"])):
                return True
    return False


def _has_source_file(root: Path, config, head_files: set[str],
                     source_globs: list[str]) -> bool:
    """Whether one tracked file at the head is a source file of the
    product: it matches ``[paths].source``, its one class by the product's
    classifier is ``source`` (a README is docs, a manifest init found is
    manifests, a .gitignore init found is repo-config), and it is neither a
    document nor a root configuration file. Sorted order, and the first
    source file answers: a large repository pays one classification, not
    one a file."""
    from ..project import path_class

    for rel in sorted(_tracked_at(head_files, source_globs)):
        if _is_document(rel):
            continue
        if _is_root_config(rel):
            continue
        if path_class(root / rel, root=root, config=config) == "source":
            return True
    return False


def _a_scaffold_chore_can_run(root: Path, config) -> bool:
    """Whether a scaffold chore can still run for the root handed: the lift
    of ``lacks`` stands nowhere else (ORCH-742, way (A)). Three clauses:

    (1) the state tree stands under the handed root — ``state_dir_of`` — and,
    where the configuration names its own file, that file under it too. At a
    hub's member the checkout carries no ``.factory`` of its own and the
    member's view names the hub's ``factory.toml``, so no lift answers at a
    member and the base's clause asks both chores there. A LIMIT OF 1.0: a
    hub's member is measured in its own checkout, which holds none of the
    hub's stories and cycles, so a hub's empty member is asked its scaffold
    chore and its harness chore both; a member's checkout that carries a
    ``.factory`` folder of its own is caught by the configuration's own
    file.
    (2) no chore story of the scaffold's method stands done in ANY cycle
    (``story_done`` reads closed cycles too, and its fact — a closure with a
    truthy ``delivery.merged_sha`` — is the merged case, taken there before
    a descope of the same closure could be read) and none stands descoped —
    its closure carries a truthy ``descoped``, the one mark the state's own
    descope readers read.
    (3) the test command is read stripped by the caller's lift, not here:
    the else branch, the base's clause, keeps the value it reads.
    """
    from ..state.catalogue import entries
    from ..state.cycles import closure_read, cycles_dir
    from ..state.decisions import story_done
    from ..state.store import state_dir_of

    if not state_dir_of(root).is_dir():
        return False
    named = getattr(config, "path", None)
    if named is not None:
        try:
            Path(named).resolve().relative_to(Path(root).resolve())
        except ValueError:
            return False
    directory = cycles_dir(root)
    names = sorted(one.name for one in directory.iterdir()
                   if (one / "cycle.json").is_file()) if directory.is_dir() else []
    for entry in entries(root, "story"):
        meta = entry.frontmatter if isinstance(entry.frontmatter, dict) else {}
        if str(meta.get("kind", "")) != "chore":
            continue
        if impl_method(meta) != READINESS["scaffold"]:
            continue
        story = str(entry.id or meta.get("id", ""))
        if story_done(root, story):
            return False
        for name in names:
            record = closure_read(root, name, "story", story)
            if not isinstance(record, dict):
                continue
            if record.get("descoped"):
                return False
    return True


def lacks(project, config, *, measured_suite: str = "", ci_available: bool | None = None) -> list[str]:
    """What the project still needs, in D9's order (plan gate-plan.md D9):
    ``scaffold`` when ``[paths].source`` is set and no tracked file at the
    local integration head is a source file of the product (its one class
    is ``source`` and it is neither a document nor a root configuration
    file) and the scaffold's repo-setup chore stands undone in the plan of
    the current cycle; ``harness`` when there is no test
    command, no ``junit:`` report path, no ``tests`` file, or the measured
    suite is ``none`` or ``no_report``. While ``scaffold`` is lacking,
    ``harness`` is lacking only for what the scaffold chore cannot give
    (ORCH-684): no test command, no ``junit:`` report path, or a measured
    suite of ``no_report``; no ``tests`` file and a measured suite of
    ``none`` are the scaffold chore's to cure, its green gate needing a
    first test, except that a configured ``commands.build``,
    ``commands.lint`` or ``commands.format_check`` keeps the harness lack
    the clause above finds and never adds one. The lift stands only where a
    scaffold chore can still run for the root handed (ORCH-742, way (A)):
    the state tree under that root and, where the configuration names its
    own file, that file under it too — no lift at a hub's member — and no
    chore story of the scaffold's method done in any cycle or descoped; the
    test command is read stripped where the lift reads it, the else branch,
    the base's clause, keeping the value it reads (ORCH-743). A limit of
    1.0: a hub's member is measured in its own checkout, which holds none
    of the hub's stories and cycles, so a hub's empty member is asked its
    scaffold chore and its harness chore both. ``ci`` when a remote exists and CI
    is not arranged (P11's ``ci_required`` when delivery-pr is on the
    stack, else ``delivery.ci = "none"`` alone, plan 5.1). A
    ``[paths].source`` with no glob, and an integration branch with no
    commit, cannot be measured (5.1): the error says so."""
    root = Path(project)
    source_globs = [str(one) for one in (config.get("paths", "source") or [])]
    if not source_globs:
        raise PlanRefused("paths_source_unset", _CANNOT_TELL_EMPTY)
    head_files = _head_files(root, config)
    found: list[str] = []
    if not _has_source_file(root, config, head_files, source_globs) and not _scaffold_done(root):
        found.append("scaffold")
    scaffold_lacking = "scaffold" in found
    test_command = str(config.command("test") or "")
    report = _report_relative(config)
    tests_files = _tracked_at(
        head_files, [str(one) for one in (config.get("paths", "tests") or [])]
    )
    suite_bad = measured_suite in ("none", "no_report")
    if scaffold_lacking and _a_scaffold_chore_can_run(root, config):
        # ORCH-684: the scaffold chore's green gate runs the test command, so
        # it writes the first test: no tests file and a suite of none are its
        # to cure. What it cannot give is the toolchain chore's: the command,
        # the report path and a run that wrote no report. A configured build,
        # lint or format-check command keeps the lack the clause below finds
        # and adds none: this branch only lifts the base's harness lack.
        # ORCH-742, way (A): the branch is entered only where a scaffold
        # chore can still run for the root handed (the guard above and its
        # three clauses); the test command is read stripped here (ORCH-743),
        # and nowhere else.
        configured = [name for name in ("build", "lint", "format_check")
                      if str(config.command(name) or "")]
        harness = (not test_command.strip() or not report
                   or measured_suite == "no_report"
                   or (bool(configured) and (not tests_files or suite_bad)))
    else:
        harness = not test_command or not report or not tests_files or suite_bad
    if harness:
        found.append("harness")
    if _has_remote(root):
        if ci_available is None:
            ci_available = _ci_required(root, config)
        if not ci_available:
            found.append("ci")
    return [one for one in READINESS_ORDER if one in found]


def _report_relative(config) -> str:
    """The ``junit:`` report path (one wording with the story gates); empty
    when unset or not a ``junit:`` path."""
    from .gatelib import report_relative

    return report_relative(config)


def _has_remote(root: Path) -> bool:
    from ..state.gitrun import _environment

    try:
        raw = subprocess.run(
            ["git", "remote"], cwd=str(root), check=True, capture_output=True,
            text=True, env=_environment(),
        ).stdout
    except (subprocess.SubprocessError, OSError):
        return False
    return bool(raw.strip())


def _ci_required(root, config) -> bool:
    """P11 when delivery-pr is on the stack; its absence degrades to
    ``delivery.ci = "none"`` alone (plan gate-plan.md 5.1). A provider on
    the stack answers or refuses — a refusal rises to ``guarded`` (5.1 row
    2), it is never read as a lack."""
    try:
        from ..delivery.checks import ci_required
    except ImportError:
        data = getattr(config, "data", {})
        delivery = data.get("delivery", {}) if isinstance(data, dict) else {}
        return delivery.get("ci", "") != "none"
    return bool(ci_required(root, config))


# late imports the refusal families need ----------------------------------

from ..hooks.policy import PolicyInvalid  # noqa: E402,F401
from ..state.admission import AdmissionError  # noqa: E402,F401
from ..state.artifacts import ArtifactError, RegistryError  # noqa: E402,F401
from ..state.store import StoreError  # noqa: E402,F401
from ..state.worktrees import WorktreeError  # noqa: E402,F401

#: The refusal families 3.1 lists, the ones ``guarded`` catches: the classes
#: a caller causes, in one tuple — a command that measures outside
#: :func:`guarded` catches exactly these (plan-schedule.md 3.4).
REFUSALS = (
    PlanRefused,
    WorktreeError,
    ArtifactError,
    RegistryError,
    PolicyInvalid,
    AdmissionError,
    StoreError,
    OSError,
)

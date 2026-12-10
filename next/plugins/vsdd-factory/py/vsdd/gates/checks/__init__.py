"""The wave gate's three measured checks beyond suite, lint and build
(plan wave-checks.md, package G6a): ``mutation``, ``fidelity`` for clone
fidelity and ``ui``.

Each module here holds one :class:`vsdd.gates.treejob.Check` named
``CHECK``, joined to the wave gate's check table by one row line of
``vsdd.gates.gate_wave.CHECKS``. The rows and the shared row builder live
here; the readers of the module map and of a mutation report are
:mod:`modules` and :mod:`report`.
"""

from __future__ import annotations

import inspect
import shlex

from ...state.store import root_of
from .. import treejob

__all__ = ["NAMES", "ROWS", "command_row", "component_sets", "repro"]

#: The three checks of this package, in table order (plan 3.1).
NAMES = ("mutation", "fidelity", "ui")

#: The check-table rows, one line of ``gate_wave.CHECKS`` a row, in report
#: order after ``lint`` (ORDER.md 6.2, R2).
ROWS = (
    ("mutation", "vsdd.gates.checks.mutation:CHECK"),
    ("fidelity", "vsdd.gates.checks.fidelity:CHECK"),
    ("ui", "vsdd.gates.checks.ui:CHECK"),
)


def repro(kind: str, *, root="", where="", shell="", head="", rng="", key=""):
    """The package's one repro builder (WR-wave-checks-C1-1). A repro is a
    line a person or an agent pastes: it runs from any directory and survives
    a project path with a space (U4), so every path it is given — root, tree,
    cwd — is shlex-quoted, and the tree of a measured run is a mktemp
    template, a fresh detached worktree per use, never a fixed name. A repro
    whose step the walls refuse to a session says whose step it is (the rider
    of ORCH-1538): either the range stands in the HEAD forms a session may
    run, or the line carries the person's words as a shell comment. `kind`:

    - ``config`` — the effective configuration of ``root``;
    - ``range`` — the files ``rng`` (``<base>..<head>``) touch at ``root``;
    - ``vsdd`` — ``shell``, another command of the cli, read at ``root``
      through ``vsdd -C``;
    - ``at`` — ``shell`` in ``where``, a check's tree or a command's cwd;
    - ``measured`` — ``shell`` in a fresh detached worktree of ``root`` at
      ``head``, for a command that rewrites source; ``key`` (a safe segment)
      names the template. ``git worktree add`` takes the empty directory
      ``mktemp`` made, so the line is the repro of every run of the job. The
      template hangs under ``.worktrees/``, which the gate that found the
      defect made for the check's own tree.
    """
    if kind == "config":
        return f"vsdd -C {shlex.quote(str(root))} config --json"
    if kind == "range":
        return (f"git -C {shlex.quote(str(root))} log --no-renames --name-only "
                f"{shlex.quote(str(rng))}")
    if kind == "vsdd":
        return f"vsdd -C {shlex.quote(str(root))} {shell}"
    if kind == "at":
        return f"cd {shlex.quote(str(where))} && {shell}"
    template = shlex.quote(f"{root}/.worktrees/_repro-{key}.XXXXXX")
    return (f"T=$(mktemp -d {template}) && "
            f"git -C {shlex.quote(str(root))} worktree add --detach \"$T\" {head} "
            f"&& cd \"$T\" && {shell}")


def command_row(
    check: str,
    key: str,
    due,
    *,
    category: str = "integration",
    owner: str = "implementer",
    shell=None,
) -> treejob.Check:
    """A check that is one configured command (plan 3.4): due is the caller's
    rule, the command is ``commands.<key>`` run once in the shared tree, and
    the verdict is the command's exit. The judge reads a ``[[component]]``
    that sets the key first (sentence 5 of the command's page: the check
    fails naming it, top-level key set or not), then the not-configured case,
    then the exit. ``ui.CHECK`` and ``fidelity.CHECK`` are a due rule and
    this; ``gate-release`` reuses them. With ``shell`` the command text is
    ``shell(scope)`` instead of ``commands.<key>`` — a ``ValueError`` it
    raises fails the row with the error's text, nothing run (RG3 Q5) — and
    the failing-command finding takes ``category`` and ``owner``."""

    accepts_drop = False
    if shell is not None:
        try:
            accepts_drop = "drop" in inspect.signature(shell).parameters
        except (TypeError, ValueError):  # a callable introspection refuses
            accepts_drop = False

    def derivations_of(scope, drop: bool = True) -> dict:
        # fix-gate-release-C1-1: the lane's derivation — the command text, or
        # the ValueError of a refused command — is recorded on the scope
        # object, keyed by the check name, on the row's first touch of the
        # scope and always, the empty text included. A shipped row
        # (formal.FUZZ, sweeps.commands.BENCH) is a module-level object, so a
        # record in the row's own closure outlives the scope it was planned
        # for: the judge of the next project decides on this one's command
        # text or error. `drop` passes through to the placing
        # (reports.placed): a judge deriving for a scope never planned places
        # with ``drop=False``, so no report the command wrote is unlinked.
        derived = getattr(scope, "derived_commands", None)
        if derived is None:
            derived = {}
            scope.derived_commands = derived
        if check not in derived:
            try:
                derived[check] = shell(scope, drop=drop) if accepts_drop else shell(scope)
            except ValueError as exc:
                derived[check] = exc  # the judge answers the refused command text
        return derived

    def commands(scope) -> list:
        if shell is not None:
            made = derivations_of(scope)[check]
            if isinstance(made, ValueError) or not made:
                return []
            return [treejob.Cmd(check, made)]
        shell_text = scope.config.command(key)
        if not shell_text:
            return []
        return [treejob.Cmd(check, shell_text)]

    def judge(scope, ran) -> treejob.Outcome:
        # WR-gate-sweep-F1-1: the command text is the one the lanes were
        # planned with, read from this scope's record. Deriving it afresh
        # here would place the command a second time and unlink the report
        # the row's own command just wrote, while the judge is deciding.
        error = None
        text = ""
        if shell is not None:
            made = derivations_of(scope, drop=False)[check]
            if isinstance(made, ValueError):
                error = made
            else:
                text = made
        if error is not None:
            line = f"{check}: {error}"
            return treejob.Outcome(
                failures=[line],
                findings=[
                    treejob.finding(
                        scope,
                        check,
                        title=f"commands.{key} is not usable",
                        observed=line,
                        repro=repro("config", root=root_of(scope.root)),
                        clause="shell",
                        category="spec",
                        level="spec",
                        owner="architect",
                        expected=f"commands.{key} holds the command the check runs",
                        suggestion="fix the command's form in .factory/factory.toml",
                    )
                ],
            )
        if shell is None:
            text = scope.config.command(key)
        if component_sets(scope.config, key):
            line = f"{check}: a [[component]] sets commands.{key}: component commands are not built"
            return treejob.Outcome(
                failures=[line],
                findings=[
                    treejob.finding(
                        scope,
                        check,
                        title=f"a [[component]] sets commands.{key}",
                        observed=line,
                        repro=repro("config", root=root_of(scope.root)),
                        clause="component",
                        category="spec",
                        level="spec",
                        owner="architect",
                        expected=f"commands.{key} is set in .factory/factory.toml alone",
                        suggestion=("move the command out of the [[component]] into "
                                    ".factory/factory.toml"),
                    )
                ],
            )
        if not text:
            line = (f"{check}: commands.{key} is not configured, and the check is due: "
                    "set it in .factory/factory.toml")
            return treejob.Outcome(
                failures=[line],
                findings=[
                    treejob.finding(
                        scope,
                        check,
                        title=f"commands.{key} is not configured",
                        observed=line,
                        repro=repro("config", root=root_of(scope.root)),
                        clause="unset",
                        category="spec",
                        level="spec",
                        owner="architect",
                        expected=f"commands.{key} holds the command the check runs",
                        suggestion="set it in .factory/factory.toml",
                    )
                ],
            )

        entry = ran.get(check)
        if entry is None or entry.code == -1:
            line = f"{check}: the command did not run"
            return treejob.Outcome(
                failures=[line],
                findings=[
                    treejob.finding(
                        scope,
                        check,
                        title=f"commands.{key} did not run",
                        observed=line,
                        repro=repro("at", where=scope.tree, shell=text),
                        clause="not-run",
                        category="integration",
                        level="integration",
                        owner="implementer",
                        expected=f"commands.{key} runs at the wave gate",
                        suggestion="run the command in the integration tree and read its exit",
                    )
                ],
            )
        if entry.code != 0:
            line = f"{check}: commands.{key} failed (exit {entry.code})"
            return treejob.Outcome(
                failures=[line],
                findings=[
                    treejob.finding(
                        scope,
                        check,
                        title=f"commands.{key} failed",
                        observed=line,
                        repro=repro("at", where=entry.cwd, shell=text),
                        clause=key,
                        category=category,
                        level="integration",
                        owner=owner,
                        expected=f"commands.{key} exits 0 on the integration head",
                        suggestion="read the command's output at .factory/local/tmp/",
                    )
                ],
            )
        return treejob.Outcome()

    return treejob.Check(check, due, commands, judge, fix_group="integration")


def component_sets(config, key: str) -> bool:
    """True when a ``[[component]]`` row sets ``commands.<key>`` (plan 1.3,
    sentence 5, WC-3): no gate reads component commands, so a due check whose
    key one sets fails naming them, whether or not the top-level key is set
    as well. The commands of a component live in its nested ``commands``
    table."""
    components = config.get("component") or []
    if not isinstance(components, list):
        return False
    for entry in components:
        if not isinstance(entry, dict):
            continue
        nested = entry.get("commands")
        if isinstance(nested, dict) and str(nested.get(key, "")):
            return True
    return False

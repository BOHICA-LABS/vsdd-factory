"""The planning-gate project (plan widen/wave-2/gate-plan.md 2, test
support): a real project with an open cycle, an approved specification set
that defines one contract, draft stories under it, and — with
:func:`feature_run` — a live ``feature`` run whose cycle carries a stored
route. Everything is written through the real stores, in-test strings valid
under ``catalogue`` (ORDER rule 4).

Section 4's stand-ins live here too: the promise modules the widened tree
will hold (survey-plan's intent and scope answers, delivery-pr's
``ci_required``, wave-checks' module map, baseline's ``gatelib.base_cases``)
are installed into ``sys.modules`` or onto the real module object, built to
the promise, never copied into product code — and, when a stand-in leaves,
exactly what was there goes back (widen-gate-plan-r3-C1-1). The counterpart
pair :func:`provider` and :func:`make_absent` measures the opposite path — a
promise absent, on any tree, in process or through a subprocess
(widen-gate-plan-r3-C2-1).
"""

from __future__ import annotations

import importlib
import sys
import types
from contextlib import contextmanager
from pathlib import Path

from ._repo import make_project, set_keys
from .state_fixtures import approve_spec, open_cycle, spec_file

SESSION = "session-gate-plan"

SUBSYSTEM_REL = ".factory/specs/architecture/SS-01.md"
DOMAIN_REL = ".factory/specs/product/domain/core.md"
CONTRACT_REL = ".factory/specs/product/contracts/1.01/BC-1.01.001.md"
CONTRACT = "BC-1.01.001"
CAPABILITY_ITEM = "CAP-001"

SUBSYSTEM = """---
id: SS-01
title: The one subsystem
status: active
---

## Boundary
Everything is here.
"""

DOMAIN = """---
title: The domain
---

## CAP-001: The capability
The capability the contract specifies.
"""

CONTRACT_MD = """---
id: BC-1.01.001
title: The contract
status: draft
subsystem: SS-01
capability: CAP-001
origin: new
---

## Behavior
The behaviour is specified.

## Preconditions
None.

## Postconditions
The behaviour holds.

## Invariants
It stays true.

## Edge cases
The empty case.

## Test vectors
One vector.
"""


def story_md(story: str, *, title: str = "The story", kind: str = "feature",
             cycle: str = "c-1", points: int | None = 3, priority: str = "P1",
             contracts: list[str] | None = None, depends_on: list[str] | None = None,
             extra: str = "", criticality: str = "medium", demo: str = "") -> str:
    """One valid story file, its criterion citing the given contracts."""
    cited = [CONTRACT] if contracts is None else list(contracts)
    cites = ", ".join(cited)
    lines = [
        "---",
        f"id: {story}",
        f"title: {title}",
        "status: draft",
        f"cycle: {cycle}",
        f"kind: {kind}",
        f"priority: {priority}",
        f"criticality: {criticality}",
    ]
    if demo:
        lines.append(f"demo: {demo}")
    if points is not None:
        lines.append(f"points: {points}")
    lines.append("contracts: [%s]" % ", ".join(cited))
    if depends_on:
        lines.append("depends_on: [%s]" % ", ".join(depends_on))
    lines.append("---")
    lines.append("")
    lines.append("## Acceptance criteria")
    if cited:
        lines.append(f"### AC-1 ({cites})")
        lines.append("The contract is implemented.")
    else:
        lines.append("### AC-1")
        lines.append("Something observable changes.")
    lines.append(extra)
    return "\n".join(lines) + "\n"


def write_story(root: Path, story: str, text: str) -> Path:
    """One story file into the state tree, committed (the tracked set reads);
    the parent directory is derived from the id's group, ``E-<n>``."""
    group = story.split("-")[1].split(".")[0]
    return spec_file(root, f".factory/stories/E-{group}/{story}.md", text)


def project(tmp_path, *, baseline: bool = False) -> Path:
    """The planning-gate project: an open cycle ``c-1``, an approved
    specification set defining one contract, one draft story ``S-1.01``
    citing it, and a product directory whose path has a space and an accent."""
    root = make_project(tmp_path)
    set_keys(root, "delivery", mode="local")
    set_keys(root, "commands", test="true", run="true", test_report="junit:build/junit.xml")
    open_cycle(root, "c-1")
    spec_file(root, SUBSYSTEM_REL, SUBSYSTEM)
    spec_file(root, DOMAIN_REL, DOMAIN)
    spec_file(root, CONTRACT_REL, CONTRACT_MD)
    exotic = spec_file(root, ".factory/specs/ux/design-system/sp ace é/tokens.md",
                       "# Tokens\nRaw.\n")
    assert exotic.is_file()
    write_story(root, "S-1.01", story_md("S-1.01"))
    approve_spec(root, "c-1")
    if baseline:
        from .state_fixtures import integration_branch
        from vsdd.state.cycles import closure_update

        def stamp(record: dict) -> None:
            record["baseline"] = {"head": integration_branch(root)}

        closure_update(root, "c-1", "plan", "", stamp)
    return root


def feature_run(root: Path, route: str, *, run_session: str = SESSION,
                amendment: bool = False) -> str:
    """A live ``feature`` run of cycle ``c-feat-1`` whose request opened it;
    the cycle's route is set and the feature closure carries the route's
    readiness. Returns the run id. The feature scope holds one lock, so the
    run it begins ends the holder the fixture opened before (each call of
    the fixture is one stage of the tests at a time)."""
    from vsdd.state import runs
    from vsdd.state.cycles import cycle_write, closure_update
    from vsdd.state.locks import lock_release, run_begin

    lock_release(root, session=SESSION, force=True)
    lock_release(root, force=True) if runs_list_live_other(root, run_session) else None

    cycle_write(root, {
        "id": "c-feat-1",
        "kind": "feature",
        "title": "A change",
        "route": route,
        "opened": "2026-11-25T08:00:00Z",
        "baseline": "",
        "request": "req-1",
    })
    begun = run_begin(
        root, scope="feature", workflow="feature", subject="", session=run_session,
        cycle="c-feat-1", request="req-1", amendment=amendment,
    )
    if not begun.get("ok"):
        raise AssertionError(f"feature_run could not begin a run: {begun}")
    run_record = begun["run"]
    run_id = str(run_record["id"] if isinstance(run_record, dict) else run_record)

    def seed(record: dict) -> None:
        record["delta"] = {
            "intent": "feature",
            "severity": "",
            "contracts_changed": [CONTRACT],
            "contracts_added": [],
            "modules": ["app"],
            "critical_modules": [],
            "ui": False,
            "cross_repo": [],
            "files_estimate": 3,
            "route": route,
            "stories": [],
            "readiness": [],
            "run": run_id,
            "at": "2026-11-25T08:30:00Z",
            "digest": "0123456789abcdef",
        }

    closure_update(root, "c-feat-1", "feature", "", seed)
    runs.run_set(root, run_id, amendment=amendment)
    return run_id


def admit_story(root: Path, run: str, story: str, *, delivered: bool = False,
                cycle: str = "c-feat-1") -> dict:
    """Admit (and optionally deliver) one story the way the tool does."""
    from vsdd.state.admission import admit
    from vsdd.state.cycles import closure_update

    unit = admit(root, cycle=cycle, story=story, run=run, admitted_by=run)
    if delivered:
        def deliver(record: dict) -> None:
            record.setdefault("delivery", {})["merged_sha"] = "0" * 40

        closure_update(root, cycle, "story", story, deliver)
    return unit


# --------------------------------------------------------------------------
# Section 4's stand-ins

_ABSENT = object()


def provider(name: str) -> bool:
    """Whether a promise's provider is on the tree (widen-gate-plan-r3-C2-1):
    ``importlib.util.find_spec`` for a module name, the parent module's
    attribute for an attribute name like ``vsdd.gates.gatelib.base_cases``.
    The name is the full dotted path. A test that measures a promise through
    a subprocess — the launcher, a job worker — is reached by no stand-in, so
    it branches on this: with the provider absent it keeps the loud refusal,
    with it present it asserts the row in full. Read it outside any
    ``make_absent`` span."""
    parent, _, leaf = name.rpartition(".")
    try:
        if importlib.util.find_spec(name) is not None:
            return True
    except ImportError:
        # a parent that is a plain module, no ``__path__``, lands here: the
        # name can only be that module's attribute, checked below
        pass
    except ValueError:
        return False
    if not parent:
        return False
    try:
        holder = importlib.import_module(parent)
    except ImportError:
        return False
    return hasattr(holder, leaf)


def make_absent(monkeypatch, name: str) -> None:
    """A promise's provider made absent for an in-process measurement, on any
    tree (widen-gate-plan-r3-C2-1): a real module name is hidden behind a
    ``None`` sentinel in ``sys.modules`` — every import of it raises
    ``ImportError``, the absent path — and a real attribute is dropped from
    its module. The module branch also drops the parent package's attribute
    (STACK-gate-plan-3): an earlier import left the module on its parent, and
    ``from <parent> import <leaf>`` reads that attribute before
    ``sys.modules`` — with it dropped, every import form takes the absent
    path. The name is the full dotted path, module or attribute
    (``vsdd.state.surveys.feature``, ``vsdd.gates.gatelib.base_cases``).
    Only that one name is patched, and ``monkeypatch`` puts back exactly
    what was there. A provider that is already absent patches nothing, so
    the same call stands below and above its landing."""
    parent, _, leaf = name.rpartition(".")
    if name in sys.modules:
        is_module = True  # a cached entry: the module, ours to mask
    else:
        try:
            is_module = importlib.util.find_spec(name) is not None
        except (ImportError, ValueError):
            is_module = False
    if is_module:
        # the leaf is masked whether or not an earlier import put it in
        # ``sys.modules`` — and with it every cached name under it, so no
        # import path reaches the provider
        keys = {name} | {key for key in sys.modules
                         if key.startswith(name + ".")}
        for key in keys:
            monkeypatch.setitem(sys.modules, key, None)
        # the parent keeps no attribute the from-import form would read: a
        # parent not imported (or itself masked) makes that form fail on its
        # own, an imported one hands the module out by attribute (STACK-3)
        holder = sys.modules.get(parent) if parent else None
        if holder is not None:
            monkeypatch.delattr(holder, leaf, raising=False)
        return
    if not parent:
        return
    try:
        holder = importlib.import_module(parent)
    except ImportError:
        return  # no provider anywhere: the absent path is the tree's state
    if hasattr(holder, leaf):
        monkeypatch.delattr(holder, leaf)


@contextmanager
def _standin(entries: dict, parent: str, attr: str, attribute):
    """The one stand-in rule (widen-gate-plan-r3-C1-1): the entries go into
    ``sys.modules`` and onto the parent package under ``attr``, and
    afterwards exactly what was there goes back — a module the tree really
    ships keeps its entry, so no second module object is created while an
    earlier importer keeps the first."""
    holder = importlib.import_module(parent)
    earlier = {name: sys.modules.get(name, _ABSENT) for name in entries}
    had_attr = hasattr(holder, attr)
    earlier_attr = getattr(holder, attr, None)
    sys.modules.update(entries)
    setattr(holder, attr, attribute)
    try:
        yield
    finally:
        for name, before in earlier.items():
            if before is _ABSENT:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = before
        if had_attr:
            setattr(holder, attr, earlier_attr)
        elif getattr(holder, attr, None) is attribute:
            delattr(holder, attr)


@contextmanager
def surveys_installed(plan_scope: str = "delta",
                      intents: tuple = ("feature", "enhancement", "bug-fix",
                                        "deprecation", "port"),
                      severities: tuple = ("critical", "high", "medium", "low")):
    """P3/P5 stood in: ``vsdd.state.surveys.feature`` with the intent and
    severity lists, ``vsdd.state.surveys.plan`` with the scope answer."""
    package = types.ModuleType("vsdd.state.surveys")
    feature = types.ModuleType("vsdd.state.surveys.feature")
    feature.INTENTS = intents
    feature.SEVERITIES = severities
    plan = types.ModuleType("vsdd.state.surveys.plan")

    def scope(root, cycle: str) -> str:
        return plan_scope

    plan.plan_scope = scope
    with _standin({"vsdd.state.surveys": package,
                   "vsdd.state.surveys.feature": feature,
                   "vsdd.state.surveys.plan": plan},
                  "vsdd.state", "surveys", package):
        yield


@contextmanager
def base_cases_installed(fn):
    """P24 stood in: ``gatelib.base_cases`` set on the real gatelib module."""
    from vsdd.gates import gatelib

    had = hasattr(gatelib, "base_cases")
    earlier = getattr(gatelib, "base_cases", None)
    setattr(gatelib, "base_cases", fn)
    try:
        yield
    finally:
        if had:
            setattr(gatelib, "base_cases", earlier)
        else:
            try:
                delattr(gatelib, "base_cases")
            except AttributeError:
                pass


@contextmanager
def modules_installed(rows, *, failing=None):
    """P13 stood in: ``vsdd.gates.checks.modules`` with ``read``,
    ``Module(name, paths, criticality)`` and ``ModuleMapError``."""
    package = types.ModuleType("vsdd.gates.checks")
    modules = types.ModuleType("vsdd.gates.checks.modules")

    class Module:
        def __init__(self, name, paths, criticality):
            self.name = name
            self.paths = paths
            self.criticality = criticality

    class ModuleMapError(ValueError):
        pass

    def read(root):
        if failing is not None:
            raise ModuleMapError(failing)
        return tuple(Module(*row) for row in rows)

    modules.Module = Module
    modules.ModuleMapError = ModuleMapError
    modules.read = read
    with _standin({"vsdd.gates.checks": package,
                   "vsdd.gates.checks.modules": modules},
                  "vsdd.gates", "checks", package):
        yield


@contextmanager
def ci_required(answer: bool):
    """P11 stood in: ``vsdd.delivery.checks.ci_required`` answering."""
    package = types.ModuleType("vsdd.delivery.checks")

    def ask(root, config) -> bool:
        return answer

    package.ci_required = ask
    with _standin({"vsdd.delivery.checks": package},
                  "vsdd.delivery", "checks", package):
        yield


def delta_file(tmp_path, **overrides) -> Path:
    """One change-analysis file of the nine keys; the overrides win."""
    delta = {
        "intent": "feature",
        "severity": "",
        "contracts_changed": [CONTRACT],
        "contracts_added": [],
        "modules": ["app"],
        "critical_modules": [],
        "ui": False,
        "cross_repo": [],
        "files_estimate": 3,
    }
    delta.update(overrides)
    path = Path(tmp_path) / "delta.json"
    path.write_text(_json(delta), encoding="utf-8")
    return path


def _json(value) -> str:
    import json

    return json.dumps(value, indent=2) + "\n"


def runs_list_live_other(root, session: str) -> bool:
    """Whether a live run of another session holds the feature scope."""
    from vsdd.state.runs import runs_list

    return any(one.get("session") != session and one.get("workflow") == "feature"
               for one in runs_list(root, live=True, workflow="feature"))

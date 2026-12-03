"""The tie between the documented event types and the code (plan 7.2, T14).

Finding ``L2-catchup-fix-3``: the schema dropped ``x-documented-types`` and
nothing failed when [[table:event-types]] and the types the code emits
drifted apart. Part 1: every documented type fits the writer's rule. Part 2:
every emit site — the first argument of a ``.log`` call on ``ctx``, on an
``EventLog(...)``, on a name bound to one, or on a wrapper's carried
parameter (a function that passes the parameter on to such a call) — must be
a string literal, or a name or ``module.NAME`` bound to one at module level,
there or where it is imported from — an import inside the emitting function,
or an enclosing one, inside a nested block or not, binds the name there and
shadows the module level for that function alone (STACK-observe-1); anything
else fails with file and line.

The table documents every type the code emits: OBS-1's seven rows landed
with H1 (wave 2's hook-core), and with them the exemptions this file once
carried — the ``KNOWN_UNDOCUMENTED`` set and the strict expected-failure
mark — went (STACK-hook-core-1). A type without a row fails
``test_emitted_known``; a row taken away fails ``test_all_documented``; the
H1 type ``prune.refused`` is documented and among the emitted types.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import tomllib

from vsdd.events import SEVERITIES, EventLog
from vsdd.hooks.model import (
    EVENT_RULE_ADVISE,
    EVENT_RULE_BLOCK,
    EVENT_RULE_ERROR,
    EVENT_RULE_TIMEOUT,
    EVENT_RULE_WOULD_BLOCK,
)
from tests.design import design_path
from vsdd.observe import queries

WORKTREE = Path(__file__).resolve().parents[3]
PLUGIN = WORKTREE / "next" / "plugins" / "vsdd-factory"
PACKAGE = PLUGIN / "py" / "vsdd"


TABLE_PATH = design_path("tables/event-types.toml")

_TYPE_RE = re.compile(r"[a-z0-9][a-z0-9_-]*(\.[a-z0-9][a-z0-9_-]*)+")

#: The rule model's receiver of every runner-side emit (H/model.py).
RUNNER_RECEIVERS = ("ctx",)


def documented_types() -> dict:
    return dict(tomllib.loads(TABLE_PATH.read_text(encoding="utf-8"))["event-types"])


def module_name(path: Path) -> str:
    relative = path.relative_to(PACKAGE.parent)
    parts = list(relative.with_suffix("").parts)
    if parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def parse_package() -> dict:
    """Every module of ``vsdd`` parsed, keyed by its dotted name."""
    return {
        module_name(path): path
        for path in sorted(PACKAGE.rglob("*.py"))
        if "__pycache__" not in path.parts
    }


def absolute_import(module: str, level: int, target: str | None) -> str:
    """The absolute module of an ``ImportFrom`` with ``level`` dots."""
    parts = module.split(".") if module else []
    if level:
        parts = parts[: len(parts) - level]
    base = ".".join(parts)
    return f"{base}.{target}" if target else base


def _collect_literals(tree: ast.Module, module: str, constants: dict):
    """Module-level ``NAME = "string"`` bindings of one module."""
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant):
            if isinstance(node.value.value, str):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        constants[(module, target.id)] = node.value.value


def _collect_imports(tree: ast.Module, module: str, constants: dict):
    """Resolve ``from .sibling import NAME`` aliases once every module's own
    literals are known."""
    for node in tree.body:
        if not isinstance(node, ast.ImportFrom):
            continue
        absolute = absolute_import(module, node.level, node.module)
        for alias in node.names:
            value = constants.get((absolute, alias.name))
            if value is not None:
                constants[(module, alias.asname or alias.name)] = value


def _eventlog_locals(tree: ast.Module) -> set:
    """Names bound to ``EventLog(...)`` anywhere in the module."""
    log_locals = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Assign, ast.AnnAssign)) and isinstance(
            node.value, ast.Call
        ):
            func = node.value.func
            named = isinstance(func, ast.Name) and func.id == "EventLog"
            attr = isinstance(func, ast.Attribute) and func.attr == "EventLog"
            if named or attr:
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                for target in targets:
                    if isinstance(target, ast.Name):
                        log_locals.add(target.id)
    return log_locals


def _receiver_ok(node, log_locals: set, params: set) -> bool:
    """Whether ``node`` — the receiver of a ``.log`` call — is an emitter:
    ``ctx``, a name bound to ``EventLog(...)``, a parameter (a wrapper's
    carried argument), or an ``EventLog(...)`` constructor call."""
    if isinstance(node, ast.Name):
        return node.id in RUNNER_RECEIVERS or node.id in log_locals or node.id in params
    if isinstance(node, ast.Call):
        func = node.func
        named = isinstance(func, ast.Name) and func.id == "EventLog"
        attr = isinstance(func, ast.Attribute) and func.attr == "EventLog"
        return named or attr
    return False


def _nested_bodies(stmt):
    """The statement lists one non-function statement directly holds: the
    suites of the ``if``/loop/``with``/``try``/``match`` shapes."""
    for name in ("body", "orelse", "finalbody"):
        nested = getattr(stmt, name, None)
        if isinstance(nested, list) and nested:
            yield from nested
    for handler in getattr(stmt, "handlers", None) or []:
        yield from handler.body
    for case in getattr(stmt, "cases", None) or []:
        yield from case.body


def _aliases_of(stmts, module: str) -> dict:
    """The import bindings one scope's statements hold — ``alias ->
    (absolute.module, NAME)`` for ``from ... import NAME``, ``alias ->
    (absolute.module, None)`` for ``import module as alias`` — the imports
    inside the scope's nested non-function blocks included, so a ``try`` or
    an ``if`` binds for the rest of the scope (STACK-observe-1). A nested
    function's imports bind in the nested function's own scope, not here."""
    bindings: dict = {}
    todo = list(stmts)
    while todo:
        stmt = todo.pop(0)
        if isinstance(stmt, ast.ImportFrom):
            absolute = absolute_import(module, stmt.level, stmt.module)
            for alias in stmt.names:
                bindings[alias.asname or alias.name] = (absolute, alias.name)
        elif isinstance(stmt, ast.Import):
            for alias in stmt.names:
                if alias.asname:
                    bindings[alias.asname] = (alias.name, None)
        elif not isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
            todo.extend(_nested_bodies(stmt))
    return bindings


def _scope_chains(tree: ast.Module, module: str) -> dict:
    """Every node mapped to the imports in force at it, the innermost
    function's first and the module's own last: each layer is
    :func:`_aliases_of` of one scope. This is the one lookup of
    STACK-observe-1, read by the name branch, by ``resolve_attribute`` and by
    the wrapper step alike: a function's imports reach its whole body — a
    nested function included — and never a sibling's, and the innermost
    import of a name shadows the outer ones. Decorators and argument
    defaults keep the scope that surrounds the function, as Python reads
    them."""
    chains: dict = {}

    def enter(stmts, stack):
        for stmt in stmts:
            for node in ast.walk(stmt):
                chains[id(node)] = tuple(stack)
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                enter(stmt.body, [_aliases_of(stmt.body, module), *stack])
            else:
                enter(_nested_bodies(stmt), stack)

    enter(tree.body, [_aliases_of(tree.body, module)])
    return chains


def _wrapper_index(trees: dict, log_locals_of: dict) -> dict:
    """Every function of the package whose body passes one of its own
    parameters on to a ``.log`` emit, keyed by ``(module, function)`` as
    ``{param: position}``. The index spans the package: a wrapper may be
    called from the module that defines it or from one that imports it."""
    wrappers: dict = {}
    for module, tree in trees.items():
        log_locals = log_locals_of[module]
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            params = [arg.arg for arg in node.args.args + node.args.kwonlyargs]
            carrying: dict[str, int] = {}
            for inner in ast.walk(node):
                if not (isinstance(inner, ast.Call) and isinstance(inner.func, ast.Attribute)):
                    continue
                if inner.func.attr != "log" or not inner.args:
                    continue
                if not _receiver_ok(inner.func.value, log_locals, set(params)):
                    continue
                first = inner.args[0]
                if isinstance(first, ast.Name) and first.id in params:
                    carrying[first.id] = params.index(first.id)
            if carrying:
                wrappers[(module, node.name)] = carrying
    return wrappers


def _argument_position(carried: dict, node: ast.Call):
    """The ``(param, argument)`` a call feeds the wrapper's carried
    parameter, positionally or by keyword; ``None`` when it is defaulted
    away."""
    for param, position in carried.items():
        if position < len(node.args):
            return param, node.args[position]
        for keyword in node.keywords:
            if keyword.arg == param:
                return param, keyword.value
    return None


def _sites_of(tree: ast.Module, module: str, constants: dict, wrappers: dict, chains: dict):
    """The emit sites of one module, given the package's wrapper index and
    the module's scope chains (:func:`_scope_chains`): ``(module, line,
    type)``, ``type`` ``None`` when the argument does not resolve.
    ``constants`` is the package-wide ``(module, NAME) -> literal`` table."""
    log_locals = _eventlog_locals(tree)

    def resolve(node, scope):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value
        if isinstance(node, ast.Name):
            for bindings in scope:
                if node.id in bindings:
                    absolute, name = bindings[node.id]
                    return constants.get((absolute, name)) if name is not None else None
            return constants.get((module, node.id))
        return None

    def resolve_attribute(node: ast.Attribute, scope):
        if isinstance(node.value, ast.Name):
            alias = node.value.id
            for bindings in scope:
                if alias in bindings:
                    absolute, name = bindings[alias]
                    if name is None:  # import P.M as m: the alias is the module
                        return constants.get((absolute, node.attr))
                    # from P import M: M.attr reads M only, whether M is a
                    # submodule or an object — a miss here is an unresolved
                    # site, never a read through P (widen-hook-core-r3-C1-1)
                    return constants.get((f"{absolute}.{name}", node.attr))
        return None

    def wrapper_keys(func, scope):
        """The ``(module, function)`` keys a call's face names in the wrapper
        index: a module-local def, or an import in force at the call — the
        calling function's own included (STACK-observe-1), spelled ``from A
        import name`` or ``from P import member``/``import P.member as m``
        with an attribute call."""
        keys = []
        if isinstance(func, ast.Name):
            keys.append((module, func.id))
            for bindings in scope:
                if func.id in bindings:
                    absolute, name = bindings[func.id]
                    if name is not None:
                        keys.append((absolute, name))
                    break
        elif isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
            alias = func.value.id
            for bindings in scope:
                if alias in bindings:
                    absolute, name = bindings[alias]
                    holder = f"{absolute}.{name}" if name is not None else absolute
                    keys.append((holder, func.attr))
                    break
        return keys

    sites = []
    seen: set = set()

    def scan(stmts, params, carried_here):
        """Judge each not-yet-seen ``.log`` call against ``params`` (the
        receiver names that count in this scope) and ``carried_here`` (the
        carried plumbing of the scope's wrapper): resolved or not, an emit
        is a site."""
        for stmt in stmts:
            for inner in ast.walk(stmt):
                if id(inner) in seen:
                    continue
                if not (isinstance(inner, ast.Call) and isinstance(inner.func, ast.Attribute)):
                    continue
                if inner.func.attr != "log" or not inner.args:
                    continue
                if not _receiver_ok(inner.func.value, log_locals, params):
                    continue
                seen.add(id(inner))
                first = inner.args[0]
                if (
                    isinstance(first, ast.Name)
                    and (module, first.id) not in constants
                    and first.id in carried_here
                ):
                    continue  # this wrapper's own plumbing
                scope = chains.get(id(inner), ())
                if isinstance(first, ast.Attribute):
                    sites.append((module, inner.lineno, resolve_attribute(first, scope)))
                else:
                    sites.append((module, inner.lineno, resolve(first, scope)))

    # 1. direct emits, the whole module. Every function's body first, so a
    #    carried name is judged in the function that carries it — inside a
    #    wrapper's own body the call is its plumbing, checked at the
    #    wrapper's callers — and then the statements outside any function,
    #    whose emits answer to no wrapper.
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        params = {arg.arg for arg in node.args.args + node.args.kwonlyargs}
        scan([node], params, set(wrappers.get((module, node.name), {})))
    scan(tree.body, frozenset(), frozenset())

    # 2. every call of a wrapper, however its name reaches this module: a
    #    local def, or an import in force at the call — the calling
    #    function's own included — positional or keyword.
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, (ast.Name, ast.Attribute))):
            continue
        carried = None
        for key in wrapper_keys(node.func, chains.get(id(node), ())):
            carried = wrappers.get(key)
            if carried:
                break
        if not carried:
            continue
        fed = _argument_position(carried, node)
        if fed is None:
            continue
        _param, argument = fed
        scope = chains.get(id(node), ())
        if isinstance(argument, ast.Attribute):
            sites.append((module, node.lineno, resolve_attribute(argument, scope)))
        else:
            sites.append((module, node.lineno, resolve(argument, scope)))
    return sites


def every_sites():
    """Every emit site of the shipped package: ``(module, line, type)``,
    ``type`` ``None`` when the argument does not resolve."""
    modules = parse_package()
    constants: dict = {}
    trees = {}
    for module, path in modules.items():
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        trees[module] = tree
        _collect_literals(tree, module, constants)
    for module, tree in trees.items():
        _collect_imports(tree, module, constants)
    log_locals_of = {module: _eventlog_locals(tree) for module, tree in trees.items()}
    wrappers = _wrapper_index(trees, log_locals_of)
    chains = {module: _scope_chains(tree, module) for module, tree in trees.items()}
    sites = []
    for module, tree in trees.items():
        sites.extend(_sites_of(tree, module, constants, wrappers, chains[module]))
    return sites


# ------------------------------------------------------------------- tests ---

def test_documented_fit():
    """Part 1: every documented type fits the writer's rule, and the four
    new names of this unit are keys of the table."""
    table = documented_types()
    assert table, "the table must not be empty"
    for type_ in table:
        assert _TYPE_RE.fullmatch(type_), type_
        problems = EventLog.check(type_, "info")
        assert not problems, (type_, problems)
    for severity in SEVERITIES:
        assert EventLog.check("rule.block", severity) == []
    # this unit's tie: the query constants hang from the table
    for name in (queries.AGENT_START, queries.AGENT_STOP, queries.PR_CREATED, queries.PR_MERGED):
        assert name in table, name


def test_emitted_known():
    """Part 2: every emit site resolves to a literal, and every type the
    code emits has a row in the table — OBS-1's exemptions went when H1's
    rows landed (STACK-hook-core-1), so an undocumented type fails here."""
    sites = every_sites()
    unresolved = [(module, line) for module, line, value in sites if value is None]
    assert not unresolved, f"unresolved emit sites: {unresolved}"
    emitted = {value for _, _, value in sites}
    undocumented = emitted - set(documented_types())
    assert not undocumented, undocumented
    # this unit's own addition is documented and found by the scan
    assert "prune.refused" in emitted


def test_cross_module_wrappers_and_callers():
    """WR-observe-8: the scan's wrapper index spans the package, so a
    wrapper defined in one module and called in another is measured —
    positionally and by keyword — and an argument that does not resolve
    fails with the file and line."""
    sites = every_sites()
    # gates/env.py calls the _emit defined in gates/jobs.py: that call is a
    # site of env.py and it resolves there. The line is read from the module
    # as it stands — every call of a wrapper that feeds it the "env.started"
    # literal — so the next edit of env.py cannot move the number out from
    # under the assertion (STACK-jobs-rest-1): the scan must still report
    # that call, at the line its own source shows, through the cross-module
    # wrapper.
    env_path = PACKAGE / "gates" / "env.py"
    env_tree = ast.parse(env_path.read_text(encoding="utf-8"), filename=str(env_path))
    started_calls = [
        node.lineno
        for node in ast.walk(env_tree)
        if isinstance(node, ast.Call)
        and any(
            isinstance(argument, ast.Constant) and argument.value == "env.started"
            for argument in (*node.args, *(keyword.value for keyword in node.keywords))
        )
    ]
    assert started_calls, "gates/env.py passes the env.started literal to no call"
    for line in started_calls:
        assert ("vsdd.gates.env", line, "env.started") in sites, (line, started_calls)
    env_sites = [site for site in sites if site[0] == "vsdd.gates.env"]
    assert any(value == "env.started" for _, _, value in env_sites), env_sites

    # two fixture modules: A defines the wrapper, B calls it. A also emits
    # at module level and from a non-wrapper function whose local shares the
    # wrapper's parameter name (WR-observe-8: the carried skip binds to the
    # wrapper's own body, and no direct emit — however unresolved — is
    # skipped from the scan; WR-observe-C1-1). Its last two emits are direct
    # and unresolved: a name bound to a folded string (``"wr" + "itten"`` is
    # no literal, only ``ast.Constant`` is) and an f-string, which is an
    # ``ast.JoinedStr`` and no constant either (WR-observe-C1-1)
    module_a = ast.parse(
        "from .events import EventLog\n"
        "log = EventLog(directory, \"s\")\n"
        "TOP = \"job.started\"\n"
        "log.log(TOP, \"info\")\n"
        "def relay(entry_type):\n"
        "    log.log(entry_type, \"info\")\n"
        "def stray():\n"
        "    entry_type = pick()\n"
        "    log.log(entry_type, \"info\")\n"
        "COMPUTED = \"wr\" + \"itten\"\n"
        "log.log(COMPUTED, \"info\")\n"
        "log.log(f\"{TOP}.x\", \"info\")\n",
        filename="a.py",
    )
    module_b = ast.parse(
        "from .a import relay\n"
        "STARTED = \"job.started\"\n"
        "def main():\n"
        "    relay(STARTED)\n"
        "    relay(\"job.done\")\n"
        "    relay(entry_type=STARTED)\n"
        "    relay(computed())\n",
        filename="b.py",
    )
    trees = {"pkg.a": module_a, "pkg.b": module_b}
    constants: dict = {}
    for module, tree in trees.items():
        _collect_literals(tree, module, constants)
    for module, tree in trees.items():
        _collect_imports(tree, module, constants)
    log_locals_of = {module: _eventlog_locals(tree) for module, tree in trees.items()}
    wrappers = _wrapper_index(trees, log_locals_of)
    assert ("pkg.a", "relay") in wrappers  # the wrapper is found in A
    chains = {module: _scope_chains(tree, module) for module, tree in trees.items()}
    # A's own sites: the module-level emit is one, resolved; stray — no
    # wrapper, its entry_type a mere local — and the two direct emits of the
    # last lines are A's unresolved sites, named by line (WR-observe-C1-1:
    # exactly these, so a resolve() that invents a type for an f-string or
    # folds a BinOp of literals fails here); relay's own body is plumbing
    # and no site at all
    sites_a = _sites_of(trees["pkg.a"], "pkg.a", constants, wrappers, chains["pkg.a"])
    assert ("pkg.a", 4, "job.started") in sites_a, sites_a
    unresolved_a = [(line, value) for _, line, value in sites_a if value is None]
    assert unresolved_a == [(9, None), (11, None), (12, None)], unresolved_a
    sites = _sites_of(trees["pkg.b"], "pkg.b", constants, wrappers, chains["pkg.b"])
    resolved = sorted((line, value) for _, line, value in sites if value is not None)
    assert resolved == [(4, "job.started"), (5, "job.done"), (6, "job.started")], resolved
    # the one computed argument is the single unresolved site, named by line
    unresolved = [(line, value) for _, line, value in sites if value is None]
    assert unresolved == [(7, None)], unresolved
    assert all(module == "pkg.b" and line > 0 for module, line, _ in sites)


def test_function_scoped_imports_resolve():
    """STACK-observe-1: the scan reads the imports in force where the emit
    stands — an import inside the emitting function resolves its name
    (``purity_advice._pure_globs`` does exactly this), an import of an outer
    function reaches the inner one, an import inside a nested block of the
    function (a ``try``, an ``if``) is in force for the rest of it, and a
    function-level import shadows a module-level binding of the same name
    inside that function only."""
    module_f = ast.parse(
        "from .events import EventLog\n"
        "log = EventLog(directory, \"s\")\n"
        "TOP = \"job.module\"\n"
        "def scoped():\n"
        "    from .m import TOP\n"
        "    log.log(TOP, \"info\")\n"
        "def sibling():\n"
        "    log.log(TOP, \"info\")\n"
        "def outer():\n"
        "    from .m import DEEP\n"
        "    def inner():\n"
        "        log.log(DEEP, \"info\")\n"
        "def self_contained():\n"
        "    from .m import SELFY\n"
        "    log.log(SELFY, \"info\")\n"
        "def buried():\n"
        "    if True:\n"
        "        from .m import BURIED\n"
        "    log.log(BURIED, \"info\")\n",
        filename="f.py",
    )
    module_m = ast.parse(
        "TOP = \"job.imported\"\n"
        "DEEP = \"job.deep\"\n"
        "SELFY = \"job.selfy\"\n"
        "BURIED = \"job.buried\"\n",
        filename="m.py",
    )
    trees = {"pkg.f": module_f, "pkg.m": module_m}
    constants: dict = {}
    for module, tree in trees.items():
        _collect_literals(tree, module, constants)
    for module, tree in trees.items():
        _collect_imports(tree, module, constants)
    log_locals_of = {module: _eventlog_locals(tree) for module, tree in trees.items()}
    wrappers = _wrapper_index(trees, log_locals_of)
    chains = {module: _scope_chains(tree, module) for module, tree in trees.items()}
    sites = _sites_of(trees["pkg.f"], "pkg.f", constants, wrappers, chains["pkg.f"])
    resolved = sorted((line, value) for _, line, value in sites if value is not None)
    # 6: the function's own import wins over the module literal of the same
    # name; 8: the sibling still reads the module's binding — no leak;
    # 12: the outer function's import is in force in the nested one;
    # 15: the importing function resolves its own import; 19: the import of
    # the ``if`` block is in force for the rest of the function
    assert resolved == [
        (6, "job.imported"),
        (8, "job.module"),
        (12, "job.deep"),
        (15, "job.selfy"),
        (19, "job.buried"),
    ], resolved
    unresolved = [(line, value) for _, line, value in sites if value is None]
    assert unresolved == [], unresolved


def test_module_alias_resolves():
    """widen-observe-r3-C1-1: an emit argument written ``module.NAME``
    resolves through the module alias — ``from . import m`` at module level,
    ``import pkg.m as m`` at module level, and both again inside the
    emitting function (STACK-observe-1's third shape). Every case must
    resolve to the constant of the module the alias names. A second fixture
    binds the alias only inside the emitting function — no module-level
    binding of it — and shadows it at module level with another module
    (STACK-observe-1): the function's emit reads the function's own import,
    the module-level emit the shadow's module."""
    module_f = ast.parse(
        "from .events import EventLog\n"
        "from . import m\n"
        "import pkg.m as mm\n"
        "log = EventLog(directory, \"s\")\n"
        "log.log(m.TOP, \"info\")\n"
        "log.log(mm.TOP, \"info\")\n"
        "def scoped():\n"
        "    from . import m\n"
        "    import pkg.m as mm\n"
        "    log.log(m.TOP, \"info\")\n"
        "    log.log(mm.TOP, \"info\")\n",
        filename="f.py",
    )
    module_m = ast.parse(
        "TOP = \"job.imported\"\n",
        filename="m.py",
    )
    trees = {"pkg.f": module_f, "pkg.m": module_m}
    constants: dict = {}
    for module, tree in trees.items():
        _collect_literals(tree, module, constants)
    for module, tree in trees.items():
        _collect_imports(tree, module, constants)
    log_locals_of = {module: _eventlog_locals(tree) for module, tree in trees.items()}
    wrappers = _wrapper_index(trees, log_locals_of)
    chains = {module: _scope_chains(tree, module) for module, tree in trees.items()}
    sites = _sites_of(trees["pkg.f"], "pkg.f", constants, wrappers, chains["pkg.f"])
    resolved = sorted((line, value) for _, line, value in sites if value is not None)
    # 5 and 6: the module-level aliases; 10 and 11: the function's own
    assert resolved == [
        (5, "job.imported"),
        (6, "job.imported"),
        (10, "job.imported"),
        (11, "job.imported"),
    ], resolved
    unresolved = [(line, value) for _, line, value in sites if value is None]
    assert unresolved == [], unresolved

    # Second fixture: the alias bound only inside the emitting function, and
    # a module-level shadow of another module under the same name
    # (STACK-observe-1, third shape). With the function layer unread the
    # cases at 7 and 10 fail — the shadow's answer, or an unresolved site.
    module_f2 = ast.parse(
        "from .events import EventLog\n"       # 1
        "from . import other as m\n"           # 2
        "log = EventLog(directory, \"s\")\n"   # 3
        "log.log(m.TOP, \"info\")\n"           # 4
        "def only():\n"                        # 5
        "    from . import m\n"                # 6
        "    log.log(m.TOP, \"info\")\n"       # 7
        "def spelled():\n"                     # 8
        "    import pkg.m as m\n"              # 9
        "    log.log(m.TOP, \"info\")\n",      # 10
        filename="f2.py",
    )
    module_m2 = ast.parse("TOP = \"job.imported\"\n", filename="m2.py")
    module_o = ast.parse("TOP = \"job.other\"\n", filename="o.py")
    trees = {"pkg.f2": module_f2, "pkg.m": module_m2, "pkg.other": module_o}
    constants: dict = {}
    for module, tree in trees.items():
        _collect_literals(tree, module, constants)
    for module, tree in trees.items():
        _collect_imports(tree, module, constants)
    log_locals_of = {module: _eventlog_locals(tree) for module, tree in trees.items()}
    wrappers = _wrapper_index(trees, log_locals_of)
    chains = {module: _scope_chains(tree, module) for module, tree in trees.items()}
    sites = _sites_of(trees["pkg.f2"], "pkg.f2", constants, wrappers, chains["pkg.f2"])
    resolved = sorted((line, value) for _, line, value in sites if value is not None)
    # 4: the module-level alias names pkg.other; 7 and 10: the function's own
    # import is the only binding of m there, whichever spelling it carries
    assert resolved == [
        (4, "job.other"),
        (7, "job.imported"),
        (10, "job.imported"),
    ], resolved
    unresolved = [(line, value) for _, line, value in sites if value is None]
    assert unresolved == [], unresolved


def test_from_import_attr_miss_does_not_read_the_package():
    """widen-hook-core-r3-C1-1: for an alias bound by ``from P import M``,
    the scan reads ``M.attr`` only as ``(P.M, attr)`` — a miss is an
    unresolved site, never a read through ``P``: Python answers ``M.attr``
    with what ``M`` holds, whether ``M`` is a submodule or an object, so the
    package's own literal is not what the emit carries. Break: the ``P
    re-exports NAME`` fallback put back in ``resolve_attribute``, and both
    cases come out resolved to the package's ``TOP``."""
    module_pkg = ast.parse(
        "TOP = \"job.package\"\n"
        "obj = object()\n",
        filename="pkg_init.py",
    )
    module_m = ast.parse(
        "TOP = compute()\n",  # no literal: (pkg.m, TOP) never enters constants
        filename="m.py",
    )
    module_f = ast.parse(
        "from .events import EventLog\n"    # 1
        "from . import m\n"                 # 2
        "log = EventLog(directory, \"s\")\n"
        "log.log(m.TOP, \"info\")\n"        # 4
        "def g():\n"                        # 5
        "    from . import obj\n"           # 6
        "    log.log(obj.TOP, \"info\")\n", # 7
        filename="f.py",
    )
    trees = {"pkg": module_pkg, "pkg.m": module_m, "pkg.f": module_f}
    constants: dict = {}
    for module, tree in trees.items():
        _collect_literals(tree, module, constants)
    for module, tree in trees.items():
        _collect_imports(tree, module, constants)
    log_locals_of = {module: _eventlog_locals(tree) for module, tree in trees.items()}
    wrappers = _wrapper_index(trees, log_locals_of)
    chains = {module: _scope_chains(tree, module) for module, tree in trees.items()}
    sites = _sites_of(trees["pkg.f"], "pkg.f", constants, wrappers, chains["pkg.f"])
    # 4: pkg.m's own TOP is computed, so the site does not resolve — and
    # certainly not to the package's TOP; 7: an object's attribute is beyond
    # the scan for good
    assert sorted((line, value) for _, line, value in sites) == [
        (4, None),
        (7, None),
    ], sites


def test_wrapper_imported_in_the_caller():
    """STACK-observe-1, second shape: a wrapper imported inside the calling
    function is measured at the call — the import the calling function holds
    names the wrapper in the index, so an unresolvable argument fails with
    file and line instead of passing unseen."""
    module_a = ast.parse(
        "from .events import EventLog\n"
        "log = EventLog(directory, \"s\")\n"
        "def relay(entry_type):\n"
        "    log.log(entry_type, \"info\")\n",
        filename="a.py",
    )
    module_c = ast.parse(
        "STARTED = \"job.started\"\n"
        "def main():\n"
        "    from .a import relay\n"
        "    relay(STARTED)\n"
        "    relay(\"job.done\")\n"
        "    relay(computed())\n",
        filename="c.py",
    )
    trees = {"pkg.a": module_a, "pkg.c": module_c}
    constants: dict = {}
    for module, tree in trees.items():
        _collect_literals(tree, module, constants)
    for module, tree in trees.items():
        _collect_imports(tree, module, constants)
    log_locals_of = {module: _eventlog_locals(tree) for module, tree in trees.items()}
    wrappers = _wrapper_index(trees, log_locals_of)
    assert ("pkg.a", "relay") in wrappers
    chains = {module: _scope_chains(tree, module) for module, tree in trees.items()}
    sites = _sites_of(trees["pkg.c"], "pkg.c", constants, wrappers, chains["pkg.c"])
    resolved = sorted((line, value) for _, line, value in sites if value is not None)
    # the call sites exist and resolve: the wrapper's import inside main is
    # read (4 and 6 name the caller's own literals and gaps)
    assert resolved == [(4, "job.started"), (5, "job.done")], resolved
    unresolved = [(line, value) for _, line, value in sites if value is None]
    assert unresolved == [(6, None)], unresolved


def test_rule_outcomes_are_constants_not_literals():
    """WR-observe-13 (plan 4): the rule outcomes are spoken only through the
    model's constants — no string literal of the observe package or the
    events CLI spells one out, so the table can move without a drift."""
    outcomes = {
        EVENT_RULE_BLOCK,
        EVENT_RULE_WOULD_BLOCK,
        EVENT_RULE_ADVISE,
        EVENT_RULE_ERROR,
        EVENT_RULE_TIMEOUT,
    }
    targets = sorted((PACKAGE / "observe").glob("*.py"))
    targets.append(PACKAGE / "cli" / "cmd_events.py")
    for path in targets:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                assert node.value not in outcomes, (path, node.lineno, node.value)


def test_unresolved_attribute_receivers_stay_unresolved():
    """widen-hook-core-r3-C2-2: an attribute emit whose receiver is no
    import alias — an unbound name, ``self.KIND`` inside a method, a dotted
    chain — is an unresolved site: ``resolve_attribute``'s final
    ``return None``. That answer is the guard that makes
    ``test_emitted_known`` fail on an emit the scan cannot measure. Break:
    the final return made to return a type, and these sites resolve."""
    module_u = ast.parse(
        "from .events import EventLog\n"           # 1
        "log = EventLog(directory, \"s\")\n"       # 2
        "log.log(unbound.TOP, \"info\")\n"         # 3
        "class C:\n"                               # 4
        "    def m(self):\n"                       # 5
        "        log.log(self.KIND, \"info\")\n"   # 6
        "log.log(a.b.TOP, \"info\")\n",            # 7
        filename="u.py",
    )
    trees = {"pkg.u": module_u}
    constants: dict = {}
    for module, tree in trees.items():
        _collect_literals(tree, module, constants)
    for module, tree in trees.items():
        _collect_imports(tree, module, constants)
    log_locals_of = {module: _eventlog_locals(tree) for module, tree in trees.items()}
    wrappers = _wrapper_index(trees, log_locals_of)
    chains = {module: _scope_chains(tree, module) for module, tree in trees.items()}
    sites = _sites_of(trees["pkg.u"], "pkg.u", constants, wrappers, chains["pkg.u"])
    assert sorted((line, value) for _, line, value in sites) == [
        (3, None),
        (6, None),
        (7, None),
    ], sites


def test_all_documented():
    """Part 2's end state: the table documents every type the code emits.
    OBS-1's seven rows landed with H1 and the strict expected-failure mark
    went with them (STACK-hook-core-1): a row taken away fails here, an
    emitted type without a row fails test_emitted_known."""
    sites = every_sites()
    emitted = {value for _, _, value in sites}
    assert emitted <= set(documented_types()), emitted - set(documented_types())

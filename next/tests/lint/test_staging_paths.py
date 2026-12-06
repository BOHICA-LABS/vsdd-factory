"""The staging paths stay out of the tests (ORCH-317, CO2).

A test that builds a path from its own place -- ``parents[3]``,
``NEXT.parent``, a join of a constant ``next`` -- answers in the staged
layout and breaks in the promoted one (cutover step X3). The one reader of
the tree's place is :mod:`tests.tree`; this lint walks every other module
under ``tests/`` by ``ast`` and holds each one level with the helper or, for
the files a run in flight holds, a row of
``OWED`` below. The ledger is empty today: the last of its rows came out
when ``tests/unit/test_state_decisions.py`` was brought level (ORCH-520),
and a file the walk finds and no row holds fails the run. The walk knows
three offences:

``above-root``      a path derived from the module's own place that climbs
                    above the tree's root -- the root's level follows from
                    the file's own depth under ``tests/``;
``next-join``       such a path joined with a part named ``next``;
``imported-place``  a name imported from another test module, itself a
                    place, climbed here (resolved one step).

The walk reads every statement of every scope: module, class and function
bodies and every nested block (an ``if``'s and a loop's ``orelse``, a
handler's and a ``finally``'s suite) bind their targets and give up every
expression they hold, so an ``assert``'s test, an ``if`` or ``while`` test,
a ``for`` iterator, a ``with`` item, a call's keyword and a module-level
expression statement are all reached. A binding target that binds nothing
-- an ``Attribute``, a ``Subscript`` or a ``Starred``, or a position of a
tuple target that is neither a name nor a tuple nor a list -- still has
its value judged where it stands, and the expressions the target itself
holds -- a Subscript's value and slice, an Attribute's value, a Starred's
inner target -- are judged beside it (r3-C2-1, ORCH-667). The module's
names are bound first,
over the whole body, so a function reads a place the module binds below the
def; a ``global NAME`` a function binds reaches the module's environment,
its binding gathered in the first pass, before any body is judged
(C1-1 (4)). A walrus binds through the same one home: a ``global``-declared
name a walrus binds reaches the scope the def was met in, its binding
gathered with the first pass's bindings, and a walrus inside a
comprehension binds in the scope enclosing the comprehension -- a name
a comprehension nested inside another binds chains through the enclosing
comprehension's bag (ORCH-667). A lambda is a scope of its own: a walrus in
its body binds in the lambda, and the ``global`` declarations of the scope
it stands in are not the lambda's; the lambda's defaults are no part of that
scope -- Python judges them where the lambda stands -- and a parameter holds
the place its default gives it, None without one
(co-final-product-12-C2-1, co-final-product-24-C1-1). An iteration
target -- a ``for``'s or a comprehension
generator's, and no other (C2-2) -- over a Tuple or List literal is bound
to each element of it -- a bare name among them to the lowest place, the
one whose climbs bite first (C1-1 (1), (2)) -- and a tuple target against
a literal of tuples, each as long as the target, is bound position by
position: every position takes the lowest place among the elements at
that position, a position that is itself a Tuple or List takes its column
the same way, and a Starred, Attribute or Subscript position binds
nothing (C1-1 (3)). An assignment's target unpacks the outer literal of
its value and no more (C2-2); there is no one-tuple unwrap of an
assignment's value.
It knows ``os.path.dirname`` as a climb, ``os.path.abspath``/``realpath``/
``normpath`` and ``Path`` (bare, ``pathlib.Path``, ``PurePosixPath``,
``PureWindowsPath``) as the place they are given, ``os.path.join`` as a join
of its parts, a part ``..`` or ``os.pardir`` as a climb -- a constant part
split on ``/``, every ``..`` segment of it one climb (C1-1 (5)) -- and a
module alias (``import a.b.c as H``, ``from a.b import c as H``,
``import a.b.c``) so that ``H.NAME`` is an imported place, two bare imports
under one top package one tree of names (C1-1 (7)).

What an ``ast`` walk cannot see: a place passed into a helper or returned
by a fixture, and ``self.ATTR`` of a class attribute. The cutover proof
(``promote_and_run.sh``) is the guarantee measured elsewhere.

Not offences: a path built under a temp folder, the word ``next/`` in a
docstring, a comment, a message, or in data handed to the code under test.
The breaks of the round are data in ``staging_paths_breaks.json`` beside
this file, and their honesty is judged here too.
"""

import ast
import json
import os
import symtable
from pathlib import Path

from tests.design import design_path
from tests.tree import ROOT, staged, tree_path

MARK = "staging-only: the promotion commit deletes this file"

#: Keys of a scope's environment that are no test's name: the names a
#: ``global`` declaration routes to the enclosing scope, the enclosing
#: scope itself (ORCH-317 (11)), and the bag a comprehension's scope carries
#: for the names a walrus binds while it is the environment of the
#: evaluation (ORCH-667).
_GLOBALS = object()
_MODULE = object()
_WALRUS = object()

#: The files a run in flight holds; each still offends the walk, each is
#: brought level by its holder, and the row fails the day the file is
#: level -- the holder's report-taker hears it from the riders. Empty
#: today: the last row came out when its file was brought level (ORCH-520).
OWED = {}

TABLE = Path(__file__).resolve().parent / "staging_paths_breaks.json"


class _ModuleNS:
    """Another test module's module-level bindings, reached as a name:
    ``import a.b.c as H`` or ``from a.b import c as H``, then ``H.NAME`` is
    an imported place."""

    def __init__(self, bindings: dict) -> None:
        self.bindings = bindings


class _Place:
    """What a name holds: ``("path", level, imported)`` or ``None``. The
    level counts directory parts below the tree's root -- the root is 0, a
    file of ``tests/unit`` sits at 3 -- and a level below 0 is above the
    root. ``imported`` marks a name resolved from another test module."""

    def __init__(self, file_b: int, path=None, root=None) -> None:
        self.file_b = file_b
        self.path = path
        self.root = root
        self.offences: list[tuple[str, int]] = []

    def eval(self, node, env):
        if node is None:
            return None
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            left = self.eval(node.left, env)
            return self.join(left, node.right, env, node)
        if isinstance(node, ast.Call):
            return self.eval_call(node, env)
        if isinstance(node, ast.Attribute):
            if node.attr == "__file__":
                # the module's own place; another module's __file__ is not
                # traced, its depth is not this file's to know
                if isinstance(node.value, ast.Name) and node.value.id == "__file__":
                    return ("path", self.file_b, False)
                return None
            base = self.eval(node.value, env)
            if isinstance(base, _ModuleNS):
                return base.bindings.get(node.attr)
            if node.attr == "parent":
                return self.climb(base, node, 0)
            if node.attr == "parents":
                return base
            return None
        if isinstance(node, ast.Subscript):
            base = self.eval(node.value, env)
            idx = node.slice
            if base and base[0] == "path":
                val = idx
                if idx.__class__.__name__ == "Index":  # an old-style wrapper
                    val = idx.value
                if isinstance(val, ast.Constant) and isinstance(val.value, int):
                    return self.climb(base, node, val.value)
                return base
            self.eval(idx, env)
            return None
        if isinstance(node, ast.Name):
            if node.id == "__file__":
                return ("path", self.file_b, False)
            return env.get(node.id)
        if isinstance(node, ast.Lambda):
            # a lambda is a scope of its own (co-final-product-12-C2-1): its
            # defaults are evaluated in the environment it stands in -- Python
            # judges them there, and the offence a default holds is this
            # statement's (co-final-product-24-C1-1) -- its body in a scope of
            # its own: without the enclosing declared set, each parameter
            # bound to the place its default evaluated to (None without one),
            # and a bag of its own for the names a walrus binds, not carried
            # out: the lambda binds nothing outside itself
            positional = (*node.args.posonlyargs, *node.args.args)
            # the defaults line up with the last len(defaults) parameters of
            # posonlyargs + args, and with the kw-only parameters one by one
            places: dict = {}
            for argument, default in zip(
                    positional[len(positional) - len(node.args.defaults):],
                    node.args.defaults):
                places[argument.arg] = self.eval(default, env)
            for argument, default in zip(node.args.kwonlyargs,
                                         node.args.kw_defaults):
                if default is not None:
                    places[argument.arg] = self.eval(default, env)
            body_env = {k: v for k, v in env.items() if k is not _GLOBALS}
            body_env[_WALRUS] = {}
            for argument in (*positional, *node.args.kwonlyargs):
                body_env[argument.arg] = None
            for argument, place in places.items():
                body_env[argument] = place
            if node.args.vararg is not None:
                body_env[node.args.vararg.arg] = None
            if node.args.kwarg is not None:
                body_env[node.args.kwarg.arg] = None
            self.eval(node.body, body_env)
            return None
        if isinstance(node, ast.NamedExpr):
            got = self.eval(node.value, env)
            if isinstance(node.target, ast.Name):
                # through _bind_name, never by writing the environment
                # directly: a `global`-declared name a walrus binds reaches
                # the scope the def was met in (ORCH-667); inside a
                # comprehension the binding is recorded in the bag the
                # comprehension's scope carries, carried out when it ends
                bag = env.get(_WALRUS)
                if isinstance(bag, dict):
                    bag[node.target.id] = got
                _bind_name(self, node.target, got, env)
            return got
        if isinstance(node, ast.IfExp):
            self.eval(node.test, env)
            return self.eval(node.body, env) or self.eval(node.orelse, env)
        if isinstance(node, (ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp)):
            return self._comprehension(node, env)
        for child in ast.iter_child_nodes(node):
            self.eval(child, env)
        return None

    def _comprehension(self, node, env):
        """A comprehension's own scope: each generator's target bound to the
        place its iterable holds, every condition and the element itself
        evaluated in that scope (ORCH-317 (10))."""
        # a scope of declarations of its own: the comprehension's env
        # carries no enclosing declared set, so its Global branch makes
        # its own (r3-C1-2)
        scope = {k: v for k, v in env.items() if k is not _GLOBALS}
        # the bag the names a walrus binds here are recorded in, carried
        # out into the enclosing environment when the comprehension ends
        # (ORCH-667)
        scope[_WALRUS] = {}
        for generator in node.generators:
            _bind_target(self, generator.target, generator.iter, scope,
                         iterated=True)
            for condition in generator.ifs:
                self.eval(condition, scope)
        if isinstance(node, ast.DictComp):
            self.eval(node.key, scope)
            self.eval(node.value, scope)
        else:
            self.eval(node.elt, scope)
        # a walrus binds in the scope enclosing the comprehension: every
        # name its evaluation bound is carried out through _bind_name
        # (ORCH-667); the enclosing env is itself a comprehension's scope
        # when its _WALRUS bag stands -- the name enters that bag too, so
        # the name a comprehension nested inside another binds survives
        # the enclosing comprehension's end (ORCH-667)
        enclosing = env.get(_WALRUS)
        for name, value in scope[_WALRUS].items():
            _bind_name(self, ast.Name(id=name, ctx=ast.Store()), value, env)
            if isinstance(enclosing, dict):
                enclosing[name] = value
        return None

    def eval_call(self, node, env):
        func = node.func
        if isinstance(func, ast.Attribute):
            receiver = self.eval(func.value, env)
            name = func.attr
        elif isinstance(func, ast.Name):
            receiver = None
            name = func.id
        else:
            receiver = None
            name = None
        # every keyword is reached: a place may stand in ``cwd=``, ``mode=``,
        # any keyword of any call
        for kw in node.keywords:
            self.eval(kw.value, env)
        if name in ("Path", "PurePath", "PosixPath", "WindowsPath",
                    "PurePosixPath", "PureWindowsPath"):
            return self.eval(node.args[0], env) if node.args else None
        if name in ("resolve", "absolute"):
            got = self.eval(node.args[0], env) if node.args else None
            return receiver if receiver is not None else got
        if name in ("abspath", "realpath", "normpath"):
            got = self.eval(node.args[0], env) if node.args else None
            return got if got is not None else receiver
        if name == "dirname":
            return self.climb(
                self.eval(node.args[0], env) if node.args else None, node, 0)
        if name in ("join", "joinpath"):
            base = receiver if receiver and receiver[0] == "path" else None
            for arg in node.args:
                if base is None:
                    base = self.eval(arg, env)
                else:
                    base = self.join(base, arg, env, node)
            return base
        for arg in node.args:
            self.eval(arg, env)
        if isinstance(func, ast.Attribute):
            if name == "parent":
                return self.climb(receiver, node, 0)
            if name == "parents":
                return receiver
        return None

    def climb(self, base, node, k):
        if base and base[0] == "path":
            level = base[1] - 1 - k
            if level < 0:
                rule = "imported-place" if base[2] else "above-root"
                self.offences.append((rule, node.lineno))
            return ("path", level, base[2])
        return base

    def join(self, base, arg, env, node):
        got = self.eval(arg, env)
        if base and base[0] == "path":
            part = self._constant_part(arg, env)
            if part is not None:
                # a constant part is split on '/': every '..' or os.pardir
                # segment of it one climb, every other segment one step down,
                # a segment named 'next' a join of the staging folder
                # (ORCH-317 (13), C1-1 (5))
                level = base[1]
                for segment in part.split("/"):
                    if not segment or segment == ".":
                        continue
                    if segment in ("..", os.pardir):
                        level -= 1
                        if level < 0:
                            rule = "imported-place" if base[2] else "above-root"
                            self.offences.append((rule, node.lineno))
                    else:
                        if segment == "next":
                            self.offences.append(("next-join", node.lineno))
                        level += 1
                return ("path", level, base[2])
            return base
        return got

    @staticmethod
    def _constant_part(arg, env) -> "str | None":
        """The constant name a join part spells: a string literal,
        ``os.pardir`` spelled ``os.pardir``, or a name the import bound, as
        ``from os import pardir`` (ORCH-317 (13), C1-1 (6))."""
        if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
            return arg.value
        if isinstance(arg, ast.Attribute) and arg.attr == "pardir":
            return os.pardir
        if isinstance(arg, ast.Name) and isinstance(env.get(arg.id), str):
            return env[arg.id]
        return None

    def import_names(self, node, env) -> None:
        """``from M import N`` bound in the scope that holds it -- module
        level or a function's: N a module of its own (the name then holds
        that module's bindings) or a name of M, relative imports included."""
        if self.path is None or self.root is None:
            return
        for alias in node.names:
            if alias.name == "*":
                continue
            bound = alias.asname or alias.name
            if node.module in ("os", "os.path") and alias.name == "pardir":
                # from os import pardir: the constant itself, read wherever
                # the import bound it (C1-1 (6))
                env[bound] = os.pardir
                continue
            if node.module:
                base = node.module
            else:
                parts = list(self.path.parent.relative_to(self.root).parts)
                for _ in range(max((node.level or 1) - 1, 0)):
                    if parts:
                        parts.pop()
                base = ".".join(parts)
            if not base:
                continue
            ns = _module_ns(f"{base}.{alias.name}", self.path, self.root)
            if ns is not None:
                env[bound] = ns
                continue
            source_env = _module_bindings(base, self.path, self.root)
            got = source_env.get(alias.name) if source_env else None
            if isinstance(got, tuple) and got and got[0] == "path":
                env[bound] = ("path", got[1], True)
            else:
                env[bound] = got


_BINDING_CACHE: dict = {}
_BEING_BOUND: set = set()


def _module_bindings(dotted: str, path: Path, root: Path) -> "dict | None":
    """The module-level environment of the module ``dotted``: a candidate
    beside the importing file first, then under the tree's root. ``None``
    when no such file stands; ``{}`` while the module is still being read,
    so two modules that import each other end their recursion (C2-1)."""
    key = (dotted, str(path), str(root))
    if key in _BEING_BOUND:
        return {}  # a cycle: the module answers half-read, no recursion
    if key in _BINDING_CACHE:
        return _BINDING_CACHE[key]
    parts = dotted.split(".")
    stem = "/".join(parts) + ".py"
    candidates = [path.parent / stem, root / stem]
    if parts[0] == "tests":
        candidates.reverse()  # an absolute import reads from the root
    source = next((c for c in candidates if c.is_file()), None)
    if source is None:
        return None
    try:
        source_tree = ast.parse(source.read_text(encoding="utf-8"))
    except SyntaxError:
        return None
    _BEING_BOUND.add(key)
    try:
        walker = _Place(len(source.relative_to(root).parts), source, root)
        source_env: dict = {}
        _scan(walker, source_tree.body, source_env, functions=False)
    finally:
        _BEING_BOUND.discard(key)
    _BINDING_CACHE[key] = source_env
    return source_env


def _module_ns(dotted: str, path: Path, root: Path):
    """The module-level bindings of ``dotted``, wrapped for ``H.NAME``
    reads, each path place marked imported; ``None`` when no such module."""
    bindings = _module_bindings(dotted, path, root)
    if bindings is None:
        return None
    marked = {}
    for name, place in bindings.items():
        if isinstance(place, tuple) and place and place[0] == "path":
            marked[name] = ("path", place[1], True)
        else:
            marked[name] = place
    return _ModuleNS(marked)


def _merged_ns(into: _ModuleNS, add: _ModuleNS) -> _ModuleNS:
    """Two namespace trees under one top package, their branches united
    (C1-1 (7)): ``import tests.unit.h`` and ``import tests.lint.o`` leave
    both ``tests.unit`` and ``tests.lint`` readable."""
    merged = dict(into.bindings)
    for name, place in add.bindings.items():
        other = merged.get(name)
        if isinstance(other, _ModuleNS) and isinstance(place, _ModuleNS):
            merged[name] = _merged_ns(other, place)
        else:
            merged[name] = place
    return _ModuleNS(merged)


def _lowest(places: list):
    """The lowest path place among the places, the one whose climbs bite
    first (C1-1 (1), (2)); ``None`` when no path place is among them."""
    lows = [place for place in places
            if isinstance(place, tuple) and place and place[0] == "path"]
    return min(lows, key=lambda place: place[1]) if lows else None


def _bind_name(walker, target: ast.Name, value, env: dict) -> None:
    """One name bound to the value already evaluated: a ``global``-declared
    name binds into the enclosing scope the def was met in (ORCH-317 (11))."""
    module = env.get(_MODULE)
    if module is not None and target.id in env.get(_GLOBALS, ()):
        module[target.id] = value
    else:
        env[target.id] = value


def _bind_target(walker, target, value_node, env: dict,
                 iterated: bool = False) -> None:
    """Bind an assignment target: a name, or every name of a tuple -- against
    a tuple value element by element, else every name the whole value
    (ORCH-317 (12)). The literal rules hold for an iteration target only --
    a ``for``'s or a comprehension generator's, and no other (C2-2): a bare
    name over a Tuple or List literal of several elements takes the lowest
    place among them, the one whose climbs bite first (C1-1 (1), (2)), and
    a literal of one element takes that element (C1-1 (1)); a name bound in
    an assignment or a ``with`` over a literal reads as any value, the
    subscripts it is climbed through judged where they stand (C2-2). A tuple
    target takes a literal of tuples, each as long as the target, position
    by position (C1-1 (3)): every position takes the lowest place among the
    elements at that position, a position that is itself a Tuple or List
    takes its column the same way, and a Starred, Attribute or Subscript
    position binds nothing. An assignment's target unpacks the outer
    literal of its value and no more; there is no one-tuple unwrap. A
    ``global``-declared name binds into the enclosing scope the def was met
    in (ORCH-317 (11))."""
    if isinstance(target, ast.Name):
        if (iterated and isinstance(value_node, (ast.Tuple, ast.List))
                and len(value_node.elts) > 1):
            value = _lowest([walker.eval(elt, env) for elt in value_node.elts])
        elif (iterated and isinstance(value_node, (ast.Tuple, ast.List))
                and len(value_node.elts) == 1):
            # a lone element of a literal has the place: for base in (NEXT,)
            value = walker.eval(value_node.elts[0], env)
        else:
            value = walker.eval(value_node, env)
        _bind_name(walker, target, value, env)
    elif isinstance(target, (ast.Tuple, ast.List)):
        if (isinstance(value_node, (ast.Tuple, ast.List))
                and iterated and value_node.elts
                and all(isinstance(elt, (ast.Tuple, ast.List))
                        and len(elt.elts) == len(target.elts)
                        for elt in value_node.elts)):
            # a literal of tuples, each as long as the target: every target
            # position takes the lowest place among the elements at that
            # position -- for _b, _n in ((NEXT, 1), (NEXT, 2)) (C1-1 (3)).
            # Only a Name is bound here; a nested Tuple or List takes its
            # column, bound in turn; a Starred, Attribute or Subscript
            # position binds nothing, so the walk never dies on a position
            # it cannot read (C1-1)
            for position, element_target in enumerate(target.elts):
                if isinstance(element_target, ast.Name):
                    places = [walker.eval(element.elts[position], env)
                              for element in value_node.elts]
                    _bind_name(walker, element_target, _lowest(places), env)
                elif isinstance(element_target, (ast.Tuple, ast.List)):
                    column = ast.Tuple(
                        elts=[element.elts[position]
                              for element in value_node.elts],
                        ctx=ast.Load())
                    _bind_target(walker, element_target, column, env,
                                 iterated=True)
                else:
                    # a position that binds nothing still has its column
                    # judged where it stands, and the expressions the
                    # position itself holds are judged beside it (r3-C2-1,
                    # ORCH-667)
                    for element in value_node.elts:
                        walker.eval(element.elts[position], env)
                    _eval_target_parts(walker, element_target, env)
            return
        if (isinstance(value_node, (ast.Tuple, ast.List))
                and len(target.elts) == len(value_node.elts)):
            for elt, val in zip(target.elts, value_node.elts):
                _bind_target(walker, elt, val, env, iterated)
        else:
            for elt in target.elts:
                _bind_target(walker, elt, value_node, env, iterated)
    else:
        # a target that binds nothing -- an Attribute, a Subscript or a
        # Starred -- still has its value judged where it stands, and the
        # expressions the target itself holds are judged beside it: a
        # Subscript's value and slice, an Attribute's value, a Starred's
        # inner target (ORCH-667); a repeat evaluation reports nothing
        # twice, the offences are de-duplicated by sorted(set(...)) (r3-C2-1)
        walker.eval(value_node, env)
        _eval_target_parts(walker, target, env)


def _eval_target_parts(walker, target, env: dict) -> None:
    """The expressions a target that binds nothing holds, judged where they
    stand: a Subscript's value and slice, an Attribute's value, a Starred's
    inner target the same way (ORCH-667)."""
    if isinstance(target, ast.Starred):
        _eval_target_parts(walker, target.value, env)
        return
    if isinstance(target, ast.Subscript):
        walker.eval(target.value, env)
        walker.eval(target.slice, env)
        return
    if isinstance(target, ast.Attribute):
        walker.eval(target.value, env)


def _first_pass_globals(walker, stmts, module_env: dict, declared: set) -> None:
    """Pass one, inside a def or a class body: the ``global`` names the scope
    declares and the bindings those names take -- however deep the block
    beneath it -- land in the module's environment before any body is judged,
    so a def above them in the text still reads them (C1-1 (4)). No other
    local of the function reaches the module."""
    for node in stmts:
        if isinstance(node, ast.Global):
            declared.update(node.names)
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                _bind_global(walker, target, node.value, module_env, declared)
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            _bind_global(walker, node.target, node.value, module_env, declared)
        else:
            _walrus_globals(walker, node, module_env, declared)
            _globals_blocks(walker, node, module_env, declared)


def _walrus_globals(walker, node, module_env: dict, declared: set) -> None:
    """Every ``NamedExpr`` a statement of the scope holds, however deep its
    blocks, whose name the scope declares ``global``: the binding lands in
    the module's environment in the first pass, as an assignment's does,
    the value judged where it stands (ORCH-667). A nested def or class body
    is a scope of its own (C2-2), and a lambda's body too: a ``global`` the
    enclosing def declares is not the body's, so the lambda's walrus binds
    in the lambda (co-final-product-12-C2-1); the walruses of a def or class
    are gathered with their own declarations, by their own first pass. A
    lambda's defaults are no part of the lambda's scope -- Python judges
    them in the scope the lambda stands in -- so their walruses are walked
    with the scope's declared set, and the body is not entered
    (co-final-product-24-C1-1)."""
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return
    if isinstance(node, ast.Lambda):
        # the defaults are judged in the scope the lambda stands in; the
        # body is a scope of its own and is not entered
        for default in node.args.defaults:
            _walrus_globals(walker, default, module_env, declared)
        for default in node.args.kw_defaults:
            if default is not None:
                _walrus_globals(walker, default, module_env, declared)
        return
    if isinstance(node, ast.NamedExpr):
        if (isinstance(node.target, ast.Name)
                and node.target.id in declared):
            module_env[node.target.id] = walker.eval(node.value, module_env)
        return
    for _field, value in ast.iter_fields(node):
        if isinstance(value, ast.AST):
            _walrus_globals(walker, value, module_env, declared)
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, ast.AST):
                    _walrus_globals(walker, item, module_env, declared)


def _globals_blocks(walker, node, module_env: dict, declared: set) -> None:
    """The blocks a statement holds, walked with the scope's declarations;
    a nested def or class body is a scope of its own, with declarations of
    its own -- a ``global`` it declares is not the enclosing def's (C2-2)."""
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        _first_pass_globals(walker, node.body, module_env, set())
        return
    for _field, value in ast.iter_fields(node):
        if isinstance(value, list):
            inner = [item for item in value if isinstance(item, ast.stmt)]
            if inner:
                _first_pass_globals(walker, inner, module_env, declared)
        elif isinstance(value, ast.AST):
            _globals_blocks(walker, value, module_env, declared)


def _bind_global(walker, target, value_node, module_env: dict,
                 declared: set) -> None:
    """One assignment of the first pass, bound only when its target name is
    one of the ``global`` names the scope declared."""
    if isinstance(target, ast.Name):
        if target.id in declared:
            module_env[target.id] = walker.eval(value_node, module_env)
        return
    if isinstance(target, (ast.Tuple, ast.List)):
        if (isinstance(value_node, (ast.Tuple, ast.List))
                and len(target.elts) == len(value_node.elts)):
            for elt, val in zip(target.elts, value_node.elts):
                _bind_global(walker, elt, val, module_env, declared)
        else:
            for elt in target.elts:
                _bind_global(walker, elt, value_node, module_env, declared)


def _scan(walker: _Place, stmts, env: dict, functions: bool = True) -> None:
    """One loop under one rule: every statement of every scope binds its
    assignment targets, then every expression the statement holds is
    evaluated in that scope's environment."""
    for node in stmts:
        _statement(walker, node, env, functions)


def _statement(walker: _Place, node, env: dict, functions: bool) -> None:
    if isinstance(node, ast.Assign):
        for target in node.targets:
            _bind_target(walker, target, node.value, env)
        return
    if isinstance(node, ast.AnnAssign):
        _bind_target(walker, node.target, node.value, env)
        return
    if isinstance(node, ast.AugAssign):
        walker.eval(node.value, env)
        # the target's own expressions are judged beside its value, as an
        # assignment's are (ORCH-667)
        _eval_target_parts(walker, node.target, env)
        return
    if isinstance(node, ast.Global):
        # the declared names route this scope's bindings of them to the
        # scope the def was met in (ORCH-317 (11))
        declared = env.get(_GLOBALS)
        if not isinstance(declared, set):
            declared = set()
            env[_GLOBALS] = declared
        declared.update(node.names)
        return
    if isinstance(node, (ast.For, ast.AsyncFor)):
        # the target bound to the iterated place: a Tuple or List literal
        # iterated element by element -- a bare name over several the lowest
        # place among them (C1-1 (1)), a tuple target a yielded tuple,
        # position by position (C1-1 (3)) -- else the iterable's place
        _bind_target(walker, node.target, node.iter, env, iterated=True)
        _scan(walker, node.body, env, functions)
        _scan(walker, node.orelse, env, functions)
        return
    if isinstance(node, (ast.With, ast.AsyncWith)):
        # the as-target bound to the place the context expression holds
        for item in node.items:
            if item.optional_vars is not None:
                _bind_target(walker, item.optional_vars, item.context_expr, env)
            else:
                walker.eval(item.context_expr, env)
        _scan(walker, node.body, env, functions)
        return
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        if functions:
            for decorator in node.decorator_list:
                walker.eval(decorator, env)
            for default in node.args.defaults:
                walker.eval(default, env)
            for default in node.args.kw_defaults:
                if default is not None:
                    walker.eval(default, env)
            # a scope of declarations of its own: the nested env carries no
            # enclosing declared set, so each scope's Global branch makes
            # its own (C1-2)
            function_env = {k: v for k, v in env.items() if k is not _GLOBALS}
            _scan(walker, node.body, function_env, functions)
        return
    if isinstance(node, ast.ClassDef):
        for decorator in node.decorator_list:
            walker.eval(decorator, env)
        for base in node.bases:
            walker.eval(base, env)
        # a scope of declarations of its own, as a def's (C1-2)
        class_env = {k: v for k, v in env.items() if k is not _GLOBALS}
        _scan(walker, node.body, class_env, functions)
        return
    if isinstance(node, ast.Import):
        # a module alias: import a.b.c as H -- H.NAME an imported place; a
        # bare import a.b.c -- a.b.c.NAME an imported place (ORCH-317 (15))
        if walker.path is not None and walker.root is not None:
            for alias in node.names:
                if alias.asname:
                    ns = _module_ns(alias.name, walker.path, walker.root)
                    if ns is not None:
                        env[alias.asname] = ns
                else:
                    parts = alias.name.split(".")
                    leaf = _module_ns(alias.name, walker.path, walker.root)
                    if leaf is not None:
                        for part in reversed(parts[1:]):
                            leaf = _ModuleNS({part: leaf})
                        top = env.get(parts[0])
                        if isinstance(top, _ModuleNS):
                            # a second bare import under the same top package
                            # widens the one tree of names, not a rebinding of
                            # it (C1-1 (7))
                            env[parts[0]] = _merged_ns(top, leaf)
                        else:
                            env[parts[0]] = leaf
        return
    if isinstance(node, ast.ImportFrom):
        walker.import_names(node, env)
        return
    # every other statement: reach every expression it holds, and every
    # nested block's statements -- a test, an iterator, a with item, an
    # assert, an expression statement, orelse, handlers, finalbody
    for _field, value in ast.iter_fields(node):
        _descent(walker, value, env, functions)


def _descent(walker: _Place, value, env: dict, functions: bool) -> None:
    """Expressions are evaluated, statement lists walked, and any other AST
    object (a handler, a with item, a case of a match) descended by field."""
    if value is None:
        return
    if isinstance(value, ast.stmt):
        _statement(walker, value, env, functions)
        return
    if isinstance(value, ast.expr):
        walker.eval(value, env)
        return
    if isinstance(value, ast.AST):
        for _field, item in ast.iter_fields(value):
            _descent(walker, item, env, functions)
        return
    if isinstance(value, list):
        for item in value:
            _descent(walker, item, env, functions)


def collect_offences(path: Path, root: Path = ROOT) -> list[tuple[str, int]]:
    """The offences of one module, each a rule and the line that breaks it.
    The root is the tree's root, or a case tree's root for the walk's own
    cases. Two passes, as Python's scopes are read (ORCH-317 (9) to (12)):
    the module's names bound over the whole body first -- a ``global`` name
    a function binds gathered with them, before any body is judged
    (C1-1 (4)) -- then the whole body judged, every function and class body
    with the module's final environment plus its own bindings."""
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    file_b = len(path.relative_to(root).parts)
    walker = _Place(file_b, path, root)
    module_env: dict = {}
    module_env[_MODULE] = module_env
    _scan(walker, tree.body, module_env, functions=False)
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            _first_pass_globals(walker, node.body, module_env, set())
    _scan(walker, tree.body, module_env, functions=True)
    return sorted(set(walker.offences))


def _walked_modules():
    """Every module the walk judges: every ``*.py`` under ``tests/`` but the
    helper itself and the files that carry the staging-only mark."""
    for path in sorted((ROOT / "tests").rglob("*.py")):
        if path.relative_to(ROOT).as_posix() == "tests/tree.py":
            continue
        head = path.read_text(encoding="utf-8").splitlines()[:15]
        if any(MARK in line for line in head):
            continue
        yield path


_WALKED: dict = {}


def walked() -> dict:
    """The offences per module, walked once a session."""
    if not _WALKED:
        for path in _walked_modules():
            found = collect_offences(path)
            if found:
                _WALKED[path.relative_to(ROOT).as_posix()] = found
    return _WALKED


#: The header every case-(35) probe stands under: ``NEXT`` holds the tree's
#: root, one climb above it reads as ``above-root``.
CASE_HEADER = ("from pathlib import Path\n"
               "import os\n"
               "NEXT = Path(__file__).resolve().parents[2]\n")

#: The class of co-final-product-24-C1-1: every branch of the lambda scope
#: the walk reads. Each body stands under :data:`CASE_HEADER` and is
#: paired with the answer the walk owes; a break of any branch flips its
#: probe, and each branch of the code has its row in
#: ``staging_paths_breaks.json``.
C1_PROBES = [
    # the walrus in a lambda default: judged in the scope the lambda stands
    # in, a `global Y` there the walrus's, so the reader below is flagged
    ("def test_r():\n    return Y.parent\ndef outer():\n    global Y\n"
     "    (lambda p=(Y := NEXT): p)\n", [("above-root", 5)]),
    # a parameter carries the place its default holds
    ("f = lambda NEXT=NEXT: NEXT.parent\n", [("above-root", 4)]),
    # the lambda's own bag: the walrus of its body binds in the lambda,
    # inside a comprehension's too, so the reader reads nothing
    ("L = [(lambda: (Y := NEXT)) for _ in (1,)]\n"
     "def test_r():\n    return Y.parent\n", []),
    # a parameter without a default binds None: the module's NEXT is not read
    ("f = lambda NEXT: NEXT.parent\n", []),
    ("f = lambda NEXT, /: NEXT.parent\n", []),
    ("f = lambda *, NEXT: NEXT.parent\n", []),
    # a default is judged in the environment: its own climb is this line's
    ("f = lambda p=NEXT.parent: p\n", [("above-root", 4)]),
    ("f = lambda *, p=NEXT.parent: p\n", [("above-root", 4)]),
    # the vararg and kwarg are bound, so the body reads them, not the module
    ("f = lambda *NEXT: NEXT.parent\n", []),
    ("f = lambda **NEXT: NEXT.parent\n", []),
    # a class body is spared as a def's is: the walrus of K binds in K
    ("def test_r():\n    return Y.parent\ndef outer():\n    global Y\n"
     "    class K:\n        (Y := NEXT)\n", []),
]

#: The walrus inputs of case (35) the differential judges, each the body
#: under :data:`CASE_HEADER` and the line its reader stands on: the walk
#: must flag the reader exactly when Python's :mod:`symtable` binds ``Y`` at
#: module scope (co-final-product-24-C1-1). The comprehension-carried walrus
#: of case (35) is not among them: symtable keeps its binding in the
#: comprehension's own table, so no table has it assigned, and the case is
#: held by the probe lists of the case itself and their break rows.
C1_SYMTABLE_PROBES = [
    # the nested def
    ("def test_r():\n    return Y.parent\ndef outer():\n    global Y\n"
     "    def g():\n        (Y := NEXT)\n", 5),
    # the undeclared walrus
    ("def test_r():\n    return Y.parent\ndef outer():\n"
     "    (Y := NEXT)\n", 5),
    # the loop body under a global
    ("def test_r():\n    return Y.parent\ndef outer():\n    global Y\n"
     "    for _ in (1,):\n        x = (Y := NEXT)\n", 5),
    # the lambda body under a global
    ("def test_r():\n    return Y.parent\ndef outer():\n    global Y\n"
     "    (lambda: (Y := NEXT))\n", 5),
    # the same, the def above its reader
    ("def outer():\n    global Y\n    (lambda: (Y := NEXT))\n"
     "def test_r():\n    return Y.parent\n", 8),
    # the module-level lambda
    ("f = lambda: (Y := NEXT)\n"
     "def test_r():\n    return Y.parent\n", 6),
    # the lambda default under a global
    ("def test_r():\n    return Y.parent\ndef outer():\n    global Y\n"
     "    (lambda p=(Y := NEXT): p)\n", 5),
    # the lambda inside a comprehension
    ("L = [(lambda: (Y := NEXT)) for _ in (1,)]\n"
     "def test_r():\n    return Y.parent\n", 6),
    # the nested class
    ("def test_r():\n    return Y.parent\ndef outer():\n    global Y\n"
     "    class K:\n        (Y := NEXT)\n", 5),
    # the module-level walrus
    ("(Y := NEXT)\n"
     "def test_r():\n    return Y.parent\n", 6),
]


def _escapes_to_module(source: str, name: str) -> bool:
    """Whether Python binds ``name`` at module scope by ``source``'s own
    symbol table: the name ``is_assigned()`` in some table, and that table
    is the module's or the name ``is_declared_global()`` there
    (co-final-product-24-C1-1)."""
    table = symtable.symtable(source, "<case>", "exec")

    def escapes(current) -> bool:
        for symbol in current.get_symbols():
            if symbol.get_name() == name and symbol.is_assigned():
                if (current.get_type() == "module"
                        or symbol.is_declared_global()):
                    return True
        return any(escapes(child) for child in current.get_children())

    return escapes(table)


# --------------------------------------------------------------------- tests


def test_every_found_file_is_level_or_owed():
    """Every file the walk finds is a row of ``OWED``: the message names the
    file, the line and the rule."""
    strangers = {
        path: found for path, found in walked().items() if path not in OWED
    }
    assert not strangers, [
        (path, f"line {line}: {rule}", "not level and held by nobody: owed by " + OWED.get(path, "nobody"))
        for path, found in sorted(strangers.items())
        for rule, line in found
    ]


def test_owed_rows_are_found_and_live():
    """Every row of ``OWED`` is still found by the walk and names a file
    that exists: the row fails the day its holder brings the file level,
    and is then taken out."""
    for path, holder in sorted(OWED.items()):
        assert (ROOT / path).is_file(), (path, holder, "no such file")
        assert path in walked(), (
            path, holder, "the file is level: take its row of OWED out")


def test_tree_path_strips_the_staging_part():
    """The resolver gives the tree's own entry, the staging part of the row
    taken off, the root's other rows resolved by the design's first home."""
    assert tree_path("next/plugins/vsdd-factory") == ROOT / "plugins" / "vsdd-factory"
    assert tree_path("next/tests/tree.py") == ROOT / "tests" / "tree.py"
    try:
        tree_path("tests/unit/test_x.py")
    except AssertionError as refused:
        assert "does not resolve" in str(refused)
    else:
        raise AssertionError("a row of no known kind is refused")


# The walk's own cases: small sources, written into the temp folder, one
# offence each -- and the not-findings passed.


CASE_CLIMB = """\
from pathlib import Path
REPO = Path(__file__).resolve().parents[3]
"""

CASE_NEXT_JOIN = """\
from pathlib import Path
NEXT = Path(__file__).resolve().parents[2]
OUT = NEXT / "next" / "plugins"
"""

CASE_IMPORTED = {
    "tests/unit/test_helper_case.py": """\
from pathlib import Path
HERE = Path(__file__).resolve().parent
""",
    "tests/unit/test_importer_case.py": """\
from tests.unit.test_helper_case import HERE
REPO = HERE.parents[2]
""",
}


def _case_root(tmp_path: Path) -> Path:
    """A small staged tree of the case's own: the walker's judgement is
    relative to a root, as the walk's is."""
    root = tmp_path / "case-root"
    (root / "tests" / "unit").mkdir(parents=True)
    return root


def test_the_walks_own_cases(tmp_path: Path):
    """Each offence is found, each not-finding passed, and a binding inside
    a function is found -- by the same engine the walk of the tree runs."""
    root = _case_root(tmp_path)

    (root / "tests" / "unit" / "test_climb.py").write_text(CASE_CLIMB, encoding="utf-8")
    (root / "tests" / "unit" / "test_next_join.py").write_text(CASE_NEXT_JOIN, encoding="utf-8")
    for name, text in CASE_IMPORTED.items():
        (root / name).write_text(text, encoding="utf-8")

    climb = collect_offences(root / "tests" / "unit" / "test_climb.py", root)
    assert ("above-root", 2) in climb, climb
    join = collect_offences(root / "tests" / "unit" / "test_next_join.py", root)
    assert ("next-join", 3) in join, join
    imported = collect_offences(root / "tests" / "unit" / "test_importer_case.py", root)
    assert ("imported-place", 2) in imported, imported

    # the not-findings: a temp folder, a message, data, a correct root
    (root / "tests" / "unit" / "test_clean.py").write_text(
        "from pathlib import Path\n"
        "ROOT_OK = Path(__file__).resolve().parents[2]\n"
        'DOC = "join next/ with parents[4] and NEXT.parent"\n'
        'PAYLOAD = {"command": "cat next/x", "where": "parents[4]"}\n'
        "def test_case(tmp_path):\n"
        '    out = tmp_path / "next"\n'
        "    return out\n",
        encoding="utf-8",
    )
    assert collect_offences(root / "tests" / "unit" / "test_clean.py", root) == []

    # a binding inside a function is found
    (root / "tests" / "unit" / "test_inner.py").write_text(
        "from pathlib import Path\n"
        "def test_case():\n"
        "    here = Path(__file__).resolve()\n"
        "    root = here.parents[3]\n"
        "    return root\n",
        encoding="utf-8",
    )
    inner = collect_offences(root / "tests" / "unit" / "test_inner.py", root)
    assert ("above-root", 4) in inner, inner


def test_the_walk_finds_the_other_spellings(tmp_path: Path):
    """ORCH-317, the spellings the first pass let slip: an ``os.path``
    chain, ``os.path.join``, ``pathlib.Path``, a call's keyword, an
    ``assert``, the test of an ``if``, a ``for`` iterator, a ``with`` item,
    a module-level expression statement, an ``else`` branch, a module
    reached as a name, and a ``from M import N`` inside a function -- each
    found, at its line, by the same engine."""
    root = _case_root(tmp_path)
    helper = (
        "from pathlib import Path\n"
        "NEXT = Path(__file__).resolve().parents[2]\n"
        "HERE = Path(__file__).resolve().parent\n")
    (root / "tests" / "unit" / "test_attr_helper.py").write_text(helper, encoding="utf-8")

    # (1) os.path.dirname chains, and Path(os.path.abspath(__file__))
    (root / "tests" / "unit" / "test_ospath.py").write_text(
        "import os\n"
        "from pathlib import Path\n"
        "HERE = os.path.dirname(os.path.abspath(__file__))\n"
        "TOP = os.path.dirname(HERE)\n"
        "STEM = os.path.dirname(TOP)\n"
        "ABOVE = os.path.dirname(STEM)\n"
        "ALSO = Path(os.path.abspath(__file__)).parents[3]\n",
        encoding="utf-8",
    )
    ospath = collect_offences(root / "tests" / "unit" / "test_ospath.py", root)
    assert ("above-root", 6) in ospath, ospath
    assert ("above-root", 7) in ospath, ospath

    # (2) os.path.join with a part named next
    (root / "tests" / "unit" / "test_osjoin.py").write_text(
        "import os\n"
        "from pathlib import Path\n"
        "NEXT = Path(__file__).resolve().parents[2]\n"
        "OUT = os.path.join(NEXT, 'next', 'plugins')\n",
        encoding="utf-8",
    )
    osjoin = collect_offences(root / "tests" / "unit" / "test_osjoin.py", root)
    assert ("next-join", 4) in osjoin, osjoin

    # (3) pathlib.Path
    (root / "tests" / "unit" / "test_plib.py").write_text(
        "import pathlib\n"
        "REPO = pathlib.Path(__file__).resolve().parents[3]\n",
        encoding="utf-8",
    )
    plib = collect_offences(root / "tests" / "unit" / "test_plib.py", root)
    assert ("above-root", 2) in plib, plib

    # (4) a keyword argument of a call
    (root / "tests" / "unit" / "test_kwarg.py").write_text(
        "import subprocess\n"
        "from pathlib import Path\n"
        "ROOT = Path(__file__).resolve().parents[2]\n"
        "def test_case():\n"
        "    subprocess.run(['git', 'status'], cwd=ROOT.parent / 'next')\n",
        encoding="utf-8",
    )
    kwarg = collect_offences(root / "tests" / "unit" / "test_kwarg.py", root)
    assert ("next-join", 5) in kwarg, kwarg
    assert ("above-root", 5) in kwarg, kwarg

    # (5) an assert statement
    (root / "tests" / "unit" / "test_assert.py").write_text(
        "from pathlib import Path\n"
        "NEXT = Path(__file__).resolve().parents[2]\n"
        "def test_case(entry):\n"
        "    assert (NEXT.parent / entry['file']).is_file()\n",
        encoding="utf-8",
    )
    assertcase = collect_offences(root / "tests" / "unit" / "test_assert.py", root)
    assert ("above-root", 4) in assertcase, assertcase

    # (6) if and while tests, a for iterator, a with item
    (root / "tests" / "unit" / "test_blocks.py").write_text(
        "from pathlib import Path\n"
        "NEXT = Path(__file__).resolve().parents[2]\n"
        "def test_case():\n"
        "    if (NEXT.parent / 'a').exists():\n"
        "        pass\n"
        "    for p in (NEXT.parent / 'b').iterdir():\n"
        "        pass\n"
        "    while (NEXT.parent / 'c').exists():\n"
        "        break\n"
        "    with open(NEXT.parent / 'd') as fh:\n"
        "        pass\n",
        encoding="utf-8",
    )
    blocks = collect_offences(root / "tests" / "unit" / "test_blocks.py", root)
    for line in (4, 6, 8, 10):
        assert ("above-root", line) in blocks, (line, blocks)

    # (7) a module-level expression statement, and an else branch
    (root / "tests" / "unit" / "test_modexpr.py").write_text(
        "import sys\n"
        "from pathlib import Path\n"
        "if True:\n"
        "    OK = Path(__file__).resolve().parents[2]\n"
        "else:\n"
        "    REPO = Path(__file__).resolve().parents[3]\n"
        "sys.path.insert(0, str(Path(__file__).resolve().parents[3]))\n",
        encoding="utf-8",
    )
    modexpr = collect_offences(root / "tests" / "unit" / "test_modexpr.py", root)
    assert ("above-root", 6) in modexpr, modexpr
    assert ("above-root", 7) in modexpr, modexpr

    # (8) a module reached as a name, and a from-import inside a function
    (root / "tests" / "unit" / "test_alias.py").write_text(
        "import tests.unit.test_attr_helper as H\n"
        "from tests.unit import test_attr_helper as HH\n"
        "def test_case():\n"
        "    one = H.NEXT.parent\n"
        "    two = HH.NEXT.parent\n"
        "    from tests.unit.test_attr_helper import HERE\n"
        "    three = HERE.parents[3]\n"
        "    return one, two, three\n",
        encoding="utf-8",
    )
    alias = collect_offences(root / "tests" / "unit" / "test_alias.py", root)
    assert ("imported-place", 4) in alias, alias
    assert ("imported-place", 5) in alias, alias
    assert ("imported-place", 7) in alias, alias

    # (9) a function that reads a module-level place bound later in the
    # module: the module's names are bound before any body is judged
    (root / "tests" / "unit" / "test_late_module_binding.py").write_text(
        "from pathlib import Path\n"
        "def early():\n"
        "    return NEXT.parent / 'a'\n"
        "NEXT = Path(__file__).resolve().parents[2]\n",
        encoding="utf-8",
    )
    late = collect_offences(root / "tests" / "unit" / "test_late_module_binding.py", root)
    assert ("above-root", 3) in late, late

    # (10) a for target, a with-as target and a comprehension target
    (root / "tests" / "unit" / "test_target_bindings.py").write_text(
        "from pathlib import Path\n"
        "NEXT = Path(__file__).resolve().parents[2]\n"
        "for _base in (NEXT,):\n"
        "    _ABOVE = _base.parent\n"
        "with NEXT as entered:\n"
        "    _ALSO = entered.parent\n"
        "PAIR = [_one.parent for _one in (NEXT,)]\n",
        encoding="utf-8",
    )
    targets = collect_offences(root / "tests" / "unit" / "test_target_bindings.py", root)
    assert ("above-root", 4) in targets, targets
    assert ("above-root", 6) in targets, targets
    assert ("above-root", 7) in targets, targets

    # (11) a name a global declaration routes to the module's scope
    (root / "tests" / "unit" / "test_global_bound.py").write_text(
        "from pathlib import Path\n"
        "def setup_module():\n"
        "    global TOPMOST\n"
        "    TOPMOST = Path(__file__).resolve().parents[3]\n"
        "def test_later():\n"
        "    return TOPMOST.parent\n",
        encoding="utf-8",
    )
    globalled = collect_offences(root / "tests" / "unit" / "test_global_bound.py", root)
    assert ("above-root", 6) in globalled, globalled

    # (12) a tuple target against a tuple value, element by element
    (root / "tests" / "unit" / "test_tuple_targets.py").write_text(
        "from pathlib import Path\n"
        "FIRST, SECOND = Path(__file__).resolve().parents[2], 1\n"
        "def test_later():\n"
        "    return FIRST.parent\n",
        encoding="utf-8",
    )
    tuples = collect_offences(root / "tests" / "unit" / "test_tuple_targets.py", root)
    assert ("above-root", 4) in tuples, tuples

    # (13) .. and os.pardir are climbs, in / and in os.path.join alike
    (root / "tests" / "unit" / "test_dotdot_climbs.py").write_text(
        "import os\n"
        "from pathlib import Path\n"
        "DOTS = Path(__file__).resolve().parent / '..' / '..' / '..' / '..'\n"
        "JOINED = os.path.join(os.path.dirname(__file__), '..', '..', '..')\n"
        "PARDIR = os.path.join(os.path.dirname(__file__), os.pardir,\n"
        "                      os.pardir, os.pardir)\n",
        encoding="utf-8",
    )
    climbs = collect_offences(root / "tests" / "unit" / "test_dotdot_climbs.py", root)
    assert ("above-root", 3) in climbs, climbs
    assert ("above-root", 4) in climbs, climbs
    assert ("above-root", 5) in climbs, climbs

    # (14) PurePosixPath acts as Path
    (root / "tests" / "unit" / "test_pureposix.py").write_text(
        "from pathlib import PurePosixPath\n"
        "TOP = PurePosixPath(__file__).parents[3]\n",
        encoding="utf-8",
    )
    pure = collect_offences(root / "tests" / "unit" / "test_pureposix.py", root)
    assert ("above-root", 2) in pure, pure

    # (15) a bare import a.b.c -- a.b.c.NAME an imported place
    (root / "tests" / "unit" / "test_bare_import.py").write_text(
        "import tests.unit.test_attr_helper\n"
        "DELAYED = tests.unit.test_attr_helper.NEXT.parent\n",
        encoding="utf-8",
    )
    bare = collect_offences(root / "tests" / "unit" / "test_bare_import.py", root)
    assert ("imported-place", 2) in bare, bare

    # (16) a for target over a literal of several places, and a
    # comprehension target: the lowest place among the elements is read
    # (C1-1 (1), (2))
    (root / "tests" / "unit" / "test_multi_literal.py").write_text(
        "from pathlib import Path\n"
        "NEXT = Path(__file__).resolve().parents[2]\n"
        "for _b in (NEXT, NEXT):\n"
        "    _A = _b.parent\n"
        "X = [b.parent for b in (NEXT, NEXT)]\n",
        encoding="utf-8",
    )
    multi = collect_offences(root / "tests" / "unit" / "test_multi_literal.py", root)
    assert ("above-root", 4) in multi, multi
    assert ("above-root", 5) in multi, multi

    # (17) a tuple target over a literal of tuples, position by position
    # (C1-1 (3))
    (root / "tests" / "unit" / "test_tuple_of_tuples.py").write_text(
        "from pathlib import Path\n"
        "NEXT = Path(__file__).resolve().parents[2]\n"
        "for _b, _n in ((NEXT, 1),):\n"
        "    _A = _b.parent\n",
        encoding="utf-8",
    )
    tupled = collect_offences(root / "tests" / "unit" / "test_tuple_of_tuples.py", root)
    assert ("above-root", 4) in tupled, tupled

    # (18) a global a function binds, its def standing below the reader:
    # the first pass gathers the binding before any body is judged
    # (C1-1 (4))
    (root / "tests" / "unit" / "test_global_below.py").write_text(
        "from pathlib import Path\n"
        "def test_later():\n"
        "    return TOPMOST.parent\n"
        "def setup_module():\n"
        "    global TOPMOST\n"
        "    TOPMOST = Path(__file__).resolve().parents[2]\n",
        encoding="utf-8",
    )
    below = collect_offences(root / "tests" / "unit" / "test_global_below.py", root)
    assert ("above-root", 3) in below, below

    # (19) a constant part of several '..' segments, one climb each, in /
    # and in os.path.join alike (C1-1 (5))
    (root / "tests" / "unit" / "test_slash_parts.py").write_text(
        "import os\n"
        "from pathlib import Path\n"
        "JOINED = os.path.join(os.path.dirname(__file__), '../../..')\n"
        "SLASHED = Path(__file__).resolve().parent / '../../..'\n",
        encoding="utf-8",
    )
    slashed = collect_offences(root / "tests" / "unit" / "test_slash_parts.py", root)
    assert ("above-root", 3) in slashed, slashed
    assert ("above-root", 4) in slashed, slashed

    # (20) pardir imported bare from os, read as the climb it spells
    # (C1-1 (6))
    (root / "tests" / "unit" / "test_bare_pardir.py").write_text(
        "import os\n"
        "from os import pardir\n"
        "from pathlib import Path\n"
        "P = os.path.join(os.path.dirname(__file__), pardir, pardir, pardir)\n",
        encoding="utf-8",
    )
    par = collect_offences(root / "tests" / "unit" / "test_bare_pardir.py", root)
    assert ("above-root", 4) in par, par

    # (21) two bare imports under one top package: one tree of names, both
    # branches readable (C1-1 (7))
    (root / "tests" / "lint").mkdir()
    (root / "tests" / "lint" / "other.py").write_text("X = 1\n", encoding="utf-8")
    (root / "tests" / "unit" / "test_two_bare_imports.py").write_text(
        "import tests.unit.test_attr_helper\n"
        "import tests.lint.other\n"
        "GONE = tests.unit.test_attr_helper.NEXT.parent\n",
        encoding="utf-8",
    )
    twobare = collect_offences(root / "tests" / "unit" / "test_two_bare_imports.py", root)
    assert ("imported-place", 3) in twobare, twobare

    # (22) a tuple target over a literal of several tuples, position by
    # position across the elements (C1-1 (3)): each input asserted at its line
    (root / "tests" / "unit" / "test_many_tuples.py").write_text(
        "from pathlib import Path\n"
        "NEXT = Path(__file__).resolve().parents[2]\n"
        "for _b, _n in ((NEXT, 1), (NEXT, 2), (NEXT, 3)):\n"
        "    _A = _b.parent\n",
        encoding="utf-8",
    )
    many = collect_offences(root / "tests" / "unit" / "test_many_tuples.py", root)
    assert ("above-root", 4) in many, many
    (root / "tests" / "unit" / "test_many_tuples_second.py").write_text(
        "from pathlib import Path\n"
        "NEXT = Path(__file__).resolve().parents[2]\n"
        "for _n, _b in ((1, NEXT), (2, NEXT), (3, NEXT)):\n"
        "    _A = _b.parent\n",
        encoding="utf-8",
    )
    second = collect_offences(root / "tests" / "unit" / "test_many_tuples_second.py", root)
    assert ("above-root", 4) in second, second
    (root / "tests" / "unit" / "test_many_tuples_comp.py").write_text(
        "from pathlib import Path\n"
        "NEXT = Path(__file__).resolve().parents[2]\n"
        "X = [b.parent for b, n in [(NEXT, 1), (NEXT, 2), (NEXT, 3)]]\n",
        encoding="utf-8",
    )
    comprehension = collect_offences(
        root / "tests" / "unit" / "test_many_tuples_comp.py", root)
    assert ("above-root", 3) in comprehension, comprehension

    # (23) an assigned literal of places binds the whole value, not its
    # lowest element: the literal rules are an iteration target's (C2-2 (1)),
    # so a later subscript is no climb read through a bound place
    (root / "tests" / "unit" / "test_assigned_literal.py").write_text(
        "from pathlib import Path\n"
        "NEXT = Path(__file__).resolve().parents[2]\n"
        "DIRS = [NEXT, NEXT / 'plugins']\n"
        "FIRST = DIRS[0] / 'tools'\n"
        "PAIR = (NEXT, 1)\n"
        "TOP = PAIR[0]\n"
        "ONE = (NEXT,)\n",
        encoding="utf-8",
    )
    assigned = collect_offences(root / "tests" / "unit" / "test_assigned_literal.py", root)
    assert assigned == [], assigned

    # (24) the first pass reads a nested def or class as a scope of its own:
    # a `global` the innermost declares is not the enclosing def's (C2-2 (2))
    (root / "tests" / "unit" / "test_nested_scope.py").write_text(
        "from pathlib import Path\n"
        "def test_r():\n"
        "    return X.parent\n"
        "def outer():\n"
        "    def inner():\n"
        "        global X\n"
        "        X = 1\n"
        "    X = Path(__file__).resolve().parents[2]\n",
        encoding="utf-8",
    )
    nested = collect_offences(root / "tests" / "unit" / "test_nested_scope.py", root)
    assert nested == [], nested

    # (25) a second bare import under one top package unions the branches by
    # recursion: the first import's leaf stays readable (C2-2 (3) (a))
    (root / "tests" / "unit" / "other2.py").write_text("Y = 1\n", encoding="utf-8")
    (root / "tests" / "unit" / "test_merged_recursion.py").write_text(
        "import tests.unit.test_attr_helper\n"
        "import tests.unit.other2\n"
        "X = tests.unit.test_attr_helper.NEXT.parent\n",
        encoding="utf-8",
    )
    merged = collect_offences(root / "tests" / "unit" / "test_merged_recursion.py", root)
    assert ("imported-place", 3) in merged, merged

    # (26) the first pass binds an annotated assignment's `global` name too,
    # the declaring def standing below its reader (C2-2 (3) (b))
    (root / "tests" / "unit" / "test_global_annassign.py").write_text(
        "from pathlib import Path\n"
        "def test_r():\n"
        "    return T.parent\n"
        "def setup_module():\n"
        "    global T\n"
        "    T: Path = Path(__file__).resolve().parents[2]\n",
        encoding="utf-8",
    )
    annassign = collect_offences(root / "tests" / "unit" / "test_global_annassign.py", root)
    assert ("above-root", 3) in annassign, annassign

    # (27) the first pass unpacks a `global` tuple target element by
    # element (C2-2 (3) (c))
    (root / "tests" / "unit" / "test_global_tuple.py").write_text(
        "from pathlib import Path\n"
        "def test_r():\n"
        "    return A.parent\n"
        "def setup_module():\n"
        "    global A, B\n"
        "    A, B = Path(__file__).resolve().parents[2], 1\n",
        encoding="utf-8",
    )
    globaltuple = collect_offences(root / "tests" / "unit" / "test_global_tuple.py", root)
    assert ("above-root", 3) in globaltuple, globaltuple

    # (28) a constant part's dot segments are no steps: '././../../..' climbs
    # three times, and no more (C2-2 (3) (d))
    (root / "tests" / "unit" / "test_dot_segments.py").write_text(
        "from pathlib import Path\n"
        "GONE = Path(__file__).resolve().parent / '././../../..'\n",
        encoding="utf-8",
    )
    dotted = collect_offences(root / "tests" / "unit" / "test_dot_segments.py", root)
    assert ("above-root", 2) in dotted, dotted

    # (29) an assigned literal of one element binds the whole literal: the
    # one-element rule is an iteration target's (C2-2 (1)), a subscript of
    # an assigned literal is no climb read through a bound place, and an
    # assignment unpacks the outer literal of its value and no more
    (root / "tests" / "unit" / "test_assigned_one_element.py").write_text(
        "from pathlib import Path\n"
        "NEXT = Path(__file__).resolve().parents[2]\n"
        "ONE = (NEXT,)\n"
        "TOP = ONE[0] / 'x'\n"
        "T: tuple = (NEXT, 1)\n"
        "TOP2 = T[0]\n"
        "(a,) = ((NEXT,),)\n"
        "B = a[0]\n",
        encoding="utf-8",
    )
    assigned_one = collect_offences(
        root / "tests" / "unit" / "test_assigned_one_element.py", root)
    assert assigned_one == [], assigned_one

    # (30) the position-wise branch binds only what it can: a nested tuple
    # target takes its column, a starred, attributed or subscripted
    # position binds nothing, and no position dies (C1-1)
    (root / "tests" / "unit" / "test_position_kinds.py").write_text(
        "from pathlib import Path\n"
        "NEXT = Path(__file__).resolve().parents[2]\n"
        "for name, (old, new) in (('a', (1, 2)), ('b', (3, 4))):\n"
        "    pass\n"
        "for a, *b in ((1, 2), (3, 4)):\n"
        "    pass\n"
        "for self.a, b in ((1, 2), (3, 4)):\n"
        "    pass\n"
        "for D['k'], v in ((1, 2), (3, 4)):\n"
        "    pass\n",
        encoding="utf-8",
    )
    positions = collect_offences(
        root / "tests" / "unit" / "test_position_kinds.py", root)
    assert positions == [], positions

    # ... and the column is bound: a place among the elements at one
    # position bites at the body line (C1-1)
    (root / "tests" / "unit" / "test_position_column.py").write_text(
        "from pathlib import Path\n"
        "NEXT = Path(__file__).resolve().parents[2]\n"
        "for name, (base, n) in (('a', (NEXT, 1)), ('b', (NEXT, 2))):\n"
        "    _A = base.parent\n",
        encoding="utf-8",
    )
    column = collect_offences(
        root / "tests" / "unit" / "test_position_column.py", root)
    assert ("above-root", 4) in column, column

    # (31) the second pass reads a nested def or class as a scope of its
    # own too: the nested env carries no enclosing declared set, so a
    # `global` the innermost declares is not the enclosing def's (C1-2)
    (root / "tests" / "unit" / "test_nested_scope_second.py").write_text(
        "from pathlib import Path\n"
        "def outer():\n"
        "    global Y\n"
        "    def inner():\n"
        "        global X\n"
        "        X = 1\n"
        "    X = Path(__file__).resolve().parents[2]\n"
        "def test_r():\n"
        "    return X.parent\n",
        encoding="utf-8",
    )
    nested_second = collect_offences(
        root / "tests" / "unit" / "test_nested_scope_second.py", root)
    assert nested_second == [], nested_second

    # ... and the enclosing def's globals are not the nested def's (C1-2)
    (root / "tests" / "unit" / "test_nested_scope_encloses.py").write_text(
        "from pathlib import Path\n"
        "def outer():\n"
        "    global X\n"
        "    X = 1\n"
        "    def inner():\n"
        "        X = Path(__file__).resolve().parents[2]\n"
        "        return X\n"
        "def test_r():\n"
        "    return X.parent\n",
        encoding="utf-8",
    )
    nested_encl = collect_offences(
        root / "tests" / "unit" / "test_nested_scope_encloses.py", root)
    assert nested_encl == [], nested_encl

    # (32) a target that binds nothing still has its value judged where it
    # stands: a Starred position of a position-wise target, an Attribute, a
    # Subscript, a with-as and a for target of those kinds, an assignment
    # and an iteration to them, each climb found at its line (r3-C2-1)
    header = ("from pathlib import Path\n"
              "import os\n"
              "NEXT = Path(__file__).resolve().parents[2]\n")
    probes = [
        ("for a, *b in ((1, NEXT.parent), (3, 4)):\n    pass\n", 4),
        ("class C:\n    def m(self):\n"
         "        for self.a, b in ((NEXT.parent, 1), (NEXT, 2)):\n"
         "            pass\n", 6),
        ("D = {}\nfor D['k'], v in ((NEXT.parent, 1), (3, 4)):\n    pass\n", 5),
        ("class C:\n    pass\nC.x = NEXT.parent\n", 6),
        ("D = {}\nD['k'] = NEXT.parent\n", 5),
        ("os.environ['ROOT'] = str(NEXT.parent)\n", 4),
        ("class C:\n    def setup_method(self):\n"
         "        self.root = Path(__file__).resolve().parents[3]\n", 6),
        ("class C:\n    def m(self):\n"
         "        with open(NEXT.parent / 'x') as self.f:\n"
         "            pass\n", 6),
        ("class C:\n    def m(self):\n"
         "        for self.x in (NEXT.parent,):\n"
         "            pass\n", 6),
    ]
    for number, (probe_body, line) in enumerate(probes, start=1):
        probe = root / "tests" / "unit" / f"test_bind_target_{number}.py"
        probe.write_text(header + probe_body, encoding="utf-8")
        found = collect_offences(probe, root)
        assert found == [("above-root", line)], (number, found)
    control = root / "tests" / "unit" / "test_bind_target_control.py"
    control.write_text(header + "os.environ['ROOT'] = str(NEXT)\n",
                       encoding="utf-8")
    assert collect_offences(control, root) == []

    # (33) the second pass hands a nested class no enclosing declared set,
    # as a nested def: a `global` the class declares is not the enclosing
    # def's, and the enclosing def's globals are not the class's (r3-C1-2)
    (root / "tests" / "unit" / "test_nested_class_second.py").write_text(
        "from pathlib import Path\n"
        "def outer():\n"
        "    global Y\n"
        "    class K:\n"
        "        global X\n"
        "        X = 1\n"
        "    X = Path(__file__).resolve().parents[2]\n"
        "def test_r():\n"
        "    return X.parent\n",
        encoding="utf-8",
    )
    nested_class = collect_offences(
        root / "tests" / "unit" / "test_nested_class_second.py", root)
    assert nested_class == [], nested_class

    # ... and the enclosing def's globals are not the nested class's
    # (r3-C1-2)
    (root / "tests" / "unit" / "test_nested_class_encloses.py").write_text(
        "from pathlib import Path\n"
        "def outer():\n"
        "    global X\n"
        "    X = 1\n"
        "    class K:\n"
        "        X = Path(__file__).resolve().parents[2]\n"
        "def test_r():\n"
        "    return X.parent\n",
        encoding="utf-8",
    )
    class_encl = collect_offences(
        root / "tests" / "unit" / "test_nested_class_encloses.py", root)
    assert class_encl == [], class_encl

    # (34) a comprehension's scope carries no enclosing declared set: its
    # target binds in its own scope, not into the module (r3-C1-2)
    (root / "tests" / "unit" / "test_comp_scope.py").write_text(
        "from pathlib import Path\n"
        "def outer():\n"
        "    global X\n"
        "    X = 1\n"
        "    return [X for X in (Path(__file__).resolve().parents[2],)]\n"
        "def test_r():\n"
        "    return X.parent\n",
        encoding="utf-8",
    )
    comp_scope = collect_offences(root / "tests" / "unit" / "test_comp_scope.py", root)
    assert comp_scope == [], comp_scope

    # (35) the expressions a target that binds nothing holds are judged
    # beside its value, in an assignment, a for, a with-as and an augmented
    # assignment, and a walrus binds through _bind_name: a `global`-declared
    # name it binds reaches the module, and inside a comprehension the scope
    # enclosing the comprehension -- each climb found at its line (ORCH-667)
    orch_header = ("from pathlib import Path\n"
                   "import os\n"
                   "NEXT = Path(__file__).resolve().parents[2]\n")
    orch667 = [
        ("D = {}\nD[NEXT.parent] = 1\n", 5),
        ("class C:\n    def __init__(self, p):\n        pass\n"
         "C(NEXT.parent).x = 1\n", 7),
        ("D = {}\nfor D[NEXT.parent] in (1,):\n    pass\n", 5),
        ("D = {}\nwith open(NEXT / 'x') as D[NEXT.parent]:\n    pass\n", 5),
        ("D = {}\nD[NEXT.parent] += 1\n", 5),
        ("def outer():\n    global Y\n"
         "    (Y := Path(__file__).resolve().parents[2])\n"
         "def test_r():\n    return Y.parent\n", 8),
        ("L = [(Y := p) for p in (NEXT,)]\n"
         "def test_r():\n    return Y.parent\n", 6),
        ("def test_r():\n    L = [(y := p) for p in (NEXT,)]\n"
         "    return y.parent\n", 6),
        # the second round of ORCH-667: a position of a tuple target that
        # binds nothing, a walrus carried out of a comprehension nested
        # inside another, a global-declared walrus gathered by the first
        # pass in a def standing below its reader
        ("D = {}\nfor a, D[NEXT.parent] in ((1, 2),):\n    pass\n", 5),
        ("D = {}\nL = [a for a, D[NEXT.parent] in ((1, 2),)]\n", 5),
        ("L = [[(Y := p) for p in (NEXT,)] for q in (1,)]\n"
         "def test_r():\n    return Y.parent\n", 6),
        ("def test_r():\n    return Y.parent\n"
         "def outer():\n    global Y\n"
         "    (Y := Path(__file__).resolve().parents[2])\n", 5),
    ]
    for orch_number, (orch_body, orch_line) in enumerate(orch667, start=1):
        orch_probe = root / "tests" / "unit" / f"test_orch667_{orch_number}.py"
        orch_probe.write_text(orch_header + orch_body, encoding="utf-8")
        orch_found = collect_offences(orch_probe, root)
        assert orch_found == [("above-root", orch_line)], (orch_number, orch_found)
    # the controls: the walk's own readings that stand beside them
    orch_delete = root / "tests" / "unit" / "test_orch667_delete.py"
    orch_delete.write_text(orch_header + "D = {}\ndel D[NEXT.parent]\n",
                           encoding="utf-8")
    assert collect_offences(orch_delete, root) == [("above-root", 5)]
    orch_walrus = root / "tests" / "unit" / "test_orch667_module_walrus.py"
    orch_walrus.write_text(
        orch_header + "(Y := Path(__file__).resolve().parents[2])\n"
        "def test_r():\n    return Y.parent\n", encoding="utf-8")
    assert collect_offences(orch_walrus, root) == [("above-root", 6)]

    # the second confirmer's probes (co-final-product-12-C2-1): each branch
    # of _walrus_globals stands for a case -- a nested def's walrus belongs
    # to the def, a walrus of a name the scope declares not global belongs
    # to its scope, a walrus inside a loop's body is reached through the
    # block's list -- and a lambda is a scope of its own, its walrus
    # binding in the lambda whichever side the def stands on, or at the
    # module
    c2_probes = [
        ("def test_r():\n    return Y.parent\ndef outer():\n    global Y\n"
         "    def g():\n"
         "        (Y := Path(__file__).resolve().parents[2])\n", []),
        ("def test_r():\n    return Y.parent\ndef outer():\n"
         "    (Y := Path(__file__).resolve().parents[2])\n", []),
        ("def test_r():\n    return Y.parent\ndef outer():\n    global Y\n"
         "    for _ in (1,):\n"
         "        x = (Y := Path(__file__).resolve().parents[2])\n",
         [("above-root", 5)]),
        ("def test_r():\n    return Y.parent\ndef outer():\n    global Y\n"
         "    (lambda: (Y := Path(__file__).resolve().parents[2]))\n", []),
        ("def outer():\n    global Y\n"
         "    (lambda: (Y := Path(__file__).resolve().parents[2]))\n"
         "def test_r():\n    return Y.parent\n", []),
        ("f = lambda: (Y := Path(__file__).resolve().parents[2])\n"
         "def test_r():\n    return Y.parent\n", []),
    ]
    for c2_number, (c2_body, c2_want) in enumerate(c2_probes, start=1):
        c2_probe = root / "tests" / "unit" / f"test_c2_1_{c2_number}.py"
        c2_probe.write_text(orch_header + c2_body, encoding="utf-8")
        c2_found = collect_offences(c2_probe, root)
        assert c2_found == c2_want, (c2_number, c2_found)

    # the class closer (co-final-product-24-C1-1): a lambda's defaults are
    # judged in the scope the lambda stands in, a parameter carries the
    # place its default holds (None without one), the vararg and kwarg are
    # bound, the walrus bag of the body is the lambda's own, and a class
    # body is spared as a def's is
    for c1_number, (c1_body, c1_want) in enumerate(C1_PROBES, start=1):
        c1_probe = root / "tests" / "unit" / f"test_c1_1_{c1_number}.py"
        c1_probe.write_text(CASE_HEADER + c1_body, encoding="utf-8")
        c1_found = collect_offences(c1_probe, root)
        assert c1_found == c1_want, (c1_number, c1_found)


def test_the_module_binding_of_case_35_matches_symtable(tmp_path: Path):
    """The change of approach that closes the class (co-final-product-24-C1-1):
    the standard library's :mod:`symtable` decides, for every walrus input of
    case (35), whether Python binds the read name at module scope -- the name
    ``is_assigned()`` in some table, and that table is the module's or the
    name ``is_declared_global()`` there -- and the walk flags the reader's
    line exactly when symtable says so."""
    root = _case_root(tmp_path)
    for number, (body, reader) in enumerate(C1_SYMTABLE_PROBES, start=1):
        probe = root / "tests" / "unit" / f"test_sym_{number}.py"
        source = CASE_HEADER + body
        probe.write_text(source, encoding="utf-8")
        found = collect_offences(probe, root)
        bound = _escapes_to_module(source, "Y")
        assert (found == [("above-root", reader)]) == bound, (number, found, bound)


def test_the_import_cases_cycle_and_relative(tmp_path: Path):
    """C2-1: two modules that import each other end their resolution without
    a RecursionError, and the third that climbs one's place is found; the
    relative forms ``from . import H as R`` and ``from .H import NAME`` are
    read, each climb found at its line."""
    root = _case_root(tmp_path)
    (root / "tests" / "unit" / "test_attr_helper.py").write_text(
        "from pathlib import Path\n"
        "NEXT = Path(__file__).resolve().parents[2]\n",
        encoding="utf-8",
    )
    (root / "tests" / "unit" / "test_cyc_a.py").write_text(
        "from pathlib import Path\n"
        "from tests.unit import test_cyc_b as B\n"
        "SPOT = Path(__file__).resolve().parents[3]\n",
        encoding="utf-8",
    )
    (root / "tests" / "unit" / "test_cyc_b.py").write_text(
        "from tests.unit import test_cyc_a as AM\n",
        encoding="utf-8",
    )
    (root / "tests" / "unit" / "test_cyc_c.py").write_text(
        "from tests.unit.test_cyc_a import SPOT\n"
        "HIGH = SPOT.parent\n",
        encoding="utf-8",
    )
    # the cycle ends: walking either importer answers, no error raised
    cycle_a = collect_offences(root / "tests" / "unit" / "test_cyc_a.py", root)
    assert ("above-root", 3) in cycle_a, cycle_a
    cyclic = collect_offences(root / "tests" / "unit" / "test_cyc_c.py", root)
    assert ("imported-place", 2) in cyclic, cyclic

    # the relative forms: the branch of an import whose module is None
    (root / "tests" / "unit" / "test_relative_reader.py").write_text(
        "from . import test_attr_helper as R\n"
        "ONE = R.NEXT.parent\n"
        "from .test_attr_helper import NEXT\n"
        "TWO = NEXT.parent\n",
        encoding="utf-8",
    )
    relative = collect_offences(root / "tests" / "unit" / "test_relative_reader.py", root)
    assert ("imported-place", 2) in relative, relative
    assert ("imported-place", 4) in relative, relative


# ------------------------------------------------- the table of the round


def _row_rel(row: str) -> str:
    """A row ``next/<rest>`` as a path from the tree's root."""
    return row[len("next/"):] if row.startswith("next/") else row


def _page_staging_only() -> set[str]:
    """The bullets of the deletions page's last section, as paths from the
    tree's root: the files that exist only while the tree is staged. Read
    here with a literal argument, because test_staging_only.py, which owns
    the page's list, is itself deleted at the promotion."""
    text = design_path("packaging/cutover-deletions.md").read_text(encoding="utf-8")
    bullets: list[str] = []
    on = False
    for line in text.splitlines():
        if "exist only while the tree is staged" in line:
            on = True
            continue
        if on and line.startswith("- `"):
            bullets.append(line[3:].split("`", 1)[0])
    return {tree_path(bullet).relative_to(ROOT).as_posix()
            for bullet in bullets if bullet.startswith("next/")}


def _row_holds(entry, staging_only: set[str], staged_now: bool) -> None:
    """One row's promises: the file exists -- or is missing only as one of
    the page's staging-only bullets, once promoted (C1-1) -- the old text
    stands in it exactly once, old and new differ, and every named test id
    names a test of its module."""
    target = tree_path(entry["file"])
    if not target.exists():
        missing_ok = not staged_now and _row_rel(entry["file"]) in staging_only
        assert missing_ok, (
            entry["id"], entry["file"], "missing and not one of the page's staging-only files")
        return
    text = target.read_text(encoding="utf-8")
    assert entry["old"] != entry["new"], entry["id"]
    assert text.count(entry["old"]) == 1, (
        entry["id"], "the old text stands", text.count(entry["old"]))
    assert entry["tests"], (entry["id"], "names no test")
    for test_id in entry["tests"]:
        module_path, _, name = test_id.partition("::")
        module = ROOT / module_path
        if not module.exists():
            # the row's test may live in a staging-only module: gone with
            # the promotion (ORCH-318), judged while staged
            assert not staged_now and module_path in staging_only, (entry["id"], test_id)
            continue
        module_ast = ast.parse(module.read_text(encoding="utf-8"))
        names = {node.name for node in module_ast.body
                 if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
        assert name in names, (entry["id"], test_id, "no such test")


def test_the_breaks_table_holds():
    """The round's table of breaks keeps its promises: the file exists, the
    old text stands in it exactly once, old and new differ, and every named
    test id names a test of its module."""
    table = json.loads(TABLE.read_text(encoding="utf-8"))
    assert isinstance(table, list) and table, "the break table is a JSON array"
    staging_only = _page_staging_only()
    for entry in table:
        for key in ("id", "file", "old", "new", "tests", "why"):
            assert key in entry, (entry.get("id"), key)
        _row_holds(entry, staging_only, staged())


def test_a_missing_path_fails_unless_the_page_lists_it(tmp_path):
    """C1-1, through the same row judge: a row whose file is absent and not
    on the page's list fails by its id, in either layout; a row naming a
    listed staging-only file passes once not staged, and fails staged."""
    _ = tmp_path
    staging_only = _page_staging_only()
    assert "tests/unit/release_tools_layout.py" in staging_only
    held = {
        "id": "judged-listed", "file": "next/tests/unit/release_tools_layout.py",
        "old": "# staging-only: the promotion commit deletes this file",
        "new": "gone", "tests": [],
        "why": "the judgment's own case",
    }
    # present staged: the whole row is judged, so its tests list must hold
    held["tests"] = ["tests/lint/test_staging_paths.py::test_the_breaks_table_holds"]
    _row_holds(held, staging_only, staged())

    # absent and listed, once promoted: tolerated
    ghost_row = "next/tests/unit/a_ghost_of_the_page.py"
    ghost = {
        "id": "judged-ghost", "file": ghost_row, "old": "a", "new": "b",
        "tests": ["tests/lint/test_staging_paths.py::test_the_breaks_table_holds"],
        "why": "the judgment's own case",
    }
    _row_holds(ghost, {"tests/unit/a_ghost_of_the_page.py"}, False)

    # the same absence staged: fails
    try:
        _row_holds(ghost, {"tests/unit/a_ghost_of_the_page.py"}, True)
    except AssertionError:
        pass
    else:
        raise AssertionError("a listed file gone while staged passed")

    # absent and not on the page's list: fails by the row's id, either layout
    stranger = {
        "id": "judged-stranger", "file": "next/tests/unit/no_such_case_file.py",
        "old": "a", "new": "b", "tests": [], "why": "the judgment's own case",
    }
    for staged_now in (True, False):
        try:
            _row_holds(stranger, staging_only, staged_now)
        except AssertionError as refused:
            assert "judged-stranger" in str(refused), refused
        else:
            raise AssertionError("a missing file off the page's list passed")

    # the module branch of the judge (C1-1): the row's file stands, and the
    # module of its named test does not -- listed on the page it passes once
    # not staged and fails staged; off the list it fails in either layout,
    # by the row's id
    module_row = {
        "id": "judged-module", "file": "next/tests/lint/staging_paths_breaks.json",
        "old": '"id": "staging-paths-16",',
        "new": "the judgment's own line gone",
        "tests": ["tests/unit/a_ghost_module.py::test_x"],
        "why": "the judgment's own case",
    }
    _row_holds(module_row, {"tests/unit/a_ghost_module.py"}, False)
    try:
        _row_holds(module_row, {"tests/unit/a_ghost_module.py"}, True)
    except AssertionError as refused:
        assert "judged-module" in str(refused), refused
    else:
        raise AssertionError("a listed module gone while staged passed")
    for staged_now in (False, True):
        try:
            _row_holds(module_row, set(), staged_now)
        except AssertionError as refused:
            assert "judged-module" in str(refused), refused
        else:
            raise AssertionError("a missing module off the page's list passed")

"""The remedies' class, by the syntax tree (ORCH-592 with ORCH-617; the round
fix-session-hand). Every remedy expression of the shipped rules and of the
runner is walked the way the round's fork walked it — every ``Block(...)`` and
``*_block(...)`` call with its remedy argument, every module constant a remedy
is built from, the second member of each ``_BLOCK_TEXT`` row of
``write_scopes.py``, and the ``route`` values of ``policy/classes.toml`` — and
held to the class the round ruled: a remedy names what the caller itself may
do, or who acts in its place and that the caller reports; it never sends the
caller to make the refused change in another place or by another channel. The
three remedies the round changed are read word for word, and the literals the
ruling leaves are named here with their reason and holder, each held to stand
as named so the list cannot outlive its cause. The walk is structural: no
count, no line number, no hash."""

from __future__ import annotations

import ast
import tomllib
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
PLUGIN = NEXT / "plugins" / "vsdd-factory"
RULES_DIR = PLUGIN / "py" / "vsdd" / "rules"
RUNNER_PATH = PLUGIN / "py" / "vsdd" / "hooks" / "main.py"
CLASSES_PATH = PLUGIN / "py" / "vsdd" / "policy" / "classes.toml"

#: The row main's remedy (ORCH-592): the session's own, in place of the
#: builder's sentence, naming the command a person types, ending in what the
#: session tells the person.
EXPECTED_MAIN_FIX = (
    "A change reaches a guarded branch through a story's delivery: "
    "/vsdd-factory:feature starts one. This session commits nothing for a "
    "story that is under way: tell the person what you wanted to commit."
)

#: The gate guard's plugin_write remedy (ORCH-617): who changes the factory
#: and what the caller does — no sentence that sends the caller to change
#: anything anywhere.
EXPECTED_PLUGIN_WRITE = (
    "The factory's own code is changed by its maintainers in the plugin's "
    "repository and reaches a project by a release: tell the person what "
    "failed and stop."
)

#: write_scopes' saved-script remedy: the first clause stands word for word
#: (decision D36-19), the second names who changes a factory workflow.
SAVED_FIRST_CLAUSE = (
    "Keep a workflow of your own as a file in the project and start it from there;"
)
EXPECTED_SAVED_FIX = SAVED_FIRST_CLAUSE + (
    " a factory workflow is changed by its maintainers and reaches a project "
    "by a release: tell the person what you wanted changed."
)

#: write_scopes' plain outside_project remedy: the constant parts around the
#: temporary directory's own interpolation.
EXPECTED_PLAIN_HEAD = (
    "A file outside the project is not yours to change: tell the person what "
    "you wanted there. Scratch files go under "
)
EXPECTED_PLAIN_TAIL = "."

#: The builder's sentence of the merge guard: the ruling leaves it for every
#: row but main, and the lint holds it standing (a named literal). Its
#: governed subcommands are the rule's own constants, resolved by the walk.
THE_BUILDER_SENTENCE = (
    "Run the git command by itself, plainly, from the story worktree; or run "
    "the tool instead: vsdd story deliver or vsdd release."
)

#: Words that send the caller elsewhere (matched lower-case, on the stem that
#: carries the sending).
SENDER_WORDS = (
    "repositor",
    "plugin's source",
    "in the plugin",
    "story worktree",
    "another way",
    "elsewhere",
    "reinstall",
)

#: Words that name who acts: a person or maintainer outright, or the passive
#: form the classes' routes name their writers by.
ACTOR_WORDS = ("person", "maintainers", "written by", "edited by", "changed by")

#: The literals the ruling leaves, held standing as named: the fragment that
#: must be heard, where it stands, its reason, its holder.
NAMED_LEAVES = {
    "Run it inside that worktree: cd <its directory> first.": (
        "bash_destructive FIX_WORKTREE",
        "a builder inside its own worktree is the walls' own design, not a "
        "sending elsewhere",
        "co-final-product-10 holds the file",
    ),
    "Restart Claude Code afterwards.": (
        "hooks/main.py _QUARANTINE_FIX",
        "a person's switch, read when Claude Code starts; a decision and the "
        "pages of the script-origin gate hold its words",
        "decision D36's family and the script-origin pages",
    ),
    THE_BUILDER_SENTENCE: (
        "merge_guard _block's own fix assignment",
        "the builder's own remedy for every row but main",
        "the merge guard's row main replaced it with the session's own",
    ),
    "Re-run the command; if it repeats, reinstall the plugin.": (
        "hooks/main.py runner_bad_input",
        "the runner's own instruction for a payload it cannot read; its words "
        "wait with the rest of the ruling-asked remedies of the class",
        "the orchestrating session's ruling-asked file "
        "(ruling-asked-orch-617-more-remedies-of-the-class.txt)",
    ),
}

#: The remedies the walk must hear by name — a maker's positional remedy of
#: tests_first, read_walls and step_results, and a row of write_scopes'
#: ``_BLOCK_TEXT`` — the texts the breaks C1, C2, C8 and C3 of the round's
#: table are laid on.
THE_WALK_HEARS = (
    "Run vsdd gate red --story {}",
    "Say what you did without quoting scenario text.",
    "Return again only as a step of the live run the prompt named.",
    "Name the file as an absolute path.",
)


class _Module:
    """One module's parsed tree with its remedy-bearing names resolved."""

    def __init__(self, path: Path):
        self.path = path
        self.tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        self.constants = _module_constants(self.tree)
        self.functions = _function_returns(self.tree)
        self.parameters = _parameter_positions(self.tree)
        self.current_locals: dict[str, list[ast.expr]] = {}

    def constant_texts(self, name: str) -> list[str]:
        return _pieces_to_texts(
            _literal_parts(self.constants[name], self, seen=frozenset({name}))
        )

    def walked(self) -> list[str]:
        self.current_locals = {}
        return [
            text
            for texts in _remedy_literals(self).values()
            for text in texts
        ]


def _module_constants(tree: ast.Module) -> dict[str, ast.expr]:
    constants: dict[str, ast.expr] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            targets, value = node.targets, node.value
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            targets, value = [node.target], node.value
        else:
            continue
        for target in targets:
            if isinstance(target, ast.Name):
                constants[target.id] = value
    return constants


def _function_returns(tree: ast.Module) -> dict[str, list[ast.expr]]:
    functions: dict[str, list[ast.expr]] = {}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            functions[node.name] = [
                item.value
                for item in ast.walk(node)
                if isinstance(item, ast.Return) and item.value is not None
            ]
    return functions


def _parameter_positions(tree: ast.Module) -> dict[str, list[str]]:
    """Every module-level function's positional parameters, by name: the maker
    signatures whose ``fix`` parameter names the remedy a call passes it."""
    return {
        node.name: [part.arg for part in node.args.posonlyargs + node.args.args]
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
    }


def _local_assignments(function: ast.FunctionDef) -> dict[str, list[ast.expr]]:
    locals_: dict[str, list[ast.expr]] = {}
    for node in ast.walk(function):
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if isinstance(target, ast.Name):
                    locals_.setdefault(target.id, []).append(node.value)
    return locals_


def _literal_parts(node, module: _Module, depth: int = 0, seen: frozenset = frozenset()):
    """The pieces of one remedy expression: ("const", text) and ("hole",)."""
    if node is None or depth > 5:
        return []
    if isinstance(node, ast.Constant):
        return [("const", node.value)] if isinstance(node.value, str) else []
    if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
        parts: list = []
        for value in ast.iter_child_nodes(node):
            parts.extend(_literal_parts(value, module, depth + 1, seen))
        return parts
    if isinstance(node, ast.BoolOp):
        # Each value its own text: an actor word in one branch must not clear
        # a sender word in the other.
        parts = []
        for value in node.values:
            parts.extend(_literal_parts(value, module, depth + 1, seen))
            parts.append(("sep",))
        return parts
    if isinstance(node, ast.IfExp):
        return (
            _literal_parts(node.body, module, depth + 1, seen)
            + [("sep",)]
            + _literal_parts(node.orelse, module, depth + 1, seen)
        )
    if isinstance(node, ast.JoinedStr):
        parts = []
        for value in node.values:
            if isinstance(value, ast.Constant):
                parts.append(("const", value.value))
            elif isinstance(value, ast.FormattedValue):
                # One interpolation stays inside its text: the sub-expansion's
                # separations are not the f-string's.
                inner = [
                    piece
                    for piece in _literal_parts(value.value, module, depth + 1, seen)
                    if piece[0] != "sep"
                ]
                parts.extend(inner or [("hole",)])
        return parts
    if isinstance(node, ast.BinOp):
        return _literal_parts(node.left, module, depth + 1, seen) + _literal_parts(
            node.right, module, depth + 1, seen
        )
    if isinstance(node, (ast.Attribute, ast.Starred)):
        return _literal_parts(node.value, module, depth + 1, seen)
    if isinstance(node, ast.Name):
        name = node.id
        if name in seen:
            return []
        mark = seen | {name}
        if name in module.constants:
            return _literal_parts(module.constants[name], module, depth + 1, mark)
        parts = []
        for assignment in module.current_locals.get(name, ()):
            parts.extend(_literal_parts(assignment, module, depth + 1, mark))
            parts.append(("sep",))
        return parts
    if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name):
        container = module.constants.get(node.value.id)
        wanted = getattr(node.slice, "value", None)
        if isinstance(container, ast.Dict):
            pairs = zip(container.keys, container.values)
            if wanted is not None:
                pairs = [
                    (key, value)
                    for key, value in pairs
                    if isinstance(key, ast.Constant) and key.value == wanted
                ]
            parts = []
            for _key, value in pairs:
                parts.extend(_literal_parts(value, module, depth + 1, seen))
            return parts
        if isinstance(container, (ast.Tuple, ast.List)) and isinstance(wanted, int):
            return _literal_parts(container.elts[wanted], module, depth + 1, seen)
        return []
    if isinstance(node, ast.Call):
        func = node.func
        if isinstance(func, ast.Name) and (
            "fix" in func.id.lower() or "remedy" in func.id.lower()
        ):
            parts = []
            for returned in module.functions.get(func.id, ()):
                parts.extend(_literal_parts(returned, module, depth + 1, seen))
                parts.append(("sep",))
            return parts
        if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
            return _literal_parts(func.value, module, depth + 1, seen)
        return []
    return []


def _pieces_to_texts(pieces) -> list[str]:
    """Each expansion assembled, one text per part separated by ("sep",): its
    constants with ``{}`` at a hole."""
    texts, text = [], ""
    for kind, *rest in pieces:
        if kind == "sep":
            if text:
                texts.append(text)
            text = ""
            continue
        text += rest[0] if kind == "const" else "{}"
    if text:
        texts.append(text)
    return texts


def _remedy_literals(module: _Module) -> dict[str, list[str]]:
    """Every remedy expression of one module, walked, keyed by where."""
    found: dict[str, list[str]] = {}
    for name, value in module.constants.items():
        if "FIX" in name.upper() or "REMEDY" in name.upper():
            found[f"{module.path.stem} {name}"] = _pieces_to_texts(
                _literal_parts(value, module, seen=frozenset({name}))
            )
    for function in module.tree.body:
        if not isinstance(function, ast.FunctionDef):
            continue
        module.current_locals = _local_assignments(function)
        for node in ast.walk(function):
            if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name):
                continue
            if not (node.func.id == "Block" or node.func.id.endswith("_block")):
                continue
            remedy = None
            for keyword in node.keywords:
                if keyword.arg == "fix":
                    remedy = keyword.value
            if remedy is None:
                position = _fix_position(module, node.func.id)
                if position is not None and position < len(node.args):
                    remedy = node.args[position]
            if remedy is None and node.func.id == "Block" and len(node.args) >= 3:
                remedy = node.args[2]
            # A maker's remedy by position is read by the maker's own
            # signature (``_fix_position``); the constants a maker's table is
            # built from enter the pool by their names.
            if remedy is not None:
                found.setdefault(f"{module.path.stem} remedy", []).extend(
                    _pieces_to_texts(_literal_parts(remedy, module))
                )
    for name, value in module.constants.items():
        # A table of (reason, fix) makers, read by its values: the second
        # element of each lambda's body tuple is the remedy.
        if not name.endswith("_BLOCK_TEXT") or not isinstance(value, ast.Dict):
            continue
        module.current_locals = {}
        parts: list = []
        for row in value.values:
            if isinstance(row, ast.Lambda) and isinstance(row.body, ast.Tuple):
                if len(row.body.elts) >= 2:
                    # Each row its own text: a sender word in one row is not
                    # cleared by the actor word of another.
                    parts.extend(_literal_parts(row.body.elts[1], module))
                    parts.append(("sep",))
        if parts:
            found.setdefault(f"{module.path.stem} remedy", []).extend(
                _pieces_to_texts(parts)
            )
    return found


def _fix_position(module: _Module, maker: str) -> int | None:
    """The position of the maker's ``fix`` parameter, read from the maker's
    own signature: a call that passes its remedy by position is heard the
    same way as one that names the parameter."""
    parameters = module.parameters.get(maker)
    if parameters is None or "fix" not in parameters:
        return None
    return parameters.index("fix")


def collect_remedies() -> dict[str, list[str]]:
    """Every walked remedy of the shipped rules and of the runner."""
    pool: dict[str, list[str]] = {}
    for path in sorted(RULES_DIR.glob("*.py")) + [RUNNER_PATH]:
        module = _Module(path)
        for key, texts in _remedy_literals(module).items():
            pool.setdefault(key, []).extend(texts)
    return pool


def collect_routes() -> list[str]:
    """Every ``route`` value of the classes' table, read by name."""
    data = tomllib.loads(CLASSES_PATH.read_text(encoding="utf-8"))
    found: list[str] = []
    _gather_routes(data, found)
    return found


def _gather_routes(node, found: list[str]):
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "route" and isinstance(value, str):
                found.append(value)
            else:
                _gather_routes(value, found)
    elif isinstance(node, list):
        for value in node:
            _gather_routes(value, found)


def _merge_guard_module() -> _Module:
    return _Module(RULES_DIR / "merge_guard.py")


def test_the_merge_guards_main_row_remedy_is_the_sessions_own():
    module = _merge_guard_module()
    texts = module.constant_texts("_MAIN_FIX")
    assert texts == [EXPECTED_MAIN_FIX], texts
    # The builder's sentence stands for the other rows, by name, and the main
    # branch of _block assigns the constant alone: no concatenation of the two.
    block = next(
        node
        for node in module.tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "_block"
    )
    branch = _main_row_branch(block)
    assignments = [
        node.value
        for node in ast.walk(branch)
        if isinstance(node, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == "fix" for t in node.targets)
    ]
    assert any(
        isinstance(value, ast.Name) and value.id == "_MAIN_FIX" for value in assignments
    ), ast.dump(branch)
    assert not any(isinstance(value, ast.JoinedStr) for value in assignments), (
        ast.dump(branch)
    )
    # The remedy the function's closing Block hands out, read through the
    # function's own assignments: the builder's sentence for the other rows.
    block_return = next(
        node
        for node in ast.walk(block)
        if isinstance(node, ast.Return)
        and isinstance(node.value, ast.Call)
        and isinstance(node.value.func, ast.Name)
        and node.value.func.id == "Block"
    )
    module.current_locals = _local_assignments(block)
    walked_fix = _pieces_to_texts(
        _literal_parts(block_return.value.args[2], module)
    )
    builders = [text for text in walked_fix if "story worktree" in text]
    assert builders == [THE_BUILDER_SENTENCE], builders
    walked = module.walked()
    assert "Start a story instead: /vsdd-factory:feature." not in walked, walked


def test_the_gate_guards_plugin_write_remedy_names_who_acts():
    module = _Module(RULES_DIR / "gate_guard.py")
    table = module.constants["_FIX_LINES"]
    row = {
        key.value: value.value
        for key, value in zip(table.keys, table.values)
        if isinstance(key, ast.Constant) and isinstance(value, ast.Constant)
    }
    assert row["plugin_write"] == EXPECTED_PLUGIN_WRITE, row["plugin_write"]
    walked = module.walked()
    assert "Change the factory in the plugin's own repository." not in walked, walked


def test_the_write_scopes_outside_remedies_name_who_acts():
    module = _Module(RULES_DIR / "write_scopes.py")
    walked = module.walked()
    assert EXPECTED_SAVED_FIX in walked, walked
    plain = [text for text in walked if EXPECTED_PLAIN_HEAD in text]
    assert plain == [EXPECTED_PLAIN_HEAD + "{}" + EXPECTED_PLAIN_TAIL], plain
    assert "Write inside the project" not in walked, walked


def test_the_class_of_remedies():
    pool = collect_remedies()
    walked = [(where, text) for where, texts in pool.items() for text in texts]
    # The walk hears the remedies this round rules, by name.
    named = [text for text, _ in NAMED_LEAVES.items()]
    for fragment in (
        EXPECTED_MAIN_FIX,
        EXPECTED_PLUGIN_WRITE,
        *named,
    ):
        assert any(fragment in text for _where, text in walked), fragment
    # And it hears a maker's positional remedy and a _BLOCK_TEXT row, by name:
    # the texts the table's breaks are laid on.
    for fragment in THE_WALK_HEARS:
        assert any(fragment in text for _where, text in walked), fragment
    offenders = {}
    for where, text in walked:
        lowered = text.lower()
        if not any(word in lowered for word in SENDER_WORDS):
            continue
        if any(word in lowered for word in ACTOR_WORDS):
            continue
        if any(fragment in text for fragment in NAMED_LEAVES):
            continue
        offenders[f"{where}: {text}"] = "a sender with no actor named"
    assert not offenders, offenders
    for route in collect_routes():
        lowered = route.lower()
        if any(word in lowered for word in SENDER_WORDS):
            assert any(word in lowered for word in ACTOR_WORDS), route


def test_the_literals_the_ruling_leaves_stand_as_named():
    texts = collect_remedies()
    walked = [text for listed in texts.values() for text in listed]
    for fragment, (where, reason, holder) in NAMED_LEAVES.items():
        heard = any(fragment in text for text in walked)
        assert heard, (where, fragment, reason, holder)
    builder = next(text for text in walked if "story worktree" in text)
    assert builder.startswith(
        "Run the git command by itself, plainly, from the story worktree; or "
    ), builder


def _main_row_branch(block: ast.FunctionDef) -> ast.stmt:
    for node in ast.walk(block):
        if not isinstance(node, ast.If):
            continue
        test = node.test
        if (
            isinstance(test, ast.Compare)
            and isinstance(test.left, ast.Attribute)
            and test.left.attr == "name"
            and test.comparators
            and isinstance(test.comparators[0], ast.Constant)
            and test.comparators[0].value == "main"
        ):
            return node
    raise AssertionError("no main-row branch in merge_guard._block")

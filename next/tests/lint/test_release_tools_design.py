"""The design's homes held to the tree (plan release-tools.md 3.5, the ds
tests; CI-F2's remainder). Every read of a design file goes through
``design_path`` or ``designPath``, both tied here; the copies under
``tests/design/`` are ``fill.py``'s, made at cutover step X8 and never
committed by a unit (decision D1), so on this tree ``--check`` answers
``unfilled``."""

from __future__ import annotations

import ast
import importlib.util
import re
import shutil
import subprocess
import tomllib
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
DS = NEXT / "tests" / "design"
MANIFEST = DS / "MANIFEST.toml"

_ck_spec = importlib.util.spec_from_file_location("vsdd_check_ds", NEXT / "tools" / "check.py")
CK = importlib.util.module_from_spec(_ck_spec)
assert _ck_spec is not None and _ck_spec.loader is not None
_ck_spec.loader.exec_module(CK)

_fl_spec = importlib.util.spec_from_file_location("vsdd_fill_ds", DS / "fill.py")
FL = importlib.util.module_from_spec(_fl_spec)
assert _fl_spec is not None and _fl_spec.loader is not None
_fl_spec.loader.exec_module(FL)

DIRS = tomllib.loads(MANIFEST.read_text(encoding="utf-8"))["dirs"]


#: The non-literal readings the walk allows, named by file and function
#: (WR-release-tools-10): the checker's own test_tie walks every rel the
#: tree names; test_roster_lint's skeleton helper takes the relative it is
#: given; test_seam_2_schema_names' layout helper copies the design's
#: directories by the manifest's names; test_breaks_rows_stand's _row_file
#: reads the inner rel an f-string carries and answers None when the page
#: is missing (co-final-product-27-C1-4). Each is a reader of its own, not
#: a read by a path built from rewrite/spec.
ALLOWED_DYNAMIC = (
    "tests/lint/test_release_tools_design.py:test_tie",
    "tests/lint/test_roster_lint.py:_skeleton_problems",
    "tests/lint/test_seam_2_schema_names.py:_lay_out",
    "tests/lint/test_breaks_rows_stand.py:_row_file",
)
#: The ``.parent`` takings the walk allows, by file and function: the fill
#: fixtures take the spec's home for their copy.
ALLOWED_PARENT = (
    "tests/lint/test_release_tools_design.py:test_fill",
    "tests/lint/test_release_tools_design.py:test_own",
    "tests/lint/test_release_tools_design.py:test_refusals",
    "tests/lint/test_release_tools_design.py:_spec_home",
)

_MJS_CALL = re.compile(r"\bdesignPath\s*\(")
_MJS_TEMPLATE = re.compile(r"`[^`]*`")


def _is_reader(node: ast.expr) -> bool:
    name = node
    return (isinstance(name, ast.Name) and name.id in ("design_path", "designPath")) or (
        isinstance(name, ast.Attribute) and name.attr in ("design_path", "designPath")
    )


def _literal_arguments(tree: ast.AST) -> list[tuple[int, str]]:
    """The first argument of every ``design_path``/``designPath`` call that
    is a literal or an f-string, with the line it stands on."""
    found: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if not _is_reader(node.func) or not node.args:
            continue
        argument = node.args[0]
        if isinstance(argument, ast.Constant) and isinstance(argument.value, str):
            found.append((argument.lineno, argument.value))
        elif isinstance(argument, ast.JoinedStr):
            parts = "".join(
                part.value for part in argument.values if isinstance(part, ast.Constant)
            )
            found.append((argument.lineno, parts))
    return found


def _enclosing_function(tree: ast.AST, lineno: int) -> str:
    """The innermost function whose body spans the line, its bare name: the
    allow lists name a site by file and function, never by whole file
    (WR-release-tools-10)."""
    best: tuple[int, str] | None = None
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            end = node.end_lineno or node.lineno
            if node.lineno <= lineno <= end:
                span = end - node.lineno
                if best is None or span < best[0]:
                    best = (span, node.name)
    return best[1] if best else ""


def _dynamic_and_parent_sites(tree: ast.AST, relative: str) -> list[str]:
    """The non-literal first arguments and the ``.parent`` takings of a
    reader's result, named by file and line (5.1, plan 7); the allow lists
    hold file:function entries, so an allowance covers one reader, not a
    whole file."""
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and _is_reader(node.func) and node.args:
            argument = node.args[0]
            if isinstance(argument, ast.JoinedStr):
                # co-final-product-27-C1-4: an f-string's literal head is
                # the constant text before the first placeholder. Empty, or
                # holding no '/', it pins no directory the manifest lists,
                # and the walk refuses what it cannot measure instead of
                # letting the read pass as its empty constant parts once
                # fell through ``if not argument``.
                values = argument.values
                head = values[0].value if values and isinstance(values[0], ast.Constant) else ""
                measured = bool(head) and "/" in head
            else:
                measured = isinstance(argument, ast.Constant) and isinstance(argument.value, str)
            if not measured:
                site = f"{relative}:{_enclosing_function(tree, argument.lineno)}"
                if site not in ALLOWED_DYNAMIC:
                    found.append(f"{relative}:{argument.lineno}: a non-literal argument")
        if isinstance(node, ast.Attribute) and node.attr == "parent":
            value = node.value
            if isinstance(value, ast.Call) and _is_reader(value.func):
                site = f"{relative}:{_enclosing_function(tree, node.lineno)}"
                if site not in ALLOWED_PARENT:
                    found.append(f"{relative}:{node.lineno}: .parent of a reader's result")
    return found


def static_problems(root: Path = NEXT) -> list[str]:
    """Every ``design_path``/``designPath`` argument under ``<root>/tests``
    and ``<root>/tools`` that does not start with a directory the manifest
    lists, every non-literal argument and every ``.parent`` of a result,
    each named by file and line."""
    problems: list[str] = []
    for base in ("tests", "tools"):
        for path in sorted((root / base).rglob("*")):
            if not path.is_file():
                continue
            if path.suffix == ".mjs":
                if path.name == "design_path.mjs":
                    continue  # the reader itself holds the homes, not an argument
                relative = str(path.relative_to(root))
                for line_no, (literal, argument) in _mjs_arguments(path):
                    if not literal:
                        if f"{relative}:{line_no}" not in ALLOWED_DYNAMIC:
                            problems.append(
                                f"{relative}:{line_no}: a non-literal argument: {argument}"
                            )
                        continue
                    head = argument.split("/", 1)[0]
                    if head not in DIRS:
                        problems.append(f"{relative}:{line_no}: {argument!r}")
            elif path.suffix == ".py":
                if path == root / "tests" / "design" / "fill.py":
                    continue  # the tool takes a directory's name, not a rel
                try:
                    tree = ast.parse(path.read_text(encoding="utf-8"))
                except SyntaxError:
                    continue
                for line, argument in _literal_arguments(tree):
                    if not argument:
                        continue
                    head = argument.split("/", 1)[0]
                    if head not in DIRS:
                        problems.append(f"{path.relative_to(root)}:{line}: {argument!r}")
                problems.extend(_dynamic_and_parent_sites(tree, str(path.relative_to(root))))
    return sorted(set(problems))


def _mjs_first_argument(rest: str) -> tuple[bool, str] | None:
    """The first argument of one ``designPath`` call: ``(True, text)`` for a
    quoted literal in either quote form whose call ends or goes on to another
    argument, ``(False, raw)`` for a template literal, a name, or an
    expression that only starts with a quoted literal (WR-release-tools-10),
    ``None`` when the call holds nothing this scan names."""
    text = rest.lstrip()
    if not text:
        return None
    quote = text[0]
    if quote in ("'", '"'):
        end = text.find(quote, 1)
        if end == -1:
            return None  # a literal that spans lines: not a form this scan reads
        after = text[end + 1:].lstrip()
        if after[:1] in (",", ")"):
            return True, text[1:end]
        # A concatenation or other expression: the quoted literal is only
        # its head, so the argument is no literal (WR-release-tools-10).
        tail = text[end + 1:]
        for stop in (",", ")"):
            position = tail.find(stop)
            if position != -1:
                tail = tail[:position]
        return (False, (text[: end + 1] + tail).strip())
    if quote == "`":
        match = _MJS_TEMPLATE.match(text)
        if match is None:
            return None
        return False, match.group(0)
    for stop in (",", ")"):
        position = text.find(stop)
        if position != -1:
            text = text[:position]
    text = text.strip()
    return (False, text) if text else None


def _mjs_arguments(path: Path) -> list[tuple[int, tuple[bool, str]]]:
    """Every ``designPath(...)`` argument of a reading .mjs file, read by
    regex over the whole text: a quoted literal's text in either quote form,
    or the raw argument when it is no literal -- every call scanned, every
    non-literal named (WR-release-tools-10)."""
    text = path.read_text(encoding="utf-8")
    found: list[tuple[int, tuple[bool, str]]] = []
    for call in _MJS_CALL.finditer(text):
        line_no = text.count("\n", 0, call.start()) + 1
        argument = _mjs_first_argument(text[call.end():])
        if argument is not None:
            found.append((line_no, argument))
    return found


def test_static():
    """Every ``design_path``/``designPath`` argument under ``tests/`` and
    ``tools/`` starts with a directory the manifest lists; a reader is
    named by file and line when it does not, non-literal arguments and
    ``.parent`` takings included."""
    problems = static_problems()
    assert problems == [], "\n".join(problems)


def test_static_names_a_violation(tmp_path):
    """The checker over planted forms: a read whose directory the manifest
    does not list, a non-literal argument, a ``.parent`` taking and an .mjs
    argument, each named with its file and line."""
    nest = tmp_path / "next"
    (nest / "tests" / "lint").mkdir(parents=True)
    (nest / "tools").mkdir()
    planted = nest / "tests" / "lint" / "test_planted.py"
    planted.write_text(
        "from tests.design import design_path\n"
        "WIDGET = 'widgets/x.md'\n"
        "def test_a():\n"
        "    design_path(WIDGET).read_text()\n"            # a non-literal argument
        "def test_b():\n"
        "    design_path('widgets/x.md').read_text()\n"    # an unlisted directory
        "def test_c():\n"
        "    home = design_path('tables/methods.toml').parent\n"  # a .parent taking
        "    assert home\n",
        encoding="utf-8",
    )
    (nest / "tests" / "lint" / "planted.mjs").write_text(
        "import { designPath } from '../design/design_path.mjs'\n"
        "const a = fs.readFileSync(designPath('widgets/x.md'), 'utf8')\n"
        "const b = fs.readFileSync(designPath(\"widgets/x.md\"), 'utf8')\n"
        "const c = fs.readFileSync(designPath(`widgets/${name}`), 'utf8')\n"
        "const d = fs.readFileSync(designPath(widgets), 'utf8')\n"
        "const e = fs.readFileSync(designPath('tables/' + name), 'utf8')\n",
        encoding="utf-8",
    )
    problems = static_problems(nest)
    assert "tests/lint/test_planted.py:4: a non-literal argument" in problems, problems
    assert any(p.startswith("tests/lint/test_planted.py:6:") for p in problems), problems
    assert any(p.startswith("tests/lint/test_planted.py:8:") for p in problems), problems
    # Both quote forms are read, and every non-literal is named: a template
    # literal, a bare name, and an expression that only starts with a quoted
    # literal (WR-release-tools-10).
    assert "tests/lint/planted.mjs:2: 'widgets/x.md'" in problems, problems
    assert "tests/lint/planted.mjs:3: 'widgets/x.md'" in problems, problems
    assert "tests/lint/planted.mjs:4: a non-literal argument: `widgets/${name}`" in problems, (
        problems
    )
    assert "tests/lint/planted.mjs:5: a non-literal argument: widgets" in problems, problems
    assert "tests/lint/planted.mjs:6: a non-literal argument: 'tables/' + name" in problems, (
        problems
    )
    # The forms the checker allows do not come back.
    assert not any("test_planted.py:7" in problem for problem in problems)


def test_static_names_an_fstring_without_a_literal_head(tmp_path):
    """An f-string argument whose literal head -- the constant text before
    the first placeholder, not the joining of all its constant parts -- is
    empty or holds no ``/`` pins no directory of the manifest, and the walk
    names it a non-literal argument (co-final-product-27-C1-4) instead of
    letting an empty joining of its constant parts fall through ``if not
    argument``. An f-string whose head pins a listed directory is measured
    as a literal's head is."""
    nest = tmp_path / "next"
    (nest / "tests" / "lint").mkdir(parents=True)
    (nest / "tools").mkdir()
    planted = nest / "tests" / "lint" / "test_planted_fstring.py"
    planted.write_text(
        "from tests.design import design_path\n"
        "DOC, P, X = 'decisions-later.md', 'pre', 'ics'\n"
        "def test_a():\n"
        "    design_path(f'{DOC}').read_text()\n"
        "def test_b():\n"
        "    design_path(f'topics/{DOC}').read_text()\n"
        "def test_c():\n"
        "    design_path(f'{DOC}/later.md').read_text()\n"
        "def test_d():\n"
        "    design_path(f'{P}topics/{DOC}').read_text()\n"
        "def test_e():\n"
        "    design_path(f'topics{X}').read_text()\n",
        encoding="utf-8",
    )
    problems = static_problems(nest)
    assert "tests/lint/test_planted_fstring.py:4: a non-literal argument" in problems, problems
    # line 8's head, by the rule the fix defines, is the constant text
    # before the first placeholder -- empty here -- so the walk names it;
    # the literal judge's read of the joined constants ('/later.md', a head
    # that holds a '/') is named too, as it would a literal's
    assert "tests/lint/test_planted_fstring.py:8: a non-literal argument" in problems, problems
    assert "tests/lint/test_planted_fstring.py:8: '/later.md'" in problems, problems
    # the head of f'{P}topics/{DOC}' is '' (the joining of its constant
    # parts, 'topics/', pins a listed directory -- the reading the rule
    # refuses), and the head of f'topics{X}' holds no '/': each is named
    assert "tests/lint/test_planted_fstring.py:10: a non-literal argument" in problems, problems
    assert "tests/lint/test_planted_fstring.py:12: a non-literal argument" in problems, problems
    assert not any("test_planted_fstring.py:6" in problem for problem in problems), problems


def test_tie(tmp_path):
    """The two readers answer with the same file: the checker's
    ``design_path`` and the node reader, over every rel the tests name, in
    one node run."""
    rels = sorted(_all_rels())
    assert rels, "no design read is named in the tree: the walker is broken"
    existing = []
    for rel in rels:
        try:
            CK.design_path(rel)
        except CK.CheckError:
            continue  # a rel a test holds as an example, in no home here
        existing.append(rel)
    rels = existing
    script = (
        "import fs from 'node:fs'\n"
        "import { designPath } from %s\n"
        "for (const rel of process.argv.slice(2)) {\n"
        "  console.log(designPath(rel))\n"
        "}\n" % json_quote(str(DS / "design_path.mjs"))
    )
    runner = tmp_path / "reader.mjs"
    runner.write_text(script, encoding="utf-8")
    done = subprocess.run(
        ["node", str(runner), *rels], capture_output=True, text=True, check=True,
    )
    answers = done.stdout.strip().splitlines()
    assert len(answers) == len(rels)
    for rel, answer in zip(rels, answers):
        assert Path(answer) == CK.design_path(rel), rel
    # The homes are ordered: the copy under tests/design wins, then the spec
    # beside the tree, then the spec beside next/'s children (the X8 rule) --
    # proved on a scratch tree whose two homes hold different contents.
    mini = tmp_path / "mini"
    (mini / "next" / "tests" / "design" / "tables").mkdir(parents=True)
    (mini / "rewrite" / "spec" / "tables").mkdir(parents=True)
    shutil.copy2(DS / "design_path.mjs", mini / "next" / "tests" / "design" / "design_path.mjs")
    (mini / "next" / "tests" / "design" / "tables" / "methods.toml").write_text(
        'name = "the-copy"\n', encoding="utf-8"
    )
    (mini / "rewrite" / "spec" / "tables" / "methods.toml").write_text(
        'name = "the-spec"\n', encoding="utf-8"
    )
    probe = tmp_path / "probe.mjs"
    probe.write_text(
        "import fs from 'node:fs'\n"
        "import { designPath } from %s\n"
        "console.log(fs.readFileSync(designPath('tables/methods.toml'), 'utf8'))\n"
        % json_quote(str(mini / "next" / "tests" / "design" / "design_path.mjs"))
    )
    done = subprocess.run(["node", str(probe)], capture_output=True, text=True, check=True)
    assert done.stdout.strip() == 'name = "the-copy"', done.stdout
    (mini / "next" / "tests" / "design" / "tables" / "methods.toml").unlink()
    done = subprocess.run(["node", str(probe)], capture_output=True, text=True, check=True)
    assert done.stdout.strip() == 'name = "the-spec"', done.stdout


def json_quote(text: str) -> str:
    return "'" + text.replace("'", "\\'") + "'"


def _all_rels() -> set[str]:
    """Every rel argument in the tree's test files, resolved to names that
    exist in the spec."""
    rels: set[str] = set()
    for path in sorted((NEXT / "tests").rglob("*.py")):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        for _line, argument in _literal_arguments(tree):
            head, tail = argument.split("/", 1) if "/" in argument else (argument, "")
            if head in DIRS and tail and "*" not in tail and "{'" not in tail:
                rels.add(head + "/" + tail)
    for path in (NEXT / "tests").rglob("*.mjs"):
        for _line_no, (literal, match) in _mjs_arguments(path):
            if not literal:
                continue
            head, tail = match.split("/", 1) if "/" in match else (match, "")
            if head in DIRS and tail and "*" not in tail and "{" not in tail:
                rels.add(match)
    return rels


def test_fill(tmp_path, capsys):
    """--write copies every listed directory flat and byte for byte, answers
    filled, and holds the copy to its source afterwards."""
    source = CK.design_path("tables").parent
    dest = tmp_path / "design"
    shutil.copytree(DS, dest)
    manifest = dest / "MANIFEST.toml"
    assert manifest.is_file()
    # The interface of 3.5: fill(source, dest) and check(source, dest), the
    # directories defaulted from the manifest (WR-release-tools-8).
    defaulted = FL.fill(source, dest)
    assert defaulted["state"] == "filled" and defaulted["problems"] == []
    assert defaulted["dirs"] == DIRS
    result = FL.fill(source, dest, DIRS)
    assert result["state"] == "filled" and result["problems"] == []
    for name in DIRS:
        for origin in sorted((source / name).iterdir()):
            assert (dest / name / origin.name).read_bytes() == origin.read_bytes()
    check = FL.check(source, dest, DIRS)
    assert check["state"] == "filled"
    assert FL.check(source, dest)["state"] == "filled", "check(source, dest) of 3.5"
    # A file the source lost is removed; a file that differs is partial.
    stale = dest / "tables" / "zz-stale.md"
    stale.write_text("stale\n", encoding="utf-8")
    (dest / "tables" / "command-families.toml").write_text("drifted\n", encoding="utf-8")
    result = FL.fill(source, dest, DIRS)
    assert result["state"] == "filled" and not stale.exists()
    (dest / "tables" / "command-families.toml").write_text("drifted\n", encoding="utf-8")
    check = FL.check(source, dest, DIRS)
    assert check["state"] == "partial"
    assert any("command-families.toml" in problem for problem in check["problems"])
    # The CLI answers the remedy on partial.
    code = FL.main(["--check", "--from", str(source), "--to", str(dest)])
    captured = capsys.readouterr()
    assert code == 1
    assert "run: uv run --no-sync python -B tests/design/fill.py --write" in captured.out


def test_own(tmp_path):
    """Removal is confined to the listed directories under the copy's root:
    a stale file in one is removed, a file beside one is not."""
    source = CK.design_path("tables").parent
    dest = tmp_path / "design"
    shutil.copytree(DS, dest)
    (dest / "tables").mkdir(exist_ok=True)
    stale = dest / "tables" / "zz-stale.md"
    stale.write_text("not mine any more\n", encoding="utf-8")
    keeper = dest / "unlisted" / "keep.md"
    keeper.parent.mkdir(exist_ok=True)
    keeper.write_text("keep\n", encoding="utf-8")
    FL.fill(source, dest, DIRS)
    assert not stale.exists(), "the copy the source lost is removed"
    assert keeper.is_file(), "nothing outside the listed directories is touched"


def test_refusals(tmp_path, capsys):
    source = CK.design_path("tables").parent
    dest = tmp_path / "design"
    shutil.copytree(DS, dest)
    # A listed directory the spec does not hold.
    partial_spec = tmp_path / "spec"
    shutil.copytree(source, partial_spec)
    shutil.rmtree(partial_spec / "workflows")
    assert FL.main(["--write", "--from", str(partial_spec), "--to", str(dest)]) == 2
    capsys.readouterr()
    # The refusal holds on --check too, once the copy stands to be compared.
    assert FL.main(["--write", "--from", str(source), "--to", str(dest)]) == 0
    capsys.readouterr()
    assert FL.main(["--check", "--from", str(partial_spec), "--to", str(dest)]) == 2
    capsys.readouterr()
    assert FL.main(["--check", "--from", str(source), "--to", str(dest)]) == 0
    capsys.readouterr()
    # --write with no spec at all: nothing written.
    empty = tmp_path / "nowhere"
    code = FL.main(["--write", "--from", str(empty), "--to", str(dest)])
    assert code == 2
    capsys.readouterr()
    # A copy that holds a directory: the copies are flat.
    (dest / "tables").mkdir(exist_ok=True)
    (dest / "tables" / "nested").mkdir(exist_ok=True)
    (dest / "tables" / "nested" / "x.md").write_text("x\n", encoding="utf-8")
    assert FL.main(["--check", "--from", str(source), "--to", str(dest)]) == 2
    capsys.readouterr()
    # No word: the usage line, exit 2.
    assert FL.main([]) == 2


def test_real():
    """On this tree: no copy yet, and the tool says so, loudly but in
    exit 0 -- the state between X3 and X8 (plan 1.3, ds::real)."""
    result = FL.check(_spec_home(), DS, DIRS)
    copied = [name for name in DIRS if (DS / name).is_dir()]
    if copied:
        assert result["state"] in ("filled", "partial")
    else:
        assert result["state"] == "unfilled"


def _spec_home() -> Path:
    return CK.design_path("tables").parent

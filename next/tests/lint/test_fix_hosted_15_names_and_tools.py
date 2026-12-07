"""The lint of the round fix-hosted-15 (ORCH-1066): no test under
``next/tests`` puts an entry whose name is no UTF-8 onto the disk.

macOS refuses to create such an entry — APFS answers ``OSError 92, Illegal
byte sequence`` — so a test that builds one on the disk runs on Linux and
never reaches its first assertion on the runner: the round's 22 reds of the
hosted run 47746986580 came from one fixture line doing exactly that. The
lint walks every ``test_*.py`` under ``next/tests`` from its syntax tree
and names a call of ``write_text``, ``write_bytes``, ``mkdir``, ``touch``,
``symlink_to``, ``open``, ``rename`` or ``replace``, or of ``os.mkdir`` /
``os.makedirs`` / ``os.open`` / ``os.rename`` / ``os.replace`` /
``os.symlink`` / ``os.link``, when the path of the entry it creates is
built from ``os.fsdecode`` of a bytes literal that holds a byte of 0x80 or
above and does not decode as UTF-8, or from a ``str`` literal that holds a
lone surrogate (U+DC80 to U+DCFF) — in the call itself, or through a name
bound to such a value, or to a ``/`` join that names one, in the same
function. The module-level ``os.<verb>`` form is read first, so
``os.mkdir(x)`` and its kin are not mistaken for methods of the receiver
``os`` (the round's confirmer measured ``os.mkdir``, ``os.open``,
``os.rename`` and ``os.replace`` read that way and so silent). A name
handed to a reader, to git's standard input or to a function under test is
not a finding: only the calls that create an entry are walked, so the
round's own index line — the fixture's name that travels on git's standard
input in bytes — stays silent. The lint reads the literal forms fast; the
suite-wide refusal of every in-process spelling stands in
``next/tests/conftest.py``.

The round's second macOS fact, a test that starts the program ``script``,
is ORCH-1067's and is not this lint's.
"""

from __future__ import annotations

import ast
import os
from pathlib import Path

import pytest

NEXT = Path(__file__).resolve().parents[2]
TESTS = NEXT / "tests"

#: The called methods whose call creates, writes or names an entry on the
#: disk. For ``rename`` and ``replace`` the created name is the first
#: argument; for the rest it is the receiver.
_CREATORS = {
    "write_text",
    "write_bytes",
    "mkdir",
    "touch",
    "symlink_to",
    "open",
    "rename",
    "replace",
}

#: The module-level ``os.<verb>`` calls of the same kind.
_OS_CREATORS = {
    "mkdir",
    "makedirs",
    "open",
    "rename",
    "replace",
    "symlink",
    "link",
}

#: The ``os.<verb>`` calls whose created entry's name is their first
#: argument; for the rest of ``_OS_CREATORS`` it is the second — the
#: destination beside the source.
_OS_ONE_PLACE = {"mkdir", "makedirs", "open"}

#: Verbs whose created entry's name is an argument beside the receiver or
#: the source.
_TWO_PLACE = {"rename", "replace", "symlink"}


def _fsdecode_of_bad_bytes(node):
    """Whether ``node`` is ``os.fsdecode`` of a bytes literal that holds a
    byte of 0x80 or above and does not decode as UTF-8."""
    if not (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "fsdecode"
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "os"
        and node.args
        and isinstance(node.args[0], ast.Constant)
        and isinstance(node.args[0].value, bytes)
    ):
        return False
    data = node.args[0].value
    if not any(byte >= 0x80 for byte in data):
        return False
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return True
    return False


def _lone_surrogates(text):
    return any(0xDC80 <= ord(character) <= 0xDCFF for character in text)


def _value_is_non_utf8_name(node, bound):
    """Whether the expression ``node`` builds a name that is no UTF-8: a
    recognized literal form in the call itself, a ``/`` join of such
    forms, or a name bound to one in the same function."""
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        return _value_is_non_utf8_name(node.left, bound) or _value_is_non_utf8_name(
            node.right, bound
        )
    if isinstance(node, ast.Name):
        return node.id in bound
    if _fsdecode_of_bad_bytes(node):
        return True
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return _lone_surrogates(node.value)
    return False


def _bound_names(function_node):
    """The names of one function whose value is a recognized non-UTF-8
    form: an assignment of ``os.fsdecode`` of bad bytes, of a ``str``
    literal that holds a lone surrogate — or of a ``/`` join that names
    such a name through a binding read before it. The assignments are read
    in source order, each value with the bound set built so far, so a name
    bound to ``folder / name`` of an earlier bound name is itself bound."""
    bound = set()
    assignments = [
        node
        for node in ast.walk(function_node)
        if isinstance(node, ast.Assign)
        or (isinstance(node, ast.AnnAssign) and node.value is not None)
    ]
    assignments.sort(key=lambda node: (node.lineno, node.col_offset))
    for node in assignments:
        if isinstance(node, ast.Assign):
            targets, value = node.targets, node.value
        else:
            targets, value = [node.target], node.value
        for target in targets:
            if isinstance(target, ast.Name) and _value_is_non_utf8_name(value, bound):
                bound.add(target.id)
    return bound


def _created_name_positions(call):
    """The expressions of one call that name an entry the call creates or
    writes, or ``None`` when the call is none of the walked forms."""
    func = call.func
    if isinstance(func, ast.Attribute):
        # the module-level ``os.<verb>`` form first: ``os.mkdir(x)`` and
        # its kin are not methods of the receiver ``os``, whose own name
        # reads no argument of the call
        if (
            isinstance(func.value, ast.Name)
            and func.value.id == "os"
            and func.attr in _OS_CREATORS
            and call.args
        ):
            if func.attr in _OS_ONE_PLACE:
                return func.attr, [call.args[0]]
            if len(call.args) > 1:
                return func.attr, [call.args[1]]
            return None
        if func.attr in _CREATORS:
            positions = [func.value]
            if func.attr in _TWO_PLACE and call.args:
                positions.append(call.args[0])
            return func.attr, positions
        return None
    if isinstance(func, ast.Name) and func.id == "open" and call.args:
        return "open", [call.args[0]]
    return None


def findings_in_source(source, where="<sample>"):
    """The lint's findings over one file's source: a list of
    ``(where, line, verb)`` rows, one a call."""
    findings = set()
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        bound = _bound_names(node)
        for call in ast.walk(node):
            if not isinstance(call, ast.Call):
                continue
            named = _created_name_positions(call)
            if named is None:
                continue
            verb, positions = named
            for position in positions:
                if _value_is_non_utf8_name(position, bound):
                    findings.add((where, call.lineno, verb))
                    break
    return sorted(findings)


def _walk_next_tests():
    """The lint over the real tree: every ``test_*.py`` under
    ``next/tests``, walked from its syntax tree."""
    findings = []
    files = sorted(TESTS.rglob("test_*.py"))
    assert files, "the walk over next/tests read no file"
    for path in files:
        source = path.read_text(encoding="utf-8")
        findings.extend(
            findings_in_source(source, path.relative_to(NEXT).as_posix())
        )
    return findings, len(files)


def test_no_test_under_next_tests_puts_a_non_utf8_name_on_the_disk():
    """The walk over the real tree is silent: every name a test puts on
    the disk decodes as UTF-8."""
    findings, walked = _walk_next_tests()
    assert walked > 0
    assert not findings, findings


def test_the_pushed_fixture_shape_is_found():
    """The base's own fixture line — ``os.fsdecode`` of bad bytes joined
    into the path of a ``write_text`` — is a finding, at its line."""
    sample = r'''
import os

def make(bad):
    (bad / os.fsdecode(b"x\xff.rs")).write_text("fn b() {}\n", encoding="utf-8")
'''
    findings = findings_in_source(sample)
    assert len(findings) == 1, findings
    where, line, verb = findings[0]
    assert verb == "write_text"
    assert line == 5, line


def test_a_bound_name_is_found():
    """A name bound to ``os.fsdecode`` of bad bytes first and used after —
    in a join or alone — is found through the binding."""
    sample = r'''
import os

def make(folder):
    name = os.fsdecode(b"x\xff.rs")
    (folder / name).write_text("fn b() {}\n", encoding="utf-8")

def make_alone(folder):
    name = os.fsdecode(b"x\xff.rs")
    (folder / "bad" / name).open("wb")
'''
    findings = findings_in_source(sample)
    assert len(findings) == 2, findings
    assert [row[2] for row in findings] == ["write_text", "open"], findings


def test_a_lone_surrogate_literal_is_found():
    """A ``str`` literal that holds a lone surrogate (U+DC80 to U+DCFF) is
    a finding where it names a created entry."""
    sample = r'''
def make(folder):
    (folder / "\udcff.rs").write_text("fn b() {}\n", encoding="utf-8")

def keep(folder):
    marker = "hook\udcff"
    (folder / "same.rs").write_bytes(marker.encode("utf-8", "surrogateescape"))
'''
    findings = findings_in_source(sample)
    assert len(findings) == 1, findings
    assert findings[0][1:] == (3, "write_text"), findings


def test_a_name_handed_to_a_reader_or_stdin_is_not_a_finding():
    """A non-UTF-8 name handed to a function under test, and the round's
    own index line carried on git's standard input, are no findings: only
    the calls that create an entry are walked."""
    sample = r'''
import os
import subprocess

def hand_on(rule, folder, worktree):
    name = os.fsdecode(b"x\xff.rs")
    index_line = b"100644 " + b"0" * 40 + b"\tsrc/bad/x\xff.rs\x00"
    rule.answers([name], str(worktree))
    subprocess.run(
        ["git", "update-index", "-z", "--index-info"],
        input=index_line, capture_output=True,
    )
'''
    assert findings_in_source(sample) == []


def test_the_os_module_calls_are_found():
    """The module-level ``os.<verb>`` form is read before the method form,
    so ``os.mkdir``, ``os.open``, ``os.rename`` and ``os.replace`` name
    their created entry by their argument — ``mkdir``, ``makedirs`` and
    ``open`` by the first, ``rename``, ``replace``, ``symlink`` and
    ``link`` by the second — each found at its line."""
    sample = r'''
import os

def make(src, folder):
    os.mkdir(folder / os.fsdecode(b"x\xff"), 0o755)
    os.open(folder / os.fsdecode(b"x\xff.rs"), os.O_CREAT | os.O_WRONLY)
    os.rename(src / "made.rs", folder / os.fsdecode(b"x\xff.rs"))
    os.replace(src / "made.rs", folder / os.fsdecode(b"x\xff.rs"))
'''
    findings = findings_in_source(sample)
    assert [row[1:] for row in findings] == [
        (5, "mkdir"),
        (6, "open"),
        (7, "rename"),
        (8, "replace"),
    ], findings


def test_a_two_step_binding_is_found():
    """A name bound to ``os.fsdecode`` of bad bytes, then to a ``/`` join
    of itself, then used: the join binds its own name when the lint reads
    the assignments in source order, each with the bound set built so far,
    and the call through the second binding is a finding."""
    sample = r'''
import os

def make(folder):
    name = os.fsdecode(b"x\xff.rs")
    target = folder / name
    target.write_text("fn b() {}\n", encoding="utf-8")
'''
    findings = findings_in_source(sample)
    assert findings == [("<sample>", 7, "write_text")], findings


def test_a_name_that_decodes_as_utf8_is_no_finding():
    """Bytes of 0x80 or above that DO decode as UTF-8 name no finding:
    ``d\xc3\xa9.rs`` here is ``dé.rs``, an ordinary name."""
    sample = r'''
import os

def make(folder):
    (folder / os.fsdecode(b"d\xc3\xa9.rs")).write_text("fn d() {}\n", encoding="utf-8")
'''
    assert findings_in_source(sample) == []


def test_writing_a_non_utf8_name_meets_the_suite_refusal(tmp_path):
    """The suite-wide refusal of ``next/tests/conftest.py`` meets every
    in-process spelling the AST lint cannot name — here a name built by
    ``bytes`` decoded with ``surrogateescape``: a ``write_text``, an
    ``os.mkdir`` and an ``os.rename`` onto such a name raise the macOS
    error ``OSError 92, Illegal byte sequence`` under Linux as APFS raises
    it there. Valid names pass the wrapper whole. Every probe aims under a
    folder that is never made (fix-hosted-15-C2-2): where the refusal is
    missing, the real call answers ENOENT (errno 2) and creates nothing, so
    a break of the refusal turns this test red (2 is not 92) and puts no
    name that is no UTF-8 on the disk."""
    bad = bytes([0x78, 0xFF]).decode("utf-8", "surrogateescape")
    absent = tmp_path / "absent"
    with pytest.raises(OSError) as raised:
        (absent / bad).write_text("fn b() {}\n", encoding="utf-8")
    assert raised.value.errno == 92, raised.value
    with pytest.raises(OSError) as raised:
        os.mkdir(absent / ("m" + bad))
    assert raised.value.errno == 92, raised.value
    spare = tmp_path / "spare.txt"
    spare.write_text("fn s() {}\n", encoding="utf-8")
    with pytest.raises(OSError) as raised:
        os.rename(spare, absent / ("r" + bad))
    assert raised.value.errno == 92, raised.value
    # nothing was made under the folder that is never made, and the source
    # of the refused rename stands as it was
    assert not absent.exists()
    assert spare.read_text(encoding="utf-8") == "fn s() {}\n"
    # a valid name creates, renames and reads as ever
    good = tmp_path / "good.rs"
    good.write_text("fn g() {}\n", encoding="utf-8")
    moved = tmp_path / "moved.rs"
    os.rename(good, moved)
    assert moved.read_text(encoding="utf-8") == "fn g() {}\n"

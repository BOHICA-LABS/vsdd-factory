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
``os.rename`` and ``os.replace`` read that way and so silent), and the
destination of ``os.rename``, ``os.replace``, ``os.symlink`` and
``os.link`` is read by its keyword ``dst`` as by its position — as the
created name of ``os.mkdir`` and ``os.open`` is read by its keyword
``path`` and that of ``os.makedirs`` by its keyword ``name``, beside the
positional one. A reader is
no creator, against the rider fix-hosted-15-C1-1 (b): ``open`` — builtin
or method — is walked only where the call spells a write mode (``w``,
``a``, ``x`` or ``+``) and ``os.open`` only where its flags name
``O_CREAT``. A mode or flags bound to a name — ``open(bad, m)`` with
``m = "w"``, ``os.open(bad, fl)`` with ``fl = os.O_CREAT |
os.O_WRONLY`` — is read as no write: the call is no finding, and the
suite-wide refusal of the test process stands behind the literal forms
there too. A name handed to a reader, to git's standard input or to a
function under test is not a finding: only the calls that create an entry
are walked, so the round's own index line — the fixture's name that
travels on git's standard input in bytes — stays silent. The lint reads
the literal forms fast; the suite-wide refusal of every in-process
spelling stands in ``next/tests/conftest.py``. Neither of the two sees
past the test process: an entry a CHILD PROCESS puts on the disk — a git
that checks a committed such name out, a ``touch``, a child interpreter,
the product's own launcher — is read by no syntax tree and wrapped by no
wrapper of the suite, and the hosted macOS legs of the workflow stay the
one measure of those.

The round's second macOS fact, a test that starts the program ``script``,
is ORCH-1067's and is not this lint's.
"""

from __future__ import annotations

import _io
import ast
import builtins
import io
import os
import stat
import subprocess
import sys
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
#: the source. ``symlink`` stood here once (the rider fix-hosted-15-C1-1
#: (c)); no branch of ``_created_name_positions`` reaches this set with it
#: — a method ``.symlink`` is no walked form, and the module-level
#: ``os.symlink`` is read by the ``os.<verb>`` branch alone — so the word
#: is dropped.
_TWO_PLACE = {"rename", "replace"}

#: The letters a call of ``open`` — builtin or method — must spell in its
#: mode for the lint to read the call as one that creates or cuts an entry.
_WRITE_MODE_LETTERS = "wax+"


def _spelled_modes(call, mode_index):
    """The mode literals a call of ``open`` spells: one positional
    argument and the ``mode`` keyword. The builtin's mode is its second
    argument (``open(path, mode)``); the method's is its first, beside the
    receiver (``handle.open(mode)``)."""
    if len(call.args) > mode_index:
        yield call.args[mode_index]
    for keyword in call.keywords:
        if keyword.arg == "mode":
            yield keyword.value


def _call_writes(call, mode_index):
    """Whether a call of ``open`` — builtin or method — spells a write
    mode (``w``, ``a``, ``x`` or ``+``): a call that spells none —
    ``open(path)`` and ``open(path, "r")`` among them — reads an entry
    that stands and creates nothing, and is no finding. A mode that is
    another name's value is read as no mode; the suite-wide refusal of
    ``next/tests/conftest.py`` stands behind the literal forms."""
    for node in _spelled_modes(call, mode_index):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return any(letter in node.value for letter in _WRITE_MODE_LETTERS)
    return False


def _flags_o_creat(call):
    """Whether the flags of a call of ``os.open`` — the second positional
    argument or the ``flags`` keyword — name ``O_CREAT`` anywhere under
    them, a union of flags among them: without the flag the call opens an
    entry that stands and creates nothing, and is no finding. A flags
    value bound to a name — ``fl = os.O_CREAT | os.O_WRONLY`` handed over
    as ``fl`` — is read as no ``O_CREAT``: the call is no finding, and the
    suite-wide refusal of ``next/tests/conftest.py`` stands behind the
    literal forms there too."""
    nodes = [call.args[1]] if len(call.args) > 1 else []
    for keyword in call.keywords:
        if keyword.arg == "flags":
            nodes.append(keyword.value)
    for node in nodes:
        for part in ast.walk(node):
            if (isinstance(part, ast.Attribute) and part.attr == "O_CREAT") or (
                isinstance(part, ast.Name) and part.id == "O_CREAT"
            ):
                return True
    return False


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
    writes, or ``None`` when the call is none of the walked forms. A
    reader is no creator: ``open`` counts only where the call spells a
    write mode and ``os.open`` only where its flags name ``O_CREAT``, and
    a destination spelled by the ``dst`` keyword
    (``os.rename(src, dst=...)``) is read with the positional one — the
    whole ``os.<verb>`` branch reads its argument by keyword too, so an
    all-keyword call (``os.rename(src=s, dst=d)``) is read as the
    positional one is: ``path`` for ``os.mkdir`` and ``os.open``,
    ``name`` for ``os.makedirs``, ``dst`` for the two-place verbs."""
    func = call.func
    if isinstance(func, ast.Attribute):
        # the module-level ``os.<verb>`` form first: ``os.mkdir(x)`` and
        # its kin are not methods of the receiver ``os``, whose own name
        # reads no argument of the call
        if (
            isinstance(func.value, ast.Name)
            and func.value.id == "os"
            and func.attr in _OS_CREATORS
        ):
            if func.attr == "open" and not _flags_o_creat(call):
                return None
            if func.attr in _OS_ONE_PLACE:
                positions = list(call.args[:1])
                positions.extend(
                    keyword.value
                    for keyword in call.keywords
                    if keyword.arg == ("name" if func.attr == "makedirs" else "path")
                )
                return (func.attr, positions) if positions else None
            positions = list(call.args[1:2])
            positions.extend(
                keyword.value for keyword in call.keywords if keyword.arg == "dst"
            )
            return (func.attr, positions) if positions else None
        if func.attr in _CREATORS:
            if func.attr == "open" and not _call_writes(call, 0):
                return None
            positions = [func.value]
            if func.attr in _TWO_PLACE and call.args:
                positions.append(call.args[0])
            return func.attr, positions
        return None
    if isinstance(func, ast.Name) and func.id == "open" and call.args:
        if not _call_writes(call, 1):
            return None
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
    ``link`` by the second — each found at its line, by the keyword the
    real call takes (``path`` for ``os.mkdir`` and ``os.open``, ``name``
    for ``os.makedirs``) as by its position."""
    sample = r'''
import os

def make(src, folder):
    os.mkdir(folder / os.fsdecode(b"x\xff"), 0o755)
    os.open(folder / os.fsdecode(b"x\xff.rs"), os.O_CREAT | os.O_WRONLY)
    os.rename(src / "made.rs", folder / os.fsdecode(b"x\xff.rs"))
    os.replace(src / "made.rs", folder / os.fsdecode(b"x\xff.rs"))

def make_by_keyword(folder):
    os.mkdir(path=folder / os.fsdecode(b"x\xff"))
    os.makedirs(name=folder / os.fsdecode(b"x\xff.d"), exist_ok=True)
    os.open(path=folder / os.fsdecode(b"x\xff.rs"), flags=os.O_CREAT | os.O_WRONLY)
'''
    findings = findings_in_source(sample)
    assert [row[1:] for row in findings] == [
        (5, "mkdir"),
        (6, "open"),
        (7, "rename"),
        (8, "replace"),
        (11, "mkdir"),
        (12, "makedirs"),
        (13, "open"),
    ], findings


def test_a_reader_is_no_creator_and_a_keyword_destination_is_found():
    """The rider fix-hosted-15-C1-1 (a) to (c): ``open`` of a default or
    read mode and ``os.open`` whose flags name no ``O_CREAT`` are no
    findings — the lint counts no reader as a creator, against its own
    docstring — while ``open`` with a write mode stays a finding, the
    destination of ``os.rename``, ``os.replace``, ``os.symlink`` and
    ``os.link`` is read by the ``dst`` keyword as by its position — the
    source spelled by its keyword ``src`` too, so the all-keyword call is
    a finding as the positional one is — and ``_TWO_PLACE`` holds no word
    no branch reaches. A mode or flags bound to a name is read as no
    write, as the module docstring says, and is no finding."""
    readers = r'''
import os

def read(folder):
    name = folder / os.fsdecode(b"x\xff.rs")
    open(name)
    open(name, "r")
    open(name, "rb")
    open(name, mode="r")
    name.open("r")
    os.open(name, os.O_RDONLY)
    os.open(name, os.O_WRONLY)
    os.open(name, flags=os.O_RDONLY)
    m = "w"
    open(name, m)
    fl = os.O_CREAT | os.O_WRONLY
    os.open(name, fl)
'''
    assert findings_in_source(readers) == []
    writers = r'''
import os

def write(folder):
    name = folder / os.fsdecode(b"x\xff.rs")
    open(name, "w")
    open(name, "x")
    open(name, mode="r+")
    name.open("ab")
    os.open(name, os.O_WRONLY | os.O_CREAT)
    os.open(name, flags=os.O_CREAT)
'''
    found = findings_in_source(writers)
    assert [row[1:] for row in found] == [
        (6, "open"),
        (7, "open"),
        (8, "open"),
        (9, "open"),
        (10, "open"),
        (11, "open"),
    ], found
    keyword_destinations = r'''
import os

def move(src, folder):
    os.rename(src, dst=folder / os.fsdecode(b"x\xff.rs"))

def swap(src, folder):
    os.replace(src, dst=folder / os.fsdecode(b"x\xff.rs"))

def tie(src, folder):
    os.symlink(src, dst=folder / os.fsdecode(b"x\xff.rs"))

def bond(src, folder):
    os.link(src, dst=folder / os.fsdecode(b"x\xff.rs"))

def move_both(src, folder):
    os.rename(src=src, dst=folder / os.fsdecode(b"x\xff.rs"))

def swap_both(src, folder):
    os.replace(src=src, dst=folder / os.fsdecode(b"x\xff.rs"))

def tie_both(src, folder):
    os.symlink(src=src, dst=folder / os.fsdecode(b"x\xff.rs"))

def bond_both(src, folder):
    os.link(src=src, dst=folder / os.fsdecode(b"x\xff.rs"))
'''
    found = findings_in_source(keyword_destinations)
    assert [row[1:] for row in found] == [
        (5, "rename"),
        (8, "replace"),
        (11, "symlink"),
        (14, "link"),
        (17, "rename"),
        (20, "replace"),
        (23, "symlink"),
        (26, "link"),
    ], found
    assert "symlink" not in _TWO_PLACE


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


def _non_utf8(tag):
    """A name that is no UTF-8, built from ``bytes`` decoded with
    ``surrogateescape`` behind one ordinary letter of the ``tag``: a form
    the AST lint of this file does not walk, because such a name never
    stands on a disk -- every probe of the refusal's tests aims where the
    real call creates nothing (fix-hosted-15-C2-2)."""
    return tag + bytes([0x78, 0xFF]).decode("utf-8", "surrogateescape")


def test_the_keyword_spellings_answer_as_the_real_call(tmp_path):
    """The wrappers of the suite-wide refusal take the parameter names the
    real calls take: ``os.makedirs(name=...)``, ``os.symlink(src=, dst=)``,
    ``os.symlink(x, dst=)``, ``os.link(src=, dst=)`` and ``os.link(x,
    dst=)`` answer with ordinary names as the real calls answer -- the
    folder and the links stand (ORCH-1173: on the base each of the five
    spellings raises TypeError, the wrapper having named its parameters
    ``path``, ``target`` and ``link_path``)."""
    made = tmp_path / "made" / "nested"
    os.makedirs(name=str(made))
    assert made.is_dir()
    source = tmp_path / "source.txt"
    source.write_text("fn s() {}\n", encoding="utf-8")
    soft_both = tmp_path / "soft-both.lnk"
    os.symlink(src=source.name, dst=str(soft_both))
    assert soft_both.is_symlink()
    assert os.readlink(soft_both) == source.name
    soft_dst = tmp_path / "soft-dst.lnk"
    os.symlink(source.name, dst=str(soft_dst))
    assert soft_dst.is_symlink()
    assert os.readlink(soft_dst) == source.name
    hard_both = tmp_path / "hard-both.lnk"
    os.link(src=str(source), dst=str(hard_both))
    assert hard_both.is_file()
    assert hard_both.stat().st_nlink == 2
    hard_dst = tmp_path / "hard-dst.lnk"
    os.link(str(source), dst=str(hard_dst))
    assert hard_dst.is_file()
    assert hard_dst.stat().st_nlink == 3


def test_the_refusal_answers_every_wrapped_call(tmp_path):
    """Every one of the thirteen calls the suite-wide refusal wraps, spelled
    as the real call spells it, answers ``OSError 92`` for a name that is no
    UTF-8 and makes nothing: ``builtins.open``, ``io.open`` and ``_io.open``
    in the write modes ``w``, ``a``, ``x`` and ``r+``, ``io.FileIO`` in a
    write mode, ``os.open`` with ``O_CREAT``, ``os.mkdir``, ``os.makedirs``
    under a regular file (it makes the folders above the name, so its probe
    stands where nothing can be made, fix-hosted-15-C2-2), ``os.rename``,
    ``os.replace``, ``os.symlink``, ``os.link``, ``os.mkfifo`` and
    ``os.mknod`` onto the new name; ``Path.write_text`` and ``Path.touch``
    ride ``open`` and ``os.open`` and are played beside them. Every probe
    aims under a folder that is never made: where the refusal is missing the
    real call answers ENOENT (errno 2) and creates nothing, so a break of
    the refusal turns this test red and puts no name that is no UTF-8 on the
    disk (ORCH-1174)."""
    absent = tmp_path / "absent"
    source = tmp_path / "source.txt"
    source.write_text("fn s() {}\n", encoding="utf-8")
    spare = tmp_path / "spare.txt"
    spare.write_text("fn r() {}\n", encoding="utf-8")
    swapped = tmp_path / "swapped.txt"
    swapped.write_text("fn p() {}\n", encoding="utf-8")
    wall = tmp_path / "wall.txt"
    wall.write_text("fn m() {}\n", encoding="utf-8")
    before = sorted(path.name for path in tmp_path.iterdir())
    for mode in ("w", "a", "x", "r+"):
        with pytest.raises(OSError) as raised:
            builtins.open(absent / _non_utf8(mode), mode)
        assert raised.value.errno == 92, raised.value
        with pytest.raises(OSError) as raised:
            io.open(absent / _non_utf8("io-" + mode), mode)
        assert raised.value.errno == 92, raised.value
    with pytest.raises(OSError) as raised:
        os.open(absent / _non_utf8("o"), os.O_WRONLY | os.O_CREAT)
    assert raised.value.errno == 92, raised.value
    with pytest.raises(OSError) as raised:
        io.FileIO(absent / _non_utf8("f"), "w")
    assert raised.value.errno == 92, raised.value
    with pytest.raises(OSError) as raised:
        _io.open(absent / _non_utf8("u"), "w")
    assert raised.value.errno == 92, raised.value
    with pytest.raises(OSError) as raised:
        os.mkfifo(absent / _non_utf8("k"))
    assert raised.value.errno == 92, raised.value
    with pytest.raises(OSError) as raised:
        os.mknod(absent / _non_utf8("n"))
    assert raised.value.errno == 92, raised.value
    with pytest.raises(OSError) as raised:
        os.mkdir(absent / _non_utf8("d"))
    assert raised.value.errno == 92, raised.value
    with pytest.raises(OSError) as raised:
        os.makedirs(wall / _non_utf8("m"))
    assert raised.value.errno == 92, raised.value
    with pytest.raises(OSError) as raised:
        os.rename(spare, absent / _non_utf8("r"))
    assert raised.value.errno == 92, raised.value
    with pytest.raises(OSError) as raised:
        os.replace(swapped, absent / _non_utf8("p"))
    assert raised.value.errno == 92, raised.value
    with pytest.raises(OSError) as raised:
        os.symlink(source.name, absent / _non_utf8("l"))
    assert raised.value.errno == 92, raised.value
    with pytest.raises(OSError) as raised:
        os.link(source, absent / _non_utf8("h"))
    assert raised.value.errno == 92, raised.value
    with pytest.raises(OSError) as raised:
        (absent / _non_utf8("w")).write_text("fn w() {}\n", encoding="utf-8")
    assert raised.value.errno == 92, raised.value
    with pytest.raises(OSError) as raised:
        (absent / _non_utf8("t")).touch()
    assert raised.value.errno == 92, raised.value
    # nothing was made: the folder that is never made is still not there,
    # the wall is still a file, and the sources of the renames and links
    # stand as they were
    assert not absent.exists()
    assert sorted(path.name for path in tmp_path.iterdir()) == before
    assert wall.is_file()
    assert spare.read_text(encoding="utf-8") == "fn r() {}\n"
    assert source.stat().st_nlink == 1


def test_the_refused_name_is_found_under_every_spelling(tmp_path):
    """The refusal finds the name that is no UTF-8 under every spelling the
    real call takes -- the clause of ORCH-1173 (a) the confirmation's
    finding co-final-product-212-C1-1 held open. The five keyword spellings
    the base's wrappers answered with a TypeError for an ordinary name --
    ``os.makedirs(name=)``, ``os.symlink(src=, dst=)``, ``os.symlink(x,
    dst=)``, ``os.link(src=, dst=)`` and ``os.link(x, dst=)`` -- refuse such
    a name with ``OSError 92`` as the positional spelling does, and the
    keyword spellings of the other wrapped calls stand beside them at no
    cost. Every probe aims as the safety rule (S1) says, under the folder
    that is never made and for ``os.makedirs`` under a regular file, so no
    break of the refusal can put such a name on the disk. A wrapper that
    refuses by position alone (the break rows
    fw15-symlink-refuses-by-position and fw15-link-refuses-by-position)
    lets the keyword spelling through to the real call, which answers
    ENOENT (errno 2) and turns this test red."""
    absent = tmp_path / "absent"
    source = tmp_path / "source.txt"
    source.write_text("fn s() {}\n", encoding="utf-8")
    spare = tmp_path / "spare.txt"
    spare.write_text("fn r() {}\n", encoding="utf-8")
    swapped = tmp_path / "swapped.txt"
    swapped.write_text("fn p() {}\n", encoding="utf-8")
    wall = tmp_path / "wall.txt"
    wall.write_text("fn m() {}\n", encoding="utf-8")
    before = sorted(path.name for path in tmp_path.iterdir())
    with pytest.raises(OSError) as raised:
        os.makedirs(name=wall / _non_utf8("mk"))
    assert raised.value.errno == 92, raised.value
    with pytest.raises(OSError) as raised:
        os.symlink(src=source.name, dst=absent / _non_utf8("l1"))
    assert raised.value.errno == 92, raised.value
    with pytest.raises(OSError) as raised:
        os.symlink(source.name, dst=absent / _non_utf8("l2"))
    assert raised.value.errno == 92, raised.value
    with pytest.raises(OSError) as raised:
        os.link(src=source, dst=absent / _non_utf8("h1"))
    assert raised.value.errno == 92, raised.value
    with pytest.raises(OSError) as raised:
        os.link(source, dst=absent / _non_utf8("h2"))
    assert raised.value.errno == 92, raised.value
    with pytest.raises(OSError) as raised:
        builtins.open(file=absent / _non_utf8("bw"), mode="w")
    assert raised.value.errno == 92, raised.value
    with pytest.raises(OSError) as raised:
        io.open(file=absent / _non_utf8("iw"), mode="w")
    assert raised.value.errno == 92, raised.value
    with pytest.raises(OSError) as raised:
        os.open(path=absent / _non_utf8("o"), flags=os.O_WRONLY | os.O_CREAT)
    assert raised.value.errno == 92, raised.value
    with pytest.raises(OSError) as raised:
        os.mkdir(path=absent / _non_utf8("d"))
    assert raised.value.errno == 92, raised.value
    with pytest.raises(OSError) as raised:
        os.rename(src=spare, dst=absent / _non_utf8("r"))
    assert raised.value.errno == 92, raised.value
    with pytest.raises(OSError) as raised:
        os.replace(src=swapped, dst=absent / _non_utf8("p"))
    assert raised.value.errno == 92, raised.value
    with pytest.raises(OSError) as raised:
        io.FileIO(file=absent / _non_utf8("kf"), mode="w")
    assert raised.value.errno == 92, raised.value
    with pytest.raises(OSError) as raised:
        _io.open(file=absent / _non_utf8("ku"), mode="w")
    assert raised.value.errno == 92, raised.value
    with pytest.raises(OSError) as raised:
        os.mkfifo(path=absent / _non_utf8("kk"))
    assert raised.value.errno == 92, raised.value
    with pytest.raises(OSError) as raised:
        os.mknod(path=absent / _non_utf8("kn"))
    assert raised.value.errno == 92, raised.value
    # nothing was made: the folder that is never made is still not there,
    # the wall is still a file, and the sources of the renames and links
    # stand as they were
    assert not absent.exists()
    assert sorted(path.name for path in tmp_path.iterdir()) == before
    assert wall.is_file()
    assert spare.read_text(encoding="utf-8") == "fn r() {}\n"
    assert source.stat().st_nlink == 1


def test_every_wrapped_call_passes_a_valid_name(tmp_path):
    """A valid name creates, renames, links and reads as ever, for each of
    the thirteen wrapped calls, and a name that is no UTF-8 handed to a
    reader is passed on: the real call answers ENOENT under the folder that
    is never made (ORCH-1174). The ``os.mknod`` probe asks for a FIFO: a
    plain ``os.mknod(name)`` stands for mode ``0o600``, a regular file,
    which only a privileged call may create on macOS (EPERM) — a FIFO is
    the one node an unprivileged ``mknod`` may make on both kernels, so
    this probe travels; its macOS answer can be measured on a Mac alone."""
    absent = tmp_path / "absent"
    written = tmp_path / "written.txt"
    with builtins.open(written, "w") as handle:
        handle.write("fn b() {}\n")
    through_io = tmp_path / "io.txt"
    with io.open(through_io, "w") as handle:
        handle.write("fn i() {}\n")
    assert through_io.read_text(encoding="utf-8") == "fn i() {}\n"
    made = tmp_path / "made.dir"
    os.mkdir(made)
    nested = tmp_path / "nesting" / "nested"
    os.makedirs(nested)
    descriptor = os.open(tmp_path / "os-opened.txt", os.O_WRONLY | os.O_CREAT)
    os.close(descriptor)
    source = tmp_path / "source.txt"
    source.write_text("fn s() {}\n", encoding="utf-8")
    moved = tmp_path / "moved.txt"
    os.rename(source, moved)
    replaced = tmp_path / "replaced.txt"
    os.replace(moved, replaced)
    soft = tmp_path / "soft.lnk"
    os.symlink(replaced.name, soft)
    hard = tmp_path / "hard.lnk"
    os.link(replaced, hard)
    ridden = tmp_path / "ridden.txt"
    ridden.write_text("fn w() {}\n", encoding="utf-8")
    touched = tmp_path / "touched.txt"
    touched.touch()
    by_fileio = tmp_path / "fileio.txt"
    fileio_handle = io.FileIO(by_fileio, "w")
    fileio_handle.write(b"fn F() {}\n")
    fileio_handle.close()
    by_module_open = tmp_path / "underscore-open.txt"
    module_open = _io.open(by_module_open, "w")
    module_open.write("fn U() {}\n")
    module_open.close()
    piped = tmp_path / "pipe.fifo"
    os.mkfifo(piped)
    noded = tmp_path / "node.bin"
    os.mknod(noded, 0o600 | stat.S_IFIFO)
    assert written.read_text(encoding="utf-8") == "fn b() {}\n"
    assert by_fileio.read_text(encoding="utf-8") == "fn F() {}\n"
    assert by_module_open.read_text(encoding="utf-8") == "fn U() {}\n"
    assert piped.exists() and not piped.is_file()
    assert stat.S_ISFIFO(noded.stat().st_mode)
    assert replaced.read_text(encoding="utf-8") == "fn s() {}\n"
    assert soft.is_symlink()
    assert os.readlink(soft) == replaced.name
    assert hard.is_file()
    assert hard.stat().st_nlink == 2
    assert touched.is_file()
    # readers are passed on: the real call answers ENOENT, errno 2
    with pytest.raises(OSError) as raised:
        builtins.open(absent / _non_utf8("read"), "r")
    assert raised.value.errno == 2, raised.value
    with pytest.raises(OSError) as raised:
        io.open(absent / _non_utf8("io-read"), "r")
    assert raised.value.errno == 2, raised.value
    with pytest.raises(OSError) as raised:
        os.open(absent / _non_utf8("flag"), os.O_RDONLY)
    assert raised.value.errno == 2, raised.value
    assert not absent.exists()


def test_a_bad_middle_part_travels_as_it_stands(tmp_path):
    """A path whose MIDDLE part is no UTF-8 and whose last name is ordinary
    is passed as it stands: the refusal reads the last name of a path only,
    so the call answers as the real call answers -- under the folder that is
    never made, ENOENT (errno 2). Measured for ORCH-1174: a wrapper that
    reads the whole path answers 92 here instead, which is the red of the
    row fw15-whole-path-decoded."""
    probe = tmp_path / "absent" / _non_utf8("mid") / "ordinary.rs"
    with pytest.raises(OSError) as raised:
        builtins.open(probe, "w")
    assert raised.value.errno == 2, raised.value
    with pytest.raises(OSError) as raised:
        os.mkdir(tmp_path / "absent" / _non_utf8("other") / "leaf.rs")
    assert raised.value.errno == 2, raised.value
    assert not (tmp_path / "absent").exists()


def test_an_io_open_wrapper_laid_before_the_install_is_kept(tmp_path):
    """A wrapper of ``io.open`` alone, laid before the install, is still
    reached after it: each of the two names is wrapped over what THAT name
    held at the install, and restore puts back into each name what it
    held — ``_io.open``, ``io.FileIO``, ``os.mkfifo`` and ``os.mknod``
    asserted the objects they held before the install, so a restore line
    dropped in conftest turns this test red. Measured in a child
    interpreter, the install called by hand on the function -- never by
    wrapping open for the suite's own process (ORCH-1173)."""
    script = (
        "import _io, builtins, importlib.util, io, os, sys\n"
        "conf, work, site = sys.argv[1], sys.argv[2], sys.argv[3]\n"
        "sys.path.insert(0, site)\n"
        "spec = importlib.util.spec_from_file_location('conftest_under_test', conf)\n"
        "module = importlib.util.module_from_spec(spec)\n"
        "spec.loader.exec_module(module)\n"
        "held = io.open\n"
        "underscore_open_before = _io.open\n"
        "fileio_before = io.FileIO\n"
        "mkfifo_before = os.mkfifo\n"
        "mknod_before = os.mknod\n"
        "seen = []\n"
        "def laid_before(file, *args, **kwargs):\n"
        "    seen.append(str(file))\n"
        "    return held(file, *args, **kwargs)\n"
        "io.open = laid_before\n"
        "restore = module._install_non_utf8_name_refusal()\n"
        "io.open(os.path.join(work, 'probe.txt'), 'w').close()\n"
        "builtins.open(os.path.join(work, 'plain.txt'), 'w').close()\n"
        "assert len(seen) == 1, seen\n"
        "restore()\n"
        "assert io.open is laid_before, 'restore lost the laid wrapper'\n"
        "assert _io.open is underscore_open_before, 'restore lost _io.open'\n"
        "assert io.FileIO is fileio_before, 'restore lost io.FileIO'\n"
        "assert os.mkfifo is mkfifo_before, 'restore lost os.mkfifo'\n"
        "assert os.mknod is mknod_before, 'restore lost os.mknod'\n"
        "print('REACHED', len(seen))\n"
    )
    site = str(Path(pytest.__file__).resolve().parent.parent)
    done = subprocess.run(
        [sys.executable, "-B", "-I", "-c", script,
         str(NEXT / "tests" / "conftest.py"), str(tmp_path), site],
        capture_output=True, text=True, check=False,
        env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
    )
    assert done.returncode == 0, done.stderr
    assert "REACHED 1" in done.stdout, done.stdout

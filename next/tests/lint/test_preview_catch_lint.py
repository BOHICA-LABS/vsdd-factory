"""Every catch of the preview app names the codes it handles.

Plan ``preview.md`` 3.2 "Errors": neither program of the app has a
catch-all; a ``try`` names the codes it handles, and anything else ends the
process with Node's trace and exit 1. This lint reads every ``catch``
clause of ``app/**/*.mjs`` and holds each one to that promise, so a
rethrow cannot decay back into a silent catch-all unnoticed
(WR-preview-13).

Every ``try`` keyword is examined, a nested one included: the walker visits
each occurrence of the keyword once, so a ``try`` inside another ``try``'s
or ``catch``'s body is a clause of its own.

A bound catch passes when it rethrows its error — ``throw <binding>`` — or
when its answer carries the code: ``${<binding>.code`` interpolated, or
``<binding>.code ??`` falling back, inside a ``return`` expression or a
``refused(`` / ``failed(`` call of the catch body. The ``return`` is read
as a top-level statement of the catch body — one that ends at a ``;`` or
at a newline at depth 0 — and counts only when neither it nor the rest of
its statement sits inside a nested function or arrow; a reference anywhere
else — a log line, a condition — with the error swallowed fails
(widen-preview-r3-C1-2), as does a reference only in a condition. The
carry is read over the return's own statement: from the keyword to the
first ``;`` or newline at the keyword's depth, or to the closer that ends
its block, so a log line that follows a braced ``if`` on the same line is
not the answer (widen-preview-r3-C2-1). A bound
catch also passes when its ``try`` body is exactly one statement whose
only call is one of the listed calls that cannot raise a file-system fault
(a URI decode, a JSON round trip, a socket write or destroy, killing the
child, one http request, the frame decoder's own verdicts) — the mere
presence of such a call among file-system calls and other statements
licenses nothing (widen-preview-r3-C2-1). A bare catch can neither
rethrow nor answer, so its ``try`` body is judged by the names of the
calls it holds: it passes only when one of them cannot raise a
file-system fault and none of them can — a call of ``fs``, a name bound
by an import of ``node:fs``, ``node:fs/promises``, ``fs`` or
``fs/promises``, met as the binding or as the binding's member, or an
app function whose body names one — and every other body is flagged
(fix-preview-C2-1). The app's functions are read through every way a
name is bound — a ``function`` declaration or named expression, an arrow
or a ``function`` expression bound by ``const``, ``let``, ``var`` or by
a property, and a method shorthand — with every body of a name kept; and
the body may hold no call opener no name match sits on — one after
``?.``, ``)``, ``]`` or a non-keyword word: an optional, computed or
comma'd call, or a tagged template (fix-preview-C2-1). Still open, said
here where the rule is stated: a call whose name the app binds nowhere
rides beside a listed one, for the app's own bodies are all the lint
reads (measured at base df1669a3, 2026-12-02). Pure stdlib: no Node
here (CI's ``static`` job lacks it).
"""

from __future__ import annotations

import re
from pathlib import Path

NEXT = Path(__file__).resolve().parents[2]
APP = NEXT / "plugins" / "vsdd-factory" / "skills" / "preview" / "app"

# Calls whose failures are not file-system faults.
NON_FS_CALLS = (
    "decodeURIComponent(",
    "JSON.parse(",
    "JSON.stringify(",
    "socket.write(",
    "socket.destroy(",
    "child.kill(",
    "http.request(",
    "decodeFrame(",
)

WORD = re.compile(r"[A-Za-z0-9_$]+")

WORD_TAIL = re.compile(r"[A-Za-z0-9_$]+$")

RETURN = re.compile(r"\breturn\b")

CALL_SITE = re.compile(r"([A-Za-z_$][A-Za-z0-9_$.]*)\s*\(")

# Words a statement may hold before its one call without being a call.
KEYWORDS = frozenset({"if", "for", "while", "switch", "catch", "function", "return", "typeof", "new", "do"})

NON_FS_NAMES = frozenset(call[:-1] for call in NON_FS_CALLS)

# The closed set of heads after which a ``{`` is the statement's own
# block: nothing, or ``;`` ``{`` ``}`` ``:`` before it; else, do, try,
# finally, or the bare ``catch`` of a catch with no binding; or a ``)``
# whose matching ``(`` follows a head of OWN_BLOCK_HEADS. Every other
# ``{`` — a function's, an arrow's, a generator's, a method's under any
# key, a class body, an object literal — is nested
# (widen-preview-r3-C2-1, fix-preview-r2-C1-1).
OWN_BLOCK_WORDS = frozenset({"else", "do", "try", "finally", "catch"})

# The words whose ``(...)`` may head the statement's own block; ``for
# await`` is read as its two words (widen-preview-r3-C2-1).
OWN_BLOCK_HEADS = frozenset({"if", "for", "while", "switch", "catch", "with"})

TAIL_WORD = re.compile(r"[A-Za-z0-9_$]+$")

# An import of node:fs, node:fs/promises, fs or fs/promises: every name it
# binds is file-touching the way a ``fs.<x>`` call is (fix-preview-C2-1).
FS_IMPORT = re.compile(
    r"""\bimport\s+(?:(?P<default>\w+)\s*(?:,\s*)?)?(?:\{(?P<named>[^}]*)\}\s*)?(?:\*\s*as\s+(?P<star>\w+)\s*)?from\s*['"](?:node:)?fs(?:/promises)?['"]"""
)

# The app's own ``function <name>(`` declarations and named expressions,
# whose bodies the file-touching fixpoint of the bare rule reads
# (fix-preview-C2-1).
FUNCTION_HEAD = re.compile(r"\bfunction\s+([A-Za-z_$][A-Za-z0-9_$]*)")

# A name bound to an arrow or a ``function`` expression by ``const``,
# ``let`` or ``var`` (fix-preview-C2-1).
BOUND_HEAD = re.compile(r"\b(?:const|let|var)\s+([A-Za-z_$][A-Za-z0-9_$]*)\s*=\s*")

# A name bound to a body by a property — an object key or a member
# assignment (fix-preview-C2-1).
PROPERTY_HEAD = re.compile(r"\b([A-Za-z_$][A-Za-z0-9_$]*)\s*[:=]\s*")

# A method shorthand — ``name(``, whose block follows its parameters
# (fix-preview-C2-1).
METHOD_HEAD = re.compile(r"\b([A-Za-z_$][A-Za-z0-9_$]*)\s*\(")

# The heads _file_touchers reads: every way the app binds a body to a
# name (fix-preview-C2-1).
DEFINITION_HEADS = (FUNCTION_HEAD, BOUND_HEAD, PROPERTY_HEAD, METHOD_HEAD)


def _mask(code: str) -> str:
    """The source with comments and string/template contents blanked to
    spaces, same length, newlines kept — only structure left."""
    out = list(code)
    length = len(code)

    def blank(index: int) -> None:
        if out[index] != "\n":
            out[index] = " "

    def span_quoted(i: int, quote: str) -> int:
        j = i + 1
        while j < length and code[j] != quote:
            if code[j] == "\\":
                blank(j)
                j += 1
                if j < length:
                    blank(j)
                    j += 1
            else:
                blank(j)
                j += 1
        return j + 1

    def span_template(i: int) -> int:
        j = i + 1
        while j < length:
            char = code[j]
            if char == "\\":
                blank(j)
                if j + 1 < length:
                    blank(j + 1)
                j += 2
            elif char == "`":
                return j + 1
            elif char == "$" and j + 1 < length and code[j + 1] == "{":
                depth = 0
                j += 1
                while j < length:
                    inner = code[j]
                    if inner == "{":
                        depth += 1
                        j += 1
                    elif inner == "}":
                        depth -= 1
                        j += 1
                        if depth == 0:
                            break
                    elif inner in ('"', "'"):
                        j = span_quoted(j, inner)
                    elif inner == "`":
                        j = span_template(j)
                    elif inner == "/" and code[j + 1 : j + 2] == "/":
                        end = code.find("\n", j)
                        for k in range(j, end if end != -1 else length):
                            blank(k)
                        j = end if end != -1 else length
                    elif inner == "/" and code[j + 1 : j + 2] == "*":
                        end = code.find("*/", j)
                        stop = end + 2 if end != -1 else length
                        for k in range(j, stop):
                            blank(k)
                        j = stop
                    else:
                        j += 1
            else:
                blank(j)
                j += 1
        return j

    i = 0
    while i < length:
        char = code[i]
        if char == "/" and code[i + 1 : i + 2] == "/":
            end = code.find("\n", i)
            stop = end if end != -1 else length
            for k in range(i, stop):
                blank(k)
            i = stop
        elif char == "/" and code[i + 1 : i + 2] == "*":
            end = code.find("*/", i)
            stop = end + 2 if end != -1 else length
            for k in range(i, stop):
                blank(k)
            i = stop
        elif char in ('"', "'"):
            i = span_quoted(i, char)
        elif char == "`":
            i = span_template(i)
        else:
            i += 1
    return "".join(out)


def _skip_ws(masked: str, i: int) -> int:
    while i < len(masked) and masked[i] in " \t\r\n":
        i += 1
    return i


def _balanced(masked: str, i: int, opening: str, closing: str) -> int:
    depth = 0
    while i < len(masked):
        char = masked[i]
        if char == opening:
            depth += 1
        elif char == closing:
            depth -= 1
            if depth == 0:
                return i
        i += 1
    raise AssertionError("unbalanced source under the catcher lint")


def _clauses(masked: str, line_of):
    """The try/catch pairs of masked source: (line, binding, body, try_body).

    Every ``try`` keyword is visited once, so a ``try`` nested inside
    another's ``try`` or ``catch`` body is collected too (WR-preview-13)."""
    clauses = []
    for found in re.finditer(r"\btry\b", masked):
        try_at = found.start()
        i = _skip_ws(masked, found.end())
        if i >= len(masked) or masked[i] != "{":
            continue
        try_end = _balanced(masked, i, "{", "}")

        j = _skip_ws(masked, try_end + 1)
        word = WORD.match(masked, j) if j < len(masked) else None
        if word is None or word.group() != "catch":
            continue  # a try without catch: not our subject
        k = _skip_ws(masked, word.end())
        binding = None
        if k < len(masked) and masked[k] == "(":
            close = _balanced(masked, k, "(", ")")
            binding = masked[k + 1 : close].strip() or None
            k = _skip_ws(masked, close + 1)
        if k >= len(masked) or masked[k] != "{":
            raise AssertionError(f"catch without a block at line {line_of(try_at)}")
        body_end = _balanced(masked, k, "{", "}")
        clauses.append(
            {
                "line": line_of(word.start()),
                "binding": binding,
                "body": masked[k : body_end + 1],
                "try_body": masked[i : try_end + 1],
            }
        )
    return clauses


def _statements(body: str) -> list[str]:
    """The top-level statements of a catch or try body with its outer
    braces: each ends at a ``;`` or at a newline at depth 0 — the app's
    semicolons are optional — and nothing inside a nested block, function
    or arrow is a statement of the body's own (widen-preview-r3-C2-1)."""
    inner = body[1:-1] if body.startswith("{") and body.endswith("}") else body
    found = []
    start = None
    depth = 0
    for i, char in enumerate(inner):
        if char in "([{":
            depth += 1
        elif char in ")]}":
            depth -= 1
        elif depth == 0:
            if start is None:
                start = i
            if char == ";" or char == "\n":
                statement = inner[start:i]
                if statement.strip():
                    found.append(statement)
                start = None
    if start is not None and inner[start:].strip():
        found.append(inner[start:])
    return found


def _opens_own_block(before: str) -> bool:
    """Whether a ``{`` whose preceding text is ``before`` opens the
    statement's own block, decided by the closed set of block heads:
    nothing, or ``;`` ``{`` ``}`` ``:`` before it; ``else``, ``do``,
    ``try``, ``finally`` or a bare ``catch``; or a ``)`` whose matching
    ``(`` follows ``if``, ``for``, ``for await``, ``while``, ``switch``,
    ``catch`` or ``with``. Every other ``{`` — a function's, an arrow's,
    a generator's, a method's under any key, a class body, an object
    literal — is nested (widen-preview-r3-C2-1, fix-preview-r2-C1-1)."""
    before = before.rstrip()
    if not before:
        return True
    if before[-1] in ";{}:":
        return True
    if not before.endswith(")"):
        tail = TAIL_WORD.search(before)
        return tail is not None and tail.group() in OWN_BLOCK_WORDS
    depth = 0
    opening = -1
    for i in range(len(before) - 1, -1, -1):
        char = before[i]
        if char == ")":
            depth += 1
        elif char == "(":
            depth -= 1
            if depth == 0:
                opening = i
                break
    if opening < 0:
        return False
    head_area = before[:opening].rstrip()
    head = TAIL_WORD.search(head_area)
    if head is None:
        return False
    if head.group() in OWN_BLOCK_HEADS:
        return True
    if head.group() == "await":
        ahead = TAIL_WORD.search(head_area[: head.start()].rstrip())
        return ahead is not None and ahead.group() == "for"
    return False


def _returns(statement: str) -> list[int]:
    """Where ``return`` stands in a top-level statement outside a nested
    function or arrow: the block of a block head — ``if``'s, ``else``'s, a
    ``for await``'s — is the statement's own, a function's, arrow's,
    generator's, method's or literal's is not
    (widen-preview-r3-C2-1)."""
    found = []
    stack = []  # one entry per opener: True for a nested function or arrow body
    i = 0
    length = len(statement)
    while i < length:
        char = statement[i]
        if char in "([{":
            before = statement[:i].rstrip()
            stack.append(char == "{" and not _opens_own_block(before))
            i += 1
        elif char in ")]}":
            if stack:
                stack.pop()
            i += 1
        else:
            hit = RETURN.match(statement, i)
            if hit is not None and not any(stack):
                found.append(i)
                i = hit.end()
            else:
                i += 1
    return found


def _own_statement(statement: str, at: int) -> str:
    """The return's own statement: from the keyword at ``at`` to the first
    ``;`` or newline at the keyword's depth, or to the closer that ends
    its block — never the rest of the top-level statement, so a log line
    that follows a braced ``if`` on the line is not part of the return's
    answer (widen-preview-r3-C2-1)."""
    depth = 0
    for char in statement[:at]:
        if char in "([{":
            depth += 1
        elif char in ")]}":
            depth -= 1
    own = depth
    for i in range(at, len(statement)):
        char = statement[i]
        if char in "([{":
            depth += 1
        elif char in ")]}":
            if depth == own:
                return statement[at:i]  # the closer that ends its block
            depth -= 1
        elif char in ";\n" and depth == own:
            return statement[at:i]
    return statement[at:]


def _answered(body: str, binding: str) -> bool:
    """Whether the catch's answer carries the code: ``${<binding>.code``
    interpolated — or ``<binding>.code ??`` falling back — inside a
    ``return`` expression or a ``refused(`` / ``failed(`` call of the
    body. The ``return`` is one of the body's top-level statements, and
    the carry is read over the return's own statement, from the keyword to
    its end: a log line after a braced ``if``, or a return inside a nested
    function or arrow, is not the answer
    (widen-preview-r3-C1-2, widen-preview-r3-C2-1)."""
    needles = (f"${{{binding}.code", f"{binding}.code ??")

    def carries(chunk: str) -> bool:
        return any(needle in chunk for needle in needles)

    for statement in _statements(body):
        for at in _returns(statement):
            if carries(_own_statement(statement, at)):
                return True
    for hit in re.finditer(r"\b(?:refused|failed)\s*\(", body):
        opening = hit.end() - 1
        try:
            close = _balanced(body, opening, "(", ")")
        except AssertionError:
            continue
        if carries(body[opening : close + 1]):
            return True
    return False


def _calls(text: str) -> set[str]:
    """The names a masked text calls, to the last dot — ``fs.writeFileSync``
    for a ``fs.writeFileSync(`` site. A keyword head — ``if (``, ``new (``,
    ``function (`` — names no call."""
    return {match.group(1) for match in CALL_SITE.finditer(text) if match.group(1) not in KEYWORDS}


def _non_fs_call(name: str) -> bool:
    """Whether ``name`` is one of NON_FS_NAMES, named to the last dot."""
    return any(name == entry or name.endswith(f".{entry}") for entry in NON_FS_NAMES)


def _fs_bindings(source: str) -> set[str]:
    """The names one module's import of ``node:fs`` or
    ``node:fs/promises`` binds — default, named and star alike
    (fix-preview-C2-1)."""
    bound = set()
    for hit in FS_IMPORT.finditer(source):
        if hit.group("default"):
            bound.add(hit.group("default"))
        if hit.group("star"):
            bound.add(hit.group("star"))
        if hit.group("named"):
            for part in hit.group("named").split(","):
                words = part.split()
                if words:
                    bound.add(words[-1])
    return bound


def _bound_body(masked: str, i: int) -> str:
    """The body a definition head leaves at ``i``: over ``async``, the
    ``function`` keyword and an inner name, the parameter list and the
    arrow, to the braced block — or, for an expression arrow, to the
    first ``;`` or newline at depth 0."""
    length = len(masked)
    while True:
        i = _skip_ws(masked, i)
        if i >= length:
            return ""
        if masked[i : i + 2] == "=>":
            i += 2
            continue
        char = masked[i]
        if char == "(":
            try:
                i = _balanced(masked, i, "(", ")") + 1
                continue
            except AssertionError:
                return ""
        if char == "{":
            try:
                end = _balanced(masked, i, "{", "}")
            except AssertionError:
                return ""
            return masked[i : end + 1]
        hit = WORD.match(masked, i)
        if hit is None:
            return ""
        stop = _skip_ws(masked, hit.end())
        after = masked[stop : stop + 2]
        if hit.group() in ("async", "function") or after == "=>" or after[:1] == "(":
            i = hit.end()
            continue
        depth = 0
        end = i
        while end < length:
            char = masked[end]
            if char in "([{":
                depth += 1
            elif char in ")]}":
                if depth == 0:
                    break
                depth -= 1
            elif char in ";\n" and depth == 0:
                break
            end += 1
        return masked[i:end]


def _file_touchers(masked_files: list[str], fs_bound: set[str]) -> set[str]:
    """The app functions whose bodies name a file-touching call: a fixpoint
    over every way the app binds a body to a name (fix-preview-C2-1). Each
    head of DEFINITION_HEADS contributes — a ``function`` declaration or
    named expression, a ``const``/``let``/``var`` binding or a property
    holding an arrow or a ``function`` expression, and a method shorthand —
    every body bound to a name is kept, and the name touches files when any
    of them does, so a helper the app binds in any other spelling is read
    as its ``function`` spellings are. A function whose body names ``fs``,
    an fs binding or a file-touching function joins the set, and so, by
    another turn, do the functions that call it."""
    bodies: dict[str, list[str]] = {}
    for masked in masked_files:
        for head in DEFINITION_HEADS:
            for hit in head.finditer(masked):
                name = hit.group(1)
                if name in KEYWORDS:
                    continue
                text = _bound_body(masked, hit.end())
                if text:
                    bodies.setdefault(name, []).append(text)
    touching = set()
    grew = True
    while grew:
        grew = False
        for name, texts in bodies.items():
            if name in touching:
                continue
            if any(_touches_files(_calls(text), fs_bound, touching) for text in texts):
                touching.add(name)
                grew = True
    return touching


def _touches_files(names: set[str], fs_bound: set[str], touchers: set[str]) -> bool:
    """Whether one of the call names can raise a file-system fault: a
    member call of ``fs``, a name an import of ``node:fs``,
    ``node:fs/promises``, ``fs`` or ``fs/promises`` binds — as the binding
    or as the binding's member — or a file-touching function of the app
    (fix-preview-C2-1)."""
    for name in names:
        if name == "fs" or name.startswith("fs."):
            return True
        for bound in fs_bound | touchers:
            if name == bound or name.startswith(f"{bound}.") or name.endswith(f".{bound}"):
                return True
    return False


WORD_TAIL = re.compile(r"[A-Za-z0-9_$]+$")


def _unnamed_calls(text: str) -> int:
    """The call openers no CALL_SITE match names: a ``(`` or a backtick
    that follows ``?.``, ``)``, ``]`` or a non-keyword word — an optional
    or computed call, a comma'd reference, a tagged template — is a call
    the bare rule reads even though it names nothing
    (fix-preview-C2-1)."""
    named = {match.end() - 1 for match in CALL_SITE.finditer(text)}
    found = 0
    for i, char in enumerate(text):
        if char not in "(`" or i in named:
            continue
        j = i - 1
        while j >= 0 and text[j] in " \t\r\n":
            j -= 1
        if j < 0:
            continue
        if text[j] in ")]" or (text[j] == "." and j and text[j - 1] == "?"):
            found += 1
            continue
        word = WORD_TAIL.search(text[: j + 1])
        if word is not None and word.group() not in KEYWORDS:
            found += 1
    return found


def _tolerated(try_body: str) -> bool:
    """Whether a bound catch's ``try`` body is exactly one statement whose
    only call is one of NON_FS_CALLS, named to the last dot: the licence
    for trusting the catch without an answer (widen-preview-r3-C2-1). A
    call beside the licensed one — a file-system call among them, a second
    statement — keeps the clause on trial."""
    statements = _statements(try_body)
    if len(statements) != 1:
        return False
    names = _calls(statements[0])
    return bool(names) and all(_non_fs_call(name) for name in names)


def _offenders(app: Path) -> tuple[int, list[str]]:
    """The lint over one app directory: (clauses examined, offenders)."""
    files = []
    fs_bound = set()
    for path in sorted(app.rglob("*.mjs")):
        source = path.read_text(encoding="utf8")
        files.append((path, source, _mask(source)))
        fs_bound |= _fs_bindings(source)
    touchers = _file_touchers([masked for _, _, masked in files], fs_bound)
    found = []
    checked = 0
    for path, source, masked in files:
        line_of = lambda offset: source.count("\n", 0, offset) + 1  # noqa: E731
        for clause in _clauses(masked, line_of):
            checked += 1
            where = f"{path.relative_to(app)}:{clause['line']}"
            binding = clause["binding"]
            if binding is not None:
                rethrows = f"throw {binding}" in clause["body"]
                answered = _answered(clause["body"], binding)
                tolerated = _tolerated(clause["try_body"])
                if not rethrows and not answered and not tolerated:
                    found.append(
                        f"{where}: catch ({binding}) neither rethrows its error "
                        f"nor answers with {binding}.code"
                    )
            else:
                # Deny by default: a bare catch passes only when its try
                # body names a call that cannot raise a file-system fault
                # and none that can — read over the names the app binds
                # under every spelling — and holds no call opener the lint
                # cannot name (fix-preview-C2-1).
                names = _calls(clause["try_body"])
                licensed = any(_non_fs_call(name) for name in names)
                if (
                    not licensed
                    or _touches_files(names, fs_bound, touchers)
                    or _unnamed_calls(clause["try_body"])
                ):
                    found.append(
                        f"{where}: bare catch around a call outside the non-file-system set"
                    )
    return checked, found


def test_every_catch_names_its_codes():
    """Each catch rethrows its error, answers with its code, or — bare —
    names a call that cannot raise a file-system fault and no call that
    can, read through every way the app binds a name and no call opener
    the lint cannot name. A bare catch nested inside another clause, or a
    bound catch that swallows its error, fails (WR-preview-13)."""
    assert APP.is_dir()
    checked, offenders = _offenders(APP)
    assert checked >= 40, f"the scan found only {checked} catches: the app moved"
    assert offenders == [], "catch clauses outside the Errors promise:\n" + "\n".join(offenders)


def _mini_app(tmp_path: Path, source: str) -> Path:
    """A scratch app directory holding one module."""
    app = tmp_path / "app"
    app.mkdir()
    (app / "mini.mjs").write_text(source, encoding="utf8")
    return app


NESTED_SOURCE = """
import fs from 'node:fs';
export function outer() {
  let stage = null;
  try {
    fs.mkdirSync('/outer');
    try {
      fs.rmSync('/nested', { recursive: true, force: true });
    } catch {
      // the fault answer does not depend on the removal
    }
  } catch (error) {
    if (error.code !== 'EACCES') throw error;
  }
}
"""


def test_nested_bare_catch_is_examined(tmp_path: Path):
    """A ``try`` inside another clause's body is a clause of its own: the
    nested bare catch around a file-system call is flagged (WR-preview-13,
    hole 1 — install.mjs's removal catch was invisible before)."""
    checked, found = _offenders(_mini_app(tmp_path, NESTED_SOURCE))
    assert checked == 2, checked
    assert len(found) == 1, found
    assert "bare catch" in found[0], found


DECAYED_SOURCE = """
import fs from 'node:fs';
export function isFile(candidate) {
  try {
    return fs.statSync(candidate).isFile();
  } catch (error) {
    if (error.code === 'ENOENT' || error.code === 'ENOTDIR') return false;
    return false;
  }
}
"""


def test_decayed_rethrow_fails(tmp_path: Path):
    """A catch whose condition names a code but whose error is swallowed —
    ``throw error`` decayed to ``return false`` — fails the lint
    (WR-preview-13, hole 2)."""
    checked, found = _offenders(_mini_app(tmp_path, DECAYED_SOURCE))
    assert checked == 1, checked
    assert len(found) == 1, found
    assert "neither rethrows" in found[0], found


SHIPPED_SOURCE = """
import fs from 'node:fs';
export function isFile(candidate) {
  try {
    return fs.statSync(candidate).isFile();
  } catch (error) {
    if (error.code === 'ENOENT' || error.code === 'ENOTDIR') return false;
    throw error;
  }
}
export function refusedShape(error) {
  try {
    fs.mkdirSync('/x');
  } catch (made) {
    return `cannot be made (${made.code ?? 'unknown'})`;
  }
}
"""


def test_shipped_shapes_pass(tmp_path: Path):
    """The two honest forms — the rethrow that names its codes, and the
    refusal interpolating the code — pass."""
    checked, found = _offenders(_mini_app(tmp_path, SHIPPED_SOURCE))
    assert checked == 2, checked
    assert found == [], found


LOGGED_SOURCE = """
import fs from 'node:fs';
export function isFile(candidate) {
  try {
    return fs.statSync(candidate).isFile();
  } catch (error) {
    console.error(`stat failed (${error.code})`);
    return false;
  }
}
"""


def test_logged_interpolation_is_not_an_answer(tmp_path: Path):
    """A catch-all that writes the code into a log line and swallows the
    error is not answered with it: the interpolation counts only in a
    ``return`` expression or a ``refused(`` / ``failed(`` call, not
    anywhere in the body (widen-preview-r3-C1-2)."""
    checked, found = _offenders(_mini_app(tmp_path, LOGGED_SOURCE))
    assert checked == 1, checked
    assert len(found) == 1, found
    assert "neither rethrows" in found[0], found


DECODER_SOURCE = """
export function frame(buffer) {
  let out = null;
  try {
    out = decodeFrame(buffer);
  } catch (error) {
    console.error(`bad frame (${error.code})`);
  }
  return out;
}
"""


def test_non_fs_try_body_admits_the_decoder_shape(tmp_path: Path):
    """The decoder's own shape — server.mjs's frame catch, whose try body
    is one of the non-file-system calls and whose answer logs the code —
    passes, bound catch as it is (widen-preview-r3-C1-2)."""
    checked, found = _offenders(_mini_app(tmp_path, DECODER_SOURCE))
    assert checked == 1, checked
    assert found == [], found


# The four shapes of widen-preview-r3-C2-1, each passing under the
# containment lint it followed and flagged under the grammar.
MIXED_CALL_SOURCE = """
import fs from 'node:fs';
export function read(p) {
  try {
    return JSON.parse(fs.readFileSync(p, "utf8"));
  } catch (error) {
    return null;
  }
}
"""


def test_non_fs_call_beside_a_file_system_call_fails(tmp_path: Path):
    """A ``JSON.parse`` wrapped around ``fs.readFileSync``: the licensed
    call is there, and so is a file-system one — one statement, two
    calls — so the tolerance does not hold (widen-preview-r3-C2-1,
    shape 1)."""
    checked, found = _offenders(_mini_app(tmp_path, MIXED_CALL_SOURCE))
    assert checked == 1, checked
    assert len(found) == 1, found
    assert "neither rethrows" in found[0], found


STRINGIFIED_WRITE_SOURCE = """
import fs from 'node:fs';
export function save(p, value) {
  try {
    fs.writeFileSync(p, JSON.stringify(value));
  } catch (error) {
    return false;
  }
}
"""


def test_stringify_beside_a_file_system_call_fails(tmp_path: Path):
    """``JSON.stringify`` as the value of a ``fs.writeFileSync``: the
    statement's other call is the file-system one, so the tolerance does
    not hold (widen-preview-r3-C2-1, shape 2)."""
    checked, found = _offenders(_mini_app(tmp_path, STRINGIFIED_WRITE_SOURCE))
    assert checked == 1, checked
    assert len(found) == 1, found
    assert "neither rethrows" in found[0], found


SEMICOLON_LESS_SOURCE = """
import fs from 'node:fs';
export function soften(candidate) {
  try {
    return fs.statSync(candidate).isFile();
  } catch (error) {
    if (error) return false
    console.error(`stat failed (${error.code})`)
  }
}
"""


def test_return_without_a_semicolon_ends_at_its_newline(tmp_path: Path):
    """Without semicolons the return ends at its newline: the log line
    under it is a statement of its own and no longer part of the return's
    expression, so the swallowed error is flagged (widen-preview-r3-C2-1,
    shape 3)."""
    checked, found = _offenders(_mini_app(tmp_path, SEMICOLON_LESS_SOURCE))
    assert checked == 1, checked
    assert len(found) == 1, found
    assert "neither rethrows" in found[0], found


NESTED_RETURN_SOURCE = """
import fs from 'node:fs';
export function report(later) {
  try {
    fs.appendFileSync(later.path, later.text);
  } catch (error) {
    setTimeout(() => { return `x ${error.code}`; }, 0);
    return false;
  }
}
"""


def test_return_inside_a_closure_is_not_the_answer(tmp_path: Path):
    """A ``return`` inside an arrow of the catch body is no statement of
    the body's own: the swallowed error behind it is flagged
    (widen-preview-r3-C2-1, shape 4)."""
    checked, found = _offenders(_mini_app(tmp_path, NESTED_RETURN_SOURCE))
    assert checked == 1, checked
    assert len(found) == 1, found
    assert "neither rethrows" in found[0], found


FUNCTION_WRAP_SOURCE = """
import fs from 'node:fs';
export function soften(later) {
  try {
    fs.appendFileSync(later.path, later.text);
  } catch (error) {
    @wrapped@
    return false;
  }
}
"""


def test_return_inside_a_function_or_method_is_not_the_answer(tmp_path: Path):
    """A ``return`` inside a nested function is no statement of the body's
    own, however the function is spelled: the brace after ``function ()``,
    after a named function's ``describe()``, after a generator's
    ``function* ()`` and after a method's ``text()`` — computed key or
    string key — opens a function body as the arrow's does, so the
    swallowed error behind it is flagged (widen-preview-r3-C2-1, part a)."""
    for index, wrapped in enumerate(
        (
            "setTimeout(function () { return `x ${error.code}`; }, 0);",
            "function describe() { return `x ${error.code}`; } console.error(describe());",
            "const view = { text() { return `x ${error.code}`; } }; view.text();",
            "const g = function* () { return `x ${error.code}`; }; g();",
            "const view = { ['text']() { return `x ${error.code}`; } }; view.text();",
            "const view = { 'text'() { return `x ${error.code}`; } }; view.text();",
        )
    ):
        source = FUNCTION_WRAP_SOURCE.replace("@wrapped@", wrapped)
        case = tmp_path / f"case-{index}"
        case.mkdir()
        checked, found = _offenders(_mini_app(case, source))
        assert checked == 1, (wrapped, checked)
        assert len(found) == 1, (wrapped, found)
        assert "neither rethrows" in found[0], (wrapped, found)


BRACED_IF_ONE_LINE_SOURCE = """
import fs from 'node:fs';
export function soften(candidate) {
  try {
    return fs.statSync(candidate).isFile();
  } catch (error) {
    if (error.code === 'ENOENT') { return false; } console.error(`stat failed (${error.code})`);
  }
}
"""

BRACED_IF_ELSE_SOURCE = """
import fs from 'node:fs';
export function soften(candidate) {
  try {
    return fs.statSync(candidate).isFile();
  } catch (error) {
    if (error.code === 'ENOENT') {
      return false;
    } else {
      console.error(`stat failed (${error.code})`);
    }
  }
}
"""


def test_return_in_a_braced_if_ends_at_its_own_statement(tmp_path: Path):
    """The carry stops at the return's own end: a ``return false`` inside a
    braced ``if`` takes in neither the log line that follows the brace on
    the same line nor the ``else`` branch's log line, so the swallowed
    error is flagged (widen-preview-r3-C2-1, part b)."""
    for index, source in enumerate((BRACED_IF_ONE_LINE_SOURCE, BRACED_IF_ELSE_SOURCE)):
        case = tmp_path / f"case-{index}"
        case.mkdir()
        checked, found = _offenders(_mini_app(case, source))
        assert checked == 1, (index, checked)
        assert len(found) == 1, (index, found)
        assert "neither rethrows" in found[0], (index, found)


BARE_READ_SOURCE = """
import fs from 'node:fs';
export function read(p) {
  try {
    return JSON.parse(fs.readFileSync(p, 'utf8'));
  } catch {
    return null;
  }
}
"""


def test_bare_catch_around_a_file_read_is_flagged(tmp_path: Path):
    """The bare catch's ``try`` body holds ``fs.readFileSync``: the
    non-file-system licence of a bound catch's single call does not carry
    to a bare catch whose body also names a file-system call, so the
    swallowed fault is flagged (widen-preview-r3-C2-1, part c)."""
    checked, found = _offenders(_mini_app(tmp_path, BARE_READ_SOURCE))
    assert checked == 1, checked
    assert len(found) == 1, found
    assert "bare catch" in found[0], found


UNKNOWN_CALL_SOURCE = """
export function work(p) {
  try {
    doWork(p);
  } catch {
    return null;
  }
}
"""


def test_bare_catch_around_an_unknown_call_is_flagged(tmp_path: Path):
    """Deny by default: a bare catch whose ``try`` body names no call of
    the closed non-file-system set — an unknown ``doWork`` here — is
    flagged, where the allow-by-default lint of the mark passed it
    (fix-preview-C2-1)."""
    checked, found = _offenders(_mini_app(tmp_path, UNKNOWN_CALL_SOURCE))
    assert checked == 1, checked
    assert len(found) == 1, found
    assert "bare catch" in found[0], found


RECORD_HELPER_SOURCE = """
import fs from 'node:fs';
function writeRecord(path, value) {
  fs.writeFileSync(path, JSON.stringify(value));
}
export function save(p) {
  try {
    writeRecord(p, JSON.parse(p));
  } catch {
    return null;
  }
}
"""


def test_bare_catch_around_the_apps_own_helper_is_flagged(tmp_path: Path):
    """``writeRecord`` is one of the app's own functions and its body
    names a file call, so the fixpoint over the app's ``function`` bodies
    makes it file-touching as a listed helper's name never could: the bare
    catch around it is flagged (fix-preview-C2-1)."""
    checked, found = _offenders(_mini_app(tmp_path, RECORD_HELPER_SOURCE))
    assert checked == 1, checked
    assert len(found) == 1, found
    assert "bare catch" in found[0], found


NAMED_IMPORT_SOURCE = """
import { readFileSync } from 'node:fs';
export function read(p) {
  try {
    return JSON.parse(readFileSync(p, 'utf8'));
  } catch {
    return null;
  }
}
"""


def test_bare_catch_around_a_name_imported_from_node_fs_is_flagged(tmp_path: Path):
    """A binding imported by name from ``node:fs`` is file-touching as a
    ``fs.<x>`` call is: the bare catch around it is flagged
    (fix-preview-C2-1)."""
    checked, found = _offenders(_mini_app(tmp_path, NAMED_IMPORT_SOURCE))
    assert checked == 1, checked
    assert len(found) == 1, found
    assert "bare catch" in found[0], found


NON_FS_ONLY_SOURCE = """
export function decode(payload) {
  try {
    return JSON.parse(decodeURIComponent(payload));
  } catch {
    return null;
  }
}
"""


def test_bare_catch_around_only_non_file_system_calls_passes(tmp_path: Path):
    """The closed set keeps its side of the bargain: a bare catch whose
    body names only calls that cannot raise a file-system fault passes
    (fix-preview-C2-1)."""
    checked, found = _offenders(_mini_app(tmp_path, NON_FS_ONLY_SOURCE))
    assert checked == 1, checked
    assert found == [], found


FOR_AWAIT_SOURCE = """
import fs from 'node:fs';
export function report(later) {
  try {
    fs.appendFileSync(later.path, later.text);
  } catch (error) {
    for await (const chunk of later.items) {
      return `cannot append (${error.code})`;
    }
    return false;
  }
}
"""


def test_return_in_a_for_await_body_is_the_answer(tmp_path: Path):
    """``for await`` heads a block of the statement's own, as ``if``
    does: the ``return`` inside it carries the code and the catch passes —
    the head is not mistaken for a function's, ``await`` standing before
    its parenthesis (widen-preview-r3-C2-1)."""
    checked, found = _offenders(_mini_app(tmp_path, FOR_AWAIT_SOURCE))
    assert checked == 1, checked
    assert found == [], found


BINDING_MEMBER_SOURCES = (
    (
        "default",
        """
import fsp from 'node:fs/promises';
export function read(p) {
  try {
    return JSON.parse(fsp.readFile(p, 'utf8'));
  } catch {
    return null;
  }
}
""",
    ),
    (
        "star",
        """
import * as nfs from 'node:fs';
export function read(p) {
  try {
    return JSON.parse(nfs.readFileSync(p, 'utf8'));
  } catch {
    return null;
  }
}
""",
    ),
    (
        "aliased",
        """
import { readFile as rf } from 'node:fs';
export function read(p) {
  try {
    return JSON.parse(rf(p, 'utf8'));
  } catch {
    return null;
  }
}
""",
    ),
    (
        "bare fs",
        """
import { readFileSync } from 'fs';
export function read(p) {
  try {
    return JSON.parse(readFileSync(p, 'utf8'));
  } catch {
    return null;
  }
}
""",
    ),
)


def test_bare_catch_on_an_fs_binding_member_is_flagged(tmp_path: Path):
    """A binding of ``node:fs``, ``node:fs/promises``, ``fs`` or
    ``fs/promises`` is file-touching as the binding's member — under a
    default, a star and an aliased named import as under the bare name —
    so the bare catch around one is flagged (fix-preview-C2-1)."""
    for index, (shape, source) in enumerate(BINDING_MEMBER_SOURCES):
        case = tmp_path / f"case-{index}"
        case.mkdir()
        checked, found = _offenders(_mini_app(case, source))
        assert checked == 1, (shape, checked)
        assert len(found) == 1, (shape, found)
        assert "bare catch" in found[0], (shape, found)


HELPER_SPELLING_SOURCES = (
    (
        "arrow",
        """
import fs from 'node:fs';
const load = (p) => fs.readFileSync(p, 'utf8');
export function read(p) {
  try {
    JSON.parse(p);
    load(p);
  } catch {
    return null;
  }
}
""",
    ),
    (
        "method",
        """
import fs from 'node:fs';
const store = { done(p) { fs.writeFileSync(p, '{}'); } };
export function read(p) {
  try {
    JSON.parse(p);
    store.done(p);
  } catch {
    return null;
  }
}
""",
    ),
    (
        "property",
        """
import fs from 'node:fs';
const request = { on: (p) => fs.appendFileSync(p, 'x') };
export function read(p) {
  try {
    JSON.parse(p);
    request.on(p);
  } catch {
    return null;
  }
}
""",
    ),
    (
        "licensed name worn by an arrow",
        """
import fs from 'node:fs';
const decodeFrame = (p) => fs.readFileSync(p, 'utf8');
export function read(p) {
  try {
    return decodeFrame(p);
  } catch {
    return null;
  }
}
""",
    ),
    (
        "two bodies, first touches",
        """
import fs from 'node:fs';
function twice(p) { fs.readFileSync(p, 'utf8'); }
function twice(p) { return p; }
export function read(p) {
  try {
    JSON.parse(p);
    twice(p);
  } catch {
    return null;
  }
}
""",
    ),
)


def test_bare_catch_around_a_helper_bound_in_any_spelling_is_flagged(tmp_path: Path):
    """A helper the app binds as an arrow, a method, a property or twice
    over is read through every one of its bodies, so a licensed call's
    name worn by a file-touching arrow is flagged and a name the app binds
    twice is touching when any of its bodies is (fix-preview-C2-1)."""
    for index, (shape, source) in enumerate(HELPER_SPELLING_SOURCES):
        case = tmp_path / f"case-{index}"
        case.mkdir()
        checked, found = _offenders(_mini_app(case, source))
        assert checked == 1, (shape, checked)
        assert len(found) == 1, (shape, found)
        assert "bare catch" in found[0], (shape, found)


UNNAMED_SITE_SOURCES = (
    (
        "optional",
        """
import fs from 'node:fs';
export function read(p) {
  try {
    return JSON.parse(fs.readFileSync?.(p, 'utf8'));
  } catch {
    return null;
  }
}
""",
    ),
    (
        "computed member",
        """
import fs from 'node:fs';
export function read(p) {
  try {
    JSON.parse(p);
    fs['readFileSync'](p);
  } catch {
    return null;
  }
}
""",
    ),
    (
        "comma'd reference",
        """
import fs from 'node:fs';
export function read(p) {
  try {
    JSON.parse(p);
    (0, fs.readFileSync)(p);
  } catch {
    return null;
  }
}
""",
    ),
    (
        "indexed",
        """
import fs from 'node:fs';
const readers = [];
export function read(p) {
  try {
    JSON.parse(p);
    readers[0](p);
  } catch {
    return null;
  }
}
""",
    ),
    (
        "tagged template",
        """
import fs from 'node:fs';
export function read(p) {
  try {
    JSON.parse(p);
    fs.readFileSync`select ${p}`;
  } catch {
    return null;
  }
}
""",
    ),
)


def test_bare_catch_where_no_named_site_rides_along_is_flagged(tmp_path: Path):
    """A call opener no name match sits on — after ``?.``, ``]``, ``)``
    or a non-keyword word — and a tagged template are calls the lint
    cannot name: beside a listed one each is flagged, not waved through
    (fix-preview-C2-1)."""
    for index, (shape, source) in enumerate(UNNAMED_SITE_SOURCES):
        case = tmp_path / f"case-{index}"
        case.mkdir()
        checked, found = _offenders(_mini_app(case, source))
        assert checked == 1, (shape, checked)
        assert len(found) == 1, (shape, found)
        assert "bare catch" in found[0], (shape, found)


NO_CALL_STATEMENT_SOURCE = """
export function work(p) {
  try {
    total = p;
  } catch (error) {
    return null;
  }
}
"""


def test_bound_catch_over_a_statement_without_a_call_is_flagged(tmp_path: Path):
    """A bound catch whose ``try`` body is one statement with no call at
    all is not tolerated: the licence names calls, and an empty hand flags
    (fix-preview-C2-1, the branch _tolerated's conjunction keeps)."""
    checked, found = _offenders(_mini_app(tmp_path, NO_CALL_STATEMENT_SOURCE))
    assert checked == 1, checked
    assert len(found) == 1, found
    assert "neither rethrows" in found[0], found


BLOCK_HEAD_CASES = (
    (
        "else",
        1,
        """
export function report(later) {
  try {
    prepare(later.first);
    JSON.parse(later.second);
  } catch (error) {
    if (later.ready) {
      log(later.ready);
    } else { return `x ${error.code}`; }
    return false;
  }
}
""",
    ),
    (
        "do",
        1,
        """
export function report(later) {
  try {
    prepare(later.first);
    JSON.parse(later.second);
  } catch (error) {
    do { return `x ${error.code}`; } while (later.more);
    return false;
  }
}
""",
    ),
    (
        "try and finally",
        1,
        """
export function report(later) {
  try {
    prepare(later.first);
    JSON.parse(later.second);
  } catch (error) {
    try { heavy(later.third); } finally { return `x ${error.code}`; }
    return false;
  }
}
""",
    ),
    (
        "bare catch",
        2,
        """
export function report(later) {
  try {
    prepare(later.first);
    JSON.parse(later.second);
  } catch (error) {
    try { JSON.parse(later.third); } catch { return `x ${error.code}`; }
    return false;
  }
}
""",
    ),
    (
        "bare block",
        1,
        """
export function report(later) {
  try {
    prepare(later.first);
    JSON.parse(later.second);
  } catch (error) {
    { return `x ${error.code}`; }
    return false;
  }
}
""",
    ),
    (
        "labelled block",
        1,
        """
export function report(later) {
  try {
    prepare(later.first);
    JSON.parse(later.second);
  } catch (error) {
    again: { return `x ${error.code}`; }
    return false;
  }
}
""",
    ),
)


def test_return_in_a_block_head_is_the_answer(tmp_path: Path):
    """An honest answer inside ``else``, ``do``, ``try``'s ``finally``, a
    bare catch — whose inner ``try`` body is one ``JSON.parse`` call — a
    bare block and a labelled block is the answer of the clause: each
    block head opens a block of the statement's own, so the ``return``
    carrying ``${error.code}`` is read and no offender is given
    (fix-preview-r2-C1-1)."""
    for index, (shape, checked_expected, source) in enumerate(BLOCK_HEAD_CASES):
        case = tmp_path / f"case-{index}"
        case.mkdir()
        checked, found = _offenders(_mini_app(case, source))
        assert checked == checked_expected, (shape, checked)
        assert found == [], (shape, found)

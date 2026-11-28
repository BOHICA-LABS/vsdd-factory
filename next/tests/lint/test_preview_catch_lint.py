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
``refused(`` / ``failed(`` call of the catch body. A reference anywhere
else — a log line, a condition — with the error swallowed fails
(widen-preview-r3-C1-2), as does a reference only in a condition. A catch
— bound or bare — also passes when its ``try`` body is one of the listed
calls that cannot raise a file-system fault (a URI decode, a JSON round
trip, a socket write or destroy, killing the child, one http request, the
frame decoder's own verdicts). Pure stdlib: no Node here (CI's ``static``
job lacks it).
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


def _statement_to_semicolon(text: str, start: int) -> str:
    """From a keyword to the end of its statement: the next ``;`` at the
    depth the keyword stands at, brackets counted from there."""
    depth = 0
    for i in range(start, len(text)):
        char = text[i]
        if char in "([{":
            depth += 1
        elif char in ")]}":
            depth -= 1
        elif char == ";" and depth == 0:
            return text[start : i + 1]
    return text[start:]


def _answered(body: str, binding: str) -> bool:
    """Whether the catch's answer carries the code: ``${<binding>.code``
    interpolated — or ``<binding>.code ??`` falling back — inside a
    ``return`` expression or a ``refused(`` / ``failed(`` call of the
    body. A reference anywhere else, a log line's among them, is not the
    answer (widen-preview-r3-C1-2)."""
    needles = (f"${{{binding}.code", f"{binding}.code ??")

    def carries(chunk: str) -> bool:
        return any(needle in chunk for needle in needles)

    for hit in re.finditer(r"\breturn\b", body):
        if carries(_statement_to_semicolon(body, hit.start())):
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


def _offenders(app: Path) -> tuple[int, list[str]]:
    """The lint over one app directory: (clauses examined, offenders)."""
    found = []
    checked = 0
    for path in sorted(app.rglob("*.mjs")):
        source = path.read_text(encoding="utf8")
        masked = _mask(source)
        line_of = lambda offset: source.count("\n", 0, offset) + 1  # noqa: E731
        for clause in _clauses(masked, line_of):
            checked += 1
            where = f"{path.relative_to(app)}:{clause['line']}"
            binding = clause["binding"]
            if binding is not None:
                rethrows = f"throw {binding}" in clause["body"]
                answered = _answered(clause["body"], binding)
                tolerated = any(call in clause["try_body"] for call in NON_FS_CALLS)
                if not rethrows and not answered and not tolerated:
                    found.append(
                        f"{where}: catch ({binding}) neither rethrows its error "
                        f"nor answers with {binding}.code"
                    )
            elif not any(call in clause["try_body"] for call in NON_FS_CALLS):
                found.append(f"{where}: bare catch around a file-system call")
    return checked, found


def test_every_catch_names_its_codes():
    """Each catch rethrows its error, answers with its code, or — bare —
    wraps a call that cannot raise a file-system fault. A bare catch
    nested inside another clause, or a bound catch that swallows its
    error, fails (WR-preview-13)."""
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

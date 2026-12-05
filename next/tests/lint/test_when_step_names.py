"""Wave 4 round WW-3 lint: a ``## When`` names no step a script does not build.

Every backticked token of every method's ``## When`` that has the shape of a
step name must match a step name some shipped workflow script builds. The
names are read from the scripts themselves (finding WB-wf-wave-3): every
name argument of ``step(`` and of ``gated(``, and of the helpers that hand
one of their own parameters to that argument -- on this tree ``sweepStep``,
``runRow``, ``impl``, ``repair``, ``evidence``, ``oneStep``, ``oneEval``,
``reviewStep`` -- is harvested wherever the shipped scripts build it, with
the ``method:`` value the call site passes, so a form serves the methods its
call sites name.

How a step name is told from a command, a lens or a file (held with a break,
``B-the-selector-knows-a-command``): a span with a space or a slash outside
its placeholders is a command, a phrase or a path (``diff [base]``,
``code <story>``, ``**/<id>.md``); a span whose letters end in a file suffix
is a file (``<id>.md``); a word with no placeholder and no trailing number is
a lens or an argument name (``security``, ``accessibility``); a placeholder
that leaves fewer than two letters of its own is a parameter
(``<subject>``), never a name. A step name carries a ``<placeholder>`` or a
trailing loop, pass, round or batch number form (``-r<k>``, ``-l1``,
``-b<i>``) and keeps at least two letters of its own. A form that is a lone
``${...}`` -- the script side's wildcard -- accepts nothing by itself, by
the same rule.

Comparison (WB-wf-wave-3's ruling): ``<...>`` in a method token and
``${...}`` in a script form are both wildcards; the literals around them
must agree exactly. The match is two-sided (fix-when-step-names-C1-2): a
token also matches a form when the token, its ``<...>`` read as
wildcards, fullmatches the form's whole text -- the generic
``review-<lens>-l<n>-p<k>`` of review-story-diff matches the concrete
forms of story.js's pair table.

Binding (fix-when-step-names-C1-2): a ``${ident}`` of a step-name
template is bound where the script binds it statically. A parameter of
the enclosing helper takes the literals its call sites pass; a name
destructured from a literal pair table (``const lenses =
[['adversary', 'review-story-diff']].concat(...)``, read by
``lenses.map(([l, m]) => ...)``) takes the tuple element at its place,
one form per tuple with the tuple's own element as the method; a
``const ident =`` in an enclosing block above the call takes that text.
Only an identifier none of these binds stays a wildcard.

The two starts of the product carry ORCH-50's restart sentence directly
after the plan's product-start sentence: a product started for a wave or a
system runs the commit named, and no step relies on one an earlier step
started (WB-gate-wave-5, measured on the base). The start sentence itself is
pinned by ``R10`` in ``test_agents_reviewers_files.py``; both sentences are
held here beside it.

The reviewer five's owning workflows below are the rows of
``rewrite/spec/tables/step-methods.toml``, kept as a literal the way
``test_agents_analysis_files.py`` keeps its own (CI-F2: the module collects
with no spec on the tree); measured on the base commit 4f899fc5, 2026-12-04.
"""

from __future__ import annotations

import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

_LINT = Path(__file__).resolve().parent
if str(_LINT) not in sys.path:
    sys.path.insert(0, str(_LINT))
import test_agents_reviewers_files as rv  # noqa: E402

PLUGIN = rv.PLUGIN
METHODS = PLUGIN / "methods"
SCRIPTS = PLUGIN / "workflows"
OWED = _LINT / "when_step_names_owed.json"

_PLACEHOLDER = re.compile(r"<[^<>]*>")
_INTERP = re.compile(r"\$\{[^}]*\}")
_NUMBER_FORM = re.compile(r"-[rlpb]\d+$")
_SUFFIX = re.compile(r"\.(md|json|toml|mjs|js|py|sh|txt)$")
_LITERAL = re.compile(r"`(?:[^`\\]|\\.)*`|'(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\"")
_CALL = re.compile(r"(?<![\w$.])(?:await\s+)?(step|gated)\s*\(")
_METHOD_RAW = re.compile(r"(?<![\w$])method\s*:\s*([^,{}]+)|(?<![\w$])method\s*[,}]")
#: The destructuring a pair table is read through (C1-2): ``.map``,
#: ``.forEach`` and ``for ... of``; and the pairs themselves, as the
#: elements of a literal list of two-element lists (``const lenses =
#: [['a', 'b']]``, the ``.concat([[...]])`` tuples beside them).
_DESTRUCTURING = re.compile(
    r"\.(?:map|forEach)\s*\(\s*\(?\s*\[([^\]]+)\]|for\s*\(\s*const\s+\[([^\]]+)\]\s*of"
)
#: Every ``['lens', 'method']`` tuple of a pair table's value: the list's
#: own tuples and each ``.concat`` argument's (ORCH-477), one bracket pair
#: a tuple. A bracket whose close rides into a member access
#: (``['critical', 'high'].includes(u.criticality)``) is no tuple: its tail
#: may not join a name or a dot.
_TABLE_PAIR = re.compile(r"\[\s*('([a-z-]+)',\s*'([a-z0-9-]+)')\s*\](?![.\w])")

#: The workflows whose step-methods rows give a reviewer-five method, and no
#: other workflow may be named in its ``## When`` (the analysis lint's WR-8
#: rule, kept here for the five, from the step-methods table as shipped):
#: ``feature``'s review row carries no method of its own and defers to
#: ``spec``'s ("As spec; as spec"), which its script builds (feature.js's
#: ``review-ui-l1-p${pass}``).
FIVE_OWNERS: dict[str, tuple[str, ...]] = {
    "review-wave": ("wave",),
    "review-system": ("verify", "multi"),
    "security-review": ("story", "wave", "verify", "ingest", "maintain", "multi"),
    "ui-review": ("spec", "feature", "wave", "verify", "maintain"),
    "holdout-eval": ("wave", "verify", "multi", "maintain"),
}
WORKFLOW_NAMES = (
    "story", "wave", "spec", "feature", "plan", "verify", "release", "ingest", "discover", "maintain", "multi", "spike",
)

#: ORCH-50's restart sentence, in both starters directly after R10's sentence.
RESTART = (
    "A product started for a wave or a system runs the commit named; the step "
    "that needs it starts it, and none relies on one an earlier step started."
)


def when_section(text: str) -> str:
    """The body of a file's ``## When``, to its next ``## `` heading."""
    lines: list[str] = []
    in_when = False
    for line in text.splitlines():
        if line.startswith("## "):
            if in_when:
                break
            in_when = line.strip() == "## When"
            continue
        if in_when:
            lines.append(line)
    return "\n".join(lines)


def _args_of(text: str, open_paren: int) -> tuple[str, ...] | None:
    """The arguments of the call whose ``(`` sits at ``open_paren``, split at
    the call's own depth; strings, templates, brackets, braces and ``//``
    comments are honoured. ``None`` when the parens never close."""
    parts: list[str] = []
    current: list[str] = []
    depth = 0
    nest = 0  # braces and brackets inside the call
    i = open_paren
    n = len(text)
    while i < n:
        ch = text[i]
        if depth >= 1 and text[i:i + 2] == "//":
            end = text.find("\n", i)
            i = n if end < 0 else end
            continue
        if ch in "'\"`":
            quote = ch
            current.append(ch)
            i += 1
            while i < n:
                if text[i] == "\\":
                    current.append(text[i:i + 2])
                    i += 2
                    continue
                if quote == "`" and text[i:i + 2] == "${":
                    inner = 1
                    current.append("${")
                    i += 2
                    while i < n and inner:
                        if text[i] == "{":
                            inner += 1
                        elif text[i] == "}":
                            inner -= 1
                        current.append(text[i])
                        i += 1
                    continue
                current.append(text[i])
                hit = text[i] == quote
                i += 1
                if hit:
                    break
            continue
        if ch in "({[":
            if ch == "(":
                depth += 1
                if depth > 1:
                    current.append(ch)
            else:
                nest += 1
                current.append(ch)
            i += 1
            continue
        if ch in ")}]":
            if ch == ")":
                depth -= 1
                if depth == 0:
                    parts.append("".join(current).strip())
                    return tuple(parts)
                current.append(ch)
            else:
                nest -= 1
                current.append(ch)
            i += 1
            continue
        if ch == "," and depth == 1 and nest == 0:
            parts.append("".join(current).strip())
            current = []
            i += 1
            continue
        current.append(ch)
        i += 1
    return None


def _iter_calls(text: str, names: tuple[str, ...] = ("step", "gated")):
    """Calls to any of ``names`` as ``(offset, callee, args)``; the prelude's
    own ``function step`` declaration is no call."""
    alt = "|".join(re.escape(one) for one in sorted(names, key=len, reverse=True))
    for match in re.finditer(rf"(?<![\w$.])(?:await\s+)?({alt})\s*\(", text):
        if text[max(0, match.start() - 9):match.start()].endswith("function "):
            continue
        args = _args_of(text, match.end() - 1)
        if args is not None:
            yield match.start(), match.group(1), args


def _literals(expr: str) -> list[str]:
    """Every string and template literal of ``expr``, whole."""
    return [m.group(0) for m in _LITERAL.finditer(expr)]


def _usable(form: str) -> bool:
    """A form keeps at least two letters of its own beyond its wildcards: a
    lone ``${...}`` or ``<...>`` accepts nothing by itself."""
    return len(re.findall(r"[A-Za-z]{2,}", _INTERP.sub("", form))) >= 1


def _parameterised(hparams: list[str], form: str) -> list[str]:
    """A template form's ``${...}`` needles that hold exactly one of the
    helper's own parameters, each spelling once: the needle ``${lens}`` of a
    helper ``(...) => step(x, `review-${lens}-l1`, ...)`` with ``lens`` among
    ``hparams``. An interpolation that is no parameter (a captured ``LOOP``,
    ``k``, ``pass``, ``loop``) is no needle: it stays a wildcard."""
    needles: list[str] = []
    for one in re.findall(r"\$\{([^}]+)\}", form):
        if one.strip() in hparams and "${%s}" % one not in needles:
            needles.append("${%s}" % one)
    return needles


def _regex_of(form: str) -> str:
    """The script form's regex: every ``${...}`` a wildcard, the rest literal."""
    out = []
    last = 0
    for match in _INTERP.finditer(form):
        out.append(re.escape(form[last:match.start()]))
        out.append(".+")
        last = match.end()
    out.append(re.escape(form[last:]))
    return "".join(out)


def _matching(text: str, open_at: int, open_ch: str, close_ch: str) -> int:
    depth = 0
    i = open_at
    n = len(text)
    while i < n:
        ch = text[i]
        if ch in "'\"`":
            quote = ch
            i += 1
            while i < n:
                if text[i] == "\\":
                    i += 2
                    continue
                if quote == "`" and text[i:i + 2] == "${":
                    inner = 1
                    i += 2
                    while i < n and inner:
                        if text[i] == "{":
                            inner += 1
                        elif text[i] == "}":
                            inner -= 1
                        i += 1
                    continue
                hit = text[i] == quote
                i += 1
                if hit:
                    break
            continue
        if ch == open_ch:
            depth += 1
        elif ch == close_ch:
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def _skip_literal(text: str, at: int) -> int:
    """The index just past the string or template literal that opens at
    ``at``: escapes honoured and, in a template, ``${...}`` nests -- its own
    literals included."""
    quote = text[at]
    i = at + 1
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "\\":
            i += 2
            continue
        if quote == "`" and text[i:i + 2] == "${":
            depth = 1
            i += 2
            while i < n and depth:
                inner = text[i]
                if inner in "'\"`":
                    i = _skip_literal(text, i)
                    continue
                if inner == "{":
                    depth += 1
                elif inner == "}":
                    depth -= 1
                i += 1
            continue
        if ch == quote:
            return i + 1
        i += 1
    return n


def _expression_end(text: str, at: int) -> int:
    """Where an expression-bodied arrow's body ends (the codebase runs
    semicolon-light, so a body often has no ``;``): the first ``;`` or ``,``
    at the body's own depth, its enclosing closer, or the statement keyword
    that follows the expression -- whichever comes first."""
    depth = 0
    i = at
    n = len(text)
    stmt = re.compile(r"\n[ \t]*(?:let |const |return\b|if |for |while |try\b|switch |await |do |throw )")
    while i < n:
        ch = text[i]
        if text[i:i + 2] == "//":
            end = text.find("\n", i)
            i = n if end < 0 else end
            continue
        if text[i:i + 2] == "/*":
            end = text.find("*/", i)
            i = n if end < 0 else end + 2
            continue
        if ch in "'\"`":
            i = _skip_literal(text, i)
            continue
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            if depth == 0:
                return i
            depth -= 1
        elif ch == ";" or ch == ",":
            if depth == 0:
                return i
        elif ch == "\n":
            hit = stmt.match(text, i)
            if hit and depth == 0:
                return i
        i += 1
    return n


def _helper_defs(text: str) -> dict[str, tuple[list[str], int, int]]:
    """``name -> (params, body_start, body_end)`` for the arrow helpers of a
    script, ``const X = (...) =>`` and ``const X = async ([...]) => {``."""
    defs: dict[str, tuple[list[str], int, int]] = {}
    for match in re.finditer(r"const\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?\(", text):
        sig_open = match.end() - 1
        sig_close = _matching(text, sig_open, "(", ")")
        if sig_close < 0:
            continue
        rest = text[sig_close + 1:sig_close + 41]
        at = re.search(r"=>", rest)
        if not at:
            continue
        body_at = sig_close + 1 + at.end()
        while body_at < len(text) and text[body_at].isspace():
            body_at += 1
        if body_at < len(text) and text[body_at] == "{":
            body_end = _matching(text, body_at, "{", "}")
        else:
            body_end = _expression_end(text, body_at)
        if body_end < 0:
            body_end = len(text)
        signature = text[sig_open + 1:sig_close].strip()
        if signature.startswith("["):
            params = [one.strip() for one in signature[1:-1].split(",")]
        else:
            params = [one.strip() for one in signature.split(",") if re.fullmatch(r"[A-Za-z_$][\w$]*", one.strip())]
        defs[match.group(1)] = (params, body_at, body_end)
    return defs


def _in_scope(text: str, decl_at: int, at: int) -> bool:
    """Whether a declaration at ``decl_at`` is in scope at ``at``: no block
    that holds both closes in between -- the brace balance from the
    declaration to the call never goes negative (literals and comments
    skipped). A ``const`` of a sibling block that closed before the call
    binds nothing (C1-2)."""
    depth = 0
    i = decl_at
    while i < at:
        if text[i:i + 2] == "//":
            end = text.find("\n", i)
            i = at if end < 0 or end > at else end
            continue
        if text[i:i + 2] == "/*":
            end = text.find("*/", i)
            i = at if end < 0 else end + 2
            continue
        ch = text[i]
        if ch in "'\"`":
            i = _skip_literal(text, i)
            continue
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
            if depth < 0:
                return False
        i += 1
    return True


def _site_literals(text: str, site_at: int, ident: str) -> list[str]:
    """The literal of the ``const ident`` nearest above ``site_at`` whose
    block encloses the call (C1-2): a same-named ``const`` of a sibling
    block that closed before the call is passed over."""
    pattern = re.compile(
        rf"const\s+{re.escape(ident)}\s*=\s*(`(?:[^`\\]|\\.)*`|'(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\")"
    )
    for decl in reversed(list(pattern.finditer(text[:site_at]))):
        if _in_scope(text, decl.start(), site_at):
            return [decl.group(1)]
    return []


def _receiver_of(zone: str, match: "re.Match") -> str:
    """The receiver of a destructuring ``match`` in ``zone`` (C1-2): the
    identifier the ``.map``/``.forEach`` is read from, or the iterable a
    ``for (const [a, b] of X)`` walks."""
    if match.group(1) is not None:
        hit = re.search(r"([A-Za-z_$][\w$]*)\s*$", zone[:match.start()])
        return hit.group(1) if hit else ""
    hit = re.match(r"\s*([A-Za-z_$][\w$]*)", zone[match.end():])
    return hit.group(1) if hit else ""


def _destructuring_holds(text: str, match_at: int, at: int, is_arrow: bool) -> bool:
    """Whether the arrow or for-of body the destructuring at ``match_at``
    opens still holds the call at ``at`` (ORCH-477): the ``=>`` of a
    ``.map``/``.forEach`` arrow, else the ``)`` that closes a for-of's
    header, opens the body the destructuring walks; a block body must reach
    past the call, an expression body must run past it, and no block
    between may have closed (:func:`_in_scope`). A sibling construct of the
    zone whose body ended before the call binds nothing, whoever's names it
    destructures."""
    if not _in_scope(text, match_at, at):
        return False
    if is_arrow:
        arrow = text.find("=>", match_at, at)
        if arrow < 0:
            return True  # the arrow stands past the call: nothing to decide
        body_at = arrow + 2
    else:
        close = text.find(")", match_at, at)
        if close < 0:
            return True  # the header never closed: nothing to decide
        body_at = close + 1  # a for-of: the body begins past the header's `)`
    i = body_at
    while i < len(text) and text[i].isspace():
        i += 1
    if i < len(text) and text[i] == "{":
        end = _matching(text, i, "{", "}")
        return end < 0 or end >= at
    return _expression_end(text, i) >= at


def _const_value_above(text: str, ident: str, at: int) -> str:
    """The value text of the ``const ident`` nearest above ``at`` whose
    block encloses the call, or ``''``: the pairs a table binding reads."""
    for decl in reversed(list(re.finditer(rf"const\s+{re.escape(ident)}\s*=", text[:at]))):
        if _in_scope(text, decl.start(), at):
            value_at = decl.end()
            return text[value_at:_expression_end(text, value_at)]
    return ""


def _method_raw_of(callee: str, args: tuple[str, ...]) -> str:
    """The raw ``method:`` value of the step call's options, ``'method'`` for
    the shorthand ``method,`` without a value, or ``''``."""
    index = 4 if callee == "step" else 5  # step(o), gated(type, name, s, t, gate, o)
    if len(args) <= index:
        return ""
    hit = _METHOD_RAW.search(args[index])
    if not hit:
        return ""
    return hit.group(1).strip() if hit.group(1) else "method"


def built_step_forms(directory: Path = SCRIPTS) -> list[tuple[str, frozenset[str]]]:
    """The ``(form, methods)`` pairs a directory of shipped scripts builds:
    a form is a step's name as the script spells it, delimiters stripped, and
    its methods are the ``method:`` values the call site passes to it. A
    form whose call names no statically known method pairs with no method. A
    template name inside a helper whose ``${...}`` is exactly one of the
    helper's own parameters is not one wildcard form: it is one form per
    call site of the helper, with that parameter replaced by the site's
    literal, as the bare-name branch's sigma does (C1-2)."""
    methods_of: dict[str, set[str]] = {}

    def unwrapped(value: str) -> str:
        return value[1:-1] if len(value) > 1 and value[0] in "`'\"" and value[-1] == value[0] else value

    for path in sorted(directory.glob("*.js")):
        text = path.read_text(encoding="utf-8")
        defs = _helper_defs(text)
        calls = list(_iter_calls(text))
        site_calls = list(_iter_calls(text, ("step", "gated", *defs)))

        def enclosing(at: int):
            best = None
            for helper, (hparams, body_at, body_end) in defs.items():
                if body_at <= at < body_end:
                    size = body_end - body_at
                    if best is None or size < best[0]:
                        best = (size, helper, hparams, body_at, body_end)
            if best is None:
                return None
            return best[1], best[2], best[3], best[4]

        def site_sigma(helper: str, hparams: list[str], body_at: int, body_end: int, ident: str) -> dict:
            """``{ident: literals}`` from the helper's own call sites: a
            ``method,`` shorthand has no literal of its own at the definition,
            so the values come from the sites that pass it."""
            try:
                pos = hparams.index(ident)
            except ValueError:
                return {}
            sigma: dict[str, list[str]] = {}
            for site_at, scallee, sargs in site_calls:
                if scallee != helper or body_at <= site_at < body_end or pos >= len(sargs):
                    continue
                actual = sargs[pos].strip()
                if re.fullmatch(r"[A-Za-z_$][\w$]*", actual):
                    sigma.setdefault(ident, []).extend(unwrapped(one) for one in _site_literals(text, site_at, actual))
                else:
                    sigma.setdefault(ident, []).extend(unwrapped(one) for one in _literals(actual))
            return sigma

        def site_bindings(hparams: list[str], site_args: tuple[str, ...],
                          site_at: int) -> dict:
            """``{param: literals}`` for one call site of a helper: what the
            site passes at each parameter's position."""
            sigma: dict[str, list[str]] = {}
            for i, param in enumerate(hparams):
                if i >= len(site_args):
                    continue
                actual = site_args[i].strip()
                if re.fullmatch(r"[A-Za-z_$][\w$]*", actual):
                    sigma[param] = [unwrapped(one) for one in _site_literals(text, site_at, actual)]
                else:
                    sigma[param] = [unwrapped(one) for one in _literals(actual)]
            return sigma

        def table_forms(form: str, at: int, meth_raw: str):
            """The template ``form`` read against the literal pair table of
            its zone (C1-2): the receiver of a ``.map(([l, m]) =>`` /
            ``.forEach(([l, m]) =>`` / ``for (const [l, m] of X)``
            destructuring, the ``const <receiver> =`` of literal
            ``[['lens', 'method']]`` tuples above it (the ``.concat``
            tuples beside them), and one of the template's ``${...}`` one
            of the destructured names. One form per tuple, that tuple's
            own element in each destructured name's place, the template's
            other ``${...}`` left wildcards; when ``meth_raw`` names one of
            the names, each form carries its own tuple's element as the
            method. ``(forms, methods)`` -- a method of ``None`` where the
            pair carries none -- or ``None`` when no table takes part. The
            binding destructuring is the one whose own arrow or for-of body
            encloses the call -- the nearest one above with the call in its
            scope, never a sibling construct whose body ended before it
            (ORCH-477)."""
            zone = text[max(0, at - 2500):at]
            zone_at = max(0, at - 2500)
            idents = set(re.findall(r"\$\{([A-Za-z_$][\w$]*)\}", form))
            # the nearest destructuring above the call: walked from the call
            # upwards (ORCH-477), so in a nesting of the same names the inner
            # one -- the one the call really sits in -- binds first.
            for found in reversed(list(_DESTRUCTURING.finditer(zone))):
                names = [one.strip() for one in (found.group(1) or found.group(2) or "").split(",")]
                if not any(one in idents for one in names):
                    continue
                if not _destructuring_holds(
                    text, zone_at + found.start(), at, found.group(1) is not None
                ):
                    continue
                receiver = _receiver_of(zone, found)
                if not receiver:
                    continue
                value = _const_value_above(text, receiver, at)
                pairs = _TABLE_PAIR.findall(value) if value else []
                if not pairs:
                    continue  # no literal tuples: no table binding here
                places = [names.index(one) for one in names if one in idents]
                meth_at = names.index(meth_raw) if meth_raw in names else None
                made: list[str] = []
                methods: list[str | None] = []
                for _quoted, lens, meth in pairs:
                    one_form = form
                    for i in places:
                        if i < 2:
                            one_form = one_form.replace("${%s}" % names[i], (lens, meth)[i])
                    made.append(one_form)
                    methods.append(None if meth_at is None else (lens, meth)[meth_at])
                return made, methods
            return None

        def expanded_template(form: str, at: int) -> list[str]:
            """The template ``form`` with each ``${ident}`` a ``const
            ident =`` string or template literal in an enclosing block
            above the call binds (C1-2 (c)), the binding's own ``${...}``
            kept as wildcards. An identifier none of these binds stays a
            wildcard. The pair tables are ``table_forms``'s, read before
            this fallback."""
            out = [form]
            for ident in dict.fromkeys(re.findall(r"\$\{([A-Za-z_$][\w$]*)\}", form)):
                values = [unwrapped(one) for one in _site_literals(text, at, ident)]
                if not values:
                    continue  # the wildcard stays
                needle = "${%s}" % ident
                out = [one.replace(needle, value) for one in out for value in values]
            return out

        def meth_values(raw: str, sigma: dict[str, list[str]], site_at: int) -> list[str]:
            """The method names a raw ``method:`` value stands for under one
            call site's parameter substitution; empty when it names none."""
            values = [unwrapped(one) for one in _literals(raw)]
            if values:
                return values
            for ident in re.findall(r"[A-Za-z_$][\w$]*", raw):
                if ident in sigma:
                    values.extend(sigma[ident])
                else:
                    values.extend(unwrapped(one) for one in _site_literals(text, site_at, ident))
            if not values:
                # a method bound beside its agent in a pair, as the story
                # review loop binds theirs in `const lenses`
                zone = text[max(0, site_at - 2500):site_at]
                pairs_found = re.findall(r"\['([a-z-]+)',\s*'([a-z0-9-]+)'\]", zone)
                values = [second for _, second in pairs_found[-4:]]
            return values

        for at, callee, args in calls:
            name_expr = args[1] if len(args) > 1 else ""
            meth_raw = _method_raw_of(callee, args)
            wrapped = enclosing(at)
            literals = [unwrapped(one) for one in _literals(name_expr)]
            bound = _parameterised(wrapped[1], literals[0]) if wrapped and len(literals) == 1 else []
            if not wrapped or (literals and not bound):
                # a name the call spells itself; a ``method,`` shorthand
                # resolves through the wrapping helper's own call sites
                sigma = (
                    site_sigma(wrapped[0], wrapped[1], wrapped[2], wrapped[3], meth_raw.strip())
                    if wrapped and meth_raw and re.fullmatch(r"[A-Za-z_$][\w$]*", meth_raw.strip())
                    else {}
                )
                ms = meth_values(meth_raw, sigma, at) if meth_raw else ["ANY"]
                for form in literals:
                    if not _usable(form):
                        continue
                    # The pair table binds first (C1-2): one form per tuple,
                    # the tuple's own element as the method, the template's
                    # own wildcard dropped -- the generic method token
                    # matches the concrete forms two-sided. A ``const``
                    # binding's forms stand alone: the value is one spelling,
                    # and the method names it.
                    paired = table_forms(form, at, meth_raw.strip())
                    if paired is not None:
                        made, paired_ms = paired
                    else:
                        made = expanded_template(form, at) if len(literals) == 1 else [form]
                        paired_ms = None
                    if made == [form]:
                        methods_of.setdefault(form, set()).update(ms or [])
                        continue
                    for index, one in enumerate(made):
                        if not _usable(one):
                            continue
                        if paired_ms is not None and paired_ms[index]:
                            methods_of.setdefault(one, set()).update([paired_ms[index]])
                        else:
                            methods_of.setdefault(one, set()).update(ms or [])
                continue
            if bound:
                # fix-when-step-names-C1-2: the template's parameter
                # interpolations are the helper's own parameters. Where a call
                # site passes a literal, the form is that literal: one form
                # per site, as the bare-name branch's sigma does. Where no
                # site passes a literal, the template keeps its ``${...}``
                # wildcards with the call's own methods, as a name the script
                # spells whole does; an interpolation that is no parameter
                # (LOOP, k, pass, loop) always stays a wildcard.
                _, hparams, body_at, body_end = wrapped
                sigma = (
                    site_sigma(wrapped[0], wrapped[1], wrapped[2], wrapped[3], meth_raw.strip())
                    if meth_raw and re.fullmatch(r"[A-Za-z_$][\w$]*", meth_raw.strip())
                    else {}
                )
                ms_def = meth_values(meth_raw, sigma, at) if meth_raw else ["ANY"]
                emitted = False
                for site_at, site_callee, site_args in site_calls:
                    if site_callee != wrapped[0] or body_at <= site_at < body_end:
                        continue
                    sigma = site_bindings(hparams, site_args, site_at)
                    # A site whose ``method:`` value resolves to nothing
                    # statically borrows the definition's own resolution: the
                    # forms it emits are the template's wildcards, and the
                    # methods they serve are the ones the definition names.
                    ms = (
                        (meth_values(meth_raw, sigma, site_at) or ms_def)
                        if meth_raw else ["ANY"]
                    )
                    forms = [literals[0]]
                    for needle in bound:
                        values = sigma.get(needle[2:-1].strip(), [])
                        if not values:
                            continue  # the wildcard stays
                        forms = [one.replace(needle, value) for one in forms for value in values]
                    # A site whose value for a needle is no literal keeps that
                    # needle a wildcard: its forms are emitted all the same,
                    # with its own methods (C2-1) -- the skip here is what
                    # dropped ``analyze-${id}`` and its like.
                    emitted = True
                    for form in forms:
                        # The pair table binds here too (C1-2): story.js's
                        # review loop is a helper's ``${loop}`` at one place
                        # and the lenses table at the other, and one form per
                        # tuple carries its own method.
                        paired = table_forms(form, at, meth_raw.strip())
                        if paired is not None:
                            made, paired_ms = paired
                            for one, pair_ms in zip(made, paired_ms):
                                if _usable(one):
                                    methods_of.setdefault(one, set()).update(
                                        [pair_ms] if pair_ms else (ms or []))
                            continue
                        if _usable(form):
                            methods_of.setdefault(form, set()).update(ms or [])
                if not emitted:
                    # no call site at all: the call's own form stands, as
                    # the literal branch built it before the binding was read
                    if _usable(literals[0]):
                        methods_of.setdefault(literals[0], set()).update(ms_def or [])
                continue
            _, hparams, body_at, body_end = wrapped
            bare = name_expr.strip()
            if not re.fullmatch(r"[A-Za-z_$][\w$]*", bare) or bare not in hparams:
                continue
            pos = hparams.index(bare)
            for site_at, _site_callee, site_args in site_calls:
                if body_at <= site_at < body_end:
                    continue  # the definition's own inner call
                sigma: dict[str, list[str]] = {}
                for i, param in enumerate(hparams):
                    if i >= len(site_args):
                        continue
                    actual = site_args[i].strip()
                    if re.fullmatch(r"[A-Za-z_$][\w$]*", actual):
                        sigma[param] = [unwrapped(one) for one in _site_literals(text, site_at, actual)]
                    else:
                        sigma[param] = [unwrapped(one) for one in _literals(actual)]
                ms = meth_values(meth_raw, sigma, site_at) if meth_raw else ["ANY"]
                for form in sigma.get(hparams[pos], []):
                    if _usable(form):
                        methods_of.setdefault(form, set()).update(ms or [])
    return [(form, frozenset(ms)) for form, ms in methods_of.items()]


_CACHE: list[tuple[str, frozenset[str]]] | None = None


def all_built_forms() -> list[tuple[str, frozenset[str]]]:
    global _CACHE
    if _CACHE is None:
        _CACHE = built_step_forms()
    return _CACHE


def _selected(span: str) -> bool:
    """Whether a backticked ``## When`` span has the shape of a step name."""
    residue = _PLACEHOLDER.sub("", span)
    if " " in residue or "/" in residue:
        return False  # a command, a phrase or a path is no step name
    if residue.lstrip().startswith("vsdd") or _SUFFIX.search(residue):
        return False  # a command head or a file is no step name
    if len(re.findall(r"[A-Za-z]{2,}", residue)) < 1:
        # a parameter placeholder, a lens or a single word: a step name keeps
        # two letters of its own (`evidence-<n>` keeps `evidence`)
        return False
    return bool(_PLACEHOLDER.search(span) or _NUMBER_FORM.search(span))


def method_tokens(text: str) -> list[str]:
    """The step-name-shaped backticked tokens of a method's ``## When``."""
    return [span for span in re.findall(r"`([^`]+)`", when_section(text)) if _selected(span)]


def _token_regex(token: str) -> str:
    """The method token's own regex (fix-when-step-names-C1-2): every
    ``<...>`` a wildcard, the rest literal."""
    out = []
    last = 0
    for match in _PLACEHOLDER.finditer(token):
        out.append(re.escape(token[last:match.start()]))
        out.append(".+")
        last = match.end()
    out.append(re.escape(token[last:]))
    return "".join(out)


def offending_tokens(text: str, name: str, pairs: list[tuple[str, frozenset[str]]]) -> list[str]:
    """The step-name-shaped tokens of ``name`` no built form serves: a token
    matches a pair when the wildcards agree and the pair's call site passes
    that method -- or any method it cannot name statically. The match is
    two-sided (C1-2): the form's ``${...}`` read as a wildcard against the
    token's literals, or the token's ``<...>`` read as a wildcard against
    the form's whole text, as review-story-diff's generic
    ``review-<lens>-l<n>-p<k>`` matches the concrete forms of story.js's
    pair table."""
    compiled = [(_regex_of(form), form, methods) for form, methods in pairs]

    def served(token: str) -> bool:
        token_regex = _token_regex(token)
        return any(
            (re.fullmatch(regex, token) or re.fullmatch(token_regex, form))
            and (name in methods or "ANY" in methods)
            for regex, form, methods in compiled
        )

    return [token for token in method_tokens(text) if not served(token)]


def _owed_rows() -> list[dict]:
    data = json.loads(OWED.read_text(encoding="utf-8"))
    return data if isinstance(data, list) else []


class TestWhenStepNames(unittest.TestCase):
    """WB-wf-wave-3: the methods' ``## When`` and the shipped scripts agree."""

    def setUp(self):
        self.pairs = all_built_forms()
        self.methods = {path.stem: path.read_text(encoding="utf-8") for path in sorted(METHODS.glob("*.md"))}

    def test_every_when_token_matches_a_script_step(self):
        """Every step-name-shaped token of every ``## When`` is a step name a
        shipped script builds for it."""
        owed = {row["method"] for row in _owed_rows()}
        bad = [
            f"methods/{name}.md names {token}, built by no script"
            for name, text in self.methods.items()
            for token in offending_tokens(text, name, self.pairs)
            if name not in owed
        ]
        self.assertEqual(bad, [], "\n".join(bad))

    def test_a_site_without_a_literal_keeps_its_wildcard(self):
        """A helper called once with a non-literal (ingest.js's ``chain``
        with ``m.id``, once a module) still builds its template's own
        wildcard form: the site whose parameter value is no literal keeps
        the ``${...}``, and a method may name the step (C2-1)."""
        self.assertEqual(
            offending_tokens(
                "## When\nThe `analyze-m-<module>` step.\n",
                "ingest-deepen", all_built_forms()),
            [],
        )

    def test_a_const_out_of_the_call_blocks_is_no_binding(self):
        """The ``const`` binding of a step-name template reads only what an
        enclosing block holds (fix-when-step-names-C1-2): a same-named
        ``const`` of a sibling block that closed before the call binds
        nothing, and the form carries the value the call can see."""
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "sample.js"
            script.write_text(
                "const lens = 'outer'\n"
                "const run = () => {\n"
                "  if (flag) { const lens = 'inner' }\n"
                "  step('agent', `review-${lens}-l1`, '', '',\n"
                "    { phase: 'Review', method: 'review-system' })\n"
                "}\n",
                encoding="utf-8",
            )
            forms = dict(built_step_forms(Path(tmp)))
        self.assertEqual(forms, {"review-outer-l1": frozenset({"review-system"})}, forms)

    def test_the_shipped_lens_tables_bind_their_methods(self):
        """ORCH-477: the binder's output on the shipped scripts is held by
        name, not only the methods' tokens -- story.js's review loop binds
        one concrete form per lens tuple, each with the tuple's own method,
        and the wildcard form the table replaced is built by no script.
        Measured on the base 4570c93e (2026-12-05): the binder answers the
        two concrete forms and no wildcard."""
        forms = dict(all_built_forms())
        self.assertEqual(
            forms.get("review-adversary-l${loop}-p${pass}"),
            frozenset({"review-story-diff"}),
            forms,
        )
        self.assertEqual(
            forms.get("review-security-reviewer-l${loop}-p${pass}"),
            frozenset({"security-review"}),
            forms,
        )
        self.assertNotIn("review-${l}-l${loop}-p${pass}", forms)
        # ORCH-477 part (b): feature.js's READY table is read as a literal
        # list of tuples -- one readiness form per row, each serving the
        # method its call passes, and no generic readiness-${need} form
        # beside them. Measured on the base 4570c93e: 131 forms there, 133
        # here, the departure exactly these four.
        for form in ("readiness-scaffold", "readiness-harness", "readiness-ci"):
            self.assertEqual(forms.get(form), frozenset({"story"}), form)
        self.assertNotIn("readiness-${need}", forms)

    def test_the_pair_table_constructs_bind_one_form_a_tuple(self):
        """ORCH-477: one case per construct of the pair-table binding -- a
        literal list of two tuples (and the ``.concat`` tuples beside it, a
        member-access bracket like ``.includes(k)`` among them no pair), a
        ``for (const [l, m] of X)`` walk, a table call outside any helper
        (the literal branch), a decoy destructuring of the same names above
        the call whose body ends before it, and a nesting of the same names
        where the inner one binds (JavaScript's own). Each expects one form
        per tuple, each with its own method; the decoy binds nothing, and
        the outer ring of the nesting binds nothing."""
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "sample.js"
            script.write_text(
                "const decoy = [['echo', 'ui-review']]\n"
                "decoy.forEach(([l, m]) => note(l, m))\n"
                "const pairs = [['alpha', 'review-story-diff'], ['beta', 'security-review']]\n"
                "  .concat([['gamma', 'ui-review']])\n"
                "  .concat(['zeta', 'ui-review'].includes(k) ? [] : [])\n"
                "const made = pairs.map(([l, m]) => () =>\n"
                "  step('agent', `review-${l}-l1`, '', '',\n"
                "    { phase: 'Review', method: m }))\n"
                "const rows = [['delta', 'security-review']]\n"
                "for (const [l, m] of rows) {\n"
                "  step('agent', `walk-${l}-l1`, '', '',\n"
                "    { phase: 'Walk', method: m })\n"
                "}\n"
                "const tail = [['foxtrot', 'holdout-eval']]\n"
                "const outs = tail.map(([l, m]) =>\n"
                "  step('agent', `tab-${l}-l1`, '', '',\n"
                "    { phase: 'Tab', method: m }))\n"
                "const outer = [['outa', 'ui-review']]\n"
                "const inner = [['inna', 'security-review'], ['innb', 'holdout-eval']]\n"
                "for (const [l, m] of outer) {\n"
                "  for (const [l, m] of inner) {\n"
                "    step('agent', `nest-${l}-l1`, '', '',\n"
                "      { phase: 'Nest', method: m })\n"
                "  }\n"
                "}\n",
                encoding="utf-8",
            )
            forms = dict(built_step_forms(Path(tmp)))
        self.assertEqual(
            forms,
            {
                "review-alpha-l1": frozenset({"review-story-diff"}),
                "review-beta-l1": frozenset({"security-review"}),
                "review-gamma-l1": frozenset({"ui-review"}),
                "walk-delta-l1": frozenset({"security-review"}),
                "tab-foxtrot-l1": frozenset({"holdout-eval"}),
                "nest-inna-l1": frozenset({"security-review"}),
                "nest-innb-l1": frozenset({"holdout-eval"}),
            },
            forms,
        )

    def test_the_owed_list_is_level(self):
        """Every row names a method file whose ``## When`` still offends; a
        method whose tokens all match is taken out by its holder, and a
        method that offends is on a row."""
        problems: list[str] = []
        rows = _owed_rows()
        seen: set[str] = set()
        for row in rows:
            name = row.get("method", "")
            if name not in self.methods:
                problems.append(f"the owed list names methods/{name}.md, which does not exist")
                continue
            seen.add(name)
            if not offending_tokens(self.methods[name], name, self.pairs):
                problems.append(f"methods/{name}.md is level: its holder takes its owed row out")
        for name, text in self.methods.items():
            if name not in seen and offending_tokens(text, name, self.pairs):
                problems.append(f"methods/{name}.md names a step no script builds and is on no owed row")
        self.assertEqual(problems, [], "\n".join(problems))

    def test_the_reviewer_five_name_their_owning_workflows(self):
        """Each of the five names every workflow the step-methods table gives
        it, in backticks, and no workflow whose rows give it nothing."""
        problems: list[str] = []
        for name, owners in FIVE_OWNERS.items():
            when = when_section(self.methods[name])
            for workflow in owners:
                if f"`{workflow}`" not in when:
                    problems.append(f"methods/{name}.md: ## When does not name its owning workflow `{workflow}`")
            for workflow in WORKFLOW_NAMES:
                if workflow not in owners and re.search(rf"`{workflow}`", when):
                    problems.append(
                        f"methods/{name}.md: ## When names `{workflow}`, whose step-methods rows give it nothing"
                    )
        self.assertEqual(problems, [], "\n".join(problems))

    def test_the_starters_carry_the_start_and_restart_sentences(self):
        """ORCH-50: the two starters carry R10's start sentence, and directly
        after it the restart sentence the wave gate's re-set demands."""
        problems: list[str] = []
        for name in rv.STARTERS:
            text = self.methods[name]
            at = text.find(rv.R10)
            if at < 0:
                problems.append(f"methods/{name}.md: lacks the product-start sentence")
                continue
            if not text[at + len(rv.R10):].lstrip().startswith(RESTART):
                problems.append(f"methods/{name}.md: the restart sentence does not follow the start sentence directly")
        self.assertEqual(problems, [], "\n".join(problems))

    def test_the_selector_reads_a_number_form_not_a_digit(self):
        """fix-when-step-names-C1-3: a step name ends in a loop, pass, round
        or batch number form; a bare trailing digit is no step name, so a
        command or a version word in a ``## When`` stays one."""
        self.assertFalse(_selected("python3"))
        self.assertFalse(_selected("sha256"))
        self.assertTrue(_selected("arbitrate-l1"))
        self.assertTrue(_selected("security-r<k>"))


if __name__ == "__main__":
    unittest.main()

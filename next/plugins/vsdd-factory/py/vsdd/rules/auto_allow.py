"""The auto-allow rule ([[rule:auto-allow]]; plan widen wave 1 ``auto-allow.md``).

Approves the plugin's own routine tool calls so that unattended runs do not
stop on permission prompts, at the scope the project chose in
``[hooks.rules.auto-allow] scope``: ``off``, ``core`` or ``extended``. It is
the one mechanism for decision D4.

ORCH-3: every Bash decision is a match of the whole raw command text against
a positive grammar (:func:`read_command`), never a parse that found nothing
dangerous. :func:`shell.parse` is the second gate: a permit needs the parse
to agree call for call (D3). What the grammar does not read meets the
ordinary permission prompt — nothing is refused.

The rule returns :class:`~vsdd.hooks.model.Permit` only; the runner honours a
Permit when no rule returned ``Block`` or ``Advise`` (``emit.finish``, D2),
and a row that rests on another rule's judgement asks that rule through
``ctx.judges`` — so a call a wall or a gate would block is never approved.
"""

from __future__ import annotations

import importlib
import os
import re
from dataclasses import dataclass
from pathlib import Path

from ..hooks import caller as _caller
from ..hooks import registry as _registry
from ..hooks import webcalls as _webcalls
from ..hooks.model import Permit
from ..hooks.shell import first_reading

__all__ = [
    "SCOPES",
    "ARGUMENT_PATTERN",
    "Call",
    "Opt",
    "GIT",
    "FAMILY",
    "READ",
    "read_command",
    "check",
]

#: The scopes, weakest first; a row of scope ``s`` applies when the configured
#: scope's index is at least ``s``'s.
SCOPES = ("off", "core", "extended")

_CORE = SCOPES.index("core")
_EXTENDED = SCOPES.index("extended")

#: The MCP atoms the ``web`` and ``loopback-browser`` rows judge at
#: ``extended`` (3.5): taken from :data:`registry.TOOL_ATOMS`, the one home,
#: never spelled a second time (WR-rules-secrets-11).
_RESEARCH_ATOM = next(
    (atom for atom in _registry.TOOL_ATOMS if "perplexity" in atom), ""
)
_BROWSER_ATOM = next(
    (atom for atom in _registry.TOOL_ATOMS if "playwright" in atom), ""
)

#: The configured command keys approved at ``core`` (D5, decision D39
#: answer 11); the other string keys of ``[commands]`` at ``extended`` — never
#: ``test_report`` (finding P3SEAM-09).
_CORE_COMMAND_KEYS = ("build", "test")
_NEVER_COMMAND_KEYS = ("test_report",)

_MAX_TEXT = 8192


# ============================================================================
# 3.2 The token grammar
# ============================================================================

#: One argument of ORCH-2's grammar, the hook core's one spelling of it
#: (WB-auto-allow-4, finding STACK-hook-core-2): the same object
#: ``hooks/caller.py`` publishes, never a second literal. The lexer below
#: extends the pattern's grammar with the double-quoted literal, the
#: ``&&``/``|`` joiners and the ``2>&1`` dup, which the one-argument pattern
#: does not speak; :func:`_decode` accepts every other token exactly when
#: this pattern matches it. The cross test with hook-core ties the reader to
#: the pattern differentially, over random tokens.
ARGUMENT_PATTERN = _caller.ARGUMENT_PATTERN

#: The same pattern, compiled: the decoder's one acceptance rule
#: (STACK-hook-core-2).
_ARGUMENT_RE = re.compile(ARGUMENT_PATTERN)

_BARE = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_@%+=:,./-")
_BARE_FIRST = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_./")
_CONTROL = frozenset(chr(c) for c in range(0x00, 0x20)) | frozenset(chr(0x7F))
_DOUBLE_FORBIDDEN = frozenset('"$`\\!') | _CONTROL
_SINGLE_FORBIDDEN = frozenset("'") | _CONTROL


@dataclass(frozen=True)
class Call:
    """One call of a :func:`read_command` text. ``args`` holds the decoded
    arguments (quotes removed), ``raw`` the tokens as typed, ``joiner`` the
    operator before the call (``""``, ``"&&"`` or ``"|"``, the first call's is
    ``""``), ``dup`` whether the call's last token is ``2>&1``."""

    program: str
    args: tuple[str, ...]
    raw: tuple[str, ...]
    joiner: str
    dup: bool


def read_command(text: str) -> tuple[Call, ...] | None:
    """The calls of one Bash command text, or ``None``.

    The whole text must match the token grammar: tokens separated by spaces
    or tabs — ``&&``, ``|``, ``2>&1`` and words. A word is a bare word of the
    safe characters (not starting ``=``), or a bare prefix ending ``=``
    followed by one single- or double-quoted literal. A single-quoted literal
    holds no ``'`` and no character below U+0020 or U+007F (ORCH-2's); a
    double-quoted one none of ``" $ ` \\ !`` and no such control character.
    ``&&`` and ``|`` separate calls and never stand first, last or together;
    ``2>&1`` is only the last token of a call. A call's first token is a bare
    word with no ``=``, beginning with a letter, a digit, ``_``, ``.`` or
    ``/``. ``None`` for a text outside the grammar or over 8192 characters;
    never an exception.
    """
    try:
        return _read_command(text)
    except Exception:
        return None


def _read_command(text) -> tuple[Call, ...] | None:
    if not isinstance(text, str):
        return None
    if len(text) > _MAX_TEXT:
        return None
    tokens = _tokenise(text)
    if not tokens:
        return None
    calls: list[Call] = []
    current: list[str] = []
    joiner = ""
    saw_dup = False
    for kind, value in tokens:
        if kind == "sep":
            if not current:
                return None  # first or together
            if not _assemble(current, joiner, calls):
                return None
            current, joiner, saw_dup = [], value, False
            continue
        if kind == "dup":
            if saw_dup:
                return None
            saw_dup = True
            current.append(value)
            continue
        if saw_dup:
            return None  # 2>&1 is only the last token of a call
        current.append(value)
    if not current:
        return None  # the text ends with a separator
    if not _assemble(current, joiner, calls):
        return None
    return tuple(calls)


def _assemble(tokens: list[str], joiner: str, calls: list[Call]) -> bool:
    """Decode one call's tokens onto ``calls``: the first token is a bare
    program word with no ``=``; a trailing ``2>&1`` token (always lexed as
    the dup, never as a bare word) makes ``dup``. False when the call's shape
    is outside the grammar."""
    tokens = list(tokens)
    dup = bool(tokens) and tokens[-1] == "2>&1"
    if dup:
        tokens.pop()
    if not tokens:
        return False
    program = tokens[0]
    if "=" in program or program[0] not in _BARE_FIRST:
        return False
    if any(char not in _BARE for char in program):
        return False  # the program is a plain bare word, never a quoted literal
    args: list[str] = []
    for token in tokens[1:]:
        decoded = _decode(token)
        if decoded is None:
            return False
        args.append(decoded)
    raw = tuple(tokens) + (("2>&1",) if dup else ())
    calls.append(Call(program=program, args=tuple(args), raw=raw, joiner=joiner, dup=dup))
    return True


def _decode(token: str) -> str | None:
    """The decoded value of one raw token: the quotes of one quoted literal
    removed, a bare ``=``-prefixed quote kept. A token that is no
    double-quoted literal is accepted exactly when the core's one-argument
    pattern matches it (STACK-hook-core-2) — the pattern's bare-word,
    single-quoted-literal and ``=``-prefix rules are read from
    :data:`ARGUMENT_PATTERN`, never spelled a second time; the double-quoted
    literal is this rule's own extension and keeps its own rules."""
    start = _quote_start(token)
    if start is not None and start[1] == '"':
        prefix, _quote, body = start
        if any(char in _DOUBLE_FORBIDDEN for char in body):
            return None
        if prefix and (not prefix.endswith("=") or prefix.startswith("=")):
            return None
        return prefix + body
    if _ARGUMENT_RE.fullmatch(token) is None:
        return None
    if start is None:
        return token
    return start[0] + start[2]


def _quote_start(token: str) -> tuple[str, str, str] | None:
    """Split one token into (bare prefix, quote character, quoted body), or
    ``None`` when the token is a plain bare word. The token ends at its own
    closing quote — :func:`_read_raw` cut it there."""
    index, size = 0, len(token)
    while index < size:
        char = token[index]
        if char == "'" or char == '"':
            if size < 2 or token[-1] != char:
                return None
            return token[:index], char, token[index + 1 : size - 1]
        if char not in _BARE:
            return None
        index += 1
    return None


def _tokenise(text: str) -> list[tuple[str, str]]:
    """The tokens of ``text``: ``("sep", "&&"|"|")``, ``("dup", "2>&1")`` and
    ``("word", raw)``. Empty when a character or span is outside the
    grammar."""
    tokens: list[tuple[str, str]] = []
    index, size = 0, len(text)
    while index < size:
        char = text[index]
        if char in " \t":
            index += 1
            continue
        if char == "&":
            if not text.startswith("&&", index):
                return []
            tokens.append(("sep", "&&"))
            index += 2
            continue
        if char == "|":
            tokens.append(("sep", "|"))
            index += 1
            continue
        if text.startswith("2>&1", index):
            tokens.append(("dup", "2>&1"))
            index += 4
            continue
        word, next_index = _read_raw(text, index)
        if word is None:
            return []
        tokens.append(("word", word))
        index = next_index
    return tokens


def _read_raw(text: str, index: int) -> tuple[str | None, int]:
    """One raw word from ``index``: a bare run, or a bare prefix followed by
    one quoted literal. A quoted body ends at its own quote, and one quote
    closes the token — a quote may not run into another quote or a bare word
    (ORCH-2's one-quote rule). ``(None, index)`` when the span is outside the
    grammar."""
    buffer: list[str] = []
    size = len(text)
    while index < size:
        char = text[index]
        if char in " \t" or char == "|" or (char == "&" and text.startswith("&&", index)):
            break
        # ``2>&1`` is recognised only at a token start, by the caller's check
        # above; glued to a word (``pytest -q2>&1``, ``x 12>&1``) the ``>`` is
        # no bare character and the text is outside the grammar (WR-3).
        if char in "'\"":
            quote = char
            body_start = index + 1
            body_end = text.find(quote, body_start)
            if body_end < 0:
                return None, index
            body = text[body_start:body_end]
            forbidden = _SINGLE_FORBIDDEN if quote == "'" else _DOUBLE_FORBIDDEN
            if any(element in forbidden for element in body):
                return None, index
            buffer.append(text[index : body_end + 1])
            index = body_end + 1
            # a quoted literal is followed only by a blank, a joiner or the end
            # (WR-3): the dup glued to the closing quote is, in every shell, the
            # word with the last bare character still attached and a plain
            # ``>&1`` redirect (``'x'2>&1`` runs ``x2``), never ``2>&1``
            if index < size and text[index] not in " \t" and not (
                text.startswith("&&", index) or text[index] == "|"
            ):
                return None, index
            return "".join(buffer), index
        if char not in _BARE:
            return None, index
        buffer.append(char)
        index += 1
    return "".join(buffer), index


# ============================================================================
# 3.3 The option grammar
# ============================================================================

@dataclass(frozen=True)
class Opt:
    """The accepted words of one program's options: ``clusters`` are the
    letters a bundled short option may carry (``-rn``), ``valued`` short
    options that take the next word as their value, ``prefixes`` the long
    options that carry a value attached (``--lines=5``), ``numeric`` the
    whole-match patterns for options that carry a number (``-20``, ``-U3``),
    and ``flags`` the plain words."""

    clusters: str = ""
    valued: tuple[str, ...] = ()
    prefixes: tuple[str, ...] = ()
    numeric: tuple[str, ...] = ()
    flags: tuple[str, ...] = ()


def _words(words: tuple[str, ...], opt: Opt) -> tuple[tuple[str, ...], tuple[str, ...]] | None:
    """Split ``words`` into ``(operands, values)`` by ``opt``, or ``None``:
    left to right, after ``--`` all are operands; a word in ``valued`` takes
    the next as its value; a word in ``flags``, a ``--name=…`` whose prefix is
    in ``prefixes``, a short bundle whose letters are all in ``clusters``, and
    a whole match of a ``numeric`` pattern pass; any other word starting
    ``-`` gives ``None``; the rest are operands."""
    operands: list[str] = []
    values: list[str] = []
    end_of_options = False
    index, count = 0, len(words)
    while index < count:
        word = words[index]
        if end_of_options:
            operands.append(word)
            index += 1
            continue
        if word == "--":
            end_of_options = True
            index += 1
            continue
        if word in opt.valued:
            if index + 1 >= count:
                return None  # the value is missing
            values.append(words[index + 1])
            index += 2
            continue
        if word in opt.flags:
            index += 1
            continue
        if word.startswith("--") and any(word.startswith(prefix) for prefix in opt.prefixes):
            index += 1
            continue
        if word.startswith("--"):
            return None  # a long word is listed, never a cluster bundle (WR-12)
        if word.startswith("-") and len(word) > 1:
            if all(letter in opt.clusters for letter in word[1:]):
                index += 1
                continue
            if any(re.fullmatch(pattern, word) for pattern in opt.numeric):
                index += 1
                continue
            return None
        operands.append(word)
        index += 1
    return tuple(operands), tuple(values)


def _uses_letter(call: Call, letter: str) -> bool:
    """Whether any bare short option of ``call`` carries ``letter``."""
    return any(
        word.startswith("-") and not word.startswith("--") and letter in word[1:]
        for word in call.args
    )


# --- the git table -----------------------------------------------------------

#: The git subcommands auto-allow approves, with their options (plan 3.3).
#: ``add`` and ``commit`` are family ``git-commit``; ``status``, ``diff`` and
#: ``log`` are ``git-read``. The table is an allow-list over this rule's own
#: token grammar, not a reader of what a git command means: ``merge-guard``
#: still judges every call.
GIT: dict[str, Opt] = {
    "add": Opt(clusters="Auvn", flags=("--all", "--update")),
    "commit": Opt(
        clusters="aqv",
        valued=("-m", "-am"),
        prefixes=("--message=",),
        flags=("--all", "--quiet", "--amend", "--no-edit", "--allow-empty"),
    ),
    "status": Opt(
        clusters="sbz",
        prefixes=("--porcelain=",),
        flags=("--short", "--branch", "--porcelain", "-uno", "-uall"),
    ),
    "diff": Opt(
        clusters="wbp",
        numeric=(r"-U\d+",),
        prefixes=("--unified=",),
        flags=("--stat", "--name-only", "--name-status", "--cached", "--staged"),
    ),
    "log": Opt(
        clusters="p",
        valued=("-n",),
        numeric=(r"-\d+",),
        prefixes=("--max-count=", "--format=", "--pretty=", "--since=",
                  "--author=", "--grep="),
        flags=("--oneline", "--stat", "--name-only", "--name-status", "--graph", "--all"),
    ),
}

#: The command family of each git subcommand, as the wall rows' ``commands``
#: name them.
FAMILY: dict[str, str] = {
    "add": "git-commit",
    "commit": "git-commit",
    "status": "git-read",
    "diff": "git-read",
    "log": "git-read",
}

#: The read-only programs of the ``extended`` scope, with their options.
READ: dict[str, Opt] = {
    "ls": Opt(clusters="aAlhRtdFSr", flags=("-1", "--all")),
    "cat": Opt(clusters="nbsveEtTA"),
    "head": Opt(
        clusters="qv",
        valued=("-n", "-c"),
        numeric=(r"-\d+", r"-n[+-]?\d+"),
        prefixes=("--lines=", "--bytes="),
    ),
    "tail": Opt(
        clusters="qv",
        valued=("-n", "-c"),
        numeric=(r"-\d+", r"-n[+-]?\d+"),
        prefixes=("--lines=", "--bytes="),
    ),
    "wc": Opt(clusters="lwcm"),
    "grep": Opt(
        clusters="rnilLcvwxEFPohHsqI",
        valued=("-e", "-A", "-B", "-C", "-m"),
        numeric=(r"-[ABCm]?\d+",),
        prefixes=("--color=", "--include=", "--exclude=", "--exclude-dir="),
        flags=("--line-number", "--ignore-case"),
    ),
    "rg": Opt(
        clusters="nNilcvwxFoSsuHI",
        valued=("-e", "-A", "-B", "-C", "-m", "-g", "-t"),
        numeric=(r"-[ABC]\d+",),
        prefixes=("--color=", "--glob=", "--type="),
        flags=("--line-number", "--ignore-case", "--files-with-matches",
               "--files", "--hidden", "--no-ignore"),
    ),
    "find": Opt(
        valued=("-name", "-iname", "-path", "-type", "-maxdepth", "-mindepth",
                "-newer", "-mtime", "-size"),
        flags=("-print", "-print0", "-prune", "-empty", "-o", "-a", "-not"),
    ),
}

def _listing_opt(name: str) -> Opt:
    """The :class:`Opt` of a listing verb's options, from the family
    module's rows (3.6): the one table, :data:`families.LISTING_OPTIONS`,
    read and never retyped (the finding WR-rules-bash-19). A valued
    option's next word is its value — ``branch --contains HEAD`` lists —
    and rides the word attached (``--sort=...``)."""
    from ..hooks import families as FM

    rows = FM.LISTING_OPTIONS.get(name)
    if rows is None:
        return Opt()
    flags = tuple(sorted(rows["flags"]))
    valued = tuple(sorted(rows["valued"]))
    return Opt(
        numeric=(r"-n\d+",) if name == "tag" else (),
        flags=flags,
        valued=valued,
        prefixes=tuple(f"{option}=" for option in valued
                       if option.startswith("--")),
    )


#: The read verbs of the ``git`` form at ``extended`` (plan wave-3
#: rules-bash 3.6): the listing-form verbs the family table's ``git-read``
#: holds beyond :data:`GIT`, each with its options. ``branch`` and ``tag``
#'s options are the family module's :data:`~vsdd.hooks.families.LISTING`
#: rows; the verbs listed with none take no option word.
GIT_READ: dict[str, Opt] = {
    "show": Opt(clusters="s", numeric=(r"-\d+",),
                flags=("--stat", "--name-only", "--oneline")),
    "rev-parse": Opt(flags=("--short", "--abbrev-ref", "--verify")),
    "rev-list": Opt(valued=("-n",),
                    flags=("--count", "--all", "--first-parent")),
    "ls-files": Opt(clusters="mosdc", flags=("--exclude-standard",)),
    "ls-tree": Opt(clusters="rtl", flags=("--name-only",)),
    "blame": Opt(clusters="wsfn", valued=("-L",)),
    "grep": Opt(clusters="nilLcwEFI", valued=("-e",)),
    "shortlog": Opt(clusters="sne"),
    "branch": _listing_opt("branch"),
    "tag": _listing_opt("tag"),
    "remote": Opt(),
    "stash": Opt(),
    "worktree": Opt(),
    "cat-file": Opt(),
    "describe": Opt(),
    "merge-base": Opt(),
}

#: The options of a ``grep`` that follows a pipe: the letters of ``READ`` but
#: ``r``, one operand and no ``-e``.
_FILTER_GREP = Opt(
    clusters=READ["grep"].clusters.replace("r", ""),
    valued=READ["grep"].valued,
    numeric=READ["grep"].numeric,
    prefixes=READ["grep"].prefixes,
    flags=READ["grep"].flags,
)

_RECURSIVE = ("rg", "find")


# ============================================================================
# The rule
# ============================================================================

def _plugin():
    """The ``gate-guard`` module (its promise, plan 4): the plugin's root and
    name, and the reader of a ``vsdd`` call. ``None`` while the module is
    absent — the one handled exception."""
    try:
        return importlib.import_module("vsdd.rules.gate_guard")
    except ImportError:
        return None


def _scope_of(cfg) -> str | None:
    options = getattr(cfg, "options", None)
    scope = options.get("scope", "off") if isinstance(options, dict) else "off"
    if scope not in SCOPES:
        return None  # configuration validation logs this; the rule permits nothing
    return scope


def check(ctx, cfg):
    """The rule's one entry point (plan 3.1): ``Permit`` when a row of the
    configured scope approves the call, ``None`` when none does — and ``None``
    before the call is read when no row of the scope names the tool."""
    scope = _scope_of(cfg)
    if scope is None:
        return None
    level = SCOPES.index(scope)
    tool = ctx.tool
    rows: list[str] = []
    if tool == "Read":
        rows.append("plugin-read")
    elif tool == "Bash":
        rows.append("vsdd")
        if level >= _CORE:
            rows.extend(["filter", "command", "git"])
        if level >= _EXTENDED:
            rows.extend(["read", "loopback"])
    elif tool in ("Edit", "Write"):
        if level >= _CORE:
            rows.append("edit")
    elif tool == "Workflow":
        if level >= _CORE:
            rows.append("workflow")
    elif tool == "Skill":
        if level >= _CORE:
            rows.append("skill")
    elif tool in ("WebFetch", "WebSearch") or _registry.matches(_RESEARCH_ATOM, tool):
        if level >= _EXTENDED:
            rows.append("web")
    elif _registry.matches(_BROWSER_ATOM, tool):
        if level >= _EXTENDED:
            rows.append("loopback-browser")
    if not rows:
        return None

    try:
        if tool == "Read":
            if _plugin_read(ctx):
                return _permit(scope, ["plugin-read"])
            if level >= _CORE and _scratch_file(ctx):
                if _judges(ctx, "read-walls") and _judges(ctx, "secrets"):
                    return _permit(scope, ["tmp-read"])
            return None
        if tool == "Bash":
            row = ctx.row  # a policy table that does not load leaves (rule.error)
            ids = _bash(ctx, scope, rows, row)
            if ids:
                return _permit(scope, ids)
            return None
        if tool in ("Edit", "Write"):
            if _edit(ctx, level):
                return _permit(scope, ["edit"])
            return None
        if tool == "Workflow" and _workflow(ctx):
            return _permit(scope, ["workflow"])
        if tool == "Skill" and _skill(ctx):
            return _permit(scope, ["skill"])
        if "web" in rows and _web(ctx):
            return _permit(scope, ["web"])
        if "loopback-browser" in rows and _loopback_browser(ctx):
            return _permit(scope, ["loopback-browser"])
        return None
    except (AttributeError, _policy_invalid()):
        raise
    except Exception:
        return None


def _policy_invalid():
    from ..hooks.policy import PolicyInvalid

    return PolicyInvalid


def _permit(scope: str, ids: list[str]) -> Permit:
    return Permit(f"auto-allow ({scope}): {', '.join(ids)}")


def _judges(ctx, rule_id: str) -> bool:
    """Whether the named rule judges this call at full strength (the hook
    core's promise, plan 4). On a core without ``judges`` the call is this
    rule's crash — never a silent no."""
    return ctx.judges(rule_id)


# --- the tool rows ----------------------------------------------------------

def _plugin_read(ctx) -> bool:
    plugin = _plugin()
    if plugin is None:
        return False
    root = Path(getattr(plugin, "PLUGIN_ROOT"))
    target = ctx.target
    if target is None:
        return False
    resolved = Path(os.path.realpath(target))
    for name in ("methods", "templates", "assets", "skills"):
        if _inside(Path(os.path.realpath(root / name)), resolved):
            return True
    return False


# --- the extended web rows (3.5) -----------------------------------------------

_ADDRESS_IN_TEXT_RE = re.compile(r"https?://\S+")


def _plugin_agent(ctx) -> bool:
    """A row of this plugin's own agents — never ``main`` (D12: the main
    session has no web or research tool)."""
    row = ctx.row  # PolicyInvalid leaves: the reading rule's crash
    name = str(row.name)
    if row.get("tool_only"):
        return False
    plugin = _plugin()
    if plugin is None:
        return False
    return name.startswith(f"{getattr(plugin, 'PLUGIN_NAME')}:")


def _own_ports(ctx):
    """The ports of the run's live products (D7), or ``None`` on a fault."""
    try:
        from ..gates.jobs import product_ports

        project = ctx.project
        if project is None:
            return None
        return product_ports(project.root)
    except Exception:
        return None


def _web(ctx) -> bool:
    """The ``web`` row: a plugin agent's WebFetch, WebSearch or research
    call, while ``secrets`` judges the call at full strength."""
    if not _plugin_agent(ctx):
        return False
    return _judges(ctx, "secrets")


def _loopback_browser(ctx) -> bool:
    """The ``loopback-browser`` row: a plugin agent's navigation whose
    ``url`` field, whole, is a loopback address on a port of the run's live
    products, with the row's ``vsdd`` holding ``env``, and ``read-walls`` and
    ``secrets`` judging. No string is searched for addresses inside
    (WR-rules-secrets-6): a ``file:`` url with a loopback address baked into
    its fragment opens a file, and is refused — as is any other string of
    the input that carries an address of its own."""
    if not ctx.tool.endswith("browser_navigate"):
        return False
    if not _plugin_agent(ctx):
        return False
    row = ctx.row
    if "env" not in (row.get("vsdd") or ()):
        return False
    if not (_judges(ctx, "read-walls") and _judges(ctx, "secrets")):
        return False
    ports = _own_ports(ctx)
    if ports is None:
        return False
    tool_input = ctx.tool_input
    url = tool_input.get("url") if isinstance(tool_input, dict) else None
    if not isinstance(url, str) or not url:
        return False
    port = _webcalls.loopback_port(url)  # the whole text, nothing inside it
    if port is None or port not in ports:
        return False
    for text in _input_strings(tool_input):
        if text == url:
            continue
        if _ADDRESS_IN_TEXT_RE.search(text):
            return False
    return True


def _input_strings(value) -> list[str]:
    """Every string of a tool input, at any depth (5.4 S4). The one walker
    lives in :func:`vsdd.hooks.webcalls.input_strings`, public, shared with
    the secrets rule (WR-rules-secrets-C1-3)."""
    return _webcalls.input_strings(value)


def _loopback_form(ctx, call: Call) -> bool:
    """The Bash ``loopback`` row: a curl whose every address is loopback on a
    port of the run's live products, by the closed grammar of
    :mod:`vsdd.hooks.webcalls`, with the row's ``vsdd`` holding ``env`` and
    the ``secrets`` rule judging the call at full strength
    (WR-rules-secrets-4)."""
    if call.dup:
        return False
    project = ctx.project
    if project is None:
        return False
    row = ctx.row  # PolicyInvalid leaves: the reading rule's crash
    if "env" not in (row.get("vsdd") or ()):
        return False
    if not _judges(ctx, "secrets"):
        return False
    ports = _own_ports(ctx)
    if ports is None:
        return False
    return _webcalls.loopback_call(call.program, list(call.args), ports)


def _edit(ctx, level: int) -> bool:
    plugin = _plugin()
    if plugin is None or level < _CORE:
        return False
    name = getattr(plugin, "PLUGIN_NAME")
    row = ctx.row  # PolicyInvalid leaves: the reading rule's crash
    if not str(row.name).startswith(str(name) + ":"):
        return False  # plugin agents only (D6)
    if not (_judges(ctx, "write-scopes") and _judges(ctx, "gate-guard")):
        return False
    literal = ctx.target_literal
    target = ctx.target
    if literal is None or target is None:
        return False
    # a `.git` is never an edit permit's target (ORCH-704): the literal, its
    # resolved form or the call's own spelling resolved (`..` taken against
    # a link) holding a part named `.git`, compared without regard to case,
    # answers no decision before any fact is read
    field = {"NotebookEdit": "notebook_path"}.get(ctx.tool, "file_path")
    typed = ctx.tool_input.get(field)
    spellings = [str(literal), str(target)]
    try:
        if isinstance(typed, str) and typed:
            spellings += [typed, os.path.realpath(os.path.join(ctx.cwd or "", typed))]
    except ValueError:
        return False
    if any(part.casefold() == ".git" for spelling in spellings for part in Path(spelling).parts):
        return False
    if _scratch_file(ctx):
        return True
    if _architect_delta_create(ctx):
        return True
    # the literal counts as typed in its last part (D4): a link outside the
    # worktree that points inside is refused on its own name, though the file
    # resolves in (WR-4, part 7). Of the literal's directories only the part
    # that names the project root is measured resolved (WR-C1-2), so a
    # project reached through a symlinked directory is contained; a link
    # below the root stays as typed and refuses (WR-C2-1)
    measured = _literal_as_measured(ctx, literal)
    return _contained_fact(ctx, measured, resolve=False) and _contained_fact(
        ctx, Path(target)
    )


def _scratch_file(ctx) -> bool:
    """The builder's scratch file (ORCH-468): a file-tool target whose
    every form lies in the temporary directory, read by the very forms
    write-scopes reads, in no factory project, by a plugin agent whose row
    grants ``git-commit`` — the callers whose methods carry the committing
    methods' bullet. A link whose destination is elsewhere, a device path
    and the platform's own paths keep a form of another region and stay
    out, as does a file of a second project that stands under the
    temporary directory. Positive grammar (ORCH-3): a form, project or row
    that cannot be read permits nothing."""
    row = ctx.row  # PolicyInvalid leaves: the reading rule's crash
    plugin = _plugin()
    if plugin is None:
        return False
    if not str(row.name).startswith(str(getattr(plugin, "PLUGIN_NAME")) + ":"):
        return False  # plugin agents only (D6)
    families = row.get("commands") or ()
    if "git-commit" not in families and "*" not in families:
        return False
    if not _tmp_forms(ctx):
        return False
    # a `.git` is never a builder's scratch file (ORCH-704): the literal, its
    # resolved form or any form `_tmp_forms` reads holding a part named
    # `.git`, compared without regard to case, permits nothing; the context
    # is read only as `_tmp_forms` reads it
    from ..hooks import paths

    field = {"NotebookEdit": "notebook_path"}.get(ctx.tool, "file_path")
    value = ctx.tool_input.get(field)
    raw = value if isinstance(value, str) and value else None
    try:
        forms = paths.forms_of(
            ctx.target_literal,
            ctx.project,
            where=ctx.cwd,
            plugin_root=ctx.env.get("CLAUDE_PLUGIN_ROOT", "") or "",
            raw=raw,
        )
        spellings = [str(ctx.target_literal), os.path.realpath(str(ctx.target_literal))]
    except (OSError, ValueError):
        return False
    spellings += [str(form.path) for form in forms] + ([raw] if raw else [])
    if any(part.casefold() == ".git" for spelling in spellings for part in Path(spelling).parts):
        return False
    return _in_no_project(ctx)


def _tmp_forms(ctx) -> bool:
    """The region fact (a1) of the scratch facts (ORCH-468), shared with
    the architect's create fact below: every form of the file-tool target,
    read by the very arguments write-scopes gives :func:`paths.forms_of`
    (rules/write_scopes.py::check), is of region ``tmp`` — and, ruled on
    2026-12-05 (fix-tmp-permits-C1-3), no permit of the scratch facts
    reaches the platform's own folder of the temporary directory, whose
    subfolders hold each session's task outputs and its bundled skills: a
    ``claude-<digits>`` folder directly inside it permits only under its
    ``scratchpad`` of the ruled shape (``-<project>/<session>/scratchpad/``
    — a project's folder there begins with ``-``, the platform's spelling
    of the session's working directory — and the parts under the
    ``scratchpad``), where the platform tells a session to keep its own
    temporary files. A link into that folder is
    that folder: the forms are the resolved ones the fact already reads."""
    from ..hooks import paths

    target = ctx.target_literal
    if target is None:
        return False
    field = {"NotebookEdit": "notebook_path"}.get(ctx.tool, "file_path")
    value = ctx.tool_input.get(field)
    raw = value if isinstance(value, str) and value else None
    forms = paths.forms_of(
        target,
        ctx.project,
        where=ctx.cwd,
        plugin_root=ctx.env.get("CLAUDE_PLUGIN_ROOT", "") or "",
        raw=raw,
    )
    if not forms or any(form.region != "tmp" for form in forms):
        return False
    return _platform_folder_permits(form.path for form in forms)


#: The platform's own folder of the temporary directory (the ruling of
#: 2026-12-05, fix-tmp-permits-C1-3): one component, ``claude-`` and digits
#: — the user id the platform names it under. It is the folder the
#: temporary directory's own spelling holds as the FIRST part below it, not
#: a ``claude-<digits>`` part deeper down a world's own tree
#: (fix-tmp-permits-r2-C1-2).
_PLATFORM_FOLDER_RE = re.compile(r"claude-\d+")

#: The same match unfolded (fix-tmp-permits-r2-C2-3): where the file system
#: folds case at a spelling of the temporary directory, the folder's name
#: meets the call as typed — ``CLAUDE-501`` — and is the platform's own
#: folder still. Derived from :data:`_PLATFORM_FOLDER_RE`, never spelled a
#: second time; kept beside it, for the exact match stands wherever the
#: file system reads case.
_PLATFORM_FOLDER_FOLDED_RE = re.compile(_PLATFORM_FOLDER_RE.pattern, re.IGNORECASE)


def _tmp_folds(base) -> bool:
    """Whether the file system folds case at ``base``, measured at the
    spelling itself, reading only. :func:`paths._folds` does not serve: it
    probes a factory project's root — ``<root>/.FACTORY`` and
    ``<root>/.factory`` one file — and the temporary directory holds no
    ``.factory``, so it answered ``False`` at every spelling of the
    temporary directory and the folded match never ran (finding
    fix-tmp-permits-r2-C2-3). The predicate reads the nearest part of the
    base that has a cased letter and respells it with its case swapped
    under that part's own parent — the part's own, not the base's own,
    which equals it only when the part is the base's last (finding
    fix-tmp-permits-r3-C2-2): it answers ``True`` when the respelling
    exists (:func:`os.path.lexists`) and is the same file as the part
    (:func:`os.path.samefile`, which holds the device equality too — the
    third round's ``st_dev`` line was dead code beside it). What the
    predicate does not measure: a base with no cased part anywhere answers
    ``False`` — nothing can be measured — and a mount point lying between
    that cased part and the base is not seen. A fault of the
    :func:`os.path.samefile` read other than absence raises — the caller's
    refusal; a fault met reading the respelling's own entry
    (:func:`os.path.lexists`) answers ``False``, as absence does."""
    path = Path(base)
    index = next(
        (i for i in range(len(path.parts) - 1, -1, -1)
         if path.parts[i] != path.parts[i].swapcase()),
        None,
    )
    if index is None:
        return False
    component = Path(*path.parts[:index + 1])
    respelt = component.parent / component.name.swapcase()
    if not os.path.lexists(respelt):
        return False
    try:
        same = os.path.samefile(component, respelt)
    except FileNotFoundError:
        return False
    return same


def _platform_folder_permits(form_paths) -> bool:
    """False when a resolved form of the target lies under the platform's
    own folder of the temporary directory — the ``claude-<digits>`` folder
    directly inside it, read against the two resolved spellings of the
    temporary directory (:func:`paths.tmp_root`, :func:`paths.slash_tmp`);
    a ``claude-<digits>`` part deeper than the first below a spelling is no
    such folder (fix-tmp-permits-r2-C1-2). A form of the folder permits
    only under its ``scratchpad`` of the ruled shape
    ``-<project>/<session>/scratchpad/<one or more parts>`` — the project's
    part begins ``-``, the platform's spelling of a session's working
    directory — the place the platform tells a session to keep its own
    temporary files: the scratch facts answer nothing for the sessions'
    task outputs and bundled skills the platform keeps in the rest of the
    folder. The folder's name is matched as the file system reads it: where
    case folds at the spelling (:func:`_tmp_folds`), ``CLAUDE-1234`` is
    the folder too (fix-tmp-permits-r2-C2-3)."""
    from ..hooks import paths

    bases: list[str] = []
    for root in (paths.tmp_root(), paths.slash_tmp()):
        base = str(root)
        if base not in bases:
            bases.append(base)
    for path in form_paths:
        form = Path(os.path.realpath(str(path)))
        for base in bases:
            try:
                below_root = form.relative_to(base)
            except ValueError:
                continue
            parts = below_root.parts
            if parts and (
                _PLATFORM_FOLDER_RE.fullmatch(parts[0])
                or (_tmp_folds(base)
                    and _PLATFORM_FOLDER_FOLDED_RE.fullmatch(parts[0]))
            ):
                if not _scratchpad_permits(parts[1:]):
                    return False
    return True


def _scratchpad_permits(below) -> bool:
    """The exception's own shape (the ruling of 2026-12-05): under the
    platform's folder, ``-<project>/<session>/scratchpad/`` with at least
    one part under the ``scratchpad`` — the ``scratchpad`` the third part
    below the folder and never the last of the form. The project's part
    begins ``-`` (fix-tmp-permits-r2-C1-2): the platform names a project's
    folder by the session's absolute working directory with its separators
    turned to ``-``, so ``bundled-skills``, ``tasks`` and every other top
    folder of the platform's own making stays out."""
    return len(below) >= 4 and below[0].startswith("-") and below[2] == "scratchpad"


def _in_no_project(ctx) -> bool:
    """The project fact (a2) of the scratch facts (ORCH-468), shared with
    the architect's create fact below: the target lies in no factory
    project — its nearest existing ancestor detects none, or the caller's
    own."""
    from .. import project as _project

    probe = Path(os.path.abspath(str(ctx.target_literal)))
    while not probe.exists() and probe.parent != probe:
        probe = probe.parent
    detected = _project.detect(probe)
    if detected is not None:
        project = ctx.project
        if project is None:
            return False
        if os.path.realpath(detected.root) != os.path.realpath(project.root):
            return False  # a file of another factory project: no permit
    return True


def _architect_delta_create(ctx) -> bool:
    """The architect's change analysis (ORCH-493, methods/delta-analysis.md
    step 3): a ``Write`` that CREATES a file under the temporary directory
    — the scratch facts (a1) and (a2) above, shared and not copied — by the
    row ``vsdd-factory:architect``, while the project's one live run is of
    the workflow ``feature``. Nothing wider: an ``Edit``, a ``Write`` over
    an existing file, another agent's row and another workflow get nothing
    here; and a live run that cannot be read, or of which more than one is
    live, permits nothing (ORCH-3, positive grammar)."""
    if ctx.tool != "Write":
        return False
    row = ctx.row  # PolicyInvalid leaves: the reading rule's crash
    plugin = _plugin()
    if plugin is None:
        return False
    if str(row.name) != f"{getattr(plugin, 'PLUGIN_NAME')}:architect":
        return False
    target = ctx.target
    if target is None or os.path.lexists(target):
        return False  # a CREATE: a Write over an existing file gets nothing
    if not _tmp_forms(ctx) or not _in_no_project(ctx):
        return False
    project = ctx.project
    if project is None:
        return False
    try:
        from ..state import runs as _runs

        live = _runs.runs_list(project, live=True)
    except Exception:
        return False
    if len(live) != 1:
        return False  # no live run, or more than one: no permit (ORCH-3)
    return live[0].get("workflow", "") == "feature"


def _literal_as_measured(ctx, literal: str) -> Path:
    """The literal as D4 measures it (WR-C2-1): the shortest ancestor of the
    literal whose realpath is the project root's stands for the root, and the
    rest of the literal joins the root's realpath as typed, symlinks
    unresolved — ``<root>/dirlink/lib.rs`` is measured beside ``dirlink``,
    not where ``dirlink`` resolves. A literal no ancestor anchors is measured
    wholly as typed."""
    path = Path(literal)
    project = ctx.project
    if project is None:
        return path
    real_root = os.path.realpath(project.root)
    anchor = None
    for ancestor in path.parents:  # deepest first; the shallowest match stands
        if os.path.realpath(ancestor) == real_root:
            anchor = ancestor
    if anchor is None:
        return path
    return Path(real_root) / path.relative_to(anchor)


def _contained_fact(ctx, path: Path, resolve: bool = True) -> bool:
    """The one fact of D4 for a file path: inside a story or spike worktree
    that holds the call, or under the state directory ``<root>/.factory``.
    ``resolve=False`` takes the path as typed, symlinks unresolved."""
    project = ctx.project
    if project is None:
        return False
    resolved = Path(os.path.realpath(path)) if resolve else Path(os.path.abspath(path))
    worktree = _worktree_holding(ctx, project)
    if worktree is not None and _inside(worktree, resolved):
        return True
    state = Path(os.path.realpath(Path(project.root) / ".factory"))
    return _inside(state, resolved)


def _worktree_holding(ctx, project, where=None) -> Path | None:
    """The story or spike worktree of ``project`` that holds ``where`` — the
    call's ``where``, or a segment's own (D4) — or ``None``. It is the
    worktree git itself would discover from the place (ORCH-704): the
    nearest ancestor of the resolved ``where`` that holds a ``.git`` entry,
    a file or a folder, is that worktree's root, so a ``.git`` between the
    place and the worktree's root — a nested repository, a forged pointer —
    answers ``None``. And the worktree is answered only where its OWN
    ``.git`` entry is the one of its place (ORCH-750): a worktree classed by
    its place whose entry names another git directory — another story's, a
    forger's own making, ``<root>/.git`` — gets no permit here; the place
    stays a story's for the write scopes and the tests-first rule, which ask
    :func:`_worktree_holding` for no permit of theirs."""
    from .. import project as _project

    where = where or ctx.where
    if not where:
        return None
    detected = _project.detect(where)
    if detected is None or detected.worktree is None:
        return None
    if detected.worktree.kind not in ("story", "spike"):
        return None
    if os.path.realpath(detected.root) != os.path.realpath(project.root):
        return None
    found = Path(os.path.realpath(detected.worktree.path))
    try:
        walked = Path(os.path.realpath(where))
    except (OSError, ValueError):
        return None
    while not os.path.lexists(walked / ".git"):
        if walked.parent == walked:
            return None
        walked = walked.parent
    if walked != found or not _project._real_linked_worktree(walked, project.root):
        return None
    return found


def _inside(root: Path, path: Path) -> bool:
    return path == root or str(path).startswith(str(root) + os.sep)


def _workflow(ctx) -> bool:
    if ctx.agent_type or ctx.agent_id:
        return False  # the main session only
    tool_input = ctx.tool_input
    if set(tool_input) - {"name", "args"}:
        return False
    name = tool_input.get("name")
    if not isinstance(name, str) or not name:
        return False
    plugin = _plugin()
    if plugin is None:
        return False
    prefix = f"{getattr(plugin, 'PLUGIN_NAME')}:"
    if not name.startswith(prefix):
        return False
    stem = name[len(prefix):]
    if not re.fullmatch(r"[a-z][a-z0-9-]*", stem):
        return False
    root = Path(getattr(plugin, "PLUGIN_ROOT"))
    return (root / "workflows" / f"{stem}.js").is_file()


def _skill(ctx) -> bool:
    """The ``skill`` row (``core``): a ``Skill`` call that names one thing
    this plugin ships and nothing else. The input holds ``skill`` and, at
    most, ``args``; the name is ``<plugin>:<stem>``; and the stem is a shipped
    skill (``skills/<stem>/SKILL.md``), for the main session and this
    plugin's own agents, or a shipped workflow (``workflows/<stem>.js``, whose
    command the platform runs through the same tool), for the main session
    only, as the ``workflow`` row. The shipped-file check is the row's guard:
    a name that is no file of this plugin gets no permit. The permit starts
    nothing: a workflow is still started by the tool ``Workflow``, which the
    ``workflow`` row approves and script-origin judges."""
    tool_input = ctx.tool_input
    if set(tool_input) - {"skill", "args"}:
        return False
    name = tool_input.get("skill")
    if not isinstance(name, str) or not name:
        return False
    # the key's presence, not the value's absence: a JSON null is a carried
    # `args` that is no string, not an absent one (fix-skill-row-C1-3)
    if "args" in tool_input and not isinstance(tool_input["args"], str):
        return False
    plugin = _plugin()
    if plugin is None:
        return False
    prefix = f"{getattr(plugin, 'PLUGIN_NAME')}:"
    if not name.startswith(prefix):
        return False
    stem = name[len(prefix):]
    if not re.fullmatch(r"[a-z][a-z0-9-]*", stem):
        return False
    root = Path(getattr(plugin, "PLUGIN_ROOT"))
    if (root / "skills" / stem / "SKILL.md").is_file():
        return _shell_caller(ctx)
    if (root / "workflows" / f"{stem}.js").is_file():
        return not (ctx.agent_type or ctx.agent_id)  # the main session only
    return False


# --- the Bash forms ---------------------------------------------------------

def _shell_caller(ctx) -> bool:
    """A shell caller: a row of this plugin's own agents, or the main
    session's row — never a ``tool_only`` row (the clerk and the planners run
    the tool alone), never an unlisted row (an agent typed ``other`` has no
    row of ours; WR-13)."""
    row = ctx.row  # PolicyInvalid leaves: the reading rule's crash
    if row.get("tool_only"):
        return False
    name = str(row.name)
    if name == "main":
        return True
    plugin = _plugin()
    if plugin is None:
        return False
    return name.startswith(f"{getattr(plugin, 'PLUGIN_NAME')}:")


def _bash(ctx, scope: str, rows: list[str], row) -> list[str]:
    """The Bash rows: the plain ``vsdd`` call belongs to the ``vsdd`` row;
    every other text is read by :func:`read_command` and each of its calls is
    approved by the first form that holds."""
    if ctx.project is None:
        return []
    text = ctx.tool_input.get("command")
    if not isinstance(text, str) or not text:
        return []
    ids: list[str] = []
    command = ctx.command
    if _is_plain_vsdd(command):
        if _vsdd(ctx, scope, command, row):
            ids.append("vsdd")
        return ids
    return _forms(ctx, scope, rows, command, text)


def _is_plain_vsdd(command) -> bool:
    # no handler: a reader that raises is this rule's crash, handled by check (5.1)
    return bool(command) and _caller.is_vsdd_call(command)


def _vsdd(ctx, scope: str, command, row) -> bool:
    plugin = _plugin()
    if plugin is None:
        return False
    if not _caller.is_vsdd_call(command):
        return False
    groups = _groups(ctx, plugin, command.segments[0])
    if not groups:
        return False
    if row.name == "main" and SCOPES.index(scope) < _CORE and "read" not in groups:
        return False  # below core the main session's read-only calls only
    return True


def _groups(ctx, plugin, segment) -> tuple[str, ...]:
    """The granting groups ``gate-guard`` gives one segment: its ``groups``
    when ``tool_call`` recognises the call and the verdict is ``granted``;
    ``()`` when the call is not recognised or not granted (plan 4)."""
    # no handler: P12 promises tool_call raises nothing; if it raises anyway,
    # check's own handling applies (5.1)
    call = plugin.tool_call(segment)
    if call is None:
        return ()
    walls = ctx.project.policy.walls  # PolicyInvalid leaves
    decision = plugin.decide_tool_call(call, ctx.row, walls)
    if getattr(decision, "verdict", "") != "granted":
        return ()
    return tuple(getattr(decision, "groups", ()) or ())


def _forms(ctx, scope: str, rows: list[str], command, text: str) -> list[str]:
    calls = read_command(text)
    if calls is None:
        return []
    if not _shell_caller(ctx):
        return []
    if command is None or command.opaque:
        return []
    if not _agree(command, calls):
        return []
    index = 0
    if (
        len(calls) >= 2
        and calls[0].program == "cd"
        and len(calls[0].args) == 1
        and _cd_target_fixed(calls[0].args[0])
        and calls[1].joiner == "&&"
    ):
        index = 1  # the leading cd approves nothing by itself
    rest = calls[index:]
    approved: list[str] = []
    for position, call in enumerate(calls[index:], start=index):
        segment = command.segments[position]
        if segment.opaque or segment.assignments:
            return []
        form = _approve_one(ctx, scope, rows, call, segment, rest, calls)
        if form is None:
            return []
        if form not in approved:
            approved.append(form)
    return approved


def _cd_target_fixed(argument: str) -> bool:
    """A ``cd`` target no ``CDPATH`` can divert (WR-16): an absolute path, or
    a relative one that starts ``./`` or ``../``. A bare name is refused —
    sh, bash and dash consult ``CDPATH`` first, so the approved directory is
    not the one the call would run in."""
    return argument.startswith(("/", "./", "../"))


def _agree(command, calls: tuple[Call, ...]) -> bool:
    """The parse as second gate (D3): one segment a call, same program, args
    and joiner, no assignment, and no redirect but a dup's ``2>&1``."""
    if command.opaque or len(first_reading(command)) != len(calls):
        return False
    for segment, call in zip(command.segments, calls):
        if segment.opaque or segment.assignments:
            return False
        if segment.program != call.program or segment.args != call.args:
            return False
        if segment.joiner != call.joiner:
            return False
        expected = (("2>&", "1"),) if call.dup else ()
        observed = tuple((redirect.op, redirect.target) for redirect in segment.redirects)
        if observed != expected:
            return False
    return True


def _approve_one(ctx, scope: str, rows: list[str], call: Call, segment,
                 rest: tuple[Call, ...], calls: tuple[Call, ...]) -> str | None:
    """The first form of the call that holds, or ``None``. ``rest`` is the
    call's tail: every call from the leading ``cd`` on, itself first;
    ``calls`` is the whole text's calls."""
    if "filter" in rows and call.joiner == "|" and _filter_form(call):
        return "filter"
    if "loopback" in rows and _loopback_form(ctx, call):
        return "loopback"
    if "command" in rows and _command_form(ctx, scope, call, segment, rest, calls):
        return "command"
    if "git" in rows and _git_form(ctx, scope, call, segment):
        return "git"
    if "read" in rows and _read_form(ctx, call, segment):
        return "read"
    return None


def _filter_form(call: Call) -> bool:
    """A call after a pipe: ``head``, ``tail`` or ``wc`` with options of
    ``READ`` and no operand; or ``grep`` with the options of ``READ`` but
    ``r``, one operand and no ``-e``. Option values are allowed (``tail -n
    20``, ``grep -A 5``); the operand rules stand (WR-1)."""
    if call.program in ("head", "tail", "wc"):
        split = _words(call.args, READ[call.program])
        return split is not None and not split[0]
    if call.program == "grep":
        split = _words(call.args, _FILTER_GREP)
        if split is None or "-e" in call.args:
            return False
        operands, _values = split
        return len(operands) == 1
    return False


def _command_form(ctx, scope: str, call: Call, segment, rest: tuple[Call, ...],
                  calls: tuple[Call, ...]) -> bool:
    """A configured command (D5). A string that reads as one call with no
    ``dup`` matches a call with the same program whose ``raw`` begins with
    its ``raw``; a string of several calls, or one that begins with its own
    ``cd``, matches the text call for call — program, raw, joiner and ``dup``
    (WR-2) — against the calls from the leading ``cd`` on, or against the
    whole text's calls when the string carries its own ``cd`` (the
    remainder's first joiner is the ``&&`` after the ``cd``, the string's is
    empty). Either way the call's ``where`` is the resolved root of the main
    checkout or of a worktree."""
    where_ok = _at_root_or_worktree(ctx, segment.where)
    if not where_ok:
        return False
    project = ctx.project
    for key, value in _configured_commands(project):
        wanted = _command_scope(key)
        if wanted is None or SCOPES.index(scope) < wanted:
            continue
        if not isinstance(value, str) or not value.strip():
            continue
        parsed = read_command(value)
        if parsed is not None and len(parsed) == 1 and not parsed[0].dup:
            want = parsed[0]
            if want.program == call.program and call.raw[: len(want.raw)] == want.raw:
                return True
            continue
        if _same_calls(rest, parsed) or _same_calls(calls, parsed):
            return True
    return False


def _same_calls(rest: tuple[Call, ...], parsed: tuple[Call, ...] | None) -> bool:
    """Whether the calls after a leading ``cd`` equal one configured string's
    calls, call for call (WR-2)."""
    if parsed is None or len(parsed) != len(rest):
        return False
    for position, (got, want) in enumerate(zip(rest, parsed)):
        if got.program != want.program or got.raw != want.raw or got.dup != want.dup:
            return False
        if position and got.joiner != want.joiner:
            return False
    return True


def _configured_commands(project) -> list[tuple[str, object]]:
    """The commands of ``[commands]``, of each ``[[component]]`` and — at a
    hub — of each ``[[repo]]`` entry's override (plan
    widen/wave-4/hub-state.md 3.9). No handler: a configuration reader that
    raises is check's own handling."""
    commands = project.config.get("commands")
    found: list[tuple[str, object]] = []
    if isinstance(commands, dict):
        found.extend(commands.items())
    components = project.config.get("component")
    if isinstance(components, list):
        for component in components:
            if isinstance(component, dict):
                own = component.get("commands")
                if isinstance(own, dict):
                    found.extend(own.items())
    entries = project.config.get("repo")
    if isinstance(entries, list):
        for entry in entries:
            if isinstance(entry, dict):
                own = entry.get("commands")
                if isinstance(own, dict):
                    found.extend(own.items())
    return found


def _command_scope(key: str) -> int | None:
    if key in _CORE_COMMAND_KEYS:
        return _CORE
    if key in _NEVER_COMMAND_KEYS:
        return None
    return _EXTENDED


def _at_root_or_worktree(ctx, where: str) -> bool:
    """``where`` is the resolved root of the main checkout or of a worktree."""
    project = ctx.project
    if project is None or not where:
        return False
    resolved = os.path.realpath(where)
    if resolved == os.path.realpath(project.root):
        return True
    worktree = _worktree_holding(ctx, project, where)
    return worktree is not None and resolved == str(worktree)


def _git_form(ctx, scope: str, call: Call, segment) -> bool:
    if call.program != "git":
        return False
    args = call.args
    if args and args[0] == "-C":
        if len(args) < 3:
            return False
        args = args[2:]
    # the fused ``-C<dir>`` is outside the grammar's forms (WR-12): the
    # subcommand slot then holds ``-C<dir>`` and no table has it
    if not args:
        return False
    sub = args[0]
    opt = GIT.get(sub)
    if opt is not None:
        return _git_table_form(ctx, call, segment, sub, opt, args[1:])
    if SCOPES.index(scope) < _EXTENDED:
        return False
    read_opt = GIT_READ.get(sub)
    if read_opt is None:
        return False
    return _git_table_form(ctx, call, segment, sub, read_opt, args[1:], read=True)


def _git_table_form(ctx, call: Call, segment, sub: str, opt: Opt,
                    words, read: bool = False) -> bool:
    """The ``git`` form over one table: options of the table, operands inside
    the worktree, the row granting the subcommand's family (plan 3.3; the
    extended read form of 3.6, where the family is the family module's
    answer and no operand holds ``:`` — a ``<rev>:<path>`` reads another
    branch's file)."""
    split = _words(words, opt)
    if split is None:
        return False
    operands, _values = split
    where = segment.where
    worktree = _worktree_holding(ctx, ctx.project, where) if where else None
    if worktree is None:
        return False
    for operand in operands:
        if read and ":" in operand:
            return False  # D7: a <rev>:<path> gets no permit
        resolved = os.path.realpath(os.path.join(where, operand))
        if not _inside(worktree, Path(resolved)):
            return False
    row = ctx.row
    families = row.get("commands") or ()
    if read:
        from ..hooks import families as _families

        family_name = _families.family(segment)
        if family_name != "git-read":
            return False
        if not _families.granted(row, "git-read"):
            return False
    else:
        family = FAMILY[sub]
        if family not in families and "*" not in families:
            return False
    if sub in ("add", "commit") and not _judges(ctx, "merge-guard"):
        return False
    return True


def _read_form(ctx, call: Call, segment) -> bool:
    opt = READ.get(call.program)
    if opt is None:
        return False
    split = _words(call.args, opt)
    if split is None:
        return False
    operands, values = split
    where = segment.where
    project = ctx.project
    worktree = _worktree_holding(ctx, project, where) if where else None
    if worktree is None:
        return False
    if not (_judges(ctx, "read-walls") and _judges(ctx, "secrets")):
        return False
    for word in tuple(operands) + tuple(values):
        resolved = os.path.realpath(os.path.join(where, word))
        if not _inside(worktree, Path(resolved)):
            return False
    if _is_recursive(call):
        row = ctx.row
        # The joined list of read-walls (the spike row's list with the
        # ledger entry's, the finding WR-spike-bounds-F2-2), never the row's
        # own alone.
        from .read_walls import deny_list

        denied = deny_list(ctx, row)
        product = _product_classes(project)
        if product is None or any(name in product for name in denied):
            return False
    return True


def _is_recursive(call: Call) -> bool:
    if call.program in _RECURSIVE:
        return True
    if call.program == "ls":
        return _uses_letter(call, "R")
    if call.program == "grep":
        return _uses_letter(call, "r")
    return False


def _product_classes(project) -> tuple[str, ...] | None:
    """The product classes of ``[_product].precedence``, or ``None`` when the
    precedence cannot be read (5.1): the recursive-reader limit then refuses,
    it never allows for want of a measurement (WR-10)."""
    try:
        classes = project.policy.classes
    except Exception:
        return None
    product = classes.get("_product") if isinstance(classes, dict) else None
    if isinstance(product, dict):
        precedence = product.get("precedence")
        if isinstance(precedence, (list, tuple)):
            return tuple(precedence)
    return None

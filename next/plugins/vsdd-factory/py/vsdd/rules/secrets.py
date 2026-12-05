"""The secrets rule ([[rule:secrets]]; plan widen wave 2
``rules-secrets.md``): the one gate over reading, copying, archiving and
printing secrets, and over a secret in a web call or an upload.

The six reason codes of the old ``protect-secrets`` hook are kept (D1), so
the old hook's cases are harvested as written; two of its allow cases flip by
the spec (``env`` and ``env | grep PATH`` print the environment, which holds
secrets). The grammar, for each segment and for the one ``-c`` level of a
shell interpreter (5.4 S1): credentials, listing, variable, files, address,
upload — the first block returns. All else passes without a word; the limit
is written in the rule's spec file.

``vsdd.hooks.webcalls`` is the one reader of addresses; ``reads.read_targets``
the one reader of paths; ``events`` the one home of secret names and token
formats; ``gates.jobs`` the one reader of live ports.
"""

from __future__ import annotations

import os
import re
import tomllib
from fnmatch import fnmatch

from .. import events as _events
from ..globs import glob_regex
from ..hooks import gitcmd
from ..hooks import registry as _registry
from ..hooks import webcalls as _wc
from ..hooks.model import Block
from ..hooks.reads import read_targets
from ..hooks.shell import Segment

__all__ = [
    "SECRET_FILES",
    "TEMPLATE_SUFFIXES",
    "is_secret_file",
    "secret_shaped",
    "named_secret_variables",
    "token_format",
    "EVENT_WEB_CALL",
    "SELFTEST_CASES",
    "check",
]

EVENT_WEB_CALL = "web.call"

#: The built-in secret files (finding P3OPS-16): ``(anchor, glob)`` pairs.
#: ``name`` rows match a path's basename, ``home`` rows the path below the
#: home directory, ``abs`` rows the whole path. The ``.claude`` rows are the
#: spec's "Claude Code's credential files".
SECRET_FILES: tuple[tuple[str, str], ...] = (
    ("name", ".env"),
    ("name", ".envrc"),
    ("name", ".env.*"),
    ("name", ".mcp.json"),
    ("name", "*.pem"),
    ("name", "*.key"),
    ("abs", "/proc/*/environ"),
    ("home", ".aws/**"),
    ("home", ".ssh/**"),
    ("home", ".netrc"),
    ("home", ".docker/config.json"),
    ("home", ".config/gh/**"),
    ("home", ".npmrc"),
    ("home", ".claude/.credentials.json"),
    ("home", ".claude.json"),
    ("home", ".git-credentials"),
    ("home", ".config/git/credentials"),
    ("home", ".cargo/credentials.toml"),
    ("home", ".cargo/credentials"),
    ("home", ".pypirc"),
    ("home", ".gem/credentials"),
    ("home", ".kube/config"),
    ("home", ".config/gcloud/**"),
    ("home", ".azure/**"),
    ("home", ".terraform.d/credentials.tfrc.json"),
    ("home", ".gnupg/**"),
)

#: A ``.env.*`` name ending in one of these is a template, no secret (T2).
TEMPLATE_SUFFIXES = (".example", ".sample", ".template")

#: The read programs whose file words the rule judges (5.4 S1): the plain
#: readers and, by D8, the eight pattern-first programs.
_READ_PROGRAMS = frozenset(
    "cat less more head tail bat xxd od hexdump strings base64 nl cut sort tac diff".split()
) | frozenset({"grep", "egrep", "fgrep", "rg", "awk", "sed", "jq", "yq"})

#: D8's eight, whose first non-option word is a pattern, never a path.
_PATTERN_PROGRAMS = frozenset({"grep", "egrep", "fgrep", "rg", "awk", "sed", "jq", "yq"})

#: COPY (D9: the last word is the destination) and ARCHIVE (D9: exclusions
#: are not reads) programs.
_COPY_PROGRAMS = frozenset({"cp", "mv", "rsync", "scp", "install", "ln"})
_ARCHIVE_PROGRAMS = frozenset({"tar", "zip", "7z", "gzip", "bzip2", "xz", "zstd"})

#: The valued options of the copy programs — each program's short letters
#: and long names that take a value, from the manual pages on this machine
#: and GNU's (cp, mv, ln: ``-S``/``--suffix`` and ``-t``/
#: ``--target-directory``; install adds ``-m``/``--mode``, ``-o``/``--owner``
#: and ``-g``/``--group``). A one-dash word is read letter by letter as
#: getopt reads a cluster: a valued letter takes the rest of the word, or
#: else the next word, and ends the cluster; only a ``t`` read as the option
#: names the destination (the finding WR-rules-bash-C1-7 — ``cp -S.tmp -b
#: src dest`` and ``install -gstaff src dest`` name no target). The
#: unique prefixes of ``--target-directory`` are accepted as GNU's
#: getopt_long accepts them (``--target``, ``--target-dir``, each with
#: ``=`` or a next word). ``rsync`` and ``scp`` have no target option —
#: ``rsync``'s ``-t`` is ``--times`` — so their last operand is the
#: destination.
_TARGET_OPTION_TABLE: dict[str, tuple[frozenset, frozenset]] = {
    "cp": (frozenset({"S", "t"}), frozenset({"--suffix", "--target-directory"})),
    "mv": (frozenset({"S", "t"}), frozenset({"--suffix", "--target-directory"})),
    "ln": (frozenset({"S", "t"}), frozenset({"--suffix", "--target-directory"})),
    "install": (frozenset({"S", "t", "m", "o", "g"}),
                frozenset({"--suffix", "--target-directory", "--mode",
                           "--owner", "--group"})),
}

_TARGET_DIRECTORY_OPTION = "--target-directory"


def copy_operands(name: str, args) -> tuple[list[str], str | None]:
    """The ``(sources, destination)`` of a copy program's arguments, read by
    :data:`_TARGET_OPTION_TABLE`'s grammar, the one reader of the fact (the
    finding WR-rules-bash-C1-7): a one-dash word is read letter by letter,
    a valued letter taking the rest of the word, or else the next word, and
    ending the cluster; a ``t`` read as the option — or a long name that is
    ``--target-directory`` or a unique prefix of it, with ``=`` or a next
    word — names the destination; ``--`` ends the options, whatever follows
    it. Without a target option the last operand is the destination and the
    rest are sources; with one, every operand is a source and the option's
    value is the destination."""
    args = list(args)
    shorts, longs = _TARGET_OPTION_TABLE.get(name, (frozenset(), frozenset()))
    operands: list[str] = []
    destination: str | None = None
    end_of_options = False
    index = 0
    count = len(args)
    while index < count:
        word = args[index]
        index += 1
        if end_of_options:
            operands.append(word)
            continue
        if word == "--":
            end_of_options = True
            continue
        if word.startswith("--") and len(word) > 2:
            option_name = word.partition("=")[0]
            matched = [entry for entry in longs
                       if option_name == entry
                       or (len(option_name) > 2
                           and entry.startswith(option_name))]
            if matched:
                value = word[len(option_name) + 1:] if "=" in word else None
                if value is None and index < count:
                    value = args[index]
                    index += 1
                if _TARGET_DIRECTORY_OPTION in matched and value is not None:
                    destination = value
            continue
        if word.startswith("-") and len(word) > 1:
            letters = word[1:]
            for position, letter in enumerate(letters):
                if letter == "t" and "t" in shorts:
                    rest = letters[position + 1:]
                    if rest:
                        destination = rest
                    elif index < count:
                        destination = args[index]
                        index += 1
                    break
                if letter in shorts:
                    rest = letters[position + 1:]
                    if not rest and index < count:
                        index += 1  # the value stands apart
                    break
            continue
        operands.append(word)
    if destination is None and operands:
        return operands[:-1], operands[-1]
    return operands, destination

_LIST_PROGRAMS = frozenset({"printenv", "set", "export"})
_DECLARE_PROGRAMS = frozenset({"declare", "typeset"})

_VARIABLE_RE = re.compile(r"\$(?:\{([A-Za-z_][A-Za-z0-9_]*)|([A-Za-z_][A-Za-z0-9_]*))")

_MIN_VALUE = 8

_EVERY_PORT = frozenset(range(1, 65536))

#: Where the rule re-reads its own key when the project configuration is
#: invalid (D13): ``[hooks.rules.secrets.secret_globs]`` of the raw file.
_GLOBS_KEYS = ("hooks", "rules", "secrets")
_GLOBS_KEY = "secret_globs"

# The fixes, verbatim (3.1).
FIX_DIRECT = "Read a template (.env.example) instead, or ask the person for the value."
FIX_SHELL = "Check that it exists with ls; ask the person for a value."
FIX_COPY = "Copy a template instead: cp .env.example .env"
FIX_ARCHIVE = "Leave the file out: --exclude=<name> (tar), -x <name> (zip)."
FIX_DUMP = "Print one variable that is no secret: printenv {name}"
FIX_ECHO = 'Do not print it. To test that it is set: [ -n "${name}" ] && echo set'
FIX_CREDENTIAL = "gh and git read the credential themselves. Check the login: gh auth status"
FIX_WEB = "Take the secret out of the address and the query."
FIX_UPLOAD = (
    "An agent uploads only to the product this run started: curl, option and "
    "value as separate words, to http://127.0.0.1:<port>/..."
)
FIX_UNRECORDED_ENV = "Start the product first: vsdd env start --subject <story> --json"
FIX_UNRECORDED = "No product of this run listens there: return blocked."

_CODE_FIX = {
    "env_file_copy": FIX_COPY,
    "env_file_archive": FIX_ARCHIVE,
    "env_file_read_shell": FIX_SHELL,
}

#: The web tools the registry's atoms name (one home, WR-rules-secrets-11):
#: the two built-in web tools, the research tools and the browser navigation
#: tools of :data:`vsdd.hooks.registry.TOOL_ATOMS`.
_WEB_ATOMS = tuple(
    atom
    for atom in _registry.TOOL_ATOMS
    if atom.startswith("Web") or "perplexity" in atom or "playwright" in atom
)


# ============================================================================
# The names of 3.2
# ============================================================================

def secret_shaped(name: str) -> bool:
    """Whether a variable's *name* is secret-shaped: ``NAME=x`` matches
    :data:`vsdd.events.SECRET_NAME_RE`."""
    if not isinstance(name, str):
        return False
    return _events.SECRET_NAME_RE.fullmatch(name + "=x") is not None


def named_secret_variables(ctx) -> frozenset:
    """The secret variables whose names look ordinary: the key variables of
    the flag source while flags are on (``flags.key_env``; 3.2, D12) —
    empty otherwise. Beside :func:`secret_shaped`, one name judgment."""
    return _flag_key_names(ctx)


#: The fix of a named key variable (3.6), one home here; ``KEYREF`` is
#: replaced with the variable's name, the rest stands.
FLAG_KEY_FIX = (
    "No command of yours needs it: the gates and vsdd env start give every "
    "command its flag values without the key. To test that it is set: "
    '[ -n "${KEYREF:+set}" ] && echo set'
)


def _flag_key_use_re(name: str):
    """The use of one key variable in shell text (5.4, the third fact):
    ``$NAME`` and ``${NAME}`` with its expansions, ``${NAME:-x}`` among
    them; ``${NAME:+set}`` and ``${NAME+set}`` print no value and pass."""
    body = re.escape(name)
    return re.compile(rf"\$(?:{body}(?![A-Za-z0-9_])|\{{{body}(?![A-Za-z0-9_])(?!:?\+))")


def _flag_key(ctx):
    """The rule's flags half (F-KEY; 3.6, 5.4): a ``Block`` naming the key
    variable when the command's text names one as ``$NAME`` or ``${NAME}``,
    over the text of every segment of the command, opaque ones included.
    ``None`` while flags are not on or no key variable is named."""
    named = _flag_key_names(ctx)
    if not named:
        return None
    command = ctx.command
    if command is None:
        return None
    for segment in command.segments:
        for name in sorted(named):
            if _flag_key_use_re(name).search(segment.text):
                return _block(
                    "flag_key_named",
                    f"the command names {name}, a key variable of the flag source "
                    "(flags.key_env)",
                    FLAG_KEY_FIX.replace("KEYREF", name),
                )
    return None


def _flag_key_names(ctx) -> frozenset:
    """The key variables of the flag source (F-KEY, D12): the names
    ``flags.key_env`` holds while flags are on, read with the tool's loader
    and, while the configuration is invalid, by ``tomllib`` from the file
    as it stands. Never raises; empty when there is nothing to read."""
    try:
        project = ctx.project
    except Exception:
        return frozenset()
    if project is None:
        return frozenset()
    try:
        config = project.config
        if config is not None and getattr(project, "config_error", None) is None:
            from ..flags.story_checks import key_variables

            return key_variables(config)
    except Exception:
        pass
    try:
        import tomllib

        from ..project import CONFIG_NAME

        path = project.state_dir / CONFIG_NAME
        table = tomllib.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return frozenset()
    named: set[str] = set()
    for keys in (table.get("flags", {}), (table.get("flags", {}) or {}).get("approved", {})):
        if not isinstance(keys, dict):
            continue
        value = keys.get("key_env", ())
        if isinstance(value, str):
            value = [value] if value else []
        if isinstance(value, list):
            named.update(str(one) for one in value if isinstance(one, str))
    return frozenset(named)


def token_format(text: str) -> bool:
    """Whether the text holds a match of one of ``events.TOKEN_PATTERNS``
    that begins the text or follows a character outside ``[A-Za-z0-9_-]``,
    and holds a digit (D5)."""
    if not isinstance(text, str):
        return False
    for pattern in _events.TOKEN_PATTERNS:
        for match in pattern.finditer(text):
            token = match.group(0)
            if not any(character.isdigit() for character in token):
                continue
            if match.start() == 0:
                return True
            before = text[match.start() - 1]
            if not (before.isalnum() or before in "_-"):
                return True
    return False


def is_secret_file(path: str, *, home: str, root: str = "", globs=()) -> str | None:
    """The glob that matched ``path``, or ``None``; never raises. The
    absolute form of the path and its realpath are both judged; an existing
    directory is judged as ``<dir>/_``, so its own row (``.ssh/**``) can
    match it."""
    try:
        return _judge_forms(str(path), home or "", root or "", tuple(globs or ()))
    except Exception:
        return None


def _judge_forms(path: str, home: str, root: str, globs) -> str | None:
    forms: list[str] = []
    for candidate in (os.path.abspath(path), _real(path)):
        if candidate not in forms:
            forms.append(candidate)
        if os.path.isdir(candidate):
            joined = os.path.join(candidate, "_")
            if joined not in forms:
                forms.append(joined)
    for candidate in forms:
        hit = _judge_one(candidate, home, root, globs)
        if hit is not None:
            return hit
    return None


def _real(path: str) -> str:
    try:
        return os.path.realpath(path)
    except Exception:  # pragma: no cover - realpath hardly fails
        return path


def _judge_one(candidate: str, home: str, root: str, globs) -> str | None:
    folded = candidate.casefold()
    base = os.path.basename(candidate)
    templated = base.casefold().endswith(TEMPLATE_SUFFIXES)
    for anchor, glob in SECRET_FILES:
        if templated and glob == ".env.*":
            continue
        if anchor == "name":
            if _glob_hits(glob, base.casefold()):
                return glob
            continue
        if anchor == "home":
            for tail in _tails_below(candidate, home):
                if _glob_hits(glob, tail.casefold()):
                    return glob
            continue
        if _glob_hits(glob, folded):
            return glob
    return _configured_hit(candidate, home, root, globs)


def _glob_hits(glob: str, folded_text: str) -> bool:
    try:
        return glob_regex(glob.casefold()).fullmatch(folded_text) is not None
    except Exception:
        return glob.casefold() == folded_text


def _tails_below(candidate: str, base: str) -> list[str]:
    """The path below ``base``; with no base, every tail below an ancestor,
    so the home rows match at any depth (5.1 row 5)."""
    if base:
        normalized = candidate.rstrip(os.sep)
        base_norm = os.path.abspath(base).rstrip(os.sep)
        if normalized == base_norm:
            return []
        if normalized.startswith(base_norm + os.sep):
            return [normalized[len(base_norm) + 1:]]
        return []
    parts = candidate.split(os.sep)
    return [os.sep.join(parts[index:]) for index in range(1, len(parts))]


def _configured_hit(candidate: str, home: str, root: str, globs) -> str | None:
    """D3: a configured glob beginning ``~/`` matches below ``home``, one
    beginning ``/`` the whole path, any other below the project root."""
    for glob in globs:
        if not isinstance(glob, str) or not glob:
            continue
        if glob.startswith("~/"):
            for tail in _tails_below(candidate, home):
                if _glob_hits(glob[2:], tail.casefold()):
                    return glob
            continue
        if glob.startswith("/"):
            if _glob_hits(glob, candidate.casefold()):
                return glob
            continue
        if root:
            for tail in _tails_below(candidate, root):
                if _glob_hits(glob, tail.casefold()):
                    return glob
    return None


# ============================================================================
# 3.1 the rule
# ============================================================================

def check(ctx, cfg):
    """The rule's one entry point: ``Block`` or ``None``. A policy fault (a
    wall row that does not load) or a fault of ``reads`` leaves: the runner
    answers ``policy_invalid`` and the call is the rule's ``rule_error`` —
    never a silent pass."""
    if ctx.tool == "Bash":
        block = _flag_key(ctx)  # flags-story: a key variable named, before the walk (F-KEY)
        if block is not None:
            return block
        return _check_bash(ctx, cfg)
    if ctx.tool in ("Read", "Grep"):
        return _check_path_tool(ctx, cfg)
    if _is_web_tool(ctx.tool):
        return _check_web_tool(ctx, cfg)
    return None


def _is_web_tool(tool: str) -> bool:
    return any(_registry.matches(atom, tool) for atom in _WEB_ATOMS)


def _home(ctx) -> str:
    return ctx.env.get("HOME") or ""


def _root(ctx) -> str:
    try:
        project = ctx.project
    except Exception:
        return ""
    if project is None:
        return ""
    return str(getattr(project, "root", "") or "")


def _globs_of(ctx, cfg) -> tuple:
    """The configured ``secret_globs``: the loader's view through the rule's
    own table; when the configuration is invalid, read raw from the file
    (D13) — the built-in list alone when that is not TOML either."""
    try:
        options = getattr(cfg, "options", None)
        if isinstance(options, dict) and options.get("secret_globs") is not None:
            globs = options.get("secret_globs")
            if isinstance(globs, (list, tuple)):
                return tuple(globs)
        project = ctx.project
        if project is None or project.config_error is None:
            return ()
        from ..project import CONFIG_NAME

        path = project.state_dir / CONFIG_NAME
        table = tomllib.loads(path.read_text(encoding="utf-8"))
        for key in _GLOBS_KEYS:
            table = table.get(key, {}) if isinstance(table, dict) else {}
        globs = table.get(_GLOBS_KEY, ()) if isinstance(table, dict) else ()
        if isinstance(globs, (list, tuple)):
            return tuple(globs)
        return ()
    except Exception:
        return ()  # a file that is not TOML, a read fault: the built-ins alone


def _secret_values(ctx, named) -> list[str]:
    """The environment's secret values, raw and percent-encoded, that a web
    call may carry (D4): a secret-named variable of eight characters or
    more, with the names a caller plants (:func:`named_secret_variables`,
    the flag key variables) folded into the one mask list
    (WR-rules-secrets-F2-1). The one home is
    :func:`vsdd.events.secret_values`, which never raises on a lone
    surrogate."""
    return _events.secret_values(ctx.env or {}, names=sorted(named))


# --- Read and Grep ------------------------------------------------------------


def _check_path_tool(ctx, cfg) -> Block | None:
    field = "file_path" if ctx.tool == "Read" else "path"
    value = ctx.tool_input.get(field)
    if not isinstance(value, str) or not value:
        return None  # names nothing (5.1 row 1)
    # the literal, resolved against the call's cwd (WR-rules-secrets-18 part
    # 6): a relative Grep path names a file beside the call, never beside this
    # process
    literal = ctx.target_literal
    candidate = str(literal) if literal is not None else value
    hit = is_secret_file(
        candidate, home=_home(ctx), root=_root(ctx), globs=_globs_of(ctx, cfg)
    )
    if hit is None:
        return None
    return _block(
        "env_file_read_direct", f"{value} is a secret file ({hit}).", FIX_DIRECT
    )


# --- Bash ---------------------------------------------------------------------


def _check_bash(ctx, cfg) -> Block | None:
    command = ctx.command
    if command is None:
        return None
    agent = _agent_row(ctx)  # a policy fault leaves (3.1)
    named = named_secret_variables(ctx)
    # Every segment of the walk — the command's own and what each segment
    # runs inside itself, the parser's reading — is judged, and each level
    # with its own neighbours: a segment's pipe peers are the segments of
    # the level it stands in, never an outer one (the finding
    # WR-rules-bash-6: the flat walk made an inner env's neighbour an outer
    # wc).
    level = list(command.segments)
    exported: dict[str, str] = {}
    while level:
        for index, seg in enumerate(level):
            block = _check_segment(ctx, cfg, seg, agent, named, level, index,
                                   exported)
            if block is not None:
                return block
            exported.update(_config_exports(seg))
        following: list[Segment] = []
        for segment in level:
            if segment.inner is not None:
                following.extend(segment.inner)
        level = following
    return None


#: The environment names whose value points a curl or wget at its own
#: configuration (the finding WR-rules-bash-18).
_WEB_CONFIG_ENVS = frozenset({"HOME", "CURL_HOME", "XDG_CONFIG_HOME", "WGETRC"})

_EXPORT_PROGRAMS = frozenset({"export", "declare", "typeset", "set", "env"})

_ASSIGNMENT_WORD = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)=(.*)", re.DOTALL)


def _config_exports(seg: Segment) -> dict[str, str]:
    """The web-config environment names an ``export``-ish segment puts into
    the environment for the segments after it (``export HOME=.; curl URL``),
    with their values as typed; a value with an expansion is carried as it
    stands and judged unreadable where it is used."""
    program = os.path.basename(seg.program) if seg.program else ""
    found: dict[str, str] = {}
    if program in _EXPORT_PROGRAMS:
        for word in seg.args:
            match = _ASSIGNMENT_WORD.match(word)
            if match is not None and match.group(1) in _WEB_CONFIG_ENVS:
                found[match.group(1)] = match.group(2)
    return found


def _agent_row(ctx) -> bool:
    """Whether the caller is an agent row (D10): every row but ``main``."""
    return ctx.row.name != "main"


def _check_segment(ctx, cfg, seg: Segment, agent: bool, named, peers, index,
                   exported: dict | None = None) -> Block | None:
    if agent and seg.program:
        name = os.path.basename(seg.program)
        if name in ("curl", "wget", "http"):
            _log_addresses(ctx, seg, named)  # before the verdict (3.3)
    hit = _credential_block(seg)
    if hit is not None:
        return hit
    hit = _listing_block(ctx, seg, peers, index)
    if hit is not None:
        return hit
    hit = _variable_block(seg, named)
    if hit is not None:
        return hit
    hit = _files_block(ctx, cfg, seg, exported)
    if hit is not None:
        return hit
    if agent and seg.program:
        hit = _address_block(ctx, seg, named)
        if hit is not None:
            return hit
        hit = _upload_block(ctx, seg)
        if hit is not None:
            return hit
    return None


# --- credentials (X6) -----------------------------------------------------------


def _credential_block(seg: Segment) -> Block | None:
    name = os.path.basename(seg.program)
    args = seg.args
    if name == "gh" and len(args) >= 2 and args[0] == "auth":
        sub = args[1]
        if sub == "token":
            return _block(
                "credential_print", "gh auth token prints the credential.", FIX_CREDENTIAL
            )
        if sub == "status":
            for word in args[2:]:
                if word == "--show-token" or (
                    word.startswith("-")
                    and not word.startswith("--")
                    and "t" in word[1:]
                ):
                    return _block(
                        "credential_print",
                        "gh auth status with -t or --show-token prints the credential.",
                        FIX_CREDENTIAL,
                    )
        return None
    if name == "git" and args:
        # The one reader of a git call (D11's test; the plan's hunk): the
        # verb and its first operand, so a credential call behind a global
        # option is read too.
        call = gitcmd.read(seg)
        if call is None:
            return None
        if call.verb == "credential" and call.operands \
                and call.operands[0] == "fill":
            return _block(
                "credential_print", "git credential fill prints the credential.", FIX_CREDENTIAL
            )
        if call.verb.startswith("credential-"):
            return _block(
                "credential_print", f"git {call.verb} reads the credential.", FIX_CREDENTIAL
            )
        return None
    if name.startswith("git-credential-"):
        return _block("credential_print", f"{name} reads the credential.", FIX_CREDENTIAL)
    return None


# --- the environment listings (X5, W3) ------------------------------------------


_ASSIGNMENT_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=.*")

#: The words that may stand before ``env`` in a LIST form (part 1 of
#: WR-rules-secrets-18): the leading assignments and the shell's own
#: ``command`` prefix.
_LIST_LEAD_WORDS = frozenset({"command"})


def _listing_text_program(words: list[str]) -> tuple[str, list[str]] | None:
    """The program and its remaining words of a segment the parse gave no
    program: the first word after the leading assignments and a ``command``
    prefix (part 1 of WR-rules-secrets-18)."""
    index = 0
    while index < len(words) and (
        words[index] in _LIST_LEAD_WORDS or _ASSIGNMENT_RE.match(words[index])
    ):
        if _ASSIGNMENT_RE.match(words[index]) and words[index] not in _LIST_LEAD_WORDS:
            index += 1
            continue
        index += 1
    if index >= len(words):
        return None
    return os.path.basename(words[index]), words[index + 1 :]


#: The ``env`` options whose next word is a value, never a command (part 1
#: of WR-rules-secrets-18 and WR-rules-secrets-C1-1): ``env -u FOO`` and
#: ``env -C /tmp`` dump, they run nothing. ``-S`` always means a command.
_ENV_VALUED_OPTIONS = frozenset({"-u", "--unset", "-C", "--chdir", "-P", "-L", "-U"})

#: The valued letters of a short-option cluster, by the same reading
#: (WR-rules-secrets-18 part 4): ``env -0u FOO`` dumps. ``-i`` and ``-0``
#: and the letters of an unknown word are flags.
_ENV_VALUED_LETTERS = frozenset("uCPLU")

#: env's informational options (WR-rules-secrets-C2-2): they print no
#: environment and exit, so they are no listing and pass.
_ENV_INFO_OPTIONS = frozenset({"--version", "--help"})


def _env_is_listing(words: list[str]) -> bool:
    """Whether the words after ``env`` leave the dump form: flags, option
    values and assignments only, with no command of its own. The value of
    ``-u``/``--unset``, ``-C``/``--chdir``, ``-P`` and ``-L``/``-U`` steps
    over like a flag's, so ``env -u FOO`` dumps, and a cluster is walked
    letter by letter, so ``env -0u FOO`` dumps too and ``env --unset=FOO``
    steps over its ``=`` value with the same walk; ``-S`` means a command,
    and ``--version``/``--help`` print no environment at all."""
    index = 0
    count = len(words)
    while index < count:
        word = words[index]
        index += 1
        if _ASSIGNMENT_RE.match(word):
            continue
        if not word.startswith("-"):
            return False  # a command of its own: env runs it
        if word in _ENV_INFO_OPTIONS:
            return False  # prints no environment (WR-rules-secrets-C2-2)
        if word in _ENV_VALUED_OPTIONS:
            index += 1  # the option's value is not a command
            continue
        if word == "-S" or word.startswith("--split-string"):
            return False  # -S means a command
        for position, letter in enumerate(word.lstrip("-")):
            if letter in _ENV_VALUED_LETTERS:
                if position == len(word.lstrip("-")) - 1:
                    index += 1  # the value is the next word
                break  # the rest of the word is the value either way
            # else: a flag letter, walk on
    return True


def _is_listing(seg: Segment) -> bool:
    """A LIST form (3.1): the bare ``env`` — whose parse carries no program —
    alone, after leading assignments or behind ``command``, and with no
    command of its own: flags, option values and assignments only, so
    ``env -0`` dumps and ``env FOO=1 pytest -q`` runs ``pytest``
    (WR-rules-secrets-18 parts 1 and 7). ``printenv``, ``set`` or ``export``
    with no argument, ``export -p``, or ``declare``/``typeset`` bare or with
    exactly ``-x``, ``-p``, ``-xp`` or ``-px``."""
    if not seg.program:
        words = seg.text.split()
        found = _listing_text_program(words)
        if found is None:
            return False
        program, rest = found
        if program != "env":
            return False
        return _env_is_listing(rest)
    program = os.path.basename(seg.program)
    if program == "env":
        # ``env`` with a command of its own is that command, not a dump
        return _env_is_listing(list(seg.args))
    if seg.args:
        if program == "export" and tuple(seg.args) == ("-p",):
            return True
        if program in _DECLARE_PROGRAMS and tuple(seg.args) in (
            ("-x",), ("-p",), ("-xp",), ("-px",)
        ):
            return True
        return False
    return program in _LIST_PROGRAMS or program in _DECLARE_PROGRAMS


def _listing_block(ctx, seg: Segment, peers, index: int) -> Block | None:
    if not _is_listing(seg):
        return None
    followed = _next_after_pipe(peers, index)
    if followed is not None:
        name = os.path.basename(followed.program) if followed.program else ""
        if name in ("grep", "egrep", "fgrep", "rg"):
            return _block(
                "secret_var_grep",
                "Printing the environment through a grep prints every secret it holds.",
                FIX_DUMP.format(name=_plain_name(ctx)),
            )
        if name == "wc":
            return None  # a counter: only counts leave the call
    return _block(
        "env_dump",
        "The environment holds secrets; printing all of it prints them too.",
        FIX_DUMP.format(name=_plain_name(ctx)),
    )


def _next_after_pipe(peers, index: int):
    """The segment after the segment at ``index`` when they are joined by a
    ``|`` — within the segment's own level, outer or inner
    (WR-rules-secrets-12)."""
    try:
        if index + 1 < len(peers) and peers[index + 1].joiner == "|":
            return peers[index + 1]
    except Exception:
        return None
    return None


def _plain_name(ctx) -> str:
    """A variable name that is no secret, for the listing fix (T16 runs it)."""
    env = ctx.env or {}
    ordered = sorted(env)
    if "HOME" in ordered and not secret_shaped("HOME"):
        return "HOME"
    for name in ordered:
        if not secret_shaped(name):
            return name
    return "<NAME>"


# --- the secret variables (X4, W3, D4) --------------------------------------------


def _variable_block(seg: Segment, named) -> Block | None:
    name = os.path.basename(seg.program)
    if name in ("echo", "printf"):
        for word in seg.args:
            for variable in _variables_named(word, named):
                return _block(
                    "secret_var_echo",
                    f"The argument prints the value of {variable}, a secret variable.",
                    FIX_ECHO.format(name=variable),
                )
    elif name == "printenv":
        for word in seg.args:
            if word.startswith("-"):
                continue
            if secret_shaped(word) or word in named:
                return _block(
                    "secret_var_echo",
                    f"printenv {word} prints the value of a secret variable.",
                    FIX_ECHO.format(name=word),
                )
    return None


def _variables_named(word: str, named):
    """The secret variable names a word's ``$N`` / ``${N`` forms name (D4).
    ``${N+...}`` and ``${N:+...}`` print no value and count nowhere."""
    for match in _VARIABLE_RE.finditer(word):
        name = match.group(1) or match.group(2)
        if name is None:
            continue
        if match.group(1) is not None:
            rest = word[match.end(): match.end() + 2]
            if rest.startswith("+") or rest.startswith(":+"):
                continue
        if secret_shaped(name) or name in named:
            yield name


# --- the files (X1 to X3, W1, W2, D8 to D10) ---------------------------------------


#: The file words of a ``curl`` or ``wget`` segment — the net, which reads
#: no option table and no option grammar at all: it imports nothing of
#: ``webcalls``' tables or places, and judges every word from its spelling
#: alone (widen-rules-secrets-r4-C1-1 through r4-C2-3, settled by the fifth
#: round; the sixth took the writer's-value exemption out for curl).
#: Every word after the program word is searched but two exemptions, judged
#: from the spelling:
#:
#: - an address — a word that begins ``http://`` or ``https://`` in any
#:   case — is no file word and gives no candidate; a ``file:`` address is
#:   never exempt, and its path is a candidate;
#: - for wget only, a word directly after a *writer word*, when it begins
#:   with no ``-`` and holds no ``:``, no ``{`` and no ``[``. A writer word
#:   is exactly ``--output-document``, ``--output-file``,
#:   ``--append-output`` or ``--ca-certificate``, or a word of one leading
#:   ``-`` whose last character is ``O``, ``o`` or ``a``. (The CA bundle is
#:   a writer's value though it is read: it is read for the handshake and
#:   neither sent nor printed.) wget has no address scheme that reads a
#:   local file, so a word that falls out of an option's value is an
#:   address of the network, and the word after a writer word is the file
#:   wget writes.
#:
#: curl keeps no writer's exemption (widen-rules-secrets-r5-C1-1): a
#: config curl may read with no word of the command saying so — a
#: ``.curlrc`` found through ``HOME``, ``CURL_HOME`` or ``XDG_CONFIG_HOME``
#: — can set ``proto-default``, and an operand after a writer word is then
#: read from disk as a ``file:`` address. The ways a shell can set those
#: names — a prefix assignment, ``env``, ``export``, ``set -a``,
#: ``declare -x``, a sourced script — leave no trace in the command's
#: words, and a condition grown to read them is the mechanism every round
#: of the unit refuted; so the exemption stands down altogether: for curl
#: every word but an address is searched, whoever its option was. The
#: measured cost is accepted: a download to a name that is a secret class
#: (``-o ca.pem``, ``--cacert ca.pem``, ``-o .env``) is refused; the way
#: out is the person running the command themselves, or a name that is no
#: secret class.
#:
#: From each searched word the file names it can carry are taken by its
#: characters alone: the word itself; every suffix from its third character
#: on when it begins with exactly one ``-``; what follows the first ``=``
#: when it begins ``--``, and, inside that value, what follows every further
#: ``=``; inside each of those, what follows every ``@`` and
#: every ``<``, both to the end and to the next ``,``, ``;`` or quote pair;
#: in a word that holds a ``{``, every run of characters between ``{``, ``,``
#: and ``}`` as typed; and the path of a ``file:`` address. The word as
#: typed goes once through :func:`reads.read_targets` (the shell's own
#: glob); every other candidate is judged as a literal name, with no glob
#: step; a candidate longer than 4096 characters is skipped, and no
#: candidate is judged twice. A candidate that the rule's own matcher
#: (:func:`is_secret_file`) calls a secret file is a file word, and the
#: command is refused. A correction of any option table of ``webcalls``
#: cannot turn a refused command into a passing one, for the net reads no
#: table to refuse.

#: The longest candidate judged a file name: a longer text is no path.
_CANDIDATE_BOUND = 4096

#: The writer words: the long spellings exactly, and a one-dash word by its
#: last character. They are wget's exemption's own (see the net's comment
#: above); curl's rows stay in the table as the record of the words whose
#: values curl writes, judged now like any other word.
_WRITER_LONG = {
    "curl": frozenset({"--output", "--dump-header", "--cookie-jar", "--cacert"}),
    "wget": frozenset({
        "--output-document", "--output-file", "--append-output", "--ca-certificate",
    }),
}
_WRITER_LAST = {"curl": frozenset("oDc"), "wget": frozenset("Ooa")}


def _writer_word(name: str, word: str) -> bool:
    """Whether a word is a writer word of the program: its next word is the
    file the program writes (or the CA bundle it reads for the handshake)."""
    if word in _WRITER_LONG.get(name, frozenset()):
        return True
    return (
        word.startswith("-")
        and not word.startswith("--")
        and len(word) > 1
        and word[-1] in _WRITER_LAST.get(name, frozenset())
    )


def _net_skips(name: str, args) -> list[bool]:
    """Per word of ``args``, whether the net skips it: an address (E1), or —
    for wget only — a writer's value (E2); see the net's comment above.
    Never raises."""
    skips: list[bool] = []
    if not isinstance(args, (list, tuple)):
        return []
    writer_stood = False
    for word in args:
        skip = False
        if isinstance(word, str) and word:
            if word.lower().startswith(("http://", "https://")):
                skip = True  # E1: an address of the network
            elif (
                name == "wget"
                and writer_stood
                and not word.startswith("-")
                and ":" not in word
                and "{" not in word
                and "[" not in word
            ):
                skip = True  # E2: a writer's value, wget's alone
        writer_stood = isinstance(word, str) and _writer_word(name, word)
        skips.append(skip)
    return skips


def _web_file_words(name: str, args) -> list[str]:
    """The candidates of the searched words of a ``curl`` or ``wget``
    segment — each searched word as typed, then its derived texts: the
    net's whole view, for the tests. The rule itself judges the words as
    typed through :func:`reads.read_targets` and the rest literally: see
    :func:`_web_net`. Never raises: an unexpected word contributes
    nothing."""
    searched, derived = _web_net(name, args)
    order: list[str] = []
    seen: set[str] = set()
    for text in searched + derived:
        if text not in seen:
            seen.add(text)
            order.append(text)
    return order


def _web_net(name: str, args) -> tuple[list[str], list[str]]:
    """The net over a ``curl`` or ``wget`` segment: the searched words as
    typed (each owed one pass through :func:`reads.read_targets`), and the
    derived candidates, judged as literal names. See the net's comment
    above."""
    searched: list[str] = []
    derived: list[str] = []
    if name not in ("curl", "wget") or not isinstance(args, (list, tuple)):
        return searched, derived
    seen: set[str] = set()
    for word, skip in zip(args, _net_skips(name, args)):
        if skip or not isinstance(word, str) or not word:
            continue
        searched.append(word)
        # the word itself is a candidate as typed — a word holding a glob
        # mark is read by the shell's own glob through ``read_targets`` and
        # as the program sees it, literally
        if word not in seen:
            seen.add(word)
            derived.append(word)
        for text in _candidate_names(word):
            if text not in seen:
                seen.add(text)
                derived.append(text)
    for word in args:
        if not isinstance(word, str):
            continue
        if word.lower().startswith("file:"):
            tail = word.partition("//")[2].partition("?")[0].partition("#")[0]
            slash = tail.find("/")
            if slash != -1:
                text = tail[slash:]
                if 0 < len(text) <= _CANDIDATE_BOUND and text not in seen:
                    seen.add(text)
                    derived.append(text)
    return searched, derived


def _equals_tails(value: str) -> list[str]:
    """What follows every ``=`` inside ``value``, each to the end
    (widen-rules-secrets-r5-C1-2): ``post_file=.env`` carries ``.env``;
    ``k=v=w`` carries ``v=w`` and ``w``. One call for one word: the walk is
    linear, and a one-dash word is owed none — every tail behind an ``=`` of
    one of its suffixes is a suffix of the word already
    (widen-rules-secrets-r5-C2-2)."""
    order: list[str] = []
    rest = value
    while True:
        eq = rest.find("=")
        if eq == -1:
            break
        rest = rest[eq + 1:]
        order.append(rest)
    return order


def _candidate_names(word: str) -> list[str]:
    """The file names one searched word can carry, beside the word itself,
    gathered in one linear pass over its characters (widen-rules-secrets-
    r4-C1-2, r4-C1-3): each suffix from its third character on when it
    begins with exactly one ``-``; when it begins ``--``, what follows its
    first ``=`` and, inside that value, what follows every further ``=``
    (widen-rules-secrets-r5-C1-2, walked once — widen-rules-secrets-
    r5-C2-2); the fields after each ``@`` and ``<``, both to the end and to
    the next ``,``, ``;`` or quote pair; in a word that holds a ``{``, every
    run between ``{``, ``,`` and ``}`` as typed. A one-dash word is owed no
    ``=`` walk: every tail behind an ``=`` of one of its suffixes is a
    suffix of the word already. Candidates past :data:`_CANDIDATE_BOUND`
    are not file names, and no text is judged twice."""
    order: list[str] = []
    seen: set[str] = set()

    def take(text: str) -> None:
        if text and len(text) <= _CANDIDATE_BOUND and text not in seen:
            seen.add(text)
            order.append(text)

    if word.startswith("-") and not word.startswith("--"):
        # a cluster of any letters, then a glued value: no table says where
        # the value starts, so every suffix from the third character is a
        # candidate; the shared directory and basename keep the walk linear
        for index in range(max(2, len(word) - _CANDIDATE_BOUND), len(word)):
            take(word[index:])
    elif word.startswith("--"):
        _head, _sep, value = word.partition("=")
        if value:
            take(value)
            # what follows each '=' inside the value is a candidate too, as
            # the reader's R2 split gives for a word as typed
            # (widen-rules-secrets-r5-C1-2): '--execute=post_file=.env'
            # carries '.env' behind its second '='
            for text in _equals_tails(value):
                take(text)
    for mark in ("@", "<"):
        start = 0
        while True:
            at = word.find(mark, start)
            if at == -1:
                break
            start = at + 1
            for field in _unquoted_fields(word[at + 1:]):
                take(field)
    if "{" in word:
        for run in re.split(_BRACE_MARKS, word):
            take(run)
    return order


#: The characters between which a brace run is taken, as typed
#: (``{a,b}.env`` reads its runs ``a``, ``b`` and ``.env``).
_BRACE_MARKS = "[{},]"


def _unquoted_fields(text: str) -> list[str]:
    """The comma-separated fields of ``text``, the first unquoted ``;``
    ending it; double quotes guard their separators."""
    fields: list[str] = []
    part: list[str] = []
    quoted = False
    for char in text:
        if char == '"':
            quoted = not quoted
        elif char == ";" and not quoted:
            break
        elif char == "," and not quoted:
            fields.append("".join(part))
            part = []
        else:
            part.append(char)
    fields.append("".join(part))
    return fields


def _files_block(ctx, cfg, seg: Segment, exported: dict | None = None) -> Block | None:
    name = os.path.basename(seg.program) if seg.program else ""
    if name in _COPY_PROGRAMS:
        kind = "env_file_copy"
    elif name in _ARCHIVE_PROGRAMS:
        kind = "env_file_archive"
    elif name in _READ_PROGRAMS:
        kind = "env_file_read_shell"
    elif name in ("curl", "wget"):
        kind = "web_file"
    else:
        kind = ""
    home = _home(ctx)
    if kind == "web_file":
        searched, derived = _web_net(name, seg.args)
        for path in read_targets(_web_file_segment(seg, home, searched), home):
            hit = is_secret_file(
                path, home=home, root=_root(ctx), globs=_globs_of(ctx, cfg)
            )
            if hit is not None:
                return _block(
                    "env_file_copy", f"{path} is a secret file ({hit}).", FIX_COPY
                )
        # the derived candidates are judged as literal names: no glob step,
        # one resolver call each (widen-rules-secrets-r4-C1-2)
        where = seg.where or "/"
        for text in derived:
            resolved = _literal_target(text, where, home)
            if not resolved:
                continue
            hit = is_secret_file(
                resolved, home=home, root=_root(ctx), globs=_globs_of(ctx, cfg)
            )
            if hit is not None:
                return _block(
                    "env_file_copy", f"{resolved} is a secret file ({hit}).", FIX_COPY
                )
        # what the program reads by configuration (the finding
        # WR-rules-bash-18): a wget -e value — apart, attached or hugging —
        # a curl -K file's entries, and the rc the command's own
        # environment points at, an earlier export of one of its names
        # included
        named, unreadable = _web_config_reads(ctx, seg, name, home, exported)
        if unreadable:
            return _block(
                "env_file_config",
                "the program's configuration file could not be read; what "
                "it reads is not known.",
                FIX_COPY,
            )
        for path in named:
            resolved = path if os.path.isabs(path) \
                else os.path.join(seg.where or "/", path)
            hit = is_secret_file(
                resolved, home=home, root=_root(ctx), globs=_globs_of(ctx, cfg)
            )
            if hit is not None:
                return _block(
                    "env_file_copy", f"{resolved} is a secret file ({hit}).", FIX_COPY
                )
    elif kind:
        targets = read_targets(_trimmed_segment(seg, kind, home), home)
        for path in targets:
            hit = is_secret_file(
                path, home=home, root=_root(ctx), globs=_globs_of(ctx, cfg)
            )
            if hit is not None:
                return _block(kind, f"{path} is a secret file ({hit}).", _CODE_FIX[kind])
        # a tree handed to a copy or archive program is read whole (the
        # finding WR-rules-bash-C2-2: one listing, no depth limit, no
        # symbolic link followed, up to 2,000 entries). A tree past the
        # budget, or with a directory that cannot be listed, refuses loudly
        # with the reason named; it never passes unread (the finding
        # WR-rules-bash-C1-4).
        if kind in ("env_file_copy", "env_file_archive"):
            verdict = _tree_secret(ctx, cfg, seg, name, home)
            if verdict is not None:
                path, reading = verdict
                if reading == "budget":
                    return _block(
                        kind,
                        f"{path} could not be read whole: more than the "
                        f"{_TREE_ENTRIES:,} entries the walk reads.",
                        _CODE_FIX[kind],
                    )
                if reading == "unlistable":
                    return _block(
                        kind,
                        f"{path} could not be read whole: a directory of it "
                        "could not be listed.",
                        _CODE_FIX[kind],
                    )
                return _block(kind, f"{path} is a secret file ({reading}).",
                              _CODE_FIX[kind])
    return _redirect_block(ctx, cfg, seg)


#: The options of a ``tar`` whose next word is no source tree.
_TAR_VALUED = frozenset({"-f", "-C", "--file", "--directory"})

#: How many entries the tree decision reads of a directory handed to a copy
#: or archive program (the finding WR-rules-bash-C2-2): the tree is read
#: whole in one listing, no depth limit and no symbolic link followed, up to
#: the measure's own budget; past it the tree refuses, it never passes
#: unread.
_TREE_ENTRIES = 2000

#: The keys of a curl or wget configuration whose value names a file the
#: program reads.
_CONFIG_FILE_KEYS = frozenset({"post_file", "body", "body_file", "input",
                               "cacert", "capath"})
_CONFIG_LINE = re.compile(r"^\s*([A-Za-z_][\w-]*)\s*=\s*(.+?)\s*$")

#: How many bytes of a configuration file the reading takes.
_MAX_CONFIG_BYTES = 65536

#: The rc file each program reads by itself, under the home the command's
#: own assignments set (``HOME=.``, ``CURL_HOME``, ``XDG_CONFIG_HOME``,
#: ``WGETRC`` — the finding WR-rules-bash-18); the ambient environment is
#: not the command's doing and is not judged.
_RC_PATHS = {
    "curl": ((".curlrc",), (".config", "curl", "curlrc")),
    "wget": ((".wgetrc",),),
}


def _read_config_entries(path: str) -> tuple[bool, list[str]]:
    """The files a curl or wget configuration names: ``(True, paths)`` when
    it was read, ``(False, [])`` when it exists and cannot be. The
    configuration is read whole: the value of every ``key = value`` line is
    a candidate, for the program's own key grammar is wider than any list
    this rule can restate — ``upload-file``, ``output-document`` and their
    kin all name files (the finding WR-rules-bash-18), and a ``url =
    file:///...`` line names its path."""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            text = handle.read(_MAX_CONFIG_BYTES)
    except OSError:
        return False, []
    found: list[str] = []
    for line in text.splitlines():
        match = _CONFIG_LINE.match(line)
        if match is None:
            continue
        key, value = match.group(1).lower(), match.group(2).strip("'\"")
        if key == "url" and value.startswith("file://"):
            found.append(value[len("file://"):])
        elif value:
            found.append(value)
    return True, found


def _read_config_text(text: str) -> tuple[bool, list[str]]:
    """The files one inline configuration entry names: ``post_file = .env``.
    The value of every ``key = value`` line is a candidate, as in
    :func:`_read_config_entries`: the program's own key grammar is wider
    than any list this rule can restate (the finding WR-rules-bash-18)."""
    match = _CONFIG_LINE.match(text.strip())
    if match is None:
        return True, []
    key, value = match.group(1).lower(), match.group(2).strip("'\"")
    if key == "url" and value.startswith("file://"):
        return True, [value[len("file://"):]]
    if value:
        return True, [value]
    return True, []


def _web_config_reads(ctx, seg: Segment, name: str, home: str,
                      exported: dict | None = None):
    """The files a curl or wget reads by configuration (the finding
    WR-rules-bash-18): the value of ``-e``/``--execute`` — apart, attached
    (``--execute=...``) or hugging (``-e...``) — the entries of a
    ``-K``/``--config`` file, apart, attached or hugging, and the rc file
    the command's own ``HOME``/``CURL_HOME``/``XDG_CONFIG_HOME``/
    ``WGETRC`` assignment points at, an ``export`` of one of them in an
    earlier segment included. ``(paths, unreadable)`` comes back: a
    configuration that exists and cannot be read fails closed. The command
    with any config option or config variable gets no pass unless its
    configuration is read whole — every entry's value is a candidate."""
    paths: list[str] = []
    unreadable = False
    where = seg.where or "/"
    args = list(seg.args)
    index = 0
    while index < len(args):
        word = args[index]
        if name == "wget" and (word in ("-e", "--execute")
                               or word.startswith("--execute=")
                               or word.startswith("-e") and len(word) > 2
                               and not word.startswith("--")):
            if word.startswith("--execute="):
                value, step = word.partition("=")[2], 1
            elif word in ("-e", "--execute"):
                value, step = (args[index + 1], 2) if index + 1 < len(args) \
                    else ("", 1)
            else:
                value, step = word[2:], 1  # hugging: -e'post_file = .env'
            if value:
                _ok, named = _read_config_text(value)
                paths.extend(named)
            index += step
            continue
        if word in ("-K", "--config") or word.startswith("--config=") \
                or (word.startswith("-K") and len(word) > 2):
            if word.startswith("--config="):
                value, step = word.partition("=")[2], 1
            elif word in ("-K", "--config"):
                value, step = (args[index + 1], 2) if index + 1 < len(args) \
                    else ("", 1)
            else:
                value, step = word[2:], 1  # hugging: -Kcfg2.txt
            if value and value != "-" and "$" not in value and "`" not in value:
                resolved = value if os.path.isabs(value) \
                    else os.path.join(where, value)
                if os.path.exists(resolved):
                    ok, named = _read_config_entries(resolved)
                    if ok:
                        paths.extend(named)
                    else:
                        unreadable = True
            index += step
            continue
        index += 1
    assignments = dict(seg.assignments)
    for name_, value in (exported or {}).items():
        assignments.setdefault(name_, value)
    configs: list[str] = []
    # a web-configuration variable assigned or exported with an expansion
    # names its file at run time, where this read cannot follow: it fails
    # closed (the finding WR-rules-bash-18)
    for variable in _WEB_CONFIG_ENVS:
        value = assignments.get(variable)
        if value and any(character in value for character in "$`"):
            return paths, True
    if name == "wget" and assignments.get("WGETRC"):
        configs.append(assignments["WGETRC"])
    if name == "curl" and assignments.get("CURL_HOME"):
        configs.append(os.path.join(assignments["CURL_HOME"], ".curlrc"))
    if name == "curl" and assignments.get("XDG_CONFIG_HOME"):
        configs.append(os.path.join(assignments["XDG_CONFIG_HOME"],
                                    "curl", "curlrc"))
    home_assigned = assignments.get("HOME")
    if home_assigned:
        for relative in _RC_PATHS.get(name, ()):
            configs.append(os.path.join(home_assigned, *relative))
    for config in configs:
        resolved = config if os.path.isabs(config) \
            else os.path.join(where, config)
        if not os.path.isfile(resolved):
            continue
        ok, named = _read_config_entries(resolved)
        if ok:
            paths.extend(named)
        else:
            unreadable = True
    return paths, unreadable


def _archive_candidates(name, args, valued, excludes):
    """The source operands of a program outside :data:`_TARGET_OPTION_TABLE`
    (the finding WR-rules-bash-C1-7): ``rsync`` and ``scp`` name their
    destination by their last operand, ``zip`` by its first operand, and
    ``tar`` by its ``-f`` value, with ``-C`` moving where its operands
    stand; the program's own exclusions fill ``excludes``. The destinations
    stand aside: only the sources come back."""
    candidates: list[str] = []
    base = ""
    skip_next = False
    exclude_next = False
    for index, word in enumerate(args):
        if skip_next:
            skip_next = False
            continue
        if exclude_next:
            exclude_next = False
            if not word.startswith("-"):
                excludes.append(word)
            continue
        if word.startswith("-"):
            if word.startswith("--exclude="):
                excludes.append(word[len("--exclude="):])
                continue
            if word in valued or word.partition("=")[0] in valued:
                attached = "=" in word
                if name == "tar" and word in ("-C", "--directory") \
                        and not attached and index + 1 < len(args):
                    base = args[index + 1]
                skip_next = not attached and index + 1 < len(args) \
                    and not args[index + 1].startswith("-")
            if word == "--exclude" or (name == "zip" and word == "-x"):
                exclude_next = True
            continue
        pattern = word.partition("=")[2] \
            if word.startswith("--exclude=") else None
        if pattern:
            excludes.append(pattern)
            continue
        candidates.append(os.path.join(base, word) if base else word)
    # the destinations stand aside: only the sources are walked — for
    # ``rsync`` and ``scp`` the last operand is the destination
    if name in _COPY_PROGRAMS:
        return candidates[:-1]
    if name in ("zip", "7z"):
        return candidates[1:]  # the first operand is the archive
    return candidates


def _tree_secret(ctx, cfg, seg: Segment, name: str, home: str):
    """The walk of a directory handed to a copy or archive program (the
    finding WR-rules-bash-18): the tree is read whole in one listing, with
    no depth limit and no symbolic link followed, up to
    :data:`_TREE_ENTRIES` (2,000) entries; the first ``(path, hit)`` secret
    file it holds comes back. ``(target, "budget")`` when the tree is past
    that budget and ``(target, "unlistable")`` when a directory of it
    cannot be listed — both refuse (the findings WR-rules-bash-C2-2 and
    WR-rules-bash-C1-4), never pass. Only the source operands are walked:
    the last operand of a copy program and its ``-t`` value, the first
    operand of ``zip``, and ``tar``'s ``-f`` value are destinations the
    program writes, not trees it reads (the finding WR-rules-bash-C1-7). A
    ``tar``'s ``-C`` directory is where its operands stand from there on;
    the program's own exclusions leave their names out of the walk
    (``tar --exclude=.``, ``zip -x``, the landed rows of the fifth
    round)."""
    valued = _TAR_VALUED if name == "tar" else frozenset()
    excludes: list[str] = []
    args = list(seg.args)
    if name in _TARGET_OPTION_TABLE:
        # one reader of a copy's operands (the finding WR-rules-bash-C1-7):
        # only the sources are walked, whatever their spellings name
        sources, _destination = copy_operands(name, args)
    else:
        sources = _archive_candidates(name, args, valued, excludes)
    where = seg.where or "/"
    for candidate in sources:
        if ":" in candidate:
            continue  # a remote of the network
        directory = candidate if os.path.isabs(candidate) \
            else os.path.join(where, candidate)
        if not os.path.isdir(directory):
            continue
        failed: list[str] = []

        def _unlistable(error):
            failed.append(str(error))

        walked = 0
        for root, dirs, files in os.walk(directory.rstrip("/") or "/",
                                         followlinks=False, onerror=_unlistable):
            if failed:
                break
            for entry in files:
                walked += 1
                if walked > _TREE_ENTRIES:
                    return directory, "budget"
                path = os.path.join(root, entry)
                if _excluded(path, entry, excludes):
                    continue
                hit = is_secret_file(path, home=home, root=_root(ctx),
                                     globs=_globs_of(ctx, cfg))
                if hit is not None:
                    return path, hit
        if failed:
            return directory, "unlistable"
    return None


def _excluded(path: str, entry: str, excludes: list[str]) -> bool:
    """Whether a walked file is one of the program's own exclusions: the
    pattern against the file's name and its path below the tree."""
    for pattern in excludes:
        if fnmatch(entry, pattern) or fnmatch(path, pattern) \
                or fnmatch(os.path.relpath(path, pattern if
                                           os.path.isdir(pattern) else "."), pattern):
            return True
    return False


def _literal_target(text: str, where: str, home: str) -> str:
    """One derived candidate judged as a literal name: resolved against the
    call's directory and the home as D10 gives, with no glob step and no
    look at the disk. With the home empty a ``~/`` candidate resolves below
    the call's directory, where the home rows match at any depth (5.1 row
    5)."""
    word = _home_word(text)
    if word.startswith("~/") and home:
        word = os.path.join(home, word[2:])
    return word if word.startswith("/") else os.path.join(where or "/", word)


def _redirect_block(ctx, cfg, seg: Segment) -> Block | None:
    """The input redirect of any program (5.4 S1), read through
    :func:`reads.read_targets` — one home (WR-rules-secrets-7): ``~`` takes
    the home, a ``$HOME/`` word reads below it, and a segment whose
    directory is unknown is read as at ``/`` (D10)."""
    targets = [
        _home_word(redirect.target)
        for redirect in seg.redirects
        if redirect.op.lstrip("0123456789") in ("<", "<>")
        and redirect.target
        and not redirect.target.startswith("-")
    ]
    if not targets:
        return None
    copy = Segment(
        text="",
        joiner="",
        assignments=(),
        program="cat",
        args=tuple(targets),
        redirects=(),
        where=seg.where or "/",
        opaque=False,
    )
    home = _home(ctx)
    for path in read_targets(copy, home):
        hit = is_secret_file(
            path, home=home, root=_root(ctx), globs=_globs_of(ctx, cfg)
        )
        if hit is not None:
            return _block(
                "env_file_read_shell", f"{path} is a secret file ({hit}).", FIX_SHELL
            )
    return None


def _web_file_segment(seg: Segment, home: str, searched: list[str]) -> Segment:
    """A copy of a ``curl`` or ``wget`` segment for ``read_targets``: only
    the net's searched words, as typed, survive (D9's second half, the net
    of the fifth round), a ``$HOME/`` word spelled ``~/`` (D10), the
    directory ``/`` when unknown."""
    return Segment(
        text=seg.text,
        joiner=seg.joiner,
        assignments=seg.assignments,
        program="cat",
        args=tuple(_home_word(word) for word in searched),
        redirects=(),
        where=seg.where or "/",
        opaque=False,
    )


def _home_word(word: str) -> str:
    """D10: a word beginning ``$HOME/`` or ``${HOME}/`` spelled ``~/``, so
    ``read_targets`` takes it below the home."""
    if word.startswith("$HOME/"):
        return "~/" + word[len("$HOME/"):]
    if word.startswith("${HOME}/"):
        return "~/" + word[len("${HOME}/"):]
    return word


def _trimmed_segment(seg: Segment, kind: str, home: str) -> Segment:
    """A copy of the segment with D8 to D10 applied, for ``read_targets``:
    the pattern word dropped (D8), the destination dropped (D9, COPY), the
    exclusions dropped (D9, ARCHIVE), and a ``$HOME/``-prefixed word spelled
    ``~/`` so ``read_targets`` takes it below the home (D10). The copy's
    sources come from :func:`copy_operands` — the one reader of a copy's
    operands, so the direct file and the tree walk cannot disagree (the
    finding WR-rules-bash-C1-7: ``cp -t out envsrc/.env`` reads
    ``envsrc/.env`` as the source it is)."""
    args = list(seg.args)
    if kind == "env_file_read_shell" and os.path.basename(seg.program) in _PATTERN_PROGRAMS:
        args = _pattern_words_kept(args)
    elif kind == "env_file_copy":
        args, _destination = copy_operands(os.path.basename(seg.program), args)
    elif kind == "env_file_archive":
        args = _archive_words(args)
    trimmed = [_home_word(word) for word in args]
    return Segment(
        text=seg.text,
        joiner=seg.joiner,
        assignments=seg.assignments,
        program=seg.program,
        args=tuple(trimmed),
        redirects=(),
        where=seg.where or "/",  # D10: an unknown directory is read as at /
        opaque=False,
    )


def _pattern_words_kept(args: list[str]) -> list[str]:
    """D8: the first word not beginning ``-`` is the pattern and is not read,
    unless ``-e``, ``-f``, ``--regexp`` or ``--file`` stands before it."""
    kept: list[str] = []
    pattern_taken = False
    pattern_before = False
    valued_next = False
    for word in args:
        if valued_next:
            valued_next = False
            continue  # the value of -e/-f
        if word in ("-e", "-f", "--regexp", "--file"):
            pattern_before = True
            valued_next = True
            continue
        if word.startswith("--") and word.partition("=")[0] in ("--regexp", "--file"):
            pattern_before = True
            continue
        if not word.startswith("-") and not pattern_before and not pattern_taken:
            pattern_taken = True
            continue
        kept.append(word)
    return kept


def _archive_words(args: list[str]) -> list[str]:
    """D9: a word beginning ``--exclude``, and the word after a bare
    ``--exclude`` or ``-x``, are not read."""
    kept: list[str] = []
    skip_next = False
    for word in args:
        if skip_next:
            skip_next = False
            continue
        if word in ("--exclude", "-x"):
            skip_next = True
            continue
        if word.startswith("--exclude"):
            continue
        kept.append(word)
    return kept


# --- addresses and uploads, agent rows (X7, X8, W5 to W7, D6, D7, D10) --------------


def _masked_host(host: str, values) -> str:
    if host and values and any(value in host for value in values):
        return "<redacted>"
    return host


#: The authority of an http(s) address: up to the first path, query or
#: fragment character. Spelled locally — the shipped lint bans the ``urllib``
#: import, so :func:`urllib.parse.urlsplit` is not available here.
_AUTHORITY_RE = re.compile(r"(?i)https?://([^/?#\s]+)")


def _host_of(address: str, values) -> str:
    """The host of the address, userinfo and port and brackets off; ``""``
    when the address names none."""
    if not isinstance(address, str):
        return ""
    match = _AUTHORITY_RE.match(address)
    if match is None:
        return ""
    authority = match.group(1)
    if "@" in authority:
        authority = authority.rsplit("@", 1)[1]
    if authority.startswith("["):
        host = authority[1 : authority.find("]")] if "]" in authority else authority[1:]
    else:
        host = authority.split(":", 1)[0]
    return _masked_host(host.lower(), values)


def _log_addresses(ctx, seg: Segment, named) -> None:
    """One ``web.call`` event per address of the segment (3.3)."""
    values = _secret_values(ctx, named)
    seen: set[str] = set()
    for address in _wc.addresses(seg.args):
        if address in seen:
            continue
        seen.add(address)
        ctx.log(EVENT_WEB_CALL, host=_host_of(address, values))


def _address_block(ctx, seg: Segment, named) -> Block | None:
    name = os.path.basename(seg.program)
    if name not in ("curl", "wget", "http"):
        return None
    values = _secret_values(ctx, named)
    for address in _wc.addresses(seg.args):
        if _address_holds_secret(address, named, values):
            return _block(
                "web_secret",
                f"The address to {_host_of(address, values) or 'the target'} "
                "carries a secret.",
                FIX_WEB,
            )
    # a header value is judged like an address (WR-rules-secrets-18 part 3):
    # ``-H "Authorization: Bearer $N"`` sends the value out
    args = seg.args
    for index, word in enumerate(args):
        header = None
        if word in ("-H", "--header") and index + 1 < len(args):
            header = args[index + 1]
        elif word.startswith("--header="):
            header = word[len("--header="):]
        if header and _address_holds_secret(header, named, values):
            return _block(
                "web_secret",
                "The header of the call carries a secret.",
                FIX_WEB,
            )
    return None


def _address_holds_secret(address: str, named, values) -> bool:
    """The secret check of one shell address: a secret variable named ``$N``
    / ``${N``, a secret value (raw or encoded), or a token format (D4, D5).
    The variable reading is the shell's alone (WR-rules-secrets-3): only
    here does ``$N`` stand for the value."""
    for match in _VARIABLE_RE.finditer(address):
        name = match.group(1) or match.group(2)
        if name is None:
            continue
        if match.group(1) is not None:
            rest = address[match.end(): match.end() + 2]
            if rest.startswith("+") or rest.startswith(":+"):
                continue
        if secret_shaped(name) or name in named:
            return True
    return _value_or_token_holds(address, values)


def _value_or_token_holds(text: str, values) -> bool:
    """The secret check of a web tool's string (WR-rules-secrets-3): a
    secret value, raw or encoded, or a token format — never a variable
    reading, which no web tool expands."""
    for value in values:
        if value and value in text:
            return True
    return token_format(text)


def _upload_block(ctx, seg: Segment) -> Block | None:
    name = os.path.basename(seg.program)
    if name not in ("curl", "wget"):
        return None
    if _wc.upload_flag(name, seg.args) is None:
        return None
    try:
        from ..gates.jobs import product_ports

        project = ctx.project
        ports = product_ports(project.root) if project is not None else set()
    except Exception:
        ports = set()  # no ports can be had: the upload blocks (5.1 row 3)
    if _wc.loopback_call(name, seg.args, ports):
        return None
    if name == "curl" and _wc.loopback_call(name, seg.args, _EVERY_PORT):
        return _block(
            "upload_port_unrecorded",
            "No product of this run listens on the upload's loopback port.",
            _unrecorded_fix(ctx),
        )
    return _block(
        "upload_blocked",
        "An upload is judged only for the product this run started.",
        FIX_UPLOAD,
    )


def _unrecorded_fix(ctx) -> str:
    """The unrecorded-port fix, by the caller's row (3.1): a row holding
    ``env`` gets the ``env start`` route; the others the refusal."""
    try:
        row = ctx.row
        groups = row.get("vsdd") or () if hasattr(row, "get") else ()
        if "env" in groups:
            return FIX_UNRECORDED_ENV
    except Exception:
        pass
    return FIX_UNRECORDED


# --- the web tools (W5, X7, D2) ---------------------------------------------------


def _check_web_tool(ctx, cfg) -> Block | None:
    named = named_secret_variables(ctx)
    values = _secret_values(ctx, named)
    strings: list[str] = []
    # the walker is webcalls.input_strings, the one walk of a tool input,
    # public, shared with the auto-allow rule (WR-rules-secrets-C1-3)
    strings.extend(_wc.input_strings(ctx.tool_input))
    host = ""
    for text in strings:
        found = _wc.addresses([text])
        if found:
            host = _host_of(found[0], values)
            break
    ctx.log(EVENT_WEB_CALL, host=host)  # before the verdict (3.3)
    for text in strings:
        # values and token formats only (WR-rules-secrets-3): a web tool
        # expands no ``$N``, so a literal ``$GITHUB_TOKEN`` in a query or a
        # prompt is no value leaving the call
        if _value_or_token_holds(text, values):
            return _block(
                "web_secret",
                "The call carries a secret in its address or query.",
                FIX_WEB,
            )
    return None


# ============================================================================
# The selftest case (3.6): the main session's Read of the project's .env.
# ============================================================================

SELFTEST_CASES: tuple[dict, ...] = (
    {
        "code": "env_file_read_direct",
        "payload": {
            "hook_event_name": "PreToolUse",
            "tool_name": "Read",
            "session_id": "selftest",
            "cwd": "{root}",
            "permission_mode": "default",
            "tool_input": {"file_path": "{root}/.env"},
        },
    },
)


def _block(code: str, reason: str, fix: str) -> Block:
    return Block(code=code, reason=reason, fix=fix)

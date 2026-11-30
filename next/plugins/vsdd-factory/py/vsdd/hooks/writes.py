"""The paths one shell segment writes (plan rules.md 3.5).

:func:`write_targets` is the one reader the delivery-order rules share: the
paths a ``Bash`` segment would create, truncate or destroy, so ``tests-first``
judges ``sed -i`` like the edit it stands for. It returns absolute paths and
never raises; a target it cannot resolve is left out, because the gate behind
it (the green gate needs a red record and unchanged frozen files) still holds
for what was missed (decision D5). By decision ORCH-8 the rule blocks only
a write whose target it reads, in the plain forms an agent writes, and
passes what it cannot read: the green and red gates are the guarantee.

Words that expand at run time — ``$``, a backtick — name no guessable file and
are left out; glob words (``*``, ``?`, ``[``) are expanded with :mod:`glob`,
200 paths at most. Relative paths resolve against the segment's ``where``; a
segment with an unknown ``where`` contributes only absolute spellings.
"""

from __future__ import annotations

import glob as _glob
import os

from . import gitcmd
from .shell import (
    HEREDOC_SHELL_READERS, Segment, parse, shell_command_string,
)

__all__ = ["write_targets", "shell_command_targets", "inner_targets"]

_GLOB_MARKS = ("*", "?", "[")
_MAX_EXPANDED = 200

#: Programs whose non-option arguments the call writes into (or, for ``rm``,
#: destroys): the write-scope rule's check 4 list at slice depth (finding
#: WR-walls-write-F2-2 adds the installer and archiver forms).
_WHOLE_ARG_WRITERS = ("tee", "rm", "touch", "truncate", "patch")

#: Options of the argument writers that take a separate value; the value is
#: never a path (``truncate -s 0``, ``sed -e 's,x,y,'``, ``touch -r ref``),
#: so it is dropped before the operands are read.
_VALUE_OPTIONS = {
    "truncate": ("-s", "--size"),
    "sed": ("-e", "--expression", "-f", "--file"),
    "perl": ("-e", "-E"),
    "touch": ("-r", "--reference", "-d", "--date", "-t"),
    "git": ("-s", "--source"),
}

#: Perl's short options that eat the rest of the word as their value
#: (``-Mmodule``, ``-Fpattern``, ``-Idir``), for the bundled-``-i`` reading.
_PERL_VALUE_LEADERS = frozenset("MFI")

#: The destination-directory options of ``cp`` and kin, long forms included:
#: ``-t <dir>``, ``--target-dir <dir>``, ``--target-dir=<dir>`` and
#: ``--target-directory`` in both spellings (S4R-rules-23).
_TARGET_DIR_OPTIONS = ("-t", "--target-dir", "--target-directory")


def write_targets(seg: Segment) -> tuple[str, ...]:
    """The absolute paths ``seg`` writes, in the order its words name them."""
    try:
        return tuple(_targets(seg))
    except Exception:  # a parse fault passes, never crashes the rule
        return ()


def shell_command_targets(seg: Segment) -> tuple[str, ...]:
    """The write targets of everything ``seg`` runs inside itself: the same
    reading :func:`inner_targets` gives, one object under two names (plan
    rules-order 3.3; the findings RO-6, WR-rules-order-5) — a subshell's, a
    substitution's and a command string's writes reach every rule that reads
    this. Never raises."""
    return inner_targets(seg)


def inner_targets(seg: Segment) -> tuple[str, ...]:
    """The write targets of every segment ``seg`` runs inside itself
    (plan rules-order 3.3; decision D2), depth first, ``()`` when it runs
    nothing inside or the interior was not read. Never raises."""
    try:
        return tuple(_inner_targets(seg))
    except Exception:
        return ()


def _inner_targets(seg: Segment) -> list[str]:
    if seg.inner is None:
        return []
    found: list[str] = []
    for sub in seg.inner:
        found.extend(_targets(sub))
        found.extend(_inner_targets(sub))
        found.extend(_shell_command_targets(sub))
    return found


def _shell_command_targets(seg: Segment) -> list[str]:
    program = os.path.basename(seg.program) if seg.program else ""
    if program not in HEREDOC_SHELL_READERS:
        return []
    command_string = shell_command_string(list(seg.args))
    if not command_string:
        return []
    inner = parse(command_string, seg.where)
    if inner.opaque:
        return []  # the string is not a plain readable command: pass
    found: list[str] = []
    for nested in inner.segments:
        found.extend(write_targets(nested))
    return found

def _targets(seg: Segment) -> list[str]:
    found: list[str] = []
    where = seg.where or ""
    for redirect in seg.redirects:
        target = _redirect_target(redirect.op, redirect.target)
        if target:
            _add(found, target, where)
    args = list(seg.args)
    # The program by its own name, wherever it is mounted: /usr/bin/git is
    # git for every rule that reads this (S4R-rules-7).
    program = os.path.basename(seg.program) if seg.program else ""
    if program == "dd":
        for arg in args:
            if arg.startswith("of="):
                _add(found, arg[3:], where)
        return _clean(found)
    if program == "curl":
        # ``-O``/``--remote-name`` are flags, not value-taking options: the
        # file they write is named after the URL and is no path the parse
        # guesses (the finding WR-rules-order-6).
        for name, value in _option_pairs(args, ("-o", "--output")):
            if value:
                _add(found, value, where)
        return _clean(found)
    if program == "wget":
        for name, value in _option_pairs(args, ("-O", "--output-document")):
            if value:
                _add(found, value, where)
        return _clean(found)
    if program == "tar":
        # Extraction writes into the ``-C`` directories; creation writes the
        # archive ``-f`` names; a listing writes nothing (the finding
        # WR-rules-order-6: tar -C counted in every mode at the base). The
        # long names compare without their dashes, and a dashless first
        # argument made of letters is an old-style bundle of the same
        # options, whose trailing ``f`` takes the next word (the finding
        # WR-rules-order-6).
        if args and args[0] and args[0].isalpha() and not args[0].startswith("-"):
            args = [f"-{args[0]}", *args[1:]]
        letters = set()
        longs = set()
        for arg in args:
            if arg.startswith("-") and not arg.startswith("--") and len(arg) > 1:
                letters.update(arg[1:])
            elif arg.startswith("--"):
                longs.add(arg.split("=", 1)[0].lstrip("-"))
        if letters & {"x", "X"} or "extract" in longs:
            for _name, value in _option_pairs(args, ("-C", "--directory")):
                if value:
                    _add(found, value, where)
        if letters & {"c", "r", "u", "A"} or longs & {"create", "append",
                                                      "update", "concatenate"}:
            _tar_archive(found, args, where)
        return _clean(found)
    if program == "git":
        _git_targets(found, gitcmd.read(seg), where)
        return _clean(found)
    if program in ("cp", "mv", "ln", "rsync", "install"):
        # rsync and install read like cp: the destination is ``-t``'s
        # directory or the last operand, the sources are read, not written
        # (the finding WR-rules-order-6); ``install -d`` creates every
        # operand as a directory.
        if program == "install" and "-d" in args:
            for operand in _operands(args):
                _add(found, operand, where)
            return _clean(found)
        _copy_like(found, program, args, where)
        return _clean(found)
    # The script test reads the original arguments: the ``-e <script>`` pairs
    # are removed below, and it must still see them, or sed's files are lost
    # to the script rule that never fires (S4R-rules-1).
    scripted = program == "sed" and _has_script_option(args)
    in_place = (
        program == "sed" and any(_sed_in_place(arg) for arg in args)
    ) or (
        program == "perl" and any(_perl_in_place(arg) for arg in args)
    )
    # An option value that is no path (truncate -s 0) drops before the
    # operands are read. Perl's bundled script option (``-pe``, ``-pE``) eats
    # the word after it, so it is read first: the separate ``-e``/``-E``
    # pairing would otherwise trim the wrong word (S4R-rules-23).
    if program == "perl":
        args = _without_bundled_value(args, "eE")
    args = _without_option_value(args, _VALUE_OPTIONS.get(program, ()))
    operands = _operands(args)
    if in_place or program in _WHOLE_ARG_WRITERS:
        if program == "sed" and not scripted and operands:
            # sed's first operand is the script, not a file (POSIX: the first
            # operand shall be treated as the script).
            operands = operands[1:]
        if program == "perl" and not _perl_scripted(seg.args) and operands:
            # Without -e/-E perl's first operand is the program file, which
            # the in-place edit does not touch (S4R-rules-23).
            operands = operands[1:]
        for operand in operands:
            _add(found, operand, where)
    return _clean(found)


def _git_targets(found: list[str], call, where: str) -> None:
    """The paths a git call writes: ``git rm`` and ``git mv`` by their
    operands, and a ``git checkout`` or ``git restore`` of a path
    (decision ORCH-8). A branch checkout, ``git add``, ``git commit`` and
    the free-text values of a message write nothing the rule reads. A
    ``-C <dir>`` global moves the place the paths resolve against: the parse
    threaded it into the segment's ``where`` already, once, so the words
    resolve at ``where`` as they stand (the finding WR-walls-write-F2-2, the
    double resolution gone with WR-rules-order-6's reading); the git words
    are the one reader's, :mod:`vsdd.hooks.gitcmd`."""
    if call is None:
        return
    at = where
    tail = list(call.rest)
    verb = call.verb
    if verb == "rm":
        for operand in _operands(_without_option_value(tail, _VALUE_OPTIONS["git"])):
            _add(found, operand, at)
        return
    if verb == "mv":
        _copy_like(found, "mv", _without_option_value(tail, ()), at)
        return
    if verb in ("checkout", "restore"):
        _checkout_targets(found, verb, tail, at)


def _tar_archive(found: list[str], args: list[str], where: str) -> None:
    """The archive a ``tar -c`` writes: the value of ``-f``/``--file``,
    separate, ``--file=`` attached, or bundled last (``-czf out.tar``);
    ``-`` — the standard stream — writes nothing."""
    index = 0
    while index < len(args):
        arg = args[index]
        if arg in ("-f", "--file"):
            if index + 1 < len(args) and args[index + 1] != "-":
                _add(found, args[index + 1], where)
            index += 2
            continue
        if arg.startswith("--file="):
            value = arg[len("--file="):]
            if value:
                _add(found, value, where)
            index += 1
            continue
        if (arg.startswith("-") and not arg.startswith("--") and len(arg) >= 3
                and arg.endswith("f") and index + 1 < len(args)
                and args[index + 1] != "-"):
            _add(found, args[index + 1], where)
            index += 2
            continue
        index += 1


def _option_pairs(args: list[str], names: tuple[str, ...]) -> list[tuple[str, str]]:
    """The ``(name, value)`` pairs of ``-o <file>``-style options: separate,
    attached (``-ofile``) and ``--long=file``. An attached hit is one word
    consumed, a separate one two; the index moves past what was read, or the
    same word pairs forever and the call hangs to the runner's deadline (the
    finding WR-rules-order-C2-1)."""
    found: list[tuple[str, str]] = []
    index = 0
    while index < len(args):
        arg = args[index]
        hit = False
        for name in names:
            if arg == name:
                if index + 1 < len(args):
                    found.append((name, args[index + 1]))
                    index += 2
                    hit = True
                break
            if name.startswith("--") and arg.startswith(name + "="):
                found.append((name, arg[len(name) + 1:]))
                index += 1  # the attached form is one word: read on (C2-1)
                hit = True
                break
            if not name.startswith("--") and arg.startswith(name) and len(arg) > len(name) \
                    and not arg.startswith("--"):
                found.append((name, arg[len(name):]))
                index += 1  # the attached form is one word: read on (C2-1)
                hit = True
                break
        if not hit:
            index += 1
    return found


def _checkout_targets(found: list[str], verb: str, tail: list[str], where: str) -> None:
    """The paths a ``git checkout`` or ``git restore`` writes. A ``--`` puts
    the pathspec after it; without one, an operand that names a file or a
    directory on disk now is the path it restores, and any other operand is
    read as the branch it checks out. ``restore``'s ``-s``/``--source``
    takes the tree the paths come from, never a path of its own."""
    trimmed = _without_option_value(tail, _VALUE_OPTIONS["git"])
    if "--" in trimmed:
        marker = trimmed.index("--")
        paths = trimmed[marker + 1:]
    elif verb == "restore":
        paths = trimmed
    else:
        paths = [word for word in trimmed if _names_path(word, where)]
    for operand in _operands(paths):
        _add(found, operand, where)


def _names_path(word: str, where: str) -> bool:
    """Whether ``word`` names a file or a directory at parse time, so a
    ``git checkout`` of it restores the file instead of checking out a
    branch by the same name."""
    if not word or word.startswith("-"):
        return False
    text = word if word.startswith("/") else (
        os.path.join(where, word) if where else ""
    )
    try:
        return bool(text) and os.path.exists(text)
    except OSError:
        return False


# --- one path word -------------------------------------------------------------


def _add(found: list[str], word: str, where: str) -> None:
    """Resolve one as-typed path against ``where`` and append it, glob words
    expanded. A word that expands at run time, or a relative one with an
    unknown ``where``, names no file and is left out (decision D5)."""
    if not word:
        return
    if "$" in word or "`" in word:
        return
    text = word
    if not text.startswith("/"):
        if not where:
            return
        text = os.path.join(where, text)
    if any(mark in text for mark in _GLOB_MARKS):
        try:
            hits = _glob.glob(text)
        except Exception:  # a pattern the globber refuses is no path
            hits = []
        found.extend(hits[:_MAX_EXPANDED])
        return
    found.append(text)


def _clean(found: list[str]) -> list[str]:
    kept: list[str] = []
    for path in found:
        if path not in kept:
            kept.append(path)
    return kept


# --- redirects -----------------------------------------------------------------


def _redirect_target(op: str, target: str) -> str | None:
    """The target of a redirect that writes to a file: ``>``, ``>>``, ``>|``,
    ``&>``, ``&>>``, ``<>`` and the fd-hugged forms (``2>``), with ``<``'s
    family, an fd duplication (``2>&1``), ``/dev/null`` and ``&N`` left out."""
    if not target:
        return None
    base = op.lstrip("0123456789")
    if base not in (">", ">>", ">|", "&>", "&>>", "<>") and not (
        base == ">&" and not target.isdigit()
    ):
        return None
    if target == "/dev/null" or target.startswith("&"):
        return None
    return target


# --- argument shaping ----------------------------------------------------------


def _operands(args: list[str]) -> list[str]:
    """The non-option arguments: options are dropped, ``--`` ends them, a lone
    ``-`` (stdin/stdout) is not a file."""
    operands: list[str] = []
    end_of_options = False
    for arg in args:
        if end_of_options:
            operands.append(arg)
            continue
        if arg == "--":
            end_of_options = True
            continue
        if arg.startswith("-") and len(arg) > 1:
            continue
        if arg == "-":
            continue
        operands.append(arg)
    return operands


def _option_value(args: list[str], names: tuple[str, ...]) -> str | None:
    """The value of the first ``-t <dir>``-style option: separate
    (``-t <dir>``), fused (``-tdir``) or long with ``=`` (``--target-dir=d``,
    ``--target-directory=d``, S4R-rules-23)."""
    index = 0
    while index < len(args):
        arg = args[index]
        for name in names:
            if arg == name:
                if index + 1 < len(args):
                    return args[index + 1]
                continue
            if name.startswith("--"):
                if arg.startswith(name + "="):
                    return arg[len(name) + 1 :]
            elif (
                not arg.startswith("--")
                and arg.startswith(name)
                and len(arg) > len(name)
            ):
                return arg[len(name) :]
        index += 1
    return None


def _copy_like(found: list[str], program: str, args: list[str], where: str) -> None:
    """``cp``, ``mv`` and ``ln``: the destination is ``-t``'s directory (the
    source's base name there) or the last operand — inside an existing
    directory, the base name of each source beside it. ``mv``'s sources go
    too: they stop being what they were."""
    to_dir = _option_value(args, _TARGET_DIR_OPTIONS)
    trimmed = _without_option_value(args, _TARGET_DIR_OPTIONS)
    operands = _operands(trimmed)
    if to_dir is not None:
        for source in operands:
            _add(found, os.path.join(to_dir, os.path.basename(source)), where)
        return
    if not operands:
        return
    destination = operands[-1]
    sources = operands[:-1]
    if program == "mv":
        for source in sources:
            _add(found, source, where)
    if sources and _is_dir(destination, where):
        for source in sources:
            _add(found, os.path.join(destination, os.path.basename(source)), where)
    else:
        _add(found, destination, where)


def _without_bundled_value(args: list[str], tails: str) -> list[str]:
    """``args`` without a short-option bundle that ends in one of ``tails``
    (perl's ``-pe``, ``-ine``): that trailing letter takes the next word as
    its value, as a separate ``-e <script>`` would."""
    out: list[str] = []
    index = 0
    while index < len(args):
        arg = args[index]
        if (
            arg.startswith("-")
            and not arg.startswith("--")
            and len(arg) >= 3
            and arg[-1] in tails
            and arg[1:].isalpha()
            and index + 1 < len(args)
        ):
            index += 2
            continue
        out.append(arg)
        index += 1
    return out


def _without_option_value(args: list[str], names: tuple[str, ...]) -> list[str]:
    """``args`` without every ``-t <dir>``-style pair (attached forms survive:
    they are one word)."""
    if not names:
        return args
    out: list[str] = []
    index = 0
    while index < len(args):
        if any(args[index] == name for name in names) and index + 1 < len(args):
            index += 2
            continue
        out.append(args[index])
        index += 1
    return out


def _has_script_option(args: list[str]) -> bool:
    """Whether sed's program came as an option (``-e``, ``-f``, ``-ne``,
    ``--expression=``): the operands are then all files."""
    for arg in args:
        if arg in ("-e", "-f", "--expression", "--file"):
            return True
        if arg.startswith("--expression=") or arg.startswith("--file="):
            return True
        if arg.startswith("-") and not arg.startswith("--") and len(arg) > 2:
            if "e" in arg or "f" in arg:
                return True
    return False


def _perl_scripted(args) -> bool:
    """Whether perl's program came as an option (``-e``, ``-E``, the bundled
    ``-ne``/``-pE``, ``--execute=``): the operands are then all files.
    Without it the first operand is the program file (S4R-rules-23).
    Perl's ``-f`` takes no value and scripts nothing (S4R-rules-C2-3).
    ``M``, ``F`` and ``I`` take the rest of their word as a value, so
    ``-MData::Dumper`` is a module name, never a script option."""
    for arg in args:
        if arg in ("-e", "-E"):
            return True
        if arg.startswith("--execute") or arg.startswith("--eval"):
            return True
        if not arg.startswith("-") or arg.startswith("--") or len(arg) < 2:
            continue
        for char in arg[1:]:
            if char in _PERL_VALUE_LEADERS:
                break  # the rest of the word is that option's value
            if char in "eE":
                return True
    return False


def _is_dir(destination: str, where: str) -> bool:
    try:
        text = destination
        if not text.startswith("/"):
            if not where:
                return False
            text = os.path.join(where, text)
        return os.path.isdir(text)
    except OSError:
        return False


def _sed_in_place(arg: str) -> bool:
    """``-i``, ``-ibak`` (an attached suffix), ``--in-place``, ``--in-place=bak``."""
    if arg == "-i" or arg == "--in-place" or arg.startswith("--in-place="):
        return True
    return arg.startswith("-i") and len(arg) > 2


def _perl_in_place(arg: str) -> bool:
    """``-i``, ``-i.bak``, or ``i`` bundled before a value-less option
    (``-pi``, ``-lpei``). The letters ``M``, ``F`` and ``I`` take the rest of
    the word as their value, so ``-Mail`` is a module named ``ail`` and never
    in place (S4R-rules-23)."""
    if arg == "-i" or arg.startswith("-i"):
        return True
    if not arg.startswith("-") or arg.startswith("--") or len(arg) < 3:
        return False
    for char in arg[1:]:
        if char == "i":
            return True
        if char in _PERL_VALUE_LEADERS:
            return False  # the rest of the word is that option's value
        if not char.isalpha():
            return False  # a separator ends the bundled letters
    return False

"""The tool's one git subprocess helper (state-core.md 3.3).

Every git call the product makes runs on :func:`_run`, through
:func:`git` (text, stdout without its trailing newline) or
:func:`git_bytes` (raw bytes, plan D11); ``_run`` is the one home of the
subprocess call and of the three :class:`GitError` branches — a timeout
(code 124), a ``git`` that cannot run (127) and a non-zero exit. It sets
``LC_ALL=C`` so messages and paths never depend on the person's locale,
and ``GIT_TERMINAL_PROMPT=0`` so a credential prompt can never hang a
hook. The repository-locating ``GIT_*`` variables are stripped from the
inherited environment, so ``cwd`` decides the repository even under a hook
or script that exports ``GIT_DIR``; the caller's ``GIT_NAMESPACE`` and
``GIT_REPLACE_REF_BASE`` go with them, so a replacement base or a
namespace of the caller's shell moves no answer of the tool's git children
(ORCH-1104). Beside them the runner drops the caller's history- and
configuration-shaping variables — a graft or shallow file, a
``GIT_CONFIG_COUNT``/``KEY``/``VALUE`` trio, ``GIT_CONFIG_PARAMETERS``,
an external diff, the caller's own diff options and ceiling directories
(ORCH-1415, ruling (P3)) — and
sets ``GIT_NO_REPLACE_OBJECTS=1``: every git child of the runner, and
the children outside it that the next paragraph names, reads commits,
trees and blobs as the objects hold them, however a replacement
ref that stands in the repository was made (ORCH-1429, ruling (P0) of
2026-12-07); a caller that names one of the variables on purpose in
``env`` still wins.

The setting is named once here, :data:`OBJECTS_AS_HELD`, and the git
children that start outside this module carry it, and the strip, beside
the runner's: :func:`vsdd.delivery.local.hook_git` hands it to
``ctx.run`` beside ``LC_ALL`` and ``GIT_TERMINAL_PROMPT`` and takes the
caller's git environment back out with the command's own ``unset -v``
prefix, its names read from :func:`dropped_names` — the merge, the
commit and the fast-forward a hook may run — and the raw readers of
``vsdd.gates.env`` (the ``rev-parse HEAD`` of ``_head``, the
``cat-file -e`` and ``for-each-ref --contains`` of ``_head_refused``)
build their environment from :func:`_environment`
(co-final-product-277-C1-1). The children that start outside this
module without the setting and the strip, yet: the three git children
of ``vsdd.state.surveys.settle`` (two in ``_changed_since``, one in
``_record_commits``), ``vsdd.state.surveys.ingest``::``_inventory`` and
``vsdd.doctor.checks_sandbox``::``_git_plain`` — beside the
``git commit-tree -S`` child of the same module's ``_sign_probe`` —
each held by its own
unit, and ``vsdd.hooks.gitfs``::``git``, left to the hooks' own reading
(ruling (P4)).

The owner's entry (ORCH-1415, ruling (P5)): the tool reads history and
files as the repository's objects hold them. Replacement refs a person
keeps on purpose (``git replace``, a converted graft) are not followed by
the tool, though git itself still follows them. What a person does:
nothing — or makes the replacement real (``git filter-repo``, or a merge)
if the tool should see it.
"""

from __future__ import annotations

import os
import re
import signal
import subprocess

__all__ = []

#: The subcommands of git that reach the network (plan team-sync 3.1). Such
#: a call takes the network form: it can never wait for a person.
NETWORK_COMMANDS = ("ls-remote", "fetch", "push")

#: The settings and environment of the network form (topics/team-sync.md,
#: "Credentials"; finding WB-team-core-1, one home here): no askpass program
#: runs, no credential helper may interact, and ssh is told never to ask.
_NETWORK_ARGS = ("-c", "core.askPass=", "-c", "credential.interactive=false")
_NETWORK_ENV = {"GIT_ASKPASS": "", "SSH_ASKPASS_REQUIRE": "never"}

#: The one home of the objects-as-held setting (ORCH-1429, ruling (P0);
#: named once by co-final-product-277-C1-1): :func:`_environment` applies
#: it, beside the strip of the caller's git variables
#: (:func:`dropped_names`), to every child it builds, and the git children
#: that start outside this module — :func:`vsdd.delivery.local.hook_git`
#: through ``ctx.run`` and the raw readers of ``vsdd.gates.env`` — carry
#: it beside the runner's environment, so every git child of the runner,
#: and the children outside it that the module docstring's paragraph
#: names, reads commits, trees and blobs as the objects hold them.
OBJECTS_AS_HELD = {"GIT_NO_REPLACE_OBJECTS": "1"}

#: The four global pathspec settings that make git read a pathspec
#: literally, with the other three modes forced off (git reads ``0`` as
#: off): the one home of the four (finding ORCH-882), read as one object by
#: :mod:`vsdd.state.commits` for the state paths and by the flag scanner's
#: per-file patch call (finding fix-red-by-removal-C2-4 named the need).
#: A record or file name may hold ``[ ] * ?`` and a leading ``:``, and git
#: reads those as patterns and pathspec magic; literal mode beside a
#: person's inherited glob or icase setting makes git exit 128, so those
#: two are forced off, and noglob with them so that the four stand as one
#: set (git 2.43.0 tolerates noglob beside literal, measured). The call
#: takes them by ``env=`` — they are never written into this process's
#: ``os.environ``, where another thread of the same process would see them
#: while the call runs.
LITERAL_PATHSPECS = {
    "GIT_LITERAL_PATHSPECS": "1",
    "GIT_GLOB_PATHSPECS": "0",
    "GIT_NOGLOB_PATHSPECS": "0",
    "GIT_ICASE_PATHSPECS": "0",
}


def subcommand(args: tuple[str, ...]) -> str:
    """The first argument that is no option and no value of ``-c`` or
    ``-C``: the subcommand a ``git`` argv runs (plan team-sync 3.1)."""
    skip = False
    for arg in (str(a) for a in args):
        if skip:
            skip = False
            continue
        if arg in ("-c", "-C"):
            skip = True
            continue
        if arg.startswith("-"):
            continue
        return arg
    return ""


class GitError(Exception):
    """A git command failed (or timed out). ``returncode`` and ``stderr``."""

    def __init__(self, message: str, returncode: int, stderr: str):
        super().__init__(message)
        self.returncode = returncode
        self.stderr = stderr


#: Environment variables that tell git where its repository lives. They are
#: stripped, so ``git(cwd, ...)`` always addresses ``cwd``; a caller that
#: really wants one passes it in ``env`` and wins over the stripping. The
#: caller's ``GIT_NAMESPACE`` and ``GIT_REPLACE_REF_BASE`` are stripped
#: beside them (ORCH-1104, ruling (V2)(2) of 2026-12-07): a replacement
#: base or a namespace named by the caller's shell must not move what the
#: tool's git children read.
_REPO_LOCATING_KEYS = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_COMMON_DIR",
    "GIT_NAMESPACE",
    "GIT_REPLACE_REF_BASE",
)


#: The caller's history- and configuration-shaping variables the runner
#: drops beside the repository-locating keys (ORCH-1415, ruling (P3) of
#: 2026-12-07; measured by the report of co-final-product-254, e1 to e9):
#: a graft or shallow file cuts the history a reader walks, a
#: ``GIT_CONFIG_COUNT``/``KEY``/``VALUE`` trio or ``GIT_CONFIG_PARAMETERS``
#: injects configuration, an external diff runs the caller's program in the
#: product's ``git diff``, and ceiling directories can make a child asked
#: from a subfolder answer "not a git repository". ``GIT_DIFF_OPTS`` is
#: dropped beside them (co-final-product-369-C2-7): git reads it after the
#: command's own options, so it would override the fixed words the id's
#: ``git diff`` reads by (the hunk split a moved line is told apart by).
#: A caller that names one on purpose in ``env`` still wins — ``extra`` is
#: applied after the strip.
_CALLER_GIT_KEYS = (
    "GIT_GRAFT_FILE",
    "GIT_SHALLOW_FILE",
    "GIT_CONFIG_COUNT",
    "GIT_CONFIG_PARAMETERS",
    "GIT_EXTERNAL_DIFF",
    "GIT_DIFF_OPTS",
    "GIT_CEILING_DIRECTORIES",
)

#: The numbered pairs that ride ``GIT_CONFIG_COUNT``: any
#: ``GIT_CONFIG_KEY_<n>`` and ``GIT_CONFIG_VALUE_<n>`` is dropped with the
#: count that sizes them (ORCH-1415, ruling (P3)). The digits are ASCII,
#: ``[0-9]`` and never ``\d`` — in Python ``\d`` answers Unicode digits
#: too, a name neither git reads nor a shell can unset — so every name the
#: matcher answers is a shell identifier by construction and the delivery's
#: guard in :func:`vsdd.delivery.local._strip_prefix` is reached by no
#: environment (co-final-product-277-r4-C1-1). The end is ``\Z`` and
#: not ``$``: ``$`` also matches before a final line feed, so a name that
#: ends in one would be taken for a counted pair — a name no shell can
#: export or unset (co-final-product-277-r4, ruling (S5)).
_CONFIG_PAIR = re.compile(r"^GIT_CONFIG_(?:KEY|VALUE)_[0-9]+\Z")


def dropped_names(environment: dict | None = None) -> list[str]:
    """The names of ``environment`` the runner's strip takes out: the
    repository-locating and shaping tuples and the counted-pair matcher
    exactly as they stand, answered as one sorted list. The one reading of
    the strip beside :func:`_environment` itself
    (co-final-product-277-r3, ruling (R2)):
    :func:`vsdd.delivery.local.hook_git` builds its ``unset -v`` prefix
    from this answer, so the children it starts owe the caller's git
    environment nothing the runner's children do not; :func:`_environment`'s
    own answer does not move by a byte for any environment. Without an
    argument, the names of this process's environment."""
    env = os.environ if environment is None else environment
    return sorted(
        key
        for key in env
        if key in _REPO_LOCATING_KEYS
        or key in _CALLER_GIT_KEYS
        or _CONFIG_PAIR.match(key) is not None
    )


def _environment(extra: dict | None = None) -> dict:
    """The git environment (WR-flags-core-11, one home): the stripped
    repository-locating variables, the caller's shaping variables dropped
    (ORCH-1415 (P3)), ``LC_ALL=C``, ``GIT_TERMINAL_PROMPT=0`` and
    ``GIT_NO_REPLACE_OBJECTS=1`` — every child reads commits, trees and
    blobs as the objects hold them (ORCH-1429, ruling (P0), the variable
    set after the strip and before ``extra``); ``extra`` wins over them
    all. :func:`git` and :func:`git_bytes` both run under it."""
    full = {
        key: value
        for key, value in os.environ.items()
        if key not in _REPO_LOCATING_KEYS
        and key not in _CALLER_GIT_KEYS
        and _CONFIG_PAIR.match(key) is None
    }
    full["LC_ALL"] = "C"
    full["GIT_TERMINAL_PROMPT"] = "0"
    # Every child reads commits, trees and blobs as the objects hold them:
    # a replacement ref that stands in the repository is not followed
    # (ORCH-1429, ruling (P0) of 2026-12-07), set after the strip and
    # before the caller's ``extra``, from the one named home. A caller's
    # ``extra`` wins; a caller's ``"0"`` suppresses the default outright,
    # for this machine's git (2.43.0, measured 2026-12-07) honours no
    # *value* of the variable but its absence — 0, false and 1 all stand
    # the replacements aside — so the only spelling that makes a caller's
    # opt-out read through replacements is the key's omission from the
    # child (ruling (P2)).
    full.update(OBJECTS_AS_HELD)
    if extra:
        full.update(extra)
        if str(full.get("GIT_NO_REPLACE_OBJECTS", "1")).strip() in ("", "0"):
            del full["GIT_NO_REPLACE_OBJECTS"]
    return full


def _run(
    cwd,
    args: tuple[str, ...],
    *,
    text: bool,
    timeout: int,
    input: str | bytes | None,  # noqa: A002 - the subprocess spelling
    env: dict | None,
    check: bool,
):
    """The one subprocess call of this module, and the one home of all
    three :class:`GitError` branches (WR-flags-core-11): the argv, the
    environment of :func:`_environment`, the timeout (124), a ``git``
    that cannot run (127) and — under ``check`` — the non-zero exit, its
    ``.stderr`` decoded. Answers the completed run; the caller reads the
    stdout.

    A text call is run on raw bytes and decoded here (finding ORCH-1732):
    when git separates the stream by NUL (a ``-z`` argument), the text is
    :func:`_decode`'s alone and every carriage return git wrote survives
    in every field of the stream — in a file's name and in the fields of a
    ``-z`` log alike (a subject, an author, a body): :func:`vsdd.state.
    handcommits._log_range` lists a subject holding an inner carriage
    return where the base answered the 5.4 shape refusal. Only a stream
    without ``-z`` is folded by :func:`_fold`, the rule a text read has
    always had, so no answer of those streams moves where no name holds a
    carriage return.

    A text call whose subcommand is in :data:`NETWORK_COMMANDS` takes the
    network form (plan team-sync 3.1): the two ``-c`` settings first, the
    askpass environment, standard input from ``/dev/null``, a session of
    its own, and at the limit the whole process group killed — a waiting
    askpass or credential helper would survive a kill of git alone."""
    full = _environment(env)
    if text and subcommand(args) in NETWORK_COMMANDS:
        return _run_network(cwd, args, timeout=timeout, env=full, check=check)
    # ORCH-1732: the run is on bytes; the fold below is a stream's own: a
    # NUL-separated stream keeps every carriage return git wrote, and a
    # stream without -z is folded as a text read always was.
    whole_names = text and "-z" in (str(a) for a in args)
    input_bytes = input
    if input is not None and not isinstance(input, bytes):
        input_bytes = input.encode("utf-8", "surrogateescape")
    try:
        proc = subprocess.run(
            ["git", *(str(a) for a in args)],
            cwd=str(cwd),
            capture_output=True,
            text=False,
            input=input_bytes,
            timeout=timeout,
            env=full,
        )
    except subprocess.TimeoutExpired as exc:
        # TimeoutExpired carries raw bytes even under text=True.
        detail = exc.stderr or b""
        if isinstance(detail, str):
            detail = detail.encode("utf-8", "replace")
        rendered = detail.decode("utf-8", "replace").strip()
        raise GitError(
            f"git {' '.join(map(str, args))} timed out after {timeout} s: {rendered}",
            124,
            rendered,
        ) from exc
    except FileNotFoundError as exc:
        raise GitError(
            f"git is not available: {exc}", 127, f"git is not available: {exc}"
        ) from exc
    if text:
        proc.stdout = _decode(proc.stdout)
        proc.stderr = _decode(proc.stderr)
        if not whole_names:
            proc.stdout = _fold(proc.stdout)
            proc.stderr = _fold(proc.stderr)
    if check and proc.returncode != 0:
        stderr = proc.stderr
        if isinstance(stderr, bytes):
            stderr = stderr.decode("utf-8", "replace")
        raise GitError(
            f"git {' '.join(map(str, args))} exited {proc.returncode}: {stderr.strip()}",
            proc.returncode,
            stderr,
        )
    return proc


def _decode(raw: bytes | str) -> str:
    if isinstance(raw, str):
        return raw
    return raw.decode("utf-8", "surrogateescape")


def _fold(text: str) -> str:
    """Universal newlines, the rule a text read has always applied (finding
    ORCH-1732): every ``\\r\\n`` and every lone ``\\r`` a ``\\n``. Only a
    stream without ``-z`` takes it; a NUL-separated stream keeps every
    carriage return git wrote, in a name and in a field alike."""
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _run_network(cwd, args, *, timeout: int, env: dict, check: bool):
    """The network form of :func:`_run` (plan team-sync 3.1, fact 10): the
    two ``-c`` settings first, the askpass environment, standard input from
    ``/dev/null``, the call in a session of its own, and at the limit the
    whole process group killed — git alone killed left a waiting transport
    running (fact 10). A call that would have asked a person fails at
    once, with git's own line."""
    argv = ["git", *_NETWORK_ARGS, *(str(a) for a in args)]
    full = dict(env)
    full.update(_NETWORK_ENV)
    try:
        proc = subprocess.Popen(
            argv,
            cwd=str(cwd),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            stdin=subprocess.DEVNULL,
            start_new_session=True,
            env=full,
        )
    except FileNotFoundError as exc:
        raise GitError(
            f"git is not available: {exc}", 127, f"git is not available: {exc}"
        ) from exc
    try:
        out, err = proc.communicate(timeout=max(int(timeout), 1))
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)  # the session made pid the group
        except OSError:
            pass
        out, err = proc.communicate()
        rendered = _decode(err or b"").strip()
        raise GitError(
            f"git {' '.join(map(str, args))} timed out after {timeout} s: {rendered}",
            124,
            rendered,
        ) from None
    code = proc.returncode
    if check and code != 0:
        raise GitError(
            f"git {' '.join(map(str, args))} exited {code}: {_decode(err or b'').strip()}",
            code,
            _decode(err or b""),
        )
    return subprocess.CompletedProcess(argv, code, _decode(out or b""), _decode(err or b""))


def git(
    cwd,
    *args: str,
    check: bool = True,
    timeout: int = 60,
    input: str | None = None,  # noqa: A002 - the subprocess spelling
    env: dict | None = None,
) -> str:
    """Run ``git <args>`` in ``cwd``; stdout without its trailing newline.

    A call whose stream git separates by NUL (a ``-z`` argument) keeps
    every carriage return git wrote, in a name and in the fields of a
    ``-z`` log alike (a subject, an author, a body): the caller is handed
    what git wrote (finding ORCH-1732; ``vsdd.state.handcommits.
    _log_range`` lists a subject holding an inner carriage return where
    the base answered the 5.4 shape refusal). Every other call folds a
    ``\\r\\n`` and a lone ``\\r`` to a ``\\n``, as a text read always has.

    Raises :class:`GitError` with ``.returncode`` and ``.stderr`` on a non-zero
    exit when ``check``, on a timeout, and when ``git`` itself cannot run;
    all three branches are :func:`_run`'s.
    """
    proc = _run(cwd, args, text=True, timeout=timeout, input=input, env=env, check=check)
    out = proc.stdout
    return out[:-1] if out.endswith("\n") else out


def git_bytes(
    cwd,
    *args: str,
    timeout: int = 60,
    input: bytes | None = None,  # noqa: A002 - the subprocess spelling
    env: dict | None = None,
) -> bytes:
    """Run ``git <args>`` in ``cwd``; stdout as raw bytes, undecoded (plan
    D11, flags-core): a patch may hold bytes that are no UTF-8, which
    :func:`git`'s text decoding would lose. ``input`` feeds the command's
    standard input as raw bytes (finding WR-team-sync-C1-4: a merged
    result is hashed as the exact bytes, no text round trip). ``env`` is
    handed to :func:`_run` as :func:`git`'s is (finding ORCH-882: the
    scanner's four literal-pathspec settings ride it, never the process
    environment). The subprocess call and the three error branches are
    :func:`_run`'s, the environment :func:`_environment`'s; a non-zero
    exit always raises :class:`GitError`, its ``.stderr`` the decoded
    text."""
    proc = _run(cwd, args, text=False, timeout=timeout, input=input, env=env, check=True)
    return proc.stdout


def cat_file_batch(cwd) -> subprocess.Popen:
    """One ``git cat-file --batch`` child in ``cwd``, appended last (plan
    widen/wave-3/flags-plan.md 3.3; ``git()``, which team-sync rewrites,
    stands unchanged above): feed it an object id a line, and each answers
    ``<oid> <type> <size>\\n`` then ``size`` bytes then ``\\n``; an absent
    object answers ``<oid> missing\\n``. Raw streams both ways, no capture:
    the caller reads as the answers come. The environment is
    :func:`_environment`'s, so ``cwd`` decides the repository and no
    credential prompt can hang the child. The caller owns the child: it
    closes the pipes and waits."""
    try:
        return subprocess.Popen(  # noqa: S603 - the product's own git child
            ["git", "cat-file", "--batch"],
            cwd=str(cwd),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env=_environment(None),
        )
    except FileNotFoundError as exc:
        raise GitError(f"git is not available: {exc}", 127, f"git is not available: {exc}") from exc

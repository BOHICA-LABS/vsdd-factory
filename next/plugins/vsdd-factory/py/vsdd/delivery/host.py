"""The one host module of pull-request delivery (plan delivery-pr.md 3.4,
D33-18, D2, D5). The only file of the plugin that names the vendor's tool.

Every function raises :class:`HostError` and nothing else. A run callable —
the ``Run`` type — executes one argv and answers ``(exit, stdout, stderr)``;
:func:`job_run` serves a delivery worker (through the job's ``ctx.run``),
:func:`plain_run` a caller outside a job (closed input, the group killed at
the limit). Only the exit statuses 4 (login) and 127 (missing) decide
anything on their own (D2); a JSON answer that leaves this module's tables
(:data:`_PULL_FIELDS`, the buckets of :func:`checks`) is ``unreadable``, so
an unknown value is never read as ``pass``, ``yes`` or ``merged`` (5.1).
"""

from __future__ import annotations

import json
import os
import re
import shlex
import signal
import subprocess
from collections import namedtuple
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Sequence

#: What a rule guards (D33-18): the argv prefix of the one merge the host makes.
MERGE_ARGV = (("gh", "pr", "merge"),)

# ---------------------------------------------------------------------------
# The rule tables (plan wave-3 rules-bash 3.5, the finding D33-18): what the
# rules read of the host tool's calls, each a table of ``(words, value)``
# rows for :func:`vsdd.hooks.families.argv_match`. The rules never spell the
# program's name: they read these tables, so no second home drifts.

#: The family of a host-tool call: the reads are ``git-read`` (the family
#: table, D41 answer 8); the pull request's writes are ``gh-pr``; every other
#: call of the program is ``git-other``.
FAMILY_ARGV = (
    (("gh", "pr", "view"), "git-read"),
    (("gh", "pr", "list"), "git-read"),
    (("gh", "pr", "status"), "git-read"),
    (("gh", "pr", "checks"), "git-read"),
    (("gh", "pr", "diff"), "git-read"),
    (("gh", "run", "view"), "git-read"),
    (("gh", "run", "list"), "git-read"),
    (("gh", "auth", "status"), "git-read"),
    (("gh", "pr", "create"), "gh-pr"),
    (("gh", "pr", "edit"), "gh-pr"),
    (("gh", "pr", "merge"), "gh-pr"),
    (("gh",), "git-other"),
)

#: The host-tool calls a delete or a close, each with its ``bash-destructive``
#: code (the rules row reads the value as the code).
DESTRUCTIVE_ARGV = (
    (("gh", "repo", "delete"), "gh_repo_delete"),
    (("gh", "release", "delete"), "gh_release_delete"),
    (("gh", "issue", "delete"), "gh_issue_delete"),
    (("gh", "pr", "close"), "gh_pr_close"),
)

#: The calls whose option values carry the pull request's title and body
#: text, the options that hold them, and the file options whose file is read:
#: read by ``bash-git``'s attribution check.
PULL_TEXT_ARGV = (
    (("gh", "pr", "create"), True),
    (("gh", "pr", "edit"), True),
)
PULL_TEXT_OPTIONS = ("-t", "--title", "-b", "--body")
PULL_TEXT_FILE_OPTIONS = ("-F", "--body-file")

#: The message form's ruled host commands (ORCH-2029, the round
#: co-final-product-439): the commands whose body option may carry the
#: message form's substitution, the reader in :mod:`vsdd.hooks.shell`
#: reading them from here by a public name, as the merge guard reads
#: :data:`MERGE_ARGV` (the finding ORCH-2257: no file but this module and
#: the secrets rule spells the tool).
MESSAGE_FORM_COMMANDS = (
    (("gh", "pr", "create"), ("--body",)),
    (("gh", "pr", "edit"), ("--body",)),
    (("gh", "issue", "create"), ("--body",)),
    (("gh", "issue", "comment"), ("--body",)),
    (("gh", "pr", "comment"), ("--body",)),
)

#: The call that opens a pull request, and the options whose value names the
#: head branch it opens from: read by ``bash-git``'s spike check.
PULL_OPEN_ARGV = ((("gh", "pr", "create"), True),)
PULL_HEAD_OPTIONS = ("-H", "--head")

#: The pull request's JSON fields, and the checks', as the tables of this
#: module read them (5.4 (3)).
PULL_FIELDS = ("number,url,state,headRefOid,headRefName,baseRefName,mergeable,"
               "mergeCommit,body,isCrossRepository")
CHECK_FIELDS = "bucket,name,link"

_STATE_IN = {"OPEN": "open", "CLOSED": "closed", "MERGED": "merged"}
_MERGEABLE_IN = {"MERGEABLE": "yes", "CONFLICTING": "conflicting", "UNKNOWN": "unknown"}

#: A title is one argument; a longer one is cut (5.1).
TITLE_CAP = 200

_RUN_ENV = {"LC_ALL": "C", "GIT_TERMINAL_PROMPT": "0", "GH_PROMPT_DISABLED": "1"}

Repo = namedtuple("Repo", "host owner name")

#: The grammar of 5.4 (1): the addresses ``serves`` answers a repository for.
SERVES_GRAMMAR = (
    "https://[<user>[:<pw>]@]github.com/<owner>/<name>[.git][/]",
    "git@github.com:<owner>/<name>[.git]",
    "ssh://git@github.com/<owner>/<name>[.git]",
)

_SERVES: tuple = (
    re.compile(
        r"^https://(?:[^/:@\s]+(?::[^/@\s]*)?@)?github\.com/"
        r"([A-Za-z0-9._-]+)/([A-Za-z0-9._-]+?)(?:\.git)?/?$",
        re.ASCII,
    ),
    re.compile(r"^git@github\.com:([A-Za-z0-9._-]+)/([A-Za-z0-9._-]+?)(?:\.git)?$",
               re.ASCII),
    re.compile(r"^ssh://git@github\.com/([A-Za-z0-9._-]+)/([A-Za-z0-9._-]+?)(?:\.git)?$",
               re.ASCII),
)

_USERINFO = re.compile(r"^(https?://)([^/@\s]+@)(.*)$")

_CREDENTIAL_AT = re.compile(r"^([^@\s]+)@github\.com(:|$)")


class HostError(Exception):
    """Anything the host module cannot answer (3.4). ``code`` is ``missing``
    (exit 127), ``login`` (exit 4), ``failed``, ``unreadable`` or ``timeout``;
    ``message`` names the fix."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass
class Pull:
    """One pull request as the module speaks of it (3.4)."""

    number: int
    url: str
    state: str
    head: str
    branch: str
    base: str
    merged: str
    mergeable: str
    body: str


@dataclass
class Checks:
    """The checks of one pull request: ``state`` is ``pass``, ``fail``,
    ``pending`` or ``none``; ``failing`` pairs of name and link; ``pending``
    the names still running (D5)."""

    state: str
    failing: list
    pending: list


# ----------------------------------------------------------- the run makers ---


def job_run(ctx) -> Callable[..., tuple]:
    """A ``Run`` for the delivery worker (3.4): every call goes through
    ``ctx.run``, which holds it to the job's time limit. Standard error is
    diverted to a file of the job, so the JSON on standard output stays
    alone; input is closed (F10)."""

    def run(argv: Sequence[str]) -> tuple[int, str, str]:
        from .local import log_lines as _write_lines

        tmp = Path(ctx.root) / ".factory" / "local" / "tmp"
        tmp.mkdir(parents=True, exist_ok=True)
        err = tmp / f"{ctx.key}.gh.err"
        out = tmp / f"{ctx.key}.gh.out"
        command = " ".join(shlex.quote(str(one)) for one in argv) + " 2>" + shlex.quote(str(err))
        try:
            result = ctx.run(command, cwd=Path(ctx.root), env=dict(_RUN_ENV), output=out)
        except OSError as exc:
            # the call could not be started at all (5.1, WR-delivery-pr-13);
            # a defect in the runner is no host answer and reaches the job
            # layer's "" row as raised
            raise HostError("failed", f"gh could not be run: {exc}") from exc
        text = out.read_text(encoding="utf-8", errors="replace") if out.is_file() else ""
        err_text = err.read_text(encoding="utf-8", errors="replace") if err.is_file() else ""
        _write_lines(ctx.log, err_text)
        return result.returncode, text, err_text

    return run


def plain_run(cwd, *, timeout: float = 20.0, environ: dict | None = None) -> Callable[..., tuple]:
    """A ``Run`` for a caller outside a job (3.4): input closed, the process
    group killed at the limit, one process group of its own. ``environ``
    (doctor's keyword, 3.4) adds keys over the ambient environment; ``None``
    is today's behaviour."""

    def run(argv: Sequence[str]) -> tuple[int, str, str]:
        process = subprocess.Popen(  # noqa: S603 - argv never passes a shell
            [str(one) for one in argv],
            cwd=str(cwd),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env={**os.environ, **_RUN_ENV, **(environ or {})},
            start_new_session=True,
        )
        try:
            out, err = process.communicate(timeout=max(float(timeout), 0.0))
        except subprocess.TimeoutExpired:
            try:
                os.killpg(os.getpgid(process.pid), signal.SIGKILL)
            except OSError:
                pass
            process.kill()
            process.communicate()
            raise HostError(
                "timeout", f"gh was still running after {int(timeout)} s: try again"
            ) from None
        return process.returncode, out.decode("utf-8", "replace"), err.decode("utf-8", "replace")

    return run


# ------------------------------------------------------------------ helpers ---


def _slug(repo: Repo) -> str:
    return f"{repo.owner}/{repo.name}"


def _argv(repo: Repo, *words: str) -> list:
    return ["gh", *words, "-R", _slug(repo)]


def _last_line(text: str) -> str:
    lines = [one for one in (text or "").splitlines() if one.strip()]
    return lines[-1].strip() if lines else ""


def _call(run, argv: Sequence[str]) -> tuple[int, str, str]:
    try:
        exit_, out, err = run(list(argv))
    except HostError:
        raise
    except FileNotFoundError as exc:
        raise HostError(
            "missing", "gh is not on PATH: install the GitHub command-line tool (gh)"
        ) from exc
    except OSError as exc:
        raise HostError("failed", f"gh could not be started: {exc}") from exc
    if exit_ == 127:
        raise HostError(
            "missing", "gh is not on PATH: install the GitHub command-line tool (gh)"
        )
    if exit_ == 4:
        raise HostError("login", "gh is not logged in: run gh auth login in a terminal")
    return int(exit_), out, err


def _need_zero(run, argv: Sequence[str], what: str) -> str:
    exit_, out, err = _call(run, argv)
    if exit_ != 0:
        raise HostError("failed", f"{what}: {_last_line(err) or _last_line(out) or f'exit {exit_}'}")
    return out


def _json_of(run, argv: Sequence[str], what: str):
    out = _need_zero(run, argv, what)
    try:
        return json.loads(out)
    except ValueError as exc:
        raise HostError("unreadable", f"{what}: the answer is not JSON ({exc})") from exc


def _json_or_fail(out: str, err: str, exit_: int, what: str):
    """The JSON of an answer that may have exited non-zero: the JSON present
    is read whoever called; silence on a non-zero exit is ``failed`` (D2)."""
    if (out or "").strip():
        try:
            return json.loads(out)
        except ValueError as exc:
            raise HostError("unreadable", f"{what}: the answer is not JSON ({exc})") from exc
    if exit_ != 0:
        raise HostError("failed", f"{what}: {_last_line(err) or f'exit {exit_}'}")
    raise HostError("unreadable", f"{what}: the answer is not JSON (empty)")


def _oid_of(raw: dict) -> str:
    """``mergeCommit`` as the module reads it (5.4 (3)): a bare string, or
    gh's export form ``{"oid": <id>}``; ``""`` when absent. Anything else is
    unreadable."""
    value = raw.get("mergeCommit")
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, dict) and isinstance(value.get("oid"), str):
        return str(value["oid"])
    raise HostError(
        "unreadable", "the pull request's merge commit is not the tables'"
    )


def _field_of(raw: dict, key: str) -> str:
    """One string field of the pull request's JSON: absent and ``null`` are
    empty, anything but a string is unreadable (5.4 (3))."""
    value = raw.get(key)
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    raise HostError(
        "unreadable", f"the pull request's field {key} is not the tables'"
    )


def _pull_of(raw: dict) -> Pull:
    try:
        if not isinstance(raw, dict):
            raise HostError("unreadable", "a pull request row is not an object")
        number_value = raw.get("number")
        if not isinstance(number_value, int) or isinstance(number_value, bool):
            raise HostError("unreadable", "the pull request's number is not the tables'")
        state_value = str(raw.get("state", ""))
        if state_value not in _STATE_IN:
            raise HostError(
                "unreadable", f"the pull request's state is not the tables': {state_value}"
            )
        mergeable_value = str(raw.get("mergeable", ""))
        if mergeable_value not in _MERGEABLE_IN:
            raise HostError(
                "unreadable",
                f"the pull request's mergeability is not the tables': {mergeable_value}",
            )
        url = _field_of(raw, "url")
        if not url:
            raise HostError("unreadable", "the pull request's url is empty")
        head = _field_of(raw, "headRefOid")
        branch = _field_of(raw, "headRefName")
        base = _field_of(raw, "baseRefName")
        body = _field_of(raw, "body")
        merged = _oid_of(raw)
        state = _STATE_IN[state_value]
        if state == "merged" and not merged:
            # a merged pull request without a merge commit is not the tables'
            raise HostError(
                "unreadable", "the merged pull request names no merge commit"
            )
        return Pull(
            number=number_value,
            url=url,
            state=state,
            head=head,
            branch=branch,
            base=base,
            merged=merged,
            mergeable=_MERGEABLE_IN[mergeable_value],
            body=body,
        )
    except HostError:
        raise
    except (KeyError, TypeError, ValueError) as exc:
        raise HostError(
            "unreadable", f"the pull request's fields are not the tables': {exc}"
        ) from exc


def _pulls_of(raw) -> list:
    if not isinstance(raw, list):
        raise HostError("unreadable", "the pull request list is not a list")
    return [_pull_of(one) for one in raw]


# ------------------------------------------------------- the module's rows ---


def serves(address: str) -> Repo | None:
    """The repository an address names (5.4 (1)): ``None`` whenever the
    grammar does not hold — another host, a path, an empty string, a leading
    or trailing space. The configured address is read, not the rewritten one
    (D3)."""
    text = str(address or "")
    for pattern in _SERVES:
        found = pattern.match(text)
        if found:
            return Repo(host="github.com", owner=found.group(1), name=found.group(2))
    return None


def shown(address: str) -> str:
    """The address without any user or password part (5.4 (1))."""
    text = str(address or "").strip()
    text = _USERINFO.sub(r"\1\3", text)
    return _CREDENTIAL_AT.sub(r"github.com\2", text)


def find(run, repo: Repo, branch: str, base: str) -> list:
    """This repository's own pull requests of that head and base, any state,
    newest first (3.4): a pull request of a fork carrying the same branch
    name is not this repository's and is left out."""
    raw = _json_of(
        run,
        _argv(repo, "pr", "list", "--head", branch, "--base", base, "--state", "all",
              "--json", PULL_FIELDS),
        f"the pull requests of {branch}",
    )
    own = []
    for row in raw if isinstance(raw, list) else []:
        if not isinstance(row, dict):
            raise HostError("unreadable", "a pull request row is not an object")
        cross = row.get("isCrossRepository", False)
        if cross is None:
            cross = False
        if not isinstance(cross, bool):
            raise HostError(
                "unreadable", "the pull request's isCrossRepository is not the tables'"
            )
        if not cross:
            own.append(row)
    return sorted(_pulls_of(own), key=lambda one: one.number, reverse=True)


def read(run, repo: Repo, number: int) -> Pull:
    """One pull request, whole (3.4)."""
    raw = _json_of(
        run, _argv(repo, "pr", "view", str(int(number)), "--json", PULL_FIELDS),
        f"pull request {number}",
    )
    if isinstance(raw, list):
        if not raw:
            raise HostError("unreadable", f"pull request {number}: the host answered nothing")
        raw = raw[0]
    return _pull_of(raw)


def open_pull(run, repo: Repo, branch: str, base: str, title: str, body_file: str) -> Pull:
    """Open one, then read it back (D2). A create that exits non-zero (which
    is not 4 or 127) decides nothing of itself: the state is read again, so a
    lost answer still finds the pull request it made (F3). The title is one
    argument and is cut to :data:`TITLE_CAP`."""
    cut = str(title or "")[:TITLE_CAP]
    exit_, _out, err = _call(
        run,
        _argv(repo, "pr", "create", "--head", branch, "--base", base,
              "--title", cut, "--body-file", str(body_file)),
    )
    made = _open_of(run, repo, branch, base)
    if made is not None:
        return made
    if exit_ != 0:
        raise HostError(
            "failed", f"opening the pull request: {_last_line(err) or f'exit {exit_}'}"
        )
    raise HostError("unreadable", "the newly opened pull request was not found again")


def _open_of(run, repo: Repo, branch: str, base: str) -> Pull | None:
    for made in find(run, repo, branch, base):
        if made.state == "open" and made.head:
            return made
    return None


def close(run, repo: Repo, number: int) -> Pull:
    """Close one, then read it back (D2). A close that exits non-zero (which
    is not 4 or 127) decides nothing of itself: the state is read again
    (F3)."""
    exit_, _out, err = _call(run, _argv(repo, "pr", "close", str(int(number))))
    pull = read(run, repo, number)
    if pull.state == "closed":
        return pull
    if exit_ != 0:
        raise HostError(
            "failed", f"closing pull request {number}: {_last_line(err) or f'exit {exit_}'}"
        )
    return pull


def checks(run, repo: Repo, number: int) -> Checks:
    """The checks of one pull request (D5): ``fail`` when a bucket is ``fail``
    or ``cancel``; else ``pending`` when one is ``pending``; else ``none``
    for no check; else ``pass``. A call that exits non-zero but answered JSON
    is read from its JSON: the exit alone decides nothing (D2)."""
    exit_, out, err = _call(
        run,
        _argv(repo, "pr", "checks", str(int(number)), "--json", CHECK_FIELDS),
    )
    raw = _json_or_fail(out, err, exit_, f"the checks of pull request {number}")
    if not isinstance(raw, list):
        raise HostError("unreadable", "the checks are not a list")
    failing: list = []
    pending: list = []
    for row in raw:
        if not isinstance(row, dict) or "bucket" not in row:
            raise HostError("unreadable", "a check row names no bucket")
        bucket = str(row["bucket"])
        name = str(row.get("name", ""))
        link = str(row.get("link", ""))
        if bucket == "fail" or bucket == "cancel":
            failing.append((name, link))
        elif bucket == "pending":
            pending.append(name)
        elif bucket not in ("pass", "skipping"):
            raise HostError("unreadable", f"the bucket {bucket!r} is not the tables'")
    if failing:
        state = "fail"
    elif pending:
        state = "pending"
    elif not raw:
        state = "none"
    else:
        state = "pass"
    return Checks(state=state, failing=failing, pending=pending)


def merge(run, repo: Repo, number: int, head: str, strategy: str, subject: str, body: str
          ) -> tuple:
    """Merge one at the named head (D2): ``--match-head-commit`` carries the
    head the verdict covers, the body the story's trailer. Answers the pull
    request read after the call, and the tool's last line when the call did
    not exit 0 — a non-zero exit decides nothing of itself."""
    argv = _argv(repo, "pr", "merge", str(int(number)), "--match-head-commit", head,
                 f"--{strategy}", "--subject", subject, "--body", body)
    _exit, _out, err = _call(run, argv)
    line = "" if _exit == 0 else _last_line(err)
    return read(run, repo, number), line


def release(run, repo: Repo, tag: str, title: str, notes_file: str) -> str:
    """The host's release page (REL-5, RT T1): the page is created at a tag
    that exists (``--verify-tag``), titled and noted, and then — whatever
    the create answered — the page is read (5.4: a ``tagName`` equal to the
    tag, a ``url`` beginning ``https://``). Answers the url; a read that
    fails or names another shape is :class:`HostError`."""
    tag = str(tag)
    create_argv = _argv(repo, "release", "create", tag, "--verify-tag",
                        "--title", str(title), "--notes-file", str(notes_file))
    _exit, _out, _err = _call(run, create_argv)
    made = "" if _exit == 0 else (_last_line(_err) or _last_line(_out) or f"exit {_exit}")
    view_argv = _argv(repo, "release", "view", tag, "--json", "url,tagName")
    exit_, out, err = _call(run, view_argv)
    if exit_ != 0:
        detail = _last_line(err) or _last_line(out) or f"exit {exit_}"
        if made:
            detail = f"{detail}; the create said: {made}"
        raise HostError("failed", f"gh release view {tag}: {detail}")
    raw = _json_or_fail(out, err, exit_, f"the release page of {tag}")
    url = str(raw.get("url", "") or "")
    name = str(raw.get("tagName", "") or "")
    if not url.startswith("https://") or name != tag:
        detail = f"the release page of {tag} answered no page this tool can name (5.4)"
        if made:
            detail += f"; the create said: {made}"
        raise HostError("unreadable", detail)
    return url


# ---------------------------------------------------- doctor's read-only asks ---
# (plan doctor.md 3.4, D10; package T1's one addition to this module. GET only,
# read-only, answers never raise: the reason is one of the words below.)


#: The mapping of :class:`HostError` codes to the reason words doctor prints.
DOCTOR_REASONS = {
    "missing": "tool_missing",
    "login": "not_logged_in",
    "timeout": "no_answer",
    "failed": "no_answer",
    "unreadable": "answer_unreadable",
}

_BYPASS_ALWAYS = ("always", "exempt")
_BYPASS_NEVER = ("never", "pull_requests_only")

_SAFE_CHARS = frozenset(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~!/"
)

_USER_AGENT = "gh"


def _percent(text: str) -> str:
    """The branch name as a path part: percent-encoded but ``/`` (D10)."""
    return "".join(
        char if char in _SAFE_CHARS else
        "".join(f"%{byte:02X}" for byte in char.encode("utf-8"))
        for char in text
    )


def _split_answer(out: str) -> tuple[int, str]:
    """Headers and body of one ``api -i`` answer, split at the first blank
    line (WR-doctor-2, the one home of the framing): the tool prints every
    header with a ``\\r\\n`` ending and closes the header block with one
    ``\\r\\n`` blank line, so the split tolerates CRLF and a lone ``LF``.
    Answers ``(http status, body)``; a status of 0 means no status line."""
    text = (out or "").replace("\r\n", "\n")
    if "\n\n" in text:
        head, body = text.split("\n\n", 1)
    else:
        head, body = text, ""
    first = head.split("\n")[0].strip()
    parts = first.split(" ")
    status = 0
    if len(parts) >= 2 and parts[1].isdigit():
        status = int(parts[1])
    return status, body


def _api(cwd, *, environ, timeout: float, path: str) -> tuple[int, str]:
    """One ``api -i <path>``; answers ``(http status, body)``. Raises
    :class:`HostError` with the module's own codes."""
    run = plain_run(cwd, timeout=timeout, environ={**environ, "GH_PROMPT_DISABLED": "1"})
    code, out, err = _call(run, [_USER_AGENT, "api", "-i", path])
    status, body = _split_answer(out)
    if status == 0 and code != 0:
        raise HostError("unreadable", f"the answer to {path} carries no status line: "
                        f"{_last_line(err)}")
    return status, body


def _login_of(cwd, *, environ, timeout: float) -> str:
    """The login ``api -i user`` names; raises :class:`HostError`."""
    _status, body = _api(cwd, environ=environ, timeout=timeout, path="user")
    try:
        value = json.loads(body)
    except ValueError as exc:
        raise HostError("unreadable", f"the login's answer is not JSON ({exc})") from exc
    if not isinstance(value, dict) or not isinstance(value.get("login"), str):
        raise HostError("unreadable", "the login's answer is not the tables'")
    return value["login"]


def tool_status(cwd, *, environ, timeout: float = 10.0) -> dict:
    """The host tool's reach, for ``machine.host-tool`` and friends (3.4):
    keys ``tool``, ``found``, ``login`` and ``reason`` — the reason one of
    :data:`DOCTOR_REASONS`' values, or ``""``. Never raises."""
    answer = {"tool": _USER_AGENT, "found": True, "login": "", "reason": ""}
    run = plain_run(cwd, timeout=timeout, environ={**environ, "GH_PROMPT_DISABLED": "1"})
    try:
        exit_, out, _err = run([_USER_AGENT, "api", "-i", "user"])
    except HostError as exc:
        return {**answer, "found": exc.code != "missing",
                "reason": DOCTOR_REASONS.get(exc.code, "no_answer")}
    except OSError as exc:
        return {**answer, "found": False, "reason": "tool_missing", "message": str(exc)}
    if exit_ == 127:
        return {**answer, "found": False, "reason": "tool_missing"}
    if exit_ == 4:
        return {**answer, "found": True, "login": "", "reason": "not_logged_in"}
    status, body = _split_answer(out)
    if exit_ != 0:
        # the tool exits 1 at a status of 400 or above, and for a transport
        # fault it prints nothing at all: no status line is no_answer (3.4,
        # WR-doctor-4), a 401 is the login
        if status == 401:
            return {**answer, "found": True, "login": "", "reason": "not_logged_in"}
        if status == 0:
            return {**answer, "reason": "no_answer"}
    try:
        value = json.loads(body)
    except ValueError:
        return {**answer, "reason": "answer_unreadable"}
    login = value.get("login") if isinstance(value, dict) else None
    if not isinstance(login, str):
        return {**answer, "reason": "answer_unreadable"}
    return {**answer, "login": login, "reason": ""}


def _get_json(cwd, *, environ, timeout: float, path: str) -> tuple[int, object]:
    status, body = _api(cwd, environ=environ, timeout=timeout, path=path)
    if not body.strip():
        raise HostError("unreadable", f"the answer to {path} is empty")
    try:
        return status, json.loads(body)
    except ValueError as exc:
        raise HostError("unreadable", f"the answer to {path} is not JSON ({exc})") from exc


def _is_ruleset_held(value: object) -> str:
    """``held``, ``bypass`` or ``unread`` for one ruleset's answer."""
    if not isinstance(value, dict):
        return "unread"
    bypass = value.get("current_user_can_bypass")
    if bypass in _BYPASS_NEVER:
        return "held"
    if bypass in _BYPASS_ALWAYS:
        return "bypass"
    return "unread"


def _protection_a(cwd, repo, branch, *, environ, timeout, marks: list) -> None:
    """D10's A: the branch's rules and the rulesets that carry them. A 404
    says the branch has no rules; it is not unread."""
    try:
        status, rules = _get_json(
            cwd, environ=environ, timeout=timeout,
            path=f"repos/{repo.owner}/{repo.name}/rules/branches/{_percent(branch)}")
    except HostError as exc:
        if exc.code in ("missing", "login"):
            raise
        marks.append("unread")
        return
    if status == 404:
        return
    if not isinstance(rules, list):
        marks.append("unread")
        return
    seen: list = []
    for row in rules:
        if isinstance(row, dict) and row.get("type") == "pull_request":
            rid = row.get("ruleset_id")
            if isinstance(rid, int) and rid not in seen:
                seen.append(rid)
    for rid in seen:
        _status, ruleset = _get_json(cwd, environ=environ, timeout=timeout,
                                     path=f"repos/{repo.owner}/{repo.name}/rulesets/{rid}")
        marks.append(_is_ruleset_held(ruleset))


def protection(cwd, repo: Repo, branch: str, *, environ, timeout: float = 10.0) -> dict:
    """D10's whole question for one branch (3.4): ``branch``, ``answer``
    (``protected``, ``not protected``, ``unmeasured``) and ``reason`` — ``""``,
    ``no_rule``, ``bypass``, ``rules_unreadable`` or one of
    :data:`DOCTOR_REASONS`' values. Never raises. GET only."""
    marks: list = []
    fault = ""
    try:
        _protection_a(cwd, repo, branch, environ=environ, timeout=timeout, marks=marks)
    except HostError as exc:
        if exc.code == "missing" or exc.code == "login":
            return _protection_answer(branch, marks, DOCTOR_REASONS[exc.code])
        fault = DOCTOR_REASONS.get(exc.code, "answer_unreadable")
    if not any(mark == "held" for mark in marks):
        try:
            _protection_b(cwd, repo, branch, environ=environ, timeout=timeout, marks=marks)
        except HostError as exc:
            if exc.code == "missing" or exc.code == "login":
                return _protection_answer(branch, marks, DOCTOR_REASONS[exc.code])
            fault = DOCTOR_REASONS.get(exc.code, "answer_unreadable")
    return _protection_answer(branch, marks, fault)


def _protection_answer(branch: str, marks: list, fault: str) -> dict:
    """D10's precedence: something holds; else something unread; else a
    bypass; else no rule. A cause never answers ``protected``."""
    if "held" in marks:
        return {"branch": branch, "answer": "protected", "reason": ""}
    if "unread" in marks:
        return {"branch": branch, "answer": "unmeasured", "reason": "rules_unreadable"}
    if "fault" in marks or fault == "answer_unreadable":
        return {"branch": branch, "answer": "unmeasured", "reason": "answer_unreadable"}
    if "bypass" in marks:
        return {"branch": branch, "answer": "not protected", "reason": "bypass"}
    if fault:
        return {"branch": branch, "answer": "unmeasured", "reason": fault}
    return {"branch": branch, "answer": "not protected", "reason": "no_rule"}


def _protection_b(cwd, repo, branch, *, environ, timeout, marks: list) -> None:
    """D10's B: the classic branch protection, when A held nothing. ``held``
    is marked only after every lookup has answered (WR-doctor-3): a failing
    login or admin lookup is an unread rule, never a silent ``protected``.
    GitHub nests ``bypass_pull_request_allowances`` inside
    ``required_pull_request_reviews``; the top level is read when the nested
    one is absent."""
    try:
        status, protection_raw = _get_json(
            cwd, environ=environ, timeout=timeout,
            path=f"repos/{repo.owner}/{repo.name}/branches/{_percent(branch)}/protection")
    except HostError as exc:
        if exc.code in ("missing", "login"):
            raise
        _protection_b_absent(cwd, repo, branch, environ=environ, timeout=timeout,
                             marks=marks)
        return
    if status == 404:
        _protection_b_absent(cwd, repo, branch, environ=environ, timeout=timeout,
                             marks=marks)
        return
    if status != 200 or not isinstance(protection_raw, dict):
        marks.append("unread")
        return
    reviews = protection_raw.get("required_pull_request_reviews")
    if not isinstance(reviews, dict):
        return  # nothing holds: a bypass and no rule is the same answer
    allowances = reviews.get("bypass_pull_request_allowances")
    if not isinstance(allowances, dict):
        allowances = protection_raw.get("bypass_pull_request_allowances")
    if not isinstance(allowances, dict):
        allowances = {}
    try:
        if allowances.get("teams") or allowances.get("apps"):
            # team or app allowances are unread, never beside held (WR-doctor-3)
            marks.append("unread")
            return
        login = _login_of(cwd, environ=environ, timeout=timeout)
        users = [one.get("login") for one in allowances.get("users", [])
                 if isinstance(one, dict)]
        if login in users:
            # this login may push past the rule: the branch does not hold for it
            marks.append("bypass")
            return
        admins = protection_raw.get("enforce_admins")
        if isinstance(admins, dict) and admins.get("enabled") is False:
            if _is_admin(cwd, repo, environ=environ, timeout=timeout):
                marks.append("bypass")
                return
        marks.append("held")
    except HostError as exc:
        if exc.code in ("missing", "login"):
            raise
        marks.append("unread")


def _protection_b_absent(cwd, repo, branch, *, environ, timeout, marks: list) -> None:
    """The protection is gone: the branch's own ``protected`` flag decides
    between nothing and an unread rule (D10's 404 answers)."""
    try:
        status, branch_raw = _get_json(
            cwd, environ=environ, timeout=timeout,
            path=f"repos/{repo.owner}/{repo.name}/branches/{_percent(branch)}")
    except HostError as exc:
        if exc.code in ("missing", "login"):
            raise
        if exc.code == "unreadable":
            marks.append("fault")
            return
        marks.append("unread")
        return
    if status == 404:
        marks.append("fault")
        return
    if status != 200:
        # a host fault is not "not protected" (WR-doctor-3): the branch's
        # answer at any status other than 200 or 404 is an unread rule
        marks.append("unread")
        return
    if isinstance(branch_raw, dict) and branch_raw.get("protected") is True:
        marks.append("unread")


def _is_admin(cwd, repo, *, environ, timeout) -> bool:
    """The asking login's admin bit; a lookup that did not answer 200 with a
    permissions object raises, so the caller marks the rule unread instead of
    reading ``not admin`` from a fault (WR-doctor-3, WR-doctor-C1 fix: the
    status is read, a 500 or 403 is never ``not admin``)."""
    status, raw = _get_json(cwd, environ=environ, timeout=timeout,
                            path=f"repos/{repo.owner}/{repo.name}")
    permissions = raw.get("permissions") if isinstance(raw, dict) else None
    if status != 200 or not isinstance(permissions, dict):
        raise HostError(
            "unreadable", f"the repository's permissions are not the tables' (status {status})"
        )
    return permissions.get("admin") is True

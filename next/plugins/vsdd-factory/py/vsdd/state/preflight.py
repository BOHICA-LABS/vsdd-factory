"""The team preflight: the checks of joining, one function (plan 3.5).

Seven lines, one check each, in :data:`LINE_IDS` order — the git floor, the
plugin floor, the shallow-clone refusal (T-VERSION), the person's identity
(T-WHO) and the three of T-REMOTE: the state branch's upstream, the
integration branch's, and the remote's listed head. The sync, ``vsdd init``
when it joins a team, ``vsdd status`` and ``vsdd doctor`` all call
:func:`run`, so they cannot disagree (table:team-checks).

``run`` never raises and writes nothing. It measures and reports: whether
team use is on at all is the callers' question. Its only network call is the
one listing of the remote.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from .gitrun import GitError, git
from .mount import STATE_BRANCH
from .remotes import branch_remote
from .store import root_of

__all__: list[str] = []

#: Git no older than this: the version the facts of team-git-facts ran on.
GIT_FLOOR = (2, 34)

#: Seconds for the one listing of the remote.
LISTING_SECONDS = 30

#: The lines of :func:`run`, in order.
LINE_IDS = (
    "git-floor",
    "plugin-floor",
    "shallow",
    "identity",
    "upstream-state",
    "upstream-target",
    "remote",
)


def _line(line_id: str, status: str, message: str = "") -> dict:
    return {"id": line_id, "status": status, "message": message}


def _ok(line_id: str, message: str = "") -> dict:
    return _line(line_id, "ok", message)


#: A strict ASCII semantic version (T-VERSION, S2): exactly three numbers
#: with no leading zero, then an optional pre-release of dot separated
#: identifiers of ASCII letters, digits and hyphens; a purely numeric
#: identifier carries no leading zero either. Nothing is stripped: blanks
#: around the text make it no version. This is the grammar of the manifest's
#: version and of ``team.min_plugin``; git's own ``--version`` is looser and
#: read by :func:`_git_version_key`.
_SEMVER_RE = re.compile(
    r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"
    r"(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?"
)

#: A number of a pre-release: no leading zero.
_NUMERIC_IDENTIFIER_RE = re.compile(r"0|[1-9][0-9]*")

#: git's own ``--version`` grammar (S2): two or three numbers, no
#: pre-release; a ``git version 2.34`` is a floor met at 2.34.0.
_GIT_VERSION_RE = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:\.((?:0|[1-9][0-9]*)))?")


def version_key(text: str) -> tuple | None:
    """A semantic-version order key of ``text``; ``None`` when it is not one.

    Exactly three numbers and an optional pre-release of dot separated
    identifiers, the numeric ones compared as numbers, a pre-release ordered
    before the release it belongs to (T-VERSION). Strict ASCII, no leading
    zeros, nothing stripped: ``1``, ``1.0``, ``01.0.0``, `` 1.0.0 `` and
    ``1.0.0-é`` are no version, ``1.0.0-rc-1`` and ``1.1.0-rc.10`` are.
    """
    if not isinstance(text, str):
        return None
    match = _SEMVER_RE.fullmatch(text)
    if match is None:
        return None
    numbers = (int(match[1]), int(match[2]), int(match[3]))
    pre = match[4]
    if pre is None:
        return (*numbers, 1, ())
    identifiers: list[tuple] = []
    for piece in pre.split("."):
        if piece.isdigit():
            if _NUMERIC_IDENTIFIER_RE.fullmatch(piece) is None:
                return None
            identifiers.append((0, int(piece), ""))
        else:
            identifiers.append((1, 0, piece))
    return (*numbers, 0, tuple(identifiers))


def _git_version_key(text: str) -> tuple | None:
    """The order key of git's own ``--version`` number: two or three
    numbers (S2), the third ``0`` when it is left out; ``None`` otherwise."""
    if not isinstance(text, str):
        return None
    match = _GIT_VERSION_RE.fullmatch(text)
    if match is None:
        return None
    return (int(match[1]), int(match[2]), int(match[3] or 0))


def plugin_version(plugin_root=None) -> str:
    """The manifest's ``version``; ``""`` when unreadable (plan 3.5)."""
    try:
        if plugin_root is None:
            plugin_root = Path(__file__).resolve().parents[3]
        manifest = Path(plugin_root) / ".claude-plugin" / "plugin.json"
        with manifest.open(encoding="utf-8") as handle:
            return str(json.load(handle)["version"])
    except Exception:
        return ""


def _git_floor(root) -> dict:
    raw = git(root, "--version").strip()
    if not raw.startswith("git version"):
        return _line("git-floor", "unmeasured", f"git --version printed {raw!r}")
    tail = raw[len("git version"):].strip().split()
    key = _git_version_key(tail[0]) if tail else None
    if key is None:
        return _line("git-floor", "unmeasured", f"git --version printed {raw!r}")
    if key >= GIT_FLOOR:
        return _ok("git-floor", raw)
    return _line(
        "git-floor", "refused",
        f"git is {tail[0]}; team use needs git {GIT_FLOOR[0]}.{GIT_FLOOR[1]} or newer",
    )


def _plugin_floor(config, plugin_root=None) -> dict:
    floor = config.data["team"]["min_plugin"]
    if not floor:
        return _ok("plugin-floor")
    floor_key = version_key(floor)
    if floor_key is None:
        return _line(
            "plugin-floor", "refused",
            f"team.min_plugin is {floor!r}, not a version: "
            "correct team.min_plugin in factory.toml",
        )
    mine = plugin_version(plugin_root)
    if not mine:
        return _line(
            "plugin-floor", "unmeasured", "the plugin's version is unread while a floor is set"
        )
    mine_key = version_key(mine)
    if mine_key is None or mine_key < floor_key:
        return _line(
            "plugin-floor", "refused",
            f"the plugin is {mine}, older than team.min_plugin {floor}: "
            "correct team.min_plugin in factory.toml",
        )
    return _ok("plugin-floor", f"the plugin is {mine}; the floor is {floor}")


def _shallow(root, remote_name: str) -> dict:
    raw = git(root, "rev-parse", "--is-shallow-repository").strip()
    if raw == "false":
        return _ok("shallow")
    if raw == "true":
        return _line(
            "shallow", "refused",
            f"this is a shallow clone: run git fetch --unshallow {remote_name or '<remote>'}",
        )
    return _line("shallow", "unmeasured", f"--is-shallow-repository printed {raw!r}")


def _ident_ok(raw: str) -> bool:
    return bool(raw) and ">" in raw


def _person(raw: str) -> str:
    at = raw.find(">")
    return raw[: at + 1] if at >= 0 else raw


def _identity(root) -> dict:
    author = git(
        root, "-c", "user.useConfigOnly=true", "var", "GIT_AUTHOR_IDENT", check=False
    ).strip()
    committer = git(
        root, "-c", "user.useConfigOnly=true", "var", "GIT_COMMITTER_IDENT", check=False
    ).strip()
    if _ident_ok(author) and _ident_ok(committer):
        return _ok("identity", _person(author))
    return _line(
        "identity", "refused",
        "git has no identity to stamp a commit with: run "
        'git config user.name "<name>" and git config user.email <email>',
    )


#: The public name the work-claim store reads it by (finding
#: WR-team-claims-16: shared helpers carry public names).
identity = _identity


def _listing(root, chosen: str, network: bool) -> tuple[dict, str]:
    """The remote line and the head it listed (``""`` for none)."""
    if not network:
        return _line("remote", "not_asked", "no network call was asked"), ""
    if not chosen:
        return _line("remote", "unmeasured", "no remote of the state branch is known"), ""
    from .commits import remote_head

    try:
        head = remote_head(root, chosen, STATE_BRANCH, timeout=LISTING_SECONDS)
    except GitError as exc:
        # P4: git's own line, and with it the remedy — never the bare repr
        # of the exception (finding WR-team-core-1). The first stderr line
        # names the cause; the last only echoes it.
        lines = [
            one.strip()
            for one in (getattr(exc, "stderr", "") or "").splitlines()
            if one.strip()
        ]
        git_line = lines[0] if lines else str(exc).strip()
        return (
            _line(
                "remote", "unmeasured",
                f"{git_line}; restore the network or the credential and run it again",
            ),
            "",
        )
    if head is None:
        return (
            _line(
                "remote", "refused",
                f"{chosen} holds no {STATE_BRANCH} branch to take state from",
            ),
            "",
        )
    return (
        _ok("remote", f"{chosen} holds {STATE_BRANCH} at {head}"),
        head,
    )


def run(root, config, *, remote=None, network=True, plugin_root=None) -> dict:
    """The seven lines, measured here and now (plan 3.5).

    ``remote`` names the remote the caller will mount from while the state
    branch is not local; the ``upstream-state`` line then passes with the
    upstream still unset, because the join sets it just before the mount.
    ``network=False`` answers the listing line ``not_asked`` and starts no
    git that names the remote. Writes nothing, raises nothing.
    ``plugin_root`` is where the manifest stands; the invocation's own, when
    the caller leaves it out.
    """
    root = root_of(root)
    out: dict[str, dict] = {}

    def measure(line_id: str, measure_it) -> None:
        try:
            out[line_id] = measure_it()
        except Exception as exc:  # 5.1 row 5: one line never makes run raise
            out[line_id] = _line(line_id, "unmeasured", repr(exc))

    measure("git-floor", lambda: _git_floor(root))
    measure("plugin-floor", lambda: _plugin_floor(config, plugin_root))
    measure("identity", lambda: _identity(root))

    state_choice = None

    def state_line() -> dict:
        nonlocal state_choice
        state_choice = branch_remote(root, STATE_BRANCH)
        if state_choice.ok or remote is not None:
            return _ok("upstream-state", state_choice.message)
        return _line("upstream-state", "refused", state_choice.message)

    measure("upstream-state", state_line)

    chosen = remote or ""
    if (
        not chosen
        and state_choice is not None
        and state_choice.status in ("upstream", "other_ref", "single")
    ):
        chosen = state_choice.remote

    # The shallow line names the remote it knows: the caller's choice, else
    # the state branch's own upstream (finding WR-team-core-17).
    measure("shallow", lambda: _shallow(root, chosen))

    def target_line() -> dict:
        integration = config.data["branches"]["integration"]
        choice = branch_remote(root, integration)
        if choice.ok:
            return _ok("upstream-target", choice.message)
        return _line("upstream-target", "refused", choice.message)

    measure("upstream-target", target_line)

    listed_box: dict[str, str] = {}

    def remote_line() -> dict:
        line, listed = _listing(root, chosen, network)
        listed_box["head"] = listed
        return line

    measure("remote", remote_line)

    lines = [out[line_id] for line_id in LINE_IDS]
    return {
        "ok": all(line["status"] in ("ok", "not_asked") for line in lines),
        "lines": lines,
        "remote": chosen,
        "listed": listed_box.get("head", ""),
    }

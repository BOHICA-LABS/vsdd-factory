"""The team rows of ``vsdd doctor`` (plan team-sync 3.7, D33-22 part 3).

Four rows, all ``skipped`` with team use off: the preflight's seven lines
(listing on — the one row that can ``fail``), the addresses the branches
are pushed to with every password part hidden, the state branch's length,
and the remote's two rules with the tool's own limit said aloud. The
addresses are shown only, in the two forms the design prints, and decide
nothing.
"""

from __future__ import annotations

import re

from .table import Env, Line

__all__: list[str] = []

#: The host part of a ``[user@]host:path`` spelling, without the user.
_HOST_RE = re.compile(r"[A-Za-z0-9._-]+")


def _team_on(env: Env) -> bool:
    """Whether team use is on in the doctor's configuration, read through
    :func:`vsdd.state.sync.team_on` — the question's one home (finding
    WR-team-sync-18: this file read the configuration itself)."""
    from ..state.sync import team_on

    if env.config is None:
        return False
    data = getattr(env.config, "data", None)
    return team_on(data if isinstance(data, dict) else {})


def preflight(env: Env) -> tuple[Line, ...]:
    """``team.preflight``: the preflight's seven lines, one line an id,
    the listing on; it alone can ``fail`` (plan team-sync 3.7)."""
    from ..config import ConfigError
    from ..state.preflight import run as run_preflight

    if not _team_on(env):
        return (Line("team.preflight", "skipped", "team use is off"),)
    if env.config is None or env.root is None:
        return (Line("team.preflight", "unmeasured", "no configuration to measure"),)
    try:
        report = run_preflight(env.root, env.config, network=True, plugin_root=env.plugin_root)  # env.config is the loader's object
    except (ConfigError, OSError, ValueError) as exc:
        return (Line("team.preflight", "unmeasured", f"the preflight could not run: {exc}"),)
    status_of = {"ok": "ok", "refused": "fail", "unmeasured": "unmeasured", "not_asked": "ok"}
    out: list[Line] = []
    for line in report.get("lines", ()):
        line_id = str(line.get("id", "preflight"))
        out.append(
            Line(
                f"team.preflight.{line_id}",
                status_of.get(str(line.get("status", "unmeasured")), "unmeasured"),
                str(line.get("message", ""))[:200],
            )
        )
    return tuple(out)


def addresses(env: Env) -> tuple[Line, ...]:
    """``team.addresses``: where each factory branch is pushed, as
    ``scheme://[user[:password]@]host...`` or ``[user@]host:path`` without
    the user part; any other form reads ``not shown`` (T-REMOTE's
    unmeasured, the addresses for people to compare)."""
    from ..state.gitrun import GitError, git
    from ..state.store import root_of

    if not _team_on(env):
        return (Line("team.addresses", "skipped", "team use is off"),)
    if env.root is None:
        return (Line("team.addresses", "unmeasured", "no project here"),)
    root = root_of(env.root)
    try:
        names = [name for name in git(root, "remote").splitlines() if name.strip()]
    except GitError as exc:
        return (Line("team.addresses", "unmeasured", str(exc)),)
    shown: list[str] = []
    for name in names:
        try:
            url = git(root, "config", "--get", f"remote.{name}.url", check=False).strip()
        except GitError:
            url = ""
        if not url:
            shown.append(f"{name}: not shown")
            continue
        hidden = _hide(url)
        shown.append(f"{name}: {hidden}" if hidden else f"{name}: not shown")
    return (Line("team.addresses", "ok", "; ".join(shown) or "no remote is configured"),)


def _hide(url: str) -> str:
    """The address without its user or password part; ``""`` for a form
    the two printed shapes do not name (T-REMOTE). The user part is cut at
    the last ``@`` before the host, so a password that holds ``@`` leaks
    no tail (finding WR-team-sync-19)."""
    scheme_split = url.find("://")
    if scheme_split >= 0:
        scheme = url[: scheme_split + len("://")]
        rest = url[scheme_split + len("://"):]
        authority, sep, tail = rest.partition("/")
        if "@" in authority:
            authority = authority.rpartition("@")[2]
        return f"{scheme}{authority}{sep}{tail}" if sep or authority else ""
    # The scp-like spelling: [user@]host:path, the first ':' the border.
    host, colon, path = url.partition(":")
    if colon and host and "/" not in host and _HOST_RE.fullmatch(host.rpartition("@")[2]):
        return f"{host.rpartition('@')[2]}:{path}"
    return ""


def state_length(env: Env) -> tuple[Line, ...]:
    """``team.state-length``: the state branch's commit count (topics/
    team-sync, "A state branch that grows")."""
    from ..state.gitrun import GitError, git

    if not _team_on(env):
        return (Line("team.state-length", "skipped", "team use is off"),)
    try:
        count = git(
            env.root, "rev-list", "--count", "refs/heads/factory-artifacts", timeout=10
        ).strip()
    except GitError as exc:
        return (Line("team.state-length", "unmeasured", str(exc)),)
    return (Line("team.state-length", "ok", f"the state branch holds {count} commits"),)


def rules(env: Env) -> tuple[Line, ...]:
    """``team.rules``: the two things the repository's own rules must allow,
    with the tool's limit said aloud: whether this clone may push is not
    measured (topics/team-sync, "A remote with its own rules")."""
    if not _team_on(env):
        return (Line("team.rules", "skipped", "team use is off"),)
    return (
        Line(
            "team.rules",
            "ok",
            "the state branch is pushed directly and its commits are unsigned; "
            "whether this clone may push is not measured: the first push shows it",
        ),
    )

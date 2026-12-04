"""The ``delivery.*`` rows and the ``team.pending`` placeholder (plan
doctor.md 3.2, D9, D10; command doctor.md's branch section).

The host is asked through :mod:`vsdd.delivery.host` and nothing else; this
module never names the host tool — the answer's ``tool`` field does
(D33-18). Nothing here can turn a factory run's exit status: protected is
the one ok line, every other answer is a warning or unmeasured.
"""

from __future__ import annotations

from .table import Line, delivery_mode

__all__ = ["branches", "mode", "team_pending"]

_LOCAL_GUARD = ("the integration and release branches are guarded by the rule "
                "merge-guard only, which cannot see git run by a script, make "
                "or an interpreter")

_BYPASS_FIX = ("on the host, require a pull request before merging into {branch} "
               "and do not let this login bypass it; the rule must not cover the "
               "state branch, which the tool pushes directly")


def mode(env) -> list:
    """D9: ``local`` answers the merge-guard line, and M2 besides when a
    remote is configured; ``pr`` answers one ok line — the branches are
    measured by the ``delivery.branches`` rows, the mode line claims no
    guard of its own (WR-doctor-17)."""
    mode_value = delivery_mode(env)
    if mode_value == "pr":
        return [Line("delivery.mode", "ok",
                     "delivery.mode is pr: the integration and release branches "
                     "are measured against the host's rules below")]
    out = [Line("delivery.mode", "ok", _LOCAL_GUARD)]
    names = _remote_names(env)
    if names:
        out.append(Line(
            "delivery.mode.remote", "warn",
            f'a remote is configured ({", ".join(names)}) and delivery.mode is local. '
            "For pull requests a person sets mode = \"pr\" under [delivery] in "
            ".factory/factory.toml",
        ))
    return out


def _remote_names(env) -> list:
    from ..state.gitrun import GitError, git

    try:
        return [one.strip() for one in git(env.root, "remote").splitlines() if one.strip()]
    except (GitError, OSError):
        return []


def team_pending(env) -> list:
    """1.3: the team lines are ``team-sync``'s; until then a ``[team]`` on
    makes one unmeasured placeholder line."""
    enabled = False
    try:
        enabled = bool(env.config.data.get("team", {}).get("enabled", False))
    except AttributeError:
        enabled = False
    if not enabled:
        return [Line("team.pending", "skipped",
                     "team use is off: no team lines are needed")]
    return [Line("team.pending", "unmeasured",
                 "the team preflight is not measured in this release")]


def branches(env) -> list:
    """One line a branch (D10), deduplicated when integration and release are
    one name; a hub answers one unmeasured line and no call (1.3); in
    ``local`` mode there is no host to ask. D10 asks the remote of the
    integration branch once, for both lines (WR-doctor-5), and orders the
    causes: the remote choice, then the host the remote is served by, then
    the tool's login."""
    try:
        layout = str(env.config.data.get("project", {}).get("layout", "single"))
    except AttributeError:
        layout = "single"
    if layout == "hub":
        return [Line("delivery.branches.hub", "skipped",
                     "at a hub the branches are measured per member by delivery.hub")]
    if delivery_mode(env) != "pr":
        return [Line("delivery.branches", "skipped",
                     "delivery.mode is local: no host to ask")]
    integration = str(env.config.get("branches", "integration"))
    release = str(env.config.get("branches", "release"))
    roles = [("integration", integration), ("release", release)]
    seen: dict = {}
    for role, branch in roles:
        seen.setdefault(branch, []).append(role)
    cause, choice = _remote_choice(env, integration)
    out = []
    for branch, roles_of_branch in seen.items():
        ident = f"delivery.branches.{roles_of_branch[0]}"
        login = _login(env)
        if cause is not None:
            out.append(_unmeasured(ident, branch, login, cause))
            continue
        served = _served(env, choice)
        if served is None:
            out.append(_unmeasured(ident, branch, login, {"reason": "host_unserved"}))
            continue
        tool = _tool_status(env)
        reason = str(tool.get("reason", ""))
        if reason:
            name = str(tool.get("tool", "the host tool"))
            out.append(_unmeasured(
                ident, branch, login,
                {"reason": reason, "sentence": _cause_sentence(reason, name)}))
            continue
        from ..delivery import host as hm

        answer = hm.protection(env.start, served, branch, environ=dict(env.environ))
        out.append(_answered(ident, branch, login, answer))
    return out


def _tool_status(env) -> dict:
    """The cached host-tool status, through the machine row's one home."""
    from .checks_machine import tool_status

    return tool_status(env)


def _login(env) -> str:
    """The login the cached status carries, read without asking: a line
    resolved before the tool is contacted names no login it did not see."""
    cached = env.cache.get("tool_status")
    login = cached.get("login") if isinstance(cached, dict) else None
    return login if isinstance(login, str) else ""


def _remote_choice(env, branch: str) -> tuple[dict | None, object]:
    """D10's first ask, of the integration branch: the remote both branch
    lines go through. Answers ``(cause, None)`` or ``(None, choice)``."""
    from ..state import remotes
    from ..state.gitrun import GitError

    try:
        choice = remotes.branch_remote(env.root, branch)
    except GitError as exc:
        return {"reason": "remote_ambiguous", "sentence": str(exc)}, None
    if not choice.ok:
        if choice.status in ("none", "no_remote"):
            return {"reason": "no_remote",
                    "sentence": "no remote is found for the branch"}, None
        return {"reason": "remote_ambiguous", "sentence": str(choice.message)}, None
    return None, choice


def _served(env, choice) -> object | None:
    """D10's second ask: the host the chosen remote is served by; ``None``
    when the address is unreadable or another host's (a git fault reading
    the remote is a cause of the host, not a silent pass)."""
    from ..delivery import host as hm
    from ..delivery import remote
    from ..state.gitrun import GitError

    try:
        address = remote.address(env.root, choice.remote)
    except (GitError, OSError):
        return None
    return hm.serves(address)


def _cause_sentence(reason: str, name: str) -> str:
    sentences = {
        "tool_missing": f"{name} is not on PATH: install it",
        "not_logged_in": f"{name} is not logged in: run {name} auth login in a terminal",
        "no_answer": "the host did not answer inside the time limit",
        "answer_unreadable": "the host's answer could not be read",
        "rules_unreadable": "the login may not read the branch's rules",
        "host_unserved": "the remote is on a host the factory cannot ask "
                         "(GitHub only in 1.0)",
        "remote_ambiguous": "the branch's remote is ambiguous",
        "no_remote": "no remote is found for the branch",
    }
    return sentences.get(reason, reason)


def _unmeasured(ident: str, branch: str, login: str, cause: dict) -> Line:
    reason = str(cause.get("reason", ""))
    sentence = str(cause.get("sentence")
                   or _cause_sentence(reason, "the host tool"))
    return Line(
        ident, "unmeasured",
        f"{branch} may be unprotected: {sentence}",
        data={"branch": branch, "login": login, "answer": "unmeasured", "reason": reason},
    )


def _answered(ident: str, branch: str, login: str, answer: dict) -> Line:
    word = str(answer.get("answer", "unmeasured"))
    reason = str(answer.get("reason", ""))
    data = {"branch": branch, "login": login, "answer": word, "reason": reason}
    if word == "protected":
        return Line(ident, "ok", f"{branch} is protected on the host; the asking "
                    f"login is {login or 'unknown'}", data=data)
    if word == "not protected":
        how = "this login may bypass its rule" if reason == "bypass" \
            else "no rule of the host requires a pull request"
        return Line(
            ident, "warn", f"{branch} is not protected: {how}",
            fix=_BYPASS_FIX.format(branch=branch), data=data,
        )
    return _unmeasured(ident, branch, login,
                       {"reason": reason or "answer_unreadable"})

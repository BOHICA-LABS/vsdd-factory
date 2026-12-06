"""``vsdd sync`` (commands/sync.md; plan team-sync 3.6).

Team use on, the command is a job (topic:long-commands): one call attaches
to a sync that is running, a finished sync is never served to a later
call, and the answer is the sync's own. Team use off, the sync runs in
process — it is the state push. Exit 0 for ``ok`` and for pending, 1 for
every other outcome, 2 (:class:`Refuse`) for a bad option or label, and
for ``--label`` with team use off.
"""

from __future__ import annotations

import argparse

from ..cli.dispatch import Command, Reply, Refuse
from .store import root_of

__all__ = ["COMMANDS"]

_SUMMARY = "bring this clone's state and the remote's together: flush, fetch, combine, push"


def configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--label", metavar="text", help="the clone's label, for people to read")
    # --wait is the dispatcher's own global option (Invocation.wait)


def run(inv, args) -> Reply:
    from .clone import clean_label
    from .sync import job_spec, sync

    root = root_of(inv.root)
    label = str(getattr(args, "label", "") or "").strip()
    if label:
        try:
            clean_label(label)
        except Exception as exc:  # StoreRefused: a label is 1 to 40 characters
            raise Refuse(str(exc)) from exc
    if not _team_on(root):
        if label:
            raise Refuse("--label needs team use on: the label is shared with the team")
        return _reply(sync(root, "sync"), args, root)
    from ..gates.jobs import attach, clamp_wait

    wait = getattr(inv, "wait", None)
    if wait is not None:
        wait = clamp_wait(int(wait))
    outcome = attach(
        root,
        job_spec(root, session=_session_of(inv), label=label),
        wait=wait,
        retry="vsdd sync",
    )
    if outcome.pending:
        return Reply.of({"ok": True, "state": "pending", "retry": "vsdd sync"}, code=0)
    return _reply(dict(outcome.output), args, root)


def _session_of(inv):
    """The caller marker's session, as the gate commands read it; ``None``
    from a terminal."""
    if not getattr(inv, "caller_key", None):
        return None
    from .callers import caller

    marker = caller(inv.caller_key, project=inv.root)
    return marker.get("session_id") if marker else None


def _team_on(root) -> bool:
    from ..config import ConfigError, load as load_config
    from .sync import team_on

    try:
        data = load_config(root / ".factory" / "factory.toml").data
    except (ConfigError, OSError, ValueError, TypeError):
        return False
    return team_on(data if isinstance(data, dict) else {})


def _reply(result: dict, args, root=None) -> Reply:
    from .sync import result as result_of

    full = result_of(str(result.get("state", "failed")))
    full.update({key: value for key, value in result.items() if key in full})
    code = 0 if full.get("ok") else 1
    if not getattr(args, "json", False):
        text = f"sync: {full.get('state', 'failed')}"
        if full.get("error"):
            text += f"\nerror: {full['error']}"
        if full.get("remedy"):
            text += f"\nremedy: {full['remedy']}"
        for line in _aside_lines(full, root):
            text += f"\n{line}"
        return Reply(ok=bool(full.get("ok")), data={}, text=text, code=code)
    return Reply.of(full, code=code)


def _aside_lines(full: dict, root) -> list[str]:
    """One line a set-aside entry of this sync, in the answer that is not
    JSON (ORCH-816): the path, the reason in words and where the kept copy
    lies. The JSON answer does not move."""
    lines: list[str] = []
    for entry in full.get("aside") or []:
        if not isinstance(entry, dict) or not str(entry.get("path", "")):
            continue
        words = _aside_words(entry, root)
        kept = str(entry.get("kept", ""))
        kept_words = f": kept at .factory/{kept}" if kept else ""
        lines.append(f"aside: {entry['path']}{words}{kept_words}")
    return lines


def _aside_words(entry: dict, root) -> str:
    """The entry's reason in words (ORCH-816): ``held by <holder>`` where
    another clone's claim held the path; ``a removal`` where this clone's
    version was none — a removal's kept copy is an empty file, the marker
    the tree itself writes (finding fix-claims-removal-switch-C1-1); the
    combine's own reasons, named."""
    reason = str(entry.get("reason", ""))
    holder = str(entry.get("theirs_by", "") or entry.get("who", "") or "")
    if reason == "claim_held_elsewhere":
        words = f"held by {holder}" if holder else "held elsewhere"
    elif reason == "decision_settled_first":
        words = "a decision settled first"
    elif reason:
        words = "changed on both sides"
    else:
        words = ""
    if _kept_is_empty(entry, root):
        return f" (a removal, {words})" if words else " (a removal)"
    return f" ({words})" if words else ""


def _kept_is_empty(entry: dict, root) -> bool:
    """Whether the entry's kept copy holds no bytes — this clone's version
    was a removal (finding fix-claims-removal-switch-C1-1)."""
    if root is None:
        return False
    kept = str(entry.get("kept", ""))
    if not kept:
        return False
    from .store import state_dir_of

    try:
        data = (state_dir_of(root_of(root)) / kept).read_bytes()
    except (OSError, ValueError):
        return False
    return data == b""


COMMANDS = (
    Command(
        ("sync",),
        _SUMMARY,
        run,
        configure=configure,
        needs="mounted",
    ),
)

"""The hand-commit rows of every frame (plan
widen/wave-6/hand-commits-1.md 3.3, 3.5; [[table:team-delivery-checks]],
T-NOTICE and T-GAP).

The survey row after ``answer`` measures the cycle's target branch and
writes the ``_hand`` evidence's ``noticed.json`` — no network call: in
``pr`` mode it reads the tracking ref the answer step's own fetch moved,
and records ``unreachable`` where this survey did not fetch that ref (D6,
RT P4). For a ``listed`` notice alone the survey object gains
``hand_commits``. The checkpoint row after ``assess`` turns a gate's noted
refusal into the blocked decision ``blocked.<unit>`` with the reason
``environment`` (RT P3): the checkpoint answers ``blocked`` whatever
``--outcome`` says, and no script changes. The packet row appends the
hand-commit lines of a release's or a wave's decision (T-GAP).
"""

from __future__ import annotations

import json

__all__: list[str] = []

from . import Row  # noqa: E402


def _notice(ctx) -> None:
    """T-NOTICE's survey step (3.5): measure, write ``noticed.json``, and
    set ``hand_commits`` on a ``listed`` answer. The one broad ``except``
    of the unit (5.1): whatever rises, the survey's answer is the base's
    and the record says why — the base's own answer for the key, kept
    through the fault: a base that seeds ``hand_commits`` (team use: the
    schema requires it, D33-5) keeps its seed, one that does not keeps
    the key absent."""
    if not ctx.cycle:
        return
    had = "hand_commits" in ctx.output
    base = ctx.output.get("hand_commits")
    try:
        _notice_measured(ctx)
    except Exception as exc:  # noqa: BLE001 — the row answers as the base's
        _notice_fault(ctx, exc)
        if had:
            ctx.output["hand_commits"] = base


def _notice_measured(ctx) -> None:
    from ...config import load
    from .. import handcommits as HC
    from ...delivery.checks import delivery_mode
    from ..remotes import branch_remote
    from ..cycles import cycle_read

    root = ctx.root
    config = load(root / ".factory" / "factory.toml")
    record = cycle_read(root, ctx.cycle) or {}
    branch = HC.target_branch(root, config, record)
    if not branch:
        return
    choice = branch_remote(root, branch)
    if not choice.ok:
        notice = _notice_of(HC.Listing("off", "", branch, "", "", (), 0),
                            ctx.cycle, branch)
        _write(root, notice)
        return
    mode = delivery_mode(config)
    answer_head = str(ctx.output.get("head", "") or "")
    if mode == "pr":
        tracked = _tracking_head(root, choice.remote, branch)
        fetched = bool(tracked) and tracked == answer_head
        head = tracked
    else:
        head = _local_head(root, branch)
        fetched = True
    wanted = HC.listing(root, ctx.cycle, branch=branch, head=head)
    if fetched:
        notice = _notice_of(wanted, ctx.cycle, branch)
    else:
        # A ref this survey did not fetch is never listed (RT P4; HC-7):
        # the record keeps no measurement at all — no stale count, no
        # authors, no commits — and the state says why.
        notice = _notice_of(wanted, ctx.cycle, branch)
        notice["state"] = "unreachable"
        notice["error"] = ""
        notice["count"] = 0
        notice["authors"] = {}
        notice["commits"] = []
    # The survey key is set only once the record is written (5.1 row 5):
    # a fault of the write leaves the survey's answer the base's, and
    # _notice puts back a key the base seeded.
    _write(root, notice)
    if notice["state"] == "listed":
        ctx.output["hand_commits"] = [
            {"commit": one["commit"], "author": _name(one["author"]),
             "subject": one["subject"]}
            for one in notice["commits"]
        ]


def _notice_of(wanted, cycle: str, branch: str) -> dict:
    """The record of one listing (3.5): the fields status and the packet
    read, ``count`` and ``authors`` over the whole range."""
    commits = [{"commit": row["commit"], "author": row["author"],
                "subject": row["subject"]} for row in wanted.commits]
    return {
        "schema": 1,
        "at": "",
        "cycle": cycle,
        "branch": branch,
        "start": wanted.start,
        "head": wanted.head,
        "state": wanted.state,
        "error": wanted.error,
        "count": len(wanted.commits) + wanted.more,
        "authors": _authors(wanted.commits),
        "commits": commits,
    }


def _notice_fault(ctx, exc: Exception) -> None:
    """The record that says why (5.1 row 5): _notice_fault strips any
    value of the failed attempt, and _notice restores the base's own
    answer for the key; the notice holds the fault's own words.
    The fault record's own write is guarded — the fault may be the
    record's path itself — so the row answers, never raises."""
    from ..store import StoreError

    ctx.output.pop("hand_commits", None)
    notice = {
        "schema": 1,
        "at": "",
        "cycle": ctx.cycle,
        "branch": "",
        "start": "",
        "head": "",
        "state": "unmeasured",
        "error": f"the hand commits cannot be measured: {exc}",
        "count": 0,
        "authors": {},
        "commits": [],
    }
    try:
        _write(ctx.root, notice)
    except (OSError, StoreError):
        pass  # even the fault record is unwritable; the row answers all the same


def _write(root, notice: dict) -> None:
    """The one writer of ``noticed.json`` (3.5): the path is
    :func:`HC.notice_path`, the write one rename, stamped here."""
    from .. import handcommits as HC
    from ..store import now as now_stamp
    from ..store import write_via_tmp

    notice["at"] = now_stamp()
    write_via_tmp(HC.notice_path(root), _json_text(notice))


def _tracking_head(root, remote: str, branch: str) -> str:
    """The tracking ref's commit, read from the ref alone — no network
    call (D6)."""
    from ..gitrun import GitError, git

    if not remote:
        return ""
    try:
        return git(root, "rev-parse", f"refs/remotes/{remote}/{branch}").strip()
    except GitError:
        return ""


def _local_head(root, branch: str) -> str:
    from ..gitrun import GitError, git

    try:
        return git(root, "rev-parse", branch).strip()
    except GitError:
        return ""


def _authors(commits) -> dict:
    """The names with their counts, greatest first (T-NOTICE: the count
    with the authors)."""
    counts: dict = {}
    for row in commits:
        name = _name(row["author"])
        counts[name] = counts.get(name, 0) + 1
    return dict(sorted(counts.items(), key=lambda pair: (-pair[1], pair[0])))


def _name(author: str) -> str:
    """The name of an ``Author <email>`` value; the whole value when it is
    not of that form."""
    author = str(author or "")
    if author.endswith(">") and " <" in author:
        return author.rsplit(" <", 1)[0]
    return author


def _json_text(notice: dict) -> bytes:
    return (json.dumps(notice, indent=2, ensure_ascii=False, sort_keys=True)
            + "\n").encode("utf-8")


def _history(ctx) -> None:
    """A gate's noted refusal is this run's blocked decision (3.3, RT P3):
    ``blocked.<unit>`` with the reason ``environment``, where ``unit`` is
    the run subject or the workflow — the shape ``FR/outcome.py::assess``
    gives a blocked step. A record of another run opens nothing."""
    if ctx.frame.workflow not in ("wave", "verify"):
        return
    assessed = getattr(ctx, "assessed", None)
    if not isinstance(assessed, dict) or assessed.get("decision") is not None:
        return
    from .. import handcommits as HC

    error = HC.refused(ctx.root, ctx.run_id)
    if not error:
        return
    unit = ctx.subject or ctx.frame.workflow
    assessed["decision"] = {
        "kind": "blocked",
        "unit": unit,
        "detail": {
            "id": f"blocked.{unit}",
            "reason": "environment",
            "summary": error,
            "detail": error,
        },
    }


def _packet(root, cycle, detail) -> list:
    """The packet's hand-commit lines, the library's own answer (3.5)."""
    from .. import handcommits as HC

    return HC.packet(root, cycle, detail)


ROWS = (
    Row("survey", "answer", "hand_commits", _notice),
    Row("checkpoint", "assess", "hand_history", _history),
    Row("packet", "review", "hand_commits", _packet),
)

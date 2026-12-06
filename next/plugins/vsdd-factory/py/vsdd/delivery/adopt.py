"""Who merged and what landed (plan widen/wave-6/team-delivery-a.md 3.2, D5;
T-DELIVERY in [[table:team-delivery-checks]]).

A merged pull request is the story's by its branch and trailer, which
:host:`vsdd.delivery.host` already read (P14). It is adopted when its head is
the reviewed head — as the tool's own merge trusts ``--match-head-commit`` —
or when the patch id of the host's merge commit is the patch id the
converged verdict covers; else the story is closed ``unreviewed``, and the
wave's review accounts for what landed as a hand commit. ``delivery.landed``
holds the commits the delivery put on the target's first-parent line: the
host's merge commit, whose patch F1's ``git diff M^1 M`` measures.
"""

from __future__ import annotations

from pathlib import Path

from . import checks, governed

__all__ = ["by_tool", "landed"]


def by_tool(root, story, cycle, patch_id, new) -> dict:
    """``{merged_by, landed}`` of the tool's own merge (3.2, A5): the how is
    ``gates``, or the approved ``merge.<story>`` decision a person gave this
    patch (D2) — or ``host``, when the stored state is ``queued`` and this
    merge finishes what the host queued (3.6). The merger is this clone: the
    person from the preflight's identity line, the clone record's id when
    team use is on."""
    from ..state.cycles import closure_find

    delivery = (closure_find(root, "story", story) or {}).get("delivery") or {}
    if str(delivery.get("state", "")) == checks.QUEUED:
        how = "host"
    else:
        how = governed.approved_by(root, story, cycle, patch_id) or "gates"
    return {
        "merged_by": {"person": _identity(root), "clone": _clone_id(root), "how": how},
        "landed": [new],
    }


def _identity(root) -> str:
    """The person of this clone: the ``identity`` line of the preflight's
    ``lines``, the ``Name <email>`` git stamps commits with (3.2), ``""``
    where there is none."""
    from ..config import ConfigError, load as load_config
    from ..state import gitrun
    from ..state.store import StoreBusy, StoreRefused

    try:
        config = load_config(Path(root) / ".factory" / "factory.toml")
        from ..state.preflight import run as preflight_run

        answer = preflight_run(root, config, network=False)
        for line in answer.get("lines", ()):  # the identity is a line's message
            if str(line.get("id", "")) == "identity":
                return str(line.get("message", "") or "") \
                    if str(line.get("status", "")) == "ok" else ""
        return ""
    except (ConfigError, OSError, ValueError, TypeError, KeyError,
            gitrun.GitError, StoreBusy, StoreRefused):
        return ""


def _clone_id(root) -> str:
    """The clone record's id of this clone, ``""`` with team use off or when
    the record cannot be read (3.2: the clone is named only on a team)."""
    from ..state import claims
    from ..state.store import StoreBusy, StoreRefused

    try:
        if not claims.team_on(root):
            return ""
        return str(claims.clone_id(root) or "")
    except (StoreBusy, StoreRefused, OSError, ValueError, TypeError):
        return ""


def landed(ctx, root, story, run, cycle, target, tree, head, pull, *,
           home=None) -> dict:
    """The adoption of a pull request the host merged (D5, A4): the merged
    answer of :func:`vsdd.delivery.deliver.merged_answer` with the
    ``{merged_by, landed}`` extra, the refusal M-LANDED when the host's merge
    is not on the fetched target, or the ``unreviewed`` closure when no
    verdict covers its patch. ``tree`` is the story worktree; ``head``, the
    reviewed head; ``pull``, the host's merged pull request. ``home`` is the
    member's site (one home form, WR-hub-deliver-1): the ancestry read and
    the merged answer's cleanup run where its history lives."""
    from . import deliver as deliver_mod

    root = Path(root)
    git_at = home.git if home is not None else root
    merged = str(pull.merged or "")
    remote_name = _remote_of(root, target, home=home)
    if merged and not _in_target(git_at, remote_name, target, merged):
        return deliver_mod.record(
            root, story, run,
            checks.merged_not_landed_refusal(pull.url, merged, target, remote_name),
            log=getattr(ctx, "log", None),
        )

    how, detail = _how(root, story, cycle, merged, tree, head, pull)
    # an adoption was performed by nobody's delivery: the person and the
    # clone stay empty (3.2); only the tool's own merge names them
    extra = {
        "merged_by": {"person": "", "clone": "", "how": how},
        "landed": [] if how == "unreviewed" else [merged],
    }
    if detail:
        extra["detail"] = detail
    base = _recorded_base(root, story)
    story_mark = deliver_mod.story_patch_id(tree, base, head) if base else ""
    answer = deliver_mod.merged_answer(
        ctx, root, story, run, cycle, tree, base, target, merged, head,
        moved_point=False, pr=str(pull.url or ""), patch_id=story_mark, extra=extra,
        home=home,
    )
    if detail:
        answer["detail"] = detail
    return answer


def _how(root, story, cycle, merged, tree, head, pull) -> tuple:
    """The ``how`` of the adoption (D5) and, for ``unreviewed``, its detail.
    D5's two doors come first: the pull request's head is the reviewed head
    (the trust the tool's own merge puts in ``--match-head-commit``), or the
    patch id of ``git diff M^1 M`` (F1) is the patch id the converged
    verdict covers. Either makes the change the story's: ``host`` when the
    stored state was ``queued`` (3.6, the host's own merge finishing),
    ``outside`` otherwise. Anything else is ``unreviewed`` (T-DELIVERY)."""
    from ..state import gitrun
    from ..state.cycles import closure_find
    from ..state.gate_evidence import patch_id as patch_of
    from ..state.store import StoreRefused
    from ..state.verdicts import covering

    delivery = (closure_find(root, "story", story) or {}).get("delivery") or {}
    queued = str(delivery.get("state", "")) == checks.QUEUED
    how = "host" if queued else "outside"
    pulled = str(getattr(pull, "head", "") or "")
    if head and pulled and pulled == head:
        return how, ""
    covered = covering(root, story, head=head) or {}
    mark = str(covered.get("patch_id", "") or "")
    if mark and merged:
        try:
            if patch_of(tree, f"{merged}^1", merged) == mark:
                return how, ""
        except (gitrun.GitError, StoreRefused):  # an unmeasurable patch is unreviewed
            pass
    detail = (
        f"{pull.url} was merged at {merged[:12]} outside the tool, and no "
        "converged verdict covers its patch: closed unreviewed, and the wave's "
        "review accounts for what landed"
    )
    return "unreviewed", detail


def _in_target(git_at, remote_name: str, target: str, merged: str) -> bool:
    from ..state import commits

    return commits.contains(_run, git_at, merged,
                            f"refs/remotes/{remote_name}/{target}")


def _run(cwd, *args):
    from ..state import gitrun

    return gitrun.git(cwd, *args)


def _remote_of(root, target: str, *, home=None) -> str:
    from .pr import remote_of

    try:
        return remote_of(Path(root), target, home=home)
    except (OSError, ValueError, TypeError):  # a remote nobody can name is ""
        return ""


def _recorded_base(root, story) -> str:
    from ..state.cycles import closure_find

    closure = closure_find(root, "story", story) or {}
    return str(((closure.get("delivery") or {}).get("base", "") or ""))

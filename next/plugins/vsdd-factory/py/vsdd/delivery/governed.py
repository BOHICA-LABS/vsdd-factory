"""The governed delivery (plan widen/wave-3/delivery-governed.md 3.3, D1 to
D7; spec topics/governed-delivery.md, "What the tool measures").

:func:`measure` reads what a delivery would need a person for: ``configured``
(``delivery.merge = "human"``), a ``protected_path``, a ``dependency`` change
beyond the approved list, or a manifest it cannot read. A bound need — one of
those, or a change too large to list — is answered only by ``merge.<story>``
approved for the story's patch now (D1, D2); a listed dependency change is
answered by the approved list whichever decision approved it.

:func:`remote_target` is D41 answer 3 (wave-3/ORDER.md 9.7): in ``pr`` mode
the one plain push that creates a ``hotfix/<version>`` branch on the remote,
at the release tag's commit, when the remote lacks it. :func:`close_pull` is
the one closer of a descoped story's pull request (Q8). Only
:class:`~vsdd.state.store.StoreCorrupt` leaves :func:`measure` and
:func:`remote_target`.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import NamedTuple

from . import dependencies

__all__ = ["Need", "AWAITING_MERGE", "measure", "waiting", "record", "approved_by",
           "remote_target", "close_pull"]

#: The state a delivery that waits for a person answers.
AWAITING_MERGE = "awaiting_merge"


class Need(NamedTuple):
    """What a delivery measures (3.3): the kinds of need, in the built order
    ``configured``, ``protected_path``, ``dependency``; the detail line; the
    entry texts of the dependency change (at most :data:`LIST_MAX`); the
    patch id the story's change has now; a refusal dict when the delivery
    cannot be measured to the end (11a, 11b, row 12)."""

    kinds: tuple
    detail: str
    dependencies: tuple
    patch_id: str
    refusal: dict | None

    @property
    def waits(self) -> bool:
        return bool(self.kinds)


def measure(root, config, *, story, cycle, tree, base, head, against, target,
            home=None) -> Need:
    """The need of one delivery (D3), in order: the target ref resolves, else
    row 12's text; the file list, else 11a; ``merge.<story>`` stored
    ``rejected``, 11b; the needs, in the built order. An approval of this
    patch — ``merge.<story>`` stored ``approved`` whose ``digest`` is the
    story's patch id now, no empty digest — answers every need (D2).
    ``home`` is the directory the git calls run at (D6: ``None`` is the
    project root, as today); the records stay at the project root."""
    from ..state import gitrun
    from ..state.gate_evidence import patch_id as patch_of
    from ..state.store import StoreRefused
    from ..state.verdicts import changed_files as changed_between

    git_at = Path(home) if home is not None else Path(root)
    try:
        resolved = gitrun.git(git_at, "rev-parse", "--verify", "--quiet", str(against))
    except gitrun.GitError:
        return _refused(_target_refusal(config, target))
    merge_base, base_why = _merge_base(git_at, resolved, head)
    if not merge_base:
        return _refused(_unlisted(git_at, story, target, resolved, head, base_why))
    files = changed_between(git_at, merge_base, head)
    if files is None:
        return _refused(_unlisted(root, story, target, resolved, head, ""))

    decision = _merge_decision(root, story, cycle)
    if decision is not None and decision.get("status") == "rejected":
        from . import checks

        return _refused(checks.descope_refusal(story))

    try:
        mark = patch_of(tree, base, head)
    except StoreRefused:
        mark = ""

    kinds: list = []
    reasons: list = []
    data = getattr(config, "data", config)
    delivery = (data or {}).get("delivery", {}) if isinstance(data, dict) else {}

    if str((delivery or {}).get("merge", "auto")) == "human":
        kinds.append("configured")
        reasons.append('delivery.merge = "human"')

    if hit := _protected(config, delivery, files):
        kinds.append("protected_path")
        reasons.append("protected path " + ", ".join(hit))

    entries: tuple = ()
    if str((delivery or {}).get("dependency_changes", "human")) == "human":
        entries, unread, bound = _dependency_change(root, config, delivery, tree,
                                                    merge_base, head, files)
        approved = dependencies.approved(root)
        unapproved = [one for one in entries if not dependencies.matches(approved, one)]
        if bound:
            unapproved = list(entries)  # a bound change is a person's (D1)
        for path, why in unread:
            kinds.append("dependency")
            reasons.append(f"{path} is not read as a manifest ({why})")
        if unapproved:
            # one reason for the whole list (3.6): `dependency <entry>, ...`
            kinds.append("dependency")
            listed = [dependencies.entry_text(one).rstrip(" ")
                      for one in unapproved[: dependencies.LIST_MAX]]
            reason = "dependency " + ", ".join(listed)
            if approved.note:
                reason += f" ({approved.note})"
            reasons.append(reason)

    if not kinds:
        return Need((), "", entries_text(entries), mark, None)
    if _approved_for(decision, mark):
        return Need((), "", entries_text(entries), mark, None)
    if decision is not None and decision.get("status") == "approved":
        reasons.append(f"merge.{story} was approved for another patch")
    detail = "waits for a person's merge decision: " + "; ".join(reasons)
    ordered = list(dict.fromkeys(kinds))
    return Need(tuple(ordered), detail, entries_text(entries), mark, None)


def entries_text(entries) -> tuple:
    """The entry texts a record holds, at most :data:`LIST_MAX` of them."""
    return tuple(dependencies.entry_text(one) for one in entries[: dependencies.LIST_MAX])


def waiting(need: Need, *, head, pr: str = "") -> dict:
    """The answer a wait gives (3.1): ``awaiting_merge``, ``ok`` true, exit
    0, the first kind as ``needs_person``, the detail, the head."""

    return {
        "ok": True,
        "state": AWAITING_MERGE,
        "needs_person": need.kinds[0] if need.kinds else "",
        "detail": need.detail,
        "reviewed_sha": head,
        "pr": pr,
    }


def record(need: Need, *, head, pr: str = "") -> dict:
    """The closure's ``delivery`` keys of a wait (3.2), handed to
    ``deliver._remembered`` as ``extra``: ``head``, ``patch_id``,
    ``dependencies``, ``pr``."""
    return {"head": head, "patch_id": need.patch_id, "dependencies": list(need.dependencies),
            "pr": pr}


def approved_by(root, story: str, cycle: str, patch_id: str) -> str:
    """Who approved this merge (T-DELIVERY): ``merge.<story>`` when a
    decision of that id is stored ``approved`` for the story's patch now
    (D2), else ``""``. The ``how`` of ``delivery.merged_by`` beside
    ``gates``."""
    decision = _merge_decision(root, story, cycle)
    if _approved_for(decision, patch_id):
        return f"merge.{story}"
    return ""


# ----------------------------------------------------------------- measure ---


def _target_refusal(config, target: str) -> dict:
    from . import checks

    return checks.target_missing_refusal(target)


def _unlisted(root, story: str, target: str, resolved: str, head: str, why: str) -> dict:
    """11a: the file list cannot be read; git's last line is quoted — of the
    diff, or, when the merge-base itself failed, of that command (3.6: a
    cause is never empty, WR-delivery-governed-16)."""
    from ..state import gitrun
    from . import checks

    last = why
    try:
        gitrun.git(root, "-c", "core.quotePath=false", "diff", "--name-only", "-z",
                   "--no-renames", resolved, head)
    except gitrun.GitError as exc:
        lines = [one.strip() for one in exc.stderr.splitlines() if one.strip()]
        last = lines[-1] if lines else str(exc)
    return checks.unlisted_refusal(story, target, last)


def _merge_base(root, resolved: str, head: str) -> tuple:
    from ..state import gitrun

    try:
        return gitrun.git(root, "merge-base", resolved, head).strip(), ""
    except gitrun.GitError as exc:
        lines = [one.strip() for one in exc.stderr.splitlines() if one.strip()]
        return "", lines[-1] if lines else f"git merge-base {resolved} {head}"


def _protected(config, delivery, files) -> list:
    from ..globs import glob_regex

    globs = list((delivery or {}).get("protected_paths") or [])
    hit: list = []
    for name in files or ():
        for pattern in globs:
            try:
                if glob_regex(str(pattern)).match(str(name)):
                    hit.append(str(name))
                    break
            except re.error:
                continue  # a bad glob is loader-checked; a bad cell waits
    return hit


def _dependency_change(root, config, delivery, tree, merge_base, head, files):
    """The dependency change (D5, D6): the new entries and the unread
    manifests; ``bound`` when the change cannot be listed."""
    data = getattr(config, "data", config)
    paths = data.get("paths", {}) if isinstance(data, dict) else {}
    globs = list((paths or {}).get("manifests") or [])
    change = dependencies.changes(tree, merge_base, head, files, globs)
    bound = len(change.new) > dependencies.LIST_MAX or any(
        len(dependencies.entry_text(one)) > dependencies.ENTRY_BYTES for one in change.new
    )
    return change.new, change.unread, bound


def _merge_decision(root, story: str, cycle: str) -> dict | None:
    """The ``merge.<story>`` of the story's cycle, or ``None``: the stored
    ``status`` and ``digest`` are its own; a refused id is no decision."""
    from ..state.decisions import decision_read
    from ..state.store import StoreRefused

    try:
        return decision_read(root, f"merge.{story}@{cycle}")
    except StoreRefused:
        return None


def _approved_for(decision: dict | None, patch_id: str) -> bool:
    """D2: an approval is of a patch. An empty patch id answers nothing."""
    if decision is None or not patch_id:
        return False
    return decision.get("status") == "approved" and str(decision.get("digest", "")) == patch_id


def _refused(refusal: dict) -> Need:
    return Need((), "", (), "", refusal)


# ----------------------------------------------------------- the hotfix push ---


def remote_target(ctx, remote: str, target: str, *, cycle) -> dict | None:
    """D7: in ``pr`` mode, the one plain push that creates ``hotfix/<v>`` on
    the remote, at the commit of the tag the cycle's ``baseline`` names,
    while the remote lacks the branch. ``None`` carries on; a dict is G-T's
    refusal. Never forced, never a move of a branch that exists, never
    another target branch (D38, T-NEVER)."""
    from ..state import cycles
    from . import checks
    from . import remote as remote_mod

    root = Path(ctx.root)
    if not str(target).startswith("hotfix/"):
        return None
    code = _remote_has(root, remote, target)
    if code != 2:
        return None  # (a) the remote has it, at whatever commit; (d) unread
    record = cycles.cycle_read(root, cycle) or {}
    if str(record.get("kind", "")) != "hotfix":
        return checks.hotfix_target_refusal(target, remote)
    baseline = str(record.get("baseline", ""))
    commit = _rev_parse(root, f"refs/tags/{baseline}^{{commit}}")
    if not baseline or not commit:
        return checks.hotfix_target_refusal(target, remote)
    if _rev_parse(root, f"refs/heads/{target}") != commit:
        return checks.hotfix_target_refusal(target, remote)
    state, _detail = remote_mod.push(ctx, root, remote, target, commit)
    if state != remote_mod.ACCEPTED:
        return checks.hotfix_target_refusal(target, remote)
    return None


def _remote_has(root, remote: str, target: str) -> int:
    """F1: ``git ls-remote --exit-code --heads <remote> refs/heads/<target>``
    is 0 when the remote has it, 2 when it does not; any other exit — an
    unreadable remote among them — is no push and no refusal. Through
    ``gitrun.git``: the repository-locating variables are stripped, the
    prompt is switched off and the call cannot hang without end."""
    from ..state import gitrun

    try:
        gitrun.git(root, "ls-remote", "--exit-code", "--heads", remote,
                   f"refs/heads/{target}")
    except gitrun.GitError as exc:
        return 2 if exc.returncode == 2 else 1
    return 0


def _rev_parse(root, ref: str) -> str:
    from ..state import gitrun

    try:
        return gitrun.git(root, "rev-parse", "--quiet", "--verify", ref).strip()
    except gitrun.GitError:
        return ""


# ---------------------------------------------------------------- close_pull ---


def close_pull(root, cycle, story: str) -> dict:
    """Close a descoped story's pull request (Q8, 5.3). One builder, never
    raising: ``{ok, state, pr, error}`` — ``closed``, ``none`` (no pull
    request; local mode), ``already`` with ``ok`` true; ``kept``, ``failed``
    with ``ok`` false. It answers ``none`` in local mode (promise 3.3); it
    closes only when the closure has no ``merged_sha``; a decision
    ``<kind>.<story>`` of the cycle is stored ``rejected`` — the unit
    decisions through the one predicate, and ``merge.<story>`` beside them;
    the pull request is open, its head the story's branch, its base
    ``delivery.branch``, its body holding the story's trailer line as a
    whole line; and the host reads the pull request back closed."""
    from ..config import load
    from ..state import worktrees
    from ..state.cycles import closure_read
    from ..state.remotes import branch_remote
    from . import checks, host, remote

    root = Path(root)
    try:
        # the member's configuration and the member's remotes (D6,
        # WR-hub-deliver-8): the pull request lives in the member's checkout
        from .deliver import home_of

        site = home_of(root, story)
        if isinstance(site, dict):  # a HubError's refusal: named as the fault
            return _failed(str(site.get("error", "") or "the member cannot be read"))
        if site is not None:
            config, git_at = site.config, site.git
        else:
            config, git_at = load(root / ".factory" / "factory.toml"), root
        if checks.delivery_mode(config) != "pr":
            # promise 3.3: local mode holds no pull request to close
            return {"ok": True, "state": "none", "pr": "", "error": ""}
        closure = closure_read(root, cycle, "story", story) or {}
        delivery = closure.get("delivery") or {}
        if delivery.get("merged_sha"):
            return _kept(f"{story} is delivered")
        if not _rejected(root, cycle, story):
            return _kept(f"{story} holds no rejected decision")
        branch = worktrees.branch_name(config, story)
        base = str(delivery.get("branch", ""))
        if not base:
            return _kept(f"{story} records no target branch")
        choice = branch_remote(git_at, base)
        if not choice.ok:                                               # P8
            return _failed(str(getattr(choice, "message", "") or
                               f"the remote of {base} cannot be read"))
        name = str(choice.remote or "")
        repo = host.serves(remote.address(git_at, name))
        if repo is None:
            return _failed(f"the remote {name} is not served")
        pull = _open_pull(host.plain_run(root), repo, branch, base, story)
        if pull is _NONE:
            return {"ok": True, "state": "none", "pr": "", "error": ""}
        if not isinstance(pull, tuple):
            return pull
        number, url = pull
        after = host.close(host.plain_run(root), repo, number)
        if after.state != "closed":                                     # the read-back
            return _failed(f"the pull request {url} did not close")
        return {"ok": True, "state": "closed", "pr": url, "error": ""}
    except host.HostError as exc:                                       # P12's answer
        return _failed(exc)
    except Exception as exc:  # noqa: BLE001 - the promised never raising
        return _failed(exc)


_NONE = object()


def _open_pull(run, repo, branch: str, base: str, story: str):
    """The open pull request of the story's branch and base, with its body
    proof (5.3). Answers ``(number, url)``, :data:`_NONE` for no pull
    request, a ``failed`` or ``kept`` dict for a proof that fails."""
    from . import host, pr

    pulls = host.find(run, repo, branch, base)
    merged_ones = [one for one in pulls if one.state == "merged"]
    open_ones = [one for one in pulls if one.state == "open"]
    closed_ones = [one for one in pulls if one.state == "closed"]
    if merged_ones:
        return _kept(f"{merged_ones[0].url} is merged")
    matching = [one for one in open_ones if pr.trailer_ok(one.body or "", story)]
    if open_ones and not matching:
        return _kept(f"{open_ones[0].url} lacks the story's trailer line")
    if matching:
        first = matching[0]
        return first.number, first.url
    if closed_ones:
        return {"ok": True, "state": "already", "pr": closed_ones[0].url, "error": ""}
    return _NONE


def _rejected(root, cycle: str, story: str) -> bool:
    """The one predicate of 5.3 (Q8): a decision ``<kind>.<story>`` of the
    cycle stored ``rejected`` — the unit decisions of
    :func:`story_unit.unit_decisions` (whose ``blocking`` names the one the
    closure names, else the first ``open`` or ``rejected``), and
    ``merge.<story>`` beside them. Beside these (ORCH-619), the frame's own
    descope counts: the rejected ``blocked.feature`` of a cycle of the
    feature workflow — kind ``feature`` or ``hotfix`` — on a fast route, or
    with no route written — :func:`_frame_descoped` — the person's
    ``descope`` taking the cycle's undelivered stories out."""
    from ..state.decisions import decision_read
    from ..state.story_unit import unit_decisions
    from ..state.store import StoreRefused

    blocked = (unit_decisions(root, cycle, story).get("blocking") or {})
    if str(blocked.get("status", "")) == "rejected":
        return True
    try:
        record = decision_read(root, f"merge.{story}@{cycle}")
    except StoreRefused:
        record = {}
    if record.get("status") == "rejected":
        return True
    return _frame_descoped(root, cycle)


def _frame_descoped(root, cycle: str) -> bool:
    """ORCH-619's third reading of the predicate: the frame's own
    ``descope`` — the cycle's record is of kind ``feature`` or ``hotfix``,
    its route one of the fast routes or never written, and its
    ``blocked.feature`` decision is stored ``rejected`` (D6: the stored
    record, never the computed status; a refusal of the store reads as no
    such decision). The three conditions of
    :func:`state.cycles._descoped_feature`'s head, written out here."""
    from ..state.cycles import cycle_read
    from ..state.decisions import decision_read
    from ..state.store import StoreRefused

    record = cycle_read(root, cycle)
    # the kinds surveys/feature.py::survey_begin opens
    if record is None or str(record.get("kind", "")) not in ("feature", "hotfix"):
        return False
    if str(record.get("route", "") or "") not in ("", "trivial", "bugfix", "hotfix"):
        return False
    try:
        frame = decision_read(root, f"blocked.feature@{cycle}")
    except StoreRefused:
        return False
    return str(frame.get("status", "")) == "rejected"


def _kept(reason: str) -> dict:
    return {"ok": False, "state": "kept", "pr": "", "error": reason}


def _failed(exc) -> dict:
    message = str(getattr(exc, "message", "") or exc)
    return {"ok": False, "state": "failed", "pr": "", "error": message}

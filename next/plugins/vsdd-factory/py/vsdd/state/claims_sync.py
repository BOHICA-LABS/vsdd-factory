"""The claim's half of the sync (T-RELEASE, T-HOLD, T-SWITCH; plan
widen/wave-4/team-claims.md 3.4).

The four rows of ``vsdd.state.sync.ROWS`` this unit registers, the
T-RELEASE measure and the checkpoint's release. Nothing here raises for
an answer: the sync's row runners turn a raising row into ``failed``
naming it, and a corrupt ``local/claims.json`` is that failure's subject
(5.1).

``local/claims.json`` (the flush row, cap 4,000 bytes) remembers two
things a killed command must not lose: whether the claims a switch or a
join made are settled (``in_flight``), and the last ten losses a sync
reported (``lost``) — the departures the span base..theirs holds, and
the begun stories of a switch or a join that the fetched tree already
holds for another clone or holds unnamed, said once and kept.
"""

from __future__ import annotations

import json
from pathlib import Path

from .gitrun import GitError, git
from .store import (
    StoreBusy,
    StoreCorrupt,
    StoreRefused,
    locked,
    read_record,
    root_of,
    write_record,
)

__all__: list[str] = []

#: The cap of ``local/claims.json`` (plan 3.4).
FLUSH_ROW_CAP = 4_000

#: Ten losses at most; the oldest leave as the newest arrive.
LOST_LISTED = 10


# ------------------------------------------------------- the flush row ----


def _row_path(root) -> Path:
    return Path(root_of(root)) / ".factory" / "local" / "claims.json"


def flush_row(root) -> dict:
    """The flushed record of ``local/claims.json``: ``in_flight`` (``""``
    or ``claimed``) and ``lost``. A file that does not parse, fails its
    cap, or holds a ``lost`` that is not a list of objects raises
    :class:`StoreCorrupt` — 5.1's loud row, the sync's ``failed`` naming
    it — never a quiet empty record."""
    record = read_record(_row_path(root))
    if record is None:
        return {"in_flight": "", "lost": []}
    if not isinstance(record, dict):
        raise StoreCorrupt("corrupt", f"{_row_path(root)}: not a claims record")
    lost = record.get("lost")
    if lost is not None and (
            not isinstance(lost, list)
            or any(not isinstance(entry, dict) for entry in lost)):
        raise StoreCorrupt(
            "corrupt", f"{_row_path(root)}: lost is not a list of objects")
    return {
        "in_flight": str(record.get("in_flight", "")),
        "lost": list(lost or ()),
    }


def write_flush_row(root, mutate) -> dict | None:
    """Read-mutate-write of the flush row, under ``flush.lock``. The
    row's list keeps ten losses (plan 3.4); the cap is the write's.
    Answers the record written, or ``None`` when the row's own file is
    corrupt — the callers treat that as best-effort, never a refusal
    (5.1: the corruption surfaces through :func:`flush_row`'s readers)."""
    root = root_of(root)
    try:
        with locked(root, "flush.lock"):
            record = flush_row(root)
            mutate(record)
            record["lost"] = list(record.get("lost") or ())[:LOST_LISTED]
            write_record(_row_path(root), record, cap=FLUSH_ROW_CAP)
            return record
    except (StoreCorrupt, OSError, ValueError, TypeError):
        return None


def _record_lost(root, entry: dict) -> None:
    """One loss remembered, ten entries at most, newest first."""

    def mutate(record: dict) -> None:
        lost = [e for e in record.get("lost", [])
                if not (e.get("scope") == entry.get("scope")
                        and e.get("cycle") == entry.get("cycle"))]
        lost.insert(0, dict(entry))
        record["lost"] = lost[:LOST_LISTED]

    write_flush_row(root, mutate)  # best-effort: the loss rides the answer too


def forget_lost(root, scope: str, cycle: str) -> None:
    """One loss forgotten — the exit of the lost-claim exclusion
    (ORCH-2251, the ruling (P1)(a)): the scope's entry of ``cycle`` leaves
    the flush row's ``lost`` list, under ``flush.lock``, once a take has
    carried the claim again (this clone's holder stands in the mount). The
    whole flush then commits the scope's never-committed records, so the
    closing checkpoint that removes the claim publishes the record with
    the removal, never the removal ahead of the work it covered.

    The row is read before the lock, and where no entry of the scope and
    cycle stands the call returns without writing: no lock is waited for
    and the row's file keeps its bytes, its time and its inode. Best-effort,
    like :func:`_record_lost`: a row that cannot be read is left as it
    stands, and where the lock is busy (:class:`~.store.StoreBusy`) the row
    is left as it stands — the entry stays for the next take or close to
    clear, and the call raises nothing."""

    try:
        remembered = flush_row(root).get("lost", [])
    except (StoreCorrupt, OSError):
        return  # a row that cannot be read is left as it stands
    if not any(e.get("scope") == scope and e.get("cycle") == cycle
               for e in remembered):
        return

    def mutate(record: dict) -> None:
        record["lost"] = [e for e in record.get("lost", [])
                          if not (e.get("scope") == scope
                                  and e.get("cycle") == cycle)]

    try:
        write_flush_row(root, mutate)  # best-effort: the take's answer carries it
    except StoreBusy:
        return  # the row is left as it stands; the next take or close clears it


def forget_lost_cycle(root, cycle: str) -> None:
    """Every scope's entry of ``cycle`` leaves the flush row's ``lost``
    list — the exit of the lost-claim exclusion at this clone's own close
    of the cycle (ORCH-2251): the close clears the cycle's entries behind
    its first flush, its first head check and the guard's ask
    (cycles.py::cycle_close, the ruling (P2) of co-final-product-468-r2) —
    a refusal at any of those keeps every entry — and the whole flush it
    runs behind the clearing commits the records the lost-claim selection
    held back; that flush's HEAD is the close's archive commit. Where that
    flush fails the close writes the entries back; a refusal behind the
    clearing, at the second head check or at the cycle record's write (a
    record over its cap), leaves the entries cleared, as the trunk before
    this cure did at the close's first flush (ORCH-2418).

    The row is read before the lock, and where no entry of the cycle
    stands the call returns without writing: no lock is waited for and the
    row's file keeps its bytes, its time and its inode. Best-effort, like
    :func:`_record_lost`: a row that cannot be read is left as it stands,
    and where the lock is busy (:class:`~.store.StoreBusy`) the row is
    left as it stands — the entry stays for the next take or close to
    clear, and the call raises nothing."""

    try:
        remembered = flush_row(root).get("lost", [])
    except (StoreCorrupt, OSError):
        return  # a row that cannot be read is left as it stands
    if not any(e.get("cycle") == cycle for e in remembered):
        return

    def mutate(record: dict) -> None:
        record["lost"] = [e for e in record.get("lost", [])
                          if e.get("cycle") != cycle]

    try:
        write_flush_row(root, mutate)  # best-effort: the close's answer carries it
    except StoreBusy:
        return  # the row is left as it stands; the next take or close clears it


# -------------------------------------------------------- the measures ----


def begun(root, cycle: str, story: str):
    """T-RELEASE's measure (records: nothing else defines it): the
    story's branch here holds a commit beyond the base its closure
    records, or its closure records a pushed head other than that base.
    ``None`` when the measure cannot be read."""
    from .cycles import closure_read
    from .store import StoreCorrupt
    from .worktrees import story_path

    root = root_of(root)
    try:
        closure = closure_read(root, cycle, "story", story)
    except (StoreCorrupt, OSError, ValueError):
        return None
    if closure is None:
        return False
    delivery = closure.get("delivery") or {}
    base = str(delivery.get("base", ""))
    pushed = str(delivery.get("pushed", ""))
    if pushed and pushed != base:
        return True
    if not base:
        return None
    tree = story_path(root, story)
    if not (tree / ".git").exists():
        return False
    try:
        count = git(tree, "rev-list", "--count", f"{base}..HEAD").strip()
    except (GitError, OSError):
        return None
    return count not in ("", "0")


def releasable(claim: dict, *, ending: str = "", full: bool = False, root=None) -> str:
    """Why a full sync or the checkpoint of run ``ending`` removes
    ``claim`` (T-RELEASE, D5); ``""`` when it stays. The table is plan
    7's, worked by hand in ``r:table``. A claim whose ``run`` is empty
    names no run, so the run's death never matches it: a person took it
    with ``vsdd claim take``, or the clone claimed it joining, and it
    stays until a run enters it."""
    if not isinstance(claim, dict) or claim.get("unreadable") or not claim.get("holder"):
        return ""
    if root is not None:
        from .claims import clone_id

        if str(claim["holder"].get("clone", "")) != clone_id(root):
            return ""  # another clone's claim is never removed here
    scope = str(claim.get("scope", ""))
    run = str(claim.get("run", ""))
    story = _story_of(scope)
    held = _held_kind(scope)
    if full:
        if held == "act":
            if root is None:
                return ""
            return _open_unwritten(root, scope)
        if story is not None:
            unit = _unit_state(root, str(claim.get("cycle", "")), story)
            if unit in ("delivered", "descoped"):
                return f"the story is {unit}"
            if _unbegun_or_none(root, claim) is False and run and not _run_live(root, run):
                return "the claim names a run that is not live and the story is not begun"
            return ""
        if held == "run" and run and not _run_live(root, run):
            return "the claim names a run that is not live"
        return ""
    # the checkpoint of run `ending`
    if not ending or run != ending:
        return ""
    if held == "act":
        return ""  # an opening in progress: the claim rides its own push
    if story is not None:
        unit = _unit_state(root, str(claim.get("cycle", "")), story)
        if unit in ("delivered", "descoped"):
            return f"the story is {unit}"
        if _unbegun_or_none(root, claim) is False:
            return "the story is not begun"
        return ""
    return "the checkpoint removes its run's claim whatever the run's outcome"


def _held_kind(scope: str) -> str:
    from .claims import TEMPLATES, ClaimError, parse_scope

    try:
        return parse_scope(scope).held
    except (ClaimError, ValueError, TypeError):
        for template, scope_row in TEMPLATES.items():
            if scope.split(".")[0] == template.split(".")[0]:
                return scope_row.held
    return ""


def _story_of(scope: str):
    from .claims import story_of

    if scope.startswith("story."):
        return story_of(scope) or None
    return None


def _unbegun_or_none(root, claim: dict):
    """The ``begun`` measure of the claim's story, for its falseness
    spells: ``True`` begun, ``False`` not begun, ``None`` unmeasurable."""
    from .claims import story_of

    story = story_of(str(claim.get("scope", "")))
    if story is None:
        return None
    return begun(root, str(claim.get("cycle", "")), story)


def _unit_state(root, cycle: str, story: str) -> str:
    """``delivered``, ``descoped`` or ``""`` for the story's closure."""
    from .cycles import closure_read

    closure = closure_read(root, cycle, "story", story) or {}
    if closure.get("descoped"):
        return "descoped"
    if (closure.get("delivery") or {}).get("merged_sha"):
        return "delivered"
    return ""


def _run_live(root, run: str) -> bool:
    from .runs import run_live

    try:
        return run_live(root, run)
    except (StoreCorrupt, OSError, ValueError):
        return False


def _open_unwritten(root, scope: str) -> str:
    """The ``open`` claim's reason, read by ``ls-tree`` against the
    record's remote head (T-RELEASE, plan 7's last row): the claim leaves
    with a full sync when every cycle record of the scope's kinds stands
    on the remote — the opening's act is done. A record the mount holds
    but has not pushed yet (its id absent at the remote head) keeps the
    claim: the removal travels with the record's own commit (finding
    WR-team-claims-2, part 3)."""
    from .claims import TEMPLATES
    from .clone import clone_read
    from .cycles import cycles_open
    from .gitrun import GitError, git
    from .store import StoreCorrupt

    kinds = TEMPLATES[scope].cycle_kinds
    try:
        records = cycles_open(root)
    except (StoreCorrupt, OSError, ValueError):
        return "the open cycle records cannot be read"
    candidates = [record for record in records
                  if str(record.get("kind", "")) in kinds]
    if not candidates:
        return "no cycle record of the scope's kinds stands in the mount"
    base = Path(root_of(root)) / ".factory"
    remote_head = ""
    try:
        record = clone_read(root)
        remote_head = str(((record or {}).get("sync") or {}).get("remote_head", ""))
    except (StoreCorrupt, StoreRefused, OSError, ValueError, TypeError):
        remote_head = ""
    if not remote_head:
        # nothing pushed at all: the mount's records are unpublished, and
        # the removal travels with the record's own commit (T-RELEASE's
        # last row: the claim leaves when the records stand on the remote)
        return ""
    try:
        published = set(git(base, "ls-tree", "-r", "-z", "--name-only",
                            remote_head, "--", "cycles/").split("\0"))
    except (GitError, OSError):
        return "the remote's cycle records cannot be read"
    for record in candidates:
        ident = str(record.get("id", ""))
        if f"cycles/{ident}/cycle.json" not in published:
            # the mount's record is not on the remote yet: the removal
            # travels with the record's own commit
            return ""
    return ("every cycle record of the scope's kinds stands on the remote; "
            "the opening is done")


def release_run(root, run: str) -> list[str]:
    """The checkpoint's release (T-RELEASE): unlink, under
    ``flush.lock``, each claim of ``run`` :func:`releasable` with
    ``ending=run``; the checkpoint's flush commits the unlinks."""
    from .claims import claim_path, claims_all, read

    root = root_of(root)
    released: list[str] = []
    with locked(root, "flush.lock"):
        for entry in claims_all(root):
            scope = str(entry.get("scope", ""))
            cycle = str(entry.get("cycle", ""))
            claim = read(root, cycle, scope) or {}
            reason = releasable(claim, ending=str(run), root=root)
            if not reason:
                continue
            try:
                claim_path(root, cycle, scope).unlink(missing_ok=True)
            except OSError:
                continue
            released.append(f"{scope}@{cycle}")
    return released


# ----------------------------------------------------- the sync's rows ----


def early(root, full: bool) -> bool:
    """The ``early`` row: work left when a full sync has a claim to
    release, or the switch's or join's claims are still owed (plan 3.4).
    The sync reads it before its fast path."""
    from .claims import claims_all, read as read_claim

    root = root_of(root)
    if full:
        for entry in claims_all(root):
            claim = read_claim(root, str(entry.get("cycle", "")),
                               str(entry.get("scope", ""))) or {}
            if claim and releasable(claim, full=True, root=root):
                return True
    return _owing(root)


def _owing(root) -> bool:
    """Whether the switch's or join's claims are still owed (D6): the
    flush row's ``in_flight`` unclaimed and this clone's record a switch
    or a join. The local row settles it."""
    from .clone import clone_read
    from .store import StoreCorrupt, StoreRefused

    if flush_row(root).get("in_flight") == "claimed":
        return False
    try:
        record = clone_read(root)
    except (StoreCorrupt, StoreRefused, OSError, ValueError, TypeError):
        return False
    return bool(record) and str(record.get("how", "")) in ("switched", "joined")


def switch_refusal(root, cfg) -> str:
    """The ``switch`` row: M-SWITCH for, in order, ``state.push`` false
    (read as the configuration holds it: a boolean false; absent means
    true — finding ORCH-713); ``delivery.mode`` not ``pr``; ``delivery.ci``
    not ``required``; a hub; the delivery host that does not serve the
    integration branch's remote (plan 3.4, T-SWITCH, P8). ``""`` when the
    switch may stand."""
    data = cfg if isinstance(cfg, dict) else {}
    state = data.get("state") or {}
    if isinstance(state, dict) and state.get("push", True) is False:
        from .claims import m_switch

        return m_switch("state.push is false", "state.push", "true")
    delivery = data.get("delivery") or {}
    if str(delivery.get("mode", "")) != "pr":
        from .claims import m_switch

        return m_switch("delivery.mode is not pr", "delivery.mode", "pr")
    if str(delivery.get("ci", "")) != "required":
        from .claims import m_switch

        return m_switch("delivery.ci is not required", "delivery.ci", "required")
    repos = data.get("repo")
    layout = str((data.get("project") or {}).get("layout", "single"))
    if repos or layout == "hub":
        from .claims import m_switch

        return m_switch("the project is a hub, which team use is not designed for",
                        "team.enabled", "false")
    if _remote_unserved(root):
        from .claims import m_switch

        return m_switch("the delivery host does not serve the integration branch's remote",
                        "team.enabled", "false")
    return ""


def _remote_unserved(root) -> bool:
    """Whether ``host.serves`` answers nothing for the integration
    branch's remote address (T-SWITCH reads it; P8, finding
    WR-team-claims-11): refused whenever the host answers ``None`` —
    a path or ``file:`` address included, the host module of a local
    delivery answering for it or not."""
    from ..config import ConfigError, load as load_config
    from ..delivery import host
    from ..delivery.remote import address
    from .remotes import branch_remote

    base = Path(root_of(root))
    try:
        config = load_config(base / ".factory" / "factory.toml")
        data = getattr(config, "data", {})
        branch = str(((data.get("branches") or {}).get("integration") or "develop"))
        choice = branch_remote(base, branch)
        if not getattr(choice, "ok", False):
            return False  # no remote named: the state branch's own check speaks
        named = address(base, choice.remote)
    except (ConfigError, OSError, ValueError, TypeError, GitError, AttributeError):
        return False
    return host.serves(named) is None


def carried(path: str) -> bool:
    """The ``carried`` row: a claim file is the claiming unit's to
    reconcile (plan 3.4)."""
    from .claims import is_claim

    return is_claim(path)


def local(root, plan) -> None:
    """The ``local`` row (T-HOLD): the four duties of plan 3.4, one after
    another, on the plan the combine built. Reads the plan's spans (N1)
    and answers through ``plan.lost``, which the sync's result returns."""
    root = root_of(root)
    base = str(getattr(plan, "base", "") or "")
    ours = str(getattr(plan, "ours", "") or "")
    theirs = str(getattr(plan, "theirs", "") or "")
    if not theirs:
        return
    from .claims import read as read_claim

    # (a) a claim that named this clone at the base and, at the fetched
    # head, is gone or names another: a loss, in the sync's answer and in
    # the flush row the briefing and `status` read (T-HOLD).
    for entry in _claims_span(root, base, theirs):
        if entry.get("lost"):
            plan.lost.append(entry["lost"])
            _record_lost(root, entry["lost"])
    # (b) each path this clone changed under a scope whose claim at the
    # fetched head names another clone is set aside.
    _set_asides(root, plan, base, ours, theirs)
    # (c) in a full sync each claim releasable with full=True leaves the tree.
    if bool(getattr(plan, "full", False)):
        for entry in _claims_now(root):
            claim = read_claim(root, entry["cycle"], entry["scope"]) or {}
            reason = releasable(claim, full=True, root=root)
            if reason:
                plan.remove(entry["rel"])
    # (d) the switch's and the join's in-flight stories.
    _claim_in_flight(root, plan)


def _claims_now(root) -> list[dict]:
    from .claims import claims_all

    return claims_all(root)


def _claims_span(root, base: str, theirs: str) -> list[dict]:
    """The claims at ``base`` beside the claims at ``theirs``, with the
    loss entry each departure makes."""
    from .claims import is_claim, clone_id
    from .sync_combine import changed_between

    out: list[dict] = []
    if not base or not theirs:
        return out
    try:
        pairs = changed_between(root / ".factory", base, theirs)
    except (GitError, OSError, ValueError):
        return out
    for status, path in pairs:
        if not is_claim(path):
            continue
        parts = path.split("/")
        cycle, stem = parts[1], Path(path).stem
        mine = _claim_at(root, base, path)
        theirs_claim = _claim_at(root, theirs, path)
        holder_then = ((mine or {}).get("holder") or {}).get("clone", "")
        holder_now = ((theirs_claim or {}).get("holder") or {}).get("clone", "")
        if holder_then != clone_id(root):
            continue  # not this clone's to mourn
        if holder_now == holder_then and theirs_claim is not None:
            continue
        commit, author = _last_change(root, base, theirs, path)
        out.append({
            "path": path,
            "cycle": cycle,
            "scope": stem,
            "lost": {
                "scope": stem,
                "cycle": cycle,
                "commit": commit,
                "by": author,
                "holder": holder_now,
                "at": str((theirs_claim or {}).get("at", "")),
            },
        })
    return out


def _claim_at(root, rev: str, path: str):
    """The claim record at ``rev``, ``None`` when the rev has none."""
    try:
        text = git(Path(root) / ".factory", "show", f"{rev}:{path}", check=False)
    except (GitError, OSError):
        return None
    try:
        record = json.loads(text)
    except (ValueError, TypeError):
        return None
    return record if isinstance(record, dict) else None


#: The public name the sync's carried-path half reads it by (finding
#: WR-team-claims-16: shared helpers carry public names).
claim_at = _claim_at


def _last_change(root, base: str, theirs: str, path: str) -> tuple[str, str]:
    """The last commit in ``base..theirs`` that changed ``path``: its id
    and its author."""
    try:
        line = git(root / ".factory", "log", "--format=%H %aN", "--max-count=1",
                   f"{base}..{theirs}", "--", path).strip()
    except (GitError, OSError):
        return "", ""
    commit, _, author = line.partition(" ")
    return commit, author.strip()


def _set_asides(root, plan, base: str, ours: str, theirs: str) -> None:
    """(b): each path this clone changed under a scope whose claim at the
    fetched head names ANOTHER clone is set aside, ``claim_held_elsewhere``
    — a ``covers_new`` path only when this clone added it, a modification
    of a file that stands at the base being nobody's novelty (finding
    WR-team-claims-3). A removal is a change: a ``covers_paths`` path this
    clone removed is set aside as a modification is — the removal is not
    published, the remote's version stands and the sync restores it in the
    mount — for the story's, the cycle's and the spec's claim alike; a
    removal the combine had listed among the plan's removals leaves that
    list first, so the remote's version stands (finding ORCH-776). A
    ``covers_new`` path's removal stays the combine's, and so does a path
    both sides removed: the fetched tree already lacks it, and nothing of
    the remote's is withheld. This clone's own claim never sets its own
    work aside. A set-aside removal's entry carries ``removed: true``
    (finding fix-claims-removal-switch-C1-1): the clone held no version of
    the file, so its kept copy holds no bytes, and nothing else in the
    entry says the set-aside version was a removal.

    Two reads of git behind the guard answer or fail whole (ORCH-2518,
    ORCH-2519): the read of what changed between the base and this
    clone's head, and the read of each covering candidate's claim for the
    path being judged. Where one of the two ends without git's own
    answer the failure rises — the local row's refusal answers ``failed``
    before anything is merged or pushed, nothing is set aside and nothing
    is published. A claim that stands on the fetched head and cannot be
    read is such a failure, and the person runs the sync again. The one
    question for a removal — whether the fetched head still holds the
    path — keeps its own reading: a git that cannot answer it withholds
    the removal (finding ORCH-2482)."""
    from .claims import clone_id
    from .sync_combine import changed_between

    if not base or not ours or ours == base:
        return
    pairs = changed_between(root / ".factory", base, ours)
    mine = clone_id(root)
    for status, path in pairs:
        holder, kind = _holder_covering(root, theirs, path)
        if not holder or holder == mine:
            continue
        if status == "D":
            if kind != "paths":
                continue  # a covers_new path's removal is the combine's
            # A ``D`` of base..ours stood at the base, so the one question is
            # whether the fetched head still holds the path (finding
            # fix-claims-removal-switch-C1-2). The question is asked with its
            # check and its status read, as :func:`_fetched_loss` asks its
            # read: git's exit 1 is git's own answer that the fetched tree
            # lacks the path; a git that cannot answer otherwise (a timeout,
            # no git, a failed child) sets the removal aside: it is withheld,
            # never published under another clone's claim (finding ORCH-2482).
            try:
                theirs_holds = bool(git(Path(root) / ".factory", "rev-parse", "--verify",
                                        "--quiet", f"{theirs}:{path}", check=True).strip())
            except GitError as err:
                theirs_holds = err.returncode != 1  # 1 is git's own answer: the tree lacks the path
            except OSError:
                theirs_holds = True  # git cannot answer: the removal is withheld
            if not theirs_holds:
                continue  # removed on both sides: the fetched tree lacks it already
            if path in plan.removals:
                plan.removals.remove(path)
            plan.set_aside(path, "claim_held_elsewhere", holder)
            for entry in plan.aside:
                if entry.get("path") == path:
                    entry["removed"] = True
            continue
        if kind == "new" and status != "A":
            continue
        plan.set_aside(path, "claim_held_elsewhere", holder)


def _holder_covering(root, at: str, path: str) -> tuple:
    """The ``(clone id, kind)`` of the first claim covering ``path`` at
    ``at`` — ``("", "")`` when no claim covers it there."""
    for scope_id, cycle, kind in covering_candidates(path):
        record = _claim_at_covering(root, at, scope_id, cycle)
        if record is None:
            continue
        holder = (record.get("holder") or {}).get("clone", "")
        if holder:
            return holder, kind
    return "", ""


def covering_candidates(path: str) -> list[tuple]:
    """The ``(scope, cycle, kind)`` triples of the claims that may cover
    ``path`` at a revision — the typed view's covering, its standing
    spelling, with a ``story.<id>`` scope bound to the story ``path``
    names (the claim file of a story scope is one per story) and dropped
    where ``path`` names no story (finding ORCH-576: the template's
    claim file ``story.<id>.json`` never exists, so the sync found no
    holder). One reading with the write-path guard: this is
    :func:`vsdd.state.claims.bound_covering`, the guard's own bound
    reading (finding fix-claims-sync-holder-C1-1 — the copy of the
    binding that stood here moved there, so the guard's binding reaches
    the sync)."""
    from .claims import bound_covering

    return list(bound_covering(path))


def _claim_at_covering(root, at: str, scope_id: str, cycle: str):
    """The claim record of one covering candidate at ``at``, ``None``
    where the fetched head holds no such claim. The read of the claim
    stands first, as on the base, and a record it answers is used as on
    the base; only where the read gives nothing does the reader ask the
    fetched head whether the claim's path stands — git's own exit 1 is no
    claim, and an exit 0 with an empty output reads as no claim, as
    :func:`_fetched_loss` reads its question. A claim that stands on the
    fetched head and yet reads not, or answers no record, is a read of
    git that did not answer: the failure rises, the sync answers
    ``failed`` with nothing set aside and nothing published, and the
    person runs the sync again (ORCH-2518)."""
    from .claims import ClaimError, rel

    try:
        path = rel(scope_id, cycle)
    except (ClaimError, ValueError, TypeError):
        return None
    record = _claim_at(root, at, path)
    if record and not record.get("unreadable"):
        return record
    if record is not None:
        return None  # a record that marks itself unreadable: passed over, as on the base
    try:
        theirs_holds = bool(git(Path(root) / ".factory", "rev-parse", "--verify",
                                "--quiet", f"{at}:{path}", check=True).strip())
    except GitError as err:
        if err.returncode == 1:
            return None  # git's own answer: the fetched head holds no such claim
        raise  # a read of git that did not answer is no answer: it rises
    if theirs_holds:
        # The claim stands and its read gave nothing or no record: the
        # guard cannot tell whose claim the path is under, so the sync
        # says so by `failed` and publishes nothing (ORCH-2518).
        raise GitError(
            f"the claim {path} stands on the fetched head {at} but could not be read;"
            " this sync set nothing aside and published nothing",
            128,
            "",
        )
    return None  # an answered question with an empty output: no claim there


def _claim_in_flight(root, plan) -> None:
    """(d): while ``in_flight`` is not ``claimed`` and the clone record's
    ``how`` is ``switched`` or ``joined``, each admitted, undelivered
    story of an open cycle begun here and unclaimed in the tree gets a
    claim, workflow ``story``, run empty — in the commit the combine
    builds. One held elsewhere joins ``lost``; none owed, ``in_flight``
    becomes ``claimed`` (D6).

    The step reads the story's claim on the tree the sync fetched — the
    plan's ``theirs`` — before the mount and before it stages this
    clone's own claim (the ruling (P1) of co-final-product-488-r2): a
    story begun here whose fetched claim names another clone, or stands
    and names no holder, is left with that clone, said once under
    ``lost`` in this sync's own answer and kept in the flush row, so
    ``vsdd status`` names it (``claim_lost``) from that sync on. A story
    not begun here goes the base's road: the fetched reading says
    nothing, keeps nothing and stages nothing for it. Where the fetched
    tree holds no claim of the story, or its claim names this clone, the
    step goes on to the mount's reading as before. Where the step cannot
    tell whether another clone's claim stands on the fetched tree
    (:func:`_fetched_loss`), it takes nothing for the story, says nothing
    and stays owed, so the next sync asks again."""
    from .clone import clone_read
    from .store import StoreCorrupt

    row = flush_row(root)
    if row.get("in_flight") == "claimed":
        return
    try:
        record = clone_read(root)
    except (StoreCorrupt, StoreRefused, OSError, ValueError, TypeError):
        record = None
    if not record or str(record.get("how", "")) not in ("switched", "joined"):
        return
    owed = False
    for cycle in _open_cycles(root):
        for story in _admitted_stories(root, cycle):
            stage = True
            loss = _fetched_loss(root, plan, cycle, story)
            if isinstance(loss, dict):
                # Said once and kept: an entry of the same scope and
                # cycle that duty (a) laid in this answer, or that the
                # flush row already keeps, is not laid again — the story
                # stays untaken either way. The plan's half
                # (``*plan.lost``) is covered by the flush row in every
                # world the tests lay: duty (a) of :func:`local` gives
                # each entry it lays to the row through
                # :func:`_record_lost` before this step reads the row.
                said = [e for e in (*plan.lost, *row.get("lost", ()))
                        if e.get("scope") == loss["scope"]
                        and e.get("cycle") == loss["cycle"]]
                if not said:
                    plan.lost.append(loss)
                    _record_lost(root, loss)
                continue
            if loss == "cannot tell":
                # The step cannot tell whether another clone's claim
                # stands on the fetched tree: it takes nothing this
                # sync, says nothing and stays owed, so the next sync
                # asks again.
                owed = True
                continue
            if loss == "not begun here":
                # The step's one reading of the story answered false: the
                # mount's road decides below, and nothing is staged for
                # the story in this sync.
                stage = False
            state = _claimed_state(root, cycle, story)
            if state == "here":
                continue
            if state == "elsewhere":
                plan.lost.append({
                    "scope": f"story.{story}", "cycle": cycle,
                    "commit": "", "by": "", "holder": "another clone", "at": "",
                })
                continue
            if stage:
                if not begun(root, cycle, story):
                    continue
                owed = True
                _plan_add(root, plan, "story", cycle, story)
    if not owed:
        write_flush_row(root, lambda record: record.update({"in_flight": "claimed"}))


def _plan_add(root, plan, scope: str, cycle: str, story: str) -> None:
    """Stage one claim record into the combined commit through N1's
    ``plan.add``."""
    from .claims import build_record, rel

    record = build_record(root, scope=f"{scope}.{story}", cycle=cycle, run="",
                          workflow="story", subject=story)
    plan.add(rel(f"{scope}.{story}", cycle), json.dumps(record, indent=2,
                                                        ensure_ascii=False) + "\n")


def _claimed_state(root, cycle: str, story: str) -> str:
    """``here``, ``elsewhere`` or ``free`` for one story's claim, reading
    the mount with the store's never-raising read — the mount's reading
    stands after the fetched tree's: the claim step consults it where the
    fetched head holds no claim of the story or names this clone, and for
    a story not begun here it is the whole reading (the ruling (P1) of
    co-final-product-488-r2)."""
    from .claims import clone_id, read

    claim = read(root, cycle, f"story.{story}")
    if claim is None:
        return "free"
    holder = claim.get("holder") or {}
    if not holder:
        return "elsewhere"
    return "here" if holder.get("clone", "") == clone_id(root) else "elsewhere"


def _fetched_loss(root, plan, cycle: str, story: str):
    """The loss the story's claim on the tree the sync fetched makes —
    ``None`` where it makes none. The plan's ``theirs``, the fetched head
    at hand at every call of the step (:func:`local` returns before every
    duty where it is empty), is read before the mount and before this
    clone stages its own claim (the ruling (P1) of
    co-final-product-488-r2). Where the fetched claim names another
    clone, or stands and names no holder — a claim file of the fetched
    tree that stands and does not read is such a claim, told from one
    that is absent as :func:`_set_asides` asks the fetched tree for a
    path — and the story is begun here (:func:`begun`, T-RELEASE's
    measure), the story is left untaken and the entry carries the six
    keys every loss has: ``scope`` and ``cycle``, ``holder`` the clone
    the fetched claim names (empty where it names none), ``commit`` and
    ``by`` the last change of ``base..theirs`` on the claim's path, and
    ``at`` the fetched claim's. Where the step cannot tell — the read of
    the fetched tree fails otherwise than by git's own answer that the
    tree holds no such path (its exit 1), or :func:`begun` cannot answer
    — the answer is the string ``"cannot tell"`` and the story is left
    untaken in that sync, nothing staged, nothing said, the step staying
    owed for it so the next sync asks again; where the claim's path
    cannot be formed the answer is ``None`` and the mount's reading
    decides, as on the base; where the fetched claim stands and names
    another clone or no holder and :func:`begun` answers false, the
    answer is the string ``"not begun here"``: the mount's road decides
    and nothing is staged for the story in that sync."""
    from .claims import ClaimError, clone_id, rel

    base = str(getattr(plan, "base", "") or "")
    theirs = str(getattr(plan, "theirs", "") or "")
    # The caller's early return: :func:`local` leaves at its own
    # ``if not theirs`` before every duty, the claim step among them,
    # so through it this guard is met with a fetched head at hand; it
    # holds the same reading for a call that comes another way.
    if not theirs:
        return None
    scope = f"story.{story}"
    try:
        path = rel(scope, cycle)
        stands = bool(git(Path(root) / ".factory", "rev-parse", "--verify",
                          "--quiet", f"{theirs}:{path}", check=True).strip())
    except (ClaimError, ValueError, TypeError):
        return None
    except GitError as err:
        if err.returncode == 1:
            return None  # git's own answer: the tree holds no such path
        return "cannot tell"  # any other failure: the step cannot tell
    except OSError:
        return "cannot tell"  # the step cannot tell
    if not stands:
        return None
    record = _claim_at(root, theirs, path)
    holder = ""
    if isinstance(record, dict) and not record.get("unreadable"):
        holder = str((record.get("holder") or {}).get("clone", "") or "")
    if holder and holder == clone_id(root):
        return None  # this clone's own fetched claim: the mount decides
    ask = begun(root, cycle, story)
    if ask is None:
        return "cannot tell"  # the measure cannot answer: the next sync asks again
    if not ask:
        return "not begun here"  # a story not begun here goes the base's road
    commit, author = _last_change(root, base, theirs, path)
    return {
        "scope": scope, "cycle": cycle, "commit": commit, "by": author,
        "holder": holder,
        "at": str(record.get("at", "")) if isinstance(record, dict) else "",
    }


def _open_cycles(root) -> list[str]:
    from .cycles import cycles_open

    try:
        records = cycles_open(root)
    except (StoreCorrupt, OSError, ValueError):
        return []
    return [str(record.get("id", "")) for record in records if record.get("id")]


def _admitted_stories(root, cycle: str) -> list[str]:
    from .cycles import closures_list

    out = []
    try:
        closures = closures_list(root, cycle)
    except (StoreCorrupt, OSError, ValueError):
        return out
    for closure in closures:
        if str(closure.get("workflow", "")) != "story":
            continue
        if not closure.get("admitted_by"):
            continue
        if (closure.get("delivery") or {}).get("merged_sha"):
            continue
        if closure.get("descoped"):
            continue
        out.append(str(closure.get("subject", "")))
    return sorted(out)

"""The hand-off of a story in flight (T-HANDOFF; plan widen/wave-5/
team-handoff.md 3.1, finding D33-11).

One story, one hand-off: the story's latest passing red or re-freeze
record is written to its tracked copy ``cycles/<cycle>/red/<story>.json``,
the story branch is pushed under its own name, and the head the remote
took is recorded as ``delivery.pushed`` in the story's closure. Nothing
else is pushed: a push inside a run would publish half-written work, and
the checkpoint is already the boundary every workflow ends on (T-NEVER,
D4). The story branch's push is plain, with no lease (D4) — a push
repeated after a kill is answered as done by git.

:func:`hand_off` never raises but for a record that cannot be read: a
corrupt red copy or closure record raises ``StoreCorrupt`` named with the
path (5.1); every other fault is one of the states below with the fault in
``error``. :func:`release` is the claim-side act of ``vsdd claim release``:
it publishes the hand-off, then removes the claim and syncs, so the
removal and the story's records reach the remote together (T-RELEASE, D2).
"""

from __future__ import annotations

from pathlib import Path

from .store import StoreCorrupt, root_of

__all__: list[str] = []

#: At most this many uncommitted paths are named in an answer (a cap on
#: the list, never on the truth).
UNCOMMITTED_CAP = 20

#: The wait for ``sync.lock`` across a release's two syncs.
RELEASE_WAIT = 60.0


def _result(state: str, story: str = "", **fields) -> dict:
    """Every answer of :func:`hand_off`, every key always there."""
    out = {
        "ok": bool(fields.pop("ok", False)),
        "story": str(story),
        "state": str(state),
        "red": "none",
        "branch": "",
        "remote": "",
        "pushed": "",
        "uncommitted": [],
        "error": "",
        "remedy": "",
    }
    out.update(fields)
    return out


# ------------------------------------------------------------- the hand-off --


def hand_off(root, cycle: str, story: str, *, strict: bool = False) -> dict:
    """Hand the story in ``cycle`` over, as far as this clone can: the red
    copy, the branch on the remote, ``delivery.pushed``.

    ``handed`` when the copy stands and the remote took the branch's head;
    ``nothing`` when the branch holds nothing beyond the base and the
    recorded pushed head, no push owed — with no worktree, the story
    branch's head is read from the repository
    (``RESOLUTIONS-records.md`` T1); ``uncommitted`` when ``strict`` and
    the worktree holds uncommitted files, no push; ``not_pushed`` when the
    remote would not take the branch or its naming is refused;
    ``failed`` for a git or store fault, named."""
    root = root_of(root)
    story = str(story)
    from .cycles import closure_read

    try:
        closure = closure_read(root, cycle, "story", story)
    except StoreCorrupt:
        raise  # a closure that cannot be read is loud (5.1)
    except Exception as exc:  # a refused id is failed, named
        return _result("failed", story, error=str(exc))
    if closure is None:
        return _result("failed", story,
                       error=f"no closure record for {story} in {cycle}")
    delivery = closure.get("delivery") or {}
    base = str(delivery.get("base", "") or "")
    pushed_before = str(delivery.get("pushed", "") or "")
    branch = _branch_of(root, story)
    from .worktrees import story_path

    try:
        tree = story_path(root, story)
    except Exception as exc:  # a WorktreeError: the id is outside the grammar
        return _result("failed", story, branch=branch, error=str(exc))

    has_worktree = (tree / ".git").exists()
    if has_worktree:
        try:
            from .gitrun import git as run_git

            head = run_git(tree, "rev-parse", "HEAD").strip()
            uncommitted = uncommitted_paths(tree)
        except Exception as exc:  # noqa: BLE001 — hand_off answers, never raises
            return _result("failed", story, branch=branch, error=str(exc))
        if strict and uncommitted:
            return _result(
                "uncommitted", story, branch=branch, uncommitted=uncommitted,
                error=(f"{story}'s worktree holds uncommitted changes: "
                       + ", ".join(uncommitted[:UNCOMMITTED_CAP])),
                remedy=(f"commit or set aside the files above, then run "
                        f"vsdd claim release story.{story} --cycle {cycle} again"),
            )
        ahead = not ((base and head == base)
                     or (pushed_before and head == pushed_before))
    else:
        # T1: no worktree. The branch is absent, at the base or at the
        # recorded pushed head: nothing. A branch that holds commits the
        # remote lacks is handed over as from a worktree.
        from .worktrees import branch_exists

        head = ""
        uncommitted = []
        ahead = branch_exists(root, branch)
        if ahead:
            try:
                from .gitrun import git as run_git

                head = run_git(root, "rev-parse", "--verify", "--quiet",
                               f"refs/heads/{branch}", check=False).strip()
            except Exception as exc:  # noqa: BLE001
                return _result("failed", story, branch=branch, error=str(exc))
            ahead = bool(head) and not (
                (base and head == base) or (pushed_before and head == pushed_before))

    # The red copy: the story's latest passing red or re-freeze record —
    # written or refreshed before every `nothing` answer, so a record made
    # after the push travels all the same (D33-11, WR-team-handoff-3).
    red = "none"
    try:
        record = _latest_red(root, story)
    except Exception as exc:  # a fault of the read is failed; corrupt rises
        return _result("failed", story, branch=branch, uncommitted=uncommitted,
                       error=str(exc))
    if record is not None:
        try:
            red = _copy_red(root, cycle, story, record)
        except StoreCorrupt:
            raise  # a tracked copy that cannot be read is loud (5.1)
        except Exception as exc:  # noqa: BLE001 — hand_off answers, never raises
            return _result("failed", story, branch=branch,
                           uncommitted=uncommitted, error=str(exc))
    if not ahead:
        return _result("nothing", story, ok=True, branch=branch, red=red,
                       pushed=head, uncommitted=uncommitted)

    # The push: the branch's own name, judged by the delivery push (T-REMOTE).
    from .remotes import branch_remote

    try:
        choice = branch_remote(root, branch)
    except Exception as exc:  # noqa: BLE001
        return _result("failed", story, branch=branch, red=red,
                       uncommitted=uncommitted, error=str(exc))
    remote = str(getattr(choice, "remote", ""))
    if not choice.ok:
        return _result(
            "not_pushed", story, branch=branch, red=red, remote=remote,
            uncommitted=uncommitted,
            error=str(choice.message or f"the upstream of {branch} is refused: "
                                          f"{choice.status}"),
            remedy=_push_remedy(cycle, story, branch, remote),
        )
    try:
        from ..delivery import remote as story_remote

        state, detail = story_remote.push(
            _Site(root), tree if has_worktree else root, remote, branch, head,
        )
        if state != story_remote.ACCEPTED:
            return _result(
                "not_pushed", story, branch=branch, red=red, remote=remote,
                uncommitted=uncommitted,
                error=str(detail or "the remote did not take the branch"),
                remedy=_push_remedy(cycle, story, branch, remote),
            )
    except Exception as exc:  # noqa: BLE001 — hand_off answers, never raises
        return _result("failed", story, branch=branch, red=red, remote=remote,
                       uncommitted=uncommitted, error=str(exc))
    try:
        from .cycles import closure_update

        def mutate(record: dict) -> None:
            record.setdefault("delivery", {})["pushed"] = head

        closure_update(root, cycle, "story", story, mutate)
    except Exception as exc:  # noqa: BLE001 — a store refusal is a failed hand-off
        return _result("failed", story, branch=branch, red=red, remote=remote,
                       uncommitted=uncommitted, error=str(exc))
    return _result("handed", story, ok=True, red=red, branch=branch,
                   remote=remote, pushed=head, uncommitted=uncommitted)


def _branch_of(root, story: str) -> str:
    """The story branch's name, from the one home in the worktree library;
    the design default when the configuration does not load."""
    from ..config import ConfigError
    from .worktrees import branch_name

    try:
        from ..config import load as load_config

        config = load_config(Path(root) / ".factory" / "factory.toml")
        return branch_name(config, story)
    except (ConfigError, OSError, ValueError, TypeError):
        return f"story/{story}"


def uncommitted_records(tree) -> list[tuple[str, str]]:
    """The worktree's uncommitted ``(status, path)`` records, read from
    the design's fact (``git status --porcelain -z -uall``) — the one
    parser of that output (WR-team-handoff-13: gates/gatelib.py's
    ``dirty_files`` builds its cleaned view over this one). The rename
    rule is read on the flag's first column, so an ``RM`` record —
    renamed in the index, changed in the worktree — lists the new name
    once, its paired original path consumed."""
    from .gitrun import git as run_git

    raw = run_git(tree, "status", "--porcelain", "-z", "-uall")
    out: list[tuple[str, str]] = []
    records = raw.split("\0")
    index = 0
    while index < len(records):
        record = records[index]
        index += 1
        if not record:
            continue
        if record[0] in ("R", "C") and index < len(records):
            index += 1  # a rename's second record is the original path
        name = record[3:]
        if name:
            out.append((record[:2], name))
    return out


def uncommitted_paths(tree) -> list[str]:
    """The worktree's uncommitted paths, from :func:`uncommitted_records`
    — the form the hand-off and the checkpoint's listing use, capped at
    the answer's cap."""
    return [path for _status, path in uncommitted_records(tree)
            [:UNCOMMITTED_CAP]]


def _latest_red(root, story: str):
    """The story's latest passing red or re-freeze record in the local
    evidence store — the record the tracked copy carries (D33-11)."""
    from .gate_evidence import evidence_records

    for record in reversed(evidence_records(root, story, "red")):
        if record.get("passed") or record.get("refreeze"):
            return record
    return None


def _copy_red(root, cycle: str, story: str, record: dict) -> str:
    """Write the tracked copy, or answer ``same`` when it holds this
    record already. A corrupt copy's ``StoreCorrupt`` rises (5.1)."""
    from .gate_evidence import EVIDENCE_CAP
    from .store import read_record, write_record

    path = _red_copy_path(root, cycle, story)
    held = read_record(path, "evidence-record")
    if held is not None and held == record:
        return "same"
    path.parent.mkdir(parents=True, exist_ok=True)
    write_record(path, record, cap=EVIDENCE_CAP, schema="evidence-record")
    return "written"


def _red_copy_path(root, cycle: str, story: str) -> Path:
    from .store import safe_segment

    return (Path(root_of(root)) / ".factory" / "cycles" / safe_segment(cycle)
            / "red" / f"{safe_segment(story)}.json")


def red_copy_path(root, cycle: str, story: str) -> Path:
    """The tracked red copy's path, public for the tests."""
    return _red_copy_path(root, cycle, story)


class _Site:
    """What the delivery push reads of the project: the root."""

    def __init__(self, root):
        self.root = root


# ------------------------------------------------------------- the reader ----


def travelled(project, story: str) -> list[dict]:
    """The tracked red copy of ``story``'s open closure, ``[]`` when
    absent — the ``red`` lookup's fallback when no local record exists
    (D33-11). The copy that answers is still judged by the lookup's own
    rule: its commit lies between the story's base and its head."""
    from .cycles import closure_read, cycles_open

    root = root_of(project)
    names = [record["id"] for record in cycles_open(root)]
    if "_standing" not in names:
        names.append("_standing")
    for cycle in names:
        if closure_read(root, cycle, "story", story) is None:
            continue
        record = _read_copy(root, cycle, story)
        if record is not None:
            return [record]
    return []


def _read_copy(root, cycle: str, story: str):
    from .store import read_record

    return read_record(_red_copy_path(root, cycle, story), "evidence-record")


# ------------------------------------------------------ the claim's release --


def release(root, scope_text: str, cycle: str = "") -> dict:
    """The claim-side act of ``vsdd claim release`` (3.2): the hand-off,
    then the claim file's unlink, then the sync that publishes both. Every
    answer carries ``ok``, ``state``, ``scope``, ``cycle``, ``claim``,
    ``handoff``, ``sync``, ``error``, ``remedy``.

    Raises ``ClaimError`` for a scope that does not parse and for one
    whose claim's cycle cannot be determined (the command's usage, exit
    2); every other outcome is the answer, and nothing is removed unless
    the hand-off, where a story is released, was ``ok``."""
    root = root_of(root)
    from .claims import clone_id, m_held, parse_scope, read
    from .claims import team_on
    from .store import locked
    from .sync import hold, sync as run_sync

    # The scope's grammar first: a text that does not parse is the
    # command's usage, exit 2, whatever team use says (WR-team-handoff-12;
    # the page's exit-2 row). Team use off comes next: the state `off` is a
    # state of the claim, as `free` is — the reply's keys say so, exit 1,
    # with an error and a remedy ([E11]).
    parse_scope(scope_text)  # ClaimError: the command's usage
    if not team_on(root):
        try:  # the cycle beside the answer is a display, never a refusal
            holding = _cycles_holding(root, scope_text)
        except OSError:  # the walk's own fault; the rest rises
            holding = []
        return {
            "ok": False, "state": "off", "scope": scope_text,
            "cycle": str(cycle or (holding[0] if holding else "")),
            "claim": {}, "handoff": {}, "sync": {},
            "error": "team use is off in this clone: no claim is held, "
                     "so nothing can be released",
            "remedy": "turn team use on first: vsdd config set team.enabled true",
        }
    cycle = _cycle_of(root, scope_text, cycle)
    out = {
        "ok": False, "state": "failed", "scope": scope_text, "cycle": cycle,
        "claim": {}, "handoff": {}, "sync": {}, "error": "", "remedy": "",
    }
    with hold(root, wait=RELEASE_WAIT):
        answer = run_sync(root, "claim")
        out["sync"] = sync_keys(answer)
        if str(answer.get("state", "")) != "synced":
            return _release_result(out, str(answer.get("state", "failed")),
                                   error=str(answer.get("error", "")),
                                   remedy=str(answer.get("remedy", "")))
        claim = read(root, cycle, scope_text)
        out["claim"] = dict(claim or {})
        if claim is None:
            return _release_result(
                out, "free",
                error=f"no claim stands for {scope_text} in {cycle}",
                remedy="vsdd status",
            )
        holder = claim.get("holder") or {}
        if claim.get("unreadable") or not holder \
                or str(holder.get("clone", "")) != clone_id(root):
            return _release_result(
                out, "elsewhere", error=m_held(scope_text, cycle, claim),
                remedy=f"vsdd claim take {scope_text} --cycle {cycle}",
            )
        run_name = str(claim.get("run", "") or "")
        if run_name:
            from .runs import run_live

            if run_live(root, run_name):
                return _release_result(
                    out, "live_run",
                    error=f"the run {run_name} is live here: finish it, or "
                          "vsdd lock release",
                    remedy="vsdd lock release",
                )
        story = _story_of_scope(scope_text)
        if story:
            handoff_answer = hand_off(root, cycle, story, strict=True)
            out["handoff"] = handoff_answer
            if not handoff_answer.get("ok"):
                return _release_result(
                    out, str(handoff_answer.get("state", "failed")),
                    error=str(handoff_answer.get("error", "")),
                    remedy=str(handoff_answer.get("remedy", "")),
                )
        # The unlink, then the sync that carries it (D2: a failed sync
        # leaves the release `pending`, and `vsdd sync` publishes it). The
        # covered paths are read before anything is removed: a git fault
        # refuses the release whole (T-RELEASE, WR-team-handoff-1).
        from .claims import rel as scope_rel
        from .gitrun import GitError

        claim_rel = scope_rel(scope_text, cycle)
        try:
            covered = _covered(root, scope_text, cycle)
        except GitError as exc:
            return _release_result(out, "failed", error=str(exc),
                                   remedy="vsdd status")
        with locked(root, "flush.lock"):
            (Path(root) / ".factory" / claim_rel).unlink(missing_ok=True)
        paths = tuple({claim_rel, *covered})
        answer = run_sync(root, "claim", paths=paths)
        out["sync"] = sync_keys(answer)
        if str(answer.get("state", "")) != "synced":
            return _release_result(
                out, "pending",
                error=str(answer.get("error", "")) or "the removal is not published yet",
                remedy="vsdd sync",
            )
        return _release_result(out, "released", ok=True)


def _release_result(out: dict, state: str, **fields) -> dict:
    out["state"] = str(state)
    out["ok"] = bool(fields.pop("ok", False))
    out.update(fields)
    return out


def sync_keys(answer: dict) -> dict:
    """The checkpoint's ``sync`` key of a sync answer (TS-3's shape): the
    one builder of the six keys, read by :func:`release` and by the
    checkpoint's sync row (WR-team-handoff-13's one home)."""
    answer = answer or {}
    return {
        "state": str(answer.get("state", "")),
        "remote": str(answer.get("remote", "")),
        "head": str(answer.get("head", "")),
        "remote_head": str(answer.get("remote_head", "")),
        "pushed": int(bool(answer.get("pushed"))),
        "error": str(answer.get("error", "")),
    }


def _push_remedy(cycle: str, story: str, branch: str, remote: str) -> str:
    """The remedy of a `not_pushed` hand-off: the push, named as the act
    that publishes the branch — the branch the configuration gives, to
    the remote ``branch_remote`` named, the ``<remote>`` placeholder where
    none is named — and the release that runs this hand-off again
    (WR-team-handoff-12: an act a person can type; WR-team-handoff-C2-2:
    the branch is the configured one, not a hard-coded pattern)."""
    where = remote or "<remote>"
    return (f"git push {where} {branch}, then "
            f"vsdd claim release story.{story} --cycle {cycle}")


def _cycles_holding(root, scope_text: str) -> list[str]:
    """The cycles whose claims/ hold ``scope_text``, in the sorted order
    of the cycles directory — the one reader of the walk
    (WR-team-handoff-C1-1: the usage check and the `off` answer's display
    walked the same files in two copies). Only a scope that cannot be
    parsed is skipped; a store fault of the walk rises to the caller
    (WR-team-handoff-6: the command answers it `failed`, not `usage`)."""
    from .claims import ClaimError, rel

    base = Path(root_of(root)) / ".factory" / "cycles"
    holding: list[str] = []
    if base.is_dir():
        for directory in sorted(base.iterdir()):
            if not directory.is_dir():
                continue
            try:
                claim_rel = rel(scope_text, directory.name)
            except ClaimError:
                continue
            parts = claim_rel.split("/")
            if len(parts) > 1 and parts[1] != directory.name:
                continue  # a standing scope claims no per-cycle file
            if (directory / "claims" / f"{scope_text}.json").is_file():
                holding.append(directory.name)
    return holding


def _cycle_of(root, scope_text: str, cycle: str) -> str:
    """The named cycle, validated; else the one cycle whose claims/ hold
    the scope — none or several is the command's usage (``ClaimError``)."""
    from .claims import ClaimError
    from .store import StoreRefused, safe_segment

    if cycle:
        try:
            safe_segment(cycle)
        except StoreRefused as exc:
            raise ClaimError(str(exc)) from exc
        return cycle
    holding = _cycles_holding(root, scope_text)
    if len(holding) > 1:
        raise ClaimError(
            f"{scope_text} is claimed in {len(holding)} cycles "
            f"({', '.join(holding)}); name one with --cycle"
        )
    if not holding:
        raise ClaimError(f"no cycle's claims/ holds {scope_text}")
    return holding[0]


def _covered(root, scope_text: str, cycle: str) -> list[str]:
    """The mount's changed paths the scope covers: each changed state path
    whose covering match is this scope in this cycle and, for a story
    scope, the same story (D1's typed view). The changed paths are
    project-relative (``.factory/`` first); the covering's own rule,
    :func:`vsdd.state.claims.covering`, is read on the state-relative rest.
    A git fault rises: the caller refuses the release before the unlink
    (WR-team-handoff-1)."""
    from .artifacts import changed_paths
    from .claims import covering, matched_story, story_of

    template = "story.<id>" if story_of(scope_text) else scope_text
    story = story_of(scope_text)
    out: list[str] = []
    for changed in changed_paths(root):
        prefix = ".factory/"
        if not changed.startswith(prefix):
            continue
        relative = changed[len(prefix):]
        hits = [kind for scope, held_cycle, kind in covering(relative)
                if scope == template and held_cycle == cycle]
        if not hits:
            continue
        if story and all(matched_story(relative, kind) != story
                         for kind in hits):
            continue
        out.append(relative)
    return out


def _story_of_scope(scope_text: str) -> str:
    from .claims import story_of

    return story_of(scope_text)

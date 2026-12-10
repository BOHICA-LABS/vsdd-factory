"""The ``vsdd release`` job (plan widen/wave-4/release.md): eight measured
parts, each done at most once, measured from git and the closure every run
(D1: never remembered; a later fix adds a row).

``work`` is the job's one loop: the first part not done does its writes; an
``error`` or a ``wait`` ends the call. The closure ``release`` of the cycle
is written only through ``closure_update``; its keys (plan 3.4) are
``approved``, ``version``, ``tag``, ``commit``, ``branch``, ``landed``,
``published``, ``merge_back`` and ``notes``. The last part alone writes the
closure's top-level ``version`` and ``tag``, on which the ``release``
checkpoint closes the cycle.

Kill points (5.2) go through :func:`point`, the seam the tests raise at; two
calls are one job. The version rule of D4 lives in :func:`version_of` alone.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field, replace
from pathlib import Path, PurePosixPath

from ..state import gitrun
from ..state.store import root_of

__all__ = ["Approval", "Rel", "Step", "release_day", "settled_day", "work"]

#: The tag a person's ``release.tag_format`` makes, validated by
#: ``git check-ref-format``; ``W`` never carries a slash (F1: beside a
#: branch ``release``, ``refs/heads/release/1.3.0`` fails).
_TAG_RE = re.compile(r"^\d+(\.\d+){0,3}$")

#: How often a landing re-reads a branch that keeps moving (5.1).
MOVE_ATTEMPTS = 5

#: The publish output kept beside its place (the closure's 16,000-byte cap).
_PUBLISH_TEXT = 400


def _default(section: str, key: str):
    """The configuration loader's own default of one key (WR-release-15):
    read from the one table, never retyped at the use."""
    from ..config import SPECS

    return SPECS[section][key][0]


class _Point:
    """The kill seam of the tests (5.2): replaced by a raiser, a release
    dies at the named write. The public seam is :func:`point`."""

    def __init__(self):
        self._fn = lambda name: None

    def __call__(self, name: str) -> None:
        self._fn(name)

    def replace(self, fn) -> None:
        self._fn = fn


_point = _Point()


def point(name: str) -> None:
    """The public seam of ``_point`` (5.2): the tests raise at a named
    write through this one name."""
    _point(name)


@dataclass(frozen=True)
class Step:
    """One part's answer: ``done``, or a ``wait``/``error`` line that ends
    the call."""

    done: bool = False
    wait: str = ""
    error: str = ""

    @classmethod
    def ok(cls) -> "Step":
        return cls(True)


@dataclass(frozen=True)
class Approval:
    """The release decision's answer (D2): the approved commit, or the
    ``error`` line M-APPROVE makes."""

    ok: bool
    commit: str
    begun: bool
    error: str


@dataclass(frozen=True)
class Rel:
    """What every part sees: the job context, the configuration, the run
    record and the header's names (the cycle, the run id, the session). At
    a hub ``repo`` is the member's name, ``git_dir`` its directory: the
    git calls run there (D6) and the closure object is
    ``release.repos.<name>`` (RESOLUTIONS-hub.md P3), while the records
    stay at the hub root."""

    ctx: object
    config: object
    run: dict = field(default_factory=dict)
    cycle: str = ""
    run_id: str = ""
    session: str = ""
    repo: str = ""
    git_dir: object = None

    @property
    def root(self) -> Path:
        return root_of(self.ctx.root)

    @property
    def git(self) -> Path:
        """The directory the release's git calls run at (D6)."""
        return Path(self.git_dir) if self.git_dir is not None else Path(self.root)

    @property
    def home_kw(self) -> dict:
        """The delivery helpers' home keyword, rule (b) of the join — every
        git call of a release reads ``self.git`` — with the keyword riding
        only with a member (ORCH-443's rule)."""
        return {"home": self.git} if self.repo else {}

    @property
    def kind(self) -> str:
        return str(self.cycle_record.get("kind", "") or "")

    @property
    def hotfix(self) -> bool:
        return self.kind == "hotfix"

    @property
    def route(self) -> str:
        return str(self.cycle_record.get("route", "") or "")

    @property
    def mode(self) -> str:
        """``local`` or ``pr`` (``delivery.mode``)."""
        try:
            value = self.config.get("delivery", "mode")
        except (AttributeError, KeyError, TypeError):
            value = _default("delivery", "mode")
        return str(value or _default("delivery", "mode"))

    @property
    def branch_release(self) -> str:
        default = _default("branches", "release")
        return str(self.config.get("branches", "release") or default)

    @property
    def branch_integration(self) -> str:
        default = _default("branches", "integration")
        return str(self.config.get("branches", "integration") or default)

    @property
    def ci_minutes(self) -> int:
        try:
            return int(self.config.get("delivery", "ci_wait_minutes"))
        except (AttributeError, KeyError, TypeError, ValueError):
            return int(_default("delivery", "ci_wait_minutes"))

    # -- lazily-built names, cached on the instance -----------------------

    _cache: dict = field(default_factory=dict, repr=False, compare=False)

    def _memo(self, key: str, make):
        if key not in self._cache:
            self._cache[key] = make()
        return self._cache[key]

    @property
    def cycle_record(self) -> dict:
        return self._memo("cycle", lambda: _cycle_read(self.root, self.cycle))

    @property
    def closure(self) -> dict:
        """The release closure read now; never cached (parts measure)."""
        from ..state.cycles import closure_read

        return closure_read(self.root, self.cycle, "release", "") or {}

    @property
    def release(self) -> dict:
        """The closure object this release writes (P3): the top level in a
        single project, ``release.repos.<name>`` at a hub."""
        release = dict(self.closure.get("release") or {})
        if not self.repo:
            return release
        return dict((release.get("repos") or {}).get(self.repo) or {})

    @property
    def _approval_obj(self):
        return self._memo("approval", lambda: approval(self.root, self.cycle,
                                                       repo=self.repo))

    @property
    def begun_and_started(self) -> bool:
        """Whether the release is begun and has something of its own on
        disk: a recorded release commit, or the branch ``W`` (a begun
        release with neither has used no approval yet)."""
        recorded = str(self.release.get("approved", "") or "")
        if not recorded:
            return False
        return bool(str(self.release.get("commit", "") or "")
                    or _branch_head(self.root, self.branch_work))

    @property
    def A(self) -> str:
        """The approved commit. Begun and started, the recorded approval
        stands (D2: the release goes on from the recorded commit); begun
        with no commit and no ``W``, and not begun, the fresh decision's
        digest — the fresh approval of the remedy that mended the project
        (WR-release-4)."""
        if self.begun_and_started:
            return str(self.release.get("approved", "") or "")
        return self._approval_obj.commit

    @property
    def version(self) -> str:
        """The version (D4): the one recorded with the approval once the
        release is begun, whatever closed since (WR-release-3); computed
        only before the first write."""
        recorded = str(self.release.get("version", "") or "")
        if recorded:
            return recorded
        return self._memo("version", lambda: version_of(
            self.root, self.config, self.cycle_record, self.A,
            repo=self.repo, home=self.git))

    @property
    def tag(self) -> str:
        return self._memo("tag", lambda: tag_of(self.root, self.config, self.version))

    @property
    def branch_work(self) -> str:
        """The tool's own branch ``release-<V>`` (D3; no slash, F1)."""
        return f"release-{self.version}"

    @property
    def day(self) -> str:
        """The change log's day: the date of ``release@C``'s ``settled``
        (D11) — its UTC day, the ruling of ORCH-752 (every stored stamp of
        the product is UTC, so one release reads the same day on two
        machines) — else today's."""
        record = self._memo("decision", lambda: _decision_read(self.root,
                                                               f"release@{self.cycle}"))
        return settled_day(record) or _today()

    @property
    def runs_pr(self) -> bool:
        return self.mode == "pr"


def _today() -> str:
    from ..state.store import now as now_stamp

    return now_stamp()[:10]


# --------------------------------------------------------------- the names ---


def _cycle_read(root, cycle: str) -> dict:
    from ..state.cycles import cycle_read

    return cycle_read(root, cycle) or {}


def _decision_read(root, qualified: str) -> dict:
    from ..state.decisions import decision_read

    return decision_read(root, qualified) or {}


def settled_day(record: dict) -> str:
    """The day a release decision record carries: the first ten characters
    of its ``settled`` — a UTC stamp, D11 — and ``''`` where it holds none.
    The one home of 'the release's day' (ORCH-1245): ``Rel.day`` adds the
    gate's fallback to today's day, and the survey's release frame carries
    ``''`` where the record holds none."""
    settled = str(record.get("settled", "") or "")
    return settled[:10]


def release_day(root, cycle: str) -> str:
    """The release's day of ``release@<cycle>``: :func:`settled_day` of the
    decision record, ``''`` where the decision holds no ``settled``, is
    absent, or does not read — the form the survey's release frame carries;
    the gate's ``Rel.day`` alone keeps a fallback (ORCH-1245)."""
    try:
        record = _decision_read(root, f"release@{cycle}")
    except Exception:
        return ""
    return settled_day(record)


def tag_of(root, config, version: str) -> str:
    """The tag: ``release.tag_format`` with ``{version}`` once, valid by
    ``git check-ref-format`` on ``refs/tags/<tag>`` (D9): a slash is a
    legal tag character, and the format's own refusal is the check's. A
    format without the placeholder, or one that makes no ref name, is
    refused before any part."""
    try:
        fmt = str(config.get("release", "tag_format") or _default("release", "tag_format"))
    except (AttributeError, KeyError, TypeError):
        fmt = _default("release", "tag_format")
    if "{version}" not in fmt:
        raise _files.ReleaseFileError("release.tag_format",
                                      "names no {version} to replace",
                                      help="set release.tag_format")
    tag = fmt.replace("{version}", version)
    if not tag:
        raise _files.ReleaseFileError("release.tag_format", f"gives no ref name: {tag!r}",
                                      help="set release.tag_format")
    from ..state.store import git

    try:
        git(root, "check-ref-format", f"refs/tags/{tag}")
    except gitrun.GitError as exc:
        raise _files.ReleaseFileError("release.tag_format",
                                      f"gives no ref name: {tag!r}",
                                      help="set release.tag_format") from exc
    return tag


# ---------------------------------------------------------------- results ---


def result(state: str, *, ok: bool, error: str = "", version: str = "",
           tag: str = "") -> dict:
    """The release-result object (plan 3.3): the five keys, always."""
    return {"ok": bool(ok), "error": str(error or ""), "state": str(state or ""),
            "version": str(version or ""), "tag": str(tag or "")}


def _approve_error(status: str, cycle: str, at_target: bool) -> str:
    """M-APPROVE: the decide line; for ``stale``, ``revise`` and a target
    that is not at the approved commit, the verify workflow (3.7)."""
    if status in ("stale", "revise") or not at_target:
        return f"release@{cycle} is {status or 'absent'}: run /vsdd-factory:verify"
    return f"release@{cycle} is {status or 'absent'}: vsdd decide release@{cycle} approve"


# ------------------------------------------------------------- the approval ---


def approval(root, cycle: str, *, repo: str = "") -> Approval:
    """The release decision's answer (D2). Published: the answer at once.
    Begun and started (``release.approved`` set, and a commit of its own on
    disk): the decision's stored ``approved`` is enough, and the release
    goes on from the recorded commit. Begun with nothing made from the
    approval yet, and not begun: the decision reads ``approved`` and the
    target's head is its digest, which becomes the approved commit — a
    begun release that made nothing takes the fresh approval's digest
    (WR-release-4). At a hub (``repo``, RESOLUTIONS-hub.md P2): the
    member's approved commit comes from the heads read with the digest,
    written once as ``release.heads``; a member whose branch moved since,
    and a hub head the digest does not name, are M-APPROVE's ``stale``,
    nothing written."""
    from ..state.cycles import closure_read
    from ..state.decisions import decision_status

    closure = closure_read(root, cycle, "release", "") or {}
    release = dict(closure.get("release") or {})
    if closure.get("version") and closure.get("tag"):
        if repo:
            member = dict((release.get("repos") or {}).get(repo) or {})
            return Approval(True, str(member.get("approved", "") or ""), True, "")
        return Approval(True, str(release.get("commit", "") or ""), True, "")
    if repo:
        return _member_approval(root, cycle, repo, release)
    approved = str(release.get("approved", "") or "")
    if approved and _release_started(root, release):
        record = _decision_read(root, f"release@{cycle}")
        if str(record.get("status", "") or "") == "approved":
            return Approval(True, approved, True, "")
        return Approval(False, "", True, _approve_error("not approved", cycle, True))
    status = decision_status(root, f"release@{cycle}")
    if status != "approved":
        return Approval(False, "", False, _approve_error(status, cycle, True))
    record = _decision_read(root, f"release@{cycle}")
    digest = str(record.get("digest", "") or "")
    if not digest or _target_head(root, record.get("ref", "")) != digest:
        return Approval(False, "", False, _approve_error("stale", cycle, False))
    # the target's head is its digest: a target that moved on is the verify
    # workflow's, whatever the bound ref names (D2, 3.7)
    measured, why = _target_at(root, cycle, digest)
    if not measured:
        return Approval(False, "", False, why or _approve_error("stale", cycle, False))
    return Approval(True, digest, False, "")


def _release_started(root, release: dict) -> bool:
    """Whether a begun release has made something from its approval: a
    recorded release commit, or the branch ``W`` — spelled
    ``release-<the recorded version>`` (D3)."""
    if str(release.get("commit", "") or ""):
        return True
    version = str(release.get("version", "") or "")
    return bool(version) and bool(_branch_head(root, f"release-{version}"))


def _member_approval(root, cycle: str, repo: str, release: dict) -> Approval:
    """P2.2 (b) to (d): a member's approved commit. ``release.repos.<m>.
    approved`` set, the decision's stored ``approved`` is enough (a member's
    ``begun``); otherwise the decision stored ``approved`` is either
    ``fresh`` — ``SH.head_of(SH.hub_heads(...))`` is the digest, so ``A`` is
    the member's head and ``release.heads`` is written where it differs — or
    ``carried`` — ``release.heads`` is set and the member's integration head
    is still ``release.heads[m]`` — else refused with M-APPROVE's ``stale``,
    nothing written."""
    from ..hub import HubError
    from ..state import hub as SH
    from ..state.cycles import closure_update

    member = dict((release.get("repos") or {}).get(repo) or {})
    approved = str(member.get("approved", "") or "")
    if approved:
        record = _decision_read(root, f"release@{cycle}")
        if str(record.get("status", "") or "") == "approved":
            return Approval(True, approved, True, "")
        return Approval(False, "", True, _approve_error("not approved", cycle, True))
    # the stored status of the decision, not ``decision_status``'s measured
    # one: the carried form of (c) holds exactly when the members' heads
    # are where the approval's own read left them, whatever a member's
    # later move did to the measured staleness (WR-hub-deliver-7)
    record = _decision_read(root, f"release@{cycle}")
    status = str(record.get("status", "") or "")
    if status != "approved":
        return Approval(False, "", False, _approve_error(status, cycle, True))
    digest = str(record.get("digest", "") or "")
    stored_heads = dict(release.get("heads") or {})
    commit = ""
    try:
        heads = SH.hub_heads(root)
        if digest and SH.head_of(heads) == digest:
            # fresh (P2.2 c): A is the member's head now, and release.heads
            # is written as the heads of this one read where they differ —
            # a member that moved is carried to the new head by a new
            # approval, never refused forever
            commit = str(heads.get(repo, "") or "")
            if release.get("heads") != heads:
                def mutate(record_, _heads=heads):
                    release_ = record_.setdefault("release", {})
                    release_["heads"] = dict(_heads)

                closure_update(root, cycle, "release", "", mutate)
        elif stored_heads:
            # carried (P2.2 c): the decision's own approval is behind (a
            # member moved), and this member's integration head is still
            # the one the approval's read stored
            current = str(heads.get(repo, "") or "")
            if current and stored_heads.get(repo, "") == current:
                commit = current
    except (HubError, gitrun.GitError):  # a member not measured: stale
        return Approval(False, "", False, _approve_error("stale", cycle, False))
    if not commit:
        return Approval(False, "", False, _approve_error("stale", cycle, False))
    return Approval(True, commit, False, "")


def _target_at(root, cycle: str, digest: str) -> tuple[bool, str]:
    """Whether the target branch stands at ``digest``; when it cannot be
    measured at all, the worktree error's own text travels (WR-release-14),
    never a plain ``stale``."""
    from ..config import load
    from ..state import worktrees

    try:
        _branch, head = worktrees.target_of(
            root, load(root / ".factory" / "factory.toml"),
            _cycle_read(root, cycle))
    except Exception as exc:  # noqa: BLE001 - an unreadable target is the same refusal
        text = str(getattr(exc, "message", "") or exc)
        return False, f"the target branch cannot be measured: {text}" \
                      "; run /vsdd-factory:verify"
    return head == digest, ""


def _target_head(root, ref: str) -> str:
    try:
        return gitrun.git(root, "rev-parse", f"{ref}^{{commit}}").strip()
    except gitrun.GitError:
        return ""


# ----------------------------------------------------------------- version ---


def version_of(root, config, cycle: dict, approved: str, *, repo: str = "",
               home=None) -> str:
    """The version of the release (D4). A hotfix: its id's. Else the base
    raised by the route — ``standard`` raises the second number (or the only
    one), later numbers 0; ``trivial``, ``bugfix``, ``hotfix`` and no route
    raise the last; another route is refused. The base: the highest of
    :func:`released`; with none, what the first version file holds at the
    approved commit, else ``0.0.0``. A first release (no baseline, none
    released) whose file holds a version above ``0.0.0`` takes it as it
    stands. At a hub the released versions are the member's own
    (``release.repos.<name>.done.version`` of each closed cycle), and the
    version file is read in the member's repository. The first-release
    rule's two conditions — no released cycle, no named baseline — are
    :func:`first_release_waits`'s, the one helper the plan's seat reads
    too (ORCH-2063): a change of the rule is made there and holds here."""
    record = cycle or {}
    if str(record.get("kind", "") or "") == "hotfix":
        from ..state import worktrees

        try:
            branch = worktrees.hotfix_branch(str(record.get("id", "") or ""))
        except ValueError as exc:
            raise _files.ReleaseError(
                f"the hotfix cycle {record.get('id', '')!r} spells no version to "
                "release; run /vsdd-factory:verify"
            ) from exc
        version = branch.partition("/")[2]
        _check_groups(version)
        return version
    route = str(record.get("route", "") or "")
    if route == "standard":
        raise_std = True
    elif route in ("trivial", "bugfix", "hotfix", ""):
        raise_std = False
    else:
        raise _files.ReleaseError(f"the route {route!r} releases no version of its "
                                  "own; run /vsdd-factory:verify")
    closed = released(root, repo=repo)
    file_version = _file_version(root, config, approved, home=home)
    if (first_release_waits(root, record, repo=repo) and file_version
            and file_version != "0.0.0"):
        _check_groups(file_version)
        return file_version  # a first release takes the file's version as it stands
    base = closed[0][0] if closed else (file_version or "0.0.0")
    base_text = str(base).strip()
    if base_text[:1] in ("v", "V"):
        base_text = base_text[1:]  # the stored spelling with the tag's v
    groups = _check_groups(base_text)
    if raise_std:
        if len(groups) == 1:
            groups = [groups[0] + 1]
        else:
            groups = [groups[0], groups[1] + 1] + [0] * (len(groups) - 2)
    else:
        groups = groups[:-1] + [groups[-1] + 1]
    return ".".join(str(one) for one in groups)


def _check_groups(version: str) -> list[int]:
    if not _TAG_RE.fullmatch(str(version or "")):
        raise _files.ReleaseError(f"{version!r} is no version of 1 to 4 dotted "
                                  "numbers; run /vsdd-factory:verify")
    return [int(one) for one in str(version).split(".")]


def released(root, *, repo: str = "") -> list[tuple[str, str]]:
    """The version and id of each closed cycle that has one, highest first;
    versions compare as tuples of their numbers, the stored spelling with
    the tag's ``v`` read the same (as ``hotfix_version`` reads it). At a hub
    (``repo``) the versions are the member's own: the ``done.version`` of
    ``release.repos.<name>`` in each closed cycle's release closure."""
    from ..state.cycles import cycle_read, cycles_dir, closure_read

    found: list[tuple[tuple[int, ...], str, str]] = []
    directory = cycles_dir(root)
    if not directory.is_dir():
        return []
    for entry in sorted(directory.iterdir()):
        if entry.name.startswith("_") or not entry.is_dir():
            continue
        record = cycle_read(root, entry.name) or {}
        if not record.get("closed"):
            continue
        version = ""
        if repo:
            release = (closure_read(root, entry.name, "release", "") or {}).get(
                "release") or {}
            version = str(((release.get("repos") or {}).get(repo) or {}).get(
                "done", {}).get("version", "") or "")
        else:
            version = str(record.get("version", "") or "")
        if not version:
            continue
        key = _key_of(version)
        if not key:
            continue
        found.append((key, version, entry.name))
    found.sort(key=lambda one: one[0], reverse=True)
    return [(version, cycle_id) for _key, version, cycle_id in found]


def first_release_waits(root, record: dict | None = None, *, repo: str = "") -> bool:
    """(T4, ORCH-2063) the two conditions of :func:`version_of`'s
    first-release rule — no released cycle stands in the store, and the
    open cycle names no baseline — read by the one helper both seats of
    the by-code version-file set call, never spelled twice. ``record`` is
    the release's own cycle record where a seat holds one; without it the
    first open cycle of the store is read."""
    if released(root, repo=repo):
        return False
    if record is None:
        from ..state.cycles import cycles_open

        open_cycles = cycles_open(root)
        record = open_cycles[0] if open_cycles else {}
    return not bool(str(record.get("baseline", "") or ""))


def newest_released(root, *, repo: str = "") -> str:
    """The highest version a closed cycle released in this store, or
    ``""`` (the plan's seat's yardstick of (N5))."""
    found = released(root, repo=repo)
    return str(found[0][0]) if found else ""


def version_above(value: str, base: str) -> bool:
    """Whether the version ``value`` sorts above ``base`` (N5): a manifest
    above the version the release computes is left alone, never written
    down by a key the person did not set."""
    try:
        return _key_of(value) > _key_of(base)
    except (AttributeError, TypeError, ValueError):
        return False


def _file_version(root, config, approved: str, *, home=None) -> str:
    """What the first version file holds at the approved commit; ``""``
    when none is configured or it cannot be read there."""
    try:
        entries = list(config.get("release", "version_files") or ())
    except (AttributeError, KeyError, TypeError):
        return ""
    if not entries or not approved:
        return ""
    path = str(dict(entries[0]).get("path", "") or "")
    if not path:
        return ""
    try:
        text = gitrun.git(home if home is not None else root,
                          "show", f"{approved}:{path}")
    except gitrun.GitError:
        return ""
    entry = {"path": path, "key": str(dict(entries[0]).get("key", "") or "")}
    try:
        return _files.read_version(text, entry)
    except _files.ReleaseFileError:
        return ""


# ------------------------------------------------------------- the closure ---


def _update(rel: Rel, mutate) -> None:
    from ..state.cycles import closure_update

    closure_update(rel.root, rel.cycle, "release", "", mutate)


def _obj_of(record: dict, repo: str) -> dict:
    """The closure object a write targets (P3): the ``release`` table, or
    the member's ``release.repos.<name>`` at a hub."""
    release = record.setdefault("release", {})
    if not repo:
        return release
    return release.setdefault("repos", {}).setdefault(repo, {})


def _release_field(rel: Rel, key: str, value) -> None:
    def mutate(record: dict) -> None:
        _obj_of(record, rel.repo)[key] = value

    _update(rel, mutate)


def _note(rel: Rel, line: str) -> None:
    """Append one line to ``release.notes``, once."""
    def mutate(record: dict, _line=line) -> None:
        obj = _obj_of(record, rel.repo)
        notes = list(obj.get("notes") or ())
        if _line not in notes:
            notes.append(_line)
        obj["notes"] = notes

    _update(rel, mutate)


def _landed_append(rel: Rel, branch: str, commit: str, pr: str = "") -> None:
    """Append one landing to ``release.landed``, once (5.2)."""
    def mutate(record: dict) -> None:
        obj = _obj_of(record, rel.repo)
        landed = list(obj.get("landed") or [])
        if any(one.get("branch") == branch and one.get("commit") == commit
               for one in landed):
            return
        landed.append({"branch": branch, "commit": commit, "pr": pr})
        obj["landed"] = landed

    _update(rel, mutate)


# ---------------------------------------------------------------- the job ---


def work(ctx) -> dict:
    """The job's work (``vsdd.gates.release:work``): the nine parts in
    order; the first part not done does its writes; a wait or an error ends
    the call. Nothing leaves here (5.1's last row) but the result object,
    which carries the run's id beside the five keys — the command serves
    none but its run's (3.1) and pops it; the traceback of a crashing part
    is in the job log. The job layer's own timeout passes as it stands, and
    the run's temporary files under ``.factory/local/tmp`` are removed."""
    rel = Rel(
        ctx=ctx,
        config=ctx.config,
        cycle=str((ctx.args or {}).get("cycle", "") or ""),
        run_id=str((ctx.args or {}).get("run", "") or ""),
        session=str((ctx.args or {}).get("session", "") or ""),
        run={},
    )
    try:
        answer = _work(rel)
    except Exception as exc:  # noqa: BLE001 - the job layer's "" row
        from .jobs import JobTimeout

        if isinstance(exc, JobTimeout):
            raise  # the job layer answers the timeout, not a crash (WR-release-14)
        answer = result("", ok=False, error=f"the release crashed: {exc!r}")
    finally:
        _clean_tmp(rel)
    answer["run"] = rel.run_id
    return answer


def _clean_tmp(rel: Rel) -> None:
    """Every file this run left under ``.factory/local/tmp`` is removed when
    the call ends (WR-release-14); nothing of the release reads them again."""
    directory = Path(rel.ctx.root) / ".factory" / "local" / "tmp"
    prefix = f"{rel.ctx.key}."
    try:
        entries = list(directory.iterdir())
    except OSError:
        return
    for entry in entries:
        if entry.name.startswith(prefix):
            try:
                entry.unlink()
            except OSError:
                pass


def _work(rel: Rel) -> dict:
    from ..state.runs import run_require
    from ..state.store import StoreBusy, StoreRefused
    from .jobs import JobTimeout

    run_require(rel.root, rel.run_id)  # run_unknown, run_ended: the store's codes
    if _is_hub(rel):
        return _work_hub(rel)
    approved = approval(rel.root, rel.cycle)
    if not approved.ok:
        return result("", ok=False, error=approved.error)
    # ORCH-644, the release's start (co-final-product-396-C1-1): the by-code
    # set runs before the version is first read — a part later, the version
    # and the tag are memos of the configuration the release came in with.
    # The fresh Rel with its config goes to every part.
    rel = _version_files_by_code(rel)
    for name, work_str in PARTS:
        fn = _resolve(work_str)
        try:
            step = fn(rel)
        except JobTimeout:
            raise  # the job layer answers its own timeout (WR-release-14)
        except _files.ReleaseFileError as exc:
            return result("", ok=False, error=_part_error(name, exc.message),
                          version=_version_memo(rel), tag=_tag_memo(rel))
        except _files.ReleaseError as exc:
            return result("", ok=False, error=_part_error(name, exc.message),
                          version=_version_memo(rel), tag=_tag_memo(rel))
        except (StoreRefused, StoreBusy) as exc:
            code = getattr(exc, "code", "") or "busy"
            return result("", ok=False,
                          error=_part_error(name, f"the store refused ({code}): {exc}"),
                          version=_version_memo(rel), tag=_tag_memo(rel))
        except Exception as exc:  # noqa: BLE001 - one broad except (5.1)
            _traceback(rel, exc)
            return result("", ok=False, error=f"part {name} crashed: {exc!r}",
                          version=_version_memo(rel), tag=_tag_memo(rel))
        if step.done:
            continue
        if step.wait:
            return result("awaiting_merge", ok=True, error="", version=rel.version,
                          tag=_tag_memo(rel))
        if step.error:
            return result("", ok=False, error=_part_error(name, step.error),
                          version=_version_memo(rel), tag=_tag_memo(rel))
    published = rel.closure
    if not (published.get("version") and published.get("tag")):
        # the loop ran out without the last part's write: measured again
        return result("", ok=False, error="the release did not finish",
                      version=_version_memo(rel), tag=_tag_memo(rel))
    return result("published", ok=True, version=rel.version, tag=rel.tag)


def _part_error(name: str, message: str) -> str:
    """A part's failure, named for the part (WR-release-5); the remedy's
    tail, when the message carries one, stays at the end."""
    message = str(message or "")
    if message.startswith(f"part {name} "):
        return message
    marker = "; then run /vsdd-factory:release again"
    if message.endswith(marker):
        return f"part {name}: {message[:-len(marker)]}{marker}"
    return f"part {name}: {message}"


HUB_HOTFIX_LINE = "a hotfix cycle at a hub is not built in this release"


def _is_hub(rel: Rel) -> bool:
    """Whether the release runs at a hub (P4): the project layout."""
    data = getattr(rel.config, "data", rel.config)
    if not isinstance(data, dict):
        return False
    project = data.get("project")
    return isinstance(project, dict) and project.get("layout", "") == "hub"


def hub_members(root, cycle: str) -> list[str]:
    """The members a hub release releases (P4): those with a delivered story
    in the cycle. A member waits on another where one of its delivered
    stories depends on a delivered story of that other member, and members
    that wait on each other, directly or through other members, are one
    ring: the first member in the closures' order whose ring waits on no
    unlaid member outside it is taken, its whole ring is laid at once, in
    the closures' order, and the reading starts again from the front
    (ORCH-1577)."""
    from ..hub import is_hub, names
    from ..state.artifacts import ArtifactError, load_artifact
    from ..state.cycles import closures_list
    from ..config import ConfigError, load
    from ..state.store import root_of
    from . import planlib as PL

    try:
        config = load(Path(root_of(root)) / ".factory" / "factory.toml")
    except (ConfigError, OSError):
        # a configuration that does not load is no hub; the caller's own
        # configuration fault answers loud elsewhere (5.1: no broad except)
        return []
    if not is_hub(config):
        return []
    known = set(names(config))
    order: list[str] = []
    deps: dict[str, list[str]] = {}
    story_members: dict[str, str] = {}
    for closure in closures_list(root_of(root), cycle):
        if str(closure.get("workflow", "")) != "story" or not _delivered(closure):
            continue
        story = str(closure.get("subject", "") or "")
        if not story:
            continue
        try:
            meta = load_artifact(root_of(root), story).frontmatter
        except (ArtifactError, OSError, ValueError):
            continue
        name = str(meta.get("repo", "") or "")
        if name not in known:
            continue
        if name not in deps:
            deps[name] = []
            order.append(name)
        # every delivered story of a member is read for its dependencies,
        # each id mapped to the member its own repo names (ORCH-1577)
        story_members[story] = name
        for dep in PL.depend_ids(dict(meta)):
            deps[name].append(str(dep))
    # The order, stated once (ORCH-1577's ruling): a member waits on another
    # member where one of its delivered stories depends on a delivered story
    # of that other member — a story of the member itself, a story not
    # delivered in the cycle, a story whose ``repo`` names no member and an
    # unknown id are no waiting. Members that wait on each other, directly
    # or through other members, are one ring; a member in no ring is a ring
    # of its own. The first member in the closures' order that is not yet
    # laid and whose ring waits on no unlaid member outside it is taken, its
    # whole ring is laid at once, in the closures' order, and the reading
    # starts again from the front, until every member is laid.
    waiting: dict[str, set[str]] = {}
    for name in order:
        holder: set[str] = set()
        for dep in deps.get(name, []):
            other = story_members.get(dep, "")
            if other and other != name:
                holder.add(other)
        waiting[name] = holder
    reach: dict[str, set[str]] = {}
    for name in order:
        seen: set[str] = set()
        frontier = [name]
        while frontier:
            for nxt in waiting[frontier.pop()]:
                if nxt not in seen:
                    seen.add(nxt)
                    frontier.append(nxt)
        reach[name] = seen
    rings: dict[str, set[str]] = {}
    for name in order:
        ring = {name}
        ring.update(other for other in order
                    if other in reach[name] and name in reach[other])
        rings[name] = ring
    placed: list[str] = []
    laid: set[str] = set()
    # each pass lays at least one ring (the rings' waiting has no cycle of
    # its own), so len(order) passes are enough and the reading ends by its
    # own making (co-final-product-308-r3-C1-3)
    for _ in order:
        for name in order:
            if name in laid:
                continue
            ring = rings[name]
            if any(waiting[m] - ring - laid for m in ring):
                continue
            placed.extend(m for m in order if m in ring)
            laid.update(ring)
            break
    return placed


def _delivered(closure: dict) -> bool:
    """Whether a closure record says the story was delivered (3.4's rule).
    A story the cycle descoped with no recorded merge is not delivered,
    however the descope stands closed (co-final-product-267-C2-2) — the
    guard of ``release_files.stories`` and ``status_survey_build``, word
    for word; a merge that is recorded by its ``merged_sha`` wins."""
    if (closure.get("delivery") or {}).get("merged_sha"):
        return True
    if closure.get("descoped") and not (closure.get("delivery") or {}).get("merged_sha"):
        return False
    return (str(closure.get("state", "")) == "closed"
            or str(closure.get("position", "")) == "delivered")


def _hub_words(members_done: list[tuple[str, str, str]]) -> tuple[str, str]:
    """The top-level words (P3): ``<name>-<value>`` of the released members
    in release order, joined by one space. ``(version, tag)``."""
    version = " ".join(f"{name}-{version}" for name, version, _tag in members_done)
    tag = " ".join(f"{name}-{tag}" for name, _version, tag in members_done)
    return version, tag


def _work_hub(rel: Rel) -> dict:
    """The release at a hub (P4, RESOLUTIONS-hub.md P2 to P4): ``RL.PARTS``
    once a member with a delivered story, in dependency order, its closure
    object ``release.repos.<name>``, its own git and configuration; the top
    level written once, after the last member's ``done``."""
    from dataclasses import replace as _replace
    from ..state import hub as SH
    from ..state.store import StoreBusy, StoreRefused

    members = hub_members(rel.root, rel.cycle)
    if str((rel.cycle_record or {}).get("kind", "") or "") == "hotfix":
        # the limit of commands/release.md: a hotfix cycle at a hub is not
        # built in this release (RH P4) — honest before the members' count
        return result("", ok=False, error=HUB_HOTFIX_LINE)
    if not members:
        # M11's answer names its remedy (WR-hub-deliver-21): the finding
        # stays blocking until a story of the cycle is delivered
        return result("", ok=False,
                      error="no member has a delivered story in this cycle: "
                            "deliver a story of the cycle at a member, then "
                            "run /vsdd-factory:release again")
    member_rels: dict[str, Rel] = {}
    for name in members:
        site = SH.site(rel.root, name)
        member_rels[name] = _replace(rel, repo=site.name, git_dir=str(site.git),
                                     config=site.config, _cache={})
    # before the first member: the refusals before a part, every member (P4)
    for name in members:
        approved = approval(rel.root, rel.cycle, repo=name)
        if not approved.ok:
            return result("", ok=False, error=f"{name}: {approved.error}")
        mrel = member_rels[name]
        if mrel.runs_pr:
            # the single project's refusal of pr mode, per member whose view
            # delivers by pr (WR-hub-deliver-11, RH P4): no page, no release
            try:
                wants_page = bool(mrel.config.get("release", "github_release"))
            except (AttributeError, KeyError, TypeError):
                wants_page = True
            if wants_page:
                return result("", ok=False, error=(
                    f"{name}: release.github_release is true and no release page "
                    "can be published yet: run vsdd config set "
                    "release.github_release false, then /vsdd-factory:release again"))
        try:
            _preflight(mrel)
        except _files.ReleaseFileError as exc:
            return result("", ok=False, error=f"{name}: {exc.message}")
        except _files.ReleaseError as exc:
            return result("", ok=False, error=f"{name}: {exc.message}")
    done: list[tuple[str, str, str]] = []
    for name in members:
        mrel = member_rels[name]
        state_last = ""
        for part_name, work_str in PARTS:
            fn = _resolve(work_str)
            try:
                step = fn(mrel)
            except _files.ReleaseFileError as exc:
                return _hub_failed(done, state_last,
                                   f"{name}: {exc.message}; then run "
                                   "/vsdd-factory:release again")
            except _files.ReleaseError as exc:
                return _hub_failed(done, state_last, f"{name}: {exc.message}")
            except (StoreRefused, StoreBusy) as exc:
                code = getattr(exc, "code", "") or "busy"
                return _hub_failed(done, state_last,
                                   f"{name}: the store refused ({code}): {exc}")
            except Exception as exc:  # noqa: BLE001 - one broad except (5.1)
                _traceback(rel, exc)
                return _hub_failed(done, state_last,
                                   f"{name}: part {part_name} crashed: {exc!r}")
            if step.done:
                state_last = part_name
                continue
            if step.wait:
                return _hub_failed(done, state_last,
                                   f"{name}: {step.error or 'the release waits'}",
                                   awaiting=True)
            if step.error:
                return _hub_failed(done, state_last, f"{name}: {step.error}")
            state_last = part_name
        # the member's done: {version, tag}, written by its last part alone
        # (P3, WR-hub-deliver-19: one writer) — read here for the top level
        member_obj = mrel.release
        done_version = str((member_obj.get("done") or {}).get("version", "")
                           or member_obj.get("version", "") or "")
        done_tag = str((member_obj.get("done") or {}).get("tag", "")
                       or member_obj.get("tag", "") or "")
        done.append((name, done_version, done_tag))
    # all done: the top level, in one write after the last member's done (P3)
    version, tag = _hub_words(done)

    def mutate(record: dict, _version=version, _tag=tag) -> None:
        record.setdefault("release", {}).update({"version": _version, "tag": _tag})
        record["version"] = _version  # the closure's top level, what the close reads
        record["tag"] = _tag

    _update(rel, mutate)
    point("published_keys")
    return result("published", ok=True, version=version, tag=tag)


def _hub_failed(done: list, state_last: str, error: str, *, awaiting: bool = False) -> dict:
    """A member's failure ends the call (P4): ``ok`` false, its line, the
    state its last part done, the top level absent — the words are the done
    members' alone."""
    state = "awaiting_merge" if awaiting else state_last
    version, tag = _hub_words(done)
    return result(state, ok=False, error=error, version=version, tag=tag)


def _traceback(rel: Rel, exc: Exception) -> None:
    import traceback

    from ..delivery.local import log_lines

    try:
        log_lines(Path(rel.ctx.log), "".join(traceback.format_exception(exc)))
    except Exception:  # noqa: BLE001 - a log write never fails the answer
        pass


def _version_memo(rel: Rel) -> str:
    try:
        return rel.version
    except _files.ReleaseError:
        return ""


def _tag_memo(rel: Rel) -> str:
    try:
        return rel.tag
    except _files.ReleaseError:
        return ""


def _resolve(work_str: str):
    import importlib

    module_part, _, name = work_str.partition(":")
    return getattr(importlib.import_module(module_part), name)


# ------------------------------------------------------------------ parts ---
# The table of the job (plan 3.2), one row a part, between the markers other
# units read (ORDER.md 6.1 promise 11; team-delivery is second here).

# >>> release parts
PARTS: tuple[tuple[str, str], ...] = (
    ("commit", "vsdd.gates.release:part_commit"),
    ("release_branch", "vsdd.gates.release:part_release_branch"),
    ("tag", "vsdd.gates.release:part_tag"),
    ("page", "vsdd.gates.release_land:page"),
    ("publish", "vsdd.gates.release:part_publish"),
    ("baseline", "vsdd.gates.release:part_baseline"),
    ("merge_back", "vsdd.gates.release:part_merge_back"),
    ("target", "vsdd.gates.release:part_target"),
    ("published", "vsdd.gates.release:part_published"),
)
# <<< release parts


def _commit_ok(root, approved: str, commit: str, config, version: str) -> bool:
    """D3's check: one parent, ``approved``; the diff from the approved
    commit is not empty and within the release files; each version file
    reads the version."""
    if not commit or len(commit) < 40:
        return False
    try:
        parents = gitrun.git(root, "rev-list", "--parents", "-n", "1", commit).split()
    except gitrun.GitError:
        return False
    if len(parents) != 2 or parents[1] != approved:
        return False
    try:
        changed = [one for one in gitrun.git(
            root, "diff", "--name-only", "-z", "--no-renames", approved, commit
        ).split("\x00") if one.strip()]
    except gitrun.GitError:
        return False
    if not changed:
        return False
    files = set(_files.release_files(config))
    if not files or not set(changed) <= files:
        return False
    for entry in list(config.get("release", "version_files") or ()):
        entry = dict(entry)
        try:
            text = gitrun.git(root, "show", f"{commit}:{entry['path']}")
            if _files.read_version(text, entry) != version:
                return False
        except (gitrun.GitError, _files.ReleaseFileError):
            return False
    return True


def _write_release_files(rel: Rel, tree: Path) -> list[str]:
    """The version files and the change log, written into ``tree``; answers
    the paths touched (D3). Every path is resolved inside the tree first: a
    path through a symbolic link, or one that leaves the tree, is refused
    with M-FILE (5.3, WR-release-18) — the release writes nothing outside
    the project."""
    config = rel.config
    touched: list[str] = []
    for raw in list(config.get("release", "version_files") or ()):
        entry = dict(raw)
        path = _tree_path(tree, str(entry.get("path", "") or ""))
        text = path.read_text(encoding="utf-8") if path.is_file() else ""
        new = _files.write_version(text, entry, rel.version)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(new, encoding="utf-8")
        touched.append(str(entry.get("path")))
    log_path = str(config.get("release", "changelog") or "")
    if log_path:
        path = _tree_path(tree, log_path)
        text = path.read_text(encoding="utf-8") if path.is_file() else ""
        lines = _files.section_lines(rel.root, rel.cycle, repo=rel.repo)
        new = _files.changelog(text, rel.version, rel.day, lines)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(new, encoding="utf-8")
        touched.append(log_path)
    return touched


def _tree_path(tree: Path, path: str) -> Path:
    """The path ``path`` inside the detached ``tree``, refused with M-FILE
    when any name on the way is a symbolic link, or when the resolved path
    leaves the tree (WR-release-18)."""
    _check_relative(path)
    walked = tree
    for part in PurePosixPath(path).parts:
        walked = walked / part
        if walked.is_symlink():
            raise _files.ReleaseFileError(
                path, f"reaches the release only through a symbolic link ({part})")
    real = Path(os.path.realpath(walked))
    inside = Path(os.path.realpath(tree))
    if real != inside and inside not in real.parents:
        raise _files.ReleaseFileError(path, "leaves the project through a symbolic link")
    return tree / path


def _check_relative(path: str) -> None:
    if not path or path.startswith("/") or ".." in Path(path).parts:
        raise _files.ReleaseFileError(path, "is not a relative path inside the project")


def part_commit(rel: Rel) -> Step:
    """The release commit (D3): made in a detached worktree at the approved
    commit, recorded on the tool's own branch ``W``, pushed in ``pr`` mode,
    and named by ``release.commit`` last (5.2's order)."""
    config = rel.config
    tag = rel.tag  # refused before anything is written when the format is bad
    # published is the last part's write, not this part's own first write
    # (5.2, WR-hub-deliver-3): the top level in a single project, the
    # member's done at a hub — either only exists once every part passed.
    if rel.repo:
        done = dict(rel.release.get("done") or {})
        if done.get("version") and done.get("tag"):
            return Step.ok()  # published: the member's done stands
    elif rel.closure.get("version") and rel.closure.get("tag"):
        return Step.ok()  # published: the commit is the closure's own record
    root = rel.git
    work_ref = f"refs/heads/{rel.branch_work}"
    found = ""
    try:
        found = gitrun.git(root, "rev-parse", work_ref).strip()
    except gitrun.GitError:
        found = ""
    if found and _commit_ok(root, rel.A, found, config, rel.version):
        _record_commit(rel, found)
        return Step.ok()
    if found:
        return Step(error=(
            f"{rel.branch_work} holds commits this release did not make: remove it "
            f"(git branch -D {rel.branch_work}); then run /vsdd-factory:release again"))
    recorded = str(rel.release.get("commit", "") or "")
    if recorded and _commit_ok(root, rel.A, recorded, config, rel.version):
        return Step.ok()
    if recorded:
        # a recorded commit that no longer passes is measured again from git
        recorded = ""
    _preflight(rel)
    fields = {"approved": rel.A, "version": rel.version, "tag": tag,
              "branch": rel.branch_work}
    for key, empty in (("landed", []), ("published", []),
                       ("merge_back", ""), ("notes", [])):
        if key not in rel.release:
            fields[key] = empty  # a begun release keeps what it recorded
    _release_fields(rel, fields)
    point("approved")
    commit = _make_commit(rel, root)
    point("committed")
    from ..state.store import git

    git(rel.git, "update-ref", work_ref, commit, "", timeout=_left(rel))
    point("branched")
    if rel.runs_pr:
        from ..delivery import remote as _remote

        remote_name = _remote_name(rel, rel.branch_work)
        # the member's keyword rides only with a member (ORCH-443's rule)
        state, detail = _remote.push(
            rel.ctx, root, remote_name, rel.branch_work, commit, **rel.home_kw)
        if state != _remote.ACCEPTED:
            return Step(error=_remote_refusal(state, detail))
    point("pushed")
    _release_field(rel, "commit", commit)
    point("commit_recorded")
    return Step.ok()


def _left(rel: Rel) -> int:
    """The job's remaining seconds, as the git limit of the calls that can
    be slow under load (WR-release-17): the job context's own ``remaining``
    — ``JobContext`` keeps the deadline privately — never the store's
    10-second default, and never less than 30 seconds."""
    return max(int(rel.ctx.remaining()), 30)


def _remote_refusal(state: str, detail: str) -> str:
    return f"the release branch could not be pushed ({state}): {detail}" \
        "; then run /vsdd-factory:release again"


def _preflight(rel: Rel) -> None:
    """The files and the tag format, checked before anything is written
    (5.1: M-FILE before any part). Each version file is read at the approved
    commit — the faults of the content are answered here, not inside the
    commit part after ``release.approved`` is written (WR-release-4) — and
    no path may pass through a symbolic link or leave the tree
    (WR-release-18). The by-code detection of the version files has run at
    the work's start (ORCH-644, before the version was first read); the
    checks read the configured files as they now stand."""
    _check_relative(str(rel.config.get("release", "changelog")
                        or _default("release", "changelog")))
    for raw in list(rel.config.get("release", "version_files") or ()):
        entry = dict(raw)
        path = str(entry.get("path", "") or "")
        _check_relative(path)
        _check_no_symlink_at(rel.git, rel.A, path)
        try:
            text = gitrun.git(rel.git, "show", f"{rel.A}:{path}")
        except gitrun.GitError as exc:
            raise _files.ReleaseFileError(
                path, f"is not readable at the approved commit: {exc}") from None
        _files.read_version(text, entry)
    for raw in list(rel.config.get("release", "publish") or ()):
        if not str(raw).strip():
            raise _files.ReleaseFileError("release.publish", "holds an empty command")
    log_path = str(rel.config.get("release", "changelog") or "")
    if log_path:
        _check_no_symlink_at(rel.git, rel.A, log_path)
    rel.tag  # the format's own refusal


def _version_files_by_code(rel: Rel) -> Rel:
    """ORCH-644, at the release's start: when no version file is configured,
    the manifest the configuration's own ``[paths].manifests`` names is
    offered by code — the key set into ``factory.toml`` by the toolchain's
    own measured write, and the release reads it from now on. The offer
    runs before the version is first read (the work's head, not a part's:
    the version and the tag are memos of the configuration the release came
    in with), and only while the release is not begun — a recorded version
    stands, whatever the key reads now. On the set, the Rel is built anew
    with the fresh configuration and no carried memo. The candidates are
    read at the approved commit, the ground the release's own checks read.
    Where the answer is not one (a dynamic version, two candidates),
    nothing is set and the why is said once, on the release's own record.
    The set waits before a first release (T4, ORCH-2063): while
    :func:`first_release_waits` holds — no released cycle, no named
    baseline — nothing is set and the note says that the first release's
    version is not taken from a manifest by code. A manifest whose version
    at the approved commit is above the version the release computes is
    left alone, the why said once ((N5)): no file of a person's is written
    down to a lower version by a key they did not set.
    A manifest whose text at the approved commit is no UTF-8 text sets
    nothing (ORCH-2165): the reader refuses it, the why names the path and
    says that alone, and the release publishes as on the base
    (test_the_release_takes_no_manifest_that_is_no_utf8_text). The
    detection's call, the first-release wait and the reads of the manifest
    above stand inside the step's broad except as the set's own work does:
    a fault lands in the job's log and the release goes on untouched
    (ORCH-2166, test_a_detection_fault_is_logged_and_no_gate).
    A member's part keeps the closure and the config it came in with: the
    member is a repository of its own, whose surveys hold its key. The
    by-code side is no release's gate: a refusal or a fault of it leaves
    the release as it stood, the empty key being lawful."""
    if rel.repo:
        return rel
    if str(rel.release.get("version", "") or ""):
        return rel  # begun: the version stands, the parts read it recorded
    if list(rel.config.get("release", "version_files") or ()):
        return rel  # a person's key: the release reads it as it landed
    from ..state import toolchain as _toolchain
    from ..state.detection import version_files as _detect
    from ..state.toolchain import FIRST_RELEASE_WHY

    def at_approved(path: str) -> str:
        try:
            text = gitrun.git(rel.git, "show", f"{rel.A}:{path}")
        except gitrun.GitError as exc:
            # (T6, co-final-product-396-C2-3): the path and git's own text
            # are named by this raise's caller — here the unreadability
            # alone is said, so the note names the path once.
            del exc
            raise OSError("not readable at the approved commit") from None
        try:
            text.encode("utf-8")
        except UnicodeEncodeError as enc:
            # (T1, ORCH-2165): git's answer is decoded leniently and the
            # release's own writer reads the file strictly, so a manifest
            # whose text holds lone surrogates sets nothing: the why says
            # that alone, and the release publishes as on the base
            # (test_the_release_takes_no_manifest_that_is_no_utf8_text).
            del enc
            raise OSError("is no UTF-8 text at the approved commit") from None
        return text

    try:
        manifests = list(rel.config.get("paths", "manifests") or ())
    except (AttributeError, KeyError, TypeError):
        manifests = []
    try:
        candidates, _unused = _detect(rel.root, manifests, reader=at_approved)
        # (T4, ORCH-2063): the by-code set waits before a first release — the
        # first release's version is the release's own.
        if candidates and first_release_waits(rel.root, rel.cycle_record):
            try:
                _note(rel, f"no version file is configured: {FIRST_RELEASE_WHY}")
            except Exception as exc:  # noqa: BLE001 - one broad except (5.1): no gate
                _traceback(rel, exc)
            return rel
        if candidates:
            # (N5): a manifest above the version the release computes is left
            # alone, the why said once — no file of a person's is written down
            # to a lower version by a key they did not set. The yardstick is
            # the release's own version where the by-code set cannot move it
            # (a released cycle's raise, a hotfix's id): where a named
            # baseline alone stands, the set lifts the version the release
            # computes, and no down-write can follow.
            record = dict(rel.cycle_record or {})
            protective = bool(released(rel.root, repo=rel.repo)) or \
                str(record.get("kind", "") or "") == "hotfix"
            if protective:
                try:
                    computed = version_of(rel.root, rel.config, record,
                                          rel.A, repo=rel.repo)
                except _files.ReleaseError:
                    computed = ""
                try:
                    value = _files.read_version(
                        at_approved(candidates[0]["path"]), candidates[0])
                except (OSError, UnicodeDecodeError, ValueError,
                        _files.ReleaseFileError):
                    value = ""
                if value and computed and version_above(value, computed):
                    try:
                        _note(rel, f"no version file is configured: the "
                                   f"manifest's version {value} is above the "
                                   f"version the release computes ({computed}):"
                                   " the file is left alone")
                    except Exception as exc:  # noqa: BLE001 - one broad except (5.1): no gate
                        _traceback(rel, exc)
                    return rel
    except Exception as exc:  # noqa: BLE001 - one broad except (5.1): no gate
        _traceback(rel, exc)
        return rel
    try:
        answer = _toolchain.set_version_files(rel.root, reader=at_approved)
    except Exception as exc:  # noqa: BLE001 - one broad except (5.1): no gate
        _traceback(rel, exc)
        return rel
    if answer.get("state") == "applied":
        from ..config import load as _load_config

        fresh = _load_config(Path(rel.root) / ".factory" / "factory.toml")
        # no carried memo: the version and the tag of the configuration the
        # release came in with never reach the parts
        return replace(rel, config=fresh, _cache={})
    why = str(answer.get("why", "") or "")
    if why:
        try:
            _note(rel, f"no version file is configured: {why}")
        except Exception as exc:  # noqa: BLE001 - one broad except (5.1): no gate
            _traceback(rel, exc)
    return rel


def _check_no_symlink_at(root, at: str, path: str) -> None:
    """Whether ``path`` at the commit ``at`` crosses a symbolic link or a
    non-regular entry: every name on the way is looked up with
    ``git ls-tree`` (WR-release-18). A path that is not there at all passes;
    it is created in the release commit."""
    if not path:
        return
    walked = ""
    for part in PurePosixPath(path).parts:
        walked = f"{walked}/{part}" if walked else part
        try:
            line = gitrun.git(root, "ls-tree", at, walked).strip()
        except gitrun.GitError:
            return  # nothing at this name: nothing to refuse
        if not line:
            return
        mode = line.split()[0]
        if mode == "040000":
            continue  # a tree: walked on
        if mode == "120000":
            raise _files.ReleaseFileError(
                path, f"reaches the release only through a symbolic link ({walked})")
        if mode not in ("100644", "100755"):
            raise _files.ReleaseFileError(
                path, f"meets a non-regular file at {walked} ({mode})")
        break  # a regular file before the path's end: the leaf's business


def _release_fields(rel: Rel, fields: dict) -> None:
    def mutate(record: dict) -> None:
        _obj_of(record, rel.repo).update(fields)

    _update(rel, mutate)


def _make_commit(rel: Rel, root: Path) -> str:
    from ..delivery.local import hook_git
    from ..state import worktrees

    # the tree lives under the project's own .worktrees (D17); the git is
    # the member's at a hub (D6): detached resolves it from ``repo``
    with worktrees.detached(rel.root, rel.A, f"release-{rel.ctx.key}",
                            repo=rel.repo) as tree:
        touched = _write_release_files(rel, tree)
        code, line = hook_git(rel.ctx, tree, "add", "--", *touched)
        if code != 0:
            raise _files.ReleaseError(f"the release files could not be staged: {line}; "
                                      "fix the commit hook; then run "
                                      "/vsdd-factory:release again")
        message = tree / ".factory-release-message"
        message.write_text(f"Release {rel.version}\n", encoding="utf-8")
        code, line = hook_git(rel.ctx, tree, "commit", "-F", str(message))
        if code != 0:
            raise _files.ReleaseError(
                "the release commit was refused: "
                f"{line}; log: {Path(rel.ctx.log).name}; fix what the hook reports; "
                "then run /vsdd-factory:release again"
            )
        commit = gitrun.git(tree, "rev-parse", "HEAD").strip()
    if not _commit_ok(rel.git, rel.A, commit, rel.config, rel.version):
        # a commit hook changed another file (5.1): W is not made
        raise _files.ReleaseError(
            f"{rel.branch_work} holds commits this release did not make: the commit "
            "hook changed files outside the release files"
            "; then run /vsdd-factory:release again"
        )
    return commit


def _record_commit(rel: Rel, commit: str) -> None:
    """Adopt ``W`` (D3): the closure's commit key follows the branch."""
    if str(rel.release.get("commit", "") or "") != commit:
        _release_field(rel, "commit", commit)


def part_release_branch(rel: Rel) -> Step:
    """The release branch (D6): moved to the release commit, created when
    absent, or left on a hotfix of an older line, with a note. When the
    release branch IS the target branch, the part is done and the move is
    `target`'s (D5: the target is last; WR-release-7)."""
    branch = rel.branch_release
    from ..state.worktrees import is_ancestor, target_of

    target_branch, _head = target_of(rel.git, rel.config, rel.cycle_record)
    head = branch_head(rel, branch)
    release_commit = rel_R(rel)
    if not release_commit:
        return Step(error="the release commit is not known; run the release again")
    if rel.hotfix and head and not is_ancestor(rel.git, head, release_commit):
        _note(rel, f"the release branch {branch} is no ancestor of the release "
                   f"{rel.version}: it is left")
        return Step.ok()
    if branch == target_branch:
        return Step.ok()  # the shared branch is moved by part_target (D5)
    if head and (head == release_commit or is_ancestor(rel.git, release_commit, head)):
        return Step.ok()
    landing = land(rel, branch, title=f"Release {rel.version} into {branch}",
                   create=True)
    return _landing_step(rel, branch, landing)


def rel_R(rel: Rel) -> str:
    """The release commit: the branch ``W`` names, else ``release.commit``."""
    found = _branch_head(rel.git, rel.branch_work)
    if found:
        return found
    return str(rel.release.get("commit", "") or "")


def _branch_head(root, branch: str) -> str:
    try:
        return gitrun.git(root, "rev-parse", f"refs/heads/{branch}").strip()
    except gitrun.GitError:
        return ""


def branch_head(rel: Rel, branch: str) -> str:
    """Where a landing branch's head is measured (WR-release-1): the local
    ref in local mode; the branch's remote head — fetched, so its commits
    are measurable — in ``pr`` mode, where nothing of the parts judges the
    local branch's stale position. A branch the remote does not hold
    measures as absent."""
    if not rel.runs_pr:
        return _branch_head(rel.git, branch)
    remote_name = _remote_name(rel, branch)
    if not remote_name:
        return ""
    try:
        from ..delivery import remote as _remote

        # the fetch runs in the member's home, only with a member
        # (ORCH-505; the keyword rides only with a member, ORCH-443's rule)
        return _remote.fetch(rel.ctx, remote_name, branch, **rel.home_kw)
    except Exception:  # noqa: BLE001 - a branch absent on the remote is absent
        return ""


def _landing_step(rel: Rel, branch: str, landing) -> Step:
    """A landing's answer as a part's step (WR-release-6): a conflict on the
    release branch or the target is an error of M-CONFLICT — the wait
    belongs to ``merge_back`` alone."""
    if landing.state == "landed":
        return Step.ok()
    return Step(error=landing.error)


def part_tag(rel: Rel) -> Step:
    """The tag (D9): annotated at the release commit; pushed in ``pr``
    mode; never moved (5.3)."""
    root = rel.git
    tag_ref = f"refs/tags/{rel.tag}"
    here = ""
    try:
        here = gitrun.git(root, "rev-parse", f"{tag_ref}^{{commit}}").strip()
    except gitrun.GitError:
        here = ""
    release_commit = rel_R(rel)
    if not release_commit:
        return Step(error="the release commit is not known; run the release again")
    if here and here != release_commit:
        return Step(error=(
            f"tag {rel.tag} is at {here[:12]}, not at the release commit "
            f"{release_commit[:12]}: remove it (git tag -d {rel.tag}) if it is no "
            "release; then run /vsdd-factory:release again"))
    if not here:
        from ..delivery.local import hook_git

        code, line = hook_git(rel.ctx, root, "tag", "-a", "-m",
                              f"Release {rel.version}", rel.tag, release_commit)
        if code != 0:
            return Step(error=f"the tag could not be made: {line}"
                              "; then run /vsdd-factory:release again")
        point("tagged")
    if rel.runs_pr:
        remote_name = _remote_name(rel, rel.branch_release)
        at = _remote_tag(root, remote_name, rel.tag)
        if at and at != release_commit:
            return Step(error=(
                f"tag {rel.tag} is at {at[:12]} on {remote_name}, not at the release "
                f"commit {release_commit[:12]}: remove it there if it is no release"
                "; then run /vsdd-factory:release again"))
        if not at:
            from ..state.store import git

            git(root, "push", remote_name, f"refs/tags/{rel.tag}:refs/tags/{rel.tag}",
                timeout=_left(rel))
            at = _remote_tag(root, remote_name, rel.tag)
            if at != release_commit:
                return Step(error=f"the tag could not be pushed to {remote_name}"
                                  "; then run /vsdd-factory:release again")
        point("tag_pushed")
    return Step.ok()


def _remote_tag(root, remote_name: str, tag: str) -> str:
    """The commit the tag peels to on the remote: the first field of the
    peeled ``ls-remote`` line (F4), the object id — not the ref name
    (WR-release-1). Absent: ``""``."""
    try:
        out = gitrun.git(root, "ls-remote", remote_name, f"refs/tags/{tag}^{{}}")
    except gitrun.GitError:
        return ""
    lines = [one.split()[0] for one in out.splitlines() if one.strip()]
    return lines[0] if lines else ""


def _remote_head(root, remote_name: str, branch: str) -> str:
    """The remote's head of one branch, by ``ls-remote --heads`` — a read
    that answers ``""``, never an error, when the remote lacks the branch
    (WR-release-1)."""
    try:
        out = gitrun.git(root, "ls-remote", "--heads", remote_name,
                         f"refs/heads/{branch}")
    except gitrun.GitError:
        return ""
    lines = [one.split()[0] for one in out.splitlines() if one.strip()]
    return lines[0] if lines else ""


def part_publish(rel: Rel) -> Step:
    """The publish commands (D10): each in order in a detached tree at the
    release commit, recorded after exit 0; a kill between the two runs it
    again (REL-4)."""
    commands = [str(one) for one in (rel.config.get("release", "publish") or ())]
    if not commands:
        return Step.ok()
    recorded = {(one[0] if isinstance(one, (list, tuple)) else str(one))
                for one in (rel.release.get("published") or ())}
    todo = [one for one in commands if one not in recorded]
    if not todo:
        return Step.ok()
    from ..state import worktrees

    root = rel.root
    with worktrees.detached(root, rel_R(rel), f"publish-{rel.ctx.key}",
                            repo=rel.repo) as tree:
        done = set(recorded)
        for number, command in enumerate(commands, 1):
            if command in done:
                continue
            output = Path(rel.ctx.root) / ".factory" / "local" / "tmp" \
                / f"{rel.ctx.key}.publish.{number}.out"
            outcome = rel.ctx.run(command, cwd=Path(tree), output=output)
            text = _output_tail(output)
            if outcome.returncode != 0:
                log = rel.ctx.log
                return Step(error=(
                    f"publish command {number} failed (exit {outcome.returncode}): "
                    f"{text}; log: {log}; then run /vsdd-factory:release again"))
            point("publish_ran")

            def mutate(record, _place=command, _text=text):
                obj = _obj_of(record, rel.repo)
                published = [list(one) for one in (obj.get("published") or ())]
                published.append([_place, _text])
                obj["published"] = published

            _update(rel, mutate)
            point("publish_recorded")
            done.add(command)
    return Step.ok()


def _output_tail(output: Path) -> str:
    try:
        text = output.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    lines = [one for one in text.splitlines() if one.strip()]
    return (lines[-1] if lines else "")[:_PUBLISH_TEXT]


def part_baseline(rel: Rel) -> Step:
    """The standing release baseline (D8): created at the release commit and
    replaced through the specification's approval; an older line leaves the
    record, with one note."""
    from . import baseline as bl

    record = None
    try:
        record = bl.read(rel.root, "release", repo=rel.repo)
    except bl.BaselineError as exc:
        return Step(error=f"the release baseline cannot be read: {exc}"
                          "; then run /vsdd-factory:release again")
    release_commit = rel_R(rel)
    if record is not None and record.head == release_commit:
        return Step.ok()
    higher = [(version, cid) for version, cid in released(rel.root, repo=rel.repo)
              if _key_of(version) > _key_of(rel.version)]
    if higher:
        tag = record.release_tag if record is not None else ""
        _note(rel, f"the release {rel.version} is of an older line than the standing "
                   f"baseline {tag or 'without a tag'}: the record is left")
        return Step.ok()
    from ..state.catalogue import entries as catalogue_entries
    from ..state.store import StoreRefused

    contracts = [entry.id for entry in catalogue_entries(rel.root, "contract")]
    try:
        bl.create(rel.root, "release", head=release_commit, release_tag=rel.tag,
                  contracts=contracts, replace=True, repo=rel.repo)
    except StoreRefused as exc:
        return Step(error=f"the baseline record was refused: {exc.code}: {exc}"
                          "; then run /vsdd-factory:release again")
    return Step.ok()


def _key_of(version: str) -> tuple:
    text = str(version or "").strip()
    if text[:1] in ("v", "V"):
        text = text[1:]
    try:
        return tuple(int(one) for one in text.split("."))
    except ValueError:
        return ()


def part_merge_back(rel: Rel) -> Step:
    """The merge back of a hotfix (D7): the integration branch lands the
    release; a conflict opens ``merge.back@<c>`` and waits; ``reject`` ends
    the part."""
    if not rel.hotfix:
        return Step.ok()
    from ..state.decisions import decision_read

    branch = rel.branch_integration
    head = branch_head(rel, branch)
    from ..state.worktrees import is_ancestor

    if head and (head == rel_R(rel) or is_ancestor(rel.git, rel_R(rel), head)):
        if str(rel.release.get("merge_back", "") or "") != "landed":
            _release_field(rel, "merge_back", "landed")
        return Step.ok()
    qualified = f"merge.back@{rel.cycle}"
    from ..state.store import StoreRefused

    try:
        stored = decision_read(rel.root, qualified) or {}
    except StoreRefused:
        stored = {}
    status = str(stored.get("status", "") or "")
    if status == "rejected":
        _release_field(rel, "merge_back", "rejected")
        return Step.ok()
    landing = land(rel, branch, title=f"Release {rel.version} into {branch}")
    if landing.state == "landed":
        _release_field(rel, "merge_back", "landed")
        return Step.ok()
    if landing.state == "refused":
        return Step(error=landing.error)
    # a conflict: the decision, then the wait (D7). With no decision, or one
    # settled ``approved`` (try again), the part opens it; one already open
    # waits without a second opening
    if status in ("", "approved"):
        _open_merge_back(rel)
    return Step(done=False, wait=(
        f"release {rel.version} does not merge into {branch}: the decision "
        f"{qualified} holds the question; then run /vsdd-factory:release again"))


def _open_merge_back(rel: Rel) -> None:
    from ..state.surveys.packet import open_unit_decision

    open_unit_decision(
        rel.root, cycle=rel.cycle, kind="merge", unit="back",
        detail={"summary": f"release {rel.version} does not merge into "
                           f"{rel.branch_integration}",
                "reason": "the release commit conflicts with the integration branch"},
        run=rel.run_id,
    )


def part_target(rel: Rel) -> Step:
    """The target branch, last of the moves (D5): its move is what stales
    the decision, so every part that can fail comes first."""
    from ..state.worktrees import is_ancestor, target_of

    branch, _head = target_of(rel.git, rel.config, rel.cycle_record)
    head = branch_head(rel, branch)
    release_commit = rel_R(rel)
    if not release_commit:
        return Step(error="the release commit is not known; run the release again")
    if head and (head == release_commit or is_ancestor(rel.git, release_commit, head)):
        return Step.ok()
    landing = land(rel, branch, title=f"Release {rel.version} into {branch}")
    return _landing_step(rel, branch, landing)


def part_published(rel: Rel) -> Step:
    '''The close (5.3): the release object's ``version`` and ``tag`` — the
    member's ``done`` at a hub, the top level in a single project — then the
    tool's own branch is removed from the checkout, when the target holds
    the release. The ``done`` key rides with the two in both layouts, one
    form of the write: a single project's ``release`` table holds ``done``
    too (ORCH-786, ratified). The removal is measured on every call of the
    part (5.2: a kill between the keys' write and the removal leaves ``W``,
    and the next run removes it), so the keys do not skip it.'''
    if rel.repo:
        done = dict(rel.release.get("done") or {})
        written = bool(done.get("version") and done.get("tag"))
    else:
        written = bool(rel.closure.get("version") and rel.closure.get("tag"))
    if not written:
        def mutate(record, _version=rel.version, _tag=rel.tag):
            obj = _obj_of(record, rel.repo)
            obj.update({"version": _version, "tag": _tag,
                        "done": {"version": _version, "tag": _tag}})
            if not rel.repo:  # the closure's top level, what the close reads (P3)
                record["version"] = _version
                record["tag"] = _tag

        _update(rel, mutate)
        point("published_keys")
    from ..state.worktrees import is_ancestor
    branch, _head = _target_of_safe(rel)
    target_head = branch_head(rel, branch) if branch else ""
    release_commit = rel_R(rel)
    if target_head and is_ancestor(rel.git, release_commit, target_head):
        from ..state.store import StoreRefused, git

        try:
            git(rel.git, "update-ref", "-d", f"refs/heads/{rel.branch_work}",
                release_commit, timeout=_left(rel))
            point("work_dropped")
        except (gitrun.GitError, StoreRefused):
            pass  # a branch already gone is fine; the release stands
    return Step.ok()


def _target_of_safe(rel: Rel):
    from ..state.worktrees import target_of

    try:
        return target_of(rel.git, rel.config, rel.cycle_record)
    except Exception:  # noqa: BLE001 - the close does not hinge on the target
        return "", ""


# ---------------------------------------------------------------- landing ---
# The local and pr landings live in release_land (RD); the parts call it
# through the one name below, so the plan's ``land(rel, ...)`` stays the one
# door.


def land(rel: Rel, branch: str, *, title: str, create: bool = False):
    from . import release_land

    return release_land.land(rel, branch, title=title, create=create)


def _remote_name(rel: Rel, branch: str) -> str:
    from ..delivery.pr import chosen_remote_name

    if rel.repo:
        # the remote of a member's branch is read in the member (ORCH-505):
        # the site is built from the hub's root, and the helper's git read
        # runs at the site's member directory
        from ..state import hub as SH

        home = SH.site(rel.root, rel.repo)
    else:
        home = None
    return chosen_remote_name(rel.root, branch, home=home)


# the release_files module, imported late so the module's own names stand first
from . import release_files as _files  # noqa: E402

"""The combine: what arrived, what stands, what is set aside (T-INCOMING,
T-COMBINE; plan team-sync 3.4).

One listing — :func:`changed_between`, the tool's one path listing with
rename detection off and every path whole (the listing rule of
team-checks) — the report of what arrived (:func:`incoming`), the per-path
decision (:func:`decide`, before any tree is built) and the combined
commit (:func:`build`, a temporary index and ``commit-tree``, the mount
untouched; fact 5). Records are never merged, only chosen; text a person
or agent wrote is merged one file at a time with ``git merge-file``, whose
exit is its count of conflicts (fact 6). Classes are read through
``hooks.paths`` and the shipped classes table — one classifier, no second
reading of ``classes.toml`` (finding WR-team-sync-1); a held link is
classed by the place it stands at, never through its resolved form
(finding ORCH-1034).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from .gitrun import GitError, git
from .store import root_of

__all__: list[str] = []


def changed_between(repo, old: str, new: str) -> list[tuple[str, str]]:
    """The paths that differ between two commits, each path its own entry:
    ``git diff-tree -r --no-renames --name-status -z`` (fact 6). Answers
    ``(status, path)`` pairs. Renames are never detected, so a claim
    released and another taken arrive as one ``D`` and one ``A``, never a
    rename line, and with ``-z`` a path with a space and a non-ASCII
    letter comes back whole."""
    raw = git(root_of(repo), "diff-tree", "-r", "--no-renames", "--name-status", "-z", old, new)
    return _pairs(raw)


def _pairs(raw: str) -> list[tuple[str, str]]:
    """The ``(status, path)`` pairs of a ``--name-status -z`` listing."""
    parts = raw.split("\0")
    out: list[tuple[str, str]] = []
    index = 0
    while index < len(parts):
        status = parts[index]
        index += 1
        if not status:
            continue
        path = parts[index] if index < len(parts) else ""
        index += 1
        if status in ("C", "R") and index < len(parts):
            index += 1  # the paired path of a copy, were git to report one
        if path:
            out.append((status, path))
    return out


#: The trailers a flush writes (commits._message). A commit that changes a
#: code-written record and carries none of them was made outside the
#: factory (T-INCOMING, 5.4 item 1).
FACTORY_TRAILER_KEYS = ("Run", "Code-Head", "Clone", "Plugin")

_CONFLICT_MARKER = b"<<<<<<<"


class CombineFault(Exception):
    """A three-way merge that faulted — ``git merge-file``'s exit 255 —
    rather than a merge with conflicts (plan 5.1: a fault is ``failed``
    with nothing moved, never a diverged answer)."""


# --------------------------------------------------------- classification ---

def _classifier(root):
    """The one classifier of a path, from ``hooks.paths`` (the home
    ``registers`` and ``catalogue`` read); answers a function from a
    state-relative path to its class names, memoised. A state path is
    classed by the place it stands at (finding ORCH-1034): the entry is
    anchored under the resolved root, the mount is asked with ``lstat``
    for every component of the path below ``.factory``, and where the
    mount holds a link -- at the leaf or at an ancestor folder -- the
    place's own literal classes are answered. The link's resolved form is
    never asked, whose target must not choose the class of what arrives
    for a place of the state tree, and a root spelled through a symlinked
    folder classes the same places as its resolved spelling."""
    import os
    import stat

    from ..hooks.paths import _classify, classes_of
    from ..hooks.policy import tables
    from ..project import Project

    base = Path(os.path.realpath(root_of(root)))
    project = Project(root=base, state_dir=base / ".factory", worktree=None)
    memo: dict[str, tuple[str, ...]] = {}

    def holds_a_link(entry: Path, rel: str) -> bool:
        """Whether the mount holds a link at the entry or at any ancestor of
        it below ``.factory``: every component is asked with ``lstat``
        (ORCH-1034 -- a link at an ancestor folder stands between the root
        and the leaf, and the leaf's own mode does not name it)."""
        walked = base / ".factory"
        for part in (part for part in rel.split("/") if part):
            walked = walked / part
            try:
                if stat.S_ISLNK(os.lstat(walked).st_mode):
                    return True
            except OSError:
                return False  # no mount entry there: nothing is held
        return False

    def classify(rel: str) -> tuple[str, ...]:
        rel = rel[len(".factory/"):] if rel.startswith(".factory/") else rel
        entry = base / ".factory" / rel
        if rel not in memo and holds_a_link(entry, rel):
            # ORCH-1034: the place's own classes, the one literal form
            # anchored under the resolved root; the resolved form is never
            # asked, and the link's target never chooses the class of what
            # arrives for a place of the state tree.
            tables()
            found = _classify(entry, project, None, "")
            memo[rel] = tuple(name for name in found if isinstance(name, str))
            return memo[rel]
        if rel not in memo:
            # An unreadable class table is no "no class": the error reaches
            # the local step, whose step answers failed with nothing moved
            # (plan 5.1; finding WR-team-sync-18: the old catch merged every
            # path as text when the table could not be read).
            found = classes_of(base / ".factory" / rel, project)
            memo[rel] = tuple(name for name in found if isinstance(name, str))
        return memo[rel]

    return classify


def class_write_mode(root, rel: str) -> str:
    """The write mode of the path's first class: ``code`` only when a
    class ``hooks.paths.classes_of`` names for the path carries
    ``write = "code"`` in the shipped classes table (finding
    WR-team-sync-1: the reading went through a module that does not
    exist). Anything else, and a path with no class, is ``tools``."""
    from ..policy import load

    table = load("classes")
    for name in _classifier(root)(rel):
        row = table.get(name)
        if isinstance(row, dict) and "write" in row:
            return str(row["write"])
    return "tools"


def _must_parse(root, path: str) -> bool:
    """Whether a merged result of ``path`` must parse as a record: the
    flush's own check — the row of :func:`commits.record_kinds` that
    claims the file says whether it parses (finding WR-team-sync-1: only
    record classes are judged as JSON, never every merged text)."""
    from .commits import record_kinds

    for row in record_kinds():
        try:
            if row["claim"](path):
                return bool(row["parse"])
        except Exception:
            continue
    return False


# --------------------------------------------------------------- incoming ---

def _log_records(root, span: str) -> list[dict]:
    """One record per commit of ``span`` (finding WR-team-sync-8: the old
    split was on the field separator, so the map's keys were trailer
    lines): ``git log -z`` with ``%x02`` field separators, the commit's
    own paths read straight out of the ``--name-only`` listing."""
    try:
        raw = git(
            root, "log", "-z", "--no-renames", "--name-only",
            "--format=%x02%H%x02%an%x02%(trailers:only=true,unfold=false)",
            span,
        )
    except GitError:
        return []
    out: list[dict] = []
    for segment in raw.split("\0"):
        if not segment.strip():
            continue
        if segment.startswith("\x02"):
            parts = segment.split("\x02")
            out.append(
                {
                    "commit": parts[1].strip() if len(parts) > 1 else "",
                    "author": parts[2].strip() if len(parts) > 2 else "",
                    "trailers": [
                        line.strip()
                        for line in (parts[3] if len(parts) > 3 else "").splitlines()
                        if line.strip()
                    ],
                    "paths": [],
                }
            )
        elif out:
            # Only the newline that separates the header from the first
            # path goes; a path may genuinely begin with a space, and the
            # old strip() ate that (finding WR-team-sync-8: ' lead.txt'
            # was read as 'lead.txt').
            out[-1]["paths"].append(segment[1:] if segment.startswith("\n") else segment)
    return out


def _trailer_keys(record: dict) -> set[str]:
    return {line.split(":", 1)[0].strip() for line in record["trailers"] if ":" in line}


def _trailer_value(record: dict, key: str) -> str:
    for line in record["trailers"]:
        name, _, value = line.partition(":")
        if name.strip() == key:
            return value.strip()
    return ""


def incoming(root, base: str, head: str, judged: list[dict]) -> list[dict]:
    """What arrived, reported (T-INCOMING): each arriving commit that
    changes a code-written record with none of the trailers a flush
    writes is ``outside_factory``; each fetched record that fails the
    check a flush makes is ``fails_check`` — ``judged`` is the caller's
    list of ``{"path", "commit", "problems"}`` from checking the tree that
    arrived, once; a commit that tracks a path under ``local/`` is
    ``local_path``; a commit whose ``Plugin:`` trailer names a version
    newer than this clone's is ``newer_plugin``, naming both versions.
    Classes are the one classifier's; nothing here writes a file (D4)."""
    root = root_of(root)
    reports: list[dict] = []
    span = f"{base}..{head}" if base else head
    records = _log_records(root, span)
    by_commit = {record["commit"]: record for record in records}
    for problem in judged:
        commit = str(problem.get("commit", ""))
        reports.append(
            {
                "kind": "fails_check",
                "path": str(problem.get("path", "")),
                "commit": commit,
                "author": by_commit.get(commit, {}).get("author", ""),
                "detail": "; ".join(problem.get("problems", ())),
            }
        )
    outside = local_path_report = newer = None
    for record in records:
        keys = _trailer_keys(record)
        paths = record["paths"]
        if outside is None:
            code_changed = [
                path for path in paths
                if class_write_mode(root, path) == "code"
            ]
            if code_changed and not (keys & set(FACTORY_TRAILER_KEYS)):
                outside = {
                    "kind": "outside_factory",
                    "path": code_changed[0],
                    "commit": record["commit"],
                    "author": record["author"],
                    "detail": "a code-written record changed with none of the trailers a flush writes",
                }
        if local_path_report is None:
            under_local = [
                path for path in paths
                if path == "local" or path.startswith("local/")
            ]
            if under_local:
                local_path_report = {
                    "kind": "local_path",
                    "path": under_local[0],
                    "commit": record["commit"],
                    "author": record["author"],
                    "detail": "a path under .factory/local/ arrived from another clone",
                }
        if newer is None:
            theirs = _trailer_value(record, "Plugin")
            if theirs and _newer_than_ours(theirs):
                newer = {
                    "kind": "newer_plugin",
                    "path": "",
                    "commit": record["commit"],
                    "author": record["author"],
                    "version": theirs,
                    "detail": f"a commit was written by plugin {theirs}, newer than this clone's",
                }
    for report in (outside, local_path_report, newer):
        if report is not None:
            reports.append(report)
    return reports


def _newer_than_ours(version: str) -> bool:
    """Whether ``version`` is newer than this plugin's own (T-INCOMING's
    ``newer_plugin`` report); a version that does not parse is never one."""
    from .preflight import plugin_version, version_key

    mine = plugin_version()
    theirs_key, mine_key = version_key(version), version_key(mine) if mine else None
    if theirs_key is None:
        return False
    return mine_key is None or theirs_key > mine_key


# ------------------------------------------------------------------ plan ----

@dataclass
class Plan:
    """The per-path decision (T-COMBINE), made before any tree is built.

    ``take`` are the paths the fetched tree already holds right; ``stage``
    maps a path to the blob id whose content the combined commit takes;
    ``removals`` are the paths this clone deleted that the combined tree
    drops (``remove(path)`` adds one — N1's method); ``aside`` carries
    this clone's set-aside versions; ``conflicts`` are the ``diverged``
    details. Empty ``conflicts`` means a tree can be built.

    The spans the claims row reads (N1, wave-4/ORDER.md 6.4): ``full``
    whether the sync's flush was a full one, ``base`` the merge base the
    combine decided over, ``ours`` the mount's head, ``theirs`` the fetched
    head, and ``lost`` the claim losses the sync's result returns."""

    take: list[str] = field(default_factory=list)
    stage: dict[str, str] = field(default_factory=dict)
    removals: list[str] = field(default_factory=list)
    aside: list[dict] = field(default_factory=list)
    conflicts: list[dict] = field(default_factory=list)
    full: bool = False
    base: str = ""
    ours: str = ""
    theirs: str = ""
    lost: list = field(default_factory=list)
    root: object = None

    def remove(self, path: str) -> None:
        """One more path the combined tree drops (N1), recorded once."""
        path = str(path)
        if path not in self.removals:
            self.removals.append(path)

    def set_aside(self, path: str, reason: str, theirs_by: str) -> None:
        """One more path set aside, with its reason and who holds the
        remote's version (N1). The remote's version stands: the path's
        staged or taken copy yields, and the entry keeps its reason
        (finding WR-team-claims-3)."""
        path = str(path)
        if any(entry.get("path") == path for entry in self.aside):
            return
        self.aside.append({"path": path, "reason": str(reason),
                           "who": str(theirs_by)})
        self.stage.pop(f"ours:{path}", None)
        self.stage.pop(path, None)
        if path not in self.take and path not in self.removals:
            self.take.append(path)

    def add(self, path: str, data) -> None:
        """One more path the combined commit takes with the content
        ``data`` (N1): hashed whole, so the exact bytes land."""
        base = root_of(self.root) if self.root is not None else self.root
        if isinstance(data, bytes):
            blob = _hash_bytes(base, data)
        else:
            blob = _hash_text(base, str(data))
        self.stage[str(path)] = blob


def _blob(root, commit: str, path: str) -> str | None:
    """The blob id of ``path`` at ``commit``; ``None`` when it is not there."""
    try:
        return git(root, "rev-parse", "--verify", "--quiet", f"{commit}:{path}", check=False) or None
    except GitError:
        return None


def _hash_text(root, text: str) -> str:
    return git(root, "hash-object", "-w", "--stdin", input=text)


def _hash_bytes(root, data: bytes) -> str:
    """Hash exact bytes into the object store — no text round trip, so a
    merged result keeps its final newline and every non-UTF-8 byte
    (finding WR-team-sync-C1-4)."""
    from .gitrun import git_bytes

    return git_bytes(root, "hash-object", "-w", "--stdin", input=data).decode("ascii").strip()


def _record_parses(text: str) -> bool:
    try:
        parsed = json.loads(text)
    except (ValueError, TypeError):
        return False
    return isinstance(parsed, (dict, list))


def _config_load_problem(text: str) -> str:
    """The flush's own check of ``factory.toml``, called and never copied
    (state/commits.py's flush loads the file through
    :func:`vsdd.config.load`, whose parser is :func:`vsdd.config.loads`;
    its ConfigError is the flush's 'factory.toml does not load'): the
    reason ``text`` does not load, ``""`` when it loads (T-COMBINE;
    finding ORCH-815: the merged configuration was staged unchecked and
    pushed, and no clone could load what arrived)."""
    from ..config import ConfigError, loads

    try:
        loads(text)
    except (ConfigError, ValueError, TypeError) as exc:
        return str(exc)
    return ""


#: The one configuration file the flush judges by loading it: its merged
#: text is judged before it is staged (T-COMBINE, ORCH-815).
CONFIG_BASENAME = "factory.toml"


def decide(
    root,
    ours_paths: list[tuple[str, str]],
    theirs_paths: list[tuple[str, str]],
    *,
    ours_head: str,
    theirs_head: str,
    base: str,
) -> Plan:
    """Decide every path from the two listings before any tree is built
    (T-COMBINE). A path only one side changed is taken from that side. A
    path both sides changed, in a class whose write mode is ``code``: the
    remote's version stands whole and this clone's is set aside — two
    openings of one decision and two closures of a unit nobody claims end
    this way. ``notes.json`` has a rule of its own: the remote's notes
    followed by those this clone added since the base, no note set aside.
    Any other class: a three-way merge of that one file with ``git
    merge-file``; a conflict, a removal against a change, one path added
    on both sides with different content, or a merged record that does not
    parse is ``diverged`` (``conflicts``), and nothing is built. A merged
    ``factory.toml`` is judged by the flush's own check — the loader of
    :func:`vsdd.config.loads` — and one that does not load is ``diverged``
    too (T-COMBINE; finding ORCH-815). A path deleted on both sides, and
    paths both sides changed to the same content, take no merge (finding
    WR-team-sync-1)."""
    plan = Plan()
    plan.root = root
    plan.base = str(base or "")
    plan.ours = str(ours_head or "")
    plan.theirs = str(theirs_head or "")
    ours = {path: status for status, path in ours_paths}
    theirs = {path: status for status, path in theirs_paths}
    for path in sorted(set(ours) | set(theirs)):
        in_ours, in_theirs = path in ours, path in theirs
        if in_ours and in_theirs:
            ours_blob, theirs_blob = _blob(root, ours_head, path), _blob(root, theirs_head, path)
            if ours[path] == "D" and theirs[path] == "D":
                continue  # deleted on both sides: the fetched tree already lacks it
            if ours_blob == theirs_blob:
                continue  # both sides hold the same version
            if path == "notes.json":
                merged = _merge_notes(root, base, ours_head, theirs_head)
                if merged is None:
                    plan.conflicts.append({"path": path, "reason": "merge_failed"})
                    continue
                plan.stage[path] = _hash_bytes(root, merged.encode("utf-8"))
                continue
            if class_write_mode(root, path) == "code":
                if ours_blob is not None:
                    plan.aside.append(
                        {"path": path, "commit": ours_head, "who": "the remote's"}
                    )
                if theirs_blob is None:
                    plan.remove(path)
                else:
                    plan.take.append(path)
                continue
            merged = _merge_one_file(root, base, ours_head, theirs_head, path)
            if merged is None:
                plan.conflicts.append({"path": path, "reason": "merge_conflict"})
                continue
            if _must_parse(root, path) and not _record_parses(merged):
                plan.conflicts.append({"path": path, "reason": "merged_record_does_not_parse"})
                continue
            if path == CONFIG_BASENAME and _config_load_problem(merged):
                # The flush's own check, before the merged text is staged
                # (T-COMBINE: 'a result that fails the check a flush makes,
                # is diverged'; ORCH-815: the combined configuration was
                # pushed unchecked and no clone could load it).
                plan.conflicts.append(
                    {"path": path, "reason": "merged_factory_toml_does_not_load"}
                )
                continue
            plan.stage[path] = _hash_bytes(root, merged.encode("utf-8", "surrogateescape"))
            continue
        if in_theirs:
            plan.take.append(path)  # the fetched tree holds it or its deletion
            continue
        if ours[path] == "D":
            plan.remove(path)  # deleted here, untouched on the remote
            continue
        plan.stage[f"ours:{path}"] = ours_head  # this clone's alone: read at build
    return plan


def _notes_entries(text: str):
    """The note entries of a ``notes.json`` text: the shipped record's
    ``notes`` list, or a bare list; ``None`` for anything else (finding
    WR-team-sync-C1-1: the rule read the shipped dict as a list and so
    answered ``None`` — diverged — for every both-side notes change)."""
    parsed = json.loads(text)
    if isinstance(parsed, dict):
        entries = parsed.get("notes")
        return entries if isinstance(entries, list) else None
    return parsed if isinstance(parsed, list) else None


def _merge_notes(root, base: str, ours_head: str, theirs_head: str) -> str | None:
    """The remote's notes followed by those this clone added since the
    base, each entry independent (T-COMBINE), cut to the record's cap
    from the oldest end — :data:`vsdd.state.notes.NOTES_KEEP`, read and
    never retyped (finding widen-team-sync-r3-C2-1: the merge grew past
    the schema's ``maxItems`` and the stored record failed it). ``None``
    when either side does not parse."""
    try:
        theirs_text = git(root, "show", f"{theirs_head}:notes.json")
        ours_text = git(root, "show", f"{ours_head}:notes.json")
    except GitError:
        return None
    if not _record_parses(theirs_text) or not _record_parses(ours_text):
        return None
    theirs = _notes_entries(theirs_text)
    ours = _notes_entries(ours_text)
    if theirs is None or ours is None:
        return None
    base_text = ""
    if base:
        try:
            base_text = git(root, "show", f"{base}:notes.json")
        except GitError:
            base_text = ""
    base_entries = _notes_entries(base_text) if _record_parses(base_text) else []
    theirs_keys = {json.dumps(entry, sort_keys=True) for entry in theirs}
    base_keys = {json.dumps(entry, sort_keys=True) for entry in (base_entries or [])}
    for entry in ours:
        marker = json.dumps(entry, sort_keys=True)
        if marker not in theirs_keys and marker not in base_keys:
            theirs.append(entry)
    from .notes import NOTES_KEEP

    theirs[:] = theirs[-NOTES_KEEP:]
    return json.dumps({"notes": theirs}, ensure_ascii=False, indent=2) + "\n"


def _merge_one_file(root, base: str, ours_head: str, theirs_head: str, path: str) -> str | None:
    """The three-way merge of one file (fact 6): the merged text, or
    ``None`` on a conflict. ``git merge-file`` takes three files — there
    is no ``--stdin`` form (finding WR-team-sync-1) — and its exit is the
    count of conflicts, 255 on a fault: 0 is a merged file, 1 to 254 are
    diverged, 255 faults with nothing built (finding WR-team-sync-C1-3:
    the old reading took the empty stdout of a fault for the merged file
    and staged it). The sides and the merged output are read as bytes
    (finding WR-team-sync-C1-4: the text helper strips the final newline,
    and a merged text lost it); the answer is decoded so a caller can
    stage and parse it, and a fault raises :class:`CombineFault`."""
    import tempfile

    from .gitrun import git_bytes
    from .store import TMP_SUBDIR, state_dir_of

    try:
        mine = git_bytes(root, "show", f"{ours_head}:{path}")
        theirs = git_bytes(root, "show", f"{theirs_head}:{path}")
    except GitError:
        return None  # removed on one side: an add/change mismatch is diverged
    if base:
        try:
            ancestor = git_bytes(root, "show", f"{base}:{path}")
        except GitError:
            ancestor = b""
    else:
        ancestor = b""
    tmp_dir = state_dir_of(root).joinpath(*TMP_SUBDIR)
    tmp_dir.mkdir(parents=True, exist_ok=True)
    written: list[str] = []
    try:
        files: dict[str, str] = {}
        for label, data in (("mine", mine), ("base", ancestor), ("theirs", theirs)):
            with tempfile.NamedTemporaryFile(dir=tmp_dir, suffix=".merge", delete=False) as handle:
                handle.write(data)
                files[label] = handle.name
                written.append(handle.name)
        # ``merge-file <current> <base> <other>``, the labels in the same
        # order; the conflict count is the exit, and a fault exits 255.
        try:
            merged = git_bytes(
                root, "merge-file", "-p",
                "-L", "ours", "-L", "base", "-L", "theirs",
                files["mine"], files["base"], files["theirs"],
            )
            code = 0
        except GitError as exc:
            if exc.returncode == 124:
                raise  # a timeout is the call's, not a merge verdict
            code = 255 if exc.returncode >= 255 else exc.returncode
            merged = b""
        if code == 255:
            raise CombineFault(
                f"the three-way merge of {path} faulted (git merge-file exited 255); "
                "nothing was combined"
            )
        if code or _CONFLICT_MARKER in merged:
            return None
        return merged.decode("utf-8", "surrogateescape")
    finally:
        import os

        for name in written:
            try:
                os.unlink(name)
            except OSError:
                pass


def build(root, plan: Plan, *, ours_head: str, theirs_head: str, message: str) -> str:
    """The combined commit (D4, fact 5): a temporary index opened on the
    fetched tree, this clone's alone and merged paths added as blobs, the
    deletions removed; ``write-tree`` then ``commit-tree`` with the
    parents ``Fh`` and ``L`` — so the lease on ``Fh`` and the
    fast-forward from ``L`` both hold (T1). Nothing of the mount is
    touched."""
    import os

    from .store import TMP_SUBDIR, state_dir_of

    tmp_index = state_dir_of(root).joinpath(*TMP_SUBDIR) / "combine-index"
    tmp_index.parent.mkdir(parents=True, exist_ok=True)
    env = {"GIT_INDEX_FILE": str(tmp_index)}
    tree_of_theirs = git(root, "rev-parse", f"{theirs_head}^{{tree}}")
    git(root, "read-tree", tree_of_theirs, env=env)
    for path in plan.removals:
        git(root, "update-index", "--force-remove", "--", path, env=env)
    for path in plan.take:
        _ = path  # already in the fetched tree
    for key, source in plan.stage.items():
        if key.startswith("ours:"):
            path = key[len("ours:"):]
            blob = git(root, "rev-parse", f"{source}:{path}")
            # the mode, read in a form git 2.34 has: ls-tree's --format
            # arrived in 2.36, while the floor (D6, ubuntu:22.04) is 2.34.1
            # (finding widen-team-sync-r3-C2-4). The plain listing's first
            # field is the mode; a path that reads none takes 100644.
            listing = git(root, "ls-tree", "-z", source, "--", path)
            mode = listing.split(" ", 1)[0].strip() if listing.strip() else "100644"
            mode = mode if mode.isdigit() else "100644"
            git(root, "update-index", "--add", "--cacheinfo", f"{mode},{blob},{path}", env=env)
        else:
            mode = "100644"
            git(root, "update-index", "--add", "--cacheinfo", f"{mode},{source},{key}", env=env)
    tree = git(root, "write-tree", env=env)
    os.unlink(tmp_index)
    # One parent when both heads are the same commit — the claims rows'
    # in-place commit over an agreed head (finding WR-team-claims-2) — a
    # merge of the two heads otherwise.
    parents = [thead for thead in (theirs_head, ours_head) if thead]
    parents = list(dict.fromkeys(parents))
    command = ["commit-tree", tree, "-m", message]
    for parent in parents:
        command += ["-p", parent]
    return git(root, *command)

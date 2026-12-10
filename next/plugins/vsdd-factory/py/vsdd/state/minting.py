"""An id minted inside a sync (T-MINT; plan widen/wave-5/
team-handoff.md 3.3, finding D33-16 parts 1 to 4).

Two clones must not give two files the same id. Where more than one claim
could mint the id — an epic, a story of the standing epic, a change
request, an idea, a spike, an on-demand review report — the command mints
inside a sync: it takes the next free number in the fetched tree, builds
one commit on the remote's head that adds the new file alone, and pushes
it as a claim is pushed; the file reaches the mount with that commit. A
lost race repeats from the sync with the number taken again. After a push
whose answer was lost, the clone record lists the commit with the request
— the digest of what the caller asked for, :func:`request_digest` — and
the opening sync of any later command settles it; a command whose own
request equals a settled entry's is given the id back when the remote took
the commit, and mints when it did not; either way it removes the entry.

This module is the mint's one home and the promise of D33-16's parts 1 to
4: :func:`on`, :func:`request_digest`, :func:`mint`, and the first caller,
``G/fixstories.py``'s ``_minted``. The five other minting sites are
package ``team-mint``'s.

Lock order (5.2): ``sync.lock`` for the whole mint, then the locks the
steps take inside — ``flush.lock`` for the clone record's writes, the
temporary index for the commit. A caller that holds ``flush.lock`` already
would invert the order: :func:`mint` answers ``refused`` naming it
(:func:`vsdd.state.store.holds`).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from ..config import ConfigError
from .store import root_of

__all__: list[str] = []

#: Lost races before ``busy`` (T-PUSH: five times at most, as the take).
MAX_ROUNDS = 5

#: The wait for ``sync.lock`` across the whole mint.
MINT_WAIT = 60.0

#: The network calls' seconds, as a claim's push.
CALL_SECONDS = 30


def _result(state: str, **fields) -> dict:
    """Every answer of :func:`mint`, every key always there."""
    out = {
        "ok": bool(fields.pop("ok", False)),
        "state": str(state),
        "id": "",
        "path": "",
        "commit": "",
        "error": "",
        "remedy": "",
    }
    out.update(fields)
    return out


def on(root) -> bool:
    """Whether team use is on (3.3): the claim store's one reading."""
    from .claims import team_on

    return team_on(root)


def request_digest(kind: str, values: dict) -> str:
    """The request a lost answer is found by (records/clone.md): the
    SHA-256 of ``kind`` and each ``name=value`` in order, joined by NUL —
    of what the caller was given for the new file, nothing the tool adds
    (the id, a time, the run, the clone, the person). The same request has
    the same digest on any day and under any id; another title or text has
    another."""
    parts = [str(kind)]
    for name, value in dict(values or {}).items():
        parts.append(f"{name}={_scalar(value)}")
    return hashlib.sha256("\0".join(parts).encode("utf-8")).hexdigest()


def _scalar(value) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return repr(value)
    return json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"))


def mint(root, kind: str, group: str, values: dict, render, *, run: str = "") -> dict:
    """Mint one id inside a sync (T-MINT). ``kind`` and ``group`` are any
    pair ``artifacts.next_id`` takes; ``values`` is what the caller was
    given for the new file, in the order of the file's fields;
    ``render(id) -> (rel, bytes)`` is called once in each round, after that
    round's sync, with the fetched tree in the mount and no lock held but
    ``sync.lock``; any exception it raises ends the mint ``refused`` with
    the exception's text in ``error``, nothing pushed.

    Never raises. ``minted`` means the file is in the mount; ``off`` means
    team use is off and the caller mints as built; ``recovered`` means a
    settled entry held this request and the remote took its commit; ``busy``
    means five rounds each lost the race, or another process held
    ``sync.lock`` through the wait (WR-team-handoff-5); ``unpushed`` means
    the push's answer is unknown and ``{commit, request}`` joined
    ``sync.unknown``."""
    root = root_of(root)
    kind = str(kind)
    digest = request_digest(kind, values)
    if not on(root):
        return _result("off", error="team use is off: the caller mints as built")
    from .store import StoreBusy, holds

    if holds(root, "flush.lock"):
        return _result(
            "refused",
            error="mint called under flush.lock",
            remedy="mint outside the flush lock: the lock order is "
                   "sync.lock, then flush.lock",
        )
    from .sync import hold

    try:
        with hold(root, wait=MINT_WAIT):
            return _rounds(root, kind, group, digest, render, run=run)
    except StoreBusy as exc:
        # Another process holds sync.lock past the wait: the mint answers,
        # it never raises (WR-team-handoff-5). Nothing was pushed.
        return _result(
            "busy",
            error=f"the mint was not taken: {exc}",
            remedy="run the mint again when the other clone's sync is done",
        )


def _rounds(root, kind: str, group: str, digest: str, render, *,
            run: str = "") -> dict:
    """The mint's one loop, five rounds, under ``sync.lock``
    (:func:`mint` holds it). Every return is an answer; the fault classes
    the loop names are the ones its steps raise."""
    from .sync import push_step_words, remedy as sync_remedy, sync as run_sync

    for _round in range(MAX_ROUNDS):
            # Step 1, the sync: the number is taken in the fetched tree.
            answer = run_sync(root, "mint", run=str(run or ""))
            if str(answer.get("state", "")) != "synced":
                return _result(str(answer.get("state", "failed")),
                               error=str(answer.get("error", "")),
                               remedy=str(answer.get("remedy", "")))
            # Step 2, the recovery: a settled entry of this request.
            recovered = _recover(root, digest)
            if recovered is not None:
                return recovered
            # Step 3, the number, in the mount as the sync left it.
            from .artifacts import ArtifactError, check_text, next_id

            try:
                ident = next_id(root, kind, group)
            except ArtifactError as exc:
                return _result("refused", error=str(exc))
            # Step 4, the render: once a round, the fetched tree mounted.
            try:
                rel, data = render(ident)
            except Exception as exc:  # noqa: BLE001 — the render's fault is refused
                return _result("refused", error=str(exc))
            data = data if isinstance(data, bytes) else str(data).encode("utf-8")
            rel = str(rel)
            path = Path(root) / rel
            if path.exists():
                return _result("refused", id=ident, path=rel,
                               error=f"{rel} exists already")
            # The write-time check with the project's references, as the
            # single-clone writer does it (WR-team-handoff-9): a reference
            # that dangles is refused here, and a configuration that does
            # not load is refused, not passed unchecked.
            try:
                config = _config_of(root)
            except (ConfigError, OSError, ValueError, TypeError) as exc:
                return _result("refused", id=ident, path=rel,
                               error=f"factory.toml does not load: {exc}")
            problems = check_text(rel, data.decode("utf-8", "replace"),
                                  config=config, references=root)
            real = [one for one in problems if one.severity == "error"]
            if real:
                return _result(
                    "refused", id=ident, path=rel,
                    error="; ".join(sorted(f"{one.code}: {one.message}"
                                           for one in real[:3])),
                )
            # Step 5, the commit: one commit on the mount's head — the
            # fetched one — that adds the file and nothing else.
            head = _mount_head(root)
            from .claims import remote_of

            remote = remote_of(root)
            if not head or not remote:
                return _result("failed", id=ident, path=rel,
                               error="no remote carries the state branch"
                               if not remote else "the mount has no head")
            commit = _file_commit(
                Path(root) / ".factory", head, rel, data,
                _message_of(root, run))
            if commit is None:
                return _result("failed", id=ident, path=rel,
                               error="the minted file's commit was not built")
            from .sync_push import push_commit

            try:
                pushed = push_commit(root, commit, built_on=head, remote=remote,
                                     timeout=CALL_SECONDS)
            except Exception as exc:  # noqa: BLE001 — a git fault is failed
                return _result("failed", id=ident, path=rel, commit=commit,
                               error=str(exc))
            verdict = str(pushed.get("verdict", ""))
            if verdict == "lost_race":
                continue  # the next round's sync, the number taken again
            if verdict == "unknown":
                if not _record_unknown(root, commit, digest):
                    # WR-team-handoff-6: the lost answer recorded nowhere,
                    # yet `unpushed`, would let one request mint two files.
                    return _result(
                        "failed", id=ident, path=rel, commit=commit,
                        error="the push's answer was lost and the record of "
                              "it was not written",
                        remedy="vsdd sync, then run the command again",
                    )
                return _result(
                    "unpushed", commit=commit,
                    error=str(pushed.get("error", "the push got no answer")),
                    remedy="vsdd sync",
                )
            if verdict != "accepted":
                vain = _result(
                    {"missing": "missing", "rewritten": "rewritten"}.get(
                        verdict, "refused"),
                    id=ident, path=rel, commit=commit,
                    error=str(pushed.get("error", "the remote did not take the push")),
                )
                vain["error"] = push_step_words(
                    str(vain["state"]), vain["error"], remote, head)
                vain["remedy"] = sync_remedy({
                    "state": str(vain["state"]), "remote": remote,
                    "error": vain["error"], "built_on": head,
                })
                return vain
            # Step 6, take in: the file reaches the mount with the commit.
            answer = run_sync(root, "mint", run=str(run or ""))
            if str(answer.get("state", "")) != "synced":
                return _result(str(answer.get("state", "failed")), id=ident,
                               path=rel, commit=commit,
                               error=str(answer.get("error", "")),
                               remedy=str(answer.get("remedy", "")))
            if not path.exists():
                return _result("failed", id=ident, path=rel, commit=commit,
                               error="the mount does not hold the minted file "
                                     "after the taking-in sync")
            return _result("minted", ok=True, id=ident, path=rel, commit=commit)
    return _result("busy", error="five rounds of mints lost to other clones")


def _recover(root, digest: str):
    """A settled entry that holds this request: the remote took its commit
    and its id comes back. The entry is removed either way, so a request
    is answered with its id once (``None`` when no entry held the
    request). The sync writes a settled entry only for a commit the
    remote took (``accepted`` is always true), so there is no other
    branch — the not-taken arm the review found dead is gone."""
    from .clone import clone_read, clone_update
    from .store import StoreBusy, StoreCorrupt, StoreRefused

    try:
        record = clone_read(root)
    except (StoreBusy, StoreCorrupt, StoreRefused, OSError, ValueError,
            TypeError):
        return None
    entries = (record or {}).get("settled") or []
    mine = None
    for entry in entries:
        if isinstance(entry, dict) and str(entry.get("request", "")) == digest:
            mine = entry
            break
    if mine is None:
        return None

    def mutate(rec: dict) -> None:
        rec["settled"] = [
            one for one in (rec.get("settled") or [])
            if not (isinstance(one, dict)
                    and str(one.get("request", "")) == digest)
        ]

    try:
        clone_update(root, mutate)
    except (StoreBusy, StoreRefused, StoreCorrupt):
        return None  # the entry stays listed; the next run asks again
    ident, rel = _id_of_commit(root, str(mine.get("commit", "")))
    if not ident:
        return _result(
            "failed", commit=str(mine.get("commit", "")),
            error="the settled entry's commit does not name the minted file",
        )
    return _result("recovered", ok=True, id=ident, path=rel,
                   commit=str(mine.get("commit", "")))


def _id_of_commit(root, commit: str) -> tuple[str, str]:
    """The identifier and path of the one file the mint's commit added,
    read from the commit's own tree (``--no-commit-id``: the listing names
    the added file alone); ``("", "")`` for anything else."""
    if not commit:
        return "", ""
    from .gitrun import GitError, git as run_git

    try:
        raw = run_git(root / ".factory", "diff-tree", "-r", "--no-renames",
                      "--no-commit-id", "--name-only", "--diff-filter=A",
                      "-z", commit)
        paths = [one for one in raw.split("\0") if one]
        if len(paths) != 1:
            return "", ""
        text = run_git(root / ".factory", "show", f"{commit}:{paths[0]}")
    except (GitError, OSError):
        return "", ""
    from ..frontmatter import split as split_frontmatter

    try:
        meta, _body = split_frontmatter(text)
    except Exception:  # noqa: BLE001 — an unreadable file is no recovery
        return "", ""
    rel = str(paths[0])
    rel = rel if rel.startswith(".factory/") else f".factory/{rel}"
    return str(meta.get("id", "")), rel


def _record_unknown(root, commit: str, request: str) -> bool:
    """The lost answer (T-MINT): the commit joined to ``sync.unknown`` with
    its request, settled by the next sync that reaches the remote.
    ``False`` when the entry could not be written — the caller answers
    ``failed`` then, never ``unpushed`` (WR-team-handoff-6)."""
    from .clone import clone_update
    from .store import StoreBusy, StoreCorrupt, StoreRefused

    def mutate(rec: dict) -> None:
        sync_view = rec.setdefault("sync", {})
        known = sync_view.setdefault("unknown", [])
        if not any(isinstance(one, dict) and one.get("commit") == commit
                   for one in known):
            known.append({"commit": commit, "request": request})

    try:
        clone_update(root, mutate)
    except (StoreBusy, StoreCorrupt, StoreRefused, OSError, ValueError,
            TypeError):
        return False
    return True


def _message_of(root, run: str) -> str:
    """The mint's commit message with its trailers (WR-team-handoff-7):
    the flush message builder, so other clones read the commit as the
    store's own and not as a hand edit."""
    from .commits import state_message

    return state_message(root, "mint", run=run)


def _config_of(root):
    """The project's configuration, raised upon a fault: a configuration
    that does not load refuses the mint's check (WR-team-handoff-9), it
    never skips it."""
    from ..config import load as load_config

    return load_config(Path(root) / ".factory" / "factory.toml")


def _mount_head(root) -> str:
    from .gitrun import GitError, git as run_git

    try:
        return run_git(root / ".factory", "rev-parse", "--verify", "--quiet",
                       "HEAD", check=False).strip()
    except (GitError, OSError):
        return ""


def _file_commit(base: Path, head: str, rel: str, data: bytes,
                 message: str) -> str | None:
    """Fact F1's form, one file: a commit on ``head`` whose only change is
    the minted file, built with a temporary index; the mount untouched and
    its status empty. The caller holds ``sync.lock``. ``rel`` is
    project-relative (``.factory/...``); the index is built in the mount.
    ``message`` is the commit's whole message, trailers and all, built by
    the flush builder (WR-team-handoff-7: the bare title reads as a hand
    edit on every other clone). Answers the commit id, ``None`` for a
    fault. (TR-4: one commit builder with the claims' is the close-out's
    to make; the two are kept to one shape here.)"""
    import os
    import tempfile

    from .gitrun import GitError, git as run_git

    inner = rel[len(".factory/"):] if rel.startswith(".factory/") else rel
    fd, tmp_index = tempfile.mkstemp(prefix="vsdd-mint-", suffix=".index")
    os.close(fd)
    environment = {"GIT_INDEX_FILE": tmp_index}
    try:
        run_git(base, "read-tree", head, env=environment)
        # gitrun runs its subprocesses in text mode: the bytes travel as
        # the UTF-8 text they are
        blob = run_git(base, "hash-object", "-w", "--stdin",
                       input=data.decode("utf-8"),
                       env=environment).strip()
        run_git(base, "update-index", "--add", "--cacheinfo",
                f"100644,{blob},{inner}", env=environment)
        tree = run_git(base, "write-tree", env=environment).strip()
        return run_git(base, "commit-tree", tree, "-p", head,
                       input=message).strip()
    except (GitError, OSError, ValueError):
        return None
    finally:
        try:
            os.unlink(tmp_index)
        except OSError:
            pass

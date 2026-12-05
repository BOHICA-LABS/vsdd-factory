"""The one builder of the import's printed object (plan 3.1).

Every printed object carries the same keys, whatever the state answered;
the lists are cut to fifty in the object and whole in the report file,
which holds the same object with every list uncapped (WR-importer-6: the
printed object carries no whole-copy key of its own) and every path of
the conversion hashed to its digest (fix-import-titles-C1-1: the record
names a file by nothing its name can carry, old name or new). ``report``
is the report file's
path, empty when its write failed (plan 5.1's one broad except; the error
then travels in ``next``).
"""

from __future__ import annotations

import hashlib

from . import TAG  # the one home of the archive tag's name (WR-importer-13)

__all__ = ["LIST_CAP", "build", "file_payload", "path_digest", "stored_lists"]

#: How many entries of each list the printed object holds (plan 3.1).
LIST_CAP = 50

#: The lists of the object, in the order the plan fixes them (3.1).
_LISTS = (
    "converted",
    "left_out",
    "nonconforming",
    "waived",
    "renamed",
    "requests",
    "defaults",
    "worktrees",
)


def build(
    *,
    state: str,
    root: str,
    tip: str,
    commit: str,
    dry_run: bool,
    plan=None,
    request_rows=(),
    worktrees=(),
    uncommitted=(),
    not_imported=(),
    dangling=(),
    config=None,
    next_hint: str = "",
) -> tuple[dict, dict]:
    """The whole object and the uncapped lists behind it: the state's
    identity, the counts, the lists cut to fifty, the detection summary and
    the next step. The caller writes the lists into the report file through
    :func:`file_payload` and prints the object alone."""
    lists: dict[str, list] = {
        "uncommitted": list(uncommitted),
        "converted": [],
        "left_out": [],
        "nonconforming": [],
        "waived": [],
        "renamed": [],
        "requests": [],
        "defaults": [],
        "worktrees": list(worktrees),
    }
    if plan is not None:
        lists["converted"] = list(plan.converted)
        lists["left_out"] = list(plan.left_out)
        lists["nonconforming"] = list(plan.nonconforming)
        lists["waived"] = list(plan.waived)
        lists["renamed"] = list(plan.renamed)
        lists["defaults"] = list(plan.defaults)
        lists["requests"] = list(request_rows)
        lists["not_imported"] = list(not_imported or plan.not_imported)
    else:
        lists["not_imported"] = list(not_imported)
    # The rows of a converted record naming what the import neither
    # converted nor found (ORCH-455 part b): ``{record, identifier, file}``,
    # ``file`` the passed-over path whose name carries the identifier. A
    # dry run plans no write, so its object carries none.
    lists["dangling"] = list(dangling)
    counts = {name: len(entries) for name, entries in lists.items()}
    cut = {name: list(entries)[:LIST_CAP] for name, entries in lists.items()}
    detection = config if isinstance(config, dict) else {"detected": {}, "undetected": []}
    object_ = {
        "state": state,
        "root": root,
        "tag": TAG,
        "tip": tip,
        "commit": commit,
        "report": "",
        "dry_run": dry_run,
        "counts": counts,
        **cut,
        "config": detection,
        "next": next_hint,
    }
    return object_, lists


def file_payload(object_: dict, whole_lists: dict) -> dict:
    """The report file's content: the object with every list uncapped."""
    payload = dict(object_)
    payload.update(whole_lists)
    return payload


def path_digest(text: str) -> str:
    """The SHA-256 of an old path as the plan holds it, in hex, whole
    (fix-import-titles-C1-1): the stored record names an old file by
    nothing its name can carry, and the archive tag's tree is where a
    person finds the names these digests are of."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def stored_lists(lists: dict) -> dict:
    """The whole lists as the report file stores them (plan 3.1,
    fix-import-titles-C1-1): every path of the conversion is stored as its
    digest, for a file's name travels whole -- an old file's name rides
    into the record under ``from``, and a NEW path that keeps the old
    basename carries it under ``to``, as the path kinds that name by
    ``<name>`` do (co-importer-r2-C1-1). ``converted`` holds
    ``from_digest`` and ``to_digest`` and neither path, ``left_out`` and
    ``not_imported`` a ``path_digest``, a ``dangling`` row a
    ``record_digest`` and a ``file_digest``, and the path of a ``defaults``,
    ``nonconforming`` or ``waived`` entry is digested likewise, so the
    record's readers (``already``, the marker battery's rule coverage) see
    a digest where a path stood. The lists that hold no path of the
    conversion stand as they are: ``renamed`` the old and new story ids,
    ``requests`` the rows of the minted requests, ``worktrees`` the
    receiving repository's own story worktrees; ``uncommitted`` appears in
    no stored record, the blocked answer writing no report file."""
    stored = dict(lists)
    stored["converted"] = [
        {key: value for key, value in entry.items() if key not in ("from", "to")}
        | {"from_digest": path_digest(entry["from"]),
           "to_digest": path_digest(entry.get("to", ""))}
        if "from" in entry else entry
        for entry in lists.get("converted", ())
    ]
    stored["left_out"] = [
        {key: value for key, value in entry.items() if key != "path"}
        | {"path_digest": path_digest(entry["path"])}
        if "path" in entry else entry
        for entry in lists.get("left_out", ())
    ]
    stored["not_imported"] = [
        path_digest(each) if isinstance(each, str) else each
        for each in lists.get("not_imported", ())
    ]
    # ``dangling`` stores its paths as digests, as every path of the
    # conversion does (co-final-product-2-C1-1): the record is local-class,
    # and an old name -- and a new path that keeps the old basename -- can
    # carry words of a walled class. The printed object keeps the names,
    # cut to fifty like every list.
    stored["dangling"] = [
        {"record_digest": path_digest(row["record"]),
         "identifier": row["identifier"],
         "file_digest": path_digest(row["file"]) if row.get("file") else ""}
        for row in lists.get("dangling", ())
    ]
    for name in ("defaults", "nonconforming", "waived"):
        stored[name] = [
            {key: value for key, value in entry.items() if key != "path"}
            | {"path_digest": path_digest(entry["path"])}
            if "path" in entry else entry
            for entry in lists.get(name, ())
        ]
    return stored

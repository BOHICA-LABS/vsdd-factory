"""The one builder of the import's printed object (plan 3.1).

Every printed object carries the same keys, whatever the state answered;
the lists are cut to fifty in the object and whole in the report file,
which holds the same object with every list uncapped (WR-importer-6: the
printed object carries no whole-copy key of its own). ``report`` is the
report file's path, empty when its write failed (plan 5.1's one broad
except; the error then travels in ``next``).
"""

from __future__ import annotations

from . import TAG  # the one home of the archive tag's name (WR-importer-13)

__all__ = ["LIST_CAP", "build", "file_payload"]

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

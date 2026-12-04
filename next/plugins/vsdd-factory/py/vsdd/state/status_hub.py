"""The status section ``hub`` (plan widen/wave-4/hub-state.md 3.9, RS P7).

The key ``hub``: ``{members: [{name, path, state}], members_more}`` cut
under the wave's one fit convention, the problem ``hub_member`` for a
member whose state is not ``present``. Nothing writes; every read is of
the mounted configuration and the member directories.
"""

from __future__ import annotations

import json

from .store import root_of

__all__: list[str] = []

#: The bound of the ``hub`` key's compact JSON (RS P7).
HUB_BYTES = 1500

#: The states a member not ``present`` is a problem for.
_PROBLEM_STATES = ("missing", "not_a_repository", "bad")


def _in_service(root) -> bool:
    """Whether the section answers at all: only a hub carries it."""
    from ..hub import is_hub
    from .surveys.steps import config_of

    config = config_of(root)
    return config is not None and is_hub(config)


def collect(root, obj: dict) -> dict:
    """The ``hub`` key, beside ``members_more`` (RS P7's convention)."""
    _ = obj
    base = root_of(root)
    if not _in_service(base):
        return {}
    from .surveys.steps import config_of

    config = config_of(base)
    members = _members(base, config)
    key: dict = {"members": members}
    _fit(key)
    return {"hub": key}


def _members(base, config) -> list[dict]:
    from . import hub as SH

    rows = SH.members(base, config)
    return [
        {"name": row["name"], "path": row["path"], "state": row["state"]}
        for row in rows
    ]


def _fit(key: dict) -> None:
    """Cut the last member off until the compact JSON is under
    :data:`HUB_BYTES`, counting beside ``members_more`` (RS P7)."""
    def size() -> int:
        return len(json.dumps(key, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))

    while size() > HUB_BYTES and key["members"]:
        key["members"].pop()
        key["members_more"] = int(key.get("members_more", 0)) + 1


def remedy(state: str, path: str) -> str:
    """The remedy of a member's state, by state (5.2 row 3,
    WR-hub-state-14): the text a person runs as typed — ``--fix`` clones a
    ``missing`` member, a directory the clone cannot write is moved aside
    first, a ``bad`` entry is corrected in the configuration."""
    if state == "not_a_repository":
        return f"move {path} aside, then run vsdd status --fix"
    if state == "bad":
        return "correct the entry's path in factory.toml"
    return "run vsdd status --fix"


def problems(root, obj: dict) -> list[dict]:
    """``hub_member``: a member whose state is not ``present``, with the
    remedy of its state as the fix (3.9, WR-hub-state-14)."""
    _ = obj
    base = root_of(root)
    if not _in_service(base):
        return []
    from . import hub as SH
    from .surveys.steps import config_of

    out: list[dict] = []
    for row in SH.members(base, config_of(base)):
        if row["state"] in _PROBLEM_STATES:
            out.append(
                {
                    "code": "hub_member",
                    "text": f"member {row['name']} is {row['state']} at {row['path']}",
                    "fix": remedy(str(row["state"]), str(row["path"])),
                }
            )
    return out


#: The repair itself is the core's table's (``status_fix.Repair``):
#: ``Repair("hub_members", ...)`` clones this section's missing members.

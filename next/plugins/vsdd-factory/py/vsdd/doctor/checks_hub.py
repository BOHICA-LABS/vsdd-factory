"""The ``delivery.hub`` row (plan widen/wide/hub-state.md 3.9; command
doctor.md's hub section): one line a member's standing, and the branches
measured over the member's own configuration view, ``delivery.hub.<name>.
<role>`` (RS P10).

Nothing here asks a host twice: each member's branch lines are
``vsdd.doctor.checks_delivery:branches``'s answer for an environment whose
configuration is the member's view and whose git is the member's
directory. A member that is not cloned is one warn line naming the
repair; no line reads a member's state directory.
"""

from __future__ import annotations

from dataclasses import replace

from .table import Line

__all__ = ["members"]


def members(env) -> list:
    """The ``delivery.hub`` lines: one a member, the branches per member."""
    if env.config is None:
        return [Line("delivery.hub", "skipped", "the configuration does not load")]
    from ..hub import is_hub, view
    from ..state import hub as SH

    if not is_hub(env.config):
        return [Line("delivery.hub", "skipped", "the project is not a hub")]
    out: list[Line] = []
    for row in SH.members(env.root, env.config):
        name = row["name"]
        if row["state"] != "present":
            from ..state.status_hub import remedy

            out.append(Line(
                f"delivery.hub.{name}", "warn",
                f"member {name} is {row['state']} at {row['path']}",
                fix=remedy(str(row["state"]), str(row["path"])),
            ))
            continue
        out.append(Line(
            f"delivery.hub.{name}", "ok",
            f"member {name} is cloned at {row['path']}",
        ))
        out.extend(_member_branches(env, name, view(env.config, name)))
    return out


def _member_branches(env, name: str, member_config) -> list:
    """``checks_delivery.branches`` over the member's view, each line's id
    renamed to ``delivery.hub.<name>.<role>``."""
    from . import checks_delivery
    from ..hub import member_entry

    entry = member_entry(env.config, name) or {}
    directory = env.root / str(entry.get("path", "") or "")
    member_env = replace(env, root=directory, start=directory, config=member_config)
    lines = checks_delivery.branches(member_env)
    out = []
    for line in lines:
        role = line.id.rsplit(".", 1)[-1]
        if line.id.startswith("delivery.branches.") and line.id != "delivery.branches.hub":
            ident = f"delivery.hub.{name}.{role}"
        else:  # the local-mode skip keeps one line per member
            ident = f"delivery.hub.{name}"
        out.append(Line(ident, line.status, line.summary, fix=line.fix, data=dict(line.data)))
    return out

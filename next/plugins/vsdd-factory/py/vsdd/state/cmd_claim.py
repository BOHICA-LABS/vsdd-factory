"""``vsdd claim take`` (commands/claim-take.md; plan widen/wave-4/
team-claims.md 3.5).

Person only, in a terminal (T-TAKEOVER): it shows the claim, then
rewrites it with this clone as holder and an empty run, the old holder
in ``taken_from`` with the note. A claim that changed between what was
shown and the push ends ``changed`` — the command shows the new holder
and stops. Exit 0 taken; exit 1 for every ``ok: false`` answer; exit 2
(:class:`~vsdd.cli.dispatch.Refuse`) for a bad scope, several cycles
holding the scope, an agent, no terminal, team use off, or a usage error
in the command's words (a ``Refuse`` that carries argparse's own reason).
"""

from __future__ import annotations

import argparse

from ..cli.dispatch import Command, Reply, Refuse, _Parser
from .store import root_of

__all__ = ["COMMANDS"]

_SUMMARY = "take over a work claim another clone holds: person only, in a terminal"

_NOTE_CAP = 200

_USAGE = "vsdd claim take <scope> [--cycle <id>] [-- note]"


def _words_parser() -> argparse.ArgumentParser:
    """The strict inner parser of the words before ``--``: the scope and
    ``--cycle``, the whole option names only — ``allow_abbrev=False``,
    unknown options refused with their argparse reason as a ``Refuse``
    (findings WR-team-claims-C1-1, widen-team-claims-r2-C1-2). A usage
    error never touches the process's stderr: the dispatcher prints the
    labelled refusal, with the reason in the ``--json`` object."""
    parser = _Parser(prog="vsdd claim take", usage=_USAGE)
    parser.add_argument("scope", help="the scope of the claim, story.S-7.03 or cycle or spec")
    parser.add_argument("--cycle", metavar="id", default="",
                        help="the cycle whose claim it is; else the one cycle holding it")
    return parser


def _split_note(words: list[str]) -> tuple[list[str], list[str]]:
    """The words split at the first literal ``--``: the head the inner
    parser reads, and the note's words, which may begin with a dash."""
    if "--" in words:
        at = words.index("--")
        return words[:at], words[at + 1:]
    return words, []


def run(inv, args) -> Reply:
    # The words are parsed first, so `--help` prints the command's usage on
    # any mounted project, as the dispatcher's own parse of a non-raw
    # command does (widen-team-claims-r2-C1-2); a usage error is a Refuse
    # with argparse's reason, never a raw stderr write.
    head, note_words = _split_note(list(getattr(args, "tokens", None) or []))
    parsed = _words_parser().parse_args(head)
    inv.require_person("claim take")
    root = root_of(inv.root)
    if not _team_on(root):
        raise Refuse("claim take: team use is off; there is no claim to take. vsdd status")
    scope = str(parsed.scope or "").strip()
    note = _note_text(note_words)
    from .claims import ClaimError, parse_scope

    try:
        parse_scope(scope)
    except ClaimError as exc:
        raise Refuse(f"claim take: {exc}. The scopes are story.<id>, cycle, spec, "
                     "open and open.hotfix") from exc
    # Spec step 1: the command syncs before it reads, so what the person
    # is shown is the remote's claim (finding WR-team-claims-7).
    from .sync import sync as run_sync

    run_sync(root, "claim")
    cycle = str(parsed.cycle or "").strip()
    holder = None
    if cycle:
        _safe_cycle(cycle)
        holder = _holder_at(root, scope, cycle)
    else:
        holding = _cycles_holding(root, scope)
        if len(holding) > 1:
            raise Refuse(
                f"claim take: {scope} is claimed in "
                f"{len(holding)} cycles ({', '.join(holding)}); name one with --cycle"
            )
        cycle = holding[0] if holding else ""
        holder = _holder_at(root, scope, cycle) if cycle else None
    if holder is None:
        # A free scope is an answer, not a refusal (plan 3.5): exit 1
        # with the answer's keys, exit 2 kept for the ambiguities.
        out = {
            "ok": False,
            "state": "free",
            "scope": scope,
            "cycle": cycle,
            "claim": {},
            "taken_from": {},
            "pushed": {"branch": "", "head": "", "stage": ""},
            "error": f"no claim stands for {scope}"
                     + (f" in {cycle}" if cycle else " in any cycle's claims/"),
            "remedy": "start the workflow that takes the scope; vsdd status",
        }
        shown = {"scope": scope, "cycle": cycle, "holder": {}, "at": ""}
        return Reply(ok=False, data=out, text=_shown_text(shown, out, out), code=1)
    shown = _shown_block(root, scope, cycle)
    from .claims import takeover

    answer = takeover(root, scope, cycle, note=note)
    claim = _holder_at(root, scope, cycle) or {}
    out = {
        "ok": bool(answer.get("ok")),
        "state": str(answer.get("state", "failed")),
        "scope": scope,
        "cycle": cycle,
        "claim": claim,
        "taken_from": dict(claim.get("taken_from") or {}),
        "pushed": _pushed_of(root, scope, cycle),
        "error": str(answer.get("error", "")),
        "remedy": str(answer.get("remedy", "")),
    }
    text = _shown_text(shown, out, answer)
    if not out["ok"]:
        return Reply(ok=False, data=out, text=text, code=1)
    return Reply(ok=True, data=out, text=text, code=0)


def _note_text(parts: list[str]) -> str:
    note = " ".join(part for part in parts if part).strip()
    if len(note) > _NOTE_CAP:
        raise Refuse(f"claim take: the note is {len(note)} characters; at most {_NOTE_CAP}")
    return note


def _team_on(root) -> bool:
    from .claims import team_on

    return team_on(root)


def _safe_cycle(cycle: str) -> None:
    from .store import StoreRefused, safe_segment

    try:
        safe_segment(cycle)
    except StoreRefused as exc:
        raise Refuse(f"claim take: {exc}") from exc


def _cycles_holding(root, scope: str) -> list[str]:
    """The cycles whose mounted claims/ hold ``scope``: the claim folder
    of each cycle directory, read by name, no fetch."""
    from .claims import ClaimError, rel

    base = root_of(root) / ".factory" / "cycles"
    holding: list[str] = []
    if not base.is_dir():
        return holding
    for directory in sorted(base.iterdir()):
        path = directory / "claims" / f"{scope}.json"
        try:
            rel_scope = rel(scope, directory.name)
        except ClaimError:
            continue  # a directory whose name no scope's cycle can carry
        if rel_scope.split("/", 1)[0] == "cycles" \
                and rel_scope.split("/")[1] != directory.name:
            continue  # a standing scope claims no per-cycle file
        if path.is_file():
            holding.append(directory.name)
    return holding


def _holder_at(root, scope: str, cycle: str):
    from .claims import read

    return read(root, cycle, scope)


def _shown_block(root, scope: str, cycle: str) -> dict:
    """What the person is shown before the push (commands/claim-take.md
    step 1): the claim, holder and time, with nothing asked."""
    from .claims import read

    claim = read(root, cycle, scope) or {}
    holder = claim.get("holder") or {}
    return {
        "scope": scope,
        "cycle": cycle,
        "holder": dict(holder),
        "at": str(claim.get("at", "")),
    }


def _shown_text(shown: dict, out: dict, answer: dict) -> str:
    lines = [
        f"{shown['scope']} of {shown['cycle']}:",
        f"  holder: {_holder_line(shown['holder'], shown['at'])}",
    ]
    pushed = out.get("pushed") or {}
    if pushed.get("head"):
        lines.append(f"  pushed: {pushed.get('branch', '')} at {pushed.get('head')}"
                     + (f" (stage {pushed.get('stage')})" if pushed.get("stage") else ""))
    else:
        lines.append("  pushed: nothing was pushed: the story starts again from its base")
    lines.append(f"  state: {out.get('state', 'failed')}")
    if out.get("error"):
        lines.append(f"  error: {out['error']}")
    if answer.get("remedy"):
        lines.append(f"  remedy: {answer['remedy']}")
    return "\n".join(lines)


def _holder_line(holder: dict, at: str) -> str:
    if not holder:
        return "no claim stands"
    label = holder.get("label", "")
    return (f"{holder.get('name', '')} {holder.get('email', '')}, "
            f"{label} ({holder.get('clone', '')}), since {at}")


def _pushed_of(root, scope: str, cycle: str) -> dict:
    """What the holder last pushed for the unit: the story branch's head
    and the closure's last stage; empty words for the other scopes."""
    from .claims import story_of

    story = story_of(scope)
    if not story:
        return {"branch": "", "head": "", "stage": ""}
    from .cycles import closure_read

    closure = closure_read(root, cycle, "story", story) or {}
    delivery = closure.get("delivery") or {}
    stages = [entry for entry in (closure.get("stages") or ())
              if isinstance(entry, dict)]
    last_stage = str(stages[-1].get("stage", "")) if stages else ""
    branch = f"story/{story}"
    from ..config import ConfigError, load as load_config

    try:
        from .worktrees import branch_name

        config = load_config(root_of(root) / ".factory" / "factory.toml")
        branch = branch_name(config, story)
    except (ConfigError, OSError, ValueError, TypeError, AttributeError):
        pass  # the design default branch name stands
    return {"branch": branch, "head": str(delivery.get("pushed", "")),
            "stage": last_stage}


COMMANDS = (
    Command(
        words=("claim", "take"),
        summary=_SUMMARY,
        run=run,
        needs="mounted",
        raw=True,
    ),
)

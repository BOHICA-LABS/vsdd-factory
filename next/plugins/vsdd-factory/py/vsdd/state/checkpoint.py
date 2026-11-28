"""The body of ``vsdd checkpoint`` (commands/checkpoint.md; plans survey.md
3.2 and survey-2.md 3.2, decisions D1, D4, D5, D8, D18, D19).

Built for the ``story`` workflow. For each story of the run the checkpoint
asks :func:`vsdd.state.unit_outcome.assess` what the run's records and
evidence support, opens at most one decision per story — through
``vsdd.state.packets`` — and writes one ``closure_update``: the position, the
stage entries with their own commits, the verdict when there is one,
``flaky``, and the decision pointer (D4). A delivered story closes with its
tests and implement entries at its passing red and green records (D35) and
its evidence dropped; a record the lookup cannot give leaves the entry out
and the answer says so. The run then stops its products, flushes and — in
``finally`` — writes the agent count and releases the lock, whatever
happened. ``--outcome failed`` closes the run as failed; every other word
changes nothing, and an unknown word is exit 2. A run whose ``ended`` is set
writes nothing: the relay retries a lost answer, and a taken-over run must
not be touched a second time.
"""

from __future__ import annotations

from .store import root_of

__all__: list[str] = []  # the facade lists only state-api names

_BUILT_WORKFLOW = "story"

#: ``--outcome`` words that only confirm the computed status (plan D1).
_INERT_OUTCOMES = ("done", "partial", "blocked", "needs_human")


def run_checkpoint(inv, args) -> tuple[dict, int]:
    """One whole checkpoint; returns ``(output, exit_code)``."""
    from ..cli.dispatch import Refuse
    from .runs import run_read
    from .store import StoreRefused

    root = root_of(inv.root)
    workflow = str(getattr(args, "workflow", ""))
    run_id = str(getattr(args, "run", "") or "")
    subject = str(getattr(args, "subject", "") or "")
    outcome = str(getattr(args, "outcome", "") or "")

    from .surveys import FRAMES

    if workflow in FRAMES:  # the frame machine serves every built workflow
        from . import surveys

        return surveys.run_checkpoint(inv, args)
    if workflow != _BUILT_WORKFLOW:
        from .survey import _built_workflows

        raise Refuse(
            f"vsdd checkpoint {workflow} is not built yet; built: "
            f"{', '.join(_built_workflows())}"
        )
    if outcome and outcome != "failed" and outcome not in _INERT_OUTCOMES:
        raise Refuse(
            f"--outcome {outcome!r} is not a status word (failed, done, partial, "
            "blocked, needs_human)"
        )
    try:
        record = run_read(root, run_id)
    except StoreRefused as exc:  # an unusable run id is the unknown-run refusal
        raise Refuse(f"no run {run_id!r}: {exc}") from exc
    if record is None:
        raise Refuse(f"no run {run_id!r}")
    if record.get("workflow", "") != workflow:
        raise Refuse(f"run {run_id!r} is a {record.get('workflow', '')!r} run, not {workflow!r}")
    if subject and record.get("subject", "") != subject:
        raise Refuse(
            f"run {run_id!r} carries subject {record.get('subject', '')!r}, not {subject!r}"
        )
    cycle_id = record.get("cycle", "")
    stories = [str(story) for story in record.get("stories", [])]

    if record.get("ended", ""):
        # D8: an ended run is written nothing; the closures give the status.
        delivered = [_delivered(root, cycle_id, story) for story in stories]
        return {
            "ok": True,
            "error": "",
            "status": _status(outcome, stories, delivered, root, cycle_id),
            "progress": False,
            "decisions": [],
            "next": _route_next(root),
        }, 0

    errors: list[str] = []
    closure_changed = False
    opened_decisions: list[dict] = []
    push_gap = ""
    try:
        # The product stops, every close and the flush are faults, not escapes:
        # each lands in errors, and the release happens in the end, whatever
        # happened (plan 3.2: the lock is never stranded).
        try:
            from ..gates.jobs import stop_products

            stop = stop_products
        except Exception as exc:  # jobs ships with the slice
            stop = None
            errors.append(f"the products could not be stopped: {exc}")
        for story in stories:
            if stop is not None:
                try:
                    stop(root, subject=story)
                except Exception as exc:
                    errors.append(f"the product of {story} could not be stopped: {exc}")
            try:
                changed, opened, notes = _apply_assessment(root, cycle_id, story, run_id)
                closure_changed = closure_changed or changed
                if opened is not None:
                    opened_decisions.append(opened)
                errors.extend(notes)
            except Exception as exc:
                errors.append(f"the closure of {story} could not be written: {exc}")
        try:
            from .commits import flush

            flushed = flush(root, f"checkpoint {workflow}", run=run_id)
            if not flushed["ok"]:
                errors.append(flushed.get("error") or f"the flush is {flushed.get('state', 'failed')}")
        except Exception as exc:
            errors.append(f"the flush failed: {exc}")
        push_gap = _push_gap(root)
    finally:
        finally_error = _release_path(root, run_id)
        if finally_error:
            errors.append(finally_error)
    if push_gap:
        errors.append(push_gap)

    progress = _had_steps(root, run_id) or closure_changed or bool(opened_decisions)
    delivered = [_delivered(root, cycle_id, story) for story in stories]
    status = _status(outcome, stories, delivered, root, cycle_id)
    output = {
        "ok": not errors,
        "error": "; ".join(errors),
        "status": status,
        "progress": progress,
        "decisions": opened_decisions,
        "next": _route_next(root),  # next is computed after the release
    }
    return output, (0 if not errors else 1)


# ---------------------------------------------------------------- the body ---


def _apply_assessment(root, cycle_id: str, story: str, run_id: str) -> tuple[bool, dict | None, list[str]]:
    """Assess the story, open its decision, write one ``closure_update``.

    Returns ``(changed, opened, notes)``: whether the closure's stages or
    state changed, the decision row opened, and the loud notes — a delivered
    story whose D35 record is missing closed without the entry, and the
    answer says so. A closure already ``closed`` is
    assessed no more — plan 3.2 assesses only stories that are not closed —
    and only its evidence drop is retried, so a killed checkpoint that runs
    again does not move the closed stamp. The stage entries are written only
    when new or when the ``sha`` changed, so ``at`` says when that commit
    reached the stage, and an entry already written keeps its commit and its
    ``at``. A delivered story closes and its evidence is dropped
    (records/evidence.md).
    """
    from .cycles import closure_read

    closure = closure_read(root, cycle_id, "story", story) or {}
    if str(closure.get("state", "") or "") == "closed":
        from .gate_evidence import evidence_drop

        evidence_drop(root, story)  # idempotent: the earlier drop may be the kill
        return False, None, []

    from . import packets, unit_outcome
    from .cycles import closure_update
    from .gate_evidence import evidence_drop
    from .store import now as now_stamp

    assessed = unit_outcome.assess(root, run=run_id, cycle=cycle_id, story=story)
    before = _stages_repr(root, cycle_id, story)

    opened = None
    if assessed["decision"]:
        packets.open_decision(
            root, cycle=cycle_id, story=story, decision=assessed["decision"], run=run_id
        )
        decision = assessed["decision"]
        opened = {
            "id": str(decision["id"]),
            "kind": str(decision["kind"]),
            "summary": str(decision["summary"]),
        }
        _notify_channel(root, opened, run_id)

    stamp = now_stamp()
    deliver_sha = _deliver_sha(root, cycle_id, story, assessed)

    def mutate(record: dict) -> None:
        record["position"] = assessed["position"]
        stages = record.setdefault("stages", {})
        for stage, entry in assessed["stages"].items():
            stored = stages.get(stage)
            if (
                isinstance(stored, dict)
                and stored.get("state", "") == "done"
                and str(stored.get("sha", "") or "") == str(entry["sha"])
            ):
                continue  # not new, same commit: the stored entry keeps its at
            stages[stage] = {
                "state": "done",
                "sha": str(entry["sha"]),
                "artifacts": [str(item) for item in entry["artifacts"]],
                "at": stamp,
            }
        if assessed["verdict"] is not None:
            # The closure form of a fresh verdict; a story with no counted
            # pass keeps the stored verdict (PL4-4), however it reads.
            record["verdict"] = assessed["verdict"]
        if assessed["flaky"]:
            stored_flaky = [str(item) for item in (record.get("flaky") or [])]
            record["flaky"] = stored_flaky + [
                item for item in assessed["flaky"] if item not in stored_flaky
            ]
        # D4, computed by assess: the decision opened now, or the pointer the
        # run's records do not undo, or empty when the run acted on it.
        record["decision"] = assessed["pointer"]
        if deliver_sha:
            record["state"] = "closed"
            record["position"] = "delivered"
            record["closed"] = stamp

    closure_update(root, cycle_id, "story", story, mutate)
    if deliver_sha:
        evidence_drop(root, story)  # the unit closed; the evidence drops after
    changed = _stages_repr(root, cycle_id, story) != before or deliver_sha != ""
    return changed, opened, [f"LOUD: {note}" for note in assessed.get("notes", [])]


def _deliver_sha(root, cycle_id: str, story: str, assessed: dict) -> str:
    """The ``merged_sha`` when the story was delivered; empty otherwise."""
    from .cycles import closure_read
    from .story_unit import DELIVER_STAGE

    closure = closure_read(root, cycle_id, "story", story) or {}
    merged = (closure.get("delivery") or {}).get("merged_sha") or ""
    return str(merged) if merged and DELIVER_STAGE in assessed["stages"] else ""


def _notify_channel(root, opened: dict, run_id: str) -> None:
    """The configured channel: a built one through the frame's notify
    (D12); anything else is logged as ``notify.failed``, never silent
    (PL4-18; ORDER.md section 7). The run's cycle rides along, so the
    packet path is real."""
    from ..config import ConfigError, load
    from ..events import EventLog, events_dir_for
    from .runs import run_read

    run = run_read(root, run_id) or {}
    session = str(run.get("session", "") or "unknown")
    try:
        config = load(root / ".factory" / "factory.toml")
        channel = str((config.data.get("notify") or {}).get("channel", "none") or "none")
    except (ConfigError, OSError, AttributeError):
        return
    if channel == "none":
        return
    from .surveys import notify as _notify

    if channel in _notify.CHANNELS:
        enriched = dict(opened)
        enriched.setdefault("summary", "")
        enriched["_cycle"] = str(run.get("cycle", "") or "")
        _notify.notify(root, enriched, session=session)
        return
    EventLog(events_dir_for(root), session).log(
        "notify.failed",
        severity="warn",
        decision=opened.get("id", ""),
        channel=channel,
        detail="the notify channels are not built yet; the decision waits in the open",
    )


#: The story checkpoint's notification goes through the one channel
#: dispatch the frame package owns (ORDER.md 6.2, R3's caller side).
notify_channel = _notify_channel


def _stages_repr(root, cycle_id: str, story: str) -> str:
    from .cycles import closure_read

    closure = closure_read(root, cycle_id, "story", story) or {}
    return repr(sorted((closure.get("stages") or {}).items()))


def _status(outcome: str, stories, delivered, root, cycle_id: str) -> str:
    """First match: ``failed`` with ``--outcome failed``; ``done`` when every
    story of the run is delivered; ``blocked`` when an undelivered story's
    closure names an open decision; else ``partial``."""
    if outcome == "failed":
        return "failed"
    if stories and all(delivered):
        return "done"
    for story, is_delivered in zip(stories, delivered):
        if is_delivered:
            continue
        if _open_pointer(root, cycle_id, story):
            return "blocked"
    return "partial"


def _open_pointer(root, cycle_id: str, story: str) -> bool:
    """Whether the story closure's ``decision`` names an open decision. A
    closure that cannot be read is the story-loop's fault to report, not a
    crash (finding S3R-survey-1)."""
    from .cycles import closure_read
    from .decisions import decision_status

    try:
        closure = closure_read(root, cycle_id, "story", story) or {}
        ident = str(closure.get("decision", "") or "")
        if not ident:
            return False
        return decision_status(root, f"{ident}@{cycle_id}") == "open"
    except Exception:
        return False


def _delivered(root, cycle_id: str, story: str) -> bool:
    from .cycles import closure_read

    try:
        closure = closure_read(root, cycle_id, "story", story)
        return bool(closure and (closure.get("delivery") or {}).get("merged_sha"))
    except Exception:  # an unreadable closure is not a delivered one
        return False


def _had_steps(root, run_id: str) -> bool:
    from .steps import run_has_steps

    try:
        return run_has_steps(root, run_id)
    except Exception:
        return False


def _push_gap(root) -> str:
    """D19: with ``state.push`` true and no push function shipped, the run
    ends all the same and the gap is named once the lock is released."""
    from ..config import ConfigError, load
    from .store import git as run_git

    try:
        config = load(root / ".factory" / "factory.toml")
        if not config.data["state"]["push"]:
            return ""
    except (ConfigError, KeyError, OSError):
        return ""
    try:
        remotes = run_git(root / ".factory", "remote").strip()
    except Exception:
        return ""
    if not remotes:
        return ""
    return "the state push is not built yet; the state branch has a remote, so run the push by hand or unset state.push"


def _release_path(root, run_id: str) -> str:
    """``run_set(agents)`` then ``lock_release`` (D18); an empty answer when
    the release is complete. A busy release is reported loudly and leaves the
    run looking live — never closed when it is not."""
    from .locks import lock_entries, lock_release
    from .runs import run_end, run_set
    from .steps import steps_list
    from .store import StoreBusy

    agents = 0
    try:
        agents = len(steps_list(root, run_id))
    except Exception:
        agents = 0
    try:
        run_set(root, run_id, agents=agents)
    except StoreBusy:
        pass  # the count is cosmetic next to the release that follows
    except Exception:
        pass
    try:
        lock_release(root, run=run_id)
    except StoreBusy as busy:
        kept = getattr(busy, "kept", [])
        return (
            f"LOUD: the lock release could not end the run ({len(kept)} kept) because a "
            "flush holds it; the run stays live and the lock entry stands — retry the "
            f"release when the flush finishes. released: "
            f"{len(getattr(busy, 'released', []))} entries"
        )
    except Exception as exc:
        return f"LOUD: the lock release failed: {exc}"
    entries = lock_entries(root)
    if not any(entry.get("run", "") == run_id for entry in entries):
        try:
            run_end(root, run_id)  # only when no lock entry names the run
        except Exception:
            pass
    return ""


def _route_next(root) -> dict:
    from .route import next_step

    try:
        return next_step(root)
    except Exception:
        return {"kind": "human", "command": "", "args": {"reason": "the route could not be computed"}}

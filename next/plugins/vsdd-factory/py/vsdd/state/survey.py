"""The body of ``vsdd survey`` (commands/survey.md; plans survey.md 3.1 and
survey-2.md 3.1, decisions D2, D3, D6, D7, D11, D13).

Built for the ``story`` workflow with ``--subject``. The order the plans
fix: usage checks; the caller marker; the preconditions, with nothing
written when one is unmet — unless the unmet row is the approved
specification that reads stale, which D1's reopening opens again; **the
decision check** (D6: an open decision waits, a rejected one was
descoped; a story an active settlement request holds waits on it, and the
check brings the cycle's requests level); the opening flush;
``run_begin``, which settles the lock and writes the run record; the
story's admission; **the re-measure** through the gate registry, which may
answer pending; the unit. The body prints nothing and returns ``(object,
code)`` — 0 or 1; a usage error is the dispatcher's ``Refuse``, exit 2.
"""

from __future__ import annotations

from .store import root_of

__all__: list[str] = []  # the facade lists only state-api names

_BUILT_WORKFLOW = "story"


def _built_workflows() -> list[str]:
    """Every built workflow: the story and the frames (the refusal names
    what is built, so the unbuilt one is not guessed at)."""
    from .surveys import FRAMES

    return [_BUILT_WORKFLOW, *sorted(FRAMES.keys())]


def run_survey(inv, args) -> tuple[dict, int]:
    """One whole survey; returns ``(output, exit_code)``."""
    root = root_of(inv.root)
    # A project path holding a control character cannot be relayed as one
    # shell word — the caller grammar refuses every control character, inside
    # quotes too — so no run opens in one that cannot close
    # (widen-prelude-r5-C1-1): the refusal names the character.
    if bad := [c for c in str(root) if ord(c) < 0x20 or ord(c) == 0x7F]:
        from ..cli.dispatch import Refuse

        raise Refuse(
            "the project path holds the control character "
            + ", ".join(f"U+{ord(c):04X} {ascii(c)}" for c in dict.fromkeys(bad))
            + "; use a project directory without control characters"
        )
    workflow = str(getattr(args, "workflow", ""))
    from .surveys import FRAMES

    if workflow in FRAMES:  # the frame machine serves every built workflow
        from . import surveys

        return surveys.run_survey(inv, args)
    subject = str(getattr(args, "subject", "") or "")
    # --- usage checks (D3): what is not built refuses out loud, exit 2 ---
    if workflow != _BUILT_WORKFLOW:
        from ..cli.dispatch import Refuse

        raise Refuse(
            f"vsdd survey {workflow} is not built yet; built: "
            f"{', '.join(_built_workflows())}"
        )
    if not subject:
        from ..cli.dispatch import Refuse

        raise Refuse("usage: vsdd survey story --subject <story-id>")
    if getattr(args, "repo", None):
        from ..cli.dispatch import Refuse

        raise Refuse("--repo is not built yet (a hub layout); the slice is one repository")
    for flag in ("request_uri", "guidance_uri", "question_uri"):
        if getattr(args, flag, None):
            from ..cli.dispatch import Refuse

            raise Refuse(f"--{flag.replace('_', '-')} is not built yet; only 'story' takes no free text")
    if _layout(root) == "hub":
        from ..cli.dispatch import Refuse

        raise Refuse("a hub layout is not built yet; the slice is one repository")
    open_cycles = _open_cycles(root)
    if len(open_cycles) > 1:
        from ..cli.dispatch import Refuse

        raise Refuse(
            "the project has "
            + ", ".join(str(cycle.get("id", "?")) for cycle in open_cycles)
            + " open; a survey of two open cycles is not built yet"
        )
    if open_cycles and open_cycles[0].get("kind") == "hotfix":
        from ..cli.dispatch import Refuse

        raise Refuse(
            "a hotfix cycle is not built yet; its stories are cut from hotfix/<version>, "
            "not from the integration head (topics/worktrees.md)"
        )
    given_cycle = getattr(args, "cycle", None)
    if given_cycle:
        open_id = open_cycles[0].get("id", "") if open_cycles else ""
        if open_id != given_cycle:
            from ..cli.dispatch import Refuse

            raise Refuse(
                f"the one open cycle is {open_id!r}; --cycle must name it"
                if open_id
                else "no cycle is open; --cycle must name the open cycle"
            )

    cycle_id = open_cycles[0].get("id", "") if open_cycles else ""
    output = _empty(inv, workflow, subject, cycle_id)

    # --- the caller marker: only the marker is consumed here ---
    from .callers import caller

    marker = caller(inv.caller_key or "", project=root) if inv.caller_key else None
    output["next"] = _route_next(root)

    # --- preconditions (D2): unmet is ok false, every row listed, nothing written ---
    from .preconditions import check

    rows = check(
        root,
        workflow,
        subject=subject,
        cycle=cycle_id,
        hooks_alive=marker is not None,
    )
    output["preconditions"] = rows
    if marker is None:
        output["error"] = "no caller marker: the hooks are not active for this session"
        return output, 1
    unmet = [row for row in rows if not row["met"]]
    if unmet:
        # D1 (P3OPS-10 part 2): the one unmet row an edited specification
        # gives — the approved specification that reads stale — opens the
        # spec decision again, once, and the refusal names it.
        stale_refusal = _spec_stale_refusal(root, cycle_id, unmet)
        if stale_refusal:
            output["error"] = stale_refusal
            return output, 1
        output["error"] = "; ".join(
            f"{row['name']}: {row['detail']}" for row in unmet if row["detail"]
        ) or "; ".join(f"{row['name']}: unmet" for row in unmet)
        return output, 1

    # --- the decision check (D6): an open decision waits, a rejected one ---
    # --- was descoped; the hold the settlement owes is judged here, and  ---
    # --- bringing the requests level is the one write it may make        ---
    refusal = _decision_refusal(root, cycle_id, subject)
    if refusal:
        output["error"] = refusal
        return output, 1

    # --- the opening flush (D11): failed or partial is exit 1, before any lock ---
    from .commits import flush

    flushed = flush(root, f"survey {workflow}")
    if not flushed["ok"] and flushed["state"] in ("failed", "partial"):
        output["error"] = flushed.get("error") or f"the opening flush is {flushed['state']}"
        return output, 1

    # --- the lock and the run record, through run_begin (D7) ---
    from .locks import lock_scope, run_begin

    begun = run_begin(
        root,
        scope=lock_scope(root),
        workflow=workflow,
        subject=subject,
        session=marker.get("session_id", ""),
        cycle=cycle_id,
    )
    if not begun.get("ok"):
        holder = begun.get("holder") or {}
        output["error"] = (
            "the lock is held by a live run: "
            + _holder_line(holder)
            + f" (stale at {begun.get('stale_at', '')})"
        )
        return output, 1

    run_id = (begun.get("run") or {}).get("id", "")
    try:
        from .admission import admit

        # A story in the open wave is admitted by the plan (the closure's
        # admitted_by), never by the run; a run id would mean an out-of-plan
        # admission through gate plan --story or story new-fix.
        admit(root, cycle=cycle_id, story=subject, run=run_id, admitted_by="plan")
    except Exception as exc:
        # The lock is released first, which ends the run (plan 3.1).
        release_error = _release(root, run_id)
        output["error"] = f"the story could not be admitted: {exc}"
        if release_error:
            output["error"] += f"; the lock release left a fault: {release_error}"
        return output, 1

    output["ok"] = True
    try:
        # --- the re-measure (P3REQ-06, plan survey-2.md 3.1 and 3.4): gates
        # whose evidence is missing are measured through the registry, with
        # what is left of --wait; a pending gate answers the gates' own
        # pending object and keeps the run and the lock (D2).
        from ..gates.jobs import clamp_wait
        from . import remeasure

        measured = remeasure.settle(
            root,
            cycle=cycle_id,
            story=subject,
            run=run_id,
            wait=clamp_wait(inv.wait),
            retry=inv.retry_command(),
        )
        if measured["state"] == "pending":
            return {"ok": True, "state": "pending", "retry": inv.retry_command()}, 0
        if measured["state"] in ("failed", "unrestorable"):
            output["ok"] = False
            output["units"] = []
            gate = measured.get("gate", "")
            reason = measured.get("error", "") or "the gate failed"
            output["error"] = (
                f"the {gate} gate could not be measured again: {reason}"
                if gate
                else reason
            )
            # Loud and over: the lock is released first, which ends the run,
            # and the answer names no run (plan 3.1).
            release_fault = _release(root, run_id)
            output["run_id"] = ""
            if release_fault:
                output["error"] += f"; the lock release left a fault: {release_fault}"
            return output, 1
        return _success(inv, root, output, begun["run"], cycle_id, subject), 0
    except Exception as exc:  # a corrupt record or a faulty gate is a fault, named
        output["ok"] = False
        output["units"] = []
        # The answer cannot be built: the lock is released first, which ends
        # the run, and exit 1 names no run (plan 3.1) — as on a failed
        # admission (finding S3R-survey-C1-1).
        release_fault = _release(root, run_id)
        output["run_id"] = ""
        output["error"] = f"the survey could not build the story unit: {exc}"
        if release_fault:
            output["error"] += f"; the lock release left a fault: {release_fault}"
        return output, 1


def _decision_refusal(root, cycle_id: str, subject: str) -> str:
    """Why the story must not run yet (D6): ``""`` when it may. A story held
    by its settlement's active request waits on it (P3OPS-14 part 2: the
    spike request, the amendment request); an open decision waits on the
    person; a rejected one was descoped, and closing it belongs with the
    wave."""
    from .store import StoreError
    from .surveys.settle import hold

    try:
        held = hold(root, cycle_id, subject)
        if held:
            return _held_refusal(root, subject, held)
    except StoreError as exc:  # 5.1: exit 1 naming the file, never a raise
        return f"the story's requests cannot be read: {exc}"

    from .story_unit import unit_decisions

    blocking = unit_decisions(root, cycle_id, subject)["blocking"]
    if blocking is None:
        return ""
    ident = blocking["id"]
    packet = f".factory/cycles/{cycle_id}/decisions/{ident}.md"
    if blocking["status"] == "open":
        return (
            f"story {subject} waits on decision {ident}: settle it with "
            f"`vsdd decide {ident} <choice> [key=value ...] [-- note]`; "
            f"the packet is {packet}"
        )
    if blocking["status"] == "rejected":
        return f"story {subject} was descoped by decision {ident}; not built yet"
    return ""


def _held_refusal(root, subject: str, held: dict) -> str:
    """The held story's refusal (plan widen/wave-2/survey-story.md 3.1): a
    spike request answers M3, the remedy with the spike's mission — the
    request body's first line after the ``Decision`` header that carries
    text (WR-survey-story-6), printed, cut to 120 characters, never run
    (5.4); an amendment request names the change request and the amendment
    survey."""
    from .requests import request_read

    if held["spike"]:
        mission = ""
        record = request_read(root, held["request"])
        if record is not None:
            mission = _spike_mission(str(record.get("body", "")))
        return (
            f"story {subject} waits on spike {held['spike']}: "
            f"/vsdd-factory:spike open {held['spike']} -- {mission}"
        )
    return (
        f"story {subject} waits on amendment {held['request']}: "
        f"/vsdd-factory:feature --amend"
    )


def _spike_mission(body: str) -> str:
    """The mission M3 hands the spike (WR-survey-story-6): the request
    body's first line after the ``Decision <id>@<cycle>, settled ...``
    header that carries text — the settlement note when there is one, else
    the packet's first line that is not a heading — cut to 120
    characters, on one line, never run (5.4)."""
    for line in body.split("\n")[1:]:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        return line[:120]
    return ""


def _spec_stale_refusal(root, cycle_id: str, unmet: list[dict]) -> str:
    """D1 (P3OPS-10 part 2; SV D9): the approved specification is opened
    again by ``survey story`` too. When the one unmet row is the approved
    specification that reads stale, the reopening ``survey-plan`` built
    runs — it opens the decision once, with the files changed since the
    approval, and nothing is replaced when the record is not committed and
    unchanged (5.3) — and the refusal names the decision. A store or git
    fault inside the reopening is the survey's exit 1 naming the fault,
    never the dispatcher's usage refusal (WR-survey-story-12)."""
    import subprocess

    if len(unmet) != 1 or str(unmet[0].get("name", "")) != "spec_approved":
        return ""
    from .store import StoreError
    from .surveys import Ctx, Stop
    from .surveys.settle import reopen_stale_spec, stale_approved_spec

    try:
        found = stale_approved_spec(root, cycle_id)
        if found is None:
            return ""
        qualified, _record = found
        ctx = Ctx(root=root, frame=None, cycle=cycle_id, subject="", run_id="")
        # The same function the frames' settle step runs (D9), called from
        # the story survey here; the plan's section 4 names it.
        reopen_stale_spec(ctx)
    except Stop as stop:  # 5.3: the record is not committed: flush first
        return stop.error
    except (StoreError, subprocess.SubprocessError) as exc:
        return f"the stale specification could not be opened again: {exc}"
    ident = qualified.split("@", 1)[0]
    return (
        f"the approved specification reads stale: decision {ident} is open again "
        "with the files changed since the approval; settle it"
    )


def _success(inv, root, output: dict, run: dict, cycle_id: str, subject: str) -> dict:
    """Every field of the survey object, real (plan 3.1)."""
    from .cycles import closure_read
    from .story_unit import build

    output["run_id"] = run.get("id", "")
    output["scope"] = "delta" if cycle_record_baseline(root, cycle_id) else "full"
    output["project_dir"] = str(root)
    output["plugin_root"] = str(inv.plugin_root)
    output["head"] = _head(root)
    closure = closure_read(root, cycle_id, "story", subject) or {}
    stages = closure.get("stages") or {}
    output["done"] = [name for name, entry in stages.items()
                      if isinstance(entry, dict) and entry.get("state") == "done"]
    config = _config(root)
    output["config"] = {
        "tier_override": _tier_override(inv),
        "review_rules": _review_rules(root),
        "holdout": _holdout(config),
    }
    output["limits"] = config.prelude_limits() if config else {}
    output["units"] = [build(root, cycle_id, subject)]
    from .decisions import decisions_list

    try:
        output["decisions"] = [qualified.split("@", 1)[0] for qualified, _ in decisions_list(root, cycle=cycle_id)]
    except Exception:
        output["decisions"] = []
    return output


def cycle_record_baseline(root, cycle_id: str) -> str:
    from .cycles import cycle_read

    cycle = cycle_read(root, cycle_id) or {}
    return str(cycle.get("baseline", "") or "")


def _holder_line(holder: dict) -> str:
    return (
        f"workflow {holder.get('workflow', '')!r}, subject {holder.get('subject', '')!r}, "
        f"run {holder.get('run', '')!r}, session {holder.get('session', '')!r}, "
        f"seen {holder.get('seen', '')!r}"
    )


def _release(root, run_id: str) -> str:
    """Release the failed run's lock; an empty answer is a release."""
    from .store import StoreBusy
    from .locks import lock_release

    try:
        lock_release(root, run=run_id)
    except StoreBusy as busy:
        kept = getattr(busy, "kept", [])
        return (
            f"the lock could not be released ({len(kept)} kept): a flush is running; "
            "the run stays live and the next survey takes it over"
        )
    except Exception as exc:
        return str(exc)
    return ""


def _empty_config() -> dict:
    """The `config` of a refused survey: the empty object of the schema's own
    `config` node (the prelude's ``emptyOf(S_SURVEY).config``; stage 2 of
    L2-catchup-fix-1), one home for the fact."""
    from ..cli.dispatch import empty_of

    return empty_of("survey")["config"]


def _empty(inv, workflow: str, subject: str, cycle_id: str) -> dict:
    """The whole survey object, empty where there is nothing to say."""
    return {
        "ok": False,
        "error": "",
        "run_id": "",
        "workflow": workflow,
        "subject": subject,
        "cycle": cycle_id,
        "scope": "",
        "project_dir": str(inv.root),
        "plugin_root": str(inv.plugin_root),
        "head": "",
        "preconditions": [],
        "done": [],
        "units": [],
        "config": _empty_config(),
        "limits": {},
        "spikes_used": 0,
        "rounds_used": 0,
        "decisions": [],
        "waived": [],
        "next": {"kind": "", "command": "", "args": {}},
    }


def _open_cycles(root) -> list[dict]:
    from .cycles import cycles_open

    try:
        return cycles_open(root)
    except Exception:
        return []


def _config(root):
    from ..config import load

    try:
        return load(root / ".factory" / "factory.toml")
    except Exception:
        return None


def _layout(root) -> str:
    """The project layout from the configuration; ``single`` without one."""
    config = _config(root)
    if config is None:
        return "single"
    project = config.data.get("project") or {}
    return str(project.get("layout", "single") or "single") if isinstance(project, dict) else "single"


def _head(root) -> str:
    """The commit of the branch the run can write."""
    from . import worktrees

    config = _config(root)
    if config is None:
        return ""
    try:
        return worktrees.target_head(root, config)[1]
    except Exception:
        return ""


def _route_next(root) -> dict:
    from .route import next_step

    try:
        return next_step(root)
    except Exception:
        return {"kind": "human", "command": "", "args": {"reason": "the route could not be computed"}}


def _tier_override(inv) -> dict | None:
    """``VSDD_TEST_TIER`` is ``<model>[:<effort>]``, effort ``low`` by default
    (decision D13)."""
    raw = ""
    try:
        raw = str((inv.environ or {}).get("VSDD_TEST_TIER", "") or "")
    except Exception:
        raw = ""
    if not raw:
        return None
    model, _, effort = raw.partition(":")
    return {"model": model, "effort": effort or "low"}


def _review_rules(root) -> str:
    path = root / ".factory" / "specs" / "architecture" / "review-rules.md"
    return str(path) if path.is_file() else ""


def _holdout(config) -> dict:
    data = config.data["holdout"] if config else {}
    return {
        "mean_min": data.get("mean_min", 0.0),
        "must_pass_min": data.get("must_pass_min", 0.0),
        "stddev_max": data.get("stddev_max", 0.0),
    }


# Public names of the shared step helpers (finding WR-survey-plan-25): the
# frame package imports these, not the underscore originals.
tier_override = _tier_override
review_rules = _review_rules
holdout = _holdout

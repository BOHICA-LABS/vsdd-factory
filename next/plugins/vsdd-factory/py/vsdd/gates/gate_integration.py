"""The integration gate (plan widen/wave-5 hub-run.md 3.1; RH P1, P6;
package G7): every member's integration tree forced to its integration
head, one after another, and the top level's ``commands.integration``
running once over them all.

The reviewed tree is ``<root>/.worktrees/_integration`` (RH P6): member
``<name>``'s at ``<name>/``; the suite runs at the parent, member ``<name>``
at ``<name>/``. The hub head — ``head`` below, the one string RH P1 gives —
is the gate's ``sha``, the release decision's digest and the head of the
hub-level surveys: one set of members, one string.

The answer is a ``gate-result`` object (seven required keys, as the sweep's
is). ``owed`` is what ``gate release`` owes the gate at a hub: ``""`` when
the gate holds or no command is set, else M12.
"""

from __future__ import annotations

import time

from ..cli.dispatch import empty_of
from ..state.gate_evidence import evidence_dir, evidence_read, evidence_write
from ..state.store import root_of
from . import gatelib, jobs

__all__ = ["GATE", "USAGE_ERRORS", "head", "measure", "owed", "passed_at", "result", "work"]

#: The gate's name in the records.
GATE = "integration"

#: The command words of the job.
COMMAND_WORDS = "gate integration"

#: The evidence subject of the hub level's own record: one integration
#: verdict per head, read by whoever owes it (RH P5).
HUB_SUBJECT = "hub"

#: Errors a caller causes; the command answers them with exit 2 (3.1).
USAGE_ERRORS = (
    "this project is not a hub",
    "the configuration could not be loaded",
)


def result(subject: str, **fields) -> dict:
    """An integration answer: the required keys of ``gate-result``, empty
    where the path names nothing, overruled by ``fields``."""
    out = empty_of("gate-result")
    out["gate"] = GATE
    out["subject"] = subject
    out.update(fields)
    out["failures"] = gatelib.capped_failures(out["failures"])
    if out["error"] and not out["failures"]:
        out["failures"] = [out["error"]]
    return out


# ---------------------------------------------------------------------------
# The one hub head (RH P1).


def head(project, config=None) -> str:
    """``SH.head_of(SH.hub_heads(...))``, the one hub head over the
    ``[[repo]]`` entries. ``HubError``, ``ConfigError`` and ``GitError``
    leave it."""
    from ..state import hub as SH

    root = root_of(project)
    return SH.head_of(SH.hub_heads(root, config))


def passed_at(project, config=None) -> bool:
    """Whether the gate's evidence holds ``passed`` at the head (RH P5)."""
    root = root_of(project)
    try:
        sha = head(root, config)
    except Exception:
        return False
    record = evidence_read(root, HUB_SUBJECT, GATE, sha)
    return record is not None and record.get("passed") is True


def owed(project, config=None) -> str:
    """What a release at a hub owes this gate (RH P5): ``""`` when
    ``commands.integration`` is unset or the gate holds, else M12 — or, when
    the gate cannot show ``passed_at`` at all (a configuration that does not
    load, a member not cloned, a head that cannot be read), the line that
    says what cannot be measured (3.1: the release is never waved through
    with the gate unmeasured)."""
    from ..config import ConfigError, load

    root = root_of(project)
    if config is None:
        try:
            config = load(root / ".factory" / "factory.toml")
        except ConfigError as exc:
            return (f"the integration gate cannot be measured: the configuration "
                    f"could not be loaded: {exc}")
    if not _integration_command(config):
        return ""
    try:
        sha = head(root, config)
    except Exception as exc:
        return f"the integration gate cannot be measured: {exc}"
    if not passed_at(root, config):
        return (f"the integration gate has not passed at {sha[:12]}: "
                "run /vsdd-factory:multi stage=integrate")
    return ""


def _integration_command(config) -> str:
    data = getattr(config, "data", config)
    commands = data.get("commands", {}) if isinstance(data, dict) else {}
    if isinstance(commands, dict):
        return str(commands.get("integration", "") or "")
    try:
        return str(config.command("integration") or "")
    except Exception:
        return ""


# ---------------------------------------------------------------------------
# measure: the command's path.


def measure(project, run: str, *, wait=None, retry: str = "", session_id=None) -> dict:
    """Refuse what a caller causes, attach the gate's job and answer what
    it measured. Raises for nothing a caller causes."""
    from ..state.store import root_of as _root

    root = _root(project)
    try:
        return _measure(root, str(run), wait=wait, retry=retry, session_id=session_id)
    except _Refused as exc:
        return exc.output


class _Refused(Exception):
    def __init__(self, output: dict):
        super().__init__(str(output.get("error", "")))
        self.output = output


def _not_attempted(subject: str, error: str, sha: str = "") -> dict:
    return result(subject, ok=False, passed=False, sha=sha, error=error,
                  failures=[error])


def _measure(root, run: str, *, wait, retry, session_id) -> dict:
    from .. import hub as vh
    from ..config import ConfigError, load
    from ..state.runs import run_require

    try:
        config = load(root / ".factory" / "factory.toml")
    except ConfigError as exc:
        raise _Refused(_not_attempted(
            run, f"the configuration could not be loaded: {exc}"))
    if not vh.is_hub(config):
        raise _Refused(_not_attempted(
            run, f"{COMMAND_WORDS}: this project is not a hub:"
            " /vsdd-factory:setup --hub shows the block to add"))
    command = _integration_command(config)
    if not command:
        # M2, exact (RESOLUTIONS-hub.md T4)
        raise _Refused(_not_attempted(
            run, "commands.integration is not set: add integration = "
            '"<command>" under [commands] in .factory/factory.toml'))
    try:
        record = run_require(root, run)
    except Exception as exc:  # unknown or ended: the checked answer
        raise _Refused(_not_attempted(run, f"the run cannot be used: {exc}"))
    if str(record.get("repository", "") or ""):
        # M3, exact (RESOLUTIONS-hub.md T4)
        raise _Refused(_not_attempted(
            run, "gate integration measures every member: "
            "run /vsdd-factory:multi without repo"))
    try:
        from ..state import hub as SH

        # one map (RH P1): the trees forced and the sha recorded are the same
        # read — a member commit between two reads recorded a passed sha
        # whose trees were not the ones measured (WR-hub-run-6)
        heads = SH.hub_heads(root, config)  # a member not cloned: M4's line
        hub_head = SH.head_of(heads)
    except Exception as exc:
        raise _Refused(_not_attempted(run, str(exc)))
    import hashlib

    spec = jobs.JobSpec(
        command=COMMAND_WORDS,
        subject=run,
        # the configured command rides in the job's key: a changed suite is
        # another measurement at the same heads (5.2)
        commit=hashlib.sha1(f"{hub_head}\n{command}".encode("utf-8")).hexdigest(),
        work="vsdd.gates.gate_integration:work",
        args={"run": run, "head": hub_head,
              "heads": heads, "command": command},
        error_shape={"gate": GATE, "subject": run},
        session_id=session_id,
    )
    if not retry:
        retry = f"vsdd {COMMAND_WORDS} --run {run}"
    try:
        outcome = jobs.attach(root, spec, wait=wait, retry=retry)
    except ValueError as exc:
        raise _Refused(_not_attempted(run, f"the gate job cannot start: {exc}", sha=hub_head))
    if outcome.pending:
        return dict(outcome.output)
    output = gatelib.serve_own_run(root, spec, outcome.output, run, wait=wait, retry=retry)
    if isinstance(output, dict) and output.get("state") == "pending":
        return dict(output)
    if isinstance(output, dict) and output.get("ok") is False and "passed" not in output:
        error = str(output.get("error", "the gate job failed"))
        raise _Refused(_not_attempted(run, error, sha=hub_head))
    return output


# ---------------------------------------------------------------------------
# work: the worker's path.


def work(ctx) -> dict:
    """Force every member's integration tree to its head, one after another
    (D7: the home's lock is one for the hub, so two members' trees are never
    held at once), then run ``commands.integration`` once at RH P6's
    directory. One broad handler: a crash is answered not attempted. A job
    limit (:class:`jobs.JobTimeout`) is not a crash: it passes for the job
    layer's own answer."""
    try:
        return _worked(ctx)
    except jobs.JobTimeout:
        raise
    except Exception as exc:
        return _not_attempted(str(ctx.args.get("run", "")),
                              f"{GATE} crashed: {exc!r}", sha=str(ctx.args.get("head", "")))


def _worked(ctx) -> dict:
    from ..state import worktrees as WT

    root, args = ctx.root, ctx.args
    run, head_sha = str(args["run"]), str(args["head"])
    heads = dict(args.get("heads") or {})
    command = str(args.get("command", ""))
    refused_lines: list[str] = []
    for name, commit in heads.items():
        wait = LOCK_WAIT
        try:
            wait = min(max(ctx.remaining(), 0.0), LOCK_WAIT)
        except AttributeError:
            pass
        with gatelib.integration_under_lock(root, commit, wait=wait, repo=name) as (_t, refused):
            if refused:
                refused_lines.append(f"{name}: {refused}")
    if refused_lines:
        return _not_attempted(run, "; ".join(refused_lines), sha=head_sha)
    # RH P6: the suite runs at the members' parent, member <name> at <name>/
    first = next(iter(heads), "")
    cwd = WT.integration_path(root, repo=first or "").parent
    started = time.monotonic()
    log = _output_of(root, run, head_sha)
    outcome = ctx.run(command, cwd=cwd, output=log)
    passed = outcome.returncode == 0
    metrics = {
        "members": list(heads),
        "command": command,
        "cwd": str(cwd),
        "seconds": round(time.monotonic() - started, 3),
    }
    findings = []
    failures: list[str] = []
    if not passed:
        finding = _finding_of(command)
        findings.append(finding)
        failures.append(
            f"the integration command exited {outcome.returncode}"
            " (run /vsdd-factory:multi stage=integrate)")
    record = {
        "gate": GATE,
        # the hub level: passed_at reads it at the head, whoever asked
        "subject": HUB_SUBJECT,
        "sha": head_sha,
        "passed": passed,
        "failed": list(failures),
        "run": run,
    }
    try:
        evidence_write(root, record, log="")
    except Exception as exc:
        return _not_attempted(run, f"the evidence record was refused: {exc}", sha=head_sha)
    return result(
        run,
        ok=True,
        passed=passed,
        sha=head_sha,
        evidence=evidence_dir(root, HUB_SUBJECT).as_posix(),
        metrics=metrics,
        findings=findings,
        test_output=str(log),
        error="; ".join(failures),
        failures=failures or [],
    )


#: Seconds the delivery lock is worth waiting for inside the job.
LOCK_WAIT = 30.0


def _finding_of(command: str) -> dict:
    return {
        "key": f"integration:{GATE}:command",
        "title": "the integration command failed"[:160],
        "severity": "high",
        "category": "integration",
        "scope": "spec",
        "owner": "devops",
        "location": {"path": ".worktrees/_integration"},
        "spec_ref": "",
        "repro": command,
        "observed": f"the integration command failed: {command}"[:600],
        "expected": "",
    }


def _output_of(root, run: str, sha: str):
    return evidence_dir(root, run) / f"{GATE}.{sha[:12]}.log"

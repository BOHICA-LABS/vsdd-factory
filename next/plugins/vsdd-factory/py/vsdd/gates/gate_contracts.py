"""The contracts gate (plan widen/wave-5 hub-run.md 3.1; package G7): the
staleness of every consumed interface, as one job.

A pair ``(P, C)``: an ``active`` subsystem of member ``C`` lists in
``depends_on`` a subsystem of member ``P``. ``P``'s interface is the
digest — :func:`vsdd.state.digests.digest` — of its depended-on
subsystem's contract files that are not ``retired``. The reference lives
in the standing closure of workflow ``contracts``,
``pairs["<P>.<C>"].digest``; a pair is ``new`` (no reference: set now),
``current``, ``rebuilt`` (changed, and a delivered story's ``source``
begins ``integration:<C>:contracts.<P>.``: the reference moves) or
``stale``: one finding per stale pair, key
``integration:<C>:contracts.<P>.<digest12>``, ``high``,
``implementer`` — and, in a run with an open cycle, its fix story by
:func:`vsdd.gates.fixstories.fix_units` with ``origin="contracts"`` and
``repo=C``.

``measure`` is the command's path and ``work`` the worker's; the answer is
a ``wave-gate-data`` object. Nothing leaves the module but the answer and
the ``Refuse`` the command raises from it (5.1: one broad handler in
``work``, answered not attempted).
"""

from __future__ import annotations

import hashlib
import time

from ..cli.dispatch import empty_of
from ..state.gate_evidence import evidence_read, evidence_write
from ..state.store import root_of
from . import gatelib, jobs
from .gate_integration import head as _hub_head  # the one hub head (RH P1)

__all__ = ["GATE", "USAGE_ERRORS", "measure", "pairs", "work"]

#: The gate's name in the records.
GATE = "contracts"

#: The command words of the job (the key is command, subject, commit).
COMMAND_WORDS = "gate contracts"

#: Errors a caller causes; the command answers them with exit 2 (3.1's
#: second row of the path table names the checked answers, exit 1).
USAGE_ERRORS = (
    "this project is not a hub",
    "the configuration could not be loaded",
)


def _interface_digests(root, members) -> dict:
    """The digests of the consumed interfaces, for the job key and the
    answer's sha (3.1): the same rows the worker measures."""
    return {
        row["key"]: row["digest"] for row in _interfaces(root, members)["rows"]
    }


def result(subject: str, **fields) -> dict:
    """A contracts answer: the required keys of ``wave-gate-data``, empty
    where the path names nothing, overruled by ``fields``."""
    out = empty_of("wave-gate-data")
    out["gate"] = GATE
    out["subject"] = subject
    out.update(fields)
    out["failures"] = gatelib.capped_failures(out["failures"])
    if out["error"] and not out["failures"]:
        out["failures"] = [out["error"]]
    return out


def _not_attempted(subject: str, error: str, sha: str = "") -> dict:
    return result(subject, ok=False, passed=False, sha=sha, error=error,
                  failures=[error], metrics={})


class _Refused(Exception):
    """A not-attempted answer under construction; the object rides out of
    ``measure`` as its ``output``."""

    def __init__(self, output: dict):
        super().__init__(str(output.get("error", "")))
        self.output = output


# ---------------------------------------------------------------------------
# measure: the command's path.


def measure(project, run: str, *, wait=None, retry: str = "", session_id=None) -> dict:
    """Refuse what a caller causes, attach the gate's job (the pending
    object while it runs) and answer what it measured. Raises for nothing a
    caller causes."""
    from ..state.store import root_of as _root

    root = _root(project)
    try:
        return _measure(root, str(run), wait=wait, retry=retry, session_id=session_id)
    except _Refused as exc:
        return exc.output


def _measure(root, run: str, *, wait, retry, session_id) -> dict:
    from .. import hub as vh
    from ..config import ConfigError, load
    from ..state import hub as SH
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
    try:
        record = run_require(root, run)
    except Exception as exc:  # unknown or ended: the checked answer (5.1)
        raise _Refused(_not_attempted(run, f"the run cannot be used: {exc}"))
    cycle = str(record.get("cycle", "") or "")
    try:
        SH.hub_heads(root, config)  # a member not cloned: M4, nothing written
    except Exception as exc:
        raise _Refused(_not_attempted(run, str(exc)))
    if str(record.get("repository", "") or ""):
        raise _Refused(_not_attempted(
            run, f"{COMMAND_WORDS} measures the hub: the run names the member "
            f"{record.get('repository')}"))
    try:
        hub_head = _hub_head(root, config)
    except Exception as exc:
        raise _Refused(_not_attempted(run, str(exc)))
    # the job's key folds the interfaces' digests in: an edited contract is
    # another measurement, at the same hub head (5.2)
    commit = _sha_of(hub_head, _interface_digests(root, vh.names(config)))
    spec = jobs.JobSpec(
        command=COMMAND_WORDS,
        subject=run,
        commit=commit,
        work="vsdd.gates.gate_contracts:work",
        args={"run": run, "head": hub_head, "cycle": cycle},
        error_shape={"gate": GATE, "subject": run},
        session_id=session_id,
    )
    if not retry:
        retry = f"vsdd {COMMAND_WORDS} --run {run}"
    try:
        outcome = jobs.attach(root, spec, wait=wait, retry=retry)
    except ValueError as exc:  # a malformed spec: nothing written (5.1)
        raise _Refused(_not_attempted(run, f"the gate job cannot start: {exc}", sha=hub_head))
    if outcome.pending:
        return dict(outcome.output)
    output = gatelib.serve_own_run(root, spec, outcome.output, run, wait=wait, retry=retry)
    if isinstance(output, dict) and output.get("state") == "pending":
        return dict(output)
    if isinstance(output, dict) and output.get("ok") is False and "passed" not in output:
        # A job-layer failure (limit, crash, lost twice): the gate shape (H).
        error = str(output.get("error", "the gate job failed"))
        raise _Refused(_not_attempted(run, error, sha=hub_head))
    return output


# ---------------------------------------------------------------------------
# work: the worker's path.


def work(ctx) -> dict:
    """Measure every pair, serve the stale ones and record the reference
    (5.2: the fix stories, the reference and the evidence are the writes;
    a story is found again by its ``source``). One broad handler: a crash
    is answered not attempted, ``<gate> crashed: <repr>`` (5.1). A job
    limit (:class:`jobs.JobTimeout`) is not a crash: it passes for the job
    layer's own answer."""
    try:
        return _worked(ctx)
    except jobs.JobTimeout:
        raise
    except Exception as exc:  # the crash line the commands tests pin
        return _not_attempted(str(ctx.args.get("run", "")),
                              f"{GATE} crashed: {exc!r}", sha=str(ctx.args.get("head", "")))


def _worked(ctx) -> dict:
    from .. import hub as vh
    from ..config import load
    from ..state import hub as SH

    root, args = ctx.root, ctx.args
    run, cycle, hub_head = str(args["run"]), str(args.get("cycle", "")), str(args["head"])
    config = load(root / ".factory" / "factory.toml")
    members = [str(name) for name in vh.names(config)]
    SH.hub_heads(root, config)  # a member not cloned fails the worker loudly (M4)
    measured = _interfaces(root, members)
    digests = {row["key"]: row["digest"] for row in measured["rows"]}
    skipped = dict(measured["skipped"])
    standing, corruption = _standing_pairs(root)
    if corruption:
        # 5.1: a standing closure the worker cannot read is not attempted —
        # no pair may read ``new`` (a reference unknown) and pass.
        return _not_attempted(run, corruption, sha=hub_head)
    states: dict[str, str] = {}
    for row in measured["rows"]:
        key = row["key"]
        stored = str(standing.get(key, {}).get("digest", "") if standing.get(key) else "")
        if not stored:
            states[key] = "new"
            continue
        if stored == row["digest"]:
            states[key] = "current"
            continue
        states[key] = "rebuilt" if _delivered_story(
            root, cycle, key, row["digest"][:12]) else "stale"
    for name in skipped:
        states[name] = "skipped"
    stale = [key for key, state in states.items() if state == "stale"]
    by_pair = {key: _finding_of(root, key, digests) for key in stale}
    findings = [by_pair[key] for key in stale]
    fixed: list[dict] = []
    lines: list[str] = []
    open_cycle, cycle_line = False, ""
    criticality_line = ""
    try:
        open_cycle = bool(cycle) and _cycle_open(root, cycle)
    except Exception as exc:  # the fix stories are served in a run's cycle only;
        cycle_line = f"the open cycles cannot be read: {exc}"  # the finding stands
    if stale and open_cycle:
        criticality, criticality_line = _criticality_of(root, cycle)
        from . import fixstories

        for key in stale:
            consumer = _parts(key)[1]
            served, served_lines = fixstories.fix_units(
                root, cycle=cycle, run=run, origin=GATE,
                groups={key: [by_pair[key]]}, criticality=criticality,
                kind="fix", repo=consumer)
            fixed.extend(served)
            lines.extend(served_lines)
    # the writes (5.2): the reference moves for new and rebuilt pairs
    moving = {
        key: digests[key] for key, state in states.items()
        if state in ("new", "rebuilt") and key in digests
    }
    if moving:
        try:
            _move_reference(root, moving)
        except Exception as exc:  # 5.1: the reference is the gate's own write;
            return _not_attempted(  # its refusal is answered, never passed
                run, f"the reference write in the standing closure of {GATE} was refused: {exc}",
                sha=hub_head)
    sha = _sha_of(hub_head, digests)
    passed = not stale
    failures = []
    for key in stale:
        failures.append(
            f"{key}: the interface changed since the integration was built"
            " (run /vsdd-factory:multi stage=contracts)")
    failures.extend(lines)
    if cycle_line:
        failures.append(cycle_line)
    if criticality_line:
        failures.append(criticality_line)
    record = {
        "gate": GATE,
        "subject": run,
        "sha": sha,
        "passed": passed,
        "pairs": dict(states),
        "head": hub_head,
        "failed": list(failures),
    }
    try:
        evidence_write(root, record, log=_log_of(ctx))
    except Exception as exc:  # the store refused: no round follows (5.1 h)
        return _not_attempted(run, f"the evidence record was refused: {exc}", sha=sha)
    reference = evidence_read(root, run, GATE, sha) is not None
    metrics = {
        "pairs": dict(states),
        "skipped": dict(skipped),
        "moving": sorted(moving),
        "recorded": reference,
        "seconds": round(time.monotonic() - ctx.started, 3)
        if hasattr(ctx, "started") else 0.0,
    }
    return result(
        run,
        ok=True,
        passed=passed,
        sha=sha,
        metrics=metrics,
        findings=findings,
        fix_units=fixed,
        error="; ".join(failures) if failures and not passed else "",
        failures=failures,
    )


# ---------------------------------------------------------------------------
# the pairs


def pairs(root, config) -> dict:
    """Every pair with its state, ``{key: state}`` (3.1's builder): the one
    reader the due stage and the tests call. Writes nothing. A pair whose
    reference differs reads ``changed`` here — the job decides ``rebuilt``
    from the cycle's delivered stories."""
    from .. import hub as vh

    root = root_of(root)
    members = [str(name) for name in vh.names(config)]
    measured = _interfaces(root, members)
    skipped = dict(measured["skipped"])
    standing, _corruption = _standing_pairs(root)
    states: dict[str, str] = {}
    for row in measured["rows"]:
        stored = standing.get(row["key"])
        stored_digest = str((stored or {}).get("digest", ""))
        if not stored_digest:
            states[row["key"]] = "new"
        elif stored_digest == row["digest"]:
            states[row["key"]] = "current"
        else:
            states[row["key"]] = "changed"
    for key in skipped:
        states[key] = "skipped"
    return states


def _interfaces(root, members: list) -> dict:
    """The digest of every consumed interface: one row per pair
    ``{key, digest, consumer, provider}``; a fault skips its pair, naming
    the path (5.1), never ``current``."""
    from . import repos

    skipped: dict[str, str] = {}
    subsystem_of: dict[str, dict] = {}
    rows: list[dict] = []
    contracts_of_subsystem: dict[str, list] = {}
    for row in repos.active_subsystems(root):
        subsystem_of[row["id"]] = row
    for sid, row in subsystem_of.items():
        owner = str(row.get("repo", "") or "")
        contracts, problem = _contracts_of(root, sid)
        if problem:
            if owner:
                skipped[f"?.{owner}"] = f"the contracts of {sid} cannot be read: {problem}"
            continue
        contracts_of_subsystem[sid] = contracts
    for sid, row in subsystem_of.items():
        consumer = str(row.get("repo", "") or "")
        for ref in row.get("depends_on", []) or []:
            provider_row = subsystem_of.get(str(ref))
            if provider_row is None:
                if consumer:
                    skipped[f"?.{consumer}"] = f"{sid} depends on {ref}, which is not active"
                continue
            provider = str(provider_row.get("repo", "") or "")
            if not provider or not consumer:
                continue
            if provider not in members or consumer not in members:
                skipped[f"{provider}.{consumer}"] = (
                    f"the subsystem {sid} names a repo that is no [[repo]] entry"
                )
                continue
            contracts = contracts_of_subsystem.get(str(ref), [])
            if not contracts:
                skipped[f"{provider}.{consumer}"] = (
                    f"the provider {provider} holds no contract for {ref}"
                )
                continue
            from ..state import digests

            rows.append({
                "key": f"{provider}.{consumer}",
                "digest": digests.digest(contracts, root=root),
                "consumer": consumer,
                "provider": provider,
            })
    return {"rows": rows, "skipped": skipped}


def _contracts_of(root, subsystem_id: str):
    """The paths of the subsystem's contract files that are not ``retired``;
    ``(paths, "")`` or ``([], problem)`` for an unreadable set."""
    from ..state import artifacts

    paths: list[str] = []
    try:
        for rel in artifacts.tree_rels(root):
            if artifacts.kind_of(rel) != "contract":
                continue
            meta = artifacts.load_artifact(root, rel).frontmatter
            if str(meta.get("subsystem", "")) != subsystem_id:
                continue
            if str(meta.get("status", "")) == "retired":
                continue
            paths.append(rel)
    except artifacts.ArtifactError as exc:
        return [], str(exc)
    return paths, ""


def _standing_pairs(root) -> tuple[dict, str]:
    """The standing closure's ``pairs`` map, and the corruption line: a
    closure that cannot be read answers the line, and the caller answers
    not attempted (5.1 — no pair may read ``new`` where its reference is
    unknown). A closure without a ``pairs`` map is the empty reference."""
    from ..state import cycles

    try:
        closure = cycles.closure_read(root, cycles.STANDING, GATE, "")
    except Exception as exc:
        return {}, f"the standing closure of {GATE} cannot be read: {exc}"
    if not closure:
        return {}, ""
    pairs_map = closure.get("pairs")
    return (pairs_map if isinstance(pairs_map, dict) else {}), ""


def _delivered_story(root, cycle: str, key: str, digest12: str) -> bool:
    """Whether a delivered story of the cycle carries the ``source``
    ``integration:<C>:contracts.<P>.<digest12>`` — exactly, the finding this
    measurement would raise again: the fix story of this pair's present
    change, delivered. The reference moves only for it (3.1's ``rebuilt``);
    a story of an earlier change carries the earlier digest and leaves the
    pair ``stale``."""
    provider, consumer = _parts(key)
    source = f"integration:{consumer}:contracts.{provider}.{digest12}"
    from pathlib import Path

    directory = Path(root) / ".factory" / "stories"
    if not directory.is_dir():
        return False
    from ..state import story_unit
    from ..state.artifacts import ArtifactError, load_artifact
    from ..state.store import StoreRefused

    for path in sorted(directory.glob("*/[SVCDFHM]*.md")):
        ident = path.stem
        try:
            meta = load_artifact(root, ident).frontmatter
        except ArtifactError:
            continue
        if str(meta.get("source", "")) != source:
            continue
        try:
            if story_unit.position(root, cycle, ident) == "delivered":
                return True
        except StoreRefused:  # an unplaced draft is not delivered
            continue
        except Exception:
            continue
    return False


def _parts(key: str) -> tuple:
    provider, _, consumer = key.partition(".")
    return provider, consumer


def _cycle_open(root, cycle: str) -> bool:
    """Whether the run's cycle is open. Raises for an unreadable cycle
    list: the caller turns the error into a line of ``failures`` (5.1),
    never a defaulted answer."""
    from ..state import cycles

    return any(str(one.get("id", "")) == cycle for one in cycles.cycles_open(root))


def _criticality_of(root, cycle: str) -> tuple[str, str]:
    """The highest criticality of the cycle's stories (the wave gate's
    rule), the order read from the policy table —
    ``[story.frontmatter.criticality]`` of ``policy/artifacts.toml``,
    strongest first — never retyped; the stated default ``medium`` with
    none. The second answer is the refusal line: a cycle whose stories
    cannot be read is a line of ``failures`` beside the finding, the fix
    stories cut at the stated default, the line naming it (5.1;
    WR-hub-run-4) — never a defaulted answer out of a handler. The shipped
    policy table is not guarded here: a read that fails is a crash of the
    worker, answered by ``work``'s one broad handler (5.1;
    WR-hub-run-C2-4)."""
    from ..policy import load as load_policy
    from ..state.artifacts import ArtifactError as _AE
    from ..state.artifacts import load_artifact
    from ..state.surveys.units import cycle_units

    order = tuple(load_policy("artifacts")["story"]["frontmatter"]["criticality"])
    try:
        units = cycle_units(root, cycle, "story", "", repo="")
    except Exception as exc:
        return "medium", (f"the cycle's stories cannot be read: {exc}: "
                          "the fix stories are cut at criticality medium")
    seen = []
    for unit in units:
        try:
            meta = load_artifact(root, str(unit)).frontmatter
        except _AE:
            continue
        value = str(meta.get("criticality", ""))
        if value:
            seen.append(value)
    for level in order:  # the table's order, strongest first
        if level in seen:
            return level, ""
    return "medium", ""


def _finding_of(root, key: str, digests: dict) -> dict:
    provider, consumer = _parts(key)
    digest12 = digests.get(key, "")[:12]
    key_full = f"integration:{consumer}:contracts.{provider}.{digest12}"
    message = (f"{consumer} consumes {provider}'s interface and the contracts "
               f"changed since the integration was built: run "
               f"/vsdd-factory:multi stage=contracts")
    return {
        "key": key_full,
        "title": message[:160],
        "severity": "high",
        "category": "integration",
        "scope": "spec",
        "owner": "implementer",
        "location": {"path": f"{provider}/{consumer}"},
        "spec_ref": "",
        "repro": f"vsdd {COMMAND_WORDS} --run <run>",
        "observed": message[:600],
        "expected": "",
    }


def _move_reference(root, moving: dict) -> None:
    """One ``closure_update`` for the pairs whose reference moves (5.2): the
    new pair's digest set now, the rebuilt pair's after its story. Raises
    what the store raises: the caller answers not attempted (5.1), so a
    pair is never left ``new`` and passing."""
    from ..state import cycles
    from ..state.store import now as now_stamp

    def mutate(closure: dict) -> None:
        pairs_map = closure.get("pairs") if isinstance(closure.get("pairs"), dict) else {}
        for key, digest in moving.items():
            pairs_map[key] = {"digest": digest, "at": now_stamp()}
        closure["pairs"] = pairs_map

    cycles.closure_update(root, cycles.STANDING, GATE, "", mutate)


def _sha_of(hub_head: str, digests: dict) -> str:
    """The commit the gate measured (3.1): SHA-1 of the hub head and the
    digests, the digests' keys sorted."""
    lines = [hub_head] + [f"{key} {digests[key]}" for key in sorted(digests)]
    return hashlib.sha1("\n".join(lines).encode("utf-8")).hexdigest()


def _log_of(ctx) -> str:
    try:
        return ctx.log.read_text(encoding="utf-8", errors="replace") if ctx.log.exists() else ""
    except Exception:
        return ""

"""The maintain frame's own rows (plan widen/wave-4/wf-maintain.md 3.5,
3.6; `RX` P10; ORDER.md 9.2): the frame row that answers the sweep facts,
and the one batched ``merge`` decision of a run (G4B-7).

``frame_row`` (a survey row after ``answer``) gives the survey's answer
``config.frame.{tree, sweeps, skipped}``: the tree the sweeps run on, each
due sweep with its inputs, and the reason every other one is not due. At a
hub (``hub-state``) the run's site names a member: the due sweeps are the
member's view's and the tree its integration worktree's. The catalogue
stays the root's — the state tree is one a project.

The batch ``merge.maintain`` (a decision of kind ``merge`` that names no
story, ORDER.md 9.3): one record a run, naming every waiting story's own
``merge.<s>`` decision. ``open_batch`` — a checkpoint row after ``decide``,
so the stories' decisions stand (P10) — opens it for what waits;
``apply_batch`` — a survey row after ``begin``, before any admission —
settles each named decision when the batch was answered and still holds.
Both are no-ops in the frames they do not serve.

``close_runs`` — a checkpoint row after ``closure`` — writes into the
closure's ``closed_runs`` the run ids a closing checkpoint closes, by which
``done.stages`` reads a closed run's sweeps back no more (the repair of
WR-wf-maintain-2 and C1-1, ruled for WR-wf-maintain-C2-1). The list is
bounded (widen-wf-maintain-r3-C1-1, option (a), the ruling's unit-only
bound): each close writes only the ids listed then whose start is at or
after ``closed_since``, the previous close's stamp the row keeps beside the
list, and ``done.stages`` skips a candidate whose start is strictly before
``closed_since`` — write and read keep one predicate, so a run that started
before the previous close (listed by that close) can leave the list without
being lent again, and the list holds only what grew between two closes.
"""

from __future__ import annotations

import hashlib
import re

from ...config import ConfigError
from ..artifacts import ArtifactError
from ..store import StoreCorrupt, StoreRefused
from . import Row, Stop

__all__: list[str] = []

#: A sweep name's one spelling: a word of lower-case letters, digits and
#: hyphens (D1). ``maintain.sweeps`` entries are refused by it (5.1).
NAME_OK = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")

#: The most entries of one input list (3.5); a list over the cap is cut,
#: with ``inputs.truncated`` the count of the entries not listed.
LIST_MAX = 200

WORKFLOW = "maintain"
BATCH = "merge." + WORKFLOW

#: The due examples of the plan's worked section name the holdout tree.
HOLDOUT_DIR = ".factory/holdout"


# ------------------------------------------------------------- the sweeps ---

def _abs(root, rel: str) -> str:
    return str(root / rel)


def _entry_paths(root, entries_) -> list[str]:
    return sorted(str(root / entry.rel) for entry in entries_)


def _catalogue_paths(root, kinds) -> list[str]:
    from ..catalogue import entries

    found = []
    for kind in kinds:
        found.extend(entries(root, kind))
    return _entry_paths(root, found)


def _due_measured(root, config):
    return {}


def _due_dependency_triage(root, config):
    return {}


def _due_docs_drift(root, config):
    docs = [str(one) for one in (config.get("paths", "docs") or [])]
    if not docs:
        return "paths.docs is empty"
    source = [str(one) for one in (config.get("paths", "source") or [])]
    return {
        "docs": [_abs(root, one) for one in docs],
        "source": [_abs(root, one) for one in source],
    }


def _due_pattern_consistency(root, config):
    paths = _catalogue_paths(root, ("project-conventions",))
    if not paths:
        return "no project-conventions entry"
    return {"conventions": paths}


def _active_scenarios(root):
    from ..catalogue import entries

    active = [entry for entry in entries(root, "holdout-scenario")
              if str((entry.frontmatter or {}).get("status", "")) == "active"]
    return active


def _due_scenario_freshness(root, config):
    from ...gates.schedule import nothing_to_start

    if nothing_to_start(root):
        # the reason `nothing to start` (ORCH-427, way A): a product with
        # nothing to start has no evaluated hidden scenario in 1.0, so the
        # freshness sweep is not due however many active holdout scenarios
        # the catalogue holds — the one predicate, never a second spelling
        # (fix-demo-story-C1-7)
        return "nothing to start"
    active = _active_scenarios(root)
    if not active:
        return "no active holdout scenario"
    from ...gates import gate_wave

    ids = [str(entry.id or entry.rel) for entry in active]
    return {
        "batches": gate_wave.batches_of(ids, int(config.get("holdout", "batch") or 1)),
        "scenario_dir": [_abs(root, HOLDOUT_DIR)],
        "scenarios": _entry_paths(root, active),
        "contracts": _catalogue_paths(root, ("contract",)),
    }


def _ux_inputs(root):
    return {
        "ux": _catalogue_paths(root, ("ux-overview", "screen", "flow")),
        "design_system": _catalogue_paths(root, ("design-system",)),
    }


def _due_accessibility(root, config):
    if not bool(config.get("project", "ui")):
        return "no UI product"
    return _ux_inputs(root)


def _due_design_drift(root, config):
    if not _catalogue_paths(root, ("design-system",)):
        return "no design-system entry"
    return _ux_inputs(root)


def _due_risks(root, config):
    from ..catalogue import entries

    domain = [entry for entry in entries(root, "domain-spec")
              if _leaf(entry.rel).startswith("assumptions")
              or _leaf(entry.rel).startswith("risks")]
    if not domain:
        return "no assumptions or risks domain specification"
    return {"domain": _entry_paths(root, domain)}


def _leaf(rel: str) -> str:
    return str(rel).rsplit("/", 1)[-1]


def _due_post_release(root, config):
    if not [str(one) for one in (config.get("discover", "source") or [])]:
        return "no [[discover.source]] is configured"
    return {"brief": _catalogue_paths(root, ("brief",))}


#: The one home of the sweep names beside the spec's headings and the
#: script's own table: ``(name, fn)``, ``fn(root, config) -> dict | str`` —
#: the inputs of a due sweep, or the reason it is not due (3.5).
SWEEPS = (
    ("measured-sweeps", _due_measured),
    ("dependency-triage", _due_dependency_triage),
    ("docs-drift", _due_docs_drift),
    ("pattern-consistency", _due_pattern_consistency),
    ("scenario-freshness", _due_scenario_freshness),
    ("accessibility", _due_accessibility),
    ("design-drift", _due_design_drift),
    ("risks-and-assumptions", _due_risks),
    ("post-release-signals", _due_post_release),
)


def _configuration(root):
    from ...config import load

    return load(root / ".factory" / "factory.toml")


def _cut(payload: dict) -> dict:
    """The input lists cut to ``LIST_MAX``, ``truncated`` the count of the
    entries not listed (3.5)."""
    out, cut = {}, 0
    for key, value in payload.items():
        items = list(value) if isinstance(value, list) else value
        if isinstance(items, list) and len(items) > LIST_MAX:
            cut += len(items) - LIST_MAX
            items = items[:LIST_MAX]
        out[key] = items
    if cut:
        out["truncated"] = cut
    return out


def due(root, config) -> tuple[list, dict]:
    """The due sweeps, ``[(name, inputs)]`` in ``SWEEPS`` order, and the
    skip reason of every other name (3.5): ``not in maintain.sweeps`` when
    the configuration narrows the run, the row's own reason when it is not
    due, and ``not a sweep`` for a configured name of no row. A configured
    spelling that is no sweep name is the survey's ``Stop``, named (5.1)."""
    asked = [str(one) for one in (config.get("maintain", "sweeps") or [])]
    seen: set = set()
    for name in asked:
        if not NAME_OK.fullmatch(name):
            raise Stop(f"maintain.sweeps holds {name!r}, which is no sweep name")
        seen.add(name)
    rows: list = []
    skipped: dict = {}
    for name, fn in SWEEPS:
        if seen and name not in seen:
            skipped[name] = "not in maintain.sweeps"
            continue
        try:
            answer = fn(root, config)
        except Stop:
            raise
        except (StoreRefused, StoreCorrupt, ArtifactError, ConfigError) as exc:
            raise Stop(f"the sweep {name} could not be measured: {exc}") from exc
        if isinstance(answer, str):
            skipped[name] = answer
        else:
            rows.append((name, _cut(answer)))
    listed = {name for name, _inputs in rows}
    for name in sorted(seen):
        if name not in listed and name not in skipped \
                and name not in {one for one, _fn in SWEEPS}:
            skipped[name] = "not a sweep"
    return rows, skipped


# ----------------------------------------------------------- the frame row --


def frame_row(ctx) -> None:
    """``Row("survey", "answer", "maintain_frame", frame_row)`` (3.5; the
    site reading is ORDER.md 9.2). With a site whose ``name`` is not empty
    the due sweeps are computed over the site's configuration and the tree
    is the member's integration worktree; otherwise the root's. The rows
    run in every frame: this one returns at once unless the frame is
    ``maintain`` (``mr::other_frames``)."""
    if ctx.frame.workflow != WORKFLOW:
        return
    site = getattr(ctx, "site", None)
    name = getattr(site, "name", "") if site is not None else ""
    if name:
        config = getattr(site, "config", None)
        if config is None:
            config = _configuration(ctx.root)
        tree = _unit_tree(ctx, name)
    else:
        config = _configuration(ctx.root)
        tree = _unit_tree(ctx, "")
    rows, skipped = due(ctx.root, config)
    frame = dict(((ctx.output.get("config") or {}).get("frame") or {}))
    frame["tree"] = str(tree)
    frame["sweeps"] = [{"name": one, "inputs": inputs} for one, inputs in rows]
    frame["skipped"] = skipped
    ctx.output.setdefault("config", {})["frame"] = frame


def _unit_tree(ctx, repo: str):
    from .. import worktrees

    try:
        if repo:
            return worktrees.unit_tree(ctx.root, WORKFLOW, "", repo=repo)
        return worktrees.unit_tree(ctx.root, WORKFLOW, "")
    except worktrees.WorktreeError as exc:
        if getattr(exc, "code", "") != "missing" or not repo:
            raise
        # 9.2: a maintain run at a member measures the member's integration
        # worktree, and nothing else makes it for a maintain run, so the
        # member frame makes it before frame_row reads it — at the member's
        # integration head, the commit a delivery merges to (the ruling on
        # ORCH-328 e).
        _member_integration(ctx, repo, worktrees)
        return worktrees.unit_tree(ctx.root, WORKFLOW, "", repo=repo)
    except Stop:
        raise
    except (StoreRefused, StoreCorrupt, ArtifactError, ConfigError) as exc:
        raise Stop(f"the maintain worktree could not be read: {exc}") from exc


def _member_integration(ctx, repo: str, worktrees) -> None:
    """The member's integration worktree, made at the member's integration
    head when it is absent (ORCH-328 e); a frame that cannot make it keeps
    the worktree error's own word. The head is read at the member's
    directory — the branch's upstream is the member's, never the hub's.
    Reached only under a repo frame, where plan 3.6's promise holds:
    ``ctx.site`` is a ``Site``."""
    head = worktrees.target_head(ctx.site.git, ctx.site.config)[1]
    worktrees.set_integration(ctx.root, head, repo)


# --------------------------------------------------------- the merge batch --


def _grammar_ok(story: str) -> bool:
    from ...project import STORY_GRAMMAR

    return bool(STORY_GRAMMAR.fullmatch(story))


def waiting(root, cycle: str) -> list:
    """The cycle's open ``merge`` decisions of a story that waits (3.6):
    ``[{'id', 'story', 'digest'}]``, by id. A decision of kind ``merge``
    names a story only when its id is ``merge.<S>`` with ``S`` fitting
    ``project.STORY_GRAMMAR`` (ORDER.md 9.3) and its story closure holds
    ``delivery.state == "awaiting_merge"``; the batch's own id names none
    and is passed by."""
    from ..cycles import closure_read
    from ..decisions import decision_status, decisions_list
    from ..store import root_of

    root = root_of(root)
    out = []
    for qualified, record in decisions_list(root, cycle=cycle, kind="merge"):
        ident = str(record.get("id", ""))
        if not ident.startswith("merge.") or ident == BATCH:
            continue
        story = ident[len("merge."):].split("@", 1)[0]
        if not _grammar_ok(story):
            continue
        try:
            status = decision_status(root, qualified)
        except StoreRefused:
            status = ""
        if status != "open":
            continue
        closure = closure_read(root, cycle, "story", story) or {}
        delivery = closure.get("delivery") or {}
        if str(delivery.get("state", "")) != "awaiting_merge":
            continue
        out.append({
            "id": qualified,
            "story": story,
            "digest": str(record.get("digest", "")),
        })
    out.sort(key=lambda one: one["id"])
    return out


def batch_digest(records) -> str:
    """SHA-256 of the sorted lines ``<id>\\t<record digest>\\n`` (3.6)."""
    digest = hashlib.sha256()
    for line in sorted(f"{one['id']}\t{one['digest']}\n" for one in records):
        digest.update(line.encode("utf-8"))
    return digest.hexdigest()


def batch_record(root, cycle: str):
    """The batch's record, ``None`` when there is none."""
    from ..decisions import decision_read
    from ..store import StoreRefused

    try:
        record = decision_read(root, f"{BATCH}@{cycle}")
    except StoreRefused:
        return None
    if not isinstance(record, dict):
        return None
    return record


def batch_holds(root, cycle: str, record) -> bool:
    """Whether the batch holds (3.6): every id of ``accepted`` reads as such
    a merge decision of a story of that cycle, and the digest over their
    records, as they stand, is the batch's. A settled record keeps its
    digest, so a partly settled batch still holds (5.2's kill row); a
    decision opened again over other patches does not."""
    if not isinstance(record, dict):
        return False
    accepted = record.get("accepted")
    if not isinstance(accepted, list) or not accepted:
        return False
    from ..decisions import decision_read
    from ...project import STORY_GRAMMAR
    from ..store import StoreRefused

    wanted = []
    for ident in accepted:
        try:
            other = decision_read(root, str(ident))
        except StoreRefused:
            return False
        if not isinstance(other, dict) or str(other.get("kind", "")) != "merge":
            return False
        bare = str(other.get("id", ""))
        if not bare.startswith("merge.") or bare == BATCH:
            return False
        if not STORY_GRAMMAR.fullmatch(bare[len("merge."):]):
            return False
        wanted.append({"id": f"{bare}@{cycle}", "digest": str(other.get("digest", ""))})
    return batch_digest(wanted) == str(record.get("digest", ""))


def _spent(root, record) -> bool:
    """Every named decision is settled (5.2)."""
    from ..decisions import decision_status

    for ident in record.get("accepted") or []:
        try:
            if decision_status(root, str(ident)) == "open":
                return False
        except StoreRefused:
            return False
    return True


#: The settled verb of the batch's choice (5.2's last row): the answer's
#: word, spelled as the person typed it, in the past form M2 names.
_CHOICES = {"approve": "approved", "reject": "rejected"}


def open_batch(ctx) -> None:
    """``Row("checkpoint", "decide", "maintain_batch", open_batch)`` (3.6,
    D3): over 5.2's table it opens the batch for what waits, through
    ``packet.open_unit_decision`` alone, takes out of ``ctx.opened`` the
    rows the batch names and appends its own, so the answer and the
    notification name one decision. A batch opened over a settled one that
    does not hold carries M2 first in its ``decided`` — over a settled one
    that holds and is spent it carries no M2: that answer settled its
    stories."""
    if ctx.frame.workflow != WORKFLOW:
        return
    from .packet import open_unit_decision

    root, cycle = ctx.root, ctx.cycle
    waits = waiting(root, cycle)
    record = batch_record(root, cycle)
    decided: list = []
    if record is not None and str(record.get("status", "")) == "open":
        same = (not waits or batch_holds(root, cycle, record)) and \
            [str(one) for one in (record.get("accepted") or [])] == \
            [one["id"] for one in waits]
        if same:
            _claim_opened(ctx, record, waits)
            return
        decided = []
    elif record is not None:
        holds = batch_holds(root, cycle, record)
        if holds and not _spent(root, record):
            return
        choice = _CHOICES.get(str(record.get("choice", "")))
        if choice and not holds:  # M2: the answer was for other patches
            decided.append(
                f"{BATCH} was {choice} for other patches: "
                "that answer settled nothing")
    if not waits:
        return
    opened_row = open_unit_decision(
        root, cycle=cycle, kind="merge", unit=WORKFLOW,
        detail={
            "summary": _batch_summary(waits),
            "decided": decided,
            "changed": _changed(waits, root, cycle),
            "recommended": [M_RECOMMENDED],
        },
        run=str(getattr(ctx, "run_id", "") or ""),
        digest=batch_digest(waits),
        accepted=[one["id"] for one in waits],
    )
    # The rows the batch names leave `ctx.opened`: the answer and the
    # notification name one decision (3.6, D3; ORDER.md 9.3 clause 2).
    named = {_bare(one) for one in (opened_row.get("accepted") or [])}
    named |= {f"merge.{one['story']}" for one in waits}
    ctx.opened = [
        row for row in ctx.opened
        if not (isinstance(row, dict) and _bare(row.get("id", "")) in named)]
    ctx.opened.append(opened_row)


#: M1 (3.6): the remedy the packet recommends.
M_RECOMMENDED = (
    "vsdd decide merge.maintain approve (or reject), then "
    "/vsdd-factory:maintain: the answer reaches each story when that run "
    "starts")


def _batch_summary(waits) -> str:
    names = ", ".join(one["story"] for one in waits)
    return f"{len(waits)} delivered story wait for a merge decision: {names}"


def _changed(waits, root, cycle) -> list:
    """``<story>: <delivery.detail>`` a story (3.6); the id alone when the
    closure carries no detail."""
    from ..cycles import closure_read

    lines = []
    for one in waits:
        closure = closure_read(root, cycle, "story", one["story"]) or {}
        detail = str((closure.get("delivery") or {}).get("detail", ""))
        lines.append(f"{one['story']}: {detail}" if detail else one["story"])
    return lines


def _bare(ident: str) -> str:
    return str(ident).split("@", 1)[0]


def _claim_opened(ctx, record, waits) -> None:
    """The batch stands and is left: the rows it named leave
    ``ctx.opened``, its own staying once (D3; ORDER.md 9.3 clause 2)."""
    named = {_bare(one) for one in (record.get("accepted") or [])}
    named |= {f"merge.{one['story']}" for one in waits}
    ctx.opened = [
        row for row in ctx.opened
        if not (isinstance(row, dict) and _bare(row.get("id", "")) in named)]
    ctx.opened.append(dict(record))


def apply_batch(ctx) -> None:
    """``Row("survey", "begin", "maintain_batch", apply_batch)`` (3.6): when
    a lock entry names the run and the batch was answered and holds, each
    named decision still ``open`` is settled with the batch's choice, one
    ``settle_decision`` a story, each under ``flush.lock``. ``not_open`` is
    skipped; another refusal is ``Stop`` (M3)."""
    if ctx.frame.workflow != WORKFLOW:
        return
    if not getattr(ctx, "run_id", ""):
        return
    from ..locks import lock_holder

    if not lock_holder(ctx.root, ctx.run_id):
        return
    from ..decisions import DecisionRefused, settle_decision
    from ..store import StoreRefused

    root, cycle = ctx.root, ctx.cycle
    record = batch_record(root, cycle)
    if record is None or str(record.get("status", "")) == "open":
        return
    if not record.get("accepted") or not batch_holds(root, cycle, record):
        return
    choice = str(record.get("choice", ""))
    if choice not in ("approve", "reject"):
        return
    session = str(record.get("settled_by_session", "") or "")
    settled_by = str(record.get("settled_by", "") or "")
    for ident in record.get("accepted") or []:
        qualified, bare = str(ident), _bare(str(ident))
        try:
            settle_decision(
                root, qualified, choice, {}, "by merge.maintain", session,
                settled_by=settled_by)
        except StoreRefused as exc:
            if getattr(exc, "code", "") == "not_open":
                continue
            raise Stop(
                f"{BATCH} could not reach {bare}: {getattr(exc, 'code', 'refused')}; "
                "run the command again") from exc
        except DecisionRefused as exc:
            raise Stop(
                f"{BATCH} could not reach {bare}: {getattr(exc, 'code', 'refused')}; "
                "run the command again") from exc


# ----------------------------------------------------------- the close row --


def close_runs(ctx) -> None:
    """``Row("checkpoint", "closure", "maintain_closed_runs", close_runs)``
    (WR-wf-maintain-C2-1, bounded by widen-wf-maintain-r3-C1-1): when the
    close closed, the closure's ``closed_runs`` becomes the ids of the runs
    of this workflow, subject and cycle that the store lists at that moment
    — the closing run among them — each id once, in the order the store
    lists them, narrowed to the ids whose start is at or after
    ``closed_since``, the previous close's stamp this row keeps beside the
    list; ``closed_since`` then takes this close's own stamp. The first
    close finds no ``closed_since`` and lists every run then in the store.
    A run the list lets go started before the previous close, and
    ``done.stages`` skips it by ``closed_since`` — the write and the read
    keep one predicate, so the list holds only what grew between two closes
    and can never climb past the cap on the back of old ids. A second
    checkpoint of one run adds nothing twice. ``done.stages`` reads the
    list, so a run its own checkpoint closed lends the next survey nothing,
    while a run stopped unfinished still lends its done sweeps."""
    if ctx.frame.workflow != WORKFLOW:
        return
    if not getattr(ctx, "closed", False):
        return
    from ..cycles import closure_update
    from ..runs import runs_list

    listed = [
        (str(one.get("id", "")), str(one.get("start", "")))
        for one in runs_list(ctx.root, workflow=WORKFLOW, subject=ctx.subject)
        if str(one.get("cycle", "")) == ctx.cycle
    ]

    def mutate(record: dict) -> None:
        if str(record.get("state", "")) != "closed":
            return
        since = str(record.get("closed_since", ""))
        held: list[str] = []
        for one, start in listed:
            if not one or one in held:
                continue
            if since and start < since:
                continue
            held.append(one)
        record["closed_runs"] = held
        record["closed_since"] = str(record.get("closed", ""))

    closure_update(ctx.root, ctx.cycle, WORKFLOW, ctx.subject, mutate)


ROWS = (
    Row("survey", "answer", "maintain_frame", frame_row),
    Row("survey", "begin", "maintain_batch", apply_batch),
    Row("checkpoint", "decide", "maintain_batch", open_batch),
    Row("checkpoint", "closure", "maintain_closed_runs", close_runs),
)

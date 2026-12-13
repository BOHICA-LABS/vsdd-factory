"""The ``plan`` gate (commands/gate-plan.md): the checks of the cycle's
plan, whole with the admission of one story on a fast route with ``--story``
(plan widen/wave-2/gate-plan.md 3.3, D6 to D13).

One module, one gate: the records' registry imports ``gate_<name>.py`` by
file name and calls what it registers here. The checks are the rows of
:data:`PLAN_CHECKS` (also exposed as ``planlib.PLAN_CHECKS``); the whole-plan
half runs over the cycle's stories, the ``--story`` half over one of them
plus the route's rules, and the admission is
``vsdd.state.admission.admit`` — called, never re-implemented (plan
gate-plan.md 1.2).
"""

from __future__ import annotations

from pathlib import Path

from . import planlib as PL

_GATE = "plan"

_FAST_ROUTES = ("trivial", "bugfix", "hotfix")

_SKELETON_LINES: tuple[str, ...] = ()

_AC_HEADINGS = "### AC-"


# --------------------------------------------------------------------------
# Helpers over the cycle


def _config(root: Path):
    from ..config import load

    return load(root / ".factory" / "factory.toml")


def _contract_changed_after(project, root: Path, rel: str) -> float:
    """The contract file's last change as an epoch (fact 1): the commit time
    of the newest commit that touched it in the state repository; ``now``
    when it is uncommitted (D6). A git that fails is 5.1's row 2 — the
    error rises to ``guarded``, it is not a measurement."""
    import time

    from ..state.store import git, now, parse_time

    state = root / ".factory"
    inner = rel[len(".factory/"):] if rel.startswith(".factory/") else rel
    raw = git(state, "log", "-1", "--format=%ct", "--", inner).strip()
    if not raw:
        return time.time()
    try:
        return float(raw)
    except ValueError:
        return parse_time(now())


def _closure_closed(project, cycle: str, story: str) -> float:
    """The story closure's ``closed`` stamp as an epoch; ``0.0`` when never
    closed (a draft covers regardless)."""
    from ..state.cycles import closure_read
    from ..state.store import parse_time

    closure = closure_read(project, cycle, "story", story) or {}
    stamped = str(closure.get("closed", "") or "")
    if not stamped:
        return 0.0
    try:
        return parse_time(stamped)
    except Exception:  # noqa: BLE001 - an unreadable stamp is no stamp
        return 0.0


def _citations(project, stories: list[dict]) -> dict[str, list[str]]:
    """``(AC identifier -> story ids)``: the acceptance criteria the cycle's
    stories cite, by the artifacts library's own reader."""
    from ..state.artifacts import ArtifactError, criteria, load_artifact

    cited: dict[str, list[str]] = {}
    for story in stories:
        try:
            artifact = load_artifact(project, story["id"])
        except ArtifactError:
            continue
        for _ac, identifiers in criteria(artifact.body):
            for ident in identifiers:
                cited.setdefault(ident, []).append(story["id"])
    return cited


def _p_route(ctx) -> list[dict]:
    story = ctx["story"]
    meta = story["meta"]
    kind = str(meta.get("kind", ""))
    route = ctx["route"]
    owner = PL.owner_of("stories")
    findings: list[dict] = []
    if route in ("bugfix", "hotfix") and kind not in ("fix", "chore"):
        findings.append(PL.finding(
            story["rel"], "P-ROUTE:kind",
            f"a {route} route carries fix and chore stories, and {story['id']} "
            f"is a {kind or 'story of no kind'}", owner, category="traceability"))
    findings.extend(_route_modules(ctx))
    return findings


#: ORCH-763: the three ways on, the title's tail where it fits in 160.
_ROUTE_WAYS = ": redo the analysis, take the contract out, or leave the fast route"
_ROUTE_UNCHECKED = "whether the change analysis names its module is not checked"


def _route_modules(ctx) -> list[dict]:
    """ORCH-763 (row 82's answer, the form by modules): on a fast route
    every contract the change's own story lists belongs to a module the
    cycle's stored change analysis names in ``modules``. A contract's modules
    are the rows of the module map whose ``subsystem`` is the contract's own
    ``subsystem`` cell; a contract none of whose modules the analysis names
    is one ``P-ROUTE:module`` finding, its subject the contract. A readiness
    chore (a story whose resolved implement method is a readiness method) is
    not the change's own story and is not judged; a story that lists no
    contract draws nothing. The check decides by the subsystem, so of two
    modules that share one, either named is enough: it cannot tell them
    apart. What the records cannot decide is never a refusal: a module map
    the gate cannot read, and a listed contract whose subsystem no module of
    the map carries, each leave one sentence in ``ctx['route_warnings']``
    (the answer's ``metrics.route_warnings``); the other contracts of the
    story are judged. A run that holds the amendment is not judged, and
    leaves no sentence: its route command answers standard and stores no
    analysis (CL-R1), so the stored analysis is another run's and no way on
    the finding could name works in this run
    (fix-fast-route-story-contracts-C1-1)."""
    if ctx.get("amendment"):
        return []
    story = ctx["story"]
    meta = story["meta"]
    if PL.impl_method(meta) in PL.READINESS.values():
        return []
    listed = _listed_contracts(meta)
    if not listed:
        return []
    warnings = ctx.setdefault("route_warnings", [])
    sid, route = story["id"], ctx["route"]
    try:
        from .checks.modules import ModuleMapError
        from .checks.modules import read as read_modules
    except ImportError:
        warnings.append(_route_no_map(sid, listed, route,
                                      "the module map's reader is not on this tree"))
        return []
    try:
        rows = read_modules(ctx["root"])
    except ModuleMapError as exc:
        warnings.append(_route_no_map(sid, listed, route, str(exc)))
        return []
    carriers: dict[str, list[str]] = {}
    for row in rows:
        # getattr: a reader without the cell (a stand-in of three fields)
        # carries no subsystem, so its contracts are unplaced, never refused
        cell = getattr(row, "subsystem", "")
        if isinstance(cell, str) and cell.strip():
            carriers.setdefault(cell.strip(), []).append(str(row.name))
    named = _analysis_modules(ctx["root"], ctx["cycle"])
    findings: list[dict] = []
    for ident in listed:
        subsystem, why = _contract_subsystem(ctx, ident)
        held = carriers.get(subsystem, []) if subsystem else []
        if not held:
            warnings.append(
                f"{sid} lists {ident}, whose subsystem {subsystem or f'({why})'} no module "
                f"of the module map carries: {_ROUTE_UNCHECKED}")
            continue
        if any(name in named for name in held):
            continue
        findings.append(_route_module_finding(ctx, ident, subsystem, held, named))
    return findings


def _listed_contracts(meta: dict) -> list[str]:
    """The story's ``contracts`` cell as ids, in order, each once; one
    string is one id."""
    raw = meta.get("contracts")
    if isinstance(raw, str):
        raw = [raw]
    if not isinstance(raw, (list, tuple)):
        return []
    listed: list[str] = []
    for one in raw:
        ident = str(one).strip() if one is not None else ""
        if ident and ident not in listed:
            listed.append(ident)
    return listed


def _analysis_modules(root, cycle: str) -> list[str]:
    """The ``modules`` the cycle's stored change analysis names."""
    raw = PL.stored_delta(root, cycle).get("modules")
    if not isinstance(raw, list):
        return []
    return [one for one in raw if isinstance(one, str) and one]


def _contract_subsystem(ctx, ident: str) -> tuple[str, str]:
    """``(subsystem, "")`` from the contract's own ``subsystem`` cell, or
    ``("", why)`` when the records give none: no artifact defines the
    contract, its file cannot be read, or it names no subsystem."""
    rel = (ctx.get("defined_contracts") or {}).get(ident)
    if not rel:
        return "", "none known: no contract of the project defines it"
    from ..state.artifacts import ArtifactError, load_artifact

    try:
        meta = load_artifact(ctx["root"], rel).frontmatter
    except (ArtifactError, OSError, ValueError):
        return "", "none known: its file cannot be read"
    cell = meta.get("subsystem") if isinstance(meta, dict) else None
    if not isinstance(cell, str) or not cell.strip():
        return "", "none: the contract names no subsystem"
    return cell.strip(), ""


def _route_no_map(sid: str, listed: list[str], route: str, fault: str) -> str:
    """The first warning: the module map cannot be read, so no contract of
    the story is placed."""
    shown = ", ".join(listed)
    if len(shown) > 200:
        shown = f"{len(listed)} contracts"
    return (f"{sid} lists {shown} on a {route} route and the project holds no module map "
            f"the gate can read ({fault}): {_ROUTE_UNCHECKED}")


def _route_module_finding(ctx, ident: str, subsystem: str, held: list[str],
                          named: list[str]) -> dict:
    """The ``P-ROUTE:module`` finding of one contract (the director's term
    (1)): the title is a whole clause within the 160 characters a title
    keeps, the three ways on after it where they fit, the subsystem alone
    where the clause with the modules does not fit, and where even that
    clause passes 160 (a subsystem cell of some ninety characters) the
    plain clause that names no cell; ``observed`` is the whole sentence —
    the clause, the analysis' file and what it names, and the ways on, which
    never give way to the rest: past 600 the analysis' modules are given as
    their count, then the clause names the subsystem alone, then the first
    way names 'a module of <subsystem>' for a module whose own name is too
    long. Only cells hundreds of characters long, which no form fits in 600,
    leave the shortest form cut at 600, as planlib.finding cuts every text."""
    story = ctx["story"]
    sid = story["id"]
    which = ("module " if len(held) == 1 else "modules ") + ", ".join(held)
    whole = f"{sid} lists {ident} of {subsystem} ({which}), which the change analysis does not name"
    alone = f"{sid} lists {ident} of {subsystem}, no module of which the change analysis names"
    title = next((one for one in (whole + _ROUTE_WAYS, whole, alone + _ROUTE_WAYS, alone)
                  if len(one) <= 160),
                 f"{sid} lists a contract of a module the change analysis does not name")
    analysis = f".factory/cycles/{ctx['cycle']}/units/feature.json"
    run = str(ctx.get("run", "") or "") or "<the run's id>"
    shared = f"a module of {subsystem}"
    target = held[0] if len(held) == 1 else shared
    names = ", ".join(named) if named else "no module"
    if len(named) > 1:
        count = f"{len(named)} modules, none of which carries {subsystem}"
    elif named:
        count = f"one module, which does not carry {subsystem}"
    else:
        count = "no module"

    def said(head: str, what: str, aim: str = target) -> str:
        ways = (f"Ways on: (1) the analysis is redone to name {aim} and the route is derived "
                f"again (vsdd feature route --run {run} --delta-file <path>); (2) {ident} leaves "
                "the story's contracts; (3) the change leaves the fast route (direct the frame: "
                "an analysis that changes or adds a contract takes the standard route).")
        return f"{head}. The analysis: {analysis} (key delta); it names {what}. {ways}"

    forms = (said(whole, names), said(whole, count), said(alone, count),
             said(alone, count, shared))
    told = next((one for one in forms if len(one) <= 600), forms[-1][:600])
    found = PL.finding(story["rel"], "P-ROUTE:module", title, PL.owner_of("stories"),
                       category="traceability", subject=ident)
    found["observed"] = told
    return found


def _p_order(ctx) -> list[dict]:
    from ..state.decisions import story_done

    story = ctx["story"]
    # exempted is the readiness chore itself: a story whose resolved method
    # is a readiness method (the kind alone is not the test — T16's break)
    if PL.impl_method(story["meta"]) in (PL.READINESS["scaffold"],
                                         PL.READINESS["harness"]):
        return []
    findings: list[dict] = []
    for other in ctx.get("cycle_stories") or ctx["stories"]:
        if other["id"] == story["id"]:
            continue
        if str(other["meta"].get("kind", "")) != "chore":
            continue
        if PL.impl_method(other["meta"]) not in (PL.READINESS["scaffold"],
                                                 PL.READINESS["harness"]):
            continue
        if not story_done(ctx["root"], other["id"]):
            findings.append(PL.finding(
                other["rel"], "P-ORDER:undelivered",
                f"readiness chore {other['id']} is not delivered; deliver it and run "
                "this again", PL.owner_of("stories"), category="traceability"))
    return _unique_findings(findings)


# --------------------------------------------------------------------------
# The whole-plan checks (plan gate-plan.md 3.3)


def _p_valid(ctx) -> list[dict]:
    from ..state.artifacts import check_paths

    findings: list[dict] = []
    by_rel = {story["rel"]: story for story in ctx["stories"]}
    if not by_rel:
        return findings
    owner = PL.owner_of("stories")
    for problem in check_paths(ctx["root"], sorted(by_rel), config=ctx["config"],
                               references=False):
        if problem.severity != "error":
            continue
        findings.append(
            PL.finding(str(problem.rel), f"P-VALID:{problem.code}", str(problem.message), owner,
                       category="traceability", subject=str(problem.message))
        )
    return findings


def _p_approved(ctx) -> list[dict]:
    from ..state.decisions import spec_approved

    approved, why = spec_approved(ctx["root"])
    if approved:
        return []
    return [PL.finding(
        ".factory/specs", "P-APPROVED:not_approved",
        f"the specification set is not approved: {why}", PL.owner_of("stories"),
        category="traceability",
    )]


def cover_contracts(project, cycle: str) -> dict[str, str]:
    """The contracts of the cycle's delta (D6), ``(id, rel)``: the whole set
    when the plan scope is ``full``; in delta scope those that differ from
    the base — the state commit the cycle opened on
    (``gate_spec.changed_files``) — or are untracked; and none when none
    differ (no fallback: D6's rule for the plan, where D3's whole-set
    fallback of the ``spec`` gate does not reach)."""
    from ..state.store import root_of

    root = Path(root_of(project))
    every = _all_contracts(project)
    if PL._plan_scope(project, cycle) != "delta":
        return every
    changed = gate_spec_changed_files(root, cycle)
    return {ident: rel for ident, rel in every.items() if rel in changed}


def _all_contracts(project) -> dict[str, str]:
    """Every contract artifact, ``(id, rel)``; the id is its own ``id`` cell
    (the shipped registry's)."""
    from ..state.catalogue import entries

    contracts: dict[str, str] = {}
    for entry in entries(project, "contract"):
        if entry.id:
            contracts.setdefault(str(entry.id), entry.rel)
    return contracts


def gate_spec_changed_files(root: Path, cycle: str) -> set[str]:
    """One home of the changed-files read (D6, fact 1 and 2): the
    specification files changed since the cycle opened, untracked included.
    Lives in :mod:`gate_spec` beside the scope it shares; called here
    through the module, never copied."""
    from . import gate_spec

    return gate_spec.changed_files(root, cycle)


def _descoped_apart(ctx) -> frozenset:
    """The story ids of the cycle that the landed reader sets apart: the
    story's closure holds the descope and its delivery is not recorded — a
    merged delivery wins (ORCH-726, ORCH-921). Asked of
    ``catalogue.story_descoped`` and of no second read of the closure: every
    fault the read raises is taken as no (a closure that cannot be read says
    nothing of a descope), and a closure that is no regular file is turned
    away before the read, as the reader itself does."""
    from ..state.catalogue import entries, story_descoped

    by_id = {str(one.id): one for one in entries(ctx["root"], "story") if one.id}
    return frozenset(
        str(story["id"]) for story in ctx["stories"]
        if story["id"] in by_id and story_descoped(ctx["root"], by_id[story["id"]])
    )


def _bounded_cover_title(head: str, listing: list, verb: str, form: str) -> str:
    """P-COVER's title when the whole form with every listing story's file
    passes the 160 characters planlib.finding cuts at (r2-C1-2): the listing
    ids stand in id order while the whole title stays within 160 characters,
    and the rest is said as `, and <k> more`."""
    tail = f": write {form} in each listing story's file"
    total = len(listing)
    for k in range(total, 0, -1):
        named = ", ".join(story_id for story_id, _rel in listing[:k])
        left = total - k
        more = f", and {left} more" if left else ""
        title = f"{head}: {named}{more} {verb} it{tail}"
        if len(title) <= 160:
            return title
    # Ids so long that even one cannot stand within the bound: the first id
    # is named whatever the cut makes of the tail, so the title keeps one
    # listing story and the form whole. One listing story is named with no
    # count at all (co-final-product-129-C1-1: `, and 0 more` is no count).
    more = f", and {total - 1} more" if total > 1 else ""
    return f"{head}: {listing[0][0]}{more} {verb} it{tail}"


def _p_cover(ctx) -> list[dict]:
    from ..state.decisions import story_done

    findings: list[dict] = []
    owner = PL.owner_of("stories")
    contracts = ctx["cover_contracts"]
    cited = ctx["citations"]

    def can_still_cover(ident: str, story_id: str, apart=frozenset()) -> bool:
        """Whether the story of the cycle can still cover the contract, the
        predicate co-final-spec-10-C1-1 reads once here: not a done story
        whose closure closed no later than the contract's last change or
        carries no readable `closed` stamp — a done story covers only what it
        closed after (D6) — and not one of `apart`, the stories the cycle
        descoped (ORCH-726: a descoped story never counts as cover). The
        cover loop asks with nothing set apart, so its answers are the
        base's."""
        if story_id in apart:
            return False
        if story_done(ctx["root"], story_id):
            rel = contracts[ident]
            changed = _contract_changed_after(ctx["root"], Path(str(ctx["root"])), rel)
            closed = _closure_closed(ctx["root"], ctx["cycle"], story_id)
            if not closed or closed <= changed:
                return False  # a done story covers only what it closed after (D6)
        return True

    covered: set[str] = set()
    for ident in contracts:
        for story_id in cited.get(ident, ()):  # drafts cover; done only when later
            if can_still_cover(ident, story_id):
                covered.add(ident)
                break
    # ORCH-726: the names are the base's cover less the cover without the
    # descoped stories' citations. The findings below stay keyed on the
    # base's cover, so no verdict and no finding moves by a descope; the
    # named contracts stand in the gate's metrics alone.
    apart = _descoped_apart(ctx)
    if apart:
        live = {ident for ident in contracts if any(
            can_still_cover(ident, story_id, apart) for story_id in cited.get(ident, ()))}
        named = sorted(covered - live)
        if named:
            ctx["descoped_contracts"] = named
    for ident in sorted(set(contracts) - covered):
        # ORCH-615: when a story of the cycle lists the uncovered contract in
        # its `contracts`, the title names every listing story (in id order)
        # and the form that cures the finding — a schedule fix step reads the
        # title and knows the file to write the criterion in. The key, the
        # location, the owner and the category stay as they are.
        listers = [(story["id"], story["rel"]) for story in ctx["stories"]
                   if ident in [str(one) for one in (story["meta"].get("contracts") or [])]]
        # co-final-spec-10-C1-1: `listing` holds the stories that list the
        # contract and can still cover it. A done story that closed no later
        # than the contract's last change, and a descoped story, are named by
        # no file: the title sends no writer into a story that cannot cover.
        listing = [(sid, rel) for sid, rel in listers
                   if can_still_cover(ident, sid, apart)]
        head = f"the contract {ident} of the delta has no covering criterion"
        title = head
        if listers:
            form = f"`### AC-<N> ({ident})`"
            if listing:
                verb = "lists" if len(listing) == 1 else "list"
                whole = (
                    f"{head}: {', '.join(one[0] for one in listing)} {verb} it: "
                    f"write {form} in {', '.join(one[1] for one in listing)}"
                )
                # r2-C1-2: the title is bounded here; a longer text is cut by
                # planlib.finding at 160 characters, inside the ids or the
                # files, and every reader of `title` loses the rest.
                title = whole if len(whole) <= 160 else _bounded_cover_title(
                    head, listing, verb, form)
            else:
                title = (f"{head}: none can still cover it: "
                         f"a draft story of the cycle must cite it: {form}")
        findings.append(PL.finding(
            contracts[ident], "P-COVER:uncovered",
            title,
            owner, category="coverage",
        ))
    return findings


def _p_story(ctx) -> list[dict]:
    """A standard-route cycle that holds no story does not pass the
    whole-plan measure (ORCH-476): a passing gate with zero stories would
    make the frame's stage ``schedule`` read done, the outline would be
    skipped for good and ``retry`` on blocked.plan would run the same survey.
    A route that plans no story — a fast route's story is admitted by
    ``--story``, a maintenance cycle owes none — is no finding."""
    from ..state.cycles import cycle_read

    record = cycle_read(ctx["root"], ctx["cycle"]) or {}
    kind = str(record.get("kind", "") or "")
    route = str(record.get("route", "standard") or "standard")
    if not (kind in ("product", "feature") and route == "standard"):
        return []
    if ctx["stories"]:
        return []
    return [PL.finding(
        f".factory/cycles/{ctx['cycle']}/cycle.json", "P-STORY:no_story",
        "the cycle has no story: outline it", PL.owner_of("stories"),
        category="coverage",
    )]


def _p_cite(ctx) -> list[dict]:
    """A criterion cites an id no contract artifact defines, in both scopes
    (WR-gate-plan-C1-1): the fast-route ``--story`` measure refuses such a
    story, as gate-plan.md's sentence says. The citations are those of
    ``ctx['stories']``, so every citing story's rel is at hand: one finding
    per citing story and unknown id, titled with the story
    (fix-gate-plan-C1-1), located at it and carrying the id as its subject —
    two cited ids are two findings with two keys (WR-gate-plan-26). A piece
    of a heading's parenthesis that is no contract id at all is no unknown
    contract: it answers ``P-CITE:not_an_id`` (ORCH-635). On the story scope
    the check also answers ``P-CITE:no_criterion`` (ORCH-615): by the one
    definition ``criteria_unread``, a story of a kind with a tests stage that
    holds no ``### AC-<N>`` heading at all is refused here, at the writer's
    own gate, before the whole plan's measure fails on P-COVER."""
    from ..state.artifacts import (
        ArtifactError,
        criteria_unread,
        is_contract_id,
        load_artifact,
    )

    defined = ctx["defined_contracts"]
    owner = PL.owner_of("stories")
    rel_of = {story["id"]: story["rel"] for story in ctx["stories"]}
    findings: list[dict] = []
    bodies: dict[str, str] = {}

    def body_of(story_id: str) -> str:
        if story_id not in bodies:
            try:
                bodies[story_id] = load_artifact(ctx["root"], story_id).body
            except ArtifactError:
                bodies[story_id] = ""
        return bodies[story_id]

    for ident in sorted(ctx["citations"]):
        if ident in defined:
            continue
        if not is_contract_id(ident):
            # The parenthesis holds contract ids and nothing else (ORCH-635):
            # the piece is no id of the contract kind, so it is a remark, and
            # the answer names the heading and the bare form. One finding a
            # story and a piece; the key, the location and the subject move
            # from unknown_contract's in nothing. The sentence is the one
            # definition's: criteria_unread answers not_an_id for the citing
            # story's own heading, and the finding is that answer prefixed
            # with the story — the predicate and the sentence each hold one
            # home (ORCH-635, second-round point ii).
            for story_id in sorted(set(ctx["citations"][ident])):
                sentence = next(
                    (one for code, one in
                     criteria_unread({}, body_of(story_id), tests_stage=False)
                     if code == "not_an_id" and f'"{ident}"' in one),
                    "")
                findings.append(PL.finding(
                    rel_of[story_id],
                    "P-CITE:not_an_id",
                    f"{story_id}: {sentence}",
                    owner, category="coverage", subject=ident))
            continue
        for story_id in sorted(set(ctx["citations"][ident])):
            findings.append(PL.finding(
                rel_of[story_id],
                "P-CITE:unknown_contract",
                f"{story_id} cites {ident} in a criterion, and no contract of the "
                "project defines it",
                owner, category="coverage", subject=ident))
    story = ctx.get("story")
    if story is not None:
        # ORCH-615, the story scope alone: the whole-plan measure gains no
        # failure by this, so a plan the whole gate passes today passes.
        kind = PL.kind_row(str(story["meta"].get("kind", "") or ""))
        stage = bool(str(kind.get("tests_agent", "") or ""))
        for code, sentence in criteria_unread(dict(story["meta"]), body_of(story["id"]), tests_stage=stage):
            if code == "no_criterion":
                findings.append(PL.finding(
                    story["rel"], "P-CITE:no_criterion", f"{story['id']}: {sentence}",
                    owner, category="coverage"))
    return findings


def _p_graph(ctx) -> list[dict]:
    owner = PL.owner_of("stories")
    ids = {story["id"] for story in ctx["stories"]}
    edges: dict[str, list[str]] = {}
    for story in ctx["stories"]:
        edges[story["id"]] = PL.depend_ids(story["meta"])
    findings: list[dict] = []
    for story in ctx["stories"]:
        for dep in edges[story["id"]]:
            if dep not in ids and not ctx["done"](dep):
                findings.append(PL.finding(
                    story["rel"], "P-GRAPH:dangling",
                    f"{story['id']} depends on {dep}, which is neither in the cycle "
                    "nor done", owner, category="traceability", subject=dep))
    state: dict[str, int] = {}

    def visit(node: str, stack: list[str]) -> None:
        if state.get(node) == 1:
            if node in stack:
                ring = " -> ".join([*stack[stack.index(node):], node])
                findings.append(PL.finding(
                    # the key carries the ring's members, so two separate
                    # rings are two findings (not one deduplicated away)
                    f"ring: {ring}", "P-GRAPH:ring",
                    f"the dependency graph has a ring: {ring}", owner,
                    category="traceability"))
            return
        if state.get(node) == 2:
            return
        state[node] = 1
        for dep in edges.get(node, ()):
            visit(dep, [*stack, node])
        state[node] = 2

    for story_id in sorted(edges):
        visit(story_id, [])
    return _unique_findings(findings)


def _p_size(ctx) -> list[dict]:
    findings: list[dict] = []
    for story in ctx["stories"]:
        points = story["meta"].get("points")
        if points in (None, ""):
            findings.append(PL.finding(
                story["rel"], "P-SIZE:absent",
                f"{story['id']} has no points; split it until a story counts at most "
                f"{PL.STORY_POINTS_MAX}", PL.owner_of("stories"), category="traceability"))
            continue
        try:
            value = int(points)
        except (TypeError, ValueError):
            findings.append(PL.finding(
                story["rel"], "P-SIZE:unreadable", f"{story['id']} has points "
                f"{points!r}, not a number", PL.owner_of("stories"), category="traceability"))
            continue
        if value > PL.STORY_POINTS_MAX:
            findings.append(PL.finding(
                story["rel"], "P-SIZE:too_big",
                f"{story['id']} is worth {value} points, over the {PL.STORY_POINTS_MAX} "
                "a story may carry; split it", PL.owner_of("stories"),
                category="traceability"))
    return findings


def _p_demo(ctx) -> list[dict]:
    """A demo story needs a product that starts (ORCH-421): a story of the
    cycle whose frontmatter says ``demo: true``, in a project whose
    ``[commands] run`` is empty — the plan's survey having applied an
    approved toolchain file before this gate runs — is a finding for the
    story-writer, so it is repaired in the plan's own fix step and not after
    the story is built. One predicate with P-SCEN's reason
    (``schedule.nothing_to_start``), never two spellings."""
    from .schedule import nothing_to_start

    if not nothing_to_start(ctx["root"]):
        return []
    findings: list[dict] = []
    for story in ctx["stories"]:
        if story["meta"].get("demo") is True:
            findings.append(PL.finding(
                story["rel"], "P-DEMO:nothing_to_start",
                f"{story['id']} is `demo: true` and the project has nothing to "
                "start: write `demo: false`, so the criteria are shown by their "
                "tests, or have `commands.run` set first",
                PL.owner_of("stories"), category="traceability"))
    return findings


def _p_text(ctx) -> list[dict]:
    from ..state.artifacts import ArtifactError, load_artifact

    findings: list[dict] = []
    skeleton = _skeleton_lines()
    for story in ctx["stories"]:
        title = str(story["meta"].get("title", "") or "")
        if not title.strip():
            findings.append(PL.finding(
                story["rel"], "P-TEXT:title", f"{story['id']} has an empty title",
                PL.owner_of("stories"), category="traceability"))
        try:
            artifact = load_artifact(ctx["root"], story["id"])
        except ArtifactError:
            continue
        lines = artifact.body.splitlines()
        for index, line in enumerate(lines):
            stripped = line.strip()
            if not stripped:
                continue
            if stripped.startswith("#"):
                if stripped.startswith(_AC_HEADINGS):
                    # "under it" is everything up to the next heading: a
                    # blank line right after the heading is ordinary
                    # Markdown, not an empty criterion (D7)
                    under = ""
                    for follower in lines[index + 1:]:
                        follower_stripped = follower.strip()
                        if follower_stripped.startswith("#"):
                            break  # the next heading arrived: nothing under
                        if follower_stripped:
                            under = follower_stripped
                            break
                    if not under:
                        # the criterion's id is the subject: two empty
                        # criteria are two findings with two keys, and the
                        # failure lines name which one to write — the id as
                        # the story writes it, never the whole heading line
                        # with its hashes and cited contract, and never
                        # capitalized out of the story's own casing
                        # (fix-gate-plan-C2-1)
                        criterion = stripped.lstrip("#").strip().split()[0].rstrip(":")
                        findings.append(PL.finding(
                            story["rel"], "P-TEXT:empty_criterion",
                            f"{story['id']} has a criterion {criterion} "
                            "with no text under it", PL.owner_of("stories"),
                            category="traceability", subject=criterion))
                continue
            if stripped in skeleton:
                findings.append(PL.finding(
                    story["rel"], "P-TEXT:placeholder",
                    f"{story['id']} carries the skeleton line {stripped!r}; write it",
                    PL.owner_of("stories"), category="traceability", subject=stripped))
    return _unique_findings(findings)


def _skeleton_lines() -> tuple[str, ...]:
    """The non-heading body lines of the shipped story skeleton (D7); read
    once, out of the shipped template — never retyped here."""
    global _SKELETON_LINES
    if _SKELETON_LINES:
        return _SKELETON_LINES
    path = Path(__file__).resolve().parents[3] / "templates" / "story.md"
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        # the skeleton is a shipped file: unreadable, the gate cannot
        # measure — it never retypes the template's lines (5.1, WR-gate-plan-23)
        raise PL.PlanRefused("no_skeleton",
                             f"the story template {path} cannot be read: {exc}") from exc
    # The body is everything after the second ``---`` of the frontmatter.
    body = text.split("---", 2)[-1] if text.count("---") >= 2 else text
    lines = [
        stripped
        for line in body.splitlines()
        for stripped in (line.strip(),)
        if stripped and not stripped.startswith("#")
    ]
    _SKELETON_LINES = tuple(lines)
    return _SKELETON_LINES


def lack_of(lack: str) -> tuple[str, str]:
    """A lack's member and bare name: ``api: scaffold`` names the member
    ``api`` (fix-scaffold-lack-C1-3), a plain lack names no member."""
    member, sep, bare = str(lack).partition(": ")
    if sep and bare:
        return member, bare
    return "", str(lack)


def planned_lacks(root, config, measured_suite: str = "") -> list[str]:
    """The readiness lacks of one measure (D9), the one place the route's
    ``_measure``, the plan gate's ``_p_ready`` and the metrics' ``lacks``
    read them. At a hub they are measured once a ``[[repo]]`` entry — with
    the member's own root, head, paths and commands
    (fix-scaffold-lack-C1-3) — and a lack is named for its member
    (``api: scaffold``), the chore that meets it carrying ``repo:``. An
    entry the measure cannot read — a member whose path leaves the project
    (the widening's ORCH-428), one not cloned (``member_missing``, M4) and
    one that is no checkout (``not_a_repository``) — raises the designed
    :class:`PL.PlanRefused` naming the member, never a pass that measures
    the entry's lacks away: the plan gate answers
    ``P-READY:unmeasurable``, the route ``ok`` false (the widening's
    widen-hub-gates-r2-C1-2). Behind the measure, a member's ``ci`` lack
    leaves the list when that member's own CI chore stands delivered at the
    hub (P3REQ-03); a story or a closure that cannot be read lifts nothing,
    and a tree that is no hub answers the measure alone."""
    from ..hub import entries, is_hub

    if not is_hub(config) or not entries(config):
        return PL.lacks(root, config, measured_suite=measured_suite)
    measured = _members_lacks(root, config, measured_suite)
    return _drop_delivered_ci(root, config, measured)


def _members_lacks(root, config, measured_suite: str) -> list[str]:
    """The measured lacks of a hub's members, member by member: the base's
    measure under a name of its own (P3REQ-03), byte for byte, so the lift
    stands behind it and never moves it."""
    from ..hub import HubError, entries
    from ..state import hub as SH

    found: list[str] = []
    for entry in entries(config):
        name = str(entry.get("name", ""))
        try:
            site = SH.site(root, name, config=config)
        except HubError as exc:
            raise PL.PlanRefused("member_path", exc.message) from None
        found.extend(f"{name}: {one}"
                     for one in PL.lacks(site.git, site.config,
                                         measured_suite=measured_suite))
    return found


def _drop_delivered_ci(root, config, measured: list[str]) -> list[str]:
    """The measured lacks with each member's ``ci`` lack taken out where
    that member's own CI chore stands delivered at the hub (P3REQ-03). The
    chore is a story of the hub that meets the plan gate's own row in full
    (:func:`_met_chore`'s asks, which the row reads again for the key: of
    the standing epic E-0 by its id's group or its folder, status not
    ``dropped``, kind ``chore``, resolved method ``ci``, and ``repo:``
    exactly the member's name) and whose delivery is merged by the story's
    own closure as ``decisions.story_done`` reads it. A story file or a
    closure that cannot be read lifts nothing, and no fault of this read
    moves an exit: the measured list answers then, as measured. Nothing
    else of the list moves: no lack is added, no other lack is taken out,
    the order stays."""
    wanted: set[str] = set()
    for lack in measured:
        member, bare = lack_of(lack)
        if member and bare == "ci":
            wanted.add(member)
    if not wanted:
        return measured

    import re

    from ..state.catalogue import entries
    from ..state.decisions import story_done

    try:
        row = _registry_story_row()
        raw = row.get("id", "") if isinstance(row, dict) else ""
        pattern = re.compile(str(raw)) if raw else None
    except Exception:  # a registry row that cannot be read lifts nothing
        return measured

    def in_epic(story_id: str, rel: str) -> bool:
        matched = pattern.match(story_id) if pattern else None
        return (bool(matched) and matched.group(1) == "0") \
            or rel.startswith(".factory/stories/E-0/")

    delivered: set[str] = set()
    try:
        for entry in entries(root, "story"):
            member = ""
            try:
                meta = entry.frontmatter if isinstance(entry.frontmatter,
                                                       dict) else {}
                if str(meta.get("status", "")) == "dropped":
                    continue
                story_id = str(entry.id or meta.get("id", ""))
                if not in_epic(story_id, entry.rel):
                    continue
                if str(meta.get("kind", "")) != "chore":
                    continue
                if PL.impl_method(meta) != PL.READINESS["ci"]:
                    continue
                member = str(meta.get("repo", ""))
                if member not in wanted:
                    continue
                if not story_done(root, story_id):
                    continue
            except Exception:  # one story that cannot be read lifts nothing
                continue
            delivered.add(member)
    except Exception:  # a store that cannot be read lifts nothing at all
        return measured
    if not delivered:
        return measured
    return [lack for lack in measured
            if not (lack_of(lack)[1] == "ci" and lack_of(lack)[0] in delivered)]


def _p_ready(ctx) -> list[dict]:
    findings: list[dict] = []
    try:
        wanted = planned_lacks(ctx["root"], ctx["config"],
                               measured_suite=ctx.get("measured_suite", ""))
    except PL.PlanRefused as exc:
        return [PL.finding(".factory/stories", "P-READY:unmeasurable", str(exc),
                           PL.owner_of("stories"), category="traceability")]
    for lack in wanted:
        if not _met_chore(ctx, lack):
            # the finding's key carries the lack, so two lacks read as two
            # findings by whoever keys on the key (WR-gate-plan-26); a
            # member's lack names the member and asks the chore for repo:
            # (fix-scaffold-lack-C1-3)
            member, bare = lack_of(lack)
            where = (
                f"the member {member} lacks {bare}: add a chore story in E-0 "
                f"with impl_method: {PL.READINESS[bare]} and repo: {member}"
                if member else
                f"the project lacks {lack}: add a chore story in E-0 with "
                f"impl_method: {PL.READINESS[bare]}")
            findings.append(PL.finding(
                f"lack: {lack}", "P-READY:no_chore", where,
                PL.owner_of("stories"), category="traceability"))
    return findings


def _met_chore(ctx, lack: str) -> bool:
    """A draft or done ``chore`` of epic ``E-0`` whose resolved method is
    the lack's (D9); any other story does not meet it (T12's break). E-0 is
    the standing epic (state.md 2.1): its stories carry ids of group ``0``
    (``S-0.NN`` — the pattern is the shipped registry's) or sit under
    ``.factory/stories/E-0/``. A chore of this cycle counts draft or done;
    a chore of an earlier cycle counts when it is done
    (``decisions.story_done``). A member's lack (``api: scaffold``,
    fix-scaffold-lack-C1-3) is met only by a chore that carries ``repo:``
    with the member's name."""
    import re

    from ..state.catalogue import entries
    from ..state.decisions import story_done

    member, bare = lack_of(lack)
    pattern = None
    row = _registry_story_row()
    raw = row.get("id", "") if isinstance(row, dict) else ""
    if raw:
        pattern = re.compile(str(raw))

    def in_epic(story_id: str, rel: str) -> bool:
        matched = pattern.match(story_id) if pattern else None
        return (bool(matched) and matched.group(1) == "0") \
            or rel.startswith(".factory/stories/E-0/")

    for entry in entries(ctx["root"], "story"):
        meta = entry.frontmatter if isinstance(entry.frontmatter, dict) else {}
        if str(meta.get("status", "")) == "dropped":
            continue
        story_id = str(entry.id or meta.get("id", ""))
        if not in_epic(story_id, entry.rel):
            continue
        if str(meta.get("kind", "")) != "chore":
            continue
        if PL.impl_method(meta) != PL.READINESS[bare]:
            continue
        if member and str(meta.get("repo", "")) != member:
            continue
        if str(meta.get("cycle", "")) == ctx["cycle"] or story_done(ctx["root"], story_id):
            return True
    return False


def _registry_story_row() -> dict:
    """The ``[story]`` row of the shipped artifacts registry."""
    from ..policy import load as load_policy

    row = load_policy("artifacts").get("story", {})
    return row if isinstance(row, dict) else {}


def _p_waves(ctx) -> list[dict]:
    if ctx.get("for_schedule"):
        # the schedule job is about to store the fresh layout: its own
        # staleness is not a finding there (the remedy cannot demand itself)
        return []
    stored = ctx["waves"]
    if not stored:
        return []
    from .schedule import layer_now

    try:
        computed = layer_now(ctx["root"], ctx["cycle"])
    except ValueError as exc:
        return [PL.finding(".factory/stories", "P-WAVES:layers", str(exc),
                           PL.owner_of("stories"), category="traceability")]
    # an emptied wave is a move's footprint, not staleness (P4's ``moved``)
    stored_kept = {wave: ids for wave, ids in stored.items() if ids}
    computed_kept = {wave: ids for wave, ids in computed.items() if ids}
    if computed_kept == stored_kept:
        return []
    return [PL.finding(
        ".factory/cycles", "P-WAVES:stale",
        "the stored schedule is stale; run vsdd plan schedule again",
        PL.owner_of("stories"), category="traceability",
    )]


def _scen_repair(ctx, wave: str) -> str:
    """The repair clause of P-SCEN:uncovered: the scenario the product-owner
    writes, named for the contracts the wave's stories cite, sorted ids —
    the ids a fixing product-owner writes a scenario for. Always at least
    one: a wave citing no contract at all is self-sufficient and never
    reaches the sentence (D13, ``_wave_self_sufficient``)."""
    stories = {story["id"] for story in ctx["stories_by_wave"].get(wave, [])}
    cited = sorted({
        str(one)
        for story in ctx["stories"]
        if story["id"] in stories
        for one in (story["meta"].get("contracts") or ())
    })
    named = ", ".join(cited) or "the wave's contracts"
    return f"the product-owner writes one for {named}"


def _p_scen(ctx) -> list[dict]:
    from .schedule import nothing_to_start

    waves = ctx["waves"]
    if not waves:
        return []
    assigned = ctx["scenario_assigned"]
    if nothing_to_start(ctx["root"]):
        # the recorded reason "nothing to start" (ORCH-427, way A): the
        # assignment answers no scenario for any wave, and no wave is
        # `uncovered` where the product has nothing to start
        return []
    findings: list[dict] = []
    for wave in sorted(waves):
        if assigned.get(wave):
            continue
        if _wave_self_sufficient(ctx, wave):
            continue
        findings.append(PL.finding(
            ".factory/holdout", "P-SCEN:uncovered",
            f"the wave {wave} has no hidden scenario; {_scen_repair(ctx, wave)} "
            "(no scenario covers the wave, and no later wave's scenario "
            "cites one of its contracts)", "product-owner", category="coverage",
            subject=wave))
    return findings


def _wave_self_sufficient(ctx, wave: str) -> bool:
    """D13: a wave with no scenario is explained when its stories cite no
    contract at all, or when a scenario **assigned to a later wave** cites
    one of its contracts. A scenario assigned to no wave — one whose
    contracts no wave builds — excuses nothing (WR-gate-plan-26)."""
    stories = {story["id"] for story in ctx["stories_by_wave"].get(wave, [])}
    cited: set[str] = set()
    for story in ctx["stories"]:
        if story["id"] in stories:
            cited |= {str(one) for one in (story["meta"].get("contracts") or ())}
    if not cited:
        return True
    order = sorted(ctx["waves"])
    mine = order.index(wave) if wave in order else -1
    for later in order[mine + 1:]:
        for ident in ctx["scenario_assigned"].get(later, []):
            if ctx["scenario_contracts"].get(ident, set()) & cited:
                return True
    return False


def _unique_findings(findings: list[dict]) -> list[dict]:
    seen: set[str] = set()
    out: list[dict] = []
    for one in findings:
        if one["key"] in seen:
            continue
        seen.add(one["key"])
        out.append(one)
    return out


def _h_repo(ctx) -> list[dict]:
    """H-REPO (the widening's hub-gates, 3.2): at a hub each story names an
    entry and, on a fast route, one of the delta's members."""
    from . import hubgate

    return hubgate.plan_rows(ctx)


def _cross_repo(root, cycle: str) -> list[str]:
    """The ``cross_repo`` members of the cycle's routed delta, as the
    ``feature`` closure holds them; ``[]`` without one."""
    from ..state.cycles import closure_read

    closure = closure_read(root, cycle, "feature", "") or {}
    delta = closure.get("delta") or {}
    cross = delta.get("cross_repo") if isinstance(delta, dict) else []
    return [str(one) for one in cross] if isinstance(cross, list) else []


def _flags_outcome(ctx) -> object:
    """The flag checks' one Outcome for this context, measured once (plan
    widen/wave-3/flags-plan.md 3.1). ``--story`` judges that story and the
    records it owns or names (plan D8). At a hub the flag checks measure
    once a member — the story's, over ``site.git``; a cycle-level plan at a
    hub measures every member, each finding named for it (the widening's
    hub-gates, 3.2, WR-hub-gates-13)."""
    if "flags_outcome" not in ctx:
        from ..flags import plan_checks as PC

        story = ctx.get("story")
        member = _member_of(ctx)
        if story or member:
            ctx["flags_outcome"] = PC.plan(
                ctx["root"], ctx["cycle"],
                story=str(story["id"]) if story else "", repo=member)
            return ctx["flags_outcome"]
        members = _hub_names(ctx)
        if members is None:
            ctx["flags_outcome"] = PC.plan(ctx["root"], ctx["cycle"])
            return ctx["flags_outcome"]
        from ..flags.plan_checks import Outcome
        from ..hub import HubError
        from ..state import hub as SH

        findings: list = []
        metrics: dict = {}
        # F-READY runs only while the flags state is on, and only its rows
        # read the member's site (finding co-final-product-433-C1-2): while
        # the state is off the site is left to PC.plan, so a member the
        # plan's own rows answer is not named a second time here. Resolved
        # once, before any row runs, while the state is on (the rider of
        # widen-hub-gates-r2-C2-1): a member's own fault — a member not
        # cloned (M4), one that is no checkout, an entry whose path is
        # refused — is the designed unmeasured finding naming the member,
        # never a crash.
        state, _flags = PC.flags_state(ctx["config"])
        for name in members:
            one = None
            if state == "on":
                try:
                    SH.site(ctx["root"], name, config=ctx["config"])
                except HubError as exc:
                    one = PC.member_outcome(name, exc, ctx["config"],
                                            check="F-READY")
            if one is None:
                one = PC.plan(ctx["root"], ctx["cycle"], repo=name)
            findings.extend(PC.member_titled(name, row) for row in one.findings)
            ran = set(metrics.get("ran") or ()) | set(one.metrics.get("ran") or ())
            metrics.update(dict(one.metrics, ran=sorted(ran)))
        metrics["members"] = list(members)
        ctx["flags_outcome"] = Outcome(tuple(findings), metrics)
    return ctx["flags_outcome"]


def _hub_names(ctx) -> list | None:
    """The members of a hub, ``None`` in a single project — the flag checks
    once a member (the widening's WR-hub-gates-13)."""
    from ..hub import is_hub, names

    root = ctx.get("root")
    config = ctx.get("config")
    if config is None:
        from pathlib import Path

        from ..config import ConfigError, load as _load

        try:
            config = _load(Path(root) / ".factory" / "factory.toml")
        except (ConfigError, OSError):
            return None
    if not is_hub(config):
        return None
    return list(names(config))


def _member_of(ctx) -> str:
    """The member the plan measures once (the story's ``repo``) at a hub."""
    story = ctx.get("story")
    if story is None:
        return ""
    return str((story.get("meta") or {}).get("repo", "") or "")


def _flags_rows(ctx, check: str) -> list[dict]:
    outcome = _flags_outcome(ctx)
    return [one for one in outcome.findings if one["key"].startswith(f"{check}:")]


def _f_record(ctx) -> list[dict]:
    """F-RECORD's plan part (tables/flag-checks.toml)."""
    return _flags_rows(ctx, "F-RECORD")


def _f_require(ctx) -> list[dict]:
    """F-REQUIRE (tables/flag-checks.toml)."""
    return _flags_rows(ctx, "F-REQUIRE")


def _f_ready(ctx) -> list[dict]:
    """F-READY (tables/flag-checks.toml)."""
    return _flags_rows(ctx, "F-READY")


#: The plan checks, ordered ``(id, scopes, fn)`` (plan gate-plan.md 3.3):
#: ``scopes`` says the measurements that run it — the whole plan, one story,
#: or a story on a fast route only. Assembled once ``gate_plan`` is imported;
#: the one home of the rows. The three flag rows are last (plan
#: widen/wave-3/flags-plan.md 3.1), both scopes.
PLAN_CHECKS: tuple = (
    ("P-VALID", ("both",), _p_valid),
    ("P-APPROVED", ("both",), _p_approved),
    ("P-COVER", ("plan",), _p_cover),
    ("P-STORY", ("plan",), _p_story),
    ("P-CITE", ("both",), _p_cite),
    ("P-GRAPH", ("plan",), _p_graph),
    ("P-SIZE", ("both",), _p_size),
    ("P-TEXT", ("both",), _p_text),
    ("P-DEMO", ("both",), _p_demo),
    ("P-READY", ("plan",), _p_ready),
    ("P-ROUTE", ("story", "fast"), _p_route),
    ("P-ORDER", ("story", "fast"), _p_order),
    ("P-WAVES", ("plan", "waves"), _p_waves),
    ("P-SCEN", ("plan", "waves"), _p_scen),
    ("F-RECORD", ("both",), _f_record),
    ("F-REQUIRE", ("both",), _f_require),
    ("F-READY", ("both",), _f_ready),
    ("H-REPO", ("both",), _h_repo),
)


# --------------------------------------------------------------------------
# Evaluation


def _run_checks(ctx, scopes: tuple[str, ...]) -> tuple[list[dict], list[str]]:
    findings: list[dict] = []
    failures: list[str] = []
    for check_id, check_scopes, fn in PLAN_CHECKS:
        if not any(scope in check_scopes for scope in scopes):
            continue
        if "waves" in check_scopes and not ctx["waves"]:
            continue
        rows = fn(ctx)
        findings.extend(rows)
        failures.extend(one["title"] for one in rows)
    return findings, failures


def evaluate(project, cycle: str, *, for_schedule: bool = False,
             measured_suite: str = "",
             waves: dict | None = None) -> tuple[bool, list[dict], list[str], dict]:
    """The plan checks over the whole cycle (plan gate-plan.md 3.3): passed,
    the findings, the failure lines, and the metrics but for
    ``findings_total``. Shared by the command and the schedule job; the job
    evaluates ``for_schedule``, which silences the staleness finding its own
    run is about to cure, and passes the baseline suite it measured, which
    the readiness lacks read (D9: a measured suite ``none`` or
    ``no_report`` is the harness lack). ``waves`` — the schedule job passes
    the layout it is about to store — is judged instead of the stored waves,
    which a first schedule has none of: the wave rows, the stories by wave
    and the scenario assignment read it, so P-SCEN measures the coverage of
    the layout that will be stored, not of a layout that is not there
    (fix-gate-plan-C2-2)."""
    from ..state.decisions import story_done
    from ..state.store import root_of

    root = Path(root_of(project))
    config = _config(root)
    stories = PL.stories_of(root, cycle)
    closure = _plan_closure(root, cycle)
    if waves is None:
        waves = (closure.get("waves") or {}) if closure else {}
    from .schedule import scenario_assignment, scenario_contracts_by_id
    from .schedule import stories_by_wave

    layer_rows = _layer_rows(root, cycle, stories)
    done = lambda story_id: story_done(root, story_id)  # noqa: E731
    assigned, _unassigned = scenario_assignment(root, waves, stories)
    ctx = {
        "root": root,
        "config": config,
        "cycle": cycle,
        "stories": stories,
        "cycle_stories": stories,
        "waves": waves,
        "done": done,
        "cover_contracts": cover_contracts(root, cycle),
        "defined_contracts": _all_contracts(root),
        "citations": _citations(root, stories),
        "stories_by_wave": stories_by_wave(waves, stories),
        "scenario_contracts": scenario_contracts_by_id(root),
        "scenario_assigned": assigned,
        "layer_rows": layer_rows,
        "route": "",
        "story": None,
        "for_schedule": for_schedule,
        "measured_suite": measured_suite,
    }
    findings, failures = _run_checks(ctx, ("both", "plan", "waves"))
    admitted = sum(1 for one in stories if PL.admitted_by(root, cycle, one["id"]))
    estimate = estimate_of(layer_rows, root, config, stories)
    scheduled = bool(waves) and not any(
        one["key"].startswith("P-WAVES") for one in findings
    )
    metrics = {
        "scheduled": bool(scheduled),
        "stories": len(stories),
        "waves": len(waves),
        "estimate": estimate,
        "lacks": _lacks_safe(root, config, measured_suite=measured_suite),
        "admitted": admitted,
        "missing": _missing(root, cycle),
    }
    # The flag checks' nine keys (plan widen/wave-3/flags-plan.md 3.1), one
    # statement of its own after metrics is built.
    metrics["flags"] = dict(_flags_outcome(ctx).metrics)
    # ORCH-726: the contracts of the cover set whose only cover is a descoped
    # story's criterion, named where the cover check drew no finding; the key
    # stands only where a name stands.
    if ctx.get("descoped_contracts"):
        metrics["descoped"] = list(ctx["descoped_contracts"])
    return not findings, findings, failures, metrics


def _lacks_safe(root, config, *, measured_suite: str = "") -> list[str]:
    try:
        return planned_lacks(root, config, measured_suite=measured_suite)
    except PL.PlanRefused:
        return []


def _plan_closure(root, cycle: str) -> dict:
    from ..state.cycles import closure_read

    return closure_read(root, cycle, "plan", "") or {}


def _layer_rows(root, cycle, stories) -> dict[str, dict]:
    from ..state.decisions import story_done

    rows: dict[str, dict] = {}
    for story in stories:
        meta = story["meta"]
        admitted = PL.admitted_by(root, cycle, story["id"])
        if admitted and admitted != "plan":
            continue  # a story admitted by another run is in no wave (D11)
        rows[story["id"]] = {
            "priority": PL.priority(meta),
            "depends_on": PL.depend_ids(meta),
            "kind": str(meta.get("kind", "")),
            "method": PL.impl_method(meta),
            "done": story_done(root, story["id"]),
        }
    return rows


def estimate_of(layer_rows: dict, root, config, stories) -> dict:
    """D5: a story counts 4, 1 for a tests stage, ``convergence.passes`` for
    its passes, 1 if ``demo``; plus 3 a wave."""
    from .schedule import estimate

    rows = {}
    for story in stories:
        kind = PL.kind_row(str(story["meta"].get("kind", "")))
        rows[story["id"]] = {
            "tests_stage": bool(str(kind.get("tests_agent", "") or "")),
            "demo": bool(story["meta"].get("demo")),
        }
    from ..config import ConfigError

    try:
        limit = int(config.get("limits", "stories_per_wave_run"))
    except (ConfigError, TypeError, ValueError):
        limit = PL.DEFAULT_STORIES_PER_WAVE
    waves = _count_waves(layer_rows, root, limit)
    waves_map = {f"W-{n:02d}": [] for n in range(1, waves + 1)}
    return estimate(rows, waves_map, config)


def _count_waves(layer_rows: dict, root, limit: int) -> int:
    """How many waves the plan needs (D11): a dependency ``story_done``
    holds — delivered in an earlier cycle, or admitted elsewhere and
    delivered — and meets the stories that name it (WR-gate-plan-4)."""
    from .schedule import done_ids, layer

    done = done_ids(root, layer_rows)
    try:
        computed = layer(layer_rows, fixed={}, done=done, limit=limit)
    except ValueError:
        return 0
    return len(computed)


def _missing(root, cycle: str) -> list[str]:
    """P-CL-R3: the needs of the stored route that no admitted story answers.
    A member's item (its ``repo`` naming the member, the widening's
    widen-hub-gates-r2-C1-1) is met by an admitted chore that carries the
    member's ``repo:``; a bare need keeps the base rule — any admitted
    chore of the lack's method. At a hub the member is named in the list
    (``api: scaffold``, the lack's own form, widen-hub-gates-r2-C1-1): two
    members that lack the same need read as two lines, and the reader says
    which member's chore is missing."""
    delta = PL.stored_delta(root, cycle)
    readiness = delta.get("readiness")
    if not isinstance(readiness, list):
        return []
    missing: list[str] = []
    for item in readiness:
        if not isinstance(item, dict):
            continue
        need = str(item.get("need", ""))
        if need not in PL.READINESS:
            continue
        repo = str(item.get("repo", "") or "")
        if not _admitted_chore(root, cycle, need, repo):
            missing.append(f"{repo}: {need}" if repo else need)
    return missing


def _admitted_chore(root, cycle: str, lack: str, repo: str = "") -> bool:
    for story in PL.stories_of(root, cycle):
        if str(story["meta"].get("kind", "")) != "chore":
            continue
        if PL.impl_method(story["meta"]) != PL.READINESS[lack]:
            continue
        if repo and str(story["meta"].get("repo", "")) != repo:
            continue
        if PL.admitted_by(root, cycle, story["id"]):
            return True
    return False


# --------------------------------------------------------------------------
# The measurements


def _measure(project, subject: str, run: str, *, wait=None, retry="", cycle="") -> dict:
    del wait, retry
    from ..state.store import root_of

    root = Path(root_of(project))
    cycle_id = PL.cycle_of(root, run=run, cycle=cycle)
    passed, findings, failures, metrics = evaluate(root, cycle_id)
    sha = _digest_of(root, cycle_id)
    evidence_path = ""
    if sha:
        # the evidence record carries metrics.flags (plan
        # widen/wave-3/flags-plan.md 3.1; finding WR-flags-plan-12)
        from ..flags.plan_checks import evidence_form

        evidence_path = PL.stamp(
            root, gate=_GATE, subject=_GATE, sha=sha, passed=passed,
            evidence_metrics={"flags": evidence_form(metrics["flags"])})
    return PL.gate_result(
        _GATE, _GATE, sha,
        passed=passed,
        failures=failures,
        findings=findings,
        metrics=metrics,
        evidence=evidence_path,
    )


def _digest_of(root: Path, cycle: str) -> str:
    from ..state import digests

    rels = [story["rel"] for story in PL.stories_of(root, cycle)]
    rels = [rel for rel in rels if (root / rel).is_file()]
    if not rels:
        return ""
    # no handler here: a digest that fails is 5.1's row 2, ``ok: false``
    # with the class — never a passing answer whose record cannot be written
    return digests.digest(rels, root=root)


def _measure_story(project, story: str, run: str, *, wait=None, retry="",
                   cycle="") -> dict:
    """The ``--story`` measurement (plan gate-plan.md 3.3): one story judged
    with the plan's ``both`` checks and — on a fast route of a ``feature``
    run — the route's two, admitted when it passes (D10)."""
    from ..cli.dispatch import Refuse
    from ..state.runs import run_require
    from ..state.store import root_of

    del wait, retry
    if not story:
        raise Refuse("--story needs a story id")
    story_error = _story_error(story)
    if story_error:
        raise Refuse(story_error)
    if not run:
        raise Refuse("--story needs --run <id>")
    root = Path(root_of(project))
    run_record = run_require(root, run)
    cycle_id = str(run_record.get("cycle", ""))
    if cycle and cycle != cycle_id:
        raise Refuse(f"run {run} opened cycle {cycle_id!r}, not {cycle!r}")
    stories = PL.stories_of(root, cycle_id)
    chosen = next((one for one in stories if one["id"] == story), None)
    if chosen is None:
        from ..state.store import StoreRefused

        raise StoreRefused("story_not_in_cycle", f"no story {story!r} in cycle {cycle_id!r}")
    passed, findings, failures, metrics = _evaluate_story(root, cycle_id, chosen, run_record)
    unit = None
    if passed:
        unit, _admitted = _admit(root, cycle_id, story, run, run_record)
        if unit is not None:
            metrics["missing"] = _missing(root, cycle_id)
    sha = _digest_of(root, cycle_id)
    evidence_path = ""
    if sha:
        # the evidence record carries metrics.flags on the story scope too
        # (finding WR-flags-plan-12)
        from ..flags.plan_checks import evidence_form

        evidence_path = PL.stamp(
            root, gate=_GATE, subject=story, sha=sha, passed=passed,
            evidence_metrics={"flags": evidence_form(metrics["flags"])})
    return PL.gate_result(
        _GATE, story, sha,
        passed=passed,
        failures=failures,
        findings=findings,
        metrics=metrics,
        evidence=evidence_path,
        unit=unit,
    )


def _story_error(story: str) -> str:
    from ..state.store import safe_segment

    if not safe_segment(story) or safe_segment(story) != story:
        return f"{story!r} is not a story id"
    return ""


def _evaluate_story(root, cycle: str, chosen: dict, run_record: dict) -> tuple:
    """3.3's scope column, kept: the rows whose scope holds ``both`` run over
    a context whose stories are the one chosen story — an unrelated broken
    story fails no other's ``--story`` — and P-ROUTE with P-ORDER run only
    on a fast route of a ``feature`` run (WR-gate-plan-2). The metrics may
    still come from the whole-plan measure."""
    _passed, _whole_findings, _whole_failures, metrics = evaluate(root, cycle)
    config = _config(root)
    route = PL.stored_route(root, cycle)
    ctx = {
        "root": root,
        "config": config,
        "cycle": cycle,
        "stories": [chosen],
        "cycle_stories": PL.stories_of(root, cycle),
        "waves": {},
        "done": lambda story_id: False,
        "cover_contracts": {},
        "defined_contracts": _all_contracts(root),
        "citations": _citations(root, [chosen]),
        "stories_by_wave": {},
        "scenario_contracts": {},
        "scenario_assigned": {},
        "layer_rows": {},
        "route": route,
        "story": chosen,
        "for_schedule": False,
        "measured_suite": "",
        "cross_repo": _cross_repo(root, cycle),
        # ORCH-763: the run the finding's first way on names, and what the
        # fast route's module check could not decide
        "run": str(run_record.get("id", "") or ""),
        "route_warnings": [],
        # fix-fast-route-story-contracts-C1-1: a run that holds the amendment
        # stores no analysis, so the module check is not asked in it
        "amendment": bool(run_record.get("amendment")),
    }
    findings, failures = _run_checks(ctx, ("both",))
    if str(run_record.get("workflow", "")) == "feature" and route in _FAST_ROUTES:
        story_findings, story_failures = _run_checks(ctx, ("story",))
        findings = [*findings, *story_findings]
        failures = [*failures, *story_failures]
    # ORCH-763: what the fast route's module check could not decide is said,
    # never a failure; the key stands only where a sentence does, so a story
    # the check decides whole answers as before, key for key.
    if ctx["route_warnings"]:
        metrics["route_warnings"] = list(ctx["route_warnings"])
    # The flag checks' nine keys for the story measure (plan
    # widen/wave-3/flags-plan.md 3.1), one statement of its own.
    metrics["flags"] = dict(_flags_outcome(ctx).metrics)
    # Advisory (ORCH-578): the whole-plan findings that still stand, named so
    # the story's fixer reads whether the finding it was sent for is cured,
    # at most 20, in the gate's order. A finding the holdout wall holds from
    # the story's fixer — a location under a .factory/holdout tree, the
    # P-SCEN rows among them — is left out, by the wall's one predicate
    # vsdd.state.steps.under_holdout, so the answer agrees with the wall
    # predicate the workflow reads (fix-plan-schedule-loop-C2-2).
    from ..state.steps import under_holdout
    metrics["plan_findings"] = [{"key": one["key"], "title": one["title"]} for one in _whole_findings if not under_holdout(str((one.get("location") or {}).get("path") or ""))][:20]
    return not failures, findings, failures, metrics


def _admit(root, cycle: str, story: str, run: str, run_record: dict):
    """D10: admission on a fast route of a ``feature`` run only. Run again,
    ``admit`` changes nothing and the same unit comes back (CL-R3 part 3);
    the second member says whether the admission ran."""
    if str(run_record.get("workflow", "")) != "feature":
        return None, False
    route = PL.stored_route(root, cycle)
    if route not in _FAST_ROUTES:
        return None, False
    from ..state.admission import admit

    unit = admit(root, cycle=cycle, story=story, run=run, admitted_by=run)
    return unit, True


def items(project, workflow, subject, cycle: str = "") -> list[str] | None:
    """P8: the sorted ids of one open cycle's stories; ``None`` when no one
    cycle is open. ``cycle`` names the cycle the verdict judges: the read is
    that cycle's stories, so a hotfix cycle open beside the judged one
    leaves the list readable (ORCH-1809). A named cycle whose record is
    closed reads ``None``: the checkpoint of a run in a closed cycle holds,
    as it did when the one open cycle was the only read (ORCH-1811)."""
    from ..state.cycles import cycle_read, cycles_open
    from ..state.store import root_of

    try:
        root = Path(root_of(project))
        if cycle:
            record = cycle_read(root, cycle)
            if record is None or record.get("closed"):
                return None
            cycle_id = cycle
        else:
            open_cycles = cycles_open(root)
            if len(open_cycles) != 1:
                return None
            cycle_id = str(open_cycles[0].get("id", ""))
        return sorted(one["id"] for one in PL.stories_of(root, cycle_id))
    except Exception:  # noqa: BLE001 - P8 answers None, it never raises
        return None


def plan_sha(project, cycle: str) -> str:
    """The plan's digest: the one the schedule job is keyed by and the one
    the worker recomputes under the closure's write."""
    return _digest_of(Path(project), cycle)


def _refusal_subject(_project, _subject, _run, _keywords) -> str:
    """The whole-plan refusal's subject is ``plan`` (3.1); the ``--story``
    refusal echoes the story id, which is the caller's subject argument."""
    return _GATE


# The gate name sits on the bare function before wrapping: ``guarded`` reads
# ``fn.gate``, never the wrapper's attribute (3.1's gate and subject on
# every path).
_measure.gate = _GATE
_measure_story.gate = _GATE
measure = PL.guarded(_measure, gate=_GATE, subject=_refusal_subject)
measure_story = PL.guarded(_measure_story, gate=_GATE)

PL.PLAN_CHECKS = PLAN_CHECKS

from ..state.gate_evidence import register_gate  # noqa: E402

register_gate("plan", measure)

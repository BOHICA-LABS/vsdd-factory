"""``vsdd review show`` and ``vsdd review prepare`` (commands/review-show.md,
commands/review-prepare.md; plan widen wave-2 verdicts-rest.md 3.5).

``show`` renders one unit's stored review findings for a person: the
computed verdict, the walled findings summarised to their walled keys unless
the caller may read holdout, and the reasons a record was skipped. It
decides itself who sees into the wall, beside the hook's ``[reveals]``: the
command holds with hooks inert (decision D6). It prints this clone's step
records only; the evaluation files are the checkpoint's to read.

``prepare`` writes the diff patch of an on-demand review and returns the
next free report path (decision D7): the reviewer's inputs and destination
are chosen by code, not by the reviewer. The report file is the reviewer's
to create.
"""

from __future__ import annotations

from ..cli.dispatch import Command, Reply, Refuse
from ..state.store import StoreRefused

__all__: list = []  # commands are the module's product

#: The eight lenses of the review skill (SP/skills/review.md): lens to its
#: agent type and method.
LENSES: dict[str, tuple[str, str]] = {
    "specs": ("adversary", "review-specs"),
    "stories": ("adversary", "review-stories"),
    "code": ("adversary", "review-story-diff"),
    "system": ("adversary", "review-system"),
    "extraction": ("adversary", "review-extraction"),
    "diff": ("code-reviewer", "review-diff"),
    "security": ("security-reviewer", "security-review"),
    "ui": ("ui-reviewer", "ui-review"),
}

_M1 = (
    "vsdd review show: --include-walled shows walled findings only to a caller whose "
    "wall allows holdout, or in a terminal. In a terminal run: vsdd review show {unit}"
    " --include-walled"
)
_M2 = (
    "vsdd review show: no review pass is stored here for {unit} (a story id, or"
    " <workflow>[.<subject>])."
)
_M3 = "vsdd review prepare code: story {id} has no worktree to review."
_M4 = (
    "verification {loop} of the cycle was begun and holds no round yet:"
    " the rounds of the verifications before it are not shown"
)


def _configure_show(parser) -> None:
    parser.add_argument("unit", help="a story id, or <workflow>[.<subject>]")
    parser.add_argument(
        "--include-walled", action="store_true", help="show the walled findings in full"
    )


def _unit_of(inv, given: str) -> tuple[str, str, str]:
    """``<unit>`` is ``<workflow>.<subject>``, or ``<workflow>`` for a
    workflow of the perimeter table, else a story id (decision D6: the
    closure file's stem). Answers ``(workflow, subject, shown-form)``."""
    from ..state.verdicts import WORKFLOW_PERIMETER

    workflow, _, subject = given.partition(".")
    if subject and workflow in WORKFLOW_PERIMETER:
        return workflow, subject, given
    if not subject and given in WORKFLOW_PERIMETER:
        return given, "", given
    return "story", given, given


def _walled_shown(inv, include: bool) -> bool:
    """R1 of the gates group (RG 4), beside the hook's ``[reveals]``: the
    flag shows the walled findings when the call has no caller key and
    standard input is a terminal, or when the caller's row is no spike row
    and denies no ``holdout`` read. No marker, or an unreadable table, is
    denied."""
    if not include:
        return False
    if inv.caller_key is None and inv.stdin_tty:
        return True
    if not inv.caller_key:
        return False
    from ..hooks import policy
    from ..state.callers import caller

    record = caller(inv.caller_key, project=inv.root)
    if not record:
        return False
    try:
        row = policy.tables().row(record.get("agent_type", ""))
    except policy.PolicyInvalid:
        return False
    if row.spike:
        return False
    return "holdout" not in (row.get("read_deny") or [])


def _render_findings(unit: str, verdict: dict, notice: str) -> str:
    """The findings as lines: one heading, then a ``Blocking:``,
    ``Advisory:`` or ``Deferred:`` sub-heading for every list of the verdict
    that is not empty, with one line per finding under it — and ``- none.``
    when no list is (commands/review-show.md). A hidden walled finding
    prints as ``- walled:<hex> [<severity>] `` with the packet's one wall
    line, ``surveys.packet.WALL_LINE`` (topics/walled-findings.md), so the
    two print the same words (fix-spec-close-packet-C2-4)."""
    from .surveys.packet import WALL_LINE

    lines = [f"Findings of {unit}:"]
    sections = (
        ("Blocking:", verdict.get("blocking") or []),
        ("Advisory:", verdict.get("advisory") or []),
        ("Deferred:", verdict.get("deferred") or []),
    )
    printed = False
    for heading, entries in sections:
        if not entries:
            continue
        printed = True
        lines.append(heading)
        for finding in entries:
            key = str(finding.get("key", ""))
            severity = str(finding.get("severity", ""))
            if finding.get("walled") or key.startswith("walled:"):
                lines.append(f"- {key} [{severity}] {WALL_LINE}")
            else:
                lines.append(f"- {key} [{severity}] {finding.get('title', '')}")
    if not printed:
        lines.append("- none.")
    if notice:
        lines.append(notice)
    return "\n".join(lines)


def _show(inv, args) -> Reply:
    from ..state.artifacts import ArtifactError
    from ..state.store import StoreCorrupt, safe_segment
    from ..state.verdicts import WORKFLOW_PERIMETER, public_verdict, rebuilt

    workflow, subject, shown = _unit_of(inv, args.unit)
    if subject:
        try:
            safe_segment(subject)  # the unit's subject is a path segment (D6)
        except StoreRefused as exc:
            raise Refuse(str(exc)) from None
    try:
        rebuilt_ = rebuilt(inv.root, subject, workflow=workflow)
    except StoreCorrupt as exc:
        raise Refuse(f"a record is unreadable: {exc}") from None
    except ArtifactError as exc:
        raise Refuse(f"the unit's artifact cannot be read: {exc}") from None
    walled_shown = _walled_shown(inv, args.include_walled)
    notice = ""
    if args.include_walled and not walled_shown:
        notice = _M1.format(unit=args.unit)
    verdict = (
        rebuilt_["verdict"] if walled_shown else public_verdict(inv.root, subject, workflow=workflow)
    )
    data = {
        "unit": args.unit,
        "workflow": workflow,
        "subject": subject,
        "perimeter": WORKFLOW_PERIMETER[workflow],
        "verdict": verdict,
        "walled": len(rebuilt_["walled"]),
        "walled_shown": walled_shown,
        "skipped": rebuilt_["skipped"],
        "problems": rebuilt_["problems"],
        "notice": notice,
        "error": "",
    }
    if not rebuilt_["loops"]:
        from ..state.verdicts import _judged_loop

        # a unit of the release perimeter whose new verification holds no
        # round yet is no failure of the command (ORCH-2413): the empty
        # verdict with one line that says what it is
        begun = (_judged_loop(inv.root, "verify")
                 if WORKFLOW_PERIMETER[workflow] == "release" else 1)
        if begun > 1:
            notice = _M4.format(loop=begun)
            data["notice"] = notice
            return Reply(ok=True, data=data,
                         text=_render_findings(args.unit, verdict, notice))
        data["error"] = _M2.format(unit=args.unit)
        return Reply(ok=False, data=data, code=1)
    return Reply(ok=True, data=data, text=_render_findings(args.unit, verdict, notice))


def _configure_prepare(parser) -> None:
    parser.add_argument("lens", help="one of " + ", ".join(sorted(LENSES)))
    parser.add_argument("target", nargs="?", help="the story for code, a commit for diff")


def _report_path(root, lens: str, target: str = "") -> str:
    """The next free report path: ``<date>-<lens>-<n>.md``, numbered by the
    artifacts table's own allocator for the ``review-report`` kind (LAUNCH
    NOTES [1] — one home, read, not retyped). On a team clone the path is
    minted inside a sync with the report's skeleton for its bytes
    (T-MINT); the reviewer replaces the skeleton."""
    from ..state.artifacts import next_id
    from ..state.minting import on as _mint_on
    from .store import now as now_stamp

    date = now_stamp()[:10]
    if _mint_on(root):
        return _report_minted(root, lens, target, date)
    ident = next_id(root, "review-report", f"{date}-{lens}")
    return f".factory/reviews/{ident}.md"


def _report_minted(root, lens: str, target: str, date: str) -> str:
    """The report path minted (T-MINT): the kind's shipped skeleton
    (``CAT.skeleton``) reaches the mount with the mint's commit, a valid
    file of the kind; a review that never ends leaves the skeleton
    (plan D4). Refuses ``not_minted`` with M-MINT."""
    from ..state import mint_sites as ms
    from .catalogue import skeleton as kind_skeleton
    from .artifacts import registry

    text = kind_skeleton(root, registry().kinds["review-report"])

    def render(ident: str):
        return f".factory/reviews/{ident}.md", text.encode("utf-8")

    result = ms.through(root, "review-report", f"{date}-{lens}",
                        {"lens": lens, "target": str(target or "")}, render)
    if not result["ok"]:
        raise StoreRefused("not_minted", ms.line(result))
    return result["path"]


def _report_refusal(lens: str, agent: str, method: str, exc: StoreRefused) -> Reply:
    """A ``StoreRefused`` of the report path answers as the command's other
    refusals do (plan H5): ``ok`` false, the text in ``error``, exit 1."""
    return Reply(ok=False, data=_prepare_data(lens, agent, method, error=str(exc)), code=1)


def _prepare_code(inv, target: str, lens: str, agent: str, method: str) -> Reply:
    from ..state.cycles import closure_find
    from ..state.store import root_of
    from ..state import worktrees

    root = root_of(inv.root)
    tree = None
    try:
        tree = worktrees.story_path(root, target)
        if not (tree / ".git").exists():
            tree = None
    except worktrees.WorktreeError:
        tree = None
    closure = closure_find(root, "story", target) or {}
    base = (closure.get("delivery") or {}).get("base", "")
    if tree is None or not base:
        return Reply(
            ok=False,
            data=_prepare_data(lens, agent, method, error=_M3.format(id=target)),
            code=1,
        )
    head = worktrees.head(tree)
    from ..gates import diffpatch

    patch = diffpatch.write_patch(root, target, base, head, tree=tree)
    data = _prepare_data(lens, agent, method, patch=patch, base=base, head=head)
    try:
        data["report"] = _report_path(root, lens, target)
    except StoreRefused as exc:
        return _report_refusal(lens, agent, method, exc)
    return Reply(ok=True, data=data)


def _git_line(exc) -> str:
    """Git's own words from a :class:`GitError`: the stderr line, else the
    message."""
    return str(getattr(exc, "stderr", "") or exc).strip()


def _prepare_diff(inv, target: str, lens: str, agent: str, method: str) -> Reply:
    from ..config import load
    from ..state import gitrun
    from ..state.store import root_of

    root = root_of(inv.root)
    try:
        head = gitrun.git(root, "rev-parse", "HEAD").strip()
        base = target
        if not base:
            config = load(root / ".factory" / "factory.toml")
            data = getattr(config, "data", config)
            integration = (data.get("branches") or {}).get("integration", "develop")
            base = gitrun.git(root, "merge-base", "HEAD", str(integration)).strip()
        # No --quiet: the exit-1 answer carries git's words (review-prepare.md).
        gitrun.git(root, "rev-parse", "--verify", f"{base}^{{commit}}")
    except gitrun.GitError as exc:
        return Reply(
            ok=False,
            data=_prepare_data(lens, agent, method, error=_git_line(exc)),
            code=1,
        )
    from ..gates import diffpatch

    patch = diffpatch.write_patch(root, "on-demand", base, head, tree=root)
    data = _prepare_data(lens, agent, method, patch=patch, base=base, head=head)
    try:
        data["report"] = _report_path(root, lens, target)
    except StoreRefused as exc:
        return _report_refusal(lens, agent, method, exc)
    return Reply(ok=True, data=data)


def _prepare_data(lens: str, agent: str, method: str, **fields) -> dict:
    out = {
        "lens": lens,
        "agent": agent,
        "method": method,
        "patch": "",
        "base": "",
        "head": "",
        "report": "",
        "error": "",
    }
    out.update(fields)
    return out


def _prepare(inv, args) -> Reply:
    lens = args.lens
    if lens not in LENSES:
        raise Refuse(f"unknown lens {lens!r}; one of {', '.join(sorted(LENSES))}")
    agent, method = LENSES[lens]
    if args.target and args.target.startswith("-"):
        # A target beginning ``-`` is a flag the command does not take, never
        # a story id or a commit (review-prepare.md's exit-2 rows).
        raise Refuse(f"a target beginning '-': {args.target!r}")
    if lens == "code":
        if not args.target:
            raise Refuse("code needs the story to review")
        from ..state.store import safe_segment

        try:
            safe_segment(args.target)
            return _prepare_code(inv, args.target, lens, agent, method)
        except StoreRefused as exc:
            raise Refuse(str(exc)) from None
    if lens == "diff":
        return _prepare_diff(inv, args.target, lens, agent, method)
    if args.target:
        raise Refuse(f"{lens} takes no target")
    data = _prepare_data(lens, agent, method)
    from ..state.store import root_of

    try:
        data["report"] = _report_path(root_of(inv.root), lens)
    except StoreRefused as exc:
        return _report_refusal(lens, agent, method, exc)
    return Reply(ok=True, data=data)


COMMANDS = (
    Command(
        words=("review", "show"),
        summary="render one unit's stored review findings",
        run=_show,
        configure=_configure_show,
        needs="initialised",
    ),
    Command(
        words=("review", "prepare"),
        summary="write the diff patch and return the next free report path",
        run=_prepare,
        configure=_configure_prepare,
        needs="mounted",
    ),
)

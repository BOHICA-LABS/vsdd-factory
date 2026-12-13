"""The step-results rule (rules/step-results.md; plan rules.md 3.4).

Delivery-order gate H7: the result a workflow step returns is checked — every
passing gate entry against the evidence store, every review finding against
the reviewed tree — and then stored, before the call completes. The rule is
locked: a step result that is not on disk breaks resume, an ungrounded
finding must go back to its author once, marked, before it is stored, and a
critical or high finding with no anchor is asked for its anchor once (ORCH-722),
the second return stored as it stands.

The one grounding decision of the project lives here and in
:mod:`vsdd.grounding`: an agent's own ``grounded`` key is never stored, and a
``Rewrite`` travels with the stored result whenever it differs from the input
(decision D13), so the script judges what was stored.
"""

from __future__ import annotations

import copy
import hashlib
import json
import re

__all__: list[str] = []

_REJECTED = "step.rejected"
_RECORDED = "step.recorded"

_UNGROUNDED_FIX = (
    "Correct the location or the quote of each finding and return again; the "
    "next return is stored, the still-ungrounded findings marked advisory "
    "(grounded: false)."
)

# ORCH-1581: the one sentence the rule answers a caller the read walls keep
# from the holdout with — it says nothing of the cited file: not whether it
# stands, not its length, not its text.
_WALL_SENTENCE = (
    "a finding of this step cannot cite a file inside the holdout wall"
)

_UNANCHORED_FIX = (
    "Anchor each: `spec_ref` names the clause it breaks, or `repro` gives a "
    "command or the lines that show it; or lower its severity. Return again; "
    "the next return is stored as it stands."
)


def check(ctx, cfg):
    """Store one step result, or refuse it loudly."""
    result = ctx.tool_input
    step = result.get("step") if isinstance(result, dict) else None
    if not isinstance(step, dict):
        return None  # no step identity: the call passes unstored (decision D10)
    run = step.get("run")
    if not isinstance(run, str) or not run:
        return None

    # The verdict first of all (O-STORE, D36-10 part 1): a step of a run the
    # tool cannot count is told so at once, before it is asked to correct a
    # citation or run its gate again.
    refusal = _origin_refusal(ctx, step)
    if refusal is not None:
        return [refusal]

    # The run's liveness second of all (ORCH-170): the cheap check that makes
    # the rest pointless. An unknown run and an ended run are refused before
    # the pass identity, the gates and the grounding are read — a step of an
    # ended run is told so at once, not after it corrected a citation the
    # store would refuse whatever it did.
    live = _liveness_block(ctx, step)
    if live is not None:
        return [live]

    # The pass identity comes first of all (ORCH-31): the verdict reader
    # counts a review, fix, arbitration or score record only when ``step.pass``
    # is an integer of at least 1, so a result stored without the two fields
    # is counted by nothing, and the run ends partial under a clean review.
    # The refusal is answered here, where the agent can still return again.
    blocks = _pass_identity_blocks(step, result)
    if blocks:
        ctx.log(_REJECTED, "warn", code=blocks[0].code, **_identity(step))
        return blocks

    project = ctx.project
    blocks = []
    logged = False  # one step.rejected for one refused call (ORCH-170)

    # Walled findings: the store decides who is walled (decision D8). Until
    # the verdicts module stands, the rule refuses out loud, every time: the
    # scenario-reviewer's findings quote hidden scenarios.
    findings = _findings(result)
    if not _walled_pred():
        if (ctx.agent_type == "vsdd-factory:scenario-reviewer" and findings) or _holdout(findings):
            blocks.append(
                _block(
                    "walled_not_built",
                    "the result carries findings of the holdout wall; the holdout "
                    "evaluation file is not built yet, and no walled text is stored "
                    "before the wall exists.",
                )
            )

    blocks.extend(_gate_blocks(project, result))
    blocks.extend(_pre_run_artifact_blocks(project, ctx, step, result))

    failing = _grounding(project, result, step, blocks, ctx)
    unanchored = _unanchored(step, result, ctx.agent_type)
    marker = _marker_path(ctx, step)
    if failing or unanchored:
        if marker.exists():
            pass  # the second return: stored as it stands, the ungrounded marked
        else:
            fault = _write_marker(marker, step)
            if fault is not None:
                ctx.log(_REJECTED, "warn", code="marker_unwritable", **_identity(step))
                return [fault]
            first = "findings_ungrounded" if failing else "findings_unanchored"
            ctx.log(_REJECTED, "warn", code=first, **_identity(step))
            logged = True
            # Beside the other blocks, never instead of them: the agent gets
            # the whole picture in one return, and the marker stands so the
            # next return is stored (plan 3.4; S4R-rules-9).
            if failing:
                blocks.append(
                    _block("findings_ungrounded", _ungrounded_lines(failing), _UNGROUNDED_FIX)
                )
            if unanchored:
                blocks.append(
                    _block("findings_unanchored", _unanchored_lines(unanchored), _UNANCHORED_FIX)
                )

    if blocks:
        if not logged:
            ctx.log(_REJECTED, "warn", code=blocks[0].code, **_identity(step))
        return blocks
    return _store(ctx, project, result, step, failing, marker)


def _liveness_block(ctx, step):
    """The run's liveness (ORCH-170): ``None`` for a live run, else the one
    block — the store's own answer (:func:`vsdd.state.steps.live_refusal`,
    one wording for both), wrapped as ``_store`` wraps a ``StoreRefused`` and
    read before the result's content is. The verdict was admitted to reach
    this block, so no origin refusal and no start line exist in the answer:
    the remedy names what the agent can do (C1-5) — and the two cases are
    told apart (r3-C2-3): the unknown run is told to return under the live
    run the prompt named, while an ended run is told that nothing it returns
    can be stored, to stop and say so in its last message, and that the way
    back is the workflow started again by its name (ORCH-68). The store's
    message carries the agent sentence, whose one home is
    :data:`~vsdd.state.runs.RUN_ENDED_AGENT_SENTENCE`; the ended branch
    strips it from the reason, so the rendered block says it exactly once
    (ORCH-363). A record that cannot be read is answered by the store, whose
    fault is its own."""
    from ..state import runs as runs_store, steps as step_store

    run = str(step.get("run", "") or "")
    try:
        refusal, ended = step_store.live_refusal_parts(ctx.project, run)
    except Exception:
        return None
    if refusal is None:
        return None
    ctx.log(_REJECTED, "warn", code="run_not_live", **_identity(step))
    if ended:
        return _block(
            "run_not_live",
            f"{refusal.replace(runs_store.RUN_ENDED_AGENT_SENTENCE, '').rstrip('.')};"
            " the run has ended, and nothing this agent returns can be stored.",
            _ended_remedy(),
        )
    return _block(
        "run_not_live",
        f"{refusal}; the step record is not written, so the step counts for nothing.",
        "Return again only as a step of the live run the prompt named.",
    )


def _origin_refusal(ctx, step):
    """The verdict block (O-STORE, plan 3.4): ``None`` when the call's
    context carries a shipped verdict; a block and one ``origin.refused``
    event for every other caller — a verdict that is not shipped, and a call
    the rule never judged (no attribute ``origin``, ``hs::old_core``
    includes). The start line names the live run the step identity names."""
    from ..state import origin_refusal as RF

    origin = getattr(ctx, "origin", None)
    if RF.admits(origin):
        return None
    names = RF.live_run(ctx.project, step.get("run", "") or "")
    why, instead = RF.parts(origin, workflow=names["workflow"], subject=names["subject"], store=True)
    fields = RF.event_fields(
        "store",
        origin,
        run=RF.safe_run(step.get("run", "") or ""),
        step=str(step.get("name", "") or ""),
        workflow=RF.named_workflow(names["workflow"], names["subject"]),
    )
    ctx.log(RF.EVENT_REFUSED, "warn", **fields)
    return _block(RF.STORE_CODE, why, instead)


# --- the store ------------------------------------------------------------------


def _store(ctx, project, result, step, failing, marker):
    """Store the marked result; a refusal blocks and stores nothing."""
    from ..hooks import gitfs
    from ..state import steps as step_store, worktrees
    from ..state.store import StoreError, StoreRefused

    adjusted = _marked(result, failing)
    try:
        tree = worktrees.unit_tree(project, step.get("workflow", ""), step.get("subject", ""))
        head = gitfs.head_sha(tree) or ""
    except Exception:
        head = ""
    try:
        step_store.store_step(
            project, adjusted, ctx.agent_type, head, agent_id=ctx.agent_id,
            origin=getattr(ctx, "origin", None),
        )
    except StoreRefused as exc:
        from ..state import runs as runs_store

        ctx.log(_REJECTED, "warn", code=exc.code, **_identity(step))
        message = str(exc).replace(runs_store.RUN_ENDED_AGENT_SENTENCE, "").rstrip(".")
        return _block(
            exc.code,
            f"the step store refused the result ({message}); the step "
            "record is not written, so the step counts for nothing.",
            _refusal_fix(project, exc, step),
        )
    except StoreError as exc:
        ctx.log(_REJECTED, "warn", code="step_store_failed", **_identity(step))
        return _block(
            "step_store_failed",
            f"the step store failed ({exc}); nothing is stored.",
            "Answer again; if it repeats, report the fault.",
        )
    _remove_marker(marker)
    ctx.log(_RECORDED, "info", **_identity(step))
    if adjusted != result:
        from ..hooks.model import Rewrite

        # The marked input, not the store's record: the record carries the
        # runner's own fields (agent_type, worktree_head, agent_id) beside
        # what the agent sent (plan 3.4; S4R-rules-24).
        return Rewrite(adjusted, "the step result with the grounding mark")
    return None


_STORE_REFUSED_FIX = (
    "Answer again with a result the store takes: the run must be live "
    "and the identity the prompt gave."
)

# One fix line for each cause the store refuses a result with (ORCH-1546),
# the words read from the store's own sentences (state/steps.py,
# state/store.py) and from nothing else. The answer-again line above stays
# for the causes it is true of — a run that is not live, an identity that is
# not the prompt's — and the store cuts no summary: the agent shortens it.
_SENTENCE_FIX = (
    "Give what the sentence names as the sentence says, and return again."
)

_STEP_EXISTS_FIX = (
    "The record of this step already stands from another agent: leave it "
    "standing and do not answer again; say in your last message that the "
    "step's result is stored."
)

_SUMMARY_LENGTH_TEMPLATE = (
    "the summary is {n} characters: give at most {maximum}, two or three "
    "sentences; put the rest into data or the concern"
)

# The tail of a compound refusal: the store joins up to five problems of one
# refusal with '; ' (state/store.py::write_record), so a detail that holds a
# fault beside the summary's is answered with the figures and the rest of
# the sentence followed as it says — the figures alone refuse the agent
# again.
_SUMMARY_OTHER_REMEDY = (
    "; and give what the rest of the sentence names as it says, then return again"
)

_RECORD_CAP_TEMPLATE = (
    "the record is {n} bytes: give at most {cap}; cut the largest field "
    "first, and where you can write files, carry its bulk in a file the "
    "artifacts name"
)

_SUMMARY_LENGTH_SEARCH = re.compile(
    r"\$\.summary: string is ([0-9]+) characters; the maximum is ([0-9]+)"
)

_OVER_CAP_SEARCH = re.compile(r"is ([0-9]+) bytes; the cap is ([0-9]+)")


def _ended_remedy() -> str:
    """What an agent of an ended run is told to do (the rider ORCH-68): the
    sentence of its one home,
    :data:`~vsdd.state.runs.RUN_ENDED_AGENT_SENTENCE`, then the way back.
    The liveness block's ended branch and the store's raced
    ``run_not_live`` read it, so both say the same words from the same
    place (ORCH-363)."""
    from ..state import runs as runs_store

    return (
        runs_store.RUN_ENDED_AGENT_SENTENCE.strip()
        + " The workflow is started again by its name, and the survey "
        "continues the run from its records."
    )


def _refusal_fix(project, exc, step) -> str:
    """The fix text of a store refusal: one line for each cause the store
    refuses a result with, its figures read from the store's own sentence
    (ORCH-1546). The ended run's sentence is the liveness block's to say —
    it answers before the store is asked (ORCH-170), with the sentence's one
    home in :data:`~vsdd.state.runs.RUN_ENDED_AGENT_SENTENCE` — so the one
    call that reaches a ``run_not_live`` of the store itself is the race
    between the two checks: the run ends after the liveness answer and
    before the store (ORCH-363). That race is told the ended remedy again,
    read from the same home as the liveness block's; the reason has
    stripped the sentence from the store's message, so the words stand
    once in the rendered block. A summary refused over its length is told
    the remedy in figures — the store cuts no summary, the agent shortens
    it — and every other schema fault the field the sentence names; the
    capped record its bytes and cap; the twin-stored step its standing
    record. An answer again stays the
    remedy of the causes it is true of: a run that is not live, an identity
    that is not the prompt's (``bad_identity``, ``unsafe_id``, the origin's
    race)."""
    from ..state import runs as runs_store

    reason = str(exc)
    if exc.code == "run_not_live":
        record = runs_store.run_read(project, str(step.get("run", "") or ""))
        if record is not None and record.get("ended", "") != "":
            return _ended_remedy()
    if exc.code == "schema_invalid":
        return _schema_invalid_fix(reason)
    if exc.code == "over_cap":
        return _over_cap_fix(reason)
    if exc.code == "step_exists":
        return _STEP_EXISTS_FIX
    return _STORE_REFUSED_FIX


def _schema_invalid_fix(reason: str) -> str:
    """The schema fault's remedy (ORCH-1546): the summary refused over its
    limit names the remedy in figures — its maximum read as the store's
    sentence carries it, 600 today — and every other fault the field the
    sentence names. The store joins up to five problems with '; ': a detail
    that holds a fault beside the summary's is answered with the figures and
    the rest of the sentence followed as it says, for the figures alone
    refuse the agent again."""
    found = _SUMMARY_LENGTH_SEARCH.search(reason)
    if found is not None:
        figures = _SUMMARY_LENGTH_TEMPLATE.format(
            n=found.group(1), maximum=found.group(2)
        )
        detail = reason.partition("fails step-record: ")[2]
        if "; $." in detail:
            return figures + _SUMMARY_OTHER_REMEDY
        return figures
    return _SENTENCE_FIX


def _over_cap_fix(reason: str) -> str:
    """The cap's remedy in figures, read from the store's sentence; a
    sentence of another wording keeps the general line."""
    found = _OVER_CAP_SEARCH.search(reason)
    if found is not None:
        return _RECORD_CAP_TEMPLATE.format(n=found.group(1), cap=found.group(2))
    return _SENTENCE_FIX


def _marked(result, failing):
    """The input as it is stored: every agent-supplied ``grounded`` key
    removed, ``grounded: false`` set on each failing finding — by its
    position in the findings list, not its key, which a finding may lack or
    share (decision D13, S4R-rules-8)."""
    adjusted = copy.deepcopy(result)
    positions = {position for position, _key, _why in failing}
    for position, finding in enumerate(_finding_nodes(adjusted)):
        if not isinstance(finding, dict):
            continue
        finding.pop("grounded", None)
        if position in positions:
            finding["grounded"] = False
    return adjusted


# --- the checks -------------------------------------------------------------------


def _gate_blocks(project, result):
    """Every gate entry with ``passed: true`` matches its evidence record, found
    by subject, gate and commit — never by the path the entry carries
    (decision D11). A malformed entry and a store fault are a mismatch."""
    from ..state import gate_evidence
    from ..state.store import StoreError

    blocks = []
    gates = result.get("gates")
    if not isinstance(gates, list):
        return blocks
    for entry in gates:
        if not isinstance(entry, dict) or entry.get("passed") is not True:
            continue
        gate = entry.get("gate")
        subject = entry.get("subject")
        sha = entry.get("sha")
        if not all(isinstance(value, str) and value for value in (gate, subject, sha)):
            blocks.append(_mismatch(gate, subject, sha))
            continue
        try:
            record = gate_evidence.evidence_read(project, subject, gate, sha)
        except StoreError:
            record = None
        if record is None:
            blocks.append(_mismatch(gate, subject, sha))
            continue
        matches = (
            record.get("gate", "") == gate
            and record.get("subject", "") == subject
            and record.get("sha", "") == sha
            and record.get("passed") is True
        )
        if not matches:
            blocks.append(_mismatch(gate, subject, sha, record))
    return blocks


def _mismatch(gate, subject, sha, record=None):
    stored = str((record or {}).get("sha", "") or "")
    if stored and stored != sha and (record or {}).get("gate", "") == gate \
            and (record or {}).get("subject", "") == subject:
        # ORCH-725: a record of the same gate and subject stands under the
        # returned id's first twelve characters and its commit is another —
        # both ids are named whole, so a copy slip in a repeated part of the
        # id is seen. Nothing more is taken: no prefix is accepted.
        shape = "" if re.fullmatch(r"[0-9a-f]{40}", str(sha)) \
            else ", which is not forty hexadecimal characters"
        return _block(
            "gate_result_mismatch",
            f"the gate result {gate} for {subject}: the sha you returned "
            f"({len(str(sha))} characters: {sha}{shape}) is not the stored "
            f"record's ({stored}).",
            "Return the gate's output unchanged.",
        )
    shown = f"{gate or '?'}/{str(sha or '?')[:12]}"
    return _block(
        "gate_result_mismatch",
        f"the gate result {shown} for {subject or '?'} has no matching record "
        "in the evidence store: a gate result is stored by the tool that ran "
        "it, and this one is not there.",
        "Run the step's closing command (vsdd gate ...) and return its output "
        "unchanged when the task names one; otherwise return `gates` empty.",
    )


def _grounding(project, result, step, blocks, ctx):
    """Ground every finding with a place to check; ``tree_unknown`` when the
    reviewed tree cannot be found and a finding needed it. Returns the failing
    findings as ``(position, key, reason)`` triples, the position naming the
    node in the findings list — the mark is by position, and the key only
    dresses the block text (S4R-rules-8). A walled finding is dressed by its
    walled key, its path cut from the reason (decision D8). A finding whose
    cited file the read walls keep this call's caller from is not grounded
    against the file at all (ORCH-1581): the rule reads nothing of it — no
    stat, no read — and the finding fails with :data:`_WALL_SENTENCE`."""
    from .. import grounding
    from ..state import worktrees
    from pathlib import Path

    agent_type = ctx.agent_type
    nodes = _finding_nodes(result)
    needs_tree = [
        node
        for node in nodes
        if isinstance(node, dict) and node.get("category") != "holdout" and _path_of(node)
    ]
    failing: list[tuple[int, str, str]] = []
    if not needs_tree:
        return failing
    try:
        tree = worktrees.unit_tree(project, step.get("workflow", ""), step.get("subject", ""))
    except Exception as exc:
        blocks.append(
            _block(
                "tree_unknown",
                "the reviewed tree of the step could not be found (" + str(exc) + "); "
                "the findings cannot be grounded.",
                "Admit the story again so its worktree exists, and answer again.",
            )
        )
        return failing
    walled = _walled_pred()
    wall_cache: dict = {}  # one question per distinct pair of files, a call
    for position, node in enumerate(nodes):
        if not isinstance(node, dict):
            continue
        if node.get("category") == "holdout" or not _path_of(node):
            continue
        behind_the_wall = _wall_refusal(ctx, project, node, tree, wall_cache)
        if behind_the_wall is not None:
            why = behind_the_wall
        else:
            why = grounding.ground(node, tree=tree, project_root=Path(project.root))
        if why:
            key = str(node.get("key", "?"))
            if walled is not None and walled(agent_type, node):
                key = _walled_key(key)
                why = why.replace(str(_path_of(node)), "").strip()
            failing.append((position, key, why))
    return failing


def _wall_refusal(ctx, project, node, tree, cache):
    """The fixed sentence when the read walls keep this call's caller from
    the file the finding cites (ORCH-1581); ``None`` — ground it as before —
    when they do not. The caller-and-wall question is the read walls' own,
    asked (see :func:`_holdout_denied`), about two files: the citation as the
    finding spells it, joined unresolved against the base its spelling names
    (the project root for a ``.factory`` spelling, the reviewed tree
    otherwise), and the file the grounding would open, found by the
    grounding's own mapping with the S4R-rules-20 clause
    (:func:`_mapped_file`). The spelled citation's question comes first
    (co-final-product-409-C2-2), before anything of the citation is resolved:
    its denial answers the sentence with no resolve at all, and a link loop
    inside the wall is the sentence on every interpreter
    (:func:`tests.hooks.test_step_results.test_a_loop_inside_the_wall_answers_the_sentence`).
    Only then is the mapped file found, its fault handed to the grounding as
    before. Asked before anything of the file is read: the spelled citation's
    question is asked for every finding, and the pair's question — the mapped
    file's, the citation's own having been asked already — once per distinct
    pair of files a call, the cache keyed by the pair. A fault of the mapping
    is not a denial — the grounding answers as it always did, its catch-all
    naming the fault."""
    from pathlib import Path

    path = str(_path_of(node))
    literal = Path(project.root if _read_from_project_root(path) else tree) / path
    if _holdout_denied(ctx, literal):
        return _WALL_SENTENCE
    try:
        mapped = _mapped_file(project, path, tree)
    except (OSError, ValueError, RuntimeError):
        return None
    pair = (str(literal), str(mapped))
    if pair not in cache:
        cache[pair] = _behind_wall(ctx, literal, mapped)
    return _WALL_SENTENCE if cache[pair] else None


def _mapped_file(project, path, tree):
    """The file the grounding opens for ``path``, found by the grounding's
    own mapping with the S4R-rules-20 clause: the project root answers for a
    ``.factory`` path only while the resolved path stays under its
    ``.factory/`` (``.factory/../src`` names the tree's source, not the state
    directory's), the reviewed tree otherwise. The resolves are the
    grounding's own; a fault of one is a fault of the grounding, caught by
    :func:`_wall_refusal`."""
    from pathlib import Path

    if _read_from_project_root(path):
        factory_root = (Path(project.root) / ".factory").resolve()
        candidate = (Path(project.root) / path).resolve()
        if factory_root == candidate or factory_root in candidate.parents:
            return candidate
    return (Path(tree) / path).resolve()


def _behind_wall(ctx, literal, mapped) -> bool:
    """Whether the mapped file of the question's pair is inside the holdout
    wall for this call's caller: its class question, the walls' own judgment
    asked (:func:`_holdout_denied`) — the spelled citation's own question was
    asked before the mapping (:func:`_wall_refusal`), so only the mapped file
    is asked here. The question's faults are answered there too — a caught
    fault of a spelled path under the holdout folder is the sentence for a
    caller the walls keep from the holdout (N5), and every other fault is
    handed on as on the base."""
    return _holdout_denied(ctx, mapped)


def _holdout_denied(ctx, resolved) -> bool:
    """Whether a Read of ``resolved`` by this call's caller is refused by the
    read walls for the class ``holdout``: the walls' own judgment, asked, not
    copied — the walls' judged form of the path (:func:`read_walls._judged`,
    the form the walls' own refusal judges a Read's target by;
    ORCH-2148), the public ``deny_list`` of the caller's row (the row named
    by the agent type, the main session's included, its own relaxation read
    through ``ctx.row``), :func:`vsdd.hooks.reads.denied` and the shipped
    class table. A fault of the question is never read as a pass (N5): for a
    caller the walls' own table keeps from the holdout whose path, as spelled
    with ``.`` and ``..`` folded and nothing resolved, stands under the
    project root's own ``.factory/holdout`` — the folded spelling against the
    root as it is spelled, the mapped file beside it against the root
    resolved — the fault answers the wall's fixed sentence — the same in
    every world of the file
    (:func:`tests.hooks.test_step_results.test_a_fault_of_the_question_inside_the_wall_answers_the_sentence`);
    every other fault is handed on as on the base, the grounding answers as
    it always did. The spelled citation is folded with no question to the
    file system."""
    try:
        from ..hooks import reads
        from ..hooks.policy import tables
        from .read_walls import _judged, deny_list

        row = ctx.row
        names = ctx.classes_of(_judged(resolved))
        hits = reads.denied(
            names, deny_list(ctx, row), row.get("read_allow", []) or [], tables().classes
        )
        return "holdout" in hits
    except Exception:  # noqa: BLE001 — a fault of the question is (N5)'s to answer
        try:
            from .read_walls import deny_list

            row = ctx.row
            if "holdout" not in deny_list(ctx, row) or "holdout" in (
                row.get("read_allow", []) or []
            ):
                return False
        except Exception:  # noqa: BLE001 — a row that cannot be read keeps nothing
            return False
        root = str(ctx.project.root)
        try:
            from pathlib import Path

            homes = (root, str(Path(root).resolve()))
        except Exception:  # noqa: BLE001 — a root that cannot be resolved is spelled as it is
            homes = (root,)

        def fold(spelling: str) -> list[str]:
            """The spelling's segments, ``.`` and ``..`` folded and nothing
            resolved: one fold for the citation and for each home alike."""
            parts: list[str] = []
            for part in spelling.split("/"):
                if part in ("", "."):
                    continue
                if part == "..":
                    if parts:
                        parts.pop()
                    continue
                parts.append(part)
            return parts

        parts = fold(str(resolved))
        for home in homes:
            head = fold(home)
            head += [".factory", "holdout"]
            if parts[: len(head)] == head:
                return True
        return False


def _read_from_project_root(path: str) -> bool:
    """Whether the grounding reads a ``.factory`` path from the project root
    (the mapping :mod:`vsdd.grounding` documents and follows): the path's
    first segment — backslashes and ``./`` prefixes normalised away — is
    ``.factory``."""
    text = path.replace("\\", "/")
    while text.startswith("./"):
        text = text[2:]
    head, _separator, rest = text.partition("/")
    return bool(rest) and head == ".factory"


def _walled_pred():
    """The verdicts module's walled predicate, or ``None`` while it is not
    built (decision D8: the rule reaches it through ``getattr``)."""
    from ..state import verdicts

    return getattr(verdicts, "is_walled", None)


def _walled_key(key: str) -> str:
    """The walled key of a finding key: the store's one dressing (decision
    D8)."""
    from ..state import verdicts

    return verdicts.walled_key(key)


def _ungrounded_lines(failing) -> str:
    return "\n".join(f"finding {key}: {why}" for _position, key, why in failing)


def _unanchored(step, result, agent_type) -> list[tuple[str, str]]:
    """The findings a counted review returns with no anchor (ORCH-722): a
    result of a review method of the workflow's perimeter row (the pass
    identity's own source, state/verdicts.py), status ``done`` — a blocked
    review is judged by its stop, never by its findings — whose findings are
    of the convergence rule's own ``HARD`` severity, of a category other than
    ``holdout`` (a holdout finding needs no anchor), and carrying neither a
    truthy ``spec_ref`` nor a truthy ``repro``: the rule's own test of an
    anchor, read from :mod:`vsdd.state.convergence` and typed nowhere else.
    A walled finding is named by its walled key, as the ungrounded lines name
    it. ``(key, severity)`` pairs, in the findings' own order; nothing here
    decides the verdict — the convergence rule does (topics/convergence.md
    point 2: a severe finding with no anchor is advisory)."""
    from ..state import convergence, verdicts

    row = verdicts.PERIMETERS.get(verdicts.WORKFLOW_PERIMETER.get(step.get("workflow"), ""))
    if row is None or str(step.get("method", "") or "") not in row.methods:
        return []
    if str(result.get("status", "")) != "done":
        return []
    walled = _walled_pred()
    out: list[tuple[str, str]] = []
    for node in _finding_nodes(result):
        if not isinstance(node, dict):
            continue
        if node.get("severity") not in convergence.HARD or node.get("category") == "holdout":
            continue
        if node.get("spec_ref") or node.get("repro"):
            continue
        key = str(node.get("key", "?"))
        if walled is not None and walled(agent_type, node):
            key = _walled_key(key)
        out.append((key, str(node.get("severity"))))
    return out


def _unanchored_lines(unanchored) -> str:
    lines = [
        f"finding {key} ({severity}) carries neither `spec_ref` nor `repro`"
        for key, severity in unanchored
    ]
    lines.append(
        "a critical or high finding with no anchor is read as advisory: it "
        "blocks nothing and starts no fix."
    )
    return "\n".join(lines)


# --- the pass identity (ORCH-31) -----------------------------------------------------

#: How a step's name spells its loop and pass: the workflows name every loop
#: fix step ``fix-<who>-l<loop>-p<pass>``, and a retry adds ``-retry<n>``.
_LOOP_PASS_NAME_RE = r"(?:^|-)l(\d+)-p(\d+)(?:$|-)"

_PASS_IDENTITY_CODE = "pass_identity_incomplete"

_PASS_IDENTITY_FIX = "Return the step object exactly as your brief gives it."


def _positive(value) -> bool:
    """An integer of at least 1, and not a boolean — the reader's own test of
    a record's ``pass`` (state/verdicts.py, ``_classify``)."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


def _fix_shaped(data) -> bool:
    """Whether the result's data is what the reader's fall-through reads as a
    fix: valid against the fix schema, the same test ``_classify`` makes."""
    from ..schema import is_valid
    from ..state.store import _registry, schema_of
    from ..state import verdicts

    return isinstance(data, dict) and is_valid(
        data, schema_of(verdicts.FIX_DATA), _registry()
    )


def _name_disagreements(step) -> list[str]:
    """Where the step's name spells the numbers — ``...-l<loop>-p<pass>``,
    ``arbitrate-l<loop>`` for the loop — the words the identity disagrees
    with; empty when they agree or the identity names no number to compare."""
    name = str(step.get("name", "") or "")
    loop, pass_no = step.get("loop"), step.get("pass")
    out: list[str] = []
    both = re.search(_LOOP_PASS_NAME_RE, name)
    if both:
        if _positive(loop) and str(loop) != both.group(1):
            out.append(f"its name spells loop {both.group(1)} and the step says {loop}")
        if _positive(pass_no) and str(pass_no) != both.group(2):
            out.append(f"its name spells pass {both.group(2)} and the step says {pass_no}")
    arbitrate = re.search(r"(?:^|-)arbitrate-l(\d+)(?:$|-)", name)
    if arbitrate and _positive(loop) and str(loop) != arbitrate.group(1):
        out.append(f"its name spells loop {arbitrate.group(1)} and the step says {loop}")
    return out


def _name_spells_loop_pass(step) -> bool:
    """Whether the step's name spells both numbers the way the workflows name
    a loop fix step — ``fix-<who>-l<loop>-p<pass>``, a retry adding
    ``-retry<n>``; the shape the workflows give a step that took part in a
    pass."""
    return re.search(_LOOP_PASS_NAME_RE, str(step.get("name", "") or "")) is not None


def _carries_loop_or_pass(step) -> bool:
    """Whether the step itself carries a ``loop`` or a ``pass`` field."""
    return "loop" in step or "pass" in step


def _pass_identity_blocks(step, result) -> list:
    """The refusal of a result whose step's identity lacks the fields the
    verdict reader counts by pass, or whose numbers disagree with the step's
    name. The counted kinds are the reader's own (state/verdicts.py), typed
    nowhere else: a review method of the workflow's perimeter, its arbiter,
    and its scorer — and, the fall-through ``_classify`` reads as the fix, a
    done record of no owned method whose data validates against the fix
    schema and whose step took part in a pass: the step's name spells the
    loop and the pass (``fix-<who>-l<loop>-p<pass>``, a retry adding
    ``-retry<n>``), or the step itself carries either field. Every other step
    passes with or without the two fields — a ``repair-<n>`` or
    ``test-defects`` result, data of the same shape named without the numbers
    by design, among them (ORCH-31)."""
    from ..state import verdicts

    row = verdicts.PERIMETERS.get(verdicts.WORKFLOW_PERIMETER.get(step.get("workflow"), ""))
    if row is None:
        return []
    method = str(step.get("method", "") or "")
    counted = method in row.methods
    if not counted and row.arbiter is not None:
        counted = method == row.arbiter[0]
    if not counted and row.scores:
        counted = method == row.scores[0]
    if (
        not counted
        and str(result.get("status", "")) == "done"
        and _fix_shaped(result.get("data"))
    ):
        counted = _name_spells_loop_pass(step) or _carries_loop_or_pass(step)
    if not counted:
        return []

    reasons: list[str] = []
    for field, value in (("pass", step.get("pass")), ("loop", step.get("loop"))):
        if _positive(value):
            continue
        if value is None or field not in step:
            reasons.append(f"names no {field}")
        else:
            reasons.append(f"names {field} {value!r}, which is not an integer of at least 1")
    reasons.extend(_name_disagreements(step))
    if not reasons:
        return []
    reason = (
        f"the result's step {'; '.join(reasons)}; the {row.name} reader counts "
        f"a {method} result by pass, and a record without both fields is "
        "counted by nothing."
    )
    return [_block(_PASS_IDENTITY_CODE, reason, _PASS_IDENTITY_FIX)]


# --- the once-per-step marker (decision D12) ----------------------------------------


def _marker_path(ctx, step):
    directory = ctx.project.hooks_dir / "steps"
    identity = "{run}/{workflow}/{subject}/{name}.{attempt}".format(
        run=step.get("run", ""),
        workflow=step.get("workflow", ""),
        subject=step.get("subject", ""),
        name=step.get("name", ""),
        attempt=step.get("attempt", ""),
    )
    return directory / hashlib.sha256(identity.encode("utf-8")).hexdigest()[:32]


def _write_marker(marker, step):
    """Write the marker; a fault answers the block, success answers ``None``."""
    try:
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text(
            json.dumps({"identity": _identity(step)}, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    except OSError:
        return _block(
            "marker_unwritable",
            f"the once-per-step marker at {marker} could not be written; the "
            "result cannot be stored safely.",
            "Make .factory/local writable for the session's user.",
        )
    return None


def _remove_marker(marker):
    try:
        marker.unlink()
    except OSError:
        pass  # a stale marker is H9's to prune; the finding marks once more


# --- finding helpers -----------------------------------------------------------------


def _findings(result):
    """The result's finding objects: ``data.findings``, or a top-level list."""
    data = result.get("data")
    if isinstance(data, dict) and isinstance(data.get("findings"), list):
        return [finding for finding in data["findings"] if isinstance(finding, dict)]
    if isinstance(result.get("findings"), list):
        return [finding for finding in result["findings"] if isinstance(finding, dict)]
    return []


def _finding_nodes(result):
    """Every node the stored (marked) copy's findings list holds."""
    data = result.get("data")
    if isinstance(data, dict) and isinstance(data.get("findings"), list):
        return data["findings"]
    if isinstance(result.get("findings"), list):
        return result["findings"]
    return []


def _holdout(findings):
    """Whether a finding's location lies under the holdout wall. The one
    predicate is the store's (S4R-rules-25): the rule must not answer a
    question the store settles differently."""
    from ..state.steps import _under_holdout

    for finding in findings:
        path = _path_of(finding)
        if path and _under_holdout(path):
            return True
    return False


def _path_of(finding):
    location = finding.get("location")
    if not isinstance(location, dict):
        return None
    path = location.get("path")
    return path if isinstance(path, str) and path else None


def _identity(step):
    return {
        "run": step.get("run", ""),
        "workflow": step.get("workflow", ""),
        "subject": step.get("subject", ""),
        "name": step.get("name", ""),
        "attempt": step.get("attempt", ""),
    }


_ARTIFACT_HAND_COMMITTED_FIX = (
    "Write your own file at the task path, beside the file a person "
    "committed, and name yours. The tracked file the refusal names stays "
    "where it is — a tracked file is never set aside."
)


def _pre_run_artifact_blocks(project, ctx, step, result):
    """The artifact of an earlier attempt (ORCH-182): for a caller whose row
    may only create the file, a result whose ``artifacts`` names a file the
    state repository holds tracked and unchanged since before the run began
    is refused ``artifact_not_written`` — the caller cannot have written it.
    With the flush's guarantee (a whole flush commits no unrecorded attempt
    file) two cases alone still reach the refusal, and the rule — not the
    agent, whose row reads no file under ``.factory/local/runs`` — works
    out which one holds and says it in the reason and the fix: a file a
    done record of a run names (the step was done before), or a file a
    person committed by hand. A caller whose row may edit the file is not
    asked."""
    artifacts = result.get("artifacts")
    if not isinstance(artifacts, list):
        return []
    row = _wall_row(ctx)
    if row is None:
        return []
    started = _run_started(project, step)
    if started is None:
        return []
    blocks = []
    for entry in artifacts:
        if not isinstance(entry, str):
            continue
        held = _held_before_run(project, ctx, row, entry, started)
        if held is not None:
            blocks.append(held)
    return blocks


def _wall_row(ctx):
    """The caller's wall row as a plain row of grants, ``None`` when the
    walls table does not answer (the write rule's own failure codes cover
    that case)."""
    try:
        row = ctx.row
        if not hasattr(row, "get"):
            return None
        from ..hooks import paths

        paths.write_grants(row)  # a row outside the grant grammar is a fault
        return row
    except Exception:  # noqa: BLE001 — a wall fault is the write rule's to name
        return None


def _run_started(project, step):
    """The epoch the result's run began at, from the run record's ``start``;
    ``None`` when the record is gone or its stamp does not parse."""
    from ..state import runs as runs_store
    from ..state.store import parse_time

    run_id = (step or {}).get("run", "")
    record = runs_store.run_read(project, str(run_id)) if run_id else None
    if not record:
        return None
    started = parse_time(record.get("start", ""))
    return started or None


def _held_before_run(project, ctx, row, entry, started):
    """The block for one ``artifacts`` entry that names a file of the state
    repository tracked and unchanged since ``started``, for a caller whose
    row may only create it; ``None`` when any part of that does not hold.
    The create-only question is the write rule's own, asked through the
    functions :func:`vsdd.hooks.paths.classes_of` and
    :func:`vsdd.hooks.paths.write_grants` — never a copy of the tables.
    The block names its case (ORCH-182): a done record of a run that names
    the file, or a person who committed it by hand — the two ways a tracked
    file can still stand at a task path when the refusal fires."""
    from pathlib import Path

    from ..hooks import paths
    from ..state.store import StoreError

    path = _state_path(project, entry)
    if path is None or not path.is_file():
        return None
    classes = paths.classes_of(
        str(path), project, where=ctx.cwd or str(project.root),
        plugin_root=ctx.env.get("CLAUDE_PLUGIN_ROOT", ""),
    )
    covering = [grant for grant in paths.write_grants(row) if grant.cls in classes]
    if not covering or not all(grant.create for grant in covering):
        return None  # a caller that may edit the file is not asked
    factory = Path(project.root) / ".factory"
    state_rel = path.resolve().relative_to(factory.resolve()).as_posix()
    if not _tracked_unchanged_before(factory, state_rel, started):
        return None
    try:
        named = _done_record_run(project, entry)
    except StoreError:
        return _block(
            "artifact_not_written",
            f"{entry} is held tracked and unchanged since before the run "
            "began, and your row may only create it; the step records could "
            "not be read to say who left it there.",
            _ARTIFACT_HAND_COMMITTED_FIX,
        )
    if named:
        return _block(
            "artifact_not_written",
            f"{entry} is what an earlier run left: a done record of run {named} "
            "names it, the state repository holds it tracked and unchanged "
            f"since before the run began, and your row may only create it.",
            f"The step was done before: the file stands from run {named}. Do "
            "not write or name it — give the result without the file, and say "
            f"in the summary that the file stands from run {named}. A tracked "
            "file is never set aside.",
        )
    return _block(
        "artifact_not_written",
        f"{entry} is what a person committed by hand: the state repository "
        "holds it tracked and unchanged since before the run began, and your "
        "row may only create it.",
        _ARTIFACT_HAND_COMMITTED_FIX,
    )


def _done_record_run(project, entry) -> str:
    """The run id of the stored done record whose ``artifacts`` names
    ``entry``, ``''`` when none does. One walk with the row's protection
    (``row_leftovers.done_record_runs``, fix-run-leftovers-r3-C2-1); a fault
    of the read rises, and the refusal says the records could not be read."""
    from ..state.surveys import row_leftovers

    state_rel = row_leftovers.state_relative(str(entry), project.root)
    if not state_rel:
        return ""
    return row_leftovers.done_record_runs(project.root).get(state_rel, "")


def _tracked_unchanged_before(factory, state_rel: str, started: float) -> bool:
    """Whether the state worktree holds ``state_rel`` tracked, unchanged in
    the working tree, and last committed at or before ``started`` — the
    reading of "before the run began": the file's last commit against the
    run record's start, whose opening flush had not run when the run began."""
    from ..state.gitrun import GitError, git

    try:
        tracked = git(factory, "ls-files", "-z", "--", state_rel).strip()
        if not tracked:
            return False
        status = git(factory, "status", "--porcelain=v1", "-z", "-uall", "--", state_rel)
        if status.strip():
            return False
        last = git(factory, "log", "-1", "--format=%ct", "--", state_rel).strip()
        return bool(last) and int(last) <= started
    except (GitError, ValueError, OSError):
        return False  # a git fault refuses nothing here


def _state_path(project, entry):
    """The project-root path one ``artifacts`` entry names, under
    ``.factory/``; ``None`` for anything else."""
    from pathlib import Path

    text = entry.strip()
    if not text:
        return None
    path = Path(text)
    if not path.is_absolute():
        path = Path(project.root) / path
    factory = Path(project.root) / ".factory"
    try:
        path.resolve().relative_to(factory.resolve())
    except ValueError:
        return None
    return path


def _block(code: str, reason: str, fix: str = ""):
    from ..hooks.model import Block

    return Block(code, reason, fix)

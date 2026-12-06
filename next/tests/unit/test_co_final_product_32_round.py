"""The round co-final-product-32: the decide rule's two close-out entries.

- fix-route-waits-C1-3: ``_paused_line`` reads the driver flag's ``at`` and
  the settled decision's id in one form (rules/decisions.md step 5). The
  route's rows give the qualified id (``blocked.S-0.03@c-1``), the settled
  record's own id is bare (the schema's ``The bare identifier``), and the
  base's plain string comparison never fired the resume sentence for a pause
  at a route row's id — the drive skill pauses at ``next.args.decisions[0]``
  and the person decides from the status reply, so the two lists must name
  one decision. Measured on the base f0009f0e through the real route
  (``state.route.next_step``), the real ``vsdd driver pause`` (the caller
  marker's session) and the typed decide through the real hook, and again
  after the change; the contexts, word for word, are in the round's outcome
  record. The store's one resolver of an id's two forms
  (``state.decisions.resolve_decision``) reads the flag's ``at``: a
  qualified id equals the bare one of the same cycle; a qualified id of
  another cycle is another decision, and a pause in another session is
  nobody else's.
- ORCH-49: the ``not_open`` refusal of a typed decide carries the rule's
  general remedy, "Type the command again with the line above in mind." —
  for a decision that is already settled, whose retype is refused the same
  way. It carries a remedy of its own: the decision is settled, nothing is
  to be typed, ``vsdd status`` shows what is open. ``stale`` was read in the
  same pass and measured: its general line sends the person to retype, and
  the retype is refused ``stale`` again (the digest is recomputed live; a
  retype cures nothing), so it carries a line of its own too. No refusal's
  code or reason changes, and every other code's fix line is byte for byte
  the base's.
"""

from __future__ import annotations

import json

from tests.unit import survey_build_project as sbp

CYCLE = sbp.CYCLE
MEMBER = sbp.STORY          # the plan's one member
WAVE = "W-01"
FIX = "S-0.03"              # the fix story the wave's round admitted
RUN = "r-20261205-1411-80"

FIX_DECISION = f"blocked.{FIX}@{CYCLE}"
FIX_BARE = f"blocked.{FIX}"

SESSION = "s-1"             # the decide payload's session, and as_main's
OTHER_SESSION = "s-2"

RESUME = "The driver was paused at this decision."

GENERAL_REMEDY = "Type the command again with the line above in mind."


# ------------------------------------------------------------ the world ----


def _leg(tmp_path):
    """The wave leg: the plan's member delivered, the wave run admitted the
    fix story, the fix story's blocked decision open — the state where the
    drive skill pauses at the route's qualified id (the builders of the
    route's round, tests/unit/test_fix_route_blocked_fix_story.py)."""
    from tests.unit.story_ready import _story_file
    from vsdd.state.cycles import closure_update
    from vsdd.state.decisions import decision_open

    root = sbp.make(tmp_path)
    sbp.plan_waves(root, {WAVE: [MEMBER]})
    sbp.admit(root)
    sbp.deliver(root)
    sbp.admit(root, story=FIX, admitted_by=RUN)
    closure_update(root, CYCLE, "story", FIX,
                   lambda record: record.update({"position": "red"}))
    _story_file(root, FIX, cycle=CYCLE)
    decision_open(root, cycle=CYCLE, kind="blocked", subject=FIX,
                  reason="environment", packet="# the packet\n")
    return root


def _pause(root, ident, *, session: str = SESSION) -> dict:
    """``vsdd driver pause <id>`` as the drive skill runs it: one Bash call
    in the named session, the hook's caller marker carrying the session."""
    from tests.unit import test_skills_control_support as KS
    from vsdd.state.driver import driver_read

    _code, err, sh_code, out, verdict = KS.as_main(
        root, f"vsdd driver pause {ident}", session=session)
    assert (sh_code, verdict) == (0, "ask"), (out, err)
    flag = driver_read(root)
    assert flag.get("state") == "paused" and flag.get("at") == ident, flag
    return flag


def _typed_decide(root, ident: str, choice: str) -> str:
    """The typed decide through the real hook: the reply's JSON, the settle
    succeeding and the context riding ``additionalContext``."""
    from tests.hooks import runner_helpers as helpers
    from tests.hooks.test_runner import base_env
    from vsdd.hooks import registry

    row = next(entry for entry in registry.RULES if entry.id == "decisions")
    payload = {
        "hook_event_name": "UserPromptExpansion",
        "session_id": SESSION,
        "cwd": str(root),
        "permission_mode": "default",
        "expansion_type": "slash_command",
        "command_name": "vsdd-factory:decide",
        "command_args": f"{ident} {choice}",
        "prompt": f"/vsdd-factory:decide {ident} {choice}",
    }
    code, out, err = helpers.run_hook(
        payload, "gate", entries=(row,), env=base_env(root))
    assert code == 0, (code, err, out)
    return json.dumps(json.loads(out))


def _refused_decide(root, ident: str, choice: str) -> dict:
    """The typed decide through the real hook, refused: the block's lines
    (``[decisions/<code> ...]``, ``Why:``, ``Instead:``) as the person reads
    them, as a dict of the same names."""
    from tests.hooks import runner_helpers as helpers
    from tests.hooks.test_runner import base_env
    from vsdd.hooks import registry

    row = next(entry for entry in registry.RULES if entry.id == "decisions")
    payload = {
        "hook_event_name": "UserPromptExpansion",
        "session_id": SESSION,
        "cwd": str(root),
        "permission_mode": "default",
        "expansion_type": "slash_command",
        "command_name": "vsdd-factory:decide",
        "command_args": f"{ident} {choice}",
        "prompt": f"/vsdd-factory:decide {ident} {choice}",
    }
    code, out, err = helpers.run_hook(
        payload, "gate", entries=(row,), env=base_env(root))
    lines = [line for line in err.splitlines() if line.strip()]
    assert code != 0, (code, out, err)
    head = [line for line in lines if "[decisions/" in line]
    why = [line for line in lines if line.startswith("Why: ")]
    instead = [line for line in lines if line.startswith("Instead: ")]
    assert head and why, (code, err)
    return {
        "head": head[0] if head else "",
        "code": head[0].split("[decisions/", 1)[1].split(" ", 1)[0].rstrip("]") if head else "",
        "why": why[0][5:] if why else "",
        "instead": instead[0][9:] if instead else "",
        "text": "\n".join(lines),
    }


# ------------------------------------- fix-route-waits-C1-3: one form -----


def test_the_routes_rows_and_the_status_name_the_decision_in_two_forms(tmp_path):
    """The finding's ground, measured: the route's row for the wave gives
    the qualified id while ``vsdd status --json`` lists the same decision
    bare (one open cycle) — the two lists a person reads the id in."""
    root = _leg(tmp_path)
    from vsdd.state.route import next_step

    answer = next_step(root)
    assert answer["kind"] == "human", answer
    assert answer["args"]["decisions"] == [FIX_DECISION], answer

    _code, out, err = sbp.vsdd(root, "status", "--json", key=sbp.caller_key(root))
    assert _code == 0, (out, err)
    data = json.loads(out)
    assert [row["id"] for row in data["decisions"]] == [FIX_BARE], data["decisions"]


def test_paused_at_the_routes_qualified_id_and_decided_bare_resumes(tmp_path):
    """fix-route-waits-C1-3, the defect: the drive skill pauses at the id
    exactly as the route gives it (qualified); the person types the decide
    with the bare id the status listed; the resume sentence stands, so the
    driver loop resumes (rules/decisions.md step 5)."""
    root = _leg(tmp_path)
    _pause(root, FIX_DECISION)
    context = _typed_decide(root, FIX_BARE, "retry")
    assert RESUME in context, context
    assert "is recorded" in context, context


def test_paused_bare_and_decided_qualified_resumes(tmp_path):
    """The other way round: the flag holds the bare id (the status form) and
    the decide is typed with the qualified one — the resume sentence stands
    on the base already (the plain comparison matches) and stands under the
    change."""
    root = _leg(tmp_path)
    _pause(root, FIX_BARE)
    context = _typed_decide(root, FIX_DECISION, "retry")
    assert RESUME in context, context


def test_paused_at_another_cycles_same_named_decision_has_no_sentence(tmp_path):
    """A qualified id of another cycle is another decision: the flag pauses
    at the same-named decision of cycle c-2 while the person settles the
    c-1 one — no resume sentence."""
    root = _leg(tmp_path)
    from vsdd.state.decisions import decision_open

    decision_open(root, cycle="c-2", kind="blocked", subject=FIX,
                  reason="environment", packet="# the packet\n")
    _pause(root, f"{FIX_BARE}@c-2")
    context = _typed_decide(root, FIX_DECISION, "retry")
    assert RESUME not in context, context


def test_paused_in_another_session_has_no_sentence(tmp_path):
    """The sentence appears only where the flag pauses at that decision in
    this session: a pause another session made is not this decide's."""
    root = _leg(tmp_path)
    _pause(root, FIX_DECISION, session=OTHER_SESSION)
    context = _typed_decide(root, FIX_BARE, "retry")
    assert RESUME not in context, context


def test_not_paused_has_no_sentence(tmp_path):
    """No pause, no sentence: the flag reads off and the decide's context
    carries the next command alone."""
    root = _leg(tmp_path)
    context = _typed_decide(root, FIX_BARE, "retry")
    assert RESUME not in context, context


def test_paused_at_an_id_gone_ambiguous_still_records_the_other_decision(tmp_path):
    """The guard of ``_same_decision`` (the round's confirmation, finding
    co-final-product-32-C1-1): the flag pauses at the bare ``blocked.S-9.01``
    and that id has since become ambiguous — the record of ``_standing``
    holds a same-named decision — so resolving the paused ``at`` raises.
    The guard reads the raise as ``None here`` and the decide of the other
    decision, ``blocked.S-0.03``, is still answered recorded; without the
    guard the raise rides out of ``_paused_line`` after the settle and the
    hook answers the rule error (measured exit 10
    ``[decisions/rule_error ...]``), a recorded decision shown as refused,
    against the page's ``After the record nothing refuses``. The paused
    decision is not the settled one, so no resume sentence."""
    root = _leg(tmp_path)
    from vsdd.state.decisions import decision_open

    decision_open(root, cycle=CYCLE, kind="blocked", subject="S-9.01",
                  reason="environment", packet="# k\n")
    _pause(root, "blocked.S-9.01")
    decision_open(root, cycle="_standing", kind="blocked", subject="S-9.01",
                  reason="environment", packet="# k\n")
    context = _typed_decide(root, FIX_BARE, "retry")
    assert "is recorded" in context, context
    assert RESUME not in context, context


# ------------------------------------------- ORCH-49: the remedy lines -----


def _spec_project(tmp_path):
    """A story-ready project with a fresh ``spec`` decision open."""
    from vsdd.state.decisions import decision_open

    root = sbp.make(tmp_path)
    decision_open(root, cycle=CYCLE, kind="spec", packet="# the specification")
    return root


def _open_spec_bound(tmp_path):
    """A story-ready project whose ``spec`` decision stores the digest of
    the specification set as it stands (the record the base's approvers
    open)."""
    from vsdd.state.decisions import decision_open
    from vsdd.state.digests import spec_digest

    root = sbp.make(tmp_path)
    digest, files = spec_digest(root)
    decision_open(root, cycle=CYCLE, kind="spec", packet="# the specification",
                  digest=digest, files=files)
    return root


def test_a_settled_decisions_refusal_names_what_to_do(tmp_path):
    """ORCH-49: the second typed decide on a settled decision is refused
    ``not_open`` with a remedy of its own — nothing is to be typed, and
    ``vsdd status`` shows what is open. The general retyping line would be
    refused again."""
    root = _spec_project(tmp_path)
    first = _typed_decide(root, "spec", "approve")
    assert "is recorded" in first, first
    block = _refused_decide(root, "spec", "approve")
    assert block["code"] == "not_open", block
    assert "not open" in block["why"] and "settled" in block["why"], block
    assert "again" not in block["instead"], block
    assert "vsdd status" in block["instead"], block


def test_stale_refusal_does_not_loop_the_retyping(tmp_path):
    """The ``stale`` code, read in the same pass and measured: the record
    stays open, the digest is recomputed live, and the retype the general
    remedy asks for is refused ``stale`` again. Its remedy says so and
    names the step that opens the decision again."""
    root = _open_spec_bound(tmp_path)
    spec = root / ".factory" / "specs" / "architecture" / "extra.md"
    spec.parent.mkdir(parents=True, exist_ok=True)
    spec.write_text("# added after the decision was opened\n", encoding="utf-8")
    first = _refused_decide(root, "spec", "approve")
    assert first["code"] == "stale", first
    again = _refused_decide(root, "spec", "approve")
    assert again["code"] == "stale", again
    assert GENERAL_REMEDY not in first["instead"], first
    assert "re-open" in first["instead"] or "re-opens" in first["instead"], first


def test_every_other_fix_line_is_the_bases_byte_for_byte():
    """The bound: no code's fix line moved but the two the entries owe. The
    lines below are the base f0009f0e's, read and pinned word for word."""
    from vsdd.rules.decisions import _fix_line

    assert _fix_line("state_unmounted") == "Run /vsdd-factory:status --fix."
    assert _fix_line("not_typed") == (
        "A person types this command; in a terminal: vsdd decide <id> <choice>.")
    assert _fix_line("bad_grammar") == (
        "Type /vsdd-factory:decide <id> <choice> [key=value ...] [-- note].")
    assert _fix_line("busy") == "Type the command again."
    assert _fix_line("no_identity") == (
        "Set the two lines git names, then type the command again.")
    assert _fix_line("anything_else") == GENERAL_REMEDY

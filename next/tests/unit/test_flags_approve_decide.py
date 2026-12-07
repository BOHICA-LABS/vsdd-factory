"""F-APPROVE through the real ``vsdd decide`` (plan widen/wave-5/
flags-approve.md 1.4, 7; the rows 1 to 3, R1, R2 of its 1.4): the terminal
path, each refusal's code, exit and message, each remedy typed as the
refused caller, the removal decision end to end, and RR P6's example (d) on
a team clone. A refusal test first runs its input accepted (section 7)."""

from __future__ import annotations

import datetime as _dt
import io
import json
import os
import pty
import shutil
import subprocess
import sys
from pathlib import Path


from . import flags_lifecycle_project as FL
from .state_fixtures import CYCLE
from .test_flags_lifecycle_rm import (_ctx, _due, _removal,  # noqa: F401
                                      _removal_flag_config, _store_sweep)
from vsdd.state import decisions as DEC

NEXT = Path(__file__).resolve().parents[2]
BIN_VSDD = NEXT / "plugins" / "vsdd-factory" / "bin" / "vsdd"

#: The base's four reply keys (3.1); team-records' two ride along.
BASE_KEYS = {"decision", "error", "message", "choices"}


def day(offset: int) -> str:
    """The day ``offset`` days from the stamp's day (the store's ``now`` is
    UTC), as ISO. Read at the call (ORCH-994): a suite that crosses 00:00
    UTC between this read and the command's own must not ask a lagged day."""
    return (_dt.datetime.now(_dt.timezone.utc).date()
            + _dt.timedelta(days=offset)).isoformat()


def _run_bin(root, *args, tty=True):
    """One run of ``bin/vsdd``, a person on a pty (as
    ``U/test_config_set_cmd.py::_run_bin``): HOME above the root, no byte
    code written, ``uv`` and the interpreter on PATH."""
    parts = ["/usr/local/bin", "/usr/bin", "/bin"]
    for tool in (shutil.which("uv"), sys.executable):
        if tool:
            parent = str(Path(tool).parent)
            if parent not in parts:
                parts.insert(0, parent)
    env = {"PATH": ":".join(parts), "PYTHONDONTWRITEBYTECODE": "1",
           "HOME": str(Path(root).parent)}
    stdin = subprocess.DEVNULL
    master = slave = None
    if tty:
        master, slave = pty.openpty()
        stdin = slave
    try:
        return subprocess.run([str(BIN_VSDD), "-C", str(root), *args],
                              capture_output=True, text=True, env=env,
                              stdin=stdin, timeout=120)
    finally:
        if master is not None:
            os.close(master)
            os.close(slave)


def _decide(root, *args):
    """One ``vsdd decide`` with ``--json`` before the grammar's own ``--``:
    ``(exit, reply object)``."""
    proc = _run_bin(root, "decide", "--json", *args)
    return proc.returncode, json.loads(proc.stdout)


def _listed(root):
    from vsdd.state.decisions import unpublished_ids as listed

    return sorted(listed(root))


def _record(root, bare="spec"):
    from vsdd.state.decisions import decision_read, resolve_decision

    cycle, _bare = resolve_decision(root, bare)
    return decision_read(root, bare)


def _remote_state_head(ns) -> str:
    from vsdd.state.mount import STATE_BRANCH

    done = subprocess.run(["git", "-C", str(ns.bare), "rev-parse", "--verify",
                           "--quiet", f"refs/heads/{STATE_BRANCH}"],
                          check=False, capture_output=True, text=True)
    return done.stdout.strip()


# ---------------------------------------------------------------- fa::paths


def test_paths(tmp_path):
    """fa::paths — 3.1's table in a terminal, rows 1, 2 and R1: the settled
    replies, each refusal's exit 1, code and message; a refusal writes
    nothing (the record stays open, nothing is listed). The break drops
    H1's row."""
    root = FL.project(tmp_path)
    code, reply = _decide(root, "spec", "approve", "flags=named")
    assert code == 0, reply
    assert BASE_KEYS <= set(reply), reply
    assert reply["decision"]["values"] == {"flags": "named"}, reply
    assert reply["error"] == ""

    # a plain approve with nothing to confirm: settled (row 2)
    FL.write_toolchain(root, FL.toolchain_text(enabled=False))
    FL.spec_decision(root, accepted=[])
    code, reply = _decide(root, "spec", "approve")
    assert code == 0, reply
    assert reply["decision"]["values"] == {}

    # R1: approve lacking a needed flags — exit 1, the code and M1
    FL.write_toolchain(root, FL.toolchain_text())
    FL.spec_decision(root, accepted=["ADR-007"])
    code, reply = _decide(root, "spec", "approve")
    assert code == 1, reply
    assert reply["error"] == "flags_needed"
    assert "`spec approve flags=named`" in reply["message"]
    assert reply["decision"] is None
    assert _record(root)["status"] == "open", "a refusal wrote nothing"
    assert _listed(root) == []

    # naming another source: refused the same way
    code, reply = _decide(root, "spec", "approve", "flags=other")
    assert code == 1 and reply["error"] == "flags_needed", reply

    # decline with words on named: not the source, flags_needed with M1,
    # which names no decline on this source; the record stays open
    code, reply = _decide(root, "spec", "approve", "flags=decline",
                          "--", "the team declines")
    assert code == 1 and reply["error"] == "flags_needed", reply
    assert "`spec approve flags=named`" in reply["message"], reply
    assert "decline" not in reply["message"], reply
    assert _record(root)["status"] == "open"
    assert _listed(root) == []

    # decline wordless on named: flags_needed the same way
    FL.spec_decision(root, accepted=["ADR-007"])
    code, reply = _decide(root, "spec", "approve", "flags=decline")
    assert code == 1 and reply["error"] == "flags_needed", reply

    # the settled decline: words after -- where the source is existing
    FL.write_toolchain(root, FL.toolchain_text(source="existing"))
    FL.spec_decision(root, accepted=["ADR-007"])
    code, reply = _decide(root, "spec", "approve", "flags=decline",
                          "--", "the existing reads stay")
    assert code == 0, reply
    assert reply["decision"]["values"] == {"flags": "decline"}
    assert reply["decision"]["note"] == "the existing reads stay"

    # flags on a plain approval: flags_unasked (M2); the record stays open
    FL.write_toolchain(root, FL.toolchain_text(enabled=False))
    FL.spec_decision(root, accepted=[])
    code, reply = _decide(root, "spec", "approve", "flags=named")
    assert code == 1 and reply["error"] == "flags_unasked", reply
    assert reply["message"] == "this approval confirms no flag system: `spec approve`"


# ------------------------------------------------------- fa::confirm, plain


def test_confirm(tmp_path):
    """fa::confirm — row 1 through the real command: the approval that
    confirms the flag decision record takes ``flags`` as typed; a confirmed
    system approves plainly again; the real F-FILL turns flags on after
    ``flags=named`` and leaves them off after a decline on ``existing``
    (WR-flags-approve-3, answered at the meeting)."""
    from .state_fixtures import open_cycle

    root = FL.project(tmp_path)
    code, reply = _decide(root, "spec", "approve", "flags=named")
    assert code == 0 and reply["decision"]["status"] == "approved", reply

    # the confirmed system: a second approval, in a later cycle, needs no
    # flags — the approved one stands and holds the flags value
    open_cycle(root, "spec-2")
    FL.spec_decision(root, cycle="spec-2", accepted=["ADR-007"])
    code, reply = _decide(root, "spec@spec-2", "approve")
    assert code == 0 and reply["decision"]["status"] == "approved", reply

    # the real F-FILL reads values.flags once it is on the tree
    _fill_leg(tmp_path, root)


def _fill_leg(tmp_path, root):
    """The last leg of fa::confirm (plan 3.1's row 1): the real ``fill``
    keeps ``[flags.approved]`` of factory.toml equal to the approved
    toolchain file's ``[flags]`` table, ``enabled`` true only after an
    approval that carries ``flags`` — read and written in ``root``, the
    project the approval settled in (``tmp_path`` is only its parent)."""
    from vsdd.config import load
    from vsdd.flags.fill import fill

    fill(root, now=None)
    config = load(root / ".factory" / "factory.toml")
    approved = config.data["flags"].get("approved") or {}
    assert approved.get("enabled") is True, config.data["flags"]

    # a decline on an existing source keeps the flags off
    root = FL.project(tmp_path / "declined")
    FL.write_toolchain(root, FL.toolchain_text(source="existing"))
    FL.spec_decision(root, accepted=["ADR-007"])
    code, reply = _decide(root, "spec", "approve", "flags=decline",
                          "--", "the existing reads stay")
    assert code == 0 and reply["decision"]["status"] == "approved", reply
    fill(root, now=None)
    config = load(root / ".factory" / "factory.toml")
    approved = config.data["flags"].get("approved") or {}
    assert approved.get("enabled") is False, config.data["flags"]


def test_plain(tmp_path):
    """fa::plain — row 2: a plain ``approve`` where nothing confirms; and a
    key no choice takes is the base's bad_key."""
    root = FL.project(tmp_path, flags=False)
    FL.spec_decision(root, accepted=[])
    code, reply = _decide(root, "spec", "approve")
    assert code == 0 and reply["decision"]["status"] == "approved", reply

    FL.spec_decision(root, accepted=[])
    code, reply = _decide(root, "spec", "approve", "colors=blue")
    assert code == 1 and reply["error"] == "bad_key", reply


def test_decline(tmp_path):
    """fa::decline — row 2's decline leg through the real command: words
    after ``--`` where the source is ``existing``; the remedy typed."""
    root = FL.project(tmp_path)
    FL.write_toolchain(root, FL.toolchain_text(source="existing"))
    FL.spec_decision(root, accepted=["ADR-007"])
    code, reply = _decide(root, "spec", "approve", "flags=decline",
                          "--", "the existing reads stay")
    assert code == 0, reply
    assert reply["decision"]["values"] == {"flags": "decline"}
    assert reply["decision"]["note"] == "the existing reads stay"

    # the refusal first: wordless decline; then the remedy as a person
    # types it — the words after --, and the act passes
    FL.spec_decision(root, accepted=["ADR-007"])
    code, reply = _decide(root, "spec", "approve", "flags=decline")
    assert code == 1 and reply["error"] == "note_required", reply
    assert "`spec approve flags=decline -- <why>`" in reply["message"]
    code, reply = _decide(root, "spec", "approve", "flags=decline",
                          "--", "the existing reads stay")
    assert code == 0, reply


# ------------------------------------------------------------ fa::refused


def test_refused(tmp_path):
    """fa::refused — R1 through the real command: every refusal's exit, code
    and message, nothing written."""
    root = FL.project(tmp_path)
    pairs = [
        (("spec", "approve"), "flags_needed"),
        (("spec", "approve", "flags=other"), "flags_needed"),
        # decline on named — not the source — with and without words
        (("spec", "approve", "flags=decline"), "flags_needed"),
        (("spec", "approve", "flags=decline", "--", "the reads stay"),
         "flags_needed"),
    ]
    for args, wanted in pairs:
        code, reply = _decide(root, *args)
        assert code == 1, (args, reply)
        assert reply["error"] == wanted, (args, reply)
        assert reply["message"], args
        assert _record(root)["status"] == "open"
        assert _listed(root) == []


def test_remedies(tmp_path):
    """fa::remedies — M1 and M2's remedies typed as the refused caller types
    them: the refused act then passes."""
    root = FL.project(tmp_path)
    # M1: the needed approval; the remedy is the line in the message
    _code, reply = _decide(root, "spec", "approve")
    assert reply["error"] == "flags_needed", reply
    remedy = reply["message"].split("`")[1]  # spec approve flags=named
    assert remedy.startswith("spec approve flags="), remedy
    code, ok = _decide(root, *remedy.split())
    assert code == 0, ok

    # M2: the plain approve where flags is unasked
    FL.write_toolchain(root, FL.toolchain_text(enabled=False))
    FL.spec_decision(root, accepted=[])
    _code, reply = _decide(root, "spec", "approve", "flags=named")
    assert reply["error"] == "flags_unasked", reply
    remedy = reply["message"].split("`")[1]
    code, ok = _decide(root, *remedy.split())
    assert code == 0, ok


# --------------------------------------------------------- fa::unreadable


def test_unreadable(tmp_path):
    """fa::unreadable — 5.1 through the real command: the toolchain file not
    TOML is `flags_unreadable` with M5 at the terminal; the store's own
    refusal of a corrupt record stays the store's."""
    root = FL.project(tmp_path)
    (root / ".factory/specs/architecture/toolchain.toml").write_text(
        "[flags\nbroken", encoding="utf-8")
    # the broken file is re-digested into a fresh decision, so the settle
    # reads the set current and the row is what refuses
    FL.spec_decision(root, accepted=["ADR-007"])
    code, reply = _decide(root, "spec", "approve")
    assert code == 1, reply
    assert reply["error"] == "flags_unreadable", reply
    assert reply["message"].startswith("the flag proposal in .factory/specs/")
    assert reply["message"].endswith("vsdd gate spec --only flags names the fault")
    assert _record(root)["status"] == "open"

    # the store's refusal: a corrupt record file is the store's word
    root2 = FL.project(tmp_path / "c", flags=False)
    from vsdd.state.decisions import resolve_decision

    cycle, _bare = resolve_decision(root2, "spec")
    path = root2 / ".factory" / "cycles" / cycle / "decisions" / "spec.json"
    path.write_text("{broken", encoding="utf-8")
    code, reply = _decide(root2, "spec", "approve")
    assert code == 1 and reply["error"] == "corrupt", reply

    # an incomplete table is answered, never passed silently (ORCH-333):
    # enabled with no decision is flags_unreadable at the approval
    root3 = FL.project(tmp_path / "partial", flags=False)
    FL.write_toolchain(root3, FL.toolchain_text(decision=None))
    FL.spec_decision(root3, accepted=["ADR-007"])
    code, reply = _decide(root3, "spec", "approve")
    assert code == 1 and reply["error"] == "flags_unreadable", (code, reply)
    assert "names no decision or no source" in reply["message"], reply
    assert _record(root3)["status"] == "open"


# --------------------------------------------------------------- fa::broken


def test_broken(tmp_path, monkeypatch):
    """fa::broken — 5.1's first row: a row that does not resolve, and a row
    that raises what is no ``StoreError``, refuse ``settle_check_broken``
    and settle nothing (team-records' rule). In process: the patch rides on
    the call."""
    from vsdd.cli import dispatch
    from vsdd.flags import lifecycle as LC

    def decide_in_process(root, *args):
        out, err = io.StringIO(), io.StringIO()
        code = dispatch.main(["-C", str(root), "decide", *args, "--json"],
                             stdout=out, stderr=err, stdin_tty=True,
                             environ={"HOME": str(root.parent)})
        return code, json.loads(out.getvalue())

    root = FL.project(tmp_path)
    FL.write_toolchain(root, FL.toolchain_text(enabled=False))
    FL.spec_decision(root, accepted=[])

    # a pointer that does not resolve: the renamed function's case
    monkeypatch.setattr(DEC, "SETTLE_CHECKS",
                        ("vsdd.flags.lifecycle:settle_check_gone",))
    code, reply = decide_in_process(root, "spec", "approve")
    assert code == 1 and reply["error"] == "settle_check_broken", reply
    assert "settle_check_gone" in reply["message"]
    assert _record(root)["status"] == "open"

    # a row that raises what is no StoreError
    def bang(*a, **kw):
        raise ValueError("bang")

    monkeypatch.setattr(DEC, "SETTLE_CHECKS",
                        ("vsdd.flags.lifecycle:settle_check",))
    monkeypatch.setattr(LC, "settle_check", bang)
    code, reply = decide_in_process(root, "spec", "approve")
    assert code == 1 and reply["error"] == "settle_check_broken", reply
    assert "ValueError" in reply["message"]
    assert _record(root)["status"] == "open"


# --------------------------------------------------------------- fa::until


def test_until(tmp_path):
    """fa::until — R2 through the real command, by hand against the
    machine's today: ``until`` a day after today settles; none, today, a
    past day and an impossible day refused; ``until`` on another ``merge``
    refused; M3's texts. The breaks are ``>=`` for ``>`` and ``until`` taken
    on any merge."""
    root = FL.project(tmp_path, flags=False)
    FL.removal_decision(root, FL.KEY, cycle=CYCLE)
    code, reply = _decide(root, "merge.flag-" + FL.KEY, "reject",
                          "until=" + day(1))
    assert code == 0, reply
    assert reply["decision"]["values"] == {"until": day(1)}

    # the same record re-opened: the refusal paths
    FL.removal_decision(root, FL.KEY, cycle="m-2")
    ident = "merge.flag-" + FL.KEY + "@m-2"
    for offset in (None, 0, -1):
        args = (ident, "reject")
        if offset is not None:
            args = args + ("until=" + day(offset),)
        code, reply = _decide(root, *args)
        assert code == 1, (offset, reply)
        assert reply["error"] == "until_needed", (offset, reply)
        assert reply["message"] == (
            f"rejecting a flag's removal needs a day after {day(0)}: "
            f"`merge.flag-{FL.KEY} reject until=<yyyy-mm-dd>`"), (offset, reply)
    for day_text in ("2027-02-30", "nope"):
        code, reply = _decide(root, ident, "reject", "until=" + day_text)
        assert code == 1 and reply["error"] == "until_needed", (day_text, reply)
    # a day after today passes
    code, reply = _decide(root, ident, "reject", "until=" + day(2))
    assert code == 0, reply

    # until on another merge: until_unasked; the plain reject passes
    FL.plain_merge(root)
    code, reply = _decide(root, "merge.S-1.01", "reject", "until=" + day(2))
    assert code == 1 and reply["error"] == "until_unasked", reply
    assert reply["message"] == ("`until` is for a flag's removal: "
                                "`merge.S-1.01 reject`")
    code, reply = _decide(root, "merge.S-1.01", "reject")
    assert code == 0, reply


# ------------------------------------------------------------ fa::removal


def test_removal(tmp_path):
    """fa::removal — row 3 through a real sweep, checkpoint, ``decide`` and
    new-fix: the question, ``reject until=`` keeps the flag until the day,
    ``approve`` has the next run write the cleanup story."""
    from vsdd.delivery import newfix
    from vsdd.flags import lifecycle as LC
    from .state_fixtures import open_cycle

    t = _tree(tmp_path)
    finding = _removal(t)
    _store_sweep(t.root, "run-1", [finding])

    # the checkpoint's question
    ctx = _ctx(t.root, "run-1")
    LC.open_removals(ctx)
    assert len(ctx.opened) == 1 and ctx.errors == []

    # the question is opened in the cycle the enabling story lived in, and
    # that cycle closed with the delivery — a bare decide id seeks open
    # cycles only, so the cycle stands open through the store's own door
    open_cycle(t.root, "c-1")

    # reject until ten days out: settled, the flag kept, no new question
    code, reply = _decide(t.root, "merge.flag-removeme", "reject",
                          "until=" + day(10))
    assert code == 0, reply
    ctx = _ctx(t.root, "run-1")
    LC.open_removals(ctx)
    assert ctx.opened == [], "the flag is not asked about again before the day"

    # a new-fix before the answer is refused the person's line (M4)
    units, lines, _limit = newfix._serve(t.root, "c-1", "run-1", "origin",
                                         [finding], maintain=True)
    assert units == [] and len(lines) == 1
    assert "removing flag removeme waits for a person" in lines[0]

    # approve (a second, later question): the next run asks nothing and
    # writes the cleanup story
    open_cycle(t.root, "re-2")
    FL.removal_decision(t.root, "removeme", cycle="re-2")
    code, reply = _decide(t.root, "merge.flag-removeme@re-2", "approve")
    assert code == 0, reply
    ctx = _ctx(t.root, "run-1")
    LC.open_removals(ctx)
    assert ctx.opened == []
    units, lines, _limit = newfix._serve(t.root, "c-1", "run-1", "origin",
                                         [finding], maintain=True)
    assert units and lines == []
    # the landed story-unit schema holds the key in an array cell
    assert units[0]["fixes"] == [finding["key"]]


def _tree(tmp_path):
    """The removal fixture of the rm tests."""
    from tests.unit import flags_jobs_project as F

    t = F.tree(tmp_path, gate="sweep", records={
        "removeme": {"story": "S-9.01", "remove_when": "date:2026-01-01"}})
    _due(t, "removeme")
    _removal_flag_config(t.root, "human")
    return t


# ------------------------------------------- fa::publishes_nothing, ::unpub.


def test_publishes_nothing(tmp_path):
    """fa::publishes_nothing — R3 on ``pair``, team use on: a refused
    approval publishes nothing and lists nothing; the accepted twin is
    published by its closing sync."""
    ns = _pair(tmp_path)
    root = ns.origin
    before = _remote_state_head(ns)
    # the refused approval: no flags
    code, reply = _decide(root, "spec", "approve")
    assert code == 1 and reply["error"] == "flags_needed", reply
    assert _listed(root) == [], "a refused approval lists nothing"
    assert _remote_state_head(ns) == before, "a refused approval pushes nothing"
    assert _record(root)["status"] == "open"

    # the accepted twin: published by the closing sync
    code, reply = _decide(root, "spec", "approve", "flags=named")
    assert code == 0, reply
    assert reply["published"] is True, reply
    assert _listed(root) == [], "the closing sync published the settlement"
    assert _remote_state_head(ns) != before, "the settlement is on the remote"


def test_unpublished_not_ready(tmp_path):
    """fa::unpublished_not_ready — RR P6's example (d) through the store's
    doors: a removal approved here and not yet published reads ``open``
    through ``LC.decision_of``, so ``cleanup_ready`` is false; published,
    it is true."""
    from vsdd.flags.lifecycle import cleanup_ready, decision_of
    from vsdd.state import decisions as DEC
    from vsdd.state.sync import _decision_record_path, sync as run_sync

    ns = _pair(tmp_path)
    root = ns.origin
    ident = "merge.flag-removeme"
    DEC.settle_decision(root, ident, "approve", {}, "", "",
                        person="Ada origin", clone="origin")
    record = decision_of(root, "removeme")
    assert record["status"] == "open", record
    assert cleanup_ready(root, "removeme") is False
    qualified = f"{ident}@{CYCLE}"
    assert qualified in _listed(root), "the approval is listed"

    # published, the decision's closing sync's form: it reads approved
    path = _decision_record_path(root, ident)
    answer = run_sync(root, "decide", paths=(path,))
    assert answer["ok"] is True, answer
    assert _listed(root) == []
    record = decision_of(root, "removeme")
    assert record["status"] == "approved", record
    assert cleanup_ready(root, "removeme") is True


# ------------------------------------------------------------------ the pair


def _pair(tmp_path):
    """The team pair with the flags fixture of the rm tests layered on clone
    A (the origin) and B joined: team use on, the toolchain file committed,
    the ``spec`` decision and the removal decision open, everything pushed."""
    from tests.unit import flags_jobs_project as F
    from tests.unit._team_claims import catch_up
    from tests.unit.test_team_claims_take import _mounted
    from tests.unit._team_sync import pair
    from tests.unit.test_flags_jobs_m import _enable
    from vsdd.state.sync import sync as run_sync

    ns = pair(tmp_path)
    root = ns.origin
    F.write_tables(root)
    F.commit_files(root, {
        F.ODD_FILE: F.ODD_BODY, "src/plain.py": F.WIRE_BODY,
        "lib/bypass.py": F.BYPASS_BODY,
        # the flag on in the definitions: what the sweep measures due
        "defs/flags.toml": F.DEFS_BODY + 'removeme = "true"\n',
        "docs/runbook.md": F.RUNBOOK_BODY})
    from .state_fixtures import open_cycle

    # D7 (WR-flags-jobs-2) reads a released enable story: its cycle closed
    # with a version through the store's door. The story rides its own
    # cycle c-rel, closed after the origin's record stands (status --fix);
    # the decisions' cycle c-1 stands open beneath the bare settles.
    _status_fix(root)
    open_cycle(root, "c-rel")
    F.deliver(root, "S-9.01")
    _enable(root, "removeme", story="S-9.02", cycle="c-rel")
    F.write_record(root, "removeme", story="S-9.01",
                   remove_when="date:2026-01-01")
    _removal_flag_config(root, "human")
    FL.write_toolchain(root, FL.toolchain_text())
    # the pair's origin carries no cycle record: the decisions' cycle must
    # stand open, or the store's doors read nothing — the bare settle of a
    # decision seeks the open cycles
    open_cycle(root, CYCLE)
    open_cycle(root, "c-1")
    FL.spec_decision(root, accepted=["ADR-007"])
    FL.removal_decision(root, "removeme", cycle=CYCLE)
    subprocess.run(["git", "-C", str(root / ".factory"), "add", "-A"],
                   check=True, capture_output=True, text=True)
    subprocess.run(["git", "-C", str(root / ".factory"), "-c", "user.name=A",
                    "-c", "user.email=a@example.invalid", "commit", "-qm",
                    "flags fixture"], check=True, capture_output=True,
                   text=True)
    answer = run_sync(root, "decide")
    assert answer["ok"] is True, answer
    _mounted(ns.clone)  # the join writes B's delivery and team keys
    # B's checkout is the clone base, the join's file uncommitted over it,
    # and no clone record yet: take the fetched state whole, then the
    # remedy the first sync names on a join with team use on
    from vsdd.state import mount

    subprocess.run(["git", "-C", str(ns.clone / ".factory"), "reset",
                    "--hard", f"refs/remotes/upstream/{mount.STATE_BRANCH}"],
                   check=True, capture_output=True, text=True)
    _status_fix(ns.clone)
    catch_up(ns.clone)
    return ns


def _status_fix(clone) -> None:
    """The remedy the first sync names on a clone that joined with team use
    on: one ``vsdd status --fix``, in process."""
    from vsdd.cli import dispatch

    out, err = io.StringIO(), io.StringIO()
    code = dispatch.main(["-C", str(clone), "status", "--fix"], stdout=out,
                         stderr=err, stdin_tty=True,
                         environ={"HOME": str(clone)})
    assert code == 0, err.getvalue() + out.getvalue()

"""A deadline that strikes behind a rule's return — behind the gathering of
its results, behind ``_applies``, behind the logging of a crash — is that
rule's timeout, never an escaped alarm (ORCH-1116; HD3, HD4).

Two families of test stand here.

The sweep is the guard of record: a deterministic walk of the real delivery
points, with no sleep, no large list and nothing of the machine's load in it.
``sys.settrace``, with ``frame.f_trace_opcodes`` on :func:`_run_guarded`'s
frame, watches the runner from the stand-in's return to the disarm of the
alarm and raises ``_Deadline`` at each opcode it executes there, one call per
opcode — where the handler of an alarm that expired while the rule's call
unwound raises. Three opcodes are passed over — the marker of a branch not
taken, the filler, and POP_EXCEPT, which ends an ``except`` block without
running a handler of its own: the interpreter runs no handler there, so a
strike raised there is one no alarm can make, and the compiler leaves some of
them outside every handler's range (measured on 2026-12-07 under CPython
3.15.0rc3: three of the four sweeps escaped at such markers alone, while 3.11
and 3.14 passed).
Four cases: a rule that returns no results, a rule that
returns one Block, ``_applies`` returning False, and a fault raised outside
the rule while its crash is logged. Every point must answer
``[probe/runner_timeout]`` in gate, exit 10, with no traceback and no
``_Deadline`` on stderr and a ``rule.timeout`` event for probe. Measured on
the base 82a5a5f7 of 2026-12-07: under the per-rule try alone the strike
propagated past :func:`vsdd.hooks.main.run` at the loop's own opcodes after
``END_FOR``/``POP_ITER`` — behind a no-result rule's return, behind ``_applies``
and behind a crash's logging alike — and the real launcher (sh launch.sh hook
gate) printed the traceback and answered ``[launch_rc_1]``, exit 2, with no
rule named and no timeout recorded; under the one guard over the whole rule
loop, every point answers the timeout.

Beside the sweep, three tests carried from that round stand: the strike at the
gathering raised by a stand-in results list, the alarm armed while a rule
still runs, and no itimer left armed past the runner.

The ``blocked`` line of the guard reads through the module-level helper
``_any_block`` (co-final-product-203-C2-1): where the compiler inlines the
flag's loop into ``_run_guarded`` (CPython 3.14, 3.15), its backward jump
landed in the gap between the guard's exception-table entries — offset 1024
under 3.14.10, 1028 under 3.15.0rc3, measured on the base e8c5f5a8 of
2026-12-07 — and a deadline delivered there escaped past the try and past the
``with`` (a traceback, ``[launch_rc_1]``, exit 2, the alarm's handler left
installed). Two tests of that round stand here: the static test walks the
exception table of ``_run_guarded`` on the running interpreter — every opcode
at which the interpreter can run a handler, from the outer try's first
instruction to the CALL of ``alarm.disarm``, must lie in an entry whose
handler chain reaches the ``except _Deadline`` — and the two-rule sweep
strikes at every delivery point behind an advisor's return, over the
``blocked`` line of the next rule, down to the disarm.

The median of twenty real-launcher calls of ``echo hi`` on the tree of this
round was measured at 647.4 ms; on the base 82a5a5f7 at 626.5 ms (measured
2026-12-07, two interleaved blocks of twenty calls on each tree; the blocks
spread from 636.8 to 658.0 ms on the tree and from 618.7 to 634.3 ms on the
base, so the change costs nothing the machine's own spread does not hold).
"""

from __future__ import annotations

import dis
import inspect
import signal
import sys

from tests.hooks import runner_helpers as helpers
from tests.hooks.test_runner import base_env, bash_call, entry, read_events
from vsdd.hooks import main as hook_main

FIXTURES = "tests.hooks.fixture_rules"

INSTALLER_SOURCE = '''\
"""Wraps _run_rule so the probe rule's returned results raise _Deadline as
the runner gathers them (raised by hand, at the loop)."""
from vsdd.hooks import main as _main

_real = _main._run_rule


class _Strike(list):
    def __iter__(self):
        yield from list.__iter__(self)
        raise _main._Deadline()


def _wrapper(entry, ctx, outcomes):
    results, crashed = _real(entry, ctx, outcomes)
    if entry.id != "probe":
        return results, crashed
    return _Strike(results), crashed


_main._run_rule = _wrapper


def check(ctx, cfg):
    return None
'''

PROBE_RULE_SOURCE = '''\
"""The stand-in rule under the deadline: one ordinary Block."""
from vsdd.hooks.model import Block


def check(ctx, cfg):
    return Block("fixture_block", "the fixture rule blocks this call", "instead")
'''

ALLOW_RULE_SOURCE = '''\
"""The stand-in rule under the deadline: an ordinary allow, no results."""


def check(ctx, cfg):
    return None
'''

ADVISOR_SOURCE = '''\
"""The stand-in rule under the deadline: an ordinary advise, no block."""
from vsdd.hooks.model import Advise


def check(ctx, cfg):
    return Advise("fixture_advice", "the fixture rule advises this call")
'''

#: The opcodes at which the interpreter runs no code of its own and never the
#: handler of a pending signal: the marker of a branch not taken (CPython 3.14
#: on), the filler, and POP_EXCEPT, which ends an ``except`` block without
#: running a handler of its own and cannot raise. Its exception-table entry
#: leads straight to the enclosing handler, past the restore of the handled
#: exception the block just ended (measured under 3.14.10 on the crash sweep's
#: POP_EXCEPT, entry 2408-2422 -> 2438), so a strike raised there would leave
#: the sweep's own probe exception handled in this process. The sweep neither
#: records nor strikes at them.
NEVER_A_DELIVERY_POINT = frozenset({"NOT_TAKEN", "NOP", "POP_EXCEPT"})

OBSERVER_SOURCE = '''\
"""Records whether the alarm is armed while the rule itself runs."""
import signal

observed = {}


def check(ctx, cfg):
    observed["remaining"] = signal.getitimer(signal.ITIMER_REAL)[0]
    observed["handler"] = signal.getsignal(signal.SIGALRM)
    return None
'''


def _register(name: str, source: str):
    helpers.rule_module(name, source)
    return entry(name.replace("_", "-"), f"vsdd.rules.{name}")


def _stand_ins():
    """The installer and probe rules of the strike, freshly registered."""
    helpers.rule_module("strike_probe", PROBE_RULE_SOURCE)
    return (
        _register("strike_installer", INSTALLER_SOURCE),
        entry("probe", "vsdd.rules.strike_probe"),
    )


def _restore(original_run_rule):
    """The installer's patch is taken back out, and the stand-in rule modules
    with it: no other test of the process runs under the strike."""
    hook_main._run_rule = original_run_rule
    for name in ("strike_installer", "strike_probe", "alarm_observer"):
        sys.modules.pop(f"vsdd.rules.{name}", None)


class _BehindReturn:
    """A tracer of ``_run_guarded``'s frame.

    It marks the opcodes the runner executes behind the stand-in's return,
    from that return to the disarm of the alarm — the real delivery points of
    an alarm that expired while the rule's call unwound. In watch mode it
    records them; in strike mode it raises ``_Deadline`` at one of them.
    """

    def __init__(self, marker_code):
        self.marker_code = marker_code  # the stand-in: behind its return ...
        self.offsets = []               # ... the runner's opcodes, in order
        self.strike_at = None           # an offset to raise at, or None
        self._behind = False
        self._stopped = False
        self._previous = None
        self._plain = {}                # a code object's plain opcodes, read once

    def __enter__(self):
        self._previous = sys.gettrace()
        # CPython 3.12 emits 'opcode' events only where some frame's
        # f_trace_opcodes was set True BEFORE sys.settrace() was called
        # (documented "Changed in version 3.12", taken back in 3.13;
        # python/cpython issue 114480): without the flip below the first
        # sweep of a process collects no delivery point under 3.12 and
        # fails at the sweep's ``assert points``. Setting the flag once
        # on this caller's frame arms the interpreter-wide behaviour for
        # the settrace call that follows; 3.11, 3.13, 3.14 and 3.15 do
        # not mind (measured on 2026-12-09, ORCH-1372's rider).
        here = sys._getframe()
        here.f_trace_opcodes = True
        here.f_trace_opcodes = False
        sys.settrace(self._global)
        return self

    def __exit__(self, *exc_info):
        sys.settrace(self._previous)
        return False

    def _global(self, frame, event, arg):
        if event != "call":
            return None
        code = frame.f_code
        if code.co_qualname == "_Alarm.disarm":
            self._stopped = True
            return None
        if code is self.marker_code:
            return self._marker
        if code.co_name == "_run_guarded":
            frame.f_trace_opcodes = True
            return self._opcode
        return None

    def _opname(self, code, offset):
        """The name of the opcode at ``offset``, read from the code object's
        plain bytecode (``co_code`` gives it without the tracer's own marks)."""
        plain = self._plain.get(code)
        if plain is None:
            plain = self._plain[code] = code.co_code
        return dis.opname[plain[offset]]

    def _marker(self, frame, event, arg):
        if event == "return":
            self._behind = True
        return self._marker

    def _opcode(self, frame, event, arg):
        if event == "line":
            frame.f_trace_opcodes = True
        elif event == "opcode" and self._behind and not self._stopped:
            offset = frame.f_lasti
            if self._opname(frame.f_code, offset) in NEVER_A_DELIVERY_POINT:
                return self._opcode
            if self.strike_at is not None:
                if offset == self.strike_at:
                    raise hook_main._Deadline()
            elif not self.offsets or self.offsets[-1] != offset:
                self.offsets.append(offset)
        return self._opcode


def _sweep(tmp_path, name, entries, marker_code, *, expected_rules=("probe",)):
    """Walks the real delivery points of one case, one call per point. The
    deadline a strike takes is the rule last begun, so ``expected_rules``
    names every rule the walk can name (one rule for the single-rule sweeps,
    both rules of the two-rule sweep)."""
    points = []
    project = helpers.make_project(tmp_path / "collect" / name)
    with _BehindReturn(marker_code) as watcher:
        code, out, err = helpers.run_hook(
            bash_call(project, "echo hi"), "gate", entries=entries, env=base_env(project),
        )
    points = list(watcher.offsets)
    assert points, f"{name}: no delivery point behind the stand-in's return"
    assert err == "" or "Traceback" not in err, (name, "collect", err)

    for offset in points:
        project = helpers.make_project(tmp_path / f"sweep-{name}" / f"op{offset:04d}")
        with _BehindReturn(marker_code) as striker:
            striker.strike_at = offset
            code, out, err = helpers.run_hook(
                bash_call(project, "echo hi"), "gate", entries=entries, env=base_env(project),
            )
        # the strike left no handled exception behind in this process: a
        # strike at POP_EXCEPT (were it swept) would slip the restore of the
        # exception the ended block handled and soil every later traceback
        assert sys.exc_info() == (None, None, None), (name, offset, sys.exc_info())
        assert code == 10, (name, offset, code, err)
        # the escaped deadline is the timeout it should have been:
        assert any(f"{rule}/runner_timeout" in err for rule in expected_rules), \
            (name, offset, err)
        # no escaped alarm anywhere in the call's words:
        assert "Traceback" not in err, (name, offset, err)
        assert "_Deadline" not in err, (name, offset, err)
        timeouts = [ev for ev in read_events(project) if ev["type"] == "rule.timeout"]
        assert timeouts, (name, offset, "no rule.timeout event", err)
        assert timeouts[0]["rule"] in expected_rules, (name, offset, timeouts)
        assert timeouts[0]["error"] == "deadline", (name, offset, timeouts)


def test_sweep_behind_a_rule_that_returns_no_results(tmp_path):
    """Every delivery point behind a no-result rule's return — an ordinary
    allow — down to the disarm, is the rule's timeout."""
    originals = (hook_main._run_rule,)
    real = hook_main._run_rule

    def wrapper(entry_, ctx, outcomes):
        return real(entry_, ctx, outcomes)  # the allow rule: ([], False)

    try:
        helpers.rule_module("sweep_allow", ALLOW_RULE_SOURCE)
        probe = entry("probe", "vsdd.rules.sweep_allow")
        hook_main._run_rule = wrapper
        _sweep(tmp_path, "no-results", (probe,), wrapper.__code__)
    finally:
        _restore(originals[0])


def test_sweep_behind_a_rule_that_returns_one_block(tmp_path):
    """Every delivery point behind a one-Block rule's return, down to the
    disarm, is the rule's timeout."""
    originals = (hook_main._run_rule,)
    real = hook_main._run_rule

    def wrapper(entry_, ctx, outcomes):
        return real(entry_, ctx, outcomes)  # the blocking rule: one Block

    try:
        helpers.rule_module("sweep_block", PROBE_RULE_SOURCE)
        probe = entry("probe", "vsdd.rules.sweep_block")
        hook_main._run_rule = wrapper
        _sweep(tmp_path, "one-block", (probe,), wrapper.__code__)
    finally:
        _restore(originals[0])


def test_sweep_behind_applies_returning_false(tmp_path):
    """Every delivery point behind _applies answering no, down to the disarm,
    is the running rule's timeout."""
    original = hook_main._applies
    real = hook_main._applies

    def wrapper(entry_, ctx):
        return real(entry_, ctx) and False  # answers False, by the runner

    try:
        helpers.rule_module("sweep_skipped", ALLOW_RULE_SOURCE)
        probe = entry("probe", "vsdd.rules.sweep_skipped")
        hook_main._applies = wrapper
        _sweep(tmp_path, "applies-false", (probe,), wrapper.__code__)
    finally:
        hook_main._applies = original


def test_sweep_behind_the_crash_logging(tmp_path):
    """A fault raised outside the rule, its crash logged, then every delivery
    point behind _rule_crashed's return, down to the disarm, is the rule's
    timeout."""
    original_applies = hook_main._applies
    original_crashed = hook_main._rule_crashed
    real_crashed = hook_main._rule_crashed

    def applies(entry_, ctx):
        raise RuntimeError("the probe's fault, raised outside the rule")

    def crashed(entry_, ctx, exc, outcomes):
        return real_crashed(entry_, ctx, exc, outcomes)

    try:
        helpers.rule_module("sweep_crashing", ALLOW_RULE_SOURCE)
        probe = entry("probe", "vsdd.rules.sweep_crashing")
        hook_main._applies = applies
        hook_main._rule_crashed = crashed
        _sweep(tmp_path, "crash-logged", (probe,), crashed.__code__)
    finally:
        hook_main._applies = original_applies
        hook_main._rule_crashed = original_crashed


def test_deadline_behind_the_return_is_the_rules_timeout(tmp_path):
    """The strike at the gathering is the rule's timeout: [probe/runner_timeout]
    beside the rule's own verdict, no traceback, the rule.timeout event
    recorded, and the rules after the striking one did not run."""
    original = hook_main._run_rule
    try:
        installer, probe = _stand_ins()
        after = entry("after-rule", f"{FIXTURES}.blocking")
        project = helpers.make_project(tmp_path)
        code, out, err = helpers.run_hook(
            bash_call(project, "echo hi"), "gate",
            entries=(installer, probe, after), env=base_env(project),
        )
        assert code == 10, err
        # The rule's own answer inside the deadline stands, byte for byte:
        assert "probe/fixture_block" in err, err
        # the escaped deadline is the timeout it should have been:
        assert "probe/runner_timeout" in err, err
        assert "was still running when its 4 s deadline passed" in err, err
        # no escaped alarm anywhere in the call's words:
        assert "Traceback" not in err, err
        assert "_Deadline" not in err, err
        # the rules after the striking rule did not run:
        assert "after-rule" not in err, err
        types = [event["type"] for event in read_events(project)]
        assert "rule.timeout" in types, types
        timeouts = [event for event in read_events(project) if event["type"] == "rule.timeout"]
        assert timeouts[0]["rule"] == "probe", timeouts
        assert timeouts[0]["error"] == "deadline", timeouts
    finally:
        _restore(original)


def test_the_alarm_is_armed_while_a_rule_still_runs(tmp_path):
    """HD4's other side: the runner never disarms the alarm while a rule still
    runs — during the rule, the deadline's handler is armed and set."""
    original = hook_main._run_rule
    try:
        observer = helpers.rule_module("alarm_observer", OBSERVER_SOURCE)
        observed_rule = entry("observer", "vsdd.rules.alarm_observer")
        project = helpers.make_project(tmp_path)
        code, out, err = helpers.run_hook(
            bash_call(project, "echo hi"), "gate",
            entries=(observed_rule,), env=base_env(project),
        )
        assert code == 0, err
        assert observer.observed["remaining"] > 0.0, observer.observed
        assert observer.observed["handler"] is hook_main._raise_deadline, observer.observed
    finally:
        _restore(original)


def test_no_alarm_is_left_armed_past_the_runner(tmp_path):
    """HD4: whatever the call decided, the runner leaves no itimer behind it —
    after a call whose deadline struck at the gathering, and after a plain
    call, the interval timer stands at zero."""
    original = hook_main._run_rule
    try:
        installer, probe = _stand_ins()
        project = helpers.make_project(tmp_path)
        code, out, err = helpers.run_hook(
            bash_call(project, "echo hi"), "gate",
            entries=(installer, probe), env=base_env(project),
        )
        assert code == 10, err  # the strike path ended in the rule's timeout
        assert "probe/runner_timeout" in err, err
        assert signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0)

        code, out, err = helpers.run_hook(
            bash_call(project, "echo hi"), "gate",
            entries=(entry("plain", f"{FIXTURES}.blocking"),), env=base_env(project),
        )
        assert code == 10, err
        assert signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0)
    finally:
        _restore(original)


# --- the ``blocked`` line's helper (co-final-product-203-C2-1) ------------

#: The opcodes the static walk below treats as delivery points of a pending
#: signal's handler in ``_run_guarded``'s frame: the resumes, the call family
#: (with 3.11's PRECALL), the backward jumps, the conditional pop jumps
#: (3.11's FORWARD and BACKWARD spellings, and the merged spelling that 3.12
#: and every later build compile to) and COMPARE_OP. The measured delivery
#: points (ORCH-1372, a real 20 µs timer over a
#: guard-shaped loop): under 3.11.17 the handler fired at CALL (39,066
#: strikes), PRECALL (21,356), JUMP_BACKWARD (47,230) and a COMPARE_OP fused
#: with a backward conditional jump (1,774); under 3.12.15, 3.14.10 and
#: 3.15.0rc3 at CALL and JUMP_BACKWARD alone. The other members stand in the
#: set on purpose beyond those measured points, so a delivery the
#: interpreter moves to one of them -- a conditional jump the compiler fuses
#: differently on some build -- is still read by the static walk instead of
#: passing it unseen (the walk is
#: test_the_guard_covers_every_delivery_point_of_its_region, below).
#: NOT_TAKEN, NOP and POP_EXCEPT run no handler and are excluded
#: (NEVER_A_DELIVERY_POINT, above) — the strike of a real alarm is never
#: delivered there, and the compiler may leave them outside every entry of
#: the table. The static walk of the region leaves nothing uncovered under
#: any of the four on 2026-12-09 but NOP, one JUMP_FORWARD
#: (3.11) and NOT_TAKEN (3.15) — every PRECALL, POP_JUMP_*_IF_* and
#: COMPARE_OP instruction of the region lies in a chain that reaches the
#: ``except _Deadline`` — so the widened roster holds there, and a future
#: uncovered member can no longer pass the static test unseen under 3.11
#: or 3.12. Names absent from an interpreter's own bytecode never match
#: and are harmless (measured on the base 106ab755).
HANDLER_OPCODES = frozenset({
    "JUMP_BACKWARD", "JUMP_BACKWARD_NO_INTERRUPT", "RESUME", "RESUME_CHECK",
    "CALL", "CALL_KW", "CALL_FUNCTION", "CALL_FUNCTION_EX", "CALL_METHOD",
    "PRECALL", "COMPARE_OP",
    "POP_JUMP_FORWARD_IF_FALSE", "POP_JUMP_FORWARD_IF_TRUE",
    "POP_JUMP_FORWARD_IF_NONE", "POP_JUMP_FORWARD_IF_NOT_NONE",
    "POP_JUMP_BACKWARD_IF_FALSE", "POP_JUMP_BACKWARD_IF_TRUE",
    "POP_JUMP_BACKWARD_IF_NONE", "POP_JUMP_BACKWARD_IF_NOT_NONE",
    "POP_JUMP_IF_FALSE", "POP_JUMP_IF_TRUE",
    "POP_JUMP_IF_NONE", "POP_JUMP_IF_NOT_NONE",
})


def test_the_guard_covers_every_delivery_point_of_its_region():
    """The static test of the guard (co-final-product-203-C2-1, part (a)):
    every opcode of ``_run_guarded`` at which the interpreter can run a
    handler, from the outer try's first instruction to the CALL of
    ``alarm.disarm``, lies in an exception-table entry whose handler chain
    reaches the ``except _Deadline`` compare. The walk selects by the try's
    source lines alone, so the handler blocks the compiler lays outside the
    linear span — the body of the inner ``except Exception`` handler, from
    3.12 on — are measured too. This is the guard the runner
    answers to, read where the code runs — under 3.11 and 3.12 the inlined
    ``any()`` did not exist and this passed on the base; under 3.14.10 and
    3.15.0rc3 it failed at the inlined loop's JUMP_BACKWARD (offsets 1024
    and 1028, line of the ``blocked`` flag) until the loop moved into
    ``_any_block``."""
    code = hook_main._run_guarded.__code__
    instructions = list(dis.get_instructions(code))
    entries = list(dis.Bytecode(code).exception_entries)

    def handler_of(offset):
        for table_entry in reversed(entries):
            if table_entry.start <= offset < table_entry.end:
                return table_entry.target
        return None

    # The one handler that names the deadline: its first instructions load
    # the name ``_Deadline`` for the ``except _Deadline`` compare.
    deadlines = {
        table_entry.target
        for table_entry in entries
        if any(
            instruction.opname in ("LOAD_GLOBAL", "LOAD_NAME")
            and instruction.argval == "_Deadline"
            for instruction in instructions
            if table_entry.target
            <= instruction.offset < table_entry.target + 4
        )
    }
    assert len(deadlines) == 1, deadlines
    the_deadline = deadlines.pop()

    # The region: the outer try's first instruction to the disarm's CALL,
    # read from the source so the anchors move with the code.
    source = inspect.getsource(hook_main._run_guarded).splitlines()
    first_line = code.co_firstlineno
    try_line = first_line + next(
        n for n, line in enumerate(source) if line.strip().startswith("try:")
    )
    disarm_line = first_line + next(
        n for n, line in enumerate(source) if "alarm.disarm()" in line
    )

    # Selected by the try's source lines alone, never by an offset window:
    # from CPython 3.12 on the body of the inner ``except Exception``
    # handler is compiled after the disarm, out of the try's linear span,
    # and an offset window would leave the crash-logging path's CALL of
    # ``_rule_crashed`` and the ``continue``'s back-jump unmeasured (the
    # CALL 2398 and JUMP_BACKWARD 2418 under 3.14.10, measured on the tree
    # of this round).
    unchecked = []
    for instruction in instructions:
        position = instruction.positions
        line = position.lineno if position else None
        if line is None or not (try_line <= line <= disarm_line):
            continue
        if instruction.opname not in HANDLER_OPCODES:
            continue
        seen, covered, at = set(), False, instruction.offset
        while at is not None and at not in seen:
            seen.add(at)
            at = handler_of(at)
            if at == the_deadline:
                covered = True
                break
        if not covered:
            unchecked.append((instruction.offset, instruction.opname, line))
    assert not unchecked, (
        "delivery points of the guard's own region outside every handler "
        "chain that reaches the except _Deadline:", unchecked,
    )


def test_sweep_behind_an_advisor_then_an_allow_rule(tmp_path):
    """The two-rule sweep (co-final-product-203-C2-1, part (b)): an advisor
    leaves an Advise in ``outcomes``, then an allow rule begins. From the
    first rule's return to the disarm the runner crosses the ``blocked``
    line — whose loop CPython 3.14 and 3.15 once inlined into this frame,
    its backward jump unhandled — and every delivery point of the walk
    answers the timeout of the rule last begun, no traceback and no escaped
    alarm. On the base, with the inlined any(), this sweep escaped at that
    jump (offset 1024 under 3.14.10, 1028 under 3.15.0rc3)."""
    original = hook_main._run_rule
    try:
        advisor_module = helpers.rule_module("sweep_advisor", ADVISOR_SOURCE)
        helpers.rule_module("sweep_second", ALLOW_RULE_SOURCE)
        advisor = entry("sweep-advisor", "vsdd.rules.sweep_advisor", kind="advisor")
        second = entry("second-allow", "vsdd.rules.sweep_second")
        _sweep(
            tmp_path, "advisor-then-allow", (advisor, second),
            advisor_module.check.__code__,
            expected_rules=("sweep-advisor", "second-allow"),
        )
    finally:
        _restore(original)

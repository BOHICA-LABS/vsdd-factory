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
unwound raises. Two opcodes are passed over, the marker of a branch not taken
and the filler: the interpreter runs no handler there, so a strike raised
there is one no alarm can make, and the compiler leaves some of them outside
every handler's range (measured on 2026-12-07 under CPython 3.15.0rc3: three
of the four sweeps escaped at such markers alone, while 3.11 and 3.14 passed).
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

The median of twenty real-launcher calls of ``echo hi`` on the tree of this
round was measured at 647.4 ms; on the base 82a5a5f7 at 626.5 ms (measured
2026-12-07, two interleaved blocks of twenty calls on each tree; the blocks
spread from 636.8 to 658.0 ms on the tree and from 618.7 to 634.3 ms on the
base, so the change costs nothing the machine's own spread does not hold).
"""

from __future__ import annotations

import dis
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

#: The opcodes at which the interpreter runs no code of its own and never the
#: handler of a pending signal: the marker of a branch not taken (CPython 3.14
#: on) and the filler. The sweep neither records nor strikes at them.
NEVER_A_DELIVERY_POINT = frozenset({"NOT_TAKEN", "NOP"})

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


def _sweep(tmp_path, name, entries, marker_code):
    """Walks the real delivery points of one case, one call per point."""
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
        assert code == 10, (name, offset, code, err)
        # the escaped deadline is the timeout it should have been:
        assert "probe/runner_timeout" in err, (name, offset, err)
        # no escaped alarm anywhere in the call's words:
        assert "Traceback" not in err, (name, offset, err)
        assert "_Deadline" not in err, (name, offset, err)
        timeouts = [ev for ev in read_events(project) if ev["type"] == "rule.timeout"]
        assert timeouts, (name, offset, "no rule.timeout event", err)
        assert timeouts[0]["rule"] == "probe", (name, offset, timeouts)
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

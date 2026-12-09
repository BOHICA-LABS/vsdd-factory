"""ORCH-2023 (round co-final-product-410): the read walls' command-wide
judgments — the shell reader's second reading and the identities of its walked
segments, the exported names, the function rule's answer — are made once a
hook call and handed to the per-segment walk, where
``rules/read_walls.py::_git_revisions`` read the whole command again for every
segment: the time grew with the square of the count of statements for a caller
the holdout wall holds, and a command of several hundred statements that holds
a git call met the runner's four-second bound and was refused with the
runner's deadline sentence in the place of the wall's own (the cells
``q5b10`` of ``tests/hooks/fix_holdout_git_wall_cases.json`` among them).

No answer moves: every judgment here is the functions' own, hoisted and not
rewritten, and a refusal is never turned into a pass to save time. The store
is the call's own context (``ctx._cache``), keyed by the command's identity:
nothing survives the hook call.

The judgments' in-process counts were measured on the round's base 30bb4747
(2026-12-09): 705 calls of each of the three in one hook call of the cost form
at 700 statements — one a walked segment. The scale play read 0.1026 s at
n = 200 against 2.0428 s at n = 800, about twenty times; after the cure,
0.0012 s against 0.0044 s, about 3.7. Through the shipped launcher the cost
form fell from 2.111 s to 1.008 s at n = 700 and from 3.184 s to 1.061 s at
n = 1000 (half the runner's 4 s bound is 2.0 s), under Python 3.11.17,
3.14.10 and 3.15.0rc3 alike.
"""

from __future__ import annotations

import os
import time
from types import SimpleNamespace

from vsdd.hooks import gitrev, shell, writes
from vsdd.rules import read_walls

#: The cost form: a function body of n statements that ends in a git call,
#: called behind a redirecting assignment — the shape of the cells q5b10
#: (700 statements) the hosted leg reads red by the runner's bound.


def _cost_text(n: int) -> str:
    body = "true; " * n
    return "f() { " + body + "git log -p -1; }; GIT_DIR=$PWD/.factory f"


class _WalledRow:
    """The walled caller's row: the holdout class is denied the caller."""

    name = "implementer"
    spike = False

    def __init__(self):
        self._deny = ["holdout"]

    def get(self, key, default=None):
        if key == "read_deny":
            return self._deny
        return default


def _context(text: str, cwd: str = "/proj") -> SimpleNamespace:
    """The call's own context, as the runner builds it: the parsed command,
    its names threaded, and the store of one hook call."""
    command = writes.thread_names(shell.parse(text, cwd))
    return SimpleNamespace(command=command, project=None, config=None, cwd=cwd,
                           _cache={})


def _play_hook_call(ctx):
    """One hook call of the cost form: the wall's judgment over every walked
    segment, as ``_bash`` plays the git wall. Returns the last block seen."""
    row = _WalledRow()
    seed = os.path.abspath(ctx.cwd) if ctx.cwd else ""
    last = None
    for segment, candidates, unplaced, whole in read_walls._walked(
            ctx.command.segments, (seed,) if seed else ()):
        block = read_walls._git_revisions(ctx, row, segment, candidates, unplaced, whole)
        if block is not None:
            last = block
    return last


def _instrumented():
    """The three command-wide judgments under counters that keep the answers
    the functions' own: (counter, restore)."""
    counter = {"second_reading": 0, "exported_names": 0, "function_rule": 0}
    real = (shell.second_reading, gitrev.exported_names, gitrev.function_rule)

    def _wrap(name, fun):
        def counted(*args, **kwargs):
            counter[name] += 1
            return fun(*args, **kwargs)
        return counted

    shell.second_reading = _wrap("second_reading", real[0])
    gitrev.exported_names = _wrap("exported_names", real[1])
    gitrev.function_rule = _wrap("function_rule", real[2])

    def restore():
        shell.second_reading, gitrev.exported_names, gitrev.function_rule = real
    return counter, restore


_ONES = {"second_reading": 1, "exported_names": 1, "function_rule": 1}


def test_the_command_judgments_run_once_a_hook_call():
    """The judgments that are the command's and not the segment's are made
    once a hook call: the cost form at 700 statements walks 705 segments and
    each of the three judgments is read once, not once a segment."""
    ctx = _context(_cost_text(700))
    counter, restore = _instrumented()
    try:
        block = _play_hook_call(ctx)
    finally:
        restore()
    assert counter == _ONES, counter
    # the walk judged every segment: the context's store holds the one entry
    # the hook call made, keyed by the command's identity, the command itself
    # riding in it
    store = ctx._cache["read-walls.command"]
    assert len(store) == 1
    for entry in store.values():
        assert entry[4] is ctx.command
    assert block is not None and block.code == "class_denied", block


def test_no_state_between_hook_calls():
    """A second hook call of its own reads its own judgments: the store is
    the call's context's, never the module's. After each hook call, that
    call's own context's ``read-walls.command`` holds exactly one entry, and
    it is that call's command's — a module-level store in place of the
    context's own leaves the context's ``_cache`` without the key and fails
    here."""
    counter, restore = _instrumented()
    try:
        first = _context(_cost_text(700))
        _play_hook_call(first)
        assert counter == _ONES, counter
        first_entries = first._cache["read-walls.command"]
        assert len(first_entries) == 1
        for entry in first_entries.values():
            assert entry[4] is first.command
        counter["second_reading"] = counter["exported_names"] = counter["function_rule"] = 0
        second = _context(_cost_text(700))
        assert "read-walls.command" not in second._cache
        _play_hook_call(second)
        assert counter == _ONES, counter
        second_entries = second._cache["read-walls.command"]
        assert len(second_entries) == 1
        for entry in second_entries.values():
            assert entry[4] is second.command
    finally:
        restore()


def test_a_second_command_of_one_context_reads_not_the_first_s_judgments():
    """The store is keyed by the command's identity: a second command set on
    the same context is judged by its own text, its exported names and its
    own function rule, never by the first command's entry."""
    first = _context("f() { true; }; true")  # exports no redirecting name
    second = _context("GIT_DIR=$PWD/.factory; git log -p -1")
    counter, restore = _instrumented()
    try:
        _play_hook_call(first)
        ctx = SimpleNamespace(command=second.command, project=None, config=None,
                              cwd=first.cwd, _cache=first._cache)
        block = _play_hook_call(ctx)
    finally:
        restore()
    store = first._cache["read-walls.command"]
    assert len(store) == 2, sorted(store)
    assert store[id(first.command)][2] == ()
    assert store[id(second.command)][2] == ("GIT_DIR",), store[id(second.command)][2]
    # the second command's git call keeps the wall's own refusal
    assert block is not None and block.code == "class_denied", block
    assert "GIT_DIR" in block.reason, block.reason


def test_the_walk_stays_linear_in_the_statements():
    """The scale the rider holds: the walk at n = 800 takes under six times
    the walk at n = 200 — the least of five plays a size, so a busy machine
    is not read red by one loaded play. Measured on the round's base the
    ratio was about twenty."""
    best = {}
    for n in (200, 800):
        times = []
        for _ in range(5):
            ctx = _context(_cost_text(n))
            start = time.perf_counter()
            _play_hook_call(ctx)
            times.append(time.perf_counter() - start)
        best[n] = min(times)
    assert best[800] < 6.0 * best[200], best
    assert best[800] < 2.0, best  # half the runner's bound, in process


def test_the_cost_form_keeps_the_walls_own_refusal_in_process():
    """No answer moves with the hoisting: the cost form's git call is refused
    with the wall's own class_denied — the words the cells q5b10 assert
    through the launcher: the form's function body holds the git call, so the
    refusal is the unread interior's, and it names the holdout class."""
    ctx = _context(_cost_text(700))
    counter, restore = _instrumented()
    try:
        block = _play_hook_call(ctx)
    finally:
        restore()
    assert block is not None and block.code == "class_denied", block
    assert "cannot be read" in block.reason, block.reason
    assert "holdout" in block.reason, block.reason

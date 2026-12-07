"""The round fix-job-log-tail (2026-12-06, on f2ccd35e): three tests that
failed once in a whole join suite and passed alone, each pinned at its
cause.

ORCH-821: the cut of a job log carries what an appending writer adds while
the payload itself is written, pass after pass, bounded by CARRY_PASSES; a
log no writer touches is cut byte for byte as before. ORCH-822: the release
gate's kill test waits for every design check the gate selected, not four
of five. ORCH-823: probe 10's first leg stops on the second leg's final
file, not on a run.json entry, and the agent-count write takes the entry
whose n is the attempt's own.

Race and carry cases are red on the base (f2ccd35e); the byte-for-byte and
corner cases are green there and pin the bound. The carry cases hold the
exact bytes -- the header, the kept tail, every addition once in order --
so a carry that copies a byte twice is red (JLT-9, JLT-10); and the count
of run.json writes nothing when the attempt's own entry is gone (JLT-11)."""
import json
import os
from pathlib import Path

from tests.design import design_path
from vsdd.gates import gate_release as gr
from vsdd.gates import jobs
from vsdd.gates.jobs import LOG_CAP, cut_log

# The bound of passes exists only on the fixed tree; on the base the file
# must still collect (the carry-loop cases are red there for their reason).
CARRY_PASSES = getattr(jobs, "CARRY_PASSES", 64)


def _line(number: int, width: int = 99) -> bytes:
    return f"line {number:0>5} ".ljust(width, ".").encode() + b"\n"


class _AppendingHandle:
    """Wraps the cut's own handle. Every append lands at the place the race
    needs it: after the cut's last read and before it writes its payload, or
    before one of the reads that follow the write -- without load, without a
    clock. With ``reads_fire`` the read hook also fires before the first
    write, so an append can land between the tail's read and the cut's next
    read (the cut's fourth read, the one that fills ``late``). With
    ``on_after_read`` the hook hangs AFTER a read instead of before it: it
    fires once, when the read numbered ``after_read`` (the cut's third, the
    tail read) has returned, so an append lands in the count window itself,
    before whatever the count line goes on to call -- the landed line's
    ``tell`` or any spelling of a fresh stat (ORCH-968)."""

    def __init__(
        self, inner, log_path, on_write=None, on_read=None, reads_fire=False,
        on_after_read=None, after_read=3,
    ):
        self.inner = inner
        self.log_path = log_path
        self.on_write = on_write
        self.on_read = on_read
        self.reads_fire = reads_fire
        self.on_after_read = on_after_read
        self.after_read = after_read
        self.reads = 0
        self.wrote = False

    def write(self, data):
        if not self.wrote:
            self.wrote = True
            if self.on_write is not None:
                self.on_write(self.log_path)
        return self.inner.write(data)

    def read(self, *a):
        if (self.wrote or self.reads_fire) and self.on_read is not None:
            self.on_read(self.log_path)
        data = self.inner.read(*a)
        if self.on_after_read is not None:
            self.reads += 1
            if self.reads == self.after_read:
                self.on_after_read(self.log_path)
        return data

    def __getattr__(self, name):
        return getattr(self.inner, name)

    def __enter__(self):
        self.inner.__enter__()
        return self

    def __exit__(self, *exc):
        return self.inner.__exit__(*exc)


def _append(path: Path, data: bytes) -> None:
    fd = os.open(path, os.O_WRONLY | os.O_APPEND)
    try:
        os.write(fd, data)
    finally:
        os.close(fd)


def _wrapped_cut(
    monkeypatch, log_path: Path, on_write=None, on_read=None, reads_fire=False,
    on_after_read=None, after_read=3,
):
    real_open = open

    def fake_open(path, mode="r", *args, **kwargs):
        handle = real_open(path, mode, *args, **kwargs)
        if Path(path) == log_path and mode == "r+b":
            return _AppendingHandle(
                handle, log_path,
                on_write=on_write, on_read=on_read, reads_fire=reads_fire,
                on_after_read=on_after_read, after_read=after_read,
            )
        return handle

    monkeypatch.setattr(jobs, "open", fake_open, raising=False)


def test_the_cut_carries_what_a_writer_adds_while_it_writes_its_payload(
    tmp_path, monkeypatch
):
    """ORCH-821: the writer's append lands between the cut's last read and
    its payload write; the carry must bring it back behind the kept bytes,
    and bring it back once: the whole file is the cut's payload and the ten
    added lines, byte for byte. A carry that copies a byte twice fails here
    (measured on the mark without `seen += len(more)`: 326,132 bytes where
    263,132 are right, the ten lines 64 times over)."""
    log_path = tmp_path / "x.log"
    body = b"".join(_line(n) for n in range(6000))
    log_path.write_bytes(body)
    added = b"".join(_line(n) for n in range(6000, 6010))
    _wrapped_cut(
        monkeypatch, log_path, on_write=lambda path: _append(path, added)
    )
    assert cut_log(log_path, over=2 * LOG_CAP) > 0
    data = log_path.read_bytes()
    _, payload = _expected_cut(body, LOG_CAP, 2 * LOG_CAP)
    expected = payload + added
    assert data == expected, (len(data), len(expected))


def test_the_carry_runs_for_three_passes(tmp_path, monkeypatch):
    """ORCH-821: an append before each of the first three reads that follow
    the payload write; every one of the three is carried, in order, once --
    the whole file is the cut's payload and the three additions, byte for
    byte (a carry that advances `seen` wrongly re-reads its own copies and
    the file grows by the same span pass after pass)."""
    log_path = tmp_path / "passes.log"
    body = b"".join(_line(n) for n in range(6000))
    log_path.write_bytes(body)
    chunks = [b"carry one\n", b"carry two\n", b"carry three\n"]
    state = {"pass": 0}

    def on_read(path):
        if state["pass"] < len(chunks):
            _append(path, chunks[state["pass"]])
            state["pass"] += 1

    _wrapped_cut(monkeypatch, log_path, on_read=on_read)
    assert cut_log(log_path, over=2 * LOG_CAP) > 0
    data = log_path.read_bytes()
    _, payload = _expected_cut(body, LOG_CAP, 2 * LOG_CAP)
    expected = payload + b"".join(chunks)
    assert data == expected, (len(data), len(expected))


def test_an_append_between_the_reads_is_carried_once(tmp_path, monkeypatch):
    """ORCH-821, part (b): what an appending writer adds between the tail's
    read and the cut's next read -- `late` -- is counted into `seen` when it
    is copied back behind the payload, so the carry's own reads begin behind
    it and it stands once. The whole file is the cut's payload and the ten
    late lines, byte for byte (measured on the mark without
    `seen += len(late)`: 264,132 bytes, the late lines twice)."""
    log_path = tmp_path / "late.log"
    body = b"".join(_line(n) for n in range(6000))
    log_path.write_bytes(body)
    late_lines = b"".join(_line(n) for n in range(6000, 6010))
    state = {"read": 0}

    def on_read(path):
        state["read"] += 1
        if state["read"] == 4:  # before the cut's fourth read: the `late` read
            _append(path, late_lines)

    _wrapped_cut(monkeypatch, log_path, on_read=on_read, reads_fire=True)
    assert cut_log(log_path, over=2 * LOG_CAP) > 0
    data = log_path.read_bytes()
    _, payload = _expected_cut(body, LOG_CAP, 2 * LOG_CAP)
    expected = payload + late_lines
    assert data == expected, (len(data), len(expected))


def test_a_writer_that_never_pauses_does_not_hold_the_cut(tmp_path, monkeypatch):
    """ORCH-821: a writer that adds a line before each of the first
    CARRY_PASSES + 8 reads and no more -- the cut ends after CARRY_PASSES
    reads, and the case ends under its break because the writer stops by
    itself."""
    log_path = tmp_path / "z.log"
    log_path.write_bytes(b"".join(b"line %05d\n" % n for n in range(60000)))
    state = {"read": 0}

    def on_read(path):
        state["read"] += 1
        if state["read"] <= CARRY_PASSES + 8:
            _append(path, b"more %05d\n" % state["read"])

    _wrapped_cut(monkeypatch, log_path, on_read=on_read)
    assert cut_log(log_path, over=2 * LOG_CAP) > 0
    assert state["read"] == CARRY_PASSES, state
    data = log_path.read_bytes()
    assert data.endswith(b"more %05d\n" % CARRY_PASSES)


def test_a_file_a_few_bytes_over_its_cap_ends(tmp_path):
    """ORCH-821: one line fills the file to the cap plus one byte; the cut
    ends whole, and the writer's next append lands directly behind it."""
    log_path = tmp_path / "y.log"
    line = b"x" * 99 + b"\n"
    body = line * (LOG_CAP // 100)
    body += b"y" * (LOG_CAP + 1 - len(body) - 1) + b"\n"
    assert len(body) == LOG_CAP + 1
    log_path.write_bytes(body)
    dropped = cut_log(log_path)
    data = log_path.read_bytes()
    assert dropped > 0 and data.startswith(b"# log cut:") and data.endswith(b"\n")
    assert len(data) < LOG_CAP + 200
    with open(log_path, "ab") as out:
        out.write(b"the next line\n")
    assert log_path.read_bytes() == data + b"the next line\n"


def test_a_small_drop_makes_room_for_the_header_without_truncating(tmp_path):
    """ORCH-821, the corner: a file a few bytes over its cap whose drop is
    smaller than the header -- the payload is longer than what was read, so
    nothing is truncated and the file ends exactly at what was kept."""
    log_path = tmp_path / "corner.log"
    body = b"a\n\n" + b"z\n" * (LOG_CAP // 2)
    assert body[2:3] == b"\n" and len(body) == LOG_CAP + 3
    log_path.write_bytes(body)
    dropped = cut_log(log_path)
    assert dropped == 3, dropped
    expected = b"# log cut: 3 bytes dropped\n" + body[3:]
    data = log_path.read_bytes()
    assert data == expected, (len(data), len(expected))
    with open(log_path, "ab") as out:
        out.write(b"the next line\n")
    assert log_path.read_bytes() == expected + b"the next line\n"


def test_the_count_names_bytes_before_the_kept_tail_when_a_writer_adds(
    tmp_path, monkeypatch
):
    """co-final-product-95-C1-1: an appending writer that adds bytes between
    the cut's seek to the end and its tail read does not shorten the count --
    it is read off the end the tail read met, so a log one byte over its cap
    whose window begins at a line start is cut with a count of exactly 1,
    never negative; the writer's early bytes are kept, and a line added
    between the late read and the payload write is torn at the payload's end
    with its last byte left, not overwritten whole (measured on the base
    163bb96f: '# log cut: -1 bytes dropped' and '# log cut: -99 bytes
    dropped', the 27-byte line overwritten whole)."""
    log_path = tmp_path / "count.log"
    body = b"\n" + b"x" * LOG_CAP  # one byte over the cap, window at a line start
    assert len(body) == LOG_CAP + 1
    log_path.write_bytes(body)
    early = b"E" * 2  # lands before the tail read: in the tail, not in the stat
    added = b"w" * 26 + b"!"  # 27 bytes, lands before the payload write
    state = {"read": 0}

    def on_read(path):
        state["read"] += 1
        if state["read"] == 3:  # before the cut's third read: the tail read
            _append(path, early)

    _wrapped_cut(
        monkeypatch,
        log_path,
        on_write=lambda path: _append(path, added),
        on_read=on_read,
        reads_fire=True,
    )
    dropped = cut_log(log_path, cap=LOG_CAP)
    assert dropped == 1, dropped
    data = log_path.read_bytes()
    assert data.split(b"\n")[0] == b"# log cut: 1 bytes dropped", data[:64]
    assert early in data  # the writer's early bytes are kept, not dropped
    assert data.endswith(b"!"), data[-40:]  # the added line is torn ...
    assert added not in data  # ... its last byte left, not overwritten whole


def test_the_count_takes_no_fresh_stat_when_a_writer_adds_in_the_count_window(
    tmp_path, monkeypatch
):
    """ORCH-968: a writer that adds a line in the cut's count window -- after
    the tail read ended, before the count line -- does not grow the count.
    The count is read off the end the tail read met (``handle.tell()``), so
    the header names 1 here, the bytes before the kept tail, and the line
    added in the window stands whole behind the kept bytes. The append is
    fired by the tail read's own return -- inside ``read``, as soon as the
    cut's third read has come back -- and not by any call the count line
    makes, so the test closes the whole class of the wrong reading and not
    one spelling of it: the landed line's ``tell``, a fresh ``os.fstat``
    over the handle's fd, a path stat ``os.stat(path).st_size`` and
    ``os.path.getsize(path)`` alike. Read off a fresh stat at the count line
    the count grows by the added line's length -- bytes the late read then
    keeps, not drops (measured on the stack's top 4b3f6845: 28 passed over
    the three landed files under ``os.fstat(handle.fileno()).st_size``;
    under ``os.stat(path).st_size`` and under ``os.path.getsize(path)`` the
    earlier count-event spelling, hanging on the handle's tell and fileno,
    left this test green -- the class was not closed; the after-read hook is
    red on all three spellings, 'assert 22 == 1';
    co-final-product-113-2, 2026-12-06)."""
    log_path = tmp_path / "count_window.log"
    body = b"\n" + b"x" * LOG_CAP  # one byte over the cap, window at a line start
    assert len(body) == LOG_CAP + 1
    log_path.write_bytes(body)
    early = b"E" * 2  # lands before the tail read: in the tail, not in the stat
    added = b"a" * 20 + b"\n"  # 21 bytes, land in the count window
    state = {"read": 0}

    def on_read(path):
        state["read"] += 1
        if state["read"] == 3:  # before the cut's third read: the tail read
            _append(path, early)

    def on_tail_read_returned(path):
        _append(path, added)  # after the tail read ended, before the count line

    _wrapped_cut(
        monkeypatch,
        log_path,
        on_read=on_read,
        reads_fire=True,
        on_after_read=on_tail_read_returned,
    )
    dropped = cut_log(log_path, cap=LOG_CAP)
    assert dropped == 1, dropped
    data = log_path.read_bytes()
    assert data.split(b"\n")[0] == b"# log cut: 1 bytes dropped", data[:64]
    assert early in data  # the writer's early bytes are kept, not dropped
    assert data.endswith(added)  # the line added at the count stands whole


def _expected_cut(body: bytes, cap: int, over: int) -> tuple[int, bytes]:
    """The rule a log no writer touches is cut by: the last cap bytes less a
    partial first line, under a header naming the bytes dropped, the
    previous cut's count carried forward."""
    if len(body) <= over:
        return 0, body
    carried = 0
    if body.startswith(b"# log cut: ") and b"\n" in body:
        head = body[: body.find(b"\n")]
        try:
            carried = int(head[len(b"# log cut: ") : -len(b" bytes dropped")])
        except ValueError:
            carried = 0
    window_at = max(len(body) - cap, 0)
    tail = body[window_at:]
    if window_at > 0 and body[window_at - 1 : window_at] != b"\n":
        newline = tail.find(b"\n")
        if newline != -1:
            tail = tail[newline + 1 :]
    if window_at == 0 and tail.startswith(b"# log cut: ") and b"\n" in tail:
        tail = tail.partition(b"\n")[2]
    dropped = carried + (len(body) - len(tail))
    return dropped, b"# log cut: %d bytes dropped\n" % dropped + tail


def test_a_log_no_writer_touches_is_cut_byte_for_byte(tmp_path):
    """ORCH-821, the bound: five sizes of a log no writer touches, each byte
    for byte what the base's cut gives (measured on f2ccd35e, 2026-12-06)."""
    sizes = [
        (LOG_CAP // 2, LOG_CAP),
        (LOG_CAP, LOG_CAP),
        (LOG_CAP + 1, LOG_CAP),
        (LOG_CAP + 500, LOG_CAP),
        (2 * LOG_CAP + 7, 2 * LOG_CAP),
    ]
    for number, (size, over) in enumerate(sizes):
        log_path = tmp_path / f"still-{number}.log"
        body = (b"q" * 99 + b"\n") * (size // 100) + b"q" * (size % 100 - 1) + b"\n"
        assert len(body) == size
        log_path.write_bytes(body)
        dropped, expected = _expected_cut(body, LOG_CAP, over)
        assert cut_log(log_path, over=over) == dropped
        assert log_path.read_bytes() == expected, size


def test_the_docstring_names_the_corner_of_the_early_return():
    """ORCH-888, ruled way (A), the words: the cut's docstring and the
    design page name the early return's corner -- a log a few bytes over its
    cap, cut with no ``over``, where a line an appending writer adds between
    the late read and the payload write may be torn; ORCH-929: both fates,
    for a line longer than the header's excess over the bytes dropped is
    torn, and a line no longer than those bytes (26 at most) is overwritten
    whole."""
    doc = " ".join((cut_log.__doc__ or "").split())
    assert "few bytes over its cap" in doc, doc
    assert "may be torn" in doc, doc
    assert "overwritten whole" in doc, doc
    page = " ".join(design_path("records/job.md").read_text(encoding="utf-8").split())
    assert "few bytes over its cap" in page and "may be torn" in page, page
    assert "overwritten whole" in page, page


def test_the_wait_is_not_over_while_a_design_check_is_missing(monkeypatch):
    """ORCH-822: the kill test's wait names every design check the gate
    selected, read from the module -- never four of the five."""
    from tests.unit import test_gate_release_job as landed

    names = list(gr.DESIGN_CHECKS)
    assert len(names) >= 5 and names[-1] == "flags", names

    class Ns:
        root = cycle = head = None

    held = {"baseline": {"passed": True}}

    def record_at(root, cycle, head):
        return {"checks": dict(held)}

    monkeypatch.setattr(gr, "_record_at", record_at)
    for name in names[:-1]:
        held[name] = {"passed": True}
        assert not landed._all_merged(Ns()), (
            f"the wait is over with {sorted(held)}: the job is killed before it merged {names[-1]}"
        )
    held[names[-1]] = {"passed": True}
    assert landed._all_merged(Ns())


def test_a_record_missing_the_last_check_measures_only_it(tmp_path):
    """ORCH-822, the moment the sighting met, made on purpose: the record
    holds every design check but the last -- the next call is not served,
    measures exactly the missing check, and passes only then."""
    from tests.unit import release_project as rp
    from tests.unit.test_gate_release_job import _work
    from vsdd.state.gate_evidence import evidence_write

    ns = rp.make(tmp_path, stories=None, commands={"build": "true", "lint": "true"})
    answer = _work(ns, key="job00030work00")
    assert answer["passed"] is True, answer["failures"]
    names = list(gr.DESIGN_CHECKS)
    record = gr._record_at(ns.root, ns.cycle, ns.head)
    assert all(name in record["checks"] for name in names), record["checks"]
    del record["checks"][names[-1]]
    evidence_write(ns.root, record)
    output = gr.measure(ns.root, "", ns.run)
    assert output["passed"] is True, output["failures"]
    assert output["metrics"]["measured"] == [names[-1]], output["metrics"]
    assert output["metrics"]["cached"] is not True


def test_the_first_leg_is_not_stopped_before_the_second_legs_last_write(tmp_path):
    """ORCH-823: a run directory that holds the second's entry and not yet
    its final file is not a stop: the second leg's child still has two
    writes of the shared run.json, its copies and its final file ahead."""
    from tests.e2e.smoke import runner

    probe = next(one for one in runner.discover() if one.name == "identity")
    stop = next(leg for leg in probe.legs if leg.name == "first").stop_when
    run_dir = tmp_path / "first"
    run_dir.mkdir()
    assert not stop(run_dir)
    (run_dir / "run.json").write_text(
        json.dumps({"attempts": [{"n": 2, "session_id": "smoke-identity-second"}]}),
        encoding="utf-8",
    )
    assert not stop(run_dir), (
        "the first leg is stopped on the second's entry alone: the second leg's child still has two writes of the "
        "shared run.json, its copies and its final file ahead"
    )
    (run_dir / "leg-second-final.json").write_text("{}\n", encoding="utf-8")
    assert stop(run_dir)


def test_the_agent_count_lands_on_the_attempt_s_own_entry(tmp_path, monkeypatch):
    """ORCH-823: the agent-count write of run.json takes the entry whose n is
    the attempt's own, never the last entry -- another child's entry appended
    between the attempt's entry write and the count's read must not take the
    count."""
    from tests.e2e import probe as probe_mod

    run_dir = tmp_path / "run"
    (run_dir / "project").mkdir(parents=True)
    workflows = run_dir / "attempt-1" / "platform" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "wf_story.json").write_text(json.dumps({"agentCount": 3}), encoding="utf-8")
    source = tmp_path / "mini-plugin"
    source.mkdir()

    class Process:
        pid = 424242
        returncode = 0

        def poll(self):
            return 0

        def wait(self, timeout=None):
            return 0

    monkeypatch.setattr(probe_mod.subprocess, "Popen", lambda *a, **k: Process())
    monkeypatch.setattr(probe_mod, "_next_attempt", lambda run_dir_: 1)
    monkeypatch.setattr(
        probe_mod,
        "_session_result_from",
        lambda path: {"session_id": "sess-own", "total_cost_usd": 0.3, "agents": ["a", "b"]},
    )
    real_record = probe_mod._run_record
    injected = {"done": False}

    def sneaky(run_dir_):
        seen = real_record(run_dir_)
        if not injected["done"] and any(
            one.get("n") == 1 for one in seen.get("attempts", [])
        ):
            # another child appends its entry between the attempt's entry
            # write and the count's read: the first read that sees the
            # attempt's own entry is the count's read
            injected["done"] = True
            seen["attempts"].append({"n": 9, "session_id": "intruder", "cost_usd": 0.0})
            probe_mod._atomic_write_json(run_dir_ / "run.json", seen)
            return real_record(run_dir_)
        return seen

    monkeypatch.setattr(probe_mod, "_run_record", sneaky)
    from tests.e2e import origin_driver
    monkeypatch.setattr(origin_driver, "before", lambda *a, **k: {})
    monkeypatch.setattr(origin_driver, "after", lambda *a, **k: {"origin": "held"})
    probe = probe_mod.Probe(
        name="probe", prompt="/p", overlay="", workflow="", allowed_tools="",
        budget_usd={"cheap": 1.0}, timeout_minutes={}, agent_budget=1, env={}, checks=[],
    )
    attempt = probe_mod.run_attempt(
        probe, run_dir, {"plugin_source": str(source), "cost_usd": 0.0}
    )
    assert attempt.n == 1
    record = real_record(run_dir)
    own = [one for one in record["attempts"] if one.get("n") == 1][0]
    other = [one for one in record["attempts"] if one.get("n") == 9][0]
    assert own.get("agent_count") == 3, record["attempts"]
    assert own.get("result_agents") == 2, record["attempts"]
    assert other.get("agent_count") is None, record["attempts"]


def test_the_agent_count_writes_nothing_when_the_attempt_s_entry_is_gone(
    tmp_path, monkeypatch
):
    """ORCH-823, the branch beside the count's write: when the record the
    count reads no longer holds an entry of the attempt's n -- another
    child's write replaced the attempts between the attempt's entry write
    and the count's read -- the count writes nothing. No entry of another
    child takes the numbers, and run.json keeps exactly what that child
    wrote (a fallback to the last entry pins agent_count and result_agents
    on the intruder: that is the break this case holds)."""
    from tests.e2e import probe as probe_mod

    run_dir = tmp_path / "run"
    (run_dir / "project").mkdir(parents=True)
    workflows = run_dir / "attempt-1" / "platform" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "wf_story.json").write_text(json.dumps({"agentCount": 3}), encoding="utf-8")
    source = tmp_path / "mini-plugin"
    source.mkdir()

    class Process:
        pid = 424242
        returncode = 0

        def poll(self):
            return 0

        def wait(self, timeout=None):
            return 0

    monkeypatch.setattr(probe_mod.subprocess, "Popen", lambda *a, **k: Process())
    monkeypatch.setattr(probe_mod, "_next_attempt", lambda run_dir_: 1)
    monkeypatch.setattr(
        probe_mod,
        "_session_result_from",
        lambda path: {"session_id": "sess-own", "total_cost_usd": 0.3, "agents": ["a", "b"]},
    )
    real_record = probe_mod._run_record
    intruder = {"n": 9, "session_id": "intruder", "cost_usd": 0.0}
    replaced = {"done": False}

    def sneaky(run_dir_):
        seen = real_record(run_dir_)
        if not replaced["done"] and any(
            one.get("n") == 1 for one in seen.get("attempts", [])
        ):
            # another child's write replaces the attempts wholesale between
            # the attempt's entry write and the count's read: the entry of
            # n==1 is written away, and the count's read sees it no more
            replaced["done"] = True
            seen["attempts"] = [dict(intruder)]
            probe_mod._atomic_write_json(run_dir_ / "run.json", seen)
            return real_record(run_dir_)
        return seen

    monkeypatch.setattr(probe_mod, "_run_record", sneaky)
    from tests.e2e import origin_driver
    monkeypatch.setattr(origin_driver, "before", lambda *a, **k: {})
    monkeypatch.setattr(origin_driver, "after", lambda *a, **k: {"origin": "held"})
    probe = probe_mod.Probe(
        name="probe", prompt="/p", overlay="", workflow="", allowed_tools="",
        budget_usd={"cheap": 1.0}, timeout_minutes={}, agent_budget=1, env={}, checks=[],
    )
    attempt = probe_mod.run_attempt(
        probe, run_dir, {"plugin_source": str(source), "cost_usd": 0.0}
    )
    assert attempt.n == 1
    record = real_record(run_dir)
    assert record["attempts"] == [intruder], record["attempts"]
    assert "agent_count" not in record["attempts"][0], record["attempts"]
    assert "result_agents" not in record["attempts"][0], record["attempts"]
